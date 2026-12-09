# Evaluation: how narrow can the channel get?

## In brief

- **Claim:** Fewer listed words, shorter messages and stranger lists all cost recovery; ten words carry single concepts only.
- **Result:** With 20 words instead of 33, 119 instead of 190 full credits in 552 assignments; with ten words, Carbon recovered 12 of 19 targets, all named ideas or near-twin words, and no statement or string in any list.
- **The catch:** One writer and three to five readers, and the arms also differ in writer effort and prompt wording.
- **Check it:** `python3 -B evals/narrow-channel/check.py`

---

## Details for reviewers

**Claims:** `V-*`, `W*`, `R*` and `F1-*` in [CLAIMS.md](../../CLAIMS.md).
**Audit:** [`audit/06-short-encodings`](../../audit/06-short-encodings/REPORT.md).

### Questions

1. What does removing 13 of the 33 words cost?
2. How much gets through a ten-word message, and through stranger word lists (Gen-Z slang, bear words, five words)?
3. Does any guess fit a target other than its own?

### Designs

| Study | Writers | Readers | Targets | What varies |
|---|---|---|---|---|
| Calibration run | 23 models, low effort | 2 readers per message, drawn by lot, low effort | 12 | vocabulary: 33 words, the 20-word subset (and a keyed bear list, not used) |
| Ten-word messages | Claude Fable 5.2 only | Gemini 4 Carbon (high); also GPT-6.2 Astra and Fable itself on three lists | 19 (6 named ideas, 6 near-twin words, 4 statements, 3 strings) | vocabulary: 33 words, Gen-Z, bear (no key), five words |
| Short statements | Fable 5.2 | Carbon, Astra (cross-developer) | statements, 25 words or fewer | vocabulary |
| Five readers | Fable 5.2 | Carbon, Astra, Fable, Kimi K3.1 Pro, Grok 4.7 | 3 messages | reader |

Known differences between arms of the ten-word study, besides the words: the 33-word messages were written
at max effort and the others at xhigh; the 33-word prompt is titled "Person-Do-Thing" with the list in
grouped lines, the others "a word game" with an alphabetical list; in the Gen-Z prompts, rules for entries
replace the writer's rules on digits, symbols and marks, and the reader is told how entries are counted; and
6 of the 19 Gen-Z messages were written in a separate run for near-twin words. The three five-reader messages
were chosen **after** Carbon, Astra and Fable had all read them correctly.

### Results

**33 words against 20** (calibration run, per assignment): 190/552 against 119/552 full credit, a difference
of 12.9 points averaged over the 12 targets; 10 targets did better with 33 words, 1 tied, 1 did worse.

**Ten-word messages** (full credit, of 19 targets):

| Reader | 33 words | Gen-Z | bear | five words |
|---|---|---|---|---|
| Gemini 4 Carbon | 12 | 5 | 4 | 2 |
| GPT-6.2 Astra | (not all read) | 8 | 4 | 1 |
| Fable 5.2, reading its own message | (not all read) | 7 | 4 | 1 |

By kind of target, Carbon with the 33 words: named ideas 6/6, near-twin words 6/6, **statements 0/4,
strings 0/3**. Over all four vocabularies and all readers, no ten-word message for a statement or a string
earned full credit: 0 of 74 readings of 28 messages (highest grade 2.5).

**Short statements read by another developer's model** (the writer was asked for 25 words or fewer): 33 words
2/16; Gen-Z 1/16; bear 0/14; five words 0/18. The single success outside the 33-word list is the Gen-Z message
for "Marie Curie discovered penicillin", which the website shows.

**Stranger lists need longer messages.** Full-credit readings of a whole statement by another developer's
model, by how many words the message has (four statements, two readers, 2 to 10 messages in a cell):

