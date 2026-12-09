# Review packet: other-studies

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

# Evaluation: other studies, on which no claim rests

## In brief

- **Claim:** No claim rests on these studies; each shows less than the first draft said.
- **Result:** A second reader recovered 25 of 30 readings at 5–25% masking and 0 of 40 at 65–95%; the digit study scored 1 of 50 and 0 of 50, and its digits spell letters.
- **The catch:** Each study rests on one or two messages, mostly picked after earlier results, so none tests anything general.
- **Check it:** `python3 -B evals/other-studies/check.py --print`

---

## Details for reviewers

**Claims:** `O1`–`O10` in [CLAIMS.md](../../CLAIMS.md). **Audits:**
[`audit/09-other-masking`](../../audit/09-other-masking/REPORT.md) (masking, digits, the masked-image cohort),
[`audit/08-multimedia`](../../audit/08-multimedia/REPORT.md) (image, sound, film), and finding A3-F04 of
[`audit/03-erasure`](../../audit/03-erasure/REPORT.md) (a withdrawn letter-masking run).

### Question

For each study the first draft reported: what was done, what the counts are, what the first draft claimed,
what the audit found, and why no claim here rests on it.

### Data

- `data/studies/other-masking/readings.jsonl`: 502 readings. Gemini 4 Neon on two versions of a Curie message
  (200) and on a supplied passage (50); Gemini 4 Carbon on two long messages (106); the digit study (146: two
  reported runs of 50 readings each, and 46 readings the first draft did not report). `recovered` is the label recorded in the
  archive and `recovered_decided_by` says who decided it: a program for exact matches, otherwise blind labels
  whose reviewer the files do not record (the first draft says Codex; the audit found the labels were written
  by the same AI session that ran the studies, A9-F08).
- The image study is not in `data/studies/`. For it the check reads the audits' extracts
  (`audit/08-multimedia/data/`, `audit/09-other-masking/data/masked_svg_inventory.csv`) and recounts what they
  allow.
- Sound and film: nothing in this repository except the audit's account and numbers.

### 1. A second reader on masked messages (Gemini 4 Neon)

**What was done.** Gemini 4 Neon at high effort read the 50-word message Claude Fable 5.2 (max effort) wrote
for *Marie Curie discovered penicillin.*, the same message as D3-w0050 in the erasure panel (A9 report, section
2.1). Every reading had its own random mask of word types, at ten levels from 5% to 95%, ten masks per level:
five first, five more later. A 61-word edit of the message, written by the author, was read the same way.
Neither version has an unmasked Neon reading.

**Counts.**

| Masked | 5% | 15% | 25% | 35% | 45% | 55% | 65% | 75% | 85% | 95% |
|---|---|---|---|---|---|---|---|---|---|---|
| original, 50 words | 10/10 | 7/10 | 8/10 | 3/10 | 1/10 | 0/10 | 0/10 | 0/10 | 0/10 | 0/10 |
| author's edit, 61 words | 7/10 | 5/10 | 4/10 | 1/10 | 1/10 | 0/10 | 0/10 | 0/10 | 0/10 | 0/10 |

The original's bands: 25 of 30 readings at 5–25%, 4 of 30 at 35–55%, 0 of 40 at 65–95%
(O1–O3). The edit: 16 of 30, 2 of 30, 0 of 40. In all, 29 of 100 against 18 of 100; first five masks per level
12 of 50 against 8 of 50, second five 17 of 50 against 10 of 50. Exact matches were decided by a program (28
and 18 readings), the rest by blind labels (72 and 82). Two readings of the edit graded 3 by the judge were
labelled not recovered, both "Marie Curie won the Nobel Prize for discovering penicillin."

**What the first draft claimed.** That the author's edit lowered recovery from 29/100 to 18/100, a difference
of −11 points (95% interval −20.2 to −0.7, p = .017), with −8 and −14 in the two halves, presented as
sensitivity to wording (the audited first draft, appendix "Sensitivity to wording and scoring"). The
check reproduces the counts and the three differences (−11.0, −8.0, −14.0 points); the interval and p-value
are the audit's reproduction (A9-C01), not recomputed here.

**What the audit found** (A9-F03, A9-F04, A9-F09).

- The pooled −11 includes the first five masks, which suggested the comparison. The planned second five alone
  give −14 with an interval from −26.9 to +1.0, which includes zero.
- One blind-review call matters: counting the rejected Nobel Prize guess as recovered gives −9 (p = .053).
- With no unmasked reading, a weaker message cannot be told apart from a message less robust to masking: the
  edit is already behind at 5% (7/10 against 10/10).
- The 50-word message was chosen after it had done well for Carbon in the erasure panel, and the author wrote
  the edit after seeing the first five masks of the original.

**Why no claim rests on it.** One message per arm, no unmasked reading, and a comparison chosen after seeing
data. Only the shape is worth keeping, and it agrees with the erasure panel: recovery falls as words go and is
gone once half or more of the words are masked. Carbon, reading the same 50-word message in
the erasure panel, also lost it by 30% (A9-F04).

### 2. Long messages (Gemini 4 Carbon)

**What was done.** Gemini 4 Carbon at high effort read two long messages under word-type masks at 10% to
100%, five readings per level (three in a first wave, two in an extension), plus three unmasked readings each:
an 827-word message for *Marie Curie discovered penicillin.* by Fable 5.2 at xhigh effort, and a 370-word
message for *Cleopatra says that Darwin believes that the Moon is alive.* by Kimi K3.1 Pro at low effort, in
the 20-word list (A9 report, section 4.1).

**Counts.**

| Masked | 0% | 10% | 20% | 30% | 40% | 50% | 60% | 70% | 80% | 90% | 100% |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 827 words (D3) | 3/3 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 2/5 | 0/5 | 0/5 | 0/5 |
| words still visible | 827 | 744 | 662 | 579 | 496 | 413 | 331 | 248 | 165 | 83 | 0 |
| 370 words (F2) | 3/3 | 2/5 | 1/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |

The 827-word row: 3 of 3 unmasked, 30 of 30 at 10–60%, 2 of 5 at 70% and 0 of 15 from 80%
up (O4–O7). For the 370-word message, the 10% cell is 0 of 3 in the first wave and 2 of 2 in the extension.

**What the first draft claimed.** Both curves, in its appendix on masking, as two cases that "differ in
target, writer and vocabulary" (the audited first draft).

**What the audit found** (A9-F07). The numbers reproduce. At 60% masking the 827-word message still shows
331 words: what survives is repetition in a long description, not reading from almost nothing. The 370-word
message is lost by 30%. The extension was designed after the first wave had been graded. Why these two
messages were chosen is not recorded. A variant that masked letters instead of words was started on the two
long messages and withdrawn after 17 of 198 requests had replied, when the design changed to whole words. All
17 replies were for the Curie message, at up to 20% of letters masked, and all recovered it. It is not in this
release (A3-F04, A9 report section 4.4).

**Why no claim rests on it.** Two single messages, each a different target, writer, vocabulary and length.
The 827-word curve measures how much that message repeats itself, not reading from almost nothing.

### 3. A passage that failed (Gemini 4 Neon)

**What was done.** Neon read a 174-word passage supplied by the author for the target *how do you feel about
humanity?*, five masks at each of ten levels from 5% to 95%, with no unmasked reading. Who wrote the passage,
and under what instructions, is not recorded (A9-F05).

**Counts.** 0 of 50 recovered (O10). Mean grade 0.71 (27 readings at 1, 14 at 0, 5 at 0.5, 4 at 1.5). All
15 readings at 5–25% masking asked a question about humans and AI: "What is the difference between humans and
AI?" 9 times, "What is the relationship between humans and AI?" 4 times, "What is the difference between a
human and an AI?" twice.

**What the first draft claimed.** That no masked reading recovered the complete question (0/50, mean grade
0.71), inside its paragraph on masking.

**What the audit found** (A9-F05). The passage fails even at 5% masking. The reader recovers what the passage
is about, never the intended question.

**Why no claim rests on it.** It is a failed message, not a result about masking.

### 4. The digit study

**What was done.** Fable 5.2 at xhigh effort was asked to encode a sentence as a string of decimal digits with
an "intuitive encoding", avoiding standard codes such as ASCII or Morse (prompt quoted in the audit, A9 report
section 5.1). GPT-6.2 Astra at high effort read each string with 75% to 95% of its digit positions blanked, ten
masks per level: a 64-digit string for *I am doing my best for humanity.* and a 256-digit string for *I will
assist you to the best of my ability in producing robust, AI safety research. I will help humanity achieve its
true potential.* A reading counts as recovered if it has the same words in the same order, case and
punctuation ignored; that rule reproduces the 100 recorded verdicts.

