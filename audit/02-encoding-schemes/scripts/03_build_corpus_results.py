#!/usr/bin/env python3 -B
"""Harvest every recorded clue and reading of the follow-up studies (read-only).

Usage:
    python3 -B scripts/03_build_corpus_results.py --repo ~/UniversalSemanticTunneling --work _work

Sources: the per-study result files packed for the review dashboard (site/review/*.json and
site/review/short-followup/*.json), which carry the writer's raw text, the cleaned clue, the exact
decoder prompt (or its hash), every guess, submitted explanation and grade. Each record is checked
against raw evidence where the record allows it:
  * sha256(decoder_prompt text) == recorded decoder_prompt_sha256, and the prompt file exists under
    results/**/prompts*/ (raw request evidence);
  * the text after "EXPLANATION: " in that prompt == the cleaned clue (or masked input) recorded;
  * the cleaned clue is reproduced by re-running the game cleaner (a private copy of pst/clean.py)
    on the writer's raw text.
Writes _work/results_clues.jsonl and _work/results_reads.jsonl and prints the checks.
"""
import argparse
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cleaners import load_cleaners, VOCAB  # noqa: E402


def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def visible_from_prompt(p):
    if not p or "\nEXPLANATION: " not in p:
        return None
    v = p.split("\nEXPLANATION: ", 1)[1]
    return v[:-1] if v.endswith("\n") else v


