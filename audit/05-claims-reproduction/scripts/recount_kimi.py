"""Level-2 recount of the Kimi K3.1 Pro reasoning-disabled study (C11).

Usage: python3 -B scripts/recount_kimi.py --repo ~/UniversalSemanticTunneling [--refit data/refit_ratings.json]
                                          [--out data/recount_kimi.json]

Reads results/kimi-cot-free-v1/{plan.json,answers/*.json,receipts/*/*.json}; re-derives the clue selection from
site/review/data.json (the frozen build the plan names); searches every runs/*/decodings.jsonl for historical Kimi
reads whose prompt sha256 equals a selected prompt; correlates grades with question Elo from this audit's own
refit (scripts/refit_ratings.py), not from anc/kimi-depth.json.
"""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy.stats import pearsonr, spearmanr

KIMI = "moonshotai/kimi-k3.1-pro"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--refit", type=Path, default=Path(__file__).resolve().parent.parent / "data" / "refit_ratings.json")
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent.parent / "data" / "recount_kimi.json")
    ap.add_argument("--break-tiebreak", action="store_true", help="negative control: prefer the latest encoding index on ties")
    a = ap.parse_args()
    repo = a.repo.expanduser().resolve()
    study = repo / "results/kimi-cot-free-v1"
    hashes = {}

    def load(p):
        b = p.read_bytes()
        hashes[str(p.relative_to(repo))] = sha(b)
        return json.loads(b)

    plan = load(study / "plan.json")
    cases = {c["id"]: c for c in plan["cases"]}
    rows, problems = [], Counter()
    for qid, c in sorted(cases.items()):
        ans = load(study / "answers" / f"{qid}.json")
        dec = ans["decoding"]
        rec = load(study / dec["receipt"])
        reply = rec["reply"]
        req = reply["request"]
        raw = reply["raw"]
        msg = raw["choices"][0]["message"]
        ok = {
            "prompt_hash": sha(rec["prompt"].encode()) == c["prompt_sha256"] == ans["prompt_sha256"],
            "effort_none": req.get("reasoning") == {"effort": "none"},
            "cap_8192": req.get("max_tokens") == 8192,
            "alibaba_only": (req.get("provider") or {}).get("only") == ["alibaba"] and not (req.get("provider") or {}).get("allow_fallbacks"),
            "provider_alibaba": reply.get("provider") == "Alibaba",
            "usage_zero": (reply.get("usage") or {}).get("reasoning_tokens") == 0,
            "raw_zero": ((raw.get("usage") or {}).get("completion_tokens_details") or {}).get("reasoning_tokens") == 0,
            "no_reasoning_text": not any(msg.get(k) for k in ("reasoning", "reasoning_content", "reasoning_details")),
            "guess_first": next(iter(json.loads(msg["content"]))) == "guess",
            "guess_matches": json.loads(msg["content"])["guess"] == dec["guess"],
            "model": reply.get("model_returned") == KIMI,
            "no_downgrades": not reply.get("downgrades"),
        }
        for k, v in ok.items():
            if not v:
                problems[k] += 1
        g = ans["grade"]
        if g.get("method") == "evaluator":
            ev = load(study / g["receipt"])
            ev_score = json.loads(ev["reply"]["text"])["score"] if isinstance(ev.get("reply"), dict) and ev["reply"].get("text") else None
            if ev_score is not None and float(ev_score) != float(g["score"]):
                problems["grade_receipt_mismatch"] += 1
        rows.append({"id": qid, "family": c["family"], "target": c["target"], "vocabulary": c["vocabulary"],
                     "score": float(g["score"]), "method": g["method"], "guess": dec["guess"],
                     "history_mean": c["history_mean"], "history_readers": c["history_readers"],
                     "eligible_clues": c["eligible_clues"], "writer": c["writer"], "writer_effort": c["writer_effort"],
                     "prompt_sha256": c["prompt_sha256"], "clue_sha256": c["clue_sha256"], "encoding_index": c["encoding_index"]})
    scores = np.array([r["score"] for r in rows])
    counts = {"n": len(rows), "full": int((scores == 3).sum()), "partial": int(((scores > 0) & (scores < 3)).sum()),
              "zero": int((scores == 0).sum()), "mean": float(scores.mean()), "grades": dict(Counter(map(str, scores))),
              "methods": dict(Counter(r["method"] for r in rows)),
              "history_mean_counts": dict(Counter(map(str, (r["history_mean"] for r in rows)))),
              "vocabularies": dict(Counter(r["vocabulary"] for r in rows)),
              "strings_full": sum(r["score"] == 3 for r in rows if r["id"].startswith("H")),
              "named": {q: next(r["score"] for r in rows if r["id"] == q) for q in ("B1", "B2", "A3", "C2", "D1", "E5", "H2", "F2", "H1", "H3")
                        if any(r["id"] == q for r in rows)},
              "receipt_problems": dict(problems)}

    # ---- re-derive the selection from the frozen dashboard build (independent code, same stated rule)
    d = load(repo / "site/review/data.json")
    enc = [dict(zip(d["encodings"]["cols"], r)) for r in d["encodings"]["rows"]]
    games = [dict(zip(d["games"]["cols"], r)) for r in d["games"]["rows"]]
    src, models, vers, outs = d["facts"]["sources"], d["models"], d["versions"], d["outcomes"]
    votes = defaultdict(lambda: defaultdict(list))
    for gi, g in enumerate(games):
        e = enc[g["e"]]
        if not (src[e["src"]]["final"] and src[g["src"]]["final"]):
            continue
        if vers[e["ver"]]["id"] not in ("person-do-thing", "thing-do-thing") or e["fail"]:
            continue
        if outs[g["out"]] != "played" or g["score"] is None:
            continue
        rid = models[g["m"]]["id"]
        if rid == KIMI or g["m"] == e["m"]:
            continue
        votes[g["e"]][rid].append(g["score"])
    best = {}
    perfect = Counter()
    eligible = Counter()
    for ei, rd in votes.items():
        if len(rd) < 2:
            continue
        means = [Fraction(sum(Fraction(s) for s in v), len(v)) for v in rd.values()]
        key = (sum(means) / len(means), len(rd), sum(len(v) for v in rd.values()), ei if a.break_tiebreak else -ei)
        q = d["questions"][enc[ei]["q"]]["id"]
        eligible[q] += 1
        perfect[q] += key[0] == 3
        if q not in best or key > best[q][0]:
            best[q] = (key, ei)
    sel_check = {"targets": len(best),
                 "same_encoding_index": sum(best[r["id"]][1] == r["encoding_index"] for r in rows),
                 "same_peer_mean": sum(float(best[r["id"]][0][0]) == r["history_mean"] for r in rows),
                 "same_eligible_count": sum(eligible[r["id"]] == r["eligible_clues"] for r in rows),
                 "eligible_clues_total": sum(eligible.values()),
                 "targets_with_at_least_one_perfect_clue": sum(perfect[q] > 0 for q in best),
                 "perfect_clues_per_target": dict(perfect)}

    # ---- historical Kimi reads with an identical prompt, across every run folder
    want = {r["prompt_sha256"]: r["id"] for r in rows}
    matches = []
    for run in sorted(p for p in (repo / "runs").iterdir() if p.is_dir()):
        f = run / "decodings.jsonl"
        if not f.exists():
            continue
        dec_rows = {}
        with f.open() as fh:
            for line in fh:
                x = json.loads(line)
                if x.get("error") is None and (x.get("decoder") or {}).get("model") == KIMI and x.get("prompt_sha256") in want:
                    dec_rows[x["game_id"]] = x
        if not dec_rows:
            continue
        ev = {}
        with (run / "evaluations.jsonl").open() as fh:
            for line in fh:
                x = json.loads(line)
                if x.get("error") is None and x["game_id"] in dec_rows:
                    ev[x["game_id"]] = x
        for gid, x in dec_rows.items():
            matches.append({"run": run.name, "target": want[x["prompt_sha256"]], "effort": x["decoder"]["effort"],
                            "provider": x.get("provider"), "cap": x.get("max_tokens"),
                            "reasoning_tokens": (x.get("usage") or {}).get("reasoning_tokens"),
                            "response_id_sha256": sha((x.get("response_id") or "").encode()),
                            "score": (ev.get(gid) or {}).get("score"), "guess": x.get("guess")})
    # derived folders (combined/lowgrid/highgrid) repeat source rows: dedupe by response id
    uniq = {}
    for m in matches:
        uniq.setdefault(m["response_id_sha256"], m)

    # ---- correlations with this audit's own refit
    refit = json.loads(a.refit.read_bytes())
    ql, qh, qk = refit["low"]["question_elo"], refit["high"]["question_elo"], refit["kimi_refit"]["question_elo"]
    x = np.array([ql[r["id"]] for r in rows])
    xh = np.array([qh[r["id"]] for r in rows])
    xk = np.array([qk[r["id"]] for r in rows])
    fam = [r["family"] for r in rows]
    xw, yw = x.copy(), scores.copy()
    for f in set(fam):
        k = np.array([v == f for v in fam])
        xw[k] -= x[k].mean()
        yw[k] -= scores[k].mean()
    corr = {"low": {"pearson": float(pearsonr(x, scores)[0]), "spearman": float(spearmanr(x, scores)[0])},
            "high": {"pearson": float(pearsonr(xh, scores)[0]), "spearman": float(spearmanr(xh, scores)[0])},
            "within_family_pearson": float(np.corrcoef(xw, yw)[0, 1]),
            "kimi_excluded": {"pearson": float(pearsonr(xk, scores)[0]), "spearman": float(spearmanr(xk, scores)[0])},
            "families": dict(Counter(fam))}
    # permutation p-values for the two headline coefficients (exchangeable targets) — Level-3 sanity
    rng = np.random.default_rng(20261130)
    perm = np.array([pearsonr(x, rng.permutation(scores))[0] for _ in range(20000)])
    corr["low"]["perm_p_two_sided"] = float((1 + (np.abs(perm) >= abs(corr["low"]["pearson"])).sum()) / 20001)

    out = {"counts": counts, "selection_rederived": sel_check, "selection_text": plan["selection"],
           "historical_identical_prompt_reads": sorted(uniq.values(), key=lambda m: m["target"]),
           "historical_rows_before_dedupe": len(matches), "correlations": corr, "rows": rows,
           "source_sha256": {k: v for k, v in hashes.items() if "/receipts/" not in k and "/answers/" not in k},
           "receipts_and_answers_sha256_digest": sha("".join(f"{k}:{v}\n" for k, v in sorted(hashes.items())
                                                             if "/receipts/" in k or "/answers/" in k).encode())}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k not in ("rows", "source_sha256")}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
