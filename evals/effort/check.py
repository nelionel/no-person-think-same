#!/usr/bin/env python3
"""Check the design-based effort contrasts with an INDEPENDENT implementation, and the published files against it.

This script does not import tools/effort_matched.py. It reads data/benchmark/games.csv itself, forms the pairs
of the two primary matched panels from the design's definition, and compares:

  1. the number of pairs per panel and level pair, and that no unit has two readings at one level;
  2. for every level against low and every adjacent step: the per-model and pooled means of the graded,
     delivered and completion differences with their numbers of models, pairs and problems, against
     data/analysis/global/effort_effects.json (design_based) and against expected.json (frozen);
  3. every row of data/analysis/global/matched_pairs.csv for the two panels (outcomes, scores and the three
     differences);
  4. the crossed writer x reader effort interaction (matched-factorial quartets, graded) against both.

Definitions (as in tools/effort_matched.py): read panel = matched-read-20261117, unit = (reader model, message),
varied player = the reader; write panel = matched-write-20261117, unit = (writer model, target, vocabulary,
reference reader), varied player = the writer. graded = both readings graded; delivered = a failure of the varied
player (refusal, token ceiling, unreadable reply) scores 0 and pairs where the fixed player failed are left out;
completion = difference in the varied player's own completion, every pair.

    python3 -B evals/effort/check.py                    # a few seconds
    python3 -B evals/effort/check.py --data DIR         # on another copy of data/benchmark/ (e.g. a corrupted one)
    python3 -B evals/effort/check.py --write-expected   # freeze expected.json (done once, at publication)

Exit code 1 on any mismatch. Standard library plus numpy.
"""
import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
LEVELS = ["low", "medium", "high", "xhigh", "max"]
WFAIL = {"encoder_refused", "encoder_out_of_tokens"}
RFAIL = {"decoder_refused", "decoder_out_of_tokens", "decoder_unreadable"}
TOL = 1e-4


def pairs_of(rows):
    out = {"read": [], "write": []}
    units = {"read": defaultdict(dict), "write": defaultdict(dict)}
    dup = 0
    for r in rows:
        if r["source_run"] == "matched-read-20261117":
            u, lev = (r["decoder_model"], r["encoding_id"]), r["decoder_effort"]
            dup += lev in units["read"][u]
            units["read"][u][lev] = r
        elif r["source_run"] == "matched-write-20261117":
            u, lev = (r["encoder_model"], r["question_id"], r["vocabulary"], r["decoder_model"]), r["encoder_effort"]
            dup += lev in units["write"][u]
            units["write"][u][lev] = r
    for panel in ("read", "write"):
        varied, fixed = (RFAIL, WFAIL) if panel == "read" else (WFAIL, RFAIL)
        for u, by in units[panel].items():
            levs = [l for l in LEVELS if l in by]
            for i in range(len(levs)):
                for j in range(i + 1, len(levs)):
                    a, b = by[levs[i]], by[levs[j]]
                    g = float(b["score"]) - float(a["score"]) if a["outcome"] == b["outcome"] == "played" else None
                    comp = float((b["outcome"] not in varied) - (a["outcome"] not in varied))
                    fixed_failed = a["outcome"] in fixed or b["outcome"] in fixed
                    dl = None
                    if not fixed_failed:
                        da = float(a["score"]) if a["outcome"] == "played" else 0.0
                        db = float(b["score"]) if b["outcome"] == "played" else 0.0
                        dl = db - da
                    out[panel].append({"model": u[0], "q": a["question_id"], "lo": levs[i], "hi": levs[j],
                                       "lo_game": a["game_id"], "hi_game": b["game_id"], "graded": g,
                                       "delivered": dl, "completion": comp})
    return out, dup


def contrast(pairs, measure):
    vals = [(p["model"], p["q"], p[measure]) for p in pairs if p[measure] is not None]
    if not vals:
        return None
    by = defaultdict(list)
    for m, _, v in vals:
        by[m].append(v)
    return {"per_model": round(float(np.mean([np.mean(v) for v in by.values()])), 4),
            "pooled": round(float(np.mean([v for _, _, v in vals])), 4),
            "models": len(by), "pairs": len(vals), "problems": len({q for _, q, _ in vals})}


def factorial(rows):
    low = {}
    high = {}
    for r in rows:
        key = (r["encoder_model"], r["question_id"], r["vocabulary"], r["decoder_model"], r["encoder_effort"])
        if r["source_run"] == "matched-write-20261117" and r["decoder_effort"] == "low":
            low[key] = r
        elif r["source_run"] in ("matched-factorial-a-20261117", "matched-factorial-b-20261117"):
            high[key] = r
    vals = defaultdict(list)
    for (m, q, v, rd, we), r in high.items():
        if we != "low":
            continue
        cells = [low.get((m, q, v, rd, "low")), low.get((m, q, v, rd, "high")), high.get((m, q, v, rd, "low")),
                 high.get((m, q, v, rd, "high"))]
        if any(c is None or c["outcome"] != "played" for c in cells):
            continue
        s = [float(c["score"]) for c in cells]
        vals[m].append((s[3] - s[2]) - (s[1] - s[0]))
    return {"quartets": sum(len(v) for v in vals.values()), "writer_models": len(vals),
            "interaction_per_writer_model": round(float(np.mean([np.mean(v) for v in vals.values()])), 4)}


