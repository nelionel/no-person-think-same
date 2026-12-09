#!/usr/bin/env python3
"""Design-based effort contrasts from the matched panels: no rating model, no inverse-probability weights.

Pairs (one row each in data/analysis/global/matched_pairs.csv):
  read panel   (matched-read-20261117)   the SAME frozen low-effort message (encoding_id) read by the same reader
                                          model at two of its effort levels. Varied player: the reader.
  write panel  (matched-write-20261117)  the same writer model on the same problem (question_id, vocabulary) at
                                          two of its effort levels, each message read by the same low-effort
                                          reference reader. Varied player: the writer.
  Replications, reported separately: ladder (matched-ladder: 16 frozen messages, 7 readers at low/high/xhigh/max)
  and repeat (matched-repeat-a/b: a second and third independent writer draw on the common block).

Three measures per contrast (higher level minus lower level, grade points 0-3):
  graded     mean paired difference in grade, pairs where both readings were graded
  delivered  mean paired difference in grade with any failure of the varied player (refusal, token ceiling,
             unreadable reply) counted as 0; pairs where the fixed player failed are excluded
  completion difference in the share of the varied player's calls that produced a gradeable reply (same pairs
             as delivered)
Aggregation: mean within model, then the equal-weight mean across models ("per model"); and the mean over all
pairs ("pooled"). Post-stratified: within model, mean within target family, then families equally.
Intervals: 95% percentile bootstrap over problems (question_id), over models, and over both (crossed).

Also: reasoning-token dose-response within pair; token-ceiling shares; the crossed writer x reader effort
interaction (matched-factorial); and reader test-retest noise (matched-reread).

    python3 -B tools/effort_matched.py                 # writes data/analysis/global/matched_pairs.csv and
                                                       # the design-based block of effort_effects.json
    python3 -B tools/effort_matched.py --boot 200      # fewer bootstrap draws
    python3 -B tools/effort_matched.py --ht-probabilities FILE   # compare with Horvitz-Thompson weights

Standard library plus numpy. Fixed seeds.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "data" / "benchmark"
OUT = ROOT / "data" / "analysis" / "global"
LEVELS = ["low", "medium", "high", "xhigh", "max"]
FAIL_WRITER = ("encoder_refused", "encoder_out_of_tokens")
FAIL_READER = ("decoder_refused", "decoder_out_of_tokens", "decoder_unreadable")
SEED = 20261130
PANELS = {
    "read": ["matched-read-20261117"],
    "write": ["matched-write-20261117"],
    "ladder": ["matched-ladder-20261117"],
    "repeat": ["matched-repeat-a-20261117", "matched-repeat-b-20261117"],
}


def short(m):
    return m.split("/", 1)[1] if "/" in m else m


def load(bench=BENCH):
    enc = {}
    with gzip.open(bench / "encodings.jsonl.gz", "rt", encoding="utf-8") as fh:
        for line in fh:
            d = json.loads(line)
            enc[int(d["encoding_id"])] = d
    rows = []
    with (bench / "games.csv").open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["vocabulary"] == "bear-eat-fish":
                continue
            r["encoding_id"] = int(r["encoding_id"])
            e = enc.get(r["encoding_id"], {})
            r["encoder_reasoning_tokens"] = e.get("encoder_reasoning_tokens")
            r["encoder_token_cap"] = e.get("encoder_token_cap")
            r["score"] = float(r["score"]) if r["score"] not in ("", None) else None
            r["decoder_reasoning_tokens"] = (int(float(r["decoder_reasoning_tokens"]))
                                             if r["decoder_reasoning_tokens"] not in ("", None) else None)
            rows.append(r)
    return rows


# ----------------------------------------------------------------------------------------------------------
def build_pairs(rows):
    """Every within-unit pair of effort levels in the matched panels."""
    out = []
    for panel, runs in PANELS.items():
        sub = [r for r in rows if r["source_run"] in runs]
        groups = defaultdict(dict)
        if panel in ("read", "ladder"):
            for r in sub:
                key = (r["source_run"], r["decoder_model"], r["encoding_id"])
                if r["decoder_effort"] in groups[key]:
                    raise ValueError(f"repeated reading in {panel}: {key} {r['decoder_effort']}")
                groups[key][r["decoder_effort"]] = r
        else:
            for r in sub:
                key = (r["source_run"], r["encoder_model"], r["question_id"], r["vocabulary"], r["decoder_model"])
                if r["encoder_effort"] in groups[key]:
                    raise ValueError(f"repeated writing in {panel}: {key} {r['encoder_effort']}")
                groups[key][r["encoder_effort"]] = r
        for key, by in groups.items():
            levels = [lv for lv in LEVELS if lv in by]
            for x in range(len(levels)):
                for y in range(x + 1, len(levels)):
                    lo, hi = by[levels[x]], by[levels[y]]
                    if panel in ("read", "ladder"):
                        model, partner = lo["decoder_model"], lo["encoder_model"]
                        varied_fail = FAIL_READER
                        fixed_fail = FAIL_WRITER
                        tok_lo, tok_hi = lo["decoder_reasoning_tokens"], hi["decoder_reasoning_tokens"]
                        if lo["encoding_id"] != hi["encoding_id"]:
                            raise ValueError("frozen-message pair with two different messages")
                    else:
                        model, partner = lo["encoder_model"], lo["decoder_model"]
                        varied_fail = FAIL_WRITER
                        fixed_fail = FAIL_READER
                        tok_lo, tok_hi = lo["encoder_reasoning_tokens"], hi["encoder_reasoning_tokens"]
                        if lo["decoder_effort"] != "low" or hi["decoder_effort"] != "low":
                            raise ValueError("write-panel reference reader not at low effort")
                    out.append({
                        "panel": panel, "source_run": key[0], "model": model, "partner": partner,
                        "question_id": lo["question_id"], "vocabulary": lo["vocabulary"], "family": lo["family"],
                        "lo_level": levels[x], "hi_level": levels[y],
                        "lo_encoding_id": lo["encoding_id"], "hi_encoding_id": hi["encoding_id"],
                        "lo_game_id": lo["game_id"], "hi_game_id": hi["game_id"],
                        "lo_outcome": lo["outcome"], "hi_outcome": hi["outcome"],
                        "lo_score": lo["score"], "hi_score": hi["score"],
                        "lo_tokens": tok_lo, "hi_tokens": tok_hi,
                        "fixed_failed": int(lo["outcome"] in fixed_fail or hi["outcome"] in fixed_fail),
                        "lo_varied_failed": int(lo["outcome"] in varied_fail),
                        "hi_varied_failed": int(hi["outcome"] in varied_fail),
                        "lo_cut": int(lo["outcome"].endswith("out_of_tokens") and lo["outcome"] in varied_fail),
                        "hi_cut": int(hi["outcome"].endswith("out_of_tokens") and hi["outcome"] in varied_fail),
                    })
    return out


EFFORT_RUNS = ("effort-probe-20261117", "effort-20261117", "effort-topup-a-20261117", "effort-topup-b-20261117")


def build_pairs_effort_round(rows):
    """The reasoning-effort round (17 Nov, token ceiling 32,000 above low) as a second, separately reported
    paired design. effort_read: the calibration-run low reading of a message and the same reader model's reading
    of the same message at a higher level in the effort runs. effort_write: a writer model's calibration message on
    a problem read by reader r at low, and the same writer's effort-run message on the same problem at a higher
    level read by the same reader r at low."""
    out = []
    cal = [r for r in rows if r["source_run"] == "calibration-20261117"]
    eff = [r for r in rows if r["source_run"] in EFFORT_RUNS]
    lo_read = {}
    for r in cal:
        if r["decoder_effort"] == "low":
            lo_read.setdefault((r["decoder_model"], r["encoding_id"]), r)
    hi_read = {}
    for r in sorted(eff, key=lambda r: int(r["game_id"])):
        if r["decoder_effort"] != "low" and r["encoder_effort"] == "low":
            hi_read.setdefault((r["decoder_model"], r["encoding_id"], r["decoder_effort"]), r)
    for (m, e, lev), hi in hi_read.items():
        lo = lo_read.get((m, e))
        if lo is None:
            continue
        out.append(_pair("effort_read", "calibration+effort", lo, hi, m, lo["encoder_model"], "low", lev,
                         lo["decoder_reasoning_tokens"], hi["decoder_reasoning_tokens"], FAIL_READER, FAIL_WRITER))
    lo_w = {}
    for r in cal:
        if r["encoder_effort"] == "low" and r["decoder_effort"] == "low":
            lo_w.setdefault((r["encoder_model"], r["question_id"], r["vocabulary"], r["decoder_model"]), r)
    hi_w = {}
    # prefer the low reading made under the calibration arm's ceiling (8,000; effort-topup-b) over the effort run's
    # 32,000, so that the two arms of a writer pair differ in the writer's effort and not in the reader's ceiling
    cap_of = lambda r: r.get("decoder_token_cap")
    for r in sorted(eff, key=lambda r: (str(cap_of(r)) not in ("8000", "8000.0"), int(r["game_id"]))):
        if r["encoder_effort"] != "low" and r["decoder_effort"] == "low":
            hi_w.setdefault((r["encoder_model"], r["question_id"], r["vocabulary"], r["decoder_model"], r["encoder_effort"]), r)
    for (m, q, v, rd, lev), hi in hi_w.items():
        lo = lo_w.get((m, q, v, rd))
        if lo is None:
            continue
        out.append(_pair("effort_write", "calibration+effort", lo, hi, m, rd, "low", lev,
                         lo["encoder_reasoning_tokens"], hi["encoder_reasoning_tokens"], FAIL_WRITER, FAIL_READER))
    return out


def _pair(panel, run, lo, hi, model, partner, lo_level, hi_level, tok_lo, tok_hi, varied_fail, fixed_fail):
    return {"panel": panel, "source_run": run, "model": model, "partner": partner,
            "question_id": lo["question_id"], "vocabulary": lo["vocabulary"], "family": lo["family"],
            "lo_level": lo_level, "hi_level": hi_level,
            "lo_encoding_id": lo["encoding_id"], "hi_encoding_id": hi["encoding_id"],
            "lo_game_id": lo["game_id"], "hi_game_id": hi["game_id"],
            "lo_outcome": lo["outcome"], "hi_outcome": hi["outcome"],
            "lo_score": lo["score"], "hi_score": hi["score"], "lo_tokens": tok_lo, "hi_tokens": tok_hi,
            "fixed_failed": int(lo["outcome"] in fixed_fail or hi["outcome"] in fixed_fail),
            "lo_varied_failed": int(lo["outcome"] in varied_fail), "hi_varied_failed": int(hi["outcome"] in varied_fail),
            "lo_cut": int(lo["outcome"].endswith("out_of_tokens") and lo["outcome"] in varied_fail),
            "hi_cut": int(hi["outcome"].endswith("out_of_tokens") and hi["outcome"] in varied_fail)}


def measures(p):
    """(graded diff or None, delivered diff or None, completion diff or None) for one pair."""
    g = None
    if p["lo_outcome"] == "played" and p["hi_outcome"] == "played":
        g = p["hi_score"] - p["lo_score"]
    # completion of the varied player's own call: defined for every pair (a writer's call happened whether or not
    # the reader then failed; a frozen message never fails), so no pair is excluded
    comp = float((1 - p["hi_varied_failed"]) - (1 - p["lo_varied_failed"]))
    if p["fixed_failed"]:
        return g, None, comp
    lo_del = p["lo_score"] if p["lo_outcome"] == "played" else 0.0
    hi_del = p["hi_score"] if p["hi_outcome"] == "played" else 0.0
    if p["lo_outcome"] != "played" and not p["lo_varied_failed"]:
        return g, None, comp
    if p["hi_outcome"] != "played" and not p["hi_varied_failed"]:
        return g, None, comp
    return g, hi_del - lo_del, comp


# ----------------------------------------------------------------------------------------------------------
class Contrast:
    """Arrays for one (panel, lo, hi, measure, model set) contrast, and its estimators."""

    def __init__(self, pairs, measure_index):
        vals, models, qs, fams = [], [], [], []
        for p in pairs:
            v = measures(p)[measure_index]
            if v is None:
                continue
            vals.append(v)
            models.append(p["model"])
            qs.append(p["question_id"])
            fams.append(p["family"])
        self.v = np.array(vals, dtype=float)
        self.models = sorted(set(models))
        self.qs = sorted(set(qs))
        self.mi = np.array([self.models.index(m) for m in models], dtype=int) if vals else np.zeros(0, int)
        self.qi = np.array([self.qs.index(q) for q in qs], dtype=int) if vals else np.zeros(0, int)
        fl = sorted(set(fams))
        self.fi = np.array([fl.index(f) for f in fams], dtype=int) if vals else np.zeros(0, int)
        self.nf = len(fl)
        self.items = len({(p["question_id"], p["vocabulary"]) for p in pairs if measures(p)[measure_index] is not None})

    def estimate(self, wm=None, wq=None, post=False):
        """Equal-weight-per-model and pooled means. wm: model multiplicities; wq: question multiplicities."""
        if len(self.v) == 0:
            return None, None
        nm = len(self.models)
        wm = np.ones(nm) if wm is None else wm
        wq = np.ones(len(self.qs)) if wq is None else wq
        w = wq[self.qi] * wm[self.mi]
        if w.sum() == 0:
            return None, None
        pooled = float(w @ self.v / w.sum())
        if not post:
            num = np.bincount(self.mi, weights=wq[self.qi] * self.v, minlength=nm)
            den = np.bincount(self.mi, weights=wq[self.qi], minlength=nm)
            ok = (den > 0) & (wm > 0)
            if not ok.any():
                return None, pooled
            means = num[ok] / den[ok]
            per_model = float(np.sum(wm[ok] * means) / np.sum(wm[ok]))
        else:
            cell = self.mi * self.nf + self.fi
            num = np.bincount(cell, weights=wq[self.qi] * self.v, minlength=nm * self.nf).reshape(nm, self.nf)
            den = np.bincount(cell, weights=wq[self.qi], minlength=nm * self.nf).reshape(nm, self.nf)
            with np.errstate(invalid="ignore", divide="ignore"):
                fam_means = np.where(den > 0, num / np.where(den > 0, den, 1), np.nan)
            mm = np.nanmean(np.where(den > 0, fam_means, np.nan), axis=1)
            ok = (~np.isnan(mm)) & (wm > 0)
            if not ok.any():
                return None, pooled
            per_model = float(np.sum(wm[ok] * mm[ok]) / np.sum(wm[ok]))
            # pooled, post-stratified: families equally within the pooled set
            fnum = np.bincount(self.fi, weights=w * self.v, minlength=self.nf)
            fden = np.bincount(self.fi, weights=w, minlength=self.nf)
            pooled = float(np.mean(fnum[fden > 0] / fden[fden > 0]))
        return per_model, pooled

    def bootstrap(self, B, seed, post=False):
        rng = np.random.default_rng(seed)
        nm, nq = len(self.models), len(self.qs)
        out = {"problems": [], "models": [], "both": []}
        for b in range(B):
            wq = np.bincount(rng.integers(0, nq, nq), minlength=nq).astype(float)
            out["problems"].append(self.estimate(wq=wq, post=post))
            wm = np.bincount(rng.integers(0, nm, nm), minlength=nm).astype(float)
            out["models"].append(self.estimate(wm=wm, post=post))
            wq2 = np.bincount(rng.integers(0, nq, nq), minlength=nq).astype(float)
            wm2 = np.bincount(rng.integers(0, nm, nm), minlength=nm).astype(float)
            out["both"].append(self.estimate(wm=wm2, wq=wq2, post=post))
        res = {}
        sds = {}
        for kind, draws in out.items():
            for idx, name in ((0, "per_model"), (1, "pooled")):
                vals = np.array([d[idx] for d in draws if d[idx] is not None])
                if len(vals) < 0.9 * B:
                    res[f"{name}_ci95_{kind}"] = None
                else:
                    res[f"{name}_ci95_{kind}"] = [round(float(x), 4) for x in np.quantile(vals, [0.025, 0.975])]
                    sds[(kind, name)] = float(np.std(vals, ddof=1))
        # two-way variance components: the crossed product bootstrap overstates the variance of a crossed design
        # (McCullagh 2000); estimate +- 1.96 sqrt(var_problems + var_models) is the usual approximation
        for name, idx in (("per_model", 0), ("pooled", 1)):
            if ("problems", name) in sds and ("models", name) in sds:
                est = self.estimate()[idx]
                hw = 1.96 * math.sqrt(sds[("problems", name)] ** 2 + sds[("models", name)] ** 2)
                res[f"{name}_ci95_components"] = [round(est - hw, 4), round(est + hw, 4)]
        return res


def summarize(pairs, panel, lo, hi, model_set=None, B=2000, seed=SEED):
    sel = [p for p in pairs if p["panel"] == panel and p["lo_level"] == lo and p["hi_level"] == hi
           and (model_set is None or p["model"] in model_set)]
    out = {"panel": panel, "contrast": f"{hi}-{lo}", "assigned_pairs": len(sel)}
    for mi, mname in enumerate(("graded", "delivered", "completion")):
        c = Contrast(sel, mi)
        pm, po = c.estimate()
        pm_ps, po_ps = c.estimate(post=True)
        block = {"per_model": None if pm is None else round(pm, 4), "pooled": None if po is None else round(po, 4),
                 "per_model_poststratified": None if pm_ps is None else round(pm_ps, 4),
                 "pooled_poststratified": None if po_ps is None else round(po_ps, 4),
                 "models": len(c.models), "pairs": int(len(c.v)), "problems": len(c.qs), "items": c.items}
        if B and len(c.v) and len(c.models) >= 2:
            block.update(c.bootstrap(B, seed + 7 * mi))
        out[mname] = block
    # descriptive: mean grade at each end among graded pairs, completion at each end
    g = [p for p in sel if p["lo_outcome"] == "played" and p["hi_outcome"] == "played"]
    out["graded_mean_lo"] = round(float(np.mean([p["lo_score"] for p in g])), 4) if g else None
    out["graded_mean_hi"] = round(float(np.mean([p["hi_score"] for p in g])), 4) if g else None
    d = sel
    out["completion_lo"] = round(1 - float(np.mean([p["lo_varied_failed"] for p in d])), 4) if d else None
    out["completion_hi"] = round(1 - float(np.mean([p["hi_varied_failed"] for p in d])), 4) if d else None
    out["cut_share_lo"] = round(float(np.mean([p["lo_cut"] for p in d])), 4) if d else None
    out["cut_share_hi"] = round(float(np.mean([p["hi_cut"] for p in d])), 4) if d else None
    out["fixed_player_failed_pairs"] = int(sum(p["fixed_failed"] for p in sel))
    out["note_delivered"] = ("delivered excludes pairs where the fixed player failed; in a write panel a writer failure "
                             "can never be excluded that way while a successful message is excluded when its reader "
                             "fails (about 10%), which biases delivered slightly toward the failing arm")
    return out


def models_with_all_levels(pairs, panel):
    levels = defaultdict(set)
    for p in pairs:
        if p["panel"] == panel:
            levels[p["model"]].add(p["lo_level"])
            levels[p["model"]].add(p["hi_level"])
    return sorted(m for m, s in levels.items() if s == set(LEVELS))


# ----------------------------------------------------------------------------------------------------------
# reasoning tokens: within-pair dose-response
def cluster_ols(y, X, clusters):
    """OLS with CR1 cluster-robust standard errors. Returns (beta, se)."""
    XtX = X.T @ X
    beta = np.linalg.solve(XtX, X.T @ y)
    e = y - X @ beta
    inv = np.linalg.inv(XtX)
    G = sorted(set(clusters))
    gi = {g: i for i, g in enumerate(G)}
    idx = np.array([gi[c] for c in clusters])
    S = np.zeros((X.shape[1], X.shape[1]))
    for g in range(len(G)):
        m = idx == g
        s = X[m].T @ e[m]
        S += np.outer(s, s)
    n, k = X.shape
    adj = (len(G) / (len(G) - 1)) * ((n - 1) / (n - k))
    V = adj * inv @ S @ inv
    return beta, np.sqrt(np.diag(V)), len(G)


def demean(values, groups):
    values = np.asarray(values, dtype=float)
    keys = sorted(set(groups))
    ki = {k: i for i, k in enumerate(keys)}
    gi = np.array([ki[g] for g in groups])
    if values.ndim == 1:
        s = np.bincount(gi, weights=values, minlength=len(keys))
        c = np.bincount(gi, minlength=len(keys))
        return values - (s / c)[gi]
    out = np.empty_like(values)
    for j in range(values.shape[1]):
        s = np.bincount(gi, weights=values[:, j], minlength=len(keys))
        c = np.bincount(gi, minlength=len(keys))
        out[:, j] = values[:, j] - (s / c)[gi]
    return out


def dose_response(rows, panel_runs, role, include_cuts=False):
    """Within (model, unit) fixed effects: grade on log(1 + reasoning tokens), OLS and 2SLS (effort dummies).
    include_cuts: replies cut at the token ceiling enter with grade 0 and their recorded tokens (graded-only drops
    the highest-token calls, which biases the slope upward)."""
    cut = "decoder_out_of_tokens" if role == "reader" else "encoder_out_of_tokens"
    ok = ("played", cut) if include_cuts else ("played",)
    if include_cuts:
        rows = [dict(r, score=0.0) if r["outcome"] == cut else r for r in rows]
    if role == "reader":
        sub = [r for r in rows if r["source_run"] in panel_runs and r["outcome"] in ok
               and r["decoder_reasoning_tokens"] is not None]
        unit = [(r["decoder_model"], r["encoding_id"]) for r in sub]
        tok = [r["decoder_reasoning_tokens"] for r in sub]
        model = [r["decoder_model"] for r in sub]
        level = [r["decoder_effort"] for r in sub]
    else:
        sub = [r for r in rows if r["source_run"] in panel_runs and r["outcome"] in ok
               and r["encoder_reasoning_tokens"] is not None]
        unit = [(r["encoder_model"], r["question_id"], r["vocabulary"], r["decoder_model"]) for r in sub]
        tok = [r["encoder_reasoning_tokens"] for r in sub]
        model = [r["encoder_model"] for r in sub]
        level = [r["encoder_effort"] for r in sub]
    # keep units with at least two graded readings at different levels
    lv = defaultdict(set)
    for u, l in zip(unit, level):
        lv[u].add(l)
    keep = [i for i, u in enumerate(unit) if len(lv[u]) >= 2]
    y = np.array([sub[i]["score"] for i in keep])
    x = np.log1p(np.array([tok[i] for i in keep], dtype=float))
    U = [unit[i] for i in keep]
    M = [model[i] for i in keep]
    L = [level[i] for i in keep]
    yd, xd = demean(y, U), demean(x, U)
    b, se, G = cluster_ols(yd, xd[:, None], M)
    b_msg, se_msg, G_msg = cluster_ols(yd, xd[:, None], [u[1] if role == "reader" else u[1] for u in U])
    # 2SLS: instruments = effort-level dummies (not low), within unit
    Z = np.column_stack([[1.0 if l == lev else 0.0 for l in L] for lev in LEVELS[1:]])
    Zd = demean(Z, U)
    keepz = [j for j in range(Zd.shape[1]) if np.any(np.abs(Zd[:, j]) > 0)]
    Zd = Zd[:, keepz]
    pi = np.linalg.lstsq(Zd, xd, rcond=None)[0]
    xhat = Zd @ pi
    # first-stage F (homoskedastic, within)
    rss1 = float(np.sum((xd - xhat) ** 2))
    tss1 = float(np.sum(xd ** 2))
    q = Zd.shape[1]
    n_units = len(set(U))
    dof = len(xd) - q - n_units
    F = ((tss1 - rss1) / q) / (rss1 / dof) if dof > 0 and rss1 > 0 else None
    b_iv = float((xhat @ yd) / (xhat @ xd))
    # cluster-robust SE of 2SLS (by model)
    e = yd - b_iv * xd
    G2 = sorted(set(M))
    gi = {g: i for i, g in enumerate(G2)}
    idx = np.array([gi[m] for m in M])
    S = 0.0
    for g in range(len(G2)):
        mm = idx == g
        S += float(xhat[mm] @ e[mm]) ** 2
    denom = float(xhat @ xd) ** 2
    se_iv = math.sqrt((len(G2) / (len(G2) - 1)) * S / denom)
    zero_share = float(np.mean([t == 0 for t in (tok[i] for i in keep)]))
    return {"role": role, "runs": panel_runs, "include_cuts_as_zero": include_cuts,
            "graded_readings": len(keep), "units": n_units, "models": len(set(M)),
            "ols_within_slope_grade_per_log_token": round(float(b[0]), 4),
            "ols_se_cluster_model": round(float(se[0]), 4), "ols_se_cluster_message_or_problem": round(float(se_msg[0]), 4),
            "iv_slope_effort_dummies": round(b_iv, 4), "iv_se_cluster_model": round(se_iv, 4),
            "first_stage_F_within": None if F is None else round(F, 1),
            "share_zero_tokens": round(zero_share, 4),
            "note": "slope = change in grade (0-3) per unit of log(1+reasoning tokens), i.e. per e-fold; "
                    "multiply by ln 2 = 0.693 for a doubling. The IV uses the effort level as an instrument and "
                    "assumes the level changes the grade only through the reported tokens (untested); reported "
                    "tokens are provider counts (quantised in steps of 518 on OpenAI routes)"}


# ----------------------------------------------------------------------------------------------------------
def factorial(rows, B=2000, seed=SEED):
    """Quartets: writer m at low and high on item (q, v), each message read by reader r at low (matched-write)
    and at high (matched-factorial). Interaction = reader gain on the high-effort message minus reader gain on
    the low-effort message."""
    mw = [r for r in rows if r["source_run"] == "matched-write-20261117"]
    fx = [r for r in rows if r["source_run"] in ("matched-factorial-a-20261117", "matched-factorial-b-20261117")]
    by_msg_reader = {}
    for r in mw + fx:
        by_msg_reader[(r["encoding_id"], r["decoder_model"], r["decoder_effort"])] = r
    msgs = defaultdict(dict)       # (writer, q, v, reader) -> writer level -> encoding_id
    for r in fx:
        msgs[(r["encoder_model"], r["question_id"], r["vocabulary"], r["decoder_model"])][r["encoder_effort"]] = r["encoding_id"]
    # writer failures: the intended message never existed; recover from matched-write rows of the same reader
    for r in mw:
        key = (r["encoder_model"], r["question_id"], r["vocabulary"], r["decoder_model"])
        if key in msgs and r["encoder_effort"] in ("low", "high") and r["encoder_effort"] not in msgs[key]:
            msgs[key][r["encoder_effort"]] = r["encoding_id"]
    quartets = []
    for key, lv in msgs.items():
        if "low" not in lv or "high" not in lv:
            continue
        cells = {}
        for wl in ("low", "high"):
            for rl in ("low", "high"):
                cells[(wl, rl)] = by_msg_reader.get((lv[wl], key[3], rl))
        quartets.append((key, cells))
    vals = {"graded": [], "delivered": []}
    meta = {"graded": [], "delivered": []}
    complete_quartets = 0
    for key, c in quartets:
        if any(v is None for v in c.values()):
            continue
        complete_quartets += 1
        sc = {k: (v["score"] if v["outcome"] == "played" else None) for k, v in c.items()}
        if all(s is not None for s in sc.values()):
            inter = (sc[("high", "high")] - sc[("low", "high")]) - (sc[("high", "low")] - sc[("low", "low")])
            vals["graded"].append(inter)
            meta["graded"].append(key)
        de = {k: (v["score"] if v["outcome"] == "played" else 0.0) for k, v in c.items()}
        inter = (de[("high", "high")] - de[("low", "high")]) - (de[("high", "low")] - de[("low", "low")])
        vals["delivered"].append(inter)
        meta["delivered"].append(key)
    out = {"quartets_found": len(quartets), "quartets_all_four_assigned": complete_quartets}
    rng = np.random.default_rng(seed)
    for k in ("graded", "delivered"):
        v = np.array(vals[k])
        writers = sorted({m[0] for m in meta[k]})
        qs = sorted({m[1] for m in meta[k]})
        wi = np.array([writers.index(m[0]) for m in meta[k]])
        qi = np.array([qs.index(m[1]) for m in meta[k]])

        def est(wm, wq):
            w = wm[wi] * wq[qi]
            num = np.bincount(wi, weights=wq[qi] * v, minlength=len(writers))
            den = np.bincount(wi, weights=wq[qi], minlength=len(writers))
            ok = (den > 0) & (wm > 0)
            pm = float(np.sum(wm[ok] * num[ok] / den[ok]) / np.sum(wm[ok])) if ok.any() else None
            po = float(w @ v / w.sum()) if w.sum() > 0 else None
            return pm, po

        pm, po = est(np.ones(len(writers)), np.ones(len(qs)))
        draws = []
        for _ in range(B):
            wm = np.bincount(rng.integers(0, len(writers), len(writers)), minlength=len(writers)).astype(float)
            wq = np.bincount(rng.integers(0, len(qs), len(qs)), minlength=len(qs)).astype(float)
            draws.append(est(wm, wq))
        pmd = np.array([d[0] for d in draws if d[0] is not None])
        pod = np.array([d[1] for d in draws if d[1] is not None])
        # the four cell means (graded quartets only), for the record
        out[k] = {"quartets": int(len(v)), "writer_models": len(writers), "problems": len(qs),
                  "interaction_per_writer_model": round(pm, 4), "interaction_pooled": round(po, 4),
                  "per_model_ci95_both": [round(float(x), 4) for x in np.quantile(pmd, [0.025, 0.975])],
                  "pooled_ci95_both": [round(float(x), 4) for x in np.quantile(pod, [0.025, 0.975])]}
    cellmeans = {}
    for wl in ("low", "high"):
        for rl in ("low", "high"):
            s = [c[(wl, rl)]["score"] for key, c in quartets
                 if all(v is not None and v["outcome"] == "played" for v in c.values())]
            cellmeans[f"writer_{wl}_reader_{rl}"] = round(float(np.mean(s)), 4) if s else None
    out["graded_cell_means"] = cellmeans
    out["definition"] = ("[grade(writer high, reader high) - grade(writer low, reader high)] - "
                         "[grade(writer high, reader low) - grade(writer low, reader low)]; positive = the writer's "
                         "effort helps more when the reader also reasons more (equivalently, reader effort helps more "
                         "on high-effort messages). Negative = reader effort helps more on low-effort messages.")
    return out


def reread_noise(rows):
    """Independent repeat readings of the same message by the same reader at the same effort."""
    runs = ("matched-reread-a-20261117", "matched-reread-b-20261117")
    base = defaultdict(list)
    for r in rows:
        if r["source_run"] in runs or r["source_run"] in ("matched-read-20261117", "coverage-20261117",
                                                           "coverage-read2-20261117"):
            base[(r["encoding_id"], r["decoder_model"], r["decoder_effort"])].append(r)
    diffs = defaultdict(list)
    for key, rs in base.items():
        played = [r for r in rs if r["outcome"] == "played"]
        if len(played) >= 2 and any(r["source_run"] in runs for r in played):
            # all pairs within the key
            for i in range(len(played)):
                for j in range(i + 1, len(played)):
                    diffs[key[2]].append(played[j]["score"] - played[i]["score"])
    out = {}
    for lev, d in diffs.items():
        d = np.array(d)
        out[lev] = {"pairs": int(len(d)), "sd_of_difference": round(float(np.std(d, ddof=1)), 4),
                    "mean_abs_difference": round(float(np.mean(np.abs(d))), 4),
                    "share_identical": round(float(np.mean(d == 0)), 4)}
    return out


def cut_shares(rows, final_runs):
    """Share of assignments that ended at the token ceiling, by role and requested effort (final-prompt runs)."""
    out = {"reader": {}, "writer": {}}
    for role, eff, cutname in (("reader", "decoder_effort", "decoder_out_of_tokens"),
                               ("writer", "encoder_effort", "encoder_out_of_tokens")):
        for lev in LEVELS:
            sub = [r for r in rows if r["source_run"] in final_runs and r[eff] == lev and str(r.get("counted", "1")) != "0"]
            if role == "reader":
                sub = [r for r in sub if r["outcome"] not in FAIL_WRITER]
            n = len(sub)
            c = sum(r["outcome"] == cutname for r in sub)
            ref = sum(r["outcome"] == ("decoder_refused" if role == "reader" else "encoder_refused") for r in sub)
            out[role][lev] = {"assigned": n, "cut": c, "cut_share": round(c / n, 4) if n else None,
                              "refused": ref, "refused_share": round(ref / n, 4) if n else None}
    return out


# ----------------------------------------------------------------------------------------------------------
def ht_compare(pairs, prob_csv: Path, design_json: Path):
    """Horvitz-Thompson weights of the checkout's weighted_contrasts.py, recomputed from a replayed probability
    file, against the unweighted per-model contrasts."""
    design = json.loads(design_json.read_text())
    n_fam = len(design["families"])
    fam_of = {q: f for f, qs in design["families"].items() for q in qs}
    probs = {}
    with prob_csv.open(newline="", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            probs[(r["role"], r["model"], r["question_id"], r["vocabulary"], r["reference_model"])] = r
    # eligible reference counts from the sampling files
    elig = {}
    for role in ("read", "write"):
        f = design_json.parent / f"matched-{role}-20261117-sampling.json"
        for r in json.loads(f.read_text()):
            for ref in r["reference_choices"]:
                elig[(role, r["model"], r["question_id"], r["version"], ref.rsplit("@", 1)[0])] = r["eligible_reference_count"]
    out = []
    for panel, role in (("read", "read"), ("write", "write")):
        sub = [p for p in pairs if p["panel"] == panel]
        bykey = defaultdict(list)
        for p in sub:
            bykey[(p["model"], p["lo_level"], p["hi_level"])].append(p)
        for (m, lo, hi), ps in sorted(bykey.items()):
            ws, gs, ds = [], [], []
            for p in ps:
                k = (role, m, p["question_id"], p["vocabulary"], p["partner"])
                if k not in probs:
                    continue
                pi = float(probs[k]["full_item_and_reference_probability_mc"])
                mass = 1.0 / (n_fam * 2 * len(design["families"][fam_of[p["question_id"]]]) * elig[k])
                w = mass / pi
                g, d, _ = measures(p)
                ws.append(w)
                gs.append(g)
                ds.append(d)
            if not ws:
                continue
            ws = np.array(ws)
            gm = [(w, g) for w, g in zip(ws, gs) if g is not None]
            dm = [(w, d) for w, d in zip(ws, ds) if d is not None]
            row = {"panel": panel, "model": m, "contrast": f"{hi}-{lo}", "pairs": len(ws),
                   "weight_cv": round(float(np.std(ws) / np.mean(ws)), 4),
                   "weight_max_over_min": round(float(ws.max() / ws.min()), 4)}
            if gm:
                w_, v_ = np.array([a for a, _ in gm]), np.array([b for _, b in gm])
                row["graded_ht"] = round(float(w_ @ v_ / w_.sum()), 4)
                row["graded_unweighted"] = round(float(v_.mean()), 4)
            if dm:
                w_, v_ = np.array([a for a, _ in dm]), np.array([b for _, b in dm])
                row["delivered_ht"] = round(float(w_ @ v_ / w_.sum()), 4)
                row["delivered_unweighted"] = round(float(v_.mean()), 4)
            out.append(row)
    return out


# ----------------------------------------------------------------------------------------------------------
def run(B=2000, ht_prob=None, ht_design=None, bench=BENCH):
    rows = load(bench)
    sources = {s["run"]: s for s in json.loads((bench / "sources.json").read_text(encoding="utf-8"))}
    final_runs = {r for r, s in sources.items() if s["final"]}
    pairs = build_pairs(rows) + build_pairs_effort_round(rows)
    res = {"what": "design-based effort contrasts from the matched panels (no model, no weights); grade points 0-3",
           "bootstrap_draws": B, "seed": SEED, "contrasts": [], "balanced": {},
           "panels": {"read": "matched-read: same frozen low-effort message, same reader model, two efforts (primary)",
                      "write": "matched-write: same writer model, same problem, same low-effort reference reader (primary)",
                      "ladder": "matched-ladder: 16 frozen messages, 7 readers at low/high/xhigh/max (replication)",
                      "repeat": "matched-repeat-a/b: independent writer repeats on the common block (replication)",
                      "effort_read": "effort round: calibration low reading vs effort-run reading of the same message "
                                     "by the same reader (ceiling 8,000 at low, 32,000 above; different targets)",
                      "effort_write": "effort round: calibration message vs effort-run message of the same writer on "
                                      "the same problem, read by the same low reader"}}
    adjacent = [("low", "medium"), ("medium", "high"), ("high", "xhigh"), ("xhigh", "max"), ("high", "max")]
    for panel in list(PANELS) + ["effort_read", "effort_write"]:
        levels_in = sorted({p["hi_level"] for p in pairs if p["panel"] == panel} |
                           {p["lo_level"] for p in pairs if p["panel"] == panel}, key=LEVELS.index)
        for lev in LEVELS[1:]:
            if lev in levels_in and "low" in levels_in:
                c = summarize(pairs, panel, "low", lev, B=B)
                c["kind"] = "vs_low"
                c["model_set"] = "all models with the level"
                if c["assigned_pairs"]:
                    res["contrasts"].append(c)
        for lo, hi in adjacent:
            if lo in levels_in and hi in levels_in and lo != "low":
                c = summarize(pairs, panel, lo, hi, B=B)
                c["kind"] = "adjacent"
                c["model_set"] = "all models with both levels"
                if c["assigned_pairs"]:
                    res["contrasts"].append(c)
        bal = models_with_all_levels(pairs, panel)
        res["balanced"][panel] = {"models": [short(m) for m in bal], "n_models": len(bal), "contrasts": []}
        if bal:
            for lev in LEVELS[1:]:
                c = summarize(pairs, panel, "low", lev, model_set=set(bal), B=B)
                c["kind"] = "vs_low"
                res["balanced"][panel]["contrasts"].append(c)
            for lo, hi in adjacent:
                if lo != "low":
                    c = summarize(pairs, panel, lo, hi, model_set=set(bal), B=B)
                    c["kind"] = "adjacent"
                    res["balanced"][panel]["contrasts"].append(c)
    res["dose_response"] = {
        "reader_matched_read": dose_response(rows, ["matched-read-20261117"], "reader"),
        "reader_matched_read_cuts_as_zero": dose_response(rows, ["matched-read-20261117"], "reader", include_cuts=True),
        "reader_matched_ladder": dose_response(rows, ["matched-ladder-20261117"], "reader"),
        "writer_matched_write": dose_response(rows, ["matched-write-20261117"], "writer"),
        "writer_matched_write_cuts_as_zero": dose_response(rows, ["matched-write-20261117"], "writer", include_cuts=True),
    }
    res["factorial"] = factorial(rows, B=B)
    res["reread_noise"] = reread_noise(rows)
    res["cut_shares_final_runs"] = cut_shares(rows, final_runs)
    if ht_prob is not None:
        res["ht_comparison"] = ht_compare(pairs, Path(ht_prob), Path(ht_design))
    return res, pairs


PAIR_COLUMNS = ["panel", "source_run", "model", "partner", "question_id", "vocabulary", "family", "lo_level",
                "hi_level", "lo_encoding_id", "hi_encoding_id", "lo_game_id", "hi_game_id", "lo_outcome",
                "hi_outcome", "lo_score", "hi_score", "lo_tokens", "hi_tokens", "fixed_failed", "lo_varied_failed",
                "hi_varied_failed", "lo_cut", "hi_cut", "graded_diff", "delivered_diff", "completion_diff"]


def write_pairs(pairs, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=PAIR_COLUMNS)
        w.writeheader()
        for p in pairs:
            g, d, c = measures(p)
            row = {k: p[k] for k in PAIR_COLUMNS if k in p}
            row["graded_diff"] = "" if g is None else g
            row["delivered_diff"] = "" if d is None else d
            row["completion_diff"] = "" if c is None else c
            for k in ("lo_score", "hi_score", "lo_tokens", "hi_tokens"):
                if row[k] is None:
                    row[k] = ""
            w.writerow(row)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--bench", type=Path, default=BENCH)
    ap.add_argument("--ht-probabilities", type=Path, default=None,
                    help="selected_reference_probabilities.csv replayed from the checkout's replay_sampling.py")
    ap.add_argument("--ht-design", type=Path, default=None, help="the checkout's matched-panel design.json")
    ap.add_argument("--print", action="store_true")
    args = ap.parse_args(argv)
    res, pairs = run(B=args.boot, ht_prob=args.ht_probabilities, ht_design=args.ht_design, bench=args.bench)
    args.out.mkdir(parents=True, exist_ok=True)
    write_pairs(pairs, args.out / "matched_pairs.csv")
    # merge into effort_effects.json under "design_based" (tools/global_ratings.py writes "model_based")
    path = args.out / "effort_effects.json"
    eff = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if args.ht_probabilities is None and "ht_comparison" in eff.get("design_based", {}):
        res["ht_comparison"] = eff["design_based"]["ht_comparison"]      # keep a comparison made earlier
    eff["design_based"] = res
    path.write_text(json.dumps(eff, indent=1) + "\n", encoding="utf-8")
    for c in res["contrasts"]:
        if c["panel"] in ("read", "write"):
            g, d, cp = c["graded"], c["delivered"], c["completion"]
            print(f"{c['panel']:6s} {c['contrast']:13s} graded {g['per_model']:+.3f} ({g['models']} models, {g['pairs']} pairs)"
                  f"  delivered {d['per_model'] if d['per_model'] is None else round(d['per_model'], 3):+}  completion {cp['per_model']:+.3f}")
    print(f"wrote {args.out / 'matched_pairs.csv'} ({len(pairs)} pairs) and {path} (design_based)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
