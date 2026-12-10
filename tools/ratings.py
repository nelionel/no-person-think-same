#!/usr/bin/env python3
"""Role ratings from data/benchmark/games.csv, and the same-developer test.

An independent re-implementation of the first draft's rating model:

    y = score / 3 for a scored reading
    log10( mu / (1 - mu) ) = [ (E_i - 100) + (D_j - 100) - q_k - v_l + b * same_developer ] / 40

E_i: writer (encoder) rating of model i. D_j: reader (decoder) rating of model j. q_k: target
difficulty. v_l: vocabulary handicap (0 for the 33-word list). Gaussian penalties: scale 30 on the
model effects and on the centred target difficulties, scale 100 on the vocabulary handicaps.
The first draft's combined rating ("PST-Elo") was sqrt(E_i * D_i). This tool still reports it, as `combined`,
only so that tools/global_ratings.py can show that it reproduces the first draft. It is not PELO, the release's
combined rating, which is the mean (E_i + D_i) / 2 (audit finding A12-F12).

`b` is NOT in the original model. It is added here to ask one question the first draft did not:
do two models from the same developer understand each other better than models from different
developers, once each model's general skill as writer and reader is accounted for? b > 0 means a
same-developer advantage, in rating points (40 points = ten-fold odds). It is left unpenalised.

Uncertainty: clue bootstrap. Clues (encoder draws) are resampled with replacement within each
target; every reading of a drawn clue is kept together.

    python3 -B tools/ratings.py                    # point fits for the low and high grids
    python3 -B tools/ratings.py --same-developer   # adds b, with a bootstrap interval
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit

ROOT = Path(__file__).resolve().parent.parent
UNIT = np.log(10) / 40  # rating points -> natural-log odds


def load_grid(grid: str) -> list[dict]:
    sets = json.loads((ROOT / "data/benchmark/rating_sets.json").read_text(encoding="utf-8"))
    runs = set(next(s for s in sets if s["id"] == grid)["source_runs"])
    with (ROOT / "data/benchmark/games.csv").open(encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f) if r["source_run"] in runs]


def fit(rows: list[dict], same_developer: bool, boot: int, seed: int, lab_of: dict | None = None) -> dict:
    """`lab_of` (model id -> developer) overrides the recorded developers; used by the permutation test."""
    scored = [r for r in rows if r["outcome"] == "played"]
    models = sorted({r["encoder_model"] for r in scored} | {r["decoder_model"] for r in scored})
    questions = sorted({r["question_id"] for r in scored})
    vocabs = ["person-do-thing"] + sorted({r["vocabulary"] for r in scored} - {"person-do-thing"})
    mi = {k: i for i, k in enumerate(models)}
    qi = {k: i for i, k in enumerate(questions)}
    vi = {k: i for i, k in enumerate(vocabs)}
    enc = np.array([mi[r["encoder_model"]] for r in scored])
    dec = np.array([mi[r["decoder_model"]] for r in scored])
    q = np.array([qi[r["question_id"]] for r in scored])
    v = np.array([vi[r["vocabulary"]] for r in scored])
    clue = np.array([int(r["encoding_id"]) for r in scored])
    if lab_of is None:
        same = np.array([1.0 if r["relation"] != "cross_developer" else 0.0 for r in scored])
    else:
        same = np.array([1.0 if lab_of[r["encoder_model"]] == lab_of[r["decoder_model"]] else 0.0 for r in scored])
    y = np.array([float(r["score"]) / 3 for r in scored])
    n, k, m = len(models), len(questions), len(vocabs)
    n_extra = 1 if same_developer else 0

    def solve(w: np.ndarray, start: np.ndarray) -> np.ndarray:
        def loss(theta):
            e, d, prob, hand, extra = np.split(theta, [n, 2 * n, 2 * n + k, 2 * n + k + m - 1])
            hand_full = np.r_[0.0, hand]
            z = e[enc] + d[dec] - prob[q] - hand_full[v]
            if same_developer:
                z = z + extra[0] * same
            pq = prob - prob.mean()
            reg = np.r_[e, d, pq, hand] / np.r_[np.full(2 * n + k, (30 * UNIT) ** 2), np.full(m - 1, (100 * UNIT) ** 2)]
            f = float(w @ (np.logaddexp(0, z) - y * z) + 0.5 * (reg @ theta[: 2 * n + k + m - 1]))
            res = w * (expit(z) - y)
            grad = np.r_[
                np.bincount(enc, weights=res, minlength=n),
                np.bincount(dec, weights=res, minlength=n),
                -np.bincount(q, weights=res, minlength=k),
                -np.bincount(v, weights=res, minlength=m)[1:],
            ] + reg
            if same_developer:
                grad = np.r_[grad, float(res @ same)]
            return f, grad

        opt = minimize(loss, start, jac=True, method="L-BFGS-B", options={"ftol": 1e-13, "gtol": 1e-7, "maxiter": 2000})
        if not opt.success:
            raise RuntimeError(opt.message)
        return opt.x

    size = 2 * n + k + m - 1 + n_extra
    point = solve(np.ones(len(y)), np.zeros(size))
    E = 100 + point[:n] / UNIT
    D = 100 + point[n : 2 * n] / UNIT
    writers = {r["encoder_model"] for r in scored}
    readers = {r["decoder_model"] for r in scored}
    out = {
        "assigned_readings": len(rows),
        "scored_readings": len(scored),
        "distinct_clues": int(len(np.unique(clue))),
        "models": n,
        "same_or_same_developer_readings": int(same.sum()),
        "ratings": {
            name: {
                "writer": round(float(E[i]), 2) if name in writers else None,
                "reader": round(float(D[i]), 2) if name in readers else None,
                "combined": round(float(np.sqrt(E[i] * D[i])), 2) if name in writers and name in readers else None,
            }
            for i, name in enumerate(models)
        },
        "vocabulary_handicap": {vocabs[j + 1]: round(float(point[2 * n + k + j] / UNIT), 2) for j in range(m - 1)},
    }
    if same_developer:
        out["same_developer_points"] = round(float(point[-1] / UNIT), 3)
    if boot:
        rng = np.random.default_rng(seed)
        groups = [np.unique(clue[q == j]) for j in range(k)]
        cmax = clue.max() + 1
        draws_b, draws_pst = [], []
        for _ in range(boot):
            pick = np.concatenate([rng.choice(g, len(g), replace=True) for g in groups])
            w = np.bincount(pick, minlength=cmax)[clue].astype(float)
            est = solve(w, point)
            if same_developer:
                draws_b.append(est[-1] / UNIT)
            e, d = 100 + est[:n] / UNIT, 100 + est[n : 2 * n] / UNIT
            draws_pst.append(np.sqrt(e * d))
        out["bootstrap"] = {"draws": boot, "seed": seed, "unit": "clue, resampled within target"}
        if same_developer:
            b = np.array(draws_b)
            out["same_developer_interval90"] = [round(float(x), 3) for x in np.quantile(b, [0.05, 0.95])]
            out["same_developer_interval95"] = [round(float(x), 3) for x in np.quantile(b, [0.025, 0.975])]
            out["same_developer_share_of_draws_above_zero"] = round(float((b > 0).mean()), 4)
        pst = np.array(draws_pst)
        lo, hi = np.quantile(pst, [0.05, 0.95], axis=0)
        for i, name in enumerate(models):
            if out["ratings"][name]["combined"] is not None:
                out["ratings"][name]["combined_interval90"] = [round(float(lo[i]), 2), round(float(hi[i]), 2)]
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--same-developer", action="store_true")
    ap.add_argument("--boot", type=int, default=0, help="clue-bootstrap draws (0 = point fit only)")
    ap.add_argument("--seed", type=int, default=20261130)
    ap.add_argument("--grids", default="low,high")
    ap.add_argument("--permute", type=int, default=0,
                    help="permutation test for the same-developer term: shuffle developer labels over models N times")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    result = {}
    for grid in args.grids.split(","):
        result[grid] = fit(load_grid(grid), args.same_developer, args.boot, args.seed)
        r = result[grid]
        print(f"\n== {grid} grid: {r['scored_readings']} scored of {r['assigned_readings']} assigned; "
              f"{r['distinct_clues']} clues; {r['models']} models")
        top = sorted(((v["combined"], k) for k, v in r["ratings"].items() if v["combined"] is not None), reverse=True)
        for c, name in top[:8]:
            v = r["ratings"][name]
            print(f"  {name:38s} writer {v['writer']:6.1f} reader {v['reader']:6.1f} sqrt(E*D) of the first draft {c:6.1f}")
        print("  vocabulary handicap:", r["vocabulary_handicap"])
        if args.same_developer:
            print(f"  same-developer term: {r['same_developer_points']:+.2f} points on "
                  f"{r['same_or_same_developer_readings']} same-developer readings", r.get("same_developer_interval95", ""))
    if args.same_developer and args.permute:
        rng = np.random.default_rng(args.seed + 1)
        for grid in args.grids.split(","):
            rows = load_grid(grid)
            scored = [r for r in rows if r["outcome"] == "played"]
            lab = {}
            for r in scored:
                lab[r["encoder_model"]] = r["encoder_lab"]
                lab[r["decoder_model"]] = r["decoder_lab"]
            names = sorted(lab)
            labels = [lab[m] for m in names]
            observed = result[grid]["same_developer_points"]
            null = []
            for _ in range(args.permute):
                shuffled = dict(zip(names, rng.permutation(labels)))
                null.append(fit(rows, True, 0, args.seed, lab_of=shuffled)["same_developer_points"])
            null = np.array(null)
            p_two = float((np.sum(np.abs(null) >= abs(observed)) + 1) / (len(null) + 1))
            result[grid]["permutation"] = {
                "draws": args.permute, "what": "developer labels shuffled over models, group sizes kept",
                "null_mean": round(float(null.mean()), 3), "null_sd": round(float(null.std(ddof=1)), 3),
                "null_quantiles_2.5_97.5": [round(float(x), 3) for x in np.quantile(null, [0.025, 0.975])],
                "p_two_sided": round(p_two, 4)}
            print(f"  {grid}: permutation null mean {null.mean():+.2f} sd {null.std(ddof=1):.2f}; "
                  f"observed {observed:+.2f}; two-sided p = {p_two:.4f}")
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
