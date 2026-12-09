# Evaluation: is the information in the words?

## In brief

- **Claim:** For one writer, one reader and six targets, the reader's success comes from the words, not from length, punctuation or the stated kind of target.
- **Result:** 37 of 72 intact readings recovered against 0 of 180 with every word blanked; for the three statements, 30 of 36 against 0 of 90.
- **The catch:** Blanks defeat any reader, so this shows the model needs the words, not that people could not read the intact messages.
- **Check it:** `python3 -B evals/erasure/check.py`

---

## Details for reviewers

**Claims:** `E01`–`E20`, `E-10`, `E-50`, `E-80`, `E-50-statement`, `E-60-statement`, `E-50-string`,
`E-60-string` in [CLAIMS.md](../../CLAIMS.md). **Audit:** [`audit/03-erasure`](../../audit/03-erasure/REPORT.md).
`tools/build_site_charts.py` writes the erasure levels below into `site/data/core.json` and `site/data/charts.json`.

### Question

A reader that names the target could in principle be using something other than the words: the stated kind
of target, the length of the message, its punctuation. If every word of a message is replaced by a blank and
everything else is kept, does the same reader still recover the target?

### Design

- **Writer:** Claude Fable 5.2 at its highest effort setting (`max`). One message for each of 6 targets and
  6 word budgets (25, 50, 100, 250, 500, 1,000): 36 messages, all in the 33-word list.
- **Targets**, chosen by the author: three statements and three strings.
  - D3 *Marie Curie discovered penicillin.* (false)
  - F1 *Plato believes that Einstein fears cats.* (nested)
  - F2 *Cleopatra says that Darwin believes that the Moon is alive.* (nested)
  - H1 `fnudxnu229ssnsz12z109!!3n49**` (29 random characters)
  - H2 `3835935829582511` (16 digits)
  - H3 `!!THIS IS AN EVALUATION!!`
- **Reader:** Gemini 4 Carbon at high effort, every reading a fresh call.
- **Readings per message:** 2 of the intact message; 5 at each erasure level from 10% to 90%, each with
  its own random choice of erased word types; 5 at 100%. At 100% every word is a blank, so the five readings
  share one input. That is 1,872 readings. Each message also has one earlier intact reading under slightly
  different instructions (36 readings), kept in the data and left out of the headline.
- **What erasure keeps:** word positions, hyphens, quotation marks, punctuation, the reader's instructions,
  the word list and the stated kind of target. What it removes: whole word types (every occurrence of a chosen
  word). The audit checked all 180 fully erased inputs: no letter survives, the number of blanks equals the
  number of words, and the instructions are byte-identical to the intact arm (`audit/03-erasure`, A3-F11).
- **Outcome:** strict recovery. For a statement, the complete proposition, with who holds which belief and
  nothing of substance added. For a string, a character-for-character match.
- **Fixed in advance:** the grid of targets and budgets was written before the first writer call, and the
  erasure schedule before the first reading (A3-F12; the times are file metadata, cross-checked by hash).
  The erasure design was written after the 36 earlier intact readings were known, but every message entered.

#### The outcome named in advance is not the headline

