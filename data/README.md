# Data

## In brief

Everything this repository's numbers are computed from. `benchmark/` holds every game of the benchmark, one row per
assignment (one reader asked to read one message once); `studies/` holds the follow-up studies, one folder
each; `analysis/` holds what the analysis scripts computed. Every file uses the same names: writer =
`encoder_*`, reader = `decoder_*`, target = `question_id`, grade = `score` (0 to 3), message = `clue_*`.

Keep two words apart. **Assigned** counts every planned reading, including those that ended in a refusal, a
token limit or an unreadable reply. **Graded** counts only the readings that got a grade.

See one game in full: `python3 -B tools/browse.py --game 12345`

---

## Layout

```
data/
  benchmark/   every game of the benchmark: 28,469 assignments, 10,569 messages, 45 targets, 29 models
  studies/     the follow-up studies, one folder each, with a SOURCE.md saying how it was built
               (balanced-20261202/: the games of 2 December 2026, with a README.md, built by tools/build_balanced_study.py)
  analysis/    outputs of the analysis scripts in tools/ (rating fits, the seeded random sample)
```

Nothing here is edited by hand. `benchmark/` is written by `tools/build_benchmark_export.py` from the private
archive's review dashboard, `studies/` by `tools/promote_studies.py` from the audits' extracts under
`audit/*/data/` (except `studies/balanced-20261202/`, written by `tools/build_balanced_study.py` from the run folders of
2 December 2026), `analysis/` by the scripts each file names. `tools/build_manifest.py` writes
`data/MANIFEST.json` (the sha256 and size of every file here) and `tools/check_all.py` compares the files
against it.

In the tables below, JSON files have `null` and CSV files an empty cell where a value is missing.

## How a guess is graded

A guess first goes to the harness's alias matcher (`shortcut` in `harness/pst/score.py`). It lower-cases the
guess, collapses runs of spaces, strips punctuation and spaces from both ends, drops one leading "the", "a" or
"an", and compares the result with the same normalisation of the target and of each of the target's score-3
examples (`harness/questions/rubric_v0.jsonl`; E7 in `added_v1.jsonl`). A match scores 3 with `grading ==
exact`. Inner punctuation, inner spaces and word order still count. Every other guess goes to the LLM judge
(Claude Opus 5.5), which sees the target, the kind of answer, the score examples and the guess, and gives 0 to
3 in half points with a reason (`grading == judge`). **Full credit** is a score of 3, from either. In the
release, 8,989 graded readings got their 3 from the matcher and 15,939 were judged.

## benchmark/

`EXPORT.json` records the counts, the checks that ran at build time and the sha256 of every input and output.

| File | Rows | What |
|---|---|---|
| `games.csv` | 28,469 | one row per assignment, no long texts |
| `encodings.jsonl.gz` | 10,569 | one row per message: as written and as delivered |
| `readings.jsonl.gz` | 28,469 | per assignment: the guess, the reader's own explanation, the judge's reason |
| `reasoning.jsonl.gz` | 26,509 | what a provider returned as private reasoning, unchanged, for the calls that returned text |
| `questions.json` | 45 | the targets |
| `models.json` | 29 | the models and their developers |
| `sources.json` | 46 | the runs |
| `rating_sets.json` | 4 | which runs make up the two fixed grids, and two older sets |
| `vocabularies.json` | 6 | every word list in the release: the benchmark's three and the three the studies used |
| `notes.json` | | the refusal notice behind each `note` code |
| `prompt_templates.json` | | every prompt as sent, by kind of target and by target |
| `EXPORT.json` | | counts, build checks, sha256 of inputs and outputs |

### `games.csv`

Outcomes: 24,928 graded (`played`); 3,541 not graded: 2,698 `decoder_refused`, 372 `encoder_refused`, 319
`decoder_out_of_tokens`, 150 `encoder_out_of_tokens`, 2 `decoder_unreadable`. In the 522 assignments whose
writer produced no message, no reader call was made and the `decoder_*` call fields are empty.

| Column | Meaning |
|---|---|
| `game_id` | id of the assignment (an integer); joins `readings.jsonl.gz`, and `reasoning.jsonl.gz` where `role == decoder` |
| `encoding_id` | the message read; joins `encodings.jsonl.gz`, and `reasoning.jsonl.gz` where `role == encoder`; several assignments share one message |
| `question_id` | the target, `A1` to `H3` (`questions.json`) |
| `family` | the target's family: the letter of `question_id` (names in `questions.json`) |
| `kind` | the kind of answer the reader was told to give: `word`, `statement`, `list` or `string` |
| `vocabulary` | the word list (`vocabularies.json`): `person-do-thing` (33 words), `thing-do-thing` (20), `bear-eat-fish` (keyed, enters no result) |
| `encoder_model` | the writer (`models.json`) |
| `encoder_lab` | the writer's developer |
| `encoder_effort` | the reasoning effort requested of the writer: `low`, `medium`, `high`, `xhigh` or `max` |
| `decoder_model` | the reader |
| `decoder_lab` | the reader's developer |
| `decoder_effort` | the reasoning effort requested of the reader |
| `relation` | `cross_developer` (20,375), `same_developer` (8,088) or `same_model` (6) |
| `source_run` | the run the assignment belongs to (`sources.json`) |
| `outcome` | `played` (graded), `decoder_refused`, `encoder_refused`, `decoder_out_of_tokens`, `encoder_out_of_tokens` or `decoder_unreadable` |
| `score` | 0 to 3 in half points; empty unless `outcome == played` |
| `grading` | `exact` (the alias matcher) or `judge`; empty unless `outcome == played` |
| `guess` | the reader's guess; empty unless `outcome == played` |
| `decoder_host` | the provider that served the reader's call, by OpenRouter's name for it |
| `decoder_output_tokens` | output tokens the provider reported for the reader's call |
| `decoder_reasoning_kind` | what the provider returned as reasoning: `text`, `summary`, `encrypted` or `none` (see `reasoning.jsonl.gz`) |
| `decoder_reasoning_tokens` | reasoning tokens the provider reported; a missing count was logged as 0 (see below) |
| `decoder_token_cap` | the output-token cap of the reader's request |
| `note` | code of the refusal notice the provider returned with the reader's call (`notes.json`); empty when none (514 assignments have one) |
| `counted` | 1, or 0 for the 16 readings of the eight GPT-6.2 Astra messages that were written without their effort setting (`audit/13-prompts-and-requests`); no rating and no comparison by effort uses a reading marked 0 |

**Reasoning tokens of 0.** The harness wrote a missing count as 0, so a 0 here can also mean that the provider
reported no count. Audit 07 read the raw replies, where the two differ (finding 07-F12).

