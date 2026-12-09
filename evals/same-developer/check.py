#!/usr/bin/env python3
"""Check the same-developer term: the global rating model's estimate and where it comes from, and the first
draft's per-grid model fitted on each grid alone.

Part 1, the headline (data/analysis/global/same_developer.json). This script does not import
tools/global_ratings.py. It reads data/benchmark/ itself, builds the global model from its specification
(data/analysis/global/README.md, section 1) with its own index arrays and scipy's L-BFGS-B, adds unpenalised
same-developer indicators, and recomputes:
  - the term over all graded readings of the final-prompt runs (same model counted as same developer);
  - the term split by effort (both players at low, otherwise) and by developer;
  - the term with reader failures (refusals, cut replies, unreadable replies) scored 0 in one joint fit;
  - the term on the two fixed grids only;
  - the reader refusal counts by developer and pairing;
and compares each with same_developer.json (tolerance 0.05 rating points, counts exactly). The intervals and
permutation p-values need bootstraps and shuffles; they are compared with expected.json, which froze them.
Part 2: the first draft's model (tools/ratings.py) fitted on each grid alone, as before.

    python3 -B evals/same-developer/check.py          # a few seconds
    python3 -B evals/same-developer/check.py --full   # also the per-grid bootstrap interval and shuffle test (about 90 s)
    python3 -B evals/same-developer/check.py --data DIR --published DIR   # on other copies of data/benchmark/ and
                                                                          # data/analysis/global/ (e.g. corrupted ones)

Needs numpy and scipy. Exit code 1 on any mismatch.
"""
import argparse
import csv
import json
import math
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import ratings  # noqa: E402

TOL = 0.01         # rating points, part 2
TOL_GLOBAL = 0.05  # rating points, part 1
C = math.log(10) / 40.0
LEVELS = ["low", "medium", "high", "xhigh", "max"]
# the shrinkage scales chosen by cross-validation, read from the published cv.json so that the check follows the choice
_CHOSEN = json.loads((ROOT / "data" / "analysis" / "global" / "cv.json").read_text(encoding="utf-8"))["chosen"]
TAU_U, TAU_W = float(_CHOSEN["tau_u"]), float(_CHOSEN["tau_w"])
READER_FAILURES = ("decoder_refused", "decoder_out_of_tokens", "decoder_unreadable")
WRITER_FAILURES = ("encoder_refused", "encoder_out_of_tokens")


def load(bench: Path):
    """Every assignment of the ordinary vocabularies in the final-prompt runs, and the developer of each model."""
    final = {s["run"]: s["final"] for s in json.loads((bench / "sources.json").read_text(encoding="utf-8"))}
    labs = {m["id"]: m["lab"] for m in json.loads((bench / "models.json").read_text(encoding="utf-8"))}
    grids = {g["id"]: set(g["source_runs"]) for g in json.loads((bench / "rating_sets.json").read_text(encoding="utf-8"))}
    with (bench / "games.csv").open(encoding="utf-8", newline="") as fh:
        rows = [r for r in csv.DictReader(fh)
                if r["vocabulary"] in ("person-do-thing", "thing-do-thing") and final[r["source_run"]] and r.get("counted", "1") != "0"]
    return rows, labs, grids["low"] | grids["high"]


