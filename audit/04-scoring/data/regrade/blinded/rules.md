# Scoring rules (section 2 of evals/scoring_v0.md, verbatim)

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

