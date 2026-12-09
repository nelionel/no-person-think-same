# 12. One global rating model, and a defensible effort analysis

> Note of 1 December 2026. The numbers below are as this audit found them on 30 November. Since then 16 readings
> have been left out of the ratings (audit 13), so the rated set is 24,234 graded readings, not 24,249, and the
> cross-validation now chooses 5 instead of 7.5 for the writers' terms. The current values are in
> `data/analysis/global/` and `evals/ratings`.

Written 2026-11-30 by a statistician agent (Claude Opus 5.5) at the owner's request, which was:

> "the performance vs effort analysis is very poor, and the 'separate ELOs for separate efforts' is poor as well;
> I want a global ELO, obviously. Imagine an academic reading this and being skeptical."

This audit replaces the first draft's two separately centred grid fits and the checkout's effort analyses
with (A) one rating model fitted to every graded reading, with model@effort players on one scale, and (B) a
design-based effort analysis of the matched panels without weights. It says where the data cannot support a
conclusion. A hostile referee (a separate agent given the code and outputs but not these conclusions)
re-implemented the main fit and tried to break the analysis; section 19 lists what it found and what changed.

Code: `tools/global_ratings.py`, `tools/effort_matched.py`, `paper/figures_ratings.py`. Outputs:
`data/analysis/global/` (its `README.md` gives the exact specification and every column). Checks:
`evals/ratings/`, `evals/effort/`. Appendix draft: `paper/appendix_ratings_new.tex`.

Labels: [Verified] = I ran it and saw it; [Read] = from a named file; [Inferred] = follows from those;
[GAP] = a hole I could not close.

---

## 0. The answer in brief

1. **One scale works.** The comparison graph of 127 writer-players and 127 reader-players is one connected
   component, and every effort level is linked to low by within-model comparisons (21 to 28 models per level).
   The model `log10 odds(E[grade/3]) = [E(i,a) + D(j,b) - 200 - q_k - v_l]/40` with
   `E(i,a) = 100 + e_i + alpha_a + u_(i,a)` (and likewise for readers) predicts held-out readings better than the
   common-effect model and better than fully free player effects (the earlier "joint fit by level"). [Verified]
2. **Model-based effort effects** (rating points over low; 95% interval resampling messages within target):
   writing +4.9 / +11.5 (9.9 to 13.0) / +13.7 / +19.1 at medium / high / xhigh / max; reading
   +5.3 / +8.8 (7.5 to 10.1) / +10.4 / +16.9. These intervals hold the 29 models and the mix of runs fixed;
   leaving one model out at a time gives standard errors about twice the bootstrap's. [Verified]
3. **For writers, the cleanest design agrees; for readers it does not.** When the same reader model reads the
   same frozen message at high rather than low effort (28 models, 376 pairs, 16 targets), its grade rises by
   0.080 of 3 points (about 4 rating points); on exactly those pairs the global model implies 0.183, even though
   these pairs are in the fit. A second paired design (the effort round) gives about three times the matched gains
   for both roles. The reader effect at high is **not resolved** between about 4 and 9 rating points. [Verified]
4. **Most of the apparent gain at max is the token ceiling.** At max, 9.7% of reader assignments and 3.9% of writer
   assignments ended at the ceiling (under 1.5% below max). Counting a cut as 0 for the player whose reply was cut
   lowers the max effects from +19.1 to +13.1 (writing) and from +16.9 to +11.0 (reading); in the matched panels max
   is no better than high once failures count. [Verified]
5. **The same-developer term is about 1 point overall, not 3.** In the global model it is +1.0 (95% interval -0.2
   to 2.2; permutation p = 0.30). The first draft's +3 is reproduced on each grid alone; in the global model the
   advantage is confined to low-effort play (+3.3, permutation p about 0.01) and to Anthropic pairs, whose readers
   also refuse their own developer's messages more often. [Verified]
6. **The additive model misfits in one important way.** Like-skilled pairs do better, and mismatched pairs worse,
   than additivity predicts; a bilinear writer-skill x reader-skill term improves held-out loss more than all the
   effort departures together. Ratings are therefore averages over the partners each player met. [Verified]
7. **The importance weights did not "mess things up".** Replaying the matched panels' design, the
   Horvitz-Thompson weights are constant within model up to Monte Carlo error; weighted and unweighted cross-model
   means differ by at most 0.01 grade points. The ratings themselves never used weights. [Verified]

---

## 1. What was replaced, and why it was weak

- **Separate grid fits** (`tools/ratings.py`, first draft): the low and high grids were fitted separately, each
  centred at 100, so a model's low and high ratings are on different scales and effort gains are invisible. Within a
  grid, writer and reader effort move together, so even a joint fit of the two grids alone identifies only the
  sum of the writer and reader effects (section 4). [Verified]
- **The checkout's "joint fit by level"** (`tools/levels_report.py`, `docs/experiments/grids/levels/`): every
  model@level a free player shrunk toward 100 with scale 30. A player with 12 readings is pulled toward the average
  model at low, not toward its own model, which biases effort gains toward zero for thin levels and lets levels
  measured on different models and targets be compared as if they were the same population. It did not use the
  matched panels. In cross-validation it is worse than the structured model (section 5). [Read; Verified]
