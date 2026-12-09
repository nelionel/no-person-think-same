#!/usr/bin/env python3
"""Auditor's descriptive partial-recovery metric for the decimal channel (not used by the preprint).

For each read: word-level longest common subsequence with the target, divided by target length (0-1), and the
longest run of consecutive target words reproduced. Reads come from data/masking_reads.jsonl.
  python3 -B audit/09-other-masking/scripts/decimal_partial.py [--data DIR]
"""
import argparse
import json
import re
import statistics
from collections import defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


def words(t):
    return re.findall(r"[^\W_]+", (t or "").casefold())


def lcs(a, b):
    prev = [0] * (len(b) + 1)
    for x in a:
        cur = [0]
        for j, y in enumerate(b, 1):
            cur.append(prev[j - 1] + 1 if x == y else max(prev[j], cur[-1]))
        prev = cur
    return prev[-1]


def longest_run(a, b):
    best = 0
    for i in range(len(a)):
        for j in range(len(b)):
            k = 0
            while i + k < len(a) and j + k < len(b) and a[i + k] == b[j + k]:
                k += 1
            best = max(best, k)
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=DATA)
    args = ap.parse_args()
    rows = [json.loads(l) for l in (args.data / "masking_reads.jsonl").open(encoding="utf-8")]
    out = defaultdict(list)
    for r in rows:
        if not r["study"].startswith("decimal"):
            continue
        t, g = words(r["target"]), words(r["guess"])
        if r["study"] != "decimal-clean-encodings" and r["arm"] == "Fable 5.2" and r["guess"]:
            g = words(next((l for l in r["guess"].splitlines() if l.strip()), ""))  # Fable explains after line 1
        out[(r["study"], r["arm"], r["mask_level_requested"])].append((lcs(g, t) / len(t), longest_run(g, t), len(t)))
    print("study | arm | level | reads | mean LCS/target | reads with >=50% of target words in order | longest run (max)")
    for key in sorted(out, key=lambda k: (k[0], k[1], k[2])):
        v = out[key]
        print(f"{key[0]} | {key[1]} | {key[2]} | {len(v)} | {statistics.mean(x[0] for x in v):.2f} | "
              f"{sum(x[0] >= 0.5 for x in v)} | {max(x[1] for x in v)}/{v[0][2]}")


if __name__ == "__main__":
    main()
