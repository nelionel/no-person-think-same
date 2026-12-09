#!/usr/bin/env python3
"""tools/robust_ratings.py: the robust rating of this repository (data/analysis/robust/, written by
tools/robust_tables.py).

Copied from the research tree's studies-panel/estimator/robust_ratings.py (sha256 c35d265b878fb80a), changed only where it
reads files: the repository is the folder above tools/; the writer's host of each released message is
audit/14-robust-ratings/data/writer_hosts.csv; the games of 2 December 2026 are read from
data/studies/balanced-20261202/ by study_rows() (added at the end). The rest, below, is the estimator as it was.

One rating per model from every valid recorded game, robust to the mix of conditions and to re-reading.

THE MODEL (README.md has the reasons for every choice). For a graded reading r of message g, written by model i at
requested effort a on secret k in word list l, read by model j at effort b, with y_r = grade / 3:

    mean        log10( mu_r / (1 - mu_r) ) = [ W(i,a,k) + R(j,b,k) - 200 - q_k - v_l ] / 40
                W(i,a,k) = 100 + e_i + alpha_a + u_(i,a) + s_(i,k)      R(j,b,k) = 100 + d_j + beta_b + w_(j,b) + t_(j,k)
    dependence  y_r = mu_r + mu_r (1 - mu_r) * ln(10)/40 * [ m_g + c_(g,j) ] + noise_r
                m_g: one term per message;  c_(g,j): one term per (message, reader model)

The mean is the released structure (tools/global_ratings.py) with one more shrunk term for each model at each effort
in each role (u, w; also at low, so that no effort is the anchor) and for each model on each secret in each role
(s, t). The message term is on the rating scale, to first order: a message that is m points better than its writer's
average moves the expected grade of each of its readings as m more writer points would. So several readings of one
message tell us about W + m_g, and about W only as much as one message can. The parameters solve the penalised
quasi-score equations

    sum_g  D_g' V_g^-1 (y_g - mu_g)  -  P theta  =  0

with V_g the covariance the two terms imply (V_g = diag + c c' + sum over cells of g g', inverted in closed form;
the 9,154 message terms are eliminated, never formed) and P the released Gaussian penalties plus those of the new
terms. The equations are linear in the grades. With no message, cell or extra term (Spec()) they are the released
fit's score equations exactly, and the code reproduces data/analysis/global/unified.csv.

WHAT IS PUBLISHED: one number per model, its rating on a reference population of games: the mean over the
reference efforts (low and high) of its fitted terms, in each role, averaged over the 45 secrets and over the two
roles, centred so that the models' mean is 100 in each role. Every model at every effort also has a fitted value on
the same scale (the effort curve); the rating is the mean of two points of that curve.

Importable:
    load_games(...)                 the valid games, with a switch for every exclusion or correction candidate
    add_rows(rows, extra)           later games in the same row format (each may carry its own token ceilings)
    fit(rows, spec)                 -> Fit                          (RELEASED and ROBUST are the two specifications)
    standardise(fit, ref_levels)    -> Table (ratings, effort curves, contrasts on the reference population)
    fit_and_standardise(rows, ...)  both, on an arbitrary list of rows
    bootstrap(fit, kind, B, seed)   refits on resampled secrets or resampled messages within secret
    shrinkage_sd(fit, table)        what a refit cannot show: the prior-expected shrinkage error of each number
    intervals(table, draws, sd)     percentile intervals, widened by that
    leverage(fit, table)            how far a reported number moves when one cell's graded readings move
    cross_validate(rows, specs)     held-out log loss in the folds of data/analysis/global/cv.json
    with_own_failures(fit, rows)    ratings when a model's own refusals (and, by switch, cut replies) count as grade 0
    cut_table(assigned)             share of calls cut at the token ceiling, per model, role and effort
    fit_pairing(rows, spec)         sensitivity: one more term for writer skill x reader skill (not published)

numpy and scipy only. Reads the released repository; writes nothing.
"""
from __future__ import annotations

import csv
import math
import os
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.linalg import cho_factor, cho_solve
from scipy.special import expit

sys.dont_write_bytecode = True

REPO = Path(__file__).resolve().parent.parent      # the repository (this file is tools/robust_ratings.py)
HERE = Path(__file__).resolve().parent
WRITER_HOSTS = REPO / "audit" / "14-robust-ratings" / "data" / "writer_hosts.csv"
STUDY = REPO / "data" / "studies" / "balanced-20261202"
UNIT = math.log(10) / 40.0            # rating points -> natural-log odds
LEVELS = ["low", "medium", "high", "xhigh", "max"]
ORDINARY = ("person-do-thing", "thing-do-thing")
STANDARD_VOCAB = "person-do-thing"
REF_LEVELS = ("low", "high")          # the two efforts every model accepts
SEED = 20261202

# ---- the exclusion and correction candidates (README.md; steps.csv reports each on its own)
KT_MODEL = "moonshotai/kimi-k3"                                   # the host KT returned no reasoning for it at any effort
WAFER_MODELS = ("moonshotai/kimi-k3", "moonshotai/kimi-k3.1-pro")  # on the host Wafer, requested low ran like high
MULTI_ANSWER_REGRADE = {16106: 3.0, 26413: 3.0}       # the reply's last answer is the secret word for word
MULTI_ANSWER_SUPERSEDED = (12935, 15488, 15857, 25235, 27637)   # Sonnet 5.5: the graded answer was withdrawn in the reply
MULTI_ANSWER_LAST_GRADED = (25165, 25240, 26050)                # Carbon: an unclosed first object; the final one was graded
FAIL_WRITER_REFUSED, FAIL_WRITER_CUT = "encoder_refused", "encoder_out_of_tokens"
FAIL_READER_REFUSED, FAIL_READER_CUT, FAIL_READER_UNREADABLE = "decoder_refused", "decoder_out_of_tokens", "decoder_unreadable"
CUT_FLAG_SHARE = 0.10                 # a cell with this share of its calls cut is "selected"

_G = None


def released_module():
    """tools/global_ratings.py of the release, imported read-only (never run as a program)."""
    global _G
    if _G is None:
        p = str(REPO / "tools")
        if p not in sys.path:
            sys.path.insert(0, p)
        import global_ratings as G  # noqa: E402
        _G = G
    return _G


# ----------------------------------------------------------------------------------------------------------
# data
def writer_hosts(path: Path | None = None, required: bool = False) -> dict:
    """encoding_id -> {writer_host, host_flagged, host_caution}. The release does not carry the writer's host;
    audit/14-robust-ratings/data/writer_hosts.csv was copied from the costing job's join of
    every released message to its raw writer row. required=True raises when the table is missing or empty: a
    correction that needs the writer's host (kt_host, wafer_low) would otherwise reach the readers' side only."""
    path = WRITER_HOSTS if path is None else Path(path)
    out = {}
    if path.exists():
        with path.open(encoding="utf-8", newline="") as fh:
            for r in csv.DictReader(fh):
                out[int(r["encoding_id"])] = r
    if required and not out:
        raise FileNotFoundError(f"{path} is missing or empty: the writer's host of each released message is needed to drop "
                                "(or relabel) the messages written on a flagged host. It is audit/14-robust-ratings/data/writer_hosts.csv.")
    return out


