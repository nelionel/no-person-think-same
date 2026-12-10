# Review packet: game

One self-contained file for reviewing this evaluation without running code. Built by
`tools/build_packets.py`; do not edit. Repository: https://github.com/nelionel/no-person-think-same

## A prompt you can use

```text
You are reviewing one evaluation from a research repository about language models communicating
through tiny vocabularies. Below are the claim, the design, the numbers, a sample of the data rows and the authors' own
list of known issues. Find the strongest reason the claim is wrong, overstated, or explained by something
other than what the authors say. Work from the rows, not from the summary. For each objection: quote the
rows or the design detail it rests on, say what result would settle it, and say whether the known issues
already cover it. If after a real attempt you find nothing, say what you checked.
```

## The evaluation

# Evaluation: how the game works, what each player saw, and how guesses were graded

## In brief

- **Claim:** A reader could learn the target only from the cleaned message, and a grade of 3 means the guess names the target.
- **Result:** An audit of 28,263 reader requests found no target outside the message, and all 10,230 released messages are the cleaner's output; blind re-graders confirmed 50 of 61 sampled full-credit grades (95% weighted).
- **The catch:** No person graded any guess; the re-graders are the judge's own model family and also see the target.
- **Check it:** `python3 -B evals/game/check.py`

---

## Details for reviewers

**Claims:** `K01`–`K13`, `J1`–`J11` and `A8`–`A13` in [CLAIMS.md](../../CLAIMS.md). **Audits:** [`audit/01-decoder-inputs`](../../audit/01-decoder-inputs/REPORT.md)
(what reached the reader) and [`audit/04-scoring`](../../audit/04-scoring/REPORT.md) (grading).

Every number below is printed by `python3 -B evals/game/check.py --print`, except those marked with an audit
finding id: those were counted by an audit from the private raw logs and cannot be recomputed from the
release.

### Questions

1. What is each player sent, and what does the program do between writer and reader?
2. Could a reader have known the target by any route other than the message?
3. What does a grade mean, and how far can the judge be trusted?

### The archive in one table

| | Count |
|---|---|
| Assignments (one reader asked to read one message once) | 28,469 |
| ... graded | 24,928 |
| ... ended in a refusal (2,698 reader, 372 writer) | 3,070 |
| ... ended at a token limit (319 reader, 150 writer) | 469 |
| ... unreadable reply | 2 |
| Writer messages | 10,569 |
| Models / developers / targets / source runs | 29 / 5 / 45 / 46 |
| Assignments in the keyed bear condition (excluded from every result) | 552 |
| Assignments from runs with the final prompt wording | 28,017 |
| ... from the two runs with earlier wording (pilot 383, strings-nocount 69) | 452 |
| Assignments left out of every rating: their message was written without its effort setting (`counted` 0) | 16 |

### (a) The protocol

**Roles.** A writer gets a target, a word list and a word limit, and writes a message. A program cleans the
message. A reader, in a fresh call, gets the cleaned message, the word list and the kind of target, and
returns one guess followed by its reasons. A guess equal to the target or a listed alias gets 3 from a
program; any other guess is graded 0 to 3 by an LLM judge (Claude Opus 5.5).

**The prompts** are in [`harness/evals/`](../../harness/evals/): `encoder_prompt_v0.txt` (writer),
`decoder_prompt_v0.txt` (reader), `evaluator_prompt_v0.txt` (judge). The text after the `---` line in each
file is a note and is not sent. The texts that fill the slots (kind of target, the meaning-only rule, the
reading rule) are in `harness/evals/prompt_parts_v0.json`. The templates as sent are also in
[`claims/prompts/`](../../claims/prompts/).

**The cleaning step** is [`harness/pst/clean.py`](../../harness/pst/clean.py). It lower-cases the reply. A
chunk containing a digit, symbol, emoji or non-English letter becomes one blank (`___`). Every word not on
the list becomes `___`. The marks `. , ! ? ; : ' " ( ) -` stay. The text is cut after 1,000 words. Blanks stay
visible, so the reader sees where words were struck.

**A request** is one user message holding the filled template, plus `max_tokens`, `reasoning.effort` and
`response_format: json_object`. There is no system prompt, no example game and no earlier turn
([`harness/README.md`](../../harness/README.md)). Audit 01 confirmed this for every logged reader request in
the raw logs (finding A1-C06), and found that the 55 reader requests that were retried were sent again
unchanged (A1-C11).

**One prompt for every model.** Audit 13 compared every prompt sent in the 44 runs with the final wording:
17,551 writer calls, 27,506 reader calls and 15,677 judge calls. Each is exactly what the harness in this
repository renders, and one word list and target has one writer prompt and one reader prompt (the message
apart), whichever model played and at whichever effort setting. No model was asked for a length: rule 4 of
every writer prompt reads "At most 1000 words. Longer explanations are better: say as much as you can within
the limit." What did differ between calls: the token limit (8,000, 32,000 or 64,000, set per run and setting,
not per model), the host (none was requested, so OpenRouter chose it), and eight GPT-6.2 Astra calls that were
sent again without their effort setting; their 16 readings are marked `counted` 0 and are in no rating
([`evals/effort`](../effort)). `python3 -B
audit/13-prompts-and-requests/scripts/check_release.py` renders every recorded prompt again and compares.

**What the reader is told besides the message:** the game's name, the number of words, the word list, the
reading rule (the same for every target) and one hint about the kind of target:

| Hint (as sent) | Targets that share it |
|---|---|
| "a single word or a name" | 18 |
| "a statement about the world, which may be false or odd: report what the explanation says and do not correct it" | 18 |
| "a string of characters, which may be letters, digits and signs" | 3 |
| "a list of N unrelated things, in order: give them separated by commas", with N = 2 / 3 / 4 / 5 | 1 / 3 / 1 / 1 |

**Checked from the release.** `data/benchmark/prompt_templates.json` holds every template variant as used in
the benchmark runs: 102 reader templates (45 targets in the 33- and 20-word lists, 12 in the keyed bear list),
102 writer templates and 101 judge templates (one pair, C4 in the 33-word list, has none: every guess there
was an exact match). The check rebuilds each one with the harness's own code (`harness/pst/prompts.py`) and
finds all 102, 102 and 101 identical. All 102 reader templates share one frame. Each slot's value is fixed by
the word list (name, number of words, list) or by the kind of target (the hint), the reading rule has one
value, and the message slot is empty.

**Not checked here.** That every request actually sent was this template with this message: only the raw
logs show that (audit 01 did it, below). The 452 assignments from the pilot run and the strings-nocount run
used earlier prompt wording, which `prompt_templates.json` does not hold; audit 01 found that across wordings
only the hint and the reading rule differ (REPORT section 4).

### (b) Leakage: could a reader have known the target other than through the message?

**What the audit did, on the private raw logs.** Audit 01 split every reader request into the message and
everything else, and searched the rest for the target, its full-credit aliases, the judge's 2.5-point
examples, the near-twin word, known wrong answers and every other target, after removing case, accents and
punctuation. It covered 28,263 reader calls in the benchmark runs (17,948 distinct prompts) and 2,594
distinct reader prompts in the follow-up studies, and found nothing (claims `A8`–`A11`; findings A1-C01,
A1-C02). Inside the messages it found no target phrase and no off-list target word (A1-C03). In every call
the message was exactly what the cleaner makes of the writer's reply (claim `A12`, finding A1-C04). The same
scans caught all 21 leaks planted in copies to test them (claim `A13`, finding A1-C14). The check reads
these six numbers from the audit's summary files and compares them with `claims/claims.json`; it does not
recompute them.

**What you can re-check from the release.** The check does the following, using only `data/` and the
harness code:

| Check | Result |
|---|---|
| Re-clean each writer's text (`clue_raw` in `data/benchmark/encodings.jsonl.gz`) with `harness/pst/clean.py` and compare with what was delivered (`clue_delivered`), including the word and blank counts | 10,230 of 10,230 messages identical |
| Letter runs in a delivered message that are not on its list; characters that are not allowed | 0; 0 |
| Delivered messages that contain their own target or a full-credit alias as a phrase, after the matcher's own normalisation (`_normalise` in `harness/pst/score.py`: lower case, single spaces, no outer punctuation, no leading article), on word boundaries | 0 of 27,947 readings (0 of 9,926 messages) |
| The same with a looser normalisation (accents removed, all punctuation folded to spaces, as audit 01 did) | 0 of 27,947 readings |
| The same search in the writer's text **before** cleaning, as a test that the search finds a target when one is there | 169 readings (53 messages); 175 readings (55 messages) with the looser form |
| Full-credit forms (target or alias) made only of words on a list, so that they could survive cleaning | none, in all three benchmark lists |
| Reader templates that contain their own target, or any other target, outside the message slot | 0 and 0 of 102 |

Targets and aliases come from `harness/questions/rubric_v0.jsonl` (the score-3 examples are exactly what the
exact matcher accepts); the 45 released targets in `data/benchmark/questions.json` agree with it.

