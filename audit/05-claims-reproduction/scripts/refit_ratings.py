"""Independent re-implementation of the role-rating model of main.tex appendix C, fitted from the raw grid ledgers.

Usage: python3 -B scripts/refit_ratings.py --repo ~/UniversalSemanticTunneling [--draws 1000] [--out data/refit_ratings.json]

Model (as printed): log10(mu/(1-mu)) = [(E_i-100) + (D_j-100) - q_k - v_l] / 40, v_ordinary = 0, mu = E[s/3 | scored].
Estimated by penalized fractional-logistic (Bernoulli quasi-) likelihood with Gaussian penalties of scale 30 rating
points on writer and reader effects and on centered target deviations, and 100 on non-baseline vocabulary effects;
the target mean is unpenalized. Solved here by Newton-Raphson with the exact Hessian (the shipped ratings.py uses
L-BFGS on a differently-parameterized loss), on runs/lowgrid-20261117/games.csv and runs/highgrid-20261117/games.csv
(outcome == played), not on docs/preprint/anc/rating-fit-input.csv.gz.

Also: within-target clue bootstrap for Fable 5.2 minus Carbon (own resampler, own seed); the Kimi-excluded
difficulty refit (clues matched by (target, vocabulary, sha256 of cleaned text) to results/kimi-cot-free-v1/plan.json);
the request-checked joint effort fit on docs/experiments/grids/levels/games.csv; a refusals-as-zero sensitivity.
"""
import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

U = np.log(10) / 40
FABLE, CARBON, KIMI = "anthropic/claude-fable-5.2", "google/gemini-4-carbon", "moonshotai/kimi-k3.1-pro"
OLD, NEW = "openai/gpt-6-astra", "openai/gpt-6.2-astra"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Panel:
    def __init__(self, rows, enc_key="encoder_model", dec_key="decoder_model"):
        self.rows = rows
        self.models = sorted({r[enc_key] for r in rows} | {r[dec_key] for r in rows})
        self.questions = sorted({r["question_id"] for r in rows})
        self.versions = ["person-do-thing"] + sorted({r["version"] for r in rows} - {"person-do-thing"})
        mi = {m: i for i, m in enumerate(self.models)}
        qi = {q: i for i, q in enumerate(self.questions)}
        vi = {v: i for i, v in enumerate(self.versions)}
        n, k, m = len(self.models), len(self.questions), len(self.versions)
        self.n, self.k, self.m = n, k, m
        self.p = 2 * n + k + (m - 1)
        N = len(rows)
        X = np.zeros((N, self.p))
        idx = np.arange(N)
        X[idx, [mi[r[enc_key]] for r in rows]] += 1
        X[idx, [n + mi[r[dec_key]] for r in rows]] += 1
        X[idx, [2 * n + qi[r["question_id"]] for r in rows]] -= 1
        for t, r in enumerate(rows):
            if vi[r["version"]] > 0:
                X[t, 2 * n + k + vi[r["version"]] - 1] -= 1
        self.X = X
        self.y = np.array([float(r["score"]) / 3 for r in rows])
        P = np.zeros((self.p, self.p))
        P[:2 * n, :2 * n] = np.eye(2 * n) / 30 ** 2
        C = np.eye(k) - np.ones((k, k)) / k
        P[2 * n:2 * n + k, 2 * n:2 * n + k] = C / 30 ** 2
        if m > 1:
            P[2 * n + k:, 2 * n + k:] = np.eye(m - 1) / 100 ** 2
        self.P = P
        self.writers = {r[enc_key] for r in rows}
        self.readers = {r[dec_key] for r in rows}

    def fit(self, w=None, start=None, tol=1e-10, maxit=100):
        w = np.ones(len(self.y)) if w is None else w
        th = np.zeros(self.p) if start is None else start.copy()
        for it in range(maxit):
            z = U * (self.X @ th)
            s = 1 / (1 + np.exp(-z))
            g = U * (self.X.T @ (w * (s - self.y))) + self.P @ th
            H = U * U * (self.X.T * (w * s * (1 - s))) @ self.X + self.P
            step = np.linalg.solve(H, g)
            th -= step
            if np.max(np.abs(step)) < tol:
                break
        z = U * (self.X @ th)
        loss = float(np.sum(w * (np.logaddexp(0, z) - self.y * z)) + 0.5 * th @ self.P @ th)
        return th, {"iterations": it + 1, "max_abs_gradient": float(np.max(np.abs(g))), "objective": loss}

    def ratings(self, th):
        n, k = self.n, self.k
        E, D = 100 + th[:n], 100 + th[n:2 * n]
        out = {}
        for i, mdl in enumerate(self.models):
            e = float(E[i]) if mdl in self.writers else None
            d = float(D[i]) if mdl in self.readers else None
            out[mdl] = {"enc": e, "dec": d, "pst": float(np.sqrt(E[i] * D[i])) if e is not None and d is not None else None}
        q = dict(zip(self.questions, (100 + th[2 * n:2 * n + k]).tolist()))
        v = dict(zip(self.versions[1:], th[2 * n + k:].tolist()))
        return out, q, v


