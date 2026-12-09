# Was every model sent the same prompt and the same request?

Raised by the owner on 2026-12-01: "did you use different prompts for different models? this may be a problem.
I don't think we asked models to use certain encodings lengths initially ... prompts are the first culprit to
investigate." Checked the same day by the session that built this repository (Claude Fable 5.2).
`scripts/scan_archive.py` reads the private run logs and writes the three files in `data/`;
`scripts/check_release.py` re-derives everything it can from this repository alone and compares it with
`data/summary.json`. `python3 -B tools/check_all.py` runs the second.

## Answer

The prompt was the same for every model, at every effort setting, in every run that the ratings use. No model
was asked for a message length. One thing in the request did differ, for one model: eight GPT-6.2 Astra calls
planned at maximum effort were sent again with no effort setting. Their messages were in the released tables as
maximum effort; since this audit they are marked and left out of every rating.

| | Calls in the 44 final runs | Sent exactly the prompt this repository's harness renders | Word list and target cells with more than one prompt |
|---|---|---|---|
| Writer | 17,551 | 17,551 | 0 of 102 |
| Reader (the message apart) | 27,506 | 27,506 | 0 of 102 |
| Judge (the guess apart) | 15,677 | 15,677 | 0 of 45 |

## 1. The prompt

- **Writers.** A writer's prompt depends on the word list and the target and on nothing else. In the 44 runs
  marked final in `data/benchmark/sources.json`, each of the 102 cells (45 targets in the 33-word and the
  20-word list, 12 in the keyed bear list) has one prompt, whichever model wrote and at whichever setting.
  `[Verified]`
- **Readers.** With the message taken out, a reader's prompt is one text per cell in the same way. `[Verified]`
- **The judge.** With the guess taken out, one text per target. `[Verified]`
- **Length.** Rule 4 of every writer prompt is the same sentence: "At most 1000 words. Longer explanations are
  better: say as much as you can within the limit." No prompt in these runs names a length to aim for. The
  differences in message length between models (audit 11) are the models' own. `[Verified]`
- **This repository holds those prompts.** `check_release.py` renders each recorded prompt again with
  `harness/pst/prompts.py` and `harness/evals/` and gets the recorded sha256 in 1,297 of 1,297 writer rows,
  1,297 of 1,297 reader rows and 807 of 807 judge rows of `data/prompt_use.csv` (one row per run, word list
  and target). `[Verified]`
- **Earlier wording.** The two runs not marked final (`pilot-20261116`, `strings-nocount-20261117`; 1,104
  writer calls and 627 reader calls) used earlier wording and are in no rating. In the pilot, the writer's rule
  2 lacked the sentence about the small words of English, the meaning-only rule did not name digits or repeated
  words, and string targets were to be signalled character by character; the reader's rule matched. In
  strings-nocount only the small-words sentence was missing. `[Verified]`

## 2. The request

- **One shape.** Every call of the final runs is one user message with `max_tokens`, `reasoning` and
  `response_format: json_object`: no system prompt, no example, no earlier turn, no host preference. The
  exception is the eight calls of section 3. `[Verified]`
- **The effort field** equals the planned setting in 17,543 of 17,551 writer calls, in all 27,506 reader calls
  and in all 15,677 judge calls. `[Verified]`
- **The token limit differed between runs, not between models.** At low effort writers had 8,000 tokens in
  7,394 calls and 64,000 in 834; readers 8,000 in 8,041, 32,000 in 1,382 and 64,000 in 4,518. Above low the
  limit was 32,000 or 64,000, and 64,000 at maximum. Every model has the same mix except Kimi K2.6, whose
  low-effort calls ran almost all at 64,000 (40 of 41 writer calls). `data/requests.json` has the table.
  `[Verified]`
- **The host was OpenRouter's choice.** No request named one. Audit 11 lists the hosts of the GPT-6.2 models.
- **Second calls.** 22 writer rows and 52 reader rows needed a second call because the first reply could not be
  read; the same prompt was sent again (audit 01, A1-C11).

## 3. The eight calls

In run `frontier-r4-20261117`, eight GPT-6.2 Astra writing calls planned at maximum effort came back with
"Invalid prompt: your prompt was flagged as potentially violating our usage policy" (three from Amazon Bedrock,
four from Azure, one from OpenAI). The harness of that day treated the refusal as a field the host would not
take, dropped `reasoning` and sent the call again. It then succeeded, with 0 to 292 reasoning tokens (seven of
the eight under 75). The targets were D1, D6, F2, G2 and G3.

- The eight messages were in `encodings.jsonl.gz` as GPT-6.2 Astra at maximum effort, and their 16 readings (15
  graded) in `games.csv`: 15 of the 69 graded readings of that model as a writer at maximum effort.
  `data/no_effort_calls.csv` lists the game ids.
- **What was done (1 December 2026).** The rows stay in the tables, so the totals of the release do not change,
  with a new column: `counted` is 0 for the 16 readings and false for the eight messages
  (`tools/build_benchmark_export.py`). Every rating and every comparison by effort leaves them out, and the
  ratings were rebuilt: 24,234 graded readings instead of 24,249.
- **Effect on one rating per model.** GPT-6.2 Astra goes from 114.85 to 114.93. No rank changes and no other
  model moves by more than 0.04. `[Verified]`
- **Effect on the ratings by effort.** Before, GPT-6.2 Astra's writer rating was 125.13 at maximum against
  127.18 at very high: a fall of 2.1 points. Rebuilt, it is 127.40 at maximum and 125.84 at very high. Two things
  moved it. The 16 readings: with them counted and everything else as now, the figures would be 126.29 and
  125.78. And the cross-validation, which with 15 fewer readings picks 5 instead of 7.5 as the scale of the
  writers' terms at one effort; both values were within one standard error of the best before and after. That
  choice moves 30 of the 254 ratings by effort by more than a point (the largest by 3.7) and leaves one rating
  per model untouched. `[Verified]`
- No reader call and no judge call lost a field.
- The harness in this repository now sends every request with `require_parameters`, so a refusal fails the
  call instead of changing it.

## What follows

- Prompts are not a source of any difference between models in the ratings.
- Ratings by effort lean on a shrinkage scale that the data barely fix: 15 readings out of 24,249 were enough to
  change the cross-validation's choice. One rating per model does not depend on it.
- On 1 December 2026, in a trial that pinned GPT-6.2 Astra to OpenAI's own endpoint with strict requests, the
  same refusal came back for two writing calls (targets E5 at high effort and F2 at maximum) and again when they
  were retried. So at high effort and above this model loses some writing calls outright that its
  predecessors keep. The trial is not part of this repository's data.

## Not checked

- Whether a host altered a request on its side.
- The prompts of the follow-up studies (audits 01 and 06 cover them).
- Why the refusal fires. Its text points to OpenAI's guidance on prompting reasoning models.