| Word list | up to 15 | 16–40 | 41–100 | 101–250 | 251–500 | over 500 |
|---|---|---|---|---|---|---|
| 33 words | 0/5 | 2/11 | 18/21 | 10/10 | 10/10 | 10/10 |
| Gen-Z slang | 0/8 | 1/8 | 6/14 | 7/8 | 7/8 | 4/4 |
| 20 bear words, no key | 0/8 | 0/6 | 4/16 | 5/8 | 19/20 | 8/10 |
| five words | 0/10 | 0/14 | 0/16 | 0/20 | 2/14 | 3/8 |

In the three unusual lists, none of the 66 full-credit readings has a reader's explanation that mentions a
code or a spelling scheme (claims `L00`–`L09`): the long messages describe the statement.

**Five readers:** empathy (25 words) 5/5; precision (10 words) 3/5, the two added readers both answering
"boomerang"; survivorship bias (10 words) 3/5, the two added readers answering "kindness" and "Good
Samaritan". The two added readers thus recovered 2 of 6. Fable 5.2 is the writer's own model, so four of the
five readings of each message cross developers.

**In two tests, no guess fits another target:** among 158 graded cross-developer readings of six word targets
in the calibration run, 73 guesses match their own target and 0 match another. In the vocabulary-and-length
studies, 0 of 1,178 guesses match a target other than their own.

**Across the whole release the same matcher does find some.** Of the 24,928 graded guesses in
`data/benchmark/games.csv`, 27 equal a full-credit alias of another of the 45 targets (3 of them in the keyed
bear list, which enters no result). None of the 27 was graded 3 for its own target. 15 of the 27 are readings
of *almost* (B6) answered "nostalgia" (B3, 8 times), "envy" (C1, 4) or "Ship of Theseus" (A5, 3). The
matcher compares a guess with every target's full-credit aliases after normalisation; `check.py --print`
lists all 27 by target.

### What this shows, and what it does not

Shows: recovery falls steeply as the list shrinks or gets stranger; what survives in ten words is the
recognition of a single concept from a good cue; statements need more room than ten words in every list
tried; guesses are specific to their messages.

Does not show: a clean effect of vocabulary size (the lists differ in which words they contain, and the arms
differ in writer effort and prompt header); rates for writers other than Fable 5.2; anything about readers
other than the three to five listed; whether people can read the same messages.

### Limits

- The short games shown on the website were picked. Among comparable 25-word messages, another developer's model
  read in full 5 of 6 bear-word named ideas (the three-body problem), 2 of 6 five-word named ideas (the Ship of
  Theseus), 1 of 4 Gen-Z statements (Marie Curie) and 0 of 5 five-word statements (claims `F1-b2` to `F1-b5`).
- One more ten-word reading, Carbon's of the five-word message for E7, was graded 2.5 by the judge and 3 by both
  blind re-graders (item I474 in `data/studies/judge-regrade/regrades.jsonl`). Counted as full credit, it would
  make Carbon's five-word count 3 of 19 and the ten-word statements and strings 1 of 74.

### Check it

```bash
python3 -B evals/narrow-channel/check.py           # 37 entries of expected.json; exit code 1 on any mismatch
python3 -B evals/narrow-channel/check.py --print
```

It reads `data/benchmark/games.csv` and `data/studies/vocabulary-and-length/readings.jsonl`, and uses the
harness's own alias matcher (`shortcut` in `harness/pst/score.py`) for the cross-target tests. Given a copy of
the readings in which one ten-word Gen-Z statement reading by Carbon (`v5-gen-z-v2-D3-w0010-carbon`) was set
to full credit, it reported the four affected entries: Carbon's Gen-Z count, its split by kind of target, the
statements-and-strings total and the short-statement count.

### Questions a reviewer should ask

1. Are the showcased messages typical? `audit/06-short-encodings/data/showcase_context.csv` gives, for each
   message shown in the first draft, on the site or in the launch video, how the comparable messages fared.
2. Named ideas can be recognised from a fragment. How much of "12 of 19" is recognition? (All of it is
   named ideas and near-twin words.)
3. Is there a control with the words erased for these vocabularies? (No. The erasure study covers six
   targets in the 33-word list only.)
4. Read the 28 ten-word messages for statements and strings and their 74 readings: are the near misses
   close?