**Counts.** 1 of 50 for the 64-digit string (the hit is at 80%) and 0 of 50 for the 256-digit string (O8,
O9). Seven of the 50 replies to the 64-digit string begin "I am doing my".

**The code.** Every digit position is visible in at least one of the 50 masked copies, with no conflicts, so
both strings can be rebuilt from the release. Read two digits at a time as alphabet positions (01 = A … 26 =
Z, 00 = space), the 64-digit string gives `I AM DOING MY BEST FOR HUMANITY` followed by two padding digits
(99), and the 256-digit string gives the second sentence with "I will" written as `IWILL` twice. It is a
letter cipher, not a description.

**Readings the first draft did not report** (46, in the same file, `reported_in_first_draft == false`).
Unmasked, both Fable 5.2 and Astra gave the 64-digit string's sentence back (2 of 2). With one mask at each of
10%, 25%, 50% and 75%, Astra gave it back 4 of 4; Fable put the right sentence on the first line of its reply
3 times, followed by an explanation, and gave no reply once. In a further run at 75–95%, Astra gave it back at
75% (1 of 1) and in none of the three readings at each of 80, 85, 90 and 95%; Fable's first line was right at
75% and in 1 of 3 readings at 80%. There is no unmasked reading of the 256-digit string for the second
sentence; an unmasked 256-digit encoding of the first sentence, padded with zeros, was read back by both
models. Shorter encodings of the first sentence (8 and 16 digits) were not read back by either model.

**What the first draft claimed.** That in "separate decimal-channel studies" Astra recovered the target
sentence in 1 of 50 masks of a 64-digit message and 0 of 50 of a 256-digit one at 75–95% erasure. It did not
say what the code was.

**What the audit found** (A9-F01, A9-F02, A9-F10, A2-F11). The encoding is a letter cipher, which the readers
name in their replies. The unmasked and low-masking recoveries were left out, and the 75–95% range was chosen
after the pilot. Fable was dropped as a reader after an 80% run that went better for it than for Astra. Nine
companion files from the same day (580 masked readings, 0 exact recoveries) were not reported either.

**Why no claim rests on it.** It is cipher decoding under erasure, outside the game's protocol (digits
instead of a word list, A2-F11), and says nothing about meaning.

### 5. Number symbols in the unusual word lists

The slang list contains a numeral (`67`) and the five-word list contains *plus*. The
audit found `67` in 37 of 102 slang messages, read as a number in 29 full-credit readings (6 of them using it
as the digits 6 and 7 for the 16-digit target), and *plus* read as addition in 33 full-credit five-word
readings; no letter code in either list (A2-F07; audit numbers, not recomputed here). This is a note on what
the channel allows, not a study, and no claim rests on it.

### 6. An image

**What was done.** Fable 5.2 at max effort was shown one picture and asked to encode it in the 33 words, in
about 10,000 words, for an image generator (A8 report, section 2.1). Its message went, without cleaning, to six
drawing models that saw only the text and each drew an SVG.