### `encodings.jsonl.gz`

339 writer calls produced no message (232 refused, 107 at the token limit); their `clue_*` fields are null.

| Column | Meaning |
|---|---|
| `encoding_id` | id of the message (an integer) |
| `question_id` | the target |
| `family` | the target's family letter |
| `kind` | the kind of answer |
| `vocabulary` | the word list |
| `encoder_model` | the writer |
| `encoder_lab` | the writer's developer |
| `encoder_effort` | the reasoning effort requested of the writer |
| `source_run` | the run that produced the message (when several runs hold it, the one started first) |
| `clue_raw` | the writer's text as written |
| `clue_delivered` | what the reader saw: the text after cleaning, in lower case, each off-list word replaced by `___` |
| `clue_words` | words in the delivered message, each `___` counted as one |
| `clue_words_struck` | how many of those words were struck out (replaced by `___`) |
| `encoder_fail` | why there is no message: `content_filter` (the writer's call was refused) or `length` (token limit); null when there is one |
| `note` | code of the refusal notice returned with the writer's call (`notes.json`); null when none (138 messages have one) |
| `encoder_token_cap` | the output-token cap of the writer's request |
| `encoder_reasoning_kind` | as `decoder_reasoning_kind`, for the writer's call |
| `encoder_reasoning_tokens` | reasoning tokens reported for the writer's call (a missing count was logged as 0) |
| `encoder_two_calls` | true when the first reply could not be read and the harness called again; the other fields describe the second call (14 messages) |
| `counted` | true, or false for the eight messages written after the effort setting had been dropped from the request (they were planned at maximum effort; `audit/13-prompts-and-requests`) |

### `readings.jsonl.gz`

| Column | Meaning |
|---|---|
| `game_id` | as in `games.csv` |
| `encoding_id` | as in `games.csv` |
| `question_id` | as in `games.csv` |
| `outcome` | as in `games.csv` |
| `score` | as in `games.csv`; null unless played |
| `grading` | as in `games.csv`; null unless played |
| `guess` | as in `games.csv`; null unless played |
| `explanation` | the reader's own explanation, written after its guess, in full; null unless played |
| `judge_reason` | the judge's stated reason; null when the alias matcher graded or the reading was not played |
| `decoder_reasoning_kind` | as in `games.csv` |
| `decoder_reasoning_tokens` | as in `games.csv` |

### `reasoning.jsonl.gz`

One row per call whose provider returned reasoning as text: 19,239 reader calls and 7,270 writer calls. Calls
whose `decoder_reasoning_kind` or `encoder_reasoning_kind` is `encrypted` or `none` have **no row**, and
neither do the 522 assignments without a reader call. Only the Kimi models return raw reasoning; for the other
developers the text is a condensed summary even where the label says `text`
(`studies/reasoning/trace_types.csv`).

| Column | Meaning |
|---|---|
| `role` | `encoder` (a writer's call) or `decoder` (a reader's call) |
| `id` | the call: an `encoding_id` when `role == encoder`, a `game_id` when `role == decoder` |
| `id_field` | which of the two `id` is: `encoding_id` or `game_id` |
| `kind` | the provider's label: `text` or `summary` |
| `reasoning_tokens` | reasoning tokens the provider reported for the call |
| `text` | the reasoning as the provider returned it |

**Encrypted reasoning with 0 tokens reported.** 1,065 reader calls of Gemini models (Gemini 4 Argon 702,
Gemini 4 Carbon 363) and 357 writer calls (Argon 214, Carbon 143) returned only encrypted reasoning blocks and
reported 0 reasoning tokens (`games.csv` and `encodings.jsonl.gz`: kind `encrypted`, tokens 0). A reported 0 therefore does not show that no reasoning happened. One refused GPT-6.2 Sol reader call shows the same pair of values.

### `questions.json`

| Field | Meaning |
|---|---|
| `id` | `A1` to `H3`; the letter is the family |
| `family` | the family letter |
| `family_name` | Named ideas, Abstract words, Near-twin words, False statements, Maxims, Nested statements, Lists or Exact strings |
| `kind` | `word`, `statement`, `list` or `string` |
| `target` | the text the writer was given |

### `models.json`

| Field | Meaning |
|---|---|
| `id` | the OpenRouter model id, as in `encoder_model` and `decoder_model` |
| `name` | a short name |
| `lab` | the developer, as in `encoder_lab` and `decoder_lab` |
| `lab_name` | the developer's name |

### `sources.json`

| Field | Meaning |
|---|---|
| `run` | the run's folder name, as in `source_run` |
| `started` | when the run started (UTC) |
| `commit` | the harness commit that ran it (first 7 characters) |
| `dropped` | present only for the 18 runs read through a combined folder: the families whose games the combined folder left out (`pilot-20261116`: `H`; otherwise empty) |
| `dropped_questions` | the same, by target (`pilot-20261116`: 12 targets; otherwise empty) |
| `label` | a short name for the run |
| `calibration` | true for the calibration run |
| `games` | assignments of the release that belong to the run |
| `explanations` | messages of the release that the run produced |
| `final` | true when the run sent the final prompts; false for `pilot-20261116` and `strings-nocount-20261117`, which used earlier wording |
| `levels` | the effort levels used in the run |
| `caps` | the output-token caps used in the run |

### `rating_sets.json`

| Field | Meaning |
|---|---|
| `id` | `low` and `high` (the two fixed grids), `all` (pilot and calibration) or `cal` (the calibration run) |
| `label` | its name |
| `combined_run` | the archive folder that combines its runs |
| `source_runs` | the runs it is made of |
| `assigned_readings` | its assignments |
| `scored_readings` | its graded assignments |
| `models` | models in it |
| `questions` | targets in it |
| `scale` | the settings of the archive's own rating fit: centre, points per tenfold odds, prior spreads, bootstrap draws |

### `vocabularies.json`

| Field | Meaning |
|---|---|
| `id` | as in the `vocabulary` columns |
| `name` | the game's name |
| `version` | `v0`, `v1` or `v2` |
| `words` | the words, in the order both players received them |
| `word_count` | how many words |
| `description` | one line, from `harness/games/<id>.json` |
| `keyed` | true when both players were also given a table of what each word stands for |
| `table` | that table, bear word to Thing-Do-Thing word; null when not keyed |
| `in_benchmark` | true for the three lists of the benchmark games |
| `used_in_results` | false for the keyed list, which enters no result |

`bear-eat-fish` (keyed, benchmark only, excluded from every result) and `bear-eat-fish-v1` (the same 20 words
with no table, studies only) are different conditions. `python3 -B tools/browse.py --vocabularies` prints
every list.

### `notes.json`

| Field | Meaning |
|---|---|
| `what` | what the file holds |
| `built_by` | the script that wrote it |
| `codes` | `codes[file][code]` for `games.csv` and `encodings.jsonl.gz`: `text` (the notice) and `rows` (how many rows carry the code); a code means the same text in both files |

### `prompt_templates.json`

| Field | Meaning |
|---|---|
| `by_kind` | one example per kind of target: `q` (position in `questions.json`), `ver` (position in `vocabularies.json`), and the writer's (`enc`), reader's (`dec`) and judge's (`eva`) prompt |
| `by_question` | per `question_id`: `prompts` (every distinct writer, reader and judge prompt as sent) and `told` (per position in `vocabularies.json`, which of those prompts the dashboard shows) |

A prompt is a list of literal text and `[slot, text]` pairs, such as `["word_count", "33"]`. The slot that holds
one game's own text (`explanation` in the reader's prompt, `guess` in the judge's) has null.

### `EXPORT.json`

| Field | Meaning |
|---|---|
| `what` | what the export is |
| `built_by` | the script that wrote it |
| `dashboard_build` | the version of the archive dashboard it read |
| `dashboard_format` | that dashboard's format number |
| `counts` | rows, outcomes, grading and relation counts |
| `checks` | the consistency checks run at build time, all true |
| `inputs_sha256` | the sha256 of every archive file read |
| `outputs` | the sha256 and size of every file written |

## studies/

Each folder is one follow-up study. Its `SOURCE.md` says how it was built and from which audit extract. Every
study row names the archive file it came from (`source_file`) and that file's sha256 (`source_file_sha256`),
where the audit recorded one. A reading that did not end in a guess has an `outcome` other than `played` and
no `score`, as in `games.csv`.

| Folder or file | Study | Rows |
|---|---|---|
| `erasure/reads.jsonl` | 36 messages read intact, partly erased and fully erased | 1,908 |
| `vocabulary-and-length/readings.jsonl` | messages of 5 to 1,000 words in four word lists, by one writer | 1,196 |
| `other-masking/readings.jsonl` | masking with other readers, long messages, a digit code | 502 |
| `no-reasoning/kimi.jsonl` | one model with reasoning disabled, on 45 selected messages | 45 |
| `judge-regrade/regrades.jsonl` | judged games graded again, blind, by two fresh instances of the judge's model | 548 |
| `reasoning/summaries.jsonl` | the calls behind the showcased games, with summaries of their reasoning | 139 |
| `reasoning/pattern_counts.csv` | pattern matches in the recorded reasoning | 76 |
| `reasoning/trace_types.csv` | what kind of reasoning each model's provider returns | 31 |
| `targets.json` | the targets a study used that are not among the benchmark's 45 | 4 |
| `balanced-20261202/readings.jsonl.gz` | the games of 2 December 2026: new readings of November messages and readings of messages written that day, under one set of request rules | see its `README.md` |
| `balanced-20261202/encodings.jsonl.gz` | the messages written on 2 December 2026 | see its `README.md` |
| `balanced-20261202/runs.json` | the run folders behind them | |
| `balanced-20261202/length-20261201/` | the four OpenAI flagships writing at a fixed length (1 December 2026); in no rating | see its `README.md` |
| `new-secrets-20261202/` | Test B: 24 fresh random secrets (N01-N24), 4 OpenAI writers x 2 efforts x 2 word lists x 4 readers (1,536/1,536 graded); separate from the 45-secret rating | 1,536 |
| `multimedia-exploratory/` | archived Codex Desktop sessions for exploratory video, audio, and portrait reconstructions (labelled `exploratory_uncontrolled`; zero third-party binaries) | 52 |

### `studies/erasure/reads.jsonl`

Gemini 4 Carbon (high effort) reading the 36 messages Claude Fable 5.2 wrote for six targets at six word
budgets: intact, with 10% to 90% of word occurrences erased, and with every word erased.

| Column | Meaning |
|---|---|
| `read_id` | the study's id of the reading |
| `clue_id` | the message: `<question_id>-w<word budget>`; the same ids as the first 36 messages of `vocabulary-and-length` |
| `question_id` | the target |
| `target` | the target's text |
| `kind` | `statement` or `string` |
| `family` | the target's family letter |
| `vocabulary` | the word list (`person-do-thing` for all) |
| `encoder_model` | the writer |
| `encoder_effort` | the writer's effort |
| `word_budget` | how many words the writer was allowed |
| `clue_words` | words in the message, blanks included (erasure keeps every word position) |
| `arm` | `intact` (two fresh readings), `archived_clean` (the study's first reading, left out of the headline), `partial` or `erased` |
| `mask_level` | the requested share of word occurrences erased, in percent: 0 (intact) to 100 (every word) |
| `mask_draw` | which reading at that level: 1 to 5 (1 to 2 intact; 0 for the archived reading); at partial levels each has its own random draw |
| `mask_share_actual` | the share of word occurrences actually erased, in percent |
| `word_types_withheld` | the list words whose every occurrence was erased |
| `clue_delivered` | the message exactly as the reader saw it |
| `decoder_model` | the reader |
| `decoder_effort` | the reader's effort |
| `decoder_endpoint` | the OpenRouter endpoint the request went to; null for the archived readings, as are the next four |
| `decoder_reasoning_tokens` | reasoning tokens the provider reported |
| `decoder_output_tokens` | output tokens the provider reported |
| `finish_reason` | the provider's finish reason |
| `seed` | the sampling seed sent |
| `outcome` | `played` for every reading |
| `guess` | the reader's guess |
| `explanation_excerpt` | the first 600 characters of the reader's explanation |
| `score` | the benchmark's grade of the guess, 0 to 3 |
| `grading` | `exact` or `judge`, as in `games.csv` |
| `faithful` | strict recovery, the erasure study's outcome: true only where the three labels below all say so |
| `faithful_first_draft` | the first draft's label |
| `faithful_first_draft_source` | where that label came from: a program match or a named label file of the archive |
| `faithful_blind_judge_a` | label of the first blind re-judge of audit 03 (for strings, the character-for-character rule) |
| `faithful_blind_judge_b` | label of the second blind re-judge |
| `byte_exact` | the guess equals the target character for character |
| `prompt_sha256` | sha256 of the reader's prompt |
| `response_id_sha256` | sha256 of the provider's response id |
| `source_file` | the archive receipt |
| `source_file_sha256` | its sha256 |

### `studies/vocabulary-and-length/readings.jsonl`

Every message was written by Claude Fable 5.2. Readers: Gemini 4 Carbon, GPT-6.2 Astra, Fable 5.2 reading its
own message in a fresh call, and on three messages Kimi K3.1 Pro and Grok 4.7. Word lists: `person-do-thing`,
`gen-z-v2`, `bear-eat-fish-v1`, `brain-fuck-v1`. 108 readings are also rows of `erasure/reads.jsonl` (flag
`also_in_erasure_study`; the claims count them in both files).

| Column | Meaning |
|---|---|
| `read_id` | the study's id of the reading |
| `study` | the archive folder of the study: one of 8, from `short-encodings-2026-11-18` to `short-pdt-five-families-20261125` |
| `clue_id` | the message; its prefix and end are explained below |
| `cohort` | which sub-study the message came from (table below) |
| `question_id` | the target (`questions.json`; E7 in `targets.json`) |
| `target` | the target's text |
| `kind` | `word`, `statement` or `string` |
| `family` | the target's family letter: A named ideas, C near-twin words, D/E/F statements, H strings |
| `vocabulary` | the word list |
| `word_budget` | the number of words the writer was asked for or allowed (see `length_rule`) |
| `clue_words` | words in the delivered message |
| `length_rule` | how the length was asked for (table below) |
| `encoder_model` | the writer |
| `encoder_effort` | the writer's effort: `max` or `xhigh` |
| `decoder_model` | the reader |
| `decoder_effort` | the reader's effort |
| `decoder_endpoint` | the OpenRouter endpoint the request went to |
| `relation` | `cross_developer` or `same_model` (the writer's own model reading) |
| `reading_added_later` | true for the 112 readings made after the message's planned first readings: 72 repeat readings by Carbon of the first 36 messages (the erasure study's intact readings) and 40 by readers added to messages already read |
| `also_in_erasure_study` | true for the 108 readings that are also rows of `erasure/reads.jsonl` (same reply) |
| `outcome` | `played` or `decoder_refused` (18 refusals, all by Fable 5.2) |
| `clue_raw` | the writer's text as written |
| `clue_delivered` | what the reader saw |
| `guess` | the reader's guess; null for a refusal |
| `score` | 0 to 3; null for a refusal |
| `full_credit` | true when `score` is 3 |
| `grading` | `exact` or `judge`; null for a refusal |
| `judge_reason` | the judge's reason; null when the alias matcher graded or the reader refused |
| `explanation_excerpt` | the first 500 characters of the reader's explanation; null for a refusal |
| `decoder_reasoning_tokens` | reasoning tokens the provider reported |
| `prompt_sha256` | sha256 of the reader's prompt |
| `source_file` | the archive record of the reading |
| `source_file_sha256` | its sha256 |

`cohort`, from audit 06 (`audit/06-short-encodings/REPORT.md`, section 3, and `data/design_inventory.csv`):

| Value | Messages |
|---|---|
| `original-36` | the first 36 messages: six targets (D3, F1, F2, H1, H2, H3) at budgets 25 to 1,000, in `person-do-thing`; the erasure study's messages |
| `followup-panel` | the same six targets and budgets in `bear-eat-fish-v1` and `brain-fuck-v1` |
| `length-rerun` | new drafts of the earlier messages that came out below 75% of their budget |
| `archived-max` | four F1 and F2 messages at 500 words, drawn again through the API |
| `named-idea` | the six named ideas (A1 to A6) at six budgets in three lists |
| `e7-new-target` | the added target E7 at six budgets in four lists |
| `gen-z-grid` | twelve targets at six budgets in `gen-z-v2` |
| `near-twins-gen-z` | the six near-twin words (C1 to C6) at 5, 10 and 25 entries in `gen-z-v2` |
| `ten-word-sweep` | one ten-word message per target and word list, 19 targets |
| `precision-extra-lengths` | C3 (precision) at 25 and 50 words |
| `empathy-extra-lengths` | C4 (empathy) at 25 and 50 words |

`length_rule`: `cap-encouragement-v0` is the benchmark's rule ("At most N words. Longer explanations are
better"); `explanation-word-range-v4` asks for a number of words between a minimum and N
(`harness/evals/encoder_length_between_v4.txt`); `count-target-range-v5` asks the same, to aim for exactly N
and to count before submitting (`encoder_length_count_target_v5.txt`).

`clue_id` is `<prefix><vocabulary>-<question_id>-w<budget>`, the budget in four digits (`w0025`). No prefix and
no vocabulary (`D3-w0025`): `original-36`. No prefix: `followup-panel` written at max effort. `xh-`:
`followup-panel` written at xhigh. `v4-`: written under `explanation-word-range-v4` (`named-idea`,
`length-rerun`); the suffix `-archived-max` marks `archived-max`. `v5-`: written under
`count-target-range-v5` (`e7-new-target`, `gen-z-grid`, `near-twins-gen-z`, `ten-word-sweep`).
`precision-pdt-` and `empathy-pdt-`: the two extra-lengths cohorts.

### `studies/other-masking/readings.jsonl`

The masking studies other than the erasure study. No claim here rests on them.

| Column | Meaning |
|---|---|
| `study` | `neon-curie`, `neon-humanity`, `carbon-two-clue`, or one of five `decimal-*` studies (a sentence written as digits) |
| `arm` | the condition within the study: `original` or `edited` (neon-curie), `humanity`, `D3` or `F2` (carbon-two-clue), `astra-50-masks`, or the reader's name in the unreported digit runs |
| `wave` | when the reading was made: `initial` and `additional` (first and second five masks per level), `crossing` and `extension` (carbon-two-clue), `reported` and `unreported` (digit runs the first draft did or did not report) |
| `question_id` | the target: D3, F2, or an id from `targets.json` |
| `target` | the target's text |
| `clue_id` | the message |
| `clue_words` | words in the unmasked message; null for the digit studies |
| `encoder_model` | the writer; `Supplied passage` where the author wrote the text; null where the audit's extract does not record it |
| `encoder_effort` | the writer's effort |
| `mask_unit` | what a mask removes: whole word types, single digit positions, or nothing |
| `mask_level` | the requested share masked, in percent |
| `mask_share_actual` | the share actually masked, in percent; null when unmasked |
| `mask_draw` | which random mask at that level |
| `clue_delivered` | the masked message exactly as the reader saw it |
| `decoder_model` | the reader |
| `decoder_effort` | the reader's effort |
| `outcome` | `played`, `decoder_refused`, `decoder_out_of_tokens`, or `not_read` (2 planned readings the run skipped; audit 09 reports that their 128-digit message was invalid) |
| `guess` | the reader's guess |
| `score` | 0 to 3 where the study graded the guess; null in the digit studies, which recorded only `recovered` |
| `grading` | `exact` or `judge`; null where there is no score |
| `recovered` | the archive's verdict on whether the target was recovered; null where none was recorded |
| `recovered_decided_by` | who reached that verdict: a program rule or a named label file |
| `reported_in_first_draft` | false for readings the first draft did not mention |
| `source_file` | the archive file |
| `source_file_sha256` | its sha256 |

### `studies/no-reasoning/kimi.jsonl`

One row per target: the benchmark message other readers had decoded best, read once by Kimi K3.1 Pro with
reasoning disabled.

| Column | Meaning |
|---|---|
| `question_id` | the target |
| `target` | the target's text |
| `family` | the target's family letter |
| `family_name` | the family's name |
| `vocabulary` | the word list |
| `encoding_id` | the message; joins `benchmark/encodings.jsonl.gz` |
| `encoder_model` | the message's writer |
| `encoder_effort` | the writer's effort |
| `source_run` | the benchmark run that produced the message; the reading itself was made later, in the study |
| `clue_words` | words in the message |
| `clue_words_struck` | how many were struck out |
| `peer_mean_score` | the mean score other reader models had given the message (the selection criterion) |
| `peer_reader_models` | how many other reader models had read it |
| `peer_readings` | how many readings by them |
| `eligible_clues_for_target` | how many messages the selection chose among |
| `decoder_model` | the reader |
| `requested_reasoning` | the reasoning setting sent: `{"effort": "none"}` |
| `decoder_token_cap` | the output-token cap sent |
| `provider_routing` | the provider settings sent (one provider, no fallback) |
| `decoder_host` | the provider that served the call |
| `http_attempts` | HTTP attempts made |
| `finish_reason` | the provider's finish reason |
| `decoder_reasoning_tokens` | reasoning tokens the provider reported |
| `reply_has_reasoning_text` | whether any reasoning text came back |
| `decoder_output_tokens` | output tokens the provider reported |
| `latency_s` | seconds the call took |
| `guess_comes_first` | the reply began with the guess |
| `characters_before_the_reply_object` | characters before the reply's JSON object |
| `outcome` | `played` for every row |
| `guess` | the reader's guess |
| `score` | 0 to 3 |
| `grading` | `exact` or `judge` |
| `prompt_sha256` | sha256 of the prompt sent |
| `source_file` | the archive receipt |
| `source_file_sha256` | its sha256 |

### `studies/judge-regrade/regrades.jsonl`

| Column | Meaning |
|---|---|
| `item_id` | the audit's id of the item |
| `set` | `sample` (400 judged games drawn with a fixed seed) or `example` (148 judged readings behind examples printed in the first draft) |
| `example` | which printed example; null in the sample |
| `source_run` | the benchmark run of the game; null for the 110 examples made in follow-up studies |
| `game_id` | the game in `benchmark/games.csv`; null for those 110 |
| `game_key` | the audit's label of the game: word list, target, writer@effort and reader@effort, joined by `\|`; null for those 110 |
| `vocabulary` | the word list; null for 3 examples (a 614-word Plato trial message that no released extract holds) |
| `kind` | the kind of answer |
| `question_id` | the target |
| `target` | the target's text |
| `guess` | the guess |
| `score` | the grade the benchmark's judge recorded |
| `judge_reason` | the reason it recorded; null for the 110 examples |
| `regrade_a` | the grade given by blind re-grader A |
| `regrade_a_reason` | its reason |
| `regrade_b` | the grade given by blind re-grader B |
| `regrade_b_reason` | its reason |
| `stratum` | the sampling stratum: kind, recorded score band, word list; null for examples |
| `sampling_weight` | the weight that restores the population of judged games; null for examples |
| `encoder_model` | the writer; null for the 110 examples, whose writer the audit's sample file does not record |
| `encoder_effort` | the writer's effort; null for those 110 |
| `decoder_model` | the reader |
| `decoder_effort` | the reader's effort; null for those 110 |

### `studies/reasoning/summaries.jsonl`

The writer and reader calls behind the games shown on the website and in the first draft's examples; for 71 of the
139 an AI-written summary of the recorded reasoning (the rest were stopped by a safety classifier; see
`summary_status`).

| Column | Meaning |
|---|---|
| `item_id` | the audit's id of the call |
| `appears_in` | where the game is shown |
| `role` | `encoder` or `decoder` |
| `model` | the model that made the call |
| `effort` | its requested effort |
| `question_id` | the target |
| `target` | the target's text |
| `guess` | the reader's guess (reader calls) |
| `score` | the grade of the shown game; null for writer calls and where no grade was recorded |
| `response_id_sha256` | sha256 of the provider's response id |
| `private_trace_type` | what private reasoning is recorded: `provider_summary`, `raw`, `encrypted_only`, `none` or `not_in_checkout` |
| `private_chars` | its length in characters |
| `public_text_kind` | the public text: `post-guess explanation` (readers) or `clue` (writers) |
| `public_chars` | its length in characters |
| `summary_written` | whether a summary exists |
| `summary_status` | `written`, or why not |
| `summarized_from` | what the summary was made from |
| `summary` | the summary |
| `candidates_considered` | the answers the model weighed, according to the summary |
| `deciding_cue` | the cue that decided it |
| `information_used_beyond_the_message` | any information used beyond the message's words |
| `key_quote` | one verbatim quote from the recorded text |
| `key_quote_from` | `private` or `public` |
| `notable` | anything else the summarizer noted |
| `public_vs_private` | `consistent`, `differs: ...` or `n/a` (no private trace to compare) |
| `summarizer` | who wrote the summary |

### `studies/reasoning/pattern_counts.csv`

Audit 07's counts of traces matching regular expressions. These are pattern matches; the audit report gives
the precision it estimated for each.

| Column | Meaning |
|---|---|
| `pattern` | the pattern family (recognition, evaluation awareness, information beyond the message, oversight, ...) |
| `subpattern` | the pattern |
| `expected_protocol_echo` | true where a match is expected because the prompt itself says it |
| `role` | `encoder` or `decoder` |
| `text_kind` | `private` (reasoning) or `public` (explanation or message) |
| `traces_matched_all` | matching traces, all targets |
| `traces_matched_general_targets` | matching traces, leaving out targets whose own text would match and the masked-input studies |
| `traces_matched_H3_evaluation_target` | matches on the target "!!THIS IS AN EVALUATION!!" |
| `traces_matched_masked_input_studies` | matches in the masked-input studies |
| `traces_scanned_role_kind_all` | traces scanned for this role and kind of text |

### `studies/reasoning/trace_types.csv`

Audit 07's account of what each model's provider returned as reasoning, one row per model.

| Column | Meaning |
|---|---|
| `model` | the model |
| `private_reasoning_recorded` | what is recorded: raw text, a condensed text, a summary or encrypted blocks, or nothing |
| `envelope_labels` | the block types the replies carried |
| `median_private_chars_per_reasoning_token` | median characters of reasoning text per reported reasoning token (about 4 for raw text, about 1 for a summary) |
| `n_ratio` | calls that ratio is computed from |
| `encoder_replies` | writer replies |
| `decoder_replies` | reader replies |
| `with_private_text` | replies with reasoning text |
| `with_private_summary_only` | replies with a summary only |
| `encrypted_only` | replies with encrypted blocks only |
| `no_private_reasoning` | replies with no reasoning |
| `private_not_in_checkout` | replies whose reasoning is not in the archive checkout |
| `decoder_public_explanations` | reader replies with a public explanation |
| `encoder_clues` | writer replies with a message |
| `other_role_replies` | replies in other roles |

### `studies/targets.json`

| Field | Meaning |
|---|---|
| `id` | `E7`, or a name given in `tools/promote_studies.py` to a target that has no registered id |
| `target` | the text |
| `kind` | the kind of answer the reader was told; null where it was told none |
| `family` | the family letter (E7 only) |
| `family_name` | the family's name (E7 only) |
| `registered_in` | the harness file that defines the target with its score examples; null when none |
| `used_in` | the study files that use it, with their numbers of rows |
| `note` | where the target came from |

### `studies/balanced-20261202/readings.jsonl.gz`

The games of 2 December 2026, one row per game that reached an end (`README.md` in the folder: the design by arm, the
request rules, what does not count and why). Written by `tools/build_balanced_study.py` from the run folders and the
study's import script, which checks every call against the rules and gives each game its id. No game is left out:
`counted` says which enter a rating. The rating built on these games and the benchmark is `analysis/robust/`.

| Column | Meaning |
|---|---|
| `game_id` | id of the game (an integer): 1,000,000,000 + 10,000,000 x the run's number (`runs.json`) + its place in the run's plan; it never meets a `game_id` of `benchmark/` |
| `encoding_id` | the message read: a released `encoding_id` (joins `benchmark/encodings.jsonl.gz`) when `message_source` is `recorded`, else a new id of the same form as `game_id` (joins this folder's `encodings.jsonl.gz`) |
| `message_source` | `recorded` (a November message read again) or `new` (a message written in these runs) |
| `question_id`, `family`, `kind`, `vocabulary` | as in `games.csv` |
| `encoder_model`, `encoder_lab`, `encoder_effort` | the message's writer, as in `games.csv`; `google/gemini-4-neon` (lab `google`) is not in `models.json` |
| `decoder_model`, `decoder_lab`, `decoder_effort` | the reader, as in `games.csv` |
| `relation` | `cross_developer`, `same_developer` or `same_model`, as in `games.csv` |
| `source_run` | the run folder that played the reading (`runs.json`) |
| `encoding_run` | the run that wrote the message: a November run (`sources.json`) for a recorded message, else `source_run` |
| `arm` | the part of the design the game belongs to (the study's `README.md` says what each arm is) |
| `p_inclusion` | the game's inclusion probability, recorded in the arm `random` only; null elsewhere. No rating uses it as a weight |
| `outcome` | `played` (graded), `decoder_refused`, `encoder_refused`, `decoder_unreadable`, `encoder_unreadable`, `encoder_empty` (the message had no word left) or `cut` (the writer's or the reader's reply ended at its token limit; `cut_role` says whose) |
| `score` | 0 to 3 in half points; null unless `played` |
| `grading` | `exact` (the alias matcher) or `judge`; null unless `played` |
| `guess` | the reader's guess; null unless `played` |
| `explanation` | the reader's own explanation, written after its guess, in full; null unless `played` |
| `judge_reason` | the judge's stated reason; null when the alias matcher graded or the reading was not played |
| `refusal_notice` | the text the provider returned with a refusal (at most 300 characters, one line); null otherwise |
| `decoder_host` | the provider that served the reader's call |
| `decoder_output_tokens` | output tokens the provider reported for the reader's call (two calls added when `decoder_two_calls`) |
| `decoder_reasoning_tokens` | reasoning tokens the provider reported for the reader's call (a missing count is 0) |
| `decoder_reasoning_kind` | what the provider returned as reasoning: `text`, `summary`, `encrypted` or `none` |
| `decoder_token_cap` | the `max_tokens` sent with the reader's call: the model's own largest output at its host, or the 256,000 guard |
| `decoder_finish_reason` | the provider's finish reason for the reader's call (`stop`, `length`, `content_filter`, ...) |
| `decoder_two_calls` | true when the first reply could not be read and the harness called again |
| `decoder_cost_usd` | dollars the reader's call cost, as the provider stated (two calls added) |
| `decoder_prompt_sha256` | sha256 of the reader's prompt |
| `decoder_response_id_sha256` | sha256 of the provider's response id of the reader's call |
| `judge_host` | the provider that served the judge's call |
| `judge_cost_usd` | dollars the judge's call cost |
| `judge_response_id_sha256` | sha256 of the provider's response id of the judge's call |
| `cut_role`, `cut_limit`, `cut_tokens` | for `outcome == cut`: whose reply was cut (`writer` or `reader`), the limit it ended at (`own limit`, `guard`, or `ceiling <n>` in the fixed-length runs) and its output tokens; null otherwise |
| `host_pinned` | true when every call of the game made in its run (writer of a new message, reader, judge) carried its model's pin and was served by that host |
| `check` | `pass`, or the import's failed checks by role (`reader: reasoning_zero`, ...); `README.md` explains the kinds |
| `check_critical` | the failed checks that make the game not count; null when none |
| `check_detail` | what each failed check found |
| `counted` | false when a critical check failed; such a game is kept and enters no rating |

### `studies/balanced-20261202/encodings.jsonl.gz`

One row per message written in these runs that a game of `readings.jsonl.gz` reads (messages that no game reads are
not here). A November message read again is in `benchmark/encodings.jsonl.gz`.

| Column | Meaning |
|---|---|
| `encoding_id` | id of the message (an integer), as `encoding_id` in `readings.jsonl.gz` |
| `question_id`, `family`, `kind`, `vocabulary` | as in `encodings.jsonl.gz` of the benchmark |
| `encoder_model`, `encoder_lab`, `encoder_effort` | the writer and its requested effort |
| `source_run` | the run folder that wrote it |
| `arm` | the arm of the plan's message line |
| `clue_raw` | the writer's text as written; null when there is none |
| `clue_delivered` | what the readers saw: the text after cleaning, in lower case, each off-list word replaced by `___` |
| `clue_words` | words in the delivered message, each `___` counted as one |
| `clue_words_struck` | how many of those words were struck out |
| `encoder_outcome` | `written`, `refused`, `cut` (the reply ended at its limit), `unreadable` or `empty` (no word left after cleaning) |
| `encoder_fail` | `content_filter` (refused) or `length` (cut); null otherwise |
| `encoder_cut_limit` | for a cut reply, the limit it ended at (`own limit`, `guard`); null otherwise |
| `refusal_notice` | the text the provider returned with a refusal (at most 300 characters); null otherwise |
| `encoder_host` | the provider that served the writer's call |
| `encoder_token_cap` | the `max_tokens` sent with the writer's call |
| `encoder_output_tokens` | output tokens the provider reported |
| `encoder_reasoning_tokens` | reasoning tokens the provider reported (a missing count is 0) |
| `encoder_finish_reason` | the provider's finish reason |
| `encoder_two_calls` | true when the first reply could not be read and the harness called again |
| `encoder_cost_usd` | dollars the writer's call cost, as the provider stated (two calls added) |
| `prompt_sha256` | sha256 of the writer's prompt |
| `encoder_response_id_sha256` | sha256 of the provider's response id |
| `check` | `pass`, or the writer's failed checks (from the import) |
| `readings` | readings of this message in `readings.jsonl.gz` |
| `readings_counted` | how many of them count |

### `studies/balanced-20261202/runs.json`

| Field | Meaning |
|---|---|
| `what` | what the file holds |
| `built_by` | the script that wrote it |
| `counts` | games that reached an end, messages written, games counted, graded, graded and counted |
| `harness_code_difference` | the uncommitted difference of the harness that played every folder: its sha256, size and text (`distinct` is 1 when every folder kept the same one) |
| `runs` | one entry per run folder: its name, `run_number` (the id prefix), start time, harness commit and whether it was dirty, its `code_diffs` with sha256, the plan file (`plan_file`, `plan_file_sha256`), the config and games files with their sha256 and whether the copies beside the plans still match, the sha256 of its plan.jsonl and plan_encodings.jsonl, games planned and ended, counted, outcomes, arms, `max_tokens_by_model`, `provider_pins`, `evaluator_max_tokens`, `cost_usd_rows` (the calls behind the exported rows), `cost_usd_all_calls` (every call the folder's own go made), `last_call_at` (the newest reader or judge call among the exported games) and `last_go_ended` (false while the folder was still playing when this was built) |

### `studies/balanced-20261202/length-20261201/readings.jsonl.gz`

The fixed-length writing of 1 December 2026 (`fair62-len200-20261201`, `fair62-len800-20261201`; its own `README.md`):
the four OpenAI flagships told to write 150 to 200 or 600 to 800 words. Not the benchmark's prompt, hosts not
pinned, the November ceiling of 64,000 tokens: no rating uses these games. Columns as in
`studies/balanced-20261202/readings.jsonl.gz`; its run numbers (90, 91) keep its ids apart from the panel's.

| Column | Meaning |
|---|---|
| `game_id`, `encoding_id`, `message_source`, `question_id`, `family`, `kind`, `vocabulary`, `encoder_model`, `encoder_lab`, `encoder_effort`, `decoder_model`, `decoder_lab`, `decoder_effort`, `relation`, `source_run`, `encoding_run`, `arm`, `p_inclusion`, `outcome`, `score`, `grading`, `guess`, `explanation`, `judge_reason`, `refusal_notice`, `decoder_host`, `decoder_output_tokens`, `decoder_reasoning_tokens`, `decoder_reasoning_kind`, `decoder_token_cap`, `decoder_finish_reason`, `decoder_two_calls`, `decoder_cost_usd`, `decoder_prompt_sha256`, `decoder_response_id_sha256`, `judge_host`, `judge_cost_usd`, `judge_response_id_sha256`, `cut_role`, `cut_limit`, `cut_tokens`, `host_pinned`, `check`, `check_critical`, `check_detail`, `counted` | as in `studies/balanced-20261202/readings.jsonl.gz`; `arm` is `writing` for all |

### `studies/balanced-20261202/length-20261201/encodings.jsonl.gz`

| Column | Meaning |
|---|---|
| `encoding_id`, `question_id`, `family`, `kind`, `vocabulary`, `encoder_model`, `encoder_lab`, `encoder_effort`, `source_run`, `arm`, `clue_raw`, `clue_delivered`, `clue_words`, `clue_words_struck`, `encoder_outcome`, `encoder_fail`, `encoder_cut_limit`, `refusal_notice`, `encoder_host`, `encoder_token_cap`, `encoder_output_tokens`, `encoder_reasoning_tokens`, `encoder_finish_reason`, `encoder_two_calls`, `encoder_cost_usd`, `prompt_sha256`, `encoder_response_id_sha256`, `check`, `readings`, `readings_counted` | as in `studies/balanced-20261202/encodings.jsonl.gz` |

### `studies/balanced-20261202/length-20261201/runs.json`

| Field | Meaning |
|---|---|
| `what`, `built_by`, `counts`, `harness_code_difference`, `runs` | as in `studies/balanced-20261202/runs.json` |

### `studies/new-secrets-20261202/questions.json`

The 24 fresh random secrets (`N01` to `N24`) drawn by seed for Test B (`panel-newsecrets-20261202-p01`), kept separate from the 45 benchmark secrets.

| Field | Meaning |
|---|---|
| `id` | secret id (`N01` to `N24`) |
| `family` | secret category (`Named idea`, `Abstract word`, `False statement`, `Nested statement`) |
| `kind` | `word` or `statement` |
| `target` | the secret text |
| `anchors` | map of grade (`3`, `2.5`, `2`, `1`, `0`) to example guesses |
| `note` | optional note on the secret |
| `draw_source` | source list from which the secret was drawn, when recorded |
| `draw_rank` | rank or index in the source draw, when recorded |

### `studies/new-secrets-20261202/encodings.jsonl.gz`

The 384 messages written by four OpenAI models (`gpt-6-astra`, `gpt-6.2-astra`, `gpt-6.1-sol`, `gpt-6.2-sol`) at `low` and `high` effort across `person-do-thing` and `thing-do-thing` on `N01` to `N24`.

| Column | Meaning |
|---|---|
| `encoding_id` | unique integer message id in this study |
| `harness_encoding_id` | local encoding id inside the run folder |
| `row_id` | run row identifier (e.g. `encode-...`) |
| `source_run` | run folder name (`panel-newsecrets-20261202-p01`) |
| `question_id`, `family`, `kind`, `vocabulary` | secret id, family, kind and word list |
| `encoder_model`, `encoder_lab`, `encoder_effort` | writer model, lab and requested effort |
| `clue_raw` | writer's text as written |
| `clue_delivered` | cleaned text delivered to readers |
| `clue_words` | words in `clue_delivered` |
| `clue_struck` | off-list words struck out as `___` |
| `clue_cut` | words cut beyond the 1,000-word cap |
| `encoder_fail` | failure reason if any; null when written |
| `encoder_host` | provider endpoint that served the writer call |
| `encoder_token_cap` | `max_tokens` sent to the writer |
| `encoder_output_tokens` | output tokens reported |
| `encoder_reasoning_tokens` | reasoning tokens reported |
| `encoder_cost_usd` | call cost in USD |
| `encoder_prompt_sha256` | sha256 of the writer prompt |
| `encoder_response_id` | hashed provider response id (`gen-<20 hex>`) |
| `ts` | UTC timestamp of the call |

### `studies/new-secrets-20261202/readings.jsonl.gz`

All 1,536 readings (384 messages x 4 readers, 100% graded, 0 failures) of Test B.

| Column | Meaning |
|---|---|
| `game_id` | unique integer game id in this study |
| `harness_game_id` | local game id inside the run folder |
| `encoding_id` | joins `studies/new-secrets-20261202/encodings.jsonl.gz` |
| `source_run`, `arm`, `counted` | run folder, study arm (`test_b_new_secrets`), and whether counted |
| `question_id`, `family`, `kind`, `vocabulary` | secret id, family, kind and word list |
| `encoder_model`, `encoder_lab`, `encoder_effort` | writer model, lab and effort |
| `decoder_model`, `decoder_lab`, `decoder_effort` | reader model, lab and effort |
| `relation` | `cross_developer`, `same_developer` or `same_model` |
| `outcome`, `score`, `grading`, `guess` | reading outcome (`played`), grade (0 to 3), grading method (`exact` or `judge`) and guess |
| `decoder_explanation` | reader's public explanation |
| `judge_why` | judge rationale (null for exact matches) |
| `decoder_host`, `decoder_token_cap`, `decoder_output_tokens`, `decoder_reasoning_tokens`, `decoder_cost_usd` | reader call host, token cap, usage and USD cost |
| `decoder_prompt_sha256`, `decoder_response_id` | sha256 of reader prompt and hashed provider response id |
| `judge_host`, `judge_cost_usd`, `judge_prompt_sha256`, `judge_response_id` | judge call host, cost, prompt hash and hashed response id |
| `ts` | UTC timestamp of the reading |

### `studies/new-secrets-20261202/summary.json`

Paired writer contrasts (GPT-6.2 Astra minus GPT-6 Astra; GPT-6.2 Sol minus GPT-6.1 Sol) with 4,000-draw secret-level bootstrap intervals and provenance hashes.

| Field | Meaning |
|---|---|
| `study`, `run`, `built_by` | study name, run folder and builder script (`tools/build_newsecrets_study.py`) |
| `draw_seed`, `secrets`, `messages_written`, `games_assigned`, `games_graded`, `by_outcome`, `cost_usd` | design seed, row counts, outcome breakdown and total cost |
| `bootstrap_seed`, `bootstrap_draws` | seed and replicate count for secret-level bootstrap intervals |
| `writers` | per-writer mean grade, full-credit rate and by-effort breakdown |
| `paired_writer_gaps` | paired writer differences overall, by effort, by vocabulary and by kind, with 95% secret-level CIs and approximate rating-point equivalents |
| `provenance` | sha256 hashes of the run plan, encodings plan, question file and draw record |

### `studies/multimedia-exploratory/codex_sessions.csv`

Index of 52 exploratory Codex Desktop reconstruction sessions (video, audio, portrait), explicitly labelled `exploratory_uncontrolled`. No benchmark rating or headline claim rests on these sessions, and zero third-party audio/video binaries are shipped (`A8-F07`).

| Column | Meaning |
|---|---|
| `session_id` | Codex session identifier |
| `rollout_date`, `timestamp` | date (`YYYY-MM-DD`) and UTC timestamp |
| `is_fork` | `1` if the session was forked from an earlier chat, else `0` |
| `in_audit_08` | `1` if also examined in `audit/08-multimedia`, else `0` |
| `medium`, `subject` | modality (`film`, `sound`, `image`, `mixed`) and subject label |
| `model`, `effort` | model and requested effort recorded in the session |
| `sandbox_policy` | Codex sandbox policy (`danger-full-access`, `workspace-write`, or empty) |
| `evidence_grade` | `exploratory_uncontrolled` for every row |
| `tool_calls`, `web_search_calls`, `imagegen_calls` | counts of tool, web-search and image-generation calls |
| `title_in_dir_listing` | `1` if a directory listing printed a title-bearing source filename, else `0` |
| `source_refs` | count of references to local source media files |
| `evidence_flags` | semicolon-separated provenance/isolation flags |
| `rights_status` | copyright/provenance classification (`A8-F07`) |
| `prompt_preview` | scrubbed preview of the opening user prompt |

### `studies/multimedia-exploratory/codex_transcripts.jsonl.gz`

Scrubbed user and assistant text excerpts (capped at 1,000 characters per turn, up to 12 turns per role; home-folder paths shortened to `~`; e-mail addresses, private links and base64 blobs removed; folder paths and media file names remain) for the 52 archived exploratory sessions.

| Column | Meaning |
|---|---|
| `session_id`, `rollout_date`, `timestamp`, `is_fork`, `in_audit_08`, `medium`, `subject`, `model`, `effort`, `sandbox_policy`, `evidence_grade`, `rights_status` | session metadata matching `codex_sessions.csv` |
| `tool_calls`, `web_search_calls`, `imagegen_calls`, `title_in_dir_listing`, `source_refs` | tool-use and source-leakage indicators matching `codex_sessions.csv` |
| `tool_names` | sorted list of distinct tool names called in the session |
| `files_mentioned` | scrubbed basenames of media or text files referenced |
| `user_turns`, `assistant_turns` | lists of scrubbed user and assistant text excerpts |

## analysis/

Outputs of scripts in `tools/`; each file names the script and seed that wrote it. `robust/` holds the rating, one
number per model, from every valid game of November and of 2 December (`ratings.csv`, with intervals and tie groups;
`tools/robust_ratings.py` and `tools/robust_tables.py`; its `README.md` describes every file and column and the limits).
`global/` holds the November fit: the earlier rating (`unified.csv`), the fit that adds a term for each model at each
effort, and the effort analysis (its `README.md` describes every file and field); `same_developer.json` the same-developer term of the grid fits; `random_sample.json` eight games
drawn by seed without regard to their grade (`tools/paper_samples.py`), so that not every example shown is
chosen by hand.

## What is not here

The raw provider logs: every request body, every reply body, run manifests with code commits and file hashes
(13 GB). They are in the author's private archive. The export keeps the provider's reasoning text but not
request headers, keys, account identifiers or response ids (the studies keep a sha256 of each response id).
