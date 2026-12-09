# Erasure study: every reading

One row per reading. `google/gemini-4-carbon` (high effort) read the
36 messages that `anthropic/claude-fable-5.2` (max effort)
wrote in `person-do-thing` for the targets D3, F1, F2, H1, H2, H3, at word
budgets 25, 50, 100, 250, 500, 1000. `arm`:

- `intact`: 2 fresh readings of each untouched message (`mask_level` 0).
- `archived_clean`: the study's first reading of each message, made earlier under slightly different
  instructions; left out of the headline and kept for comparison.
- `partial`: 5 readings at each `mask_level` from 10 to 90, each with its own random choice
  of word types whose every occurrence is replaced by a blank.
- `erased`: 5 readings of each message with every word replaced by a blank (`mask_level` 100).

`faithful` is strict recovery: for a statement, the complete proposition, including who holds which belief; for
a string, a character-for-character match. It is true only where the first draft's reviewer and two blind
re-judges agree (`faithful_first_draft`, `faithful_blind_judge_a`, `faithful_blind_judge_b`). `score` and
`grading` are the benchmark's own grade of the same guess: 0 to 3, by the alias matcher or the LLM judge.
`clue_delivered` is exactly what the reader saw. The 72 `intact` and 36 `archived_clean` readings
are also rows of `data/studies/vocabulary-and-length/readings.jsonl` (`also_in_erasure_study` there).

Every column is described in `data/README.md`. The raw receipts stay in the private archive; each row names
its receipt (`source_file`) and the receipt's sha256.

## Built from

- `audit/03-erasure/data/erasure_reads.jsonl` (sha256 `922ef284c9da8540...`)
- `audit/06-short-encodings/data/short_games.jsonl` (sha256 `a70b784cabc6fe35...`)

## Files

- `reads.jsonl`: 6,479,793 bytes, sha256 `e693a3564a589a6f...`

Built by `tools/promote_studies.py`. Do not edit by hand.
