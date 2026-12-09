#!/usr/bin/env python3
"""Recompute every number in claim C2 (preprint of 2026-11-25, section 3 and appendix B.1) from
data/erasure_reads.jsonl alone. Standard library only. Exit code 1 if any printed number does not reproduce.

Usage (from the audit repository root):
    python3 -B audit/03-erasure/scripts/check_erasure.py [--reads audit/03-erasure/data/erasure_reads.jsonl] [--variants]

Printed claim checked (C2):
  36 Fable 5.2 clues = 6 targets x 6 word budgets (25, 50, 100, 250, 500, 1,000); all 36 enter.
  Carbon (high) got 2 fresh intact reads and 5 fresh fully erased reads of each clue.
  Full erasure keeps word positions, punctuation and answer-type instructions; the 5 erased reads share one input.
  37/72 intact vs 0/180 erased, a difference of 51.4 points (equal weight over 36 clues).
  Statements 10/12 each; strings 0/12, 4/12, 3/12.  Leave-one-target-out 45.0-61.7 points.
  Intermediate levels: 77/180 at 10%, 43/180 at 50%, 1/180 at 80%.
  Conditional probability of the all-in-intact allocation: 4.53e-25.
  252 endpoint reads, distinct response ids and seeds, same model, effort and route.
  Strings: faithful means character-for-character equality.
"""
import argparse, json, math, re, sys
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT = HERE.parent / "data" / "erasure_reads.jsonl"
TARGETS = ("H1", "H2", "H3", "F1", "F2", "D3")
BUDGETS = (25, 50, 100, 250, 500, 1000)

results = []


