#!/usr/bin/env python3
"""Recompute every C14 / masked-image number the preprint prints, from the audit-09 data files only.

Inputs (written by build_masking_data.py): data/masking_reads.jsonl, data/masked_svg_inventory.csv.
No checkout access is needed. Statistics are re-implemented from the recorded analysis plan
(results/neon-small-perturbations-20261125/protocol.md): equal-weight stratified Wilson/MOVER interval
with additive variance, and a two-sided exact test conditional on the successes at each noise level.

  python3 -B audit/09-other-masking/scripts/check_masking.py            # check printed numbers
  python3 -B audit/09-other-masking/scripts/check_masking.py --selftest # run the same checks on broken copies

Exit status 0 only when every printed number is reproduced (in --selftest: only when every broken copy fails).
"""
import argparse
import copy
import csv
import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
Z = statistics.NormalDist().inv_cdf(0.975)
LEVELS = list(range(5, 96, 10))
LOW = [5, 15, 25]


def load(data_dir):
    rows = [json.loads(line) for line in (data_dir / "masking_reads.jsonl").open(encoding="utf-8")]
    with (data_dir / "masked_svg_inventory.csv").open(newline="", encoding="utf-8") as handle:
        svg = list(csv.DictReader(handle))
    return rows, svg


def wilson(k, n):
    p = k / n
    denom = 1 + Z * Z / n
    centre = (p + Z * Z / (2 * n)) / denom
    half = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def stratified_effect(strata):
    """strata: list of (k_original, k_edited, n) per level. Returns delta, lo, hi, p (edited minus original)."""
    S = len(strata)
    delta = sum((kb - ka) / n for ka, kb, n in strata) / S
    lower_sq = upper_sq = 0.0
    for ka, kb, n in strata:
        pa, pb = ka / n, kb / n
        la, ua = wilson(ka, n)
        lb, ub = wilson(kb, n)
        lower_sq += (pb - lb) ** 2 + (ua - pa) ** 2
        upper_sq += (ub - pb) ** 2 + (pa - la) ** 2
    lo = max(-1.0, delta - math.sqrt(lower_sq) / S)
    hi = min(1.0, delta + math.sqrt(upper_sq) / S)
    # exact conditional null distribution of the edited arm's total successes
    law = {0: 1}
    total = observed = 0
    for ka, kb, n in strata:
        t = ka + kb
        weights = {k: math.comb(n, k) * math.comb(n, t - k) for k in range(max(0, t - n), min(n, t) + 1)}
        new = defaultdict(int)
        for prev, w0 in law.items():
            for k, w in weights.items():
                new[prev + k] += w0 * w
        law = new
        total += t
        observed += kb
    dist = abs(2 * observed - total)
    p = Fraction(sum(w for k, w in law.items() if abs(2 * k - total) >= dist), sum(law.values()))
    return delta, lo, hi, float(p)


def neon_strata(rows, wave, outcome, levels=LEVELS):
    strata = []
    for level in levels:
        cell = {}
        for arm in ("original", "edited"):
            rs = [r for r in rows if r["study"] == "neon-curie" and r["arm"] == arm and r["mask_level_requested"] == level
                  and (wave == "pooled" or r["wave"] == wave)]
            cell[arm] = rs
        n = len(cell["original"])
        if n != len(cell["edited"]) or n == 0:
            raise ValueError(f"unequal or empty stratum at {level}% ({wave})")
        k = {arm: sum(outcome(r) for r in rs) for arm, rs in cell.items()}
        strata.append((k["original"], k["edited"], n))
    return strata


def faithful(r):
    if r["faithful_recomputed"] is None:
        raise ValueError(f"undecided read {r['study']} {r['arm']} {r['mask_level_requested']}")
    return r["faithful_recomputed"]


def grade3(r):
    return int(r["grade"] == 3)