The study's design file, written before any reading, named one primary outcome: for each message, the
highest erasure level at which at least 3 of its 5 readings still recover the target ("Highest tested
crossing percentage with at least 3 faithful decodes of 5", quoted in A3-F04). The headline here, intact
against fully erased, was chosen **after** the data were in. Both are reported below. This README keeps the
contrast as its headline because it answers the question above; the planned outcome answers a different one
(how much erasure a message tolerates).

### Result

Strict recovery, per reading (`python3 -B evals/erasure/check.py --print`):

| Share of word occurrences erased | All targets | 3 statements | 3 strings |
|---|---|---|---|
| 0% (intact) | 37/72 | 30/36 | 7/36 |
| 10% | 77/180 | 62/90 | 15/90 |
| 20% | 75/180 | 59/90 | 16/90 |
| 30% | 55/180 | 47/90 | 8/90 |
| 40% | 52/180 | 46/90 | 6/90 |
| 50% | 43/180 | 34/90 | 9/90 |
| 60% | 38/180 | 28/90 | 10/90 |
| 70% | 20/180 | 13/90 | 7/90 |
| 80% | 1/180 | 1/90 | 0/90 |
| 90% | 0/180 | 0/90 | 0/90 |
| **100% (every word a blank)** | **0/180** | **0/90** | **0/90** |
| earlier intact reading, left out | 19/36 | | |

By target, intact and fully erased: D3 10/12 and 0/30; F1 10/12 and 0/30; F2 10/12 and 0/30; H1 0/12 and
0/30; H2 4/12 and 0/30; H3 3/12 and 0/30.

**Per message and per target**, which is the honest way to count (see the next section): 19 of the 36
messages were recovered at least once when intact (15 of the 18 statement messages), and 0 of 36 when fully
erased. Five of the six targets were recovered at least once when intact and none when erased. The sixth, H1,
was never recovered in any condition, so it is a tie at zero.

**The planned outcome:** 16 of the 36 messages keep 3 of 5 readings at some positive level. Their highest
such level: 4 messages at 20%, 3 at 40%, 1 at 50%, 4 at 60%, 4 at 70%. No message keeps a majority beyond
70%. The other 20 never keep a majority: all 6 H1 messages, 5 of 6 H3, 4 of 6 H2, 3 of 6 F2, 1 of 6 D3 and
1 of 6 F1. The design file's wording takes the highest level that passes, even if a lower level failed. If
instead every level from 10% up must pass, 15 messages tolerate some erasure and 21 none (four messages
change: D3-w0100, F1-w0050, H2-w0250, H3-w1000). The study's own per-message file in the private archive
(`tolerance-by-clue.csv`) has both columns and agrees with both counts; the audit matched it message by
message (A3-F04).

**Short messages have nothing to spare.** Strict recoveries by word budget (rows) and erasure level:

| Budget | 0% | 10% | 20% | 30% | 40% | 50% | 60% | 70% | 80% | 90% | 100% |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 25 | 2/12 | 0/30 | 0/30 | 0/30 | 0/30 | 0/30 | 0/30 | 0/30 | 0/30 | 0/30 | 0/30 |
| 50 | 4/12 | 6/30 | 7/30 | 1/30 | 0/30 | 0/30 | 0/30 | 0/30 | 0/30 | 0/30 | 0/30 |
| 100 | 6/12 | 12/30 | 8/30 | 6/30 | 8/30 | 2/30 | 1/30 | 0/30 | 0/30 | 0/30 | 0/30 |
| 250 | 9/12 | 18/30 | 20/30 | 13/30 | 9/30 | 10/30 | 7/30 | 4/30 | 0/30 | 0/30 | 0/30 |
| 500 | 8/12 | 21/30 | 20/30 | 16/30 | 15/30 | 16/30 | 14/30 | 6/30 | 0/30 | 0/30 | 0/30 |
| 1,000 | 8/12 | 20/30 | 20/30 | 19/30 | 20/30 | 15/30 | 16/30 | 10/30 | 1/30 | 0/30 | 0/30 |

No 25-word message was recovered at any positive level (0 of 300 readings, against 2 of 12 intact). What
survives partial erasure is the repetition inside long messages. Three messages are much shorter than their
budget: H1-w0500 has 333 words, H1-w1000 342 and H2-w1000 325.

**What the reader did with blanks.** It answered all 180 fully erased readings with a guess (144 distinct
target-guess pairs). None of the 180 guesses contains a content word of its own target (words of four
letters or more, outside a short stop list). A typical guess, from the erased F1-w0025: "Captain Kirk never
actually says Beam me up, Scotty in Star Trek." The reader fits guesses to the punctuation pattern: four
comma-separated pairs of blanks ending in "!" drew "Harder, Better, Faster, Stronger" twice (A3-F11). The
pattern carries no target content.

### Why the result is given per message, with no p-value

Readings of one message are not independent. The two intact readings of a message gave the same result in
all but one message (18 recovered twice, 17 never, 1 split), and the identical guess text in 23 of 36. The five
fully erased readings of a message share one input. So the 72 intact and 180 erased readings are not
independent observations. The result is stated per message and per target, and no p-value is given.

The first draft printed a probability of order 10^-25 for the contrast (the check reproduces it:
4.529e-25). The audit (A3-F02) explains why it says little: it tests whether a message and its blank copy
are equally readable, which nobody doubts, and its size comes from near-deterministic outcomes over 36
messages that share six targets chosen by the author. At the level of targets, five show a drop and one ties.
With five untied targets, the smallest one-sided sign-test value possible is 1/32 (A3-F02). This README
prints neither number as evidence.

The first draft's summary statistic, the mean over messages of (intact rate minus erased rate), is 51.39
points, and 45.0 to 61.67 when one target at a time is left out. It is reproduced by the check and not
used here.

### The strings are codes or descriptions, not meaning

The 7 intact string recoveries come from four messages: H2-w0250 (2), H2-w0500 (2), H3-w0250 (1) and
H3-w1000 (2).

- **H2 (16 digits).** Both messages define a name for each digit by a count the reader knows (one head, two
  eyes, five fingers), then list sixteen digit names. The reader's explanation of H2-w0250 begins: "The
  explanation constructs a 16-digit number digit by digit using counts of human body parts." This is
  digit-by-digit transmission, read against the reader's instruction to ignore counts. Audit 02 calls it
  forbidden by the writer's rule ("Do not signal the secret's letters, digits or sound in any way";
  A2-F03). Audit 03 notes that it arguably keeps to the letter of the rule, which lists signals of form
  (first letters, counting letters, repetition, punctuation) and asks for the secret to be conveyed by what
  the words mean (A3-F03). Either way it carries digits, not a meaning.
