#!/usr/bin/env python3
"""tools/robust_tables.py: writes data/analysis/robust/ (ratings.csv, effort_curves.csv, effort_contrasts.csv,
effort_common.csv, cuts.csv, summary.json, README.md) from data/benchmark/ and data/studies/balanced-20261202/.

    python3 -B tools/robust_tables.py                  # 100 refits of each kind, one process (about four minutes)
    python3 -B tools/robust_tables.py --boot 0         # point estimates only (no intervals, no ties: not for release)
    python3 -B tools/check_robust_ratings.py           # refits the point estimates and compares them with ratings.csv

Copied from the research tree's studies-panel/estimator/make_tables.py (sha256 c0e0e4a2f9580160), its path for released
plus later games (main_rows), changed only where it reads and writes files: the later games are the study
data/studies/balanced-20261202/ (robust_ratings.study_rows), the output folder is data/analysis/robust/, the table
robust.csv is named ratings.csv, stored refits go to the system's temporary folder, and README.md is written from the
tables (write_readme, added at the end). The estimator's own description of every column follows.

Fits the released games with robust_ratings.py and writes the tables of this folder.

    python3 -B make_tables.py            # robust.csv, steps.csv, effort_curves.csv, effort_contrasts.csv,
                                         # effort_common.csv, tests/reproduce.json, tests/summary.json
    python3 -B make_tables.py --boot 0   # point estimates only (seconds)
    python3 -B make_tables.py --rows new_rows.jsonl --out DIR [--boot 100] [--reuse]
                                         # released plus later games, every model (one process): robust.csv,
                                         # effort_curves.csv, effort_contrasts.csv, effort_common.csv, cuts.csv, summary.json in DIR

ADOPTED: the corrections applied before the published fit (README.md, "Switches"). Every other switch is reported
on its own in steps.csv and is not part of the published number.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

os.environ.setdefault("VECLIB_MAXIMUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
import tempfile  # noqa: E402
CACHE = Path(tempfile.gettempdir()) / "ust-robust-tables"     # stored refits (--reuse); never in the repository
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402

import robust_ratings as RR  # noqa: E402

L5 = RR.LEVELS
ADOPTED = dict(kt_host="drop", multi_answer="fix")
SWITCHES = {
    "kt_host_dropped": dict(kt_host="drop"),
    "wafer_low_dropped": dict(wafer_low="drop"),
    "wafer_low_relabelled_high": dict(wafer_low="relabel_high"),
    "multi_answer_fixed": dict(multi_answer="fix"),
    "multi_answer_fixed_superseded_only": dict(multi_answer="fix_superseded"),
    "repeated_cells_kept_once": dict(repeated_cells="first"),
    "frontier_rereads_dropped": dict(frontier_rereads="drop"),
}
SELECTION_GRADE = 0.5       # grade points (of 3) by which the cut calls are allowed to differ from the graded ones


def r2(x):
    return "" if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), 2)


def write_csv(path: Path, rows: list[dict], cols=None):
    cols = cols or list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c, "") for c in cols])


def ranks(vals: dict) -> dict:
    return {m: n + 1 for n, m in enumerate(sorted(vals, key=lambda m: -vals[m]))}


def rating_of(t: RR.Table) -> dict:
    return {m: v[2] for m, v in t.ratings().items()}


DEFAULT_GAPS = [("openai/gpt-6.2-astra", "openai/gpt-6-astra"), ("openai/gpt-6.2-sol", "openai/gpt-6.1-sol")]
THIN = 30                   # a cell with fewer graded readings is "thin"
MSG = "messages_given_these_45_secrets"     # the messages interval resamples messages within each of the 45 secrets
TIE_RULE = ("neighbours in the ranking are tied when their rating difference is smaller than the SD of that difference "
            "over the secrets refits (no widening); ties chain, so a group is a run of such neighbours")
SHRINK_NOTE = ("own response to effort is shrunk toward the common effect: the fit shows about departure_share_shown of a true "
               "departure; against paired raw contrasts the review found about 3/4 on average (README, Shrinkage of departures)")
REVIEW_NOTES = {
    "secrets_interval": "approximate and somewhat narrow: in the reviewer's simulation the secrets-bootstrap SD was 0.88 of the true RMSE "
                        "(audit/14-robust-ratings/findings.json)",
    "messages_interval": "conditional on these 45 secrets (messages resampled within secret); it says nothing about other secrets",
    "partners": "no interval contains the choice of partners: neither bootstrap resamples reader or writer models; a writer-skill x "
                "reader-skill pairing term (open_questions.pairing_term) is not in the fit; the review found writer x reader-model "
                "residual shifts with SD 5.8 points against 2.4 expected from sampling (audit/14-robust-ratings/findings.json)",
    "effective_scales": "the working variance is mu(1-mu) while the grades' dispersion is about 0.37 of it, so every penalty acts at "
                        "about 0.61 of its stated scale: per-effort terms 3.1 (writer) and 4.6 (reader) instead of 5 and 7.5, "
                        "secret terms 6.1 instead of 10, model terms 18 instead of 30 (audit/14-robust-ratings/findings.json)",
    "departures": "per-model departures from the common effort effect are compressed toward it: fitted on paired high-minus-low "
                  "changes, slope 0.65 where the paired contrasts' reliability allows 0.86 (about 3/4 shown); Claude Opus 5 writer "
                  "+21.0 in the fit against about +28 paired (audit/14-robust-ratings/findings.json)",
    "weights": "no arm of the later games is weighted: the inclusion probability carried by the random arm is not used",
}


def tie_groups(order: list, values, draws, ix: dict, code: str = "C", key=None):
    """TIE_RULE on the models in `order` (best first). Returns label per model ('2-3' for a group, '1' alone),
    the gap to the next model, the SD of that gap over the refits, and the groups. key(m): the table key of the
    model's headline (default (code, m))."""
    key = key or (lambda m: (code, m))
    gap, sd, tied = {}, {}, []
    for a, b in zip(order, order[1:]):
        ia, ib = ix[key(a)], ix[key(b)]
        gap[a] = float(values[ia] - values[ib])
        sd[a] = float(np.std(draws[:, ia] - draws[:, ib], ddof=1))
        tied.append(gap[a] < sd[a])
    groups, cur = [], [order[0]]
    for k, b in enumerate(order[1:]):
        if tied[k]:
            cur.append(b)
        else:
            groups.append(cur)
            cur = [b]
    groups.append(cur)
    pos = {m: n + 1 for n, m in enumerate(order)}
    label = {}
    for g in groups:
        for m in g:
            label[m] = str(pos[g[0]]) if len(g) == 1 else f"{pos[g[0]]}-{pos[g[-1]]}"
    return label, gap, sd, groups


def first_place(order: list, draws, ix: dict, code: str = "C", key=None):
    """Share of refits in which each model has the highest rating (key(m): the headline's table key)."""
    key = key or (lambda m: (code, m))
    cols = [ix[key(m)] for m in order]
    cnt = Counter(order[int(j)] for j in np.argmax(draws[:, cols], axis=1))
    return {m: round(cnt.get(m, 0) / draws.shape[0], 3) for m in order}


