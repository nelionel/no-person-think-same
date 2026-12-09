#!/usr/bin/env python3
"""Was every model sent the same prompt and the same kind of request? Reads the private run logs.

    python3 -B audit/13-prompts-and-requests/scripts/scan_archive.py --archive /path/to/research/checkout

Reads `runs/<run>/{encodings,decodings,evaluations}.jsonl` and `runs/<run>/prompts/<sha256>.txt` for every run of
data/benchmark/sources.json, writes nothing there, and writes three files into ../data/:

  prompt_use.csv       one row per role, run, word list and target: how many calls, how many distinct prompts
                       (for the reader and the judge: after the message or the guess is taken out), and in how
                       many calls the prompt sent is exactly what harness/pst/prompts.py renders
  requests.json        what else a request held: its fields, the effort field against the planned setting,
                       fields dropped after a refusal, second calls, token limits
  no_effort_calls.csv  the calls that were sent again without their effort setting, and the released readings
                       of the messages they wrote

The repository's check (check_release.py) needs none of the private files.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = HERE.parent / "data"
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "harness"))
from pst.games import load_recorded_game  # noqa: E402
from pst.prompts import decoder_prompt, encoder_prompt, evaluator_prompt  # noqa: E402
from pst.questions import load_questions  # noqa: E402

LEVELS = ["low", "medium", "high", "xhigh", "max"]


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="surrogatepass")).hexdigest()


def rows(path: Path) -> list[dict]:
    out = []
    if path.exists():
        with path.open(encoding="utf-8", errors="replace") as fh:
            for line in fh:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--archive", type=Path, required=True)
    a = ap.parse_args()
    runs_dir = a.archive / "runs"
    sources = json.loads((ROOT / "data" / "benchmark" / "sources.json").read_text(encoding="utf-8"))
    questions = {q["id"]: q for q in load_questions()}
    games: dict[str, dict | None] = {}

    def game(version):
        if version not in games:
            try:
                games[version] = load_recorded_game(version)
            except Exception:
                games[version] = None
        return games[version]

    use: dict[tuple, dict] = {}

    def cell(role, run, version, qid):
        return use.setdefault((role, run, version, qid), {"calls": 0, "same": 0, "prompts": set(), "models": set(), "settings": set()})

    shape = Counter(); effort = Counter(); second = Counter(); calls = Counter(); limits = defaultdict(Counter)
    dropped = []; by_model_shape = defaultdict(set)
    for s in sources:
        run = s["run"]; final = s["final"]
        folder = runs_dir / run
        if not folder.exists():
            raise SystemExit(f"no folder for run {run}")
        texts: dict[str, str | None] = {}

        def sent(h):
            if h not in texts:
                p = folder / "prompts" / f"{h}.txt"
                texts[h] = p.read_text(encoding="utf-8", errors="surrogatepass") if p.exists() else None
            return texts[h]

        clean = {}
        for stage, role, who in (("encodings", "writer", "encoder"), ("decodings", "reader", "decoder"), ("evaluations", "judge", "evaluator")):
            for r in rows(folder / f"{stage}.jsonl"):
                if stage == "encodings" and r.get("error") is None and r.get("clean"):
                    clean[r["encoding_id"]] = r["clean"]["text"]
                if r.get("dry_run") or not r.get("calls"):
                    continue
                p = r.get(who) or {}
                body = r.get("request") or {}
                if final:
                    calls[role] += 1
                    fields = tuple(sorted(k for k in body if k not in ("messages", "model")))
                    one = (role, fields, json.dumps(body.get("response_format"), sort_keys=True), json.dumps(body.get("provider"), sort_keys=True),
                           tuple(m.get("role") for m in body.get("messages") or []))
                    shape[one] += 1
                    by_model_shape[(role, p.get("model"))].add(one[1:])
                    asked = (body.get("reasoning") or {}).get("effort")
                    effort[(role, "as planned" if asked == p.get("effort") else "not as planned")] += 1
                    limits[(role, p.get("effort"))][body.get("max_tokens")] += 1
                    if (r.get("calls") or 0) > 1:
                        second[role] += 1
                if r.get("downgrades"):
                    u = r.get("usage") or {}
                    dropped.append({"run": run, "final": final, "role": role, "vocabulary": r.get("version"), "question_id": r.get("question_id"),
                                    "model": p.get("model"), "setting_planned": p.get("effort"), "fields_dropped": " ".join(r["downgrades"]),
                                    "reasoning_tokens": u.get("reasoning_tokens"), "words_delivered": (r.get("clean") or {}).get("words"),
                                    "host": r.get("provider"),
                                    "first_reply": str(((r.get("tries") or [{}])[0]).get("error"))[:160]})
                h = r.get("prompt_sha256")
                text = sent(h) if h else None
                if text is None:
                    continue
                version, qid = r.get("version"), r.get("question_id")
                q = questions.get(qid); g = game(version) if role != "judge" else None
                c = cell(role, run, version if role != "judge" else "", qid)
                c["calls"] += 1; c["models"].add(p.get("model")); c["settings"].add(p.get("effort"))
                if role == "writer":
                    c["prompts"].add(h)
                    c["same"] += bool(g and q and text == encoder_prompt(g, q))
                elif role == "reader":
                    message = clean.get(r["encoding_id"])
                    c["same"] += bool(g and q and message is not None and text == decoder_prompt(g, q, message))
                    c["prompts"].add(sha(text.replace(message, "", 1)) if message and text.count(message) == 1 else h)
                else:
                    guess = r.get("guess")
                    ok = bool(q and isinstance(guess, str) and text == evaluator_prompt(q, guess))
                    c["same"] += ok
                    c["prompts"].add(sha(evaluator_prompt(q, "")) if ok else h)

    OUT.mkdir(exist_ok=True)
    final_of = {s["run"]: s["final"] for s in sources}
    with (OUT / "prompt_use.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["role", "run", "final", "vocabulary", "question_id", "calls", "calls_same_as_harness", "distinct_prompts", "prompt_sha256", "models", "settings"])
        for (role, run, version, qid), c in sorted(use.items()):
            w.writerow([role, run, int(final_of[run]), version, qid, c["calls"], c["same"], len(c["prompts"]),
                        sorted(c["prompts"])[0] if len(c["prompts"]) == 1 else "", len(c["models"]), len(c["settings"])])

    # the released readings of the messages written without their setting
    released = list(csv.DictReader((ROOT / "data" / "benchmark" / "games.csv").open(encoding="utf-8", newline="")))
    with (OUT / "no_effort_calls.csv").open("w", encoding="utf-8", newline="") as fh:
        cols = ["run", "final", "role", "vocabulary", "question_id", "model", "setting_planned", "fields_dropped", "reasoning_tokens",
                "words_delivered", "host", "first_reply", "released_game_ids"]
        w = csv.DictWriter(fh, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        for d in dropped:
            ids = [g["game_id"] for g in released if g["source_run"] == d["run"] and g["vocabulary"] == d["vocabulary"] and g["question_id"] == d["question_id"]
                   and g["encoder_model"] == d["model"] and g["encoder_effort"] == d["setting_planned"]] if d["role"] == "writer" else []
            w.writerow(dict(d, final=int(d["final"]), released_game_ids=" ".join(ids)))

    summary = {
        "what": "Requests of the runs marked final in data/benchmark/sources.json, from the private run logs (scan_archive.py).",
        "runs": {"all": len(sources), "final": sum(1 for s in sources if s["final"])},
        "calls": dict(calls),
        "request_shapes": [{"role": k[0], "fields_besides_model_and_messages": list(k[1]), "response_format": json.loads(k[2]),
                            "provider": json.loads(k[3]), "message_roles": list(k[4]), "calls": v} for k, v in shape.most_common()],
        "models_with_more_than_one_request_shape": sorted({m for (role, m), v in by_model_shape.items() if len(v) > 1 and role != "judge"}),
        "effort_field": {f"{role}: {what}": v for (role, what), v in sorted(effort.items())},
        "calls_sent_again_without_a_field": len(dropped),
        "rows_with_a_second_call": dict(second),
        "token_limit_by_role_and_setting": {f"{role} {a}": {str(k): v for k, v in sorted(c.items(), key=lambda kv: str(kv[0]))}
                                            for (role, a), c in sorted(limits.items(), key=lambda kv: (kv[0][0], LEVELS.index(kv[0][1]) if kv[0][1] in LEVELS else 9))},
    }
    (OUT / "requests.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    print(f"wrote prompt_use.csv ({len(use)} rows), no_effort_calls.csv ({len(dropped)} calls), requests.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
