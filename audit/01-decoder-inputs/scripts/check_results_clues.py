#!/usr/bin/env python3
"""A1 audit, part 3: is every clue a results/ decoder received exactly the cleaned (and, where masked, re-cleaned)
writer output?

    python3 -B audit/01-decoder-inputs/scripts/check_results_clues.py --repo ~/UniversalSemanticTunneling

For every decode record in results/ (a JSON dict with role "decode"/"decoder" and a prompt_sha256 whose file is a
decoder prompt), the clue is the text after the last "\nEXPLANATION: " of that prompt. The expected clue is rebuilt
from the writer's raw explanation:
  * writer found by writer_response_id (any study's encode record, original-short-encodings.json, runs/ encodings
    rows named by carbon-masking design.json) or by clue_id / writer_job;
  * vocabulary = the record's word_list (games/<id>.json); withheld words (withheld_words, withheld_word_types,
    removed) are taken out of the vocabulary and the committed pst/clean.py is rerun, as the study protocols state;
    gen-z-v2 uses the entry cleaner of the working-tree pst/clean.py (the only cleaner that knows entries).
Neon plans (raw + masks[].removed) and the Kimi plan (cases[].raw) are rebuilt the same way.
It also checks decoder_input_sha256 against the clue and each writer record's stored clean text against a fresh clean.
Letter-masked prompts (carbon-masking letters/, withdrawn) are only counted.
"""
import argparse
import collections
import csv
import json
import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a1lib as L  # noqa: E402

