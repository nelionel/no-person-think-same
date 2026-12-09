#!/usr/bin/env python3 -B
"""Recompute C2 (erasure), C4 (calibration) and C5 (ten-word clues) with cipher-classified readings
removed and with exact-string targets removed; also the archive-wide cipher share of full credit.

Usage:
    python3 -B scripts/08_headlines.py --work _work --out data

Inputs: _work/runs_reads.jsonl, runs_clues.jsonl, results_reads.jsonl, results_clues.jsonl,
data/string_target_mechanisms.csv (05b), data/fullcredit_sample.csv (06).
Writes data/headline_recomputation.json and prints it.
Mechanism classes removed:
    lenient   categories 2 and 3 (counting, run-length, positional, binary, arithmetic codes)
    strict    + LEX-WORLD (digit-by-digit spelling through world-knowledge digit names)
    strictest + DESC+EX (the literal mark shown in an on-list exemplar)
"""
import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

STRICT_SETS = {
    "lenient": {"RL", "LEX-COUNT", "BIN", "BCD", "ARITH", "POS", "CODE+LIT"},
    "strict": {"RL", "LEX-COUNT", "BIN", "BCD", "ARITH", "POS", "CODE+LIT", "LEX-WORLD"},
    "strictest": {"RL", "LEX-COUNT", "BIN", "BCD", "ARITH", "POS", "CODE+LIT", "LEX-WORLD", "DESC+EX"},
}


