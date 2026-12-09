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
