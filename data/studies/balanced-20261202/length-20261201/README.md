# Fixed-length writing, 1 December 2026

Written by `tools/build_balanced_study.py` from the run folders; do not edit. **No rating uses these games.**

Four OpenAI models (`openai/gpt-6-astra`, `openai/gpt-6.1-sol`, `openai/gpt-6.2-astra`, `openai/gpt-6.2-sol`), at low and high effort, wrote at a fixed length: told to write 150 to 200 words (`fair62-len200-20261201`) or 600 to 800 words (`fair62-len800-20261201`), aiming for the upper number and counting before submitting (`length_rule` `count-target-range-v5`; the benchmark's rule is "at most N words, longer is better"). The aim was to compare them at equal length, since the GPT-6.2 models write much shorter messages in the benchmark. Readers: `anthropic/claude-sonnet-5.5` at high and low; `google/gemini-4-argon` at low; `moonshotai/kimi-k3.1-pro` at low; `x-ai/grok-4.6` at low. The requests did not pin hosts (the writers' calls were served by OpenAI (352); the readers' by whichever host answered) and kept a common token ceiling (64,000). Another prompt makes these games another condition: they are left out of every rating.

1,760 games that reached an end, of 7,200 planned; the other 5,440 were never played (no writer call was made for them). 352 messages.

## The design

| arm | what | messages written | readings | of recorded messages | graded | graded and counted | writer models | reader models |
|---|---|---|---|---|---|---|---|---|
| `writing` | fixed-length writing (length-20261201 only) | 352 | 1,760 | 0 | 1,688 | 1,686 | 4 | 4 |

Outcomes: cut (reader's reply, ceiling 64000) 1, decoder_refused 1, encoder_refused 70, played 1,688.

## What does not count, and why

Every game that reached an end is a row; none is dropped. `counted` is false when a check of the import that bears on the rules failed (`check_critical`); `check` lists every failed check, critical or not, and `check_detail` what was found.

| critical check | games | what it means |
|---|---|---|
| `several_answers` | 2 | another answer, different from the graded one, stands after it in the reply |
| `text_after_answer` | 2 | text follows the answer that was read (a correction in words, or a reply that runs on) |

Not graded, and so missing for a rating: refusals (readers 1, most by gemini-4-argon 1; writers 14 messages), replies cut at a token limit, unreadable replies and empty messages (outcomes above).

## Known limits

- Not the benchmark's prompt; hosts not pinned; the November ceiling. Four writers only.

## Files

| File | What |
|---|---|
| `readings.jsonl.gz` | one row per game that reached an end |
| `encodings.jsonl.gz` | one row per message written in these runs that a game names |
| `runs.json` | the run folders, their files' sha256, counts, dollars, pins, limits and the harness code difference |

Columns: `data/README.md`.

Rebuild: `python3 -B tools/build_balanced_study.py --runs <research tree>/harness/runs --panel <research tree>/studies-panel --ingest <folder of ingest.py with its reference/ tables>`.