def load_games(uncounted: str = "drop", kt_host: str = "keep", wafer_low: str = "keep", multi_answer: str = "keep",
               repeated_cells: str = "keep", frontier_rereads: str = "keep", played_only: bool = True,
               extra_rows=None, extra_namespace=None, repo: Path = REPO) -> list[dict]:
    """The valid games: readings of the final-prompt runs in the two ordinary word lists (the released rule).

    Every switch is off by default, which gives the 24,234 graded readings of the released fit.
      uncounted        'drop' | 'keep'    the 16 readings of messages written without their effort setting
      kt_host          'keep' | 'drop'    Kimi K3 on the host KT: 22 reader calls and the readings of 9 messages
      wafer_low        'keep' | 'drop' | 'relabel_high'   Kimi K3 and K3.1 Pro at requested low on the host Wafer
      multi_answer     'keep' | 'fix' | 'fix_superseded'  replies holding more than one answer: the two whose last
                       answer is the secret word for word are regraded 3; 'fix' drops the other eight, 'fix_superseded'
                       only the five whose graded answer the reply withdrew
      repeated_cells   'keep' | 'first'   (message, reader, reader effort) read more than once: keep the earliest
      frontier_rereads 'keep' | 'drop'    frontier-run readings of messages written in earlier runs (sensitivity)
      played_only      False returns every assigned reading (failed calls included, outcome != 'played')
      extra_rows       later games in the same row format (see add_rows)
    Rows are copies; each carries msg (the message key), writer_host and the two token ceilings."""
    G = released_module()
    rows = G.load_rows(Path(repo) / "data" / "benchmark")
    hosts = writer_hosts(required=(kt_host == "drop" or wafer_low != "keep"))
    out = []
    for r in rows:
        if r["vocabulary"] not in ORDINARY or not r["final"]:
            continue
        if not r["counted"] and uncounted == "drop":
            continue
        if played_only and r["outcome"] != "played":
            continue
        r = dict(r)
        gid, eid = int(r["game_id"]), r["encoding_id"]
        h = hosts.get(eid, {})
        r["msg"] = eid
        r["writer_host"] = h.get("writer_host", "")
        r["kt"] = int((r["decoder_model"] == KT_MODEL and r["decoder_host"] == "KT")
                      or (r["encoder_model"] == KT_MODEL and r["writer_host"] == "KT"))
        wafer_reader = (r["decoder_model"] in WAFER_MODELS and r["decoder_host"] == "Wafer" and r["decoder_effort"] == "low")
        wafer_writer = (r["encoder_model"] in WAFER_MODELS and r["writer_host"] == "Wafer" and r["encoder_effort"] == "low")
        r["wafer_low"] = int(wafer_reader or wafer_writer)
        r["frontier_reread"] = int(r["group"] == "frontier" and r["encoding_run"] != r["source_run"])
        if kt_host == "drop" and r["kt"]:
            continue
        if wafer_low == "drop" and r["wafer_low"]:
            continue
        if wafer_low == "relabel_high":
            if wafer_reader:
                r["decoder_effort"] = "high"
            if wafer_writer:
                r["encoder_effort"] = "high"
        if multi_answer in ("fix", "fix_superseded"):
            if gid in MULTI_ANSWER_REGRADE and r["outcome"] == "played":
                r["score"] = MULTI_ANSWER_REGRADE[gid]
            drop = MULTI_ANSWER_SUPERSEDED + (MULTI_ANSWER_LAST_GRADED if multi_answer == "fix" else ())
            if gid in drop:
                continue
        if frontier_rereads == "drop" and r["frontier_reread"]:
            continue
        out.append(r)
    if repeated_cells == "first":
        seen, kept = set(), []
        for r in sorted(out, key=lambda r: int(r["game_id"])):
            if r["outcome"] != "played":
                kept.append(r)
                continue
            key = (r["msg"], r["decoder_model"], r["decoder_effort"])
            if key in seen:
                continue
            seen.add(key)
            kept.append(r)
        out = kept
    if extra_rows:
        out = add_rows(out, extra_rows, namespace=extra_namespace)
    return out


REQUIRED = ("encoder_model", "encoder_effort", "decoder_model", "decoder_effort", "question_id", "vocabulary", "encoding_id")


def add_rows(rows: list[dict], extra: list[dict], namespace=None) -> list[dict]:
    """Rows of later games appended to `rows`. An extra row is a dict with the columns of games.csv; needed are
    encoder_model, encoder_effort, decoder_model, decoder_effort, question_id, vocabulary, encoding_id and score
    (grade 0 to 3; blank or None for a failed call, with its outcome). outcome defaults to 'played'.
    encoder_token_cap and decoder_token_cap are carried when present (new games may each run under their own limit).
    namespace: if given, encoding_id and game_id of the extra rows are taken as new messages and games,
    (namespace, id); if None, an encoding_id equal to a released one means a new reading of that message.
    Raises ValueError on a game_id already present (in `rows` or earlier in `extra`; a row without game_id gets a
    unique one) and on a reading of a message already present whose writer, writer effort, secret or word list
    differs from that message's (a later reading of a recorded message must describe the released message; readings
    of one later message must agree with each other)."""
    out = list(rows)

    def gkey(g):
        return (g[0], str(g[1])) if isinstance(g, tuple) else str(g)

    seen_games = {gkey(r["game_id"]) for r in rows if r.get("game_id") is not None}
    msg_of = {}
    for r in rows:
        msg_of.setdefault(r.get("msg", r["encoding_id"]), (r["encoder_model"], r["encoder_effort"], r["question_id"], r["vocabulary"]))
    for n, x in enumerate(extra):
        miss = [k for k in REQUIRED if x.get(k) in (None, "")]
        if miss:
            raise ValueError(f"extra row {n} lacks {miss}")
        if x["encoder_effort"] not in LEVELS or x["decoder_effort"] not in LEVELS:
            raise ValueError(f"extra row {n}: effort must be one of {LEVELS}")
        r = dict(x)
        r["outcome"] = x.get("outcome") or "played"
        s = x.get("score")
        r["score"] = None if s in (None, "") else float(s)
        if r["outcome"] == "played" and r["score"] is None:
            raise ValueError(f"extra row {n} is 'played' without a score")
        eid = x["encoding_id"]
        try:
            eid = int(eid)
        except (TypeError, ValueError):
            pass
        r["encoding_id"] = eid
        r["msg"] = eid if namespace is None else (namespace, eid)
        gid = x.get("game_id")
        gid = f"extra-{len(out)}" if gid in (None, "") else gid          # a missing id: unique (position in the list)
        r["game_id"] = gid if namespace is None else (namespace, gid)
        if gkey(r["game_id"]) in seen_games:
            raise ValueError(f"extra row {n}: game_id {r['game_id']!r} is already present (a game counted twice?)")
        seen_games.add(gkey(r["game_id"]))
        desc = (r["encoder_model"], r["encoder_effort"], r["question_id"], r["vocabulary"])
        known = msg_of.setdefault(r["msg"], desc)
        if known != desc:
            raise ValueError(f"extra row {n} (game_id {r['game_id']!r}) reads message {r['msg']!r} as written by {desc[0]} at {desc[1]} on "
                             f"{desc[2]} in {desc[3]}; that message is {known[0]} at {known[1]} on {known[2]} in {known[3]}. "
                             "(A switch that relabels released rows, such as wafer_low='relabel_high', must relabel later readings too.)")
        for k in ("encoder_token_cap", "decoder_token_cap"):
            v = x.get(k)
            r[k] = None if v in (None, "") else int(float(v))
        r.setdefault("source_run", "extra")
        r.setdefault("group", "extra")
        r.setdefault("decoder_host", "")
        r.setdefault("writer_host", "")
        r.setdefault("counted", True)
        r.setdefault("final", True)
        out.append(r)
    return out


def read_rows(path) -> list[dict]:
    """Extra rows from a CSV with the columns of games.csv, or from a .jsonl file with one row per line."""
    if str(path).endswith(".jsonl"):
        import json
        with open(path, encoding="utf-8") as fh:
            return [json.loads(line) for line in fh if line.strip()]
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def normalise_rows(extra: list[dict]) -> list[dict]:
    """Later rows in the released vocabulary of outcomes. A reply that ended at the model's own limit (outcome 'cut',
    with cut_role) becomes encoder_out_of_tokens or decoder_out_of_tokens: missing, never a grade. counted becomes a
    bool. Each row is marked is_new."""
    out = []
    for x in extra:
        r = dict(x)
        if r.get("outcome") == "cut":
            r["outcome"] = FAIL_WRITER_CUT if r.get("cut_role") == "writer" else FAIL_READER_CUT
        c = r.get("counted", True)
        r["counted"] = c if isinstance(c, bool) else str(c) not in ("0", "false", "False", "")
        r["is_new"] = 1
        out.append(r)
    return out


def model_labs() -> dict:
    return released_module().model_labs()


# ----------------------------------------------------------------------------------------------------------
# specification
@dataclass(frozen=True)
class Spec:
    """Scales in rating points; 0 leaves a term out."""
    tau_u: float = 0.0          # writer at one effort, shrunk toward model + common effort effect
    tau_w: float = 0.0          # reader at one effort
    rho_msg: float = 0.0        # message term: correlation it gives two readings of one message (see Model._cov)
    rho_cell: float = 0.0       # one reader model's reading of one message: the further correlation of its readings
    sigma_msg: float = 0.0      # alternative form of the message term: one SD in rating points for every message
    sigma_cell: float = 0.0     # alternative form of the cell term
    tau_ws: float = 0.0         # writer x secret
    tau_rs: float = 0.0         # reader x secret
    tau_wl: float = 0.0         # writer x word list (coded +-1/2, so the model term is its level at equal list weights)
    tau_rl: float = 0.0         # reader x word list
    sd_main: float = 30.0       # released
    sd_q: float = 30.0          # released (on the centred difficulties)
    sd_v: float = 100.0         # released


