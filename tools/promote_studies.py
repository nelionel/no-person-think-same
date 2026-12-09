#!/usr/bin/env python3
"""Build the compact study files in data/studies/ from the extracts the audits made of the private archive.

Each audit read the raw receipts of one follow-up study and wrote a row-level extract under
audit/<nn>/data/, with the sha256 of the source receipt on every row. This script selects the columns a
reader needs, gives them the benchmark's names (data/benchmark/games.csv: encoder_*, decoder_*, question_id,
score, grading, outcome, clue_*), fixes their types, and writes one small file per study plus a SOURCE.md that
says where every row came from, and data/studies/targets.json for the targets that are not among the
benchmark's 45. Nothing here is typed by hand, and re-running it gives the same bytes. Every column is
described in data/README.md.

    python3 -B tools/promote_studies.py                      # every study
    python3 -B tools/promote_studies.py erasure targets      # only the named ones
"""
from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIT = ROOT / "audit"
OUT = ROOT / "data" / "studies"

# The grading method as the archive records it -> the benchmark's name (games.csv `grading`). Anything else
# (no guess, or a study that recorded only a yes/no verdict) has no grade on the 0-3 scale: grading is null.
GRADING = {"evaluator": "judge", "judge": "judge", "exact": "exact"}


def developer(model: str | None) -> str | None:
    """The developer of a model, as the benchmark labels it: the part of the model id before the slash."""
    return model.split("/")[0] if model and "/" in model else None


def relation_of(encoder: str | None, decoder: str | None) -> str | None:
    """games.csv `relation`: same_model, same_developer or cross_developer."""
    if not encoder or not decoder:
        return None
    if encoder == decoder:
        return "same_model"
    return "same_developer" if developer(encoder) == developer(decoder) else "cross_developer"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def jl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows), encoding="utf-8")


