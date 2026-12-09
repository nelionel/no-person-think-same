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
