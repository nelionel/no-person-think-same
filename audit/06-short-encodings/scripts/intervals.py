#!/usr/bin/env python3
"""Exact (Clopper-Pearson) 95% intervals for the headline rates, computed from data/short_games.jsonl.

Usage: python3 -B audit/06-short-encodings/scripts/intervals.py
Writes data/headline_rates.csv. Requires scipy.
"""
import csv
import json
import os

from scipy.stats import beta

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data"))
PRIMARY = {"original-36", "followup-panel", "named-idea", "e7-new-target", "gen-z-grid", "near-twins-gen-z",
           "ten-word-sweep"}


def cp(k, n, a=0.05):
    lo = 0.0 if k == 0 else beta.ppf(a / 2, k, n - k + 1)
    hi = 1.0 if k == n else beta.ppf(1 - a / 2, k + 1, n - k)
    return lo, hi


def main():
    rows = [json.loads(l) for l in open(os.path.join(DATA, "short_games.jsonl"), encoding="utf-8")]
    rep = json.load(open(os.path.join(DATA, "build_report.json"), encoding="utf-8"))
    prim = [r for r in rows if r["clue_cohort"] in PRIMARY and not r["reader_added_later"]]
    # writer-refused reader slots in the primary design (3 slots each: carbon, astra, fable)
    slots = []
    for w in rep["writer_refusals"]:
        grp = w.get("group")
        if w["study"] == "short-encodings-followup-20261118" or grp in ("gen-z", "new-target", "named-idea"):
            for rel in ("cross-developer", "cross-developer", "self"):
                slots.append({"vocabulary": w["vocabulary"], "requested_length": w["requested_length"],
                              "target_id": w["target_id"], "relation": rel, "grade": None, "scored": False})
    cls = lambda q: {"H": "string", "F": "statement", "D": "statement", "E": "statement", "A": "named-idea", "C": "near-twin"}[q[0]]
    specs = []
    for v in ("person-do-thing", "gen-z-v2", "bear-eat-fish-v1", "brain-fuck-v1"):
        for band, f in (("any length", lambda L: True), ("<=50 words", lambda L: L <= 50), ("<=25 words", lambda L: L <= 25),
                        ("10 words", lambda L: L == 10)):
            for rel in ("cross-developer", "self"):
                for tc in (None, "named-idea", "near-twin", "statement", "string"):
                    specs.append((v, band, f, rel, tc))
    out = []
    for v, band, f, rel, tc in specs:
        sel = [r for r in prim if r["vocabulary"] == v and f(r["requested_length"]) and r["relation"] == rel
               and (tc is None or r["target_class"] == tc)]
        nc = [s for s in slots if s["vocabulary"] == v and f(s["requested_length"]) and s["relation"] == rel
              and (tc is None or cls(s["target_id"]) == tc)]
        assigned = len(sel) + len(nc)
        scored = sum(1 for r in sel if r["grading_method"] in ("exact", "evaluator"))
        full = sum(1 for r in sel if r["grade"] == 3.0)
        if assigned == 0:
            continue
        lo, hi = cp(full, assigned)
        lo2, hi2 = cp(full, scored) if scored else (None, None)
        out.append({"vocabulary": v, "length_band": band, "relation": rel, "target_class": tc or "all",
                    "full": full, "assigned": assigned, "scored": scored,
                    "rate_per_assigned": round(full / assigned, 4), "ci95_assigned": f"{lo:.3f}-{hi:.3f}",
                    "rate_per_scored": round(full / scored, 4) if scored else None,
                    "ci95_scored": f"{lo2:.3f}-{hi2:.3f}" if scored else None})
    with open(os.path.join(DATA, "headline_rates.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    for d in out:
        if d["target_class"] == "all" or d["length_band"] in ("<=50 words", "<=25 words"):
            print(f"{d['vocabulary']:<17} {d['length_band']:<11} {d['relation']:<16} {d['target_class']:<10} "
                  f"{d['full']:>3}/{d['assigned']:<4} {100*d['rate_per_assigned']:5.1f}% [{d['ci95_assigned']}]  "
                  f"per scored {d['full']}/{d['scored']}")


if __name__ == "__main__":
    main()
