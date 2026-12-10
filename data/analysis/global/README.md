# Ratings and the effort analysis: outputs

**This folder is the November fit.** Since 2 December 2026 the rating that the README, the website and the generated
numbers report is `data/analysis/robust/ratings.csv` (`tools/robust_tables.py`: every valid game of November and of
2 December, with intervals and tie groups). Everything here is kept as it was fitted on the November release.

## The two fits in this folder

- **The rating: one number per model** (`unified.csv`, `unified.json`; written by `tools/unified_ratings.py`).
  log10 odds of the expected grade / 3 = [W_i + R_j - 200 + alpha_a + beta_b - q_k - v_l] / 40: a writer rating
  and a reader rating for each model, one effect for each requested effort that is the same for every model,
  target difficulties and the 20-word list's handicap. Same rows and penalties as the fit below; no term for a
  model at one effort. This was the rating that the README and the website reported until 2 December 2026;
  `evals/ratings` still checks it.
- **The fit by effort** (`players.csv` and every other file; written by `tools/global_ratings.py` and
  `tools/effort_matched.py`; sections 1 to 4 below, where it is called the primary fit). The same model with one
  more shrunk term for each model at each effort. It tests whether effort helps every model equally (not quite:
  held-out log loss 0.4382 against 0.4404), and the effort analysis, the same-developer term and the
  checks of audit 12 are built on it.

### `unified.csv` (one row per model, in order of rating)
| column | meaning |
|---|---|
| rank, model, developer | |
| rating, rating_lo, rating_hi | the mean of the writer and reader ratings; 95% interval from 1,000 resamples of messages within target |
| rating_new_targets_lo, rating_new_targets_hi | the wider interval from 500 resamples of whole targets and then their messages |
| writer, writer_lo, writer_hi, reader, reader_lo, reader_hi | the two ratings and their message intervals; 100 is the average model, 40 points are tenfold odds |
| graded_as_writer, graded_as_reader | graded readings behind each |
| efforts_as_writer, efforts_as_reader | the efforts the model was run at in that role |
| writer_counting_own_failures, reader_counting_own_failures, rating_counting_own_failures | the same ratings when the model's own cut replies, refusals and unreadable replies are scored 0 and the other side is held as fitted |
| largest_departure_at_one_effort | in the fit by effort, the largest gap between this model at one effort and its low-effort rating plus the common effect (players with 30 or more graded readings) |

### `unified.json`
`effort_effect_over_low` (writer and reader, each level, with 95% message intervals), `twenty_word_list_handicap`,
`same_developer_term` (this model with one more term for a writer and reader of one developer; the estimate with
its tests is in `same_developer.json`, from the fit by effort), `held_out_loss` (this model against the fit by
effort, from `cv.json`), `against_a_term_for_each_model_at_each_effort` (how much one number per model hides).

Reproduce the rating: `python3 -B tools/unified_ratings.py` (about 40 seconds; it reads `players.csv` and
`cv.json`, so run it after the commands below).

## The fit by effort

Written by `tools/global_ratings.py` (the global model, its bootstraps, cross-validation and sensitivities) and
`tools/effort_matched.py` (the design-based effort contrasts). Reproduce, in this order, from the repository root:

```bash
python3 -B tools/effort_matched.py --boot 2000                     # matched_pairs.csv, effort_effects.json:design_based
python3 -B tools/global_ratings.py --boot 1000 --perm 2000         # everything else (about 15 minutes)
python3 -B tools/global_ratings.py --quick                         # point estimates of the primary fit only (seconds)
```

`effort_matched.py` must run first: `global_ratings.py` translates its intervals into rating points. The
Horvitz-Thompson comparison in `effort_effects.json:design_based.ht_comparison` additionally needs
`--ht-probabilities FILE --ht-design FILE` (see "Horvitz-Thompson comparison" below). Seeds are fixed
(20261130 and offsets of it); the same commands give the same files.

## 1. Exact specification of the primary fit (for an independent reimplementation)

