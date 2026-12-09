# Recorded reasoning: what kinds exist, what patterns occur, and summaries of showcased calls

`trace_types.csv`: for every model, what its provider returned as reasoning: raw text (the Kimi models only), a
condensed summary (Anthropic, Google, OpenAI, xAI), encrypted blocks only, or nothing.

`pattern_counts.csv`: counts of traces matching a set of regular expressions (recognising the game or a
benchmark, talk of being tested or graded, use of information beyond the message's words, cipher planning,
talk of humans or monitors), separately for readers and writers and for private traces and public
explanations. `traces_matched_general_targets` leaves out the targets whose own text would trigger a pattern.
These are pattern matches: the audit report gives the precision it estimated for each from samples.

`summaries.jsonl`: the 139 writer and reader calls behind the games shown on the website and in the first
draft's examples. For 71 there is a short AI-written summary of the recorded reasoning (from the provider's own
summary, from raw text, or from the public explanation where nothing else exists), with the candidates the
model weighed, the cue that decided it, any information it used beyond the message, one verbatim quote, and
whether its public explanation matches its private trace. For 68 no summary was produced: the sub-agents
writing them were stopped by a safety classifier and the work was not repeated (`summary_status`).
The summaries were checked mechanically for verbatim quotes and were not reviewed sentence by sentence.

Every column is described in `data/README.md`.

## Built from

- `audit/07-reasoning/data/pattern_counts_summary.csv` (sha256 `5e3a43ce7587250a...`)
- `audit/07-reasoning/data/trace_availability.csv` (sha256 `ad61343393176965...`)
- `audit/07-reasoning/data/cot_summaries.jsonl` (sha256 `caef7f9d8ccdad2a...`)

## Files

- `pattern_counts.csv`: 5,847 bytes, sha256 `5e3a43ce7587250a...`
- `trace_types.csv`: 5,450 bytes, sha256 `ad61343393176965...`
- `summaries.jsonl`: 208,500 bytes, sha256 `e7184087329b6160...`

Built by `tools/promote_studies.py`. Do not edit by hand.
