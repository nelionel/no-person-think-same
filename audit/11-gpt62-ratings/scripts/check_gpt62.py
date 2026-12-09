#!/usr/bin/env python3
"""Why are the GPT-6.2 models rated below their predecessors? Five checks.

The owner asked on 2026-11-30 whether the GPT-6.2 Astra and GPT-6.2 Sol ratings are accurate, suspecting
that uneven sampling had distorted them. This script reproduces every number in REPORT.md.

Checks 1-3 and 5 need only this repository. Check 4 reads the raw run logs of the private archive.

    python3 -B audit/11-gpt62-ratings/scripts/check_gpt62.py [--repo ~/UniversalSemanticTunneling]
"""
import argparse
import collections
import csv
import gzip
import json
import statistics
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import ratings  # noqa: E402

UNIT = np.log(10) / 40
OLD_NEW = [("openai/gpt-6-astra", "openai/gpt-6.2-astra"), ("openai/gpt-6.1-sol", "openai/gpt-6.2-sol")]
MODELS = [m for pair in OLD_NEW for m in pair]


def fit_with_covariates(scored, covs):
    """The paper's rating model plus unpenalised linear covariates (used only for the length adjustment)."""
    models = sorted({r["encoder_model"] for r in scored} | {r["decoder_model"] for r in scored})
    qs = sorted({r["question_id"] for r in scored})
    vs = ["person-do-thing"] + sorted({r["vocabulary"] for r in scored} - {"person-do-thing"})
    mi, qi, vi = ({k: i for i, k in enumerate(x)} for x in (models, qs, vs))
    e_ = np.array([mi[r["encoder_model"]] for r in scored])
    d_ = np.array([mi[r["decoder_model"]] for r in scored])
    q_ = np.array([qi[r["question_id"]] for r in scored])
    v_ = np.array([vi[r["vocabulary"]] for r in scored])
    y = np.array([float(r["score"]) / 3 for r in scored])
    n, k, m = len(models), len(qs), len(vs)
    X = np.column_stack(covs) if covs else np.zeros((len(y), 0))
    p = X.shape[1]

    def loss(th):
        e, d, pr, h, b = np.split(th, [n, 2 * n, 2 * n + k, 2 * n + k + m - 1])
        z = e[e_] + d[d_] - pr[q_] - np.r_[0.0, h][v_] + (X @ b if p else 0)
        reg = np.r_[e, d, pr - pr.mean(), h] / np.r_[np.full(2 * n + k, (30 * UNIT) ** 2), np.full(m - 1, (100 * UNIT) ** 2)]
        res = expit(z) - y
        g = np.r_[np.bincount(e_, weights=res, minlength=n), np.bincount(d_, weights=res, minlength=n),
                  -np.bincount(q_, weights=res, minlength=k), -np.bincount(v_, weights=res, minlength=m)[1:]] + reg
        if p:
            g = np.r_[g, X.T @ res]
        return float(np.sum(np.logaddexp(0, z) - y * z) + 0.5 * (reg @ th[: 2 * n + k + m - 1])), g

    o = minimize(loss, np.zeros(2 * n + k + m - 1 + p), jac=True, method="L-BFGS-B",
                 options={"ftol": 1e-13, "gtol": 1e-7, "maxiter": 3000})
    E = 100 + o.x[:n] / UNIT
    return {mm: float(E[i]) for mm, i in mi.items()}, [float(x) for x in o.x[2 * n + k + m - 1:] / UNIT]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, default=None, help="the private research archive (for check 4)")
    args = ap.parse_args()
    out = {}
    with (ROOT / "data/benchmark/games.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    sets = {s["id"]: set(s["source_runs"]) for s in json.loads((ROOT / "data/benchmark/rating_sets.json").read_text())}
    enc = {}
    with gzip.open(ROOT / "data/benchmark/encodings.jsonl.gz", "rt", encoding="utf-8") as f:
        for line in f:
            e = json.loads(line)
            enc[e["encoding_id"]] = e
    grid = {g: [r for r in rows if r["source_run"] in sets[g]] for g in ("low", "high")}

    # 1. the ratings, re-fitted independently from the flat export
    out["1_ratings"] = {}
    for g in ("low", "high"):
        fit = ratings.fit(grid[g], False, 0, 0)["ratings"]
        out["1_ratings"][g] = {m: fit[m] for m in MODELS}

    # 2. the design each model met: problems written, family mix, raw mean grades
    out["2_design"] = {}
    for g in ("low", "high"):
        d = {}
        for m in MODELS:
            w = [r for r in grid[g] if r["encoder_model"] == m]
            rd = [r for r in grid[g] if r["decoder_model"] == m]
            ws = [float(r["score"]) for r in w if r["outcome"] == "played"]
            rs = [float(r["score"]) for r in rd if r["outcome"] == "played"]
            d[m] = {
                "problems_written": len({(r["vocabulary"], r["question_id"]) for r in w}),
                "messages": len({r["encoding_id"] for r in w}),
                "family_mix_as_writer": dict(sorted(collections.Counter(r["family"] for r in w).items())),
                "readings_of_its_messages_graded": len(ws), "mean_grade_of_its_messages": round(statistics.mean(ws), 3),
                "its_readings_graded": len(rs), "mean_grade_as_reader": round(statistics.mean(rs), 3),
                "mean_message_words": round(statistics.mean(enc[i]["clue_words"] for i in {int(r["encoding_id"]) for r in w}), 1),
                "share_of_messages_with_a_struck_word": round(statistics.mean(
                    (enc[i]["clue_words_struck"] or 0) > 0 for i in {int(r["encoding_id"]) for r in w}), 3),
                "share_of_messages_with_zero_reported_reasoning_tokens": round(statistics.mean(
                    enc[i]["encoder_reasoning_tokens"] == 0 for i in {int(r["encoding_id"]) for r in w}), 3),
            }
        out["2_design"][g] = d
    out["2_design"]["high_grid_problems_written_per_model"] = dict(sorted(
        {m: len({(r["vocabulary"], r["question_id"]) for r in grid["high"] if r["encoder_model"] == m})
         for m in {r["encoder_model"] for r in grid["high"]}}.items(), key=lambda kv: kv[1]))

    # 3. high grid restricted to the problems the predecessor wrote
    out["3_common_problems_high"] = {}
    prob = lambda r: (r["vocabulary"], r["question_id"])  # noqa: E731
    for old, new in OLD_NEW:
        common = {prob(r) for r in grid["high"] if r["encoder_model"] == old}
        full = ratings.fit(grid["high"], False, 0, 0)["ratings"]
        sub = ratings.fit([r for r in grid["high"] if prob(r) in common], False, 0, 0)["ratings"]
        out["3_common_problems_high"][f"{old} vs {new}"] = {
            "problems_in_common": len(common),
            "combined_gap_full_grid": round(full[old]["combined"] - full[new]["combined"], 2),
            "combined_gap_common_problems": round(sub[old]["combined"] - sub[new]["combined"], 2),
            "writer_gap_full_grid": round(full[old]["writer"] - full[new]["writer"], 2),
            "writer_gap_common_problems": round(sub[old]["writer"] - sub[new]["writer"], 2),
            "reader_gap_full_grid": round(full[old]["reader"] - full[new]["reader"], 2),
            "reader_gap_common_problems": round(sub[old]["reader"] - sub[new]["reader"], 2),
        }

    # 5. does message length account for the writer gap? (descriptive: length is chosen by the model)
    out["5_length_adjustment"] = {}
    for g in ("low", "high"):
        sc = [r for r in grid[g] if r["outcome"] == "played"]
        lw = np.log(np.array([max(enc[int(r["encoding_id"])]["clue_words"] or 1, 1) for r in sc], dtype=float))
        lw -= lw.mean()
        base, _ = fit_with_covariates(sc, [])
        adj, coef = fit_with_covariates(sc, [lw])
        out["5_length_adjustment"][g] = {"points_per_e_fold_of_message_words": round(coef[0], 2)}
        for old, new in OLD_NEW:
            out["5_length_adjustment"][g][f"writer_gap {old} minus {new}"] = {
                "base": round(base[old] - base[new], 2), "length_adjusted": round(adj[old] - adj[new], 2)}

    # 4. request integrity from the raw logs
    if args.repo:
        runs = ["low-joiners-20261117"] + [f"high-joiners-p{i}-20261117" for i in (1, 2, 3)] + \
               [f"high-joiners-read-p{i}-20261117" for i in (1, 2, 3)]
        agg = collections.defaultdict(collections.Counter)
        for run in runs:
            for fname, key in (("encodings.jsonl", "encoder"), ("decodings.jsonl", "decoder")):
                with (args.repo.expanduser() / "runs" / run / fname).open(encoding="utf-8") as f:
                    for line in f:
                        r = json.loads(line)
                        pl = r.get(key) or {}
                        if pl.get("model") not in MODELS or r.get("error") is not None:
                            continue
                        a = agg[f"{pl['model']}@{pl['effort']} {key}"]
                        a["calls"] += 1
                        reas = (r.get("request") or {}).get("reasoning") or {}
                        a["effort_field_sent_as_planned"] += int(reas.get("effort") == pl["effort"])
                        a["downgraded_or_field_dropped"] += int(bool(r.get("downgrades")) or any(
                            (t or {}).get("dropped") for t in (r.get("tries") or [])))
                        a["zero_reported_reasoning_tokens"] += int(((r.get("usage") or {}).get("reasoning_tokens")) == 0)
                        a["host: " + str(r.get("provider"))] += 1
        out["4_request_integrity"] = {k: dict(sorted(v.items())) for k, v in sorted(agg.items())}
    else:
        out["4_request_integrity"] = "skipped: pass --repo to read the raw run logs"

    dst = ROOT / "audit/11-gpt62-ratings/data/gpt62_checks.json"
    dst.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