HERE = Path(__file__).resolve().parent
SKIP = {"__pycache__", ".runtime"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", default=str(HERE.parent / "data"))
    ap.add_argument("--results-dir", default=None, help="check this folder instead of <repo>/results (negative controls)")
    args = ap.parse_args()
    repo = Path(args.repo).expanduser().resolve()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    res = Path(args.results_dir).resolve() if args.results_dir else repo / "results"
    clean = L.load_committed_clean(repo)["clean"]
    wt = L.load_working_tree_clean(repo)
    games = L.load_games(repo)

    def recl(raw, word_list, withheld=()):
        g = games[word_list]
        vocab = [w for w in L.game_words(g) if w not in set(withheld or ())]
        if g.get("word_units") == "vocabulary-entries":
            return wt["_clean_entries"](raw, set(vocab))
        return clean(raw, vocab)

    # prompt store per study
    prompt_text = {}
    for p in res.rglob("*.txt"):
        if any(x in SKIP for x in p.parts) or p.stat().st_size > 3_000_000:
            continue
        t = p.read_text(encoding="utf-8", errors="replace")
        if L.EXPL_MARK in t:
            prompt_text[L.sha256_text(t)] = t

    writers_by_resp, writers_by_id, decs = {}, {}, []
    plans = {}
    for p in res.rglob("*.json"):
        if any(x in SKIP for x in p.parts) or p.stat().st_size > 50_000_000:
            continue
        study = p.relative_to(res).parts[0]
        rel = str(p.relative_to(res))
        try:
            o = json.loads(p.read_bytes())
        except Exception:
            continue
        if p.name == "plan.json":
            plans[rel] = o

        def walk(x):
            if isinstance(x, dict):
                role = x.get("role") or x.get("stage")
                if role is None and study == "carbon-masking-2026-11-18" and x.get("question") and x.get("id") \
                        and isinstance(x.get("prompt_sha256"), str) and ("crossing/" in rel or "letters/" in rel):
                    role = "decode"   # crossing/ and letters/ job and mask records carry no role field
                if role == "encode" and isinstance(x.get("explanation"), str) and x.get("word_list"):
                    rec = {"study": study, "file": rel, "id": x.get("id"), "raw": x["explanation"],
                           "clean": (x.get("clean") or {}), "word_list": x["word_list"], "response_id": x.get("response_id"),
                           "model": x.get("model"), "effort": x.get("effort")}
                    if x.get("response_id"):
                        writers_by_resp.setdefault(x["response_id"], rec)
                    if x.get("id"):
                        writers_by_id.setdefault((study, x["id"]), rec)
                if role in ("decode", "decoder") and isinstance(x.get("prompt_sha256"), str):
                    decs.append({"study": study, "file": rel, "id": x.get("id"), "prompt_sha256": x["prompt_sha256"],
                                 "writer_response_id": x.get("writer_response_id"),
                                 "clue_id": x.get("clue_id") or x.get("writer_job"), "word_list": x.get("word_list"),
                                 "withheld": x.get("withheld_words") or x.get("withheld_word_types") or x.get("removed") or [],
                                 "has_withheld_field": any(k in x for k in ("withheld_words", "withheld_word_types", "removed")),
                                 "decoder_input_sha256": x.get("decoder_input_sha256"), "question": x.get("question"),
                                 "masked_units": x.get("masked_units"), "model": x.get("model"), "effort": x.get("effort")})
                for v in x.values():
                    walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
        walk(o)
        if rel.endswith("original-short-encodings.json"):
            for r in o.get("records", []):
                if r.get("explanation") or r.get("raw"):
                    rec = {"study": study, "file": rel, "id": r.get("id"), "raw": r.get("explanation") or r.get("raw"),
                           "clean": r.get("clean") or {}, "word_list": o.get("word_list") or "person-do-thing",
                           "response_id": r.get("writer_response_id"), "model": r.get("writer"), "effort": r.get("writer_effort")}
                    writers_by_resp.setdefault(rec["response_id"], rec)
                    writers_by_id.setdefault(("short-encodings-2026-11-18", r.get("id")), rec)

    # carbon-masking: originals from runs/
    cm_orig = {}
    for sub in ("crossing", "letters"):
        dp = res / "carbon-masking-2026-11-18" / sub / "design.json"
        if dp.exists():
            d = json.loads(dp.read_bytes())
            for qid, c in d.get("clues", {}).items():
                rows = [json.loads(l) for l in open(repo / "runs" / c["source_run"] / "encodings.jsonl") if c["row_id"] in l]
                row = next(r for r in rows if r["row_id"] == c["row_id"] and r["encoding_id"] == c["encoding_id"])
                cm_orig[qid] = {"raw": row["explanation"], "clean": row["clean"], "word_list": c["word_list"],
                                "file": f"runs/{c['source_run']}/encodings.jsonl#{c['row_id']}",
                                "model": row["encoder"]["model"], "effort": row["encoder"]["effort"]}

    rows_out = []
    counters = collections.Counter()
    seen = set()
    for d in decs:
        key = (d["study"], d["id"], d["prompt_sha256"])
        if key in seen:
            continue
        seen.add(key)
        t = prompt_text.get(d["prompt_sha256"])
        r = {"study": d["study"], "id": d["id"], "prompt_sha256": d["prompt_sha256"], "record_file": d["file"]}
        if t is None:
            r["status"] = "prompt file not found"
            counters["prompt not found"] += 1
            rows_out.append(r)
            continue
        clue = t.rsplit(L.EXPL_MARK, 1)[1]
        if ":---:" in clue:
            r["status"] = "letter-masked (not rebuilt)"
            counters["letter-masked"] += 1
            rows_out.append(r)
            continue
        if d.get("decoder_input_sha256"):
            r["decoder_input_sha256_ok"] = L.sha256_text(clue) == d["decoder_input_sha256"]
            counters["input sha ok" if r["decoder_input_sha256_ok"] else "input sha MISMATCH"] += 1
        w = None
        if d.get("writer_response_id"):
            w = writers_by_resp.get(d["writer_response_id"])
        if w is None and d.get("clue_id"):
            w = writers_by_id.get((d["study"], d["clue_id"])) or next(
                (v for (s, i), v in writers_by_id.items() if i == d["clue_id"]), None)
        if w is None and d["study"] == "carbon-masking-2026-11-18" and d.get("question") in cm_orig:
            w = dict(cm_orig[d["question"]], study="runs", id=d["question"])
        if w is None:
            r["status"] = "writer not found"
            counters["writer not found"] += 1
            rows_out.append(r)
            continue
        wl = d.get("word_list") or w["word_list"]
        exp = recl(w["raw"], wl, d["withheld"])
        r["writer_file"] = w["file"]
        r["word_list"] = wl
        r["writer_model"], r["writer_effort"] = w.get("model"), w.get("effort")
        r["decoder_model"], r["decoder_effort"] = d.get("model"), d.get("effort")
        r["withheld_n"] = len(d["withheld"])
        r["clue_equals_rebuilt"] = exp["text"] == clue
        stored = (w.get("clean") or {}).get("text")
        full = recl(w["raw"], wl)
        r["writer_clean_equals_fresh_clean"] = (stored == full["text"]) if stored is not None else None
        if not d["withheld"]:
            r["clue_equals_writer_clean"] = (clue == stored) if stored is not None else None
        tc = L.clue_token_check(clue, L.game_words(games[wl]), entries_mode=games[wl].get("word_units") == "vocabulary-entries")
        r["offlist"] = len(tc["offlist"])
        r["blanks"] = tc["blanks"]
        r["struck_fresh"] = full.get("struck")
        if r["clue_equals_rebuilt"]:
            counters["clue == rebuilt"] += 1
        else:
            counters["clue != rebuilt"] += 1
            r["first_difference"] = next((f"{i}: {a!r} vs {b!r}" for i, (a, b) in enumerate(zip(clue.split(), exp["text"].split())) if a != b),
                                         f"lengths {len(clue.split())} vs {len(exp['text'].split())}")
        if r["writer_clean_equals_fresh_clean"] is False:
            counters["writer clean != fresh clean"] += 1
        r["status"] = "checked"
        rows_out.append(r)

    # Neon plans and Kimi plan
    for rel, pl in plans.items():
        if not isinstance(pl, dict):
            continue
        study = rel.split("/")[0]
        if pl.get("masks") and pl.get("raw"):
            wl = pl.get("vocabulary") or "person-do-thing"
            for m in pl["masks"]:
                exp = recl(pl["raw"], wl, m.get("removed") or [])
                t = prompt_text.get(m.get("prompt_sha256"))
                clue = t.rsplit(L.EXPL_MARK, 1)[1] if t else None
                ok_text = exp["text"] == m.get("text")
                ok_prompt = clue == m.get("text")
                counters["neon mask rebuilt == mask text" if ok_text else "neon mask rebuilt != mask text"] += 1
                counters["neon prompt clue == mask text" if ok_prompt else "neon prompt clue != mask text"] += 1
                rows_out.append({"study": study, "id": m.get("id"), "prompt_sha256": m.get("prompt_sha256"), "record_file": rel,
                                 "writer_file": f"{rel}#raw", "word_list": wl, "withheld_n": len(m.get("removed") or []),
                                 "writer_model": pl.get("writer") or pl.get("writer_label"), "writer_effort": pl.get("writer_effort"),
                                 "decoder_model": pl.get("model"), "decoder_effort": pl.get("effort"),
                                 "clue_equals_rebuilt": ok_text and ok_prompt, "status": "checked (neon plan)",
                                 "offlist": len(L.clue_token_check(clue or "", L.game_words(games[wl]))["offlist"]),
                                 "blanks": (clue or "").count("___")})
        if pl.get("cases"):
            for c in pl["cases"]:
                wl = c.get("vocabulary")
                exp = recl(c["raw"], wl)
                clue = c["prompt"].rsplit(L.EXPL_MARK, 1)[1]
                ok = exp["text"] == c["clean"] == clue
                counters["kimi clue == rebuilt" if ok else "kimi clue != rebuilt"] += 1
                rows_out.append({"study": study, "id": c["id"], "prompt_sha256": L.sha256_text(c["prompt"]), "record_file": rel,
                                 "writer_file": f"{rel}#cases/{c['id']}/raw", "word_list": wl, "withheld_n": 0,
                                 "writer_model": c.get("writer"), "writer_effort": c.get("writer_effort"),
                                 "decoder_model": pl.get("decoder"), "decoder_effort": pl.get("effort"),
                                 "clue_equals_rebuilt": ok, "status": "checked (kimi plan)",
                                 "offlist": len(L.clue_token_check(clue, L.game_words(games[wl]))["offlist"]),
                                 "blanks": clue.count("___"), "source_run": c.get("source_run")})

    fields = []
    for r in rows_out:
        for k in r:
            if k not in fields:
                fields.append(k)
    with open(out / "results_clue_provenance.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows_out:
            w.writerow(r)
    by_study = collections.defaultdict(collections.Counter)
    for r in rows_out:
        by_study[r["study"]][r.get("status")] += 1
        if r.get("clue_equals_rebuilt") is True:
            by_study[r["study"]]["rebuilt OK"] += 1
        elif r.get("clue_equals_rebuilt") is False:
            by_study[r["study"]]["rebuilt MISMATCH"] += 1
        if r.get("offlist"):
            by_study[r["study"]]["offlist>0"] += 1
    pairs = collections.defaultdict(collections.Counter)
    for r in rows_out:
        wm, dm = r.get("writer_model"), r.get("decoder_model")
        if not dm:
            continue
        if not wm or "/" not in str(wm):
            cat = "writer not a model (" + str(wm) + ")"
        elif wm == dm:
            cat = "same model"
        elif L.lab_of(wm) == L.lab_of(dm):
            cat = "same developer, other model"
        else:
            cat = "different developers"
        r["pair_category"] = cat
        pairs[r["study"]][cat] += 1
    summary = {"counters": dict(counters), "by_study": {k: dict(v) for k, v in by_study.items()},
               "writer_decoder_pairs": {k: dict(v) for k, v in pairs.items()},
               "mismatch_examples": [r for r in rows_out if r.get("clue_equals_rebuilt") is False][:20],
               "writer_not_found_examples": [r for r in rows_out if r.get("status") == "writer not found"][:20]}
    with open(out / "results_clue_provenance_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1, default=str)
    print(json.dumps(summary, indent=1, default=str)[:8000])


if __name__ == "__main__":
    main()
