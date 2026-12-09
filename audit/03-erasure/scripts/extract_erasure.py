#!/usr/bin/env python3
"""Extract every Carbon read of the 36-clue Person-Do-Thing erasure panel from the raw study records.

Reads only (never writes) the research checkout. Standard library only.

Usage (from the audit repository root):
    python3 -B audit/03-erasure/scripts/extract_erasure.py --repo ~/UniversalSemanticTunneling \
        --out audit/03-erasure/data

Writes:
    <out>/erasure_reads.jsonl   one row per Carbon read (1,872 planned reads + 36 archived baseline reads)
    <out>/extract_log.json      every consistency check performed, with counts and any failures

Rows deliberately carry no judge decisions from this audit; scripts/merge_judges.py adds those.
"""
import argparse
import csv
import hashlib
import json
import re
import string
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

STUDY = "results/short-encodings-followup-20261118"
EARLIER = "results/carbon-masking-2026-11-18"
SITE = "site/review/short-followup"
TARGETS = ("H1", "H2", "H3", "F1", "F2", "D3")
VOCAB = ["person", "place", "thing", "do", "feel", "go", "have", "like", "make", "say", "see", "think",
         "use", "want", "big", "far", "fast", "good", "hard", "hot", "many", "real", "before", "more",
         "other", "in", "up", "same", "again", "and", "but", "yes", "no"]


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha_text(t):
    return hashlib.sha256(t.encode()).hexdigest()


def read_json(p):
    return json.loads(p.read_bytes())


# ---- copy of pst/score.py shortcut() and _normalise() (checked below against stored automatic grades) ----
_ARTICLES = ("the ", "a ", "an ")


def _is_outer_mark(ch):
    return ch.isspace() or ch in string.punctuation or unicodedata.category(ch).startswith("P")


def _normalise(text):
    text = " ".join(text.lower().split())
    start, end = 0, len(text)
    while start < end and _is_outer_mark(text[start]):
        start += 1
    while end > start and _is_outer_mark(text[end - 1]):
        end -= 1
    text = text[start:end]
    for article in _ARTICLES:
        if text.startswith(article):
            return text[len(article):]
    return text


def shortcut3(question, guess):
    if not isinstance(guess, str):
        return False
    wanted = {_normalise(question["secret"])}
    wanted.update(_normalise(x) for x in question.get("anchors", {}).get("3", []))
    wanted.discard("")
    return _normalise(guess) in wanted


def identity(qid, guess):
    # results/carbon-masking-2026-11-18/analyze.py identity()
    return hashlib.sha256((qid + "\n" + guess.strip()).encode()).hexdigest()[:16]