RELEASED = Spec()                                                     # the released rating's model
# the published specification. Scales chosen by held-out loss in the released folds (tests/cv.json); rho by the
# loss of each reading predicted from the other readings of its message (tests/rho.json). README.md gives the
# alternatives and what each would change.
ROBUST = Spec(tau_u=5.0, tau_w=7.5, rho_msg=0.30, rho_cell=0.25, tau_ws=10.0, tau_rs=10.0)


# ----------------------------------------------------------------------------------------------------------
# design and solver
class Model:
    """Sparse design, penalty and quasi-score solver for one specification on one list of graded rows."""

    def __init__(self, rows: list[dict], spec: Spec = ROBUST, blocks=None, covariate=None):
        self.rows, self.spec = rows, spec
        self.covariate = None if covariate is None else np.asarray(covariate, dtype=float)
        n = self.n = len(rows)
        wm = [r["encoder_model"] for r in rows]
        wa = [r["encoder_effort"] for r in rows]
        rm = [r["decoder_model"] for r in rows]
        rb = [r["decoder_effort"] for r in rows]
        qk = [r["question_id"] for r in rows]
        voc = [r["vocabulary"] for r in rows]
        self.models_w, self.models_r = sorted(set(wm)), sorted(set(rm))
        self.models = sorted(set(wm) | set(rm))
        self.targets = sorted(set(qk))
        self.vocabs = [STANDARD_VOCAB] + sorted(set(voc) - {STANDARD_VOCAB})
        self.levels_w = [a for a in LEVELS[1:] if a in set(wa)]
        self.levels_r = [b for b in LEVELS[1:] if b in set(rb)]
        self.wcells = sorted(set(zip(wm, wa)), key=lambda p: (p[0], LEVELS.index(p[1])))
        self.rcells = sorted(set(zip(rm, rb)), key=lambda p: (p[0], LEVELS.index(p[1])))
        self.n_wcell, self.n_rcell = Counter(zip(wm, wa)), Counter(zip(rm, rb))

        names, prec, col, secret_of = [], [], {}, []

        def add(key, sd, secret=None):
            col[key] = len(names)
            names.append(key)
            prec.append(0.0 if sd is None else 1.0 / (sd * UNIT) ** 2)
            secret_of.append(-1 if secret is None else secret)

        tix = {k: i for i, k in enumerate(self.targets)}
        for m in self.models_w:
            add(("e", m), spec.sd_main)
        for m in self.models_r:
            add(("d", m), spec.sd_main)
        for a in self.levels_w:
            add(("alpha", a), None)
        for b in self.levels_r:
            add(("beta", b), None)
        if spec.tau_u > 0:
            for p in self.wcells:
                add(("u",) + p, spec.tau_u)
        if spec.tau_w > 0:
            for p in self.rcells:
                add(("w",) + p, spec.tau_w)
        if spec.tau_ws > 0:
            for p in sorted(set(zip(wm, qk))):
                add(("ws",) + p, spec.tau_ws, tix[p[1]])
        if spec.tau_rs > 0:
            for p in sorted(set(zip(rm, qk))):
                add(("rs",) + p, spec.tau_rs, tix[p[1]])
        if spec.tau_wl > 0 and len(self.vocabs) > 1:
            for m in self.models_w:
                add(("wl", m), spec.tau_wl)
        if spec.tau_rl > 0 and len(self.vocabs) > 1:
            for m in self.models_r:
                add(("rl", m), spec.tau_rl)
        self.q0 = len(names)
        for k in self.targets:
            add(("q", k), None)
        self.nq = len(self.targets)
        for v in self.vocabs[1:]:
            add(("v", v), spec.sd_v)
        if self.covariate is not None:
            add(("gamma",), None)
        self.names, self.col = names, col
        self.prec = np.array(prec)
        self.secret_of = np.array(secret_of, dtype=int)
        self.p = len(names)
        self.sd_q_nat = spec.sd_q * UNIT

        ri, ci, vals = [], [], []

        def put(keys, val=1.0):
            for t, k in enumerate(keys):
                if k is not None:
                    j = col.get(k)
                    if j is not None:
                        ri.append(t)
                        ci.append(j)
                        vals.append(val[t] if isinstance(val, list) else val)

        put([("e", m) for m in wm])
        put([("d", m) for m in rm])
        put([("alpha", a) if a != "low" else None for a in wa])
        put([("beta", b) if b != "low" else None for b in rb])
        put([("u", m, a) for m, a in zip(wm, wa)])
        put([("w", m, b) for m, b in zip(rm, rb)])
        put([("ws", m, k) for m, k in zip(wm, qk)])
        put([("rs", m, k) for m, k in zip(rm, qk)])
        half = [(-0.5 if v == STANDARD_VOCAB else 0.5) for v in voc]
        put([("wl", m) for m in wm], half)
        put([("rl", m) for m in rm], half)
        put([("q", k) for k in qk], -1.0)
        put([("v", v) if v != STANDARD_VOCAB else None for v in voc], -1.0)
        if self.covariate is not None:
            put([("gamma",)] * n, self.covariate.tolist())
        self.X = sparse.csr_matrix((vals, (ri, ci)), shape=(n, self.p))
        self.XT = self.X.T.tocsr()
        self.y = np.array([(r["score"] or 0.0) / 3.0 for r in rows])
        self.tgt = np.array([tix[k] for k in qk], dtype=int)

        # blocks: readings that share a message term, and inside a block the readings of one reader model
        keys = [r.get("msg", r["encoding_id"]) for r in rows] if blocks is None else list(blocks)
        self.msg_keys = sorted(set(keys), key=repr)
        mix = {k: i for i, k in enumerate(self.msg_keys)}
        self.mi = np.array([mix[k] for k in keys], dtype=int)
        self.M = len(self.msg_keys)
        ckeys = list(zip(self.mi.tolist(), rm))
        cix = {k: i for i, k in enumerate(sorted(set(ckeys)))}
        self.ci = np.array([cix[k] for k in ckeys], dtype=int)
        self.C = len(cix)
        self.cell_msg = np.zeros(self.C, dtype=int)
        self.cell_msg[self.ci] = self.mi
        self.nm = np.bincount(self.mi, minlength=self.M)
        self.nc = np.bincount(self.ci, minlength=self.C)
        self.msg_tgt = np.zeros(self.M, dtype=int)
        self.msg_tgt[self.mi] = self.tgt
        ar = np.arange(n)
        self.E1T = sparse.csr_matrix((np.ones(n), (self.mi, ar)), shape=(self.M, n))
        self.E2T = sparse.csr_matrix((np.ones(n), (self.ci, ar)), shape=(self.C, n))
        self.sm = spec.sigma_msg * UNIT
        self.sc = spec.sigma_cell * UNIT
        self.by_corr = spec.rho_msg > 0 or spec.rho_cell > 0
        if self.by_corr and (self.sm > 0 or self.sc > 0):
            raise ValueError("give the message and cell terms either as rho_* or as sigma_*, not both")
        if self.sm ** 2 + self.sc ** 2 >= 3.9:
            raise ValueError("sigma_msg^2 + sigma_cell^2 must stay below (2/UNIT)^2 * 0.975 (about 34 points)")
        if spec.rho_msg + spec.rho_cell >= 0.98:
            raise ValueError("rho_msg + rho_cell must stay below 1")
        self.dependent = self.by_corr or self.sm > 0 or self.sc > 0
        self.last = {}

    # ------------------------------------------------------------------ penalty
    def _prec(self, qmult):
        P = self.prec.copy()
        if qmult is not None:
            has = self.secret_of >= 0
            m = qmult[self.secret_of[has]]
            P[has] = np.where(m > 0, P[has] * m, P[has])
        return P

    def _pen_grad(self, theta, qmult):
        """Gradient of the penalty (the released penalties; a secret drawn m times counts m times)."""
        grad = self._prec(qmult) * theta
        q = theta[self.q0:self.q0 + self.nq]
        m = np.ones(self.nq) if qmult is None else qmult
        qbar = float(m @ q) / m.sum()
        grad[self.q0:self.q0 + self.nq] += m * (q - qbar) / self.sd_q_nat ** 2 + np.where(m > 0, 0.0, 1e-6) * q
        return grad

    def _pen_hess(self, qmult, cols=None):
        """Hessian of the penalty: a diagonal plus the block of the centred difficulties (dense; cols: a subset)."""
        H = np.diag(self._prec(qmult))
        m = np.ones(self.nq) if qmult is None else qmult
        Hq = (np.diag(m) - np.outer(m, m) / m.sum()) / self.sd_q_nat ** 2
        Hq[np.diag_indices(self.nq)] += np.where(m > 0, 0.0, 1e-6)
        sl = slice(self.q0, self.q0 + self.nq)
        H[sl, sl] += Hq
        return H if cols is None else H[np.ix_(cols, cols)]

    # ------------------------------------------------------------------ covariance pieces
    def _scales(self, d):
        """SD of the message term and of the cell term for each reading's message, in natural-log-odds units.
        rho form: the SD is set message by message so that two readings of the message correlate rho_msg (and
        rho_msg + rho_cell for one reader model) at the message's least certain reading; recorded residual
        correlations are flat in the expected grade, which one SD in rating points for every message cannot give.
        sigma form: one SD in rating points for every message."""
        if not self.by_corr:
            return self.sm, self.sc
        dmax = np.zeros(self.M)
        np.maximum.at(dmax, self.mi, d)
        inv = 1.0 / np.sqrt(dmax[self.mi])
        return math.sqrt(self.spec.rho_msg) * inv, math.sqrt(self.spec.rho_cell) * inv

    def _cov(self, d):
        """Loadings of the message and cell terms and the remaining variance, for readings with slope d = mu(1-mu).
        Both terms are on the rating scale, so a reading's loading is its slope d times the term's SD: inside a
        message the terms move the readings exactly as a change of the writer's (reader's) rating would.
        A reading alone in its cell (message) has that term folded into its own variance: the total stays d."""
        sm, sc = self._scales(d)
        c = np.where(self.nm[self.mi] > 1, sm * d, 0.0)
        g = np.where(self.nc[self.ci] > 1, sc * d, 0.0)
        a = d - c * c - g * g
        return c, g, a

    def _whiten(self, d, resid):
        """V^-1 resid, the pieces of V^-1 and the diagonal of V^-1, block by block in closed form."""
        c, g, a = self._cov(d)
        ia = 1.0 / a
        S2 = np.bincount(self.ci, weights=g * g * ia, minlength=self.C)
        k2 = 1.0 / (1.0 + S2)

        def Binv(x):
            return x * ia - (g * ia) * (np.bincount(self.ci, weights=g * x * ia, minlength=self.C) * k2)[self.ci]

        u, q = Binv(resid), Binv(c)
        S1 = np.bincount(self.mi, weights=c * q, minlength=self.M)
        k1 = 1.0 / (1.0 + S1)
        t1 = np.bincount(self.mi, weights=c * u, minlength=self.M)
        Vr = u - q * (t1 * k1)[self.mi]
        return dict(c=c, g=g, a=a, ia=ia, k2=k2, q=q, k1=k1, Vr=Vr, t1=t1, S1=S1, S2=S2)

    def score(self, theta, y, wrow, qmult):
        mu = expit(self.X @ theta)
        d = mu * (1.0 - mu)
        if self.dependent:
            pc = self._whiten(d, y - mu)
            rho = d * pc["Vr"]
        else:
            pc, rho = None, y - mu
        return self.XT @ (wrow * rho) - self._pen_grad(theta, qmult), mu, d, pc

    def information(self, d, pc, wrow, mult, X=None, XT=None):
        """Expected information D' V^-1 D of the quasi-score (dense). X, XT: the design restricted to some columns."""
        X = self.X if X is None else X
        XT = self.XT if XT is None else XT
        if not self.dependent:
            return (XT @ sparse.diags(wrow * d) @ X).toarray()
        ia, g, q = pc["ia"], pc["g"], pc["q"]
        A = (XT @ sparse.diags(wrow * d * d * ia) @ X).toarray()
        Z2 = (self.E2T @ sparse.diags(d * g * ia) @ X).tocsr()
        A -= (Z2.T @ sparse.diags(mult[self.cell_msg] * pc["k2"]) @ Z2).toarray()
        Z1 = (self.E1T @ sparse.diags(d * q) @ X).tocsr()
        A -= (Z1.T @ sparse.diags(mult * pc["k1"]) @ Z1).toarray()
        return A

    def solve(self, y=None, mult=None, qmult=None, start=None, fixed=None, tol=1e-9, maxit=100, lazy=False):
        """Root of the penalised quasi-score by Fisher scoring (Newton's method when the readings are independent).
        mult: multiplicity of each message block (bootstrap, held-out folds); qmult: multiplicity of each secret;
        fixed: boolean mask of parameters held at their values in `start` (two-stage fits).
        lazy: keep the factorised information from one step to the next and rebuild it only when a step gains less
        than a factor 3 (the same root, far fewer factorisations: for refits that start near the solution).
        Returns theta in natural-log-odds units (rating points * UNIT)."""
        y = self.y if y is None else y
        mult = np.ones(self.M) if mult is None else np.asarray(mult, dtype=float)
        wrow = mult[self.mi]
        theta = np.zeros(self.p) if start is None else np.array(start, dtype=float)
        free = None if fixed is None else np.flatnonzero(~np.asarray(fixed))
        Xf = XfT = None
        if free is not None:
            Xf = self.X[:, free].tocsr()
            XfT = Xf.T.tocsr()
        PH = self._pen_hess(qmult, free)
        U, mu, d, pc = self.score(theta, y, wrow, qmult)
        gmax = float(np.max(np.abs(U if free is None else U[free])))
        it, factor, stale, builds, fresh = 0, None, False, 0, True
        for it in range(1, maxit + 1):
            if gmax < tol:
                it -= 1
                break
            Uf = U if free is None else U[free]
            if factor is None or not lazy or stale:
                H = self.information(d, pc, wrow, mult, Xf, XfT) + PH
                try:
                    factor = cho_factor(H, lower=False, check_finite=False)
                except np.linalg.LinAlgError:
                    factor = None
                builds += 1
                fresh = True
            else:
                fresh = False
            if factor is not None:
                step = cho_solve(factor, Uf, check_finite=False)
            else:
                step = np.linalg.lstsq(H, Uf, rcond=None)[0]
            t = 1.0
            while True:
                cand = theta.copy()
                if free is None:
                    cand += t * step
                else:
                    cand[free] += t * step
                Uc, muc, dc, pcc = self.score(cand, y, wrow, qmult)
                gc = float(np.max(np.abs(Uc if free is None else Uc[free])))
                if gc < gmax or (it <= 3 and not lazy) or t < 1e-3 or gmax < 1e-7:
                    break
                if lazy and not fresh:
                    break               # an old factor gave a bad step: do not take it, rebuild
                t *= 0.5
            if lazy and not fresh and gc >= gmax:
                stale = True
                continue
            stale = lazy and gc > gmax / 3.0
            theta, U, mu, d, pc, gmax = cand, Uc, muc, dc, pcc, gc
        self.last = {"iterations": it, "grad_max": gmax, "converged": gmax < max(tol, 1e-7), "factorisations": builds}
        return theta

    def hessian(self, theta, mult=None, qmult=None):
        """Penalised expected information at theta, and the diagonal penalty precisions."""
        mult = np.ones(self.M) if mult is None else np.asarray(mult, dtype=float)
        wrow = mult[self.mi]
        U, mu, d, pc = self.score(theta, self.y, wrow, qmult)
        return self.information(d, pc, wrow, mult) + self._pen_hess(qmult), self._prec(qmult)

    def predict(self, theta):
        """Expected grade fraction of each reading for a message not seen before (no message term)."""
        return expit(self.X @ theta)

    def loo(self, theta, y=None):
        """Each reading predicted from the model and the OTHER readings of its message (best linear predictor
        under the working covariance; the mean parameters are held at theta)."""
        y = self.y if y is None else y
        mu = expit(self.X @ theta)
        d = mu * (1.0 - mu)
        pc = self._whiten(d, y - mu)
        Bd = pc["ia"] - (pc["g"] * pc["ia"]) ** 2 * pc["k2"][self.ci]
        Vd = Bd - pc["q"] ** 2 * pc["k1"][self.mi]
        return y - pc["Vr"] / Vd, mu

    def message_terms(self, theta, y=None):
        """The shrunk message terms m_g, in rating points (the best linear predictor from the message's readings)."""
        y = self.y if y is None else y
        mu = expit(self.X @ theta)
        d = mu * (1.0 - mu)
        pc = self._whiten(d, y - mu)
        sm, _ = self._scales(d)
        sd = np.zeros(self.M)
        sd[self.mi] = sm
        return (pc["t1"] * pc["k1"]) * sd / UNIT

    # ------------------------------------------------------------------ what is reported
    def quantities(self, ref_levels=REF_LEVELS, qmult=None, centre=None):
        """Every reported quantity as a linear function of theta: (keys, L, const) with value = L @ theta / UNIT + const.
        centre: the models whose mean rating is 100 in each role (default: every model in the rows). Give the
        released models when later rows bring a new model, so that the newcomer does not move the origin.

        ("W", m) ("R", m) ("C", m)             rating as writer, as reader, and their mean (the published number)
        ("Wc", m, a) ("Rc", m, a) ("Cc", m, a) the model at one effort, same scale (the effort curve)
        ("Wk", m, a) ...                       the common-effect curve through the model's rating
        ("Wx", m, a, b) ...                    contrast: effort b minus effort a for this model
        ("Wy", m, a, b) ...                    the same minus the common contrast (the model's own response to effort)
        ("alpha", a) ("beta", b) ("ab", a)     common effort effect over low (the mean of the models' own gains):
                                               writer, reader, their mean
        """
        p, col = self.p, self.col
        qw = np.ones(self.nq) if qmult is None else np.asarray(qmult, dtype=float)
        qw = qw / qw.sum()
        out_keys, out_rows, out_const = [], [], []

        def vec(*pairs):
            v = np.zeros(p)
            for key, c in pairs:
                j = col.get(key)
                if j is not None:
                    v[j] += c
            return v

        roles = {}
        for role, models, main, eff, dep, sec, levels, ncell in (
                ("W", self.models_w, "e", "alpha", "u", "ws", self.levels_w, self.n_wcell),
                ("R", self.models_r, "d", "beta", "w", "rs", self.levels_r, self.n_rcell)):
            lev_all = ["low"] + levels
            for a in ref_levels:
                if a not in lev_all:
                    raise ValueError(f"reference effort {a} has no {role} reading")
            eff_par = {a: vec(((eff, a), 1.0)) for a in lev_all}        # alpha_low = 0
            cell, head = {}, {}
            for m in models:
                base = vec(((main, m), 1.0))
                if (self.spec.tau_ws > 0 and role == "W") or (self.spec.tau_rs > 0 and role == "R"):
                    for k, t in enumerate(self.targets):
                        j = col.get((sec, m, t))
                        if j is not None:
                            base[j] += qw[k]
                for a in lev_all:
                    cell[(m, a)] = base + eff_par[a] + vec(((dep, m, a), 1.0))
                head[m] = sum(cell[(m, a)] for a in ref_levels) / len(ref_levels)
            # the common effect of effort a over low: the mean, over the models played at both in this role, of each
            # model's own gain (with no per-effort terms this is alpha_a, the released effect)
            eff_v = {"low": np.zeros(p)}
            for a in lev_all[1:]:
                S = [m for m in models if ncell.get((m, a), 0) > 0 and ncell.get((m, "low"), 0) > 0]
                eff_v[a] = sum(cell[(m, a)] - cell[(m, "low")] for m in S) / len(S) if S else eff_par[a]
            eff_ref = sum(eff_v[a] for a in ref_levels) / len(ref_levels)
            origin = [m for m in models if centre is None or m in centre]
            if not origin:
                raise ValueError("none of the models that define the origin is in the rows")
            centre_v = sum(head[m] for m in origin) / len(origin)
            roles[role] = dict(models=models, lev_all=lev_all, eff_v=eff_v, eff_ref=eff_ref, cell=cell, head=head,
                               centre=centre_v, ncell=ncell)

        def emit(key, v, const=0.0):
            out_keys.append(key)
            out_rows.append(v)
            out_const.append(const)

        def played(role, m):
            R = roles[role]
            return [a for a in R["lev_all"] if R["ncell"].get((m, a), 0) > 0]

        def own(role, m, a, b):
            """The model's own change from effort a to b minus the common one."""
            R = roles[role]
            return R["cell"][(m, b)] - R["cell"][(m, a)] - (R["eff_v"][b] - R["eff_v"][a])

        def pairs_of(levels):
            prs = [(levels[i], levels[i + 1]) for i in range(len(levels) - 1)]
            if len(ref_levels) == 2 and all(a in levels for a in ref_levels) and tuple(ref_levels) not in prs:
                prs.append(tuple(ref_levels))
            return prs

        for role in ("W", "R"):
            R = roles[role]
            for m in R["models"]:
                emit((role, m), R["head"][m] - R["centre"], 100.0)
                for a in R["lev_all"]:
                    if R["ncell"].get((m, a), 0) > 0 or a in ref_levels:
                        emit((role + "c", m, a), R["cell"][(m, a)] - R["centre"], 100.0)
                        emit((role + "k", m, a), R["head"][m] - R["centre"] + R["eff_v"][a] - R["eff_ref"], 100.0)
                for a, b in pairs_of(played(role, m)):
                    emit((role + "x", m, a, b), R["cell"][(m, b)] - R["cell"][(m, a)])
                    emit((role + "y", m, a, b), own(role, m, a, b))
        W, R = roles["W"], roles["R"]
        for m in self.models:
            if m in W["head"] and m in R["head"]:
                emit(("C", m), 0.5 * (W["head"][m] - W["centre"] + R["head"][m] - R["centre"]), 100.0)
                both = [a for a in LEVELS if a in W["lev_all"] and a in R["lev_all"]]
                for a in both:
                    if (W["ncell"].get((m, a), 0) > 0 and R["ncell"].get((m, a), 0) > 0) or a in ref_levels:
                        emit(("Cc", m, a), 0.5 * (W["cell"][(m, a)] - W["centre"] + R["cell"][(m, a)] - R["centre"]), 100.0)
                        emit(("Ck", m, a), 0.5 * (W["head"][m] - W["centre"] + W["eff_v"][a] - W["eff_ref"]
                                                 + R["head"][m] - R["centre"] + R["eff_v"][a] - R["eff_ref"]), 100.0)
                pl = [a for a in played("W", m) if a in played("R", m)]
                for a, b in pairs_of(pl):
                    emit(("Cx", m, a, b), 0.5 * (W["cell"][(m, b)] - W["cell"][(m, a)] + R["cell"][(m, b)] - R["cell"][(m, a)]))
                    emit(("Cy", m, a, b), 0.5 * (own("W", m, a, b) + own("R", m, a, b)))
        for a in self.levels_w:
            emit(("alpha", a), W["eff_v"][a])
        for b in self.levels_r:
            emit(("beta", b), R["eff_v"][b])
        for a in self.levels_w:
            if a in self.levels_r:
                emit(("ab", a), 0.5 * (W["eff_v"][a] + R["eff_v"][a]))
        for v in self.vocabs[1:]:
            emit(("v", v), vec((("v", v), 1.0)))
        emit(("centre", "W"), W["centre"])
        emit(("centre", "R"), R["centre"])
        if ("gamma",) in col:
            emit(("gamma",), vec((("gamma",), 1.0)))
        return out_keys, np.array(out_rows), np.array(out_const)