def read_games(path):
    return [r for r in csv.DictReader(Path(path).open(encoding="utf-8-sig"))]


def played(rows):
    out = []
    for r in rows:
        if r["outcome"] == "played":
            out.append(dict(r, score=r["score_played"]))
    return out


def archived(path):
    out = {}
    for r in csv.DictReader(Path(path).open()):
        f = lambda k: float(r[k]) if r.get(k) not in (None, "") else None
        out[r["model"]] = {"enc": f("encoder_rating"), "dec": f("decoder_rating"), "pst": f("pst_elo"),
                           "enc_own_failures_0": f("encoder_rating_own_failures_as_0"),
                           "dec_own_failures_0": f("decoder_rating_own_failures_as_0"),
                           "enc_refused_in_games": f("encoder_refused_in_games"), "dec_refused": f("decoder_refused"),
                           "enc_played": f("encoder_games_played"), "dec_played": f("decoder_games_played")}
    return out


def bootstrap(panel, th0, clue_ids, draws, seed, pair=(FABLE, CARBON)):
    rng = np.random.default_rng(seed)
    clues = np.array(clue_ids)
    uniq, inv = np.unique(clues, return_inverse=True)
    q_of = {}
    for c, r in zip(clues, panel.rows):
        q_of[c] = r["question_id"]
    by_q = defaultdict(list)
    for j, c in enumerate(uniq):
        by_q[q_of[c]].append(j)
    mi = {m: i for i, m in enumerate(panel.models)}
    a, b = mi[pair[0]], mi[pair[1]]
    pst = []
    for _ in range(draws):
        mult = np.zeros(len(uniq))
        for q, js in by_q.items():
            pick = rng.integers(0, len(js), len(js))
            np.add.at(mult, np.array(js)[pick], 1)
        w = mult[inv]
        th, _ = panel.fit(w, start=th0, tol=1e-8)
        E, D = 100 + th[:panel.n], 100 + th[panel.n:2 * panel.n]
        pst.append(np.sqrt(E * D))
    pst = np.array(pst)
    diff = pst[:, a] - pst[:, b]
    return {"draws": draws, "seed": seed, "unique_clues": int(len(uniq)),
            "diff_90": np.quantile(diff, [.05, .95]).tolist(),
            "fable_90": np.quantile(pst[:, a], [.05, .95]).tolist(), "carbon_90": np.quantile(pst[:, b], [.05, .95]).tolist(),
            "share_fable_above_carbon": float(np.mean(diff > 0)),
            "per_model_90": {m: np.quantile(pst[:, i], [.05, .95]).tolist() for m, i in mi.items()}}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--draws", type=int, default=1000)
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent.parent / "data" / "refit_ratings.json")
    a = ap.parse_args()
    repo = a.repo.expanduser().resolve()
    hashes = {}
    res = {}
    grids = {}
    for grid, name in (("low", "lowgrid-20261117"), ("high", "highgrid-20261117")):
        f = repo / "runs" / name / "games.csv"
        hashes[f"runs/{name}/games.csv"] = sha(f)
        hashes[f"runs/{name}/ratings.csv"] = sha(repo / "runs" / name / "ratings.csv")
        allrows = read_games(f)
        rows = played(allrows)
        pan = Panel(rows)
        th, info = pan.fit()
        rat, q, v = pan.ratings(th)
        arch = archived(repo / "runs" / name / "ratings.csv")
        diffs = []
        for mdl, r in rat.items():
            for role in ("enc", "dec", "pst"):
                if r[role] is not None and arch.get(mdl, {}).get(role) is not None:
                    diffs.append(abs(r[role] - arch[mdl][role]))
        # refusals-as-zero sensitivity: every non-played assignment scored 0 (writer- and reader-side alike)
        zero_rows = [dict(r, score=r["score_played"] if r["outcome"] == "played" else "0") for r in allrows]
        pz = Panel(zero_rows)
        thz, _ = pz.fit()
        ratz, _, _ = pz.ratings(thz)
        grids[grid] = (pan, th, rows)
        res[grid] = {"assigned": len(allrows), "scored": len(rows), "models": len(pan.models), "writers": len(pan.writers),
                     "readers": len(pan.readers), "vocabularies": pan.versions, "fit": info,
                     "ratings": rat, "question_elo": q, "vocabulary_handicap": v,
                     "max_abs_diff_vs_archived_ratings_csv": max(diffs), "n_compared": len(diffs),
                     "archived": arch,
                     "pst_rank": [m for m, r in sorted(rat.items(), key=lambda kv: -(kv[1]["pst"] or -1)) if r["pst"] is not None],
                     "mean_enc": float(np.mean([r["enc"] for r in rat.values() if r["enc"] is not None])),
                     "mean_dec": float(np.mean([r["dec"] for r in rat.values() if r["dec"] is not None])),
                     "refusals_as_zero": {"ratings": ratz,
                                          "pst_rank": [m for m, r in sorted(ratz.items(), key=lambda kv: -(kv[1]["pst"] or -1)) if r["pst"] is not None]},
                     "carbon_scored_reads": sum(r["decoder_model"] == CARBON for r in rows),
                     "carbon_scored_writes": sum(r["encoder_model"] == CARBON for r in rows),
                     "carbon_assigned_writes": sum(r["encoder_model"] == CARBON for r in allrows)}
    # bootstrap on the low grid (clue = encode_response_id), own resampler and seed
    pan, th, rows = grids["low"]
    res["low"]["bootstrap"] = bootstrap(pan, th, [r["encode_response_id"] for r in rows], a.draws, 1)

    # Kimi-excluded difficulty refit
    plan = json.loads((repo / "results/kimi-cot-free-v1/plan.json").read_bytes())
    hashes["results/kimi-cot-free-v1/plan.json"] = sha(repo / "results/kimi-cot-free-v1/plan.json")
    selected = {(c["id"], c["vocabulary"], c["clue_sha256"]) for c in plan["cases"]}
    encf = repo / "runs/lowgrid-20261117/encodings.jsonl"
    hashes["runs/lowgrid-20261117/encodings.jsonl"] = sha(encf)
    matched_resp = set()
    with encf.open() as fh:
        for line in fh:
            e = json.loads(line)
            if e.get("error") is None and e.get("response_id") and e.get("clean"):
                key = (e["question_id"], e["version"], hashlib.sha256(e["clean"]["text"].encode()).hexdigest())
                if key in selected:
                    matched_resp.add(e["response_id"])
    low_rows = grids["low"][2]
    scored_matched = {r["encode_response_id"] for r in low_rows if r["encode_response_id"] in matched_resp}
    held = [r for r in low_rows if KIMI not in (r["encoder_model"], r["decoder_model"]) and r["encode_response_id"] not in matched_resp]
    ph = Panel(held)
    thh, infoh = ph.fit()
    _, qh, _ = ph.ratings(thh)
    res["kimi_refit"] = {"retained": len(held), "original": len(low_rows), "matched_selected_clues_in_low_grid_scored": len(scored_matched),
                         "matched_selected_clue_encodings_any": len(matched_resp),
                         "games_with_kimi": sum(KIMI in (r["encoder_model"], r["decoder_model"]) for r in low_rows),
                         "games_on_matched_clues": sum(r["encode_response_id"] in matched_resp for r in low_rows),
                         "question_elo": qh, "fit": infoh}

    # request-checked joint effort fit
    jf = repo / "docs/experiments/grids/levels/games.csv"
    if jf.exists():
        hashes["docs/experiments/grids/levels/games.csv"] = sha(jf)
        audit = json.loads((repo / "docs/audits/astra-ncri-2026-11-25/request-checked-fit.json").read_bytes())
        hashes["docs/audits/astra-ncri-2026-11-25/request-checked-fit.json"] = sha(repo / "docs/audits/astra-ncri-2026-11-25/request-checked-fit.json")
        unknown = set(audit.get("unknown_encoder_ids") or [])
        jrows_all = read_games(jf)
        jrows = played(jrows_all)
        # The levels ledger already labels non-low players "<model>@<effort>" in its model columns; check, then use as-is.
        assert all(("@" in r["encoder_model"]) == (r["encoder_effort"] != "low") for r in jrows)
        assert all(("@" in r["decoder_model"]) == (r["decoder_effort"] != "low") for r in jrows)
        planned = [dict(r, W=r["encoder_model"], R=r["decoder_model"]) for r in jrows]
        checked = [dict(r, W=(NEW + "@unverified") if r["encode_response_id"] in unknown else r["W"]) for r in planned]
        out = {"assigned": len(jrows_all), "scored": len(jrows), "unknown_encoder_ids": len(unknown),
               "scored_on_unknown": sum(r["encode_response_id"] in unknown for r in jrows)}
        for tag, rr in (("planned", planned), ("request_checked", checked)):
            pj = Panel(rr, enc_key="W", dec_key="R")
            thj, infoj = pj.fit()
            ratj, _, _ = pj.ratings(thj)
            out[tag] = {"fit": infoj, "astra": {k: v for k, v in ratj.items() if "astra" in k},
                        "carbon": {k: v for k, v in ratj.items() if "gemini-4-carbon" in k},
                        "ratings": ratj,
                        "scored_reads": {k: sum(r["R"] == k for r in rr) for k in ratj},
                        "scored_writes": {k: sum(r["W"] == k for r in rr) for k in ratj}}
        res["joint"] = out
    res["source_sha256"] = hashes
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1) + "\n")
    lo, hi = res["low"]["ratings"], res["high"]["ratings"]
    show = {"low_fit": res["low"]["fit"], "high_fit": res["high"]["fit"],
            "low_max_diff_vs_archive": res["low"]["max_abs_diff_vs_archived_ratings_csv"],
            "high_max_diff_vs_archive": res["high"]["max_abs_diff_vs_archived_ratings_csv"],
            "low": {m: lo[m] for m in (FABLE, CARBON, OLD, NEW, KIMI)},
            "high": {m: hi.get(m) for m in (FABLE, CARBON, OLD, NEW, KIMI)},
            "fable_minus_carbon": lo[FABLE]["pst"] - lo[CARBON]["pst"],
            "boot": {k: v for k, v in res["low"]["bootstrap"].items() if k != "per_model_90"},
            "kimi_refit": {k: v for k, v in res["kimi_refit"].items() if k != "question_elo"},
            "carbon_high": {k: res["high"][k] for k in ("carbon_scored_reads", "carbon_scored_writes", "carbon_assigned_writes")},
            "mean_roles_low": [res["low"]["mean_enc"], res["low"]["mean_dec"]],
            "refusal0_low_top5": res["low"]["refusals_as_zero"]["pst_rank"][:5],
            "low_top5": res["low"]["pst_rank"][:5]}
    if "joint" in res:
        show["joint"] = {t: {k: v for k, v in res["joint"][t]["astra"].items()} for t in ("planned", "request_checked")}
        show["joint_counts"] = {k: res["joint"][k] for k in ("assigned", "scored", "unknown_encoder_ids", "scored_on_unknown")}
    print(json.dumps(show, indent=1))


if __name__ == "__main__":
    main()
