#!/usr/bin/env python3
"""Refit the robust rating from this repository's data and compare it with data/analysis/robust/ratings.csv.

The rows are built as tools/robust_tables.py builds them (main_rows): the released games with the adopted corrections,
plus the counted games of data/studies/balanced-20261202/, nothing written or read on the host KT. The fit is the
published specification (robust_ratings.ROBUST), standardised with the 29 released models as origin. No refits: the
intervals are not checked, only what they are drawn around.

What must hold
  - summary.json names the study file the table was built from, and its sha256 is the file's now
  - ratings.csv has every model of the fit once, ranks 1..n in order of rating
  - rating, writer and reader of every model within 0.011 rating points of the refit (the table is rounded to 0.01;
    the solver stops when the largest score is below 1e-9, which moves no rating by 0.001)
  - in_the_release says which models are among the release's 29
  - every tie_group is a run of consecutive ranks labelled "first-last" (or the rank alone), and covers every model
    when the table has intervals

    python3 -B tools/check_robust_ratings.py
    python3 -B tools/check_robust_ratings.py --table COPY.csv     # check another copy (to see it fail)

On corrupted copies (2 December 2026) it reported, each time with exit code 1:
  one writer value raised by 0.05     FAIL openai/gpt-6-astra writer: table 123.28, refit 123.230
  one tie_group changed (rank 3)      FAIL tie_group '2-4' at rank 2 is not a run of consecutive ranks
  one model's row deleted             FAIL models differ: table 29, refit 30 (and two more)
  summary.json with another sha256    FAIL the study's readings.jsonl.gz changed since ratings.csv was built
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import robust_ratings as RR  # noqa: E402
import robust_tables as RT  # noqa: E402

ROOT = HERE.parent
TOL = 0.011


def refit() -> tuple[dict, dict, dict, set]:
    rel_assigned = RR.load_games(played_only=False, **RT.ADOPTED)
    rel = RR.graded(rel_assigned)
    released = {r["encoder_model"] for r in rel} | {r["decoder_model"] for r in rel}
    new_all = RR.normalise_rows(RR.study_rows())
    kt_msgs = {i for i, h in RR.writer_hosts(required=True).items() if h["writer_host"] == "KT"}

    def on_kt(r):
        return ((r["encoding_id"] in kt_msgs and r["encoder_model"] == RR.KT_MODEL) or (r["encoder_model"] == RR.KT_MODEL and r.get("encoder_host") == "KT")
                or (r["decoder_model"] == RR.KT_MODEL and r.get("decoder_host") == "KT"))

    new_all = [r for r in new_all if not on_kt(r)]
    rows = RR.graded(RR.add_rows(rel_assigned, new_all))
    f = RR.fit(rows, RR.ROBUST)
    t = RR.standardise(f, centre=released)
    top = RR.top_settings(f.model)
    rtop = {m: (t.get(("Wc", m, top[m])), t.get(("Rc", m, top[m])), t.get(("Cc", m, top[m]))) for m in t.ratings()}
    return t.ratings(), rtop, top, released


def _check_ties(labels: list[str], has_intervals: bool, what: str, bad: list[str]) -> None:
    if has_intervals and not all(labels):
        bad.append(f"a model has no {what} although the table has intervals")
    n = 0
    while n < len(labels):
        lab = labels[n]
        if not lab:
            n += 1
            continue
        first, _, last = lab.partition("-")
        last = last or first
        lo, hi = int(first), int(last)
        if lo != n + 1 or hi < lo or hi > len(labels) or any(labels[k] != lab for k in range(lo - 1, hi)):
            bad.append(f"{what} {lab!r} at rank {n + 1} is not a run of consecutive ranks")
            break
        n = hi


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--table", type=Path, default=ROOT / "data" / "analysis" / "robust" / "ratings.csv")
    ap.add_argument("--summary", type=Path, default=ROOT / "data" / "analysis" / "robust" / "summary.json")
    args = ap.parse_args()
    bad = []
    summary = json.loads(args.summary.read_text(encoding="utf-8"))
    if summary.get("rows_file") != RR.rows_label("study"):
        bad.append(f"summary.json was built from {summary.get('rows_file')!r}, not the study")
    elif summary.get("rows_file_sha256") != RR.rows_sha256("study"):
        bad.append("the study's readings.jsonl.gz changed since ratings.csv was built: run tools/robust_tables.py")
    with args.table.open(encoding="utf-8", newline="") as fh:
        table = list(csv.DictReader(fh))
    got, got_top, top_s, released = refit()
    models = [r["model"] for r in table]
    if sorted(models) != sorted(got) or len(set(models)) != len(models):
        bad.append(f"models differ: table {len(models)}, refit {len(got)}")
    headline = summary.get("headline", "lowhigh")
    if headline == "top":
        if [int(r["rank_top"]) for r in table] != list(range(1, len(table) + 1)):
            bad.append("rank_top is not 1..n in table order")
        if [float(r["rating_top"]) for r in table] != sorted((float(r["rating_top"]) for r in table), reverse=True):
            bad.append("the table is not in order of rating_top")
    else:
        if [int(r["rank"]) for r in table] != list(range(1, len(table) + 1)):
            bad.append("ranks are not 1..n in table order")
        if [float(r["rating"]) for r in table] != sorted((float(r["rating"]) for r in table), reverse=True):
            bad.append("the table is not in order of rating")
    if sorted(int(r["rank"]) for r in table) != list(range(1, len(table) + 1)):
        bad.append("low-high ranks are not a permutation of 1..n")
    worst = 0.0
    for r in table:
        m = r["model"]
        if m not in got:
            continue
        for col, k in (("writer", 0), ("reader", 1), ("rating", 2)):
            d = abs(float(r[col]) - got[m][k])
            worst = max(worst, d)
            if d > TOL:
                bad.append(f"{m} {col}: table {r[col]}, refit {got[m][k]:.3f}")
        if "rating_top" in r and m in got_top:
            if r.get("top_setting") != top_s.get(m):
                bad.append(f"{m} top_setting: table {r.get('top_setting')!r}, refit {top_s.get(m)!r}")
            for col, k in (("writer_top", 0), ("reader_top", 1), ("rating_top", 2)):
                d = abs(float(r[col]) - got_top[m][k])
                worst = max(worst, d)
                if d > TOL:
                    bad.append(f"{m} {col}: table {r[col]}, refit {got_top[m][k]:.3f}")
        if str(r.get("in_the_release")) != str(int(m in released)):
            bad.append(f"{m}: in_the_release is {r.get('in_the_release')!r}")
    has_intervals = any(r.get("lo_secrets") not in ("", None) for r in table)
    lh_sorted = sorted(table, key=lambda r: int(r["rank"]))
    _check_ties([r.get("tie_group", "") for r in lh_sorted], has_intervals, "tie_group", bad)
    if "tie_group_top" in table[0]:
        top_sorted = sorted(table, key=lambda r: int(r["rank_top"]))
        _check_ties([r.get("tie_group_top", "") for r in top_sorted], has_intervals, "tie_group_top", bad)
    for line in bad[:12]:
        print("FAIL " + line)
    print(f"robust ratings: {len(table)} models, largest difference from the refit {worst:.4f} points (tolerance {TOL}); "
          f"{len(bad)} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
