#!/usr/bin/env python3
"""Recompute the cross-developer recovery rates (the table in evals/cross-developer/README.md) from games.csv, with what
each fixed grid covers (which models wrote, how many of the 90 problems each writer wrote for) and the rate
for every pair of developers.

A problem is one target in one word list: 45 targets x 2 lists = 90. Full credit is grade 3 of 3, given by the
alias matcher or by the judge; a refusal, a token limit or an unreadable reply counts as not recovered.

Standard library only. Exit code 1 if any number differs from expected.json.

    python3 -B evals/cross-developer/check.py            # compare with expected.json
    python3 -B evals/cross-developer/check.py --print    # print the tables with numerators and denominators
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
FAMILIES = {"A": "Named ideas", "B": "Abstract words", "C": "Near-twin words", "D": "False statements",
            "E": "Maxims", "F": "Nested statements", "G": "Lists", "H": "Exact strings"}


def compute() -> dict:
    sets = {s["id"]: set(s["source_runs"])
            for s in json.loads((ROOT / "data/benchmark/rating_sets.json").read_text(encoding="utf-8"))}
    with (ROOT / "data/benchmark/games.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    out = {}
    full_credit = lambda r: r["outcome"] == "played" and float(r["score"]) == 3.0  # noqa: E731
    for grid in ("low", "high"):
        g = [r for r in rows if r["source_run"] in sets[grid]]
        out[f"{grid}.assigned"] = len(g)
        out[f"{grid}.graded"] = sum(r["outcome"] == "played" for r in g)
        out[f"{grid}.cross_developer.assigned"] = sum(r["relation"] == "cross_developer" for r in g)
        for vocab in ("person-do-thing", "thing-do-thing"):
            x = [r for r in g if r["relation"] == "cross_developer" and r["vocabulary"] == vocab]
            for fam in list(FAMILIES) + ["ALL"]:
                cell = x if fam == "ALL" else [r for r in x if r["family"] == fam]
                full = sum(r["outcome"] == "played" and float(r["score"]) == 3.0 for r in cell)
                graded = sum(r["outcome"] == "played" for r in cell)
                out[f"{grid}.{vocab}.{fam}"] = [full, len(cell), graded]
        # what the grid covers: who wrote, who read, and for how many of its problems each writer wrote
        writers = {r["encoder_model"] for r in g}
        readers = {r["decoder_model"] for r in g}
        problems = {(r["question_id"], r["vocabulary"]) for r in g}
        covered = {w: len({(r["question_id"], r["vocabulary"]) for r in g if r["encoder_model"] == w}) for w in writers}
        out[f"{grid}.coverage"] = {"models": len(writers | readers), "writers": len(writers), "readers": len(readers),
                                   "models_that_wrote_nothing": sorted((writers | readers) - writers),
                                   "models_that_read_nothing": sorted((writers | readers) - readers),
                                   "problems": len(problems),
                                   "writers_by_problems_written_for": {str(k): v for k, v in sorted(Counter(covered.values()).items())}}
        complete = {w for w, n in covered.items() if n == len(problems)}
        x = [r for r in g if r["relation"] == "cross_developer" and r["encoder_model"] in complete]
        out[f"{grid}.cross_developer.writers_with_every_problem"] = {
            "writers": len(complete),
            **{v: [sum(map(full_credit, y)), len(y)] for v in ("person-do-thing", "thing-do-thing")
               for y in [[r for r in x if r["vocabulary"] == v]]},
            "all": [sum(map(full_credit, x)), len(x)]}
        # every pair of developers, writer first: [full credit, assigned, refused (writer or reader)]
        pairs = {}
        for r in g:
            c = pairs.setdefault(f"{r['encoder_lab']} -> {r['decoder_lab']}", [0, 0, 0])
            c[0] += full_credit(r)
            c[1] += 1
            c[2] += r["outcome"] in ("decoder_refused", "encoder_refused")
        out[f"{grid}.by_developer_pair"] = dict(sorted(pairs.items()))
        refused = [r for r in g if r["outcome"] in ("decoder_refused", "encoder_refused")]
        out[f"{grid}.refusals"] = {"assignments": len(refused), "refused_by_an_anthropic_model": sum(
            (r["decoder_lab"] if r["outcome"] == "decoder_refused" else r["encoder_lab"]) == "anthropic" for r in refused)}
    return out


def main() -> int:
    got = compute()
    if "--print" in sys.argv:
        for grid in ("low", "high"):
            print(f"\n{grid}-effort grid: {got[grid + '.assigned']} assignments, {got[grid + '.graded']} graded, "
                  f"{got[grid + '.cross_developer.assigned']} cross-developer")
            for vocab in ("person-do-thing", "thing-do-thing"):
                print(f"  {vocab}")
                for fam, name in list(FAMILIES.items()) + [("ALL", "All targets")]:
                    full, assigned, graded = got[f"{grid}.{vocab}.{fam}"]
                    print(f"    {name:18s} full credit {full:4d} / assigned {assigned:4d} = {full / assigned:6.1%}"
                          f"   (graded {graded}: {full / graded:6.1%})")
            c = got[grid + ".coverage"]
            print(f"  coverage: {c['models']} models, {c['writers']} writers, {c['readers']} readers; wrote nothing: "
                  f"{c['models_that_wrote_nothing'] or 'none'}; read nothing: {c['models_that_read_nothing'] or 'none'}")
            print(f"  writers by number of the {c['problems']} problems they wrote for: {c['writers_by_problems_written_for']}")
            w = got[grid + ".cross_developer.writers_with_every_problem"]
            print(f"  cross-developer full credit, only the {w['writers']} writers that wrote for every problem: "
                  + "; ".join(f"{k} {v[0]}/{v[1]} = {v[0] / v[1]:.1%}" for k, v in w.items() if k != "writers"))
            pairs = got[grid + ".by_developer_pair"]
            labs = sorted({k.split(" -> ")[0] for k in pairs} | {k.split(" -> ")[1] for k in pairs})
            print(f"  refusals: {got[grid + '.refusals']}")
            print("  full credit / assigned (refused), by developer pair; rows: writer, columns: reader")
            print("    " + "".join(f"{lab:>20s}" for lab in labs))
            for a in labs:
                cells = [pairs.get(f"{a} -> {b}") for b in labs]
                print(f"    {a:12s}" + "".join(f"{'-' if c is None else f'{c[0]}/{c[1]} ({c[2]})':>20s}" for c in cells))
        return 0
    expected_path = HERE / "expected.json"
    if "--write-expected" in sys.argv:
        expected_path.write_text(json.dumps(got, indent=1) + "\n", encoding="utf-8")
        print("wrote", expected_path)
        return 0
    expected = json.loads(expected_path.read_text(encoding="utf-8"))
    bad = [k for k in expected if got.get(k) != expected[k]] + [k for k in got if k not in expected]
    for k in bad:
        print(f"MISMATCH {k}: expected {expected.get(k)}, got {got.get(k)}")
    print(f"cross-developer: {len(expected) - len([k for k in bad if k in expected])} of {len(expected)} numbers reproduce")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
