# The balanced games of 2 December 2026

Written by `tools/build_balanced_study.py` from the run folders; do not edit. The rating that uses these games is
`data/analysis/robust/ratings.csv` (`tools/robust_ratings.py`).

## What was played

38,878 games that reached an end, of 38,879 planned in 32 run folders: 30,119 new readings of November messages (`message_source` `recorded`, joined to `data/benchmark/encodings.jsonl.gz` by `encoding_id`) and 8,759 readings of 2,269 messages written that day (`encodings.jsonl.gz`). 37,977 were graded; 37,852 graded games count. 30 models, among them Gemini 4 Neon (`google/gemini-4-neon`), the 30th. Dollars stated by the providers for the calls these folders made: 1,259.11.

The games were chosen, not sampled, except in the arm `random`: each arm fills a gap of the November games (models never read by a common reader, cells with no valid message, settings above high, a model new to the benchmark). Four fixed readers read most messages: GPT-6.1 Terra at low and at high, Claude Sonnet 5.5 at low and Gemini 4 Hydrogen at low (Claude Sonnet 5.5 at high and Grok 4.6 at low stand in when the writer is one of them). Graded and counted readings by the three most frequent reader models: gpt-6.1-terra 15,640, claude-sonnet-5.5 8,252, gemini-4-hydrogen 7,991, together 31,883 of 37,852.

## The design by arm

| arm | what | messages written | readings | of recorded messages | graded | graded and counted | writer models | reader models |
|---|---|---|---|---|---|---|---|---|
| `connectivity` | each of the 30 models at low and at high writes one easy secret (C4) and reads one recorded message (F6): a check that every model's calls go through under the rules | 0 | 60 | 60 | 58 | 58 | 2 | 30 |
| `fresh-pinned` | fresh messages of the four OpenAI flagships (host pinned), read by the fixed readers | 240 | 960 | 0 | 960 | 954 | 4 | 3 |
| `fresh-top` | fresh writing at low and at high by the ten highest-rated models and GPT-6.2 Sol on every problem without exact strings that had no fresh message, read by the fixed readers | 1,343 | 5,372 | 0 | 5,276 | 5,259 | 10 | 4 |
| `fresh-top-settings` | the same models writing at xhigh and max on ten more problems, read by the fixed readers | 150 | 600 | 0 | 576 | 576 | 8 | 4 |
| `ladder` | the same recorded messages, one per secret and word list (two sets of 45), read by every model at low and at high | 0 | 4,218 | 4,218 | 3,793 | 3,782 | 28 | 29 |
| `ladder-top` | the same messages read at xhigh and max by the models that accept those settings | 0 | 1,320 | 1,320 | 1,161 | 1,161 | 27 | 26 |
| `missing` | new messages for the cells of the common problems that had no valid recorded message, read by the fixed readers | 99 | 396 | 0 | 360 | 355 | 5 | 3 |
| `neon` | Gemini 4 Neon, the 30th model, writing at low and at high, read by the fixed readers | 168 | 672 | 0 | 672 | 670 | 1 | 3 |
| `random` | a uniform random sample of the reference population (model, role, low or high, a random problem and partner); p_inclusion is each game's inclusion probability | 108 | 928 | 813 | 809 | 808 | 29 | 29 |
| `reread` | each model's recorded low and high messages read by the four fixed readers (30 common problems first, then the other problems without exact strings) | 0 | 16,218 | 16,218 | 16,218 | 16,166 | 29 | 4 |
| `reread-top` | each model's recorded medium, xhigh and max messages read by the four fixed readers | 0 | 7,260 | 7,260 | 7,260 | 7,231 | 28 | 4 |
| `top-reread` | recorded xhigh and max messages of the top-write problems read by the fixed readers | 0 | 230 | 230 | 230 | 229 | 7 | 4 |
| `top-write` | new messages at xhigh and max on ten problems by the models that accept those settings, read by the fixed readers | 161 | 644 | 0 | 604 | 603 | 11 | 4 |

Outcomes: cut (reader's reply, own limit) 50, cut (writer's reply, own limit) 66, decoder_refused 648, decoder_unreadable 1, encoder_empty 44, encoder_refused 92, played 37,977.

## The request rules

- **Host.** Every call carried `provider: {"only": [pin], "allow_fallbacks": false, "require_parameters": true}`, one pin per model (`runs.json`, `provider_pins`): the developer's own endpoint, or Claude Platform on AWS for the eight Claude models whose November calls it had served, the judge among them. A host that cannot apply a setting refuses the request; the harness does not try again without it.
- **Setting.** `reasoning: {"effort": ...}` was sent with every call, as planned, and never dropped.
- **Limit.** No common ceiling: `max_tokens` is the model's own largest output at its pinned host, or 256,000 where that is larger (`runs.json`, `max_tokens_by_model`). A reply that ended there is `cut`, with `cut_limit` `own limit` or `guard`: missing, never a grade.
- **Prompts and judge.** The benchmark's final prompts, unchanged; the judge is Claude Opus 5.5 at high with `max_tokens` 6,000, as in every November run.
- **Harness.** The research harness at the commit in `runs.json` with one uncommitted difference, identical in every folder and kept in `runs.json` (`harness_code_difference`): one host per model, each model's own limit, messages written that no game reads, and the roster with Gemini 4 Neon.

## What does not count, and why

Every game that reached an end is a row; none is dropped. `counted` is false when a check of the import that bears on the rules failed (`check_critical`); `check` lists every failed check, critical or not, and `check_detail` what was found.

| critical check | games | what it means |
|---|---|---|
| `several_answers` | 86 | another answer, different from the graded one, stands after it in the reply |
| `text_after_answer` | 125 | text follows the answer that was read (a correction in words, or a reply that runs on) |

Not graded, and so missing for a rating: refusals (readers 648, most by claude-opus-4.7 138, claude-fable-5.1 130, claude-fable-5 106; writers 26 messages), replies cut at the model's own limit or the guard, unreadable replies and empty messages (outcomes above).

## Known limits

- **Chosen, not sampled.** Apart from `random`, which games were played was decided from the November ratings and the gaps of the November design; the fixed readers read most messages, so a rating built on these games leans on three reader models. `p_inclusion` is recorded for `random` only and is not used as a weight.
- **Re-reading.** Most readings are of November messages read again; a message read by many readers counts as one message in the robust rating (`data/analysis/robust/README.md`), not once per reading.
- **Not every planned game is here.** `panel-ladder-20261202-p01` ended with 1 of its 2,221 planned games without an end (a call that failed and was not tried again). The rating uses what is here.
- **One judge**, as in November. **Refusals** are concentrated in Anthropic readers and in some writers.
- **Hosts.** Pinning removes the November mixture of hosts but ties each model to one host's behaviour.

## Files

| File | What |
|---|---|
| `readings.jsonl.gz` | one row per game that reached an end |
| `encodings.jsonl.gz` | one row per message written in these runs that a game names |
| `runs.json` | the run folders, their files' sha256, counts, dollars, pins, limits and the harness code difference |

Columns: `data/README.md`.

Rebuild: `python3 -B tools/build_balanced_study.py --runs <research tree>/harness/runs --panel <research tree>/studies-panel --ingest <folder of ingest.py with its reference/ tables>`.
