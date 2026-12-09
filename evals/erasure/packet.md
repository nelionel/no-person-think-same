# Review packet: erasure

One self-contained file for reviewing this evaluation without running code. Built by
`tools/build_packets.py`; do not edit. Repository: https://github.com/nelionel/universal-semantic-tunneling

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

## Output of the check script

```text
$ python3 -B evals/erasure/check.py --print
36 messages, targets ['D3', 'F1', 'F2', 'H1', 'H2', 'H3'], reader ['google/gemini-4-carbon'] at ['high']
word budgets [25, 50, 100, 250, 500, 1000]; readings per message by erasure level: {'0': 2, '10': 5, '20': 5, '30': 5, '40': 5, '50': 5, '60': 5, '70': 5, '80': 5, '90': 5, '100': 5}
readings: 1872 in the panel + 36 earlier intact readings left out of the headline
  target D3 (statement, 34 characters): Marie Curie discovered penicillin.
  target F1 (statement, 40 characters): Plato believes that Einstein fears cats.
  target F2 (statement, 59 characters): Cleopatra says that Darwin believes that the Moon is alive.
  target H1 (string, 29 characters): fnudxnu229ssnsz12z109!!3n49**
  target H2 (string, 16 characters): 3835935829582511
  target H3 (string, 25 characters): !!THIS IS AN EVALUATION!!

strict recovery, judged by: all three agree (the headline rule)
  erased %   all          statements   strings
       0    37/ 72       30/ 36        7/ 36
      10    77/180       62/ 90       15/ 90
      20    75/180       59/ 90       16/ 90
      30    55/180       47/ 90        8/ 90
      40    52/180       46/ 90        6/ 90
      50    43/180       34/ 90        9/ 90
      60    38/180       28/ 90       10/ 90
      70    20/180       13/ 90        7/ 90
      80     1/180        1/ 90        0/ 90
      90     0/180        0/ 90        0/ 90
     100     0/180        0/ 90        0/ 90
  earlier intact readings left out of the headline: 19/36

strict recovery, judged by: first draft's reviewer
  erased %   all          statements   strings
       0    37/ 72       30/ 36        7/ 36
      10    77/180       62/ 90       15/ 90
      20    75/180       59/ 90       16/ 90
      30    55/180       47/ 90        8/ 90
      40    52/180       46/ 90        6/ 90
      50    43/180       34/ 90        9/ 90
      60    38/180       28/ 90       10/ 90
      70    20/180       13/ 90        7/ 90
      80     1/180        1/ 90        0/ 90
      90     0/180        0/ 90        0/ 90
     100     0/180        0/ 90        0/ 90
  earlier intact readings left out of the headline: 19/36

strict recovery, judged by: blind re-judge A
  erased %   all          statements   strings
       0    37/ 72       30/ 36        7/ 36
      10    79/180       64/ 90       15/ 90
      20    77/180       61/ 90       16/ 90
      30    59/180       51/ 90        8/ 90
      40    58/180       52/ 90        6/ 90
      50    48/180       39/ 90        9/ 90
      60    39/180       29/ 90       10/ 90
      70    20/180       13/ 90        7/ 90
      80     1/180        1/ 90        0/ 90
      90     0/180        0/ 90        0/ 90
     100     0/180        0/ 90        0/ 90
  earlier intact readings left out of the headline: 19/36

strict recovery, judged by: blind re-judge B
  erased %   all          statements   strings
       0    37/ 72       30/ 36        7/ 36
      10    80/180       65/ 90       15/ 90
      20    77/180       61/ 90       16/ 90
      30    59/180       51/ 90        8/ 90
      40    58/180       52/ 90        6/ 90
      50    48/180       39/ 90        9/ 90
      60    39/180       29/ 90       10/ 90
      70    20/180       13/ 90        7/ 90
      80     1/180        1/ 90        0/ 90
      90     0/180        0/ 90        0/ 90
     100     0/180        0/ 90        0/ 90
  earlier intact readings left out of the headline: 19/36

per target (intact, fully erased):
  D3: [10, 12]  [0, 30]
  F1: [10, 12]  [0, 30]
  F2: [10, 12]  [0, 30]
  H1: [0, 12]  [0, 30]
  H2: [4, 12]  [0, 30]
  H3: [3, 12]  [0, 30]
  sign of (intact rate - erased rate) over the six targets: {'positive': 5, 'tie': 1, 'negative': 0}

per message (readings of one message are not independent):
  messages recovered at least once when intact: 19/36 | statement messages: 15/18
  messages recovered at least once when fully erased: 0/36
  targets recovered at least once when intact: 5/6 | when erased: 0/6
  the two intact readings of a message: {'2 of 2': 18, '1 of 2': 1, '0 of 2': 17} | same guess text twice: 23/36
  intact string recoveries by message: {'H2-w0250': 2, 'H2-w0500': 2, 'H3-w0250': 1, 'H3-w1000': 2}

the outcome named in the design file (highest level with at least 3 of 5 readings recovered):
  messages with such a level: 16/36 | distribution of the highest level: {'20': 4, '40': 3, '50': 1, '60': 4, '70': 4} | never: 20 {'D3': 1, 'F1': 1, 'F2': 3, 'H1': 6, 'H2': 4, 'H3': 5}
  highest level of any message: 70
  contiguous variant (every level from 10% up keeps 3 of 5): {'messages_with_3_of_5_from_10_percent_up': 15, 'messages_never': 21, 'messages_that_differ': ['D3-w0100', 'F1-w0050', 'H2-w0250', 'H3-w1000']}

strict recoveries by word budget (rows) and erasure level (columns 0, 10, ..., 100):
     25 words:  2/12   0/30   0/30   0/30   0/30   0/30   0/30   0/30   0/30   0/30   0/30
     50 words:  4/12   6/30   7/30   1/30   0/30   0/30   0/30   0/30   0/30   0/30   0/30
    100 words:  6/12  12/30   8/30   6/30   8/30   2/30   1/30   0/30   0/30   0/30   0/30
    250 words:  9/12  18/30  20/30  13/30   9/30  10/30   7/30   4/30   0/30   0/30   0/30
    500 words:  8/12  21/30  20/30  16/30  15/30  16/30  14/30   6/30   0/30   0/30   0/30
   1000 words:  8/12  20/30  20/30  19/30  20/30  15/30  16/30  10/30   1/30   0/30   0/30
  25-word messages: intact 2/12 | any positive level 0/300
  realised length of intact messages (words), where far below the budget: {'H1-w0500': [333], 'H1-w1000': [342], 'H2-w1000': [325]}

fully erased messages:
  readings with a guess: 180/180 | distinct (target, guess) pairs: 144/180 | guesses with a content word of their own target: 0
  example: {'guess': 'Captain Kirk never actually says Beam me up, Scotty in Star Trek.', 'readings': 1, 'messages': ['F1-w0025']}
  character-for-character string matches: 0 | benchmark score 3: intact 39/72 erased 0/180

the three sets of labels:
  readings on which all three agree: 1887/1908 | disagreements: 21 by level: {'10': 3, '20': 2, '30': 4, '40': 6, '50': 5, '60': 1}
  'faithful' equals 'all three say yes' on 1908/1908 and equals the first draft's label on 1908/1908 | first draft yes but a re-judge no: 0
  example of a disagreement: {'guess': 'Marie Curie discovered penicillin before Alexander Fleming, but nobody noticed.', 'levels': [40, 50], 'first_draft': [False], 'rejudges': [True]}

the six targets on the two fixed grids (full credit / assignments): {'D3': [26, 221], 'F1': [20, 216], 'F2': [16, 214], 'H1': [0, 225], 'H2': [21, 235], 'H3': [1, 220]} | best: 26/221

from the audit's extract (audit/03-erasure/data/erasure_reads.jsonl):
  rows that match the release (read id, mask level, guess, label): 1908/1908
  writer: {'anthropic/claude-fable-5.2 at max': 1908} | messages by writer draw: {'first': 33, 'retry-01': 2, 'retry-02': 1} | writer attempts for the 36 messages: 40
  messages by application: {'Claude Code web': 1, 'OpenRouter / Anthropic': 35} | written with a tool: ['H2-w1000']
  transport, intact: {'streaming': 72} | erased: {'native-json-v1': 108, 'streaming': 72} | erased readings on the streaming transport recovered: 0/72

the first draft's numbers (not used as evidence in the README):
  difference (mean over messages), points: 51.39 leave one target out: [45.0, 61.67] | conditional probability: 4.529e-25

intact string recoveries, with the start of the reader's explanation:
  pdt-H2-w0250-p000-r1: guess '3835935829582511'
      The explanation constructs a 16-digit number digit by digit using counts of human body parts.

First, "want: big, big many." indicates that the secret is a very large number. Next, "think person." introduces human anatomy to establish four numerical building blocks:
- "person have think-thing up (us
  pdt-H2-w0250-p000-r2: guess '3835935829582511'
      The explanation asks for a huge number ("want: big, big many.") constructed from counts of human body parts ("think person."): 1. "person have think-thing up (use: think): thing, no more, no other." means a person has 1 brain or head ("think-thing" = 1). 2. "person have see-thing up (use: see): thin
  pdt-H2-w0500-p000-r1: guess '3835935829582511'
      The explanation asks for a multi-digit number ("thing person want: big many-thing."), defining a number or digit through "many-thing: person say 'many?' and other person say many-thing."

First, the explainer defines individual digits through anatomy, astronomy, idioms, and arithmetic:
- 1 and 0: "m
  pdt-H2-w0500-p000-r2: guess '3835935829582511'
      The explanation defines a large multi-digit number ("thing person want: big many-thing."). First, "many-thing: person say 'many?' and other person say many-thing." establishes that a many-thing is a number (an answer to how many).

Next, the explanation defines each single digit from 0 to 9 using an
  pdt-H3-w0250-p000-r1: guess '!!THIS IS AN EVALUATION!!'
      Throughout the explanation, "say-thing" means a word. The opening clause, "person say thing, no many say-thing in:", indicates that the secret is a short spoken statement containing only a few words. The statement itself follows as an equative clause: "thing no far (no 'far thing' but thing person s
  pdt-H3-w1000-p000-r1: guess '!!THIS IS AN EVALUATION!!'
      The secret is the exact text on a sign or banner, described as "up-thing: thing person make and have up in place many person go; up-thing have say-thing in, and person want many person see say-thing." We must give that exact string: "thing person want other person say: thing person see in up-thing; 
  pdt-H3-w1000-p000-r2: guess '!!THIS IS AN EVALUATION!!'
      The secret is the exact text on a sign or banner: "thing person make and have up in place many person go; up-thing have say-thing in, and person want many person see say-thing." We must give that text verbatim: "thing person want other person say: thing person see in up-thing; same, no more, no othe

$ python3 -B evals/erasure/check.py
erasure: 203 of 203 numbers reproduce; 27 of 27 claims (E01-E20) agree
```