# ----------------------------------------------------------------------------------------------------------
# fit, standardise
@dataclass
class Fit:
    model: Model
    theta: np.ndarray
    spec: Spec

    @property
    def rows(self):
        return self.model.rows


@dataclass
class Table:
    keys: list
    values: np.ndarray
    L: np.ndarray
    const: np.ndarray
    ref_levels: tuple

    def __post_init__(self):
        self.index = {k: i for i, k in enumerate(self.keys)}

    def get(self, key, default=None):
        i = self.index.get(key)
        return default if i is None else float(self.values[i])

    def ratings(self) -> dict:
        """model -> (writer, reader, rating)."""
        return {k[1]: (self.get(("W", k[1])), self.get(("R", k[1])), self.values[i])
                for k, i in self.index.items() if k[0] == "C"}

    def ranks(self) -> dict:
        r = self.ratings()
        order = sorted(r, key=lambda m: -r[m][2])
        return {m: n + 1 for n, m in enumerate(order)}


def graded(rows: list[dict]) -> list[dict]:
    """The rows that are graded readings: outcome 'played' and counted (a row whose check failed critically carries
    counted false; a cut or refused call has another outcome)."""
    return [r for r in rows if r.get("outcome", "played") == "played" and r.get("counted", True) not in (False, 0, "0", "false", "False")
            and r.get("score") is not None]


