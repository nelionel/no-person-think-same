"""Level-3 statistics sanity checks for the inferential statements in main.tex.

Usage: python3 -B scripts/stats_checks.py --repo ~/UniversalSemanticTunneling [--out data/stats_checks.json]

Requires the outputs of recount_erasure.py, recount_calibration.py, refit_ratings.py and recount_kimi.py in data/.
External inputs (ECI, NCRI, horizons, release dates) are read from docs/preprint/anc/external-indices.json and are
NOT re-verified here (no network); everything derived from them is recomputed with independent code.
"""
import argparse
import csv
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy import stats

D = Path(__file__).resolve().parent.parent / "data"


def load(name):
    return json.loads((D / name).read_bytes())


def fisher_ci(r, n, level=.95):
    z = np.arctanh(r)
    h = stats.norm.ppf(.5 + level / 2) / math.sqrt(n - 3)
    return [float(np.tanh(z - h)), float(np.tanh(z + h))]


def williams_t(r12, r13, r23, n):
    """Williams (1959) t for H0: rho12 = rho13 (dependent correlations sharing variable 1). df = n - 3."""
    det = 1 - r12 ** 2 - r13 ** 2 - r23 ** 2 + 2 * r12 * r13 * r23
    rbar = (r12 + r13) / 2
    t = (r12 - r13) * math.sqrt((n - 1) * (1 + r23) / (2 * (n - 1) / (n - 3) * det + rbar ** 2 * (1 - r23) ** 3))
    return float(t), float(2 * stats.t.sf(abs(t), n - 3))