- **The checkout's matched-panel contrasts** (`docs/helpers/matched-panel-20261117/weighted_contrasts.py`):
  per-model Horvitz-Thompson ratio estimates with weights mass/pi from a 16,384-draw replay of a cost-dependent
  allocation. Their outputs are not preserved in the checkout (the stage directory with `raw_readings.json` and
  `selected_reference_probabilities.csv` is gone). [Read; GAP: the numbers the checkout reported cannot be compared
  directly; I recomputed them, section 16.]
- **The effort round's paired gains** (`docs/experiments/2026-11-17_effort_round.md`, `tools/effort_gains.py`):
  paired, but the low readings come from an earlier run under another token ceiling, readers were chosen rather than
  drawn, and the targets are 12 calibration targets. I keep it as a replication (section 9). [Read]

## 2. Data and the inclusion rule

`data/benchmark/games.csv` rows with vocabulary `person-do-thing` or `thing-do-thing` (`bear-eat-fish`, a keyed
historical condition, is excluded: 552 assignments), from the 44 runs with `"final": true` in `sources.json` (the
pilot and the strings re-run used earlier prompt wording: 452 assignments; added back as sensitivity (iv)).
Primary fit: the **24,249 graded readings** of 27,465 assignments; 9,162 messages; 45 targets; 29 models;
127 writer-players and 127 reader-players. [Verified: `connectivity.json`, `evals/ratings/check.py`]

Why all final-prompt runs: the question is "where does model m at effort a stand", and every final-prompt run
measures some players; excluding designs throws away the crossed readings that identify writer versus reader
effects (section 4). The price is that designs with selected targets or selected messages enter the fit; each is
removed in turn in section 13.

## 3. The model and its estimands

Specification (exact, in `data/analysis/global/README.md` section 1): fractional-logit many-facet model (Linacre
1989, many-facet Rasch measurement; Papke and Wooldridge 1996, fractional logit), penalised quasi-likelihood:

    log10( mu / (1 - mu) ) = [ E(i,a) + D(j,b) - 200 - q_k - v_l ] / 40
    E(i,a) = 100 + e_i + alpha_a + u_(i,a)        D(j,b) = 100 + d_j + beta_b + w_(j,b)

Penalties (Gaussian, rating points): e, d and centred q 30; v 100; u 7.5; w 10 (the last two chosen by
cross-validation). Constraints: alpha_low = beta_low = u_(i,low) = w_(j,low) = 0, v(33 words) = 0. Newton's
method to a gradient max-norm below 1e-9. 308 parameters. The mean low rating of the 29 models is exactly 100 in
each role (the penalty is the only thing that fixes the location). Not Elo in the pairwise sense; same unit
(40 points = tenfold odds).

| quantity | estimand (one sentence) |
|---|---|
| E(i,a), D(j,b) | rating of model i writing (reading) at requested effort a, adjusted for partner, target and vocabulary, on the scale where the mean low rating is 100 |
| C(i,a) = (E + D)/2 | combined rating; replaces sqrt(E D), which depends on the arbitrary centre (largest difference 2.3 points, Claude Haiku 5.5 at medium; 1.3 at low) |
| alpha_a, beta_b | effect of effort a relative to low on writing (reading), common to all models, identified within model (precision-weighted over the models measured at both a and low) |
| u, w | model-specific departure from the common effect, shrunk to 0 |
| (b), (c) | the same player effects re-estimated with that player's own token-ceiling cuts (b), or cuts, refusals and unreadable replies (c), scored 0, other facets held at fit (a) |
| design-based contrast | equal-weight mean over models of the within-model mean paired grade difference (level minus low) on the same frozen message (readers) or same problem and reference reader (writers) |
| b (same developer) | rating points added when writer and reader share a developer, conditional on all player ratings |

## 4. Identification and connectivity

- One connected component: 127 + 127 players, 4,979 distinct writer-player/reader-player edges. [Verified]
- Each level is bridged to low by every model measured at it: medium 26 models (1,675 writer / 1,386 reader
  graded readings at medium), high 28 (6,786 / 7,207), xhigh 23 (2,028 / 1,774), max 21 (1,618 / 1,613). Readings
  with the level-a player facing a low-effort partner: 1,577 / 1,305, 1,768 / 1,947, 681 / 636, 461 / 472.
  (`connectivity.json: bridges_to_low`) [Verified]
- **The writer/reader split of an effort effect is identified only by readings whose two players are at different
  efforts** (writer at high with reader not at high: 2,081; reader at high with writer not at high: 2,502). On the
  two fixed grids alone (low/low and high/high only) there are none: the Hessian has an exact null direction
  (alpha_high, beta_high) proportional to (-1, +1), the referee found the same objective at 8.86/8.86 and
  17.54/0.17, and the code's fallback returned an arbitrary 12.89/4.82. Only alpha_high + beta_high = 17.7 is
  identified there (20.3 in the primary fit). `sensitivity.json` now flags this variant and excludes the affected
  players from its move statistics. [Verified]
