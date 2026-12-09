# Other masking studies: every reading

One row per reading in the masking studies other than the erasure study (`study`): `neon-curie`
(`google/gemini-4-neon` reading a 50-word message and a 61-word edit of it
written by the author,
10 masks at each of 10 levels, no unmasked reading), `neon-humanity` (a
174-word passage supplied by the author), `carbon-two-clue` (`google/gemini-4-carbon` on an
827-word and a 370-word message) and the `decimal-*` studies (a sentence written as digits, two digits per letter, read by
`anthropic/claude-fable-5.2` and `openai/gpt-6.2-astra` with digits masked).

`recovered` is the verdict recorded in the archive and `recovered_decided_by` says who reached it. `score` is
the 0-3 grade where the study graded the guess; the digit studies recorded only `recovered`. Readings that
did not end in a guess: 3 `decoder_out_of_tokens`, 1 `decoder_refused`, 2 `not_read`. `reported_in_first_draft` is false for
readings the first draft did not mention. No claim here rests on these studies; `evals/other-studies` says
what each shows. Targets that are not among the benchmark's 45 are in `data/studies/targets.json`.

Every column is described in `data/README.md`. The raw receipts stay in the private archive; each row names
its file (`source_file`) and the file's sha256.

## Built from

- `audit/09-other-masking/data/masking_reads.jsonl` (sha256 `1673ec5e615ba0df...`)

## Files

- `readings.jsonl`: 928,850 bytes, sha256 `6f1e558b617f4eee...`

Built by `tools/promote_studies.py`. Do not edit by hand.
