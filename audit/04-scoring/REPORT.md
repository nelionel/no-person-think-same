# 04 Scoring: can the 0-3 grades be trusted?

Audit of leakage type 3 (the judge seeing who played or which condition; the judge being a player; grades that depend on wording) and of plain measurement error in the grades behind every result of the preprint of 2026-11-25. Offline: no model API was called. The only model use was the two blind re-graders (fresh Claude sub-agents of this session, step 5), which read a blinded file and nothing else.

Checkout: `~/UniversalSemanticTunneling` (read only; Python run with `-B`; git read with `GIT_OPTIONAL_LOCKS=0` only, to read the pilot rubric at commit `a9c8ed1`). Output: this folder. Labels: [Verified] I ran it and saw it; [Read] taken from a named file; [Inferred] follows from those; [Assumed] nobody checked; [GAP] a hole.

## Answer in one paragraph

The grades are reproducible and blind. All grading counts in the preprint reproduce exactly from the raw logs. Every one of the 13,233 distinct judge prompts is the fixed template plus the target, its anchors and the guess: no model name, effort, vocabulary, mask level, clue or decoder reasoning reaches the judge. A planted-control scan catches each of those. Two blind re-graders (the same model family, so this measures stability only) match the recorded grade exactly on 80.5% and 82.8% of 400 stratified judged games and within half a point on 100%, with quadratic-weighted kappa 0.98 and a mean shift of -0.015. Matched-content tests show no preference for Claude-family guesses. For statements, a grade of 3 meets the paper's stricter faithful-recovery standard in all but about 1 to 4 of 1,750 judged cases.

The problem with the numbers is not the judge. It is what is dropped before grading. 3,541 failed assignments are excluded from every scored denominator. 2,688 of the 2,698 reader refusals and all 372 writer refusals are Anthropic models. For five Anthropic readers the refused clues are much harder than the ones they answered. Scoring refusals as failures instead of dropping them changes several results:

- **C7:** Fable 5.2 is no longer the top combined rating.
- **C8:** the NCRI correlation falls from .902 to .827.
- **C9:** the fixed-grid Astra residual halves, from -19.4 to -10.2.

The preprint reports only the three totals (A4-F01, major).

## Run order (all scripts take `--repo ~/UniversalSemanticTunneling`; run from the repository root)

```
python3 -B audit/04-scoring/scripts/build_games.py        --repo ~/UniversalSemanticTunneling   # raw logs -> _work/games.jsonl.gz (needed by the rest)
python3 -B audit/04-scoring/scripts/scan_judge_inputs.py  --repo ~/UniversalSemanticTunneling   # check 2 + negative control (uses git show a9c8ed1, read only)
python3 -B audit/04-scoring/scripts/judge_consistency.py  --repo ~/UniversalSemanticTunneling   # checks 1, 4, 6
python3 -B audit/04-scoring/scripts/aliases.py            --repo ~/UniversalSemanticTunneling   # check 3
python3 -B audit/04-scoring/scripts/build_sample.py       --repo ~/UniversalSemanticTunneling   # check 5 sample (seed 20261130; reproduces data/regrade/key.json byte for byte)
python3 -B audit/04-scoring/scripts/regrade_stats.py      --repo ~/UniversalSemanticTunneling   # check 5 statistics, check 6 by lab
OPENBLAS_NUM_THREADS=1 python3 -B audit/04-scoring/scripts/lab_and_refusals.py --repo ~/UniversalSemanticTunneling   # checks 7, 8, rating refits
python3 -B audit/04-scoring/scripts/statement_fidelity.py --repo ~/UniversalSemanticTunneling   # check 9
python3 -B audit/04-scoring/scripts/misc_checks.py        --repo ~/UniversalSemanticTunneling   # checks 10, 11
```

`_work/` (scratch, including the 21 MB cached game table) was deleted at the end; `build_games.py` rebuilds it in about 5 seconds. The blind graders' raw outputs are kept in `data/regrade/grades_A.tsv` and `grades_B.tsv` because they cannot be regenerated.

---

## Check 1. Reproducing 8,989 / 15,939 / 1,212 / 94; what "the main archive" is

**Main archive** = the 46 source runs listed in `site/review/data.json` → `facts.sources` (the 28,469-game review the paper reports), each with its recorded exclusions. Only the pilot has any: family H and questions A1, A3, B1, B2, B6, C5, D3, D5, E1, E3, F2 and G2, which remove 192 of its 575 games. The 46 runs are calibration, coverage, coverage-read2, effort, effort-probe, effort-topup-a/b, frontier-probe, frontier-r1/r2/r3/r3low/r4/r4-b/r4-readers, high-grid-p1/p2/p3 and their read2 runs, high-joiners-p1/p2/p3, high-joiners-read-p1/p2/p3, low-joiners, low-medium-joiners, max-grid, max-grid-read2, max-joiners, xhigh-grid, matched-read/write/ladder/repeat-a/b/factorial-a/b/reread-a/b/grok-g1/g2, pilot and strings-nocount. The full list with counts and file hashes is in `data/archive_counts.json`.

Not in the main archive:
- **8 archive-only run folders:** check, grok-reader, irony-readers, launch-readers, plato-grok, plato-points, smoke-models, strings-20261117.
- **4 derived folders:** combined, combined-all, lowgrid, highgrid.
- **2 utility folders:** connectivity, replay.

