#!/usr/bin/env python3
"""Draw games at random, so that not every example a reader sees was chosen by hand.

Population: the high-effort fixed grid, writer and reader from different developers, the 33-word list,
false statements and nested statements (families D and F), graded readings. A fixed seed draws N games
without regard to their grade. The script writes data/analysis/random_sample.json; every game in it can be
read in full with `python3 -B tools/browse.py --game N`.

    python3 -B tools/paper_samples.py            # write
    python3 -B tools/paper_samples.py --check    # fail if the file on disk is stale
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "data" / "benchmark"
OUT = ROOT / "data" / "analysis" / "random_sample.json"
SEED = 20261130
N = 8


def build() -> str:
    with (BENCH / "games.csv").open(encoding="utf-8", newline="") as f:
        games = list(csv.DictReader(f))
    runs = set(next(s for s in json.loads((BENCH / "rating_sets.json").read_text(encoding="utf-8")) if s["id"] == "high")["source_runs"])
    pop = [g for g in games if g["source_run"] in runs and g["relation"] == "cross_developer"
           and g["vocabulary"] == "person-do-thing" and g["family"] in ("D", "F") and g["outcome"] == "played"]
    pop.sort(key=lambda g: int(g["game_id"]))
    picked = random.Random(SEED).sample(pop, N)
    targets = {q["id"]: q["target"] for q in json.loads((BENCH / "questions.json").read_text(encoding="utf-8"))}
    full_pop = sum(float(g["score"]) == 3.0 for g in pop)
    rows = [{"n": i, "game_id": int(g["game_id"]), "question_id": g["question_id"], "target": targets[g["question_id"]],
             "writer": g["encoder_model"], "reader": g["decoder_model"], "grade": float(g["score"]), "guess": g["guess"]}
            for i, g in enumerate(picked, 1)]
    meta = {"seed": SEED, "population": "high grid, cross-developer, person-do-thing, families D and F, graded",
            "population_size": len(pop), "population_full_credit": full_pop, "drawn": rows}
    return json.dumps(meta, ensure_ascii=False, indent=1) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    meta = build()
    if args.check:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != meta:
            print("STALE: " + str(OUT.relative_to(ROOT)))
            return 1
    else:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(meta, encoding="utf-8")
    d = json.loads(meta)
    print(f"population {d['population_size']} ({d['population_full_credit']} full credit); drew {len(d['drawn'])}: grades",
          [r["grade"] for r in d["drawn"]])
    return 0


if __name__ == "__main__":
    sys.exit(main())