def compute(bench: Path):
    with (bench / "games.csv").open(encoding="utf-8", newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r["vocabulary"] != "bear-eat-fish"]
    pairs, dup = pairs_of(rows)
    res = {"duplicate_readings_in_a_unit": dup, "pairs": {p: len(v) for p, v in pairs.items()}, "contrasts": {}}
    for panel in ("read", "write"):
        combos = [("low", l) for l in LEVELS[1:]] + [("medium", "high"), ("high", "xhigh"), ("xhigh", "max"), ("high", "max")]
        for lo, hi in combos:
            sel = [p for p in pairs[panel] if p["lo"] == lo and p["hi"] == hi]
            if sel:
                res["contrasts"][f"{panel}|{hi}-{lo}"] = {m: contrast(sel, m) for m in ("graded", "delivered", "completion")}
    res["factorial_graded"] = factorial(rows)
    return res, pairs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=ROOT / "data" / "benchmark")
    ap.add_argument("--write-expected", action="store_true")
    ap.add_argument("--published", type=Path, default=ROOT / "data" / "analysis" / "global",
                    help="the published outputs to check (default data/analysis/global)")
    args = ap.parse_args()
    got, pairs = compute(args.data)
    if args.write_expected:
        (HERE / "expected.json").write_text(json.dumps(got, indent=1) + "\n", encoding="utf-8")
        print("wrote", HERE / "expected.json")
        return 0
    want = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))
    pub = args.published
    eff = json.loads((pub / "effort_effects.json").read_text(encoding="utf-8"))["design_based"]
    published = {f"{c['panel']}|{c['contrast']}": c for c in eff["contrasts"] if c["panel"] in ("read", "write")}
    bad, n = [], 0

    def cmp(name, a, b, tol=TOL):
        nonlocal n
        n += 1
        if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
            if abs(a - b) > tol:
                bad.append(f"MISMATCH {name}: expected {b}, got {a}")
        elif a != b:
            bad.append(f"MISMATCH {name}: expected {b}, got {a}")

    cmp("duplicate readings", got["duplicate_readings_in_a_unit"], 0, 0)
    for p, v in want["pairs"].items():
        cmp(f"expected.pairs {p}", got["pairs"][p], v, 0)
    for key, blk in want["contrasts"].items():
        for m, b in blk.items():
            for k, v in (b or {}).items():
                cmp(f"expected.{key}.{m}.{k}", (got["contrasts"].get(key, {}).get(m) or {}).get(k), v)
    for key, blk in got["contrasts"].items():
        pc = published.get(key)
        if pc is None:
            bad.append(f"MISMATCH effort_effects.json lacks {key}")
            n += 1
            continue
        for m, b in blk.items():
            for k, v in (b or {}).items():
                cmp(f"effort_effects.json {key}.{m}.{k}", pc[m].get(k), v)
    for k, v in want["factorial_graded"].items():
        cmp(f"expected.factorial.{k}", got["factorial_graded"][k], v)
    fac = eff["factorial"]["graded"]
    cmp("effort_effects.json factorial quartets", fac["quartets"], got["factorial_graded"]["quartets"], 0)
    cmp("effort_effects.json factorial interaction", fac["interaction_per_writer_model"],
        got["factorial_graded"]["interaction_per_writer_model"])
    # every pair of the two primary panels in matched_pairs.csv
    with (pub / "matched_pairs.csv").open(encoding="utf-8", newline="") as fh:
        rows = {(r["panel"], r["lo_game_id"], r["hi_game_id"]): r for r in csv.DictReader(fh) if r["panel"] in ("read", "write")}
    mine = {(panel, p["lo_game"], p["hi_game"]): p for panel in ("read", "write") for p in pairs[panel]}
    cmp("matched_pairs.csv pair count (read+write)", len(rows), len(mine), 0)
    for key, p in mine.items():
        r = rows.get(key)
        n += 1
        if r is None:
            bad.append(f"MISMATCH matched_pairs.csv lacks {key}")
            continue
        for meas, col in (("graded", "graded_diff"), ("delivered", "delivered_diff"), ("completion", "completion_diff")):
            a, b = p[meas], (None if r[col] == "" else float(r[col]))
            if (a is None) != (b is None) or (a is not None and abs(a - b) > 1e-9):
                bad.append(f"MISMATCH matched_pairs.csv {key} {col}: published {r[col]}, recomputed {a}")
    for line in bad[:60]:
        print(line)
    if len(bad) > 60:
        print(f"... and {len(bad) - 60} more")
    print(f"effort: {n - len(bad)} of {n} comparisons agree (independent pair construction)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