- Which crossed design is added changes the split: grids + matched panels give writer 11.1 / reader 6.2 at high;
  grids + effort round 11.2 / 7.8; grids + frontier 11.5 / 8.7. [Verified, exploratory run]

## 5. Shrinkage, cross-validation, calibration

Grouped 10-fold cross-validation by message (all readings of a message in one fold), 3 repeats, held-out
fractional log loss per graded reading (`cv.json`):

| model | held-out loss | minus chosen (SE) |
|---|---|---|
| targets and vocabulary only | 0.58262 | +0.14456 (0.0038) |
| + model main effects (efforts pooled) | 0.45863 | +0.02057 (0.0012) |
| + common effort effects | 0.44031 | +0.00225 (0.00047) |
| + departures, tau 2.5/2.5 | 0.43904 | +0.00098 (0.00032) |
| + departures, tau 5/5 | 0.43821 | +0.00015 (0.00013) |
| **+ departures, tau 7.5/10 (chosen)** | **0.43806** | 0 |
| + departures, tau 30/30 | 0.43877 | +0.00071 (0.00020) |
| fully free players, scale 30 (best of 15/20/30/45) | 0.43887 | +0.00081 (0.00023) |

- tau_u = 7.5, tau_w = 10 minimise held-out loss on an 11 x 11 grid; scales within one SE: tau_u 5 to 7.5,
  tau_w 7.5 to 20. The main-effect scale barely matters (15 to 70: 0.43802 to 0.43808); 30 kept for continuity.
- **What shrinkage does to a thin player:** it is pulled toward its model's low rating plus the common effect of
  its level (not toward 100, as before). 52 players rest on fewer than 30 graded readings (24 writers, 28 readers;
  flagged in `players.csv`). Example: Claude Fable 5.2 writing at max, 2 graded readings from 1 message:
  146.8 = its low writer rating 127.8 + alpha_max 19.1 + u 0.0. Its bootstrap interval (about +-5) describes the
  variability of the shrunk estimate, not the player; the Laplace interval from the penalised Hessian, which
  includes the prior, is about +-16 (`players.csv: ci95_laplace_*`). Figures draw such players with open markers.
- **Calibration** (held-out, deciles; `calibration.csv`): observed minus predicted +0.040 (SE 0.003) in the lowest
  decile, -0.040 (0.006) and -0.032 (0.007) in the third and fourth, within 0.017 elsewhere. S-shaped. [Verified]

## 6. Ratings

At low effort (the level every model has; best supported for 27 of 29 models), combined:

| rank | model | global, low (95% msg) | first draft, low grid only | global, high |
|---|---|---|---|---|
| 1 | Claude Fable 5.2 | 127.3 (124.6 to 130.6) | 122.1 (1) | 138.0 |
| 2 | Gemini 4 Carbon | 122.6 (119.4 to 126.3) | 121.3 (2) | 137.6 |
| 3 | Gemini 4 Argon | 120.0 (117.5 to 122.6) | 118.6 (4) | 137.0 |
| 4 | GPT-6.1 Sol | 119.1 (117.1 to 121.3) | 116.4 (6) | 128.0 |
| 5 | GPT-6 Astra | 117.5 (115.2 to 120.7) | 119.8 (3) | 128.5 |
| 6 | Claude Fable 5.1 | 116.6 (114.3 to 119.3) | 118.1 (5) | 119.5 |
| 7 | Gemini 4 Hydrogen | 114.5 | 110.0 (9) | 130.9 |
| 8 | Claude Fable 5 | 113.8 | 111.2 (8) | 125.4 |
| 9 | GPT-6.2 Astra | 113.7 | 113.2 (7) | 124.9 |
| 10 | Claude Opus 5.5 | 108.5 | 107.5 (10) | 117.1 |

The global low ratings differ from the first draft's because (a) a model's low rating now also uses its readings at
other levels through e_i (u_low = 0): a refit on low/low readings only moves low ratings by up to 6.4 points
(median 1.4; `sensitivity.json: low_low_readings_only`); (b) many more low readings enter (matched panels,
calibration, effort round); (c) the scale is centred on the 29 models' mean low rating. Top players by combined
rating at any level, restricted to 30+ graded readings in both roles: Claude Fable 5.2 at xhigh 140.5 and high
138.0, Gemini 4 Carbon at high 137.6 (27 writer readings: shrinkage-dominated), Gemini 4 Argon at high 137.0,
GPT-6.1 Sol at max 131.7, GPT-6.2 Astra at xhigh 131.6, Gemini 4 Hydrogen at high 130.9. Fable 5.2 at max
(145.4) rests on 2 writer readings.

## 7. Effort: model-based (`effort_effects.json: model_based`)

