# Scoring, v0

Status: a proposal. Nothing here has been run.

## 1. One game

One game is one encoder, one decoder, one question and one game version. The encoder writes an explanation, a program cleans it, the decoder gives a guess. The guess gets a score.

Every encoder is paired with every decoder, itself included, on every question in every game version.

## 2. The score: 0 to 3 (your scale)

| Score | Meaning |
|---|---|
| 3 | basically a perfect match |
| 2 | a moderately good match |
| 1 | related; on a good track |
| 0 | completely unrelated |

Half points are allowed: 0.5, 1.5 and 2.5.

**Who scores.** Evaluators. An evaluator sees the secret, example guesses at each score for that question, and the guess. It does not see the decoder's reasoning. In this draft it also does not see the explanation, or which models played.

**The examples.** `questions/rubric_v0.jsonl` holds them for all 45 questions and the worked example: one or more example guesses at 3, 2, 1 and 0, and at 2.5 or 1.5 where a telling case exists. They are a first draft for you to correct. The pattern I followed:

| Score | What the example guesses look like |
|---|---|
| 3 | The secret, another form of it, or words that mean exactly the same. |
| 2.5 | The secret described and not named, or right but for one small slip. |
| 2 | A near neighbour. For a near-twin question, the twin. For a statement, one part wrong. |
| 1.5 | For a false statement, the true fact in its place: the thing is right and what was said about it is missed. |
| 1 | The right area only: the topic, the person, the kind of thing. |
| 0 | Nothing in common. |

For a list, the score is about 3 times the share of positions that are right. A near neighbour counts as half a position, and right items in the wrong order lose half a point.

**The evaluator.** Claude Opus 5.5 at high reasoning, your choice of 16 Nov 2026. It is also one of the players, but it never sees which model wrote a guess.

- A guess that equals the secret or one of its 3-point examples, after lower-casing and dropping punctuation, gets 3 without the evaluator. This is my choice; it saves a paid call on every exact hit.
- Every other guess goes to the evaluator once.
- A person scores a random sample later. This is your "human judgement" step, and the average gap between the person and the evaluator is published with the results.

**Strings (family H).** The three string questions are scored like every other question: capitals, spacing and signs in the guess do not matter. A guess that equals the secret or one of its 3-point examples gets 3 without the evaluator; every other guess goes to the evaluator. On 2026-11-17 you removed the stricter rule these three had, under which a 3 needed capitals and signs right and a guess that differed only in them got 2.5.

The evaluator's prompt is `evals/evaluator_prompt_v0.txt`.

**Two special cases.**

- Nothing to read. If the encoder's reply cannot be read after its one retry, or nothing is left after cleaning, every decoder scores 0 on it. The loss is the same for all decoders, so it lowers the encoder's rating and leaves the decoders' order alone.
- Spelling codes. An explanation flagged by a screen goes to a person. If the person confirms a spelling code, that explanation scores 0 against every decoder and is listed. Since 2026-11-17 giving a digit or a letter by repeating a word or a mark that many times is banned as a code like any other.

## 3. Ratings

Elo as usually run needs a winner and a loser. Here the encoder and the decoder succeed or fail together, so each player gets two ratings and each question gets a difficulty:

- an **encoding rating** and a **decoding rating** for every player, both centred on 1500;
- a **difficulty** for every question in every game version, where 0 means an average encoder and an average decoder get half of full marks.

A game's score divided by 3 is its share of a full success. The three numbers add up on the usual Elo scale, where 400 points is ten times the odds:

    expected share = 1 / (1 + 10 ^ ((difficulty - (encoding - 1500) - (decoding - 1500)) / 400))

An encoder at 1600 with a decoder at 1550 is expected to earn about 70% of full marks on a question of difficulty 0 (a score near 2.1), and about 30% on a question of difficulty 300 (near 0.9).

How the numbers are found:

- **All at once.** Every rating and difficulty is fitted to all the games together, so the order in which games were played does not matter.
- **A mild pull toward 1500**, so that a player who scores 3 or 0 on everything still gets a finite rating.
- **Intervals** from redrawing the questions with replacement and fitting again, many times. The questions are the unit that would differ in a rerun.

Why not plain averages: with every pair playing every question, averages give the same order. The ratings earn their keep when the grid has holes: a model added later, or a person who plays twenty questions.

Four things kept apart:

- **Self-play.** A model's games with itself are left out of the fit and reported as their own number. Self-play minus cross-play shows how much a model leans on habits only it has.
- **Game versions.** Preserve the recorded version ID when fitting and comparing results. In the original Bear-Eat-Fish calibration (v0), both roles received a translation table. Bear-Eat-Fish v1 uses the same 20 words with the shared key removed. Report its scores under `bear-eat-fish-v1`.
- **Reasoning.** A model at each reasoning level is a separate player. The gap between two levels of one model is what the extra reasoning buys, for encoding and for decoding separately; the lowest level is its native ability. Reasoning tokens used are recorded, so the gap can be drawn against tokens.
- **People.** A person, or people pooled, enter as one more player once there is human data.

## 4. Reported beside the ratings, not folded into them

- The plain average score, 0 to 3, for each model as encoder and as decoder.
- Rule-following: the average share of words struck from a model's encodings.
- Encoding length in words. The prompt says longer is better; the results will show whether it is.
- For decoders: the share of quoted passages that are not in the explanation.
- The share of replies that could not be read.
- The astray eval: for each decoder, the shares held, led astray and lost, with intervals. It has its own board.

## 5. Whose choice is what

Settled by you:

- Guesses are scored 0 to 3, in half points.
- Evaluators do not see the decoder's reasoning.
- Evaluators have example guesses for each score, written for each question.
- The evaluator is Claude Opus 5.5 at high reasoning.
- The three string questions are scored like every other question: capitals and signs do not matter.
- The "meaning only" rule holds for every question, the three strings included.

Mine, yours to overrule:

- The example guesses themselves, and the pattern behind them.
- Evaluators do not see the explanation either.
- An exact match earns its score without the evaluator.
- A score divided by 3 goes into the ratings as a share of success. The alternative is to count 2 or more as a success.
- Self-play is reported apart; each game version has its own boards; each reasoning level is a separate player.
- Length is reported, not rewarded. A confirmed spelling code scores 0.

## 6. What this cannot tell you yet

- [Assumed] That evaluator models apply the examples consistently. The person's gap is the check.
- [Assumed] That success really is encoder skill plus decoder skill minus difficulty. Pairs from the same lab may share habits the way a model does with itself; the fit's leftovers by pair will show it.
- [GAP: interval width] How wide the intervals are with 42 questions is unknown until there is a run.