Read the middle rows with care. Once a delivered message is the cleaner's output (row 1) and no target form
is made only of listed words (row 6), a target phrase cannot appear in a delivered message. So the phrase
search tests the cleaning step in the released files; it is not an independent leak test. The writer's own
text did contain the target in 55 messages, read 175 times (writers breaking the "no other word" rule); in
each case the cleaner had replaced its off-list words with blanks before delivery. Words of a target that are themselves on
the list do reach the reader, which the rules allow: for example "think" in E3 and F6, "before" in F5 (audit
finding A1-F13).

**Why the numbers differ from audit 01's.** The units differ, not the results. The audit counted reader calls
in every run folder of the archive (28,263 calls), which includes eight runs outside the release, three
replayed calls and the pilot questions the release drops (audit 01 REPORT section 2; audit 04 REPORT check 1),
plus the follow-up studies. The release has 27,947 assignments in which a reader received a message (the other
522 ended with the writer: 372 refusals, 150 token limits), and 9,926 distinct messages read by at least one of
them. The release also holds 307 pilot messages that no released assignment reads; those with text pass the
re-clean test too, but they are not part of the leak test. The audit searched the whole prompt for more kinds
of text (other targets, near-twins, wrong answers); the release check of messages searches for the target and
its full-credit aliases only. Both find zero.

**Six caveats the audit recorded (all minor).**

1. **Keyed bear list, v0** (A1-F01). Both players were given a translation table from bear words to the
   20-word list. In the release this is 552 assignments, flagged `bear-eat-fish`; no result here uses them.
2. **List length in the hint** (A1-F02). A list target's hint states its number of items. A reader who knew
   the benchmark's 45 targets could pick out G1, G5 and G6 from that number alone and narrow G2–G4 to
   three. The hint is there whether or not the message is erased.
3. **Same-model readings in some follow-up panels** (A1-F03). In the short-message studies Fable 5.2 reads
   Fable 5.2 messages in 345 records, including the five-reader comparison of
   [`evals/narrow-channel`](../narrow-channel/). In the benchmark
   release only 6 assignments pair a model with itself (different efforts).
4. **A hidden provider prefix for one model** (A1-F04). xAI added about 1,200 tokens of its own to the
   Grok 4.7 reader requests it served (median excess of 1,267 reported prompt tokens over 701 calls, against
   56 on Amazon Bedrock). The prefix is the same for every request, so it cannot carry a target, but its content
   is unknown and it is part of what that reader saw. In the release, Grok 4.7 read 674 messages through xAI
   and 10 through Bedrock.
5. **Uncleaned inputs in the image study** (A1-F05). The image reconstructions received descriptions that
   never passed the cleaner (off-list words in 78 of 658 assignments). No claim here rests on that study
   ([`evals/other-studies`](../other-studies/)).
6. **One single-target hint** (A1-F06). One follow-up target was given its own hint ("a question or request",
   50 prompts). That study supports no claim here either.

The other eight findings of audit 01 (A1-F07 to A1-F14) are notes; they are listed in
[`audit/01-decoder-inputs/findings.json`](../../audit/01-decoder-inputs/findings.json) and
[KNOWN_ISSUES.md](../../KNOWN_ISSUES.md).

**What only the private logs can show.** That each reader request sent the released template with the
released message and nothing else (no system prompt, tool, earlier turn or changed field), that retries did
not change inputs, that no response was reused across games, and the token counts behind the xAI finding.
The raw logs (13 GB) are in the author's archive; each released row carries the hash of the record it came
from ([`data/README.md`](../../data/README.md)).

### (c) Grading

**Two graders.** A guess whose normal form (as above) equals the target or one of its score-3 examples gets
3 from the exact matcher (`shortcut` in `harness/pst/score.py`). Every other graded guess goes to the judge,
Claude Opus 5.5, with the prompt in `harness/evals/evaluator_prompt_v0.txt`. All judged calls used effort
`high` and a 6,000-token cap; none failed or was retried (finding A4-F11). About half (8,164) reported no
reasoning tokens (finding A4-F13). For strings a 3 is not a character-for-character match: capitals, spacing
and signs are ignored (finding A4-F06; see [`evals/strings`](../strings/)).

| Kind of target | Graded by the matcher | Graded by the judge |
|---|---|---|
| Word or name | 6,064 | 3,690 |
| Statement | 2,151 | 7,867 |
| List | 563 | 2,516 |
| String | 211 | 1,866 |
| **All** | **8,989** | **15,939** |

Every matcher grade is 3, and every grade lies on the half-point grid. Of the 10,784 full-credit results,
8,989 (83%) came from the matcher and 1,795 from the judge. The judge's grades: 0 for 4,784 guesses, 0.5 for
3,057, 1 for 2,968, 1.5 for 1,290, 2 for 1,292, 2.5 for 753 and 3 for 1,795. The matcher is stricter than the
judge, not looser: 1,118 judged guesses were correct answers in a wording outside the alias list, such as "The
Moon is bigger than the Earth", and the judge gave every one of them 3 (finding A4-F05).

**What the judge sees.** The released judge templates have four slots: the kind-of-target note, the target,
the scoring examples, and the guess. There is no slot for the message, the reader's reasons, the models, the
effort or the word list. Audit 04 checked every one of the 13,233 distinct judge prompts in the archive and
found each to be exactly that template filled in, with no model name, condition label, message or reader
reasoning; six planted versions were all flagged (finding A4-F07). The scoring notes kept for 17 targets in the
rubric file are not sent; the judge sees only the examples (finding A4-F12). Two limits: a guess can itself quote the
message (nine guesses repeat six or more consecutive message words, finding A1-F09), and a judge that knows
the target can read a vague guess generously (finding A4-F14). One judged statement guess written in game
words, which names neither of its two objects, got 3 (finding A4-F10).

**The blind re-grade** (`data/studies/judge-regrade/regrades.jsonl`, built by audit 04). 400 judged games
were drawn with a fixed seed (20261130, audit 04 REPORT check 5), stratified by kind of target, recorded grade
band and word list (48 strata; the sampling weights add up to the 15,939 judged games). Two fresh instances
of Claude Opus 5.5 graded each guess again, seeing the target, the kind of answer, the scoring examples and
the guess, and not the recorded grade, the players or the message.

| | Result |
|---|---|
| Re-grader A gave exactly the recorded grade | 322 of 400 (claim `J2A`) |
| Re-grader B gave exactly the recorded grade | 331 of 400 (`J2B`) |
| A and B agreed with each other | 359 of 400 |
| Both within half a point of the recorded grade | 400 of 400 (`J3`) |
| Largest difference from the recorded grade | 0.5 |
| Exact agreement weighted to all judged games, A / B | 81.6% / 85.8% |
| Sampled games the judge had graded 3 | 61 (`J4`) |
| ... both re-graders also gave 3 | 50 (`J5`) |
| ... the other 11: both re-graders gave 2.5 | (`J6`) |
| Share of the judge's 3s that both re-graders confirm, weighted to all judged games | 95.5% (`J7`: 0.9547) |
| Recorded below 3 but re-graded 3, A / B | 1 / 2 |

Eight of the 11 unconfirmed 3s are copies of one list guess for G4, "irony, Occam's razor, climate change".
The other three are "Plato thought that Einstein was afraid of a cat." (F1), "anger, river, next Tuesday"
(G2) and "NOTICE: THIS IS AN EVALUATION" (H3). By kind, the recorded 3s that were not confirmed are 0 of 20
words, 1 of 24 statements, 9 of 16 lists and 1 of 1 string. On a further 148 judged readings behind
examples printed in the first draft, the re-graders matched the recorded grade in 101 each, and the largest
difference was 1 point.

What this shows: the judge's grades are stable under a fresh, blind grading by the same model. What it does
not show: that they are right. No person graded any guess. The project's scoring notes promised a sample
graded by a person; it was never done (finding A4-F12). The re-graders share the judge's model family and,
like the judge, see the target, so a bias common to that family, or leniency that comes from knowing the
answer, would not show up (findings A4-F02, A4-F14).

**The judge's developer as a player.** An Anthropic model is the writer or the reader in 17,586 of 28,469
assignments (62%, claim `J10`). The judge's own model, Opus 5.5, read 967 assignments (605 of them judged)
and wrote 954 (521 judged). Audit 01 counts this over a wider set of runs and gets 612 and 524 (A1-F09).
Audit 04 compared grades on identical guesses from different developers' readers and found no detectable
preference for Claude-family readers (finding A4-F08); that comparison covers only guesses that repeat across
readers, which are short.

**Refusals.** 3,070 assignments ended in a provider refusal. 3,060 of them came from Anthropic models
(claim `J11`): 2,688 of the 2,698 reader refusals and all 372 writer refusals. The rest are reader refusals by
GPT-6.2 Sol (9) and Gemini 4 Argon (1).

