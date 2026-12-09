#!/usr/bin/env python3
"""Check the global rating model with an INDEPENDENT implementation, and the published files against it.

This script does not import tools/global_ratings.py. It reads data/benchmark/ itself, builds the primary fit
from the specification in data/analysis/global/README.md (section 1) with index arrays and scipy's L-BFGS-B
(the production code uses a sparse design matrix and Newton's method), and compares:

  1. counts (graded and assigned readings, messages, players) and connectivity (its own union-find);
  2. its own low-grid main-effects fit against the first draft's four combined ratings (tools/ratings.py);
  3. every player rating with 30 or more graded readings against data/analysis/global/players.csv,
     the low and high combined ratings against models.csv, and the eight effort effects and the vocabulary
     handicap against effort_effects.json (tolerance 0.05 rating points);
  4. the same numbers against expected.json (frozen when the analysis was published), to catch drift;
  5. the one rating per model of unified.csv, and the effort effects of unified.json, against its own fit of
     that model (the same model without a term for each model at each effort).
With --full it also re-runs the production cross-validation and checks that it still chooses the recorded
shrinkage scales (this part does use tools/global_ratings.py).

    python3 -B evals/ratings/check.py                    # about 20 seconds
    python3 -B evals/ratings/check.py --data DIR         # on another copy of data/benchmark/ (e.g. a corrupted one)
    python3 -B evals/ratings/check.py --full             # + the cross-validation (about 2 minutes)
    python3 -B evals/ratings/check.py --write-expected   # freeze expected.json (done once, at publication)

Exit code 1 on any mismatch. numpy and scipy only.
"""
import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
C = math.log(10) / 40.0
LEVELS = ["low", "medium", "high", "xhigh", "max"]
TOL = 0.05


def load(bench: Path):
    final = {s["run"]: s["final"] for s in json.loads((bench / "sources.json").read_text(encoding="utf-8"))}
    with (bench / "games.csv").open(encoding="utf-8", newline="") as fh:
        rows = [r for r in csv.DictReader(fh)
                if r["vocabulary"] in ("person-do-thing", "thing-do-thing") and final[r["source_run"]] and r.get("counted", "1") != "0"]
    return rows