def fit(rows, covariates):
    """The global model plus unpenalised covariates (0/1 per reading); returns each covariate in rating points."""
    W = sorted({(r["encoder_model"], r["encoder_effort"]) for r in rows})
    R = sorted({(r["decoder_model"], r["decoder_effort"]) for r in rows})
    mw, mr = sorted({m for m, _ in W}), sorted({m for m, _ in R})
    tq = sorted({r["question_id"] for r in rows})
    up, wp = [p for p in W if p[1] != "low"], [p for p in R if p[1] != "low"]
    lw = [a for a in LEVELS[1:] if any(p[1] == a for p in W)]
    lr = [b for b in LEVELS[1:] if any(p[1] == b for p in R)]
    names = sorted(covariates)
    sizes = [len(mw), len(mr), len(lw), len(lr), len(up), len(wp), len(tq), 1, len(names)]
    off = np.cumsum([0] + sizes)
    upi, wpi = {p: k for k, p in enumerate(up)}, {p: k for k, p in enumerate(wp)}
    idx = {
        0: np.array([mw.index(r["encoder_model"]) for r in rows]),
        1: np.array([mr.index(r["decoder_model"]) for r in rows]),
        2: np.array([lw.index(r["encoder_effort"]) if r["encoder_effort"] in lw else -1 for r in rows]),
        3: np.array([lr.index(r["decoder_effort"]) if r["decoder_effort"] in lr else -1 for r in rows]),
        4: np.array([upi.get((r["encoder_model"], r["encoder_effort"]), -1) for r in rows]),
        5: np.array([wpi.get((r["decoder_model"], r["decoder_effort"]), -1) for r in rows]),
    }
    kq = np.array([tq.index(r["question_id"]) for r in rows])
    v20 = np.array([1.0 if r["vocabulary"] == "thing-do-thing" else 0.0 for r in rows])
    X = np.array([covariates[k] for k in names], dtype=float).reshape(len(names), len(rows))
    y = np.array([float(r["score"]) / 3.0 for r in rows])
    n = len(y)
    prec = np.zeros(off[-1])
    prec[off[0]:off[2]] = 1 / (30 * C) ** 2      # e_i, d_j: scale 30
    prec[off[4]:off[5]] = 1 / (TAU_U * C) ** 2   # u_(i,a)
    prec[off[5]:off[6]] = 1 / (TAU_W * C) ** 2   # w_(j,b)
    prec[off[7]] = 1 / (100 * C) ** 2            # vocabulary handicap: scale 100
    sq2 = (30 * C) ** 2                          # centred target difficulties: scale 30

    def gather(theta, block):
        seg, ix = theta[off[block]:off[block + 1]], idx[block]
        out = np.zeros(n)
        ok = ix >= 0
        out[ok] = seg[ix[ok]]
        return out

    def f_and_g(theta):
        z = sum(gather(theta, b) for b in range(6)) - theta[off[6]:off[7]][kq] - theta[off[7]] * v20
        z = z + theta[off[8]:off[9]] @ X
        q = theta[off[6]:off[7]]
        qc = q - q.mean()
        f = float(np.sum(np.logaddexp(0, z) - y * z)) + 0.5 * float(np.sum(prec * theta * theta)) + 0.5 * float(qc @ qc) / sq2
        res = 1 / (1 + np.exp(-z)) - y
        g = prec * theta
        for b in range(6):
            ok = idx[b] >= 0
            if sizes[b]:
                g[off[b]:off[b + 1]] += np.bincount(idx[b][ok], res[ok], sizes[b])
        g[off[6]:off[7]] += -np.bincount(kq, res, sizes[6]) + qc / sq2
        g[off[7]] += -float(res @ v20)
        g[off[8]:off[9]] += X @ res
        return f, g

    out = minimize(f_and_g, np.zeros(off[-1]), jac=True, method="L-BFGS-B",
                   options={"ftol": 1e-15, "gtol": 1e-10, "maxiter": 50000, "maxcor": 50})
    th = out.x / C
    return {k: float(th[off[8] + i]) for i, k in enumerate(names)}