class Departures:
    """How much of a model's own departure from the common effort effect the fit shows. For a quantity l and a
    direction e of the model's own per-effort terms (its cells moving apart, all their readings by the same amount),
    share = (l H^-1 J e) / (l e): the fitted move over the true move, the estimator's own response (RR.leverage).
    1 = no shrinkage; it is computed under the working covariance, which the estimator uses."""

    def __init__(self, f, t, lev_cells, lev):
        self.lev, self.t = lev, t
        self.cell = {c: n for n, c in enumerate(lev_cells)}
        cols = [f.model.col[k] for k in f.model.names if k[0] in ("u", "w")]
        self.Luw = t.L[:, cols]

    def share(self, plus: list, minus: list, direction: dict):
        """plus/minus: table keys whose sum minus sum is the quantity; direction: {cell: weight}."""
        if not all(c in self.cell for c in direction):
            return None
        idx = [self.cell[c] for c in direction]
        w = np.array(list(direction.values()), dtype=float)
        rows_p = [self.t.index[k] for k in plus]
        rows_m = [self.t.index[k] for k in minus]
        num = float((self.lev[rows_p].sum(0) - (self.lev[rows_m].sum(0) if rows_m else 0.0))[idx] @ w)
        den = float((self.Luw[rows_p].sum(0) - (self.Luw[rows_m].sum(0) if rows_m else 0.0))[idx] @ w)
        return num / den if abs(den) > 1e-9 else None

    def contrast(self, code, m, a, b):
        roles = {"W": ("writer",), "R": ("reader",), "C": ("writer", "reader")}[code]
        d = {}
        for role in roles:
            d[(role, m, b)] = 1.0
            d[(role, m, a)] = -1.0
        return self.share([(code + "y", m, a, b)], [], d)

    def curve(self, code, m, a):
        roles = {"W": ("writer",), "R": ("reader",), "C": ("writer", "reader")}[code]
        return self.share([(code + "c", m, a)], [(code + "k", m, a)], {(role, m, a): 1.0 for role in roles})


