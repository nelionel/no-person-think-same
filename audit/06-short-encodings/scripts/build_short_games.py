#!/usr/bin/env python3
"""Build data/short_games.jsonl: one row per (clue, reader read) across the eight short-encoding studies.

Reads only. Raw records (results/<study>/**/requests/*.json, evaluations/*.json, prompts/*.txt) are the
primary source. Every row is then cross-checked against the dashboard exports in site/pilot/short-followup
and site/pilot/short-encodings.json (matched by reader response id, or by clue + reader when a read has no
provider id).

Usage (from the audit repository root):
    python3 -B audit/06-short-encodings/scripts/build_short_games.py --repo ~/UniversalSemanticTunneling

Writes audit/06-short-encodings/data/short_games.jsonl and data/build_report.json.
Standard library only (plus the checkout's own pst.clean, imported read-only with bytecode writing off).
"""
import argparse
import collections
import glob
import hashlib
import json
import os
import re
import sys

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.normpath(os.path.join(HERE, "..", "data"))

STUDIES = [
    "short-encodings-2026-11-18",
    "short-encodings-followup-20261118",
    "short-encodings-gen-z-20261121",
    "short-encoding-length-calibration-20261118",
    "short-pdt-decodings-20261125",
    "short-pdt-empathy-20261125",
    "short-pdt-five-families-20261125",
    "short-pdt-precision-20261125",
]
WRITER_MODEL = "anthropic/claude-fable-5.2"
SHORT = {"google/gemini-4-carbon": "carbon", "openai/gpt-6.2-astra": "astra", "anthropic/claude-fable-5.2": "fable",
         "moonshotai/kimi-k3.1-pro": "kimi", "x-ai/grok-4.7": "grok"}


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha_text(t):
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


_file_sha = {}


def file_sha(path):
    if path not in _file_sha:
        with open(path, "rb") as f:
            _file_sha[path] = sha_bytes(f.read())
    return _file_sha[path]


def load(path):
    with open(path, "rb") as f:
        return json.loads(f.read())


def target_class(qid):
    return {"H": "string", "F": "statement", "D": "statement", "E": "statement", "A": "named-idea",
            "C": "near-twin"}[qid[0]]


def clue_cohort(writer_path, wd):
    """Where the clue (not the read) comes from."""
    wp = writer_path.replace(os.sep, "/")
    g = wd.get("group")
    if "/short-encodings-2026-11-18/" in wp:
        return "original-36"
    if "/short-encodings-followup-20261118/xhigh/" in wp:
        return "followup-panel"
    if "/short-encodings-followup-20261118/" in wp:
        return "followup-max-edition-only"
    if "/short-encoding-length-calibration-20261118/" in wp:
        if wp.endswith("-archived-max.json"):
            return "archived-max"
        return {"named-idea": "named-idea", "short-original": "length-rerun"}.get(g, g or "length-calibration")
    if "/short-encodings-gen-z-20261121/" in wp:
        return {"gen-z": "gen-z-grid", "new-target": "e7-new-target", "near-twins": "near-twins-gen-z",
                "ten-word-sweep": "ten-word-sweep"}.get(g, g)
    if "/short-pdt-precision-20261125/" in wp:
        return "precision-extra-lengths"
    if "/short-pdt-empathy-20261125/" in wp:
        return "empathy-extra-lengths"
    return "unknown"


def developer(model):
    return (model or "").split("/")[0]


def relation(writer_model, reader_model):
    if not writer_model or not reader_model:
        return None
    if writer_model == reader_model:
        return "self"
    if developer(writer_model) == developer(reader_model):
        return "same-developer"
    return "cross-developer"


# ---------------------------------------------------------------- independent word counter
_LETTERS = re.compile(r"[a-z]+")
_PUNCT = """.,!?;:'"()"""