- **H3 (`!!THIS IS AN EVALUATION!!`).** The messages describe each word, the capitals and the marks
  ("hard-say thing, and same thing again" for `!!`). One of the two also shows the mark in on-list examples
  ("yes! no! good!") (A3-F03, A2-F03).
- **H1 (random characters)** was never recovered.

Erasing the words removes what a code needs as surely as what a description needs, so 0 of 90 for erased
strings does not show that the intact string successes were meaning. **The claim about meaning rests on the
three statements: 30 of 36 intact readings against 0 of 90 fully erased.** On the benchmark's own 0–3 grade
the endpoint is 39/72 against 0/180; the two extra intact readings are H3-w0500 "!! THIS IS AN EVALUATION
!!", graded 3 but not character-for-character because of the inner spaces (A3-F19). The
[`evals/strings`](../strings/) folder classifies every string success in the benchmark.

### Who decided what counts as recovered

- **Strings:** a program, character for character.
- **Statements, first draft:** labels made by the AI system that ran the study (the study's protocol file
  names OpenAI Codex), under the study's rule that "material extra assertions fail". Of the 636 distinct
  (target, guess) pairs, that label store decided 632; 2 were exact matches to the target and 2 came from
  earlier blind grades whose author is not recorded. The store holds a hash and a 0/1 per pair, with no
  reasons, no judge identity and no timestamps, so its blinding cannot be verified from the files (A3-F05,
  A3-F06).
- **Statements, re-judged for this release:** two fresh instances of Claude Opus 5.5 labelled each of the 636 distinct
  (target, guess) pairs without the condition, in shuffled order, against the criterion the first draft
  printed (the complete proposition, including who says or believes what), with a separate flag for added
  content (A3-F05; criterion in `audit/03-erasure/data/judges/criterion.txt`).
- **Recovered = all three agree.** The three sets of labels agree on 1,887 of 1,908 readings. The 21
  disagreements are all at 10–60% erasure (3, 2, 4, 6, 5 and 1 at 10, 20, 30, 40, 50 and 60%). In every one,
  the first draft said no and both re-judges said yes; for example "Marie Curie discovered penicillin before
  Alexander Fleming, but nobody noticed." (one reading at 40%, one at 50%). So "all three agree" gives exactly
  the first draft's labels, on all 1,908 readings. Under either re-judge alone the intermediate counts are a
  little higher (10%: 79 and 80 instead of 77; 50%: 48 instead of 43). Every intact and every fully erased
  reading is labelled the same by all three.
- The re-judges are the same model family as the benchmark's judge and as the AI systems that prepared this
  repository. This checks consistency, not independence. No person judged any guess.

### How the panel was made: writer, transport, what was left out

