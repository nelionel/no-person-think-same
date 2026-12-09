#!/usr/bin/env python3
"""A1 audit, part 7: does a provider add hidden input to decoder calls?

    python3 -B audit/01-decoder-inputs/scripts/prompt_tokens_by_provider.py --repo ~/UniversalSemanticTunneling

For every decoder call in runs/ (first call of a row) the reported prompt_tokens are compared with a crude size of the
stored prompt (number of word and punctuation pieces). Tokenizers differ, so only the spread within one model and the
difference between providers of the same model are informative: a constant excess of ~1,000+ tokens on one provider
and not on another means the provider adds content the request does not contain.
Writes data/decoder_prompt_tokens_by_provider.csv.
"""
import argparse
import collections
import csv
import json
import os
import re
import statistics
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

HERE = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", default=str(HERE.parent / "data"))
    args = ap.parse_args()
    repo = Path(args.repo).expanduser().resolve()
    acc = collections.defaultdict(list)
    for d in sorted((repo / "runs").iterdir()):
        if (d / "DERIVED").exists() or not (d / "decodings.jsonl").exists():
            continue
        for line in open(d / "decodings.jsonl", encoding="utf-8"):
            r = json.loads(line)
            u = r.get("usage") or {}
            if not r.get("prompt_sha256") or not u.get("prompt_tokens"):
                continue
            p = d / "prompts" / f"{r['prompt_sha256']}.txt"
            if not p.exists():
                continue
            pieces = len(re.findall(r"\w+|[^\w\s]", p.read_text(encoding="utf-8")))
            pt = u["prompt_tokens"] // (2 if r.get("calls") == 2 else 1)
            acc[(r["decoder"]["model"], str(r.get("provider")))].append(pt - pieces)
    rows = []
    for (m, prov), xs in sorted(acc.items()):
        xs.sort()
        rows.append({"decoder_model": m, "provider": prov, "calls": len(xs), "median_excess_tokens": statistics.median(xs),
                     "p05": xs[int(0.05 * (len(xs) - 1))], "p95": xs[int(0.95 * (len(xs) - 1))], "min": xs[0], "max": xs[-1]})
    Path(args.out).mkdir(parents=True, exist_ok=True)
    with open(Path(args.out) / "decoder_prompt_tokens_by_provider.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        if r["decoder_model"].startswith("x-ai/") or r["median_excess_tokens"] > 400:
            print(r)


if __name__ == "__main__":
    main()
