"""Print a random sample of pattern matches (from _work/pattern-matches.jsonl.gz) for reading.

Usage: python3 -B audit/07-reasoning/scripts/sample_matches.py SUBPATTERN [--role decoder] [--kind private]
       [--context -|H3|E7|H1H2] [--n 20] [--seed 1] [--grep REGEX] [--width 160]
"""
import argparse
import gzip
import json
import random
import re
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("sub")
ap.add_argument("--role")
ap.add_argument("--kind")
ap.add_argument("--context")
ap.add_argument("--model")
ap.add_argument("--n", type=int, default=20)
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--grep")
ap.add_argument("--width", type=int, default=150)
ap.add_argument("--file", default=str(Path(__file__).resolve().parents[1] / "_work" / "pattern-matches.jsonl.gz"))
a = ap.parse_args()
rows = []
g = re.compile(a.grep, re.I) if a.grep else None
with gzip.open(a.file, "rt") as fh:
    for line in fh:
        if f'"subpattern": "{a.sub}"' not in line:
            continue
        r = json.loads(line)
        if a.role and r["role"] != a.role:
            continue
        if a.kind and r["text_kind"] != a.kind:
            continue
        if a.context is not None and (r["target_context"] or "-") != a.context:
            continue
        if a.model and a.model not in (r["model"] or ""):
            continue
        if g and not g.search(r["quote"]):
            continue
        rows.append(r)
random.seed(a.seed)
print(len(rows), "matches")
for r in random.sample(rows, min(a.n, len(rows))):
    q = r["quote"]
    mid = q.lower().find(r["match"].lower())
    if mid >= 0:
        q = q[max(0, mid - a.width): mid + len(r["match"]) + a.width]
    print(f"- [{r['model']}|{r['effort']}|{r['role']}|{r['text_kind']}|{r['question_id']}|{r['game_id']}] {q}")