def results(rows, svg):
    """Return list of (claim, printed, recomputed, ok)."""
    out = []

    def add(claim, printed, value, ok):
        out.append({"claim": claim, "printed": printed, "recomputed": value, "ok": bool(ok)})

    # --- Neon, two Curie clues
    for arm, printed in (("original", 29), ("edited", 18)):
        rs = [r for r in rows if r["study"] == "neon-curie" and r["arm"] == arm]
        k = sum(faithful(r) for r in rs)
        add(f"Neon {arm}: faithful recoveries / reads (pooled)", f"{printed}/100", f"{k}/{len(rs)}", k == printed and len(rs) == 100)
        g = [r["grade"] for r in rs]
        printed_mean = {"original": 1.125, "edited": 0.870}[arm]
        level_means = [statistics.mean(r["grade"] for r in rs if r["mask_level_requested"] == lv) for lv in LEVELS]
        m = statistics.mean(level_means)
        add(f"Neon {arm}: mean benchmark grade (equal level weights)", printed_mean, round(m, 4), abs(m - printed_mean) < 5e-4)
        k3 = sum(grade3(r) for r in rs)
        add(f"Neon {arm}: grade-3 count", {"original": 29, "edited": 20}[arm], k3, k3 == {"original": 29, "edited": 20}[arm])
    d, lo, hi, p = stratified_effect(neon_strata(rows, "pooled", faithful))
    add("Neon faithful difference, pooled (pp)", -11, round(100 * d, 1), round(100 * d) == -11)
    add("Neon faithful difference 95% interval (pp)", "-20.2 to -0.7", f"{100*lo:.1f} to {100*hi:.1f}",
        round(100 * lo, 1) == -20.2 and round(100 * hi, 1) == -0.7)
    add("Neon faithful conditional two-sided p", 0.017, round(p, 4), round(p, 3) == 0.017)
    for wave, printed in (("initial", -8), ("additional", -14)):
        d2, lo2, hi2, p2 = stratified_effect(neon_strata(rows, wave, faithful))
        add(f"Neon faithful difference, {wave} five draws (pp)", printed, round(100 * d2, 1), round(100 * d2) == printed)
    d3, lo3, hi3, p3 = stratified_effect(neon_strata(rows, "pooled", grade3))
    add("Neon grade-3 difference (pp)", -9, round(100 * d3, 1), round(100 * d3) == -9)
    add("Neon grade-3 difference 95% interval (pp)", "-18.4 to +1.2", f"{100*lo3:.1f} to {100*hi3:+.1f}",
        round(100 * lo3, 1) == -18.4 and round(100 * hi3, 1) == 1.2)

    # --- Carbon two-clue study (827-word Curie, 370-word Cleopatra)
    def carbon(arm, level):
        rs = [r for r in rows if r["study"] == "carbon-two-clue" and r["arm"] == arm and r["mask_level_requested"] == level]
        return sum(faithful(r) for r in rs), len(rs)

    for level in range(10, 61, 10):
        k, n = carbon("D3", level)
        add(f"Carbon 827-word Curie, {level}%", "5/5", f"{k}/{n}", (k, n) == (5, 5))
    k, n = carbon("D3", 70)
    add("Carbon 827-word Curie, 70%", "2/5", f"{k}/{n}", (k, n) == (2, 5))
    for level in (80, 90, 100):
        k, n = carbon("D3", level)
        add(f"Carbon 827-word Curie, {level}%", "0/5", f"{k}/{n}", (k, n) == (0, 5))
    k, n = carbon("F2", 0)
    add("Carbon 370-word Cleopatra, unmasked controls", "3/3 (all three controls)", f"{k}/{n}", (k, n) == (3, 3))
    for level, printed in ((10, (2, 5)), (20, (1, 5))):
        k, n = carbon("F2", level)
        add(f"Carbon 370-word Cleopatra, {level}%", f"{printed[0]}/{printed[1]}", f"{k}/{n}", (k, n) == printed)
    for level in range(30, 101, 10):
        k, n = carbon("F2", level)
        add(f"Carbon 370-word Cleopatra, {level}%", "0/5", f"{k}/{n}", (k, n) == (0, 5))

    # --- Neon humanity passage
    rs = [r for r in rows if r["study"] == "neon-humanity"]
    k = sum(faithful(r) for r in rs)
    m = statistics.mean(r["grade"] for r in rs)
    add("Neon humanity: complete-question recoveries", "0/50", f"{k}/{len(rs)}", k == 0 and len(rs) == 50)
    add("Neon humanity: mean grade", 0.71, round(m, 4), abs(m - 0.71) < 5e-3 and round(m, 2) == 0.71)
    words174 = {r["clue_words"] for r in rs}
    add("Neon humanity: passage length (words)", 174, sorted(words174), words174 == {174})

    # --- decimal channel
    for study, printed in (("decimal-64", 1), ("decimal-256", 0)):
        rs = [r for r in rows if r["study"] == study and r["reported_in_preprint"]]
        k = sum(faithful(r) for r in rs)
        levels = sorted({r["mask_level_requested"] for r in rs})
        add(f"Decimal {study}: exact word-sequence recoveries at 75-95%", f"{printed}/50", f"{k}/{len(rs)} (levels {levels})",
            k == printed and len(rs) == 50 and levels == [75, 80, 85, 90, 95])

    # --- masked SVG cohort
    orig = [r for r in svg if r["cohort"].startswith("original 120")]
    a = sum(int(r["assignments"]) for r in orig)
    s = sum(int(r["svg_returned"]) for r in orig)
    add("Masked-image cohort: assignments that returned an SVG", "105/120", f"{s}/{a}", (s, a) == (105, 120))
    return out