| level | writer (a) | reader (a) | writer (b) cuts = 0 | reader (b) | writer (c) | reader (c) |
|---|---|---|---|---|---|---|
| medium | +4.9 (2.9 to 7.1) | +5.3 (3.5 to 7.4) | +5.2 | +5.0 | +5.3 | +8.1 |
| high | +11.5 (9.9 to 13.0) | +8.8 (7.5 to 10.1) | +10.6 | +8.2 | +10.7 | +7.1 |
| xhigh | +13.7 (11.2 to 16.0) | +10.4 (8.4 to 12.7) | +13.3 | +9.0 | +13.5 | +8.5 |
| max | +19.1 (16.8 to 21.7) | +16.9 (13.9 to 20.8) | +13.1 | +11.0 | +13.4 | +9.7 |

95% intervals resample messages within target. Resampling targets and then messages within them gives similar
intervals (see `effort_effects.json`). Leave-one-model-out jackknife standard errors: writer 2.2 / 2.3 / 3.2 / 3.3,
reader 1.8 / 1.6 / 2.4 / 3.3 at medium / high / xhigh / max; leave-one-run-group-out: up to 4.3 (reader max).
Binary outcome (full credit): effects larger on its own scale, but player ratings correlate 0.994 with the
fractional ones and, divided by the SD ratio 1.47, the effects are within 1.2 points of the fractional ones.
[Verified]

## 8. Effort: design-based, matched panels (`effort_effects.json: design_based`, `matched_pairs.csv`)

Per-model mean paired difference in grade points (0-3); 95% intervals resampling problems / models / both (crossed);
the crossed product bootstrap is known to be conservative for crossed designs (McCullagh 2000), so all three are
reported:

| contrast | readers, both graded | readers, failures 0 | readers, completion | writers, both graded | writers, failures 0 | writers, completion |
|---|---|---|---|---|---|---|
| medium-low | +0.050 (-0.04, 0.16 / -0.02, 0.11 / -0.07, 0.19); 26 models, 359 pairs | +0.067 | +0.007 | +0.035 (-0.05, 0.10 / -0.06, 0.13 / -0.13, 0.19); 26, 445 | +0.029 | -0.012 |
| high-low | +0.080 (0.02, 0.15 / 0.03, 0.13 / -0.02, 0.19); 28, 376 | +0.062 | -0.027 | +0.182 (0.07, 0.30 / 0.08, 0.28 / 0.01, 0.36); 28, 485 | +0.234 | +0.006 |
| xhigh-low | +0.097 (0.02, 0.18 / 0.03, 0.16 / -0.01, 0.23); 22, 293 | +0.048 | -0.052 | +0.241 (0.10, 0.38 / 0.13, 0.37 / 0.05, 0.48); 22, 369 | +0.299 | +0.003 |
| max-low | +0.146 (0.05, 0.27 / 0.06, 0.24 / -0.02, 0.33); 21, 250 | +0.051 | -0.116 | +0.362 (0.24, 0.45 / 0.23, 0.50 / 0.16, 0.60); 20, 329 | +0.215 | -0.089 |

16 targets in both panels. Adjacent steps (both graded): readers high-medium +0.03, xhigh-high +0.03, max-xhigh
+0.09; writers +0.15, +0.08, +0.11; with failures as 0, max-high is -0.01 (readers) and -0.02 (writers). The 18
models with all five levels give the same curve (readers high-low +0.08, max-low +0.17; writers +0.11, +0.36).
Post-stratifying by family changes no per-model estimate by more than 0.03 (the panels are self-weighting: every
block holds one target per family and four per vocabulary). Replications: `matched-ladder` (7 readers, 8 targets)
high-low +0.10, max-low +0.45 graded / +0.14 failures-as-0; `matched-repeat` (independent writer draws) high-low
+0.21. Reader test-retest noise (same reader, message and effort; `matched-reread`): SD of the difference 0.56
(low) and 0.59 (high), identical grades 78-79%. [Verified]

The delivered measure for writers excludes pairs whose reader failed; a writer failure is never excluded that way,
which biases "failures 0" slightly toward the failing arm (the referee estimated about -0.02 at max). The
completion measure now uses every pair. [Inferred]

## 9. Model versus design, and why they disagree

On exactly the graded matched pairs, the model's implied mean grade difference against the observed one
(`effort_effects.json: design_vs_model`), with the observed difference translated into rating points:

| contrast | observed | primary model (in sample) | model without matched panels (out of sample) | observed, rating points (95% crossed) |
|---|---|---|---|---|
| readers high-low | 0.080 | 0.183 | 0.205 | 3.9 (-0.5 to 8.7) |
| readers max-low | 0.147 | 0.344 | 0.428 | 7.1 (-0.3 to 15.5) |
| writers high-low | 0.182 | 0.231 | 0.236 | 9.1 (0.4 to 18.7) |
| writers max-low | 0.362 | 0.367 | 0.396 | 18.6 (8.2 to 26.6) |
| effort round, readers high-low | 0.268 | 0.317 | | 7.2 (3.3 to 10.7) |
| effort round, writers high-low | 0.543 | 0.403 | | 15.1 (5.1 to 24.3) |

What I checked as explanations:
- **Not the token ceiling in the effort round**: its high-effort readers were cut in 2.1% of readings, and with cuts
  counted as 0 its within-message gain is still +0.31 against +0.11 in the matched panels. [Verified]