**Rows.** `data/benchmark/games.csv`, keeping a row when all hold:
- `vocabulary` is `person-do-thing` or `thing-do-thing` (the keyed historical `bear-eat-fish` is excluded);
- `source_run` has `"final": true` in `data/benchmark/sources.json` (this excludes `pilot-20261116` and
  `strings-nocount-20261117`, which used earlier prompt wording; 44 runs remain);
- `counted` is 1 (this excludes the 16 readings of eight GPT-6.2 Astra messages that were written without their
  effort setting; `audit/13-prompts-and-requests`);
- `outcome == "played"` (a graded reading; treatment (a)).

That gives **24,234 graded readings** (of 27,449 assigned readings in those runs), 9,154 messages, 45 targets,
29 models, 127 writer-players and 127 reader-players. Outcome: `y = score / 3`.

**Players.** writer-player = (`encoder_model`, `encoder_effort`); reader-player = (`decoder_model`,
`decoder_effort`). Effort levels: low, medium, high, xhigh, max, exactly as recorded.

**Linear predictor** (rating points), for reading r with writer (i, a), reader (j, b), target k, vocabulary l:

    eta_r = e_i + alpha_a + u_(i,a) + d_j + beta_b + w_(j,b) - q_k - v_l
    z_r   = eta_r * ln(10) / 40,      mu_r = 1 / (1 + exp(-z_r))

so `log10(mu/(1-mu)) = eta/40`, and the reported ratings are `E(i,a) = 100 + e_i + alpha_a + u_(i,a)`,
`D(j,b) = 100 + d_j + beta_b + w_(j,b)`.

**Parameters and reference constraints.**
- `e_i` for every model that appears as a writer (29), `d_j` for every model that appears as a reader (29).
- `alpha_a` for a in {medium, high, xhigh, max}; `alpha_low = 0`. Same for `beta_b`; `beta_low = 0`.
- `u_(i,a)` for every writer-player with a != low and at least one graded reading (98 parameters);
  `u_(i,low) = 0`. Same for `w_(j,b)` (98).
- `q_k` for the 45 targets; `v_l` for `thing-do-thing` only, `v_(person-do-thing) = 0`.
- 308 parameters in all.

**Objective** (minimised; every parameter and scale converted to natural-log-odds units by multiplying rating
points by c = ln(10)/40 = 0.0575646):

    sum_r [ log(1 + exp(z_r)) - y_r z_r ]
      + 1/2 sum_i (c e_i)^2 / (30c)^2 + 1/2 sum_j (c d_j)^2 / (30c)^2
      + 1/2 sum (c u)^2 / (5c)^2     + 1/2 sum (c w)^2 / (10c)^2
      + 1/2 sum_k (c q_k - c qbar)^2 / (30c)^2,  qbar = unweighted mean of the 45 q_k
      + 1/2 (c v)^2 / (100c)^2
    (alpha, beta unpenalised; no dispersion parameter; every graded reading has weight 1)

Equivalently, in rating points: Gaussian penalties with standard deviations 30 (e, d, centred q), 5 (u),
10 (w), 100 (v). The scales 5 and 10 were chosen by grouped cross-validation (`cv.json`); 30 and 100 are
those of the first draft.

**Optimiser.** Newton's method with the exact Hessian and backtracking line search, from zero, stopped when the
largest absolute gradient component (natural-log-odds units) is below 1e-9; it converges in 8 iterations. The
problem is strictly convex, so any correct optimiser reaches the same point; agreement to 0.01 rating points is
expected.