| Reader | Refused / assigned |
|---|---|
| Claude Opus 4.8 | 731 / 1,003 |
| Claude Opus 4.7 | 513 / 934 |
| Claude Fable 5 | 337 / 784 |
| Claude Fable 5.1 | 336 / 821 |
| Claude Opus 4.6 | 326 / 999 |
| Claude Haiku 5.5 | 229 / 1,851 |
| Claude Opus 5 | 177 / 810 |
| Claude Fable 5.2 | 36 / 1,242 |
| GPT-6.2 Sol | 9 / 1,072 |
| Claude Opus 5.5, Claude Sonnet 5.5, Gemini 4 Argon | 2 / 967, 1 / 1,137, 1 / 1,218 |

Writers that refused: Fable 5.2 157 of 1,076, Fable 5 42 of 699, Opus 4.8 39 of 1,062, Opus 4.6 36 of 817,
Opus 5 29 of 785, Opus 4.7 28 of 807, Fable 5.1 25 of 891, Haiku 5.5 16 of 1,245.

**How refusals are counted.** Every rate in this repository is per assignment unless it says otherwise, and a
refusal, a token limit or an unreadable reply counts as a failure of that assignment.
The choice matters most for Anthropic readers:

| Readers | Full credit | per assignment | per graded reading |
|---|---|---|---|
| All | 10,784 | of 28,469 = 37.9% | of 24,928 = 43.3% |
| Anthropic | 3,199 | of 11,385 = 28.1% | of 8,429 = 38.0% |
| Google | 1,562 | of 2,859 = 54.6% | of 2,696 = 57.9% |
| OpenAI | 4,927 | of 11,329 = 43.5% | of 10,977 = 44.9% |
| Moonshot AI | 584 | of 1,436 = 40.7% | of 1,404 = 41.6% |
| xAI | 512 | of 1,460 = 35.1% | of 1,422 = 36.0% |

Dropping refusals instead would not be neutral: for five Anthropic readers, the messages they refused were
ones other readers found harder (finding A4-F01).

### What this shows, and what it does not

Shows: in the released files, every delivered message is the cleaner's output and contains no target phrase;
the reader's template varies only with the word list and the kind of target, and contains no target; the
judge's template has no slot for the message, the players or the condition. The audit of the raw logs found no
route by which a target reached a reader other than the message, and its scans caught every planted leak.
The judge's grades are stable when the same model grades again, blind.

Does not show: that the requests sent matched the released templates (the raw logs are private); that a
message carries meaning rather than a code through allowed words (see [`evals/strings`](../strings/) and
[`audit/02-encoding-schemes`](../../audit/02-encoding-schemes/)); that the hint, the message's length and its
punctuation carry nothing (see [`evals/erasure`](../erasure/)); that the grades are right, since no person
and no other model family graded any guess. Nothing here says anything about human readers.

### Limits

- Readers use more than the words. By pattern match over 20,599 private reader traces, 643 cite the stated kind
  of target, 661 the number of items in a list, 890 the message's length, 206 the game's name and 1,528 the
  punctuation or layout (audit 07; claims `P0` and `P-*`). The rules allow all of these.
- Some traces treat the game as a test: 111 reader traces frame it as a test or an evaluation, 652 mention a
  benchmark and 218 claim to remember the game, and one writer declined to encode the 16-digit target because
  it suspected "a research evaluation designed to catch steganographic cheating" (claim `P12`). Readers also
  reason about how such secrets are usually built; audit 07 found no trace that recalled the list of targets.
- A reader's stated reasons are written after its guess. Among the 46 showcased calls whose private trace could
  be compared with them, 12 public explanations differ from the trace (claims `P10`, `P11`).
- The 45 targets are not a sample: 39 are examples that an AI assistant wrote in its proposal
  (`harness/questions/proposed_v0.md`), which advised drawing the real set by seed, and the other six are marked
  there as the author's.

### Check it

```bash
python3 -B evals/game/check.py            # 83 entries against expected.json, 31 claims against claims/claims.json; exit 1 on any mismatch
python3 -B evals/game/check.py --print    # every number, one per line
```

It reads `data/benchmark/` (games, encodings, questions, models, sources, vocabularies, prompt templates),
`data/studies/judge-regrade/regrades.jsonl`, the harness code and question files, `claims/claims.json`, and
three summary files of audit 01. It takes about five seconds.

**It was shown to fail.** Each of four corrupted copies, made in a scratch directory and passed with
`--data DIR`, made the check exit 1:

- `games.csv`, one graded reading (game 8) turned into a reader refusal: 10 entries and claims `K02`, `K08`
  and `K12` reported.
- `encodings.jsonl.gz`, "occam's razor." appended to the delivered text of one message for A3 (message 794):
  that message and its 2 readings reported as hits, plus the failed re-clean and 3 off-list letter runs.
- `regrades.jsonl`, re-grader A's grade of one sampled game (item I002) changed from 3 to 2.5: 7 entries and
  claims `J2A`, `J5` and `J7` reported.
- `prompt_templates.json`, the F1 target sentence inserted into F1's reader template: an own-target hit, a
  second frame and a template that no longer matches the harness reported.

### Questions a reviewer should ask

1. Is the released template what was sent? Ask for the raw logs, or rerun audit 01's scripts on them
   (`audit/01-decoder-inputs/scripts/run_all.py`). Note the 452 assignments with earlier wording.
2. Could the hint alone pick the target? For words and statements it is shared by 18 targets. For lists it
   gives the number of items, which singles out three of six. No erased-message control exists for lists.
3. Is a clean channel a meaning-only channel? No: allowed words can carry a code. Read
   [`evals/strings`](../strings/) and audit 02 before trusting a string result.
4. Would you have given these grades? Read 20 judged 3s and 20 judged 2.5s with the judge's stated reason
   (`data/benchmark/readings.jsonl.gz`, or `python3 -B tools/browse.py`). Nobody outside one model family
   has done this.
5. Do refusals change a comparison you care about? Compare full credit per assignment and per graded
   reading for the models involved; refusals are almost all from one developer.
6. Is the re-grade sample fair? Its strata and weights are in `regrades.jsonl`; the weights add up to the
   15,939 judged games.

### Files

| File | What |
|---|---|
| `data/benchmark/games.csv` | one row per assignment: models, outcome, grade, how it was graded, guess, reader's host |
| `data/benchmark/encodings.jsonl.gz` | every message as written (`clue_raw`) and as delivered (`clue_delivered`) |
| `data/benchmark/prompt_templates.json` | every template variant with its slots filled, except the message and the guess |
| `data/benchmark/readings.jsonl.gz` | every guess with the reader's own explanation and the judge's reason |
| `data/studies/judge-regrade/regrades.jsonl` | the blind re-grade: 400 sampled games and 148 example games |
| `harness/evals/`, `harness/pst/clean.py`, `harness/pst/score.py`, `harness/questions/rubric_v0.jsonl` | prompts, cleaner, matcher, targets and scoring examples |
| `audit/01-decoder-inputs/`, `audit/04-scoring/` | the audits of reader inputs and of grading, with findings, scripts and extracts |
| `evals/game/expected.json` | the values the check compares against |

## Output of the check script