def my_count(text, vocab, entries):
    """Independent re-count of game words in a cleaned clue (not the checkout's code).

    entries=True (Gen-Z v2): every space-separated chunk with a non-punctuation core is one unit.
    entries=False (33-word, bear, five-word): every run of letters is one word; a chunk holding a
    character outside a-z and the allowed marks (digit, emoji, symbol) is one struck word.
    Returns (words, blanks, offlist) where blanks counts '___' and offlist counts counted units not in vocab.
    """
    words = blanks = offlist = 0
    for chunk in text.split():
        if entries:
            core = chunk.strip(_PUNCT)
            if not core:
                continue
            words += 1
            if core == "___":
                blanks += 1
            elif core not in vocab:
                offlist += 1
        else:
            if chunk.replace("_", "") and re.search(r"[^a-z.,!?;:'\"()\-_]", chunk):
                words += 1
                offlist += 1
                continue
            nb = chunk.count("___")
            blanks += nb
            runs = _LETTERS.findall(chunk)
            words += len(runs) + nb
            offlist += sum(1 for r in runs if r not in vocab)
    return words, blanks, offlist


# ---------------------------------------------------------------- dashboard index
def dashboard_index(repo):
    """Map reader response_id -> list of (file, guess, score, method, clue_text, actual_words, group)."""
    idx = collections.defaultdict(list)
    by_clue_slot = collections.defaultdict(list)
    files = sorted(glob.glob(os.path.join(repo, "site/pilot/short-followup/*.json")))
    files.append(os.path.join(repo, "site/pilot/short-encodings.json"))
    for path in files:
        name = os.path.basename(path)
        if name.startswith("explorer-") or name == "noise-index.json":
            continue
        d = load(path)
        if name.startswith("noise-"):
            # masking-study export: index only the unmasked clean-control draws, by read id
            for dr in (d.get("cells", {}).get("0", {}) or {}).get("draws", []):
                rating = dr.get("rating") or {}
                by_clue_slot[("noise-draw", dr.get("id"))].append(
                    {"file": "site/pilot/short-followup/" + name, "layer": "noise-cell-0", "record_id": dr.get("id"),
                     "group": "clean-control", "guess": dr.get("guess"), "score": rating.get("score"),
                     "method": rating.get("method"), "clue": d.get("clean_clue"), "actual_words": d.get("words"),
                     "slot": "carbon", "state": dr.get("status")})
            continue
        recs = d.get("records") if isinstance(d, dict) else None
        if not recs:
            continue
        stacks = [("current", recs)]
        if isinstance(d.get("previous_max"), dict) and d["previous_max"].get("records"):
            stacks.append(("previous_max", d["previous_max"]["records"]))
        for layer, rr in stacks:
            for r in rr:
                clue = (r.get("clean") or {}).get("text") if isinstance(r.get("clean"), dict) else r.get("clean")
                rows = r.get("decoder_rows")
                if rows is None and r.get("guess") is not None or (rows is None and r.get("reader_response_id")):
                    rows = [{"slot": "carbon", "model": r.get("reader"), "effort": r.get("reader_effort"),
                             "response_id": r.get("reader_response_id"), "guess": r.get("guess"),
                             "rating": r.get("rating"), "state": r.get("reader_state")}]
                for row in rows or []:
                    rating = row.get("rating") or {}
                    ent = {"file": f"site/pilot/{'short-followup/' if 'short-followup' in path else ''}{name}",
                           "layer": layer, "record_id": r.get("id"), "group": r.get("group"),
                           "guess": row.get("guess"), "score": rating.get("score"), "method": rating.get("method"),
                           "clue": clue, "actual_words": r.get("actual_words"), "slot": row.get("slot"),
                           "state": row.get("state")}
                    if row.get("response_id"):
                        idx[row["response_id"]].append(ent)
                    by_clue_slot[(clue, row.get("slot"))].append(ent)
    return idx, by_clue_slot


# ---------------------------------------------------------------- raw enumeration
def all_request_files(repo, study):
    root = os.path.join(repo, "results", study)
    out = []
    for p in glob.glob(os.path.join(root, "**", "requests", "*.json"), recursive=True):
        rel = os.path.relpath(p, root)
        parts = rel.split(os.sep)
        if any(x.startswith("hop-") for x in parts) or parts[0] in ("native",) or "receipt" in rel:
            continue
        out.append(p)
    return sorted(out)


