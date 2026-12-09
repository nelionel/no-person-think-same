#!/usr/bin/env python3
"""Build the flat benchmark export in data/benchmark/ from the research archive's review dashboard.

The research archive (13 GB, private) keeps every benchmark game in `site/review/`:
`data.json` is the index (one row per encoder draw and one per assigned reading) and
`q/<question>.json` / `q/<question>.r<n>.json` hold the long texts. An earlier audit
(2026-11-18) matched all 28,469 of those games to their original run records and prompt hashes.

This script flattens that into files a reviewer (human or AI) can load directly:

  games.csv            one row per assigned reading (no long texts)
  encodings.jsonl.gz   one row per encoder draw: the clue as written and as delivered
  readings.jsonl.gz    one row per assigned reading: guess, the reader's own explanation, the judge's reason
  reasoning.jsonl.gz   private reasoning text exactly as each provider returned it (raw text or provider summary)
  questions.json       the 45 targets
  models.json          the 29 models
  sources.json         the 46 source runs
  prompt_templates.json  every prompt template variant as sent, by target kind
  rating_sets.json     which source runs make up the fixed low- and high-effort grids
  vocabularies.json    every word list in the release: the benchmark's three and the three the follow-up
                       studies used (from harness/games/), with a one-line description each
  notes.json           the provider refusal notice behind each `note` code of games.csv and encodings.jsonl.gz
  EXPORT.json          counts, and the sha256 of every input and output file

One mark is added that the archive does not hold. Eight messages planned at maximum effort were written after the
effort setting had been dropped from the request (audit/13-prompts-and-requests). They and their readings stay in
the tables with `counted` 0 (false in encodings.jsonl.gz), and no rating or comparison by effort uses them.

It changes nothing in the archive. Standard library only.

    python3 -B tools/build_benchmark_export.py --dashboard ~/UniversalSemanticTunneling/site/review
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# The word lists the follow-up studies used that the benchmark runs did not (data/studies/); read from harness/games/.
STUDY_VOCABULARIES = ["gen-z-v2", "bear-eat-fish-v1", "brain-fuck-v1"]

LAB_NAMES = {
    "anthropic": "Anthropic", "openai": "OpenAI", "google": "Google", "x-ai": "xAI",
    "moonshotai": "Moonshot AI", "deepseek": "DeepSeek", "qwen": "Alibaba", "z-ai": "Z.ai",
    "meta-llama": "Meta", "mistralai": "Mistral", "minimax": "MiniMax",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_gz_jsonl(path: Path, rows) -> int:
    """Deterministic gzip (no mtime, no filename) so a rebuild gives identical bytes."""
    n = 0
    with path.open("wb") as raw:
        with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0, compresslevel=9) as gz:
            with io.TextIOWrapper(gz, encoding="utf-8", newline="\n") as out:
                for row in rows:
                    out.write(json.dumps(row, ensure_ascii=False, sort_keys=True))
                    out.write("\n")
                    n += 1
    return n


def game_file(game_id: str) -> dict:
    return json.loads((ROOT / "harness" / "games" / f"{game_id}.json").read_text(encoding="utf-8"))


def game_words(game: dict) -> list[str]:
    """The word list in the order the two players received it (as harness/pst/games.py game_words)."""
    if "vocabulary" in game["words"]:
        return list(game["words"]["vocabulary"])
    return [w for kind in ("world", "do", "how", "glue") for w in game["words"][kind]]


def write_vocabularies(path: Path, versions: list[dict], played: set[str]) -> None:
    """Every word list in the release, the benchmark's first. `keyed`: both players were also given a table that
    maps each word to a Thing-Do-Thing word (`table`); that condition enters no result."""
    rows = []
    for v in versions:
        g = game_file(v["id"])
        assert game_words(g) == v["words"], f"{v['id']}: the dashboard's word list differs from harness/games"
        rows.append((v, g, v["id"] in played))
    for vid in STUDY_VOCABULARIES:
        g = game_file(vid)
        rows.append(({"id": vid, "name": g["name"], "words": game_words(g)}, g, False))
    out = []
    for v, g, in_benchmark in rows:
        keyed = bool(g.get("table_shown_to"))
        out.append({"id": v["id"], "name": v["name"], "version": g.get("version"), "words": v["words"], "word_count": len(v["words"]),
                    "description": g.get("about"), "keyed": keyed, "table": g.get("stands_for") if keyed else None,
                    "in_benchmark": in_benchmark, "used_in_results": not keyed})
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def write_notes(path: Path, notices: list[str], games: list[dict], encodings: list[dict]) -> None:
    """The `note` columns hold an index into one list of refusal notices (the text a provider returned with a
    refusal); the same code means the same text in both files."""
    codes = {}
    for name, rows in (("games.csv", games), ("encodings.jsonl.gz", encodings)):
        used = Counter(int(r["note"]) for r in rows if r["note"] not in ("", None))
        codes[name] = {str(k): {"text": notices[k], "rows": used[k]} for k in sorted(used)}
    path.write_text(json.dumps({
        "what": "The refusal notice a provider returned with a refused call, for each code in the `note` column of "
                "games.csv (the reader's call) and encodings.jsonl.gz (the writer's call). An empty `note` means the "
                "call returned no notice. The same code means the same text in both files.",
        "built_by": "tools/build_benchmark_export.py",
        "codes": codes}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


NOT_COUNTED = ROOT / "audit" / "13-prompts-and-requests" / "data" / "no_effort_calls.csv"


def not_counted() -> set[tuple]:
    """(run, word list, target, model, planned setting) of each message written without its effort setting."""
    with NOT_COUNTED.open(encoding="utf-8", newline="") as f:
        return {(r["run"], r["vocabulary"], r["question_id"], r["model"], r["setting_planned"])
                for r in csv.DictReader(f) if r["role"] == "writer"}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dashboard", type=Path, required=True, help="the archive's site/review directory")
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent.parent / "data" / "benchmark")
    ap.add_argument("--no-reasoning", action="store_true", help="skip reasoning.jsonl.gz (the largest file)")
    args = ap.parse_args()

    dash: Path = args.dashboard.expanduser()
    out: Path = args.out
    out.mkdir(parents=True, exist_ok=True)

    inputs: dict[str, str] = {}
    index_path = dash / "data.json"
    inputs["data.json"] = sha256_file(index_path)
    d = json.loads(index_path.read_text(encoding="utf-8"))

    levels = d["levels"]
    outcomes = d["outcomes"]
    hosts = d["hosts"]
    models = d["models"]
    questions = d["questions"]
    versions = d["versions"]
    sources = d["facts"]["sources"]
    families = d["families"]

    ecols = d["encodings"]["cols"]
    gcols = d["games"]["cols"]
    enc_rows = [dict(zip(ecols, r)) for r in d["encodings"]["rows"]]
    game_rows = [dict(zip(gcols, r)) for r in d["games"]["rows"]]

    # ---- long texts, per question -------------------------------------------------------
    enc_text: dict[int, dict] = {}
    game_text: dict[int, dict] = {}
    reasoning: dict[tuple[str, int], str] = {}
    templates: dict[str, dict] = {}
    for q in questions:
        qid = q["id"]
        qpath = dash / "q" / f"{qid}.json"
        inputs[f"q/{qid}.json"] = sha256_file(qpath)
        qd = json.loads(qpath.read_text(encoding="utf-8"))
        for k, v in qd["e"].items():
            enc_text[int(k)] = v
        for k, v in qd["g"].items():
            game_text[int(k)] = v
        templates[qid] = {"told": qd.get("told"), "prompts": qd.get("prompts")}
        if not args.no_reasoning:
            for part in range(1, int(qd.get("parts", 0)) + 1):
                rpath = dash / "q" / f"{qid}.r{part}.json"
                if not rpath.exists():
                    continue
                inputs[f"q/{qid}.r{part}.json"] = sha256_file(rpath)
                rd = json.loads(rpath.read_text(encoding="utf-8"))
                for k, v in rd.get("e", {}).items():
                    reasoning[("encoder", int(k))] = v
                for k, v in rd.get("g", {}).items():
                    reasoning[("decoder", int(k))] = v

    def model_fields(idx: int, prefix: str) -> dict:
        m = models[idx]
        return {f"{prefix}_model": m["id"], f"{prefix}_lab": m["lab"]}

    # ---- encodings ------------------------------------------------------------------------
    dropped_setting = not_counted()
    enc_out = []
    for i, e in enumerate(enc_rows):
        q = questions[e["q"]]
        t = enc_text.get(i, {})
        row = {
            "encoding_id": i,
            "question_id": q["id"],
            "family": q["family"],
            "kind": q["kind"],
            "vocabulary": versions[e["ver"]]["id"],
            **model_fields(e["m"], "encoder"),
            "encoder_effort": levels[e["lv"]],
            "source_run": sources[e["src"]]["run"],
            "clue_words": e["words"],
            "clue_words_struck": e["struck"],
            "encoder_fail": e["fail"],
            "note": e["note"],
            "clue_raw": t.get("raw"),
            "clue_delivered": t.get("clean"),
            "encoder_token_cap": t.get("cap"),
            "encoder_reasoning_kind": t.get("rk"),
            "encoder_reasoning_tokens": t.get("rt"),
            "encoder_two_calls": bool(t.get("two", False)),
        }
        row["counted"] = (row["source_run"], row["vocabulary"], row["question_id"], row["encoder_model"], row["encoder_effort"]) not in dropped_setting
        enc_out.append(row)
    if sum(not r["counted"] for r in enc_out) != len(dropped_setting):
        raise SystemExit("a message of audit 13's list was not found among the encoder draws")

    # ---- games ----------------------------------------------------------------------------
    game_csv_rows = []
    reading_out = []
    for i, g in enumerate(game_rows):
        e = enc_rows[g["e"]]
        q = questions[e["q"]]
        t = game_text.get(i, {})
        outcome = outcomes[g["out"]]
        score = g["score"]
        # A played game with no judge reason was scored by the exact/alias matcher (always 3).
        if outcome != "played":
            grading = ""
        elif t.get("why") is None:
            grading = "exact"
        else:
            grading = "judge"
        enc_m = models[e["m"]]
        dec_m = models[g["m"]]
        if enc_m["id"] == dec_m["id"]:
            relation = "same_model"
        elif enc_m["lab"] == dec_m["lab"]:
            relation = "same_developer"
        else:
            relation = "cross_developer"
        base = {
            "game_id": i,
            "encoding_id": g["e"],
            "question_id": q["id"],
            "family": q["family"],
            "kind": q["kind"],
            "vocabulary": versions[e["ver"]]["id"],
            "encoder_model": enc_m["id"],
            "encoder_lab": enc_m["lab"],
            "encoder_effort": levels[e["lv"]],
            "decoder_model": dec_m["id"],
            "decoder_lab": dec_m["lab"],
            "decoder_effort": levels[g["lv"]],
            "relation": relation,
            "source_run": sources[g["src"]]["run"],
            "outcome": outcome,
            "score": "" if score is None else score,
            "grading": grading,
            "guess": g["guess"] if g["guess"] is not None else "",
            "decoder_host": hosts[g["host"]] if g["host"] is not None else "",
            "decoder_output_tokens": "" if g["tout"] is None else g["tout"],
            "decoder_reasoning_kind": t.get("rk") or "",
            "decoder_reasoning_tokens": "" if t.get("rt") is None else t.get("rt"),
            "decoder_token_cap": "" if t.get("cap") is None else t.get("cap"),
            "note": "" if g["note"] is None else g["note"],
            "counted": int(enc_out[g["e"]]["counted"]),
        }
        game_csv_rows.append(base)
        reading_out.append({
            "game_id": i,
            "encoding_id": g["e"],
            "question_id": q["id"],
            "outcome": outcome,
            "score": score,
            "grading": grading or None,
            "guess": g["guess"],
            "explanation": t.get("said"),
            "judge_reason": t.get("why"),
            "decoder_reasoning_kind": t.get("rk"),
            "decoder_reasoning_tokens": t.get("rt"),
        })

    # ---- write ----------------------------------------------------------------------------
    games_csv = out / "games.csv"
    with games_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(game_csv_rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(game_csv_rows)

    write_gz_jsonl(out / "encodings.jsonl.gz", enc_out)
    write_gz_jsonl(out / "readings.jsonl.gz", reading_out)

    n_reasoning = 0
    if not args.no_reasoning:
        def reasoning_rows():
            for (role, idx) in sorted(reasoning):
                src = enc_text.get(idx, {}) if role == "encoder" else game_text.get(idx, {})
                yield {
                    "role": role,
                    "id": idx,
                    "id_field": "encoding_id" if role == "encoder" else "game_id",
                    "kind": src.get("rk"),
                    "reasoning_tokens": src.get("rt"),
                    "text": reasoning[(role, idx)],
                }
        n_reasoning = write_gz_jsonl(out / "reasoning.jsonl.gz", reasoning_rows())

    (out / "questions.json").write_text(json.dumps(
        [{"id": q["id"], "family": q["family"], "family_name": families[q["family"]], "kind": q["kind"],
          "target": q["secret"]} for q in questions], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (out / "models.json").write_text(json.dumps(
        [{"id": m["id"], "name": m["name"], "lab": m["lab"], "lab_name": LAB_NAMES.get(m["lab"], m["lab"])}
         for m in models], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (out / "sources.json").write_text(json.dumps(sources, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    write_vocabularies(out / "vocabularies.json", versions, {versions[e["ver"]]["id"] for e in enc_rows})
    write_notes(out / "notes.json", d["notices"], game_csv_rows, enc_out)
    (out / "rating_sets.json").write_text(json.dumps(
        [{"id": r["id"], "label": r["label"], "combined_run": r["run"],
          "source_runs": [sources[i]["run"] for i in r["srcs"]],
          "assigned_readings": r["games"], "scored_readings": r["played"], "models": r["models"],
          "questions": r["questions"], "scale": r.get("scale")} for r in d["rating_sets"]],
        ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (out / "prompt_templates.json").write_text(json.dumps(
        {"by_kind": d.get("told"), "by_question": templates}, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8")

    # ---- counts (checked against the archive's own stated facts) ----------------------------
    oc = Counter(r["outcome"] for r in game_csv_rows)
    gc = Counter(r["grading"] for r in game_csv_rows if r["outcome"] == "played")
    rel = Counter(r["relation"] for r in game_csv_rows)
    counts = {
        "assigned_readings": len(game_csv_rows),
        "encoder_draws": len(enc_out),
        "scored_readings": oc["played"],
        "outcomes": dict(sorted(oc.items())),
        "grading": dict(sorted(gc.items())),
        "relation": dict(sorted(rel.items())),
        "models": len(models),
        "questions": len(questions),
        "source_runs": len(sources),
        "reasoning_texts": n_reasoning,
        "not_counted": {"encoder_draws": sum(not r["counted"] for r in enc_out),
                        "assigned_readings": sum(not r["counted"] for r in game_csv_rows),
                        "scored_readings": sum(not r["counted"] and r["outcome"] == "played" for r in game_csv_rows)},
    }
    facts = d["facts"]
    checks = {
        "assigned_readings == facts.games": counts["assigned_readings"] == facts["games"],
        "scored_readings == facts.played": counts["scored_readings"] == facts["played"],
        "encoder_draws == facts.explanations": counts["encoder_draws"] == facts["explanations"],
        "models == facts.models": counts["models"] == facts["models"],
        "questions == facts.questions": counts["questions"] == facts["questions"],
        "every encoding has text record": all(i in enc_text for i in range(len(enc_rows))),
        "every game has text record": all(i in game_text for i in range(len(game_rows))),
    }
    outputs = {p.name: {"sha256": sha256_file(p), "bytes": p.stat().st_size}
               for p in sorted(out.iterdir()) if p.is_file() and p.name != "EXPORT.json"}
    (out / "EXPORT.json").write_text(json.dumps({
        "what": "Flat export of the benchmark archive (the full local review of the research repository).",
        "built_by": "tools/build_benchmark_export.py",
        "dashboard_build": d.get("build"),
        "dashboard_format": d.get("format"),
        "counts": counts,
        "checks": checks,
        "inputs_sha256": dict(sorted(inputs.items())),
        "outputs": outputs,
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    print(json.dumps(counts, indent=1))
    bad = [k for k, v in checks.items() if not v]
    for k, v in checks.items():
        print(("ok   " if v else "FAIL ") + k)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