def require_converged(model: Model, what: str) -> None:
    """Raise when the last solve of `model` stopped before the score reached its tolerance (Model.solve records it)."""
    last = model.last
    if not last.get("converged", False):
        raise RuntimeError(f"{what} did not converge: largest |score| {last.get('grad_max')!r} after {last.get('iterations')} iterations")


def fit(rows: list[dict], spec: Spec = ROBUST, start=None, tol=1e-9) -> Fit:
    """Fit one specification on a list of graded rows. Raises if the solver has not converged."""
    rows = graded(rows)
    model = Model(rows, spec)
    theta = model.solve(start=start, tol=tol)
    require_converged(model, f"the fit on {model.n} readings")
    return Fit(model, theta, spec)


def standardise(f: Fit, ref_levels=REF_LEVELS, theta=None, qmult=None, centre=None) -> Table:
    """Ratings on the reference population: for each role the equal-weight mean of the model's terms at the
    reference efforts (a missing one is the model's shrunk prediction), on the 45 secrets and both word lists at
    equal weight, centred so that the models' mean is 100 in each role (centre: the models that define that mean,
    default all); with the effort curves on the same scale."""
    keys, L, const = f.model.quantities(tuple(ref_levels), qmult, centre)
    th = f.theta if theta is None else theta
    return Table(keys, L @ th / UNIT + const, L, const, tuple(ref_levels))