def fit(rows, tau_u, tau_w, effort_terms=True, departures=True):
    """Penalised fractional-logit fit; returns dict of player ratings and effects (rating points).
    departures=False: no term for a model at one effort, so each model has one rating per role (the unified model)."""
    W = sorted({(r["encoder_model"], r["encoder_effort"]) for r in rows})
    R = sorted({(r["decoder_model"], r["decoder_effort"]) for r in rows})
    mw = sorted({m for m, _ in W})
    mr = sorted({m for m, _ in R})
    tq = sorted({r["question_id"] for r in rows})
    up = [p for p in W if p[1] != "low"] if effort_terms and departures else []
    wp = [p for p in R if p[1] != "low"] if effort_terms and departures else []
    lw = [a for a in LEVELS[1:] if any(p[1] == a for p in W)] if effort_terms else []
    lr = [b for b in LEVELS[1:] if any(p[1] == b for p in R)] if effort_terms else []
    sizes = [len(mw), len(mr), len(lw), len(lr), len(up), len(wp), len(tq), 1]
    off = np.cumsum([0] + sizes)
    ie = np.array([mw.index(r["encoder_model"]) for r in rows])
    jd = np.array([mr.index(r["decoder_model"]) for r in rows])
    upi = {p: k for k, p in enumerate(up)}
    wpi = {p: k for k, p in enumerate(wp)}
    ia = np.array([lw.index(r["encoder_effort"]) if r["encoder_effort"] in lw else -1 for r in rows])
    jb = np.array([lr.index(r["decoder_effort"]) if r["decoder_effort"] in lr else -1 for r in rows])
    iu = np.array([upi.get((r["encoder_model"], r["encoder_effort"]), -1) for r in rows])
    jw = np.array([wpi.get((r["decoder_model"], r["decoder_effort"]), -1) for r in rows])
    kq = np.array([tq.index(r["question_id"]) for r in rows])
    v20 = np.array([1.0 if r["vocabulary"] == "thing-do-thing" else 0.0 for r in rows])
    y = np.array([float(r["score"]) / 3.0 for r in rows])
    P = len(y)
    prec = np.zeros(off[-1])
    prec[off[0]:off[2]] = 1 / (30 * C) ** 2
    prec[off[4]:off[5]] = 1 / (tau_u * C) ** 2 if tau_u else 0
    prec[off[5]:off[6]] = 1 / (tau_w * C) ** 2 if tau_w else 0
    prec[off[7]] = 1 / (100 * C) ** 2
    sq2 = (30 * C) ** 2

    def take(theta, block, idx):
        seg = theta[off[block]:off[block + 1]]
        out = np.zeros(P)
        ok = idx >= 0
        out[ok] = seg[idx[ok]]
        return out

    def f_and_g(theta):
        z = (theta[off[0]:off[1]][ie] + theta[off[1]:off[2]][jd] + take(theta, 2, ia) + take(theta, 3, jb)
             + take(theta, 4, iu) + take(theta, 5, jw) - theta[off[6]:off[7]][kq] - theta[off[7]] * v20)
        q = theta[off[6]:off[7]]
        qc = q - q.mean()
        f = float(np.sum(np.logaddexp(0, z) - y * z)) + 0.5 * float(np.sum(prec * theta * theta)) + 0.5 * float(qc @ qc) / sq2
        r = 1 / (1 + np.exp(-z)) - y
        g = prec * theta
        g[off[0]:off[1]] += np.bincount(ie, r, sizes[0])
        g[off[1]:off[2]] += np.bincount(jd, r, sizes[1])
        for blk, idx in ((2, ia), (3, jb), (4, iu), (5, jw)):
            if sizes[blk]:
                ok = idx >= 0
                g[off[blk]:off[blk + 1]] += np.bincount(idx[ok], r[ok], sizes[blk])
        g[off[6]:off[7]] += -np.bincount(kq, r, sizes[6]) + qc / sq2
        g[off[7]] += -float(r @ v20)
        return f, g

    res = minimize(f_and_g, np.zeros(off[-1]), jac=True, method="L-BFGS-B",
                   options={"ftol": 1e-15, "gtol": 1e-10, "maxiter": 50000, "maxcor": 50})
    th = res.x / C
    out = {"grad_max": float(np.max(np.abs(f_and_g(res.x)[1])))}
    for (m, a) in W:
        val = 100 + th[off[0] + mw.index(m)]
        if a != "low" and effort_terms:
            val += th[off[2] + lw.index(a)] + (th[off[4] + upi[(m, a)]] if departures else 0.0)
        out[f"W|{m}|{a}"] = val
    for (m, b) in R:
        val = 100 + th[off[1] + mr.index(m)]
        if b != "low" and effort_terms:
            val += th[off[3] + lr.index(b)] + (th[off[5] + wpi[(m, b)]] if departures else 0.0)
        out[f"R|{m}|{b}"] = val
    for k, a in enumerate(lw):
        out[f"alpha|{a}"] = th[off[2] + k]
    for k, b in enumerate(lr):
        out[f"beta|{b}"] = th[off[3] + k]
    out["v|thing-do-thing"] = th[off[7]]
    return out


def components(rows):
    parent = {}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for r in rows:
        a, b = ("W", r["encoder_model"], r["encoder_effort"]), ("R", r["decoder_model"], r["decoder_effort"])
        parent.setdefault(a, a)
        parent.setdefault(b, b)
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    return len({find(x) for x in parent})