def part_one(bench: Path, published: Path, want: dict, compare) -> int:
    rows, labs, grid_runs = load(bench)
    graded = [r for r in rows if r["outcome"] == "played"]
    same = [1.0 if r["relation"] != "cross_developer" else 0.0 for r in graded]
    both_low = [1.0 if r["encoder_effort"] == "low" and r["decoder_effort"] == "low" else 0.0 for r in graded]
    pub = json.loads((published / "same_developer.json").read_text(encoding="utf-8"))
    n = 0

    def against_file(name, got, value):
        compare(f"global.{name} (same_developer.json)", got, value, TOL_GLOBAL)

    compare("global.graded_readings", len(graded), pub["graded_readings"], 0)
    compare("global.same_developer_readings", int(sum(same)), pub["same_developer_readings"], 0)
    n += 2
    against_file("estimate", fit(graded, {"same": same})["same"], pub["estimate"])
    n += 1
    split = fit(graded, {"same_dev_both_low": [s * b for s, b in zip(same, both_low)],
                         "same_dev_not_both_low": [s * (1 - b) for s, b in zip(same, both_low)]})
    for k, v in split.items():
        against_file(f"by_effort.{k}", v, pub["decomposition"]["by_effort"][k]["estimate"])
        n += 1
    devs = sorted(set(labs.values()))
    split = fit(graded, {f"same_dev_{d}": [s * (1.0 if labs[r["encoder_model"]] == d else 0.0) for s, r in zip(same, graded)]
                         for d in devs})
    for k, v in split.items():
        against_file(f"by_developer.{k}", v, pub["decomposition"]["by_developer"][k]["estimate"])
        n += 1
    with_failures = [r if r["outcome"] == "played" else dict(r, score="0") for r in rows
                     if r["outcome"] == "played" or r["outcome"] in READER_FAILURES]
    sf = [1.0 if r["relation"] != "cross_developer" else 0.0 for r in with_failures]
    against_file("with_reader_failures_scored_0_joint_fit", fit(with_failures, {"same": sf})["same"],
                 pub["with_reader_failures_scored_0_joint_fit"])
    two = [r for r in graded if r["source_run"] in grid_runs]
    against_file("global_model_on_the_two_grids_only",
                 fit(two, {"same": [1.0 if r["relation"] != "cross_developer" else 0.0 for r in two]})["same"],
                 pub["global_model_on_the_two_grids_only"])
    n += 2
    refusal = defaultdict(lambda: [0, 0])
    for r in rows:
        if r["outcome"] in WRITER_FAILURES:
            continue
        key = f"{labs[r['decoder_model']]}|{'same' if r['relation'] != 'cross_developer' else 'cross'}"
        refusal[key][0] += int(r["outcome"] == "decoder_refused")
        refusal[key][1] += 1
    for key, cell in pub["reader_refusal_rate_by_developer_and_pairing"].items():
        compare(f"global.refusals.{key}", refusal[key][0], cell["refused"], 0)
        compare(f"global.assigned.{key}", refusal[key][1], cell["assigned"], 0)
        n += 2
    # The published file against the values frozen in expected.json (the README prints these).
    flat = {"estimate": pub["estimate"], "ci95_message.lower": pub["ci95_message"][0],
            "ci95_message.upper": pub["ci95_message"][1], "permutation.p_two_sided": pub["permutation"]["p_two_sided"],
            "both_low.estimate": pub["decomposition"]["by_effort"]["same_dev_both_low"]["estimate"],
            "both_low.permutation_p": pub["decomposition"]["by_effort"]["same_dev_both_low"]["permutation_p_two_sided"],
            "anthropic.estimate": pub["decomposition"]["by_developer"]["same_dev_anthropic"]["estimate"],
            "openai.estimate": pub["decomposition"]["by_developer"]["same_dev_openai"]["estimate"],
            "with_reader_failures_scored_0": pub["with_reader_failures_scored_0_joint_fit"],
            "two_grids_only": pub["global_model_on_the_two_grids_only"],
            "jackknife_models_se": pub["jackknife_models_se"]}
    for k, v in flat.items():
        compare(f"global.{k} (expected.json)", v, want[k], 1e-9)
        n += 1
    return n


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--data", type=Path, default=ROOT / "data" / "benchmark")
    ap.add_argument("--published", type=Path, default=ROOT / "data" / "analysis" / "global")
    args = ap.parse_args()
    expected = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))
    bad = []

    def compare(name, got, want, tol=TOL):
        if abs(got - want) > tol:
            bad.append(f"MISMATCH {name}: expected {want}, got {got}")

    n = part_one(args.data, args.published, expected["global"], compare)
    if args.data.resolve() != (ROOT / "data" / "benchmark").resolve():
        print("part 2 (tools/ratings.py) reads data/benchmark/ only; skipped with --data")
    else:
        for grid in ("low", "high"):
            base = ratings.fit(ratings.load_grid(grid), False, 0, 0)
            with_term = ratings.fit(ratings.load_grid(grid), True, 0, 0)
            e = expected[grid]
            compare(f"{grid}.scored", base["scored_readings"], e["scored_readings"], 0)
            compare(f"{grid}.assigned", base["assigned_readings"], e["assigned_readings"], 0)
            compare(f"{grid}.clues", base["distinct_clues"], e["distinct_clues"], 0)
            compare(f"{grid}.same_developer_points", with_term["same_developer_points"], e["same_developer_points"])
            compare(f"{grid}.handicap", base["vocabulary_handicap"]["thing-do-thing"], e["vocabulary_handicap_base_model"])
            n += 5
            for model, want in e["combined_ratings_base_model"].items():
                compare(f"{grid}.{model}", base["ratings"][model]["combined"], want)
                n += 1
    if args.full:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "same_developer.json"
            subprocess.run([sys.executable, "-B", str(ROOT / "tools/ratings.py"), "--same-developer", "--boot", "1000",
                            "--permute", "2000", "--out", str(out)], check=True, capture_output=True)
            fresh = json.loads(out.read_text(encoding="utf-8"))
        stored = json.loads((ROOT / "data/analysis/same_developer.json").read_text(encoding="utf-8"))
        for grid in ("low", "high"):
            for key in ("same_developer_interval95", "same_developer_interval90"):
                for a, b, side in zip(fresh[grid][key], stored[grid][key], ("lower", "upper")):
                    compare(f"{grid}.{key}.{side}", a, b)
                    n += 1
            compare(f"{grid}.permutation.p", fresh[grid]["permutation"]["p_two_sided"], stored[grid]["permutation"]["p_two_sided"], 1e-4)
            n += 1
    for line in bad:
        print(line)
    print(f"same-developer: {n - len(bad)} of {n} numbers reproduce")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