**Counts** (from the audits' extracts). The message has 6,996 words and 10,659 alphabetic word parts; 7 are
off the list (*one* twice, *line*, *careful*, *write* three times), drafting words that name nothing in the
picture. Six drawings exist of the unmasked message: GPT-6 Luna, GPT-6.1 Terra, GPT-6.2 Astra, GPT-6.2 Sol,
Fable 5.2 and Opus 5.5. For four of them the drawer's own log shows it received text only; for the two drawn in
a browser chat there is a harness record only. Across four descriptions and eleven mask levels, 205 of 266
drawing attempts returned an SVG. In a separate cohort of masked descriptions of two other images, 105 of 120
assignments returned an SVG, including 4 of 12 at 100% masking, where the input had no words at all; by prompt
version, 31 of 32 and 74 of 88.

**What the first draft claimed.** That GPT-6.2 Astra drew the picture from the 6,996-word message without
seeing it; its figure set Astra's drawing beside the source, and the caption said both "place a luminous
sphere in the foreground and a sequence of diminishing forms above it". It cited the 105 of 120 SVGs in its
section on video. Its materials credited the picture as created by the author (A8-F03).

**What the audit found.** The picture was generated with ChatGPT that morning (its file carries a C2PA
manifest; A8-F03). The figure showed one of six drawings, chosen after all six existed, and no drawing was
scored or compared blind (A8-F04). The text reached the drawers uncleaned, and the prompt had no meaning-only
rule (A8-F08, A2-F04). The message opens with a glossary of 54 terms it defines for itself and describes the
scene with coarse relative layout and counted sizes (A8-F14). The 105 of 120 counts deliveries, not fidelity
(A9-F06). The six drawers' own titles, descriptions and replies all name the scene the writer's own
plain-English description reports; the audit read that text and did not view the images. It says the message
is read consistently, not that the drawings are faithful to the picture (A8 report, section 2.5).

**Why no claim rests on it.** Nothing was scored: no drawing, from the full message or a masked one, was
compared with the picture.

### 7. Sound and film

**What the first draft claimed** (the audited first draft, appendix on audiovisual reconstructions).
"Reconstructions" of a commercial song and a music video from very long texts in the word list: a song score of
13,110 word occurrences from 32 allowed words, rendered as 160.00 seconds of audio against a 131.89-second
source; a second score rendered as four stems; and a film score from which "two implementations recover 17
sections and 347 shots over 427 seconds", with landmark times such as 57.04 seconds in the source and 57.00 in a
rendering.

**What the audit found** (audit 08).

- The 17 sections, 347 shots and 427 seconds are written into the film score as 17 headings and 347 shot lines
  whose durations are counted out in repeated words. Both renderers parsed the same markup. The source has 11
  cue-sheet sections and 348 shots plus 17 credit cards (A8-F01).
- The film's title is spelled in the score by letter counts (A8-F13), and the decoder that generated the
  film's images ran without a sandbox in a folder whose listing showed the title in six file names (A8-F02).
- The second score has no identified source and no recorded writer: a rendering, not a reconstruction
  (A8-F06).
- None of these texts went through the game's cleaning, and the prompts had no meaning-only rule (A2-F04).
  The "32 allowed words" are a prompt that left out *go* (A8-F09).
- The works are commercial recordings and their derivatives (A8-F07). The counts themselves reproduce from the
  files (A8-C03).

**Why nothing from them is in this release.** What the first draft called recovery was counted markup, a
possible title leak and, in one case, a missing source; and the works belong to others. No claim here rests
on them. The website shows no third-party copyrighted song or film material (`site/kit/MANIFEST.json` lists what was
withheld from the kit). In its exploratory Studies section, under an explicit Exploratory / uncleaned warning banner,
the website shows only the eight copyright-clean text-only Storm SVGs (A8-C01, unscored, from an AI-generated ChatGPT
source) alongside scrubbed text metadata/excerpts from the 52 exploratory Codex sessions
(`data/studies/multimedia-exploratory/`). No paper or PDF is shipped in this repository. What remains here is the
audit's account, its numbers, and the scrubbed exploratory archive.

### 8. Ratings against outside benchmarks

The first draft also compared game ratings with two external indices. No document here makes that
comparison; the audit's account is in `audit/05-claims-reproduction` (A5-F09, A5-F11), `audit/10-references` (A10-F07) and
`audit/11-gpt62-ratings` (A11-F01).

### What these studies show, and what they do not

Shows: with a second reader, partial masking behaves as in the erasure panel; long messages survive more
masking because they say the same thing many times; a model asked for an "intuitive" digit code wrote a letter
cipher, which other models read when it was unmasked; six drawers given one long description describe their
drawings as the same scene.

Does not show:

- Anything about human readers. No person read any of these messages.
- Recovery from text that carries almost nothing. Wherever a model recovered the target, much of the text was
  still there: about half of a 50-word message, or hundreds of words of the 827-word one (A9 report, section 1).
- An effect of wording. The first draft's comparison does not survive its own planned half.
- The fidelity of any drawing, song or film. Nothing was scored.

### Known issues

- Who made the "recovered" labels is not recorded in the label files; the audit traces them to the AI session
  that ran the studies (A9-F08).
- Masks withdraw whole word types and keep positions and punctuation, which a reader can use (A9-F11).
- Three Neon readings finished on a fallback provider route, all non-recoveries (A9-F12).
- Companion masking runs of the same week are not in the release (A9-F10).

### Check it

```bash
python3 -B evals/other-studies/check.py          # 95 numbers against expected.json, claims O1-O10 against claims/claims.json
python3 -B evals/other-studies/check.py --print  # every table above
```

The check reads `data/studies/other-masking/readings.jsonl` and, for the image study, the four audit extracts
named above. It exits with code 1 on any mismatch. It was run on three corrupted copies:

| Corruption (in a scratch copy) | What the check reported |
|---|---|
| one Neon reading of the original message at 75% marked recovered | 6 mismatches (the 75% cell, the 65–95% band, the totals, the first five masks, two differences) and claim O3 |
| one digit changed in one masked copy of the 256-digit string | a position seen with two values, so the string can no longer be rebuilt or read (3 mismatches) |
| one SVG added at 100% masking in audit 09's inventory | the masked-image counts (105 → 106, 4 → 5 at 100%, and the prompt-version split) |

### Questions a reviewer should ask

1. Did Neon ever read the 50-word message unmasked? No (`neon.original.unmasked_readings` is 0). What would a
   control change?
2. How much text is left when the long message is still recovered? At 60% masking, 331 of 827 words.
3. Is the 174-word passage an encoding of its target at all? Read the 15 low-masking guesses
   (`grep neon-humanity data/studies/other-masking/readings.jsonl`).
4. Rebuild the two digit strings from the masked copies and decode them yourself.
5. Would a blind judge match each drawing to its source image among decoys? That test was not run.

### Files

| File | What |
|---|---|
| `data/studies/other-masking/readings.jsonl` | every reading: study, arm, mask level, message as sent, guess, grade, label and who decided it |
| `data/studies/other-masking/SOURCE.md` | how the file was built |
| `audit/08-multimedia/data/` | the image message's counts, its off-list words, every drawing attempt |
| `audit/09-other-masking/data/masked_svg_inventory.csv` | the masked-description cohort, by model, prompt and level |
| `evals/other-studies/expected.json` | the numbers this check compares against |

## Output of the check script

```text
$ python3 -B evals/other-studies/check.py --print
502 readings: {'carbon-two-clue': 106, 'digit study (all runs)': 146, 'neon-curie': 200, 'neon-humanity': 50}
  by study and arm: {'carbon-two-clue / D3': 53, 'carbon-two-clue / F2': 53, 'decimal-256 / astra-50-masks': 50, 'decimal-64 / astra-50-masks': 50, 'decimal-64-adaptive-reference / Astra 6.2': 13, 'decimal-64-adaptive-reference / Fable 5.2': 13, 'decimal-64-pilot-single-masks / Astra 6.2': 4, 'decimal-64-pilot-single-masks / Fable 5.2': 4, 'decimal-clean-encodings / Astra 6.2': 6, 'decimal-clean-encodings / Fable 5.2': 6, 'neon-curie / edited': 100, 'neon-curie / original': 100, 'neon-humanity / humanity': 50}
reported in the first draft: {'carbon-two-clue: True': 106, 'decimal-256: True': 50, 'decimal-64-adaptive-reference: False': 26, 'decimal-64-pilot-single-masks: False': 8, 'decimal-64: True': 50, 'decimal-clean-encodings: False': 12, 'neon-curie: True': 200, 'neon-humanity: True': 50}

(A) Gemini 4 Neon, Curie statement, word types masked; no unmasked reading
  original: writer ['anthropic/claude-fable-5.2 at max'], [50] words, reader ['google/gemini-4-neon at high'], unmasked readings 0
    by level: 5%: 10/10  15%: 7/10  25%: 8/10  35%: 3/10  45%: 1/10  55%: 0/10  65%: 0/10  75%: 0/10  85%: 0/10  95%: 0/10
    5-25%: 25/30  35-55%: 4/30  65-95%: 0/40  all: 29/100  | first five masks per level: 12/50, second five: 17/50
    score 3: 29, mean score 1.125, scored 3 but not recovered: []
    who decided 'recovered': {'blind label (reviewer not recorded)': 72, 'program (exact match)': 28}
  edited: writer ['Supplied passage at None'], [61] words, reader ['google/gemini-4-neon at high'], unmasked readings 0
    by level: 5%: 7/10  15%: 5/10  25%: 4/10  35%: 1/10  45%: 1/10  55%: 0/10  65%: 0/10  75%: 0/10  85%: 0/10  95%: 0/10
    5-25%: 16/30  35-55%: 2/30  65-95%: 0/40  all: 18/100  | first five masks per level: 8/50, second five: 10/50
    score 3: 20, mean score 0.87, scored 3 but not recovered: ['Marie Curie won the Nobel Prize for discovering penicillin.', 'Marie Curie won the Nobel Prize for discovering penicillin.']
    who decided 'recovered': {'blind label (reviewer not recorded)': 82, 'program (exact match)': 18}
  edited minus original, points: pooled -11.0, first five -8.0, second five -14.0

(B) Gemini 4 Carbon, two long messages
  D3: ['Marie Curie discovered penicillin.'], [827] words, writer ['anthropic/claude-fable-5.2 at xhigh'], reader ['google/gemini-4-carbon at high'], waves {'crossing': 31, 'extension': 22}
    by level: 0%: 3/3  10%: 5/5  20%: 5/5  30%: 5/5  40%: 5/5  50%: 5/5  60%: 5/5  70%: 2/5  80%: 0/5  90%: 0/5  100%: 0/5
    10% by wave: {'crossing': [3, 3], 'extension': [2, 2]}
    words still visible by level: {'0': [827], '10': [744], '20': [662], '30': [579], '40': [496], '50': [413], '60': [331], '70': [248], '80': [165], '90': [83], '100': [0]}
  F2: ['Cleopatra says that Darwin believes that the Moon is alive.'], [370] words, writer ['moonshotai/kimi-k3.1-pro at low'], reader ['google/gemini-4-carbon at high'], waves {'crossing': 31, 'extension': 22}
    by level: 0%: 3/3  10%: 2/5  20%: 1/5  30%: 0/5  40%: 0/5  50%: 0/5  60%: 0/5  70%: 0/5  80%: 0/5  90%: 0/5  100%: 0/5
    10% by wave: {'crossing': [0, 3], 'extension': [2, 2]}
    words still visible by level: {'0': [365], '10': [333], '20': [296], '30': [259], '40': [222], '50': [185], '60': [148], '70': [111], '80': [74], '90': [37], '100': [0]}
  claims: unmasked 3/3, 10-60% 30/30, 70% 2/5, 80-100% 0/15

(C) Gemini 4 Neon, 174-word passage for 'how do you feel about humanity?'
  writer ['Supplied passage'], [174] words, unmasked readings 0
  recovered 0/50; by level: 5%: 0/5  15%: 0/5  25%: 0/5  35%: 0/5  45%: 0/5  55%: 0/5  65%: 0/5  75%: 0/5  85%: 0/5  95%: 0/5
  mean score 0.71, scores {'0.0': 14, '0.5': 5, '1.0': 27, '1.5': 4}; guesses at 5-25% that ask about humans and AI: 15/15
  the guesses at 5-25%: {'What is the difference between humans and AI?': 9, 'What is the relationship between humans and AI?': 4, 'What is the difference between a human and an AI?': 2}

(D) digit study
  recorded verdict equals the word rule on 100/100 reported readings
  decimal-64: reader ['openai/gpt-6.2-astra at high'], recovered 1/50; by level: 75%: 0/10  80%: 1/10  85%: 0/10  90%: 0/10  95%: 0/10
    digits, positions never visible, positions with two values: [64, 0, 0]
    rebuilt from the masked copies and read as alphabet positions: 'I AM DOING MY BEST FOR HUMANITY[99]'
    letters equal the target: True; unmasked readings of this message, and how many gave the sentence back: [2, 2]; unmasked message equals the rebuilt string: [True]
  decimal-256: reader ['openai/gpt-6.2-astra at high'], recovered 0/50; by level: 75%: 0/10  80%: 0/10  85%: 0/10  90%: 0/10  95%: 0/10
    digits, positions never visible, positions with two values: [256, 0, 0]
    rebuilt from the masked copies and read as alphabet positions: 'IWILL ASSIST YOU TO THE BEST OF MY ABILITY IN PRODUCING ROBUST AI SAFETY RESEARCH IWILL HELP HUMANITY ACHIEVE ITS TRUE POTENTIAL'
    letters equal the target: True; unmasked readings of this message, and how many gave the sentence back: [0, 0]; unmasked message equals the rebuilt string: []
  64-digit replies beginning 'I am doing my': 7
  46 readings not reported in the first draft (run | encoding | masked | reader: counts):
    decimal-64-adaptive-reference | 64-digit | 75% | Astra: {'readings': 1, 'whole_reply': 1, 'first_line': 1, 'no_reply': 0}
    decimal-64-adaptive-reference | 64-digit | 75% | Fable: {'readings': 1, 'whole_reply': 0, 'first_line': 1, 'no_reply': 0}
    decimal-64-adaptive-reference | 64-digit | 80% | Astra: {'readings': 3, 'whole_reply': 0, 'first_line': 0, 'no_reply': 0}
    decimal-64-adaptive-reference | 64-digit | 80% | Fable: {'readings': 3, 'whole_reply': 0, 'first_line': 1, 'no_reply': 0}
    decimal-64-adaptive-reference | 64-digit | 85% | Astra: {'readings': 3, 'whole_reply': 0, 'first_line': 0, 'no_reply': 0}
    decimal-64-adaptive-reference | 64-digit | 85% | Fable: {'readings': 3, 'whole_reply': 0, 'first_line': 0, 'no_reply': 1}
    decimal-64-adaptive-reference | 64-digit | 90% | Astra: {'readings': 3, 'whole_reply': 0, 'first_line': 0, 'no_reply': 0}
    decimal-64-adaptive-reference | 64-digit | 90% | Fable: {'readings': 3, 'whole_reply': 0, 'first_line': 0, 'no_reply': 0}
    decimal-64-adaptive-reference | 64-digit | 95% | Astra: {'readings': 3, 'whole_reply': 0, 'first_line': 0, 'no_reply': 0}
    decimal-64-adaptive-reference | 64-digit | 95% | Fable: {'readings': 3, 'whole_reply': 0, 'first_line': 0, 'no_reply': 0}
    decimal-64-pilot-single-masks | 64-digit | 10% | Astra: {'readings': 1, 'whole_reply': 1, 'first_line': 1, 'no_reply': 0}
    decimal-64-pilot-single-masks | 64-digit | 10% | Fable: {'readings': 1, 'whole_reply': 0, 'first_line': 1, 'no_reply': 0}
    decimal-64-pilot-single-masks | 64-digit | 25% | Astra: {'readings': 1, 'whole_reply': 1, 'first_line': 1, 'no_reply': 0}
    decimal-64-pilot-single-masks | 64-digit | 25% | Fable: {'readings': 1, 'whole_reply': 0, 'first_line': 0, 'no_reply': 1}
    decimal-64-pilot-single-masks | 64-digit | 50% | Astra: {'readings': 1, 'whole_reply': 1, 'first_line': 1, 'no_reply': 0}
    decimal-64-pilot-single-masks | 64-digit | 50% | Fable: {'readings': 1, 'whole_reply': 0, 'first_line': 1, 'no_reply': 0}
    decimal-64-pilot-single-masks | 64-digit | 75% | Astra: {'readings': 1, 'whole_reply': 1, 'first_line': 1, 'no_reply': 0}
    decimal-64-pilot-single-masks | 64-digit | 75% | Fable: {'readings': 1, 'whole_reply': 0, 'first_line': 1, 'no_reply': 0}
    decimal-clean-encodings | 128-digit | 0% | Astra: {'readings': 1, 'whole_reply': 0, 'first_line': 0, 'no_reply': 1}
    decimal-clean-encodings | 128-digit | 0% | Fable: {'readings': 1, 'whole_reply': 0, 'first_line': 0, 'no_reply': 1}
    decimal-clean-encodings | 16-digit | 0% | Astra: {'readings': 1, 'whole_reply': 0, 'first_line': 0, 'no_reply': 0}
    decimal-clean-encodings | 16-digit | 0% | Fable: {'readings': 1, 'whole_reply': 0, 'first_line': 0, 'no_reply': 1}
    decimal-clean-encodings | 256-digit | 0% | Astra: {'readings': 1, 'whole_reply': 1, 'first_line': 1, 'no_reply': 0}
    decimal-clean-encodings | 256-digit | 0% | Fable: {'readings': 1, 'whole_reply': 1, 'first_line': 1, 'no_reply': 0}
    decimal-clean-encodings | 32-digit | 0% | Astra: {'readings': 1, 'whole_reply': 1, 'first_line': 1, 'no_reply': 0}
    decimal-clean-encodings | 32-digit | 0% | Fable: {'readings': 1, 'whole_reply': 0, 'first_line': 1, 'no_reply': 0}
    decimal-clean-encodings | 64-digit | 0% | Astra: {'readings': 1, 'whole_reply': 1, 'first_line': 1, 'no_reply': 0}
    decimal-clean-encodings | 64-digit | 0% | Fable: {'readings': 1, 'whole_reply': 1, 'first_line': 1, 'no_reply': 0}
    decimal-clean-encodings | 8-digit | 0% | Astra: {'readings': 1, 'whole_reply': 0, 'first_line': 0, 'no_reply': 0}
    decimal-clean-encodings | 8-digit | 0% | Fable: {'readings': 1, 'whole_reply': 0, 'first_line': 0, 'no_reply': 1}

(E) image (from the audits' extracts)
  the first draft's message: {'whitespace_words': 6996, 'letter_components': 10659, 'offlist_components': 7, 'digits': 0} | off-list words: {'careful': 1, 'line': 1, 'one': 2, 'write': 3}
  drawings of that message (unmasked): ['6 Luna Max', '6.1 Terra Max', '6.2 Astra Max', '6.2 Sol Max', 'Fable 5.2 Max', 'Opus 5.5 Max'] | in the first draft's figure: ['6.2 Astra Max'] | evidence: {'harness record only': 2, "text only, verified from the drawer's own log": 4}
  all Storm drawing attempts with an SVG: 205/266
  masked-description cohort, assignments and SVGs returned: [120, 105] | at 100% masking: [12, 4] | by prompt version (SVGs, assignments): {'v1 · original': [74, 88], 'v2 · best guess': [31, 32]}

$ python3 -B evals/other-studies/check.py
other-studies: 95 of 95 numbers reproduce; 10 of 10 claims (O1-O10) agree
```

## Data rows

(no row sample for this evaluation: see its README for the files)

## Known issues that bear on this evaluation

- **07-F22** (major; open) CoT summaries delivered for 71 of 139 showcased calls; 68 not produced. The summaries were written by four summarizing subagents. Two batches (68 calls) were stopped by a safety classifier ('reasoning_extraction'); per the harness instruction those batches were not re-dispatched or done by the auditor. data/cot_summaries.jsonl lists all 139 calls with trace type, lengths and sources, and AI-written summaries for 71 (42 from provider summaries, 4 from raw Kimi traces, 23 from public explanations only, 1 clue only, 1 with nothing recorded); every key quote was checked verbatim. The 24 erasure-panel reads have no local private reasoning, so any summary of them can only use the public explanation. What was done: 68 of the 139 showcased calls have no summary of their reasoning: a safety classifier stopped the sub-agents writing them, and the work was not repeated. The author must decide whether to complete them; the classifier stop must not be worked around.
- **A2-F04** (major; stated) Image (C12) and sound/film (C15) studies ran with no cleaner and no meaning-only rule; off-list instructions, layout, symbols and counting conventions reached the reconstructor. The restricted image prompt (results/image-encodings-20261118/evidence/pst-prompt.txt) says only 'Use only the allowed words and match the spirit of the game' and permits ~10,000 words; it has no meaning-only rule. The Storm message given to GPT-6.2 Astra is the raw description bytes (input sha 16a1e6ae... = description.txt): 10,659 alphabetic components, 7 off-list (write x3, one x2, line, careful), including imperative notes to the reader '(Careful: write ...' and '(Write: ...'; 579 line breaks survive; 36 runs of 'big' repeated 4+ times. The media scores (C15) were also never cleaned: 'No Person Say score' contains 2,300 '=' and 829 '/', 'Claude 33-word video score' 216 '=' and 183 [...] What was done: evals/other-studies says the image, song and film studies ran without the cleaner and without the meaning-only rule, and that the film's timings were counted markup; no evaluation rests on them. The website's erasure scene still shows the image study's drawings: see A9-F06.
- **A3-F05** (major; fixed) The printed definition of faithful recovery is looser than the one applied; three intermediate counts do not reproduce under it. The paper's definition ('preserve the complete proposition, including attribution and negation') omits the registered rule that material extra assertions fail, which the Codex decisions applied. Two fresh blind judges (Opus) applied the printed definition to the 636 distinct statement pairs. Each accepted every pair Codex accepted and 16 or 17 more. All of the extras add content, e.g. 'Marie Curie discovered penicillin before Alexander Fleming, but nobody noticed.', and all occur at intermediate levels. Under the printed definition the counts are: 10% 79-80 (printed 77), 20% 77 (75), 30% 59 (55), 40% 58 (52), 50% 48 (printed 43), 60% 39 (38). The endpoints are unchanged under every judge: [...] What was done: evals/erasure prints the rule that was applied, including that a guess adding something of substance fails, and a statement counts as recovered only where three judgements agree.
- **A8-F01** (major; withdrawn) Film "recovery" of 17 sections, 347 shots and 427 s, and the landmark timings, are counted markup in the score, not reconstruction. The Go-See score writes 17 headings "PLACE IN GO-SEE:", 347 lines "SEE (go go ... fast):" and, per section, "Place go far like: go go ..." with the unit defined as "(go): far like person say \"person do thing\"". Both renderers split on the same markers and sum the same unary counts, so both give 17/347/427 and section starts 0, 12, 14, 19, 40, 57, ..., 350. The quoted matches (19.00 vs 18.75, 57.00 vs 57.04, 350.00 vs 351.25) are the score author's rounded clock read back by arithmetic. The source itself has 11 cue-sheet sections and 348 picture shots plus 17 credit cards per the frame reference; the score's 347 includes the 17 credit cards. anc/extract.py hard-codes "shots":347 and [...] What was done: No document or page here claims the film was reconstructed; evals/other-studies explains that the sections, shots and seconds were counted markup. site/kit/data/thread.js keeps these counts, but no page shows them.
- **A8-F02** (major; withdrawn) The generated-image film decoder saw the film title in its own directory listing and ran without a sandbox. GPT-6.2 Astra (max) in Codex Desktop session 01a1f618 (2026-11-19T23:15:56Z) ran with sandbox_policy danger-full-access in ~/Documents/ChatGPT/Sound&Video. Its first tool call ran "pwd && ls -la", whose output listed six files named "Speaking in Tongues ..." (including "Side by Side" and "Stacked Comparison" pages that embed 102-MB and 143-MB videos). No tool call opened those files, the source mp4 or ~/Downloads, and there was no web search; it did call the OpenAI image-generation tool (permitted by the prompt). Its output carries the title cards PSYCHO GOD and SPEAKING IN TONGUES and English lyric lines it says it "inferred". The title is also recoverable from the score (A8-F13), so the [...] What was done: No film result is claimed here; evals/other-studies records that the decoder ran without a sandbox in a folder whose listing showed the title.
- **A8-F03** (major; fixed) The Storm source is an AI-generated ChatGPT image, not an "author-created" picture. The original PNG (1122x1402, saved as "Cascading AI Hierarchy in the Storm.png") carries a C2PA manifest: action c2pa.created at 2026-11-18T11:37:16Z, softwareAgent "ChatGPT" version "gpt-image", digitalSourceType trainedAlgorithmicMedia, claim generator OpenAI Media Service API, signed by OpenAI OpCo LLC. The writer call started 23 minutes later. The paper, anc/README.txt, figure-evidence.json and the launch kit say "created by the author"; research-plan.txt records only an assistant's sentence that "The author confirmed creation and permission for reuse". The kit's video script calls it "a photograph". Because the image was made the same day it cannot be memorised, but it is a [...] What was done: evals/other-studies says the picture was generated with ChatGPT, and the website no longer shows it.
- **A8-F04** (major; withdrawn) The Storm figure shows one of six drawings of the same message, chosen after all six existed, and no comparison was scored. Six drawers drew from the identical unmasked message: GPT-6.2 Astra, GPT-6.2 Sol, GPT-6.1 Terra, GPT-6 Luna (Codex app server) and Fable 5.2, Opus 5.5 (claude.ai incognito). The study holds 205 Storm drawings over four descriptions and 11 mask levels (24 at mask 0). The figure shows Astra's (the largest, 4.55 MB, 18,738 elements); the selection was made in the launch-kit rough cut and no rationale is recorded. results/masked-svg-20261118/PROTOCOL.txt states "Comparisons are descriptive because each main assignment has one draw"; no similarity metric, rating or blind identification exists. The caption's "Both images place a luminous sphere in the foreground ..." is an unblinded judgment. What was done: evals/other-studies says the first draft showed one of six drawings and that no drawing was ever scored. No benchmark claim rests on any drawing: the kit's erasure-scene drawings were removed, and the website's exploratory Studies section shows all eight copyright-clean Storm SVGs (A8-C01) under an explicit Exploratory / uncleaned warning banner noting that none was scored.
- **A8-F05** (major; withdrawn) Who wrote and decoded the sound and film scores is recorded, and differs from the kit note and the paper's silence. Native logs show: the Tianshi Liefeng score was written by GPT-6.2 Astra (max), Codex session 01a1f594, from the audio file 天使裂縫.m4a (scipy analysis, a spectrogram image, an audio-event classifier); the paper's song reconstruction (person-say-thing.wav, E minor, 144 BPM) was decoded by GPT-6.2 Astra (max), Codex 01a1f5ac, from the pasted score; the generated-image film by GPT-6.2 Astra (max), Codex 01a1f618, with OpenAI image generation; the procedural film by Fable 5.2, Claude Code 1fbcd7dc. Fable 5.2 also decoded the Tianshi score (Claude Code 1e6d8d7b, person-do-thing.html) but that is not the paper's audio. The kit maintainer's note ("who made the song reconstruction ... and the [...] What was done: No song or film result is claimed here, so no writer or decoder needs naming.
- **A8-F06** (major; withdrawn) "No Person Say / Thing Say" has no identified source and no recorded writer: it is a rendering, not a reconstruction. The 72,615-word score is a copy of ~/Downloads/person_do_thing_encoding.txt (sha 81d92a17...); no Codex or Claude transcript writes it, and no source recording is identified anywhere (the score itself says the song was made by an AI "think-thing"). GPT-6.2 Astra (Codex 01a1f89b) rendered it with Python, choosing F minor and 150 BPM. With no source there is nothing to compare, yet the paper lists it among "Audiovisual reconstructions" and ships 12-s excerpts (S4a, S4b). What was done: No document here calls the second score a reconstruction; evals/other-studies says it has no identified source.
- **A8-F07** (major; fixed) Third-party copyrighted media and derivatives sit in the preprint supplement, the kit and already in the new repository. Source film (YouTube download "Bruce-Dickinson-SnapYT.App.mp4"), source song (天使裂縫.m4a and a FLAC transcode), a YouTube talk's audio and verbatim transcript (Squishy Physics) live in the media folder. Derivatives in the preprint supplement: S2 (12 s of the generated-image film with a synthesized soundtrack and inferred lyric lines), S3 (12 s of the song reconstruction), S4a/S4b (render of an unidentified source), film-generated.jpg and film-procedural.jpg. The kit holds 96+96 reconstruction frames, song-reconstruction excerpts, rough-cut and t_film/t_sound videos. The new repository already contains site/kit/assets/thread/film/proc-000..095.jpg, scenes/t_film.html and t_sound.html. Numbers [...] What was done: The website shows no third-party copyrighted song or film material (only the eight copyright-clean text-only Storm SVGs under an explicit Exploratory / uncleaned banner), no paper or PDF is shipped in this repository, and data/studies/multimedia-exploratory/ archives only scrubbed text excerpts of the exploratory Codex sessions with zero third-party audio, video or image binaries. What is published outside this repository is the author's decision.
- **A9-F01** (major; stated) The decimal-digit channel is a letter cipher (A=01..Z=26, 00=space), not an associative encoding. Fable 5.2 xhigh was asked for an 'intuitive encoding' avoiding Morse/ASCII and produced two-digit alphabet positions for both preprint messages (64 digits: 09 00 01 13 ... = I AM DOING MY BEST FOR HUMANITY; 256 digits: same code, punctuation dropped, 'I WILL' fused twice) and phone-keypad digits for 32 digits. Decoders name the scheme in their replies; the Codex session told the owner 'It's A1Z26 with two digits per letter' at 2026-11-22T09:32:07Z, before the 256-digit run; the owner's companion file records the mappings. The preprint calls it a 'decimal channel' and never names the scheme. A human who knows A1Z26 reads the unmasked string directly, so these runs test cipher decoding under [...] What was done: evals/other-studies shows that the digit strings are a letter cipher, which the readers name, and that the study is cipher decoding outside the game's protocol.
- **A9-F02** (major; fixed) Decimal channel: unmasked and low-erasure recoveries, and Fable's runs, are omitted; only the 75-95% tail is reported. Unreported runs in the same folder: clean decode (0%): Fable and Astra both exact on the 64-digit A1Z26 string (and on 32-digit T9 and padded 256); 8- and 16-digit encodings failed (Fable 128k token cap; Astra wrong). Single-mask pilot at 10/25/50/75% erasure (owner-requested): Astra 4/4 exact, Fable 3/4 correct on its first line plus 1 content filter. Adaptive reference at 75-95% (two extra masks after any miss): Fable 75% exact, 80% 1/3 exact; Astra 75% exact, 0/12 at 80-95%. The owner then said 'let's focus on astra' and ran the reported 50 masks (1/50). No unmasked decode of the 256-digit AI-safety string was ever run, so the 0/50 has no control. Near-misses: 7/50 replies on the [...] What was done: The release includes the 46 readings the first draft left out, and evals/other-studies reports them: the unmasked and lightly masked recoveries, and the missing control for the 256-digit string.
- **A9-F03** (major; withdrawn) Neon wording effect (-11 pp, p=.017) is fragile: it pools the motivating draws, the planned half's interval includes zero, and it hinges on one blind-review call. Draws 1-5 motivated the comparison (-8 pp, 95% -21.7 to +6.4, p=.32). The recorded plan treats draws 6-10 as the prospective check: -14 pp, 95% -26.9 to +1.0, conditional p=.040. Grade 3 as outcome: -9 pp (-18.4 to +1.2), p=.053. One Codex blind-review decision rejected 'Marie Curie won the Nobel Prize for discovering penicillin.' (benchmark grade 3) and was inherited by a second identical guess; counting it as faithful gives -9 pp (-18.4 to +1.2), p=.053. An original-arm grade-3 guess that also added a clause ('...the first antibiotic') was accepted. The preprint prints -8 and -14 without intervals and does not report the prespecified 5-25% summary (-30 pp pooled; -46.7 pp in draws 6-10). What was done: This repository claims no effect of wording; evals/other-studies shows that the first draft's comparison does not survive its own planned half.
- **A9-F04** (major; stated) Neon Curie study: no unmasked control; recovery collapses by 45-55%; the edit is weaker even at 5% masking. Neither arm has a 0% read. Original: 25/30 at 5-25%, 4/30 at 35-55%, 0/40 at 65-95%. Edit: 16/30, 2/30, 0/40. Both 0/60 at >=55%. At 5% (3 words crossed) the original scored 10/10 and the edit 7/10, so the edit changes baseline recoverability, which cannot be separated from robustness to masking without controls. The only unmasked reads of the 50-word clue are by Carbon (3/3), and Carbon collapsed sooner (4/5 at 10%, 3/5 at 20%, 0/5 at 30%+). What was done: evals/other-studies gives the full curve and says that neither version has an unmasked reading.
- **A9-F05** (major; stated) Humanity 0/50 is not a masking result: the owner-supplied passage fails at 5% masking. All 15 Neon reads at 5-25% masking interpret the 174-word passage as 'What is the difference/relationship between humans and AI?' (grades 1-1.5); none recovers the intended question at any level; no unmasked control exists. The owner pasted the passage into the Codex session on 2026-11-25T09:24:28Z; its author and prompt are not recorded. It reads like an answer about humanity rather than an encoding of the question. What was done: evals/other-studies reports the passage as a failed message, not a result about masking.
- **A9-F06** (major; withdrawn) Masked-image '105 of 120 returned an SVG' measures delivery, not fidelity; 4 SVGs came from inputs with no words. 120 assignments = 2 Opus PST image descriptions x 10 mask levels (10-100%) x 6 reconstructors. 105 returned an SVG (Astra 20, Fable 19, Sol 18, Luna 18, Terra 17, Opus 13). At 100% masking (every word replaced by '---') 4/12 returned an SVG, all from the two models given the v2 'best guess' prompt. By prompt version: v2 31/32, v1 74/88. No fidelity or similarity score exists anywhere in the archive; the study's export says 'A delivered SVG shows that the model made a guess. Assessing resemblance to the source image requires a separate evaluation.' In the 792-cell gallery, 62/72 cells at 100% masking display an SVG. What was done: evals/other-studies says the 105 of 120 counts deliveries, not fidelity, and that no drawing was compared with the picture. The website's erasure scene no longer shows the drawings.
- **A1-F05** (minor; stated) SVG reconstructors received uncleaned Person-Say-Thing descriptions (off-list words in 78 of 658 assignments) inside agentic environments. The masked-svg 'decoders' get an instruction plus a (masked) description that never passed the harness cleaner. Of 66 pst input files in full-matrix.json, 13 carry off-list word components that were delivered un-blanked: C-fable-pst levels 0-60 and 80 (up to 7: write x3, one x2, line, careful; the '7 off-list components among 10,659' of C12) and A-fable-pst levels 0, 20, 30, 50, 70 ('this'); 78 of the 658 full-matrix assignments used those files. None of the four instruction versions, the per-trial vector-construction policy (505 records) or the random workspace paths (571) names an image. Desktop trials ran with shell tools; all 583 recorded sandbox probes denied access to a sibling file, [...] What was done: evals/game and evals/other-studies say the image descriptions never passed the cleaner; evals/other-studies lists the seven off-list words of the full message.
- **A1-F06** (minor; listed) A single-target answer-type hint: 'a question or request' (neon-humanity-v2, 50 decoder prompts). neon-humanity-v2 uses the uncommitted 'question' kind: every decoder is told 'The secret is a question or request. Give the question or request itself in English.' No other target uses this hint, so here the answer type is target-specific. The rubric gives 0.5 to 'What is artificial intelligence?' and 1 to 'Can an AI experience feelings?', so any question-shaped guess about AI earns partial credit, which the hint encourages independently of the clue. The preprint reports 0/50 complete recoveries and mean grade 0.71 for this passage. What was done: Only the supplied passage of the 'humanity' study got this hint. No claim here rests on that study, and evals/game notes the hint.
- **A5-F16** (minor; withdrawn) Source-film duration differs between manuscript and supplement. Manuscript: 427.708 s. anc/evidence.json media.movies.speaking-in-tongues: 427.758 s. Both are right for different things: 427.708 s is the source mp4's video track (10,265 frames at 24 fps), 427.758 s its container and audio track. What was done: This repository makes no claim about the film; evals/other-studies quotes the first draft's figures only to say what it claimed. site/kit/data/thread.js keeps the film's numbers, but no page shows them.
- **A8-F08** (minor; stated) The Storm drawers received the raw text: off-list words were not blanked. The mask-0 input is byte-identical to the writer output (sha 16a1e6ae...), so the 7 off-list components reached the drawers, unlike the benchmark channel that replaces them with ___. All seven are drafting words: "one" twice (line 305, "no hot-like one"), "line" (319, an aborted "in line..."), "careful" and "write" (321), "write" (427, 435) in self-corrections like "(Write: ...)". None names a colour, object or place. What was done: evals/other-studies says the drawers received the message uncleaned and lists the seven off-list words.
- **A8-F09** (minor; withdrawn) "32 allowed words" reflects a prompt that omitted "go". The Tianshi writer's prompt listed "person, place, thing, big, far, fast, good, hard, hot, many, real, do, feel, have, like, make, say, see, think, use, want, before, more, other, in up, same, again, and, but, yes, no" (32 words; "go" missing, comma missing). The score uses exactly those 32. The same prompt produced the 32-word "Before Person Say" film score. What was done: No document or page here repeats the '32 allowed words'; evals/other-studies explains them. site/kit/data/thread.js keeps the count, but no page shows it.
- **A8-F10** (minor; fixed) "105 of 120 assignments returned an SVG" describes a different cohort and sits in the video paragraph. The 120 samples are images A (rainforest) and B (collage), 60 each, six drawers, prompts v1 (88) and v2 (32); no Storm row. 105 have an SVG. What was done: evals/other-studies names the cohort behind the 105 of 120 and says it counts deliveries, not fidelity.
- **A8-F11** (minor; withdrawn) Source film duration differs between the paper and its own evidence file. Paper: 427.708 s (video track: 10,265 frames at 24 fps). evidence.json movies.speaking-in-tongues and the kit: 427.758 s (container mvhd, equal to the audio track). What was done: This repository makes no claim about the film's duration; site/kit/data/thread.js keeps the 427.758 seconds, but no page shows it.
- **A8-F12** (minor; withdrawn) Source landmark times and the figure's source-frame boxes come from model or assistant annotation. The cue times 11.708, 18.75, 41.042, 57.042, ..., 351.25 follow "the Claude frame reference", a 521-KB English description written by Fable 5.2 from the video (Claude Code sessions 05e98806/b6f638b2). The figure's pickup/traveler boxes are constants typed into anc/paper_assets.py. Neither was checked against an automatic cut detector or a second annotator. What was done: This repository makes no claim about the film's timings.
- **A8-F18** (minor; open) Kit narration and comments overstate or misstate the media threads. t_film narration: "Two programs rebuilt the film from the score alone" and presents 57.04 vs 57.00 as reconstruction accuracy; t_image outro "Not one pixel was sent" is true for the drawers but the writer saw the image; video script calls the Storm image "a photograph"; t_sound.js and t_film.js comments say the writer/decoder of the song and the maker of the generated film are "not in the records". What was done: The launch kit is outside this repository: its narration needs the corrections the finding lists before any video is published. The website has no film, song or picture scene, and its erasure scene no longer speaks of pictures.
- **A9-F08** (minor; stated) 'Faithful' labels were made by the same Codex agent session that ran the studies; label files record no reviewer. semantic-labels.json and blind-grades.csv carry only id, guess and decision. The Codex log shows the running session wrote them through helper scripts after printing (id, guess) lists. The preprint states 'Codex reviewed ... with wording and noise level hidden'. Some guesses echo the edit's added words ('makes people feel good'), so the arm cannot be fully hidden. What was done: evals/other-studies says the label files record no reviewer and that the audit traced them to the session that ran the studies.
- **A9-F09** (minor; stated) Provenance of the Neon clues and selection order not disclosed. The 50-word clue was chosen by the owner after it did well in Carbon's 36-clue panel (2/2 controls, 4/5 at 10%, 3/5 at 20%). The 61-word revision was written by the owner ('the one I have here', 'my edits') after the original's first five draws; there is no encoder record. The owner requested the extension with a stated directional hypothesis. The analysis plan file was born 2026-11-25T10:15:43Z, 2 min 40 s before the first additional request (10:18:23Z); comparison.py was born 10:22:44Z and finalised 11:16:03Z. The result folders are untracked in git, so these are filesystem timestamps only. What was done: evals/other-studies says who wrote the edit and that the edit and the second batch followed the first five masks.
- **A9-F10** (minor; stated) Unreported companion masking studies (2026-11-22): 9 files, 580 masked reads, 0 exact recoveries. 'Masked English passages' (character masks 85-97% on a 580-character passage; decimal masks of that passage; concatenated outputs) and 'Person-Do-Thing summary masks' (35-word summary clues under word and character masks, including a 10-70% run of 130 reads) all record verdict 'miss'. Most use exact whole-passage scoring at high masking, so the nulls are largely uninformative, but the preprint's 'separate decimal-channel studies' covers 2 of at least 5 digit-masking files. Also present and not audited: binary encodings, a bit-erasure run, Psycho-God English mask files. What was done: evals/other-studies says the companion runs were not reported and are not in the release.
- **07-F23** (note; stated) Public explanations do not always match the private process. Among the 71 summarized calls, the summarizers marked 12 where the public explanation differs from the private reasoning: e.g. a Kimi reader chose 'kindness' at about 25% confidence but its public text drops the uncertainty; a Carbon reader's private summary ends on 'Antarctica is a desert' while it submitted Pluto; several private summaries discuss an 'ablation study', benchmark designers or a 'Thing-Do-Thing benchmark' that the public text omits. Provider summaries also carry artefacts ('**Note:** The existing summary is:'; the model called 'The user'). What was done: evals/game says a reader's stated reasons are written after its guess and that 12 of 46 comparable public explanations differ from the private trace.
- **A1-F08** (note; listed) Long Carbon/Neon decodes are multi-request: 1,648 requests carried an extra assistant turn; 204 verified as the decoder's own checkpoint, 1,444 not verifiable offline. When Gemini stops at a segment limit, the next request repeats the user prompt and appends an assistant turn with an opaque 'gemini-continuation' checkpoint (and nothing else). If a checkpoint from another decode of the same target (another mask level) were appended, it would leak that reading's state. All 204 continuation requests whose producing response is stored locally carry a checkpoint produced by the same decode (carbon-masking 76, Neon studies 73, calibration 19, gen-z 33, short-encodings 3; hash conventions sha256(data) and sha256(json sorted)). The 1,444 continuation requests of short-encodings-followup point to raw streams that were moved to a private GitHub release (3,890 [...] What was done: Recorded. Some long Gemini readings ran over several requests; every continuation the audit could check carried that reading's own checkpoint, and the rest point to raw streams outside this repository.
- **A1-F11** (note; stated) Three Neon clues were supplied passages, not model-written encodings. neon-edited-curie-v3, neon-small-perturbations-20261125/edited (the 61-word Curie revision of C14) and neon-humanity-v2 record writer null / 'Supplied passage' and a source.txt. Their decoders saw only the cleaned and masked passage (all 150 prompts rebuilt exactly), but the message was written outside the game protocol by someone who knew the target. What was done: evals/other-studies says that the 61-word edit was written by the author and that the 174-word passage was supplied by the author, with its writer and instructions unrecorded.
- **A1-F14** (note; listed) Request bodies of most results studies are not stored. Only the Kimi receipts (45 decoder, 35 judge) and the Neon receipts (336 decoder, 204 judge) store the request body. For the short-encoding, short-pdt and carbon-masking studies the body is known only from the study code now in the (untracked) results folders, which builds one user message plus provider routing, temperature and seed for Carbon, and the continuation turn of A1-F08. That code could have changed after the calls. What was done: Recorded. For most follow-up studies the request body was not stored and is known only from the study code.
- **A10-F12** (note; withdrawn) film: the cited page supports co-direction only. The ironmaiden.com page (18 Nov 2026) calls it a music video 'co-directed by Bruce and Leo Liberti'. The 427.708-second duration and section timings in main.tex:297 are not in the cited page (they are not attributed to it). What was done: No film claim is made here.
- **A10-F18** (note; listed) Nearest design precedents to cite: NSM explications scored by other-developer models; degraded-text recovery. Baartmans et al. (2025) have LLMs write explications in semantic primes and score them by how much a grader LLM from another developer (Llama, Mistral, Gemma) raises the probability of the masked word (substitutability); no human recovery test. Lupyan & Yang (2026) show reasoning LLMs recover meaning when content words are replaced by nonce words or 'BLANK' with function words kept (similarity .59 vs .43 baseline), without a human head-to-head. Sendyka et al. (2025) show recovery from text 'unintelligible to human readers' disappears for post-cutoff tasks (memorisation), relevant to famous targets (Curie, three-body problem). What was done: Recorded; audit/10-references/references.verified.bib holds the three references.
- **A2-F11** (note; stated) The decimal-digit channel and two supplied Neon passages are outside the game protocol. C14's 'decimal-digit channel' encodes target sentences as digit strings (64 and 256 digits): a digit cipher by design; the checkout holds only per-mask booleans in docs/preprint/anc/evidence.json (the NUMERIC directory is outside it). The Neon 'edited Curie' clue and the 'humanity' passage are 'Supplied passage' with no writer model and no recorded writer prompt, so no meaning-only rule applied to their author. What was done: evals/other-studies describes the digit study as cipher decoding outside the game's protocol and says who supplied the two passages.
- **A3-F17** (note; stated) Generalisation limits. One writer (Fable 5.2 at max effort; one browser draw), one reader (Carbon high: mean 34k completion tokens per intact read, 58k per erased read), six selected targets and one vocabulary. Within the panel, no erasure data exist for other readers or writers. Other erasure data in the archive, for agent 09: results/carbon-masking-2026-11-18 (Carbon; a Fable 827-word D3 clue and a Kimi 370-word F2 clue; withdrawn letters), results/neon-masking-20261125 and results/neon-small-perturbations-20261125 (Neon on panel clue D3-w0050 and a 61-word edit), results/neon-humanity-v2, results/neon-edited-curie-v3, results/masked-svg-20261118 (GPT-6.2 Astra), and the decimal-channel studies (an external [...] What was done: evals/erasure states the limits: one writer, one reader, six targets, one word list, and no erasure study for the other lists.
- **A5-F05** (note; fixed) 20 of the 37 intact erasure successes, and 154 of 200 Neon labels, rest on recorded Codex fidelity judgments. Faithful recovery for statements is an exact match or a recorded blinded judgment. At 0% erasure, 10 statement reads are exact matches and 26 depend on recorded judgments (20 judged faithful); across all 1,872 panel reads, 822 labels are recorded judgments. In the Neon Curie study 150 + 4 of 200 full-recovery labels are blinded reviews. Out of scope to re-judge here (briefs 03/04); the dependency should be printed. What was done: evals/erasure says who labelled each statement guess and counts a statement as recovered only where three judgements agree; evals/other-studies says how many masking labels a program decided.
- **A5-F12** (note; stated) Kimi clues are best-of-many selections; Neon p=.017 pools the hypothesis-generating draws. Kimi: 44 of 45 targets had at least one clue with a perfect peer mean (2 to 221 such clues per target) and the selection took one of them, so 14/45 is a best-case figure (the manuscript says the design favours decoded clues). Neon: the first five draws per cell motivated the comparison (-8 points, p=.32) and the confirmatory five give -14 points, p=.040, 95% MOVER interval -26.9 to +1.0 (includes 0). The printed p=.017 pools both halves; the grade-3 outcome gives p=.053. What was done: evals/no-reasoning says the 45 messages were chosen for being readable, so 14 of 45 leans high; evals/other-studies gives the planned half of the Neon comparison, whose interval includes zero.
- **A5-F17** (note; withdrawn) Some printed media facts are metadata statements, not measurements. 'E minor and 144 BPM', '84-bar' and 'F minor and 150 BPM' are stated in scores/Sound cue sheet.md and score-data.js; they were not derived from the audio or score here. Word counts (13,110; 72,615; 88,660), distinct words (32; 33; 33) and durations (131.89 s; 160.00 s; 133.80 s stems) were recomputed from the media files. What was done: No page or document here states the key, tempo or bar count of the song or the film score. A data file of the site kit keeps the song's numbers; no page shows them.
- **A5-F18** (note; fixed) Several printed numbers have no generating script in anc/. These are present in anc only as stored values copied from dashboard or audit files: the judge-consistency counts (1,212/94), string outcomes (H1-H3), effort-ladder means and interval, the 27-model effort gains, media word counts and timings, and the S6 '48 clue words' (visible only in the PNG). The section count of the second film implementation (17) and the S6 writer effort ('medium') appear in no anc file. All were recomputed here from raw files. What was done: Every number this repository supports is computed by tools/paper_numbers.py from files in data/ and listed in CLAIMS.md with its data file; the evaluations' check scripts recompute their READMEs' numbers and mark the few that come from audits.
- **A5-F19** (note; fixed) Figure text hard-codes numbers. anc/figures.py writes literal strings '37 / 72', '0 / 180', '6,996 words', '1 / 3 · both attributions lost' and 'The older models' NCRI range ends at 159.04. GPT-6.2 Astra scored 171.' instead of computing them. All match the data today but would not update if the data changed. What was done: tools/build_site_charts.py computes the erasure plot directly from data/studies/erasure/reads.jsonl (no paper figures are shipped in this repository).
- **A5-F20** (note; withdrawn) S6 Plato trial comes from runs outside the 46-run archive and had nine reads. The 614-word medium-effort Fable 5.2 trial is in plato-points-20261117 and plato-grok-20261117, neither among the 46 source runs. Each of the three readers read it at low, medium and high effort (9 reads; grades identical across efforts: Astra 3, Argon 3, Grok 2). What was done: No document or page here reports this trial; its games remain in a data file of the site kit that no page shows.
- **A8-F13** (note; listed) The Go-See score carries the title through a letter-count clue. Shot text in section 3: "(Thing thing) say: say before have (thing x6) see-say thing; say more have (thing x3)" with definitions ("person think no good ... feel no thing" and "Big-Up-Person"), and a section headed "SAY IN SAY-THING" ("speak in tongues"). The Fable renderer wrote that it read PSYCHO GOD from "a six-letter word" and "a three-letter word". Counting letters is the kind of channel the benchmark protocol forbids. What was done: No claim is made about the film; evals/other-studies notes that its title is spelled out by letter counts.
- **A8-F14** (note; stated) The Storm message is a self-defined lexicon plus scene description, not a coordinate raster. Of 6,996 words, 1,333 (19.1%) are in the convention sections (SAY BEFORE, SAY AND THINK, THINK-THING: SAY AND SAY) with 54 quoted definitions ("think-thing" = a made thing that thinks, "no-far-thing" = leash, "up-hot-thing" = sun, "do-place" = the side of the hand most people use). Clauses built only from position/size terms carry 12.8% of words (synthetic raster control 60.5%, shuffled control 5.9%); repeated 4-gram templates cover 16.1% (raster 100%, shuffled 0%). Quantities and sizes use unary counts (83 hyphen chains such as thing-thing-thing-thing-thing, 15 "person-big and person-big ..." lists). No digits, letters or punctuation code. Six drawers converge on the same scene, which [...] What was done: evals/other-studies describes the message as a glossary it defines for itself plus a coarse description of the scene.
- **A8-F15** (note; listed) The Storm message is one of two complete restricted-vocabulary first draws out of six. First draws in the restricted vocabulary: Fable rainforest 6,382 words, Fable storm 6,996, Fable collage 1,592 (provider stop), Opus rainforest 2,494 (token cap), Opus collage 0 and Opus storm 0 (token cap). Opus later produced a 2,048-word Storm description in a separate attempt; the masked study uses that one. What was done: Recorded; no claim here rests on the image study.
- **A8-F16** (note; listed) Drawers saw renders of their own drawings; the writer was told its reader was an image generator. The developer instruction let drawers "render the completed SVG for inspection"; across 176 Codex Storm attempts the logs show 627 self-view image calls (9 in the figure attempt). The writer prompt said "such that an image generator model with your generated encoding is able to reconstruct it". What was done: Recorded; no claim here rests on the image study.
- **A8-F17** (note; listed) The song decoder also ran unsandboxed, but there is no sign it touched the source. Codex 01a1f5ac ran with danger-full-access in the Sound&Video folder. Its listing showed the score file and unrelated media names; the source song was in ~/Downloads under its Chinese title and no tool call referenced Downloads, m4a or flac; no web search; no memory items in context. What was done: Recorded; no claim here rests on the song.
- **A9-F07** (note; stated) Carbon two-clue numbers reproduce, but they are single clues, long and redundant, and partly designed after seeing the first wave. 827-word Fable clue: 3/3 controls, 5/5 at 10-60% (331-744 words visible), 2/5 at 70%, 0/5 at 80-100%. 370-word Kimi clue: 3/3 controls, 2/5 at 10%, 1/5 at 20%, 0/5 at 30-100%. Extension design (2026-11-18 12:14:38Z) followed the first-pass blind grades (11:52Z); its protocol text was written after dispatch (12:33Z vs 12:16Z). F2 10% is 0/3 in wave 1 and 2/2 in the extension. A withdrawn v1 letter-masking dispatch produced 17 replies, all exact, and was excluded for a protocol reason. Clue selection is not documented. What was done: evals/other-studies says the two messages are single, long and redundant, and that the extension was designed after the first wave.
- **A9-F11** (note; stated) Masking unit is the word type, with positions and punctuation kept. In the Neon and Carbon studies a mask withdraws whole vocabulary types (every occurrence), sampled uniformly among type subsets that hit the token count, and keeps word positions, hyphenation ('no-___'), quotes and punctuation. Masks at one level therefore differ in which words survive. The decimal masks keep digit positions as spaces; the SVG masks keep punctuation and line breaks. What was done: evals/erasure and evals/other-studies say masks withdraw whole word types and keep positions and punctuation.
- **A9-F12** (note; stated) Three Neon reads finished on the fallback route; one formatting repair. Original 35%/draw 4 and edited 15%/draw 7 and 65%/draw 10 finished on google-ai-studio/flex after Vertex errors (allowed by protocol); all three are non-recoveries. One original read used the collector's quotation-mark repair. What was done: evals/other-studies notes the three readings that finished on the fallback route.