**Check.** Restricted to the low grid (`coverage-20261117`, `coverage-read2-20261117`, `low-joiners-20261117`)
with model main effects only (no alpha, beta, u, w), the same code reproduces `tools/ratings.py` exactly:
`python3 -B tools/global_ratings.py --check-lowgrid` (Claude Fable 5.2 122.10, Gemini 4 Carbon 121.27, GPT-6
Astra 119.79, GPT-6.2 Astra 113.23 as the first draft's sqrt(E*D), not PELO; every model and role within 0.005).

## 2. Estimands (one sentence each)

- **Player rating E(i,a), D(j,b).** The rating of model i writing (reading) at requested effort a, on the common
  scale where 100 is roughly the average model at low effort and 40 points multiply the odds of the expected grade
  fraction by ten, adjusted for partner, target and vocabulary, and shrunk as specified above.
- **Combined rating, PELO: C(i,a) = (E(i,a) + D(i,a)) / 2**, for a model@effort measured in both roles; the arithmetic
  mean replaces the first draft's sqrt(E*D), which depends on the arbitrary centre of 100.
- **alpha_a (beta_b).** The effect of requested effort a relative to low on a model's writer (reader) rating,
  common to all models, identified by within-model comparisons, i.e. a precision-weighted average over the models
  measured at both a and low of their gain, on targets and partners as sampled.
- **u_(i,a) (w_(j,b)).** Model i's departure from the common effect of level a, shrunk toward 0.
- **q_k, v_l.** Target difficulty and vocabulary handicap in rating points.
- **Same-developer term b.** Rating points added to the linear predictor when writer and reader share a developer
  (`relation != cross_developer`), unpenalised, conditional on all player ratings.
- **Treatments of missing outcomes.** (a) graded readings only: skill given a reply. (b) token-ceiling outcomes
  scored 0 and charged to the player whose reply was cut, refusals excluded: delivered skill under the ceiling as
  run, setting content filters aside. (c) cuts, refusals and unreadable replies scored 0, each charged to the
  player whose call failed: delivered skill end to end, including provider content filters. (b) and (c) are two-stage:
  the other role's ratings, q and v are held at fit (a) as offsets and each role's e, alpha, u (or d, beta, w) are
  re-estimated with the same penalties on graded readings plus that role's own failures; so a reader's failure
  never lowers a writer's rating. On graded readings alone the two-stage estimate reproduces fit (a) to 3e-14.
- **Design-based contrasts** (`effort_effects.json:design_based`). The mean, over models (equal weight per model),
  of the within-model mean paired grade difference between level and low (or between adjacent levels) on the same
  frozen message (readers) or the same problem and reference reader (writers), on the panel's 16 targets.

## 3. Files and columns

### `players.csv` (one row per player and role; 254 rows)
| column | meaning |
|---|---|
| role, model, developer, effort | the player |
| rating | primary fit (a), rating points |
| ci95_message_lo/hi | 95% percentile interval, 1,000 bootstrap resamples of messages within target (all readings of a drawn message kept together). For a player with few readings this measures the variability of the shrunk estimate, not the uncertainty of the player: use the Laplace interval |
| ci95_target_lo/hi | 95% percentile interval, 1,000 two-stage resamples: whole targets (45 of 45; a target drawn twice enters as two targets with their own difficulties), then messages within each drawn target |
| se_laplace, ci95_laplace_lo/hi | standard error and +-1.96 SE interval from the inverse penalised Hessian (the Gaussian approximation to the posterior the penalties define), for the rating relative to the mean low rating of the role; includes the prior variance of the departure, ignores clustering |
| graded | graded readings of this player (the readings its rating rests on) |
| fewer_than_30_graded | 1 if graded < 30: the rating is then dominated by the shrinkage toward e_i + alpha_a |
| assigned | assigned readings: for writers all assignments of its messages; for readers those where a message existed |
| completion | graded / assigned (for writers this also counts the reader's failures) |
| own_completion | 1 - (this player's own cuts, refusals and unreadable replies) / assigned |
| own_cut, own_refused, own_unreadable | this player's own failures (token ceiling, refusal, unparseable reply) |
| partner_failed | writers only: assignments lost because the reader failed |
| median_reasoning_tokens, share_zero_reasoning, calls_with_tokens | provider-reported reasoning tokens: writers per completed message (once per message), readers per graded reading |
| rating_b_cuts_as_0, rating_c_cuts_refusals_as_0 | two-stage treatments (b) and (c) |
| ci95_message_b_lo/hi, ci95_message_c_lo/hi | message-bootstrap intervals for (b) and (c) |
| rating_binary_outcome | the same model fitted to y = 1[grade = 3] (log10-odds of full credit; a different scale) |
| departure_from_common_effect | u_(i,a) or w_(j,b) (blank at low, where it is 0 by definition) |

### `models.csv` (one row per model)
writer/reader/combined (PELO) ratings at low and at high with both bootstrap intervals and a Laplace interval for the
combined rating; graded readings per role and level; `best_supported_effort` (level with the most graded readings
in both roles combined: low for 27 models, high for GPT-6.2 Astra and GPT-6.2 Sol) and `combined_at_best_supported`;
`model_summary` = **PELO at low effort**, the one level every model has (rankings compare models at a
common requested effort; note that through e_i a model's low rating also uses its readings at other levels, since
u_low = 0: a refit on low/low readings only moves low ratings by up to 6.9 points,
`sensitivity.json: low_low_readings_only`); `combined_low_sqrt_ED` (the first draft's geometric mean, for
comparison); `writer_main_effect_e`, `reader_main_effect_d`. Sorted by `combined_low`.

### `effort_effects.json`
- `headline`: for each role and level, the model-based effect (both bootstrap intervals, leave-one-model-out and
  leave-one-run-group-out jackknife SEs, treatments (b) and (c)) beside the matched-panel estimate (grade points
  and translated into rating points, with problem, model and crossed intervals, the model-implied value on the same
  pairs, the delivered and completion measures) and the effort-round estimate, with the models, pairs and problems
  behind each.
- `model_based`: alpha/beta under (a), (b), (c) and the binary outcome, each with estimate, `ci95_message`,
  `ci95_target` (targets then messages), bootstrap SDs; `jackknife` (over the 29 models and over 8 run groups:
  between-model and between-design spread that the bootstraps do not see); `support` (models and readings bridging
  each level to low); `binary_vs_fractional`; `crossed_effort_interaction` (model-based writer x reader effort
  interaction terms); `combined_rating_arithmetic_vs_geometric` (largest |(E+D)/2 - sqrt(E D)| over all
  model@effort, and at low).
- `design_based` (from `effort_matched.py`): for each panel and contrast, three measures (`graded`, `delivered`,
  `completion`), each with `per_model`, `pooled`, `per_model_poststratified` (families weighted equally within
  model), `pooled_poststratified`, the numbers of `models`, `pairs`, `problems` (targets) and `items`
  (target x vocabulary), and 95% intervals from bootstraps over problems, over models and over both (crossed; the
  product bootstrap is conservative for crossed designs, McCullagh 2000) plus a variance-components interval
  (`_components`: estimate +- 1.96 sqrt(var_problems + var_models)); `balanced` (the 18 models with all five
  levels); `dose_response` (also with cut replies scored 0); `factorial`; `reread_noise`; `cut_shares_final_runs`;
  `ht_comparison` (per model and contrast: Horvitz-Thompson weighted vs unweighted). Completion is over every pair
  (a writer's own call outcome is known even when its reader failed); delivered excludes pairs whose fixed player
  failed, which for writers biases it slightly toward the failing arm (a writer failure is never excluded that way).
  Panels: `read`, `write` (primary), `ladder`, `repeat`, `effort_read`, `effort_write` (replications; the
  effort-round writer pairs prefer the low reading made under the calibration arm's 8,000-token ceiling).
- `design_vs_model`: on exactly the graded matched pairs, the observed mean difference beside the model-implied
  one, for the primary fit (in sample), the fit without the matched panels (out of sample), the fit with
  target-by-effort departures and the fit without the effort round; `observed_in_rating_points` translates an
  observed grade difference into the common rating shift that reproduces it under the primary fit, with the
  translated 95% interval.

### `cv.json`
Grouped 10-fold cross-validation by message, 3 repeats: the ladder of models (targets and vocabulary only; +
model main effects; + common effort effects; + shrunk departures at several scales; fully free player effects),
the full tau_u x tau_w grid, the chosen scales, the scales within one standard error, a check of the main-effect
scale, the target-by-effort extension, the binary-outcome ladder, and residual checks (same developer, writer
skill x reader skill, effort x target difficulty) on held-out residuals.

### `calibration.csv`
Held-out (out-of-fold) predictions of the chosen model, first repeat, in deciles: predicted mean, observed mean,
their difference, the standard error of the observed mean, and the prediction range.

### `sensitivity.json`
Point refits of the primary specification on other run sets and settings: (i) the two fixed grids only, (ii)
without the frontier runs, (ii-b) without the frontier runs' re-reads of messages written in earlier runs (those
messages were chosen after high earlier scores), (iii) without the matched panels, (iv) with the earlier-prompt
runs, (v) with token-ceiling terms (8,000 and 32,000 against 64,000, per role, with a message bootstrap of those
terms), (vi) the high grid restricted to the 24 problems every high-grid writer wrote and to the 60 problems
written by the 23 writers with at least 60, (vii) with target-by-effort departures, (viii) with a writer-skill x
reader-skill bilinear term (with a message bootstrap of gamma and the effects), (ix) with one Gaussian effect per
message at the residual-covariance estimate of their spread and at 50 points; also low/low readings only (low
ratings), without the effort round, the cheap-model grids or the calibration run, half and double the shrinkage
scales, the common-gain model (tau = 0) and main-effect scales 20 and 45. For each: the effort effects with their
change from the primary and whether it exceeds the half-width of the primary's 95% message interval; alpha + beta
per level with a flag saying whether the writer/reader split is identified (it is not when no reading has its two
players at different efforts at that level, as in (i), where the solver's split is arbitrary and is flagged); the
largest player changes among players with 30 or more graded readings, excluding players at a level whose split is
not identified.

### `same_developer.json`
The term in the global model with message and target bootstrap intervals, a leave-one-model-out jackknife SE and a
permutation test (developer labels shuffled over the 29 models, group sizes kept, 2,000 draws); decompositions by
effort combination, by design and by developer, each with message-bootstrap intervals and (by effort and by
developer) permutation references, whose spread includes the pair-level heterogeneity the bootstrap ignores; the
term with reader failures scored 0 in one joint fit; reader refusal rates by developer and pairing; the
first-draft model refitted on each grid alone; and the global model on the two grids only.

### `connectivity.json`
The comparison graph (writer-players and reader-players as nodes, graded readings as edges): components, and for
each effort level and role the models and readings that bridge it to low, and the number of readings whose two
players are at different efforts (the only readings that separate alpha from beta).

### `matched_pairs.csv` (one row per pair used in the design-based analysis)
`panel` (read, write, ladder, repeat, effort_read, effort_write), `source_run`, `model` (the varied player),
`partner` (the fixed player), `question_id`, `vocabulary`, `family`, `lo_level`, `hi_level`, `lo_/hi_encoding_id`,
`lo_/hi_game_id` (rows of games.csv), `lo_/hi_outcome`, `lo_/hi_score`, `lo_/hi_tokens` (reasoning tokens of the
varied player), `fixed_failed` (the fixed player failed in either reading: the pair is out of the delivered and
completion measures), `lo_/hi_varied_failed`, `lo_/hi_cut`, and the three differences `graded_diff` (blank
unless both graded), `delivered_diff`, `completion_diff`. Every pair of levels of a unit is listed (low-medium,
low-high, ..., xhigh-max).

## 4. Horvitz-Thompson comparison

The checkout's `docs/helpers/matched-panel-20261117/weighted_contrasts.py` weighted each matched pair by
mass/pi, with pi a joint item-and-reference inclusion probability replayed 16,384 times by `replay_sampling.py`.
Its outputs are not preserved in the checkout. To recompute them, `replay_sampling.py` was copied to a scratch
directory with its two path lines (`here`, `root`) pointed at the read-only checkout, run there (it writes only to
its argument), and its `selected_reference_probabilities.csv` passed to
`tools/effort_matched.py --ht-probabilities FILE --ht-design <checkout>/docs/helpers/matched-panel-20261117/design.json`.
`ht_comparison` lists, per model and contrast, the coefficient of variation of the weights within model and the
weighted and unweighted means.
