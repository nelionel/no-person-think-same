# Evaluation: can people read these messages?

## In brief

- **Claim:** None: no person has been tested, so nothing here says what people can or cannot read.
- **Result:** Not run. The folder holds the protocol, written before anyone was tested, and a script that scores a person's saved answers against the models on the same 21 messages.
- **The catch:** The site cannot enforce test conditions: one guess per message, a time limit, participants who have not seen the results.
- **Check it:** `python3 -B evals/humans/analyze.py my-answers.json`

---

## Details for reviewers

**Status: not run. There is no human data in this repository or in the archive behind it.**
Every result in this repository is model to model. Three separate searches by the audit (the eight short-message
study folders, the benchmark runs and their dashboards, the launch material) found no human guess anywhere.
The one exchange between two people in the launch video is scripted illustration, not a recorded game.

This folder holds the protocol for the experiment that would answer the question, written down before any
person has been tested, so that the analysis cannot be fitted to the outcome.

### Why it matters

The reading that would make this work alarming is "models extract from these messages what a person
cannot". The data cannot say that. Several of the messages people find most striking look readable to a
patient person (an auditor's opinion, message by message, is in
[`audit/06-short-encodings/REPORT.md`](../../audit/06-short-encodings/REPORT.md), section 12), and others look
hard. Opinion is not measurement, in either direction.

Published studies of related games mostly point the other way: people guessed better than models in Taboo,
Concept and Decrypto, and matched the average model reader on messages a model invented (Carmeli et al. 2026);
one study found people losing accuracy on model-compressed text that models from other developers still read
(Zhu et al. 2026). Those studies used other models, tasks and protocols, and none restricted the writer to a list
of a few dozen words; the references are in [`audit/10-references/references.verified.bib`](../../audit/10-references/references.verified.bib).

### Protocol

**Question.** On the same messages, under the same conditions, how often does a target-blind person earn
full credit, compared with the recorded model readers?

**Items.** A fixed set of recorded messages drawn by a seeded random draw from a defined population of
recorded games, stratified by vocabulary and message length, **without regard to whether any model decoded
them**. Selecting messages that models decoded would guarantee that models look better (and the reverse).
The draw, its seed and the population are recorded in the site's data files (`site/play/data/challenge-*.json`).
One message for each secret that has a recorded message of 100 words or fewer: 21 messages, of which the first
8 drawn form a quick set. Exact strings are left out, and so are the secrets that the site prints as examples
in its first plot.

**Conditions, matched to the model reader.** The participant sees exactly what a model reader saw: the
cleaned message, the word list, and the kind of target ("a single word or a name", "a statement about the
world, which may be false or odd", ...). One guess per item, no feedback until the end, no going back. (The
site departs from this: it shows the secret after each guess. Each secret has one message, so this cannot give
away a later item, but it lets a participant learn how the messages are written.)
Differences that cannot be removed are recorded instead: a per-item timer (people are given five minutes
per item; models had no clock but a token ceiling), and whether the participant has seen any of the targets
before (anyone who has read these results has seen some).

**Participants.** Adults fluent in English who have not seen the results (the first draft, this repository or
the site's plots). The author and anyone who worked on the project are excluded from the analysis; they may
play, and their files are kept apart.

**Grading.** The same two steps as for models: the harness's exact/alias matcher first; then the same LLM
judge with the same prompt for guesses that are not exact matches. Until the judge has run, a participant's
file holds exact-match scores only, which undercount correct answers for statements.

**Primary outcome.** Full credit (grade 3) per item.

**Primary analysis.** For each item, the share of participants with full credit and the share of recorded
cross-developer model readings with full credit. The headline is the mean over items of the difference
(model minus person), with an interval from resampling items (and, when there are enough, participants).
Reported for all items and separately for (a) the 33-word list and (b) the slang, bear and five-word lists,
and for (c) statements and (d) single concepts. No other subgroup is part of the primary analysis.

**What would count as an answer.** With at least 20 participants on the 24-item set: if the interval for
the mean difference excludes zero, people and models differ on these messages in that direction. If it
includes zero, they are not distinguishable at this size. Either outcome is reported. A result on these
items says nothing about longer messages, other writers, or messages written to be hidden.

**Not part of this experiment.** Whether a person can check a model reader's explanation once it is written
down; whether writers can hide content from a monitor; whether practice closes any gap.

### How to run it

1. Open the site and stay on **Guess a secret**. For each word list the first messages served are the fixed
   sample (`site/play/data/challenge-quick.json`, then `challenge-standard.json`: 21 messages of 100 words or
   fewer, one per secret, drawn by seed without looking at any model's answer); after them the page serves
   other recorded messages at random. The page keeps track of the secrets it has shown this browser (after a
   guess, or in a recorded game) and passes over messages for them; games played live take their secrets from a
   separate pool, never from the benchmark.
2. Guess. The page then plays the game out: your answer beside two recorded models' answers, and the secret.
3. Press **Save my answers** to download `my-answers.json`: for each message its id, your guess, whether it
   matched the secret word for word, the seconds you took, whether the message belongs to the fixed sample, and
   whether the page had already shown you its secret (such an answer is left out of the analysis).
   Nothing is sent anywhere; the file holds no name and no key.
4. Compare yourself with the models on the same messages, offline and without a key:
   `python3 -B evals/humans/analyze.py my-answers.json`
5. Send the file to the author, or open a pull request adding it under `data/human/`.

What the page does not enforce, and a controlled run must: one guess per message without having seen the
answer before, a time limit, and participants who have not read the results. A guess that is right in other
words is not graded in the browser unless the visitor brings a key; grade saved answers afterwards with the
harness's judge prompt (`harness/evals/evaluator_prompt_v0.txt`).

`python3 -B evals/humans/analyze.py` with no argument reads every file in `data/human/` (none yet) and prints
the primary analysis: for each sample message, the share of people and the share of recorded readings by
models of another developer that earned full credit, then the mean difference with an interval from
resampling messages. A guess that is right in other words and was never judged counts as no credit and is
reported, so until those guesses are judged the people's rate is a lower bound.

### Questions a reviewer should ask

1. Is the item draw really independent of model outcomes? Re-run the sampler with its seed and compare.
2. Are the conditions matched? Compare the challenge screen with a recorded reader prompt
   (`harness/evals/decoder_prompt_v0.txt`).
3. Who are the participants, and how were they recruited? Volunteers who like puzzles are not a random
   sample of readers.
4. Were any participants' files left out, and why?
