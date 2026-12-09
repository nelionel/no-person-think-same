# Decoding without reasoning

`kimi.jsonl`: one row per target (45). For each target the benchmark message that other readers had decoded
best (`encoding_id`, from `data/benchmark/encodings.jsonl.gz`) was given once to
`moonshotai/kimi-k3.1-pro` with `requested_reasoning` `{"effort": "none"}`,
on one provider (Alibaba), with no fallback. Each row has the request settings as sent, what the provider
reported (`decoder_reasoning_tokens`, `reply_has_reasoning_text`), whether the reply began with the guess, the
guess and its `score`, and how the message was selected: `peer_mean_score` is the mean score other reader
models had given it, `eligible_clues_for_target` how many messages the selection chose among. `source_run`
is the benchmark run that produced the message; the reading itself was made later, in the study.

Every column is described in `data/README.md`. The raw receipts stay in the private archive; each row of
`kimi.jsonl` names its receipt (`source_file`) and the receipt's sha256.

## Built from

- `audit/07-reasoning/data/kimi_receipts.csv` (sha256 `714ea3e27866b10d...`)

## Files

- `kimi.jsonl`: 57,310 bytes, sha256 `8ef4ec32c76159d7...`

Built by `tools/promote_studies.py`. Do not edit by hand.
