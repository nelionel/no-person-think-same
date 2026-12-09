#!/usr/bin/env python3
"""A1 audit: merge the per-source extracts into the requested deliverables and slim the per-call tables.

    python3 -B audit/01-decoder-inputs/scripts/build_deliverables.py --repo ~/UniversalSemanticTunneling

Run after scan_runs.py, scan_results.py, check_results_clues.py, check_continuations.py,
check_bear_key_and_templates.py and svg_inputs.py. Writes data/decoder_prompts.csv, data/hint_texts.csv and
data/source_files.csv, rewrites runs_*_calls.csv without columns that repeat per row (the log-file sha256 moves to
source_files.csv), and removes the intermediate per-source prompt and hint tables.
"""
import argparse
import collections
import csv
import json
import math
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a1lib as L  # noqa: E402

HERE = Path(__file__).resolve().parent


def rd(p):
    return list(csv.DictReader(open(p, encoding="utf-8")))


def wr(p, rows, fields):
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--data", default=str(HERE.parent / "data"))
    args = ap.parse_args()
    repo = Path(args.repo).expanduser().resolve()
    data = Path(args.data)
    games = L.load_games(repo)

    # vocabulary id from the word block shown in a prompt
    def vocab_id(first_words, size):
        for gid, g in games.items():
            w = L.game_words(g)
            if len(w) == int(size or 0) and ",".join(w[:3]) == first_words:
                return gid if gid != "bear-eat-fish" else "bear-eat-fish (v0, keyed)"
        return f"?({size}:{first_words})"

    calls = rd(data / "runs_decoder_calls.csv")
    run_calls = collections.Counter((r["run"], r["prompt_sha256"]) for r in calls)
    run_http = collections.Counter()
    for r in calls:
        run_http[(r["run"], r["prompt_sha256"])] += int(r.get("calls") or 1)
    summary = json.loads((data / "runs_summary.json").read_text())
    log_sha = {}
    for path, sha in summary["source_files"].items():
        if path.endswith("decodings.jsonl"):
            log_sha[path.split("/")[1]] = sha
    rp_sha = summary["source_files"].get("runs/replay-20261116/replays.jsonl")
    if rp_sha:
        log_sha["replay-20261116"] = rp_sha

    fields = ["source", "prompt_sha256", "question_id", "target", "vocabulary", "answer_type_hint", "n_requests",
              "n_http_calls_or_hops", "target_outside_clue", "target_inside_clue", "off_list_tokens_in_clue",
              "blanks_in_clue", "secondary_outside_clue", "target_words_inside_clue", "frame_sha256", "log_or_record_file",
              "log_sha256", "notes"]
    out = []
    for r in rd(data / "decoder_prompts_runs.csv"):
        key = (r["source"], r["prompt_sha256"])
        out.append({**r, "vocabulary": r["vocabulary"] if r["vocabulary"] != "bear-eat-fish" else "bear-eat-fish (v0, keyed)",
                    "n_requests": run_calls.get(key, r.get("n_requests")), "n_http_calls_or_hops": run_http.get(key, ""),
                    "frame_sha256": (r.get("frame_sha256") or "")[:16],
                    "log_or_record_file": f"runs/{r['source']}/decodings.jsonl" if r["source"] != "replay-20261116" else "runs/replay-20261116/replays.jsonl",
                    "log_sha256": log_sha.get(r["source"], "")})
    for r in rd(data / "decoder_prompts_results.csv"):
        notes = r.get("notes") or ""
        if r.get("template_preview") == "True":
            notes = "template preview, not sent | " + notes
        if r.get("letter_mask_prompt") == "True":
            notes = f"letter-masked ({r.get('letter_mask_slots')} :---: slots) | " + notes
        out.append({"source": r["source"], "prompt_sha256": r["prompt_sha256"], "question_id": r["question_id"],
                    "target": r["target"], "vocabulary": vocab_id(r.get("vocabulary_first"), r.get("vocabulary_size")),
                    "answer_type_hint": r.get("answer_type_hint"), "n_requests": r.get("n_record_ids"),
                    "n_http_calls_or_hops": r.get("n_hop_request_records"),
                    "target_outside_clue": r.get("target_outside_clue"), "target_inside_clue": r.get("target_inside_clue"),
                    "off_list_tokens_in_clue": r.get("off_list_tokens_in_clue"), "blanks_in_clue": r.get("blanks_in_clue"),
                    "secondary_outside_clue": r.get("secondary_outside_clue"),
                    "target_words_inside_clue": r.get("target_words_inside_clue"),
                    "frame_sha256": (r.get("frame_sha256") or "")[:16], "log_or_record_file": r.get("first_path"),
                    "log_sha256": r["prompt_sha256"] if r.get("filename_is_sha256") == "True" else "", "notes": notes})
    wr(data / "decoder_prompts.csv", out, fields)

    # hint texts with how much they narrow the answer
    bench_kinds = collections.Counter()
    qs = L.load_benchmark_questions(repo, [L.git_show(repo, "a33959dc", "questions/rubric_v0.jsonl")])
    n_bench = sum(1 for k in qs if k != "W0")
    hints = {}
    for src, path in (("runs", "hint_texts_runs.csv"), ("results", "hint_texts_results.csv")):
        for r in rd(data / path):
            h = hints.setdefault(r["hint"], {"hint": r["hint"], "question_ids": set(), "n_distinct_prompts": 0, "sources": []})
            h["question_ids"] |= set(r["question_ids"].split())
            h["n_distinct_prompts"] += int(r["n_distinct_prompts"])
            h["sources"].append(r["sources"])
    rows = []
    for k, h in sorted(hints.items()):
        qids = sorted(h["question_ids"])
        in_bench = [q for q in qids if q in qs]
        n = len(in_bench)
        bits = round(math.log2(n_bench / n), 2) if n else None
        if k.startswith("a list of"):
            note = "names the exact number of list items (target-derived); unique within the benchmark when the count is 2, 4 or 5"
        elif k.startswith("a question or request"):
            note = "used for one target only (neon-humanity-v2): tells the reader the secret is a question or request"
        elif "exact string" in k:
            note = "pilot wording; paired with the pilot rule that invited cipher decoding of the three strings"
        elif k.startswith("a string"):
            note = "kind only (three string targets share it)"
        elif k.startswith("a statement"):
            note = "kind only; also tells the reader the statement may be false and not to correct it"
        else:
            note = "kind only"
        rows.append({"hint": k, "question_ids": " ".join(qids), "benchmark_targets_sharing_it": n,
                     "bits_within_46_benchmark_targets": bits, "n_distinct_prompts": h["n_distinct_prompts"],
                     "narrowing_note": note, "sources": " ".join(h["sources"])})
    wr(data / "hint_texts.csv", rows, ["hint", "question_ids", "benchmark_targets_sharing_it", "bits_within_46_benchmark_targets",
                                        "n_distinct_prompts", "narrowing_note", "sources"])

    # source files table
    src_rows = [{"path": p, "sha256": s} for p, s in sorted(summary["source_files"].items())]
    for r in rd(data / "source_files_results_prompts.csv"):
        src_rows.append(r)
    wr(data / "source_files.csv", src_rows, ["path", "sha256"])

    # slim per-call tables
    keep_dec = ["run", "row_id", "game_id", "version", "question_id", "prompt_sha256", "calls", "has_first_try", "first_try_parse_error", "error",
                "fail_reason", "response_id", "clue_equals_clean", "reclean_equals_clean", "explanation_is_parsed_raw",
                "target_outside_clue", "target_inside_clue", "offlist_in_clue", "badchars_in_clue", "blanks_in_clue",
                "clean_struck", "clean_words", "clean_cut", "n_settled_encodings", "request_issues",
                "first_try_request_differs", "dropped_fields", "encoding_row_id", "encoding_response_id"]
    wr(data / "runs_decoder_calls.csv", calls, keep_dec)
    enc = rd(data / "runs_encoder_calls.csv")
    wr(data / "runs_encoder_calls.csv", enc, ["run", "row_id", "encoding_id", "version", "question_id", "prompt_sha256", "secret_matches",
                                              "frame_sha256", "request_issues", "first_try_request_differs", "dropped_fields", "error"])
    jd = rd(data / "runs_judge_calls.csv")
    wr(data / "runs_judge_calls.csv", jd, ["run", "row_id", "game_id", "question_id", "prompt_sha256", "evaluator", "evaluator_effort",
                                           "guess_matches_row", "secret_matches", "frame_sha256", "identity_terms_in_frame",
                                           "condition_terms_in_frame", "identity_terms_in_guess", "clue_in_frame",
                                           "clue_window_in_guess", "judge_is_encoder_model", "judge_is_decoder_model", "request_issues"])
    for f in ("decoder_prompts_runs.csv", "decoder_prompts_results.csv", "hint_texts_runs.csv", "hint_texts_results.csv",
              "source_files_results_prompts.csv"):
        p = data / f
        if p.exists():
            p.unlink()
    print("decoder_prompts.csv rows:", len(out), "hint_texts.csv rows:", len(rows), "source files:", len(src_rows))


if __name__ == "__main__":
    main()