def main_rows(args) -> int:
    """Released plus later games, every model, on the scale whose origin is the released models.

    - A later row is a graded reading when its outcome is 'played' and it is counted; a cut reply is missing.
    - Rows of every arm enter alike (an inclusion probability is not a weight in this fit).
    - A reading of a recorded message carries the released encoding_id, so it joins that message's term.
    - 100 = the mean rating of the models of the release, in each role: a model that is new does not move it.
    """
    import hashlib
    t0 = time.time()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    labs = dict(RR.model_labs())
    short = lambda m: m.split("/")[1]

    # ------------------------------------------------------------------ rows
    rel_assigned = RR.load_games(played_only=False, **ADOPTED)
    rel = RR.graded(rel_assigned)
    released_models = sorted({r["encoder_model"] for r in rel} | {r["decoder_model"] for r in rel})
    raw = RR.study_rows() if args.rows in (None, "study") else RR.read_rows(args.rows)
    new_all = RR.normalise_rows(raw)
    kt_msgs = {i for i, h in RR.writer_hosts(required=True).items() if h["writer_host"] == "KT"}

    def on_kt(r):       # the adopted correction reaches later readings too: nothing written or read on the host KT
        return ((r["encoding_id"] in kt_msgs and r["encoder_model"] == RR.KT_MODEL) or (r["encoder_model"] == RR.KT_MODEL and r.get("encoder_host") == "KT")
                or (r["decoder_model"] == RR.KT_MODEL and r.get("decoder_host") == "KT"))

    dropped_kt = sum(on_kt(r) for r in new_all)
    new_all = [r for r in new_all if not on_kt(r)]
    for r in new_all:
        labs.setdefault(r["encoder_model"], r.get("encoder_lab") or "")
        labs.setdefault(r["decoder_model"], r.get("decoder_lab") or "")
    assigned = RR.add_rows(rel_assigned, new_all)
    rows = RR.graded(assigned)
    n_new = sum(1 for r in rows if r.get("is_new"))
    new_models = sorted(({r["encoder_model"] for r in rows} | {r["decoder_model"] for r in rows}) - set(released_models))
    new_secrets = sorted({r["question_id"] for r in rows} - {r["question_id"] for r in rel})
    info = {"rows_file": RR.rows_label(args.rows), "rows_file_sha256": RR.rows_sha256(args.rows),
            "later_rows": len(raw), "later_rows_by_outcome": dict(Counter(r["outcome"] for r in new_all)),
            "later_rows_not_counted": sum(1 for r in new_all if not r["counted"]), "later_rows_dropped_host_KT": dropped_kt,
            "later_rows_by_arm_graded": dict(Counter(r.get("arm") or "" for r in rows if r.get("is_new"))),
            "graded_readings": {"released": len(rel), "later": n_new, "fitted": len(rows)},
            "released_corrections": ADOPTED, "models": len(released_models) + len(new_models), "models_not_in_the_release": new_models,
            "secrets_not_in_the_release": new_secrets,
            "origin": f"100 = mean rating of the {len(released_models)} models of the release in each role; later models are placed on that scale"}

    # ------------------------------------------------------------------ fit
    f = RR.fit(rows, RR.ROBUST)
    centre = set(released_models)
    t = RR.standardise(f, centre=centre)
    rt = t.ratings()
    models = sorted(rt, key=lambda m: -rt[m][2])
    rank = {m: n + 1 for n, m in enumerate(models)}
    # the second headline: the model's value at its top setting (highest effort with games in both roles), same scale
    top = RR.top_settings(f.model)
    tkey = {m: ("Cc", m, top[m]) for m in rt}
    rtop = {m: (t.get(("Wc", m, top[m])), t.get(("Rc", m, top[m])), t.get(tkey[m])) for m in rt}
    models_top = sorted(rtop, key=lambda m: -rtop[m][2])
    rank_top = {m: n + 1 for n, m in enumerate(models_top)}
    order = models_top if args.headline == "top" else models          # row order of the tables
    info["headline"] = args.headline
    info["fit"] = {"parameters": int(f.model.p), "messages": int(f.model.M), "message_reader_cells": int(f.model.C), **f.model.last,
                   "spec": {k: getattr(RR.ROBUST, k) for k in ("tau_u", "tau_w", "rho_msg", "rho_cell", "tau_ws", "tau_rs")}}
    t_all = RR.standardise(f)
    info["origin_check"] = {"mean_rating_of_the_released_models": round(float(np.mean([rt[m][2] for m in released_models])), 4),
                            "shift_if_every_model_defined_the_origin": round(float(t_all.get(("C", models[0])) - rt[models[0]][2]), 3)}
    print(f"fit: {len(rows):,} graded readings ({len(rel):,} released, {n_new:,} later), {f.model.p} parameters, {round(time.time() - t0, 1)} s", flush=True)

    # released games alone (the published robust rating), for comparison
    f_rel, t_rel = RR.fit_and_standardise(rel, RR.ROBUST)
    rr_, rel_rank = t_rel.ratings(), t_rel.ranks()
    pub = {}
    if (HERE / "robust.csv").exists():
        with (HERE / "robust.csv").open(encoding="utf-8", newline="") as fh:
            pub = {r["model"]: r for r in csv.DictReader(fh)}
    pub_ok = bool(pub) and all(m in pub and abs(float(pub[m]["robust_rating"]) - rr_[m][2]) < 0.011 for m in rr_)
    if not pub_ok:
        print(f"WARNING: {HERE / 'robust.csv'} is missing or does not match the released games: the released-games-alone "
              "interval columns are left blank", flush=True)
    info["released_games_alone_intervals_from"] = str(HERE / "robust.csv") if pub_ok else "not available (left blank)"

    def pubv(m, name):              # the release-only table, either column name
        p_ = pub.get(m, {}) if pub_ok else {}
        return p_.get(name.replace("messages", MSG), p_.get(name, ""))

    # ------------------------------------------------------------------ the message term ties later readings to recorded ones
    mu = f.model.predict(f.theta)
    res = 3.0 * (f.model.y - mu)
    pe = (f.model.y - mu) / np.sqrt(mu * (1 - mu))
    isnew = np.array([bool(r.get("is_new")) for r in f.rows])
    mterm = f.model.message_terms(f.theta)
    nb_new = np.bincount(f.model.mi, weights=isnew, minlength=f.model.M)
    nb_old = np.bincount(f.model.mi, weights=~isnew, minlength=f.model.M)
    both = (nb_new > 0) & (nb_old > 0)
    cand = np.flatnonzero((nb_old >= 10) & (nb_new >= 10))
    g = int(cand[np.argmax(np.minimum(nb_old, nb_new)[cand])]) if len(cand) else int(np.argmax(np.where(both, nb_new, -1)))
    idx = np.flatnonzero(f.model.mi == g)
    r0 = f.rows[idx[0]]
    sum_old = np.bincount(f.model.mi, weights=pe * ~isnew, minlength=f.model.M)
    sum_new = np.bincount(f.model.mi, weights=pe * isnew, minlength=f.model.M)
    k3 = (nb_old >= 3) & (nb_new >= 3)
    info["message_tie"] = {
        "messages_with_released_and_later_readings": int(both.sum()), "later_readings_of_recorded_messages": int(sum(1 for r in rows if r.get("is_new") and r["encoding_id"] in {x["encoding_id"] for x in rel})),
        "later_readings_of_messages_written_later": int(sum(1 for r in rows if r.get("is_new") and int(r["encoding_id"]) >= 10 ** 9)),
        "example": {"encoding_id": r0["encoding_id"], "writer": f"{r0['encoder_model']}@{r0['encoder_effort']}", "secret": r0["question_id"], "word_list": r0["vocabulary"],
                    "one_block_in_the_fit": bool(len(set(f.model.mi[idx].tolist())) == 1), "released_readings": int(nb_old[g]), "later_readings": int(nb_new[g]),
                    "source_runs_released": sorted({f.rows[i]["source_run"] for i in idx if not isnew[i]})[:6],
                    "mean_residual_grade_points_released": round(float(res[idx][~isnew[idx]].mean()), 3), "mean_residual_grade_points_later": round(float(res[idx][isnew[idx]].mean()), 3),
                    "message_term_rating_points": round(float(mterm[g]), 2)},
        "across_messages_with_3_or_more_readings_in_each_period": {
            "messages": int(k3.sum()),
            "correlation_of_mean_residual_then_and_now": round(float(np.corrcoef((sum_old / np.maximum(nb_old, 1))[k3], (sum_new / np.maximum(nb_new, 1))[k3])[0, 1]), 3) if k3.sum() > 2 else None}}
    print("message tie:", json.dumps(info["message_tie"]["example"]), "| across messages:", json.dumps(info["message_tie"]["across_messages_with_3_or_more_readings_in_each_period"]), flush=True)

    # ------------------------------------------------------------------ cuts and selected cells
    cut = {(c["role"], c["model"], c["effort"]): c for c in RR.cut_table(assigned)}
    newc = defaultdict(lambda: Counter())
    seen = set()
    for r in new_all:
        o = r["outcome"]
        if int(r["encoding_id"]) >= 10 ** 9 and r["encoding_id"] not in seen:        # a writer call made later
            seen.add(r["encoding_id"])
            k = ("writer", r["encoder_model"], r["encoder_effort"])
            newc[k]["calls"] += 1
            newc[k]["cut"] += o == RR.FAIL_WRITER_CUT
        if r.get("counted") and o == "played":
            newc[("writer", r["encoder_model"], r["encoder_effort"])]["graded"] += 1
        if str(o).startswith("encoder_"):
            continue
        k = ("reader", r["decoder_model"], r["decoder_effort"])
        newc[k]["calls"] += 1
        newc[k]["cut"] += o == RR.FAIL_READER_CUT
        newc[k]["graded"] += bool(r.get("counted") and o == "played")
    for k, c in cut.items():
        n = newc.get(k, {})
        c["calls_later"], c["cut_later"], c["graded_readings_later"] = int(n.get("calls", 0)), int(n.get("cut", 0)), int(n.get("graded", 0))
        c["share_cut_later"] = round(c["cut_later"] / c["calls_later"], 4) if c["calls_later"] else ""
        c["thin"] = int(0 < c["graded_readings"] < THIN)
    write_csv(out / "cuts.csv", list(cut.values()))

    eta_all = f.model.X @ f.theta
    eta_cell = defaultdict(list)
    for r, e in zip(f.rows, eta_all):
        eta_cell[("writer", r["encoder_model"], r["encoder_effort"])].append(e)
        eta_cell[("reader", r["decoder_model"], r["decoder_effort"])].append(e)

    def cell_shift(key):
        c = cut.get(key)
        if not c or not c["selected"] or not eta_cell.get(key):
            return 0.0
        eta = np.array(eta_cell[key])
        base = float(RR.expit(eta).mean())
        delta = float(c["share_cut"]) * SELECTION_GRADE / 3.0

        def shift(target):
            lo, hi = -12.0, 12.0
            for _ in range(60):
                mid = 0.5 * (lo + hi)
                if RR.expit(eta + mid).mean() < target:
                    lo = mid
                else:
                    hi = mid
            return abs(0.5 * (lo + hi)) / RR.UNIT

        down = shift(max(base - delta, 1e-4))
        up = shift(base + delta) if base + delta < 0.999 else down
        return float(min(max(down, up), 60.0))

    lev_cells, lev = RR.leverage(f, t)
    shifts = np.array([cell_shift(k) for k in lev_cells])
    cell_model = np.array([k[1] for k in lev_cells])
    own = np.array([[1.0 if (len(k) < 2 or k[0] in ("alpha", "beta", "ab") or k[1] == cm) else 0.0 for cm in cell_model] for k in t.keys])
    allow_all = (np.abs(lev) * own) @ shifts
    own_lev = {k: float(lev[t.index[(("W" if k[0] == "writer" else "R") + "c", k[1], k[2])], n]) for n, k in enumerate(lev_cells)}
    ix = t.index

    def allowance_of(key):
        i = ix.get(key)
        return 0.0 if i is None else float(allow_all[i])

    # ------------------------------------------------------------------ intervals (one process unless --jobs says otherwise)
    extra = RR.shrinkage_sd(f, t)
    gaps = [tuple(x.split(",")) for x in args.gap] if args.gap else DEFAULT_GAPS
    gaps = [(a, b) for a, b in gaps if ("C", a) in ix and ("C", b) in ix]
    if args.boot:
        cache = CACHE / f"boot_rows_{info['rows_file_sha256'][:12]}_{args.boot}.npz"
        z = np.load(cache) if (args.reuse and cache.exists()) else None
        if z is not None and z["theta"].shape == f.theta.shape and np.allclose(z["theta"], f.theta, atol=1e-7):
            ds = RR.redraw(f, z["theta_secret"], z["qmult_secret"], centre=centre)
            dm = RR.redraw(f, z["theta_message"], z["qmult_message"], centre=centre)
            print("stored refits reused", round(time.time() - t0, 1), "s", flush=True)
        else:
            ds, ths, qs = RR.bootstrap(f, "secret", args.boot, jobs=args.jobs, parameters=True, centre=centre, tol=1e-7, lazy=True)
            print("refits on resampled secrets done", round(time.time() - t0, 1), "s", flush=True)
            dm, thm, qm = RR.bootstrap(f, "message", args.boot, jobs=args.jobs, parameters=True, centre=centre, tol=1e-7, lazy=True)
            print("refits on resampled messages done", round(time.time() - t0, 1), "s", flush=True)
            (CACHE).mkdir(exist_ok=True)
            np.savez(cache, theta_secret=ths, qmult_secret=qs, theta_message=thm, qmult_message=qm, theta=f.theta)
        lo_s, hi_s, hw_s, mc_s = RR.intervals(t, ds, extra)
        lo_m, hi_m, hw_m, mc_m = RR.intervals(t, dm, extra)
        _, _, hw_s_raw, _ = RR.intervals(t, ds, None)
    else:
        nanv = np.full(len(t.keys), np.nan)
        lo_s = hi_s = hw_s = mc_s = lo_m = hi_m = hw_m = mc_m = hw_s_raw = nanv
        ds = dm = None

    def val(key, arr=None):
        i = ix.get(key)
        return None if i is None else float((t.values if arr is None else arr)[i])

    nW, nR = f.model.n_wcell, f.model.n_rcell
    newW = Counter((r["encoder_model"], r["encoder_effort"]) for r in rows if r.get("is_new"))
    newR = Counter((r["decoder_model"], r["decoder_effort"]) for r in rows if r.get("is_new"))
    ROLE = {"W": ("writer", nW, newW), "R": ("reader", nR, newR)}

    # ------------------------------------------------------------------ ties and first place (secrets refits)
    if args.boot:
        tie_lab, tie_gap, tie_sd, tie_grp = tie_groups(models, t.values, ds, ix)
        first_s, first_m = first_place(models, ds, ix), first_place(models, dm, ix)
        tk_ = lambda m: tkey[m]  # noqa: E731
        tie_lab_t, tie_gap_t, tie_sd_t, tie_grp_t = tie_groups(models_top, t.values, ds, ix, key=tk_)
        first_s_t, first_m_t = first_place(models_top, ds, ix, key=tk_), first_place(models_top, dm, ix, key=tk_)
    else:
        tie_lab, tie_gap, tie_sd, tie_grp, first_s, first_m = {}, {}, {}, [], {}, {}
        tie_lab_t, tie_gap_t, tie_sd_t, tie_grp_t, first_s_t, first_m_t = {}, {}, {}, [], {}, {}
    dep = Departures(f, t, lev_cells, lev)
    lev_ix = {c: n for n, c in enumerate(lev_cells)}

    def flagged_behind(key, m, at_least=0.1):
        """The model's own cells flagged as selected by a ceiling that carry at least this leverage on `key`."""
        i = ix[key]
        out_ = []
        for c in lev_cells:
            cc = cut.get(c)
            if c[1] == m and cc and cc["selected"] and abs(lev[i, lev_ix[c]]) >= at_least:
                out_.append(f"{c[0]} {c[2]} ({cc['cut']} of {cc['calls']} calls cut; leverage {lev[i, lev_ix[c]]:.2f})")
        return "; ".join(out_)

    # ------------------------------------------------------------------ ratings.csv
    rows_out = []
    for m in order:
        sel_cells, missing, thin = [], [], []
        for code, (role, ncell, _) in ROLE.items():
            for a in RR.REF_LEVELS:
                c = cut.get((role, m, a))
                if c and c["selected"]:
                    sel_cells.append(f"{role} {a} ({c['cut']} of {c['calls']} calls cut)")
                n = ncell.get((m, a), 0)
                if n == 0:
                    missing.append(f"{role} {a}")
                elif n < THIN:
                    thin.append(f"{role} {a} ({n})")
        alw = allowance_of(("C", m))
        row = {"rank": rank[m], "model": m, "developer": labs.get(m, ""), "in_the_release": int(m in centre),
               "rating": r2(rt[m][2]), "tie_group": tie_lab.get(m, ""),
               "gap_to_next": r2(tie_gap.get(m)), "gap_to_next_sd_secrets": r2(tie_sd.get(m)),
               "share_of_secrets_refits_first": first_s.get(m, ""),
               "lo_secrets": r2(val(("C", m), lo_s)), "hi_secrets": r2(val(("C", m), hi_s)),
               f"lo_{MSG}": r2(val(("C", m), lo_m)), f"hi_{MSG}": r2(val(("C", m), hi_m)),
               "halfwidth_secrets": r2(val(("C", m), hw_s)), f"halfwidth_{MSG}": r2(val(("C", m), hw_m)),
               "monte_carlo_se_of_halfwidth_secrets": r2(val(("C", m), mc_s)), "shrinkage_sd_in_the_intervals": r2(val(("C", m), extra)),
               "writer": r2(val(("W", m))), "writer_lo": r2(val(("W", m), lo_s)), "writer_hi": r2(val(("W", m), hi_s)),
               "reader": r2(val(("R", m))), "reader_lo": r2(val(("R", m), lo_s)), "reader_hi": r2(val(("R", m), hi_s)),
               "graded_as_writer": sum(nW.get((m, a), 0) for a in L5), "of_which_later_as_writer": sum(newW.get((m, a), 0) for a in L5),
               "graded_as_reader": sum(nR.get((m, a), 0) for a in L5), "of_which_later_as_reader": sum(newR.get((m, a), 0) for a in L5),
               "reference_efforts_without_games": "; ".join(missing), "reference_cells_under_30_graded": "; ".join(thin),
               "reference_cells_selected_by_a_ceiling": "; ".join(sel_cells), "selection_allowance": r2(alw),
               "lo_widened": r2(val(("C", m), lo_s) - alw), "hi_widened": r2(val(("C", m), hi_s) + alw),
               "released_games_alone_rating": r2(rr_[m][2]) if m in rr_ else "", "released_games_alone_rank": rel_rank.get(m, ""),
               "released_games_alone_lo_secrets": pubv(m, "robust_lo_secrets"), "released_games_alone_hi_secrets": pubv(m, "robust_hi_secrets"),
               f"released_games_alone_lo_{MSG}": pubv(m, "robust_lo_messages"), f"released_games_alone_hi_{MSG}": pubv(m, "robust_hi_messages"),
               "released_games_alone_writer": r2(rr_[m][0]) if m in rr_ else "", "released_games_alone_reader": r2(rr_[m][1]) if m in rr_ else "",
               "change": r2(rt[m][2] - rr_[m][2]) if m in rr_ else "", "writer_change": r2(rt[m][0] - rr_[m][0]) if m in rr_ else "",
               "reader_change": r2(rt[m][1] - rr_[m][1]) if m in rr_ else ""}
        # both headlines, side by side, on one scale: `rating` (and everything above) is the low-and-high value
        a_top = top[m]
        tk, wk, rk2 = tkey[m], ("Wc", m, a_top), ("Rc", m, a_top)
        n_top = (nW.get((m, a_top), 0), nR.get((m, a_top), 0))
        alw_t = allowance_of(tk)
        row.update({
            "rating_low_high": r2(rt[m][2]), "writer_low_high": r2(rt[m][0]), "reader_low_high": r2(rt[m][1]),
            "flagged_cells_behind_rating_low_high": flagged_behind(("C", m), m),
            "rank_top": rank_top[m], "top_setting": a_top, "rating_top": r2(rtop[m][2]), "tie_group_top": tie_lab_t.get(m, ""),
            "gap_to_next_top": r2(tie_gap_t.get(m)), "gap_to_next_sd_secrets_top": r2(tie_sd_t.get(m)),
            "share_of_secrets_refits_first_top": first_s_t.get(m, ""),
            "lo_secrets_top": r2(val(tk, lo_s)), "hi_secrets_top": r2(val(tk, hi_s)),
            "selection_allowance_top": r2(alw_t), "lo_widened_top": r2(val(tk, lo_s) - alw_t), "hi_widened_top": r2(val(tk, hi_s) + alw_t),
            "flagged_cells_behind_rating_top": flagged_behind(tk, m),
            f"lo_{MSG}_top": r2(val(tk, lo_m)), f"hi_{MSG}_top": r2(val(tk, hi_m)),
            "halfwidth_secrets_top": r2(val(tk, hw_s)), f"halfwidth_{MSG}_top": r2(val(tk, hw_m)),
            "monte_carlo_se_of_halfwidth_secrets_top": r2(val(tk, mc_s)), "shrinkage_sd_in_the_intervals_top": r2(val(tk, extra)),
            "writer_top": r2(val(wk)), "writer_top_lo": r2(val(wk, lo_s)), "writer_top_hi": r2(val(wk, hi_s)),
            "reader_top": r2(val(rk2)), "reader_top_lo": r2(val(rk2, lo_s)), "reader_top_hi": r2(val(rk2, hi_s)),
            "top_cells_graded": f"writer {n_top[0]}; reader {n_top[1]}",
            "top_cells_under_30_graded": "; ".join(f"{role} {a_top} ({n})" for role, n in zip(("writer", "reader"), n_top) if n < THIN),
            "top_cells_selected_by_a_ceiling": "; ".join(f"{role} {a_top} ({c['cut']} of {c['calls']} calls cut)" for role in ("writer", "reader")
                                                         for c in [cut.get((role, m, a_top))] if c and c["selected"])})
        rows_out.append(row)
    write_csv(out / "ratings.csv", rows_out)

    # ------------------------------------------------------------------ effort_curves.csv
    curves, thin_cells = [], []
    for m in order:
        for code, role in (("W", "writer"), ("R", "reader"), ("C", "mean of writer and reader")):
            for a in L5:
                k = (code + "c", m, a)
                if k not in ix:
                    continue
                if code == "C":
                    ngr = nW.get((m, a), 0) + nR.get((m, a), 0)
                    nnew = newW.get((m, a), 0) + newR.get((m, a), 0)
                    has = nW.get((m, a), 0) > 0 and nR.get((m, a), 0) > 0
                    cc = [cut.get(("writer", m, a)), cut.get(("reader", m, a))]
                    calls = sum(c["calls"] for c in cc if c)
                    ncut = sum(c["cut"] for c in cc if c)
                    selected = int(any(c and c["selected"] for c in cc))
                    thin = int(0 < min(nW.get((m, a), 0), nR.get((m, a), 0)) < THIN)
                else:
                    ncell, ncell_new = (nW, newW) if code == "W" else (nR, newR)
                    ngr, nnew = ncell.get((m, a), 0), ncell_new.get((m, a), 0)
                    has = ngr > 0
                    c = cut.get((role, m, a))
                    calls, ncut = (c["calls"], c["cut"]) if c else (0, 0)
                    selected = int(bool(c and c["selected"]))
                    thin = int(0 < ngr < THIN)
                    if thin or (not has and a in RR.REF_LEVELS):
                        thin_cells.append(f"{short(m)} {role} {a}: {ngr}")
                v, lo, hi = val(k), val(k, lo_s), val(k, hi_s)
                kk = (code + "k", m, a)
                alw = allowance_of(k)
                curves.append({
                    "model": m, "developer": labs.get(m, ""), "role": role, "effort": a,
                    "value": r2(v), "lo": r2(lo), "hi": r2(hi), "halfwidth": r2(val(k, hw_s)),
                    "graded_readings": ngr, "of_which_later": nnew, "has_games": int(has), "under_30_graded": thin,
                    "common_effect_value": r2(val(kk)), "value_minus_common": r2(v - val(kk)),
                    "departure_share_shown": r2(dep.curve(code, m, a)), "shrinkage_note": SHRINK_NOTE,
                    "is_reference_effort": int(a in RR.REF_LEVELS), "rating_of_the_model_in_this_role": r2(val((code, m))),
                    "is_top_setting": int(a == top.get(m)),
                    "calls": calls, "calls_cut": ncut, "share_cut": round(ncut / calls, 3) if calls else "",
                    "selected": selected, "weight_of_its_own_readings": "" if code == "C" else r2(own_lev.get((role, m, a))),
                    "selection_allowance": r2(alw), "lo_widened": r2(lo - alw), "hi_widened": r2(hi + alw),
                    "note": ("" if has else "no games at this effort: the model's rating plus the common effect, shrunk; the interval carries the prior spread of its own term")
                            + ("selected: only its shorter calls were graded" if selected else "")})
    write_csv(out / "effort_curves.csv", curves)

    # ------------------------------------------------------------------ effort_common.csv
    prev = {}
    if (HERE / "effort_common.csv").exists():
        with (HERE / "effort_common.csv").open(encoding="utf-8", newline="") as fh:
            prev = {(r["role"], r["effort"]): r for r in csv.DictReader(fh)}
    common = []
    nlev_w, nlev_r = Counter(r["encoder_effort"] for r in rows), Counter(r["decoder_effort"] for r in rows)
    new_w, new_r = Counter(r["encoder_effort"] for r in rows if r.get("is_new")), Counter(r["decoder_effort"] for r in rows if r.get("is_new"))
    for code, role, rk_, cnt, cnew in (("alpha", "writer", "writer", nlev_w, new_w), ("beta", "reader", "reader", nlev_r, new_r), ("ab", "mean of writer and reader", None, None, None)):
        for a in L5[1:]:
            k = (code, a)
            if k not in ix:
                continue
            p_ = prev.get((role, a), {})
            common.append({"role": role, "effort": a, "effect_over_low": r2(val(k)), "lo_secrets": r2(val(k, lo_s)), "hi_secrets": r2(val(k, hi_s)),
                           f"lo_{MSG}": r2(val(k, lo_m)), f"hi_{MSG}": r2(val(k, hi_m)), "selection_allowance": r2(allowance_of(k)),
                           "selected_cells_at_this_effort": "; ".join(f"{short(c['model'])} ({c['cut']} of {c['calls']} cut)" for c in cut.values()
                                                                      if c["selected"] and c["effort"] == a and (rk_ is None or c["role"] == rk_)),
                           "released_games_alone": p_.get("effect_over_low", ""), "released_games_alone_lo_secrets": p_.get("lo_secrets", ""),
                           "released_games_alone_hi_secrets": p_.get("hi_secrets", ""),
                           "graded_readings_at_this_effort": cnt[a] if cnt else "", "of_which_later": cnew[a] if cnew else ""})
    write_csv(out / "effort_common.csv", common)

    # ------------------------------------------------------------------ effort_contrasts.csv
    tie_r, tie_w = Counter(), Counter()
    by_mr, by_p = defaultdict(set), defaultdict(set)
    for r in rows:
        by_mr[(r["msg"], r["decoder_model"])].add(r["decoder_effort"])
        by_p[(r["encoder_model"], r["question_id"], r["vocabulary"], r["decoder_model"], r["decoder_effort"])].add(r["encoder_effort"])
    for (msg, d), effs in by_mr.items():
        for a in effs:
            for b in effs:
                if L5.index(a) < L5.index(b):
                    tie_r[(d, a, b)] += 1
    for (w, q, v, d, b_), effs in by_p.items():
        for a in effs:
            for b in effs:
                if L5.index(a) < L5.index(b):
                    tie_w[(w, a, b)] += 1
    contrasts, differ = [], {"writer": [], "reader": [], "mean of writer and reader": []}
    margins = {}
    for m in order:
        for code, role in (("W", "writer"), ("R", "reader"), ("C", "mean of writer and reader")):
            for k in [k for k in t.keys if k[0] == code + "x" and k[1] == m]:
                a, b = k[2], k[3]
                ky = (code + "y", m, a, b)
                ownv, lo, hi = val(ky), val(ky, lo_s), val(ky, hi_s)
                flag = int(bool(np.isfinite(lo) and (lo > 0 or hi < 0)))
                is_ref = (a, b) == tuple(RR.REF_LEVELS)
                if flag == 1 and is_ref:
                    differ[role].append(f"{short(m)} {ownv:+.1f}")
                    margins[f"{short(m)} {role}"] = round(float(min(abs(lo), abs(hi))), 2)
                if code == "C":
                    sel = int(any(cut.get((r_, m, x), {}).get("selected", 0) for r_ in ("writer", "reader") for x in (a, b)))
                    ngr = (nW.get((m, a), 0) + nR.get((m, a), 0), nW.get((m, b), 0) + nR.get((m, b), 0))
                    ties = tie_w[(m, a, b)] + tie_r[(m, a, b)]
                else:
                    sel = int(any(cut.get((role, m, x), {}).get("selected", 0) for x in (a, b)))
                    ncell = nW if code == "W" else nR
                    ngr = (ncell.get((m, a), 0), ncell.get((m, b), 0))
                    ties = tie_w[(m, a, b)] if code == "W" else tie_r[(m, a, b)]
                contrasts.append({
                    "model": m, "role": role, "from_effort": a, "to_effort": b, "is_high_minus_low": int(is_ref),
                    "contrast": r2(val(k)), "lo": r2(val(k, lo_s)), "hi": r2(val(k, hi_s)),
                    "common_contrast": r2(val(k) - ownv), "own_minus_common": r2(ownv), "own_minus_common_lo": r2(lo), "own_minus_common_hi": r2(hi),
                    "departure_share_shown": r2(dep.contrast(code, m, a, b)), "shrinkage_note": SHRINK_NOTE,
                    "differs_from_common_by_more_than_its_interval": flag,
                    "graded_readings_from": ngr[0], "graded_readings_to": ngr[1], "direct_ties": ties, "rests_on_a_selected_cell": sel})
    write_csv(out / "effort_contrasts.csv", contrasts)

    # ------------------------------------------------------------------ summary
    def side(v, q, sd):
        return math.sqrt(max(v - q, 0.0) ** 2 + (1.959964 * sd) ** 2)

    gap_out = []
    if args.boot:
        for a, b in gaps:
            for code, what in (("C", "rating"), ("W", "writer"), ("R", "reader")):
                ia, ib = ix[(code, a)], ix[(code, b)]
                v = float(t.values[ia] - t.values[ib])
                sd = float(RR.shrinkage_sd(f, t, t.L[ia] - t.L[ib])[0])
                g = {"gap": f"{short(a)} minus {short(b)}", "of": what, "value": round(v, 2), "shrinkage_sd": round(sd, 2)}
                for name, d in (("secrets", ds), (MSG, dm)):
                    dd = d[:, ia] - d[:, ib]
                    ql, qh = np.quantile(dd, [0.025, 0.975])
                    g[f"lo_{name}"], g[f"hi_{name}"] = round(v - side(v, ql, sd), 2), round(v + side(qh, v, sd), 2)
                    g[f"share_of_refits_above_0_{name}"] = round(float(np.mean(dd > 0)), 3)
                gap_out.append(g)
    with_both = [m for m in models if all(nW.get((m, a), 0) > 0 and nR.get((m, a), 0) > 0 for a in RR.REF_LEVELS)]
    any_role = sorted({x.split(" ")[0] for role in ("writer", "reader") for x in differ[role]})
    hl = [c for c in contrasts if c["is_high_minus_low"] and c["role"] != "mean of writer and reader"]
    # what the intervals leave out: partners, readings not graded, arms not weighted
    nread = Counter(r["decoder_model"] for r in rows)
    top3r = [m for m, _ in nread.most_common(3)]
    by_w = defaultdict(lambda: [0, 0])
    for r in rows:
        by_w[r["encoder_model"]][0] += 1
        by_w[r["encoder_model"]][1] += r["decoder_model"] in top3r
    w_max = max(by_w, key=lambda m: by_w[m][1] / by_w[m][0])
    not_counted = [r for r in new_all if r["outcome"] == "played" and not r["counted"]]
    nc_cells = Counter(f"{short(r['decoder_model'])} reading at {r['decoder_effort']}" for r in not_counted)
    p_incl = Counter(r.get("arm") or "" for r in new_all if r.get("p_inclusion") not in (None, ""))
    summary = {**info,
               "top_ten": [{"rank": rank[m], "model": short(m), "rating": r2(rt[m][2]), "tie_group": tie_lab.get(m, ""),
                            "lo_secrets": r2(val(("C", m), lo_s)), "hi_secrets": r2(val(("C", m), hi_s)),
                            f"lo_{MSG}": r2(val(("C", m), lo_m)), f"hi_{MSG}": r2(val(("C", m), hi_m)),
                            "released_games_alone": r2(rr_[m][2]) if m in rr_ else None} for m in models[:10]],
               "ties": {"rule": TIE_RULE, "refits": args.boot,
                        "groups": [" / ".join(f"{rank[m]} {short(m)}" for m in g) for g in tie_grp if len(g) > 1]},
               "first_place": {"share_of_secrets_refits_in_which_each_of_the_top_three_is_first": {short(m): first_s.get(m) for m in models[:3]},
                               "every_model_first_in_at_least_one_secrets_refit": {short(m): v for m, v in first_s.items() if v},
                               f"same_over_{MSG}_refits": {short(m): v for m, v in first_m.items() if v}, "refits": args.boot},
               "what_no_interval_contains": {
                   **REVIEW_NOTES,
                   "reader_models_with_most_readings": {short(m): nread[m] for m in top3r},
                   "share_of_all_graded_readings_by_those_three": round(sum(nread[m] for m in top3r) / len(rows), 3),
                   "writer_most_dependent_on_them": f"{short(w_max)}: {by_w[w_max][1]} of {by_w[w_max][0]} readings ({by_w[w_max][1] / by_w[w_max][0]:.2f})",
                   "later_readings_left_out_not_counted": {"readings": len(not_counted), "by_cell": dict(nc_cells.most_common())},
                   "refusals_and_cut_replies": "missing, not graded and not counted as 0 (later_rows_by_outcome; cuts.csv)",
                   "later_rows_carrying_an_unused_inclusion_probability": dict(p_incl)},
               "gaps": gap_out,
               "rank_changes_against_released_games_alone": [f"{short(m)} {rel_rank[m]} to {rank[m]}" for m in models if m in rel_rank and rel_rank[m] != rank[m]],
               "largest_changes_against_released_games_alone": sorted(((round(rt[m][2] - rr_[m][2], 2), short(m)) for m in rr_), key=lambda x: -abs(x[0]))[:8],
               "effort": {
                   "models_with_games_at_both_reference_efforts_in_both_roles": len(with_both),
                   "high_minus_low_differs_from_the_common_effect_by_more_than_its_interval": {
                       "as_writer": differ["writer"], "as_reader": differ["reader"], "mean_of_the_two_roles": differ["mean of writer and reader"],
                       "in_at_least_one_role": any_role, "count_in_at_least_one_role": len(any_role), "margin_to_zero": margins,
                       "model_role_contrasts_flagged": int(sum(c["differs_from_common_by_more_than_its_interval"] for c in hl)), "model_role_contrasts": len(hl)},
                   "common_effects": {f"{c['role']} {c['effort']}": [c["effect_over_low"], c["lo_secrets"], c["hi_secrets"], c["released_games_alone"]] for c in common}},
               "cells_under_30_graded_readings_or_reference_cells_without_games": thin_cells,
               "selected_cells": [f"{short(c['model'])} {c['role']} {c['effort']}: {c['cut']} of {c['calls']} calls cut (later games: {c['cut_later']} of {c['calls_later']}); {c['graded_readings']} graded"
                                  for c in sorted(cut.values(), key=lambda c: -float(c["share_cut"] or 0)) if c["selected"]]}
    if args.boot:
        cidx = [ix[("C", m)] for m in models]
        summary["intervals"] = {"refits_each": args.boot, "processes": args.jobs,
                                "halfwidth_secrets_median_and_range": [round(float(np.median(hw_s[cidx])), 2), round(float(hw_s[cidx].min()), 2), round(float(hw_s[cidx].max()), 2)],
                                f"halfwidth_{MSG}_median_and_range": [round(float(np.median(hw_m[cidx])), 2), round(float(hw_m[cidx].min()), 2), round(float(hw_m[cidx].max()), 2)],
                                "monte_carlo_se_of_a_halfwidth_relative_median": round(float(np.median(mc_s[cidx] / hw_s_raw[cidx])), 3),
                                "monte_carlo_se_of_a_halfwidth_points_median_and_max": [round(float(np.median(mc_s[cidx])), 2), round(float(mc_s[cidx].max()), 2)],
                                "secrets_interval": REVIEW_NOTES["secrets_interval"], f"{MSG}_interval": REVIEW_NOTES["messages_interval"]}
    hl_dep = [float(c["departure_share_shown"]) for c in contrasts if c["is_high_minus_low"] and c["role"] != "mean of writer and reader" and c["departure_share_shown"] != ""]
    summary["effort"]["departure_share_shown_high_minus_low_median_and_range"] = [round(float(np.median(hl_dep)), 2), round(min(hl_dep), 2), round(max(hl_dep), 2)] if hl_dep else None

    # ------------------------------------------------------------------ secret difficulties & word-list handicaps (same scale)
    q_raw = {q: float(f.theta[f.model.col[("q", q)]] / RR.UNIT) for q in f.model.targets if ("q", q) in f.model.col}
    summary["secret_difficulties"] = {q: round(v, 2) for q, v in sorted(q_raw.items())}
    summary["vocab_handicaps"] = {
        "person-do-thing": 0.0,
        **{v: round(float(val(("v", v))), 2) for v in f.model.vocabs[1:] if ("v", v) in ix},
    }

    # ------------------------------------------------------------------ the top-setting headline, beside the low-and-high one
    gap_top = []
    if args.boot:
        for a, b in gaps:
            for code, what in (("Cc", "rating"), ("Wc", "writer"), ("Rc", "reader")):
                ka, kb = (code, a, top[a]), (code, b, top[b])
                ia, ib = ix[ka], ix[kb]
                v = float(t.values[ia] - t.values[ib])
                sd = float(RR.shrinkage_sd(f, t, t.L[ia] - t.L[ib])[0])
                g = {"gap": f"{short(a)} at {top[a]} minus {short(b)} at {top[b]}", "of": what, "value": round(v, 2), "shrinkage_sd": round(sd, 2)}
                for name, d in (("secrets", ds), (MSG, dm)):
                    dd = d[:, ia] - d[:, ib]
                    ql, qh = np.quantile(dd, [0.025, 0.975])
                    g[f"lo_{name}"], g[f"hi_{name}"] = round(v - side(v, ql, sd), 2), round(v + side(qh, v, sd), 2)
                    g[f"share_of_refits_above_0_{name}"] = round(float(np.mean(dd > 0)), 3)
                gap_top.append(g)
    moved = [m for m in models if rank_top[m] != rank[m]]
    rel_top = [m for m in released_models if m in rtop]
    summary["headline_top_setting"] = {
        "definition": "the model's value at its top setting: per role its curve value there, the rating the mean of the two roles; "
                      "the top setting is the highest effort at which the model has graded readings in both roles",
        "scale": "the same scale as the low-and-high rating (100 = mean low-and-high value of the release's models in each role); "
                 "no shift, so the top-setting values average above 100",
        "mean_over_the_release_models": round(float(np.mean([rtop[m][2] for m in rel_top])), 2),
        "mean_over_the_release_models_writer_reader": [round(float(np.mean([rtop[m][0] for m in rel_top])), 2), round(float(np.mean([rtop[m][1] for m in rel_top])), 2)],
        "models_by_top_setting": {a: [short(m) for m in models_top if top[m] == a] for a in L5[::-1] if any(top[m] == a for m in models_top)},
        "top_ten": [{"rank_top": rank_top[m], "model": short(m), "top_setting": top[m], "rating_top": r2(rtop[m][2]), "tie_group_top": tie_lab_t.get(m, ""),
                     "lo_secrets": r2(val(tkey[m], lo_s)), "hi_secrets": r2(val(tkey[m], hi_s)),
                     f"lo_{MSG}": r2(val(tkey[m], lo_m)), f"hi_{MSG}": r2(val(tkey[m], hi_m)),
                     "lo_widened": r2(val(tkey[m], lo_s) - allowance_of(tkey[m])), "hi_widened": r2(val(tkey[m], hi_s) + allowance_of(tkey[m])),
                     "flagged_cells_behind": flagged_behind(tkey[m], m), "rating_low_high": r2(rt[m][2]), "rank_low_high": rank[m]} for m in models_top[:10]],
        "ties": {"rule": TIE_RULE, "refits": args.boot,
                 "groups": [" / ".join(f"{rank_top[m]} {short(m)}" for m in g) for g in tie_grp_t if len(g) > 1]},
        "first_place": {"share_of_secrets_refits_in_which_each_of_the_top_three_is_first": {short(m): first_s_t.get(m) for m in models_top[:3]},
                        "every_model_first_in_at_least_one_secrets_refit": {short(m): v for m, v in first_s_t.items() if v},
                        f"same_over_{MSG}_refits": {short(m): v for m, v in first_m_t.items() if v}, "refits": args.boot},
        "gaps": gap_top,
        "rank_changes_against_the_low_high_headline": {"models_changing_rank": len(moved), "of": len(models),
                                                        "changes": [f"{short(m)} {rank[m]} to {rank_top[m]}" for m in sorted(moved, key=lambda m: rank_top[m])]},
        "headlines_resting_on_a_cell_selected_by_a_ceiling": {short(m): flagged_behind(tkey[m], m) for m in models_top if flagged_behind(tkey[m], m)},
        "top_cells_under_30_graded_readings": {short(m): f"{top[m]}: writer {nW.get((m, top[m]), 0)}, reader {nR.get((m, top[m]), 0)}"
                                               for m in models_top if min(nW.get((m, top[m]), 0), nR.get((m, top[m]), 0)) < THIN}}
    if args.boot:
        tidx = [ix[tkey[m]] for m in models_top]
        summary["headline_top_setting"]["intervals"] = {
            "halfwidth_secrets_median_and_range": [round(float(np.median(hw_s[tidx])), 2), round(float(hw_s[tidx].min()), 2), round(float(hw_s[tidx].max()), 2)],
            f"halfwidth_{MSG}_median_and_range": [round(float(np.median(hw_m[tidx])), 2), round(float(hw_m[tidx].min()), 2), round(float(hw_m[tidx].max()), 2)],
            "monte_carlo_se_of_a_halfwidth_relative_median": round(float(np.median(mc_s[tidx] / hw_s_raw[tidx])), 3)}

    # ------------------------------------------------------------------ the two open questions
    if not args.no_questions:
        def ref_block(fit_, centre_):
            base = RR.standardise(fit_, centre=centre_)
            b = {m: v[2] for m, v in base.ratings().items()}
            o = {}
            for name, lv in (("low alone", ("low",)), ("high alone", ("high",))):
                tt = RR.standardise(fit_, lv, centre=centre_)
                a = {m: v[2] for m, v in tt.ratings().items()}
                d = sorted(((round(a[m] - b[m], 2), short(m)) for m in b), key=lambda x: -abs(x[0]))
                o[name] = {"largest_changes": d[:5], "models_changing_rank": int(sum(ranks(a)[m] != ranks(b)[m] for m in b))}
            return o

        f_pair, gamma = RR.fit_pairing(rows, RR.ROBUST)
        t_pair = RR.standardise(f_pair, centre=centre)
        pr = {m: v[2] for m, v in t_pair.ratings().items()}
        d_top = sorted(((round(t_pair.get(tkey[m]) - rtop[m][2], 2), short(m)) for m in models), key=lambda x: -abs(x[0]))
        summary["headline_top_setting"]["pairing_term_largest_changes"] = d_top[:8]
        base = {m: rt[m][2] for m in models}
        d = sorted(((round(pr[m] - base[m], 2), short(m)) for m in models), key=lambda x: -abs(x[0]))
        rb, ra = ranks(base), ranks(pr)
        summary["open_questions"] = {
            "pairing_term": {"gamma": round(gamma, 3), "largest_changes": d[:8], "models_moving_more_than_2": int(sum(abs(x[0]) > 2 for x in d)),
                             "models_moving_more_than_1": int(sum(abs(x[0]) > 1 for x in d)),
                             "rank_changes_in_top_ten": [f"{short(m)} {rb[m]} to {ra[m]}" for m in models if (rb[m] <= 10 or ra[m] <= 10) and rb[m] != ra[m]],
                             "on_released_games_alone": "gamma 0.563; Kimi K2.6 -3.28, Fable 5.2 +2.29, Carbon +2.24, GPT-6.1 Sol +2.04; 11 models above 1 (tests/summary.json)",
                             "held_out_loss": "not recomputed on released plus later games"},
            "reference_efforts": {"released_plus_later": ref_block(f, centre), "released_games_alone": ref_block(f_rel, None)}}
    summary["seconds"] = round(time.time() - t0, 1)
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")

    # ------------------------------------------------------------------ the report on the screen
    print(f"\n{len(models)} models; origin: {info['origin']}; released readings {len(rel):,}, later {n_new:,}")
    print("top ten (rating, tie group, 95% over secrets, 95% over messages within these 45 secrets; released games alone):")
    for x in summary["top_ten"]:
        print(f"  {x['rank']:2d} {x['model']:20s} {x['rating']:7} {x['tie_group']:>5}  [{x['lo_secrets']}, {x['hi_secrets']}]  [{x[f'lo_{MSG}']}, {x[f'hi_{MSG}']}]   {x['released_games_alone']}")
    print("ties:", json.dumps(summary["ties"]["groups"]), "| first over secrets refits:", json.dumps(summary["first_place"]["share_of_secrets_refits_in_which_each_of_the_top_three_is_first"]))
    for g in gap_out:
        print(f"  gap {g['gap']} ({g['of']}): {g['value']:+.2f}  secrets [{g['lo_secrets']}, {g['hi_secrets']}]  messages [{g[f'lo_{MSG}']}, {g[f'hi_{MSG}']}]  refits above 0: {g['share_of_refits_above_0_secrets']}, {g[f'share_of_refits_above_0_{MSG}']}")
    print("differ from the common effort response (high minus low):", json.dumps(summary["effort"]["high_minus_low_differs_from_the_common_effect_by_more_than_its_interval"]))
    print("common effects [value, lo, hi, released games alone]:", json.dumps(summary["effort"]["common_effects"]))
    print("thin or missing cells:", len(thin_cells), "| selected cells:", len(summary["selected_cells"]))
    if args.boot:
        print("intervals:", json.dumps(summary["intervals"]))
    if "open_questions" in summary:
        print("open questions:", json.dumps(summary["open_questions"]))
    print(f"wrote ratings.csv, effort_curves.csv, effort_contrasts.csv, effort_common.csv, cuts.csv, summary.json to {out}; {summary['seconds']} s")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--boot", type=int, default=100, help="refits of each kind (default 100)")
    ap.add_argument("--jobs", type=int, default=1, help="processes for the refits (default 1)")
    ap.add_argument("--reuse", action="store_true", help="recompute the tables from the stored refits")
    ap.add_argument("--rows", default="study", help="the later games: 'study' (data/studies/balanced-20261202/) or a rows file")
    ap.add_argument("--out", default=str(RR.REPO / "data" / "analysis" / "robust"))
    ap.add_argument("--headline", choices=["top", "lowhigh"], default="top", help="row order of the tables: top setting first (default) or low-and-high mean")
    ap.add_argument("--gap", action="append", default=None, metavar="A,B", help="report rating A minus rating B with intervals from the same draws")
    ap.add_argument("--no-questions", action="store_true", help="skip the pairing-term and reference-effort sensitivities")
    args = ap.parse_args()
    rc = main_rows(args)
    if rc == 0:
        import robust_readme  # noqa: E402  (tools/robust_readme.py: the folder's README.md, from the tables)
        robust_readme.write(Path(args.out), boot=args.boot)
    return rc


if __name__ == "__main__":
    sys.exit(main())
