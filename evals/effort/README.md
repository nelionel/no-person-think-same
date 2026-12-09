# Evaluation: what does a higher requested reasoning effort change?

## In brief

- **Claim:** A higher requested effort raises grades, more for writers than for readers.
- **Result:** At high effort instead of low, a writer gains about 9 rating points on matched problems (11 in the global model), a reader about 4 (9).
- **The catch:** A requested effort is an API setting, not an amount of reasoning; the reader's gain is unresolved, and most of the apparent gain at maximum effort is replies cut at the token ceiling.
- **Check it:** `python3 -B evals/effort/check.py`

---

## Details for reviewers

**Code:** `tools/effort_matched.py` (design-based), `tools/global_ratings.py` (model-based).
**Outputs:** `data/analysis/global/effort_effects.json` (`design_based`, `model_based`, `design_vs_model`,
`headline`), `matched_pairs.csv` (one row per pair, so anyone can recompute every number below).
**Audit:** [`audit/12-global-ratings`](../../audit/12-global-ratings/REPORT.md).

### Question

When the same model reads the same message (or writes for the same problem and reader) at a higher requested
effort than low, how much does the grade change? How much of that survives once replies cut at the token
ceiling, and refusals, are counted?

### Design

- **Read panel** (`matched-read-20261117`): the same frozen low-effort message (`encoding_id`) read by the same
  reader model at each of its effort levels, in one session under a 64,000-token ceiling. 29 reader models in the
  run, 28 with at least two levels (Kimi K2.6 read at low only); 16 targets, 55 messages; 1 to 4 blocks of 8 messages
  per model. The messages were drawn from the coverage grid without regard to their scores (their earlier mean grade
  is 0.01 below their items' mean).
- **Write panel** (`matched-write-20261117`): the same writer model on the same problem (target and vocabulary) at
  each of its levels, each message read by the same low-effort reference reader. 28 writer models, 16 targets.
- **No weights.** Means within model, then across models with equal weight ("per model"), and over all pairs
  ("pooled"); post-stratified by target family as a check. 95% intervals from 2,000 bootstrap resamples of problems,
  of models, and of both (crossed); the crossed product bootstrap is conservative for crossed designs (McCullagh
  2000), so a variance-components interval is also given. Restricted to models that have the level; also on the 18
  models with all five.
- **Three measures:** both readings graded; grade with any failure of the varied player counted as 0 ("delivered",
  pairs whose fixed player failed left out); difference in the varied player's own completion (every pair).
- **Replications**, reported separately: `matched-ladder` (16 messages, 7 readers), `matched-repeat-a/b`
  (independent writer draws), and the effort round of 17 November (`effort_read`, `effort_write`: 12 other targets,
  a 32,000-token ceiling above low, low readings from the calibration run).

### Result (grade points on the 0-3 scale; per-model means)

95% intervals: problems / models / crossed.

| contrast | readers, both graded | readers, failures 0 | readers, completion | writers, both graded | writers, failures 0 | writers, completion |
|---|---|---|---|---|---|---|
| medium - low | +0.05 (-0.04, 0.16 / -0.02, 0.11 / -0.07, 0.19); 26 models, 359 pairs | +0.07 | +0.007 | +0.04 (-0.05, 0.10 / -0.06, 0.13 / -0.13, 0.19); 26, 445 | +0.03 | -0.010 |
| high - low | +0.08 (0.02, 0.15 / 0.03, 0.13 / -0.02, 0.19); 28, 376 | +0.06 | -0.027 | +0.18 (0.07, 0.30 / 0.08, 0.28 / 0.01, 0.36); 28, 485 | +0.23 | +0.003 |
| xhigh - low | +0.10 (0.02, 0.18 / 0.03, 0.16 / -0.01, 0.23); 22, 293 | +0.05 | -0.052 | +0.24 (0.10, 0.38 / 0.13, 0.37 / 0.05, 0.48); 22, 369 | +0.30 | +0.006 |
| max - low | +0.15 (0.05, 0.27 / 0.06, 0.24 / -0.02, 0.33); 21, 250 | +0.05 | -0.116 | +0.36 (0.24, 0.45 / 0.23, 0.50 / 0.16, 0.60); 20, 329 | +0.22 | -0.091 |

All on the panels' 16 targets.

- **The token ceiling.** At max, 10.8% of the readers' and 10.4% of the writers' calls in these panels hit the
  64,000-token ceiling (under 2% below max). Counted as 0, the max-low gain falls from +0.15 to +0.05 (readers) and
  from +0.36 to +0.22 (writers); max is no better than high once failures count (readers -0.01, writers -0.02).
- **The global model agrees for writers, not for readers.** On exactly the same graded pairs, the global model
  implies +0.18 (readers, high-low) where the panel shows +0.08, although the panel is in the fit; for writers +0.23
  against +0.18. The effort round (other targets) gives larger paired gains for both roles (readers +0.27, writers
  +0.56 at high). The reader effect at high is not resolved: about 4 rating points in the matched panel, 7 in the
  effort round, 9 in the global model.
- **Reasoning done.** Within a pair, one e-fold more reported reasoning tokens goes with +0.027 grade points for
  readers (cluster-robust SE by model 0.007; +0.037 instrumenting tokens with the effort level) and +0.053 for writers
  (SE 0.007; IV +0.069). With cut replies scored 0 the slopes are +0.017 and +0.033.
- **Crossed efforts** (`matched-factorial`; 213 quartets with all four readings assigned, 175 with all four graded,
  28 writer models, 8 targets): writer x reader effort interaction -0.07 (95%: -0.29 to +0.12). Not resolved.
- **Weights.** Replaying the matched panels' design, the Horvitz-Thompson weights used in the checkout are constant
  within model up to Monte Carlo error (read arm, coefficient of variation 1.5%) or nearly so (write arm, 8%);
  per-model weighted and unweighted estimates differ by at most 0.014 (read) and by a median of 0.010 (write; one
  writer contrast by 0.16); cross-model means by at most 0.01.

### What this shows, and what it does not

Shows: on the same message, a higher requested effort raises a reader's grade by about a tenth of a grade point
(distinguishable from zero when problems or models are resampled, not under the conservative crossed bootstrap); for
writers the gain at high is about 0.2 grade points and robust to every bootstrap; most of the apparent gain at max
is the token ceiling.

Does not show: a causal effect of reasoning (the effort label is a request, not a measured amount of reasoning);
effects on other targets (16 targets; the effort round's 12 other targets give
larger gains); effects for models without the level (xhigh and max rest on 21 to 23 models, mostly OpenAI and
Anthropic).

One labelling fault, now taken out. Eight GPT-6.2 Astra messages planned at maximum effort were written with no
effort setting: the hosts refused the calls with a usage-policy notice and the harness of that day sent them again
without the field (0 to 292 reasoning tokens). Their 16 readings (15 graded) were 15 of the 69 graded readings of
that model as a writer at maximum effort. Since 1 December 2026 they are marked `counted` 0 in `games.csv` and
are in no number on this page ([audit 13](../../audit/13-prompts-and-requests/REPORT.md)).

### Check it

```bash
python3 -B evals/effort/check.py                    # independent recomputation; exit code 1 on mismatch
python3 -B evals/effort/check.py --data DIR         # on another copy of data/benchmark/
python3 -B evals/effort/check.py --published DIR    # against another copy of data/analysis/global/
```

The check does not import `tools/effort_matched.py`: it forms the pairs itself from `games.csv`, recomputes every
read- and write-panel contrast (level against low and adjacent steps; three measures; per model and pooled; models,
pairs and problems), the factorial interaction and every pair in `matched_pairs.csv`, and compares them with
`effort_effects.json`, `matched_pairs.csv` and `expected.json` (8,705 comparisons). Tested 2026-11-30:
- on a copy of `games.csv` with one matched-read grade changed (game 22193, 3 to 1) and one coverage grade changed
  (game 0, 3 to 0): 40 mismatches (every contrast touching that reading, and its four rows in `matched_pairs.csv`),
  exit code 1;
- with the true data against a copy of `effort_effects.json` in which one number was raised by 0.01 (write
  high-low, graded, per model): 1 mismatch, exit code 1;
- on the true files: 8,705 of 8,705 agree, exit code 0.

### Questions a reviewer should ask

1. Why no inverse-probability weights? The design is self-weighting within model (every block holds one target per
   family and four per vocabulary), and replaying it shows the weights are constant within model.
2. Is "both graded" biased by which readings fail? Yes, toward larger gains at max, where failures are cuts on hard
   items; hence the delivered measure.
3. Is "failures 0" biased for writers? Slightly: a writer failure is never excluded by a reader refusal, while a
   successful message is excluded when its reader refuses (about 10%); the bias is of order -0.02 at max.
4. Why do the matched panel and the effort round disagree by a factor of about three? Targets, messages, ceilings,
   session and the low-reading source differ together; the same hosts served both, yet the effort round's
   high-effort calls reported two to three times the reasoning tokens. We cannot attribute it.
5. Are 16 targets enough? The problem bootstrap separates the reader contrasts from zero; the crossed bootstrap does
   not. The writer contrasts at high and above are separated under every bootstrap.
6. Multiple comparisons? Four levels x two roles x three measures per panel; no correction is applied.
