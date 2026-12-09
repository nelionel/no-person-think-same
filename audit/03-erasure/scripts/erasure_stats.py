#!/usr/bin/env python3
"""Statistics for claim C2 from data/erasure_reads.jsonl alone (standard library only).

Prints JSON: the published contrast and its variants (archived read included, strings dropped, each judge),
target-level inference (exact sign test, sign-flip randomisation test and its inverted interval, t interval,
target / two-stage / clue-stratified bootstraps), naive read-level intervals, clustering diagnostics, the
registered per-clue threshold outcome, and benchmark-grade summaries by level.

Usage: python3 -B scripts/erasure_stats.py --reads data/erasure_reads.jsonl [--out data/erasure_stats.json]
"""
import argparse, itertools, json, math, random
from collections import defaultdict
from fractions import Fraction
from statistics import mean, stdev

TARGETS = ("H1", "H2", "H3", "F1", "F2", "D3")
CAPS = (25, 50, 100, 250, 500, 1000)
LEVELS = (0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100)
T975_DF5 = 2.5705818366147395  # Student t, 0.975 quantile, 5 df


def defs():
    return {
        "published": lambda r: r["published_faithful"],
        "judge_A": lambda r: r["judge_A_faithful"],
        "judge_B": lambda r: r["judge_B_faithful"],
        "all_agree": lambda r: r["all_judges_agree_faithful"],
        "benchmark_grade3": lambda r: int(r["benchmark_grade"] == 3),
    }


def cells(rows, f, include_archived=False):
    out = {}
    for t in TARGETS:
        for c in CAPS:
            cid = f"{t}-w{c:04d}"
            intact = [f(r) for r in rows if r["clue_id"] == cid and (r["arm"] == "intact" or (include_archived and r["arm"] == "archived_clean"))]
            erased = [f(r) for r in rows if r["clue_id"] == cid and r["arm"] == "erased"]
            out[cid] = {"target": t, "cap": c, "k0": sum(intact), "n0": len(intact), "k100": sum(erased), "n100": len(erased)}
    return out


def contrast(cl, targets=TARGETS):
    sel = [v for v in cl.values() if v["target"] in targets]
    deltas = [v["k0"] / v["n0"] - v["k100"] / v["n100"] for v in sel]
    by_t = {t: [v["k0"] / v["n0"] - v["k100"] / v["n100"] for v in sel if v["target"] == t] for t in targets}
    loo = [mean([d for v, d in zip(sel, deltas) if v["target"] != t]) for t in targets] if len(targets) > 1 else []
    p = Fraction(1)
    for v in sel:
        m = v["k0"] + v["k100"]
        if v["k100"] == 0:  # all successes on the intact side (the published statistic assumes this)
            p *= Fraction(math.comb(v["n0"], m), math.comb(v["n0"] + v["n100"], m))
        else:
            p = None
            break
    return {"intact": f"{sum(v['k0'] for v in sel)}/{sum(v['n0'] for v in sel)}",
            "erased": f"{sum(v['k100'] for v in sel)}/{sum(v['n100'] for v in sel)}",
            "delta_points": round(100 * mean(deltas), 4),
            "per_target_points": {t: round(100 * mean(d), 4) for t, d in by_t.items()},
            "per_target_counts": {t: [sum(v["k0"] for v in sel if v["target"] == t), sum(v["n0"] for v in sel if v["target"] == t),
                                      sum(v["k100"] for v in sel if v["target"] == t), sum(v["n100"] for v in sel if v["target"] == t)] for t in targets},
            "leave_one_target_out_points": [round(100 * min(loo), 4), round(100 * max(loo), 4)] if loo else None,
            "conditional_p": float(p) if p is not None else None,
            "conditional_p_exact": f"{p.numerator}/{p.denominator}" if p is not None and p.denominator < 10**60 else None,
            "clues_with_successes": sum(1 for v in sel if v["k0"] + v["k100"] > 0)}


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return (0.0, 1.0)
    ph = k / n
    den = 1 + z * z / n
    c = (ph + z * z / (2 * n)) / den
    h = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - h), min(1.0, c + h))


def newcombe(k1, n1, k2, n2):
    l1, u1 = wilson(k1, n1)
    l2, u2 = wilson(k2, n2)
    p1, p2 = k1 / n1, k2 / n2
    d = p1 - p2
    return (d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2))


