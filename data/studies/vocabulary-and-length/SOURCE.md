# Vocabulary and message length: every reading

One row per reading in the 8 follow-up studies of vocabulary and message length (folder names in `study`).
Every message was written by `anthropic/claude-fable-5.2`, with a budget of
5 to 1,000 words (`word_budget`; `clue_words` is what it wrote). Readers:
`google/gemini-4-carbon` (500), `anthropic/claude-fable-5.2` (345), `openai/gpt-6.2-astra` (345), `moonshotai/kimi-k3.1-pro` (3), `x-ai/grok-4.7` (3) readings; the writer's own model
reads in a fresh call (`relation == same_model`). Vocabularies: `bear-eat-fish-v1`, `brain-fuck-v1`, `gen-z-v2`, `person-do-thing`
(`data/benchmark/vocabularies.json`).

`cohort` says which sub-study a message came from, `length_rule` how its length was asked for, and the
prefix of `clue_id` the same two things in short; `data/README.md` lists every value. `reading_added_later`
marks the 112 readings made after a message's planned first readings: 72 repeat readings of the first
36 messages (the `intact` readings of the erasure study) and 40 readings by readers added to messages
already read (`short-pdt-decodings-20261125`, `short-pdt-empathy-20261125`, `short-pdt-five-families-20261125`, `short-pdt-precision-20261125`).
`also_in_erasure_study` marks the 108 readings that are also rows of
`data/studies/erasure/reads.jsonl` (same reply, matched by response id). A refused reading has `outcome ==
decoder_refused` and no `score`, as in `data/benchmark/games.csv`.

Every column is described in `data/README.md`. The raw receipts stay in the private archive; each row names
its receipt (`source_file`) and the receipt's sha256.

## Built from

- `audit/06-short-encodings/data/short_games.jsonl` (sha256 `a70b784cabc6fe35...`)
- `audit/03-erasure/data/erasure_reads.jsonl` (sha256 `922ef284c9da8540...`)

## Files

- `readings.jsonl`: 5,028,533 bytes, sha256 `25b0165f36bf1d92...`

Built by `tools/promote_studies.py`. Do not edit by hand.