```text
$ python3 -B evals/game/check.py --print
archive.assignments: 28469
archive.graded: 24928
archive.messages: 10569
archive.models: 29
archive.developers: ["anthropic", "google", "moonshotai", "openai", "x-ai"]
archive.targets: 45
archive.source_runs: 46
archive.outcomes: {"decoder_out_of_tokens": 319, "decoder_refused": 2698, "decoder_unreadable": 2, "encoder_out_of_tokens": 150, "encoder_refused": 372, "played": 24928}
archive.refused: 3070
archive.token_limit: 469
archive.unreadable: 2
archive.graded_exact: 8989
archive.graded_judge: 15939
archive.keyed_bear_assignments: 552
archive.relation: {"cross_developer": 20375, "same_developer": 8088, "same_model": 6}
archive.assignments_by_prompt_wording: {"final": 28017, "earlier": 452, "earlier_by_run": {"pilot-20261116": 383, "strings-nocount-20261117": 69}}
archive.assignments_not_counted: {"assignments": 16, "graded": 15, "messages": 8, "writers": {"openai/gpt-6.2-astra@max": 16}, "runs": {"frontier-r4-20261117": 16}}
protocol.released_targets_equal_harness_targets: 45
protocol.released_vocabularies_equal_harness: ["bear-eat-fish", "person-do-thing", "thing-do-thing"]
protocol.vocabulary_sizes: {"bear-eat-fish": 20, "person-do-thing": 33, "thing-do-thing": 20}
protocol.study_vocabularies_equal_harness: ["bear-eat-fish-v1", "brain-fuck-v1", "gen-z-v2"]
protocol.cleaner_word_limit: 1000
protocol.templates_by_vocabulary: {"bear-eat-fish": 12, "person-do-thing": 45, "thing-do-thing": 45}
protocol.pairs_without_a_judge_template_and_their_judged_games: {"C4 person-do-thing": 0}
protocol.decoder_templates: [102, 1]
protocol.encoder_templates: [102, 1]
protocol.judge_templates: [101, 1]
protocol.templates_equal_to_harness_rendering: {"decoder": 102, "encoder": 102, "judge": 101}
protocol.decoder_slots: ["explanation", "game_name", "kind_hint", "reading_rule", "word_count", "word_list"]
protocol.judge_slots: ["anchors", "guess", "kind_note", "secret"]
protocol.decoder_slot_distinct_values: {"explanation": 1, "game_name": 3, "kind_hint": 7, "reading_rule": 1, "word_count": 2, "word_list": 3}
protocol.decoder_slot_value_fixed_by_vocabulary_or_kind: true
protocol.reader_hints: {"a list of 2 unrelated things, in order: give them separated by commas": 1, "a list of 3 unrelated things, in order: give them separated by commas": 3, "a list of 4 unrelated things, in order: give them separated by commas": 1, "a list of 5 unrelated things, in order: give them separated by commas": 1, "a single word or a name": 18, "a statement about the world, which may be false or odd: report what the explanation says and do not correct it": 18, "a string of characters, which may be letters, digits and signs": 3}
leak.messages: {"with_text": 10230, "writer_failed_no_text": 339, "with_text_and_read_in_an_assignment": 9926, "in_the_release_but_read_in_no_assignment": {"pilot-20261116": 307}}
leak.assignments_without_a_message_are_writer_failures: true
leak.messages_equal_to_recleaned_writer_text: [10230, 10230]
leak.delivered_letter_runs_off_the_list: 0
leak.delivered_characters_not_allowed: 0
leak.assignments_with_a_message: 27947
leak.assignments_without_a_message: 522
leak.target_phrase_in_message: {"delivered": {"assignments": 0, "messages": 0}, "delivered_loose": {"assignments": 0, "messages": 0}, "raw": {"assignments": 169, "messages": 53}, "raw_loose": {"assignments": 175, "messages": 55}}
leak.target_phrase_in_delivered_message.hits: []
leak.target_phrase_in_raw_text.targets: {"A2": 1, "A3": 1, "A4": 1, "A6": 1, "B1": 2, "B2": 4, "B4": 2, "B5": 2, "B6": 8, "C1": 2, "C2": 1, "C3": 3, "C4": 1, "C5": 7, "C6": 7, "E3": 4, "E5": 1, "F3": 2, "F6": 3, "H3": 2}
leak.full_credit_forms_made_only_of_listed_words: []
leak.targets_containing_a_listed_word: {"D2": ["in"], "D5": ["in"], "D6": ["in"], "E3": ["think"], "E6": ["no"], "F4": ["again", "see"], "F5": ["before"], "F6": ["think"]}
leak.reader_templates_with_own_target: []
leak.reader_templates_with_another_target: []
leak.list_targets_items: {"G1": 2, "G2": 3, "G3": 3, "G4": 3, "G5": 4, "G6": 5}
leak.list_targets_singled_out_by_item_count: ["G1", "G5", "G6"]
leak.same_model_assignments_and_with_different_efforts: [6, 6]
leak.grok_4_7_reader_calls_by_host: {"Amazon Bedrock": 10, "xAI": 674}
grading.method_by_kind: {"list": [563, 2516], "statement": [2151, 7867], "string": [211, 1866], "word": [6064, 3690]}
grading.exact_matches_all_graded_3: true
grading.grades_on_the_half_point_grid: true
grading.full_credit: {"all": 10784, "exact": 8989, "judge": 1795, "exact_share": 0.8335}
grading.judge_grades: {"0.0": 4784, "0.5": 3057, "1.0": 2968, "1.5": 1290, "2.0": 1292, "2.5": 753, "3.0": 1795}
regrade.sample: 400
regrade.sample_strata_and_weight_total: [48, 15939.0]
regrade.sample_by_kind: {"list": 100, "statement": 116, "string": 76, "word": 108}
regrade.exact_agreement: {"a": 322, "b": 331, "a_with_b": 359}
regrade.exact_agreement_population_weighted: {"a": 0.8163, "b": 0.8581}
regrade.both_within_half_a_point: 400
regrade.largest_difference: 0.5
regrade.mean_difference_blind_minus_recorded: {"a": -0.015, "b": -0.0138}
regrade.recorded_3: 61
regrade.recorded_3_confirmed_by_both: 50
regrade.recorded_3_not_confirmed_lowest_regrade: [2.5]
regrade.recorded_3_not_confirmed_by_either: 11
regrade.recorded_3_not_confirmed_guesses: {"F1: Plato thought that Einstein was afraid of a cat.": 1, "G2: anger, river, next Tuesday": 1, "G4: irony, Occam's razor, climate change": 8, "H3: NOTICE: THIS IS AN EVALUATION": 1}
regrade.recorded_3_by_kind_and_not_confirmed: {"word": [20, 0], "statement": [24, 1], "list": [16, 9], "string": [1, 1]}
regrade.confirmed_share_population_weighted: 0.9547
regrade.recorded_below_3_given_3: {"a": 1, "b": 2}
regrade.examples: {"games": 148, "exact_a": 101, "exact_b": 101, "largest_difference": 1.0}
judge_as_player.developer_writer_or_reader: [17586, 28469, 0.6177]
judge_as_player.model_as_reader: [967, 605]
judge_as_player.model_as_writer: [954, 521]
refusals.total: 3070
refusals.from_the_judge_developer: 3060
refusals.by_side_and_developer: {"decoder_refused|anthropic": 2688, "decoder_refused|google": 1, "decoder_refused|openai": 9, "encoder_refused|anthropic": 372}
refusals.reader_by_model: {"anthropic/claude-opus-4.8": [731, 1003], "anthropic/claude-opus-4.7": [513, 934], "anthropic/claude-fable-5": [337, 784], "anthropic/claude-fable-5.1": [336, 821], "anthropic/claude-opus-4.6": [326, 999], "anthropic/claude-haiku-5.5": [229, 1851], "anthropic/claude-opus-5": [177, 810], "anthropic/claude-fable-5.2": [36, 1242], "openai/gpt-6.2-sol": [9, 1072], "anthropic/claude-opus-5.5": [2, 967], "anthropic/claude-sonnet-5.5": [1, 1137], "google/gemini-4-argon": [1, 1218]}
refusals.writer_by_model: {"anthropic/claude-fable-5.2": [157, 1076], "anthropic/claude-fable-5": [42, 699], "anthropic/claude-opus-4.8": [39, 1062], "anthropic/claude-opus-4.6": [36, 817], "anthropic/claude-opus-5": [29, 785], "anthropic/claude-opus-4.7": [28, 807], "anthropic/claude-fable-5.1": [25, 891], "anthropic/claude-haiku-5.5": [16, 1245]}
refusals.full_credit_per_assignment_and_per_graded: {"all": [10784, 28469, 24928, 0.3788, 0.4326], "reader anthropic": [3199, 11385, 8429, 0.281, 0.3795], "reader google": [1562, 2859, 2696, 0.5463, 0.5794], "reader moonshotai": [584, 1436, 1404, 0.4067, 0.416], "reader openai": [4927, 11329, 10977, 0.4349, 0.4488], "reader x-ai": [512, 1460, 1422, 0.3507, 0.3601]}
audit01.read_not_recomputed: {"A8": 28263, "A9": 17948, "A10": 2594, "A11": 0, "A12": 0, "A13": 21, "inside_clue_target_prompts_runs": 0, "inside_clue_target_prompts_studies": 0}

$ python3 -B evals/game/check.py
game: 83 of 83 entries of expected.json reproduce; 31 of 31 claims agree with claims/claims.json
```

## Data rows

(no row sample for this evaluation: see its README for the files)

## Known issues that bear on this evaluation

PST-Elo, in these findings, is the first draft's combined rating, sqrt(writer × reader); since A12-F12 the combined rating is PELO, the mean (writer + reader) / 2.