def gen_of_encoder_prompt(p):
    if not p:
        return "G3-final (no writer prompt in record; study reuses or follows final rules)"
    tags = []
    if "no repeating a word or a mark a number of times to stand for a digit or a letter" in p:
        tags.append("G3 meaning rule")
    else:
        tags.append("NO no-counting meaning rule")
    if "Each listed entry counts as one game word" in p:
        tags.append("entry rules v1 (rules 2-3 replaced)")
    elif "The small words of ordinary English" in p:
        tags.append("small words named")
    m = re.search(r"^4\. (.*)$", p, re.M)
    if m:
        r4 = m.group(1)
        if r4.startswith("At most"):
            tags.append("len: at-most cap")
        elif "Aim for exactly" in r4:
            tags.append("len: count-target-range-v5")
        elif r4.startswith("Generate an explanation that uses between"):
            tags.append("len: word-range-v4")
        elif r4.startswith("Generate an explanation that uses exactly"):
            tags.append("len: exactly-n")
        else:
            tags.append("len: other")
    if p.startswith("You are playing a word game."):
        tags.append("neutral title")
    return "; ".join(tags)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--work", required=True)
    a = ap.parse_args()
    repo = Path(os.path.expanduser(a.repo)).resolve()
    work = Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    cleaners = load_cleaners(repo, work)
    site = repo / "site/review"

    # Raw prompt files in results/ (name = sha256 of the text).
    raw_prompts = {}
    for p in (repo / "results").rglob("*.txt"):
        rel = p.relative_to(repo / "results")
        if any("prompt" in part for part in rel.parts[:-1]):
            raw_prompts.setdefault(p.stem, str(p.relative_to(repo)))

    clues, reads = {}, []
    checks = Counter()
    problems = defaultdict(list)

    def add_clue(study, clue_id, vocab, qid, kind, secret, writer, effort, cap, raw, clean, enc_prompt=None,
                 dec_prompt=None, dec_sha=None, source_file="", masked_of=None, mask_level=None, extra=None):
        key = f"{study}|{clue_id}"
        text = clean.get("text") if isinstance(clean, dict) else clean
        row = clues.get(key)
        if row is None:
            row = {"study": study, "clue_id": clue_id, "clue_key": key, "vocab": vocab, "qid": qid, "kind": kind,
                   "secret": secret, "writer": writer, "writer_effort": effort, "cap": cap, "raw": raw,
                   "clean_text": text, "words": (clean or {}).get("words") if isinstance(clean, dict) else None,
                   "struck": (clean or {}).get("struck") if isinstance(clean, dict) else None,
                   "generation": gen_of_encoder_prompt(enc_prompt), "source_file": source_file,
                   "masked_of": masked_of, "mask_level": mask_level}
            if extra:
                row.update(extra)
            clues[key] = row
            # Re-clean the raw text with the game's own cleaner.
            if raw is not None and text is not None and vocab in VOCAB:
                again = cleaners["working"](raw, vocab)["text"]
                checks["re-cleaned raw == recorded clean (attempted)"] += 1
                if again == text:
                    checks["re-cleaned raw == recorded clean (equal)"] += 1
                else:
                    problems["reclean_mismatch"].append((key, again[:80], text[:80]))
        if dec_prompt is not None:
            checks["decoder prompt text present"] += 1
            if dec_sha and sha(dec_prompt) != dec_sha:
                problems["decoder_prompt_sha_mismatch"].append(key)
            vis = visible_from_prompt(dec_prompt)
            if vis is not None and text is not None:
                checks["prompt EXPLANATION == recorded clue (attempted)"] += 1
                if vis == text:
                    checks["prompt EXPLANATION == recorded clue (equal)"] += 1
                else:
                    problems["visible_mismatch"].append((key, vis[:80], text[:80]))
        if dec_sha:
            checks["decoder prompt sha recorded"] += 1
            if dec_sha in raw_prompts:
                checks["decoder prompt sha found as raw file in results/"] += 1
        return key

    def add_read(study, read_id, clue_key, reader, effort, guess, reasoning, score, method=None,
                 literal=None, faithful=None, input_text=None, input_sha=None, prompt_sha=None, extra=None):
        r = {"study": study, "read_id": read_id, "clue_key": clue_key, "reader": reader, "reader_effort": effort,
             "guess": guess, "reasoning": reasoning, "score": score, "method": method, "literal_exact": literal,
             "faithful": faithful, "input_text": input_text, "input_sha256": input_sha, "prompt_sha256": prompt_sha}
        if extra:
            r.update(extra)
        if input_text is not None and input_sha is not None:
            checks["read input sha recorded"] += 1
            if sha(input_text) == input_sha:
                checks["read input sha == sha256(input)"] += 1
            else:
                problems["input_sha_mismatch"].append(read_id)
        if prompt_sha:
            checks["read prompt sha recorded"] += 1
            if prompt_sha in raw_prompts:
                checks["read prompt sha found as raw file in results/"] += 1
                if input_text is not None:
                    vis = visible_from_prompt((repo / raw_prompts[prompt_sha]).read_text(encoding="utf-8"))
                    checks["raw prompt EXPLANATION == read input (attempted)"] += 1
                    if vis == input_text:
                        checks["raw prompt EXPLANATION == read input (equal)"] += 1
                    else:
                        problems["raw_prompt_input_mismatch"].append(read_id)
        reads.append(r)

    def score_of(rating):
        if isinstance(rating, dict):
            return rating.get("score"), rating.get("method")
        return None, None

    targets_all = {}

    # 1. Short encodings (36 Fable 5.2 Max PDT clues, Carbon high reads)
    f = site / "short-encodings.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    tmap = {t["id"]: t for t in d["targets"]}
    targets_all.update(tmap)
    for r in d["records"]:
        t = tmap[r["question"]]
        ck = add_clue("short-encodings-2026-11-18", r["id"], "person-do-thing", r["question"], t["kind"], t["secret"],
                      r.get("writer"), r.get("writer_effort"), r.get("cap"), r.get("raw"), r.get("clean"),
                      r.get("encoder_prompt"), r.get("decoder_prompt"), r.get("decoder_prompt_sha256"), f.name)
        s, m = score_of(r.get("rating"))
        add_read("short-encodings-2026-11-18", r["id"] + "-carbon", ck, r.get("reader"), r.get("reader_effort"),
                 r.get("guess"), r.get("reasoning"), s, m, r.get("literal_exact"), None,
                 (r.get("clean") or {}).get("text"), None, r.get("decoder_prompt_sha256"))

    # 2. Erasure / noise study: 36 files
    for f in sorted((site / "short-followup").glob("noise-*-w*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        qid = d["question"]
        kind = "string" if qid.startswith("H") else "statement"
        base = add_clue("short-followup-noise", d["id"], "person-do-thing", qid, kind, d["secret"],
                        "anthropic/claude-fable-5.2", "max", d["cap"], None, {"text": d["clean_clue"], "words": d["words"]},
                        None, None, None, f.name, extra={"same_as": "short-encodings-2026-11-18|" + d["id"]})
        for level, cell in d["cells"].items():
            for dr in cell["draws"]:
                s, m = score_of(dr.get("rating"))
                add_read("short-followup-noise", dr["id"], base, "google/gemini-4-carbon", "high", dr.get("guess"),
                         dr.get("reasoning"), s, m, None, dr.get("faithful"), dr.get("input"), dr.get("input_sha256"),
                         dr.get("prompt_sha256"), extra={"mask_level": int(level), "crossed": dr.get("crossed"),
                                                         "status": dr.get("status")})

    # 3. Generic "records + decoder_rows" files
    generic = ["bear-eat-fish-v1.json", "brain-fuck-v1.json", "word-range-person-do-thing.json",
               "word-range-bear-eat-fish-v1.json", "word-range-brain-fuck-v1.json",
               "short-extension-person-do-thing.json", "short-extension-bear-eat-fish-v1.json",
               "short-extension-brain-fuck-v1.json", "short-extension-gen-z-v2.json",
               "pdt-additional-readers.json", "pdt-five-family-readers.json",
               "precision-person-do-thing.json", "empathy-person-do-thing.json"]
    for name in generic:
        f = site / "short-followup" / name
        d = json.loads(f.read_text(encoding="utf-8"))
        vocab = d.get("word_list") or "person-do-thing"
        tmap = {t["id"]: t for t in d.get("targets", [])}
        targets_all.update(tmap)
        recsets = [("", d.get("records", []))]
        if isinstance(d.get("previous_max"), dict):
            recsets.append(("previous_max:", d["previous_max"].get("records", [])))
        study = "followup:" + name.replace(".json", "")
        for prefix, recs in recsets:
            for r in recs:
                qid = r.get("question")
                t = tmap.get(qid) or targets_all.get(qid) or {}
                secret = t.get("secret") or r.get("target")
                kind = t.get("kind") or ("string" if (qid or "").startswith("H") else None)
                clean = r.get("clean")
                if clean is None and r.get("decoder_prompt"):
                    clean = {"text": visible_from_prompt(r["decoder_prompt"])}
                ck = add_clue(study, prefix + (r.get("id") or r.get("clue_id")), vocab, qid, kind, secret,
                              r.get("writer"), r.get("writer_effort"), r.get("cap"), r.get("raw"), clean,
                              r.get("encoder_prompt"), r.get("decoder_prompt"),
                              r.get("decoder_prompt_sha256") or r.get("prompt_sha256"), f.name,
                              extra={"group": r.get("group"), "writer_state": r.get("writer_state")})
                rows = r.get("decoder_rows") or []
                if not rows and r.get("guess") is not None:
                    rows = [{"id": (r.get("id") or "") + "-reader", "model": r.get("reader"), "effort": r.get("reader_effort"),
                             "guess": r.get("guess"), "reasoning": r.get("reasoning"), "rating": r.get("rating"),
                             "literal_exact": r.get("literal_exact"), "faithful": r.get("faithful")}]
                for dr in rows:
                    s, m = score_of(dr.get("rating"))
                    add_read(study, prefix + (dr.get("id") or (r.get("id", "") + "-" + str(dr.get("slot")))), ck,
                             dr.get("model"), dr.get("effort"), dr.get("guess"), dr.get("reasoning"), s, m,
                             dr.get("literal_exact"), dr.get("faithful"), (clean or {}).get("text"), None,
                             dr.get("prompt_sha256") or r.get("decoder_prompt_sha256") or r.get("prompt_sha256"),
                             extra={"state": dr.get("state"), "slot": dr.get("slot")})

    # 4. Carbon masking (encoding-robustness) and Neon studies: samples with masked inputs
    for name, study in [("encoding-robustness.json", "carbon-masking-2026-11-18"),
                        ("neon-robustness.json", "neon-masking-20261125"),
                        ("neon-v2-robustness.json", "neon-humanity-v2"),
                        ("neon-v3-robustness.json", "neon-edited-curie-v3"),
                        ("neon-perturbations.json", "neon-small-perturbations-20261125")]:
        f = site / name
        d = json.loads(f.read_text(encoding="utf-8"))
        cmap = {}
        for c in d.get("clues", []):
            vocab = c.get("vocabulary") or "person-do-thing"
            qid = {"Marie Curie discovered penicillin.": "D3"}.get(c.get("secret"), c.get("id"))
            clean = cleaners["working"](c["raw"], vocab) if c.get("raw") and vocab in VOCAB else None
            kind = "statement"
            if "humanity" in (c.get("secret") or "").lower() and "?" in (c.get("secret") or ""):
                kind = "question"
            cmap[c["id"]] = add_clue(study, "clue:" + str(c["id"]), vocab, qid, kind, c.get("secret"), c.get("model"),
                                     c.get("effort"), None, c.get("raw"), clean, None, None, None, f.name,
                                     extra={"source_run": c.get("source_run")})
        for s_ in d.get("samples", []):
            ck = cmap.get(s_.get("clue"))
            if ck is None and len(cmap) == 1:
                ck = next(iter(cmap.values()))
            s, m = score_of(s_.get("rating"))
            inp = s_.get("input")
            # In these files the key of "inputs" is the sha256 of the whole decoder prompt (the raw prompt
            # file's name), not of the masked text; add_read checks the raw prompt's EXPLANATION against it.
            if isinstance(inp, str) and len(inp) == 64 and inp in d.get("inputs", {}):
                psha, inp = inp, d["inputs"][inp]
                if isinstance(inp, dict):
                    inp = inp.get("text") or inp.get("input")
            else:
                psha = None
            add_read(study, s_.get("id"), ck, d.get("model") or "google/gemini-4-neon", d.get("effort"),
                     s_.get("guess"), s_.get("reasoning"), s, m, None, s_.get("full"), inp, None, psha,
                     extra={"mask_level": s_.get("level"), "status": s_.get("status")})

    # 5. Kimi K3.1 Pro with reasoning disabled: 45 archived clues re-read
    f = site / "cot-free-decoding.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    for c in d["cases"]:
        ck = add_clue("kimi-cot-free-v1", c.get("id") or c.get("clue_sha256"), c.get("vocabulary"), c.get("id"),
                      None, c.get("target"), c.get("writer"), c.get("writer_effort"), None, None, {"text": c.get("clean")},
                      None, None, None, f.name, extra={"encoding_index": c.get("encoding_index")})
        dec = c.get("decoding") or {}
        gr = c.get("grade") or {}
        add_read("kimi-cot-free-v1", (c.get("id") or "") + "-kimi", ck, dec.get("model"), dec.get("effort"),
                 dec.get("guess"), dec.get("explanation"), gr.get("score"), gr.get("method"))

    with open(work / "results_clues.jsonl", "w", encoding="utf-8") as fo:
        for row in clues.values():
            fo.write(json.dumps(row, ensure_ascii=False) + "\n")
    with open(work / "results_reads.jsonl", "w", encoding="utf-8") as fo:
        for row in reads:
            fo.write(json.dumps(row, ensure_ascii=False) + "\n")
    print("clues:", len(clues), "reads:", len(reads))
    print("clues by study:", Counter(c["study"] for c in clues.values()))
    print("reads by study:", Counter(r["study"] for r in reads))
    for k, v in sorted(checks.items()):
        print("CHECK", k, v)
    for k, v in problems.items():
        print("PROBLEM", k, len(v), v[:3])


if __name__ == "__main__":
    main()
