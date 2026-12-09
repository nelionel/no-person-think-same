"""Rebuild the main archive (the 46 source runs of the released review) from the raw run logs.

Usage:  python3 -B scripts/build_games.py --repo ~/UniversalSemanticTunneling

"Main archive" = the source runs listed in site/review/data.json -> facts.sources (46 runs),
with each source's recorded exclusions (pilot: family H and 12 questions dropped).
For every planned game of those runs the settled rows (newest error-free row per key,
file order) of encodings/decodings/evaluations.jsonl are joined and the outcome is
computed with the harness's own rule (pst/export.outcome_of).

Writes (outside the checkout):
  _work/games.jsonl.gz      one row per release game, with guess, grade, method, prompt hashes, texts
  data/source_sha256.csv    sha256 of every source file read
  data/archive_counts.json  the counts used for checks 1 and 8, and the cross-check against the dashboard
"""
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path

from common import (DATA, WORK, args_with_repo, fail_reason_of, jsonlines, lab, load_questions,
                    normalise, outcome_of, settled, sha256_file, sha256_text)


def main():
    a = args_with_repo(__doc__).parse_args()
    repo = a.repo.expanduser().resolve()
    WORK.mkdir(parents=True, exist_ok=True)
    DATA.mkdir(parents=True, exist_ok=True)
    shas = []
    dash_path = repo / "site/review/data.json"
    shas.append(("site/review/data.json", sha256_file(dash_path)))
    dash = json.loads(dash_path.read_bytes())
    sources = dash["facts"]["sources"]
    qs = load_questions(repo)
    for f in ("questions/rubric_v0.jsonl", "questions/proposed_v0.md", "evals/evaluator_prompt_v0.txt",
              "evals/prompt_parts_v0.json", "pst/score.py"):
        shas.append((f, sha256_file(repo / f)))

    rows_out = []
    per_run = {}
    for s in sources:
        run = s["run"]
        d = repo / "runs" / run
        dropped_family = set(s.get("dropped") or "")
        dropped_q = set(s.get("dropped_questions") or [])
        files = {}
        for name in ("plan.jsonl", "encodings.jsonl", "decodings.jsonl", "evaluations.jsonl", "games.csv"):
            if (d / name).exists():
                files[name] = sha256_file(d / name)
                shas.append((f"runs/{run}/{name}", files[name]))
        plan = list(jsonlines(d / "plan.jsonl"))
        enc = settled(d / "encodings.jsonl", "encoding_id")
        dec = settled(d / "decodings.jsonl", "game_id")
        ev = settled(d / "evaluations.jsonl", "game_id")
        # every evaluator attempt that did not settle (error not null): judge refusals / failures
        unsettled_eval = Counter()
        for row in jsonlines(d / "evaluations.jsonl"):
            if row.get("error") is not None:
                unsettled_eval[(row.get("fail_reason") or "error", str(row.get("finish_reason")))] += 1
        c = Counter()
        for pl in plan:
            qid = pl["question_id"]
            if qid[0] in dropped_family or qid in dropped_q:
                c["excluded_by_release_filter"] += 1
                continue
            e, dd, j = enc.get(pl["encoding_id"]), dec.get(pl["game_id"]), ev.get(pl["game_id"])
            out = outcome_of(e, dd, j)
            c["assigned"] += 1
            c[out] += 1
            q = qs[qid]
            clean = ((e or {}).get("clean") or {}).get("text")
            r = {
                "run": run, "game_id": pl["game_id"], "encoding_id": pl["encoding_id"], "version": pl["version"],
                "qid": qid, "kind": q["kind"], "family": q["family"], "secret": q["secret"],
                "enc_model": pl["encoder"]["model"], "enc_effort": pl["encoder"]["effort"],
                "dec_model": pl["decoder"]["model"], "dec_effort": pl["decoder"]["effort"],
                "enc_lab": lab(pl["encoder"]["model"]), "dec_lab": lab(pl["decoder"]["model"]),
                "outcome": out,
                "enc_fail": fail_reason_of(e) if e else None,
                "dec_fail": fail_reason_of(dd) if dd else None,
                "enc_row": (e or {}).get("row_id"), "dec_row": (dd or {}).get("row_id"),
                "enc_prompt": (e or {}).get("prompt_sha256"), "dec_prompt": (dd or {}).get("prompt_sha256"),
                "clean": clean,
                "clean_words": ((e or {}).get("clean") or {}).get("words"),
                "clean_struck": ((e or {}).get("clean") or {}).get("struck"),
                "dec_guess": (dd or {}).get("guess"),
                "reasoning": (dd or {}).get("reasoning"),
                "dec_refusal_text": (dd or {}).get("refusal"),
                "dec_finish": (dd or {}).get("finish_reason"),
                "enc_finish": (e or {}).get("finish_reason"),
                "dec_provider": (dd or {}).get("provider"),
                "eval_row": (j or {}).get("row_id"),
                "method": (j or {}).get("method"),
                "score": (j or {}).get("score"),
                "score_raw": (j or {}).get("score_raw"),
                "why": (j or {}).get("why"),
                "eval_guess": (j or {}).get("guess"),
                "eval_prompt": (j or {}).get("prompt_sha256"),
                "eval_max_tokens": (j or {}).get("max_tokens"),
                "evaluator": (j or {}).get("evaluator"),
                "eval_provider": (j or {}).get("provider"),
                "eval_reasoning_tokens": ((j or {}).get("usage") or {}).get("reasoning_tokens"),
                "eval_completion_tokens": ((j or {}).get("usage") or {}).get("completion_tokens"),
                "eval_calls": (j or {}).get("calls"),
                "eval_finish": (j or {}).get("finish_reason"),
                "eval_harness": (j or {}).get("harness_version"),
                "eval_ts": (j or {}).get("ts"),
                "eval_first_try": bool((j or {}).get("first_try")),
                "cause": (j or {}).get("cause"),
            }
            r["norm_guess"] = normalise(r["dec_guess"]) if isinstance(r["dec_guess"], str) else None
            rows_out.append(r)
        per_run[run] = {"dashboard_games": s["games"], **dict(c),
                        "unsettled_evaluator_rows": {f"{k[0]}|{k[1]}": v for k, v in unsettled_eval.items()},
                        "files_sha256": files}
    with gzip.open(WORK / "games.jsonl.gz", "wt", encoding="utf-8") as f:
        for r in rows_out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # ---- cross-check against the released dashboard, game by game (multiset of signatures) ----
    models = [m["id"] for m in dash["models"]]
    versions = [v["id"] for v in dash["versions"]]
    qids = [q["id"] for q in dash["questions"]]
    levels = dash["levels"]
    outcomes = dash["outcomes"]
    runs = [x["run"] for x in sources]
    ecols, gcols = dash["encodings"]["cols"], dash["games"]["cols"]
    erows = [dict(zip(ecols, r)) for r in dash["encodings"]["rows"]]
    dash_sig = Counter()
    for g in dash["games"]["rows"]:
        g = dict(zip(gcols, g))
        e = erows[g["e"]]
        dash_sig[(runs[g["src"]], qids[e["q"]], versions[e["ver"]], models[e["m"]], levels[e["lv"]],
                  models[g["m"]], levels[g["lv"]], outcomes[g["out"]],
                  g["score"] if outcomes[g["out"]] == "played" else None, g.get("guess"))] += 1
    raw_sig = Counter()
    for r in rows_out:
        raw_sig[(r["run"], r["qid"], r["version"], r["enc_model"], r["enc_effort"], r["dec_model"], r["dec_effort"],
                 r["outcome"], r["score"] if r["outcome"] == "played" else None,
                 r["dec_guess"] if r["outcome"] == "played" else None)] += 1
    # dashboard stores guess for non-played too; compare on played games' guesses only
    dash_sig2 = Counter()
    for k, n in dash_sig.items():
        k2 = k[:9] + ((k[9] if k[7] == "played" else None),)
        dash_sig2[k2] += n
    only_raw = raw_sig - dash_sig2
    only_dash = dash_sig2 - raw_sig

    played = [r for r in rows_out if r["outcome"] == "played"]
    counts = {
        "definition": "46 source runs of site/review/data.json facts.sources, with each source's recorded exclusions",
        "assigned": len(rows_out),
        "outcomes": dict(Counter(r["outcome"] for r in rows_out)),
        "played_methods": dict(Counter(r["method"] for r in played)),
        "dashboard_facts": {k: dash["facts"][k] for k in ("games", "played", "explanations", "models", "questions")},
        "distinct_encodings": len({(r["run"], r["encoding_id"]) for r in rows_out}),
        "game_level_match": {"raw_signatures_not_in_dashboard": sum(only_raw.values()),
                             "dashboard_signatures_not_in_raw": sum(only_dash.values()),
                             "examples_raw_only": [list(k) for k in list(only_raw)[:5]],
                             "examples_dash_only": [list(k) for k in list(only_dash)[:5]]},
        "per_run": per_run,
    }
    (DATA / "archive_counts.json").write_text(json.dumps(counts, indent=1, ensure_ascii=False) + "\n")
    with (DATA / "source_sha256.csv").open("w", encoding="utf-8") as f:
        f.write("path,sha256\n")
        for p, h in sorted(set(shas)):
            f.write(f"{p},{h}\n")
    print(json.dumps({k: v for k, v in counts.items() if k != "per_run"}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