def ols(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    X = np.c_[np.ones(len(x)), x]
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    res = y - X @ b
    return b, res


def pred_interval(x, y, x0, level=.95):
    x, y = np.asarray(x, float), np.asarray(y, float)
    b, res = ols(x, y)
    n = len(x)
    s = math.sqrt(res @ res / (n - 2))
    se = s * math.sqrt(1 + 1 / n + (x0 - x.mean()) ** 2 / ((x - x.mean()) ** 2).sum())
    t = stats.t.ppf(.5 + level / 2, n - 2)
    yhat = b[0] + b[1] * x0
    return {"pred": float(yhat), "s": s, "se_pred": se, "lo": float(yhat - t * se), "hi": float(yhat + t * se), "df": n - 2}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=D / "stats_checks.json")
    a = ap.parse_args()
    repo = a.repo.expanduser().resolve()
    out = {}

    # ---------------- C2 erasure: alternative units of analysis
    er = load("recount_erasure.json")
    pt = er["per_target"]
    clue_rows = json.loads((D / "recount_erasure.json").read_bytes())
    # clue-level: number of clues with >=1 intact success (all erased are 0)
    # rebuild per-clue intact counts from the receipts recount's cells is not stored; recompute from per-target + caps
    # via the dashboard-equivalent rows saved in recount_erasure (by_level only) -> recompute directly here:
    out["C2"] = {"conditional_probability": er["conditional_probability"],
                 "target_level": {"targets_favoring_intact": sum(1 for q, v in pt.items() if v["0"] > v["100"]),
                                  "ties": sum(1 for q, v in pt.items() if v["0"] == v["100"]),
                                  "sign_test_one_sided_p": 0.5 ** sum(1 for q, v in pt.items() if v["0"] > v["100"])},
                 "distinct_intact_messages": er["clues"], "distinct_erased_messages": er["checks"]["erased_cells_with_one_distinct_input"],
                 "reads_intact": er["intact"][1], "reads_erased": er["erased"][1]}
    # clue-level sign test from the request receipts (re-read the plan quickly)
    study = repo / "results/short-encodings-followup-20261118"
    jobs = json.loads((study / "noise-jobs.json").read_bytes())
    # faithful flags per job id from recount (stored only in aggregate) -> use dashboard shards, already proven identical
    site = repo / "site/review/short-followup"
    idx = json.loads((site / "noise-index.json").read_bytes())
    per_clue = {}
    for e in idx["rows"]:
        sh = json.loads((site / f"noise-{e['id']}.json").read_bytes())
        per_clue[e["id"]] = sum(d["faithful"] or 0 for d in sh["cells"]["0"]["draws"])
    k = sum(v > 0 for v in per_clue.values())
    out["C2"]["clue_level"] = {"clues_with_intact_success": k, "clues_without": len(per_clue) - k,
                               "sign_test_one_sided_p": 0.5 ** k,
                               "intact_success_distribution": dict(sorted(((str(m), sum(v == m for v in per_clue.values())) for m in (0, 1, 2))))}

    # ---------------- C3: why the expected count is what it is
    cal = load("recount_calibration.json")
    c3 = cal["C3"]
    out["C3"] = {"observed": c3["reader_and_writer_lab"]["observed"], "expected": c3["reader_and_writer_lab"]["expected"],
                 "guesses_matching_another_target": c3["guesses_accepted_for_a_different_target"],
                 "implied_mean_label_retention_among_matches": c3["reader_and_writer_lab"]["expected"] / c3["reader_and_writer_lab"]["observed"],
                 "mean_stratum_size": c3["reader_and_writer_lab"]["readings"] / c3["reader_and_writer_lab"]["strata"],
                 "permutation": c3["permutation_reader_and_writer_lab"],
                 "note": "No eligible guess is accepted for any target other than its own, so E = sum over matched guesses of "
                         "n_s(own label)/|s|: the reassignment expectation is the chance a correct guess keeps its own label in "
                         "a small stratum, not a measured common-answer rate."}

    # ---------------- C4: two-way (target x writer) bootstrap for the 33- vs 20-word contrast
    rows = list(csv.DictReader((repo / "runs/calibration-20261117/games.csv").open(encoding="utf-8-sig")))
    full = lambda r: r["outcome"] == "played" and float(r["score_played"]) == 3
    T = sorted({r["question_id"] for r in rows})
    W = sorted({r["encoder_model"] for r in rows})
    cell = defaultdict(lambda: [0, 0])
    for r in rows:
        if r["version"] in ("person-do-thing", "thing-do-thing"):
            c = cell[(r["version"], r["question_id"], r["encoder_model"])]
            c[0] += full(r)
            c[1] += 1
    A = np.zeros((2, len(T), len(W)))
    N = np.zeros((2, len(T), len(W)))
    for (v, t, w), (f, n) in cell.items():
        A[0 if v == "person-do-thing" else 1, T.index(t), W.index(w)] = f
        N[0 if v == "person-do-thing" else 1, T.index(t), W.index(w)] = n
    def diff(ti, wi):
        a = A[:, ti][:, :, wi].sum(axis=(1, 2))
        n = N[:, ti][:, :, wi].sum(axis=(1, 2))
        return a[0] / n[0] - a[1] / n[1]
    rng = np.random.default_rng(20261130)
    tw, to, wo = [], [], []
    for _ in range(20000):
        ti = rng.integers(0, len(T), len(T))
        wi = rng.integers(0, len(W), len(W))
        tw.append(diff(ti, wi))
        to.append(diff(ti, np.arange(len(W))))
        wo.append(diff(np.arange(len(T)), wi))
    out["C4"] = {"difference": float(diff(np.arange(len(T)), np.arange(len(W)))),
                 "target_only_95": np.quantile(to, [.025, .975]).tolist(),
                 "writer_only_95": np.quantile(wo, [.025, .975]).tolist(),
                 "target_and_writer_95": np.quantile(tw, [.025, .975]).tolist(),
                 "printed": [0.060, 0.203]}

    # ---------------- C7: bootstrap reproducibility and refusal sensitivity
    rf = load("refit_ratings.json")
    lo = rf["low"]
    shipped = json.loads((repo / "docs/preprint/anc/rating-sensitivity.json").read_bytes())
    z = lo["refusals_as_zero"]["ratings"]
    out["C7"] = {"printed_diff_90": [-4.11, 6.11], "shipped_seed_diff_90": shipped["low"]["difference_interval"],
                 "independent_resampler_diff_90": lo["bootstrap"]["diff_90"],
                 "share_of_draws_fable_above_carbon": lo["bootstrap"]["share_fable_above_carbon"],
                 "refusals_as_zero_top8": [(m, round(z[m]["pst"], 1), round(lo["ratings"][m]["pst"], 1)) for m in lo["refusals_as_zero"]["pst_rank"][:8]],
                 "archived_own_failures_as_zero": {m: {k: lo["archived"][m][k] for k in ("enc", "dec", "enc_own_failures_0", "dec_own_failures_0", "enc_refused_in_games", "dec_refused")}
                                                    for m in ("anthropic/claude-fable-5.2", "google/gemini-4-carbon", "openai/gpt-6-astra", "openai/gpt-6.2-astra")}}

    # ---------------- C8: external correlations (inputs external; recomputed independently)
    ext = json.loads((repo / "docs/preprint/anc/external-indices.json").read_bytes())
    M = ext["models"]
    myl = {m: r["pst"] for m, r in lo["ratings"].items()}
    myh = {m: r["pst"] for m, r in rf["high"]["ratings"].items()}
    def corr(key, grid="low", mine=False, need=()):
        sel = [r for r in M if (r[grid] is not None) and r[key] is not None and all(r[k] is not None for k in need)]
        x = np.array([r[key] for r in sel], float)
        if key == "horizon":
            x = np.log2(x)
        src = myl if grid == "low" else myh
        y = np.array([src[r["id"]] if mine else r[grid] for r in sel], float)
        return {"n": len(sel), "pearson": float(stats.pearsonr(x, y)[0]), "spearman": float(stats.spearmanr(x, y)[0])}
    c8 = {g: {k: corr(k, g) for k in ("eci", "ncri", "horizon")} for g in ("low", "high")}
    c8["low_unrounded_refit"] = {k: corr(k, "low", True) for k in ("eci", "ncri", "horizon")}
    c8["same23"] = {k: corr(k, "low", False, ("eci", "ncri")) for k in ("eci", "ncri")}
    common = [r for r in M if all(r[k] is not None for k in ("low", "eci", "ncri"))]
    y = np.array([r["low"] for r in common]); e = np.array([r["eci"] for r in common]); n_ = np.array([r["ncri"] for r in common])
    r_en = float(stats.pearsonr(e, n_)[0])
    res = lambda yy, xx: yy - np.polyval(np.polyfit(xx, yy, 1), xx)
    c8["eci_ncri_r"] = r_en
    c8["partial_pst_ncri_given_eci"] = float(stats.pearsonr(res(y, e), res(n_, e))[0])
    c8["partial_pst_eci_given_ncri"] = float(stats.pearsonr(res(y, n_), res(e, n_))[0])
    rp, rq = c8["same23"]["ncri"]["pearson"], c8["same23"]["eci"]["pearson"]
    c8["fisher95"] = {"ncri": fisher_ci(rp, 23), "eci": fisher_ci(rq, 23), "partial_ncri": fisher_ci(c8["partial_pst_ncri_given_eci"], 22),
                      "horizon10": fisher_ci(c8["low"]["horizon"]["pearson"], 10)}
    c8["williams_ncri_vs_eci"] = dict(zip(("t", "p_two_sided"), williams_t(rp, rq, r_en, 23)))
    # partial-correlation significance (df = n - 3)
    pr = c8["partial_pst_ncri_given_eci"]
    tpr = pr * math.sqrt(20 / (1 - pr ** 2))
    c8["partial_ncri_t_p"] = [tpr, float(2 * stats.t.sf(abs(tpr), 20))]
    labs = sorted({r["developer"] for r in M})
    def lodo(key):
        out_ = {}
        for lab in labs:
            sel = [r for r in M if r["low"] is not None and r[key] is not None and r["developer"] != lab]
            if len(sel) < len([r for r in M if r["low"] is not None and r[key] is not None]):
                x = np.array([r[key] for r in sel], float)
                if key == "horizon":
                    x = np.log2(x)
                out_[lab] = float(stats.pearsonr(x, [r["low"] for r in sel])[0])
        return out_
    c8["leave_developer_out"] = {k: lodo(k) for k in ("eci", "ncri")}
    c8["leave_developer_out_range"] = {k: [min(v.values()), max(v.values())] for k, v in c8["leave_developer_out"].items()}
    errs = defaultdict(list)
    for keys in (("eci",), ("ncri",)):
        for lab in sorted({r["developer"] for r in common}):
            tr = [r for r in common if r["developer"] != lab]
            te = [r for r in common if r["developer"] == lab]
            X = np.array([[1] + [r[k] for k in keys] for r in tr])
            b = np.linalg.lstsq(X, [r["low"] for r in tr], rcond=None)[0]
            errs[keys[0]] += list(np.array([[1] + [r[k] for k in keys] for r in te]) @ b - [r["low"] for r in te])
    c8["developer_heldout_rmse"] = {k: float(np.sqrt(np.mean(np.square(v)))) for k, v in errs.items()}
    c8["developers_in_23"] = {lab: sum(r["developer"] == lab for r in common) for lab in labs}
    c8["all_three"] = {k: corr(k, "low", False, ("eci", "ncri", "horizon")) for k in ("eci", "ncri", "horizon")}
    c8["horizon_methods"] = dict((m, sum(1 for r in M if r["low"] is not None and r["horizon"] is not None and r["horizon_source"]["method"] == m))
                                 for m in {r["horizon_source"]["method"] for r in M if r.get("horizon_source")})
    c8["horizon_developers"] = sorted({r["developer"] for r in M if r["low"] is not None and r["horizon"] is not None})
    c8["opus55_ncri_filler"] = [r.get("ncri_source") for r in M if r["id"] == "anthropic/claude-opus-5.5"]
    gpt6 = next(r for r in M if r["id"] == "openai/gpt-6-astra")
    c8["gpt6_astra_horizon"] = {"horizon": gpt6["horizon"], "source": gpt6.get("horizon_source")}
    c8["horizon_for"] = {m: next((r["horizon"] for r in M if r["id"] == m), None) for m in ("openai/gpt-6.2-astra", "moonshotai/kimi-k3.1-pro")}
    out["C8"] = c8

    # ---------------- C9: release regression, with y from this audit's joint refit
    J = rf["joint"]["request_checked"]["ratings"]
    nov = ext["astra_audit"]["november"]
    earlier, later = nov["earlier"], nov["later"]
    xe = [p["x"] for p in earlier]
    ye_mine = [J[p["model"]]["pst"] for p in earlier]
    ye_print = [p["y"] for p in earlier]
    c9 = {"cutoff": nov["cutoff"], "n_earlier": len(earlier), "x_range": [min(xe), max(xe)]}
    for tag, ye in (("mine", ye_mine), ("rounded_inputs", ye_print)):
        b, r_ = ols(xe, ye)
        loo = []
        for i in range(len(xe)):
            bb, _ = ols(xe[:i] + xe[i + 1:], ye[:i] + ye[i + 1:])
            loo.append(ye[i] - (bb[0] + bb[1] * xe[i]))
        preds = {}
        for p in later:
            obs = J[p["model"]]["pst"] if tag == "mine" else p["y"]
            pi = pred_interval(xe, ye, p["x"])
            preds[p["model"]] = {"x": p["x"], "observed": obs, "predicted": pi["pred"], "residual": obs - pi["pred"],
                                 "pi95": [pi["lo"], pi["hi"]], "t": (obs - pi["pred"]) / pi["se_pred"],
                                 "p_two_sided": float(2 * stats.t.sf(abs((obs - pi["pred"]) / pi["se_pred"]), pi["df"])),
                                 "residual_sd": pi["s"]}
        c9[tag] = {"slope": float(b[1]), "intercept": float(b[0]), "r": float(stats.pearsonr(xe, ye)[0]),
                   "loo_rmse": float(np.sqrt(np.mean(np.square(loo)))), "later": preds}
    # fixed low grid version
    ye_fixed = [lo["ratings"][p["model"]]["pst"] for p in earlier]
    c9["fixed_grid_residuals"] = {p["model"]: lo["ratings"][p["model"]]["pst"] - pred_interval(xe, ye_fixed, p["x"])["pred"] for p in later}
    # matched-effort roster (nine earlier models with low, high and xhigh composites in the joint fit)
    sup = lambda m, eff: (J.get(m if eff == "low" else f"{m}@{eff}") or {}).get("pst")
    roster = [p for p in earlier if all(sup(p["model"], e_) is not None for e_ in ("low", "high", "xhigh"))]
    ncri171 = next(r["ncri"] for r in M if r["id"] == "openai/gpt-6.2-astra")
    eff_res = {}
    for eff in ("low", "high", "xhigh"):
        xs = [p["x"] for p in roster]
        ys = [sup(p["model"], eff) for p in roster]
        obs = sup("openai/gpt-6.2-astra", eff)
        b, _ = ols(xs, ys)
        loo = []
        for i in range(len(xs)):
            bb, _ = ols(xs[:i] + xs[i + 1:], ys[:i] + ys[i + 1:])
            loo.append(obs - (bb[0] + bb[1] * ncri171))
        pi = pred_interval(xs, ys, ncri171)
        eff_res[eff] = {"observed": obs, "predicted": float(b[0] + b[1] * ncri171), "residual": float(obs - (b[0] + b[1] * ncri171)),
                        "loo_range": [min(loo), max(loo)], "pi95": [pi["lo"], pi["hi"]]}
    c9["matched_roster"] = {"n": len(roster), "openai": sum(p["model"].startswith("openai/") for p in roster),
                            "models": [p["model"] for p in roster], "ncri_range": [min(p["x"] for p in roster), max(p["x"] for p in roster)],
                            "by_effort": eff_res}
    # sequential (strictly earlier dates)
    dated = sorted(earlier + later, key=lambda p: (p["date"], p["model"]))
    seq = []
    for p in dated:
        prev = [q for q in dated if q["date"] < p["date"]]
        if len(prev) < 6:
            continue
        b, _ = ols([q["x"] for q in prev], [J[q["model"]]["pst"] for q in prev])
        seq.append({"model": p["model"], "date": p["date"], "n_prev": len(prev), "residual": J[p["model"]]["pst"] - (b[0] + b[1] * p["x"])})
    c9["sequential"] = seq
    c9["threshold_counts"] = {str(t): sum(s["n_prev"] >= t for s in seq) for t in (6, 8, 10, 12)}
    c9["two_largest_abs_at_threshold"] = {str(t): [s["model"] for s in sorted([s for s in seq if s["n_prev"] >= t], key=lambda s: -abs(s["residual"]))[:2]]
                                          for t in (6, 8, 10, 12)}
    out["C9"] = c9

    # ---------------- C11: rounding sensitivity of rho, and the permutation p (from recount_kimi)
    km = load("recount_kimi.json")
    sc = np.array([r["score"] for r in km["rows"]])
    q = np.array([lo["question_elo"][r["id"]] for r in km["rows"]])
    out["C11"] = {"rho_unrounded": float(stats.spearmanr(q, sc)[0]), "rho_rounded_0.1": float(stats.spearmanr(np.round(q, 1), sc)[0]),
                  "pearson": float(stats.pearsonr(q, sc)[0]), "pearson_fisher95": fisher_ci(float(stats.pearsonr(q, sc)[0]), 45),
                  "perm_p": km["correlations"]["low"]["perm_p_two_sided"],
                  "selection": {"targets_with_a_perfect_peer_clue": km["selection_rederived"]["targets_with_at_least_one_perfect_clue"],
                                "eligible_clues_total": km["selection_rederived"]["eligible_clues_total"]}}

    # ---------------- C14 Neon: post-hoc structure
    sc2 = load("secondary_checks.json")["neon"]["results"]
    out["C14"] = {"pooled": sc2["pooled"]["full"], "initial_hypothesis_generating": sc2["initial"]["full"],
                  "additional_confirmatory": sc2["extension"]["full"], "grade3_pooled": sc2["pooled"]["grade3"]}
    out["inputs_sha256"] = {n: hashlib.sha256((D / n).read_bytes()).hexdigest() for n in
                            ("recount_erasure.json", "recount_calibration.json", "refit_ratings.json", "recount_kimi.json", "secondary_checks.json")}
    a.out.write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps(out, indent=1, default=float)[:20000])


if __name__ == "__main__":
    main()