def frac(a, b):
    return f"{a}/{b}" + (f" ({100 * a / b:.1f}%)" if b else "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    work, out = Path(a.work), Path(a.out)
    mech = {}
    for r in csv.DictReader(open(out / "string_target_mechanisms.csv", encoding="utf-8")):
        mech[(r["run_or_study"], r["read_id"])] = r["mechanism"]
    res = {}

    # ------------------------------------------------------------------ C2
    clues = {}
    for l in open(work / "results_clues.jsonl", encoding="utf-8"):
        c = json.loads(l)
        clues[c["clue_key"]] = c
    noise = [json.loads(l) for l in open(work / "results_reads.jsonl", encoding="utf-8")]
    noise = [r for r in noise if r["study"] == "short-followup-noise"]
    c2 = {}
    for variant in ["published", "lenient", "strict", "strictest", "statements_only"]:
        lv = defaultdict(lambda: Counter())
        for r in noise:
            c = clues[r["clue_key"]]
            level = r["mask_level"]
            is_string = c["kind"] == "string"
            if variant == "statements_only" and is_string:
                continue
            m = mech.get(("short-followup-noise", r["read_id"]))
            removed = variant in STRICT_SETS and m in STRICT_SETS[variant] and r.get("faithful") == 1
            lv[level]["assigned"] += 1
            if removed:
                lv[level]["removed (cipher-classified successes)"] += 1
                continue
            lv[level]["faithful"] += int(r.get("faithful") == 1)
        c2[variant] = {}
        for level in (0, 10, 50, 80, 100):
            v = lv[level]
            n = v["assigned"]
            rem = v["removed (cipher-classified successes)"]
            c2[variant][str(level)] = {"as_failures": frac(v["faithful"], n), "dropped": frac(v["faithful"], n - rem),
                                       "removed": rem}
    # by target class at intact and full erasure (published)
    byclass = defaultdict(Counter)
    for r in noise:
        c = clues[r["clue_key"]]
        if r["mask_level"] in (0, 100):
            byclass[(c["qid"], r["mask_level"])]["n"] += 1
            byclass[(c["qid"], r["mask_level"])]["faithful"] += int(r.get("faithful") == 1)
    c2["by_target_intact_and_erased"] = {f"{q}|{lv}": frac(v["faithful"], v["n"]) for (q, lv), v in sorted(byclass.items())}
    res["C2"] = c2

    # ------------------------------------------------------------------ C4 calibration
    rclues = {}
    for l in open(work / "runs_clues.jsonl", encoding="utf-8"):
        c = json.loads(l)
        rclues[c["clue_key"]] = c
    labels = {}
    for r in csv.DictReader(open(out / "fullcredit_sample.csv", encoding="utf-8")):
        labels[r["read_id"]] = r["final_label"]
    cal = Counter()
    cal_cipher = Counter()
    for l in open(work / "runs_reads.jsonl", encoding="utf-8"):
        r = json.loads(l)
        if r["run"] != "calibration-20261117":
            continue
        cal[(r["version"], "assigned")] += 1
        if r["outcome"] == "played":
            cal[(r["version"], "scored")] += 1
            if r["score"] == 3.0:
                cal[(r["version"], "full")] += 1
                lab = labels.get(r["game_id"], "not in sample")
                if lab not in ("DESCRIPTION", "DESCRIPTION-STRUCTURAL", "not in sample"):
                    cal_cipher[r["version"]] += 1
    res["C4"] = {v: {"published_form": frac(cal[(v, "full")], cal[(v, "assigned")]),
                     "scored": cal[(v, "scored")],
                     "cipher_classified_full": cal_cipher[v],
                     "after_removing_cipher": frac(cal[(v, "full")] - cal_cipher[v], cal[(v, "assigned")]),
                     "exact_string_targets_in_calibration": 0}
                 for v in ("person-do-thing", "thing-do-thing", "bear-eat-fish")}
    res["C4"]["note"] = ("The 12 calibration targets (A1 A3 B1 B2 B6 C5 D3 D5 E1 E3 F2 G2) contain no exact string. "
                         "All 341 full-credit calibration readings were screened (auto rule + reading of the 33 suspects); none is a cipher. "
                         "Bear v0 readers decode through the translation table supplied to both players.")

    # ------------------------------------------------------------------ C5 ten-word clues (Carbon)
    c5 = defaultdict(Counter)
    c5_full_targets = defaultdict(list)
    for l in open(work / "results_reads.jsonl", encoding="utf-8"):
        r = json.loads(l)
        c = clues.get(r["clue_key"])
        if not c or not r["study"].startswith("followup:short-extension") or c.get("cap") != 10:
            continue
        slot = r.get("slot")
        c5[(c["vocab"], slot)]["n"] += 1
        c5[(c["vocab"], slot)]["n_no_strings"] += int(c["kind"] != "string")
        if r["score"] == 3.0:
            c5[(c["vocab"], slot)]["full"] += 1
            c5[(c["vocab"], slot)]["full_no_strings"] += int(c["kind"] != "string")
            c5_full_targets[(c["vocab"], slot)].append(c["qid"])
    res["C5"] = {f"{v}|{s}": {"published_form": frac(x["full"], x["n"]),
                              "exact_strings_removed": frac(x["full_no_strings"], x["n_no_strings"]),
                              "cipher_classified_full": 0, "full_targets": sorted(c5_full_targets[(v, s)])}
                 for (v, s), x in sorted(c5.items())}
    res["C5_note"] = ("All 23 Carbon full-credit ten-word readings were read: all describe meaning. The five-word A2 "
                      "(three-body) clue depicts 'three' by 'apple plus apple ... plus apple' (iconic counting); counting it "
                      "as a cipher would make the five-word count 1/19.")

    # ------------------------------------------------------------------ archive-wide share of full credit
    full_rel = Counter()
    for l in open(work / "runs_reads.jsonl", encoding="utf-8"):
        r = json.loads(l)
        if r["in_release"] and r["outcome"] == "played" and r["score"] == 3.0:
            full_rel["all"] += 1
            k = (r.get("kind") or "")
            full_rel["string" if k == "string" else "non-string"] += 1
    cip = Counter()
    for (study, rid), m in mech.items():
        pass
    rows = list(csv.DictReader(open(out / "string_target_mechanisms.csv", encoding="utf-8")))
    for r in rows:
        if r["source"] == "runs" and r["in_release"] == "True" and r["full_credit"] == "True":
            for name, s in STRICT_SETS.items():
                if r["mechanism"] in s:
                    cip[name] += 1
    g3_iconic = 4  # counted in REPORT section D from the full G3 population (seven-fold repetition behind 'seven')
    res["archive_share"] = {
        "release full-credit readings": full_rel["all"], "of which string targets": full_rel["string"],
        **{f"string recoveries classified {k} cipher": v for k, v in cip.items()},
        "G3 'seven' by iconic counting (incl. 1 by struck-blank count)": g3_iconic,
        "share lenient": f"{100 * (cip['lenient'] + g3_iconic) / full_rel['all']:.2f}%",
        "share strict": f"{100 * (cip['strict'] + g3_iconic) / full_rel['all']:.2f}%",
        "share strictest": f"{100 * (cip['strictest'] + g3_iconic) / full_rel['all']:.2f}%",
    }
    (out / "headline_recomputation.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
