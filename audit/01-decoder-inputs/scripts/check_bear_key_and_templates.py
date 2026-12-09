#!/usr/bin/env python3
"""A1 audit, part 5: the keyed Bear-Eat-Fish v0 prompts, and examples inside templates and frames.

    python3 -B audit/01-decoder-inputs/scripts/check_bear_key_and_templates.py --repo ~/UniversalSemanticTunneling

(j) Every prompt file in runs/*/prompts and every decoder / encoder prompt in results/ is searched for the
translation-table markers ("stands for", "same table", "<word> = <word>" pairs). Games, decoder calls, encoder calls,
scored readings and full-credit grades of version "bear-eat-fish" (v0) are counted from each run's own logs.
(e) The templates (every committed version of evals/*_prompt_v0.txt and evals/prompt_parts_v0.json, the uncommitted
working-tree files, evals/encoder_entry_rules_v1.txt and the length-rule files) and every decoder / encoder frame
written by scan_runs.py / scan_results.py are searched for every target, alias and rubric example (all scores) of every
question, the worked example W0 (Desert) and the Sahara.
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
PAIR = re.compile(r"\b[a-z]+ = [a-z]+\b")


def key_markers(text):
    return {"stands_for": "stands for" in text, "same_table": "same table" in text,
            "pairs": len(PAIR.findall(text))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--data", default=str(HERE.parent / "data"))
    ap.add_argument("--runs-dir", default=None)
    ap.add_argument("--results-dir", default=None)
    args = ap.parse_args()
    repo = Path(args.repo).expanduser().resolve()
    data = Path(args.data)
    runs_override = Path(args.runs_dir).resolve() if args.runs_dir else None
    results_root = Path(args.results_dir).resolve() if args.results_dir else repo / "results"
    out = {}

    # ---------------- (j) Bear v0
    dec_calls = list(csv.DictReader(open(data / "runs_decoder_calls.csv", encoding="utf-8")))
    enc_calls = list(csv.DictReader(open(data / "runs_encoder_calls.csv", encoding="utf-8")))
    ver_of = {}
    for r in dec_calls:
        ver_of[(r["run"], r["prompt_sha256"])] = (r["version"], "decoder")
    for r in enc_calls:
        ver_of[(r["run"], r["prompt_sha256"])] = (r["version"], "encoder")
    key_hits = collections.Counter()
    example_text = None
    runs = runs_override or repo / "runs"
    for d in sorted(runs.iterdir()):
        pdir = d / "prompts"
        if not pdir.is_dir():
            continue
        for p in pdir.glob("*.txt"):
            t = p.read_text(encoding="utf-8")
            m = key_markers(t)
            ver, role = ver_of.get((d.name, p.stem), ("?", "judge-or-unused" if "You are scoring" in t else "?"))
            if ver == "?" and d.name == "smoke-models-20261116":
                # replayed / smoke prompts: classify by content
                role = "decoder" if L.EXPL_MARK in t else ("encoder" if "You are given a SECRET" in t else role)
                ver = "bear-eat-fish" if "Bear-Eat-Fish" in t else ver
            keyed = m["stands_for"] or m["same_table"] or m["pairs"] >= 5
            key_hits[(ver, role, keyed)] += 1
            if keyed and example_text is None and role == "decoder":
                i = t.find("   In this game each word stands for")
                example_text = t[i:t.find("\nSo the explanation", i)]
    out["runs_prompt_files_by_version_role_keyed"] = {f"{k[0]}|{k[1]}|keyed={k[2]}": v for k, v in sorted(key_hits.items())}
    out["key_text_as_sent"] = example_text
    res_hits = collections.Counter()
    for p in results_root.rglob("*.txt"):
        if any(x in ("__pycache__", ".runtime") for x in p.parts) or p.stat().st_size > 3_000_000:
            continue
        t = p.read_text(encoding="utf-8", errors="replace")
        if not (L.EXPL_MARK in t or "You are given a SECRET" in t):
            continue
        m = key_markers(t)
        keyed = m["stands_for"] or m["same_table"] or m["pairs"] >= 5
        res_hits[(p.relative_to(results_root).parts[0], keyed)] += 1
    out["results_player_prompts_keyed"] = {f"{k[0]}|keyed={k[1]}": v for k, v in sorted(res_hits.items())}

    # games and outcomes of bear v0 per run (primary runs only)
    per_run = {}
    for d in sorted(runs.iterdir()):
        if (d / "DERIVED").exists() or not (d / "plan.jsonl").exists():
            continue
        plan = [json.loads(l) for l in open(d / "plan.jsonl")]
        games = [p for p in plan if p["version"] == "bear-eat-fish"]
        if not games:
            continue
        evs = {}
        for l in open(d / "evaluations.jsonl"):
            e = json.loads(l)
            if e.get("version") == "bear-eat-fish" and e.get("error") is None:
                if e["game_id"] not in evs or (e.get("ts") or "") >= (evs[e["game_id"]].get("ts") or ""):
                    evs[e["game_id"]] = e
        scored = [e for e in evs.values() if e.get("method") in ("exact", "exact_loose", "evaluator") and e.get("score") is not None]
        dec = [r for r in dec_calls if r["run"] == d.name and r["version"] == "bear-eat-fish"]
        enc = [r for r in enc_calls if r["run"] == d.name and r["version"] == "bear-eat-fish"]
        per_run[d.name] = {"games": len(games), "decoder_calls": len(dec), "encoder_calls": len(enc),
                           "settled_evaluations": len(evs), "scored": len(scored),
                           "full_credit": sum(1 for e in scored if e["score"] == 3.0),
                           "plan_sha256": L.sha256_file(d / "plan.jsonl"), "evaluations_sha256": L.sha256_file(d / "evaluations.jsonl")}
    out["bear_v0_per_run"] = per_run

    # ---------------- (e) templates and frames vs every target / alias / anchor
    rub = [L.git_show(repo, "55e53bd8", "questions/rubric_v0.jsonl"), L.git_show(repo, "a33959dc", "questions/rubric_v0.jsonl")]
    qs = L.load_benchmark_questions(repo, rub)
    phrases = []
    for qid, q in qs.items():
        phrases.append((qid, "secret", q["secret"]))
        if q.get("twin"):
            phrases.append((qid, "twin", q["twin"]))
        for score, exs in (q.get("anchors") or {}).items():
            for e in exs:
                phrases.append((qid, f"anchor{score}", e))
    for extra in ("Sahara", "desert"):
        phrases.append(("extra", "word", extra))
    template_texts = {}
    for path in ["evals/decoder_prompt_v0.txt", "evals/encoder_prompt_v0.txt", "evals/evaluator_prompt_v0.txt", "evals/prompt_parts_v0.json"]:
        revs = L.git(repo, "log", "--all", "--format=%H", "--", path).decode().split()
        for rv in revs:
            try:
                b = L.git_show(repo, rv, path)
            except Exception:
                continue
            template_texts.setdefault(L.sha256_bytes(b), (f"{path}@{rv[:8]}", b.decode("utf-8")))
        wt = repo / path
        if wt.exists():
            template_texts.setdefault(L.sha256_file(wt), (f"{path}@working-tree", wt.read_text(encoding="utf-8")))
    for p in sorted((repo / "evals").glob("encoder_*_v*.txt")):
        template_texts.setdefault(L.sha256_file(p), (str(p.relative_to(repo)) + "@working-tree", p.read_text(encoding="utf-8")))
    tmpl_hits = {}
    for sha, (name, text) in template_texts.items():
        # strip the notes section (not sent) and placeholders
        body = text.split("\n---\nTemplate notes")[0]
        h = L.norm(re.sub(r"\{[a-z_]+\}", " ", body))
        hits = sorted({f"{qid}:{kind}:{ph}" for qid, kind, ph in phrases if len(L.norm(ph).strip()) >= 3 and L.phrase_in(ph, h)})
        tmpl_hits[name] = {"sha256": sha, "hits": hits}
    out["template_hits"] = tmpl_hits
    frame_hits = {}
    for fname in ("decoder_frames_runs.jsonl", "encoder_frames_runs.jsonl", "results_frames.jsonl"):
        p = data / fname
        if not p.exists():
            continue
        for line in open(p, encoding="utf-8"):
            fr = json.loads(line)
            kind = fr.get("kind") or ("decoder" if fname.startswith("decoder") else "encoder")
            if kind == "judge":
                continue
            body = fr["text"].replace("{SECRET}", " ").replace("{VOCAB}", " ").replace("{HINT}", " ").replace("{RULE}", " ")
            h = L.norm(body)
            hits = sorted({f"{qid}:{k}:{ph}" for qid, k, ph in phrases if len(L.norm(ph).strip()) >= 3 and L.phrase_in(ph, h)})
            frame_hits[f"{fname}:{kind}:{fr['frame_sha256'][:12]}"] = hits
    out["frame_hits"] = {k: v for k, v in frame_hits.items()}
    out["frames_checked"] = len(frame_hits)
    out["frames_with_any_hit"] = sum(1 for v in frame_hits.values() if v)
    with open(data / "bear_key_and_templates.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1)[:9000])


if __name__ == "__main__":
    main()