- **Not provider routing in any simple form**: the same hosts served both designs (e.g. GPT-6 Astra on OpenAI in
  both), yet high-effort reading in the effort round reported two to three times the reasoning tokens of high-effort
  reading in the later 64,000-ceiling runs (GPT-6 Astra median 3,584 against 1,034). [Verified]
- **Not proportional reasoning budgets**: "low" under a 64,000 ceiling did not reason more than "low" under 8,000.
  [Verified]
- **Partly the targets**: effort effects vary by target (a shrunk target-by-effort term improves held-out loss by
  0.0004, SE 0.0001; on the three targets both designs share, A3 agrees at about +0.33 while B2 and G2 differ), but
  allowing it moves the model's implied matched reader gain only from 0.183 to 0.155. [Verified]
- **Partly the skill interaction**: the matched panels pair a stronger (higher-effort) player with a low-effort
  partner, exactly the mismatched pairing the additive model over-predicts (section 15); with the bilinear term the
  implied reader gain is 0.152. [Verified]
- **Partly the frontier runs**: they pair strong models on hard, re-read messages; without them beta_high falls by
  1.8 points. [Verified]
- What remains is a design-level difference I cannot attribute: targets, messages, ceilings, session and the
  reading pool differ together between the effort round and the matched panels. [GAP]

Recommendation: report the matched-panel estimates as the primary effort result for readers, with the model-based
effects beside them as conditional on the additive model and on these runs.

## 10. Missing outcomes and the token ceiling

- Completion rates per player and role are in `players.csv` (`completion` = graded / assigned; `own_completion`
  = 1 - own failures / assigned). Refusals concentrate in Claude readers: Claude Opus 4.8 completes 27% of its low
  readings (329 of 453 assignments refused) and 22% at high; Claude Haiku 5.5 at max completes 21%. [Verified]
- Token-ceiling share of assignments (final-prompt runs): readers low 0.2%, medium 0.6%, high 0.7%, xhigh 1.5%,
  max 9.7%; writers 0.2%, 0%, 0.5%, 0.2%, 3.9%. Refusal share: readers 9-12% at low/medium/high, 5% at xhigh/max;
  writers under 1.3%. [Verified]
- Which treatment answers which question: (a) graded only: how good is the reading or writing when the model returns
  an answer; (b) cuts as 0: what a user gets from this API setting under the ceilings as run, setting content
  filters aside; (c) cuts and refusals as 0: what a user gets end to end, including the provider's filter, which is
  a property of the deployment rather than of the model's skill.
- The two-stage estimator reproduces fit (a) to 3e-14 on graded readings, and the referee's separate
  implementation of (b) and (c) agrees within 0.005 for every player. [Verified]
- The earlier analysis's "jump at max" (`docs/experiments/2026-11-17_max_jump_check.md`) is confirmed as mostly
  the ceiling: graded-only max effects +19.1 / +16.9 against +13.1 / +11.0 with cuts as 0. [Verified]

## 11. Requested effort versus reasoning done

- At requested low, nine of the 29 models report zero reasoning tokens on more than half of their completed writing
  calls (Claude Fable 5.2, Opus 4.7, Opus 5, Opus 5.5, Sonnet 5.5, Gemini 4 Argon and Carbon, GPT-6.2 Astra 97%,
  GPT-6.2 Sol 97%); eight do as readers. Medians and zero shares for every player are in `players.csv`. [Verified]
- Reported tokens are provider counts. On OpenAI routes they come in steps of 518 (516, 1,034, 1,552, ...: the
  three most common non-zero values), so they are coarse. [Verified]
- Within-pair dose-response (`effort_effects.json: design_based.dose_response`): same reader, same message, one
  e-fold more reasoning tokens: +0.027 grade points (cluster-robust SE by model 0.007; 1,665 graded readings in 384
  units, 28 models); instrumenting tokens with the effort level: +0.037 (0.010; first-stage F 501). Writers, same
  problem and reference reader: +0.053 (0.007), IV +0.069 (0.010). With cut replies scored 0 (the graded-only slope
  drops the highest-token calls): readers +0.017 (0.007), writers +0.033 (0.012). [Verified]
- Endogeneity: across items, models reason longer on items they find hard, which biases a naive slope downward.
  Within a pair the item is fixed, so the remaining variation comes from the setting and from the model's own
  variability on that item; the latter can still be endogenous (a confused reader thinks longer and fails). The IV
  uses only setting-induced variation but assumes the setting affects the grade only through the reported tokens,
  which cannot be tested here. [Inferred]

## 12. Crossed writer and reader effort