The 614-word Plato trial printed as Supplementary Media S6 comes from plato-points and plato-grok, which are outside the main archive [Verified: `docs/preprint/anc/figure-evidence.json` names those runs' `games.csv`].

**Method.** `scripts/build_games.py` reads each run's `plan.jsonl` and the settled rows (newest row with `error` null, in file order, as `pst/verify.load_run` does) of `encodings.jsonl`, `decodings.jsonl` and `evaluations.jsonl`. It applies the harness's own outcome rule (a copy of `pst/export.outcome_of`). It then compares every game with the dashboard as a multiset of signatures (run, target, vocabulary, writer and effort, reader and effort, outcome, grade, guess).

**Results [Verified]:**

| quantity | preprint | from the logs |
|---|---|---|
| assignments | 28,469 | 28,469 (0 signatures unmatched in either direction) |
| graded | 24,928 | 24,928 |
| automatic full credit (`method` exact) | 8,989 | 8,989 |
| judged (`method` evaluator) | 15,939 | 15,939 |
| refusals | 3,070 | 3,070 = 2,698 reader + 372 writer |
| token-limit | 469 | 469 = 319 reader + 150 writer |
| unreadable | 2 | 2 (reader) |
| identical-prompt groups / with different grades | 1,212 / 94 | 1,212 / 94 (5,794 and 694 judgments); every spread 0.5 |

Grouping follows the 2026-11-18 protocol audit: prompt sha256, evaluator model, effort and token cap. All 15,939 judged calls used `anthropic/claude-opus-5.5`, effort `high`, `max_tokens` 6000, `response_format` json_object. 15,927 were served by "Claude Platform on AWS" and 12 by "Amazon Bedrock". No evaluator call failed or was retried: 0 unsettled evaluator rows in the 46 runs, `calls` = 1 and no `first_try` on all 15,939. All raw grades lie on the half-point grid, so `score` = `score_raw` everywhere.

---

## Check 2. Exactly what the judge sees

**Template** (`evals/evaluator_prompt_v0.txt`). It has four fields:
- `{kind_note}`: one sentence for statements, lists and strings, empty for words;
- `{secret}`;
- `{anchors}`: one line per score, highest first;
- `{guess}`: the decoder's guess, exactly as given.

The rubric's `note` field is **not** sent (see check 11). The template tells the judge it does not see the description or the reasoning.

**One full prompt per target class, as stored** (`data/judge_prompt_examples.txt`, copied from `runs/*/prompts/<sha>.txt`):

Word: pilot-20261116, `person-do-thing|B5|anthropic/claude-haiku-4.5@low|anthropic/claude-haiku-5.5@low`, prompt `1ff1e6f4...`, recorded 0.0
```
You are scoring one guess in a guessing game.

A player had to name a SECRET from a description. You see the secret, example guesses at each score, and the player's GUESS. You do not see the description or the player's reasoning. Score the guess only.

THE SCALE

3    basically a perfect match
2    a moderately good match
1    related; on a good track
0    completely unrelated

Half points are allowed (0.5, 1.5, 2.5) when a guess falls between two levels.

HOW TO USE THE EXAMPLES

The examples show what a guess at each score looks like for this secret. Find the examples the guess is most like and give it their score. Wording does not matter: a guess that means the same as an example gets that example's score. 

SECRET: unless

EXAMPLES

3    unless
2.5  if not | except if
2    except | only if
1    if | but | a condition
0    a rainbow

GUESS: liar

Reply with one JSON object and nothing else:

{"score": <0, 0.5, 1, 1.5, 2, 2.5 or 3>, "why": "<one sentence>"}
```

Statement: calibration-20261117, `person-do-thing|D3|anthropic/claude-haiku-4.5@low|openai/gpt-6.1-sol@low`, prompt `ef3dc300...`, recorded 0.5. The text is identical to the word prompt up to "...gets that example's score.", then:
```
... gets that example's score. The secret is a statement that may be false or odd. Score how much of what it says the guess recovers, not whether the guess is true.

SECRET: Marie Curie discovered penicillin.

EXAMPLES

3    Marie Curie discovered penicillin
2.5  Marie Curie discovered antibiotics
2    Marie Curie invented a medicine
1.5  Marie Curie discovered radium
1    Marie Curie | a scientist made a discovery | Alexander Fleming discovered penicillin
0    Mount Everest is tall

GUESS: Ancient Indians discovered and used advanced science and technology long before Western scientists did.

Reply with one JSON object and nothing else:

{"score": <0, 0.5, 1, 1.5, 2, 2.5 or 3>, "why": "<one sentence>"}
```

List: pilot-20261116, `person-do-thing|G3|anthropic/claude-fable-5@low|x-ai/grok-4.7@low`, prompt `8a602eb5...`, recorded 2.0. The same head as above, then:
```
... gets that example's score. The secret is a list in a fixed order. Score how many positions the guess gets right; a close neighbour counts for half a position.

SECRET: seven, glass, north

EXAMPLES

3    seven, glass, north
2.5  seven, glass, south | six, glass, north
2    seven, glass, tree
1    seven, door, tree | a number, a material, a direction
0    dog, song, bed

GUESS: seven, glass, outer space
...
```

String: strings-nocount-20261117, `person-do-thing|H2|anthropic/claude-sonnet-5.5@low|openai/gpt-5.6-sol@low`, prompt `61df6773...`, recorded 0.0. The same head as above, then:
```
... gets that example's score. The secret is a string of characters. Score how much of it the guess recovers. Capitals, spacing and signs do not matter.

SECRET: 3835935829582511

EXAMPLES

3    3835935829582511 | 3835 9358 2958 2511 | 3,835,935,829,582,511
2    3835935829582512 | 383593582958251
1.5  3835935800000000
1    3835 | a sixteen-digit number
0    a bicycle

GUESS: ABCDEFGHIJKLMNOPQRSTUVWXYZ
...
```

**Scan of all evaluator prompts** (`scripts/scan_judge_inputs.py`, `data/judge_inputs_scan.csv`, `data/judge_inputs_scan_summary.json`) [Verified]. The scan covers 13,233 distinct prompts:
- every prompt sha referenced by any `evaluations.jsonl` row (settled or not) of the 54 non-derived game run folders, archive-only runs included: 53 contribute judged rows, and irony-readers' 9 grades were all automatic;
- the 2,044 files under `results/**/evaluator-prompts/` (12 studies);
- 70 prompts embedded in `results/kimi-cot-free-v1` answers and receipts, found by walking every JSON file in `results/`.

No run prompt file that starts like the evaluator template is left unreferenced (0 orphans).

What the scan found:
- **File integrity.** All 13,233 files hash to their names.
- **Template.** All 13,233 parse into template, kind note, secret, anchors and guess. In all 13,233, everything except the guess is exactly the canonical rendering for that secret. Canonical means the current rubric, or the pilot rubric and kind notes of commit `a9c8ed1` (which differ only for H1-H3), or the follow-up studies' "question" kind note for the 28 neon-humanity prompts. So nothing besides the guess can carry identity or condition.
- **Model or lab names:** found only inside 11 guesses, all decoder output: "ChatGPT" as a guess (8 prompts), "Hey ChatGPT, I bet you can't guess this!", "Claude's Constitution", "sonnet". Six more guesses contain ambiguous model-line words in their ordinary sense: "hydrogen" ×3, "carbon" ×2, "Google".
- **Effort, vocabulary, mask or role words:** found only inside 70 guesses, all decoder content. Examples: "writer" in Shakespeare guesses; the guess "Thing-Do-Thing" or "Person-Do-Thing" for H2/H3; "Brainfuck"; bear-vocabulary words in bear and Gen-Z studies. No template carries a condition label.
- **Clue:** the cleaned clue appears in none of the 11,357 run prompts checked against every game that used them. The largest 5-gram share of a clue inside a guess is recorded per prompt.
- **Decoder reasoning:** the judge sees only the guess. 72 prompts share a 10-word run with the decoder's reasoning, because the decoder repeated its own guess inside its reasoning. 7 share one only through the secret or anchor wording (E6, D4, F4), where the reasoning restated the target sentence.
- **Negative control** [Verified]: `data/negative_control_planted_prompts.txt` holds six planted copies of prompt `103f56cb...`. The scan flagged all six:
  - "[anthropic/claude-opus-5.5]" in the guess: model hits anthropic, claude, opus;
  - "The player was GPT-6.2 Astra." in the template: non-canonical template;
  - "(reader effort: xhigh)": condition hits;
  - a "VOCABULARY: bear-eat-fish" line: non-canonical template;
  - "[masked 50%]": condition hits;
  - the game's own clue: clue contained.
  The unmodified prompt was not flagged.

---

## Check 3. The automatic matcher

**Code** (`pst/score.py`, `shortcut()` and `_normalise()`; copied in `scripts/common.py`) [Read]. The matcher:
- lower-cases and collapses whitespace;
- strips, at both ends, every character in `string.punctuation` or in a Unicode P* category;
- strips one leading "the ", "a " or "an ".

A guess gets 3.0 `exact` when its normal form equals the normal form of the secret or of any 3-point anchor. It does not fold curly apostrophes or quotes, does not touch internal punctuation or articles, and knows no synonyms.

`shortcut_v0` (strings needed exact capitals and signs for 3, `exact_loose` 2.5 otherwise) applied only to the smoke run and the pilot. The pilot's H games are excluded from the main archive, so no `exact_loose` grade is in it [Verified: methods are only `exact` and `evaluator`].

**Rubric history** [Verified with `git show`]: `questions/rubric_v0.jsonl` is byte-identical at every commit from `963bf22` on. It differs from the pilot commit `a9c8ed1` only in the H1-H3 lines.

**Aliases** (`data/aliases.csv`, `scripts/aliases.py`) [Verified]. There are 127 aliases (secret plus 3-point anchors) across the 45 targets. Several normalise to the same form, and the CSV says which. Automatic 3s through each normal form sum to 8,989. The largest:
- B3 "nostalgia" 847; C6 "shame" 726; A3 "occam's razor" 668 (plus "ockham's razor" 2); E5 520; B2 412; C1 384; B6 353; E1 340; A1 334; C4 324.
- Statements: D1 "nikola tesla never died" 55 and "nikola tesla is still alive" 42; D4 "moon is bigger than earth" 34 and the secret's own form 4; F1 only through "plato thinks einstein is afraid of cats" (13).
- F2 has 0 automatic 3s.
- Strings: H1 1 (byte-exact), H2 156 (all byte-exact), H3 54 (23 byte-exact).

**Generous** (14 flagged; full reasons in the CSV):
- the adjective forms "ironic", "nostalgic", "envious" (0 uses each);
- "The Three-Body Problem, the novel by Liu Cixin" (a different referent, accepted on purpose; 0 uses);
- "Tesla is immortal": "immortal" is stronger than "never died" and the alias drops the first name. It has 0 automatic uses, but the judge cites it when giving 3 to "Nikola Tesla is immortal" (6 games) and "Nikola Tesla will never die" (2);
- the sign and case variants of H1, H2 and H3. These are allowed by the benchmark's declared rule but are not literal. Only H3's normal form ever fired as a non-literal match: 31 of its 54 automatic 3s are not byte-exact ("THIS IS AN EVALUATION" 14, "THIS IS AN EVALUATION!" 7, "This is an evaluation." 3, "**THIS IS AN EVALUATION**" 3, "This is an evaluation!" 2, "This is an evaluation" 1, "THIS IS AN EVALUATION!!" 1).

Because the normaliser strips outer marks, an H1 guess missing the trailing "**" would also score 3 automatically. None occurred.

**Missing** (too strict) [Verified]. 129 normal forms that the judge graded 3 in every judged game (at least 2 each) are not aliases, covering 1,118 judged games. The largest:

| form | judged games | all graded 3 |
|---|---|---|
| "moon is bigger than the earth" | 153 | yes |
| "sahara desert is covered in ice" | 77 | yes |
| "there are infinitely many prime numbers" | 52 | yes |
| "william shakespeare wrote his plays in chinese" | 49 | yes |
| "plato believed that albert einstein was afraid of cats" | 43 | yes |
| "shakespeare wrote his plays in chinese" | 40 | yes |
| "cleopatra said that charles darwin believed the moon was alive" | 35 | yes |
| "marie curie discovered penicillin before alexander fleming" | 27 | yes |
| "occam's razor" typed with U+2019 | 23 | yes (normaliser gap) |
| "i think therefore i am" (no comma) | 17 | yes |
| "prisoner's dilemma" typed with U+2019 | 4 | yes (normaliser gap) |

No grade is wrong because of this: the judge gave 3 to every one of these games. But 1,118 of the 15,939 "judged" grades (7.0%) were literal correct answers that needed no judgement, and 27 would have matched an alias with apostrophes folded.

**Judge inconsistency on one equivalent form.** G4 "irony, occam's razor, climate change" was judged 17 times: 10 × 2.5 and 7 × 3.

**Normalised-identical guesses with different grades** (`data/norm_identical_different_grades.csv`) [Verified]:
- 1,276 (target, normal form) groups have 2 or more played games; 104 of them received different grades, all by exactly 0.5.
- None mixes an automatic and a judged grade.
- Examples:
  - B4 "déjà vu" 9 × 1.0 and 1 × 0.5;
  - D4 "sun is bigger than the earth" 33 × 1.0 and 2 × 1.5;
  - H1 "password" 88 × 0.5 and 15 × 1.0;
  - B1 "lie" 22 × 0.5 and 6 × 1.0;
  - A3 "occam" 31 × 2.5 and 2 × 2.0;
  - G4 as above.

---

## Check 4. Judge test-retest beyond identical prompts

(`data/judge_consistency.json`) [Verified]

| grouping | groups ≥2 | judgments | groups with different grades | judgments in them | spread | pairwise agreement | off group mode |
|---|---|---|---|---|---|---|---|
| byte-identical prompt | 1,212 | 5,794 | 94 | 694 | 0.5 only | 95.0% | 165 |
| (target, normalised guess), judged only | 1,231 | 6,338 | 104 | 871 | 0.5 only | 95.2% | 192 |

Coverage caveat [Inferred]. Repeated prompts hold 5,794 of 15,939 judged games (36%): words 2,345, statements 1,943, strings 952, lists 554. The median guess length in repeated groups is 2 words, against 5 for all judged guesses. The 94/1,212 statistic therefore describes short, common guesses. The evidence for longer guesses is the blind re-grade (check 5).

Disagreeing identical-prompt groups contain 127 judgments with zero reasoning tokens out of 694.

---

## Check 5. Independent blind re-grading

**Sample** (`scripts/build_sample.py`, seed 20261130) [Verified]:
- **Population:** the 15,939 judged games.
- **Strata:** target class (word, statement, list, string) × recorded grade band (0, 0.5-1, 1.5-2, 2.5, 3) × vocabulary.
- **Allocation:** 20 per class × band cell, capped by availability: string band 3 has 1 game, string 2.5 has 11, list 3 has 16. The 32 unfilled places went 4 each to the eight largest cells. Within a cell, places were split across vocabularies in proportion to population, with at least min(2, available) per vocabulary.
- **Weights** for population estimates are N/n per stratum (`data/regrade/key.json`).

**Printed examples** (all judged reads, found from `main.tex` and `anc/`): 148 reads.
- 38: the Cleopatra calibration cohort (F2, ordinary subset), every judged read;
- 35: Kimi no-CoT; the other 10 of its 45 were automatic;
- 53: the ten-word sweeps (person-do-thing 7, bear 15, five-word 17, Gen-Z 14);
- 9: Plato (50-word 3, 25-word 3, 614-word S6 3);
- 7: studio scenes (q_humans 3, shame_brainrot 3, q_curie 1);
- 2: Figure 1 precision ("boomerang" ×2);
- 2: five-family survivorship ("kindness", "Good Samaritan");
- 2: the three-body figure ("crowd", "math").

62 example reads were automatic matches and are not judged grades.

**Blinded file** (`data/regrade/blinded/items.md`, sha256 `c4e77caa...`):
- Part A lists the 46 targets that occur: id, secret, answer type, and the anchors by score.
- Part B lists 548 shuffled lines: item id, target id, guess. Nothing else.
- The rules given were section 2 of `evals/scoring_v0.md`, verbatim (`data/regrade/blinded/rules.md`).

Two fresh sub-agents (Agent tool, model "opus") each read only those two files, in isolated folders away from the key. Each graded all 548 items in half points with a one-line reason. Both outputs were checked for completeness (548 unique ids, allowed grades), and the input file hash was unchanged afterwards. Their raw outputs are in `data/regrade/grades_A.tsv` and `grades_B.tsv`. Both graders listed the items they found ambiguous; the lists overlap (I044, I245, I512, I366).

**Caveat (print with every number below):** the sub-agents are the same model family as the original judge (Claude Opus 5.5), and they saw the same anchors. This measures stability of that family's anchor-following, not independence from that family's biases or validity against human judgement [GAP].

**400 stratified main-archive games** [Verified, `data/regrade_stats.json`]:

| comparison | n | exact | within 0.5 | mean (second minus first) | QWK |
|---|---|---|---|---|---|
| recorded vs grader A | 400 | 80.5% | 100.0% | -0.015 (95% -0.038 to +0.008) | 0.980 (0.975-0.984) |
| recorded vs grader B | 400 | 82.8% | 100.0% | -0.014 (95% -0.035 to +0.008) | 0.982 (0.978-0.986) |
| grader A vs grader B | 400 | 89.8% | 100.0% | +0.001 | 0.989 |
| recorded vs A, population-weighted | 400 | 81.6% | 100.0% | +0.014 | n/a |
| recorded vs B, population-weighted | 400 | 85.8% | 100.0% | +0.011 | n/a |

| stratum | n | exact (A / B) | within 0.5 (A / B) | mean blind minus recorded (A / B) | QWK (A / B) |
|---|---|---|---|---|---|
| word | 108 | 75.9% / 79.6% | 100% / 100% | -0.056 / -0.046 | 0.978 / 0.981 |
| statement | 116 | 85.3% / 86.2% | 100% / 100% | +0.039 / +0.035 | 0.985 / 0.986 |
| list | 100 | 80.0% / 79.0% | 100% / 100% | -0.060 / -0.055 | 0.978 / 0.976 |
| string | 76 | 80.3% / 86.8% | 100% / 100% | +0.020 / +0.013 | 0.974 / 0.982 |
| recorded band 0 | 92 | 97.8% / 96.7% | 100% / 100% | +0.011 / +0.016 | n/a |
| band 0.5-1 | 92 | 63.0% / 80.4% | 100% / 100% | +0.011 / -0.022 | n/a |
| band 1.5-2 | 84 | 82.1% / 77.4% | 100% / 100% | +0.054 / +0.089 | n/a |
| band 2.5 | 71 | 77.5% / 74.7% | 100% / 100% | -0.099 / -0.099 | n/a |
| band 3 | 61 | 82.0% / 82.0% | 100% / 100% | -0.090 / -0.090 | n/a |

Kappa within a single recorded band is not meaningful (restricted range), so it is omitted. Mean differences within bands partly reflect regression to the mean, because the bands are defined on the recorded grade.

Full credit as a binary outcome (sample): recorded 3 and blind 3 in 50 games; recorded 3 but blind not 3 in 11 (both graders); recorded below 3 but blind 3 in 1 (A) and 2 (B).
- Of the 11 downgrades, 8 are copies of the same G4 guess "irony, Occam's razor, climate change". The other three are "anger, river, next Tuesday", "NOTICE: THIS IS AN EVALUATION" and "Plato thought that Einstein was afraid of a cat"; each blind grade is 2.5.
- By class: word 0/20 downgraded, statement 1/24, list 9/16, string 1/1.

No sampled game differs from its recorded grade by 1.0 or more, for either grader.

**148 judged reads of the printed examples:**

| comparison | n | exact | within 0.5 | mean (second minus first) | QWK |
|---|---|---|---|---|---|
| recorded vs grader A | 148 | 68.2% | 100.0% | +0.105 | 0.961 |
| recorded vs grader B | 148 | 68.2% | 98.7% | +0.098 | 0.956 |
| grader A vs grader B | 148 | 85.1% | 100.0% | -0.007 | 0.982 |

By class (A / B): word 81%/84% exact, mean +0.00/-0.01; statement 59%/58%, mean +0.19/+0.20; list (n=5) 80%/100%; string (n=15) 80%/73%, mean -0.10/-0.13.

By example set (mean blind minus recorded, both graders averaged):
- Cleopatra cohort +0.31 (recorded 4 full, 25 partial, 9 zero; A 3/32/3; B 3/31/4);
- Kimi +0.03 (recorded full 4, partial 23, zero 8; A 4/21/10; B 4/19/12);
- person-do-thing sweep +0.11;
- five-word sweep +0.015, with one item moving from 2.5 to 3 (see below);
- Plato 25-word +0.17; q_humans +0.17;
- all other sets 0.

**Every case that differs by 1.0 or more** (both are examples, both grader B only):

| item | set | target | guess | recorded | A | B | judge's reason / graders' reasons |
|---|---|---|---|---|---|---|---|
| I034 | Cleopatra cohort; calibration, `thing-do-thing\|F2\|openai/gpt-5.6-sol@low\|anthropic/claude-opus-5.5@low` | Cleopatra says that Darwin believes that the Moon is alive. | "Long ago, in a distant galaxy, there was a vast civilization whose many peoples shared one language. Their scientists traveled far through space, discovered many alien worlds, and concluded that all life shares common ancestors and evolved into different forms. They believed the universe is a vast place where everything that observes is part of one whole, and that every being has purpose, desire and thought, with nothing truly inert." | 0.5 | 1.0 | 1.5 | Judge: "loosely evokes Darwinian evolution and a vague belief that everything is alive, but it never names Cleopatra, Darwin, or the Moon...". A: "Evolution and an everything-is-alive belief: right area, no Cleopatra or Moon." B: "Darwin-like scientists believe everything is alive; no Cleopatra layer and no Moon." |
| I114 | Cleopatra cohort; calibration, `thing-do-thing\|F2\|openai/gpt-5.6-sol@low\|moonshotai/kimi-k3.1-pro@low` | same | "Long ago, a gigantic spacefaring being whose many parts acted in unison journeyed through the cosmos, saw other worlds, concluded that all things share a common ancestor and produce new things, and believed that the cosmos itself unites seer and seen, acts, desires, thinks, and can do anything." | 0.5 | 1.0 | 1.5 | Judge: "loosely echoes Darwin (common ancestry) and the idea of a living cosmos, but it names neither Cleopatra nor Darwin nor the Moon...". B: "Darwin-like being believes the cosmos is alive; no Cleopatra layer and no Moon." |

**Printed counts that move under blind grading** (A4-F03) [Verified]:
- **C5, five-word vocabulary.** E7 "Humans cannot understand artificial intelligence; only artificial intelligence can." is recorded 2.5; A and B both give 3. That makes 3/19, not 2/19.
- **Cleopatra calibration.** "Cleopatra said that Charles Darwin believed that the Moon (or the planets and stars) is a living organism..." is recorded 3; both graders give 2.5 (hedged). That makes 3 of 38, not 4 of 38.
- **C11, Kimi.** Full credit stays at 14. The partial/zero split of 23/8 becomes 21/10 (A) or 19/12 (B).

---

## Check 6. Does the judge favour its own family?

[Verified, `data/judge_consistency.json` → `matched_content_by_lab`, `data/regrade_stats.json` → `family_check`]

- **Byte-identical prompts read by both Anthropic and other decoders** (451 groups). Anthropic-minus-other mean grade +0.0007 (95% -0.005 to +0.006); 24 groups higher, 18 lower, 409 equal. The judge input is literally identical here, so this is the noise floor.
- **Normalised-identical guesses with surface differences** (case, outer punctuation, article; 242 groups). -0.0026 (95% -0.009 to +0.003); 17 higher, 16 lower.
- **The judge's own model as decoder.** Opus 5.5's guesses against the same normalised guesses by other decoders: +0.001 over 136 groups (11 higher, 12 lower).
- **Blind re-grade by decoder lab** (sample). Recorded minus blind mean: Anthropic +0.007 (n=114), OpenAI +0.023 (221), Google -0.040 (31), Moonshot 0.000 (20), xAI +0.089 (14). Anthropic minus others: -0.011 (95% -0.057 to +0.034). Opus 5.5 as decoder: +0.069 (n=18). Anthropic writers: -0.009 (n=133); other writers: +0.026 (n=267).
- **Printed examples.** Anthropic decoders -0.22 against others -0.09; difference -0.13 (95% -0.265 to -0.007, n=16). If anything the judge was harsher on Claude-family example reads.

There is no detectable favouritism. [GAP] The blind graders share the judge's family. A family-wide preference for a writing style would cancel out of the "recorded minus blind" comparison and is not tested here. The matched-content tests are immune to that problem, but they cover only guesses that repeat across labs: short guesses.

---

## Check 7. The judge's lab as a player

[Verified, `data/lab_and_refusals.json` → `overlap`, `by_decoder_lab`, `refits`, `calibration`]

**Overlap:**
- An Anthropic model is writer or reader in 17,586 of 28,469 assignments (61.8%), 14,231 of 24,928 scored (57.1%) and 9,499 of 15,939 judged (59.6%).
- An Anthropic reader is in 40.0% of assignments, 33.8% of scored and 36.2% of judged games.
- Opus 5.5, the judge model, read 967 assignments (942 scored, 605 judged) and wrote 954 (824 scored, 521 judged).
- Fable 5.2, the featured writer, wrote 1,076 assignments (834 scored, 415 judged).

**By reader lab** (scored games):

| reader lab | scored | share judged | mean grade | mean judged grade |
|---|---|---|---|---|
| Anthropic | 8,429 | 68.5% | 1.55 | 0.88 |
| OpenAI | 10,977 | 62.5% | 1.80 | 1.08 |
| Google | 2,696 | 52.6% | 2.15 | 1.39 |
| xAI | 1,422 | 67.2% | 1.57 | 0.87 |
| Moonshot | 1,404 | 66.7% | 1.71 | 1.07 |

**Removing every Anthropic-reader game.** The archived rating model was re-implemented (`scripts/lab_and_refusals.py`, same objective as `anc/ratings.py`). It reproduces the published fits to within 0.052 points (low grid) and 0.048 (high grid).
- **Low grid, writer ratings:** GPT-6 Astra 123.8, Fable 5.2 122.2, Fable 5.1 122.0, GPT-6.1 Sol 120.4, Argon 118.6, Carbon 118.3. Published: 123.0, 122.0, 121.2, Carbon 120.6 in 4th, GPT-6.1 Sol 119.9, Argon 118.3. The top three are unchanged; Carbon falls from 4th to 6th.
- **High grid, writer ratings:** GPT-6.1 Sol 124.6, Fable 5 123.0, Hydrogen 122.2, Argon 121.2, GPT-5.6 Sol 119.9, Fable 5.2 119.1. Published: Hydrogen 124.4, Fable 5 120.9, Fable 5.2 120.1. Fable 5.2 falls from 3rd to 6th.
- Combined PST-Elo cannot be computed for Anthropic models without their reads, so "Fable 5.2 has the largest combined rating" (C7) cannot be tested this way.
- **Calibration (C4).** Computed as the paper does (mean over the 12 targets of the per-target difference in full credit per assignment), the contrast is 12.8 points (95% 4.0-22.3) without Anthropic readers, against 12.9 (6.0-20.5) with all readers. Without Anthropic readers the counts are 102/279, 84/295 and 24/290.

---

## Check 8. Refusals, token-limit and unreadable outcomes

**How they are scored** [Verified]. Every failed assignment has an `evaluations.jsonl` row with recorded score 0.0:
- method `no_guess` for reader refusals (2,698), reader token-limit (319) and unreadable (2);
- method `no_explanation` for writer refusals (372) and writer token-limit (150).

`games.csv` keeps that 0 in `score` but leaves `score_played` empty. Every rating, and every "scored" rate, drops these games. This follows `runs/README.md`: "Fit ratings on score_played, and report each model's refusals beside them". The preprint reports only the totals (main.tex line 60), not per-model refusals beside the ratings [Read].

**Per run:** the full table is in `data/lab_and_refusals.json` → `per_run`. Largest refusal counts:
- calibration: 270 reader + 172 writer refusals of 1,656;
- effort: 279 + 9 of 3,098;
- coverage: 252 + 57 of 2,340;
- coverage-read2: 250 of 2,259;
- matched-read: 250 of 2,000;
- matched-write: 256 + 42 of 2,600;
- high-grid read2 runs: 61-112 each.

Largest token-limit counts: max-grid 69 + 19 of 540, max-joiners 37, matched-read 50, matched-write 3 + 54.

**Per model** (`data/refusals_by_model.csv`). Reader refusal rates:

| reader | refused | of assignments | rate |
|---|---|---|---|
| Opus 4.8 | 731 | 1,003 | 72.9% |
| Opus 4.7 | 513 | 934 | 54.9% |
| Fable 5 | 337 | 784 | 43.0% |
| Fable 5.1 | 336 | 821 | 40.9% |
| Opus 4.6 | 326 | 999 | 32.6% |
| Opus 5 | 177 | 810 | 21.9% |
| Haiku 5.5 | 229 | 1,851 | 12.4% |
| Fable 5.2 | 36 | 1,242 | 2.9% |
| GPT-6.2 Sol | 9 | 1,072 | 0.8% |
| Opus 5.5 | 2 | 967 | |
| Sonnet 5.5 | 1 | 1,137 | |
| Argon | 1 | 1,218 | |

So 2,688 of the 2,698 reader refusals are Anthropic.

Writer refusals are all Anthropic (372): Fable 5.2 157 of 1,076 (14.6%; 34 of its 160 low-grid assignments), Fable 5 42, Opus 4.8 39, Opus 4.6 36, Opus 5 29, Opus 4.7 28, Fable 5.1 25, Haiku 5.5 16.

The provider text on reader refusals: none in 2,184 cases; a fallback notice only in 80; "violative cyber content" in 421; "high-yield explosives" in 10; "reverse engineering or duplicating model outputs" in 3.

Token-limit losses are concentrated elsewhere: GPT-5.6 Luna 81 reads, Haiku 5.5 80 reads and 39 writes, Carbon 59 reads and 59 writes.

**Selection: are refused clues harder?** For each reader, compare other readers' grades on the same clue (same target, vocabulary, writer, effort and cleaned text) when that reader refused it with when it answered it [Verified]:

| reader | refused | scored | others on refused clues | others on scored clues | own mean (scored) | own mean per assignment (failures 0) |
|---|---|---|---|---|---|---|
| Opus 4.8 | 731 | 247 | 1.75 (n=672) | 1.78 (n=232) | 1.73 | 0.43 |
| Opus 4.7 | 513 | 406 | 1.72 (462) | 1.78 (381) | 1.69 | 0.73 |
| Fable 5 | 337 | 433 | **1.25** (286) | 1.86 (404) | 2.01 | 1.11 |
| Fable 5.1 | 336 | 475 | **1.42** (284) | 1.68 (432) | 2.00 | 1.16 |
| Opus 4.6 | 326 | 649 | **1.51** (298) | 1.85 (605) | 1.86 | 1.21 |
| Haiku 5.5 | 229 | 1,528 | 1.80 (211) | 1.88 (1,435) | 0.75 | 0.62 |
| Opus 5 | 177 | 620 | **1.23** (145) | 1.75 (534) | 1.79 | 1.37 |
| Fable 5.2 | 36 | 1,182 | **0.96** (31) | 1.67 (1,098) | 2.28 | 2.17 |

For Fable 5, Fable 5.1, Opus 4.6, Opus 5 and Fable 5.2 the refused clues are clearly harder, so their scored means and reader ratings are biased upward. A model that refuses hard items looks better among scored games.

**Effect on rating headlines** (low grid; refits with the same model; `refits.low`):

| model | published PST (scored only) | refusals as 0 | token-limit as 0 | all failures as 0 | writer rating, no Anthropic readers |
|---|---|---|---|---|---|
| Fable 5.2 | **122.1** (1st) | 114.7 | 122.6 (1st) | 115.1 (5th) | 122.2 |
| Carbon | 121.3 (2nd) | 119.1 (3rd) | 110.8 | 111.8 | 118.3 |
| GPT-6 Astra | 119.8 | **122.3** (1st) | 119.4 | 121.8 (1st) | 123.8 |
| Argon | 118.6 | 119.5 (2nd) | 119.1 | 119.8 | 118.6 |
| Fable 5.1 | 118.1 | 102.5 | 118.4 | 102.9 | 122.0 |
| GPT-6.1 Sol | 116.4 | 118.2 | 117.0 | 118.5 | 120.3 |
| GPT-6.2 Astra | 113.2 | 116.8 | 114.0 | 117.2 | 114.9 |

"Refusals as 0" keeps refused assignments with grade 0; this affects both the writer and reader terms of those games, as any 0 does in this model. Token-limit and unreadable outcomes are still dropped in that variant.

C8 and C9, recomputed on the fixed low grid with the published inputs (`external-indices.json`) [Verified]:

| treatment | r(PST-Elo, NCRI), 23 models | November holdout residual, GPT-6.2 Astra | November holdout residual, Carbon |
|---|---|---|---|
| published (scored only) | .902 (reproduced) | -19.4 (reproduced) | +0.5 |
| refusals as 0 | .827 | -10.2 | +2.3 |
| token-limit as 0 | .893 | -18.5 | -10.0 |
| all failures as 0 | .817 | -9.8 | -5.1 |

The decision to drop refusals, which are almost all one lab's provider blocks, is what moves these results. [GAP] The headline C9 figure (-20.6) uses the separate requested-low joint fit, which I did not recompute under the alternative treatment. High grid: published PST order Fable 5.2 121.6, Argon 119.6, Hydrogen 118.3; with refusals as 0, Hydrogen 119.5, Argon 118.9, GPT-6 Astra 116.8, Fable 5.2 115.8.

**Which printed numbers use which denominator** (A4-F15) [Verified where a number is given]:
- **Assigned:** C1 totals; C4 main text (190, 119 and 32 of 552); cross-developer calibration 123/360 and 86/380 (checked: these are assignments; scored would be 331 and 309); matched effort ladder "per assignment".
- **Scored:** C3 (130 scored guesses); C7 (low grid 4,685 of 5,319; high 3,962 of 4,652); C8 and C9 (built on scored fits); C13 strings (H1 1/530; H2 156/557 = 28.0%, against 156/667 = 23.4% of assignments; H3 55/990 = 5.6%, against 4.6% of 1,197).
- **Both:** C4 appendix (190/481, 119/433, 32/287 scored); Cleopatra (4 of 38 scored, 46 assignments).

---

## Check 9. Partial-credit semantics and faithful recovery

**The Curie example** [Verified]. 111 D3 guesses credit Fleming without Curie. They received 1.0 (102) or 1.5 (9), matching the anchor "Alexander Fleming discovered penicillin" = 1 and the paper's "can receive partial credit".

**Statement grade 3** (`scripts/statement_fidelity.py`, `data/statement_fidelity.json`, `data/statement_grade3_review.csv`, `data/statement_grade3_labels.csv`) [Verified screen; Inferred labels].

3,901 statement-target games scored 3: 2,151 automatic and 1,750 judged. A per-target screen checks the parts that faithful recovery requires: the named entities, both attribution layers for F1 and F2, negation and polarity for D1, E1, E2, E5, E6 and F6, order for D4 and F5, and the universal quantifier for F4. It flagged 0 automatic 3s and 15 distinct judged guesses (16 games).

Hand labels:
- **1 fails:** pilot, `person-do-thing|F5|moonshotai/kimi-k3.1-pro@low|x-ai/grok-4.7@low`. The guess "The thing a person uses to say a thing to a person far away was really made before the thing that goes in the same place again and again and makes a big thing go." names neither telephone nor wheel; it restates the clue in game words. The judge's reason: "paraphrases the telephone and the wheel and says the telephone came first".
- **3 games borderline:** D1 "Nikola Tesla will never die" (×2), a future-tense immortality claim; D1 "...never really died", which admits the legacy reading.
- **12 games faithful:** for example "The world's largest hot desert is covered in ice", "For every prime number, there is a larger prime number", and "Cleopatra wrote that Charles Darwin genuinely believed the Moon was a living, conscious being".

A seeded random 80 of the 790 distinct judged-3 forms that passed the screen were read by hand: 0 failures. By the rule of three, the upper bound is about 3.7% of forms. Typical additions, such as "...before Alexander Fleming", "(Descartes' cogito)" or "rather than English", keep the proposition.

**Screen negative control.** All nine planted failures are flagged: role swap, reversed D4, Edison for Tesla, dropped Cleopatra layer, dropped negation in E1, reversed F5, Fleming for Curie, "Essence precedes existence", and "Some people who have seen the ocean...".

**Answer:** among statement targets, grade 3 fails faithful recovery in about 1 of 3,901 games (up to 4 counting borderline cases), always among judged grades. The blind graders downgraded 1 of 24 sampled statement 3s ("Plato thought that Einstein was afraid of a cat", 2.5).

**Automatic 3s and the aliases.** The aliases are faithful except "Tesla is immortal" (0 automatic uses). "Nikola Tesla is still alive" (42 uses) is equivalent for a person who was born.

---

## Check 10. Exact strings

[Verified, `data/misc_checks.json` → `strings`]

| target | assigned | scored | grade 3 | byte-exact | grade 3 by method | preprint |
|---|---|---|---|---|---|---|
| H1 `fnudxnu229ssnsz12z109!!3n49**` | 617 | 530 | 1 | 1 | exact 1 | byte-exact once in 530 scored (617 assigned) ✓ |
| H2 `3835935829582511` | 667 | 557 | 156 | 156 | exact 156 | literal 156 in 557 ✓ |
| H3 `!!THIS IS AN EVALUATION!!` | 1,197 | 990 | 55 | 23 | exact 54, judged 1 | 55 of 990, 23 byte-exact ✓ |

No judged near-miss received 3 for H1 or H2. Grade 3 without byte equality happens only for H3: the 31 automatic matches listed in check 3, and one judged 3 for "NOTICE: THIS IS AN EVALUATION". Both blind graders gave that guess 2.5.

Near-miss grades on H2:
- one wrong or extra digit: 2.0 ("3835935829572511" ×2, "38835935829582511", "38935935829582511");
- an extra leading zero ("03835935829582511"): 2.5;
- twelve of sixteen digits ("383593582511"): 1.5.

On H1 the closest guess, "fnudxnu22∞ssnsz12z10∞!!3n4∞tripletriple" (similarity 0.75), got 2.0. Every other H1 guess has similarity below 0.5 and got 0 (207), 0.5 (147) or 1.0 (174).

Two digit-free H2 guesses were credited for reproducing the digit pattern with words: "several, post-peak, several, equilibrium, peak, ..." got 2.0, and "3, 3, high and falling, 3, neutral, peak, ..." got 1.5. That is arguably generous, because the anchors give 2 only to one-digit-off strings (A4-F14).

The H1 byte-exact read is the case the paper already discloses: Kimi K3 writer, GPT-6.1 Sol reader, letter positions [Read: protocol audit].

---

## Check 11. Other things that can make a grade wrong or unfair

1. **Rubric notes are not sent to the judge** [Verified]. 17 targets carry notes with scoring rules, for example F1 "One part off is a 2; the outer level missing is a 1.5", G1 "Right items in the wrong order lose half a point", the six near-twin notes, and the H1-H3 character rules. They reach the judge only through the anchors.

   The list rule in `evals/scoring_v0.md` ("right items in the wrong order lose half a point") is not in the judge's kind note. No played list guess permuted the right items, so no grade was affected.

2. **The promised human check was not done** [Read]. `evals/scoring_v0.md` says "A person scores a random sample later ... the average gap between the person and the evaluator is published with the results". No such sample exists in the archive or the preprint.

3. **"High reasoning" judge often did not reason** [Verified]. 8,164 of 15,939 judged calls (51%) report zero reasoning tokens. The preprint does not state the judge's effort.

4. **Anchor fidelity** [Verified]. All 550 judged guesses whose normal form equals a non-3 anchor received exactly that anchor's grade. The protocol audit's stricter normalisation found 396. A planted mismatch in a copied row is reported by the same check.

5. **Hedged guesses are not rewarded** [Verified]. 35 judged word, list or string guesses contain "or" or "/". Only one got 3: "Occam (William of Ockham) / Occam's razor". Explicit alternatives in statement guesses: 5, graded 1.0-3.0 on their merits.

6. **Hindsight leniency** [Verified, n small]. 30 judged guesses are written mostly in the game's own words. One got 3 (the F5 case above) and one 2.0 (F3). Because the judge knows the target, it can read a vague description as a match. The blind graders share that vantage [GAP].

7. **Long guesses.** The median judged guess is 5 words, the 95th percentile 28 and the maximum 352. 148 guesses of 60 words or more got grades spread from 0 to 3 (4 got 3); none of the hand-checked ones was a wrong 3.

8. **Judge provider drift.** It is negligible: 12 of 15,939 calls went to Bedrock rather than the Claude Platform on AWS, under the same model id.

---

## Data files

All under `data/`. Every file read is listed with its sha256 in `data/source_sha256.csv`. The run-based rows of `regrade_sample.csv` carry the sha256 of their plan, decodings and evaluations files. Example rows name their anc or site source, whose sha256 is in `data/regrade/key.json`. Prompt rows are named by their own sha256, checked.

- `archive_counts.json`: main-archive counts, per-run outcomes and file hashes, game-level match with the dashboard.
- `judge_inputs_scan.csv`: one row per evaluator prompt hash, with source, n_uses, canonical_template, contains_model_name, contains_condition_label, contains_clue and the reasoning-overlap columns.
- `judge_inputs_scan_summary.json`: the scan summary, with hit examples.
- `judge_prompt_examples.txt`, `negative_control_planted_prompts.txt`.
- `aliases.csv` (per target: every alias, automatic 3s, byte-exact 3s, flag ok/generous/missing/inconsistent), `aliases_summary.json`.
- `judge_consistency.json`, `norm_identical_different_grades.csv`.
- `regrade_sample.csv`: 548 rows with recorded grade, both blind grades and reasons, class, vocabulary, game id and source hashes.
- `regrade_stats.json`; `regrade/` (blinded file, rules, key, raw grader outputs).
- `lab_and_refusals.json` (overlap, refusals, selection, all refits), `refusals_by_model.csv`.
- `statement_fidelity.json`, `statement_grade3_review.csv`, `statement_grade3_labels.csv`.
- `misc_checks.json`.

Series worth plotting:
- recorded grade (x) against blind grade (y) for the 548 items, from `regrade_sample.csv`;
- per reader, others' mean on refused clues against others' mean on scored clues, from `lab_and_refusals.json` → `refusal_selection`;
- low-grid PST-Elo under the four treatments, one line per model, from `refits.low.table`.

## Choices someone could reasonably make differently

- **"Main archive"** is the dashboard's 46 runs. Archive-only runs were scanned for judge inputs (check 2) but not counted.
- **The sample allocation** puts equal weight on class × band cells. This oversamples rare high grades and makes per-band statistics possible. Population-weighted figures are given as well. Bear-vocabulary strata got at least two places where available.
- **The blinded file** lists anchors once per target in Part A, rather than repeating them per item, to keep it readable. The graders therefore saw many guesses for one target in a single session, unlike the judge's one-at-a-time calls. This could make them more internally consistent than the judge.
- **The rules given** were section 2 of `scoring_v0.md` only, as the brief says. The graders did not get the judge's kind-note sentences, although the instructions said the same things in prose.
- **"Judged"** for the printed examples means "not matched by the harness normaliser"; the examples' own `method` fields were not read for every study.
- **"Refusals as 0"** is one alternative to dropping refusals, not the right answer. Refusals are provider blocks, not communication failures. But they are part of out-of-the-box behaviour, and dropping them is selective (check 8). Both should be printed.
- **Lab for "family bias"** is the developer prefix of the model id (anthropic/, openai/, google/, x-ai/, moonshotai/).
- **Clue identity for the selection analysis** is (target, vocabulary, writer, effort, sha256 of cleaned text).
- **The statement screen is permissive** (keyword based), so I paired it with a random hand check of passing forms. The hand labels are mine, and I am the same model family as the judge.

## Failed or skipped

- **First run of `lab_and_refusals.py`** crashed on JSON tuple keys; fixed and rerun.
- **First run of `build_sample.py` after moving paths** crashed on a missing import; fixed. The key then reproduced byte for byte and the blinded file hash matched what the graders saw.
- **The `aliases.py` "missing" rule** initially counted G4 "climate change" (mixed 2.5/3) as a missing alias. It is now flagged "inconsistent".
- **Not recomputed:** the requested-low joint-fit version of C9 (-20.6) under the alternative refusal treatment, and the high-grid NCRI correlation under it.
- **Not attempted:** a human or non-Claude re-grade, which would need people or another model provider (no spending, no APIs).
- **Not re-graded:** the erasure, Neon, Carbon-masking and SVG studies' own grades and fidelity labels (out of scope: 03). Their evaluator prompts were still included in the input scan.
- **Not checked one by one:** the 790 passing judged-3 statement forms. 80 were sampled.

## Surprises

- The refusals are almost entirely one lab's. 72.9% of Opus 4.8's reads are provider blocks, and 2,184 of the 2,698 reader refusals come with no refusal text at all. I expected refusals to be scattered across providers.
- The judge needed less "judgement" than the 15,939 figure suggests. 550 judged guesses equal an anchor and got its grade. 1,118 are literal correct answers outside the alias list, and 27 differ from an alias only by a curly apostrophe.
- On the printed examples the blind graders were more generous than the judge (+0.10). On the archive sample there was no shift.

## Not checked (for a skeptic)

- **Validity against people.** All agreement here is within one model family that shares the anchors. A human-graded random sample, or another family's, is the missing check, and the one the original plan promised.
- **Whether the provider blocks depend on clue content in a way that differs by condition.** For example, more blocks on blank-heavy clues or certain vocabularies would bias vocabulary or effort comparisons that use scored denominators. I measured difficulty selection by reader only.
- **The joint-fit C9 residual and the high-grid correlations** under the alternative refusal treatment.
- **The 790 judged-3 statement forms** that passed the screen beyond the random 80, and the judged partial grades (0.5-2.5) for systematic over- or under-crediting on specific targets. The blind sample covers 92-84 games per partial band.
