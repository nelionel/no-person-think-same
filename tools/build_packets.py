#!/usr/bin/env python3
"""Build one self-contained review packet per evaluation: evals/<id>/packet.md.

A packet is a single file a reviewer can paste into a chat model that cannot run code. It holds the
evaluation's README, the output of its check script, a fixed sample of the underlying rows (drawn with a
seed, never chosen by hand), and the known issues that bear on it. A packet is 20,000 to 85,000 characters.

    python3 -B tools/build_packets.py            # write every packet
    python3 -B tools/build_packets.py --check    # fail if a packet on disk is stale
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import random
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = 20261130
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_issues  # noqa: E402  (the audit findings joined with what was done about each)

ISSUES = build_issues.load()[0]
REVIEW_PROMPT = """You are reviewing one evaluation from a research repository about language models communicating
through tiny vocabularies. Below are the claim, the design, the numbers, a sample of the data rows and the authors' own
list of known issues. Find the strongest reason the claim is wrong, overstated, or explained by something
other than what the authors say. Work from the rows, not from the summary. For each objection: quote the
rows or the design detail it rests on, say what result would settle it, and say whether the known issues
already cover it. If after a real attempt you find nothing, say what you checked."""

# which first-draft claim codes and which audits bear on each evaluation
RELEVANT = {
    "cross-developer": {"claims": {"C1", "C7"}, "audits": {"01-decoder-inputs", "04-scoring", "11-gpt62-ratings"}},
    "erasure": {"claims": {"C2"}, "audits": {"03-erasure"}},
    "same-developer": {"claims": {"C7"}, "audits": {"11-gpt62-ratings", "12-global-ratings"}},
    "no-reasoning": {"claims": {"C11", "C10"}, "audits": {"07-reasoning"}},
    "narrow-channel": {"claims": {"C3", "C4", "C5", "C6"}, "audits": {"06-short-encodings"}},
    "strings": {"claims": {"C13"}, "audits": {"02-encoding-schemes"}},
    "game": {"claims": {"C1", "C13"}, "audits": {"01-decoder-inputs", "04-scoring", "13-prompts-and-requests"}},
    "ratings": {"claims": {"C7", "C8", "C9", "C10"}, "audits": {"11-gpt62-ratings", "12-global-ratings", "13-prompts-and-requests", "14-robust-ratings"}},
    "effort": {"claims": {"C7", "C10"}, "audits": {"12-global-ratings"}},
    "other-studies": {"claims": {"C12", "C14", "C15"}, "audits": {"08-multimedia", "09-other-masking"}},
    "humans": {"claims": set(), "audits": {"10-references"}},
}


def run_check(folder: Path) -> str:
    check = folder / "check.py"
    if not check.exists():
        return "(this evaluation has no check script)"
    out = []
    for args in (["--print"], []):
        p = subprocess.run([sys.executable, "-B", str(check), *args], cwd=ROOT, capture_output=True, text=True, timeout=900)
        text = (p.stdout or p.stderr).strip()
        if args == ["--print"] and len(text) > 14000:
            text = text[:14000] + "\n[... output cut for length; run the script for all of it]"
        out.append(f"$ python3 -B {check.relative_to(ROOT)} {' '.join(args)}".rstrip() + "\n" + text)
    return "\n\n".join(out)


PST_NOTE = ("PST-Elo, in these findings, is the first draft's combined rating, sqrt(writer × reader); since A12-F12 "
            "the combined rating is PELO, the mean (writer + reader) / 2.")


def issues_for(eid: str) -> str:
    """The audit findings that bear on this evaluation, most severe first, with what was done about each."""
    rel = RELEVANT.get(eid, {"claims": set(), "audits": set()})
    rows = [x for x in ISSUES if x["severity"] != "clean" and (x["audit"] in rel["audits"] or set(x["affects"]) & rel["claims"])]
    order = {"critical": 0, "major": 1, "minor": 2, "note": 3}
    rows.sort(key=lambda x: (order.get(x["severity"], 9), x["id"]))
    if not rows:
        return "No issue recorded against this evaluation."
    lines = []
    for x in rows:
        what = x["what"] if len(x["what"]) <= 700 else x["what"][:700].rsplit(" ", 1)[0] + " [...]"
        done = f" What was done: {x['action']}" if x["action"] else ""
        lines.append(f"- **{x['id']}** ({x['severity']}; {x['status']}) {x['title']}. {what}{done}")
    return "\n".join(lines)


def cut(s: str | None, k: int) -> str:
    s = (s or "").replace("\n", " ").strip()
    return s if len(s) <= k else s[:k].rsplit(" ", 1)[0] + " [...]"


def sample_benchmark(filter_fn, k: int, note: str) -> str:
    with (ROOT / "data/benchmark/games.csv").open(encoding="utf-8", newline="") as f:
        games = [g for g in csv.DictReader(f) if filter_fn(g)]
    games.sort(key=lambda g: int(g["game_id"]))
    pick = random.Random(SEED).sample(games, min(k, len(games)))
    eids = {int(g["encoding_id"]) for g in pick}
    gids = {int(g["game_id"]) for g in pick}
    enc, rd = {}, {}
    with gzip.open(ROOT / "data/benchmark/encodings.jsonl.gz", "rt", encoding="utf-8") as f:
        for line in f:
            e = json.loads(line)
            if e["encoding_id"] in eids:
                enc[e["encoding_id"]] = e
    with gzip.open(ROOT / "data/benchmark/readings.jsonl.gz", "rt", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if r["game_id"] in gids:
                rd[r["game_id"]] = r
    targets = {q["id"]: q["target"] for q in json.loads((ROOT / "data/benchmark/questions.json").read_text(encoding="utf-8"))}
    out = [f"{note} Drawn with seed {SEED} from {len(games):,} rows, without regard to grade.", ""]
    for g in pick:
        e, r = enc[int(g["encoding_id"])], rd[int(g["game_id"])]
        out += [f"**game {g['game_id']}** | target [{g['question_id']}]: {targets[g['question_id']]} | {g['vocabulary']} | "
                f"writer {g['encoder_model']} ({g['encoder_effort']}) -> reader {g['decoder_model']} ({g['decoder_effort']}) | {g['relation']}",
                f"- message as delivered ({e['clue_words']} words): {cut(e['clue_delivered'], 900)}",
                f"- outcome: {g['outcome']}; guess: {cut(g['guess'], 300)}; grade: {g['score'] or 'none'} ({g['grading'] or 'not graded'})",
                f"- reader's explanation: {cut(r.get('explanation'), 500)}", ""]
    return "\n".join(out)


def sample_rows(path: Path, k: int, fields: list[str], note: str, filter_fn=None, widths: dict | None = None) -> str:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if filter_fn:
        rows = [r for r in rows if filter_fn(r)]
    pick = rows if k >= len(rows) else random.Random(SEED).sample(rows, k)
    widths = widths or {}
    out = [f"{note} {'All' if k >= len(rows) else f'Drawn with seed {SEED} from'} {len(rows):,} rows.", "",
           "| " + " | ".join(fields) + " |", "|" + "---|" * len(fields)]
    for r in pick:
        out.append("| " + " | ".join(cut(str(r.get(f, "")), widths.get(f, 160)).replace("|", "/") for f in fields) + " |")
    return "\n".join(out)


def data_section(eid: str) -> str:
    grids = {s["id"]: set(s["source_runs"]) for s in json.loads((ROOT / "data/benchmark/rating_sets.json").read_text(encoding="utf-8"))}
    if eid == "cross-developer":
        return sample_benchmark(lambda g: g["source_run"] in grids["high"] and g["relation"] == "cross_developer"
                                and g["vocabulary"] == "person-do-thing", 14,
                                "Fourteen assignments from the high-effort grid, cross-developer, 33-word list.")
    if eid == "same-developer":
        return sample_benchmark(lambda g: g["source_run"] in grids["low"] and g["relation"] == "same_developer", 8,
                                "Eight same-developer assignments from the low-effort grid.")
    if eid == "strings":
        return sample_benchmark(lambda g: g["question_id"] == "H2" and g["outcome"] == "played" and g["score"] == "3.0", 6,
                                "Six exact recoveries of the 16-digit target (every one of them is a digit code).")
    if eid == "erasure":
        p = ROOT / "data/studies/erasure/reads.jsonl"
        a = sample_rows(p, 10**6, ["clue_id", "arm", "guess", "faithful", "faithful_blind_judge_a", "faithful_blind_judge_b"],
                        "Every reading of an intact message (72) and of the earlier intact readings left out (36).",
                        lambda r: r["mask_level"] == 0, {"guess": 150})
        b = sample_rows(p, 40, ["clue_id", "clue_delivered", "guess", "faithful"], "Forty of the 180 readings of fully erased messages.",
                        lambda r: r["mask_level"] == 100, {"clue_delivered": 160, "guess": 110})
        c = sample_rows(p, 24, ["clue_id", "mask_level", "clue_delivered", "guess", "faithful"],
                        "Twenty-four readings at 50% and 60% erasure.", lambda r: r["mask_level"] in (50, 60),
                        {"clue_delivered": 330, "guess": 130})
        return a + "\n\n" + b + "\n\n" + c
    if eid == "narrow-channel":
        p = ROOT / "data/studies/vocabulary-and-length/readings.jsonl"
        a = sample_rows(p, 10**6, ["vocabulary", "target", "clue_delivered", "guess", "score"],
                        "Every ten-word message read by Gemini 4 Carbon (76 readings).",
                        lambda r: r["word_budget"] == 10 and r["decoder_model"] == "google/gemini-4-carbon" and not r["reading_added_later"],
                        {"clue_delivered": 150, "guess": 90, "target": 60})
        return a
    if eid == "no-reasoning":
        p = ROOT / "data/studies/no-reasoning/kimi.jsonl"
        return sample_rows(p, 10**6, ["question_id", "target", "encoder_model", "clue_words", "peer_mean_score", "decoder_reasoning_tokens", "guess", "score"],
                           "All 45 readings by Kimi K3.1 Pro with reasoning disabled.", None, {"guess": 110, "target": 70})
    return "(no row sample for this evaluation: see its README for the files)"


def build(eid: str) -> str:
    folder = ROOT / "evals" / eid
    parts = [f"# Review packet: {eid}", "",
             "One self-contained file for reviewing this evaluation without running code. Built by",
             "`tools/build_packets.py`; do not edit. Repository: https://github.com/nelionel/no-person-think-same", "",
             "## A prompt you can use", "", "```text", REVIEW_PROMPT, "```", "",
             "## The evaluation", "", (folder / "README.md").read_text(encoding="utf-8").strip(), "",
             "## Output of the check script", "", "```text", run_check(folder), "```", "",
             "## Data rows", "", data_section(eid), "",
             "## Known issues that bear on this evaluation", "",
             *([PST_NOTE, ""] if "PST-Elo" in issues_for(eid) else []), issues_for(eid), ""]
    return "\n".join(parts)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    stale = []
    for folder in sorted((ROOT / "evals").iterdir()):
        if not (folder / "README.md").exists():
            continue
        text = build(folder.name)
        target = folder / "packet.md"
        if args.check:
            if not target.exists() or target.read_text(encoding="utf-8") != text:
                stale.append(str(target.relative_to(ROOT)))
        else:
            target.write_text(text, encoding="utf-8")
            print(f"{target.relative_to(ROOT)}: {len(text):,} characters")
    if stale:
        print("STALE: " + ", ".join(stale))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