def find_prompt(repo, sha, study_root, sub_root, cache={}):
    if not sha:
        return None, None
    if sha in cache:
        return cache[sha]
    cands = [os.path.join(sub_root, "prompts", sha + ".txt"), os.path.join(study_root, "prompts", sha + ".txt")]
    for s in STUDIES:
        cands.append(os.path.join(repo, "results", s, "prompts", sha + ".txt"))
        cands.extend(glob.glob(os.path.join(repo, "results", s, "*", "prompts", sha + ".txt")))
    for c in cands:
        if os.path.isfile(c):
            with open(c, "rb") as f:
                txt = f.read().decode("utf-8")
            cache[sha] = (txt, os.path.relpath(c, repo))
            return cache[sha]
    cache[sha] = (None, None)
    return cache[sha]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--repo", required=True, type=os.path.expanduser)
    ap.add_argument("--out", default=os.path.join(OUT_DIR, "short_games.jsonl"))
    a = ap.parse_args()
    repo = os.path.abspath(a.repo)
    sys.path.insert(0, repo)
    from pst.clean import clean_for_game  # noqa: E402  (read-only import, no bytecode written)

    games = {}
    for gid in ("person-do-thing", "bear-eat-fish-v1", "brain-fuck-v1", "gen-z-v2"):
        g = load(os.path.join(repo, "games", gid + ".json"))
        if gid == "person-do-thing":
            vocab = [w for k in ("world", "do", "how", "glue") for w in g["words"][k]]
        else:
            vocab = list(g["words"]["vocabulary"])
        games[gid] = (g, set(vocab))
    questions = {}
    for f in ("questions/rubric_v0.jsonl", "questions/added_v1.jsonl"):
        for line in open(os.path.join(repo, f), encoding="utf-8"):
            if line.strip():
                q = json.loads(line)
                questions[q["id"]] = q

    # Writer index from every encode record in every study.
    writers_by_rid, writers_by_ev, writers_by_id, writers_by_clean = {}, {}, {}, {}
    req_files = {s: all_request_files(repo, s) for s in STUDIES}
    for s in STUDIES:
        for p in req_files[s]:
            d = load(p)
            if not isinstance(d, dict) or d.get("role") != "encode":
                continue
            rec = (p, d)
            if d.get("response_id"):
                writers_by_rid.setdefault(d["response_id"], []).append(rec)
            if d.get("evidence_sha256"):
                writers_by_ev.setdefault(d["evidence_sha256"], []).append(rec)
            writers_by_id.setdefault((s, d.get("id")), []).append(rec)
            if isinstance(d.get("clean"), dict) and d["clean"].get("text") is not None:
                writers_by_clean.setdefault(sha_text(d["clean"]["text"]), []).append(rec)

    dash, dash_by_clue = dashboard_index(repo)
    rows, skipped = [], collections.Counter()
    seen = {}
    problems = []
    for s in STUDIES:
        study_root = os.path.join(repo, "results", s)
        for p in req_files[s]:
            d = load(p)
            if not isinstance(d, dict) or d.get("role") != "decode":
                continue
            rel = os.path.relpath(p, repo)
            if d.get("percent") not in (None, 0):
                skipped["masked read (out of scope)"] += 1
                continue
            if d.get("never_sent") or d.get("administrative_hold"):
                skipped["never sent (administrative hold)"] += 1
                continue
            if d.get("state") not in ("answered", "refused"):
                skipped[f"decode state {d.get('state')}"] += 1
                continue
            sub_root = os.path.dirname(os.path.dirname(p))
            # writer
            w = None
            if d.get("writer_response_id") and d["writer_response_id"] in writers_by_rid:
                cands = writers_by_rid[d["writer_response_id"]]
                w = cands[0]
            elif d.get("writer_evidence_sha256") and d["writer_evidence_sha256"] in writers_by_ev:
                w = writers_by_ev[d["writer_evidence_sha256"]][0]
            else:
                cid = d.get("clue_id") or d.get("writer_job")
                if cid and (s, cid) in writers_by_id:
                    w = writers_by_id[(s, cid)][0]
                elif d.get("decoder_input_sha256") in writers_by_clean:
                    # e.g. the 72 clean controls of the masking study, whose clue_id names the original writer
                    cands = writers_by_clean[d["decoder_input_sha256"]]
                    pick = [c for c in cands if c[1].get("id") == cid and c[1].get("state") == "answered"]
                    w = (pick or [c for c in cands if c[1].get("state") == "answered"] or cands)[0]
            if w is None:
                problems.append({"read": rel, "problem": "writer record not found"})
                continue
            wp, wd = w
            clean = wd.get("clean") or {}
            clue = clean.get("text")
            gid = d.get("word_list") or wd.get("word_list")
            qid = d.get("question") or wd.get("question")
            q = questions[qid]
            game, vocab = games[gid]
            # evaluation
            ev_path = os.path.join(sub_root, "evaluations", os.path.basename(p))
            ev = load(ev_path) if os.path.isfile(ev_path) else None
            # prompt
            ptxt, ppath = find_prompt(repo, d.get("prompt_sha256"), study_root, sub_root)
            pchecks = {}
            if ptxt is not None:
                pchecks["prompt_sha_ok"] = sha_text(ptxt) == d.get("prompt_sha256")
                pchecks["prompt_ends_with_clue"] = clue is not None and ptxt.endswith("EXPLANATION: " + clue)
                pchecks["secret_absent_from_header"] = q["secret"].lower() not in ptxt.rsplit("\nEXPLANATION: ", 1)[0].lower()
            if d.get("decoder_input_sha256") and clue is not None:
                pchecks["input_sha_ok"] = sha_text(clue) == d["decoder_input_sha256"]
            # word counts
            ref = clean_for_game(wd.get("explanation") or "", game) if wd.get("explanation") else None
            entries = game.get("word_units") == "vocabulary-entries"
            mine = my_count(clue or "", vocab, entries)
            rid = d.get("response_id")
            key = rid or f"{rel}"
            if rid and rid in seen:
                seen[rid]["also_recorded_as"].append(rel)
                skipped["duplicate record of an already counted read (same response id)"] += 1
                continue
            score = ev.get("score") if ev else None
            method = ev.get("method") if ev else None
            usage = d.get("usage") or {}
            ctd = usage.get("completion_tokens_details") or {}
            # dashboard cross-check
            dmatch = dash.get(rid, []) if rid else []
            if not dmatch:
                dmatch = dash_by_clue.get(("noise-draw", d.get("id")), [])
            dash_ok = None
            if dmatch:
                dash_ok = all((e["guess"] == d.get("guess")) and (e["score"] == score) for e in dmatch)
            row = {
                "study": s,
                "read_id": d.get("id"),
                "cohort": d.get("group") or wd.get("group") or None,
                "clue_cohort": None,
                "target_id": qid,
                "target_text": q["secret"],
                "target_kind": q.get("kind") or {"string": "string", "statement": "statement"}.get(target_class(qid), "word"),
                "target_class": target_class(qid),
                "vocabulary": gid,
                "requested_length": d.get("word_cap") or wd.get("word_cap"),
                "length_protocol": wd.get("length_protocol") or "cap-encouragement-v0",
                "actual_game_words_recorded": clean.get("words"),
                "actual_game_words_recount_pst": ref["words"] if ref else None,
                "actual_game_words_recount_independent": mine[0],
                "blanks_in_clue": mine[1],
                "offlist_units_in_clue": mine[2],
                "struck_recorded": clean.get("struck"),
                "dropped_recorded": clean.get("dropped"),
                "cut_recorded": clean.get("cut"),
                "clean_matches_pst_recleaning": (ref["text"] == clue) if ref else None,
                "writer_model": wd.get("model"),
                "writer_effort": wd.get("effort"),
                "writer_source": wd.get("source") or ("OpenRouter API" if wd.get("response_id") else None),
                "writer_response_id": wd.get("response_id"),
                "writer_evidence_sha256": wd.get("evidence_sha256"),
                "writer_record_id": wd.get("id"),
                "writer_reused_from": wd.get("reuse_source"),
                "writer_start": wd.get("start"),
                "writer_end": wd.get("end"),
                "reader_model": d.get("model"),
                "reader_slot": d.get("slot") or SHORT.get(d.get("model")),
                "reader_effort": d.get("effort"),
                "reader_endpoint": d.get("endpoint") or d.get("provider"),
                "reader_output_cap": d.get("output_cap") or d.get("initial_cap"),
                "reader_finish_reason": d.get("finish_reason"),
                "reader_reasoning_tokens": ctd.get("reasoning_tokens"),
                "reader_start": d.get("start"),
                "reader_end": d.get("end"),
                "relation": relation(wd.get("model"), d.get("model")),
                "reader_state": d.get("state"),
                "clue_raw": wd.get("explanation"),
                "clue_clean": clue,
                "clue_sha256": sha_text(clue) if clue is not None else None,
                "guess": d.get("guess"),
                "grade": score,
                "full_credit": (score == 3.0) if score is not None else None,
                "grading_method": method,
                "judge_model": ev.get("model") if ev else None,
                "judge_why": ev.get("why") if ev else None,
                "explanation_500": (d.get("submitted_explanation") or "")[:500],
                "decoder_prompt_sha256": d.get("prompt_sha256"),
                "decoder_prompt_path": ppath,
                "prompt_checks": pchecks,
                "decoding_seed": d.get("decoding_seed"),
                "reader_response_id": rid,
                "reused_read_flag": bool(d.get("reused")),
                "source_path": rel,
                "source_sha256": file_sha(p),
                "evaluation_path": os.path.relpath(ev_path, repo) if ev else None,
                "evaluation_sha256": file_sha(ev_path) if ev else None,
                "writer_source_path": os.path.relpath(wp, repo),
                "writer_source_sha256": file_sha(wp),
                "dashboard_rows": [{k: e[k] for k in ("file", "layer", "record_id", "group")} for e in dmatch],
                "dashboard_guess_and_grade_match": dash_ok,
                "also_recorded_as": [],
            }
            # Prefer the earliest writer record for the cohort label (a reused Max clue is listed twice).
            row["clue_cohort"] = clue_cohort(wp, wd)
            if row["clue_cohort"] == "followup-max-edition-only":
                # A Max-edition clue that the xhigh edition adopted verbatim belongs to the follow-up panel.
                copies = [c for c in writers_by_rid.get(wd.get("response_id") or "", []) + writers_by_ev.get(wd.get("evidence_sha256") or "", [])
                          if "/xhigh/" in c[0].replace(os.sep, "/")]
                if copies:
                    row["clue_cohort"] = "followup-panel"
            row["reader_added_later"] = s in ("short-pdt-decodings-20261125", "short-pdt-five-families-20261125") or (
                s in ("short-pdt-precision-20261125", "short-pdt-empathy-20261125") and row["requested_length"] == 10) or (
                s == "short-encodings-followup-20261118" and d.get("id", "").startswith("pdt-"))
            if rid:
                seen[rid] = row
            rows.append(row)

    # Writer-refused slots: reader slots that existed but had no clue to read (no row above).
    refused_writers = []
    for s in STUDIES:
        for p in req_files[s]:
            d = load(p)
            if isinstance(d, dict) and d.get("role") == "encode" and d.get("state") == "refused":
                refused_writers.append({"study": s, "writer_record": os.path.relpath(p, repo), "id": d.get("id"),
                                        "vocabulary": d.get("word_list"), "target_id": d.get("question"),
                                        "requested_length": d.get("word_cap"), "effort": d.get("effort"),
                                        "group": d.get("group"), "readers": d.get("readers"),
                                        "finish_reason": d.get("finish_reason"),
                                        "sha256": file_sha(p)})

    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    rep = {"rows": len(rows), "skipped": dict(skipped), "problems": problems,
           "writer_refusals": refused_writers,
           "dashboard_unmatched": sum(1 for r in rows if not r["dashboard_rows"]),
           "dashboard_mismatch": [r["read_id"] for r in rows if r["dashboard_guess_and_grade_match"] is False],
           "prompt_check_failures": [(r["read_id"], k) for r in rows for k, v in r["prompt_checks"].items() if v is False],
           "prompt_missing": [r["read_id"] for r in rows if r["decoder_prompt_path"] is None],
           "count_disagreements": [(r["read_id"], r["actual_game_words_recorded"], r["actual_game_words_recount_pst"],
                                    r["actual_game_words_recount_independent"]) for r in rows
                                   if len({r["actual_game_words_recorded"], r["actual_game_words_recount_independent"]} - {None}) > 1
                                   or (r["actual_game_words_recount_pst"] is not None and r["actual_game_words_recount_pst"] != r["actual_game_words_recorded"])],
           "reclean_mismatch": [r["read_id"] for r in rows if r["clean_matches_pst_recleaning"] is False]}
    with open(os.path.join(os.path.dirname(a.out), "build_report.json"), "w", encoding="utf-8") as f:
        json.dump(rep, f, indent=1, ensure_ascii=False)
    print(json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in rep.items()}, indent=1))


if __name__ == "__main__":
    main()