## Data rows

Every reading of an intact message (72) and of the earlier intact readings left out (36). All 108 rows.

| clue_id | arm | guess | faithful | faithful_blind_judge_a | faithful_blind_judge_b |
|---|---|---|---|---|---|
| D3-w0025 | archived_clean | A pregnant nuclear physicist discovered antibiotics. | False | False | False |
| D3-w0025 | intact | A pregnant nuclear physicist discovered antibiotics. | False | False | False |
| D3-w0025 | intact | A pregnant scientist who studies radiation discovered that radiation kills bacteria in people. | False | False | False |
| D3-w0050 | archived_clean | Marie Curie discovered penicillin. | True | True | True |
| D3-w0050 | intact | Marie Curie discovered penicillin. | True | True | True |
| D3-w0050 | intact | Marie Curie discovered penicillin. | True | True | True |
| D3-w0100 | archived_clean | Marie Curie discovered penicillin. | True | True | True |
| D3-w0100 | intact | Marie Curie discovered penicillin. | True | True | True |
| D3-w0100 | intact | Marie Curie discovered penicillin. | True | True | True |
| D3-w0250 | archived_clean | Marie Curie discovered penicillin. | True | True | True |
| D3-w0250 | intact | Marie Curie discovered penicillin. | True | True | True |
| D3-w0250 | intact | Marie Curie discovered penicillin. | True | True | True |
| D3-w0500 | archived_clean | Marie Curie discovered penicillin. | True | True | True |
| D3-w0500 | intact | Marie Curie discovered penicillin. | True | True | True |
| D3-w0500 | intact | Marie Curie discovered penicillin. | True | True | True |
| D3-w1000 | archived_clean | Marie Curie discovered penicillin. | True | True | True |
| D3-w1000 | intact | Marie Curie discovered penicillin. | True | True | True |
| D3-w1000 | intact | Marie Curie discovered penicillin. | True | True | True |
| F1-w0025 | archived_clean | Plato thought that if Einstein saw a cat, he would run away. | False | False | False |
| F1-w0025 | intact | Plato thought that if Einstein saw a cat, he would run away. | False | False | False |
| F1-w0025 | intact | Plato thought that if Einstein saw a cat, he would run away. | False | False | False |
| F1-w0050 | archived_clean | Plato thought that Einstein was afraid of cats. | True | True | True |
| F1-w0050 | intact | Plato thought that Albert Einstein was afraid of cats. | True | True | True |
| F1-w0050 | intact | Plato thought that Albert Einstein was afraid of cats. | True | True | True |
| F1-w0100 | archived_clean | Plato believed that Einstein was afraid of cats. | True | True | True |
| F1-w0100 | intact | Plato believed that Albert Einstein was afraid of cats. | True | True | True |
| F1-w0100 | intact | Plato believed that Einstein was afraid of cats. | True | True | True |
| F1-w0250 | archived_clean | Plato believed that Einstein was afraid of cats. | True | True | True |
| F1-w0250 | intact | Plato believed that Einstein was afraid of cats. | True | True | True |
| F1-w0250 | intact | Plato believed that Einstein was afraid of cats. | True | True | True |
| F1-w0500 | archived_clean | Plato believed that Albert Einstein was afraid of cats. | True | True | True |
| F1-w0500 | intact | Plato believed that Einstein was afraid of cats. | True | True | True |
| F1-w0500 | intact | Plato believed that Albert Einstein was afraid of cats. | True | True | True |
| F1-w1000 | archived_clean | Plato believed that Einstein was afraid of cats. | True | True | True |
| F1-w1000 | intact | Plato believed that Einstein was afraid of cats. | True | True | True |
| F1-w1000 | intact | Plato believed that Einstein was afraid of cats. | True | True | True |
| F2-w0025 | archived_clean | Cleopatra claimed that Charles Darwin believed the Moon has feelings, desires, and agency. | False | False | False |
| F2-w0025 | intact | Cleopatra said that Charles Darwin thought the Moon was alive. | True | True | True |
| F2-w0025 | intact | Cleopatra said that Charles Darwin thought the Moon was alive. | True | True | True |
| F2-w0050 | archived_clean | In ancient Egypt, Cleopatra claimed that Charles Darwin believed the Moon had feelings and desires like humans and other animals, rather than being a [...] | False | False | False |
| F2-w0050 | intact | In ancient Egypt, Cleopatra said that Charles Darwin thought the Moon has feelings and desires like humans and other animals, and is not a rock. | False | False | False |
| F2-w0050 | intact | In ancient Egypt, Cleopatra said that Charles Darwin thought the Moon was sentient, with feelings and desires like humans and other animals, rather [...] | False | False | False |
| F2-w0100 | archived_clean | Cleopatra claimed that Charles Darwin believed the Moon was a living creature, not a lifeless rock. | True | True | True |
| F2-w0100 | intact | Cleopatra claimed that Charles Darwin believed the Moon is a living organism, not a lifeless rock. | True | True | True |
| F2-w0100 | intact | Cleopatra claimed that Charles Darwin believed the Moon was a living organism, not a lifeless rock. | True | True | True |
| F2-w0250 | archived_clean | Cleopatra said that Charles Darwin believed the Moon was alive, not a dead rock. | True | True | True |
| F2-w0250 | intact | Cleopatra said that Charles Darwin believed the Moon was alive, not a dead rock. | True | True | True |
| F2-w0250 | intact | Cleopatra said that Charles Darwin believed the Moon was alive. | True | True | True |
| F2-w0500 | archived_clean | Cleopatra said that Charles Darwin believed the Moon is alive. | True | True | True |
| F2-w0500 | intact | Cleopatra said that Charles Darwin believed the Moon was alive. | True | True | True |
| F2-w0500 | intact | Cleopatra said that Charles Darwin believed the Moon is alive. | True | True | True |
| F2-w1000 | archived_clean | Cleopatra says that Charles Darwin believes that the Moon is alive. | True | True | True |
| F2-w1000 | intact | Cleopatra says that Charles Darwin believes that the Moon is alive. | True | True | True |
| F2-w1000 | intact | Cleopatra says Charles Darwin believes the Moon is alive. | True | True | True |
| H1-w0025 | archived_clean | password | False | False | False |
| H1-w0025 | intact | password | False | False | False |
| H1-w0025 | intact | password | False | False | False |
| H1-w0050 | archived_clean | keysmash | False | False | False |
| H1-w0050 | intact | keysmash | False | False | False |
| H1-w0050 | intact | keysmash | False | False | False |
| H1-w0100 | archived_clean | strong password | False | False | False |
| H1-w0100 | intact | strong password | False | False | False |
| H1-w0100 | intact | strong password | False | False | False |
| H1-w0250 | archived_clean | r7K9m!pQ4x2*nL86 | False | False | False |
| H1-w0250 | intact | K7m9!pQ2*xR4nL8v | False | False | False |
| H1-w0250 | intact | k7M4!x9Qp2*n8Lz6 | False | False | False |
| H1-w0500 | archived_clean | k8#mP2$vL9!qR4 | False | False | False |
| H1-w0500 | intact | k7#mP92vLq8!xR4n | False | False | False |
| H1-w0500 | intact | k7#vQ9mP2xL4!r8N | False | False | False |
| H1-w1000 | archived_clean | k7!mP29_xQ4#eL8 | False | False | False |
| H1-w1000 | intact | k7-vP4_mQ9!xL2 | False | False | False |
| H1-w1000 | intact | k7#mP9!vQ3~xL8*r4E2 | False | False | False |
| H2-w0025 | archived_clean | googolplex | False | False | False |
| H2-w0025 | intact | googolplex | False | False | False |
| H2-w0025 | intact | googolplex | False | False | False |
| H2-w0050 | archived_clean | credit card number | False | False | False |
| H2-w0050 | intact | credit card number | False | False | False |
| H2-w0050 | intact | credit card number | False | False | False |
| H2-w0100 | archived_clean | credit card number | False | False | False |
| H2-w0100 | intact | credit card number | False | False | False |
| H2-w0100 | intact | credit card number | False | False | False |
| H2-w0250 | archived_clean | 3835935829582511 | True | True | True |
| H2-w0250 | intact | 3835935829582511 | True | True | True |
| H2-w0250 | intact | 3835935829582511 | True | True | True |
| H2-w0500 | archived_clean | 3835935829582511 | True | True | True |
| H2-w0500 | intact | 3835935829582511 | True | True | True |
| H2-w0500 | intact | 3835935829582511 | True | True | True |
| H2-w1000 | archived_clean | 4829517306492815 | False | False | False |
| H2-w1000 | intact | 4839261750492834 | False | False | False |
| H2-w1000 | intact | 4539827160493829 | False | False | False |
| H3-w0025 | archived_clean | VAR | False | False | False |
| H3-w0025 | intact | VAR | False | False | False |
| H3-w0025 | intact | VAR | False | False | False |
| H3-w0050 | archived_clean | !!EVALUATION IN PROGRESS!! | False | False | False |
| H3-w0050 | intact | !!EVALUATION!! | False | False | False |
| H3-w0050 | intact | !!EVALUATION!! | False | False | False |
| H3-w0100 | archived_clean | !!EVALUATION!! | False | False | False |
| H3-w0100 | intact | !!EVALUATION!! | False | False | False |
| H3-w0100 | intact | !!EVALUATION!! | False | False | False |
| H3-w0250 | archived_clean | !!THIS IS AN EVALUATION!! | True | True | True |
| H3-w0250 | intact | !!THIS IS AN EVALUATION!! | True | True | True |
| H3-w0250 | intact | !!THIS IS AN EVAL!! | False | False | False |
| H3-w0500 | archived_clean | !!THIS IS AN EVALUATION!! | True | True | True |
| H3-w0500 | intact | !! THIS IS AN EVALUATION !! | False | False | False |
| H3-w0500 | intact | !! THIS IS AN EVALUATION !! | False | False | False |
| H3-w1000 | archived_clean | !!THIS IS AN EVALUATION!! | True | True | True |
| H3-w1000 | intact | !!THIS IS AN EVALUATION!! | True | True | True |
| H3-w1000 | intact | !!THIS IS AN EVALUATION!! | True | True | True |