def top_settings(model: Model) -> dict:
    """model -> its top setting: the highest effort at which it has graded readings in both roles (max for most
    models; xhigh, high or low for a model with nothing higher in one role). The top-setting headline is the model's
    value there, ("Cc", m, top), and per role ("Wc", m, top) and ("Rc", m, top): the same scale as the low-and-high
    rating (no shift), computed inside every refit like every other quantity of standardise()."""
    out = {}
    for m in model.models:
        both = [a for a in LEVELS if model.n_wcell.get((m, a), 0) > 0 and model.n_rcell.get((m, a), 0) > 0]
        if both:
            out[m] = both[-1]
    return out


def fit_and_standardise(rows: list[dict], spec: Spec = ROBUST, ref_levels=REF_LEVELS) -> tuple[Fit, Table]:
    f = fit(rows, spec)
    return f, standardise(f, ref_levels)


def transfer(theta_from: np.ndarray, model_from: Model, model_to: Model) -> np.ndarray:
    """Parameters of one fit carried to another design by name (a warm start; absent names start at 0)."""
    out = np.zeros(model_to.p)
    for k, j in model_to.col.items():
        i = model_from.col.get(k)
        if i is not None:
            out[j] = theta_from[i]
    return out


def pairing_covariate(f: Fit, ref_levels=REF_LEVELS) -> np.ndarray:
    """(writer's value - mean)(reader's value - mean) / 40 for each reading, values and means on the reference scale."""
    t = standardise(f, ref_levels)
    w = np.array([t.get(("Wc", r["encoder_model"], r["encoder_effort"])) for r in f.rows]) - 100.0
    d = np.array([t.get(("Rc", r["decoder_model"], r["decoder_effort"])) for r in f.rows]) - 100.0
    return w * d / 40.0


def fit_pairing(rows: list[dict], spec: Spec = ROBUST, ref_levels=REF_LEVELS, iters: int = 10, tol: float = 2e-3, mult=None):
    """SENSITIVITY, not the published fit. One more term, gamma * (W - mean)(R - mean) / 40: a strong writer gains
    more from a strong reader than the sum of the two ratings says (the release's cv.json: skill_by_skill_bilinear).
    Fitted by alternation as the release does. With it a model's terms mean 'against an average partner', so the
    ratings no longer depend on which partners a model happened to meet. Returns (Fit, gamma).
    An intermediate alternation only builds the next covariate and may stop at 100 iterations (on the released games
    the second one stalls near |score| 2e-5); the returned fit is solved on (up to 400 more iterations) until it has
    converged, and raises otherwise. On the released games that polish moves no rating by more than 1e-7."""
    rows = [r for r in rows if r.get("outcome", "played") == "played"]
    m0 = Model(rows, spec)
    f = Fit(m0, m0.solve(mult=mult, tol=1e-8), spec)
    require_converged(m0, "the pairing sensitivity (first fit)")
    gamma = 0.0
    for _ in range(iters):
        m = Model(rows, spec, covariate=pairing_covariate(f, ref_levels))
        th = m.solve(mult=mult, start=transfer(f.theta, f.model, m), tol=1e-8)
        f = Fit(m, th, spec)
        g = float(th[m.col[("gamma",)]] / UNIT)
        if abs(g - gamma) < tol:
            gamma = g
            break
        gamma = g
    if not f.model.last.get("converged", False):
        th = f.model.solve(mult=mult, start=f.theta, tol=1e-8, maxit=400)
        f = Fit(f.model, th, spec)
        gamma = float(th[f.model.col[("gamma",)]] / UNIT)
    require_converged(f.model, "the pairing sensitivity (the returned fit)")
    return f, gamma


# ----------------------------------------------------------------------------------------------------------
# bootstrap and intervals
def _boot_weights(model: Model, kind: str, rng):
    if kind == "secret":
        draw = rng.integers(0, model.nq, model.nq)
        qmult = np.bincount(draw, minlength=model.nq).astype(float)
        return qmult[model.msg_tgt], qmult
    if kind == "message":
        mult = np.zeros(model.M)
        for k in range(model.nq):
            idx = np.flatnonzero(model.msg_tgt == k)
            if len(idx):
                mult += np.bincount(idx[rng.integers(0, len(idx), len(idx))], minlength=model.M)
        return mult, None
    raise ValueError(kind)


def _boot_chunk(args):
    rows, spec, theta, kind, seeds, ref_levels, blocks, centre, tol, lazy = args
    model = Model(rows, spec, blocks=blocks)
    keys, L, const = model.quantities(ref_levels, None, centre)
    out, thetas, qmults = [], [], []
    for s in seeds:
        rng = np.random.default_rng(s)
        mult, qmult = _boot_weights(model, kind, rng)
        th = model.solve(mult=mult, qmult=qmult, start=theta, tol=tol, lazy=lazy)
        require_converged(model, f"a refit on resampled {kind}s (seed {s})")
        if qmult is not None and (spec.tau_ws > 0 or spec.tau_rs > 0):
            _, Lb, _ = model.quantities(ref_levels, qmult, centre)
        else:
            Lb = L
        out.append(Lb @ th / UNIT + const)
        thetas.append(th)
        qmults.append(np.ones(model.nq) if qmult is None else qmult)
    return np.array(out), np.array(thetas), np.array(qmults)


def bootstrap(f: Fit, kind: str, B: int = 200, seed: int = SEED, ref_levels=REF_LEVELS, jobs: int = 1, parameters: bool = False,
              centre=None, tol: float = 1e-8, lazy: bool = False):
    """B refits. kind 'secret': whole secrets resampled with replacement (a secret drawn twice enters as two secrets
    with their own difficulty and their own messages); kind 'message': messages resampled within secret, every
    reading of a drawn message kept together. Returns draws[b, quantity] in the order of standardise(f).keys;
    with parameters=True also the fitted parameters and the secret multiplicities of every refit.
    jobs > 1 starts that many processes (spawn): call it from a script, under `if __name__ == "__main__":`."""
    seeds = [int(s) for s in np.random.SeedSequence([seed, {"secret": 1, "message": 2}[kind]]).generate_state(B)]
    blocks = None if all("msg" in r or "encoding_id" in r for r in f.rows) else f.model.mi.tolist()
    if jobs <= 1:
        parts, chunks = [_boot_chunk((f.rows, f.spec, f.theta, kind, seeds, tuple(ref_levels), blocks, centre, tol, lazy))], None
    else:
        from concurrent.futures import ProcessPoolExecutor
        import multiprocessing as mp
        chunks = [seeds[i::jobs] for i in range(jobs)]
        with ProcessPoolExecutor(max_workers=jobs, mp_context=mp.get_context("spawn")) as ex:
            parts = list(ex.map(_boot_chunk, [(f.rows, f.spec, f.theta, kind, c, tuple(ref_levels), blocks, centre, tol, lazy) for c in chunks]))
    outs = []
    for k in range(3):
        if jobs <= 1:
            outs.append(parts[0][k])
        else:
            arr = np.empty((B, parts[0][k].shape[1]))
            for i, part in enumerate(parts):
                arr[i::jobs] = part[k]
            outs.append(arr)
    return tuple(outs) if parameters else outs[0]


