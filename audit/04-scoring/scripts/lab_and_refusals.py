"""Checks 7 and 8: the judge's lab as a player, and how refusals / failures enter the numbers.

Usage:  OPENBLAS_NUM_THREADS=1 python3 -B scripts/lab_and_refusals.py --repo ~/UniversalSemanticTunneling

Reads _work/games.jsonl.gz (build_games.py) and docs/preprint/anc/rating-fit-input.csv.gz + evidence.json
(read only). Refits the archived fractional-logistic rating model (the same objective as anc/ratings.py,
re-implemented here) on: the published scored inputs; the same without Anthropic readers; the same without
Anthropic writers; and the low/high grids rebuilt from the raw logs with refusals and token-limit outcomes
scored 0 instead of dropped.
Writes data/lab_and_refusals.json and data/refusals_by_model.csv.
"""
import csv
import gzip
import hashlib
import json
from collections import Counter, defaultdict

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit

from common import DATA, args_with_repo, load_games

UNIT = np.log(10) / 40
LOW_RUNS = {"coverage-20261117", "coverage-read2-20261117", "low-joiners-20261117"}
HIGH_RUNS = {"high-grid-p1-20261117", "high-grid-p2-20261117", "high-grid-p3-20261117", "high-grid-p1-read2-20261117",
             "high-grid-p2-read2-20261117", "high-grid-p3-read2-20261117", "high-joiners-p1-20261117",
             "high-joiners-p2-20261117", "high-joiners-p3-20261117", "high-joiners-read-p1-20261117",
             "high-joiners-read-p2-20261117", "high-joiners-read-p3-20261117"}


def fit(rows):
    """Point fit of the archived model; rows = dicts with encoder, decoder, question, vocabulary, score."""
    models = sorted({r[k] for r in rows for k in ("encoder", "decoder")})
    questions = sorted({r["question"] for r in rows})
    versions = ["person-do-thing"] + sorted({r["vocabulary"] for r in rows} - {"person-do-thing"})
    mi = {k: i for i, k in enumerate(models)}
    qi = {k: i for i, k in enumerate(questions)}
    vi = {k: i for i, k in enumerate(versions)}
    enc = np.array([mi[r["encoder"]] for r in rows])
    dec = np.array([mi[r["decoder"]] for r in rows])
    q = np.array([qi[r["question"]] for r in rows])
    v = np.array([vi[r["vocabulary"]] for r in rows])
    y = np.array([float(r["score"]) / 3 for r in rows])
    n, k, m = len(models), len(questions), len(versions)

    def loss(theta):
        e, d, problem, handicap = np.split(theta, [n, 2 * n, 2 * n + k])
        vf = np.r_[0., handicap]
        z = e[enc] + d[dec] - problem[q] - vf[v]
        reg = np.r_[e, d, problem - problem.mean(), handicap] / np.r_[np.full(2 * n + k, (30 * UNIT) ** 2), np.full(m - 1, (100 * UNIT) ** 2)]
        f = float(np.sum(np.logaddexp(0, z) - y * z) + .5 * (reg @ theta))
        res = expit(z) - y
        grad = np.r_[np.bincount(enc, weights=res, minlength=n), np.bincount(dec, weights=res, minlength=n),
                     -np.bincount(q, weights=res, minlength=k), -np.bincount(v, weights=res, minlength=m)[1:]] + reg
        return f, grad
    opt = minimize(loss, np.zeros(2 * n + k + m - 1), jac=True, method="L-BFGS-B",
                   options={"ftol": 1e-13, "gtol": 1e-7, "maxiter": 600})
    if not opt.success:
        raise RuntimeError(opt.message)
    r = 100 + opt.x[:2 * n].reshape(2, n) / UNIT
    writers = {x["encoder"] for x in rows}
    readers = {x["decoder"] for x in rows}
    out = {}
    for i, name in enumerate(models):
        e = float(r[0, i]) if name in writers else None
        d = float(r[1, i]) if name in readers else None
        out[name] = {"enc": e, "dec": d, "pst": float(np.sqrt(r[0, i] * r[1, i])) if (e and d) else None}
    return out


def rank(ratings, role):
    items = [(m, v[role]) for m, v in ratings.items() if v[role] is not None]
    items.sort(key=lambda x: -x[1])
    return {m: (i + 1, round(val, 1)) for i, (m, val) in enumerate(items)}