def compute(bench: Path, tau_u: float, tau_w: float) -> dict:
    allrows = load(bench)
    graded = [r for r in allrows if r["outcome"] == "played"]
    est = fit(graded, tau_u, tau_w)
    counts = defaultdict(int)
    for r in graded:
        counts[f"W|{r['encoder_model']}|{r['encoder_effort']}"] += 1
        counts[f"R|{r['decoder_model']}|{r['decoder_effort']}"] += 1
    low = [r for r in graded if r["source_run"] in ("coverage-20261117", "coverage-read2-20261117", "low-joiners-20261117")]
    lowfit = fit(low, 0, 0, effort_terms=False)
    lowgrid = {m: round(math.sqrt(lowfit[f"W|{m}|low"] * lowfit[f"R|{m}|low"]), 2) for m in
               ("anthropic/claude-fable-5.2", "google/gemini-4-carbon", "openai/gpt-6-astra", "openai/gpt-6.2-astra")}
    # one rating per model: effort is one effect shared by every model (tools/unified_ratings.py)
    uni = fit(graded, 0, 0, departures=False)
    models = sorted({r["encoder_model"] for r in graded} | {r["decoder_model"] for r in graded})
    unified = {}
    for m in models:
        # a model's rating is its low-effort value: 100 + its own term, whatever efforts it played
        w = uni.get(f"W|{m}|low")
        r_ = uni.get(f"R|{m}|low")
        if w is None:
            a0 = next(k.split("|")[2] for k in uni if k.startswith(f"W|{m}|"))
            w = uni[f"W|{m}|{a0}"] - uni[f"alpha|{a0}"]
        if r_ is None:
            b0 = next(k.split("|")[2] for k in uni if k.startswith(f"R|{m}|"))
            r_ = uni[f"R|{m}|{b0}"] - uni[f"beta|{b0}"]
        unified[m] = {"writer": round(w, 2), "reader": round(r_, 2), "rating": round(0.5 * (w + r_), 2)}
    unified_effects = {k: round(v, 2) for k, v in uni.items() if k.startswith(("alpha|", "beta|", "v|"))}
    return {"graded_readings": len(graded), "assigned_readings": len(allrows),
            "messages": len({r["encoding_id"] for r in graded}),
            "writer_players": sum(1 for k in est if k.startswith("W|")),
            "reader_players": sum(1 for k in est if k.startswith("R|")),
            "components": components(graded), "lowgrid_combined_sqrt": lowgrid,
            "effects": {k: round(v, 2) for k, v in est.items() if k.startswith(("alpha|", "beta|", "v|"))},
            "players_30_or_more": {k: round(v, 2) for k, v in est.items()
                                   if k.startswith(("W|", "R|")) and counts[k] >= 30},
            "all_players": {k: round(v, 3) for k, v in est.items() if k.startswith(("W|", "R|"))},
            "unified": unified, "unified_effects": unified_effects,
            "optimizer_grad_max": est["grad_max"]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=ROOT / "data" / "benchmark")
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--write-expected", action="store_true")
    ap.add_argument("--published", type=Path, default=ROOT / "data" / "analysis" / "global",
                    help="the published outputs to check (default data/analysis/global)")
    args = ap.parse_args()
    pub = args.published
    chosen = json.loads((pub / "cv.json").read_text(encoding="utf-8"))["chosen"]
    tau_u, tau_w = chosen["tau_u"], chosen["tau_w"]
    got = compute(args.data, tau_u, tau_w)
    if args.write_expected:
        frozen = {k: v for k, v in got.items() if k not in ("all_players", "optimizer_grad_max")}
        frozen.update({"tau_u": tau_u, "tau_w": tau_w})
        (HERE / "expected.json").write_text(json.dumps(frozen, indent=1) + "\n", encoding="utf-8")
        print("wrote", HERE / "expected.json")
        return 0
    want = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))
    bad, n = [], 0

    def cmp(name, a, b, tol=TOL):
        nonlocal n
        n += 1
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            if abs(a - b) > tol:
                bad.append(f"MISMATCH {name}: expected {b}, got {a}")
        elif a != b:
            bad.append(f"MISMATCH {name}: expected {b}, got {a}")

    # (4) against the frozen numbers
    cmp("expected.tau_u (cv.json chosen)", tau_u, want["tau_u"], 0)
    cmp("expected.tau_w (cv.json chosen)", tau_w, want["tau_w"], 0)
    for k in ("graded_readings", "assigned_readings", "messages", "writer_players", "reader_players", "components"):
        cmp(f"expected.{k}", got[k], want[k], 0)
    for m, v in want["lowgrid_combined_sqrt"].items():
        cmp(f"expected.lowgrid {m}", got["lowgrid_combined_sqrt"][m], v)
    for k, v in want["effects"].items():
        cmp(f"expected.{k}", got["effects"].get(k), v)
    for k, v in want["players_30_or_more"].items():
        cmp(f"expected.{k}", got["players_30_or_more"].get(k), v)
    # (2) the first draft's published low-grid combined ratings (tools/ratings.py, rounded to 0.1)
    for m, v in {"anthropic/claude-fable-5.2": 122.1, "google/gemini-4-carbon": 121.3, "openai/gpt-6-astra": 119.8,
                 "openai/gpt-6.2-astra": 113.2}.items():
        cmp(f"first-draft lowgrid {m}", got["lowgrid_combined_sqrt"][m], v, 0.051)
    # (3) the published files against this independent fit
    with (pub / "players.csv").open(encoding="utf-8", newline="") as fh:
        prow = list(csv.DictReader(fh))
    seen = set()
    for r in prow:
        key = ("W" if r["role"] == "writer" else "R") + f"|{r['model']}|{r['effort']}"
        seen.add(key)
        if int(r["graded"]) >= 30:
            cmp(f"players.csv {key}", float(r["rating"]), got["all_players"].get(key, float("nan")))
    for key in got["players_30_or_more"]:
        if key not in seen:
            bad.append(f"MISMATCH players.csv lacks {key}")
            n += 1
    with (pub / "models.csv").open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            m = r["model"]
            for lev in ("low", "high"):
                if r[f"combined_{lev}"]:
                    mine = 0.5 * (got["all_players"][f"W|{m}|{lev}"] + got["all_players"][f"R|{m}|{lev}"])
                    cmp(f"models.csv combined_{lev} {m}", float(r[f"combined_{lev}"]), mine)
    eff = json.loads((pub / "effort_effects.json").read_text(encoding="utf-8"))["model_based"]["a_graded_only"]
    for k, v in eff.items():
        role, lev = k.split("|")
        cmp(f"effort_effects.json {k}", v["estimate"], got["effects"][("alpha|" if role == "writer" else "beta|") + lev])
    # (5) one rating per model (tools/unified_ratings.py): the published table and effects against this fit, and
    #     this fit against the frozen numbers
    with (pub / "unified.csv").open(encoding="utf-8", newline="") as fh:
        urows = list(csv.DictReader(fh))
    cmp("unified.csv has every model", sorted(r["model"] for r in urows), sorted(got["unified"]), 0)
    cmp("unified.csv is in order of rating", [float(r["rating"]) for r in urows], sorted((float(r["rating"]) for r in urows), reverse=True), 0)
    for r in urows:
        for col in ("rating", "writer", "reader"):
            cmp(f"unified.csv {col} {r['model']}", float(r[col]), got["unified"].get(r["model"], {}).get(col, float("nan")))
    uj = json.loads((pub / "unified.json").read_text(encoding="utf-8"))
    for role, key in (("writer", "alpha"), ("reader", "beta")):
        for lev, v in uj["effort_effect_over_low"][role].items():
            cmp(f"unified.json {role} {lev}", v["estimate"], got["unified_effects"].get(f"{key}|{lev}", float("nan")))
    cmp("unified.json handicap", uj["twenty_word_list_handicap"]["estimate"], got["unified_effects"]["v|thing-do-thing"])
    for m, v in want["unified"].items():
        for col, x in v.items():
            cmp(f"expected.unified {col} {m}", got["unified"].get(m, {}).get(col, float("nan")), x)
    for k, x in want["unified_effects"].items():
        cmp(f"expected.unified {k}", got["unified_effects"].get(k, float("nan")), x)
    if args.full:
        sys.path.insert(0, str(ROOT / "tools"))
        import global_ratings as G
        T = G.TAU_GRID
        specs = {f"s_{a}_{b}": G.spec_of(a, b) for a in T for b in T}
        res = G.cross_validate(G.select(G.load_rows(args.data)), specs, K=10, repeats=3, seed=G.SEED)
        best = min((res[k]["loss"], k) for k in specs)[1]
        cu, cw = (float(x) for x in best.split("_")[1:])
        cmp("cv chosen tau_u", cu, tau_u, 0)
        cmp("cv chosen tau_w", cw, tau_w, 0)
    for line in bad[:60]:
        print(line)
    if len(bad) > 60:
        print(f"... and {len(bad) - 60} more")
    print(f"ratings: {n - len(bad)} of {n} comparisons agree (independent L-BFGS fit; optimizer max gradient "
          f"{got['optimizer_grad_max']:.1e})")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
