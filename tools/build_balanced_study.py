#!/usr/bin/env python3
"""Build data/studies/balanced-20261202/ from the run folders of 2 December 2026, and its subfolder length-20261201/.

On 2 December 2026 about 38,000 games were played under equal conditions: every model pinned to one host with no
fallback, the effort setting always sent (a host that cannot apply it must refuse), no common token ceiling (each
model's own largest output, 256,000 as a guard against a runaway reply). Most are new readings of November messages;
the rest read messages written that day. The plans, the request rules and the import script live in the research
tree (`studies-panel/`), the games in its run folders (`harness/runs/panel-*-20261202-p*`; the `panel-dry-*`
folders were played by a fake client and are never read). This script reads them and writes:

  readings.jsonl.gz   one row per game that reached an end: the reading, its grade, the flags of the import
  encodings.jsonl.gz  one row per message written on 2 December that a game names: as written and as delivered
  runs.json           each run folder: its plan, config and games files with their sha256, the harness code
                      difference, counts and dollars
  README.md           the design by arm, the request rules, the exclusions and the known limits, with counts

and the same four for the fixed-length study of 1 December (`fair62-len200-20261201`, `fair62-len800-20261201`) in
`length-20261201/`, which enters no rating.

The flags come from the study's own import script (`studies-panel/ingest/ingest.py`), which checks every call against
the rules (host, effort, limit, prompt, judge, one answer per reply) and gives each game its ids. This script either
runs it (`--ingest DIR`, the folder of ingest.py and its reference/ tables) or reads its output (`--rows`,
`--length-rows`). It then reads the texts, hosts, tokens and dollars of each call from the run folders, checks that
they agree with the import (outcome, grade, guess), hashes every provider response id (sha256, as the other studies
do) and writes nothing that names a key, an account, a request header or a path of the machine that ran the games.

Ids: game_id = 1,000,000,000 + 10,000,000 x (the run's number) + the game's place in the run's plan; a new message's
encoding_id is built the same way from its place in the run's message plan; a reading of a November message carries
that message's released encoding_id (data/benchmark/encodings.jsonl.gz). A run's number is kept in runs.json and
given back to the import on every rebuild, so the ids do not change.

    python3 -B tools/build_balanced_study.py --runs <research tree>/harness/runs --panel <research tree>/studies-panel \
        --ingest <folder of ingest.py with its reference/ tables>
    python3 -B tools/build_balanced_study.py --runs ... --panel ... --rows NEW_ROWS.jsonl --length-rows LENGTH_ROWS.jsonl

Reads the run folders, never writes there. No model call, no network, no key. Standard library only.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "studies" / "balanced-20261202"
LENGTH_DIR = "length-20261201"
LENGTH_RUNS = ("fair62-len200-20261201", "fair62-len800-20261201")
LENGTH_NUMBERS = {"fair62-len200-20261201": 90, "fair62-len800-20261201": 91}   # kept apart from the panel's numbers
PANEL_RUN = re.compile(r"^panel-(?!dry-|newsecrets-)([a-z0-9]+)-20261202-(p\d\d)$")
STAGES = {"encode": ("encodings.jsonl", "encoding_id"), "decode": ("decodings.jsonl", "game_id"), "evaluate": ("evaluations.jsonl", "game_id")}
LABS = {m["id"]: m["lab"] for m in json.loads((ROOT / "data" / "benchmark" / "models.json").read_text(encoding="utf-8"))}
LABS["google/gemini-4-neon"] = "google"

ARMS = {    # what each arm of the plans is; the counts are computed
    "connectivity": "each of the 30 models at low and at high writes one easy secret (C4) and reads one recorded message (F6): "
                    "a check that every model's calls go through under the rules",
    "ladder": "the same recorded messages, one per secret and word list (two sets of 45), read by every model at low and at high",
    "ladder-top": "the same messages read at xhigh and max by the models that accept those settings",
    "reread": "each model's recorded low and high messages read by the four fixed readers (30 common problems first, then the "
              "other problems without exact strings)",
    "reread-top": "each model's recorded medium, xhigh and max messages read by the four fixed readers",
    "top-reread": "recorded xhigh and max messages of the top-write problems read by the fixed readers",
    "missing": "new messages for the cells of the common problems that had no valid recorded message, read by the fixed readers",
    "neon": "Gemini 4 Neon, the 30th model, writing at low and at high, read by the fixed readers",
    "fresh-pinned": "fresh messages of the four OpenAI flagships (host pinned), read by the fixed readers",
    "top-write": "new messages at xhigh and max on ten problems by the models that accept those settings, read by the fixed readers",
    "fresh-top": "fresh writing at low and at high by the ten highest-rated models and GPT-6.2 Sol on every problem without "
                 "exact strings that had no fresh message, read by the fixed readers",
    "fresh-top-settings": "the same models writing at xhigh and max on ten more problems, read by the fixed readers",
    "random": "a uniform random sample of the reference population (model, role, low or high, a random problem and partner); "
              "p_inclusion is each game's inclusion probability",
    "writing": "fixed-length writing (length-20261201 only)",
}


# ------------------------------------------------------------------------------------------------------ small helpers
def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha_text(text) -> str | None:
    return hashlib.sha256(text.encode("utf-8")).hexdigest() if isinstance(text, str) and text else None


def write_gz_jsonl(path: Path, rows) -> int:
    """Deterministic gzip (no mtime, no file name), as tools/build_benchmark_export.py writes it."""
    n = 0
    with path.open("wb") as raw:
        with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0, compresslevel=9) as gz:
            with io.TextIOWrapper(gz, encoding="utf-8", newline="\n") as out:
                for row in rows:
                    out.write(json.dumps(row, ensure_ascii=False, sort_keys=True))
                    out.write("\n")
                    n += 1
    return n


def read_jsonl(path: Path) -> list[dict]:
    out = []
    if not path.exists():
        return out
    with path.open("rb") as f:
        for raw in f:
            if raw.strip():
                try:
                    row = json.loads(raw.decode("utf-8", errors="replace"))
                except ValueError:
                    continue              # a last line not yet whole in a folder still being written
                if isinstance(row, dict):
                    row.pop("raw", None)          # the whole reply as text: not exported, and the largest field
                    row.pop("tries", None)
                    if isinstance(row.get("first_try"), dict):
                        row["first_try"].pop("raw", None)
                    out.append(row)
    return out


def num(v) -> float:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0.0


def cost_of(row: dict | None) -> float | None:
    """Dollars a call cost as its reply stated them; two calls (the first reply unreadable) are added."""
    if not row:
        return None
    total = num((row.get("usage") or {}).get("cost"))
    first = row.get("first_try")
    if isinstance(first, dict):
        total += num((first.get("usage") or {}).get("cost"))
    return round(total, 6)


def one_line(s, n: int = 300):
    return None if s is None else " ".join(str(s).split())[:n]


# ------------------------------------------------------------------------------------------------------ one run folder
class Folder:
    def __init__(self, path: Path):
        self.dir, self.name = path, path.name
        self.config = json.loads((path / "config.json").read_text(encoding="utf-8"))
        self.manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
        self.settled, self.newest, self.all = {}, {}, {}
        for stage, (fname, key) in STAGES.items():
            rows = read_jsonl(path / fname)
            self.all[stage] = rows
            self.settled[stage] = {r[key]: r for r in rows if key in r and r.get("error") is None}
            self.newest[stage] = {r[key]: r for r in rows if key in r}
        created = self.manifest.get("created") or ""
        # the calls this folder's own go made (rows copied in from November runs carry November times)
        self.own_cost = round(sum(cost_of(r) or 0.0 for rows in self.all.values() for r in rows if str(r.get("ts", "")) >= created), 4)
        goes = [e for e in self.manifest.get("invocations") or [] if isinstance(e, dict) and e.get("command") == "go"]
        self.playing = bool(goes) and goes[-1].get("ended") is None   # its last go has not ended: still playing (or killed)

    def encoding(self, eid):
        return self.settled["encode"].get(eid) or self.newest["encode"].get(eid)

    def decoding(self, gid):
        return self.settled["decode"].get(gid) or self.newest["decode"].get(gid)

    def evaluation(self, gid):
        return self.settled["evaluate"].get(gid)


def games_file(folder: Folder, panel: Path) -> tuple[dict, dict]:
    """(harness game id -> the games-file entry, the file's name and sha256) for a panel folder; ({}, {}) otherwise."""
    src = folder.config.get("games_from")
    if not isinstance(src, dict) or not src.get("path"):
        return {}, {}
    path = panel / Path(src["path"]).name
    meta = {"games_file": Path(src["path"]).name, "games_file_sha256": src.get("sha256")}
    if not path.exists():
        meta["games_file_present"] = False
        return {}, meta
    meta["games_file_sha256_matches"] = sha256_file(path) == src.get("sha256")
    doc = json.loads(path.read_text(encoding="utf-8"))
    out = {}
    for g in doc.get("games", []):
        out[f"{g['version']}|{g['question_id']}|{g['encoder']}|{g['decoder']}"] = g
    return out, meta


def plan_meta(folder: Folder, panel: Path) -> dict:
    """The block's plan file (the list of single games the run lists were made from) and the part's config file."""
    m = PANEL_RUN.match(folder.name)
    out = {}
    cfg = folder.manifest.get("config_file") or {}
    if cfg.get("path"):
        out["config_file"] = Path(cfg["path"]).name
        out["config_file_sha256"] = cfg.get("sha256")
    if m:
        parts = panel / f"panel_{m.group(1)}_parts.json"
        if parts.exists():
            p = json.loads(parts.read_text(encoding="utf-8"))["plan"]
            name = Path(p["path"]).name
            out["plan_file"] = ("blocks/" + name) if (panel / "blocks" / name).exists() else name
            out["plan_file_sha256"] = p["sha256"]
            local = panel / out["plan_file"]
            out["plan_file_sha256_matches"] = local.exists() and sha256_file(local) == p["sha256"]
    plan = folder.manifest.get("plan") or {}
    out["plan_jsonl_sha256"] = plan.get("plan_sha256")
    out["plan_encodings_sha256"] = plan.get("plan_encodings_sha256")
    return out


# ------------------------------------------------------------------------------------------------------ the import
def run_ingest(ingest: Path, folders: list[Path], numbers: dict, work: Path) -> Path:
    work.mkdir(parents=True, exist_ok=True)
    registry = work / "run_numbers.json"
    registry.write_text(json.dumps({"what": "run numbers given back to ingest.py by tools/build_balanced_study.py", "runs": numbers}) + "\n",
                        encoding="utf-8")
    out = work / "new_rows.jsonl"
    env = dict(os.environ, UST_RELEASED=str(ROOT))
    cmd = [sys.executable, "-B", str(ingest / "ingest.py"), *map(str, folders), "--out", str(out), "--registry", str(registry)]
    p = subprocess.run(cmd, cwd=ingest, env=env, capture_output=True, text=True)
    if p.returncode != 0:
        raise SystemExit(f"ingest.py failed:\n{p.stdout[-2000:]}\n{p.stderr[-2000:]}")
    got = json.loads(registry.read_text(encoding="utf-8"))["runs"]
    changed = {k: (v, got[k]) for k, v in numbers.items() if got.get(k) != v}
    if changed:
        raise SystemExit(f"ingest.py changed run numbers: {changed}")
    return out


def read_rows(path: Path) -> list[dict]:
    rows = read_jsonl(path)
    for r in rows:
        r["game_id"] = int(r["game_id"])
        r["encoding_id"] = int(r["encoding_id"])
    return rows


# ------------------------------------------------------------------------------------------------------ export
def export(rows: list[dict], folders: dict[str, Folder], panel: Path, numbers: dict) -> tuple[list, list, dict, list]:
    problems = []
    games_by_run = {}
    meta_by_run = {}
    for name, f in folders.items():
        games, gmeta = games_file(f, panel)
        games_by_run[name] = games
        meta_by_run[name] = {**plan_meta(f, panel), **gmeta}
    readings, messages, newest = [], {}, {}
    for r in sorted(rows, key=lambda x: x["game_id"]):
        f = folders[r["source_run"]]
        d = f.decoding(r["harness_game_id"])
        e = f.evaluation(r["harness_game_id"]) if r["outcome"] == "played" else None
        if r["outcome"] == "played":
            if e is None or float(e.get("score")) != float(r["score"]):
                problems.append(f"{r['source_run']} {r['harness_game_id']}: the grade differs from the import")
            if d is None or d.get("guess") is None:
                problems.append(f"{r['source_run']} {r['harness_game_id']}: no guess for a graded game")
        stamps = [str(x.get("ts")) for x in (d, e) if x and x.get("ts")]
        if stamps:
            newest[r["source_run"]] = max([newest.get(r["source_run"], "")] + stamps)
        explanation = d.get("reasoning") if (d and r["outcome"] == "played") else None
        rid = sha_text((d or {}).get("response_id")) if d and d.get("calls") else None
        reading = {
            "game_id": r["game_id"], "encoding_id": r["encoding_id"], "message_source": r["message_source"],
            "question_id": r["question_id"], "family": r["family"], "kind": r["kind"], "vocabulary": r["vocabulary"],
            "encoder_model": r["encoder_model"], "encoder_lab": r["encoder_lab"], "encoder_effort": r["encoder_effort"],
            "decoder_model": r["decoder_model"], "decoder_lab": r["decoder_lab"], "decoder_effort": r["decoder_effort"],
            "relation": r["relation"], "source_run": r["source_run"], "encoding_run": r["encoding_run"],
            "arm": r.get("arm"), "p_inclusion": r.get("p_inclusion"),
            "outcome": r["outcome"], "score": r["score"], "grading": r["grading"] or None,
            "guess": (r["guess"] or None) if r["outcome"] == "played" else None,
            "explanation": explanation,
            "judge_reason": (e.get("why") if e and e.get("method") == "evaluator" else None),
            "refusal_notice": (one_line(r.get("note")) or None) if r["outcome"] in ("decoder_refused", "encoder_refused") else None,
            "decoder_host": r["decoder_host"] or None,
            "decoder_output_tokens": int(r["decoder_output_tokens"]) if r["decoder_output_tokens"] not in ("", None) else None,
            "decoder_reasoning_tokens": r["decoder_reasoning_tokens"],
            "decoder_reasoning_kind": r["decoder_reasoning_kind"] or None,
            "decoder_token_cap": r["decoder_token_cap"],
            "decoder_finish_reason": (d or {}).get("finish_reason") if d and d.get("calls") else None,
            "decoder_two_calls": bool(r.get("decoder_two_calls")),
            "decoder_cost_usd": cost_of(d) if d and d.get("calls") else None,
            "decoder_prompt_sha256": (d or {}).get("prompt_sha256") if d and d.get("calls") else None,
            "decoder_response_id_sha256": rid,
            "judge_host": r.get("judge_host"),
            "judge_cost_usd": cost_of(e) if e else None,
            "judge_response_id_sha256": sha_text(e.get("response_id")) if e else None,
            "cut_role": r.get("cut_role"), "cut_limit": r.get("cut_limit"), "cut_tokens": r.get("cut_tokens"),
            "host_pinned": r.get("host_pinned"),
            "check": r["check"], "check_critical": r["check_critical"] or None, "check_detail": r["check_detail"] or None,
            "counted": bool(r["counted"]),
        }
        readings.append(reading)
        if r["message_source"] != "new":
            continue
        m = messages.get(r["encoding_id"])
        if m is None:
            w = f.encoding(r["harness_encoding_id"])
            g = games_by_run[r["source_run"]].get(r["harness_game_id"]) or {}
            if w is None:
                problems.append(f"{r['source_run']} {r['harness_encoding_id']}: no writer row for a new message")
                w = {}
            clean = w.get("clean") if isinstance(w.get("clean"), dict) else {}
            refused = r["outcome"] == "encoder_refused"
            cut = r["outcome"] == "cut" and r.get("cut_role") == "writer"
            m = messages[r["encoding_id"]] = {
                "encoding_id": r["encoding_id"], "question_id": r["question_id"], "family": r["family"], "kind": r["kind"],
                "vocabulary": r["vocabulary"], "encoder_model": r["encoder_model"], "encoder_lab": r["encoder_lab"],
                "encoder_effort": r["encoder_effort"], "source_run": r["source_run"],
                "arm": g.get("message_arm") or r.get("arm"),
                "clue_raw": w.get("explanation") if not (refused or cut) else None,
                "clue_delivered": clean.get("text") if not (refused or cut) else None,
                "clue_words": clean.get("words") if not (refused or cut) else None,
                "clue_words_struck": clean.get("struck") if not (refused or cut) else None,
                "encoder_fail": r["encoder_fail"],
                "encoder_outcome": ("refused" if refused else "cut" if cut else "unreadable" if r["outcome"] == "encoder_unreadable"
                                    else "empty" if r["outcome"] == "encoder_empty" else "written"),
                "encoder_cut_limit": r.get("cut_limit") if cut else None,
                "refusal_notice": (one_line(r.get("note")) or None) if refused else None,
                "encoder_host": r.get("encoder_host") or w.get("provider"),
                "encoder_token_cap": r["encoder_token_cap"],
                "encoder_output_tokens": int(num((w.get("usage") or {}).get("completion_tokens"))) if w.get("calls") else None,
                "encoder_reasoning_tokens": r["encoder_reasoning_tokens"],
                "encoder_finish_reason": w.get("finish_reason") if w.get("calls") else None,
                "encoder_two_calls": isinstance(w.get("first_try"), dict),
                "encoder_cost_usd": cost_of(w) if w.get("calls") else None,
                "prompt_sha256": w.get("prompt_sha256"),
                "encoder_response_id_sha256": sha_text(w.get("response_id")) if w.get("calls") else None,
                "check": "pass", "readings": 0, "readings_counted": 0,
            }
        m["readings"] += 1
        m["readings_counted"] += int(bool(r["counted"]))
        wcheck = [part for part in r["check"].split("; ") if part.startswith("writer:")]
        if wcheck and m["check"] == "pass":
            m["check"] = wcheck[0]
    runs = []
    for name in sorted(folders, key=lambda n: numbers.get(n, 0)):
        f = folders[name]
        mine = [x for x in readings if x["source_run"] == name]
        mm = [x for x in messages.values() if x["source_run"] == name]
        code = f.manifest.get("code") or {}
        diffs = [{"file": p.name, "sha256": sha256_file(p)} for p in sorted(f.dir.glob("code_diff_*.patch"))]
        plan = f.manifest.get("plan") or {}
        runs.append({
            "run": name, "run_number": numbers[name], "started": f.manifest.get("created"),
            "harness_commit": code.get("commit"), "harness_dirty": code.get("dirty"), "code_diffs": diffs,
            **meta_by_run[name],
            "games_planned": plan.get("games"), "messages_planned": plan.get("encodings"),
            "games_ended": len(mine), "games_counted": sum(x["counted"] for x in mine),
            "messages_written_here": len(mm),
            "by_outcome": dict(sorted(Counter(x["outcome"] for x in mine).items())),
            "arms": dict(sorted(Counter(x["arm"] for x in mine).items())),
            "max_tokens_by_model": f.config.get("max_tokens_by_model"),
            "provider_pins": {k: (v or {}).get("only") for k, v in sorted((f.config.get("provider_pins") or {}).items())},
            "evaluator_max_tokens": f.config.get("evaluator_max_tokens"),
            "cost_usd_rows": round(sum((x["decoder_cost_usd"] or 0) + (x["judge_cost_usd"] or 0) for x in mine)
                                   + sum(x["encoder_cost_usd"] or 0 for x in mm), 4),
            "cost_usd_all_calls": f.own_cost,
            "last_call_at": newest.get(name),
            "last_go_ended": not f.playing,
        })
    return readings, sorted(messages.values(), key=lambda x: x["encoding_id"]), {"runs": runs}, problems


def code_difference(folders: dict[str, Folder]) -> dict:
    shas = {}
    for f in folders.values():
        for p in sorted(f.dir.glob("code_diff_*.patch")):
            shas.setdefault(sha256_file(p), p)
    if len(shas) != 1:
        return {"distinct": len(shas), "sha256": sorted(shas), "text": None}
    sha, p = next(iter(shas.items()))
    text = p.read_text(encoding="utf-8")
    if "/Users/" in text or re.search(r"sk-[A-Za-z0-9_-]{20,}", text):
        raise SystemExit("the harness code difference names a local path or a key; not written")
    return {"distinct": 1, "sha256": sha, "bytes": p.stat().st_size, "text": text}


# ------------------------------------------------------------------------------------------------------ README
def partial_line(runs: dict) -> str:
    """The run folders that had not played every planned game when this was built, with their counts then."""
    part = [x for x in runs["runs"] if (x["games_planned"] or 0) > x["games_ended"]]
    if not part:
        return "- **Every run folder had ended** when this was built, and every planned game reached an end."
    out = []
    for x in part:
        left = x["games_planned"] - x["games_ended"]
        if not x["last_go_ended"]:
            out.append(f"`{x['run']}` was still playing when this was built: {x['games_ended']:,} of its {x['games_planned']:,} planned "
                       f"games had ended ({x['by_outcome'].get('played', 0):,} graded; the newest of their calls {x['last_call_at']}); the other "
                       f"{left:,} are not in this release")
        else:
            out.append(f"`{x['run']}` ended with {left:,} of its {x['games_planned']:,} planned games without an end (a call that failed "
                       "and was not tried again)")
    return "- **Not every planned game is here.** " + "; ".join(out) + ". The rating uses what is here."


def table(header, rows) -> list[str]:
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return out


def n(x) -> str:
    return f"{x:,}"


def readme(readings, messages, runs, length: bool) -> str:
    arms = sorted({x["arm"] for x in readings})
    unknown = [a for a in arms if a not in ARMS]
    if unknown:
        raise SystemExit(f"arms without a description in tools/build_balanced_study.py: {unknown}")
    by_arm = []
    for a in arms:
        x = [r for r in readings if r["arm"] == a]
        by_arm.append([f"`{a}`", ARMS[a], n(sum(1 for m in messages if m["arm"] == a)), n(len(x)),
                       n(sum(r["message_source"] == "recorded" for r in x)), n(sum(r["outcome"] == "played" for r in x)),
                       n(sum(r["counted"] and r["outcome"] == "played" for r in x)),
                       len({r["encoder_model"] for r in x}), len({r["decoder_model"] for r in x})])
    outc = Counter(r["outcome"] + (f" ({r['cut_role']}'s reply, {r['cut_limit']})" if r["outcome"] == "cut" else "") for r in readings)
    crit = Counter()
    for r in readings:
        for k in (r["check_critical"] or "").split(", "):
            if k:
                crit[k] += 1
    played = [r for r in readings if r["outcome"] == "played"]
    graded_counted = [r for r in played if r["counted"]]
    readers = Counter(r["decoder_model"] for r in graded_counted)
    top3 = readers.most_common(3)
    planned = sum(x["games_planned"] or 0 for x in runs["runs"])
    cost = sum(x["cost_usd_all_calls"] for x in runs["runs"])
    refusals = Counter(r["decoder_model"] for r in readings if r["outcome"] == "decoder_refused")
    wref = Counter(m["encoder_model"] for m in messages if m["encoder_outcome"] == "refused")
    L = []
    if not length:
        L += ["# The balanced games of 2 December 2026", "",
              "Written by `tools/build_balanced_study.py` from the run folders; do not edit. The rating that uses these games is",
              "`data/analysis/robust/ratings.csv` (`tools/robust_ratings.py`).", "",
              "## What was played", "",
              f"{n(len(readings))} games that reached an end, of {n(planned)} planned in {len(runs['runs'])} run folders: "
              f"{n(sum(r['message_source'] == 'recorded' for r in readings))} new readings of November messages "
              f"(`message_source` `recorded`, joined to `data/benchmark/encodings.jsonl.gz` by `encoding_id`) and "
              f"{n(sum(r['message_source'] == 'new' for r in readings))} readings of {n(len(messages))} messages written that day "
              f"(`encodings.jsonl.gz`). {n(len(played))} were graded; {n(len(graded_counted))} graded games count. "
              f"{len({r['decoder_model'] for r in readings} | {r['encoder_model'] for r in readings})} models, among them "
              "Gemini 4 Neon (`google/gemini-4-neon`), the 30th. Dollars stated by the providers for the calls these folders made: "
              f"{cost:,.2f}.", "",
              "The games were chosen, not sampled, except in the arm `random`: each arm fills a gap of the November games "
              "(models never read by a common reader, cells with no valid message, settings above high, a model new to the "
              "benchmark). Four fixed readers read most messages: GPT-6.1 Terra at low and at high, Claude Sonnet 5.5 at low "
              "and Gemini 4 Hydrogen at low (Claude Sonnet 5.5 at high and Grok 4.6 at low stand in when the writer is one of "
              f"them). Graded and counted readings by the three most frequent reader models: "
              + ", ".join(f"{m.split('/')[1]} {n(c)}" for m, c in top3)
              + f", together {n(sum(c for _, c in top3))} of {n(len(graded_counted))}.", "",
              "## The design by arm", ""]
    else:
        writers = sorted({r["encoder_model"] for r in readings})
        efforts = sorted({r["encoder_effort"] for r in readings}, key=["low", "medium", "high", "xhigh", "max"].index)
        rdr = defaultdict(list)
        for m_, e_ in sorted({(r["decoder_model"], r["decoder_effort"]) for r in readings}):
            rdr[m_].append(e_)
        hosts = Counter(m["encoder_host"] for m in messages)
        caps = sorted({r["decoder_token_cap"] for r in readings if r["decoder_token_cap"]} | {m["encoder_token_cap"] for m in messages if m["encoder_token_cap"]})
        L += ["# Fixed-length writing, 1 December 2026", "",
              "Written by `tools/build_balanced_study.py` from the run folders; do not edit. **No rating uses these games.**", "",
              "Four OpenAI models (" + ", ".join(f"`{w_}`" for w_ in writers) + "), at " + " and ".join(efforts)
              + " effort, wrote at a fixed length: told to write 150 to 200 words (`fair62-len200-20261201`) or 600 to 800 words "
              "(`fair62-len800-20261201`), aiming for the upper number and counting before submitting (`length_rule` "
              "`count-target-range-v5`; the benchmark's rule is \"at most N words, longer is better\"). The aim was to compare "
              "them at equal length, since the GPT-6.2 models write much shorter messages in the benchmark. Readers: "
              + "; ".join(f"`{m_}` at {' and '.join(v)}" for m_, v in rdr.items()) + ". The requests did not pin hosts "
              f"(the writers' calls were served by {', '.join(f'{h} ({c})' for h, c in hosts.most_common())}; the readers' by "
              f"whichever host answered) and kept a common token ceiling ({', '.join(n(c) for c in caps)}). Another prompt makes "
              "these games another condition: they are left out of every rating.", "",
              f"{n(len(readings))} games that reached an end, of {n(planned)} planned; the other "
              f"{n(planned - len(readings))} were never played (no writer call was made for them). {n(len(messages))} messages.",
              "", "## The design", ""]
    L += table(["arm", "what", "messages written", "readings", "of recorded messages", "graded", "graded and counted", "writer models", "reader models"], by_arm)
    L += ["", "Outcomes: " + ", ".join(f"{k} {n(v)}" for k, v in sorted(outc.items())) + ".", ""]
    if not length:
        L += ["## The request rules", "",
              "- **Host.** Every call carried `provider: {\"only\": [pin], \"allow_fallbacks\": false, \"require_parameters\": true}`, "
              "one pin per model (`runs.json`, `provider_pins`): the developer's own endpoint, or Claude Platform on AWS for the "
              "eight Claude models whose November calls it had served, the judge among them. A host that cannot apply a setting "
              "refuses the request; the harness does not try again without it.",
              "- **Setting.** `reasoning: {\"effort\": ...}` was sent with every call, as planned, and never dropped.",
              "- **Limit.** No common ceiling: `max_tokens` is the model's own largest output at its pinned host, or 256,000 "
              "where that is larger (`runs.json`, `max_tokens_by_model`). A reply that ended there is `cut`, with "
              "`cut_limit` `own limit` or `guard`: missing, never a grade.",
              "- **Prompts and judge.** The benchmark's final prompts, unchanged; the judge is Claude Opus 5.5 at high with "
              "`max_tokens` 6,000, as in every November run.",
              "- **Harness.** The research harness at the commit in `runs.json` with one uncommitted difference, identical in "
              "every folder and kept in `runs.json` (`harness_code_difference`): one host per model, each model's own limit, "
              "messages written that no game reads, and the roster with Gemini 4 Neon.", ""]
    L += ["## What does not count, and why", "",
          "Every game that reached an end is a row; none is dropped. `counted` is false when a check of the import that bears "
          "on the rules failed (`check_critical`); `check` lists every failed check, critical or not, and `check_detail` "
          "what was found.", ""]
    if crit:
        L += table(["critical check", "games", "what it means"],
                   [[f"`{k}`", n(v), {"several_answers": "another answer, different from the graded one, stands after it in the reply",
                                      "text_after_answer": "text follows the answer that was read (a correction in words, or a reply that runs on)",
                                      "earlier_answer": "another answer stands before the one read",
                                      "recorded_not_counted": "the November message read is one the release does not count",
                                      "limit_differs": "the limit sent is not the rule's", "effort_not_sent": "the setting was not sent",
                                      "host_other": "another host served the call", "host_pin_not_sent": "the pin was not sent"}.get(k, "see ingest.py")]
                    for k, v in sorted(crit.items())])
    else:
        L += ["No game failed a critical check."]
    L += ["", f"Not graded, and so missing for a rating: refusals (readers {n(sum(refusals.values()))}, most by "
          + ", ".join(f"{m.split('/')[1]} {c}" for m, c in refusals.most_common(3))
          + f"; writers {n(sum(wref.values()))} messages), replies cut at "
          + ("a token limit" if length else "the model's own limit or the guard") + ", unreadable replies and empty messages (outcomes above).", ""]
    L += ["## Known limits", ""]
    if not length:
        L += ["- **Chosen, not sampled.** Apart from `random`, which games were played was decided from the November ratings and "
              "the gaps of the November design; the fixed readers read most messages, so a rating built on these games leans on "
              "three reader models. `p_inclusion` is recorded for `random` only and is not used as a weight.",
              "- **Re-reading.** Most readings are of November messages read again; a message read by many readers counts as one "
              "message in the robust rating (`data/analysis/robust/README.md`), not once per reading.",
              partial_line(runs),
              "- **One judge**, as in November. **Refusals** are concentrated in Anthropic readers and in some writers.",
              "- **Hosts.** Pinning removes the November mixture of hosts but ties each model to one host's behaviour.", ""]
    else:
        L += ["- Not the benchmark's prompt; hosts not pinned; the November ceiling. Four writers only.", ""]
    L += ["## Files", "",
          "| File | What |", "|---|---|",
          "| `readings.jsonl.gz` | one row per game that reached an end |",
          "| `encodings.jsonl.gz` | one row per message written in these runs that a game names |",
          "| `runs.json` | the run folders, their files' sha256, counts, dollars, pins, limits and the harness code difference |",
          "", "Columns: `data/README.md`.", "",
          "Rebuild: `python3 -B tools/build_balanced_study.py --runs <research tree>/harness/runs --panel <research tree>/studies-panel "
          "--ingest <folder of ingest.py with its reference/ tables>`.", ""]
    return "\n".join(L)


# ------------------------------------------------------------------------------------------------------ main
def numbers_from(path: Path, default: dict) -> dict:
    if path.exists():
        return {r["run"]: r["run_number"] for r in json.loads(path.read_text(encoding="utf-8"))["runs"]}
    return dict(default)


def build(rows: list[dict], folders: dict[str, Folder], panel: Path, numbers: dict, out: Path, length: bool) -> dict:
    readings, messages, runs, problems = export(rows, folders, panel, numbers)
    for p in problems[:20]:
        print("PROBLEM " + p)
    if problems:
        raise SystemExit(f"{len(problems)} disagreements between the run folders and the import; nothing written")
    blob = json.dumps(readings + messages)
    if "/Users/" in blob or re.search(r"\bgen-[0-9]{9,}-[A-Za-z0-9]{12,}\b", blob):
        raise SystemExit("a local path or a raw response id would be written; nothing written")
    out.mkdir(parents=True, exist_ok=True)
    nr = write_gz_jsonl(out / "readings.jsonl.gz", readings)
    nm = write_gz_jsonl(out / "encodings.jsonl.gz", messages)
    runs_doc = {
        "what": ("The run folders of the fixed-length study of 1 December 2026" if length else
                 "The run folders of the balanced games of 2 December 2026") + ", as tools/build_balanced_study.py read them",
        "built_by": "tools/build_balanced_study.py",
        "counts": {"games_ended": nr, "messages_written": nm, "games_counted": sum(r["counted"] for r in readings),
                   "graded": sum(r["outcome"] == "played" for r in readings),
                   "graded_counted": sum(r["outcome"] == "played" and r["counted"] for r in readings)},
        "harness_code_difference": code_difference(folders),
        "runs": runs["runs"],
    }
    (out / "runs.json").write_text(json.dumps(runs_doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (out / "README.md").write_text(readme(readings, messages, runs_doc, length), encoding="utf-8")
    shown = out.relative_to(ROOT) if out.resolve().is_relative_to(ROOT) else out
    print(f"{shown}: {nr:,} readings, {nm:,} messages, {len(runs['runs'])} run folders")
    return runs_doc


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", type=Path, required=True, help="the harness's runs/ folder")
    ap.add_argument("--panel", type=Path, required=True, help="the study's folder: plans, games files, blocks/")
    ap.add_argument("--ingest", type=Path, help="the folder of ingest.py (with reference/); runs it on the folders")
    ap.add_argument("--rows", type=Path, help="ingest.py's output for the panel folders (instead of --ingest)")
    ap.add_argument("--length-rows", type=Path, help="ingest.py's output for the two fixed-length folders (instead of --ingest)")
    ap.add_argument("--first-numbers", type=Path, help="run_numbers.json of an earlier import, used when runs.json does not exist yet")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    if not args.ingest and not (args.rows and args.length_rows):
        ap.error("give --ingest, or --rows and --length-rows")
    runs_dir = args.runs.expanduser()
    panel_folders = sorted(p for p in runs_dir.iterdir() if p.is_dir() and PANEL_RUN.match(p.name))
    length_folders = [runs_dir / name for name in LENGTH_RUNS]
    first = {}
    if args.first_numbers and args.first_numbers.exists():
        first = json.loads(args.first_numbers.read_text(encoding="utf-8"))["runs"]
    numbers = numbers_from(args.out / "runs.json", first)
    for p in panel_folders:                                   # a folder new since the last build gets the next number
        if p.name not in numbers:
            numbers[p.name] = max(numbers.values(), default=0) + 1
    lnumbers = numbers_from(args.out / LENGTH_DIR / "runs.json", LENGTH_NUMBERS)
    with tempfile.TemporaryDirectory() as tmp:
        if args.ingest:
            rows_path = run_ingest(args.ingest, panel_folders, {k: v for k, v in numbers.items() if (runs_dir / k) in panel_folders},
                                   Path(tmp) / "panel")
            lrows_path = run_ingest(args.ingest, length_folders, lnumbers, Path(tmp) / "length")
        else:
            rows_path, lrows_path = args.rows, args.length_rows
        rows, lrows = read_rows(rows_path), read_rows(lrows_path)
    folders = {p.name: Folder(p) for p in panel_folders}
    seen = {r["source_run"] for r in rows}
    if seen - set(folders):
        raise SystemExit(f"rows name run folders that are not panel folders here: {sorted(seen - set(folders))}")
    numbers = {k: v for k, v in numbers.items() if k in folders}
    build(rows, folders, args.panel, numbers, args.out, length=False)
    lfolders = {p.name: Folder(p) for p in length_folders}
    build(lrows, lfolders, args.panel, lnumbers, args.out / LENGTH_DIR, length=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