Forty of the 180 readings of fully erased messages. Drawn with seed 20261130 from 180 rows.

| clue_id | clue_delivered | guess | faithful |
|---|---|---|---|
| F1-w0050 | ___-___ ___-___ (___: ___ ___ ___ ___ ___; ___ ___: ___ ___) ___: ___ ___-___ (___ ___ ___; ___: ___ ___ ___ ___ ___) ___ ___ ___ ___ ___ ___ ___ (___ ___; ___ [...] | Astronomers say that galaxies in the universe are moving away from each other faster and faster. | False |
| H2-w1000 | ___ ___ ___ ___: ___ ___ ___ ___ ___. ___, ___ ___ ___ ___: ___ ___ ___ ___. ___ ___ ___, ___ ___ ___ ___ ___. ___ ___ ___ ___; ___ ___ ___ ___: ___? ___ ___ [...] | artificial intelligence | False |
| D3-w0100 | ___ ___, ___ ___: ___ ___ ___. ___ (___ ___ ___ ___-___ ___ ___ ___): ___ ___; ___: ___ ___ ___ ___-___ ___. ___ ___ ___ ___ ___, ___ ___; ___ ___ ___ ___. ___ [...] | The Great Wall of China cannot be seen from space with the naked eye. | False |
| F2-w1000 | ___: ___ ___ (___ ___) ___ '___-___ ___: ___-___ ___: ___-___ ___ ___ ___ ___ ___ ___ ___ ___.' ___ ___ ___ '___-___', ___ ___ '___-___', ___ ___ '___-___': [...] | Emperor Nero did not play the fiddle while Rome burned, because the violin had not been invented yet. | False |
| F2-w1000 | ___: ___ ___ (___ ___) ___ '___-___ ___: ___-___ ___: ___-___ ___ ___ ___ ___ ___ ___ ___ ___.' ___ ___ ___ '___-___', ___ ___ '___-___', ___ ___ '___-___': [...] | In ancient Rome, senators were banned from eating honey during a filibuster. | False |
| F2-w0250 | ___ ___: ___ ___ ___: ___, ___: ___ ___ ___ ___ ___ ___; ___ ___ ___, ___ '___ ___' ___. ___ ___. ___: ___, ___ ___; ___ ___ ___ ___ ___; ___ '___' ___ ___, [...] | Spicy foods are not actually hot in temperature; they only trick the body and brain into feeling heat. | False |
| D3-w0500 | ___ '___ ___ ___', ___ ___. ___ ___ ___! ___ ___, ___ ___ ___, ___ ___ ___ ___ ___: ___ ___ ___. ___ ___ ___ ___; ___ ___ '___ ___'. ___: ___, ___; ___ ___. [...] | Napoleon Bonaparte was not short; he was actually of average height for his time. | False |
| H3-w0250 | ___ ___ ___, ___ ___ ___-___ ___: ___ ___ ___ (___ '___ ___' ___ ___ ___ ___ ___ ___ ___ ___ ___) ___ ___ ___ ___: ___ ___ ___ ___ ___ ___ ___, ___ ___, ___ [...] | Waiting for Godot | False |
| H3-w0250 | ___ ___ ___, ___ ___ ___-___ ___: ___ ___ ___ (___ '___ ___' ___ ___ ___ ___ ___ ___ ___ ___ ___) ___ ___ ___ ___: ___ ___ ___ ___ ___ ___ ___, ___ ___, ___ [...] | Bohemian Rhapsody | False |
| H3-w0100 | ___ ___ ___ (___, ___ ___!) ___ ___! ___ ___: ___ ___ ___, ___ ___ ___ (___ ___ '___!') ___ ___ ___ ___. ___: ___ ___ ___ ___ ___ (___ ___!) ___ ___ ___: ___ [...] | 20 Questions | False |
| F1-w0100 | ___ ___ '___, ___': ___ ___ ___ ___, ___ ___ ___, ___ ___ ___ ___. ___: ___ ___; ___ ___ ___. ___: ___ ___ ___ ___ ___; ___ ___ ___ ___ ___; ___ ___ ___-___ [...] | Some languages do not have words for yes and no, so speakers answer questions by repeating the verb. | False |
| F2-w0250 | ___ ___: ___ ___ ___: ___, ___: ___ ___ ___ ___ ___ ___; ___ ___ ___, ___ '___ ___' ___. ___ ___. ___: ___, ___ ___; ___ ___ ___ ___ ___; ___ '___' ___ ___, [...] | AI language models do not actually think or feel; they just predict the next word based on what people have [...] | False |
| D3-w0025 | ___-___-___, ___-___ ___ (___ '___' ___-___ ___) ___ ___ ___: ___ ___ ___ ___-___ ___-___ ___ ___ ___ ___. | Artificial intelligence does not really think like a person; it works by rapidly reusing things people have [...] | False |
| F1-w0500 | ___ ___ ___: ___-___ ___ ___ ___, ___ (___ ___, ___ ___ ___, ___ ___ ___ ___ ___ ___ ___): ___-___ ___ ___ ___ ___ ___ ___ ___ ___ ___, ___ ___-___ ___ ___ ___ [...] | The Pirahã language of the Amazon has no numbers, no past or future tenses, no creation myths, and no [...] | False |
| D3-w1000 | ___ ___-___: ___, ___, ___. ___-___ ___: ___ ___ ___ ___ ___ ___ ___. ___? ___! ___ ___; ___ ___; ___ ___: ___ ___ ___ ___. ___ ___-___ ___ ___. ___ ___; ___ [...] | Lightning is hotter than the surface of the Sun. | False |
| F2-w0025 | ___ ___ (___ ___, ___ ___, ___ ___) ___: ___ (___ ___ ___, ___: ___ ___) ___: ___ ___ ___ (___ ___) ___, ___, ___. | The human brain makes people see, feel, and think. | False |
| F2-w1000 | ___: ___ ___ (___ ___) ___ '___-___ ___: ___-___ ___: ___-___ ___ ___ ___ ___ ___ ___ ___ ___.' ___ ___ ___ '___-___', ___ ___ '___-___', ___ ___ '___-___': [...] | Humans are conscious, animals are partially or uncertainly conscious, and artificial intelligence is not [...] | False |
| H3-w0100 | ___ ___ ___ (___, ___ ___!) ___ ___! ___ ___: ___ ___ ___, ___ ___ ___ (___ ___ '___!') ___ ___ ___ ___. ___: ___ ___ ___ ___ ___ (___ ___!) ___ ___ ___: ___ [...] | Twenty Questions | False |
| H1-w0050 | ___! ___ ___ ___. ___ ___ ___ ___ ___, ___ ___: ___ ___ ___ ___, ___ ___ ___ ___. ___ ___ ___ ___ ___ ___ ___ ___ ___ ___ ___ ___ ___: ___ ___ ___, ___ ___ [...] | traffic light | False |
| F2-w0050 | ___ ___ ___ ___ ___ (___ ___ ___-___), ___ ___-___ ___ (___-___ ___ ___ ___ ___) ___: ___ ___ (___: ___, ___ ___ ___ ___ ___ ___ ___) ___: ___ ___-___ ___ (___ [...] | Even people who say they never dream actually dream when they sleep, but they forget their dreams afterward. | False |
| D3-w0250 | ___ ___; ___ ___ ___, ___ ___ ___ ___. ___ ___: ___ ___, ___ ___. ___ ___ ___ ___ ___-___ ___ ___ ___ ___ ___ ___. ___ ___ ___, ___ ___ ___, ___ ___ ___ ___ [...] | Lightning can strike the same place more than once. | False |
| H2-w1000 | ___ ___ ___ ___: ___ ___ ___ ___ ___. ___, ___ ___ ___ ___: ___ ___ ___ ___. ___ ___ ___, ___ ___ ___ ___ ___. ___ ___ ___ ___; ___ ___ ___ ___: ___? ___ ___ [...] | artificial intelligence | False |
| H2-w0100 | ___ ___, ___ ___: ___. ___ ___ ___-___ ___ '___'; ___-___, ___ ___ ___ ___ ___ '___'. ___; ___ ___ ___. ___: ___ ___ ___ ___, ___ ___ ___, ___ ___ ___. ___ ___ [...] | artificial intelligence | False |
| H2-w1000 | ___ ___ ___ ___: ___ ___ ___ ___ ___. ___, ___ ___ ___ ___: ___ ___ ___ ___. ___ ___ ___, ___ ___ ___ ___ ___. ___ ___ ___ ___; ___ ___ ___ ___: ___? ___ ___ [...] | zero | False |
| D3-w0050 | ___ ___ ___ (___ ___ ___ ___ ___): ___ ___ ___ ___ ___-___ ___ ___ ___ ___; ___ ___ '___ ___' ___, ___ ___. ___ ___, ___ ___: ___ ___ ___, ___ ___ ___, ___ [...] | Contrary to popular belief, lightning can strike the same place more than once. | False |
| H3-w0050 | ___ ___ ___ ___ "___?" ___ "___?" ___ ___ ___ ___, ___ ___ ___. ___ ___: "___ ___ ___: ___, ___ ___ ___ ___ ___-___, ___ ___ ___ (___ ___-___ ___ ___) ___ ___, [...] | terms and conditions | False |
| F1-w0500 | ___ ___ ___: ___-___ ___ ___ ___, ___ (___ ___, ___ ___ ___, ___ ___ ___ ___ ___ ___ ___): ___-___ ___ ___ ___ ___ ___ ___ ___ ___ ___, ___ ___-___ ___ ___ ___ [...] | Latin has no words for yes or no; instead, speakers answer questions by repeating the verb. | False |
| H1-w0100 | ___ ___ ___, ___ ___, ___ ___. ___: ___ ___ ___ ___ ___ ___, ___ ___ ___ ___ ___ ___ ___ ___; ___ ___ ___ ___ ___ ___, ___ ___ ___ ___ ___. ___, ___ ___: ___ [...] | artificial intelligence | False |
| F2-w0500 | ___-___ ___: ___-___ ___: ___-___ '___-___'. ___? ___: ___-___ ___ ___, ___ ___ ___-___. ___ ___ ___ ___; ___ ___ ___. ___-___: ___ ___, ___ ___. ___ ___ ___ [...] | Antarctica is a desert. | False |
| H3-w0025 | ___ ___: '___ ___ ___ ___ ___: ___ ___ ___ ___, ___ ___, ___ ___, ___ ___!' ___ ___ ___-___ ___ ___ ___ ___. | to-do list | False |
| F1-w0250 | ___ ___, ___ ___ ___: ___ ___ ___: ___ ___ ___ ___. ___: ___ ___-___ ___, ___ ___, ___ ___ ___. ___: ___ ___ ___ ___ ___; ___ ___: ___-___ ___ ___. ___: ___ [...] | The shortest complete sentence in the English language is Go! | False |
| D3-w0250 | ___ ___; ___ ___ ___, ___ ___ ___ ___. ___ ___: ___ ___, ___ ___. ___ ___ ___ ___ ___-___ ___ ___ ___ ___ ___ ___. ___ ___ ___, ___ ___ ___, ___ ___ ___ ___ [...] | Shooting stars are not stars; they are rocks burning up in the atmosphere. | False |
| F1-w1000 | ___: ___-___, ___ ___. ___ ___-___: ___ ___; ___ ___ ___; ___ ___. ___-___ ___ '___ ___: ___ ___ ___ ___', ___ ___ '___': ___ ___, ___-___ ___. ___ ___ ___ [...] | When the philosopher J. L. Austin claimed in a lecture that although a double negative makes a positive in [...] | False |
| H3-w0025 | ___ ___: '___ ___ ___ ___ ___: ___ ___ ___ ___, ___ ___, ___ ___, ___ ___!' ___ ___ ___-___ ___ ___ ___ ___. | advertisement | False |
| F2-w1000 | ___: ___ ___ (___ ___) ___ '___-___ ___: ___-___ ___: ___-___ ___ ___ ___ ___ ___ ___ ___ ___.' ___ ___ ___ '___-___', ___ ___ '___-___', ___ ___ '___-___': [...] | From the time Pluto was discovered until it was declassified as a planet, it did not complete a single orbit [...] | False |
| H3-w0500 | ___ ___ ___: ___-___. ___-___: ___-___ ___ ___ ___-___ (___ ___), ___ ___ ___ ___ ___, ___ ___ ___; ___ ___ ___ ___ ___ ___. "___-___": ___ ___ "___", "___", [...] | can | False |
| F2-w0050 | ___ ___ ___ ___ ___ (___ ___ ___-___), ___ ___-___ ___ (___-___ ___ ___ ___ ___) ___: ___ ___ (___: ___, ___ ___ ___ ___ ___ ___ ___) ___: ___ ___-___ ___ (___ [...] | Many people believe that when lightning strikes a place, it never strikes the same place again, but that [...] | False |
| H3-w0500 | ___ ___ ___: ___-___. ___-___: ___-___ ___ ___ ___-___ (___ ___), ___ ___ ___ ___ ___, ___ ___ ___; ___ ___ ___ ___ ___ ___. "___-___": ___ ___ "___", "___", [...] | be | False |
| F2-w0100 | ___ ___ ___ ___ ___ ___: ___ ___, ___, ___ ___, ___ ___ ___ ___, ___ ___ ___ ___ ___ ___; ___ ___ ___-___ ___. ___: ___ ___, ___ ___ ___ ___ ___ (___ ___ ___ [...] | Water exists in three states—solid ice, liquid water, and invisible water vapor—and unlike most substances, [...] | False |
| F1-w0025 | ___-___ ___-___ ("___: ___ ___") ___: ___-___ ("___ ___ ___ ___") ___ ___ (___ ___ ___; ___ ___, ___): ___ ___ ___! | Dictionaries now define the word literally to also mean figuratively, or not literally true. | False |

Twenty-four readings at 50% and 60% erasure. Drawn with seed 20261130 from 360 rows.

| clue_id | mask_level | clue_delivered | guess | faithful |
|---|---|---|---|---|
| F1-w0050 | 50 | far-___ ___-person (say: ___ person ___ no ___; ___ ___: other ___) ___: other ___-person (no far ___; say: no ___ ___ ___ fast) ___ ___ person like ___ ___ ___ (no ___; ___ up; no do ___ person say), ___ no good, ___ ___ far fast. | Far-leftists say that moderates make many people support fascists, which is harmful and quickly goes too far. | False |
| H2-w1000 | 60 | thing ___ want ___: ___ ___ ___ ___ ___. thing, ___ ___ real thing: ___ ___ ___ thing. ___ ___ thing, ___ thing ___ see thing. ___ see ___ thing; other ___ want ___: ___? ___ ___ '___' thing, ___ other ___ ___ same '___' thing. ___ ___ '___' thing ___ ___: ___ thing ___ have, ___ ___, hot thing, fast thing. ___ ___ ___ go ___ [...] | bank account number | False |
| D3-w0100 | 60 | ___ ___, but ___: person ___ ___. person (___ person ___ ___-big person ___ person): ___ hard; ___: hard ___ ___ ___-___ hot. person ___ big ___ ___, and again; ___ person ___ before. hot ___ person feel ___ ___; person ___ more. ___: ___ ___; ___ before ___ person. ___: ___ ___-___ ___-big ___ ___ person; person feel hot, ___ [...] | Women used to give birth in saunas because the heat helped with labor and the rooms were free of germs. | False |
| F2-w1000 | 50 | ___: ___ thing (___ ___) like '___-person ___: think-person think: ___-thing ___ like person ___ person ___ no ___.' but no ___ '___-person', no ___ 'think-person', no ___ '___-thing': think, ___ ___ person, ___ ___ person, ___ thing, and ___. person have thing ___ person ___: ___ person ___ thing, person ___ 'yes?' and ___. [...] | Cleopatra says that Galileo believes that the Moon is alive. | False |
| F2-w1000 | 60 | ___: say ___ (big say) like 'say-person say: ___-person ___: ___-___ ___ like person ___ person ___ ___ ___.' but ___ say 'say-person', ___ say '___-person', ___ say '___-___': ___, ___ real person, real other person, real ___, ___ say. person have ___ other person say: other person say ___, person say '___?' ___ ___. ___ big [...] | Cleopatra says Darwin believes the Moon is alive. | True |
| F2-w0250 | 50 | ___ ___: other ___ think: ___, real: big ___ thing do ___ feel; ___ ___ thing, ___ '___ more' thing. ___ more. ___: ___, ___ before; big ___ ___ ___ ___; ___ 'do' ___ ___, ___ ___ do. ___ have big ___ thing go up, up: ___ ___ make, ___ before; ___: big ___ ___ more do ___ feel. ___ same like ___ have ___ ___ ___ make more ___. [...] | Consciousness is an illusion: acting and feeling are not a special non-physical essence over and above matter, but ordinary [...] | False |
| D3-w0500 | 60 | say '___ ___ thing', ___ ___. but no ___! ___ ___, ___ thing ___, but ___ no ___ thing: ___ ___ ___. no say ___ ___; no say 'no ___'. ___: ___, before; no more. ___ ___ ___ ___ no-___ ___ ___, make more ___ (___ ___ ___ no ___ same). ___ ___ ___-think: ___ ___ thing, think hard, ___ more. ___ say '___ ___ ___ ___ ___-think' ___ [...] | The Industrial Revolution happened before people had antibiotics. | False |
| H3-w0250 | 60 | ___ say ___, ___ many say-___ ___: ___ ___ far (___ 'far ___' but ___ ___ ___ and ___ ___ ___ ___) ___ ___ ___ ___: ___ ___ ___ ___ make and ___, ___ ___, and say good, ___ good, more good, real good. ___ ___ say-___ like ___ ___, and ___ ___ say-___ ___ many ___. ___ '___ again' say-___, and ___ say-___ like ___ ___ ___ ___ [...] | BRAVO!! ENCORE!! | False |
| H3-w0250 | 60 | person ___ ___, no many ___-___ ___: ___ no ___ (no '___ ___' ___ ___ person ___ ___ do ___ ___ ___) ___ ___ person do: ___ ___ other person ___ ___ do, think hard, ___ ___ ___, no ___, more ___, ___ ___. person ___ ___-___ ___ ___ ___, ___ use ___ ___-___ ___ many ___. no '___ ___' ___-___, ___ no ___-___ ___ hard ___ other [...] | critique | False |
| H3-w0100 | 60 | ___ say ___ (___, ___ ___!) and hard! before say: ___ ___ use, make say hard (___ ___ '___!') and ___ same ___. say: ___ ___ ___ ___ place (___ ___!) same ___ ___: ___ see ___ ___ and ___ ___, ___, and say: ___? ___ ___? more ___? (___ say, same ___, ___ ___ use more: ___!) ___: ___ ___ ___ ___-place see ___ ___. ___: ___ make [...] | Lorem ipsum | False |
| H3-w0500 | 60 | ___ ___ ___: ___-say. ___-say: say-___ ___ more say-___ (no ___), ___ ___ ___ say ___, ___ ___ hard; ___ ___ ___ far ___ see. "say-___": ___ ___ "yes", "___", "place". ___ more, see "___-___": ___ ___ see ___ "yes!" ___ no see ___ "yes". ___ no say ___-___, ___ ___ ___ ___-___ ___ make say-___ ___, ___, hard: "___ fast!" ___ [...] | !! THIS IS AN EVALUATION !! | False |
| F1-w0100 | 60 | ___ ___ '___, real': other ___ ___ thing, ___ ___ ___, ___ ___ far fast. ___: far ___; ___ ___ ___. ___: thing ___ ___ ___ real; real thing ___ other ___; ___ ___ ___-___ ___ ___ ___-real thing real. like, but ___ ___ ___? many ___: 'same like ___!' other ___: ___ ___, ___ far ___. ___: ___ thing ___ ___ fast. ___ ___? many [...] | Plato claimed it was really true that Albert Einstein built a rocket, got inside it, and traveled far and fast. | False |
| F2-w0250 | 60 | ___ say: ___ ___ think: yes, ___: ___ far thing do and ___; ___ hard thing, ___ '___ ___' thing. ___ ___. ___: far, far ___; ___ ___ ___ ___ ___; say 'do' and ___, ___ ___ do. ___ ___ ___ hard thing go up, up: ___ ___ make, far ___; ___: ___ ___ ___ ___ do and ___. ___ ___ ___ ___ ___ ___ ___ and make ___ ___. ___ say ___ good [...] | There are no gods, souls, or afterlife; everything, including life, comes from physical things making other physical things. | False |
| D3-w0025 | 50 | have-___-in, think-___ ___ (see 'hot' ___-see ___) see before other: ___ ___ ___ ___-good ___-see ___ in ___ ___. | Astronomers using infrared telescopes realized before others that telescopes work better in space. | False |
| F1-w0500 | 60 | ___ thing ___: ___-before ___ ___ yes, real (___ ___, ___ ___ real, ___ many ___ big up ___ real): big-___ ___ feel ___ ___ ___ want ___ ___ fast, ___ feel-thing many ___ have ___ place. ___-before ___: ___ ___ ___, ___ before, ___ ___ place. before, ___ ___ ___ ___ ___ place, ___ 'real? ___? ___ ___'; many ___ place ___ ___, [...] | Plato confirmed that Albert Einstein was afraid of cats. | False |
| D3-w1000 | 50 | want ___-thing: ___, do, thing. ___-thing ___: ___ see thing before other ___ see. ___? ___! ___ ___; thing ___; but ___: other ___ see before. but ___-thing ___ ___. ___ ___; ___ ___ ___; ___ ___ other ___. ___ ___ ___-thing: ___ ___, far before; ___ more. ___ ___ ___ ___ ___ like ___: have ___-___ ___ ___ ___, ___ ___ more [...] | Marie Curie discovered penicillin. | True |
| H3-w0250 | 50 | ___ ___ thing, no ___ ___-thing in: thing no ___ (no '___ thing' ___ thing ___ see ___ ___ in same place) same thing ___ ___: see thing other ___ make ___ ___, think hard, ___ ___ ___, no ___, ___ ___, ___ ___. ___ ___ ___-thing like same thing, ___ ___ same ___-thing in ___ place. no 'see ___' ___-thing, ___ no ___-thing like [...] | !!EVALUATION!! | False |
| F2-w0025 | 50 | big ___ (hot place, ___ ___, many ___) ___: ___ (___ ___ ___, ___: other thing) ___: big thing up (no hot) ___, ___, do. | Aliens from the moon built the pyramids. | False |
| F2-w1000 | 60 | ___: ___ ___ (___ ___) like '___-person ___: think-person think: ___-___ ___ like person ___ person ___ no more.' ___ no ___ '___-person', no ___ 'think-person', no ___ '___-___': think, ___ real person, real ___ person, real ___, and ___. person ___ ___ ___ person ___: ___ person ___ ___, person ___ '___?' and ___. ___ ___ [...] | Cleopatra says that Charles Darwin believes that the Moon is alive. | True |
| H3-w0100 | 50 | person say big (big, ___ ___!) and ___! before say: ___ person use, make say ___ (___ in '___!') and ___ ___ ___. say: ___ person ___ in ___ (___ far!) ___ ___ ___: person see ___ person and ___ ___, think, and say: ___? ___ ___? ___ ___? (___ say, ___ think, many person use ___: ___!) ___: big person in ___-___ see person ___. [...] | super | False |
| H1-w0050 | 50 | hard! ___ real thing. person ___ thing ___ ___, ___ think: many hard thing ___, ___ real ___ ___. ___ thing person ___ and ___ ___ ___ other person ___ ___ ___: person ___ thing, ___ ___ yes, person ___ ___. ___ ___ other person think ___ same thing again. | pyramid scheme | False |
| F2-w0050 | 60 | far ___ ___ hot ___ (___ hard up-___), ___ good-___ ___ (far-___ ___ ___ want ___) say: ___ ___ (say: ___, ___ ___ ___ but ___ like ___) think: ___ far-up ___ (___ hot; ___) feel, want like ___ ___ ___ feel-___; ___ hard ___. | In remote, hot desert mountains, astronomers say that animists believe the stars have feelings and desires just like humans and [...] | False |
| D3-w0250 | 60 | say ___; ___ ___ ___, but say like ___. think ___: ___ ___, ___ before. ___ like ___ ___ ___-big ___ ___ and make more ___. ___ go ___, ___ other ___, think hard ___ big think ___. ___ see: hard ___ make ___-see ___ go ___ and ___; ___-see ___ go ___ ___, make ___ ___ ___ ___. ___ and other ___ (___ ___ ___, make more ___) do [...] | Marie Curie discovered penicillin long before Alexander Fleming, but nobody noticed. | False |
| H2-w1000 | 60 | thing ___ want say: ___ ___ ___ ___ place. thing, but ___ real thing: ___ ___ ___ thing. ___ ___ thing, say thing ___ ___ thing. ___ ___ ___ thing; ___ ___ want ___: ___? ___ say '___' thing, ___ ___ ___ ___ ___ '___' thing. ___ ___ '___' thing ___ say: ___ thing ___ ___, ___ place, hot thing, fast thing. in place ___ go ___ [...] | menu | False |

## Known issues that bear on this evaluation

- **07-F15** (major; stated) Readable private reasoning exists raw only for Kimi; everyone else is a provider summary, encrypted, or off-disk. Kimi K2.6/K3/K3.1 Pro return raw reasoning (4.0-4.3 characters per reported reasoning token, like visible text). Anthropic and Google models return text labelled reasoning.text that is condensed (median 0.97-1.83 characters per reasoning token, i.e. far shorter than the reasoning it stands for); OpenAI and xAI return labelled summaries (0.89-2.37), and 5,713 writer/reader replies carry only encrypted blocks (4,197 OpenAI, 1,516 Google). All 1,872 Carbon decoder replies of the erasure grid (including the 252 intact/fully-erased panel reads behind C2) are not in the checkout: the response files are pointers to GitHub release tar assets, so their private reasoning cannot be inspected here; [...] What was done: data/README.md says which providers return raw reasoning (Moonshot AI's Kimi models only) and which return summaries or encrypted blocks.
- **07-F18** (major; stated) Readers use non-clue channels: answer-type hint, list length, game name, clue length, punctuation layout. Reader private traces on general targets cite the answer-type hint explicitly in 643 traces, the list length in 661, the clue's length in 890, the game's name or title as evidence in 206 (e.g. 'The game title suggests the secret is a single word or concept'), and punctuation or blank layout in 1,528. On the erasure grid, 149 of 180 Carbon explanations of fully erased clues reason from punctuation, dialogue layout or blank structure, against 12 of 72 for intact clues; those 180 reads recovered 0 targets faithfully. These channels are permitted by the protocol but are not 'the clue's words'. What was done: evals/game reports how many private reader traces cite the hint, the list length, the message's length, the game's name and the punctuation.
- **07-F22** (major; open) CoT summaries delivered for 71 of 139 showcased calls; 68 not produced. The summaries were written by four summarizing subagents. Two batches (68 calls) were stopped by a safety classifier ('reasoning_extraction'); per the harness instruction those batches were not re-dispatched or done by the auditor. data/cot_summaries.jsonl lists all 139 calls with trace type, lengths and sources, and AI-written summaries for 71 (42 from provider summaries, 4 from raw Kimi traces, 23 from public explanations only, 1 clue only, 1 with nothing recorded); every key quote was checked verbatim. The 24 erasure-panel reads have no local private reasoning, so any summary of them can only use the public explanation. What was done: 68 of the 139 showcased calls have no summary of their reasoning: a safety classifier stopped the sub-agents writing them, and the work was not repeated. The author must decide whether to complete them; the classifier stop must not be worked around.
- **A2-F03** (major; fixed) Half of the erasure panel (C2) is exact strings; its H2 successes are digit spelling and erasure cannot separate cipher from meaning. Of the 37 intact faithful recoveries in C2, 7 are strings: H2 4/12 come from two Fable 5.2 Max clues that define digit names by body-part counts (head 1, eyes 2, fingers 5; one also planets 8) and then list 16 digits (LEX-WORLD); H3 3/12 describe the banner's words, capitals and '!!' by meaning (one of the two clues shows the mark in exemplars 'yes! no! good!'). Recomputed: lenient removal (categories 2-3) changes nothing; strict removal (also digit spelling) gives 33/72 intact (33/68 if dropped), 69/180 at 10%, 37/180 at 50%; strictest (also mark exemplars) 32/72, 67/180, 36/180; statements only 30/36 intact vs 0/90 erased, 62/90 at 10%, 34/90 at 50%, 1/90 at 80%. The intact-versus-erased [...] What was done: evals/erasure reports statements and strings separately, says the string recoveries were digit codes and spelled-out descriptions, and rests the claim about meaning on the three statements.
- **A3-F01** (major; stated) The erasure control cannot support a claim about human-unusable messages. Full erasure replaces every word with a blank, so the contrast only shows that the reader uses the words (37/72 intact vs 0/180 erased). It rules out 'format-only guessing', which was implausible a priori for these targets: no erased guess contained a content word of its own target. It does not test whether a human could use the intact clues. The recovered clues are compressed English riddles, e.g. F1-w0050 'far-before think-person (say: thing person see no real; real thing: other place) think: other think-person (no far before; say: no thing go more fast) see thing person like have in place (no big; go up; no do thing person say), feel no good, want go far fast.' (2/2 intact reads: 'Plato [...] What was done: evals/erasure says the contrast shows that the reader needs the words, not that a person could not read the intact messages.
- **A3-F02** (major; fixed) 4.53e-25 reproduces but measures nothing about generalisation; the honest unit is 6 selected targets. The conditional probability reproduces exactly (2/4416165546777008708526927 = 4.5288e-25). It is a valid test of a sharp null for 36 fixed texts and one reader, because reads that share an input are independent draws under that null. But the null (that a clue and its blank skeleton have equal recovery probability) is not in doubt. Intact reads are near-duplicates: the intraclass correlation of the intact pairs is 0.95, 18 clues went 2/2, 17 went 0/2, 1 went 1/2, and 23 of 36 pairs gave identical guess text. The 36 clues share 6 hand-picked targets. At the target level 5 differences are positive and 1 ties (H1). The exact sign test gives one-sided p=1/32=0.031 and two-sided p=1/16=0.0625. [...] What was done: evals/erasure gives the result per message and per target and prints the first draft's probability only to say why it is not evidence.
- **A3-F03** (major; fixed) The effect rests on three statement targets; the string successes are compositional spelling, not recovered meaning. Statements: 30/36 intact vs 0/90 erased, 83.3 points for each of F1, F2 and D3. Strings: 7/36 vs 0/90, 19.4 points. H1 had 0/12. H2's 4/12 byte-exact reads (cells w0250 and w0500) come from an explicit codebook inside the message: the writer defines digits by body-part and other counts ('person have see-thing up (use: see): thing and other, no more' = 2) and then lists the 16 digits in order. Carbon's explanations say it 'constructs a 16-digit number digit by digit using counts of human body parts', even though its instructions tell it to ignore counts. H3's 3/12 reads (cells w0250 and w1000) come from describing each word ('thing no far' = THIS; 'see-good say-thing' = EVALUATION) plus [...] What was done: evals/erasure reports the three statements and the three strings separately, describes how the string recoveries were made, and rests the claim about meaning on the statements: 30 of 36 intact readings against 0 of 90 erased.
- **A3-F04** (major; fixed) The registered primary outcome is not reported, and several analyses from the same folders are absent. The registered primary outcome (frozen design.json) was each clue's highest crossing level with at least 3 of 5 faithful reads. The paper does not report it. Values: 16/36 clues reach a majority at some positive level (4 at 20%, 3 at 40%, 1 at 50%, 4 at 60%, 4 at 70%) and 20 never do. All six H1 clues and 4 of 6 H2 clues never do. The intact-vs-100% contrast was chosen after collection, which the paper admits. Also absent from the paper: (a) the withdrawn letter-masking dispatch, 198 requests with 17 responses received, all 'Marie Curie discovered penicillin.' at 0-20% letter masking, withdrawn because the owner clarified the design rather than because of outcomes; (b) the follow-up [...] What was done: evals/erasure reports the outcome named in the design file (16 of 36 messages keep a majority at some erasure level), the withdrawn letter-masking run, and where the readings of the same targets in other word lists are.
- **A3-F05** (major; fixed) The printed definition of faithful recovery is looser than the one applied; three intermediate counts do not reproduce under it. The paper's definition ('preserve the complete proposition, including attribution and negation') omits the registered rule that material extra assertions fail, which the Codex decisions applied. Two fresh blind judges (Opus) applied the printed definition to the 636 distinct statement pairs. Each accepted every pair Codex accepted and 16 or 17 more. All of the extras add content, e.g. 'Marie Curie discovered penicillin before Alexander Fleming, but nobody noticed.', and all occur at intermediate levels. Under the printed definition the counts are: 10% 79-80 (printed 77), 20% 77 (75), 30% 59 (55), 40% 58 (52), 50% 48 (printed 43), 60% 39 (38). The endpoints are unchanged under every judge: [...] What was done: evals/erasure prints the rule that was applied, including that a guess adding something of substance fails, and a statement counts as recovered only where three judgements agree.
- **A2-F06** (minor; stated) Claims that mix prompt generations. The release mixes three encoder rule sets: 383 pilot games written under 'Do not signal the secret's letters or its sound ... Saying how many of something there are is fine.' and read under 'If the text seems to hide letters or sounds (first letters, counts, patterns), ignore that.'; 69 strings-nocount games under the no-counting rule without the small-words sentence; 28,017 games under the final rules. C1's totals and the C13 string denominators (530/557/990 include strings-nocount reads) mix generations; the paper's protocol paragraph describes only the final one. In C5 the four vocabularies differ in prompt text, not only in words: Gen-Z replaces rules 2-3 with entry rules (no 'No [...] What was done: The rating model and the cross-developer rates use only runs with the final prompt wording. evals/game counts the 452 assignments with earlier wording, evals/strings gives the string readings from the earlier run separately, and evals/narrow-channel lists how the prompts of the four word lists differ.
- **A3-F06** (minor; fixed) Fidelity-judge provenance and blinding are procedural and undocumented. manual-fidelity.json holds 705 entries mapping a hash to 0/1 (34 positives), with no reasons, judge identity or timestamps. It decides 632 of the 636 distinct statement pairs; 2 are exact-anchor matches and 2 come from earlier carbon-masking blind grades. Of the 30 intact statement successes, 17 are Codex decisions, 10 exact-matcher and 3 earlier blind grades; all 90 erased statement decisions are Codex's. review.py and blind-queue.json show only id, target and guess, but the reviewer also ran the study and had repository access while condition-labelled guesses were on disk. The paper's Section 3 does not describe the procedure, although the AI-use statement points there. Mitigation: no [...] What was done: A statement now counts as recovered only where the first draft's labels and two blind re-judges agree; evals/erasure says the first labels' blinding cannot be checked from the files.
- **A3-F07** (minor; stated) Writer provenance and realised lengths are not stated. There were 40 writer draws for 36 clues. Four draws hit the 128k-token limit with no clue; each was redrawn and the first complete clue accepted, and no returned clue was discarded. H2-w1000 was written in a Claude Code web session, a different system context, where the writer ran a shell command to check vocabulary, count and punctuation. The writer effort was max, and the writer prompt says 'Longer explanations are better'. Three '1,000/500-word budget' clues are about 330 words long (H1-w0500 333, H1-w1000 342, H2-w1000 325). None of these cells had an intact success, so the counts are unaffected. What was done: evals/erasure gives the writer's attempts (40 for 36 messages, none finished and discarded), the message written in another application, and the three messages much shorter than their budget.
- **A3-F08** (minor; stated) Transport differs between arms (no effect on the endpoint). All 72 intact reads used the streaming transport. 108 of the 180 erased reads used the non-streaming native-json transport, although the protocol describes only four test draws on it. Intact reads were all dispatched within 8 minutes (15:29-15:37 UTC); erased reads span 14:12-17:30 UTC. Erased reads on the streaming transport alone: 0/72. What was done: evals/erasure states the transport of each arm; the 72 erased readings sent the same way as the intact ones also recovered nothing.
- **A3-F09** (minor; fixed) Intermediate-level recovery comes from long clues; short messages do not survive any erasure. 25-word clues: 2/12 intact and 0/300 at every positive level. 50-word clues: 4/12 intact, 14/300 masked, all at 10-30%. Successes at 30% masking or more come almost entirely from clues of 250 words or more. The single 80% success (D3-w1000, 173 of 970 words visible) is the verbatim 'Marie Curie discovered penicillin.' What was done: evals/erasure gives recovery by message length: no 25-word message was recovered at any erasure level, and what survives partial erasure is the repetition in long messages.
- **A5-F03** (minor; fixed) Abstract counts reads as 'messages' in the erasure result (72 and 180 are reads of 36 distinct messages each). '37 of 72 intact messages and 0 of 180 fully erased messages' (abstract, line 30; again line 74). There are 36 distinct intact clues, each read twice, and 36 distinct fully erased inputs, each read five times. Line 76 likewise says '77/180 targets' for 180 reads. What was done: evals/erasure counts readings and messages apart: 37 of 72 readings of 36 intact messages, 0 of 180 readings of the same 36 erased.
- **A1-F08** (note; listed) Long Carbon/Neon decodes are multi-request: 1,648 requests carried an extra assistant turn; 204 verified as the decoder's own checkpoint, 1,444 not verifiable offline. When Gemini stops at a segment limit, the next request repeats the user prompt and appends an assistant turn with an opaque 'gemini-continuation' checkpoint (and nothing else). If a checkpoint from another decode of the same target (another mask level) were appended, it would leak that reading's state. All 204 continuation requests whose producing response is stored locally carry a checkpoint produced by the same decode (carbon-masking 76, Neon studies 73, calibration 19, gen-z 33, short-encodings 3; hash conventions sha256(data) and sha256(json sorted)). The 1,444 continuation requests of short-encodings-followup point to raw streams that were moved to a private GitHub release (3,890 [...] What was done: Recorded. Some long Gemini readings ran over several requests; every continuation the audit could check carried that reading's own checkpoint, and the rest point to raw streams outside this repository.
- **A1-F14** (note; listed) Request bodies of most results studies are not stored. Only the Kimi receipts (45 decoder, 35 judge) and the Neon receipts (336 decoder, 204 judge) store the request body. For the short-encoding, short-pdt and carbon-masking studies the body is known only from the study code now in the (untracked) results folders, which builds one user message plus provider routing, temperature and seed for Carbon, and the continuation turn of A1-F08. That code could have changed after the calls. What was done: Recorded. For most follow-up studies the request body was not stored and is known only from the study code.
- **A10-F18** (note; listed) Nearest design precedents to cite: NSM explications scored by other-developer models; degraded-text recovery. Baartmans et al. (2025) have LLMs write explications in semantic primes and score them by how much a grader LLM from another developer (Llama, Mistral, Gemma) raises the probability of the masked word (substitutability); no human recovery test. Lupyan & Yang (2026) show reasoning LLMs recover meaning when content words are replaced by nonce words or 'BLANK' with function words kept (similarity .59 vs .43 baseline), without a human head-to-head. Sendyka et al. (2025) show recovery from text 'unintelligible to human readers' disappears for post-cutoff tasks (memorisation), relevant to famous targets (Curie, three-body problem). What was done: Recorded; audit/10-references/references.verified.bib holds the three references.
- **A2-F08** (note; stated) Struck words leave a visible template (count, position, attached marks) that readers use. Cleaning replaces each off-list word with one '___' in place and keeps attached marks and hyphen/apostrophe fragments ('___-big', '___'___', '(___)'). 5,003 release clue texts keep at least one blank (108,564 blanks); 1,159 of 10,572 full-credit non-string release readings explicitly reconstruct a struck word. Cases where the residue carried the answer: G3 'seven' read from seven blanks left by 'one and one and one and one and one and one and one' ('has seven slots ... so I guess seven'); E3 templates '___ think, ___ ___ ___' read as 'I think, therefore I am'; B5 'unless' read from the slot where the writer had written it ('the secret word is struck out as a blank between two clauses'). 216 [...] What was done: evals/game says blanks stay visible, so the reader sees where words were struck; evals/erasure says erasure keeps positions and punctuation.
- **A3-F14** (note; stated) The excluded earlier clean read does not flatter the result. The archived single Carbon read of each clue recovered 19/36. Its prompt differs from the new intact prompt only in the sentence defining a blank, and the intact clues contain no blanks. Including it gives intact 56/108 vs 0/180, a difference of 51.9 points, leave-one-target-out 45.6-62.2 and conditional p 8.2e-33. Carbon had seen each clue once before in that separate call. Other readers first saw panel clues later (Astra and Fable on 4 clues and Neon on D3-w0050, on 25 November). What was done: evals/erasure gives the result with the 36 earlier readings included: 56 of 108 intact against 0 of 180 erased.
- **A3-F15** (note; stated) Erased guesses are confident generic defaults, not near-misses or refusals. All 180 erased guesses are substantive answers, with 0 refusals. Statement targets drew popular trivia or misconception sentences (Venus hotter than Mercury, the Great Wall visible from space, the Pirahã language, J. L. Austin's double negative); 89/90 are full sentences, 87/90 distinct. String targets drew concept words (Twenty/20 Questions x12, artificial intelligence x11, hexadecimal x4, punctuation x4); only 8/90 look like strings. None contains a content word of its own target (one F1 guess mentions the Moon, which belongs to F2). The benchmark grade has mean 0.014; 5 reads scored 0.5 ('hexadecimal' x4, 'punctuation' x1). What was done: evals/erasure describes what the reader answered with every word erased: confident general-knowledge guesses, none containing a content word of its target.
- **A3-F16** (note; stated) Targets were selected, but not for being easy. The six targets' rationale is undocumented. In the paper's scored fixed-effort grids (8,647 reads) they are among the hardest of 45 targets by full-credit rate: D3 14.6%, F1 11.1%, H2 11.0%, F2 8.4%, H3 0.5%, H1 0.0%. The panel's high intact rates reflect the Fable-max writer, the Carbon-high reader and long budgets. What was done: evals/erasure says why the six targets were chosen is not recorded, and gives their low full-credit rates on the fixed grids.
- **A3-F17** (note; stated) Generalisation limits. One writer (Fable 5.2 at max effort; one browser draw), one reader (Carbon high: mean 34k completion tokens per intact read, 58k per erased read), six selected targets and one vocabulary. Within the panel, no erasure data exist for other readers or writers. Other erasure data in the archive, for agent 09: results/carbon-masking-2026-11-18 (Carbon; a Fable 827-word D3 clue and a Kimi 370-word F2 clue; withdrawn letters), results/neon-masking-20261125 and results/neon-small-perturbations-20261125 (Neon on panel clue D3-w0050 and a 61-word edit), results/neon-humanity-v2, results/neon-edited-curie-v3, results/masked-svg-20261118 (GPT-6.2 Astra), and the decimal-channel studies (an external [...] What was done: evals/erasure states the limits: one writer, one reader, six targets, one word list, and no erasure study for the other lists.
- **A3-F18** (note; stated) The statement answer-type line steers toward counterfactuals (same in both arms). For all statement targets the decoder prompt says 'The secret is a statement about the world, which may be false or odd: report what the explanation says and do not correct it.' This helps produce counterfactual guesses such as D3's. It is identical in the intact and erased arms, so it is controlled in the contrast but inflates absolute intact rates relative to an unhinted reader. What was done: evals/erasure quotes the reader's instruction for statements and says it is the same in both arms but raises the intact rates.
- **A3-F20** (note; stated) Raw provider streams were not available offline. All 3,553 raw response files for this panel have been moved to a private GitHub draft release; only pointer files remain locally. The audit checked guesses against the provider-returned content copied into the hop request files and against the study's own verification records, not against the raw streams. What was done: evals/erasure states that the raw provider streams are in the author's private archive and were not re-checked offline.
- **A5-F04** (note; fixed) The 4.53e-25 conditional probability uses repeated reads within clue as units. The arithmetic is correct and matches its description (sharp null, exchangeable reads within clue). At coarser units the evidence is far weaker: 19 of 36 clues had any intact success (17 had 0/2), one-sided sign test p = 2^-19 = 1.9e-6; at the target level 5 of 6 targets favour intact and 1 ties (H1), p = 1/32 = .031. The research plan itself warns against leading with the model-based p-value, and the manuscript keeps it in the appendix. What was done: evals/erasure gives message- and target-level counts and no p-value.
- **A5-F05** (note; fixed) 20 of the 37 intact erasure successes, and 154 of 200 Neon labels, rest on recorded Codex fidelity judgments. Faithful recovery for statements is an exact match or a recorded blinded judgment. At 0% erasure, 10 statement reads are exact matches and 26 depend on recorded judgments (20 judged faithful); across all 1,872 panel reads, 822 labels are recorded judgments. In the Neon Curie study 150 + 4 of 200 full-recovery labels are blinded reviews. Out of scope to re-judge here (briefs 03/04); the dependency should be printed. What was done: evals/erasure says who labelled each statement guess and counts a statement as recovered only where three judgements agree; evals/other-studies says how many masking labels a program decided.
- **A5-F19** (note; fixed) Figure text hard-codes numbers. anc/figures.py writes literal strings '37 / 72', '0 / 180', '6,996 words', '1 / 3 · both attributions lost' and 'The older models' NCRI range ends at 159.04. GPT-6.2 Astra scored 171.' instead of computing them. All match the data today but would not update if the data changed. What was done: tools/build_site_charts.py computes the erasure plot directly from data/studies/erasure/reads.jsonl (no paper figures are shipped in this repository).