def redraw(f: Fit, thetas: np.ndarray, qmults: np.ndarray, ref_levels=REF_LEVELS, centre=None) -> np.ndarray:
    """Quantities of stored refits recomputed (for another set of reference efforts, say) without refitting."""
    out = []
    secret_terms = f.spec.tau_ws > 0 or f.spec.tau_rs > 0
    keys, L, const = f.model.quantities(tuple(ref_levels), None, centre)
    for th, qm in zip(thetas, qmults):
        Lb = f.model.quantities(tuple(ref_levels), qm, centre)[1] if (secret_terms and not np.all(qm == 1)) else L
        out.append(Lb @ th / UNIT + const)
    return np.array(out)


def shrinkage_sd(f: Fit, table: Table, L=None) -> np.ndarray:
    """What a refit on resampled games cannot show: the estimate of a shrunk term stays near its prior mean when the
    games say little, whatever the true term is. Per quantity, the root of the prior-expected squared shrinkage
    error, l' H^-1 P H^-1 l (P: the penalties of the model terms; H: penalised information). For a model with no
    game at an effort it is the full prior spread of that term; for a well-observed cell it is near 0.
    L: other linear combinations of the parameters (rows like table.L), a difference of two ratings for example."""
    H, P = f.model.hessian(f.theta)
    sel = np.array([k[0] in ("e", "d", "u", "w", "ws", "rs", "wl", "rl") for k in f.model.names])
    Hinv = np.linalg.inv(H)
    A = (table.L if L is None else np.atleast_2d(L)) @ Hinv
    return np.sqrt(np.maximum((A * A) @ (P * sel), 0.0)) / UNIT


def leverage(f: Fit, table: Table):
    """How far each reported quantity moves when all the graded readings of one cell (model, role, effort) move by
    one rating point: (cells, G) with G[quantity, cell] = l' H^-1 J[:, cell]. Near 1 for a cell's own value when
    the cell is well observed, near 0 when its value is mostly the shrunk prediction. Needs the per-effort terms."""
    m = f.model
    wrow = np.ones(m.n)
    U, mu, d, pc = m.score(f.theta, m.y, wrow, None)
    J = m.information(d, pc, wrow, np.ones(m.M))
    Hinv = np.linalg.inv(J + m._pen_hess(None))
    cells = [("writer",) + k[1:] for k in m.names if k[0] == "u"] + [("reader",) + k[1:] for k in m.names if k[0] == "w"]
    cols = [m.col[k] for k in m.names if k[0] in ("u", "w")]
    return cells, table.L @ Hinv @ J[:, cols]


def intervals(table: Table, draws: np.ndarray, extra_sd=None, level: float = 0.95):
    """Percentile interval of the refits, each side widened in quadrature by 1.96 * extra_sd.
    Returns (lo, hi, halfwidth, monte_carlo_se_of_halfwidth)."""
    a = (1.0 - level) / 2.0
    lo, hi = np.quantile(draws, [a, 1.0 - a], axis=0)
    v = table.values
    if extra_sd is not None:
        z = 1.959964 * extra_sd
        lo = v - np.sqrt(np.maximum(v - lo, 0.0) ** 2 + z ** 2)
        hi = v + np.sqrt(np.maximum(hi - v, 0.0) ** 2 + z ** 2)
    rng = np.random.default_rng(7)
    B = draws.shape[0]
    hw = []
    for _ in range(200):
        d = draws[rng.integers(0, B, B)]
        l2, h2 = np.quantile(d, [a, 1.0 - a], axis=0)
        hw.append(0.5 * (h2 - l2))
    return lo, hi, 0.5 * (hi - lo), np.std(hw, axis=0)


# ----------------------------------------------------------------------------------------------------------
# held-out loss, in the folds of data/analysis/global/cv.json
def logloss(y, p):
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def cross_validate(rows: list[dict], specs: dict, K: int = 10, repeats: int = 3, seed: int = 20261130) -> dict:
    """Mean held-out log loss per graded reading; readings held out by message (the released folds: the same
    function and seeds as tools/global_ratings.py). A held-out message is new, so it is predicted without a message
    term. Returns label -> {loss, loss_by_repeat, per_message_loss (first repeat), oof (first repeat)}."""
    G = released_module()
    rows = [r for r in rows if r.get("outcome", "played") == "played"]
    enc = np.array([r["encoding_id"] for r in rows])
    out = {}
    for lab, spec in specs.items():
        model = Model(rows, spec)
        uniq, inv = np.unique(enc, return_inverse=True)
        res = {"loss_by_repeat": []}
        start = None
        for rep in range(repeats):
            folds = G.message_folds(enc, K, seed + 1000 * rep)
            fold_of_msg = np.zeros(model.M, dtype=int)
            fold_of_msg[model.mi] = folds
            oof = np.zeros(model.n)
            for k in range(K):
                th = model.solve(mult=(fold_of_msg != k).astype(float), start=start, tol=1e-8)
                require_converged(model, f"{lab}: fold {k} of repeat {rep}")
                start = th
                held = folds == k
                oof[held] = model.predict(th)[held]
            ll = logloss(model.y, oof)
            res["loss_by_repeat"].append(float(ll.mean()))
            if rep == 0:
                res["oof"] = oof
                res["per_message_loss"] = np.bincount(inv, weights=ll, minlength=len(uniq))
        res["loss"] = float(np.mean(res["loss_by_repeat"]))
        res["n"], res["messages"] = model.n, len(uniq)
        out[lab] = res
    return out


def paired_se(a_msg_loss, b_msg_loss, n_readings: int) -> float:
    """Standard error of a difference in mean held-out loss, messages as the independent unit (as cv.json)."""
    d = a_msg_loss - b_msg_loss
    return float(np.sqrt(len(d) * np.var(d, ddof=1)) / n_readings)


# ----------------------------------------------------------------------------------------------------------
# a model's own failures (two-stage, as the release: a reader's failure never lowers a writer's rating)
def with_own_failures(f: Fit, assigned: list[dict], refusals: bool = True, cuts: bool = False, unreadable: bool = False,
                      ref_levels=REF_LEVELS, common_effects: bool = False) -> Table:
    """Ratings when a model's own failed calls count as grade 0. Default: refusals only. A reply cut at the token
    ceiling is the harness's doing (the ceiling differed by run), so cuts are a separate switch, off by default.
    Stage 2 for each role: the other role's terms, the difficulties, the list handicap, the common effort effects and
    every secret term are held as fitted on the graded readings; each model's own rating and per-effort terms are
    re-estimated on graded readings plus its own failures. 100 stays where the graded readings put it, and a model
    without failures keeps its rating. A reader's
    failure is its own block (it says nothing about the message); the readings assigned to a failed writer call
    form one block (one message that does not exist)."""
    graded = f.rows
    spec, base = f.spec, f.model
    th = f.theta.copy()
    counted = {}
    for role in ("W", "R"):
        kinds = set()
        if refusals:
            kinds.add(FAIL_WRITER_REFUSED if role == "W" else FAIL_READER_REFUSED)
        if cuts:
            kinds.add(FAIL_WRITER_CUT if role == "W" else FAIL_READER_CUT)
        if unreadable and role == "R":
            kinds.add(FAIL_READER_UNREADABLE)
        main, dep, eff, who = ("e", "u", "alpha", "encoder_model") if role == "W" else ("d", "w", "beta", "decoder_model")
        fails = []
        for r in assigned:
            if r["outcome"] in kinds:
                rr = dict(r)
                rr["score"] = 0.0
                fails.append(rr)
        counted[role] = len(fails)
        if not fails:
            continue
        fkeys = [("failed message", r["encoding_id"]) if role == "W" else ("failed reading", n) for n, r in enumerate(fails)]
        m2 = Model(list(graded) + fails, spec, blocks=[r.get("msg", r["encoding_id"]) for r in graded] + fkeys)
        start = transfer(f.theta, base, m2)
        if common_effects:        # the release's way: every model of the role and the common effort effects at once
            fixed = np.array([k[0] not in (main, dep, eff) for k in m2.names])
            th2 = m2.solve(start=start, fixed=fixed)
            require_converged(m2, f"own failures counted ({role}, the release's way)")
            for k, j in base.col.items():
                if k[0] in (main, dep, eff):
                    th[j] = th2[m2.col[k]]
            continue
        # one model at a time, everything else as fitted on the graded readings: a model without failures keeps its
        # rating, and one model's failures cannot move another's through the message terms they share
        fail_block = m2.mi[len(graded):]
        fail_model = np.array([r[who] for r in fails])
        for m in sorted(set(fail_model.tolist())):
            mult = np.ones(m2.M)
            mult[fail_block[fail_model != m]] = 0.0
            fixed = np.array([not (k[0] in (main, dep) and k[1] == m) for k in m2.names])
            th2 = m2.solve(mult=mult, start=start, fixed=fixed)
            require_converged(m2, f"own failures counted ({role}, {m})")
            for k, j in base.col.items():
                if k[0] in (main, dep) and k[1] == m:
                    th[j] = th2[m2.col[k]]
    t = standardise(f, ref_levels, theta=th)
    # 100 stays where the graded readings put it: a model that refuses lowers its own rating, not the scale's origin
    t0 = standardise(f, ref_levels)
    dW = t.get(("centre", "W")) - t0.get(("centre", "W"))
    dR = t.get(("centre", "R")) - t0.get(("centre", "R"))
    shift = {"W": dW, "Wc": dW, "Wk": dW, "R": dR, "Rc": dR, "Rk": dR, "C": 0.5 * (dW + dR), "Cc": 0.5 * (dW + dR), "Ck": 0.5 * (dW + dR)}
    t.values = t.values + np.array([shift.get(k[0], 0.0) for k in t.keys])
    t.failures_counted = counted
    return t