def signflip_p(d, mu0=0.0, two_sided=True):
    x = [v - mu0 for v in d]
    obs = mean(x)
    stats = [mean(s * v for s, v in zip(signs, x)) for signs in itertools.product((1, -1), repeat=len(x))]
    if two_sided:
        return sum(1 for s in stats if abs(s) >= abs(obs) - 1e-12) / len(stats)
    return sum(1 for s in stats if s >= obs - 1e-12) / len(stats)


def signflip_interval(d, alpha=0.05, lo=-1.0, hi=1.0, step=0.0005):
    keep = [mu for mu in (lo + i * step for i in range(int((hi - lo) / step) + 1)) if signflip_p(d, mu) > alpha]
    return (min(keep), max(keep)) if keep else None


def boot(rng, n, stat):
    vals = sorted(stat() for _ in range(n))
    return (vals[int(0.025 * n)], vals[int(0.975 * n) - 1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reads", required=True)
    ap.add_argument("--out")
    ap.add_argument("--boot", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=20261130)
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(a.reads)]
    res = {}
    D = defs()
    # 1. published contrast and variants
    res["published"] = contrast(cells(rows, D["published"]))
    res["published_with_archived_read"] = contrast(cells(rows, D["published"], include_archived=True))
    res["statements_only"] = contrast(cells(rows, D["published"]), targets=("F1", "F2", "D3"))
    res["strings_only"] = contrast(cells(rows, D["published"]), targets=("H1", "H2", "H3"))
    for name in ("judge_A", "judge_B", "all_agree", "benchmark_grade3"):
        cl = cells(rows, D[name])
        res[name] = contrast(cl) if all(v["k100"] == 0 for v in cl.values()) else {
            "intact": f"{sum(v['k0'] for v in cl.values())}/72", "erased": f"{sum(v['k100'] for v in cl.values())}/180"}
    # 2. levels under each definition
    lv = {}
    for name, f in D.items():
        lv[name] = {}
        for L in LEVELS:
            sel = [r for r in rows if r["arm"] != "archived_clean" and r["mask_level"] == L]
            lv[name][str(L)] = f"{sum(f(r) for r in sel)}/{len(sel)}"
        sel = [r for r in rows if r["arm"] == "archived_clean"]
        lv[name]["archived_clean"] = f"{sum(f(r) for r in sel)}/{len(sel)}"
    res["levels"] = lv
    # benchmark grade by level and class
    g = {}
    for L in LEVELS:
        sel = [r for r in rows if r["arm"] != "archived_clean" and r["mask_level"] == L]
        g[str(L)] = {"mean_grade": round(mean(r["benchmark_grade"] for r in sel), 4),
                     "grade3": sum(r["benchmark_grade"] == 3 for r in sel), "n": len(sel),
                     "mean_grade_statements": round(mean(r["benchmark_grade"] for r in sel if r["target_class"] == "statement"), 4),
                     "mean_grade_strings": round(mean(r["benchmark_grade"] for r in sel if r["target_class"] == "string"), 4),
                     "grade_ge_2": sum(r["benchmark_grade"] >= 2 for r in sel)}
    sel = [r for r in rows if r["arm"] == "archived_clean"]
    g["archived_clean"] = {"mean_grade": round(mean(r["benchmark_grade"] for r in sel), 4), "grade3": sum(r["benchmark_grade"] == 3 for r in sel), "n": len(sel)}
    res["benchmark_grades_by_level"] = g
    # 3. target-level inference (published definition)
    cl = cells(rows, D["published"])
    d_t = [mean(v["k0"] / v["n0"] - v["k100"] / v["n100"] for v in cl.values() if v["target"] == t) for t in TARGETS]
    pos = sum(x > 0 for x in d_t); neg = sum(x < 0 for x in d_t); nz = pos + neg
    sign_one = sum(math.comb(nz, k) for k in range(pos, nz + 1)) / 2 ** nz
    se = stdev(d_t) / math.sqrt(len(d_t))
    rng = random.Random(a.seed)
    by_t = {t: [v["k0"] / v["n0"] - v["k100"] / v["n100"] for v in cl.values() if v["target"] == t] for t in TARGETS}
    tb = boot(rng, a.boot, lambda: mean(d_t[rng.randrange(6)] for _ in range(6)))
    two = boot(rng, a.boot, lambda: mean(mean(rng.choice(by_t[t]) for _ in range(6)) for t in (TARGETS[rng.randrange(6)] for _ in range(6))))
    strat = boot(rng, a.boot, lambda: mean(mean(rng.choice(by_t[t]) for _ in range(6)) for t in TARGETS))
    sfi = signflip_interval(d_t)
    res["target_level"] = {
        "target_deltas_points": dict(zip(TARGETS, [round(100 * x, 4) for x in d_t])),
        "mean_points": round(100 * mean(d_t), 4),
        "positive": pos, "negative": neg, "ties": len(d_t) - nz,
        "exact_sign_test_one_sided_p": sign_one, "exact_sign_test_two_sided_p": min(1.0, 2 * sign_one),
        "signflip_mean_test_two_sided_p": signflip_p(d_t), "signflip_mean_test_one_sided_p": signflip_p(d_t, two_sided=False),
        "signflip_inverted_95_interval_points": [round(100 * sfi[0], 2), round(100 * sfi[1], 2)] if sfi else None,
        "t_interval_95_points_df5": [round(100 * (mean(d_t) - T975_DF5 * se), 2), round(100 * (mean(d_t) + T975_DF5 * se), 2)],
        "target_bootstrap_95_points": [round(100 * tb[0], 2), round(100 * tb[1], 2)],
        "two_stage_bootstrap_95_points": [round(100 * two[0], 2), round(100 * two[1], 2)],
        "clue_bootstrap_within_targets_95_points": [round(100 * strat[0], 2), round(100 * strat[1], 2)],
        "bootstrap_draws": a.boot, "seed": a.seed}
    # 4. naive read-level intervals (treat 252 reads as independent: too narrow)
    res["naive_read_level"] = {"intact_wilson95": [round(x, 4) for x in wilson(37, 72)],
                               "erased_wilson95": [round(x, 4) for x in wilson(0, 180)],
                               "difference_newcombe95_points": [round(100 * x, 2) for x in newcombe(37, 72, 0, 180)]}
    # 5. clustering: intact pairs per clue
    pat = defaultdict(int)
    for v in cl.values():
        pat[f"{v['k0']}/2"] += 1
    p0 = 37 / 72
    # ANOVA-type ICC for binary outcomes with clusters of size 2
    ks = [v["k0"] for v in cl.values()]
    msb = sum(2 * (k / 2 - p0) ** 2 for k in ks) / (36 - 1)
    msw = sum(k * (1 - k / 2) ** 2 + (2 - k) * (k / 2) ** 2 for k in ks) / (72 - 36)
    icc = (msb - msw) / (msb + msw)
    same_guess = sum(1 for cid in cl if len({r["guess"] for r in rows if r["clue_id"] == cid and r["arm"] == "intact"}) == 1)
    res["clustering"] = {"intact_pair_patterns": dict(pat), "icc_intact": round(icc, 4),
                         "intact_pairs_with_identical_guess_text": same_guess,
                         "erased_distinct_guesses_per_clue_mean": round(mean(len({r["guess"] for r in rows if r["clue_id"] == cid and r["arm"] == "erased"}) for cid in cl), 3)}
    # 6. registered primary outcome: highest level with >=3/5 faithful, per clue
    reg = {}
    for name in ("published", "judge_A", "judge_B"):
        f = D[name]
        out = {}
        for cid in cl:
            hi = None; contig = 0; stop = False
            for L in LEVELS[1:]:
                k = sum(f(r) for r in rows if r["clue_id"] == cid and r["arm"] != "archived_clean" and r["mask_level"] == L)
                if k >= 3:
                    hi = L
                    if not stop:
                        contig = L
                else:
                    stop = True
            out[cid] = {"highest_majority": hi, "contiguous_from_10": contig}
        reg[name] = out
    res["registered_threshold_outcome"] = reg
    res["registered_threshold_summary"] = {name: {"clues_with_any_majority_level": sum(1 for v in o.values() if v["highest_majority"]),
                                                  "median_highest_majority_among_those": sorted(v["highest_majority"] for v in o.values() if v["highest_majority"])[len([1 for v in o.values() if v["highest_majority"]]) // 2] if any(v["highest_majority"] for v in o.values()) else None}
                                           for name, o in reg.items()}
    s = json.dumps(res, indent=1)
    if a.out:
        open(a.out, "w").write(s + "\n")
    print(s)


if __name__ == "__main__":
    main()