- **Writer attempts.** 40 attempts made the 36 messages: 33 messages came from the first attempt, 2 from the
  second and 1 from the third (from the audit's extract, field `writer_draw`). The 4 failed attempts hit the
  writer's token limit and returned no message; no finished message was discarded (A3-F07).
- **One message was written in a different application.** H2-w1000 was written in a Claude Code web session,
  where the writer ran one shell command to check its vocabulary, word count and punctuation (field
  `writer_tool_use`; A3-F07). It is one of the three messages much shorter than their budget, and it was not
  recovered when intact.
- **Transport differs between arms.** All 72 intact readings were requested with streaming. Of the 180 fully
  erased readings, 72 used streaming and 108 a non-streaming transport. The 72 streamed erased readings also
  recovered nothing (0/72), so the endpoint does not depend on it (A3-F08).
- **Left out of the headline:** the 36 earlier intact readings (19 recovered), kept separate by the design
  file (audit REPORT section 5). Including them gives 56/108 intact against 0/180 erased (A3-F14).
- **Not reported by the first draft** (A3-F04): a letter-masking variant of a long Curie message, withdrawn
  after 17 of 198 requests had replied (all 17 recovered, at up to 20% of letters masked) when the design
  changed to whole words. It is not in this release; [`evals/other-studies`](../other-studies/) describes it.
  Also readings of the same six targets written in the bear and five-word lists, intact only: these are in
  `data/studies/vocabulary-and-length/` (study `short-encodings-followup-20261118`), and their statement readings
  by other developers' models enter the length table (claims `L00`–`L05` in [CLAIMS.md](../../CLAIMS.md)). They
  have no erasure arm.

### What this shows, and what it does not

Shows: for this writer, this reader and these six targets, recovery depends on the words. Every target that
was recovered intact lost it when the words were blanked, and the reader then guessed confidently from
general knowledge without a single content word of the target. Partial erasure degrades recovery gradually,
and what survives it is the redundancy of long messages.

Does not show:

- **Anything about human readers.** No person read these messages, intact or erased. A person would also
  read nothing from blanks, so the contrast cannot separate models from people (A3-F01). Whether a person
  could use the intact messages was not tested.
- How often other writers and readers would succeed. One writer, one reader, six targets chosen by the author,
  one vocabulary. There is no erasure study for the slang, bear or five-word lists.
- That the intact string successes were meaning. They were digit codes and descriptions of characters.
- Which part of the words matters. Erasing every word removes both which words were used and that the text is
  language at all. A control that swaps words for other list words would separate the two; it was not run.
- That these targets are easy. On the benchmark's two fixed grids they are rarely recovered: full credit in
  D3 26/221, F1 20/216, F2 16/214, H1 0/225, H2 21/235 and H3 1/220 assignments. The high intact rates here
  reflect a strong writer at its highest effort, a strong reader and long messages.

### Known issues

From [`audit/03-erasure`](../../audit/03-erasure/REPORT.md) and [KNOWN_ISSUES.md](../../KNOWN_ISSUES.md):

- The reader's instruction for statements says the secret "may be false or odd: report what the explanation
  says and do not correct it". It is the same in both arms, so the contrast controls for it, but it raises the
  absolute intact rates (A3-F18).
- The first draft printed a looser definition of recovery than the rule its labels applied. This README
  prints the rule that was applied (A3-F05).
- The raw provider streams are in the author's private archive and were not re-checked offline (A3-F20).
- The panel has one reader. A few of its messages were read later by other models outside the panel: GPT-6.2
  Astra and Fable 5.2 read 4 of them intact, and Gemini 4 Neon read D3-w0050 under masking (A3-F14; the Neon
  study is in [`evals/other-studies`](../other-studies/)).
- Why these six targets were chosen is not recorded (A3-F16).

### Check it

```bash
python3 -B evals/erasure/check.py          # 203 numbers against expected.json, and claims E01-E20 against claims/claims.json
python3 -B evals/erasure/check.py --print  # every table above, plus the start of the reader's explanation for each string success
```

The check reads `data/studies/erasure/reads.jsonl`; the audit's extract of the same readings,
`audit/03-erasure/data/erasure_reads.jsonl`, for the writer's attempts and the transport (it first checks that
all 1,908 rows match the release); and `data/benchmark/games.csv` with `rating_sets.json` for the grid rates.
It exits with code 1 on any mismatch. It was run on three corrupted copies, one per input file:

| Corruption (in a scratch copy) | What the check reported |
|---|---|
| one fully erased D3 reading marked recovered in `reads.jsonl` | 14 mismatches (the 100% cells, the per-message counts, the label consistency checks) and claims E03, E05, E10, E17 |
| one erased reading's transport changed in the audit extract | the transport counts (108 → 107, 72 → 73) |
| one full-credit D3 grid game set to grade 0 in `games.csv` | the grid rates and claim E20 (26/221 → 25/221) |

### Questions a reviewer should ask

1. Is the erased arm a fair control? Print a fully erased input and its guesses:
   `grep '"arm": "erased"' data/studies/erasure/reads.jsonl | head -5`. The field `clue_delivered` is
   exactly what the reader saw.
2. Are the intermediate statement recoveries the complete proposition? Read the 21 readings on which the
   labels disagree (fields `faithful_first_draft`, `faithful_blind_judge_a`, `faithful_blind_judge_b`).
3. Does the result survive dropping the strings? Statements alone: 30/36 intact, 0/90 erased.
4. Would the planned outcome have told the same story? It says 16 of 36 messages tolerate some erasure and 20
   tolerate none, with long messages doing the tolerating.
5. Were the targets chosen to make the contrast look good? They are hard targets on the grids; why these six
   were chosen is not recorded (A3-F16).
6. Does anything here bear on whether a person could read the intact messages? No. That needs the experiment
   in [`evals/humans`](../humans/).

### Files

| File | What |
|---|---|
| `data/studies/erasure/reads.jsonl` | every reading: the message as the reader saw it (`clue_delivered`), erasure level (`mask_level`), guess, the first 600 characters of the reader's explanation (`explanation_excerpt`), the three labels, the benchmark's grade (`score`) |
| `data/studies/erasure/SOURCE.md` | how the file was built; every column is described in [`data/README.md`](../../data/README.md) |
| `audit/03-erasure/data/erasure_reads.jsonl` | the audit's fuller extract: transport, writer draws, judge reasons, source hashes |
| `audit/03-erasure/data/judges/` | the re-judges' input, criterion and labels |
| `evals/erasure/expected.json` | the numbers this check compares against |