def main():
    a = args_with_repo(__doc__).parse_args()
    repo = a.repo.expanduser().resolve()
    G = load_games()
    P = [g for g in G if g["outcome"] == "played"]
    J = [g for g in P if g["method"] == "evaluator"]
    out = {}
    # ---------------- check 7: overlap of the judge's lab with the players ----------------
    def shares(rows):
        n = len(rows)
        return {"n": n,
                "encoder_anthropic": sum(g["enc_lab"] == "Anthropic" for g in rows),
                "decoder_anthropic": sum(g["dec_lab"] == "Anthropic" for g in rows),
                "either_anthropic": sum(g["enc_lab"] == "Anthropic" or g["dec_lab"] == "Anthropic" for g in rows),
                "both_anthropic": sum(g["enc_lab"] == "Anthropic" and g["dec_lab"] == "Anthropic" for g in rows),
                "decoder_is_opus_5.5": sum(g["dec_model"] == "anthropic/claude-opus-5.5" for g in rows),
                "encoder_is_opus_5.5": sum(g["enc_model"] == "anthropic/claude-opus-5.5" for g in rows),
                "encoder_is_fable_5.2": sum(g["enc_model"] == "anthropic/claude-fable-5.2" for g in rows)}
    out["overlap"] = {"assigned": shares(G), "scored": shares(P), "judged": shares(J)}
    for k, v in out["overlap"].items():
        v["either_share"] = round(v["either_anthropic"] / v["n"], 4)
        v["decoder_share"] = round(v["decoder_anthropic"] / v["n"], 4)
    by_lab = defaultdict(lambda: Counter())
    sums = defaultdict(float)
    for g in P:
        by_lab[g["dec_lab"]]["scored"] += 1
        by_lab[g["dec_lab"]]["judged"] += g["method"] == "evaluator"
        sums[(g["dec_lab"], "all")] += g["score"]
        if g["method"] == "evaluator":
            sums[(g["dec_lab"], "judged")] += g["score"]
    out["by_decoder_lab"] = {l: {"scored": c["scored"], "judged_share": round(c["judged"] / c["scored"], 4),
                                 "mean_grade_scored": round(sums[(l, "all")] / c["scored"], 4),
                                 "mean_judged_grade": round(sums[(l, "judged")] / c["judged"], 4) if c["judged"] else None}
                             for l, c in by_lab.items()}
    # calibration counts (C4) with and without Anthropic readers
    cal = [g for g in G if g["run"] == "calibration-20261117"]
    calc = {}
    for ver in ("person-do-thing", "thing-do-thing", "bear-eat-fish"):
        rows = [g for g in cal if g["version"] == ver]
        na = [g for g in rows if g["dec_lab"] != "Anthropic"]
        calc[ver] = {"assigned": len(rows), "scored": sum(g["outcome"] == "played" for g in rows),
                     "full": sum(g["outcome"] == "played" and g["score"] == 3 for g in rows),
                     "full_judged": sum(g["outcome"] == "played" and g["score"] == 3 and g["method"] == "evaluator" for g in rows),
                     "no_anthropic_reader": {"assigned": len(na), "scored": sum(g["outcome"] == "played" for g in na),
                                             "full": sum(g["outcome"] == "played" and g["score"] == 3 for g in na)}}
    out["calibration"] = calc
    # ---------------- rating refits ----------------
    with gzip.open(repo / "docs/preprint/anc/rating-fit-input.csv.gz", "rt") as f:
        fi = list(csv.DictReader(f))
    ev = json.loads((repo / "docs/preprint/anc/evidence.json").read_text())
    refits = {}
    for grid in ("low", "high"):
        rows = [r for r in fi if r["grid"] == grid]
        base = fit(rows)
        pub = {m["id"]: m for m in ev["main"]["grids"][grid]["models"]}
        maxdev = 0.0
        for mid, m in pub.items():
            for role in ("enc", "dec", "pst"):
                if m.get(role) and base.get(mid, {}).get(role) is not None:
                    maxdev = max(maxdev, abs(m[role]["rating"] - base[mid][role]))
        noA_dec = fit([r for r in rows if not r["decoder"].startswith("anthropic/")])
        noA_enc = fit([r for r in rows if not r["encoder"].startswith("anthropic/")])
        # rebuilt from raw logs: scored only (should equal the published input) and failures as 0
        runs = LOW_RUNS if grid == "low" else HIGH_RUNS
        raw = [g for g in G if g["run"] in runs]
        scored_rows = [dict(encoder=g["enc_model"], decoder=g["dec_model"], question=g["qid"], vocabulary=g["version"],
                            score=g["score"]) for g in raw if g["outcome"] == "played"]
        zero_rows = [dict(encoder=g["enc_model"], decoder=g["dec_model"], question=g["qid"], vocabulary=g["version"],
                          score=(g["score"] if g["outcome"] == "played" else 0.0)) for g in raw]
        dec_ref0_rows = [dict(encoder=g["enc_model"], decoder=g["dec_model"], question=g["qid"], vocabulary=g["version"],
                              score=(g["score"] if g["outcome"] == "played" else 0.0)) for g in raw
                         if g["outcome"] == "played" or g["outcome"].startswith("decoder_")]
        # separate the two kinds of failure: provider refusals versus token-limit / unreadable outcomes
        tok0_rows = [dict(encoder=g["enc_model"], decoder=g["dec_model"], question=g["qid"], vocabulary=g["version"],
                          score=(g["score"] if g["outcome"] == "played" else 0.0)) for g in raw
                     if not g["outcome"].endswith("_refused")]
        ref0_rows = [dict(encoder=g["enc_model"], decoder=g["dec_model"], question=g["qid"], vocabulary=g["version"],
                          score=(g["score"] if g["outcome"] == "played" else 0.0)) for g in raw
                     if g["outcome"] == "played" or g["outcome"].endswith("_refused")]
        rebuilt = fit(scored_rows)
        zero = fit(zero_rows)
        dzero = fit(dec_ref0_rows)
        tok0 = fit(tok0_rows)
        ref0 = fit(ref0_rows)
        variants = {"published_fit": base, "failures_as_zero": zero, "refusals_as_zero_only": ref0,
                    "token_limit_as_zero_only": tok0, "decoder_failures_as_zero": dzero}
        # C8 / C9 sensitivity (low grid): NCRI correlation and the fixed-grid November holdout
        ext = json.loads((repo / "docs/preprint/anc/external-indices.json").read_text())
        sens = {}
        if grid == "low":
            nov = ext["astra_audit"]["november"]
            earlier = [(e["model"], e["x"]) for e in nov["earlier"]]
            later = {l["model"]: l["x"] for l in nov["later"]}
            for vname, r in variants.items():
                pairs = [(m["ncri"], r[m["id"]]["pst"]) for m in ext["models"]
                         if m.get("ncri") is not None and r.get(m["id"], {}).get("pst") is not None]
                xs, ys = zip(*pairs)
                ex = [(x, r[mid]["pst"]) for mid, x in earlier if r.get(mid, {}).get("pst") is not None]
                b, a0 = np.polyfit([x for x, _ in ex], [y for _, y in ex], 1)
                sens[vname] = {"ncri_n": len(xs), "ncri_pearson": round(float(np.corrcoef(xs, ys)[0, 1]), 3),
                               "holdout_n": len(ex),
                               "holdout_residuals": {mid: round(float(r[mid]["pst"] - (a0 + b * x)), 1) for mid, x in later.items()}}
        models = sorted(base)
        table = []
        for mid in models:
            row = {"model": mid}
            for name, r in (("published_fit", base), ("rebuilt_scored", rebuilt), ("no_anthropic_readers", noA_dec),
                            ("no_anthropic_writers", noA_enc), ("failures_as_zero", zero),
                            ("refusals_as_zero_only", ref0), ("token_limit_as_zero_only", tok0),
                            ("decoder_failures_as_zero", dzero)):
                for role in ("enc", "dec", "pst"):
                    val = r.get(mid, {}).get(role)
                    row[f"{name}.{role}"] = round(val, 2) if val is not None else None
            table.append(row)
        refits[grid] = {"n_scored": len(rows), "n_rebuilt_scored": len(scored_rows), "n_assigned": len(raw),
                        "max_abs_dev_from_published": round(maxdev, 4),
                        "writer_rank_published": rank(base, "enc"), "writer_rank_no_anthropic_readers": rank(noA_dec, "enc"),
                        "pst_rank_published": rank(base, "pst"), "pst_rank_failures_as_zero": rank(zero, "pst"),
                        "pst_rank_refusals_as_zero_only": rank(ref0, "pst"),
                        "pst_rank_token_limit_as_zero_only": rank(tok0, "pst"),
                        "reader_rank_published": rank(base, "dec"), "reader_rank_decoder_failures_as_zero": rank(dzero, "dec"),
                        "external_index_sensitivity": sens,
                        "table": table}
    out["refits"] = refits
    # ---------------- check 8: refusals and failures ----------------
    oc = Counter(g["outcome"] for g in G)
    out["outcomes"] = dict(oc)
    out["paper_C1"] = {"refusals": oc["decoder_refused"] + oc["encoder_refused"],
                       "token_limit": oc["decoder_out_of_tokens"] + oc["encoder_out_of_tokens"],
                       "unreadable": oc["decoder_unreadable"]}
    out["failures_scored_as"] = {f"{k[0]}|method={k[1]}|recorded_score={k[2]}": v for k, v in
                                 Counter((g["outcome"], g["method"], g["score"]) for g in G if g["outcome"] != "played").items()}
    per_run = defaultdict(Counter)
    for g in G:
        per_run[g["run"]][g["outcome"]] += 1
    out["per_run"] = {r: dict(c) for r, c in per_run.items()}
    # by model and lab, decoder side and encoder side
    rows_csv = []
    for role, fld, lfld in (("decoder", "dec_model", "dec_lab"), ("encoder", "enc_model", "enc_lab")):
        agg = defaultdict(Counter)
        for g in G:
            agg[g[fld]][g["outcome"]] += 1
        for m, c in agg.items():
            n = sum(c.values())
            rows_csv.append({"role": role, "model": m, "assigned": n, "played": c["played"],
                             "decoder_refused": c["decoder_refused"], "encoder_refused": c["encoder_refused"],
                             "decoder_out_of_tokens": c["decoder_out_of_tokens"], "encoder_out_of_tokens": c["encoder_out_of_tokens"],
                             "decoder_unreadable": c["decoder_unreadable"],
                             "own_refusal_rate": round((c["decoder_refused"] if role == "decoder" else c["encoder_refused"]) / n, 4)})
    with open(DATA / "refusals_by_model.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_csv[0]))
        w.writeheader()
        for r in sorted(rows_csv, key=lambda r: (r["role"], -r["own_refusal_rate"])):
            w.writerow(r)
    lab_ref = defaultdict(Counter)
    for g in G:
        if g["outcome"] == "decoder_refused":
            lab_ref["decoder"][g["dec_lab"]] += 1
        if g["outcome"] == "encoder_refused":
            lab_ref["encoder"][g["enc_lab"]] += 1
    out["refusals_by_lab"] = {k: dict(v) for k, v in lab_ref.items()}
    # refusal notices (provider text) for decoder refusals
    notes = Counter()
    for g in G:
        if g["outcome"] == "decoder_refused":
            t = (g.get("dec_refusal_text") or "")
            key = ("explosives" if "explosive" in t else "cyber" if "cyber" in t.lower() else
                   "reverse engineering / duplicating outputs" if "reverse engineering" in t else
                   "fallback notice only" if t.startswith("API integrators") else "no text" if not t else "other")
            notes[key] += 1
    out["decoder_refusal_text_categories"] = dict(notes)
    # selection: are refused clues harder? compare other readers' grades on the same clue
    def clue_key(g):
        return (g["qid"], g["version"], g["enc_model"], g["enc_effort"], hashlib.sha256((g["clean"] or "").encode()).hexdigest())
    by_clue = defaultdict(list)
    for g in P:
        by_clue[clue_key(g)].append(g)
    sel = {}
    for m in sorted({g["dec_model"] for g in G}):
        ref = [g for g in G if g["dec_model"] == m and g["outcome"] == "decoder_refused"]
        ok = [g for g in P if g["dec_model"] == m]
        def others_mean(games):
            vals = []
            for g in games:
                o = [x["score"] for x in by_clue.get(clue_key(g), []) if x["dec_model"] != m]
                if o:
                    vals.append(sum(o) / len(o))
            return (round(sum(vals) / len(vals), 4) if vals else None, len(vals))
        if len(ref) >= 20:
            mr, nr = others_mean(ref)
            ms, ns = others_mean(ok)
            own_scored = sum(g["score"] for g in ok) / len(ok)
            own_assigned = sum(g["score"] if g["outcome"] == "played" else 0 for g in G if g["dec_model"] == m) / \
                sum(1 for g in G if g["dec_model"] == m)
            sel[m] = {"refused": len(ref), "scored": len(ok),
                      "others_mean_on_refused_clues": mr, "n_refused_clues_with_other_reads": nr,
                      "others_mean_on_scored_clues": ms, "n_scored_clues_with_other_reads": ns,
                      "own_mean_scored": round(own_scored, 4), "own_mean_per_assignment_failures_0": round(own_assigned, 4)}
    out["refusal_selection"] = sel
    # refusals by target (decoder side, all models)
    tq = defaultdict(Counter)
    for g in G:
        tq[g["qid"]][g["outcome"]] += 1
    out["refusal_rate_by_target"] = {q: round((c["decoder_refused"] + c["encoder_refused"]) / sum(c.values()), 4)
                                     for q, c in sorted(tq.items())}
    (DATA / "lab_and_refusals.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    brief = {k: v for k, v in out.items() if k not in ("refits", "per_run", "refusal_rate_by_target")}
    print(json.dumps(brief, indent=1, ensure_ascii=False))
    for grid, r in refits.items():
        print(grid, "n", r["n_scored"], r["n_rebuilt_scored"], r["n_assigned"], "maxdev", r["max_abs_dev_from_published"])
        print("  writer rank published :", list(r["writer_rank_published"].items())[:6])
        print("  writer rank no-A read :", list(r["writer_rank_no_anthropic_readers"].items())[:6])
        print("  pst rank published    :", list(r["pst_rank_published"].items())[:6])
        print("  pst rank failures=0   :", list(r["pst_rank_failures_as_zero"].items())[:6])


if __name__ == "__main__":
    main()