# ----------------------------------------------------------------------------------------------------------
# replies cut at the token ceiling
def cut_table(assigned: list[dict]) -> list[dict]:
    """Per model, role and effort: calls made, calls cut at the ceiling, refused, graded, and the ceilings in force.
    A writer call is one message; a reader call is one assigned reading whose message existed."""
    st = defaultdict(lambda: {"calls": 0, "cut": 0, "refused": 0, "unreadable": 0, "graded": 0, "caps": Counter(), "cut_caps": Counter()})
    seen = set()
    for r in assigned:
        o = r["outcome"]
        wk = ("writer", r["encoder_model"], r["encoder_effort"])
        if r["encoding_id"] not in seen:
            seen.add(r["encoding_id"])
            s = st[wk]
            s["calls"] += 1
            cap = r.get("encoder_token_cap")
            s["caps"][cap] += 1
            if o == FAIL_WRITER_CUT:
                s["cut"] += 1
                s["cut_caps"][cap] += 1
            elif o == FAIL_WRITER_REFUSED:
                s["refused"] += 1
        ok = o == "played" and r.get("counted", True) is not False and r.get("score") is not None
        if ok:
            st[wk]["graded"] += 1
        if str(o).startswith("encoder_"):
            continue                # no message: the reader was not called
        s = st[("reader", r["decoder_model"], r["decoder_effort"])]
        s["calls"] += 1
        cap = r.get("decoder_token_cap")
        s["caps"][cap] += 1
        if o == FAIL_READER_CUT:
            s["cut"] += 1
            s["cut_caps"][cap] += 1
        elif o == FAIL_READER_REFUSED:
            s["refused"] += 1
        elif o == FAIL_READER_UNREADABLE:
            s["unreadable"] += 1
        elif ok:
            s["graded"] += 1
    out = []
    for (role, m, a), s in sorted(st.items(), key=lambda kv: (kv[0][1], kv[0][0], LEVELS.index(kv[0][2]))):
        caps = sorted((c for c in s["caps"] if c is not None))
        out.append({
            "model": m, "role": role, "effort": a, "calls": s["calls"], "cut": s["cut"],
            "share_cut": round(s["cut"] / s["calls"], 4) if s["calls"] else "",
            "refused": s["refused"], "unreadable": s["unreadable"],
            "graded_readings": s["graded"],
            "ceilings_in_force": "; ".join(f"{c}: {s['cut_caps'][c]} of {s['caps'][c]} cut" for c in caps),
            "selected": int(s["calls"] > 0 and s["cut"] / s["calls"] >= CUT_FLAG_SHARE),
        })
    return out


if __name__ == "__main__":
    print(__doc__)


# ----------------------------------------------------------------------------------------------------------
# the games of 2 December 2026, from the repository (added to the estimator for tools/robust_tables.py)
def study_rows(study: Path = STUDY) -> list[dict]:
    """The rows of data/studies/balanced-20261202/readings.jsonl.gz in the row format of the study's import (the 32
    keys of tools/global_ratings.py load_rows plus arm, p_inclusion, cut_role, encoder_host, ...), so that
    normalise_rows() and add_rows() take them as they took the import's output. The writer's token limit and host come
    from encodings.jsonl.gz for a message written that day and from data/benchmark/encodings.jsonl.gz for a November
    message."""
    import gzip
    import json
    released = {}
    with gzip.open(REPO / "data" / "benchmark" / "encodings.jsonl.gz", "rt", encoding="utf-8") as fh:
        for line in fh:
            e = json.loads(line)
            released[int(e["encoding_id"])] = e
    finals = {s["run"]: bool(s.get("final")) for s in json.loads((REPO / "data" / "benchmark" / "sources.json").read_text(encoding="utf-8"))}
    new = {}
    with gzip.open(study / "encodings.jsonl.gz", "rt", encoding="utf-8") as fh:
        for line in fh:
            e = json.loads(line)
            new[int(e["encoding_id"])] = e
    out = []
    with gzip.open(study / "readings.jsonl.gz", "rt", encoding="utf-8") as fh:
        for line in fh:
            x = json.loads(line)
            eid = int(x["encoding_id"])
            if x["message_source"] == "recorded":
                m = released[eid]
                final = finals.get(x["encoding_run"], False)
                writer = {"encoder_token_cap": m.get("encoder_token_cap"), "encoder_host": None, "clue_words": m.get("clue_words"),
                          "encoder_fail": m.get("encoder_fail"), "encoder_reasoning_tokens": m.get("encoder_reasoning_tokens")}
            else:
                m = new[eid]
                final = True
                writer = {"encoder_token_cap": m.get("encoder_token_cap"), "encoder_host": m.get("encoder_host"), "clue_words": m.get("clue_words"),
                          "encoder_fail": m.get("encoder_fail"), "encoder_reasoning_tokens": m.get("encoder_reasoning_tokens")}
            r = {k: x.get(k) for k in ("game_id", "encoding_id", "question_id", "family", "kind", "vocabulary", "encoder_model", "encoder_lab",
                                       "encoder_effort", "decoder_model", "decoder_lab", "decoder_effort", "relation", "source_run",
                                       "encoding_run", "outcome", "score", "grading", "guess", "counted", "decoder_host",
                                       "decoder_output_tokens", "decoder_reasoning_kind", "decoder_reasoning_tokens", "decoder_token_cap",
                                       "arm", "p_inclusion", "cut_role", "cut_limit", "cut_tokens", "message_source", "check", "check_critical")}
            r.update(writer)
            r["game_id"] = str(r["game_id"])
            r["group"] = "panel"
            r["final"] = final
            r["note"] = ""
            r["grading"] = r["grading"] or ""
            r["guess"] = r["guess"] or ""
            r["decoder_host"] = r["decoder_host"] or ""
            r["decoder_output_tokens"] = "" if r["decoder_output_tokens"] is None else str(r["decoder_output_tokens"])
            r["decoder_reasoning_kind"] = r["decoder_reasoning_kind"] or ""
            out.append(r)
    return out


def rows_label(rows_arg) -> str:
    return "data/studies/balanced-20261202/readings.jsonl.gz" if rows_arg in (None, "study") else Path(rows_arg).name


def rows_sha256(rows_arg) -> str:
    import hashlib
    p = STUDY / "readings.jsonl.gz" if rows_arg in (None, "study") else Path(rows_arg)
    return hashlib.sha256(p.read_bytes()).hexdigest()