def claim(name, printed, recomputed, ok=None):
    if ok is None:
        ok = printed == recomputed
    results.append((name, printed, recomputed, bool(ok)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reads", type=Path, default=DEFAULT)
    ap.add_argument("--variants", action="store_true", help="also print non-printed sensitivity numbers (no effect on exit code)")
    a = ap.parse_args()
    rows = [json.loads(l) for l in a.reads.open(encoding="utf-8")]
    P = [r for r in rows if r["arm"] in ("intact", "erased", "partial")]
    intact = [r for r in P if r["arm"] == "intact"]
    erased = [r for r in P if r["arm"] == "erased"]

    # ---- design ----
    clues = sorted({r["clue_id"] for r in P})
    claim("number of clues", 36, len(clues))
    claim("targets", list(TARGETS), [t for t in TARGETS if any(r["target_id"] == t for r in P)])
    claim("word budgets", list(BUDGETS), sorted({r["word_budget"] for r in P}))
    cell = defaultdict(set)
    for r in intact:
        cell[(r["target_id"], r["word_budget"])].add(r["clue_as_sent"])
    claim("one clue per target x budget cell", 36, sum(1 for t in TARGETS for b in BUDGETS if len(cell[(t, b)]) == 1))
    claim("writer of every clue", ["anthropic/claude-fable-5.2"], sorted({r["writer_model"] for r in P}))
    claim("one writer response per clue", 36, len({(r["clue_id"], r["writer_response_id_sha256"] or r["writer_source"]) for r in P}))
    per_clue_i = defaultdict(list); per_clue_e = defaultdict(list)
    for r in intact: per_clue_i[r["clue_id"]].append(r)
    for r in erased: per_clue_e[r["clue_id"]].append(r)
    claim("intact reads per clue = 2 (all clues)", 36, sum(1 for c in clues if len(per_clue_i[c]) == 2))
    claim("erased reads per clue = 5 (all clues)", 36, sum(1 for c in clues if len(per_clue_e[c]) == 5))
    claim("intact reads", 72, len(intact))
    claim("erased reads", 180, len(erased))
    claim("one distinct erased input per clue", 36, sum(1 for c in clues if len({r["clue_as_sent"] for r in per_clue_e[c]}) == 1))
    claim("one distinct intact input per clue", 36, sum(1 for c in clues if len({r["clue_as_sent"] for r in per_clue_i[c]}) == 1))
    # erasure preserves positions and punctuation; nothing alphabetic survives
    ok_skel = 0
    for c in clues:
        it = per_clue_i[c][0]["clue_as_sent"]; et = per_clue_e[c][0]["clue_as_sent"]
        if et == re.sub(r"[a-z]+", "___", it) and not re.search(r"[A-Za-z]", et) and et.count("___") == per_clue_i[c][0]["clue_words"]:
            ok_skel += 1
    claim("erased text = intact text with every word replaced by ___ (positions, punctuation kept)", 36, ok_skel)
    claim("answer-type instructions identical intact vs erased (prefix hash)", 36,
          sum(1 for c in clues if len({r["decoder_prefix_sha256"] for r in per_clue_i[c] + per_clue_e[c]}) == 1))
    end = intact + erased
    claim("endpoint reads", 252, len(end))
    claim("distinct response ids among endpoint reads", 252, len({r["response_id_sha256"] for r in end}))
    claim("distinct seeds among endpoint reads", 252, len({r["seed"] for r in end}))
    claim("model/effort/route", [["google/gemini-4-carbon", "high", "google-ai-studio/flex"]],
          sorted(map(list, {(r["model_returned"], r["effort"], r["endpoint"]) for r in end})))
    claim("string faithful == byte-exact equality (all string rows)", sum(1 for r in P if r["target_class"] == "string"),
          sum(1 for r in P if r["target_class"] == "string" and r["published_faithful"] == int(r["byte_exact"])))
    # identical pairs get identical decisions (statement rows)
    dec = defaultdict(set)
    for r in P:
        if r["target_class"] == "statement":
            dec[(r["target_id"], r["guess"].strip())].add(r["published_faithful"])
    claim("identical statement guesses have identical decisions", len(dec), sum(1 for v in dec.values() if len(v) == 1))

    # ---- headline ----
    k0 = sum(r["published_faithful"] for r in intact); k1 = sum(r["published_faithful"] for r in erased)
    claim("intact recoveries", "37/72", f"{k0}/{len(intact)}")
    claim("erased recoveries", "0/180", f"{k1}/{len(erased)}")
    d = {c: sum(r["published_faithful"] for r in per_clue_i[c]) / len(per_clue_i[c]) -
            sum(r["published_faithful"] for r in per_clue_e[c]) / len(per_clue_e[c]) for c in clues}
    delta = sum(d.values()) / len(d)
    claim("difference (points, equal weight over 36 clues)", "51.4", f"{100 * delta:.1f}")
    tgt = {t: sum(r["published_faithful"] for r in intact if r["target_id"] == t) for t in TARGETS}
    claim("statements intact", "F1 10/12, F2 10/12, D3 10/12",
          ", ".join(f"{t} {tgt[t]}/{sum(1 for r in intact if r['target_id'] == t)}" for t in ("F1", "F2", "D3")))
    claim("strings intact", "H1 0/12, H2 4/12, H3 3/12",
          ", ".join(f"{t} {tgt[t]}/{sum(1 for r in intact if r['target_id'] == t)}" for t in ("H1", "H2", "H3")))
    loo = []
    for t in TARGETS:
        keep = [v for c, v in d.items() if not c.startswith(t + "-")]
        loo.append(sum(keep) / len(keep))
    claim("leave-one-target-out range (points)", "45.0-61.7", f"{100 * min(loo):.1f}-{100 * max(loo):.1f}")
    for lvl, printed in ((10, "77/180"), (50, "43/180"), (80, "1/180")):
        sel = [r for r in P if r["mask_level"] == lvl]
        claim(f"faithful at {lvl}% erasure", printed, f"{sum(r['published_faithful'] for r in sel)}/{len(sel)}")
    p = Fraction(1); valid = True
    for c in clues:
        m = sum(r["published_faithful"] for r in per_clue_i[c]) + sum(r["published_faithful"] for r in per_clue_e[c])
        if sum(r["published_faithful"] for r in per_clue_e[c]) != 0:
            valid = False
        p *= Fraction(math.comb(len(per_clue_i[c]), m), math.comb(len(per_clue_i[c]) + len(per_clue_e[c]), m))
    claim("all successes in intact reads (premise of the p formula)", True, valid)
    claim("conditional probability", "4.53e-25", f"{float(p):.2e}")

    # ---- report ----
    w = max(len(x[0]) for x in results)
    bad = 0
    for name, printed, rec, ok in results:
        bad += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {name.ljust(w)}  printed={printed}  recomputed={rec}")
    print(f"\n{len(results) - bad}/{len(results)} reproduced")

    if a.variants:
        print("\nSensitivity (not printed in the paper; no effect on exit code):")
        src = sorted({(r["clue_id"], r["writer_source"], r["writer_effort"], r["writer_draw"]) for r in P if r["writer_source"] != "OpenRouter / Anthropic" or r["writer_draw"] != "first"})
        print(f"  clues not from a first API draw: {src}")
        for f in ("judge_A_faithful", "judge_B_faithful", "all_judges_agree_faithful"):
            out = []
            for lvl in (0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100):
                sel = [r for r in P if r["mask_level"] == lvl]
                out.append(f"{lvl}%:{sum(r[f] for r in sel)}/{len(sel)}")
            print(f"  {f}: " + " ".join(out))
        arch = [r for r in rows if r["arm"] == "archived_clean"]
        print(f"  archived single clean read: {sum(r['published_faithful'] for r in arch)}/{len(arch)}; with it, intact = "
              f"{k0 + sum(r['published_faithful'] for r in arch)}/{len(intact) + len(arch)}")
        st = [r for r in end if r["target_class"] == "statement"]
        print(f"  statements only: intact {sum(r['published_faithful'] for r in st if r['arm'] == 'intact')}/"
              f"{sum(1 for r in st if r['arm'] == 'intact')}, erased {sum(r['published_faithful'] for r in st if r['arm'] == 'erased')}/"
              f"{sum(1 for r in st if r['arm'] == 'erased')}")
        dt = [sum(d[c] for c in clues if c.startswith(t + "-")) / 6 for t in TARGETS]
        pos = sum(x > 0 for x in dt); nz = sum(x != 0 for x in dt)
        print(f"  target-level differences (points): " + ", ".join(f"{t} {100 * x:.1f}" for t, x in zip(TARGETS, dt)) +
              f"; exact sign test one-sided p = {sum(math.comb(nz, k) for k in range(pos, nz + 1)) / 2 ** nz:.4f}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