def load_questions(repo):
    """Anchors from questions/rubric_v0.jsonl; kind from the id letter as in pst/questions.py
    (H = string, D/F = statement); secret as recorded in the frozen source panel (checked below)."""
    qs = {}
    p = repo / "questions" / "rubric_v0.jsonl"
    for line in p.read_text().splitlines():
        if line.strip():
            q = json.loads(line)
            if q["id"] in TARGETS:
                q["kind"] = "string" if q["id"].startswith("H") else "statement"
                qs[q["id"]] = q
    panel = json.loads((repo / STUDY / "original-short-encodings.json").read_bytes())
    for t in panel["targets"]:
        assert qs[t["id"]]["secret"] == t["secret"] and qs[t["id"]]["kind"] == t["kind"], t
    return qs


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    repo = a.repo.expanduser().resolve()
    out = a.out.expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    S = repo / STUDY
    E = repo / EARLIER
    log = {"checks": {}, "failures": []}

    def check(name, ok, detail=None):
        c = log["checks"].setdefault(name, {"pass": 0, "fail": 0})
        if ok:
            c["pass"] += 1
        else:
            c["fail"] += 1
            if len(log["failures"]) < 200:
                log["failures"].append({"check": name, "detail": detail})

    Q = load_questions(repo)
    for t in TARGETS:
        check("question_present", t in Q, t)

    plan_bytes = (S / "noise-jobs.json").read_bytes()
    plan = json.loads(plan_bytes)
    log["plan_sha256"] = sha_bytes(plan_bytes)
    check("plan_size_1872", len(plan) == 1872, len(plan))
    original_bytes = (S / "original-short-encodings.json").read_bytes()
    original = json.loads(original_bytes)
    log["original_sha256"] = sha_bytes(original_bytes)
    check("original_frozen_sha", sha_bytes(original_bytes) == "2d82491fdcdfa91328a6871d60d100761eabd1507685b703453d0ae470aaaf7d")
    src = {r["id"]: r for r in original["records"]}
    check("original_36", len(src) == 36, len(src))

    # ---- fidelity knowledge, replicating results/short-encodings-followup-20261118/export.py Fidelity ----
    known = {}
    known_src = defaultdict(list)
    sources = [(E / "crossing/blind-grades.csv", "carbon-masking/crossing/blind-grades.csv"),
               (E / "extension/blind-grades.csv", "carbon-masking/extension/blind-grades.csv")]
    for path, label in sources:
        with path.open(newline="") as f:
            for row in csv.DictReader(f):
                if row["semantic_full"] in ("0", "1"):
                    known[row["grade_id"]] = int(row["semantic_full"])
                    known_src[row["grade_id"]].append((label, int(row["semantic_full"])))
    manual = read_json(S / "manual-fidelity.json")
    for k, v in manual.items():
        known[k] = v
        known_src[k].append(("short-followup/manual-fidelity.json", v))
    conflicts = {k: v for k, v in known_src.items() if len({x[1] for x in v}) > 1}
    log["fidelity_sources"] = {"crossing_blind": sum(1 for v in known_src.values() for x in v if "crossing" in x[0]),
                               "extension_blind": sum(1 for v in known_src.values() for x in v if "extension" in x[0]),
                               "manual_fidelity": len(manual), "conflicting_ids": conflicts}

    def fidelity(qid, guess):
        """Return (decision, source) exactly as the study's Fidelity.grade did."""
        if not isinstance(guess, str):
            return None, "no_guess"
        q = Q[qid]
        if q["kind"] == "string":
            return int(guess == q["secret"]), "program_byte_exact"
        if shortcut3(q, guess):
            return 1, "program_exact_anchor"
        ident = identity(qid, guess)
        if ident in known:
            labels = [x[0] for x in known_src[ident]]
            return known[ident], "+".join(sorted(set(labels)))
        return None, "unjudged"

    # ---- site shards (published draw-level faithful decisions) ----
    shard = {}
    for cid in src:
        p = repo / SITE / f"noise-{cid}.json"
        shard[cid] = (read_json(p), sha_bytes(p.read_bytes()))
    site_draw = {}
    for cid, (sd, _) in shard.items():
        for lvl, cell in sd["cells"].items():
            for d in cell["draws"]:
                site_draw[d["id"]] = d

    # ---- lexical-control.json (the paper's extract) ----
    lc = read_json(repo / "docs/preprint/anc/lexical-control.json")
    lc_rows = {(r["clue"], r["level"], r["draw"]): r for r in lc["rows"]}
    check("lexical_control_plan_sha", lc["plan_sha256"] == log["plan_sha256"], lc["plan_sha256"])

    lanes = [("top", S), ("native", S / "native"), ("parallel", S / "native/parallel")]
    rows = []
    timeline = []
    for job in plan:
        jid = job["id"]
        recs = []
        for lane, folder in lanes:
            p = folder / "requests" / (jid + ".json")
            if p.is_file():
                b = p.read_bytes()
                recs.append((lane, folder, p, b, json.loads(b)))
        held = [r for r in recs if r[4].get("administrative_hold")]
        live = [r for r in recs if not r[4].get("administrative_hold")]
        check("exactly_one_live_record", len(live) == 1, (jid, [r[0] for r in recs]))
        for r in held:
            check("held_record_never_sent_no_hops", r[4].get("hops") == [] and "response_id" not in r[4] and "guess" not in r[4],
                  (jid, r[0], r[4].get("state")))
        lane, folder, p, b, rec = live[-1]
        # record fields copied from the frozen plan at dispatch
        for k in ("question", "word_cap", "clue_id", "percent", "draw", "withheld_words", "decoder_input_sha256",
                  "model", "effort", "decoding_seed", "prompt_sha256", "crossed", "word_count"):
            check("record_matches_plan_" + k, rec.get(k) == job.get(k), (jid, k, rec.get(k), job.get(k)))
        check("state_answered", rec.get("state") == "answered", (jid, rec.get("state")))
        check("model_returned_carbon", rec.get("model_returned") == "google/gemini-4-carbon", (jid, rec.get("model_returned")))
        check("effort_high", rec.get("effort") == "high", (jid, rec.get("effort")))
        check("endpoint_flex", rec.get("endpoint") == "google-ai-studio/flex", (jid, rec.get("endpoint")))
        check("finish_stop", rec.get("finish_reason") == "stop", (jid, rec.get("finish_reason")))
        check("guess_is_nonempty_string", isinstance(rec.get("guess"), str) and rec["guess"].strip() != "", (jid, rec.get("guess")))
        check("explanation_nonempty", isinstance(rec.get("submitted_explanation"), str) and rec["submitted_explanation"].strip() != "", jid)
        # prompt
        pp = S / "prompts" / (job["prompt_sha256"] + ".txt")
        prompt = pp.read_text()
        check("prompt_sha_matches_file", sha_text(prompt) == job["prompt_sha256"], jid)
        prefix, sep, sent = prompt.rpartition("\nEXPLANATION: ")
        check("prompt_has_explanation_suffix", sep == "\nEXPLANATION: ", jid)
        check("input_sha_matches_plan", sha_text(sent) == job["decoder_input_sha256"], jid)
        # hops: every hop file in this lane
        hop_info = []
        for h in rec.get("hops", []):
            hp = folder / f"hop-{h['index']:02d}" / "requests" / (jid + ".json")
            if not hp.is_file():
                check("hop_file_present", False, (jid, h["index"], str(hp)))
                continue
            hb = hp.read_bytes()
            hd = json.loads(hb)
            check("hop_file_present", True)
            check("hop_response_id_matches", hd.get("response_id") == h.get("response_id"), (jid, h["index"]))
            check("hop_endpoint_flex", hd.get("endpoint") == "google-ai-studio/flex", (jid, h["index"], hd.get("endpoint")))
            # Hops that ended in a transport/rate-limit error carry no provider/model fields and no content;
            # provider and returned model are checked on every hop that returned a segment (STOP or CONTINUATION).
            seg = hd.get("native_finish_reason") in ("STOP", "CONTINUATION")
            check("failed_hop_has_no_visible_content", seg or not (hd.get("returned_content") or "").strip(), (jid, h["index"]))
            if seg:
                check("hop_provider_google_ai_studio", hd.get("provider") == "Google AI Studio", (jid, h["index"], hd.get("provider")))
                check("hop_model_returned_carbon", hd.get("model_returned") == "google/gemini-4-carbon", (jid, h["index"], hd.get("model_returned")))
            check("last_hop_is_stop", h is not rec["hops"][-1] or hd.get("native_finish_reason") == "STOP", (jid, h["index"]))
            check("hop_effort_high", hd.get("effort") == "high", (jid, h["index"], hd.get("effort")))
            check("hop_seed_matches", hd.get("decoding_seed") == job["decoding_seed"], (jid, h["index"]))
            check("hop_prompt_matches", hd.get("prompt_sha256") == job["prompt_sha256"], (jid, h["index"]))
            hop_info.append({"index": h["index"], "path": str(hp.relative_to(repo)), "sha256": sha_bytes(hb),
                             "max_tokens": hd.get("max_tokens"), "finish_reason": hd.get("finish_reason"),
                             "native_finish_reason": hd.get("native_finish_reason"), "start": hd.get("start"),
                             "end": hd.get("end"), "completion_tokens": (hd.get("usage") or {}).get("completion_tokens"),
                             "reasoning_tokens": ((hd.get("usage") or {}).get("completion_tokens_details") or {}).get("reasoning_tokens"),
                             "returned_content": hd.get("returned_content"), "attempts": hd.get("attempts"),
                             "provider": hd.get("provider")})
            timeline.append((hd.get("start"), jid, h["index"]))
        # final returned content parse
        last = hop_info[-1] if hop_info else None
        parsed_guess = None
        if last and isinstance(last["returned_content"], str) and last["returned_content"].strip():
            try:
                pj = json.loads(last["returned_content"])
                parsed_guess = pj.get("guess")
            except Exception:
                parsed_guess = None
        rc_method = "last_hop"
        if parsed_guess != rec.get("guess"):
            # a streamed answer can span checkpoint segments: concatenate visible text of all hops
            try:
                parsed_guess = json.loads("".join(x["returned_content"] or "" for x in hop_info)).get("guess")
                rc_method = "concatenated_hops"
            except Exception:
                parsed_guess = None
        rc_ok = parsed_guess == rec.get("guess")
        check("final_hop_content_parses_to_recorded_guess", rc_ok, (jid, len(hop_info)))
        # evaluation (benchmark grade)
        evs = []
        for lane2, folder2 in lanes:
            ep = folder2 / "evaluations" / (jid + ".json")
            if ep.is_file():
                evs.append((lane2, ep, ep.read_bytes()))
        check("exactly_one_evaluation", len(evs) == 1, (jid, [e[0] for e in evs]))
        ev_lane, ep, eb = evs[0]
        ev = json.loads(eb)
        check("evaluation_same_lane", ev_lane == lane, (jid, ev_lane, lane))
        check("evaluation_scored", ev.get("state") == "scored" and isinstance(ev.get("score"), (int, float)), (jid, ev.get("state")))
        # fidelity
        fd, fsrc = fidelity(job["question"], rec.get("guess"))
        check("fidelity_decided", fd is not None, (jid, fsrc))
        sd = site_draw.get(jid)
        check("site_draw_present", sd is not None, jid)
        if sd:
            check("site_faithful_matches_replication", sd.get("faithful") == fd, (jid, sd.get("faithful"), fd))
            check("site_guess_matches_record", sd.get("guess") == rec.get("guess"), jid)
            check("site_response_id_matches", sd.get("response_id") == rec.get("response_id"), jid)
            check("site_input_matches_prompt", sd.get("input") == sent, jid)
            check("site_rating_matches_eval", (sd.get("rating") or {}).get("score") == ev.get("score"), jid)
        if job["percent"] in (0, 100):
            lr = lc_rows.get((job["clue_id"], job["percent"], job["draw"]))
            check("lexical_control_row_present", lr is not None, jid)
            if lr:
                check("lexical_control_faithful_matches", lr["faithful"] == fd, (jid, lr["faithful"], fd))
                check("lexical_control_score_matches", lr["benchmark_score"] == ev.get("score"), (jid, lr["benchmark_score"], ev.get("score")))
                check("lexical_control_response_hash_matches", lr["response_hash"] == sha_text(rec["response_id"]), jid)
                check("lexical_control_prompt_matches", lr["prompt_sha256"] == job["prompt_sha256"], jid)
        q = Q[job["question"]]
        w = src[job["clue_id"]]
        rows.append({
            "writer_model": w["writer"], "writer_effort": w["writer_effort"], "writer_source": w["writer_source"],
            "writer_draw": w["writer_draw"], "writer_tool_use": w.get("writer_tool_use"),
            "writer_response_id_sha256": sha_text(w["writer_response_id"]) if w.get("writer_response_id") else None,
            "read_id": jid,
            "arm": "intact" if job["percent"] == 0 else ("erased" if job["percent"] == 100 else "partial"),
            "clue_id": job["clue_id"], "target_id": job["question"], "target_text": q["secret"],
            "target_class": q["kind"], "word_budget": job["word_cap"], "clue_words": job["word_count"],
            "mask_level": job["percent"], "draw": job["draw"], "crossed": job["crossed"],
            "crossed_percent": round(job["crossed_percent"], 4), "withheld_words": job["withheld_words"],
            "mask_population": job["mask_population"],
            "clue_as_sent": sent, "input_sha256": job["decoder_input_sha256"], "decoder_prefix_sha256": sha_text(prefix),
            "answer_type_line": next((l for l in prefix.splitlines() if l.startswith("The secret is")), None),
            "guess": rec.get("guess"), "explanation_600": (rec.get("submitted_explanation") or "")[:600],
            "published_faithful": fd, "published_faithful_source": fsrc,
            "codex_fidelity_decision": fd if "manual-fidelity" in fsrc else None,
            "guess_identity": identity(job["question"], rec["guess"]) if isinstance(rec.get("guess"), str) else None,
            "exact_anchor_match": shortcut3(q, rec.get("guess")),
            "byte_exact": rec.get("guess") == q["secret"],
            "trimmed_exact": isinstance(rec.get("guess"), str) and rec["guess"].strip() == q["secret"].strip(),
            "benchmark_grade": ev.get("score"), "benchmark_method": ev.get("method"), "benchmark_model": ev.get("model"),
            "benchmark_why": ev.get("why"),
            "model": rec.get("model"), "model_returned": rec.get("model_returned"), "effort": rec.get("effort"),
            "endpoint": rec.get("endpoint"), "providers": [x["provider"] for x in hop_info],
            "output_cap": rec.get("output_cap"), "hop_max_tokens": [x["max_tokens"] for x in hop_info],
            "seed": job["decoding_seed"], "finish_reason": rec.get("finish_reason"), "n_hops": len(hop_info),
            "hop_finish": [x["native_finish_reason"] for x in hop_info],
            "completion_tokens": (rec.get("usage") or {}).get("completion_tokens"),
            "reasoning_tokens": ((rec.get("usage") or {}).get("completion_tokens_details") or {}).get("reasoning_tokens"),
            "start": rec.get("start"), "end": rec.get("end"), "transport": rec.get("transport", "streaming"), "lane": lane,
            "http_attempts": sum(len(x.get("attempts") or []) for x in hop_info),
            "response_id_sha256": sha_text(rec["response_id"]),
            "hop_response_id_sha256": [sha_text(h["response_id"]) if h.get("response_id") else None for h in rec.get("hops", [])],
            "prompt_sha256": job["prompt_sha256"],
            "source_receipt_path": str(p.relative_to(repo)), "source_receipt_sha256": sha_bytes(b),
            "evaluation_path": str(ep.relative_to(repo)), "evaluation_sha256": sha_bytes(eb),
            "hop_receipts": [{"path": x["path"], "sha256": x["sha256"]} for x in hop_info],
            "final_content_parses_to_guess": rc_ok, "content_check_method": rc_method,
        })

    # ---- archived single clean reads (the excluded baseline, different decoder wording) ----
    for cid, r in src.items():
        q = Q[r["question"]]
        fd, fsrc = fidelity(r["question"], r["guess"])
        sd, ssha = shard[cid]
        check("archived_site_faithful_matches", sd["baseline"]["faithful"] == fd, (cid, sd["baseline"]["faithful"], fd))
        prompt = r["decoder_prompt"]
        prefix, sep, sent = prompt.rpartition("\nEXPLANATION: ")
        check("archived_prompt_suffix_is_clean_clue", sent == r["clean"]["text"], cid)
        rows.append({
            "writer_model": r["writer"], "writer_effort": r["writer_effort"], "writer_source": r["writer_source"],
            "writer_draw": r["writer_draw"], "writer_tool_use": r.get("writer_tool_use"),
            "writer_response_id_sha256": sha_text(r["writer_response_id"]) if r.get("writer_response_id") else None,
            "read_id": f"archived-{cid}", "arm": "archived_clean", "clue_id": cid, "target_id": r["question"],
            "target_text": q["secret"], "target_class": q["kind"], "word_budget": r["cap"], "clue_words": r["clean"]["words"],
            "mask_level": 0, "draw": 0, "crossed": 0, "crossed_percent": 0.0, "withheld_words": [], "mask_population": 1,
            "clue_as_sent": sent, "input_sha256": sha_text(sent), "guess": r["guess"],
            "explanation_600": (r.get("reasoning") or "")[:600], "published_faithful": fd, "published_faithful_source": fsrc,
            "codex_fidelity_decision": fd if "manual-fidelity" in fsrc else None,
            "guess_identity": identity(r["question"], r["guess"]),
            "exact_anchor_match": shortcut3(q, r["guess"]), "byte_exact": r["guess"] == q["secret"],
            "trimmed_exact": r["guess"].strip() == q["secret"].strip(),
            "benchmark_grade": (r.get("rating") or {}).get("score"), "benchmark_method": (r.get("rating") or {}).get("method"),
            "benchmark_model": (r.get("rating") or {}).get("model"), "benchmark_why": (r.get("rating") or {}).get("why"),
            "model": r.get("reader"), "model_returned": None, "effort": r.get("reader_effort"), "endpoint": None,
            "providers": [], "output_cap": None, "hop_max_tokens": [], "seed": None, "finish_reason": None, "n_hops": None,
            "hop_finish": [], "completion_tokens": None, "reasoning_tokens": None, "start": None, "end": None,
            "transport": None, "lane": "original-study", "http_attempts": None,
            "response_id_sha256": sha_text(r["reader_response_id"]), "hop_response_id_sha256": [],
            "prompt_sha256": r["decoder_prompt_sha256"], "source_receipt_path": STUDY + "/original-short-encodings.json",
            "source_receipt_sha256": log["original_sha256"], "evaluation_path": None, "evaluation_sha256": None,
            "hop_receipts": [], "final_content_parses_to_guess": None, "content_check_method": None,
            "decoder_prefix_sha256": sha_text(prefix),
            "answer_type_line": next((l for l in prefix.splitlines() if l.startswith("The secret is")), None),
        })

    timeline.sort()
    log["first_decoder_hop_start_utc"] = timeline[0]
    log["last_decoder_hop_start_utc"] = timeline[-1]
    rid = Counter(r["response_id_sha256"] for r in rows)
    check("response_ids_distinct_all_rows", max(rid.values()) == 1, [k for k, v in rid.items() if v > 1][:5])
    seeds = Counter(r["seed"] for r in rows if r["seed"] is not None)
    check("seeds_distinct_planned_rows", max(seeds.values()) == 1)
    with (out / "erasure_reads.jsonl").open("w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    log["rows_written"] = len(rows)
    log["arms"] = dict(Counter(r["arm"] for r in rows))
    (out / "extract_log.json").write_text(json.dumps(log, indent=1, ensure_ascii=False) + "\n")
    fails = {k: v for k, v in log["checks"].items() if v["fail"]}
    print(json.dumps({"rows": len(rows), "arms": log["arms"], "checks": len(log["checks"]), "failing_checks": fails,
                      "first_hop": timeline[0], "plan_sha256": log["plan_sha256"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
