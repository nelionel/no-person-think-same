#!/usr/bin/env python3
"""One global rating model for every graded reading, with players = model@effort in each role.

THE MODEL (a many-facet Rasch-type model with a fractional outcome; Linacre 1989 for many-facet Rasch
measurement, Papke and Wooldridge 1996 for the fractional logit). For a graded reading r with grade s_r in
{0, 0.5, ..., 3}, y_r = s_r / 3 and mu_r = E[y_r]:

    log10( mu_r / (1 - mu_r) ) = [ E(i,a) + D(j,b) - 200 - q_k - v_l ] / 40

    E(i,a) = 100 + e_i + alpha_a + u_(i,a)        writer model i at requested effort a
    D(j,b) = 100 + d_j + beta_b  + w_(j,b)        reader model j at requested effort b

  e_i, d_j       model main effects (rating points), Gaussian penalty, scale 30
  alpha_a, beta_b effect of effort level a (b) relative to low, common to all models; alpha_low = beta_low = 0;
                 not penalised
  u, w           model-specific departures from the common effort effect; u_(i,low) = w_(j,low) = 0 by
                 definition; Gaussian penalty, scales tau_u and tau_w chosen by grouped cross-validation
  q_k            target difficulty; Gaussian penalty of scale 30 on q_k - mean(q)
  v_l            vocabulary handicap; v = 0 for the 33-word list; Gaussian penalty of scale 100
Forty rating points multiply the odds by ten. Estimation: penalised maximum likelihood of the Bernoulli
log-likelihood with the fractional y (quasi-likelihood), solved by Newton's method to a gradient max-norm
below 1e-9 (natural-log-odds units). The objective is

    sum_r [ log(1 + exp(z_r)) - y_r z_r ] + 1/2 sum_p (theta_p / s_p)^2 + 1/2 sum_k (q_k - qbar)^2 / s_q^2

with z_r = ln(10)/40 * [linear predictor in rating points] and every theta, s in natural-log-odds units
(points * ln(10)/40).

Reported quantities and their estimands are listed in data/analysis/global/README.md.

    python3 -B tools/global_ratings.py --quick          # point estimates of the primary fit, a few seconds
    python3 -B tools/global_ratings.py                  # everything (CV, bootstraps, sensitivities, permutation)
    python3 -B tools/global_ratings.py --check-lowgrid  # reproduces tools/ratings.py on the low grid

numpy and scipy only. Fixed seeds; the same command gives the same files.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.linalg import cho_factor, cho_solve
from scipy.special import expit

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "data" / "benchmark"
OUT = ROOT / "data" / "analysis" / "global"
UNIT = math.log(10) / 40.0          # rating points -> natural-log odds
LEVELS = ["low", "medium", "high", "xhigh", "max"]
ORDINARY = ("person-do-thing", "thing-do-thing")
STANDARD_VOCAB = "person-do-thing"
SEED = 20261130

# ----------------------------------------------------------------------------------------------------------
# run groups (source_run names in games.csv)
GROUPS = {
    "grid_low": ["coverage-20261117", "coverage-read2-20261117", "low-joiners-20261117"],
    "grid_high": ["high-grid-p1-20261117", "high-grid-p2-20261117", "high-grid-p3-20261117",
                  "high-grid-p1-read2-20261117", "high-grid-p2-read2-20261117", "high-grid-p3-read2-20261117",
                  "high-joiners-p1-20261117", "high-joiners-p2-20261117", "high-joiners-p3-20261117",
                  "high-joiners-read-p1-20261117", "high-joiners-read-p2-20261117", "high-joiners-read-p3-20261117"],
    "frontier": ["frontier-probe-20261117", "frontier-r1-20261117", "frontier-r2-20261117", "frontier-r3-20261117",
                 "frontier-r3low-20261117", "frontier-r4-20261117", "frontier-r4-b-20261117",
                 "frontier-r4-readers-20261117"],
    "matched": ["matched-read-20261117", "matched-write-20261117", "matched-ladder-20261117",
                "matched-repeat-a-20261117", "matched-repeat-b-20261117", "matched-reread-a-20261117",
                "matched-reread-b-20261117", "matched-factorial-a-20261117", "matched-factorial-b-20261117",
                "matched-grok-g1-20261117", "matched-grok-g2-20261117"],
    "effort_round": ["effort-probe-20261117", "effort-20261117", "effort-topup-a-20261117", "effort-topup-b-20261117"],
    "cheap_grids": ["xhigh-grid-20261117", "max-grid-20261117", "max-grid-read2-20261117", "max-joiners-20261117"],
    "calibration": ["calibration-20261117"],
    "low_medium": ["low-medium-joiners-20261117"],
    "earlier_prompt": ["pilot-20261116", "strings-nocount-20261117"],
}
RUN_GROUP = {run: grp for grp, runs in GROUPS.items() for run in runs}
FAIL_WRITER = ("encoder_refused", "encoder_out_of_tokens")
FAIL_READER = ("decoder_refused", "decoder_out_of_tokens", "decoder_unreadable")
CUT = ("encoder_out_of_tokens", "decoder_out_of_tokens")


def short(model: str) -> str:
    return model.split("/", 1)[1] if "/" in model else model


# ----------------------------------------------------------------------------------------------------------
# data
def load_rows(bench: Path = BENCH) -> list[dict]:
    """Every assigned reading of games.csv, with the writer-call fields of encodings.jsonl.gz joined on."""
    enc = {}
    with gzip.open(bench / "encodings.jsonl.gz", "rt", encoding="utf-8") as fh:
        for line in fh:
            d = json.loads(line)
            enc[int(d["encoding_id"])] = {
                "encoder_token_cap": d.get("encoder_token_cap"),
                "encoder_reasoning_tokens": d.get("encoder_reasoning_tokens"),
                "encoder_fail": d.get("encoder_fail"),
                "encoding_run": d.get("source_run"),
                "clue_words": d.get("clue_words"),
            }
    sources = {s["run"]: s for s in json.loads((bench / "sources.json").read_text(encoding="utf-8"))}
    rows = []
    with (bench / "games.csv").open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            e = enc.get(int(r["encoding_id"]), {})
            r.update(e)
            r["final"] = bool(sources[r["source_run"]]["final"])
            r["counted"] = str(r.get("counted", "1")) != "0"      # 0: the message was written without its effort setting (audit 13)
            r["group"] = RUN_GROUP.get(r["source_run"], "other")
            r["encoding_id"] = int(r["encoding_id"])
            r["score"] = float(r["score"]) if r["score"] not in ("", None) else None
            r["decoder_token_cap"] = int(float(r["decoder_token_cap"])) if r["decoder_token_cap"] not in ("", None) else None
            r["decoder_reasoning_tokens"] = (int(float(r["decoder_reasoning_tokens"]))
                                             if r["decoder_reasoning_tokens"] not in ("", None) else None)
            rows.append(r)
    return rows


def model_labs(bench: Path = BENCH) -> dict:
    return {m["id"]: m["lab"] for m in json.loads((bench / "models.json").read_text(encoding="utf-8"))}


def select(rows: list[dict], include_earlier: bool = False, drop_groups: tuple = (), only_groups: tuple | None = None,
           played_only: bool = True, keep=None) -> list[dict]:
    """The inclusion rule. Default (primary): ordinary vocabularies, final-prompt runs, graded readings.

    Never included: the readings of the eight messages written without their effort setting (`counted` 0).
    """
    out = []
    for r in rows:
        if r["vocabulary"] not in ORDINARY or not r["counted"]:
            continue
        if not r["final"] and not include_earlier:
            continue
        if r["group"] in drop_groups:
            continue
        if only_groups is not None and r["group"] not in only_groups:
            continue
        if played_only and r["outcome"] != "played":
            continue
        if keep is not None and not keep(r):
            continue
        out.append(r)
    return out


# ----------------------------------------------------------------------------------------------------------
# design
class Design:
    """Sparse design matrix and penalty for one specification on one set of readings.

    structure: 'targets'  q and v only
               'main'     + e_i, d_j (a model's efforts pooled)
               'common'   + alpha_a, beta_b
               'structured' + u_(i,a), w_(j,b) with scales tau_u, tau_w (0 = term absent)
               'free'     q, v and one effect per player (model@effort) with scale sd_main (the earlier
                          checkout's 'joint fit by level')
    extras: same_dev (unpenalised indicator), caps (writer and reader token-ceiling offsets for 8,000 and
            32,000 relative to 64,000, unpenalised), level_by_q (per role and level, a slope on the centred
            target difficulty, two-stage, given fixed q), and arbitrary fixed covariates.
    """

    def __init__(self, rows, structure="structured", tau_u=10.0, tau_w=10.0, sd_main=30.0, sd_q=30.0, sd_v=100.0,
                 same_dev=False, caps=False, lab_of=None, covariates=None, side=None, tau_t=0.0):
        self.rows = rows
        self.structure = structure
        self.side = side            # None: the full model; 'writer'/'reader': that role's effects only (two-stage)
        inc_w = side in (None, "writer")
        inc_r = side in (None, "reader")
        inc_qv = side is None
        self.tau_u, self.tau_w = tau_u, tau_w
        self.sd_main, self.sd_q, self.sd_v = sd_main, sd_q, sd_v
        n = len(rows)
        self.n = n
        wm = [r["encoder_model"] for r in rows]
        wa = [r["encoder_effort"] for r in rows]
        rm = [r["decoder_model"] for r in rows]
        rb = [r["decoder_effort"] for r in rows]
        self.models_w = sorted(set(wm))
        self.models_r = sorted(set(rm))
        self.targets = sorted({r["question_id"] for r in rows})
        vocabs = sorted({r["vocabulary"] for r in rows})
        self.vocabs = [STANDARD_VOCAB] + [v for v in vocabs if v != STANDARD_VOCAB]
        self.wplayers = sorted(set(zip(wm, wa)), key=lambda p: (p[0], LEVELS.index(p[1])))
        self.rplayers = sorted(set(zip(rm, rb)), key=lambda p: (p[0], LEVELS.index(p[1])))
        self.levels_w = [a for a in LEVELS[1:] if a in set(wa)]
        self.levels_r = [b for b in LEVELS[1:] if b in set(rb)]

        names, prec = [], []          # parameter names and penalty precisions (natural-log-odds units)
        col = {}

        def add(key, sd):
            col[key] = len(names)
            names.append(key)
            prec.append(0.0 if sd is None else 1.0 / (sd * UNIT) ** 2)

        if structure in ("main", "common", "structured"):
            if inc_w:
                for m in self.models_w:
                    add(("e", m), sd_main)
            if inc_r:
                for m in self.models_r:
                    add(("d", m), sd_main)
        if structure in ("common", "structured"):
            if inc_w:
                for a in self.levels_w:
                    add(("alpha", a), None)
            if inc_r:
                for b in self.levels_r:
                    add(("beta", b), None)
        if structure == "structured":
            if tau_u and tau_u > 0 and inc_w:
                for p in self.wplayers:
                    if p[1] != "low":
                        add(("u",) + p, tau_u)
            if tau_w and tau_w > 0 and inc_r:
                for p in self.rplayers:
                    if p[1] != "low":
                        add(("w",) + p, tau_w)
        if structure == "free":
            if inc_w:
                for p in self.wplayers:
                    add(("E",) + p, sd_main)
            if inc_r:
                for p in self.rplayers:
                    add(("D",) + p, sd_main)
        self.q0 = len(names)
        if inc_qv:
            for k in self.targets:
                add(("q", k), None)        # the centred penalty is handled separately
            for v in self.vocabs[1:]:
                add(("v", v), sd_v)
        self.nq_cols = len(self.targets) if inc_qv else 0
        self.tau_t = tau_t
        if tau_t and tau_t > 0 and inc_qv:
            # extension (not in the primary model): effort effects that differ by target, shrunk to the common one
            for a in self.levels_w:
                for k in self.targets:
                    add(("gw", a, k), tau_t)
            for b in self.levels_r:
                for k in self.targets:
                    add(("gr", b, k), tau_t)
        if same_dev and inc_qv:
            add(("same_dev",), None)
        self.cap_levels = []
        if caps:
            for role, key in (("writer", "encoder_token_cap"), ("reader", "decoder_token_cap")):
                if (role == "writer" and not inc_w) or (role == "reader" and not inc_r):
                    continue
                present = sorted({int(r[key]) for r in rows if r[key] is not None})
                for c in present:
                    if c != 64000:
                        add(("cap", role, c), None)
                        self.cap_levels.append((role, c))
        cov_names = []
        if covariates:
            for cname in covariates:
                add(("cov", cname), None)
                cov_names.append(cname)
        self.names = names
        self.col = col
        self.prec = np.array(prec)
        self.p = len(names)
        self.nq = self.nq_cols

        # sparse rows
        ri, ci, vals = [], [], []

        def put(rowi, key, val=1.0):
            ri.append(rowi)
            ci.append(col[key])
            vals.append(val)

        labs = lab_of
        for t, r in enumerate(rows):
            i, a, j, b = r["encoder_model"], r["encoder_effort"], r["decoder_model"], r["decoder_effort"]
            if structure in ("main", "common", "structured"):
                if inc_w:
                    put(t, ("e", i))
                if inc_r:
                    put(t, ("d", j))
            if structure in ("common", "structured"):
                if a != "low" and inc_w:
                    put(t, ("alpha", a))
                if b != "low" and inc_r:
                    put(t, ("beta", b))
            if structure == "structured":
                if a != "low" and ("u", i, a) in col:
                    put(t, ("u", i, a))
                if b != "low" and ("w", j, b) in col:
                    put(t, ("w", j, b))
            if structure == "free":
                if inc_w:
                    put(t, ("E", i, a))
                if inc_r:
                    put(t, ("D", j, b))
            if inc_qv:
                put(t, ("q", r["question_id"]), -1.0)
                if r["vocabulary"] != STANDARD_VOCAB:
                    put(t, ("v", r["vocabulary"]), -1.0)
                if tau_t and tau_t > 0:
                    if a != "low":
                        put(t, ("gw", a, r["question_id"]))
                    if b != "low":
                        put(t, ("gr", b, r["question_id"]))
            if same_dev and inc_qv:
                if labs is None:
                    s = 1.0 if r["relation"] != "cross_developer" else 0.0
                else:
                    s = 1.0 if labs[i] == labs[j] else 0.0
                if s:
                    put(t, ("same_dev",), s)
            if caps:
                cw = r["encoder_token_cap"]
                if cw is not None and int(cw) != 64000 and ("cap", "writer", int(cw)) in col:
                    put(t, ("cap", "writer", int(cw)))
                cr = r["decoder_token_cap"]
                if cr is not None and int(cr) != 64000 and ("cap", "reader", int(cr)) in col:
                    put(t, ("cap", "reader", int(cr)))
            if covariates:
                for cname in cov_names:
                    x = covariates[cname][t]
                    if x:
                        put(t, ("cov", cname), float(x))
        self.X = sparse.csr_matrix((vals, (ri, ci)), shape=(n, self.p))
        self.XT = self.X.T.tocsr()
        self.y = np.array([r["score"] / 3.0 if r["score"] is not None else 0.0 for r in rows])
        self.ybin = np.array([1.0 if (r["score"] is not None and r["score"] >= 3.0) else 0.0 for r in rows])
        self.msg = np.array([r["encoding_id"] for r in rows])
        tix = {k: i for i, k in enumerate(self.targets)}
        self.tgt = np.array([tix[r["question_id"]] for r in rows], dtype=int)
        self.sd_q_nat = sd_q * UNIT

    # penalty pieces
    def pen_terms(self, theta, qmult):
        """Return (penalty value, penalty gradient, penalty Hessian as dense)."""
        P = self.prec
        val = 0.5 * float(np.sum(P * theta * theta))
        grad = P * theta
        H = np.diag(P.copy())
        if self.nq == 0:
            return val, grad, H
        q = theta[self.q0:self.q0 + self.nq]
        m = qmult if qmult is not None else np.ones(self.nq)
        M = m.sum()
        qbar = float(m @ q) / M
        s2 = self.sd_q_nat ** 2
        val += 0.5 * float(m @ (q - qbar) ** 2) / s2
        grad = grad.copy()
        grad[self.q0:self.q0 + self.nq] += m * (q - qbar) / s2
        Hq = (np.diag(m) - np.outer(m, m) / M) / s2
        # an absent target (multiplicity 0) has no data and no penalty: pin it with a tiny ridge
        Hq[np.diag_indices(self.nq)] += np.where(m > 0, 0.0, 1e-6)
        H[self.q0:self.q0 + self.nq, self.q0:self.q0 + self.nq] += Hq
        if np.any(m == 0):
            grad[self.q0:self.q0 + self.nq] += np.where(m > 0, 0.0, 1e-6) * q
            val += 0.5 * 1e-6 * float(np.sum(np.where(m > 0, 0.0, q * q)))
        return val, grad, H

    def objective(self, theta, y, w, qmult=None):
        z = self.X @ theta
        pv, _, _ = self.pen_terms(theta, qmult)
        return float(w @ (np.logaddexp(0.0, z) - y * z)) + pv

    def fit(self, y=None, w=None, qmult=None, start=None, tol=1e-9, maxit=200, fixed_offset=None):
        """Penalised ML by Newton's method with backtracking. Returns theta (natural-log-odds units)."""
        y = self.y if y is None else y
        w = np.ones(self.n) if w is None else w
        off = np.zeros(self.n) if fixed_offset is None else fixed_offset
        theta = np.zeros(self.p) if start is None else start.copy()
        X, XT = self.X, self.XT

        def f_of(th):
            z = X @ th + off
            pv, _, _ = self.pen_terms(th, qmult)
            return float(w @ (np.logaddexp(0.0, z) - y * z)) + pv

        f = f_of(theta)
        singular = False
        for it in range(maxit):
            z = X @ theta + off
            pz = expit(z)
            pv, pg, pH = self.pen_terms(theta, qmult)
            g = XT @ (w * (pz - y)) + pg
            gmax = float(np.max(np.abs(g)))
            if gmax < tol:
                self.last = {"iterations": it, "grad_max": gmax, "objective": f, "singular": singular}
                return theta
            h = w * pz * (1.0 - pz)
            H = (XT @ sparse.diags(h) @ X).toarray() + pH
            try:
                c = cho_factor(H, lower=False, check_finite=False)
                step = -cho_solve(c, g, check_finite=False)
            except np.linalg.LinAlgError:
                # a direction with no information (e.g. alpha and beta when no reading has its players at
                # different efforts): minimum-norm step; the split along that direction is arbitrary
                singular = True
                step = -np.linalg.lstsq(H, g, rcond=None)[0]
            t = 1.0
            slope = float(g @ step)
            if -slope < 1e-10 * max(1.0, abs(f)):
                # inside the quadratic region the predicted decrease is below the objective's rounding error:
                # take the full Newton step
                theta = theta + step
                f = f_of(theta)
                continue
            while True:
                cand = theta + t * step
                fc = f_of(cand)
                if fc <= f + 1e-4 * t * slope + 1e-13 * abs(f) or t < 1e-10:
                    break
                t *= 0.5
            theta, f = cand, fc
        self.last = {"iterations": maxit, "grad_max": gmax, "objective": f, "warning": "maxit", "singular": singular}
        return theta

    def laplace_cov(self, theta, w=None):
        """Inverse of the penalised Hessian at theta (natural-log-odds units): the covariance of the Gaussian
        approximation to the posterior that the penalties define. Unlike the bootstrap of the shrunk estimate,
        it includes the prior variance of a departure that the data barely inform. It ignores clustering."""
        w = np.ones(self.n) if w is None else w
        pz = expit(self.X @ theta)
        _, _, pH = self.pen_terms(theta, None)
        H = (self.XT @ sparse.diags(w * pz * (1 - pz)) @ self.X).toarray() + pH
        return np.linalg.inv(H)

    def player_vector(self, role, m, lev, centred=True):
        """Coefficient vector c with c @ theta = (rating - 100) * UNIT for one player. centred: subtract the mean of
        the main effects of that role, so that c @ theta is the rating relative to the mean low rating of the role.
        That mean is exactly 0 at the optimum (the penalty is the only thing that fixes the scale's location), so the
        value is unchanged, but its Laplace variance no longer contains the arbitrary uncertainty of the location."""
        c = np.zeros(self.p)
        keys = ([("e", m)] + ([("alpha", lev), ("u", m, lev)] if lev != "low" else [])) if role == "writer" else \
               ([("d", m)] + ([("beta", lev), ("w", m, lev)] if lev != "low" else []))
        if self.structure == "free":
            keys = [("E", m, lev)] if role == "writer" else [("D", m, lev)]
        for k in keys:
            if k in self.col:
                c[self.col[k]] = 1.0
        if centred and self.structure in ("main", "common", "structured"):
            mains = [self.col[("e", x)] for x in self.models_w if ("e", x) in self.col] if role == "writer" else \
                    [self.col[("d", x)] for x in self.models_r if ("d", x) in self.col]
            c[mains] -= 1.0 / len(mains)
        return c

    # ------------------------------------------------------------------ extraction (rating points)
    def value(self, theta, key):
        c = self.col.get(key)
        return 0.0 if c is None else float(theta[c]) / UNIT

    def writer_rating(self, theta, m, a):
        if self.structure == "free":
            return 100.0 + self.value(theta, ("E", m, a))
        if self.structure == "targets":
            return 100.0
        r = 100.0 + self.value(theta, ("e", m))
        if self.structure in ("common", "structured") and a != "low":
            r += self.value(theta, ("alpha", a))
        if self.structure == "structured" and a != "low":
            r += self.value(theta, ("u", m, a))
        return r

    def reader_rating(self, theta, m, b):
        if self.structure == "free":
            return 100.0 + self.value(theta, ("D", m, b))
        if self.structure == "targets":
            return 100.0
        r = 100.0 + self.value(theta, ("d", m))
        if self.structure in ("common", "structured") and b != "low":
            r += self.value(theta, ("beta", b))
        if self.structure == "structured" and b != "low":
            r += self.value(theta, ("w", m, b))
        return r

    def summary(self, theta) -> dict:
        """Every reported point quantity of this fit, flat, in rating points."""
        out = {}
        for (m, a) in self.wplayers:
            out[f"W|{m}|{a}"] = self.writer_rating(theta, m, a)
        for (m, b) in self.rplayers:
            out[f"R|{m}|{b}"] = self.reader_rating(theta, m, b)
        for a in self.levels_w:
            out[f"alpha|{a}"] = self.value(theta, ("alpha", a))
        for b in self.levels_r:
            out[f"beta|{b}"] = self.value(theta, ("beta", b))
        for k in self.targets:
            out[f"q|{k}"] = self.value(theta, ("q", k))
        for v in self.vocabs[1:]:
            out[f"v|{v}"] = self.value(theta, ("v", v))
        if ("same_dev",) in self.col:
            out["same_dev"] = self.value(theta, ("same_dev",))
        for (role, c) in self.cap_levels:
            out[f"cap|{role}|{c}"] = self.value(theta, ("cap", role, c))
        for key in self.col:
            if key[0] == "cov":
                out[f"cov|{key[1]}"] = self.value(theta, key)
        # combined (arithmetic mean) where a model@effort has both roles
        ws = {(m, a) for (m, a) in self.wplayers}
        for (m, b) in self.rplayers:
            if (m, b) in ws:
                out[f"C|{m}|{b}"] = 0.5 * (out[f"W|{m}|{b}"] + out[f"R|{m}|{b}"])
        return out

    def predict(self, theta, offset=None):
        z = self.X @ theta
        if offset is not None:
            z = z + offset
        return expit(z)


# ----------------------------------------------------------------------------------------------------------
# grouped cross-validation (all readings of a message in one fold)
def message_folds(msg: np.ndarray, K: int, seed: int) -> np.ndarray:
    uniq = np.unique(msg)
    rng = np.random.default_rng(seed)
    perm = rng.permutation(len(uniq))
    fold_of = dict(zip(uniq[perm].tolist(), (np.arange(len(uniq)) % K).tolist()))
    return np.array([fold_of[m] for m in msg.tolist()])


def logloss_vec(y, p):
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def cross_validate(rows, specs: dict, K: int = 10, repeats: int = 3, seed: int = SEED, binary: bool = False):
    """Held-out loss of each specification. specs: label -> Design kwargs.

    Returns {label: {...}} with the mean held-out fractional log loss per reading (averaged over repeats),
    the Brier score, and the out-of-fold predictions of the first repeat."""
    designs = {lab: Design(rows, **kw) for lab, kw in specs.items()}
    any_d = next(iter(designs.values()))
    y = any_d.ybin if binary else any_d.y
    n = any_d.n
    res = {lab: {"loss_by_repeat": [], "brier_by_repeat": [], "oof": None, "per_message_loss": None} for lab in specs}
    msg = any_d.msg
    uniq, inv = np.unique(msg, return_inverse=True)
    for rep in range(repeats):
        folds = message_folds(msg, K, seed + 1000 * rep)
        for lab, d in designs.items():
            oof = np.zeros(n)
            start = None
            for k in range(K):
                w = (folds != k).astype(float)
                th = d.fit(y=y, w=w, start=start)
                start = th
                held = folds == k
                oof[held] = d.predict(th)[held]
            ll = logloss_vec(y, oof)
            res[lab]["loss_by_repeat"].append(float(ll.mean()))
            res[lab]["brier_by_repeat"].append(float(np.mean((y - oof) ** 2)))
            if rep == 0:
                res[lab]["oof"] = oof
                res[lab]["per_message_loss"] = np.bincount(inv, weights=ll, minlength=len(uniq))
    for lab in specs:
        res[lab]["loss"] = float(np.mean(res[lab]["loss_by_repeat"]))
        res[lab]["brier"] = float(np.mean(res[lab]["brier_by_repeat"]))
    res["_n"] = n
    res["_messages"] = len(uniq)
    return res


def paired_se(a_msg_loss: np.ndarray, b_msg_loss: np.ndarray, n_readings: int) -> float:
    """Standard error of the difference in mean per-reading loss, messages as the independent unit."""
    d = (a_msg_loss - b_msg_loss)
    m = len(d)
    # total difference / n_readings; variance over messages of the per-message sums
    return float(np.sqrt(m * np.var(d, ddof=1)) / n_readings)


# ----------------------------------------------------------------------------------------------------------
# connectivity
def connectivity(played: list[dict]) -> dict:
    """Comparison graph: nodes = writer-players and reader-players, edges = graded readings."""
    parent = {}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    edges = Counter()
    for r in played:
        a = ("W", r["encoder_model"], r["encoder_effort"])
        b = ("R", r["decoder_model"], r["decoder_effort"])
        parent.setdefault(a, a)
        parent.setdefault(b, b)
        union(a, b)
        edges[(a, b)] += 1
    comps = defaultdict(list)
    for x in parent:
        comps[find(x)].append(x)
    sizes = sorted((len(v) for v in comps.values()), reverse=True)
    out = {"nodes_writer_players": sum(1 for x in parent if x[0] == "W"),
           "nodes_reader_players": sum(1 for x in parent if x[0] == "R"),
           "distinct_edges": len(edges), "graded_readings": len(played),
           "components": len(comps), "component_sizes": sizes, "connected": len(comps) == 1,
           "bridges_to_low": {}}
    # the writer/reader split of an effort effect is identified only by readings whose two players are at
    # different efforts; readings at equal efforts (the grids) identify only the sum alpha_a + beta_a
    cross = Counter()
    for r in played:
        if r["encoder_effort"] != r["decoder_effort"]:
            cross[("writer", r["encoder_effort"])] += 1
            cross[("reader", r["decoder_effort"])] += 1
    out["readings_with_players_at_different_efforts"] = {f"{role}|{lev}": int(cross[(role, lev)])
                                                         for role in ("writer", "reader") for lev in LEVELS}
    # how each level is linked to low
    for role, mk, ek, pk, pek in (("writer", "encoder_model", "encoder_effort", "decoder_model", "decoder_effort"),
                                  ("reader", "decoder_model", "decoder_effort", "encoder_model", "encoder_effort")):
        by_model_level = defaultdict(Counter)
        for r in played:
            by_model_level[r[mk]][r[ek]] += 1
        for lev in LEVELS[1:]:
            models = sorted(m for m, c in by_model_level.items() if c.get(lev, 0) > 0 and c.get("low", 0) > 0)
            at_level = [r for r in played if r[ek] == lev]
            bridged = [r for r in at_level if r[mk] in models]
            low_partner = [r for r in at_level if r[pek] == "low"]
            out["bridges_to_low"][f"{role}|{lev}"] = {
                "models_with_level": len({r[mk] for r in at_level}),
                "models_with_level_and_low": len(models),
                "graded_readings_at_level": len(at_level),
                "graded_readings_at_level_by_bridging_models": len(bridged),
                "graded_readings_at_low_by_bridging_models": int(sum(by_model_level[m]["low"] for m in models)),
                "readings_at_level_with_partner_at_low": len(low_partner),
                "bridging_models": [short(m) for m in models],
            }
    return out


# ----------------------------------------------------------------------------------------------------------
# two-stage treatment of missing outcomes
def treatment_rows(assigned: list[dict], treatment: str, side: str) -> list[dict]:
    """Rows entering the stage-2 fit of one role. Graded readings keep y = grade / 3. Failures of THIS role's
    player enter with grade 0: (b) token-ceiling cuts only; (c) cuts, refusals and unreadable replies.
    Failures of the other role's player are left out, so a reader's failure never lowers a writer's rating."""
    if side == "writer":
        fails = ("encoder_out_of_tokens",) if treatment == "b" else FAIL_WRITER
    else:
        fails = ("decoder_out_of_tokens",) if treatment == "b" else FAIL_READER
    out = []
    for r in assigned:
        if r["outcome"] == "played":
            out.append(r)
        elif r["outcome"] in fails:
            rr = dict(r)
            rr["score"] = 0.0
            rr["_failure"] = True
            out.append(rr)
    return out


def other_side_offset(design_a: Design, theta_a: np.ndarray, rows: list[dict], side: str) -> np.ndarray:
    """Fixed part of the linear predictor (natural-log odds) when re-estimating one role: the other role's
    rating, the target difficulty, the vocabulary handicap and any fixed extras, all from fit (a)."""
    off = np.zeros(len(rows))
    for t, r in enumerate(rows):
        if side == "writer":
            other = design_a.reader_rating(theta_a, r["decoder_model"], r["decoder_effort"]) - 100.0
        else:
            other = design_a.writer_rating(theta_a, r["encoder_model"], r["encoder_effort"]) - 100.0
        qk = design_a.value(theta_a, ("q", r["question_id"]))
        vl = design_a.value(theta_a, ("v", r["vocabulary"])) if r["vocabulary"] != STANDARD_VOCAB else 0.0
        extra = 0.0
        if ("same_dev",) in design_a.col and r["relation"] != "cross_developer":
            extra += design_a.value(theta_a, ("same_dev",))
        off[t] = UNIT * (other - qk - vl + extra)
    return off


class OffsetMap:
    """Vectorised version of other_side_offset for a fixed set of rows."""

    def __init__(self, rows, side):
        self.side = side
        if side == "writer":
            keys = [(r["decoder_model"], r["decoder_effort"]) for r in rows]
        else:
            keys = [(r["encoder_model"], r["encoder_effort"]) for r in rows]
        self.keys = sorted(set(keys))
        ki = {k: i for i, k in enumerate(self.keys)}
        self.kidx = np.array([ki[k] for k in keys], dtype=int)
        self.qkeys = sorted({r["question_id"] for r in rows})
        qi = {k: i for i, k in enumerate(self.qkeys)}
        self.qidx = np.array([qi[r["question_id"]] for r in rows], dtype=int)
        self.vocab = [r["vocabulary"] for r in rows]
        self.vkeys = sorted(set(self.vocab))
        vi = {k: i for i, k in enumerate(self.vkeys)}
        self.vidx = np.array([vi[v] for v in self.vocab], dtype=int)
        self.same = np.array([1.0 if r["relation"] != "cross_developer" else 0.0 for r in rows])

    def offset(self, design_a: Design, theta_a: np.ndarray) -> np.ndarray:
        if self.side == "writer":
            other = np.array([design_a.reader_rating(theta_a, m, b) for (m, b) in self.keys]) - 100.0
        else:
            other = np.array([design_a.writer_rating(theta_a, m, a) for (m, a) in self.keys]) - 100.0
        q = np.array([design_a.value(theta_a, ("q", k)) for k in self.qkeys])
        v = np.array([design_a.value(theta_a, ("v", k)) if k != STANDARD_VOCAB else 0.0 for k in self.vkeys])
        sd = design_a.value(theta_a, ("same_dev",)) if ("same_dev",) in design_a.col else 0.0
        return UNIT * (other[self.kidx] - q[self.qidx] - v[self.vidx] + sd * self.same)


class TwoStage:
    """Prebuilt stage-2 designs for treatments (b) and (c), both roles, so the bootstrap can reuse them.
    treatments=("a",) builds the check that stage 2 on graded readings alone reproduces the joint fit."""

    def __init__(self, design_a: Design, assigned: list[dict], spec: dict, treatments=("b", "c")):
        self.parts = {}
        self.offsets = {}
        for tr in treatments:
            for side in ("writer", "reader"):
                rows = treatment_rows(assigned, tr, side) if tr != "a" else [r for r in assigned if r["outcome"] == "played"]
                d = Design(rows, side=side, **{k: v for k, v in spec.items() if k in
                                               ("structure", "tau_u", "tau_w", "sd_main", "sd_q", "sd_v")})
                self.parts[(tr, side)] = (rows, d)
                self.offsets[(tr, side)] = OffsetMap(rows, side)
        self.design_a = design_a

    def point(self, theta_a):
        """Point estimates (every row weight 1); stores warm starts for the bootstrap."""
        wmap = defaultdict(lambda: 1.0)
        out = fit_twostage_weighted(self, theta_a, wmap)
        for (tr, side), (rows, d) in self.parts.items():
            d._theta0 = d._last_theta
        return out


# ----------------------------------------------------------------------------------------------------------
# bootstrap engines
def message_bootstrap_weights(assigned: list[dict], rng) -> dict:
    """Messages resampled with replacement within target; every reading of a drawn message kept together.
    Returns game_id -> weight (multiplicity of its message)."""
    by_t = defaultdict(set)
    for r in assigned:
        by_t[r["question_id"]].add(r["encoding_id"])
    mult = Counter()
    for k in sorted(by_t):
        msgs = sorted(by_t[k])
        draw = rng.integers(0, len(msgs), len(msgs))
        for i in draw:
            mult[msgs[i]] += 1
    return {r["game_id"]: float(mult.get(r["encoding_id"], 0)) for r in assigned}


def target_bootstrap_weights(assigned: list[dict], targets: list[str], rng):
    """Two-stage: whole targets resampled with replacement (45 of 45), then, inside every drawn copy of a target,
    its messages resampled with replacement. A target drawn twice enters as two targets with their own
    difficulties (the q penalty counts it twice). Returns (game_id -> weight, target multiplicities)."""
    draw = rng.integers(0, len(targets), len(targets))
    mult = np.bincount(draw, minlength=len(targets)).astype(float)
    by_t = defaultdict(set)
    for r in assigned:
        by_t[r["question_id"]].add(r["encoding_id"])
    msg_w = Counter()
    for k, t in enumerate(targets):
        msgs = sorted(by_t.get(t, ()))
        for _ in range(int(mult[k])):
            for i in rng.integers(0, len(msgs), len(msgs)):
                msg_w[msgs[i]] += 1
    return {r["game_id"]: float(msg_w.get(r["encoding_id"], 0)) for r in assigned}, mult


def run_bootstrap(design: Design, theta: np.ndarray, assigned: list[dict], kind: str, B: int, seed: int,
                  twostage: TwoStage | None = None, binary_design: Design | None = None):
    """Refit on B resamples. Returns a list of flat dicts of every reported quantity."""
    rng = np.random.default_rng(seed)
    draws = []
    gid = [r["game_id"] for r in design.rows]
    for b in range(B):
        if kind == "message":
            wmap = message_bootstrap_weights(assigned, rng)
            qmult = None
        else:
            wmap, qmult = target_bootstrap_weights(assigned, design.targets, rng)
        w = np.array([wmap[g] for g in gid])
        th = design.fit(w=w, qmult=qmult, start=theta)
        s = design.summary(th)
        if twostage is not None:
            ts = fit_twostage_weighted(twostage, th, wmap)
            for tr, blk in ts.items():
                for (m, a), v in blk["writer"].items():
                    s[f"{tr}:W|{m}|{a}"] = v
                for (m, bb), v in blk["reader"].items():
                    s[f"{tr}:R|{m}|{bb}"] = v
                for a, v in blk["alpha"].items():
                    s[f"{tr}:alpha|{a}"] = v
                for bb, v in blk["beta"].items():
                    s[f"{tr}:beta|{bb}"] = v
        if binary_design is not None:
            thb = binary_design.fit(y=binary_design.ybin, w=w, qmult=qmult, start=binary_design._theta0)
            sb = binary_design.summary(thb)
            for k, v in sb.items():
                if k.startswith(("alpha", "beta", "W|", "R|")):
                    s[f"bin:{k}"] = v
        draws.append(s)
    return draws


def fit_twostage_weighted(ts: TwoStage, theta_a, wmap: dict):
    out = {}
    for (tr, side), (rows, d) in ts.parts.items():
        off = ts.offsets[(tr, side)].offset(ts.design_a, theta_a)
        w = np.array([wmap[r["game_id"]] for r in rows])
        th = d.fit(y=d.y, w=w, fixed_offset=off, start=getattr(d, "_theta0", None))
        d._last_theta = th
        blk = out.setdefault(tr, {"writer": {}, "reader": {}, "alpha": {}, "beta": {}})
        if side == "writer":
            for (m, a) in d.wplayers:
                blk["writer"][(m, a)] = d.writer_rating(th, m, a)
            for a in d.levels_w:
                blk["alpha"][a] = d.value(th, ("alpha", a))
        else:
            for (m, b) in d.rplayers:
                blk["reader"][(m, b)] = d.reader_rating(th, m, b)
            for b in d.levels_r:
                blk["beta"][b] = d.value(th, ("beta", b))
    return out


def interval(draws: list[dict], key: str, level=0.95):
    vals = np.array([d[key] for d in draws if key in d and d[key] is not None and np.isfinite(d[key])])
    if len(vals) < 0.5 * len(draws) or len(vals) == 0:
        return None
    a = (1 - level) / 2
    lo, hi = np.quantile(vals, [a, 1 - a])
    return [round(float(lo), 2), round(float(hi), 2)]


def boot_sd(draws, key):
    vals = np.array([d[key] for d in draws if key in d])
    return float(np.std(vals, ddof=1)) if len(vals) > 2 else None


# ----------------------------------------------------------------------------------------------------------
# per-player descriptive statistics
def player_stats(assigned: list[dict]) -> dict:
    """Counts, completion and reasoning tokens for every player and role over all assigned readings."""
    st = defaultdict(lambda: {"assigned": 0, "graded": 0, "own_cut": 0, "own_refused": 0, "own_unreadable": 0,
                              "partner_failed": 0, "tokens": [], "calls": set()})
    for r in assigned:
        w = st[("writer", r["encoder_model"], r["encoder_effort"])]
        d = st[("reader", r["decoder_model"], r["decoder_effort"])]
        w["assigned"] += 1
        o = r["outcome"]
        if o == "played":
            w["graded"] += 1
            d["graded"] += 1
        if o == "encoder_out_of_tokens":
            w["own_cut"] += 1
        elif o == "encoder_refused":
            w["own_refused"] += 1
        elif o in FAIL_READER:
            w["partner_failed"] += 1
        # writer reasoning per call (message), counted once per message, completed messages only
        if r["encoding_id"] not in w["calls"]:
            w["calls"].add(r["encoding_id"])
            if r.get("encoder_fail") in (None, "") and r.get("encoder_reasoning_tokens") is not None \
                    and o not in FAIL_WRITER:
                w["tokens"].append(int(r["encoder_reasoning_tokens"]))
        # the reader was asked only if the message existed
        if o in FAIL_WRITER:
            continue
        d["assigned"] += 1
        if o == "decoder_out_of_tokens":
            d["own_cut"] += 1
        elif o == "decoder_refused":
            d["own_refused"] += 1
        elif o == "decoder_unreadable":
            d["own_unreadable"] += 1
        if o == "played" and r["decoder_reasoning_tokens"] is not None:
            d["tokens"].append(int(r["decoder_reasoning_tokens"]))
    out = {}
    for k, v in st.items():
        t = np.array(v["tokens"]) if v["tokens"] else np.array([])
        own_fail = v["own_cut"] + v["own_refused"] + v["own_unreadable"]
        out[k] = {"assigned": v["assigned"], "graded": v["graded"], "own_cut": v["own_cut"],
                  "own_refused": v["own_refused"], "own_unreadable": v["own_unreadable"],
                  "partner_failed": v["partner_failed"],
                  "completion": round(v["graded"] / v["assigned"], 4) if v["assigned"] else None,
                  "own_completion": round(1 - own_fail / v["assigned"], 4) if v["assigned"] else None,
                  "calls_with_tokens": int(len(t)),
                  "median_reasoning_tokens": float(np.median(t)) if len(t) else None,
                  "share_zero_reasoning": round(float(np.mean(t == 0)), 4) if len(t) else None}
    return out


# ----------------------------------------------------------------------------------------------------------
def calibration_table(y, p, bins=10):
    order = np.argsort(p, kind="stable")
    chunks = np.array_split(order, bins)
    rows = []
    for i, c in enumerate(chunks):
        rows.append({"decile": i + 1, "readings": int(len(c)), "predicted_mean": round(float(p[c].mean()), 4),
                     "observed_mean": round(float(y[c].mean()), 4),
                     "observed_minus_predicted": round(float(y[c].mean() - p[c].mean()), 4),
                     "se_observed": round(float(y[c].std(ddof=1) / math.sqrt(len(c))), 4),
                     "predicted_min": round(float(p[c].min()), 4), "predicted_max": round(float(p[c].max()), 4)})
    return rows


def cluster_reg(resid, X, clusters):
    """OLS of residuals on X with message-clustered (CR1) standard errors."""
    XtX = X.T @ X
    beta = np.linalg.solve(XtX, X.T @ resid)
    e = resid - X @ beta
    inv = np.linalg.inv(XtX)
    u, idx = np.unique(clusters, return_inverse=True)
    S = np.zeros((X.shape[1], X.shape[1]))
    G = len(u)
    sc = np.zeros((G, X.shape[1]))
    for j in range(X.shape[1]):
        sc[:, j] = np.bincount(idx, weights=X[:, j] * e, minlength=G)
    S = sc.T @ sc
    n, k = X.shape
    V = (G / (G - 1)) * ((n - 1) / (n - k)) * inv @ S @ inv
    return beta, np.sqrt(np.diag(V))


def residual_checks(design: Design, theta: np.ndarray, oof: np.ndarray) -> dict:
    """Held-out residuals (y - out-of-fold prediction) against three interactions the model leaves out."""
    rows = design.rows
    y = design.y
    res = y - oof
    msg = design.msg
    out = {}
    same = np.array([1.0 if r["relation"] != "cross_developer" else 0.0 for r in rows])
    X = np.column_stack([np.ones(len(rows)), same])
    b, se = cluster_reg(res, X, msg)
    out["same_developer"] = {"mean_residual_same": round(float(res[same == 1].mean()), 4),
                             "mean_residual_cross": round(float(res[same == 0].mean()), 4),
                             "n_same": int(same.sum()), "n_cross": int((1 - same).sum()),
                             "difference": round(float(b[1]), 4), "se_message_clustered": round(float(se[1]), 4),
                             "unit": "grade fraction (grade/3), held-out residual"}
    E = np.array([design.writer_rating(theta, r["encoder_model"], r["encoder_effort"]) for r in rows])
    D = np.array([design.reader_rating(theta, r["decoder_model"], r["decoder_effort"]) for r in rows])
    Ec, Dc = (E - E.mean()) / E.std(), (D - D.mean()) / D.std()
    X = np.column_stack([np.ones(len(rows)), Ec, Dc, Ec * Dc])
    b, se = cluster_reg(res, X, msg)
    tert = lambda v: np.digitize(v, np.quantile(v, [1 / 3, 2 / 3]))
    te, td = tert(E), tert(D)
    cells = {}
    for i in range(3):
        for j in range(3):
            m = (te == i) & (td == j)
            cells[f"writer_tercile_{i + 1}|reader_tercile_{j + 1}"] = {"n": int(m.sum()),
                                                                      "mean_residual": round(float(res[m].mean()), 4)}
    out["writer_by_reader_skill"] = {"slope_on_product_of_standardised_ratings": round(float(b[3]), 4),
                                     "se_message_clustered": round(float(se[3]), 4), "cells": cells,
                                     "unit": "grade fraction per (1 SD writer x 1 SD reader)"}
    q = np.array([design.value(theta, ("q", r["question_id"])) for r in rows])
    qc = (q - q.mean()) / 40.0
    blocks = {}
    for role, key in (("writer", "encoder_effort"), ("reader", "decoder_effort")):
        lev = np.array([r[key] for r in rows])
        cols, names = [np.ones(len(rows)), qc], ["const", "q"]
        for L in LEVELS[1:]:
            if np.sum(lev == L) > 50:
                cols.append((lev == L) * qc)
                names.append(L)
        X = np.column_stack(cols)
        b, se = cluster_reg(res, X, msg)
        blocks[role] = {names[i]: {"slope": round(float(b[i]), 4), "se": round(float(se[i]), 4)} for i in range(2, len(names))}
        tq = tert(q)
        tab = {}
        for L in LEVELS:
            for i in range(3):
                m = (lev == L) & (tq == i)
                if m.sum() >= 20:
                    tab[f"{L}|difficulty_tercile_{i + 1}"] = {"n": int(m.sum()), "mean_residual": round(float(res[m].mean()), 4)}
        blocks[role + "_cells"] = tab
    out["effort_by_difficulty"] = {"unit": "held-out residual (grade fraction) per 40 points of target difficulty, "
                                           "level x difficulty slope relative to low", **blocks}
    return out


# ----------------------------------------------------------------------------------------------------------
# message effects (sensitivity, NOT in the primary model): one Gaussian effect per message
def fit_message_effects(design: Design, s_msg: float, tol=1e-8, maxit=100):
    """Adds m_(message) with a Gaussian penalty of scale s_msg rating points. The message block of the Hessian is
    diagonal (no reading involves two messages), so each Newton step uses the Schur complement onto the other
    parameters. Returns (theta, message effects in rating points)."""
    msg = design.msg
    uniq, mi = np.unique(msg, return_inverse=True)
    M = len(uniq)
    n, p = design.n, design.p
    E = sparse.csr_matrix((np.ones(n), (np.arange(n), mi)), shape=(n, M))
    y = design.y
    prec_m = 1.0 / (s_msg * UNIT) ** 2
    theta, mvec = np.zeros(p), np.zeros(M)

    def f_of(th, mv):
        z = design.X @ th + mv[mi]
        pv, _, _ = design.pen_terms(th, None)
        return float(np.sum(np.logaddexp(0.0, z) - y * z)) + pv + 0.5 * prec_m * float(mv @ mv)

    f = f_of(theta, mvec)
    for _ in range(maxit):
        z = design.X @ theta + mvec[mi]
        pz = expit(z)
        r = pz - y
        _, pg, pH = design.pen_terms(theta, None)
        g1 = design.XT @ r + pg
        g2 = np.bincount(mi, weights=r, minlength=M) + prec_m * mvec
        if max(np.max(np.abs(g1)), np.max(np.abs(g2))) < tol:
            break
        h = pz * (1 - pz)
        A = (design.XT @ sparse.diags(h) @ design.X).toarray() + pH
        B = (design.XT @ sparse.diags(h) @ E).toarray()          # p x M
        Dg = np.bincount(mi, weights=h, minlength=M) + prec_m
        S = A - (B / Dg) @ B.T
        d1 = -np.linalg.solve(S, g1 - B @ (g2 / Dg))
        d2 = -(g2 + B.T @ d1) / Dg
        t, slope = 1.0, float(g1 @ d1 + g2 @ d2)
        while True:
            fc = f_of(theta + t * d1, mvec + t * d2)
            if fc <= f + 1e-4 * t * slope + 1e-13 * abs(f) or t < 1e-8:
                break
            t *= 0.5
        theta, mvec, f = theta + t * d1, mvec + t * d2, fc
    return theta, mvec / UNIT


def message_effect_scale(design: Design, theta: np.ndarray) -> dict:
    """Method-of-moments estimate of the SD of message effects (rating points) from the covariance of residuals
    of different readings of the same message: Cov(res_r, res_s) ~ (dmu/dz)_r (dmu/dz)_s Var(m)."""
    mu = design.predict(theta)
    res = design.y - mu
    slope = mu * (1 - mu)
    by = defaultdict(list)
    for t, m in enumerate(design.msg.tolist()):
        by[m].append(t)
    num, den, pairs = 0.0, 0.0, 0
    for idx in by.values():
        if len(idx) < 2:
            continue
        rr, ss = res[idx], slope[idx]
        # all unordered pairs within the message
        tot_r, tot_s = rr.sum(), ss.sum()
        num += 0.5 * (tot_r ** 2 - float(rr @ rr))
        den += 0.5 * (tot_s ** 2 - float(ss @ ss))
        pairs += len(idx) * (len(idx) - 1) // 2
    var_m = num / den if den > 0 else 0.0
    sd_points = math.sqrt(max(var_m, 0.0)) / UNIT
    return {"pairs_of_readings_of_one_message": pairs, "residual_covariance_based_sd_points": round(sd_points, 2),
            "note": "within-message covariance of held-in residuals divided by the product of logistic slopes"}


# ----------------------------------------------------------------------------------------------------------
# writer skill x reader skill (bilinear) extension: NOT part of the primary model
def fit_bilinear(rows, spec, w=None, iters=8, start_design=None):
    """Adds gamma * (E - 100)(D - 100) / 40 to the linear predictor (rating points), E and D the players' own
    ratings. Fitted by alternation: ratings -> covariate -> refit with the covariate, until gamma settles."""
    d = start_design if start_design is not None else Design(rows, **spec)
    th = d.fit(w=w)
    gamma, hist = 0.0, []
    for _ in range(iters):
        E = np.array([d.writer_rating(th, r["encoder_model"], r["encoder_effort"]) for r in rows])
        D = np.array([d.reader_rating(th, r["decoder_model"], r["decoder_effort"]) for r in rows])
        x = (E - 100.0) * (D - 100.0) / 40.0
        d = Design(rows, **spec, covariates={"skill_x_skill": x})
        th = d.fit(w=w)
        new = d.value(th, ("cov", "skill_x_skill"))
        hist.append(new)
        if abs(new - gamma) < 1e-4:
            gamma = new
            break
        gamma = new
    return d, th, gamma, hist


def bilinear_implied(d, th, gamma, pairs):
    """Model-implied matched gains when the bilinear term is in the model."""
    out = {}
    for panel in ("read", "write", "effort_read", "effort_write"):
        reader_varied = panel in ("read", "effort_read")
        for hi in ("medium", "high", "xhigh", "max"):
            sel = [p for p in pairs if p["panel"] == panel and p["lo_level"] == "low" and p["hi_level"] == hi
                   and p["lo_outcome"] == "played" and p["hi_outcome"] == "played"]
            if not sel:
                continue
            obs, mod, mods = [], [], []
            for p in sel:
                qk = d.value(th, ("q", p["question_id"]))
                vl = d.value(th, ("v", p["vocabulary"])) if p["vocabulary"] != STANDARD_VOCAB else 0.0
                if reader_varied:
                    E = d.writer_rating(th, p["partner"], "low")
                    Dl, Dh = d.reader_rating(th, p["model"], "low"), d.reader_rating(th, p["model"], hi)
                    zl = UNIT * (E + Dl - 200 - qk - vl + gamma * (E - 100) * (Dl - 100) / 40)
                    zh = UNIT * (E + Dh - 200 - qk - vl + gamma * (E - 100) * (Dh - 100) / 40)
                else:
                    D = d.reader_rating(th, p["partner"], "low")
                    El, Eh = d.writer_rating(th, p["model"], "low"), d.writer_rating(th, p["model"], hi)
                    zl = UNIT * (El + D - 200 - qk - vl + gamma * (El - 100) * (D - 100) / 40)
                    zh = UNIT * (Eh + D - 200 - qk - vl + gamma * (Eh - 100) * (D - 100) / 40)
                obs.append(p["hi_score"] - p["lo_score"])
                mod.append(3 * (expit(zh) - expit(zl)))
                mods.append(p["model"])
            obs, mod = np.array(obs), np.array(mod)
            ms = sorted(set(mods))
            mi = np.array([ms.index(m) for m in mods])
            pm = lambda v: float(np.mean([v[mi == i].mean() for i in range(len(ms))]))
            out[f"{panel}|{hi}-low"] = {"observed_per_model": round(pm(obs), 4), "model_implied_per_model": round(pm(mod), 4),
                                        "pairs": len(sel), "models": len(ms)}
    return out


# ----------------------------------------------------------------------------------------------------------
def check_lowgrid(rows) -> dict:
    """Restricted to the low grid with no effort terms, the code must reproduce tools/ratings.py."""
    low = select(rows, only_groups=("grid_low",))
    d = Design(low, structure="main")
    th = d.fit()
    out = {}
    for m in sorted(set(d.models_w) & set(d.models_r)):
        E, D = d.writer_rating(th, m, "low"), d.reader_rating(th, m, "low")
        out[m] = {"writer": round(E, 2), "reader": round(D, 2), "combined_sqrt": round(math.sqrt(E * D), 2),
                  "combined_mean": round(0.5 * (E + D), 2)}
    out["_scored"] = len(low)
    out["_handicap"] = round(d.value(th, ("v", "thing-do-thing")), 2)
    return out


# ----------------------------------------------------------------------------------------------------------
TAU_GRID = [0, 2.5, 5, 7.5, 10, 12.5, 15, 20, 30, 45, 70]
DEFAULT_TAU = (7.5, 10.0)       # what the grouped cross-validation chose (cv.json); used by --quick


def spec_of(tau_u, tau_w, **kw):
    s = dict(structure="structured", tau_u=tau_u, tau_w=tau_w, sd_main=30.0, sd_q=30.0, sd_v=100.0)
    s.update(kw)
    return s


def high_grid_common_sets(primary):
    by_w = defaultdict(set)
    for r in primary:
        if r["group"] == "grid_high":
            by_w[r["encoder_model"]].add((r["question_id"], r["vocabulary"]))
    allsets = list(by_w.values())
    common_all = set.intersection(*allsets)
    big = [s for s in allsets if len(s) >= 60]
    common_60 = set.intersection(*big)
    return common_all, common_60, {short(m): len(s) for m, s in by_w.items()}


def matched_model_implied(design: Design, theta: np.ndarray, pairs: list[dict], cis: dict | None = None) -> dict:
    """Model-implied mean grade difference (hi - lo) on exactly the graded matched pairs, per model then
    across models, beside the observed design-based mean; and the observed difference translated into rating
    points (the common shift that makes the model's implied difference equal the observed one)."""
    out = {}
    for panel in ("read", "write", "ladder", "repeat", "effort_read", "effort_write"):
        reader_varied = panel in ("read", "ladder", "effort_read")
        for lo, hi in [("low", "medium"), ("low", "high"), ("low", "xhigh"), ("low", "max")]:
            sel = [p for p in pairs if p["panel"] == panel and p["lo_level"] == lo and p["hi_level"] == hi
                   and p["lo_outcome"] == "played" and p["hi_outcome"] == "played"]
            if not sel:
                continue
            zlo, zhi, obs, mod = [], [], [], []
            for p in sel:
                k = p["question_id"]
                qk = design.value(theta, ("q", k))
                vl = design.value(theta, ("v", p["vocabulary"])) if p["vocabulary"] != STANDARD_VOCAB else 0.0
                # target-specific effort departures, when the extension is in the model (0 otherwise)
                gl = design.value(theta, ("gr" if reader_varied else "gw", lo, k)) if lo != "low" else 0.0
                gh = design.value(theta, ("gr" if reader_varied else "gw", hi, k))
                if reader_varied:
                    E = design.writer_rating(theta, p["partner"], "low")
                    Dl = design.reader_rating(theta, p["model"], lo)
                    Dh = design.reader_rating(theta, p["model"], hi)
                    zl, zh = UNIT * (E + Dl + gl - 200 - qk - vl), UNIT * (E + Dh + gh - 200 - qk - vl)
                else:
                    D = design.reader_rating(theta, p["partner"], "low")
                    El = design.writer_rating(theta, p["model"], lo)
                    Eh = design.writer_rating(theta, p["model"], hi)
                    zl, zh = UNIT * (El + gl + D - 200 - qk - vl), UNIT * (Eh + gh + D - 200 - qk - vl)
                zlo.append(zl)
                zhi.append(zh)
                obs.append(p["hi_score"] - p["lo_score"])
                mod.append(3 * (expit(zh) - expit(zl)))
            zlo, obs, mod = np.array(zlo), np.array(obs), np.array(mod)
            models = sorted({p["model"] for p in sel})
            mi = np.array([models.index(p["model"]) for p in sel])

            def per_model(v):
                return float(np.mean([v[mi == i].mean() for i in range(len(models))]))

            target = per_model(obs)

            def implied_shift(delta):
                return per_model(3 * (expit(zlo + UNIT * delta) - expit(zlo)))

            def invert(value):
                a, b = -120.0, 120.0
                for _ in range(80):
                    m = 0.5 * (a + b)
                    if implied_shift(m) < value:
                        a = m
                    else:
                        b = m
                return round(0.5 * (a + b), 2)

            key = f"{panel}|{hi}-{lo}"
            out[key] = {"pairs": len(sel), "models": len(models),
                        "observed_per_model": round(target, 4),
                        "model_implied_per_model": round(per_model(mod), 4),
                        "observed_pooled": round(float(obs.mean()), 4),
                        "model_implied_pooled": round(float(mod.mean()), 4),
                        "observed_in_rating_points": invert(target)}
            if cis and cis.get(key):
                out[key]["observed_ci95_in_rating_points"] = [invert(cis[key][0]), invert(cis[key][1])]
                out[key]["observed_ci95_grade"] = cis[key]
    return out


def design_cis(eff: dict, which: str = "per_model_ci95_both") -> dict:
    """Design-based graded-only intervals (grade points) from effort_effects.json, keyed panel|hi-lo."""
    out = {}
    for c in eff.get("design_based", {}).get("contrasts", []):
        ci = c.get("graded", {}).get(which)
        if ci:
            out[f"{c['panel']}|{c['contrast']}"] = ci
    return out


def translate_more(design, theta, pairs, eff_prev, comp: dict):
    """Adds the problems-only bootstrap interval, translated into rating points, to each comparison entry."""
    cis_p = design_cis(eff_prev, "per_model_ci95_problems")
    extra = matched_model_implied(design, theta, pairs, cis_p)
    for k, v in extra.items():
        if k in comp and "observed_ci95_in_rating_points" in v:
            comp[k]["observed_ci95_problems_in_rating_points"] = v["observed_ci95_in_rating_points"]
            comp[k]["observed_ci95_problems_grade"] = v["observed_ci95_grade"]
    return comp


def build_headline(eff: dict) -> dict:
    """Effort effects versus low, model-based and design-based side by side, for each role and level."""
    mb = eff.get("model_based", {})
    db = {f"{c['panel']}|{c['contrast']}": c for c in eff.get("design_based", {}).get("contrasts", [])}
    dvm = eff.get("design_vs_model", {}).get("primary_fit_in_sample", {})
    out = {}
    for role, mpanel, epanel in (("writer", "write", "effort_write"), ("reader", "read", "effort_read")):
        for lev in LEVELS[1:]:
            key = f"{role}|{lev}"
            a = mb.get("a_graded_only", {}).get(key)
            if not a:
                continue
            entry = {"model_based_points": {
                "estimate": a["estimate"], "ci95_message": a["ci95_message"], "ci95_target": a["ci95_target"],
                "jackknife_se_models": mb.get("jackknife", {}).get("models", {}).get(f"{'alpha' if role == 'writer' else 'beta'}|{lev}", {}).get("se"),
                "jackknife_se_run_groups": mb.get("jackknife", {}).get("run_groups", {}).get(f"{'alpha' if role == 'writer' else 'beta'}|{lev}", {}).get("se"),
                "b_cuts_as_zero": (mb.get("b_cuts_as_zero", {}).get(key) or {}).get("estimate"),
                "b_ci95_message": (mb.get("b_cuts_as_zero", {}).get(key) or {}).get("ci95_message"),
                "c_cuts_and_refusals_as_zero": (mb.get("c_cuts_and_refusals_as_zero", {}).get(key) or {}).get("estimate"),
                "models_with_level_and_low": mb.get("support", {}).get(key, {}).get("models_with_level_and_low")}}
            c = db.get(f"{mpanel}|{lev}-low")
            t = dvm.get(f"{mpanel}|{lev}-low", {})
            if c:
                g, dl, cp = c["graded"], c["delivered"], c["completion"]
                entry["matched_panel"] = {
                    "graded_grade_points": g["per_model"], "graded_ci95_problems": g.get("per_model_ci95_problems"),
                    "graded_ci95_models": g.get("per_model_ci95_models"), "graded_ci95_crossed": g.get("per_model_ci95_both"),
                    "graded_in_rating_points": t.get("observed_in_rating_points"),
                    "graded_in_rating_points_ci95_crossed": t.get("observed_ci95_in_rating_points"),
                    "graded_in_rating_points_ci95_problems": t.get("observed_ci95_problems_in_rating_points"),
                    "model_implied_grade_points_same_pairs": t.get("model_implied_per_model"),
                    "delivered_grade_points": dl["per_model"], "delivered_ci95_crossed": dl.get("per_model_ci95_both"),
                    "completion_difference": cp["per_model"], "completion_ci95_crossed": cp.get("per_model_ci95_both"),
                    "models": g["models"], "pairs_graded": g["pairs"], "pairs_delivered": dl["pairs"],
                    "problems": g["problems"]}
            e = db.get(f"{epanel}|{lev}-low")
            te = dvm.get(f"{epanel}|{lev}-low", {})
            if e:
                entry["effort_round_panel"] = {"graded_grade_points": e["graded"]["per_model"],
                                               "graded_in_rating_points": te.get("observed_in_rating_points"),
                                               "graded_ci95_crossed": e["graded"].get("per_model_ci95_both"),
                                               "models": e["graded"]["models"], "pairs_graded": e["graded"]["pairs"],
                                               "problems": e["graded"]["problems"]}
            out[key] = entry
    return out


def summarize_draws(draws, keys):
    return {k: {"ci95": interval(draws, k), "sd": None if boot_sd(draws, k) is None else round(boot_sd(draws, k), 3)}
            for k in keys}


def write_csv(path: Path, rows: list[dict], columns: list[str]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=columns, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in columns})


def r2(x):
    return None if x is None else round(float(x), 2)


def run_full(args) -> int:
    t0 = time.time()
    rows = load_rows()
    labs = model_labs()
    primary = select(rows)
    assigned = select(rows, played_only=False)
    out_dir = args.out
    out_dir.mkdir(parents=True, exist_ok=True)
    log = lambda *a: print(f"[{time.time() - t0:7.1f}s]", *a, flush=True)
    log(f"primary: {len(primary)} graded of {len(assigned)} assigned readings")

    # ---------------------------------------------------------------- connectivity
    conn = connectivity(primary)
    conn["inclusion_rule"] = "ordinary vocabularies (person-do-thing, thing-do-thing); runs with final prompt wording; readings marked counted; graded readings"
    (out_dir / "connectivity.json").write_text(json.dumps(conn, indent=1) + "\n", encoding="utf-8")
    log("connected:", conn["connected"], "components", conn["components"])

    # ---------------------------------------------------------------- cross-validation
    specs = {"targets": dict(structure="targets"), "main": dict(structure="main"), "common": dict(structure="common"),
             "free": dict(structure="free")}
    for sdf in (15.0, 20.0, 45.0):           # the fully free comparator, tuned on the same folds
        specs[f"free_sd{int(sdf)}"] = dict(structure="free", sd_main=sdf)
    for tu in TAU_GRID:
        for tw in TAU_GRID:
            specs[f"s_{tu}_{tw}"] = spec_of(tu, tw)
    cv = cross_validate(primary, specs, K=args.folds, repeats=args.repeats, seed=SEED)
    grid = np.array([[cv[f"s_{tu}_{tw}"]["loss"] for tw in TAU_GRID] for tu in TAU_GRID])
    i, j = np.unravel_index(int(grid.argmin()), grid.shape)
    tau_u, tau_w = float(TAU_GRID[i]), float(TAU_GRID[j])
    best = f"s_{TAU_GRID[i]}_{TAU_GRID[j]}"
    log(f"CV chose tau_u={tau_u}, tau_w={tau_w}")
    n_read = cv["_n"]
    ladder_keys = [("targets", "targets and vocabulary only"), ("main", "+ model main effects (efforts pooled)"),
                   ("common", "+ common effort effects alpha, beta"),
                   ("s_2.5_2.5", "+ shrunk model-by-effort departures, tau 2.5/2.5"),
                   ("s_5_5", "+ departures, tau 5/5"), (best, f"+ departures, tau {tau_u}/{tau_w} (chosen)"),
                   ("s_15_15", "+ departures, tau 15/15"), ("s_30_30", "+ departures, tau 30/30"),
                   ("s_70_70", "+ departures, tau 70/70"), ("free", "fully free player effects (scale 30 each)"),
                   ("free_sd15", "fully free player effects (scale 15)"), ("free_sd20", "fully free player effects (scale 20)"),
                   ("free_sd45", "fully free player effects (scale 45)")]
    ladder = []
    for k, lab in ladder_keys:
        e = {"key": k, "model": lab, "heldout_logloss": round(cv[k]["loss"], 6),
             "heldout_logloss_by_repeat": [round(x, 6) for x in cv[k]["loss_by_repeat"]],
             "heldout_brier": round(cv[k]["brier"], 6),
             "difference_vs_chosen": round(cv[k]["loss"] - cv[best]["loss"], 6),
             "se_difference_vs_chosen": None if k == best else round(
                 paired_se(cv[k]["per_message_loss"], cv[best]["per_message_loss"], n_read), 6)}
        ladder.append(e)
    # the scale of the model main effects, at the chosen tau; and the target-by-effort extension
    sd_specs = {f"sd_{s}": spec_of(tau_u, tau_w, sd_main=s) for s in (15.0, 20.0, 30.0, 45.0, 70.0)}
    for tt in (2.5, 5.0, 10.0, 20.0):
        sd_specs[f"tt_{tt}"] = spec_of(tau_u, tau_w, tau_t=tt)
    cv_sd = cross_validate(primary, sd_specs, K=args.folds, repeats=args.repeats, seed=SEED)
    tt_best = min((cv_sd[f"tt_{tt}"]["loss"], tt) for tt in (2.5, 5.0, 10.0, 20.0))[1]
    target_effort = {f"tau_t_{tt}": {"heldout_logloss": round(cv_sd[f"tt_{tt}"]["loss"], 6),
                                     "difference_vs_chosen": round(cv_sd[f"tt_{tt}"]["loss"] - cv[best]["loss"], 6),
                                     "se_difference_vs_chosen": round(paired_se(cv_sd[f"tt_{tt}"]["per_message_loss"],
                                                                                cv[best]["per_message_loss"], n_read), 6)}
                     for tt in (2.5, 5.0, 10.0, 20.0)}
    # binary outcome ladder
    bin_specs = {"targets": dict(structure="targets"), "main": dict(structure="main"), "common": dict(structure="common"),
                 "chosen": spec_of(tau_u, tau_w), "free": dict(structure="free")}
    cv_bin = cross_validate(primary, bin_specs, K=args.folds, repeats=1, seed=SEED, binary=True)
    log("CV done")
    d0 = Design(primary, **spec_of(tau_u, tau_w))
    th0 = d0.fit()
    oof = cv[best]["oof"]
    calib = calibration_table(d0.y, oof)
    write_csv(out_dir / "calibration.csv", calib, list(calib[0].keys()))
    resid = residual_checks(d0, th0, oof)
    # within 1 SE of the best
    one_se = []
    for tu in TAU_GRID:
        for tw in TAU_GRID:
            k = f"s_{tu}_{tw}"
            se = paired_se(cv[k]["per_message_loss"], cv[best]["per_message_loss"], n_read) if k != best else 0.0
            if cv[k]["loss"] - cv[best]["loss"] <= se:
                one_se.append([tu, tw])
    cvout = {"design": {"folds": args.folds, "repeats": args.repeats, "grouping": "message (encoding_id): all readings of "
                        "a message in one fold", "seed": SEED, "readings": n_read, "messages": cv["_messages"],
                        "loss": "mean held-out fractional log loss per graded reading, -[y log p + (1-y) log(1-p)], "
                                "y = grade/3; averaged over repeats; standard errors of differences use messages as the unit"},
             "ladder": ladder,
             "tau_grid": {"tau_values": TAU_GRID, "rows": "tau_u (writer departures)", "columns": "tau_w (reader departures)",
                          "heldout_logloss": [[round(float(x), 6) for x in row] for row in grid]},
             "chosen": {"tau_u": tau_u, "tau_w": tau_w, "rule": "minimum mean held-out log loss over the grid"},
             "within_one_se_of_best": one_se,
             "sd_main_check": {k: {"heldout_logloss": round(v["loss"], 6)} for k, v in cv_sd.items()
                               if k.startswith("sd_")},
             "sd_main_used": 30.0,
             "target_by_effort_extension": {"what": "effort effects allowed to differ by target (role x level x target "
                                                    "departures, Gaussian penalty of scale tau_t), on top of the chosen "
                                                    "model; NOT part of the primary model", "grid": target_effort,
                                            "best_tau_t": tt_best},
             "binary_outcome_ladder": {k: {"heldout_logloss": round(v["loss"], 6), "heldout_brier": round(v["brier"], 6)}
                                       for k, v in cv_bin.items() if not k.startswith("_")},
             "calibration_file": "calibration.csv (held-out predictions of the chosen model, first repeat)",
             "residual_checks": resid}
    (out_dir / "cv.json").write_text(json.dumps(cvout, indent=1) + "\n", encoding="utf-8")

    # ---------------------------------------------------------------- primary fit and treatments
    spec = spec_of(tau_u, tau_w)
    d = Design(primary, **spec)
    th = d.fit()
    d._theta0 = th
    S = d.summary(th)
    ts = TwoStage(d, assigned, spec)
    TS = ts.point(th)
    db = Design(primary, **spec)
    thb = db.fit(y=db.ybin)
    db._theta0 = thb
    SB = db.summary(thb)
    log("primary fit: alpha", {a: round(S[f'alpha|{a}'], 1) for a in d.levels_w},
        "beta", {b: round(S[f'beta|{b}'], 1) for b in d.levels_r})

    # ---------------------------------------------------------------- bootstraps
    draws_msg = run_bootstrap(d, th, assigned, "message", args.boot, SEED + 11, twostage=ts, binary_design=db)
    log(f"message bootstrap done ({args.boot})")
    draws_tgt = run_bootstrap(d, th, assigned, "target", args.boot, SEED + 12, twostage=ts, binary_design=db)
    log(f"target bootstrap done ({args.boot})")

    # ---------------------------------------------------------------- players
    stats = player_stats(assigned)
    Vlap = d.laplace_cov(th)
    prows = []
    for role, players, pre in (("writer", d.wplayers, "W"), ("reader", d.rplayers, "R")):
        for (m, lev) in players:
            key = f"{pre}|{m}|{lev}"
            st = stats.get((role, m, lev), {})
            rb = TS["b"]["writer" if role == "writer" else "reader"].get((m, lev))
            rc = TS["c"]["writer" if role == "writer" else "reader"].get((m, lev))
            cvec = d.player_vector(role, m, lev)
            se_lap = math.sqrt(float(cvec @ Vlap @ cvec)) / UNIT
            prows.append({
                "role": role, "model": m, "developer": labs.get(m), "effort": lev, "rating": r2(S[key]),
                "ci95_message_lo": (interval(draws_msg, key) or [None, None])[0],
                "ci95_message_hi": (interval(draws_msg, key) or [None, None])[1],
                "ci95_target_lo": (interval(draws_tgt, key) or [None, None])[0],
                "ci95_target_hi": (interval(draws_tgt, key) or [None, None])[1],
                "se_laplace": r2(se_lap), "ci95_laplace_lo": r2(S[key] - 1.96 * se_lap),
                "ci95_laplace_hi": r2(S[key] + 1.96 * se_lap),
                "graded": st.get("graded"), "fewer_than_30_graded": int((st.get("graded") or 0) < 30),
                "assigned": st.get("assigned"), "completion": st.get("completion"),
                "own_completion": st.get("own_completion"),
                "own_cut": st.get("own_cut"), "own_refused": st.get("own_refused"),
                "own_unreadable": st.get("own_unreadable"), "partner_failed": st.get("partner_failed"),
                "median_reasoning_tokens": st.get("median_reasoning_tokens"),
                "share_zero_reasoning": st.get("share_zero_reasoning"), "calls_with_tokens": st.get("calls_with_tokens"),
                "rating_b_cuts_as_0": r2(rb), "rating_c_cuts_refusals_as_0": r2(rc),
                "ci95_message_b_lo": (interval(draws_msg, f"b:{key}") or [None, None])[0],
                "ci95_message_b_hi": (interval(draws_msg, f"b:{key}") or [None, None])[1],
                "ci95_message_c_lo": (interval(draws_msg, f"c:{key}") or [None, None])[0],
                "ci95_message_c_hi": (interval(draws_msg, f"c:{key}") or [None, None])[1],
                "rating_binary_outcome": r2(SB.get(key)),
                "departure_from_common_effect": (None if lev == "low" else
                                                 r2(d.value(th, ("u" if role == "writer" else "w", m, lev)))),
            })
    pcols = list(prows[0].keys())
    write_csv(out_dir / "players.csv", prows, pcols)

    # ---------------------------------------------------------------- models
    mrows = []
    all_models = sorted(set(d.models_w) | set(d.models_r))
    for m in all_models:
        row = {"model": m, "developer": labs.get(m)}
        for lev in ("low", "high"):
            for role, pre in (("writer", "W"), ("reader", "R"), ("combined", "C")):
                key = f"{pre}|{m}|{lev}"
                row[f"{role}_{lev}"] = r2(S.get(key))
                ci = interval(draws_msg, key)
                row[f"{role}_{lev}_ci95_message"] = None if ci is None else f"{ci[0]} to {ci[1]}"
                ci = interval(draws_tgt, key)
                row[f"{role}_{lev}_ci95_target"] = None if ci is None else f"{ci[0]} to {ci[1]}"
            if S.get(f"C|{m}|{lev}") is not None:
                cc = 0.5 * (d.player_vector("writer", m, lev) + d.player_vector("reader", m, lev))
                se_c = math.sqrt(float(cc @ Vlap @ cc)) / UNIT
                row[f"combined_{lev}_ci95_laplace"] = f"{r2(S[f'C|{m}|{lev}'] - 1.96 * se_c)} to {r2(S[f'C|{m}|{lev}'] + 1.96 * se_c)}"
            else:
                row[f"combined_{lev}_ci95_laplace"] = None
            row[f"graded_writer_{lev}"] = stats.get(("writer", m, lev), {}).get("graded")
            row[f"graded_reader_{lev}"] = stats.get(("reader", m, lev), {}).get("graded")
        sup = []
        for lev in LEVELS:
            gw = stats.get(("writer", m, lev), {}).get("graded") or 0
            gr = stats.get(("reader", m, lev), {}).get("graded") or 0
            if gw and gr:
                sup.append((gw + gr, lev))
        best_lev = max(sup)[1] if sup else None
        row["best_supported_effort"] = best_lev
        row["combined_at_best_supported"] = r2(S.get(f"C|{m}|{best_lev}")) if best_lev else None
        row["model_summary"] = row["combined_low"]
        row["combined_low_sqrt_ED"] = r2(math.sqrt(S[f"W|{m}|low"] * S[f"R|{m}|low"])) \
            if f"W|{m}|low" in S and f"R|{m}|low" in S else None
        row["writer_main_effect_e"] = r2(d.value(th, ("e", m)))
        row["reader_main_effect_d"] = r2(d.value(th, ("d", m)))
        mrows.append(row)
    mrows.sort(key=lambda r: -(r["combined_low"] or 0))
    write_csv(out_dir / "models.csv", mrows, list(mrows[0].keys()))
    # largest difference between the arithmetic and the geometric combined rating, every model@effort
    diffs = []
    for k, v in S.items():
        if k.startswith("C|"):
            _, m, lev = k.split("|")
            g = math.sqrt(S[f"W|{m}|{lev}"] * S[f"R|{m}|{lev}"])
            diffs.append((abs(v - g), m, lev, v, g))
    diffs.sort(reverse=True)

    # ---------------------------------------------------------------- effort effects (model-based)
    def eff_block(prefix_alpha, prefix_beta, Sx):
        blk = {}
        for role, pre, levels in (("writer", prefix_alpha, d.levels_w), ("reader", prefix_beta, d.levels_r)):
            for lev in levels:
                k = f"{pre}|{lev}"
                if k not in Sx:
                    continue
                blk[f"{role}|{lev}"] = {"estimate": r2(Sx[k]), "ci95_message": interval(draws_msg, k),
                                         "ci95_target": interval(draws_tgt, k), "sd_message": r2(boot_sd(draws_msg, k)),
                                         "sd_target": r2(boot_sd(draws_tgt, k))}
        return blk

    # jackknives: what the bootstraps cannot see (heterogeneity between models, and between designs/run groups)
    keys_eff = [f"alpha|{a}" for a in d.levels_w] + [f"beta|{b}" for b in d.levels_r]

    def jack(vals):
        v = np.array(vals, dtype=float)
        nj = len(v)
        return math.sqrt((nj - 1) / nj * float(np.sum((v - v.mean()) ** 2))) if nj > 1 else None

    all_models = sorted(set(d.models_w) | set(d.models_r))
    jm_vals, jm_b = defaultdict(list), []
    for m in all_models:
        sub = [r for r in primary if r["encoder_model"] != m and r["decoder_model"] != m]
        dj = Design(sub, **spec, same_dev=True)
        tj = dj.fit()
        sj = dj.summary(tj)
        for k in keys_eff:
            if k in sj:
                jm_vals[k].append(sj[k])
        jm_b.append(sj["same_dev"])
    jk_groups_list = ["grid_low", "grid_high", "frontier", "matched", "effort_round", "cheap_grids", "calibration",
                      "low_medium"]
    jg = {}
    for g in jk_groups_list:
        dj = Design(select(rows, drop_groups=(g,)), **spec)
        tj = dj.fit()
        jg[g] = (dj.summary(tj), bool(dj.last.get("singular")))
    jackknife = {
        "models": {k: {"se": r2(jack(jm_vals[k])), "leave_one_model_out_min": r2(min(jm_vals[k])),
                       "leave_one_model_out_max": r2(max(jm_vals[k])), "fits": len(jm_vals[k])} for k in keys_eff},
        "run_groups": {k: {"se": r2(jack([jg[g][0][k] for g in jk_groups_list if k in jg[g][0]])),
                           "leave_one_group_out": {g: r2(jg[g][0].get(k)) for g in jk_groups_list},
                           "fits": sum(1 for g in jk_groups_list if k in jg[g][0])} for k in keys_eff},
        "note": "delete-one jackknife standard errors (rating points): over the 29 models (all readings involving the "
                "model removed) and over 8 run groups of very unequal size (a crude guide to between-design spread). "
                "Neither is in the bootstrap intervals."}

    ts_flat = {}
    for tr in ("b", "c"):
        for a, v in TS[tr]["alpha"].items():
            ts_flat[f"{tr}:alpha|{a}"] = v
        for b, v in TS[tr]["beta"].items():
            ts_flat[f"{tr}:beta|{b}"] = v
    bin_flat = {f"bin:{k}": v for k, v in SB.items() if k.startswith(("alpha", "beta"))}
    model_based = {
        "unit": "rating points (40 = tenfold odds of the expected grade fraction); effect of a requested effort level "
                "relative to low, common to all models, estimated within model",
        "a_graded_only": eff_block("alpha", "beta", S),
        "b_cuts_as_zero": eff_block("b:alpha", "b:beta", ts_flat),
        "c_cuts_and_refusals_as_zero": eff_block("c:alpha", "c:beta", ts_flat),
        "binary_full_credit": eff_block("bin:alpha", "bin:beta", bin_flat),
        "binary_note": "rating points on the log10-odds of FULL CREDIT (grade 3), not of the grade fraction",
        "jackknife": jackknife,
        "interval_note": "ci95_message: messages resampled within target; ci95_target: targets resampled, then messages "
                         "within each drawn target. Both hold the 29 models and the run mix fixed and are conditional "
                         "on the additive model; see jackknife and design_vs_model for what they do not cover.",
        "support": {k: {kk: v[kk] for kk in ("models_with_level_and_low", "graded_readings_at_level",
                                             "graded_readings_at_level_by_bridging_models")}
                    for k, v in conn["bridges_to_low"].items()},
    }
    # binary vs fractional: player rating agreement
    keys_common = [k for k in S if k.startswith(("W|", "R|")) and k in SB]
    xs = np.array([S[k] for k in keys_common])
    ys = np.array([SB[k] for k in keys_common])
    model_based["binary_vs_fractional"] = {
        "players": len(keys_common), "pearson_r": round(float(np.corrcoef(xs, ys)[0, 1]), 4),
        "sd_ratio_binary_over_fractional": round(float(np.std(ys) / np.std(xs)), 4),
        "note": "divide binary effects by the SD ratio to put them on the fractional scale"}

    # ---------------------------------------------------------------- design vs model on the matched pairs
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import effort_matched as EM
    nobear = [r for r in rows if r["vocabulary"] != "bear-eat-fish"]
    pairs = EM.build_pairs(nobear) + EM.build_pairs_effort_round(nobear)
    eff_path = out_dir / "effort_effects.json"
    eff_prev = json.loads(eff_path.read_text(encoding="utf-8")) if eff_path.exists() else {}
    cis = design_cis(eff_prev)          # run tools/effort_matched.py first so its intervals can be translated
    comparison = {"primary_fit_in_sample": translate_more(d, th, pairs, eff_prev,
                                                          matched_model_implied(d, th, pairs, cis)),
                  "interval_source": "design-based per-model 95% intervals from effort_effects.json:design_based, "
                                     "translated with the primary fit: observed_ci95_in_rating_points = bootstrap over "
                                     "models and problems (crossed, conservative); observed_ci95_problems_in_rating_points "
                                     "= bootstrap over problems only" if cis else "none (effort_matched.py had not been run)"}
    nm_rows = select(rows, drop_groups=("matched",))
    dnm = Design(nm_rows, **spec)
    thnm = dnm.fit()
    comparison["fit_without_matched_panels_out_of_sample"] = matched_model_implied(dnm, thnm, pairs)
    dtt = Design(primary, **spec_of(tau_u, tau_w, tau_t=tt_best))
    comparison[f"fit_with_target_by_effort_departures_tau_t_{tt_best}"] = matched_model_implied(dtt, dtt.fit(), pairs)
    ner = select(rows, drop_groups=("effort_round",))
    dner = Design(ner, **spec)
    comparison["fit_without_effort_round"] = matched_model_implied(dner, dner.fit(), pairs)
    comparison["note"] = ("observed = design-based mean paired grade difference (both graded), per model then across "
                          "models; model_implied = the same average of the fitted model's predicted grade difference on "
                          "the same pairs; observed_in_rating_points = the common rating shift that makes the model's "
                          "implied difference equal the observed one")
    eff = json.loads(eff_path.read_text(encoding="utf-8")) if eff_path.exists() else {}
    eff["model_based"] = model_based
    eff["design_vs_model"] = comparison
    eff_path.write_text(json.dumps(eff, indent=1) + "\n", encoding="utf-8")
    log("effort effects written")

    # ---------------------------------------------------------------- sensitivities
    common_all, common_60, cover = high_grid_common_sets(primary)
    variants = {
        "i_fixed_grids_only": select(rows, only_groups=("grid_low", "grid_high")),
        "ii_without_frontier": select(rows, drop_groups=("frontier",)),
        "ii_b_without_frontier_rereads": select(rows, keep=lambda r: not (r["group"] == "frontier" and
                                                                          r["encoding_run"] != r["source_run"])),
        "iii_without_matched_panels": nm_rows,
        "iv_with_earlier_prompt_runs": select(rows, include_earlier=True),
        "vi_high_grid_on_24_common_problems": select(rows, keep=lambda r: r["group"] != "grid_high" or
                                                     (r["question_id"], r["vocabulary"]) in common_all),
        "vi_high_grid_on_60_problems": select(rows, keep=lambda r: r["group"] != "grid_high" or
                                              (r["question_id"], r["vocabulary"]) in common_60),
        "without_effort_round": select(rows, drop_groups=("effort_round",)),
        "without_cheap_model_grids": select(rows, drop_groups=("cheap_grids",)),
        "without_calibration_run": select(rows, drop_groups=("calibration",)),
    }
    var_specs = {k: spec for k in variants}
    variants["v_token_ceiling_terms"] = primary
    var_specs["v_token_ceiling_terms"] = spec_of(tau_u, tau_w, caps=True)
    variants["low_low_readings_only"] = select(rows, keep=lambda r: r["encoder_effort"] == "low" and
                                               r["decoder_effort"] == "low")
    var_specs["low_low_readings_only"] = spec_of(tau_u, tau_w, structure="main")
    for lab, kw in (("tau_half", spec_of(tau_u / 2, tau_w / 2)), ("tau_double", spec_of(tau_u * 2, tau_w * 2)),
                    ("tau_zero_common_gain_only", spec_of(0, 0)), ("sd_main_20", spec_of(tau_u, tau_w, sd_main=20.0)),
                    ("sd_main_45", spec_of(tau_u, tau_w, sd_main=45.0)),
                    ("vii_target_by_effort_departures", spec_of(tau_u, tau_w, tau_t=tt_best))):
        variants[lab] = primary
        var_specs[lab] = kw
    supported = {k for k in S if k.startswith(("W|", "R|")) and
                 (stats.get(("writer" if k[0] == "W" else "reader", k.split("|")[1], k.split("|")[2]), {}).get("graded") or 0) >= 30}
    halfwidth = {}
    for k in S:
        ci = interval(draws_msg, k)
        if ci:
            halfwidth[k] = (ci[1] - ci[0]) / 2
    sens = {"primary": {"alpha": {a: r2(S[f"alpha|{a}"]) for a in d.levels_w},
                        "beta": {b: r2(S[f"beta|{b}"]) for b in d.levels_r}},
            "high_grid_coverage": {"problems_common_to_all_high_grid_writers": len(common_all),
                                   "problems_common_to_writers_with_60_or_more": len(common_60),
                                   "problems_per_writer": cover},
            "rule": "a quantity 'moved by more than its interval' if |variant - primary| exceeds the half-width of the "
                    "primary's 95% message-bootstrap interval", "variants": {}}
    def summarize_variant(Sv, vrows, singular=False):
        crossed = Counter()
        for r in vrows:
            if r["encoder_effort"] != r["decoder_effort"]:
                crossed[r["encoder_effort"]] += 1
                crossed[r["decoder_effort"]] += 1
        present = {lev for lev in LEVELS[1:] if f"alpha|{lev}" in Sv and f"beta|{lev}" in Sv}
        unident = {lev for lev in present if crossed[lev] == 0}
        moves = []
        for k in supported:
            if k in Sv and k.split("|")[2] not in unident:
                moves.append((abs(Sv[k] - S[k]), k, Sv[k] - S[k], halfwidth.get(k)))
        moves.sort(reverse=True)
        return crossed, unident, moves

    for lab, vrows in variants.items():
        dv = Design(vrows, **var_specs[lab])
        tv = dv.fit()
        Sv = dv.summary(tv)
        crossed_v, unident_v, moves = summarize_variant(Sv, vrows)
        eff_moves = {}
        for k in [f"alpha|{a}" for a in LEVELS[1:]] + [f"beta|{b}" for b in LEVELS[1:]]:
            if k in Sv and k in S:
                eff_moves[k] = {"variant": r2(Sv[k]), "primary": r2(S[k]), "change": r2(Sv[k] - S[k]),
                                "primary_ci95_halfwidth": r2(halfwidth.get(k)),
                                "moved_more_than_interval": bool(abs(Sv[k] - S[k]) > halfwidth.get(k, 1e9))}
            elif k in S:
                eff_moves[k] = {"variant": None, "primary": r2(S[k]), "note": "level absent from this variant"}
        beyond = [(k, r2(c), r2(h)) for _, k, c, h in moves if h is not None and abs(c) > h]
        # identification of the writer/reader split, and the sum alpha_a + beta_a (always identified)
        crossed = Counter()
        for r in vrows:
            if r["encoder_effort"] != r["decoder_effort"]:
                crossed[r["encoder_effort"]] += 1
                crossed[r["decoder_effort"]] += 1
        sums = {}
        for lev in LEVELS[1:]:
            if f"alpha|{lev}" in Sv and f"beta|{lev}" in Sv:
                sums[lev] = {"variant": r2(Sv[f"alpha|{lev}"] + Sv[f"beta|{lev}"]),
                             "primary": r2(S[f"alpha|{lev}"] + S[f"beta|{lev}"]),
                             "readings_with_players_at_different_efforts_at_this_level": int(crossed[lev]),
                             "split_identified": bool(crossed[lev] > 0)}
                if crossed[lev] == 0:
                    for kk in (f"alpha|{lev}", f"beta|{lev}"):
                        eff_moves[kk]["note"] = ("NOT IDENTIFIED: no reading has its two players at different "
                                                 "efforts at this level; only alpha+beta is identified")
                        eff_moves[kk]["moved_more_than_interval"] = None
        entry = {"graded_readings": len(vrows), "effort_effects": eff_moves, "alpha_plus_beta": sums,
                 "solver_hit_unidentified_direction": bool(dv.last.get("singular")),
                 "levels_with_unidentified_split": sorted(unident_v, key=LEVELS.index),
                 "players_compared": len(moves),
                 "players_compared_note": "players with 30 or more graded readings in the primary fit, excluding "
                                          "players at a level whose writer/reader split is not identified here",
                 "max_abs_player_change": r2(moves[0][0]) if moves else None,
                 "largest_player_changes": [{"player": k, "change": r2(c), "primary_ci95_halfwidth": r2(h)}
                                            for _, k, c, h in moves[:8]],
                 "players_moved_more_than_interval": len(beyond),
                 "players_moved_more_than_interval_list": [{"player": k, "change": c, "halfwidth": h} for k, c, h in beyond]}
        if lab == "v_token_ceiling_terms":
            entry["ceiling_terms"] = {k: r2(v) for k, v in Sv.items() if k.startswith("cap|")}
            # bootstrap the ceiling terms (message bootstrap, fewer draws)
            cap_draws = run_bootstrap(dv, tv, assigned, "message", max(50, args.boot // 5), SEED + 21)
            entry["ceiling_terms_ci95_message"] = {k: interval(cap_draws, k) for k in Sv if k.startswith("cap|")}
            entry["ceiling_note"] = ("offsets relative to a 64,000-token ceiling, per role; positive = higher rating "
                                     "under that ceiling; confounded with run (8,000 = grids and calibration at low; "
                                     "32,000 = the effort round)")
        sens["variants"][lab] = entry
    # ---------------------------------------------------------------- message effects
    mscale = message_effect_scale(d, th)
    for lab, s_msg in (("ix_message_effects_estimated_scale", mscale["residual_covariance_based_sd_points"]),
                       ("ix_message_effects_scale_50", 50.0)):
        thm, mvec = fit_message_effects(d, max(s_msg, 1.0))
        Sm = d.summary(thm)
        _, _, moves = summarize_variant(Sm, primary)
        sens["variants"][lab] = {
            "what": f"one Gaussian effect per message ({len(mvec):,}), scale {round(s_msg, 2)} rating points; NOT in the primary model",
            "message_effect_scale_estimate": mscale, "fitted_message_effect_sd": r2(float(np.std(mvec))),
            "effort_effects": {k: {"variant": r2(Sm[k]), "primary": r2(S[k]), "change": r2(Sm[k] - S[k]),
                                   "primary_ci95_halfwidth": r2(halfwidth.get(k)),
                                   "moved_more_than_interval": bool(abs(Sm[k] - S[k]) > halfwidth.get(k, 1e9))}
                               for k in keys_eff},
            "max_abs_player_change": r2(moves[0][0]) if moves else None,
            "largest_player_changes": [{"player": k, "change": r2(c), "primary_ci95_halfwidth": r2(h)}
                                       for _, k, c, h in moves[:8]],
            "players_moved_more_than_interval": int(sum(1 for _, k, c, h in moves if h and abs(c) > h))}
    # ---------------------------------------------------------------- writer skill x reader skill (bilinear)
    db2, tb2, gam, ghist = fit_bilinear(primary, spec)
    Sb2 = db2.summary(tb2)
    bil_draws = []
    rngb = np.random.default_rng(SEED + 61)
    for _ in range(max(50, args.boot // 10)):
        wmap = message_bootstrap_weights(assigned, rngb)
        wb = np.array([wmap[r["game_id"]] for r in primary])
        dbb, tbb, gb, _ = fit_bilinear(primary, spec, w=wb, iters=5)
        sb = dbb.summary(tbb)
        sb["gamma"] = gb
        bil_draws.append(sb)
    moves = sorted(((abs(Sb2[k] - S[k]), k, Sb2[k] - S[k]) for k in supported if k in Sb2), reverse=True)
    sens["variants"]["viii_skill_by_skill_bilinear"] = {
        "what": "adds gamma * (E - 100)(D - 100)/40 rating points (E, D the two players' ratings), fitted by alternation",
        "gamma": r2(gam), "gamma_ci95_message": interval(bil_draws, "gamma"), "gamma_iterations": [r2(x) for x in ghist],
        "effort_effects": {k: {"variant": r2(Sb2[k]), "primary": r2(S[k]), "change": r2(Sb2[k] - S[k]),
                               "variant_ci95_message": interval(bil_draws, k),
                               "primary_ci95_halfwidth": r2(halfwidth.get(k)),
                               "moved_more_than_interval": bool(abs(Sb2[k] - S[k]) > halfwidth.get(k, 1e9))}
                           for k in [f"alpha|{a}" for a in d.levels_w] + [f"beta|{b}" for b in d.levels_r]},
        "max_abs_player_change": r2(moves[0][0]) if moves else None,
        "largest_player_changes": [{"player": k, "change": r2(c), "primary_ci95_halfwidth": r2(halfwidth.get(k))}
                                   for _, k, c in moves[:8]],
        "players_moved_more_than_interval": int(sum(1 for _, k, c in moves if halfwidth.get(k) and abs(c) > halfwidth[k])),
        "interpretation_unit": "two players each 40 points above 100 gain gamma*40 points beyond additivity; a 40-above "
                               "with a 40-below partner loses gamma*40"}
    (out_dir / "sensitivity.json").write_text(json.dumps(sens, indent=1) + "\n", encoding="utf-8")
    # held-out comparison, fold-wise (the covariate is rebuilt from each training fit: no leakage)
    folds = message_folds(d0.msg, args.folds, SEED)
    oof_b2 = np.zeros(d0.n)
    for k in range(args.folds):
        wtr = (folds != k).astype(float)
        dbk, tbk, _, _ = fit_bilinear(primary, spec, w=wtr, iters=5)
        oof_b2[folds == k] = dbk.predict(tbk)[folds == k]
    llb = logloss_vec(d0.y, oof_b2)
    lla = logloss_vec(d0.y, cv[best]["oof"])
    uniq_m, inv_m = np.unique(d0.msg, return_inverse=True)
    cvj = json.loads((out_dir / "cv.json").read_text(encoding="utf-8"))
    cvj["skill_by_skill_bilinear"] = {
        "what": "extension NOT in the primary model: gamma * (E-100)(D-100)/40; first CV repeat's folds",
        "heldout_logloss_bilinear": round(float(llb.mean()), 6), "heldout_logloss_chosen": round(float(lla.mean()), 6),
        "difference": round(float(llb.mean() - lla.mean()), 6),
        "se_difference": round(paired_se(np.bincount(inv_m, weights=llb), np.bincount(inv_m, weights=lla), d0.n), 6),
        "calibration_deciles_bilinear": calibration_table(d0.y, oof_b2)}
    (out_dir / "cv.json").write_text(json.dumps(cvj, indent=1) + "\n", encoding="utf-8")
    effj = json.loads(eff_path.read_text(encoding="utf-8"))
    effj["design_vs_model"]["fit_with_skill_by_skill_bilinear"] = bilinear_implied(db2, tb2, gam, pairs)
    eff_path.write_text(json.dumps(effj, indent=1) + "\n", encoding="utf-8")
    log("sensitivities done (gamma =", round(gam, 3), ")")

    # ---------------------------------------------------------------- same developer
    dsd = Design(primary, **spec, same_dev=True)
    tsd = dsd.fit()
    bsd = dsd.value(tsd, ("same_dev",))
    sd_msg = run_bootstrap(dsd, tsd, assigned, "message", args.boot, SEED + 31)
    sd_tgt = run_bootstrap(dsd, tsd, assigned, "target", args.boot, SEED + 32)
    rng = np.random.default_rng(SEED + 33)
    names = sorted(set(dsd.models_w) | set(dsd.models_r))
    lablist = [labs[m] for m in names]
    null = []
    for _ in range(args.perm):
        sh = dict(zip(names, rng.permutation(lablist)))
        dp = Design(primary, **spec, same_dev=True, lab_of=sh)
        tp = dp.fit(start=tsd)
        null.append(dp.value(tp, ("same_dev",)))
    null = np.array(null)
    p_two = float((np.sum(np.abs(null) >= abs(bsd)) + 1) / (len(null) + 1))
    same_n = int(sum(1 for r in primary if r["relation"] != "cross_developer"))
    sdout = {"what": "b: rating points added when writer and reader share a developer (same_model counted as same), "
                     "unpenalised, in the global structured model (treatment a)",
             "estimate": r2(bsd), "same_developer_readings": same_n, "graded_readings": len(primary),
             "ci95_message": interval(sd_msg, "same_dev"), "ci95_target": interval(sd_tgt, "same_dev"),
             "share_message_draws_above_zero": round(float(np.mean([x["same_dev"] > 0 for x in sd_msg])), 4),
             "permutation": {"draws": int(args.perm), "what": "developer labels shuffled over the 29 models, group sizes kept",
                             "null_mean": r2(null.mean()) if len(null) else None,
                             "null_sd": r2(null.std(ddof=1)) if len(null) > 1 else None,
                             "null_quantiles_2.5_97.5": [r2(x) for x in np.quantile(null, [0.025, 0.975])] if len(null) else None,
                             "p_two_sided": round(p_two, 4)},
             "first_draft_grids_for_reference": "data/analysis/same_developer.json (low +3.02, high +3.11)",
             "effort_effects_with_term": {k: r2(v) for k, v in dsd.summary(tsd).items() if k.startswith(("alpha", "beta"))}}
    # where the term comes from: split by effort combination, by grid, and by developer (unpenalised indicators)
    same = np.array([1.0 if r["relation"] != "cross_developer" else 0.0 for r in primary])
    both_low = np.array([1.0 if (r["encoder_effort"] == "low" and r["decoder_effort"] == "low") else 0.0 for r in primary])
    in_grid_high = np.array([1.0 if r["group"] == "grid_high" else 0.0 for r in primary])
    splits = {
        "by_effort": {"same_dev_both_low": same * both_low, "same_dev_not_both_low": same * (1 - both_low)},
        "by_design": {"same_dev_low_grid": same * np.array([1.0 if r["group"] == "grid_low" else 0.0 for r in primary]),
                      "same_dev_high_grid": same * in_grid_high,
                      "same_dev_other_runs": same * np.array([1.0 if r["group"] not in ("grid_low", "grid_high") else 0.0
                                                              for r in primary])},
        "by_developer": {f"same_dev_{lab}": same * np.array([1.0 if labs[r["encoder_model"]] == lab else 0.0 for r in primary])
                         for lab in sorted(set(labs.values()))},
    }
    sdout["decomposition"] = {}
    for name, cov in splits.items():
        dc = Design(primary, **spec, covariates=cov)
        tc = dc.fit()
        dr = run_bootstrap(dc, tc, assigned, "message", max(100, args.boot // 5), SEED + 51)
        sdout["decomposition"][name] = {k: {"estimate": r2(dc.value(tc, ("cov", k))), "readings": int(v.sum()),
                                            "ci95_message": interval(dr, f"cov|{k}")} for k, v in cov.items()}
    # permutation references for the subgroup terms (bootstrap intervals ignore pair-level heterogeneity)
    perm_n = max(100, args.perm // 7)
    rngp = np.random.default_rng(SEED + 71)
    null_split = defaultdict(list)
    lab_names = sorted(set(labs.values()))
    for _ in range(perm_n):
        sh = dict(zip(names, rngp.permutation(lablist)))
        same_p = np.array([1.0 if sh[r["encoder_model"]] == sh[r["decoder_model"]] else 0.0 for r in primary])
        cov_e = {"same_dev_both_low": same_p * both_low, "same_dev_not_both_low": same_p * (1 - both_low)}
        dce = Design(primary, **spec, covariates=cov_e)
        tce = dce.fit()
        for k in cov_e:
            null_split[k].append(dce.value(tce, ("cov", k)))
        cov_d = {f"same_dev_{lb}": same_p * np.array([1.0 if sh[r["encoder_model"]] == lb else 0.0 for r in primary])
                 for lb in lab_names}
        dcd = Design(primary, **spec, covariates=cov_d)
        tcd = dcd.fit()
        for k in cov_d:
            null_split[k].append(dcd.value(tcd, ("cov", k)))
    for name in ("by_effort", "by_developer"):
        for k, ent in sdout["decomposition"][name].items():
            nl = np.array(null_split.get(k, []))
            if len(nl):
                ent["permutation_null_sd"] = r2(nl.std(ddof=1))
                ent["permutation_p_two_sided"] = round(float((np.sum(np.abs(nl) >= abs(ent["estimate"])) + 1) / (len(nl) + 1)), 4)
                ent["permutation_draws"] = int(len(nl))
    sdout["decomposition"]["permutation_note"] = (
        "developer labels shuffled over models (group sizes kept) and the same split terms refitted; the permutation "
        "spread includes pair-level heterogeneity that the message bootstrap does not")
    sdout["jackknife_models_se"] = r2(jack(jm_b))
    # with reader failures (refusals, cuts, unreadable) scored 0 in one joint fit
    rows_c = []
    for r in assigned:
        if r["outcome"] == "played":
            rows_c.append(r)
        elif r["outcome"] in FAIL_READER:
            rr = dict(r)
            rr["score"] = 0.0
            rows_c.append(rr)
    dcz = Design(rows_c, **spec, same_dev=True)
    sdout["with_reader_failures_scored_0_joint_fit"] = r2(dcz.value(dcz.fit(), ("same_dev",)))
    refusal = defaultdict(lambda: [0, 0])
    for r in assigned:
        if r["outcome"] in FAIL_WRITER:
            continue
        key = (labs[r["decoder_model"]], "same" if r["relation"] != "cross_developer" else "cross")
        refusal[key][0] += int(r["outcome"] == "decoder_refused")
        refusal[key][1] += 1
    sdout["reader_refusal_rate_by_developer_and_pairing"] = {
        f"{k[0]}|{k[1]}": {"refused": v[0], "assigned": v[1], "rate": round(v[0] / v[1], 4)} for k, v in sorted(refusal.items())}
    for grid in ("grid_low", "grid_high"):
        gr = select(rows, only_groups=(grid,))
        dg = Design(gr, structure="main", same_dev=True)
        sdout.setdefault("fitted_on_one_grid_alone_first_draft_model", {})[grid] = r2(dg.value(dg.fit(), ("same_dev",)))
    dgg = Design(select(rows, only_groups=("grid_low", "grid_high")), **spec, same_dev=True)
    sdout["global_model_on_the_two_grids_only"] = r2(dgg.value(dgg.fit(), ("same_dev",)))
    (out_dir / "same_developer.json").write_text(json.dumps(sdout, indent=1) + "\n", encoding="utf-8")
    log("same developer done", sdout["estimate"], sdout["ci95_message"], sdout["permutation"]["p_two_sided"])

    # ---------------------------------------------------------------- crossed effort interaction (model-based)
    both = [1.0 if (r["encoder_effort"] != "low" and r["decoder_effort"] != "low") else 0.0 for r in primary]
    hh = [1.0 if (r["encoder_effort"] == "high" and r["decoder_effort"] == "high") else 0.0 for r in primary]
    dx = Design(primary, **spec, covariates={"both_above_low": both})
    tx = dx.fit()
    x_draws = run_bootstrap(dx, tx, assigned, "message", max(50, args.boot // 5), SEED + 41)
    dh = Design(primary, **spec, covariates={"writer_high_x_reader_high": hh})
    thh = dh.fit()
    h_draws = run_bootstrap(dh, thh, assigned, "message", max(50, args.boot // 5), SEED + 42)
    eff = json.loads(eff_path.read_text(encoding="utf-8"))
    eff["model_based"]["crossed_effort_interaction"] = {
        "both_above_low": {"estimate": r2(dx.value(tx, ("cov", "both_above_low"))),
                           "ci95_message": interval(x_draws, "cov|both_above_low"),
                           "readings_with_both_above_low": int(sum(both))},
        "writer_high_x_reader_high": {"estimate": r2(dh.value(thh, ("cov", "writer_high_x_reader_high"))),
                                      "ci95_message": interval(h_draws, "cov|writer_high_x_reader_high"),
                                      "readings": int(sum(hh))},
        "note": "rating points added when both players are above low effort (or both at high), beyond the additive "
                "effort effects; negative = sub-additive (effort on one side substitutes for effort on the other)"}
    eff["model_based"]["combined_rating_arithmetic_vs_geometric"] = {
        "largest_abs_difference": r2(diffs[0][0]) if diffs else None,
        "where": f"{short(diffs[0][1])}@{diffs[0][2]}" if diffs else None,
        "arithmetic": r2(diffs[0][3]) if diffs else None, "geometric": r2(diffs[0][4]) if diffs else None,
        "players_compared": len(diffs),
        "largest_abs_difference_at_low": r2(max((x[0] for x in diffs if x[2] == "low"), default=None))}
    eff["headline"] = build_headline(eff)
    eff_path.write_text(json.dumps(eff, indent=1) + "\n", encoding="utf-8")
    log("all done")
    return 0


def run_quick(args) -> int:
    rows = load_rows()
    primary = select(rows)
    tau_u, tau_w = DEFAULT_TAU
    cvp = args.out / "cv.json"
    if cvp.exists():
        c = json.loads(cvp.read_text(encoding="utf-8"))["chosen"]
        tau_u, tau_w = c["tau_u"], c["tau_w"]
    d = Design(primary, **spec_of(tau_u, tau_w))
    th = d.fit()
    S = d.summary(th)
    print(f"primary fit: {len(primary)} graded readings, tau_u={tau_u}, tau_w={tau_w}; {d.last}")
    print("alpha", {a: round(S[f'alpha|{a}'], 2) for a in d.levels_w})
    print("beta ", {b: round(S[f'beta|{b}'], 2) for b in d.levels_r})
    comb = sorted(((v, k) for k, v in S.items() if k.startswith("C|")), reverse=True)
    for v, k in comb[:15]:
        _, m, lev = k.split("|")
        print(f"  {short(m):20s} {lev:7s} combined {v:6.2f}  writer {S[f'W|{m}|{lev}']:6.2f}  reader {S[f'R|{m}|{lev}']:6.2f}")
    if args.dump:
        args.dump.write_text(json.dumps({k: round(v, 6) for k, v in S.items()}, indent=1) + "\n", encoding="utf-8")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check-lowgrid", action="store_true")
    ap.add_argument("--quick", action="store_true", help="point estimates of the primary fit only; writes nothing")
    ap.add_argument("--dump", type=Path, default=None, help="with --quick: write every point estimate to this JSON file")
    ap.add_argument("--boot", type=int, default=1000)
    ap.add_argument("--perm", type=int, default=2000)
    ap.add_argument("--folds", type=int, default=10)
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args(argv)
    if args.check_lowgrid:
        rows = load_rows()
        res = check_lowgrid(rows)
        want = {"anthropic/claude-fable-5.2": 122.1, "google/gemini-4-carbon": 121.3, "openai/gpt-6-astra": 119.8,
                "openai/gpt-6.2-astra": 113.2}
        bad = 0
        for m, v in want.items():
            ok = abs(res[m]["combined_sqrt"] - v) < 0.051
            bad += not ok
            print(f"{short(m):24s} combined sqrt(E*D) {res[m]['combined_sqrt']:7.2f} (tools/ratings.py {v}) {'ok' if ok else 'MISMATCH'}")
        print("scored", res["_scored"], "handicap", res["_handicap"])
        return 1 if bad else 0
    if args.quick:
        return run_quick(args)
    return run_full(args)


if __name__ == "__main__":
    sys.exit(main())