def extras(rows, svg):
    """Numbers the preprint does not print but a reader needs (descriptive; no pass/fail)."""
    ex = {}
    for wave in ("initial", "additional", "pooled"):
        for name, levels in (("all levels", LEVELS), ("prespecified low levels 5-25%", LOW)):
            for label, outcome in (("faithful", faithful), ("grade 3", grade3)):
                st = neon_strata(rows, wave, outcome, levels)
                d, lo, hi, p = stratified_effect(st)
                ex[f"Neon {label} effect, {wave}, {name}"] = {
                    "original": f"{sum(a for a,_,_ in st)}/{sum(n for *_, n in st)}",
                    "edited": f"{sum(b for _,b,_ in st)}/{sum(n for *_, n in st)}",
                    "delta_pp": round(100 * d, 1), "ci95_pp": [round(100 * lo, 1), round(100 * hi, 1)], "p_two_sided": round(p, 4)}
    # sensitivity: count the two edited "won the Nobel Prize for discovering penicillin" guesses as faithful
    alt = copy.deepcopy(rows)
    flipped = 0
    for r in alt:
        if r["study"] == "neon-curie" and r["arm"] == "edited" and r["grade"] == 3 and r["faithful_recomputed"] == 0:
            r["faithful_recomputed"] = 1
            flipped += 1
    d, lo, hi, p = stratified_effect(neon_strata(alt, "pooled", faithful))
    ex["Neon faithful effect if the grade-3 edited guesses rejected by the blind reviewer were accepted"] = {
        "flipped": flipped, "delta_pp": round(100 * d, 1), "ci95_pp": [round(100 * lo, 1), round(100 * hi, 1)], "p_two_sided": round(p, 4)}
    # per-level curves
    curves = {}
    for study in ("neon-curie", "neon-humanity", "carbon-two-clue", "decimal-64", "decimal-256"):
        for arm in sorted({r["arm"] for r in rows if r["study"] == study}):
            rs = [r for r in rows if r["study"] == study and r["arm"] == arm and r["reported_in_preprint"]]
            curve = {}
            for level in sorted({r["mask_level_requested"] for r in rs}):
                cell = [r for r in rs if r["mask_level_requested"] == level]
                grades = [r["grade"] for r in cell if r.get("grade") is not None]
                curve[level] = {"reads": len(cell), "faithful": sum(faithful(r) for r in cell),
                                "grade3": sum(g == 3 for g in grades) if grades else None,
                                "mean_grade": round(statistics.mean(grades), 3) if grades else None}
            curves[f"{study}/{arm}"] = curve
    ex["curves"] = curves
    # SVG returns at 100% masking (no words in the input) and by prompt version
    orig = [r for r in svg if r["cohort"].startswith("original 120")]
    ex["svg returned at 100% masking"] = {r["model"]: f"{r['svg_returned']}/{r['assignments']} ({r['prompt_version']})"
                                         for r in orig if r["mask_level"] == "100"}
    by_version = Counter()
    for r in orig:
        by_version[(r["prompt_version"], "returned")] += int(r["svg_returned"])
        by_version[(r["prompt_version"], "assigned")] += int(r["assignments"])
    ex["svg returned by prompt version"] = {v: f"{by_version[(v,'returned')]}/{by_version[(v,'assigned')]}"
                                           for v in sorted({k[0] for k in by_version})}
    return ex