- `matched-factorial` (one reference reader reads a writer's low and high messages at low and at high effort):
  175 quartets with all four graded (213 with all four assigned), 28 writer models, 8 targets. Cell means
  1.52 / 1.71 / 1.71 / 1.83 (writer low/reader low, writer low/reader high, writer high/reader low, both high).
  Interaction -0.07 (95% -0.29 to 0.12); with failures as 0, -0.09 (-0.32 to 0.09). Not resolved; the point
  estimate says reader effort helps slightly more on low-effort messages. [Verified]
- Model-based terms in the global model: both players above low -0.2 (95% -2.3 to 2.3); both at high -3.0. [Verified]

## 13. Design sensitivities (`sensitivity.json`)

A quantity "moved by more than its interval" if the change exceeds the half-width of the primary's 95% message
interval. Effects in rating points (change from primary).

| variant | readings | effort effects that moved beyond their interval | largest player change (30+ readings) |
|---|---|---|---|
| (i) fixed grids only | 8,647 | split not identified; alpha+beta at high 17.7 (primary 20.3) | 7.2 |
| (ii) without frontier runs | 22,077 | alpha_xhigh -2.7, beta_high -1.8 | 12.6 |
| (ii-b) without frontier re-reads of earlier messages | 23,197 | none (beta_max -1.1) | 10.1 |
| (iii) without matched panels | 17,940 | beta_max +4.0 | 6.3 |
| (iv) with earlier-prompt runs | 24,641 | none | 0.6 |
| (v) token-ceiling terms | 24,249 | none (all effects about -1.1; reader 8,000 vs 64,000: -2.1, 95% -4.9 to 0.5) | 1.6 |
| (vi) high grid on 24 common problems | 21,223 | none (alpha_high +0.8, beta_high +0.8) | 5.6 |
| (vi) high grid on 60 problems | 22,962 | none | 3.2 |
| without effort round | 20,564 | alpha_medium -2.1 | 10.6 |
| without cheap-model grids | 22,409 | none (alpha_xhigh +1.5) | 8.8 |
| low/low readings only (low ratings) | 7,782 | n/a | 6.4 |
| target-by-effort departures | 24,249 | none | 1.5 |
| message effects, estimated scale 10.7 | 24,249 | none | 3.0 |
| message effects, scale 50 | 24,249 | alpha_max +2.9, beta_high +1.1 | 10.4 |
| skill x skill bilinear | 24,249 | see `viii_skill_by_skill_bilinear` | 7.6 |

Findings: the frontier runs (hard targets, strong models, outcome-selected re-reads) and the matched panels move the
top effort levels by more than their intervals; the uneven high grid moves individual high-effort ratings by up to
5.6 points but the effects by under 1 point; prompt wording, the calibration run and the main-effect scale do not
matter. [Verified]

## 14. The same-developer term (`same_developer.json`)

- Global model: **+0.96** (95% messages within target -0.19 to 2.18; targets then messages similar); developer
  labels shuffled over models (2,000 draws, group sizes kept): null SD 0.99, a term this large in 30% of shuffles.
  Leave-one-model-out jackknife SE 1.0. [Verified]
- First draft's model on each grid alone: +3.02 (low), +3.11 (high), reproduced; the global model on the two grids
  only: +2.96. Adding the other runs lowers it. [Verified]
- Where it comes from (unpenalised split terms, message intervals, permutation p): both players at low +3.3
  (1.6 to 5.2; p about 0.01), otherwise -0.2 (-1.5 to 1.2; p about 0.8); low grid +2.5, high grid +0.9 (-1.4 to
  3.2), other runs +0.6; Anthropic pairs +4.2 (1.4 to 7.0), OpenAI pairs -1.7 (-3.9 to 0.5). [Verified]
- Anthropic readers refuse messages from their own developer more often (26.7% of 3,689 against 21.6% of 7,116);
  scoring reader failures as 0 in one joint fit gives b = -1.1. A shared developer helps graded readings at low
  effort, mostly between Claude models, and hurts completion. [Verified]
- The main text's "Two models from the same developer understand each other only slightly better than strangers
  do (3.0 rating points)" holds for the first draft's grid fits; in the global model the general statement is
  about 1 point and not distinguishable from 0. [Inferred]

## 15. Model checks: residual interactions, binary outcome, messages

Held-out residuals from the chosen model (`cv.json: residual_checks`):
- **Same developer**: mean residual same minus cross +0.0056 grade fraction (SE 0.0052). [Verified]
- **Writer skill x reader skill**: slope on the product of standardised ratings +0.032 (SE 0.0024). Tercile
  cells: low/low +0.050, high/high +0.039, low writer/high reader -0.045, high writer/low reader -0.044. A bilinear
  term gamma (E-100)(D-100)/40 fitted by alternation gives gamma = 0.69 (two players 40 points above average gain
  about 28 points beyond additivity) and lowers held-out loss by 0.0053 (SE 0.0007), more than the effort departures
  (0.0023). It lowers the xhigh and max effects by 0.7 to 1.3 points and moves individual ratings by up to 7.6. It
  reduces but does not remove the calibration S-shape. [Verified]
- **Effort x target difficulty**: slopes of held-out residuals on difficulty by level are within 0.03 grade
  fraction per 40 points and mostly within two SE of zero (writer medium +0.029, SE 0.011; reader medium -0.028,
  SE 0.012). [Verified]
- **Messages**: several hundred messages were read many times (41 messages carry 2,497 graded readings) and some
  were chosen for re-reading on their earlier scores: the frontier runs re-read coverage messages that had scored
  0.42 to 0.81 grade points above their item's mean (matched-read messages: -0.01). Gaussian message effects at the
  residual-covariance estimate of their spread (10.7 points) move no effort effect by more than 0.4; at 50 points
  alpha_max moves +2.9. [Verified]
- **Binary outcome**: see section 7.

## 16. The Horvitz-Thompson weighting, recomputed

The checkout's replay (`replay_sampling.py`) was copied to a scratch directory with its two path lines pointed at
the read-only checkout and run there; its probability file was fed to `tools/effort_matched.py --ht-probabilities`.
Within each model the HT weights are constant up to Monte Carlo error in the read arm (coefficient of variation
1.5%, largest ratio 1.07) and nearly so in the write arm (8%, ratio up to 1.6, from the cost-dependent allocation).
Analytically: each block holds one target per family and alternates vocabularies, so an item's inclusion
probability is the expected block depth over twice the family size whatever block it fell in, and the mass/pi
weight is constant within model. Weighted versus unweighted per-model estimates differ by at most 0.014 grade points
(read) and 0.16 for one writer model and contrast (median 0.010); cross-model means differ by at most 0.01
(e.g. writer max-low 0.372 vs 0.362, reader high-low 0.081 vs 0.080). Weighting cannot explain any number in this
report, and the ratings never used weights (audit 11). [Verified]

## 17. What a skeptical reviewer will ask, and the answer

1. **Identification: are model@effort players really on one scale?** Yes: one connected graph; every level linked
   to low within 21-28 models. But the writer/reader split rests on 2,081 + 2,502 crossed readings and changes with
   which crossed design is included; the grids alone identify only the sum. *Open:* which crossed design is right.
2. **Shrinkage: what happens to a player with two readings?** It sits at its model's low rating plus the common
   effect; 52 players are flagged; Laplace intervals include the prior; figures show them open. *Open:* individual
   ratings at xhigh and max for Claude models rest mostly on shrinkage.
3. **Shrinkage: was the scale chosen by taste?** No: grouped cross-validation chose 7.5/10; within one SE 5-7.5
   and 7.5-20; half and double scales move no effect beyond its interval. *Open:* selection optimism after a
   121-point search (held-out losses are slightly optimistic).
4. **Clustering: several readers read one message, messages share a target.** Messages resampled within target for
   the headline; targets then messages for "new targets"; both reported for every player and effect. *Open:* neither
   resamples models or runs; leave-one-model-out SEs are about twice the bootstrap's.
5. **Composition of levels: xhigh and max are measured on different models and targets.** Common effects are
   estimated within model; the 18 models with all five levels give the same design-based curve. *Open:* xhigh and
   max rest on 21-23 models from mostly two developers.
6. **Ceiling truncation.** Treatments (b), (c) and the delivered measure: max effects fall by 6 points. *Open:*
   what a cut reply would have scored is unknown; 0 and "left out" are the two ends.
7. **Refusals.** Concentrated in Claude readers (Opus 4.8 completes 27% at low); treatment (c) and completion
   columns. *Open:* refusals are a provider-filter property and confound "skill" for those models.
8. **Judge noise.** Reader re-reads: SD 0.56-0.59 of 3, 78% identical; the judge (Claude Opus 5.5) is also a player.
   *Open:* judge leniency by effort level or by developer was not tested; a judge-as-player bias would enter the
   same-developer term.
9. **Effort label versus reasoning done.** Nine models report no reasoning at low on most writing calls; dose-
   response within pair and IV. *Open:* reported tokens are provider counts, coarse on OpenAI routes, unverifiable.
10. **Token-ceiling confound.** Ceilings 8,000 / 32,000 / 64,000 differ by run; ceiling terms move every effect by
    about -1 and are not separable from run. *Open:* never randomised.
11. **The uneven high grid.** On the 24 problems every high-grid writer wrote, effects move under 1 point, players up
    to 5.6. *Open:* model-by-problem interactions in general.
12. **Selection of hard problems and of messages in the frontier runs.** Without them beta_high -1.8 and alpha_xhigh
    -2.7, beyond their intervals; re-read messages were chosen on earlier scores. *Open:* the best-model ratings at
    xhigh/max depend on these runs.
13. **Multiple comparisons.** Four levels x two roles x three measures x six panels; no correction. The claims I make
    rest on the writer contrasts at high and above (excluding zero under all three bootstraps) and the max ceiling
    effect; reader contrasts exclude zero under the problem and model bootstraps but not the crossed one.
14. **Treating a 0-3 grade as a fraction.** Quasi-likelihood; binary refit gives ratings correlated 0.994 and the same
    effects after rescaling; calibration is S-shaped. *Open:* an ordinal model was not fitted.
15. **The 45 selected targets.** Not a random sample; the target bootstrap treats them as exchangeable; effort
    effects vary by target. *Open:* generalisation beyond these targets.
16. **Provider routing.** Hosts differ by model and run; the effort round and the matched panels used the same host
    for e.g. GPT-6 Astra yet reported very different reasoning. *Open:* routing is not modelled.
17. **Additivity.** A strong skill x skill interaction; ratings are averages over the partners met. *Open:* the right
    functional form.
18. **Why trust the code?** The orchestrator's separate implementation (`audit/12-global-ratings/scripts/
    independent_fit.py`) and the referee's agree to 0.005 on all 254 players; the checks recompute from raw data
    without importing the production code and fail on corrupted inputs (section 20).

## 18. Where this contradicts the first draft or the checkout

| claim | earlier | here |
|---|---|---|
| Ratings by grid, each centred at 100 | first draft | one scale; low ratings shift by up to 5.2 (Fable 5.2 122.1 to 127.3); GPT-6 Astra falls from 3rd to 5th, GPT-6.1 Sol rises from 6th to 4th |
| Combined = sqrt(E D) | first draft | (E + D)/2; up to 2.3 points apart |
| Same-developer term +3.0 (low) and +3.1 (high), "an accent" | paper main text, first draft | +1.0 (-0.2 to 2.2, p = 0.30) globally; +3.3 only when both play at low; Anthropic pairs only; -1.1 with refusals as 0 |
| Mean change from low at high: writer +11.1, reader +8.7 (joint fit by level) | checkout `levels.md`, preprint | model-based +11.5 / +8.8, but matched-panel reader gain about +4 |
| Effort round paired gains at high: writer +17.5, reader +8.5 points | checkout `effort_round.md` | reproduced in direction (+15.1 / +7.2 points on graded pairs) but about three times the matched panels' gains |
| Max: writer +19.8, reader +20.8 (joint fit by level) | checkout `levels.md` | +19.1 / +16.9 graded-only; +13.1 / +11.0 with cuts as 0; no gain over high once failures count |
| Importance sampling may have distorted results | owner | the HT weights are constant within model; at most 0.01 difference |
| "Low" ratings measure the models | first draft | at low nine models report no reasoning on most writing calls |

## 19. The hostile referee, and what changed

A separate agent was given the code and outputs (not these conclusions), asked to re-implement the fit and break
the analysis. Its re-implementation agreed to 0.005 on all 254 players, and it reproduced the design-based contrasts
exactly. Its objections and the response:

1. Model-based intervals too confident; the model disagrees with the cleanest design for readers. **Accepted**:
   jackknives over models and run groups added; the design estimate sits beside every headline effect
   (`effort_effects.json: headline`); the disagreement is stated as unresolved.
2. Published outputs predated the code. **Fixed**: one full rerun after all changes.
3. Thin-player intervals were not uncertainty statements. **Fixed**: Laplace intervals including the prior.
4. Same-developer subgroup intervals ignore pair heterogeneity. **Fixed**: permutation references for the split terms
   and a refusals-as-zero refit.
5. The grids-only variant reported unidentified numbers. **Fixed**: flagged; affected players excluded.
6. The README's claim about target intervals was wrong. **Fixed**: the target bootstrap is now two-stage (targets,
   then messages) and the text reports what it shows.
7. Frontier re-reads were selected on outcomes. **Confirmed and added**: variant without them, message-effect
   sensitivity, and a statement of the selection.
8. The crossed bootstrap is conservative. **Accepted**: all three bootstraps and a components interval reported.
9. Write-panel delivered/completion asymmetry. **Partly fixed**: completion now over every pair; the small bias of
   "failures 0" for writers is documented.
10. Dose-response drops cut replies. **Fixed**: slopes with cuts scored 0 added; the IV caveat stated.
11. Writer completion counted reader failures. **Fixed**: `own_completion` column.
12. Effort-round writer pairs dropped ceiling-matched readings. **Fixed**: the 8,000-ceiling reading is preferred.
13. "Low" ratings borrow from other levels. **Accepted**: low/low-only refit reported.
14. CV preferred two alternatives and the free comparator was untuned. **Accepted**: the free comparator is tuned
    (scale 30 is its best); the alternatives are reported and do not move the effects.
15. The checks could only detect drift. **Fixed**: both checks are now independent implementations that also check
    the published files.
16. Figure semantics. **Fixed**: thick/thin whiskers mean the same thing in every series; open markers below 10 models.
17. Text slips. **Fixed** (quartet counts; the HT maximum is 0.014 per model).

## 20. Checks that can fail

See the end of this file for the transcript of running both checks on a corrupted copy of the data and of the
published outputs.

## 21. Not checked

- An ordinal (cumulative logit) model for the 7-level grade; a model with message, judge or host effects as primary.
- Whether the judge grades differently by effort level or developer.
- Effects on targets other than the 45, for models other than the 29, or for humans.
- The cause of the factor-of-three difference between the effort round and the matched panels.
- Whether "low" maps to the same internal setting across providers (only the providers know).

## Files

- `tools/global_ratings.py`, `tools/effort_matched.py`, `paper/figures_ratings.py`
- `data/analysis/global/` (README.md, players.csv, models.csv, effort_effects.json, cv.json, calibration.csv,
  sensitivity.json, same_developer.json, connectivity.json, matched_pairs.csv)
- `paper/figures/ratings_global.{pdf,png}`, `paper/figures/effort.{pdf,png}`, `paper/appendix_ratings_new.tex`
- `evals/ratings/`, `evals/effort/`
- `audit/12-global-ratings/findings.json`