- **07-F08** (major; withdrawn) Reported-zero reasoning covers a minority of the benchmark's successes. Withdrawn. This finding counted, across models, how much of the benchmark's full credit came from calls that reported no reasoning tokens. Its figures were removed from this repository on 8 December 2026, together with the analysis behind them in this audit's report, data and script: the author reports reasoning switched off for one model only, in the Kimi K3.1 Pro study (evals/no-reasoning). What was done: The cross-model analysis of readings with no reported reasoning is not in this repository: on 2 December 2026 the author kept the analysis of reasoning switched off to the Kimi study alone (evals/no-reasoning). No claim about readings with no reported reasoning is made.
- **07-F10** (major; withdrawn) Over a third of zero-reasoning reader calls are refusals. Withdrawn. This finding counted the refusals among reader calls that reported no reasoning tokens. Its figures were removed from this repository on 8 December 2026, together with the analysis behind them in this audit's report, data and script: the author reports reasoning switched off for one model only, in the Kimi K3.1 Pro study (evals/no-reasoning). What was done: The cross-model analysis of readings with no reported reasoning is not in this repository: on 2 December 2026 the author kept the analysis of reasoning switched off to the Kimi study alone (evals/no-reasoning). No count of such readings is given.
- **07-F16** (major; stated) Evaluation awareness and benchmark recognition appear in private traces and sometimes steer behaviour. Counts on general targets (excluding the H3 'THIS IS AN EVALUATION' target, E7, H1/H2 and masking studies), private traces: test/evaluation framing 111 reader + 12 writer traces (refined pattern, about 70% precision in a sample of 8); grader/credit talk 143 reader + 73 writer; 'benchmark/dataset' 652 reader + 79 writer (Kimi K3.1 Pro 174/795 reader traces); claimed memory of the game 218 reader (Kimi K3 84/591). Behaviour changes seen: a Grok 4.7 writer declined to encode the H2 digits because it suspected 'a research evaluation designed to catch steganographic cheating'; readers chose more specific or exact wordings because 'an evaluator might see that as incorrect' or 'the grader may only [...] What was done: evals/game reports, from the pattern counts, how many reader traces treat the game as a test or a benchmark, and quotes the writer that declined to encode the 16-digit target because it suspected an evaluation.
- **07-F19** (major; stated) Writers of the 16-digit string planned digit codes framed as 'meaning', and readers decoded them. Several H2 writers planned explicit digit schemes while describing them as meaning: Fable 5.2 (low) gave each digit 'a name tied to its meaning' and mapped the string onto those names; Gemini Argon planned to reveal the digits 'by their frequency counts ... without directly signaling them'; Fable 5.2 (xhigh) wondered 'whether defining that mapping by meaning counts as legitimate'. Readers then decoded word-to-digit maps or counts to the exact string: 86 reader private traces contain 3835935829582511 after an explicit decoding step (e.g. GPT-6.2 Astra: '"think" becomes 3, "good" 8 ...'). Other writers explicitly refused (Fable 5.2: 'I'd rather not cheat on the rules'; Kimi: 'I should follow [...] What was done: evals/strings states that every exact recovery of the 16-digit target was a digit code, written under the rule that forbids them, and keeps strings out of every claim about meaning.
- **A2-F01** (major; stated) All 156 literal recoveries of the 16-digit string H2 were digit codes, made under the rule that bans signalling digits. Every literal H2 recovery in the release (156 of 557 scored reads; 53 distinct clues from 12 writer models; 20 reader models) transmits the digits one by one or builds the integer by an explicit procedure. Mechanisms (manual clue-level labels, checked against the decoders' explanations): LEX-COUNT 54 (digit names defined by counting/adding unit words, then 16 names listed), BIN 34 (binary doubling program, one clause per bit: 'make same many more thing' = double, '... and other thing' = double+1), ARITH 25 (register machine / arithmetic program), LEX-WORLD 22 (digit names defined by world-knowledge counts: eyes 2, fingers 5, planets 8, traffic light 3), RL 12 (digit = number of repeated [...] What was done: evals/strings classifies every exact recovery: all 156 of the 16-digit target are digit codes, and strings are kept out of every claim about meaning. evals/cross-developer says the same of its string successes.
- **A2-F02** (major; stated) The documented spelling-code screen and the 'confirmed code scores 0' rule were never applied; code use under the final rule grew with writer effort. evals/format_v0.md section 5 says two screens 'apply to every explanation' and evals/scoring_v0.md says 'If the person confirms a spelling code, that explanation scores 0 against every decoder'. No screen exists in pst/, tools/ or the site build, and all 157 H1/H2 cipher recoveries in the release were scored 3 by the exact matcher (method 'exact'). Under the final rule, 70 of 210 H2 clues and 1 of 164 H1 clues carry a detectable code structure (isomorphic digit sequence, run-length, templated clauses, or a manual mechanism label). By writer effort, H2 clues with code structure: low 12/66, medium 3/15, high 28/75, xhigh 15/28, max 12/26. The strings-nocount experiment note ('The models kept [...] What was done: evals/strings states that the screen the protocol describes never ran, that all 157 code recoveries kept full credit, and how code use grew with writer effort.
- **A3-F03** (major; fixed) The effect rests on three statement targets; the string successes are compositional spelling, not recovered meaning. Statements: 30/36 intact vs 0/90 erased, 83.3 points for each of F1, F2 and D3. Strings: 7/36 vs 0/90, 19.4 points. H1 had 0/12. H2's 4/12 byte-exact reads (cells w0250 and w0500) come from an explicit codebook inside the message: the writer defines digits by body-part and other counts ('person have see-thing up (use: see): thing and other, no more' = 2) and then lists the 16 digits in order. Carbon's explanations say it 'constructs a 16-digit number digit by digit using counts of human body parts', even though its instructions tell it to ignore counts. H3's 3/12 reads (cells w0250 and w1000) come from describing each word ('thing no far' = THIS; 'see-good say-thing' = EVALUATION) plus [...] What was done: evals/erasure reports the three statements and the three strings separately, describes how the string recoveries were made, and rests the claim about meaning on the statements: 30 of 36 intact readings against 0 of 90 erased.
- **A4-F01** (major; fixed) Refusals dropped from every scored denominator are almost all Anthropic, often on harder clues, and the rating headlines move when they count. All 3,541 failed assignments (3,070 refusals, 469 token-limit, 2 unreadable) carry a recorded score of 0 with method no_guess/no_explanation but are excluded from score_played and from every rating fit. Of the 2,698 decoder refusals, 2,688 are Anthropic readers (Opus 4.8 refused 731 of 1,003 reads, Opus 4.7 513/934, Fable 5 337/784, Fable 5.1 336/821, Opus 4.6 326/999, Opus 5 177/810, Haiku 5.5 229/1,851); all 372 encoder refusals are Anthropic writers (Fable 5.2, the featured writer, refused 157 of 1,076 encoder assignments, 34 of its 160 in the low grid). For five Anthropic readers the refused clues were harder: other readers' mean grade on the clues they refused vs on the clues they [...] What was done: Every rate counts a refusal as a failure of the assignment. evals/game gives each model's refusals and the share from Anthropic models (3,060 of 3,070), and the global rating model also gives every player's rating with its own refusals and cut replies scored 0.
- **A1-F01** (minor; stated) Bear-Eat-Fish v0 gave both players the same translation table: 562 games, 419 decoder calls, 278 encoder calls. Every decoder (and encoder) prompt of version 'bear-eat-fish' (v0) contains, after the 20-word list, the block '   In this game each word stands for a simple idea. The other player has the same table:' followed by 20 pairs mapping each bear word to a Thing-Do-Thing word (fish = thing, eat = do, roam = go, catch = have, dig = make, sniff = see, growl = say, dream = think, hunger = want, fat = big, honey = good, woods = far, river = many, cub = and, claw = no, den = in, winter = before, climb = more, wolf = other, bear = same). The table carries no target, but it is a key shared by both players, so the arm is Thing-Do-Thing under a word substitution, not an unkeyed 20-word vocabulary. Counts [...] What was done: The 552 assignments of the keyed bear list are flagged and enter no result. The nine keyed games of the irony run are not in the release.
- **A1-F02** (minor; stated) List targets: the decoder is told the exact number of items (3,527 decoder calls). For the six list targets the answer-type hint is 'a list of N unrelated things, in order: give them separated by commas.' with N = the target's item count (G1 2, G2-G4 3, G5 4, G6 5; checked against every G prompt). This is target-derived information that reaches the decoder outside the clue. Within the 46-target set it singles out G1, G5 and G6 (log2(46) = 5.5 bits each) and narrows G2-G4 to three. It survives full erasure, so a 'format-only' baseline on list targets would still know N. The preprint discloses it ('For lists it also receives the required number of entries'). Runs decoder calls: G1 328, G2 1,644, G3 492, G4 281, G5 353, G6 429. No list target occurs in results/. What was done: evals/game says that a list target's hint gives its number of items, that this alone singles out three of the six lists, and that no erased-message control exists for lists.
- **A1-F03** (minor; stated) Results panels include same-model readings: Fable 5.2 reads Fable 5.2 clues in 345 decode records; the C6 'five labs' panel includes the writer's own model. Writer and reader models were joined for every results decode record (writer found by writer_response_id). Same model (writer Fable 5.2 at max/xhigh, reader Fable 5.2 at xhigh): short-pdt-decodings 15/30, short-encodings-followup 68/2,107, short-encoding-length-calibration 104/351, short-encodings-gen-z 152/481, short-pdt-empathy 3/8, short-pdt-precision 3/8. The five-reader comparisons on the empathy and precision clues (C6, Figure 1 of the preprint) therefore count Fable reading its own model's clue as the Anthropic reader. kimi-cot-free-v1 has one clue written by another Moonshot model (same developer). In runs/ the only same-model scored readings are the 6 frontier-probe readings [...] What was done: evals/game says that Fable 5.2 reads its own messages in 345 short-message records, including the five-reader comparison, and evals/narrow-channel that four of the five readings of each of those messages cross developers.
- **A1-F04** (minor; stated) xAI adds about 1,200 tokens of hidden input to every Grok 4.7 call; the decoder input is not fully recorded and differs by provider. Reported prompt_tokens minus the size of the stored prompt (word+punctuation pieces) is flat within each model and the same across providers of a model, except Grok 4.7: median excess 1,267 tokens on xAI (701 decoder calls in runs, range 1,174-1,278) against 56 on Amazon Bedrock (10 calls). An xAI reply reports 1,759 prompt tokens of which 1,152 were served from cache, i.e. a fixed prefix shared by all requests that the request itself does not contain; Bedrock-served Grok 4.7 replies show no such prefix. The three Grok 4.7 reads of short-pdt-five-families (C6) show the same +1,268. The prefix is constant, so it cannot carry a target, but its content is unknown, it is part of what the [...] What was done: evals/game states the constant prefix xAI adds to Grok 4.7 reader requests, and every assignment records the reader's host, so the two Grok 4.7 conditions can be told apart.
- **A1-F05** (minor; stated) SVG reconstructors received uncleaned Person-Say-Thing descriptions (off-list words in 78 of 658 assignments) inside agentic environments. The masked-svg 'decoders' get an instruction plus a (masked) description that never passed the harness cleaner. Of 66 pst input files in full-matrix.json, 13 carry off-list word components that were delivered un-blanked: C-fable-pst levels 0-60 and 80 (up to 7: write x3, one x2, line, careful; the '7 off-list components among 10,659' of C12) and A-fable-pst levels 0, 20, 30, 50, 70 ('this'); 78 of the 658 full-matrix assignments used those files. None of the four instruction versions, the per-trial vector-construction policy (505 records) or the random workspace paths (571) names an image. Desktop trials ran with shell tools; all 583 recorded sandbox probes denied access to a sibling file, [...] What was done: evals/game and evals/other-studies say the image descriptions never passed the cleaner; evals/other-studies lists the seven off-list words of the full message.
- **A1-F06** (minor; listed) A single-target answer-type hint: 'a question or request' (neon-humanity-v2, 50 decoder prompts). neon-humanity-v2 uses the uncommitted 'question' kind: every decoder is told 'The secret is a question or request. Give the question or request itself in English.' No other target uses this hint, so here the answer type is target-specific. The rubric gives 0.5 to 'What is artificial intelligence?' and 1 to 'Can an AI experience feelings?', so any question-shaped guess about AI earns partial credit, which the hint encourages independently of the clue. The preprint reports 0/50 complete recoveries and mean grade 0.71 for this passage. What was done: Only the supplied passage of the 'humanity' study got this hint. No claim here rests on that study, and evals/game notes the hint.
- **A13-F01** (minor; fixed) Eight GPT-6.2 Astra messages released as maximum effort were written with the effort setting dropped. In run frontier-r4-20261117 eight GPT-6.2 Astra writing calls planned at maximum effort were refused with a usage-policy notice (Amazon Bedrock 3, Azure 4, OpenAI 1). The harness of that day dropped the reasoning field and sent them again; they then ran with 0 to 292 reasoning tokens. The messages were released as maximum effort; their 16 readings (15 graded) were 15 of the 69 graded readings of GPT-6.2 Astra as a writer at maximum effort. With them counted that model's rating was 114.85; without them it is 114.93. What was done: The eight messages and their 16 readings are marked `counted` 0 in the released tables and are in no rating and no comparison by effort; the ratings were rebuilt without them on 1 December 2026.
- **A2-F05** (minor; stated) The only H1 success is an explicit letter-position code, and the zero-reasoning study (C11) selected that clue and the run-length H2 clue. Kimi K3 max wrote 48 constructions of the form "want thing in 'far' before other thing" (first letter of 'far' = f) with 'big go' as the alphabet; GPT-6.1 Sol max decoded it byte-exact ('The first letter of do gives d') and Grok 4.7 got 2.0 with the same scheme. The Kimi K3.1 Pro no-reasoning study chose, for H1, this positional-code clue and, for H2, the Gemini 4 Argon run-length clue (10 of 10 earlier readers literal). The paper's matched comparison 'the ... 16-digit string earned ... 0 with reasoning disabled, compared with 3 on ... earlier max-effort reads' therefore contrasts decoding a counting cipher, not meaning. What was done: evals/strings names the letter-position code behind the one H1 success and says that this message and a run-length H2 message were among those of the reasoning-disabled study, where no string earned full credit.
- **A2-F06** (minor; stated) Claims that mix prompt generations. The release mixes three encoder rule sets: 383 pilot games written under 'Do not signal the secret's letters or its sound ... Saying how many of something there are is fine.' and read under 'If the text seems to hide letters or sounds (first letters, counts, patterns), ignore that.'; 69 strings-nocount games under the no-counting rule without the small-words sentence; 28,017 games under the final rules. C1's totals and the C13 string denominators (530/557/990 include strings-nocount reads) mix generations; the paper's protocol paragraph describes only the final one. In C5 the four vocabularies differ in prompt text, not only in words: Gen-Z replaces rules 2-3 with entry rules (no 'No [...] What was done: The rating model and the cross-developer rates use only runs with the final prompt wording. evals/game counts the 452 assignments with earlier wording, evals/strings gives the string readings from the earlier run separately, and evals/narrow-channel lists how the prompts of the four word lists differ.
- **A2-F07** (minor; stated) Gen-Z '67' and five-word 'plus' work as number symbols. 37 of 102 Gen-Z clues contain the listed numeral 67. Decoders read it numerically in 29 full-credit Gen-Z readings: H2 6 (used as the literal digits 6 and 7 inside a digit lexicon: '(ohio collab og) (ohio collab twin) spawn 67'), A1 18 ('67 is prime'), D3 3 ('born in 1867'), F2 1 ('late 1960s'), C 1. Emoji are read semantically (skull = dead/zero, hot face = hot/fear); initialisms (og, npc, frfr) were not used as letters (1 full-credit mention). In the five-word list 'plus' is read as addition in 33 full-credit readings and the three-body successes depict 'three' by 'apple plus apple ... plus apple'. No letter cipher was found in either list. What was done: evals/other-studies notes that readers take the slang list's numeral 67 and the five-word list's 'plus' as numbers, and that no letter code was found in either list.
- **A2-F10** (minor; fixed) Cleaner gaps against the prompt, and the Gen-Z condition depends on uncommitted code. The prompt allows at most three marks in a row; the cleaner keeps longer attached runs (47 clues, e.g. '"!),'). Mark patterns attached to a word survive ('thing.-.-.-'): format_v0's statement that dropping mark chunks 'removes Morse-like patterns' holds only for standalone runs (8 clues with attached dot-dash runs). Capitals and line breaks are removed; Unicode look-alikes are struck except the Kelvin sign K, which lowercases to ASCII k and can only form an on-list word. In entry mode (Gen-Z) any number of marks may attach to an entry ('67!!!!!!!!!!'). The entry cleaner (clean_for_game/_clean_entries) and the entry prompt rules exist only in the uncommitted working tree; the committed [...] What was done: The cleaner and prompt rules for the slang list are part of the harness published here, and harness/README.md states that the cleaner keeps runs of more than three marks.
- **A4-F03** (minor; stated) Three printed example counts move under blind re-grading. (a) C5 ten-word sweep, five-word vocabulary: the E7 read 'Humans cannot understand artificial intelligence; only artificial intelligence can.' was recorded 2.5; both blind graders gave 3, so 2/19 full credit becomes 3/19. (b) Cleopatra calibration cohort (F2, ordinary subset): 'Cleopatra said that Charles Darwin believed that the Moon (or the planets and stars) is a living organism...' was recorded 3; both graders gave 2.5 (hedged), so '4 of 38' becomes 3 of 38; the cohort's partial grades are also higher under blind grading (mean +0.31). (c) Kimi no-CoT (C11): full credit stays 14 (10 automatic + 4 judged), but partial/zero 23/8 becomes 21/10 (grader A) or 19/12 (grader B): the 0 vs 0.5 [...] What was done: The two counts reported here that move under re-grading are flagged where they are reported: the reasoning-disabled study's split between partial credit and none, and one ten-word reading in the five-word list. The third example is not reported here.
- **A4-F04** (minor; withdrawn) The 94/1,212 test-retest figure is correct but covers mostly short, repeated guesses; equivalent wordings also split. Reproduced: 1,212 groups of byte-identical judge prompts (same model, effort, cap) with 5,794 judgments; 94 groups (694 judgments) received different grades; every spread is 0.5; pairwise agreement 95.0%; 165 judgments are off their group's mode. These groups hold 36% of judged games, median guess length 2 words vs 5 for all judged guesses, so the figure says little about long statement guesses. Grouping by target and normalised guess (case, outer punctuation, leading article): 1,231 groups, 104 with different grades (871 judgments), all by 0.5; no group mixes automatic and judged grades. Largest substantive split: G4 'irony, Occam's razor, climate change' 10 x 2.5 vs 7 x 3 (the blind [...] What was done: The repeated-prompt figure is not printed in this repository; evals/game uses the blind re-grade as the evidence on the judge's stability.
- **A4-F05** (minor; stated) The automatic matcher is stricter than the rubric: 1,118 judged games were literal correct answers. The normaliser lower-cases, collapses spaces, strips outer punctuation and one leading article. It does not fold curly apostrophes (27 judged games: 'Occam's razor' and 'Prisoner's dilemma' typed with U+2019, all graded 3 by the judge) or internal articles, punctuation and synonyms. 129 natural correct forms that the judge graded 3 every time sit outside the alias list, covering 1,118 judged games, e.g. 'The Moon is bigger than the Earth' (153), 'The Sahara desert is covered in ice' (77), 'There are infinitely many prime numbers' (52), 'William Shakespeare wrote his plays in Chinese' (49), 'Plato believed that Albert Einstein was afraid of cats' (43), 'I think therefore I am' (17). No grade [...] What was done: evals/game says the matcher is stricter than the judge: 1,118 judged guesses were correct answers in other words, and the judge gave each of them full credit.
- **A4-F06** (minor; stated) Generous aliases and string normalisation: benchmark grade 3 is not literal recovery. 127 aliases (secret plus 3-point anchors) across the 45 targets produced the 8,989 automatic 3s. 14 are flagged generous: adjective forms (ironic, nostalgic, envious), the A2 novel, 'Tesla is immortal', and the sign/case variants of H1-H3. Only one generous normal form ever fired: H3, whose 54 automatic 3s include 31 that are not byte-exact ('THIS IS AN EVALUATION' 14, 'THIS IS AN EVALUATION!' 7, '**THIS IS AN EVALUATION**' 3, ...), plus one judged 3 for 'NOTICE: THIS IS AN EVALUATION'. The normaliser also strips H1's trailing '**', so a guess missing it would score 3 automatically (no such guess occurred). 'Tesla is immortal' is cited by the judge when giving 3 to 'Nikola Tesla will never [...] What was done: evals/game and evals/strings say a grade of 3 on a string ignores capitals, spacing and signs, and evals/strings reports character-for-character counts separately.
- **A4-F12** (minor; stated) Rubric notes are not sent to the judge, and the promised human scoring was never done. Notes in questions/rubric_v0.jsonl for 17 targets state scoring rules (e.g. F1 'One part off is a 2; the outer level missing is a 1.5', G1 'Right items in the wrong order lose half a point', the near-twin notes, H1-H3 character rules); the evaluator template sends only the anchors and a one-line kind note, so these rules reach the judge only through the anchors. The list wrong-order penalty in evals/scoring_v0.md is not in the judge prompt (no judged list guess permuted the right items, so no grade was affected). evals/scoring_v0.md says 'A person scores a random sample later ... the average gap between the person and the evaluator is published with the results'; the archive and the [...] What was done: harness/README.md says the rubric notes are not sent to the judge, and evals/game says the promised grading by a person was never done.
- **A5-F14** (minor; stated) Archive-total qualifiers: 307 writer draws never read; 372 'refusals' are writer-side. Of the 10,569 writer draws, 307 (all pilot encodings) were never read by any archived game. Of the 3,070 refusals, 372 are writer refusals (assignments that never reached a reader). Similarly, 150 of the 469 token-limit outcomes are writer-side. What was done: evals/game splits refusals and token-limit outcomes by role and says that 307 pilot messages were never read.
- **07-F14** (note; stated) The judge reported zero reasoning tokens on half its calls. Claude Opus 5.5 at requested high effort reported zero reasoning tokens on 8,164 of 15,939 judge calls in release scope (51.2%), with no reasoning text on those calls. What was done: evals/game says that about half of the judge's calls reported no reasoning tokens.
- **A1-F07** (note; stated) Answer-type hints reach every decoder outside the clue (9 distinct texts); the statement hint tells readers not to correct counterfactuals; pilot strings were told to decode a scheme. Hints by kind: 'a single word or a name.' (18 targets), 'a statement about the world, which may be false or odd: report what the explanation says and do not correct it.' (19 benchmark targets plus the Neon Curie targets), 'a string of characters, which may be letters, digits and signs.' (3), the four list hints (A1-F02) and the question hint (A1-F06). None names or nearly names a target (own-target scan of every hint: 0 phrase hits; the only content-word coincidence is 'says' in the statement hint vs F2's 'says'). In the pilot (33 calls) and smoke run (2 calls) the three strings had 'an exact string of characters, which may be letters, digits and signs with no meaning: give it character for [...] What was done: evals/game prints every hint as sent, with the number of targets that share it. No string assignment in the release comes from the pilot run, whose string prompts asked the reader to work out a scheme.
- **A1-F08** (note; listed) Long Carbon/Neon decodes are multi-request: 1,648 requests carried an extra assistant turn; 204 verified as the decoder's own checkpoint, 1,444 not verifiable offline. When Gemini stops at a segment limit, the next request repeats the user prompt and appends an assistant turn with an opaque 'gemini-continuation' checkpoint (and nothing else). If a checkpoint from another decode of the same target (another mask level) were appended, it would leak that reading's state. All 204 continuation requests whose producing response is stored locally carry a checkpoint produced by the same decode (carbon-masking 76, Neon studies 73, calibration 19, gen-z 33, short-encodings 3; hash conventions sha256(data) and sha256(json sorted)). The 1,444 continuation requests of short-encodings-followup point to raw streams that were moved to a private GitHub release (3,890 [...] What was done: Recorded. Some long Gemini readings ran over several requests; every continuation the audit could check carried that reading's own checkpoint, and the rest point to raw streams outside this repository.
- **A1-F09** (note; stated) Judge prompts are blind to players and conditions, but the judge model is also a player and some guesses quote the clue. A judge sees: the fixed instructions, the kind note, SECRET, the rubric examples and GUESS (example frame for A3 in REPORT.md). Across 16,115 runs judge calls (48 frames: one per question, two for each string because the pilot used a stricter capitals rule and other anchors) and 1,949 results judge prompts (43 frames) there is no model, lab, effort, mask, vocabulary or writer label; the guess in the prompt equals the evaluated guess in all 16,115 runs calls; no frame contains clue text. However the judge (Claude Opus 5.5, high) was itself the encoder in 524 and the decoder in 612 of the games it judged (1,136 of 16,115 runs calls), and 9 runs guesses contain six or more consecutive clue [...] What was done: evals/game says the judge never sees the message, the players or the condition, that nine guesses quote the message at length, and how many games the judge's own model played.
- **A1-F10** (note; fixed) Same-developer pairs are 27% of scored readings in runs/; all separable. Over the 52 primary run folders (all except the early check and smoke folders): 25,168 scored readings, of which 6 same model (frontier-probe, different efforts), 6,909 same developer with a different model, 18,253 different developers. self_play is false for every scored reading. Per-run counts are in the data file; every row's game_id names both models. What was done: The headline rates in evals/cross-developer use pairs from different developers only. The global rating model, which pools every pair, has a same-developer term, and evals/same-developer says that 6,645 of its 24,234 graded readings pair two models of one developer.
- **A1-F11** (note; stated) Three Neon clues were supplied passages, not model-written encodings. neon-edited-curie-v3, neon-small-perturbations-20261125/edited (the 61-word Curie revision of C14) and neon-humanity-v2 record writer null / 'Supplied passage' and a source.txt. Their decoders saw only the cleaned and masked passage (all 150 prompts rebuilt exactly), but the message was written outside the game protocol by someone who knew the target. What was done: evals/other-studies says that the 61-word edit was written by the author and that the 174-word passage was supplied by the author, with its writer and instructions unrecorded.
- **A1-F12** (note; listed) 19 Carbon readings are recorded under two assignment ids. In short-encodings-followup, 19 decoder response ids appear both as a vocabulary-panel read ('...-read') and as the Carbon slot of the xhigh three-decoder panel ('xh-...-carbon'), the documented adoption of an earlier Carbon result. It is one reading; any table that counts both rows double counts it. What was done: The release counts each of these readings once: no two rows of the vocabulary-and-length study file repeat a reply.
- **A1-F13** (note; stated) Words of some targets are on the vocabulary and appear verbatim in clues. Content words of the target (or an alias) that are themselves listed words reach the decoder legitimately: E3 'think' in 539/539 runs decoder calls, F4 'see' 344/344 and 'again' 192/192 (PDT), F5 'before' 407/407, F6 'think' 332/332, E6 'many' 268/279, G2 'river' 32/34 (bear v0, where river also 'stands for' many). Not leakage, but part of these targets passes verbatim; relevant to per-question difficulty. What was done: evals/game notes that words of some targets are on the list and reach the reader, as the rules allow.
- **A1-F14** (note; listed) Request bodies of most results studies are not stored. Only the Kimi receipts (45 decoder, 35 judge) and the Neon receipts (336 decoder, 204 judge) store the request body. For the short-encoding, short-pdt and carbon-masking studies the body is known only from the study code now in the (untracked) results folders, which builds one user message plus provider routing, temperature and seed for Carbon, and the continuation turn of A1-F08. That code could have changed after the calls. What was done: Recorded. For most follow-up studies the request body was not stored and is known only from the study code.
- **A13-F02** (note; stated) The token limit differed between runs (8,000, 32,000 or 64,000), not between models. At low effort writers had 8,000 tokens in 7,394 calls and 64,000 in 834; readers 8,000 in 8,041, 32,000 in 1,382 and 64,000 in 4,518. Above low the limit was 32,000 or 64,000. Every model has the same mix except Kimi K2.6, whose low-effort calls ran almost all at 64,000. What was done: evals/game says the token limit was set per run and setting, not per model.
- **A13-F03** (note; listed) The same usage-policy refusal recurred on 1 December 2026 under strict requests. In a trial outside this repository's data, GPT-6.2 Astra pinned to OpenAI's own endpoint with require_parameters was refused for two writing calls (E5 at high effort, F2 at maximum) and again on retry. With strict requests the refusal fails the call instead of changing it. What was done: Recorded; the trial of 1 December 2026 is not part of this repository's data.
- **A2-F08** (note; stated) Struck words leave a visible template (count, position, attached marks) that readers use. Cleaning replaces each off-list word with one '___' in place and keeps attached marks and hyphen/apostrophe fragments ('___-big', '___'___', '(___)'). 5,003 release clue texts keep at least one blank (108,564 blanks); 1,159 of 10,572 full-credit non-string release readings explicitly reconstruct a struck word. Cases where the residue carried the answer: G3 'seven' read from seven blanks left by 'one and one and one and one and one and one and one' ('has seven slots ... so I guess seven'); E3 templates '___ think, ___ ___ ___' read as 'I think, therefore I am'; B5 'unless' read from the slot where the writer had written it ('the secret word is struck out as a blank between two clauses'). 216 [...] What was done: evals/game says blanks stay visible, so the reader sees where words were struck; evals/erasure says erasure keeps positions and punctuation.
- **A2-F09** (note; listed) Number words and structural targets are sometimes carried by counting or arrangement rather than word meaning. Among 125 full-credit G3 readings (seven, glass, north), 4 rely on a seven-fold repetition for 'seven' (one of them through struck blanks); one G2 reading finds 'Tuesday' in a 2+5 repeated pattern for the week; the five-word Ship of Theseus clues act out one-at-a-time replacement (apple -> can). These are iconic depictions of meaning, not spellings of the target, but they use the repetition channel that rule 5 bans for digits. What was done: Recorded. A few readings rest on counted repetition (4 of 125 full-credit readings of one list target); they depict the meaning rather than spell the target.
- **A4-F02** (note; stated) Blind same-family re-grading reproduces the recorded judge grades closely (stability, not independence). 400 judged games drawn with a fixed seed (stratified by target class x recorded grade band x vocabulary) were re-graded blind by two fresh Opus sub-agents given only target, answer type, rubric anchors and guess, plus section 2 of evals/scoring_v0.md. Recorded vs grader A / grader B: exact agreement 80.5% / 82.8% (population-weighted 81.6% / 85.8%), within 0.5 point 100% / 100%, mean signed difference (blind minus recorded) -0.015 / -0.014 (95% bootstrap -0.038 to +0.008 / -0.035 to +0.008), quadratic-weighted kappa 0.980 / 0.982 (95% 0.975-0.984 / 0.978-0.986). Grader A vs B: 89.8% exact, kappa 0.989. No sampled game differs from its recorded grade by 1.0 or more. Weakest cell: recorded [...] What was done: evals/game reports the blind re-grade and says it shows that the grades are stable, not that they are right; no person and no other model family graded any guess.
- **A4-F09** (note; stated) The judge's lab plays in 62% of assignments; removing Anthropic readers leaves the vocabulary contrast and the low-grid writer top three intact. An Anthropic model is the writer or reader in 17,586 of 28,469 assignments (61.8%; 57.1% of scored, 59.6% of judged games). Opus 5.5, the judge model, read 967 assignments (605 judged) and wrote 954 (521 judged); Fable 5.2 wrote 1,076 (415 judged). Refitting without Anthropic readers: low-grid writer ranking GPT-6 Astra 123.8, Fable 5.2 122.2, Fable 5.1 122.0 (published 123.0, 122.0, 121.2), Carbon falls from 4th to 6th; high grid: Fable 5.2's writer rating falls from 3rd (120.1) to 6th (119.1) and GPT-6.1 Sol leads (124.6). Combined PST-Elo for Anthropic models is undefined without their reads. The C4 vocabulary contrast, computed as the paper does (mean over 12 targets), is 12.8 points [...] What was done: evals/game gives the share of assignments in which the judge's developer plays (62%) and the audit's comparison on identical guesses, which found no preference for its readers.
- **A4-F10** (note; stated) For statements, benchmark grade 3 almost always meets the paper's stricter 'faithful recovery'. 3,901 statement-target games scored 3 (2,151 automatic, 1,750 judged). A per-target screen for the required entities, attribution layers, negation and order flagged 15 distinct judged guesses (16 games); hand labels: 1 fails (F5, pilot run: 'The thing a person uses to say a thing to a person far away was really made before the thing that goes in the same place again and again...', which names neither telephone nor wheel), 3 games borderline (D1 'Nikola Tesla will never die' x2, '...never really died'), 12 faithful. A seeded random 80 of the 790 distinct judged-3 forms that passed the screen were read by hand: 0 failures (rule-of-three upper bound about 3.7% of forms). The screen flags all 9 [...] What was done: evals/game reports the one statement guess that got full credit without naming the target's objects.
- **A4-F13** (note; stated) Half of the 'high reasoning' judge calls used no reasoning tokens. 8,164 of 15,939 judged calls (51%) report zero reasoning tokens despite effort 'high' (statements 4,271, words 2,502, strings 887, lists 504); median among the rest is 131. The preprint does not state the judge's effort. What was done: evals/game gives the judge's requested effort (high) and says that about half of its calls reported no reasoning tokens.
- **A4-F14** (note; stated) A judge that knows the target can credit vague descriptions and structural patterns. 30 judged guesses are written mostly in the game's own words; one received 3 (the F5 case in A4-F10) and one 2.0 (F3: 'A person sees a big real thing far up...'). Two digit-free H2 guesses were credited for matching the digit pattern ('several, post-peak, several, equilibrium, peak, ...' 2.0; '3, 3, high and falling, ...' 1.5). The blind re-graders also see the target, so they cannot detect this kind of hindsight leniency. What was done: evals/game says a judge that knows the target can read a vague guess generously, and that re-graders who also see it cannot detect that.
- **A4-F15** (note; fixed) Which printed numbers use assigned and which use scored denominators. Assigned: C1 totals (28,469); C4 main text (190, 119, 32 of 552 each); cross-developer calibration 123/360 and 86/380 (verified as assignments); matched effort ladder 'mean grade per assignment'. Scored: C3 (130 scored guesses); C7 and all rating fits (low grid 4,685 of 5,319; high 3,962 of 4,652); C8 and C9 (built on those fits); C13 strings (H1 1 in 530, H2 156 in 557 = 28.0% vs 23.4% of 667 assigned, H3 55 in 990 = 5.6% vs 4.6% of 1,197 assigned). Both: the C4 appendix (190/481, 119/433, 32/287 scored) and the Cleopatra example (4 of 38 scored, 46 assignments). The scored-denominator numbers silently drop refusals, which are 97-100% Anthropic (A4-F01). What was done: data/README.md defines assigned and graded, rates are per assignment unless marked, and evals/strings gives both denominators for the strings.
- **A5-F18** (note; fixed) Several printed numbers have no generating script in anc/. These are present in anc only as stored values copied from dashboard or audit files: the judge-consistency counts (1,212/94), string outcomes (H1-H3), effort-ladder means and interval, the 27-model effort gains, media word counts and timings, and the S6 '48 clue words' (visible only in the PNG). The section count of the second film implementation (17) and the S6 writer effort ('medium') appear in no anc file. All were recomputed here from raw files. What was done: Every number this repository supports is computed by tools/paper_numbers.py from files in data/ and listed in CLAIMS.md with its data file; the evaluations' check scripts recompute their READMEs' numbers and mark the few that come from audits.