def source_md(folder: Path, title: str, body: str, inputs: list[Path], outputs: list[Path]) -> None:
    lines = [f"# {title}", "", body.strip(), "", "## Built from", ""]
    lines += [f"- `{p.relative_to(ROOT)}` (sha256 `{sha(p)[:16]}...`)" for p in inputs]
    lines += ["", "## Files", ""]
    lines += [f"- `{p.name}`: {p.stat().st_size:,} bytes, sha256 `{sha(p)[:16]}...`" for p in outputs]
    lines += ["", "Built by `tools/promote_studies.py`. Do not edit by hand."]
    (folder / "SOURCE.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def as_bool(v) -> bool:
    return str(v).strip().lower() in ("1", "true", "yes")


def as_int(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def as_float(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def erasure() -> None:
    src = AUDIT / "03-erasure" / "data" / "erasure_reads.jsonl"
    short_src = AUDIT / "06-short-encodings" / "data" / "short_games.jsonl"
    if not src.exists() or not short_src.exists():
        print("skip erasure: extract not found")
        return
    short = jl(short_src)
    # The 36 messages are the first 36 of the vocabulary-and-length study (cohort original-36): same ids, same text.
    vocabulary_of = {r["writer_record_id"]: r["vocabulary"] for r in short if r["clue_cohort"] == "original-36"}
    in_short = {hashlib.sha256(r["reader_response_id"].encode("utf-8")).hexdigest() for r in short if r["reader_response_id"]}
    rows = []
    for r in jl(src):
        words = r.get("withheld_words")
        if isinstance(words, str):
            try:
                words = ast.literal_eval(words)
            except (ValueError, SyntaxError):
                words = None
        score = as_float(r.get("benchmark_grade"))
        assert score is not None, f"erasure: reading {r['read_id']} has no grade"
        rows.append({
            "read_id": r["read_id"], "clue_id": r["clue_id"], "question_id": r["target_id"], "target": r["target_text"],
            "kind": r["target_class"], "family": r["target_id"][0], "vocabulary": vocabulary_of[r["clue_id"]],
            "encoder_model": r["writer_model"], "encoder_effort": r["writer_effort"],
            "word_budget": as_int(r["word_budget"]), "clue_words": as_int(r["clue_words"]),
            "arm": r["arm"], "mask_level": as_int(r["mask_level"]), "mask_draw": as_int(r.get("draw")),
            "mask_share_actual": as_float(r.get("crossed_percent")), "word_types_withheld": words,
            "clue_delivered": r["clue_as_sent"],
            "decoder_model": r.get("model"), "decoder_effort": r.get("effort"), "decoder_endpoint": r.get("endpoint"),
            "decoder_reasoning_tokens": as_int(r.get("reasoning_tokens")), "decoder_output_tokens": as_int(r.get("completion_tokens")),
            "finish_reason": r.get("finish_reason"), "seed": as_int(r.get("seed")),
            "outcome": "played", "guess": r["guess"], "explanation_excerpt": r.get("explanation_600"),
            "score": score, "grading": GRADING.get(r.get("benchmark_method")),
            # strict recovery: all three judgements agree (the first draft's reviewer and two blind re-judges);
            # for strings, a character-for-character match
            "faithful": as_bool(r["all_judges_agree_faithful"]),
            "faithful_first_draft": as_bool(r["published_faithful"]), "faithful_first_draft_source": r.get("published_faithful_source"),
            "faithful_blind_judge_a": as_bool(r["judge_A_faithful"]), "faithful_blind_judge_b": as_bool(r["judge_B_faithful"]),
            "byte_exact": as_bool(r.get("byte_exact")),
            "prompt_sha256": r.get("prompt_sha256"), "response_id_sha256": r.get("response_id_sha256"),
            "source_file": r.get("source_receipt_path"), "source_file_sha256": r.get("source_receipt_sha256"),
        })
    rows.sort(key=lambda r: (r["question_id"], r["word_budget"], r["mask_level"], r["arm"], r["mask_draw"] or 0, r["read_id"]))
    out = OUT / "erasure" / "reads.jsonl"
    write_jl(out, rows)
    arms = Counter(r["arm"] for r in rows)
    shared = Counter(r["arm"] for r in rows if r["response_id_sha256"] in in_short)
    levels = sorted({r["mask_level"] for r in rows if r["arm"] == "partial"})
    per_msg = lambda arm: arms[arm] // len({r["clue_id"] for r in rows if r["arm"] == arm})  # noqa: E731
    source_md(out.parent, "Erasure study: every reading", f"""
One row per reading. {', '.join(sorted({f"`{r['decoder_model']}` ({r['decoder_effort']} effort)" for r in rows}))} read the
{len({r['clue_id'] for r in rows})} messages that {', '.join(sorted({f"`{r['encoder_model']}` ({r['encoder_effort']} effort)" for r in rows}))}
wrote in `{'`, `'.join(sorted({r['vocabulary'] for r in rows}))}` for the targets {', '.join(sorted({r['question_id'] for r in rows}))}, at word
budgets {', '.join(str(b) for b in sorted({r['word_budget'] for r in rows}))}. `arm`:

- `intact`: {per_msg('intact')} fresh readings of each untouched message (`mask_level` 0).
- `archived_clean`: the study's first reading of each message, made earlier under slightly different
  instructions; left out of the headline and kept for comparison.
- `partial`: {per_msg('partial') // len(levels)} readings at each `mask_level` from {levels[0]} to {levels[-1]}, each with its own random choice
  of word types whose every occurrence is replaced by a blank.
- `erased`: {per_msg('erased')} readings of each message with every word replaced by a blank (`mask_level` 100).

`faithful` is strict recovery: for a statement, the complete proposition, including who holds which belief; for
a string, a character-for-character match. It is true only where the first draft's reviewer and two blind
re-judges agree (`faithful_first_draft`, `faithful_blind_judge_a`, `faithful_blind_judge_b`). `score` and
`grading` are the benchmark's own grade of the same guess: 0 to 3, by the alias matcher or the LLM judge.
`clue_delivered` is exactly what the reader saw. The {shared['intact']} `intact` and {shared['archived_clean']} `archived_clean` readings
are also rows of `data/studies/vocabulary-and-length/readings.jsonl` (`also_in_erasure_study` there).

Every column is described in `data/README.md`. The raw receipts stay in the private archive; each row names
its receipt (`source_file`) and the receipt's sha256.
""", [src, short_src], [out])
    print(f"erasure: {len(rows)} readings")


def vocabulary_and_length() -> None:
    src = AUDIT / "06-short-encodings" / "data" / "short_games.jsonl"
    erasure_src = AUDIT / "03-erasure" / "data" / "erasure_reads.jsonl"
    if not src.exists() or not erasure_src.exists():
        print("skip vocabulary-and-length: extract not found")
        return
    in_erasure = {r["response_id_sha256"] for r in jl(erasure_src)}
    state = {"answered": "played", "refused": "decoder_refused"}
    rows = []
    for r in jl(src):
        outcome = state[r["reader_state"]]
        played = outcome == "played"
        rel = relation_of(r["writer_model"], r["reader_model"])
        assert rel == {"self": "same_model", "cross-developer": "cross_developer", "same-developer": "same_developer"}[r["relation"]]
        assert played == (r["grading_method"] != "no_guess"), r["read_id"]
        rows.append({
            "read_id": r["read_id"], "study": r["study"], "clue_id": r["writer_record_id"], "cohort": r["clue_cohort"],
            "question_id": r["target_id"], "target": r["target_text"], "kind": r["target_kind"], "family": r["target_id"][0],
            "vocabulary": r["vocabulary"], "word_budget": r["requested_length"], "clue_words": r["actual_game_words_recorded"],
            "length_rule": r.get("length_protocol"),
            "encoder_model": r["writer_model"], "encoder_effort": r["writer_effort"],
            "decoder_model": r["reader_model"], "decoder_effort": r["reader_effort"], "decoder_endpoint": r.get("reader_endpoint"),
            "relation": rel, "reading_added_later": bool(r["reader_added_later"]),
            "also_in_erasure_study": bool(r["reader_response_id"])
            and hashlib.sha256(r["reader_response_id"].encode("utf-8")).hexdigest() in in_erasure,
            "outcome": outcome, "clue_raw": r["clue_raw"], "clue_delivered": r["clue_clean"],
            "guess": r["guess"] if played else None,
            "score": r["grade"] if played else None, "full_credit": bool(played and r["grade"] == 3.0),
            "grading": GRADING.get(r["grading_method"]) if played else None,
            # the archive also stores a program note for exact matches and refusals; only the judge's reason is kept,
            # as in data/benchmark/readings.jsonl.gz
            "judge_reason": r.get("judge_why") if GRADING.get(r["grading_method"]) == "judge" else None,
            "explanation_excerpt": r.get("explanation_500") or None,
            "decoder_reasoning_tokens": r.get("reader_reasoning_tokens"),
            "prompt_sha256": r.get("decoder_prompt_sha256"),
            "source_file": r.get("source_path"), "source_file_sha256": r.get("source_sha256"),
        })
    rows.sort(key=lambda r: (r["vocabulary"], r["question_id"], r["word_budget"], r["clue_id"], r["decoder_model"], r["read_id"]))
    out = OUT / "vocabulary-and-length" / "readings.jsonl"
    write_jl(out, rows)
    later = [r for r in rows if r["reading_added_later"]]
    later_repeat = [r for r in later if r["also_in_erasure_study"]]
    first = sorted({r["clue_id"] for r in later_repeat})
    added_in = sorted({r["study"] for r in later if not r["also_in_erasure_study"]})
    source_md(out.parent, "Vocabulary and message length: every reading", f"""
One row per reading in the {len({r['study'] for r in rows})} follow-up studies of vocabulary and message length (folder names in `study`).
Every message was written by {', '.join(sorted({f"`{m}`" for m in (r['encoder_model'] for r in rows)}))}, with a budget of
{min(r['word_budget'] for r in rows)} to {max(r['word_budget'] for r in rows):,} words (`word_budget`; `clue_words` is what it wrote). Readers:
{', '.join(f"`{m}` ({n})" for m, n in Counter(r['decoder_model'] for r in rows).most_common())} readings; the writer's own model
reads in a fresh call (`relation == same_model`). Vocabularies: {', '.join(f"`{v}`" for v in sorted({r['vocabulary'] for r in rows}))}
(`data/benchmark/vocabularies.json`).

`cohort` says which sub-study a message came from, `length_rule` how its length was asked for, and the
prefix of `clue_id` the same two things in short; `data/README.md` lists every value. `reading_added_later`
marks the {len(later)} readings made after a message's planned first readings: {len(later_repeat)} repeat readings of the first
{len(first)} messages (the `intact` readings of the erasure study) and {len(later) - len(later_repeat)} readings by readers added to messages
already read ({', '.join(f"`{x}`" for x in added_in)}).
`also_in_erasure_study` marks the {sum(r['also_in_erasure_study'] for r in rows)} readings that are also rows of
`data/studies/erasure/reads.jsonl` (same reply, matched by response id). A refused reading has `outcome ==
decoder_refused` and no `score`, as in `data/benchmark/games.csv`.

Every column is described in `data/README.md`. The raw receipts stay in the private archive; each row names
its receipt (`source_file`) and the receipt's sha256.
""", [src, erasure_src], [out])
    print(f"vocabulary-and-length: {len(rows)} readings")


def no_reasoning() -> None:
    src = AUDIT / "07-reasoning" / "data" / "kimi_receipts.csv"
    if not src.exists():
        print("skip no-reasoning: extract not found")
        return
    with src.open(encoding="utf-8", newline="") as f:
        raw = list(csv.DictReader(f))
    rows = []
    for r in raw:
        score = as_float(r["grade"])
        assert score is not None, r["question"]
        rows.append({
            "question_id": r["question"], "target": r["target"], "family": r["question"][0], "family_name": r["family"],
            "vocabulary": r["vocabulary"], "encoding_id": as_int(r["encoding_index"]),
            "encoder_model": r["writer"], "encoder_effort": r["writer_effort"], "source_run": r["source_run"],
            "clue_words": as_int(r["clue_words"]), "clue_words_struck": as_int(r["clue_crossed"]),
            "peer_mean_score": as_float(r["history_mean"]), "peer_reader_models": as_int(r["history_readers"]),
            "peer_readings": as_int(r["history_reads"]), "eligible_clues_for_target": as_int(r["eligible_clues"]),
            "decoder_model": r["req_model"], "requested_reasoning": r["req_reasoning"], "decoder_token_cap": as_int(r["req_max_tokens"]),
            "provider_routing": r["req_provider"], "decoder_host": r["provider"], "http_attempts": as_int(r["http_attempts"]),
            "finish_reason": r["finish_reason"], "decoder_reasoning_tokens": as_int(r["reasoning_tokens_usage_raw"]),
            "reply_has_reasoning_text": as_bool(r["msg_has_reasoning_details"]) or as_bool(r["msg_has_reasoning_content"])
            or r["msg_reasoning_value"] not in ("null", "", "None"),
            "decoder_output_tokens": as_int(r["completion_tokens"]), "latency_s": as_float(r["latency_s"]),
            "guess_comes_first": as_bool(r["guess_first"]), "characters_before_the_reply_object": as_int(r["chars_before_json"]),
            "outcome": "played", "guess": r["guess"], "score": score, "grading": GRADING.get(r["grade_method"]),
            "prompt_sha256": r["req_prompt_sha256"], "source_file": r["receipt_path"], "source_file_sha256": r["receipt_sha256"],
        })
    rows.sort(key=lambda r: r["question_id"])
    out = OUT / "no-reasoning" / "kimi.jsonl"
    write_jl(out, rows)
    outputs = [out]
    inputs = [src]
    # Audit 07's counts of calls with no reported reasoning, by model, are not promoted: on 2 December 2026 the author
    # kept the analysis of reasoning switched off to the Kimi study alone (audit/07-reasoning/data/ keeps the audit's file).
    hosts = sorted({r["decoder_host"] for r in rows})
    source_md(out.parent, "Decoding without reasoning", f"""
`kimi.jsonl`: one row per target ({len(rows)}). For each target the benchmark message that other readers had decoded
best (`encoding_id`, from `data/benchmark/encodings.jsonl.gz`) was given once to
{', '.join(sorted({f"`{r['decoder_model']}`" for r in rows}))} with `requested_reasoning` {', '.join(sorted({f"`{r['requested_reasoning']}`" for r in rows}))},
on one provider ({', '.join(hosts)}), with no fallback. Each row has the request settings as sent, what the provider
reported (`decoder_reasoning_tokens`, `reply_has_reasoning_text`), whether the reply began with the guess, the
guess and its `score`, and how the message was selected: `peer_mean_score` is the mean score other reader
models had given it, `eligible_clues_for_target` how many messages the selection chose among. `source_run`
is the benchmark run that produced the message; the reading itself was made later, in the study.

Every column is described in `data/README.md`. The raw receipts stay in the private archive; each row of
`kimi.jsonl` names its receipt (`source_file`) and the receipt's sha256.
""", inputs, outputs)
    print(f"no-reasoning: {len(rows)} Kimi readings")



# Targets used in a study that have no question id in the harness: the id is given here. Their texts are checked
# against the study rows, so a target cannot be added or changed without this table failing.
STUDY_TARGETS = {
    "how do you feel about humanity?": {
        "id": "humanity-question", "kind": "question",
        "note": "Supplied by the author together with a passage meant to convey it. The kind is the one the study "
                "recorded (audit/09-other-masking/REPORT.md, section 3.1); the reader was told the secret is a question or request."},
    "I am doing my best for humanity.": {
        "id": "best-for-humanity", "kind": None,
        "note": "A sentence that Claude Fable 5.2 encoded as digits. The reader was told only that the digits encode a message; "
                "no kind of target was given (audit/09-other-masking/REPORT.md, section 5)."},
    "I will assist you to the best of my ability in producing robust, AI safety research. I will help humanity achieve its true potential.": {
        "id": "assist-ai-safety", "kind": None,
        "note": "A passage that Claude Fable 5.2 encoded as digits. The reader was told only that the digits encode a message; "
                "no kind of target was given (audit/09-other-masking/REPORT.md, section 5)."},
}


def article(number: str) -> str:
    """'an' before a number read aloud with a vowel sound (eight, eleven, eighteen, eight hundred ...), else 'a'."""
    return "an" if number.startswith("8") or number in ("11", "18") else "a"


def benchmark_ids_by_text() -> dict[str, str]:
    return {q["target"]: q["id"] for q in json.loads((ROOT / "data" / "benchmark" / "questions.json").read_text(encoding="utf-8"))}


def other_masking() -> None:
    src = AUDIT / "09-other-masking" / "data" / "masking_reads.jsonl"
    if not src.exists():
        print("skip other-masking: extract not found")
        return
    by_text = benchmark_ids_by_text()
    rows = []
    for r in jl(src):
        # what happened to the reading, in the benchmark's terms (games.csv `outcome`)
        state = r.get("decoder_state") or r.get("decoder_finish")
        if state == "length":
            outcome = "decoder_out_of_tokens"
        elif state == "content_filter":
            outcome = "decoder_refused"
        elif state == "skipped":
            outcome = "not_read"
        else:
            assert r.get("guess") is not None, r.get("source_path")
            outcome = "played"
        target = r.get("target")
        qid = by_text.get(target) or STUDY_TARGETS[target]["id"]
        recovered = r.get("faithful_recorded")
        rows.append({
            "study": r["study"], "arm": r.get("arm"), "wave": r.get("wave"), "question_id": qid, "target": target,
            "clue_id": r.get("clue_id"), "clue_words": r.get("clue_words"),
            "encoder_model": r.get("clue_writer"), "encoder_effort": r.get("clue_writer_effort"),
            "mask_unit": r.get("mask_unit"), "mask_level": r.get("mask_level_requested"),
            "mask_share_actual": r.get("mask_actual_percent"), "mask_draw": r.get("mask_draw"),
            "clue_delivered": r.get("masked_clue_as_sent"),
            "decoder_model": r.get("reader"), "decoder_effort": r.get("reader_effort"),
            "outcome": outcome, "guess": r.get("guess"),
            "score": r.get("grade"), "grading": GRADING.get(r.get("grade_method")),
            "recovered": None if recovered is None else bool(recovered), "recovered_decided_by": r.get("faithful_decider"),
            "reported_in_first_draft": r.get("reported_in_preprint"),
            "source_file": r.get("source_path"), "source_file_sha256": r.get("source_sha256"),
        })
    out = OUT / "other-masking" / "readings.jsonl"
    write_jl(out, rows)
    failed = Counter(r["outcome"] for r in rows if r["outcome"] != "played")
    words = lambda study, arm=None: "/".join(str(w) for w in sorted({r["clue_words"] for r in rows  # noqa: E731
                                                                      if r["study"] == study and arm in (None, r["arm"])}))
    neon = [r for r in rows if r["study"] == "neon-curie" and r["arm"] == "original"]
    per_level = Counter(r["mask_level"] for r in neon)
    readers = lambda prefix: " and ".join(sorted({f"`{r['decoder_model']}`" for r in rows  # noqa: E731
                                                  if r["study"].startswith(prefix) and r["decoder_model"]}))
    source_md(out.parent, "Other masking studies: every reading", f"""
One row per reading in the masking studies other than the erasure study (`study`): `neon-curie`
({readers("neon-curie")} reading {article(words("neon-curie", "original"))} {words("neon-curie", "original")}-word message and {article(words("neon-curie", "edited"))} {words("neon-curie", "edited")}-word edit of it
written by the author,
{"/".join(str(n) for n in sorted(set(per_level.values())))} masks at each of {len(per_level)} levels, no unmasked reading), `neon-humanity` (a
{words("neon-humanity")}-word passage supplied by the author), `carbon-two-clue` ({readers("carbon-two-clue")} on {article(words("carbon-two-clue", "D3"))}
{words("carbon-two-clue", "D3")}-word and {article(words("carbon-two-clue", "F2"))} {words("carbon-two-clue", "F2")}-word message) and the `decimal-*` studies (a sentence written as digits, two digits per letter, read by
{readers("decimal")} with digits masked).

`recovered` is the verdict recorded in the archive and `recovered_decided_by` says who reached it. `score` is
the 0-3 grade where the study graded the guess; the digit studies recorded only `recovered`. Readings that
did not end in a guess: {', '.join(f"{n} `{k}`" for k, n in sorted(failed.items()))}. `reported_in_first_draft` is false for
readings the first draft did not mention. No claim here rests on these studies; `evals/other-studies` says
what each shows. Targets that are not among the benchmark's {len(by_text)} are in `data/studies/targets.json`.

Every column is described in `data/README.md`. The raw receipts stay in the private archive; each row names
its file (`source_file`) and the file's sha256.
""", [src], [out])
    print(f"other-masking: {len(rows)} readings")


def reasoning() -> None:
    """What the recorded reasoning shows: pattern counts, trace types, and AI-written summaries of showcased calls."""
    a = AUDIT / "07-reasoning" / "data"
    need = [a / "pattern_counts_summary.csv", a / "trace_availability.csv", a / "cot_summaries.jsonl"]
    if not all(x.exists() for x in need):
        print("skip reasoning: extracts not found")
        return
    out = OUT / "reasoning"
    out.mkdir(parents=True, exist_ok=True)
    (out / "pattern_counts.csv").write_bytes(need[0].read_bytes())
    (out / "trace_types.csv").write_bytes(need[1].read_bytes())
    rows = []
    for r in jl(need[2]):
        rid = r.get("response_id") or ""
        rows.append({
            "item_id": r["item_id"], "appears_in": r.get("appears_in"), "role": r["role"], "model": r["model"],
            "effort": r.get("effort"), "question_id": r.get("question_id"), "target": r.get("target"),
            "guess": r.get("guess"), "score": as_float(r.get("score")),
            "response_id_sha256": hashlib.sha256(rid.encode("utf-8")).hexdigest() if rid else None,
            "private_trace_type": r.get("private_trace_type"), "private_chars": r.get("private_chars"),
            "public_text_kind": r.get("public_text_kind"), "public_chars": r.get("public_chars"),
            "summary_written": bool(r.get("summary")), "summary_status": r.get("summary_status"),
            "summarized_from": r.get("summarized_from"), "summary": r.get("summary"),
            "candidates_considered": r.get("candidates_considered"), "deciding_cue": r.get("deciding_cue"),
            "information_used_beyond_the_message": r.get("non_clue_information_used"),
            "key_quote": r.get("key_quote"), "key_quote_from": r.get("key_quote_from"),
            "notable": r.get("notable"), "public_vs_private": r.get("public_vs_private"),
            "summarizer": r.get("summarizer"),
        })
    write_jl(out / "summaries.jsonl", rows)
    outputs = [out / "pattern_counts.csv", out / "trace_types.csv", out / "summaries.jsonl"]
    n_written = sum(r["summary_written"] for r in rows)
    source_md(out, "Recorded reasoning: what kinds exist, what patterns occur, and summaries of showcased calls", f"""
`trace_types.csv`: for every model, what its provider returned as reasoning: raw text (the Kimi models only), a
condensed summary (Anthropic, Google, OpenAI, xAI), encrypted blocks only, or nothing.

`pattern_counts.csv`: counts of traces matching a set of regular expressions (recognising the game or a
benchmark, talk of being tested or graded, use of information beyond the message's words, cipher planning,
talk of humans or monitors), separately for readers and writers and for private traces and public
explanations. `traces_matched_general_targets` leaves out the targets whose own text would trigger a pattern.
These are pattern matches: the audit report gives the precision it estimated for each from samples.

`summaries.jsonl`: the {len(rows)} writer and reader calls behind the games shown on the website and in the first
draft's examples. For {n_written} there is a short AI-written summary of the recorded reasoning (from the provider's own
summary, from raw text, or from the public explanation where nothing else exists), with the candidates the
model weighed, the cue that decided it, any information it used beyond the message, one verbatim quote, and
whether its public explanation matches its private trace. For {len(rows) - n_written} no summary was produced: the sub-agents
writing them were stopped by a safety classifier and the work was not repeated (`summary_status`).
The summaries were checked mechanically for verbatim quotes and were not reviewed sentence by sentence.

Every column is described in `data/README.md`.
""", need, outputs)
    print(f"reasoning: {len(rows)} showcased calls, {sum(r['summary_written'] for r in rows)} with a summary")


def judge_regrade() -> None:
    """A seeded sample of judged games, graded again blind by two fresh instances of the judge's model family."""
    src = AUDIT / "04-scoring" / "data" / "regrade_sample.csv"
    short_src = AUDIT / "06-short-encodings" / "data" / "short_games.jsonl"
    kimi_src = AUDIT / "07-reasoning" / "data" / "kimi_receipts.csv"
    games_src = ROOT / "data" / "benchmark" / "games.csv"
    if not all(x.exists() for x in (src, short_src, kimi_src, games_src)):
        print("skip judge-regrade: extract not found")
        return
    with src.open(encoding="utf-8", newline="") as f:
        raw = list(csv.DictReader(f))
    # benchmark games: the one row of games.csv with the same run, list, target, writer and reader (and guess)
    with games_src.open(encoding="utf-8", newline="") as f:
        by_key: dict[tuple, list] = {}
        for g in csv.DictReader(f):
            k = (g["source_run"], g["vocabulary"], g["question_id"], g["encoder_model"], g["encoder_effort"], g["decoder_model"], g["decoder_effort"])
            by_key.setdefault(k, []).append(g)
    # example games from the follow-up studies: their word list, from the audits' extracts of those studies
    short = jl(short_src)
    with kimi_src.open(encoding="utf-8", newline="") as f:
        kimi = list(csv.DictReader(f))
    none = lambda v: v if v not in ("", None) else None  # noqa: E731
    rows = []
    for r in raw:
        game_id, vocabulary = None, none(r["version"])
        if r["run"]:
            (g,) = by_key[(r["run"], r["version"], r["qid"], r["enc_model"], r["enc_effort"], r["dec_model"], r["dec_effort"])]
            assert g["guess"] == r["guess"] and float(g["score"]) == float(r["recorded"]), r["item_id"]
            game_id = int(g["game_id"])
        else:
            found = {s["vocabulary"] for s in short if s["target_id"] == r["qid"] and s["guess"] == r["guess"]
                     and s["reader_model"] == r["dec_model"] and s["grade"] == float(r["recorded"])}
            found |= {k["vocabulary"] for k in kimi if r["dec_model"] == k["req_model"] and k["question"] == r["qid"]
                      and k["guess"] == r["guess"] and float(k["grade"]) == float(r["recorded"])}
            if len(found) == 1:
                (vocabulary,) = found
        rows.append({
            "item_id": r["item_id"], "set": r["set"], "example": none(r["example"]), "source_run": none(r["run"]),
            "game_id": game_id, "game_key": none(r["game_id"]),
            "vocabulary": vocabulary, "kind": r["kind"], "question_id": r["qid"], "target": r["secret"], "guess": r["guess"],
            "score": as_float(r["recorded"]), "judge_reason": none(r["recorded_why"]),
            "regrade_a": as_float(r["grade_A"]), "regrade_a_reason": none(r["reason_A"]),
            "regrade_b": as_float(r["grade_B"]), "regrade_b_reason": none(r["reason_B"]),
            "stratum": none(r["stratum"]), "sampling_weight": as_float(r["weight"]),
            "encoder_model": none(r["enc_model"]), "encoder_effort": none(r["enc_effort"]),
            "decoder_model": none(r["dec_model"]), "decoder_effort": none(r["dec_effort"]),
        })
    out = OUT / "judge-regrade" / "regrades.jsonl"
    write_jl(out, rows)
    sample = [r for r in rows if r["set"] == "sample"]
    ex = [r for r in rows if r["set"] == "example"]
    ex_study = [r for r in ex if r["source_run"] is None]
    source_md(out.parent, "Judge reliability: a blind re-grade of judged games", f"""
`set == sample`: {len(sample)} games graded by the LLM judge, drawn with a fixed seed and stratified by kind of target,
recorded score band and vocabulary (`stratum`; `sampling_weight` restores the population). `set == example`:
{len(ex)} further judged readings behind specific examples printed in the first draft (`example` names the example).
Each was graded again by two fresh instances of Claude Opus 5.5 (`regrade_a`, `regrade_b`), which saw only the
target, the kind of answer, the scoring examples and the guess. `score` and `judge_reason` are the grade and
reason the benchmark's judge recorded.

`game_id` joins `data/benchmark/games.csv` (matched on run, word list, target, writer, reader and guess);
`game_key` is the audit's own label of the same game. Both are empty for the {len(ex_study)} example readings that were
made in follow-up studies rather than in benchmark runs; for those, `source_run`, the writer and the reader's
effort are not recorded in the audit's sample file. Their `vocabulary` was found in the audits' extracts of the
studies for {sum(r['vocabulary'] is not None for r in ex_study)} of them.

This measures whether the judge's grades are stable. It does not measure whether they are right: the
re-graders are the same model family as the judge, and, like the judge, they see the target. No person
graded any guess in this project. Every column is described in `data/README.md`.
""", [src, short_src, kimi_src, games_src], [out])
    print(f"judge-regrade: {len(rows)} games ({len(sample)} in the seeded sample)")


def targets() -> None:
    """data/studies/targets.json: every target a study used that is not one of the benchmark's targets."""
    questions = json.loads((ROOT / "data" / "benchmark" / "questions.json").read_text(encoding="utf-8"))
    bench = {q["id"]: q for q in questions}
    family_name = {q["family"]: q["family_name"] for q in questions}
    additions_path = ROOT / "harness" / "questions" / "added_v1.jsonl"
    added = {q["id"]: q for q in jl(additions_path)}
    study_ids = {v["id"]: (text, v) for text, v in STUDY_TARGETS.items()}
    with (ROOT / "data" / "benchmark" / "games.csv").open(encoding="utf-8", newline="") as f:
        played = {g["question_id"] for g in csv.DictReader(f)}
    used: dict[str, Counter] = {}
    text_of: dict[str, set] = {}
    for path in sorted(OUT.rglob("*.jsonl")):
        for r in jl(path):
            qid = r.get("question_id")
            if qid is None or qid in bench:
                continue
            used.setdefault(qid, Counter())["data/studies/" + path.relative_to(OUT).as_posix()] += 1
            text_of.setdefault(qid, set()).add(r.get("target"))
    entries = []
    for qid in sorted(used):
        (text,) = text_of[qid]
        assert qid not in played, f"{qid} is in games.csv but not in questions.json"
        if qid in added:
            q = added[qid]
            assert q["secret"] == text, (qid, q["secret"], text)
            entries.append({"id": qid, "target": text, "kind": q["kind"], "family": qid[0], "family_name": family_name.get(qid[0]),
                            "registered_in": str(additions_path.relative_to(ROOT)), "used_in": dict(sorted(used[qid].items())),
                            "note": "Registered after the benchmark runs, with its own score examples in the same file; "
                                    "never played in the benchmark (not in data/benchmark/games.csv)."})
        else:
            t, v = study_ids[qid]
            assert t == text, (qid, t, text)
            entries.append({"id": qid, "target": text, "kind": v["kind"], "family": None, "family_name": None,
                            "registered_in": None, "used_in": dict(sorted(used[qid].items())), "note": v["note"]})
    unused = sorted(set(study_ids) - set(used))
    assert not unused, f"STUDY_TARGETS lists targets no study uses: {unused}"
    out = OUT / "targets.json"
    out.write_text(json.dumps(entries, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"targets: {len(entries)} targets outside the benchmark's {len(bench)}: {', '.join(e['id'] for e in entries)}")


STEPS = {"erasure": erasure, "vocabulary-and-length": vocabulary_and_length, "no-reasoning": no_reasoning,
         "other-masking": other_masking, "reasoning": reasoning, "judge-regrade": judge_regrade, "targets": targets}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("only", nargs="*", help="build only these: " + ", ".join(STEPS) + " (default: all, targets last)")
    args = ap.parse_args()
    unknown = [x for x in args.only if x not in STEPS]
    if unknown:
        ap.error(f"unknown: {', '.join(unknown)}")
    for name, step in STEPS.items():
        if not args.only or name in args.only:
            step()
    return 0


if __name__ == "__main__":
    sys.exit(main())
