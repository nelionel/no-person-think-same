# Judge reliability: a blind re-grade of judged games

`set == sample`: 400 games graded by the LLM judge, drawn with a fixed seed and stratified by kind of target,
recorded score band and vocabulary (`stratum`; `sampling_weight` restores the population). `set == example`:
148 further judged readings behind specific examples printed in the first draft (`example` names the example).
Each was graded again by two fresh instances of Claude Opus 5.5 (`regrade_a`, `regrade_b`), which saw only the
target, the kind of answer, the scoring examples and the guess. `score` and `judge_reason` are the grade and
reason the benchmark's judge recorded.

`game_id` joins `data/benchmark/games.csv` (matched on run, word list, target, writer, reader and guess);
`game_key` is the audit's own label of the same game. Both are empty for the 110 example readings that were
made in follow-up studies rather than in benchmark runs; for those, `source_run`, the writer and the reader's
effort are not recorded in the audit's sample file. Their `vocabulary` was found in the audits' extracts of the
studies for 107 of them.

This measures whether the judge's grades are stable. It does not measure whether they are right: the
re-graders are the same model family as the judge, and, like the judge, they see the target. No person
graded any guess in this project. Every column is described in `data/README.md`.

## Built from

- `audit/04-scoring/data/regrade_sample.csv` (sha256 `b2e4b1f887e7a3ed...`)
- `audit/06-short-encodings/data/short_games.jsonl` (sha256 `a70b784cabc6fe35...`)
- `audit/07-reasoning/data/kimi_receipts.csv` (sha256 `714ea3e27866b10d...`)
- `data/benchmark/games.csv` (sha256 `7c3ac6b33a9bd09e...`)

## Files

- `regrades.jsonl`: 483,422 bytes, sha256 `b6092688f5bc1bf2...`

Built by `tools/promote_studies.py`. Do not edit by hand.