def report(rows, svg, quiet=False):
    res = results(rows, svg)
    if not quiet:
        width = max(len(r["claim"]) for r in res)
        for r in res:
            print(f"{'PASS' if r['ok'] else 'FAIL'}  {r['claim']:<{width}}  printed {r['printed']!s:<26} recomputed {r['recomputed']}")
    return res


def selftest(rows, svg):
    """Each mutation must make at least one check fail; otherwise the check could not have failed."""
    mutations = []

    def m1(rs, sv):  # one more original recovery
        r = next(r for r in rs if r["study"] == "neon-curie" and r["arm"] == "original" and r["faithful_recomputed"] == 0)
        r["faithful_recomputed"] = 1
    mutations.append(("flip one Neon original non-recovery to recovered", m1))

    def m2(rs, sv):  # drop a read
        rs.remove(next(r for r in rs if r["study"] == "carbon-two-clue" and r["arm"] == "D3" and r["mask_level_requested"] == 70))
    mutations.append(("drop one Carbon 70% read", m2))

    def m3(rs, sv):
        r = next(r for r in rs if r["study"] == "decimal-256")
        r["faithful_recomputed"] = 1
    mutations.append(("mark one 256-digit read as recovered", m3))

    def m4(rs, sv):
        r = next(r for r in rs if r["study"] == "neon-humanity")
        r["grade"] = 3.0
    mutations.append(("raise one humanity grade to 3", m4))

    def m5(rs, sv):
        r = next(r for r in sv if r["cohort"].startswith("original 120") and int(r["svg_returned"]) > 0)
        r["svg_returned"] = str(int(r["svg_returned"]) - 1)
    mutations.append(("remove one returned SVG", m5))

    def m6(rs, sv):
        r = next(r for r in rs if r["study"] == "neon-curie" and r["arm"] == "edited" and r["wave"] == "additional"
                 and r["faithful_recomputed"] == 1)
        r["faithful_recomputed"] = 0
    mutations.append(("flip one Neon edited recovery in the second five draws", m6))

    all_ok = True
    for name, fn in mutations:
        rs, sv = copy.deepcopy(rows), copy.deepcopy(svg)
        fn(rs, sv)
        failed = [r["claim"] for r in report(rs, sv, quiet=True) if not r["ok"]]
        caught = bool(failed)
        all_ok &= caught
        print(f"{'CAUGHT' if caught else 'MISSED'}  {name}: {len(failed)} check(s) failed; first: {failed[:2]}")
    return all_ok


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--json", type=Path, help="write the recomputed table and extras to this JSON file")
    args = parser.parse_args()
    rows, svg = load(args.data)
    if args.selftest:
        sys.exit(0 if selftest(rows, svg) else 1)
    res = report(rows, svg)
    ex = extras(rows, svg)
    if args.json:
        args.json.write_text(json.dumps({"printed_vs_recomputed": res, "extras": ex}, indent=1, ensure_ascii=False))
    print(f"\n{sum(r['ok'] for r in res)}/{len(res)} printed numbers reproduced")
    sys.exit(0 if all(r["ok"] for r in res) else 1)


if __name__ == "__main__":
    main()
