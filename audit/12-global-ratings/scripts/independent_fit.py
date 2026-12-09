#!/usr/bin/env python3
"""An independent fit of the global rating model, written by the orchestrating session from the written
specification in data/analysis/global/README.md (section 1) without reading tools/global_ratings.py.

It shares no code with tools/global_ratings.py: different parameterisation of the design (index arrays, not a
matrix), a different optimiser (L-BFGS-B with an analytic gradient, not Newton), and it reads the data itself.
It compares its player ratings with data/analysis/global/players.csv and exits 1 if any differs by more
than --tol rating points.

    python3 -B audit/12-global-ratings/scripts/independent_fit.py            # needs numpy and scipy
"""
import argparse
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

ROOT = Path(__file__).resolve().parents[3]
C = math.log(10) / 40.0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tol", type=float, default=0.1)
    ap.add_argument("--players", default=str(ROOT / "data/analysis/global/players.csv"))
    ap.add_argument("--out", help="write the fitted effects and the comparison as JSON")
    args = ap.parse_args()
    final = {s["run"] for s in json.loads((ROOT / "data/benchmark/sources.json").read_text(encoding="utf-8")) if s.get("final")}
    rows = []
    with (ROOT / "data/benchmark/games.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["vocabulary"] in ("person-do-thing", "thing-do-thing") and r["source_run"] in final and r["outcome"] == "played":
                rows.append(r)
    n = len(rows)
    print(f"graded readings used: {n:,}")
    models = sorted({r["encoder_model"] for r in rows} | {r["decoder_model"] for r in rows})
    efforts = ["medium", "high", "xhigh", "max"]
    wp = sorted({(r["encoder_model"], r["encoder_effort"]) for r in rows if r["encoder_effort"] != "low"})
    rp = sorted({(r["decoder_model"], r["decoder_effort"]) for r in rows if r["decoder_effort"] != "low"})
    targets = sorted({r["question_id"] for r in rows})
    mi = {m: i for i, m in enumerate(models)}
    ei = {e: i for i, e in enumerate(efforts)}
    wi = {p: i for i, p in enumerate(wp)}
    ri = {p: i for i, p in enumerate(rp)}
    ti = {t: i for i, t in enumerate(targets)}
    M, E, W, R, T = len(models), len(efforts), len(wp), len(rp), len(targets)
    # parameter blocks: e (M), d (M), alpha (E), beta (E), u (W), w (R), q (T), v (1)   -- all in rating points
    off = np.cumsum([0, M, M, E, E, W, R, T, 1])
    y = np.array([float(r["score"]) / 3.0 for r in rows])
    a_e = np.array([mi[r["encoder_model"]] for r in rows])
    a_d = np.array([mi[r["decoder_model"]] for r in rows])
    a_al = np.array([ei.get(r["encoder_effort"], -1) for r in rows])
    a_be = np.array([ei.get(r["decoder_effort"], -1) for r in rows])
    a_u = np.array([wi.get((r["encoder_model"], r["encoder_effort"]), -1) for r in rows])
    a_w = np.array([ri.get((r["decoder_model"], r["decoder_effort"]), -1) for r in rows])
    a_q = np.array([ti[r["question_id"]] for r in rows])
    a_v = np.array([1.0 if r["vocabulary"] == "thing-do-thing" else 0.0 for r in rows])

    def unpack(x):
        return [x[off[i]:off[i + 1]] for i in range(8)]

    def eta(x):
        e, d, al, be, u, w, q, v = unpack(x)
        al0 = np.append(al, 0.0)
        be0 = np.append(be, 0.0)
        u0 = np.append(u, 0.0)
        w0 = np.append(w, 0.0)
        return e[a_e] + al0[a_al] + u0[a_u] + d[a_d] + be0[a_be] + w0[a_w] - q[a_q] - v[0] * a_v

    def objective(x):
        e, d, al, be, u, w, q, v = unpack(x)
        z = C * eta(x)
        loss = np.sum(np.logaddexp(0.0, z) - y * z)
        qc = q - q.mean()
        pen = 0.5 * (np.sum(e ** 2) / 30 ** 2 + np.sum(d ** 2) / 30 ** 2 + np.sum(u ** 2) / 7.5 ** 2 + np.sum(w ** 2) / 10 ** 2
                     + np.sum(qc ** 2) / 30 ** 2 + v[0] ** 2 / 100 ** 2)
        g_eta = C * (1.0 / (1.0 + np.exp(-z)) - y)
        g = np.zeros_like(x)
        np.add.at(g, off[0] + a_e, g_eta)
        np.add.at(g, off[1] + a_d, g_eta)
        m = a_al >= 0
        np.add.at(g, off[2] + a_al[m], g_eta[m])
        m = a_be >= 0
        np.add.at(g, off[3] + a_be[m], g_eta[m])
        m = a_u >= 0
        np.add.at(g, off[4] + a_u[m], g_eta[m])
        m = a_w >= 0
        np.add.at(g, off[5] + a_w[m], g_eta[m])
        np.add.at(g, off[6] + a_q, -g_eta)
        g[off[7]] += -np.sum(g_eta * a_v)
        g[off[0]:off[1]] += e / 30 ** 2
        g[off[1]:off[2]] += d / 30 ** 2
        g[off[4]:off[5]] += u / 7.5 ** 2
        g[off[5]:off[6]] += w / 10 ** 2
        g[off[6]:off[7]] += qc / 30 ** 2          # d/dq of 1/2 sum (q - qbar)^2 is (q - qbar): the mean term cancels
        g[off[7]] += v[0] / 100 ** 2
        return loss + pen, g

    x0 = np.zeros(off[-1])
    res = minimize(objective, x0, jac=True, method="L-BFGS-B", options={"maxiter": 20000, "maxfun": 200000, "ftol": 1e-15, "gtol": 1e-9})
    e, d, al, be, u, w, q, v = unpack(res.x)
    print(f"parameters: {off[-1]}; objective {res.fun:.6f}; max |gradient| {np.max(np.abs(objective(res.x)[1])):.2e}; iterations {res.nit}")
    print("effort main effects (writer): " + ", ".join(f"{k} {al[i]:+.2f}" for k, i in ei.items()))
    print("effort main effects (reader): " + ", ".join(f"{k} {be[i]:+.2f}" for k, i in ei.items()))
    print(f"20-word list handicap: {v[0]:.2f}")
    mine = {}
    for m_ in models:
        mine[("writer", m_, "low")] = 100 + e[mi[m_]]
        mine[("reader", m_, "low")] = 100 + d[mi[m_]]
    for (m_, a), i in wi.items():
        mine[("writer", m_, a)] = 100 + e[mi[m_]] + al[ei[a]] + u[i]
    for (m_, a), i in ri.items():
        mine[("reader", m_, a)] = 100 + d[mi[m_]] + be[ei[a]] + w[i]
    path = Path(args.players)
    if not path.exists():
        print("players.csv not found: nothing to compare with")
        return 0
    with path.open(encoding="utf-8", newline="") as f:
        theirs = list(csv.DictReader(f))
    cols = theirs[0].keys()
    role_c = "role" if "role" in cols else None
    worst, compared, missing = 0.0, 0, 0
    for r in theirs:
        role = r[role_c] if role_c else None
        key = (role, r["model"], r["effort"])
        val = r.get("rating")
        if val in (None, "") or key not in mine:
            missing += 1
            continue
        diff = abs(float(val) - mine[key])
        worst = max(worst, diff)
        compared += 1
        if diff > args.tol:
            print(f"  DIFFERS {key}: theirs {float(val):.3f}, independent {mine[key]:.3f}")
    print(f"compared {compared} player ratings ({missing} rows not compared); largest difference {worst:.4f} rating points; tolerance {args.tol}")
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps({
            "what": "independent fit of the global rating model (audit/12-global-ratings/scripts/independent_fit.py)",
            "graded_readings": n, "parameters": int(off[-1]),
            "twenty_word_list_handicap": round(float(v[0]), 2),
            "effort_writer": {k: round(float(al[i]), 2) for k, i in ei.items()},
            "effort_reader": {k: round(float(be[i]), 2) for k, i in ei.items()},
            "players_compared": compared, "largest_difference_from_players_csv": round(worst, 4), "tolerance": args.tol,
        }, indent=1) + "\n", encoding="utf-8")
    for m_ in ("anthropic/claude-fable-5.2", "google/gemini-4-carbon", "openai/gpt-6-astra", "openai/gpt-6.2-astra", "openai/gpt-6.2-sol"):
        s = []
        for a in ["low", "medium", "high", "xhigh", "max"]:
            if ("writer", m_, a) in mine and ("reader", m_, a) in mine:
                s.append(f"{a} W {mine[('writer', m_, a)]:.1f} R {mine[('reader', m_, a)]:.1f}")
        print(f"  {m_.split('/')[-1]:<20} " + " | ".join(s))
    return 1 if worst > args.tol or compared == 0 else 0


if __name__ == "__main__":
    sys.exit(main())
