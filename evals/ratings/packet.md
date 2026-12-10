# Review packet: ratings

One self-contained file for reviewing this evaluation without running code. Built by
`tools/build_packets.py`; do not edit. Repository: https://github.com/nelionel/no-person-think-same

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

# Evaluation: one rating per model

## In brief

- **Claim:** Each model has one writer rating and one reader rating; requested effort is a separate effect, the same for every model.
- **Result:** Fable 5.2 rates highest (127.4), then Gemini 4 Carbon (123.7); GPT-6.2 Astra is 7th of 29 (114.9). High effort adds 11 points for a writer, 9 for a reader.
- **The catch:** Effort does not help every model equally (a median of 2.8 points at any one effort), and ratings count graded readings only, which favours models that refuse.
- **Check it:** `python3 -B evals/ratings/check.py`

---

## Details for reviewers

**The rating checked here** is the November fit: `data/analysis/global/unified.csv` and `unified.json`, written by
`tools/unified_ratings.py`. Since 2 December 2026 the rating that the repository reports is
`data/analysis/robust/ratings.csv` (every valid game of November and of 2 December); `tools/check_robust_ratings.py`
refits it.
**The fit by effort:** `tools/global_ratings.py` and the other files of `data/analysis/global/` (its `README.md`
gives the exact specification). **Audit:** [`audit/12-global-ratings`](../../audit/12-global-ratings/REPORT.md),
which replaced the first draft's separate fits of the two grids.

### One rating per model

The model: log10 odds of the expected grade / 3 = [W_i + R_j - 200 + alpha_a + beta_b - q_k - v_l] / 40. W_i is
model i's rating as a writer and R_j model j's as a reader; alpha_a and beta_b are what the writer's and the
reader's requested effort add over low, the same for every model; q_k is the difficulty of the target and v_l the
handicap of the 20-word list. 100 is the average model, and 40 points are tenfold odds. A model's rating is the
mean of its two. The requested effort is a condition of the game, like the word list: it is not part of a rating.

| Rank | Model | Rating (95%) | As writer | As reader | Counting its own failures |
|---|---|---|---|---|---|
| 1 | Fable 5.2 | 127.4 (125.4 to 130.2) | 127.9 | 126.8 | 119.1 |
| 2 | Gemini 4 Carbon | 123.7 (120.9 to 127.0) | 122.2 | 125.2 | 116.1 |
| 3 | Gemini 4 Argon | 121.2 (119.1 to 123.5) | 118.0 | 124.5 | 120.8 |
| 4 | GPT-6 Astra | 117.8 (116.0 to 120.5) | 116.7 | 118.9 | 118.0 |
| 5 | GPT-6.1 Sol | 117.8 (116.1 to 119.5) | 119.8 | 115.8 | 118.6 |
| 6 | Gemini 4 Hydrogen | 116.8 (114.5 to 119.2) | 116.7 | 116.9 | 116.0 |
| 7 | GPT-6.2 Astra | 114.9 (113.1 to 117.0) | 110.5 | 119.4 | 115.0 |
| 8 | Fable 5 | 114.6 (112.2 to 117.3) | 120.1 | 109.2 | 102.2 |
| 9 | Fable 5.1 | 114.1 (111.8 to 116.4) | 115.5 | 112.6 | 100.6 |
| 10 | Opus 5.5 | 108.7 (106.8 to 110.5) | 107.2 | 110.1 | 108.7 |
| 11 | GPT-6.1 Terra | 106.7 (105.2 to 108.2) | 103.5 | 109.9 | 107.5 |
| 12 | GPT-6.2 Sol | 106.7 (105.1 to 108.3) | 103.1 | 110.2 | 107.2 |
| 13 | GPT-5.5 | 106.6 (104.5 to 108.7) | 109.2 | 103.9 | 106.6 |
| 14 | GPT-5.6 Sol | 103.3 (101.3 to 105.7) | 105.5 | 101.1 | 103.4 |
| 15 | Opus 4.6 | 102.6 (100.7 to 104.6) | 107.0 | 98.3 | 91.3 |
| 16 | Kimi K3.1 | 100.3 (98.6 to 102.0) | 103.0 | 97.7 | 101.2 |
| 17 | Grok 4.7 | 98.0 (96.0 to 99.9) | 98.0 | 98.0 | 98.0 |
| 18 | Opus 5 | 97.7 (95.5 to 100.0) | 96.6 | 98.8 | 92.5 |
| 19 | Opus 4.7 | 95.8 (92.8 to 98.8) | 96.1 | 95.5 | 77.0 |
| 20 | GPT-5.6 Terra | 93.3 (90.8 to 95.6) | 92.0 | 94.5 | 93.4 |
| 21 | Opus 4.8 | 91.9 (88.6 to 94.6) | 87.3 | 96.5 | 61.9 |
| 22 | Kimi K2.6 | 88.1 (80.3 to 96.0) | 89.6 | 86.6 | 87.0 |
| 23 | Sonnet 5.5 | 84.6 (82.7 to 86.5) | 87.5 | 81.7 | 84.6 |
| 24 | GPT-5.6 Luna | 83.9 (81.9 to 85.6) | 83.5 | 84.4 | 83.6 |
| 25 | Kimi K3 | 83.3 (81.0 to 85.8) | 75.2 | 91.4 | 84.2 |
| 26 | Grok 4.6 | 80.2 (78.0 to 82.2) | 70.5 | 89.8 | 80.6 |
| 27 | GPT-6 Luna | 73.2 (71.4 to 75.0) | 70.9 | 75.6 | 74.2 |
| 28 | Haiku 4.5 | 66.7 (63.8 to 69.2) | 73.8 | 59.5 | 67.0 |
| 29 | Haiku 5.5 | 60.1 (58.0 to 61.9) | 72.9 | 47.3 | 57.3 |

- **Intervals** come from 1,000 resamples of messages within target. Resampling whole targets widens them: for
  Fable 5.2, 122.7 to 132.6.
- **Effort, over low** (95%): writer medium +4.0, high +11.0 (9.4 to 12.6), very high +13.0, maximum +19.5;
  reader medium +5.2, high +8.9 (7.6 to 10.2), very high +11.1, maximum +16.1. The 20-word list costs
  16.9 points. [`evals/effort`](../effort/) measures the effort effect a second way, on matched pairs, and
  finds less for readers.
- **Counting its own failures.** The last column scores a model's cut replies, refusals and unreadable replies
  as 0, with the other side held as fitted. The order changes: Gemini 4 Argon leads (120.8), ahead of
  Fable 5.2 (119.1), and Opus 4.8 falls from 91.9 to 61.9. The rating is skill given a reply;
  the last column is what a user gets.
- **What one number hides.** A fit with a term for each model at each effort (below) predicts held-out
  readings slightly better (log loss 0.4382 against 0.4404; difference 0.0023, standard error 0.0004). In
  that fit a model at one effort sits a median of 2.8 points from its rating plus the common effect; the
  largest gap is 17 points (Haiku 5.5 as a reader at maximum effort). Those ratings by effort are in
  `players.csv`.
- **Partners matter.** Pairs of similar skill do better than the model predicts, so a rating averages over the
  partners a model met (`cv.json: skill_by_skill_bilinear`; details below).

The rest of this page describes that fit by effort.

### Question

Can every model, at every requested reasoning effort and in each role (writer, reader), be placed on one rating
scale, so that a model's gain from effort and the difference between models are read off the same axis? How large
is the average effect of each effort level, and how well does the model predict readings it was not fitted on?

### Design

- **Population:** every graded reading in the two ordinary vocabularies (`person-do-thing`, `thing-do-thing`) of
  the 44 runs with the final prompt wording: **24,234 graded of 27,449 assigned readings**, 9,154 messages,
  45 targets, 29 models; 127 writer-players and 127 reader-players (a player is model@effort in one role).
  `bear-eat-fish` (a keyed historical condition) and the two earlier-prompt runs are excluded (the latter enter a
  sensitivity analysis and change nothing beyond 0.6 points). So are the 16 readings of eight messages that were
  written with no effort setting (`counted` 0 in `games.csv`; audit 13).
- **Model:** a many-facet Rasch-type model with a fractional outcome (Linacre 1989; Papke and Wooldridge 1996):
  log10 odds of E[grade/3] = [E(i,a) + D(j,b) - 200 - q_k - v_l]/40 with E(i,a) = 100 + e_i + alpha_a + u_(i,a)
  and D(j,b) = 100 + d_j + beta_b + w_(j,b). Not Elo in the pairwise sense; the unit is the first draft's
  (40 rating points = tenfold odds).
- **Shrinkage:** e, d and the centred target difficulties: Gaussian, scale 30; vocabulary handicap: 100; the
  model-by-effort departures u, w: scales 5 and 10, **chosen by grouped 10-fold cross-validation by message**
  (3 repeats) over an 11 x 11 grid.
- **Uncertainty:** 1,000 bootstrap resamples of messages within target (headline intervals) and 1,000 two-stage
  resamples of targets and then messages ("on new targets"); Laplace intervals for single players (they include the
  prior); leave-one-model-out and leave-one-run-group-out jackknives for the effort effects.

### Result (numerators and denominators)

- **The comparison graph is one connected component** (127 + 127 players, 24,234 graded readings). Each effort
  level is linked to low by every model measured at it: medium 26 models (1,675 writer / 1,386 reader readings at
  medium), high 28 (6,786 / 7,192), xhigh 23 (2,028 / 1,774), max 21 (1,603 / 1,613). The writer/reader split of an
  effort effect is identified only by readings whose two players are at different efforts (2,081 with a high writer,
  2,487 with a high reader); the two fixed grids alone identify only the sum.
- **Cross-validation** (held-out log loss per reading; lower is better): targets and vocabulary only 0.5832;
  + model main effects 0.4589; + common effort effects 0.4404; + shrunk departures (chosen) **0.4382**; fully free
  player effects (the earlier "joint fit by level"; best of four scales) 0.4390, worse by 0.0009 (SE 0.0003).
- **Effort effects relative to low** (rating points; 95% intervals: messages within target / targets then
  messages): writer medium +4.7, high **+11.3** (9.7 to 13.1 / 9.0 to 14.1), xhigh +13.3, max +19.1; reader
  medium +5.3, high **+8.8** (7.4 to 10.2 / 6.9 to 11.0), xhigh +10.4, max +16.9. Leave-one-model-out standard
  errors are two to three times the bootstrap's (high: 2.2 writer, 1.6 reader). With token-ceiling outcomes counted as 0 for
  the player whose reply was cut: writer max +14.1, reader max +11.0. The matched panels in
  [`evals/effort`](../effort/) give a reader gain at high of about 4 points, not 9.
- **Top PELO at low effort** (PELO, the combined rating, is the arithmetic mean of writer and reader): Claude Fable 5.2 127.2 (95%:
  124.7 to 130.1), Gemini 4 Carbon 122.8, Gemini 4 Argon 119.9, GPT-6.1 Sol 118.8, GPT-6 Astra 117.5.
- **Reproduction:** restricted to the low grid with no effort terms, the code reproduces `tools/ratings.py`
  exactly (Fable 5.2 122.10, Carbon 121.27, GPT-6 Astra 119.79, GPT-6.2 Astra 113.23 as the first draft's sqrt(E D), not PELO). Two separately
  written implementations (the orchestrator's and a referee's) agree with `players.csv` to 0.005 on all 254 players.

### What this shows, and what it does not

Shows: one scale on which model@effort players are comparable, with a common effort effect estimated within model
and model-specific departures shrunk by a cross-validated amount; it predicts held-out readings better than both
the common-effect model and the fully free model.

Does not show: that the effort effects are causal effects of reasoning (the label is a request, not a measurement:
see `evals/effort/`); that the additive model is right (held-out residuals show a strong writer-skill x reader-skill
interaction, and a bilinear term improves held-out loss by 0.0054, SE 0.0007, more than the effort departures:
`cv.json: skill_by_skill_bilinear`); that the reader effect agrees with the cleanest paired design (it does not:
`effort_effects.json: headline`); that ratings at xhigh and max, which rest on few models and partly on selected
targets and re-read messages, generalise; anything about human readers.

### Limits

- A rating counts graded readings only. With each model's own refusals and cut replies scored 0 (column
  `rating_c_cuts_refusals_as_0` of `players.csv`), Claude Fable 5.2's writer rating at low effort falls from 127.8
  to 110.5 (76 refusals in 406 assignments) and Gemini 4 Carbon's from 121.7 to 112.9 (27 cut replies).
- Writers differ in length: in the high-effort grid GPT-6.2 Astra's messages average 211 words and GPT-6 Astra's
  660, and audit 11 found that length accounts for most of the writer gap between the two.
- Reader calls of GPT-6.2 Astra were served by Amazon Bedrock, Azure and OpenAI, and those of GPT-6.2 Sol by Azure
  and OpenAI; GPT-6 Astra and GPT-6.1 Sol were served by OpenAI alone (`decoder_host` in `games.csv`). Audit 11
  found no consistent host effect.
- Every model was sent the same prompt (audit 13). Eight GPT-6.2 Astra messages planned at maximum effort
  were written with no effort setting. Their 16 readings are marked `counted` 0 in `games.csv` and are in no
  rating here. Counting them, as this page did until 1 December 2026, that model's rating was 114.85, not
  114.93.

### Check it

```bash
python3 -B evals/ratings/check.py                    # independent recomputation, exit code 1 on mismatch
python3 -B evals/ratings/check.py --full             # also re-runs the cross-validation (production code)
python3 -B evals/ratings/check.py --data DIR         # on another copy of data/benchmark/
python3 -B evals/ratings/check.py --published DIR    # against another copy of data/analysis/global/
```

The check does not import `tools/global_ratings.py`: it builds the primary fit from the specification with its own
index arrays and scipy's L-BFGS-B and compares it with `players.csv` (every player with 30 or more graded readings),
`models.csv` (PELO at low and high), `effort_effects.json` (the eight effects), the first draft's four low-grid
ratings and `expected.json` (494 comparisons, tolerance 0.05 points). Tested 2026-11-30:
- on a copy of `games.csv` with one coverage grade changed (game 0, 3 to 0) and one matched-read grade changed
  (game 22193, 3 to 1): 17 mismatches (e.g. Kimi K3.1 Pro writing at low 103.29 to 103.08, Grok 4.7 reading at low
  99.28 to 99.01, Claude Fable 5.2 reading at high 137.52 to 137.28), exit code 1;
- with the true data against a copy of `players.csv` in which one rating was raised by 0.3 points: 1 mismatch, exit 1;
- on the true files: 494 of 494 agree, exit code 0.

### Questions a reviewer should ask

1. Are model@effort players really on one scale, or only linked through the shrinkage? One connected graph, every
   level linked to low within model; but the writer/reader split depends on the crossed designs
   (`sensitivity.json` shows how it moves without the frontier or matched runs).
2. What does the shrinkage do to a player with 2 readings? It sits at its model's low rating plus the common effect
   (Claude Fable 5.2 writing at max: 146.9 = 127.8 + 19.1). 52 players rest on fewer than 30 graded readings and
   are flagged; their Laplace intervals (median half-width 13 points) include the prior.
3. Why should the effort effect be the same for every model and target? It is not assumed for models (u, w);
   target-varying effects are tested as an extension and help held-out loss slightly without moving the averages.
4. Do intervals that resample messages within target understate uncertainty for new targets? Yes: the two-stage
   target intervals are 1.2 to 2.9 times wider (median 1.5); both are published.
5. Are refused and truncated readings ignorable? No: treatments (b) and (c) in `effort_effects.json`.
6. Is the additive model adequate? Not fully: `cv.json: residual_checks` and the bilinear sensitivity.

## Output of the check script

```text
$ python3 -B evals/ratings/check.py --print
usage: check.py [-h] [--data DATA] [--full] [--write-expected]
                [--published PUBLISHED]
check.py: error: unrecognized arguments: --print

$ python3 -B evals/ratings/check.py
ratings: 688 of 688 comparisons agree (independent L-BFGS fit; optimizer max gradient 1.4e-05)
```

## Data rows

(no row sample for this evaluation: see its README for the files)

## Known issues that bear on this evaluation

PST-Elo, in these findings, is the first draft's combined rating, sqrt(writer × reader); since A12-F12 the combined rating is PELO, the mean (writer + reader) / 2.

- **A11-F01** (major; stated) Ratings at a requested effort are not capability rankings: at 'low' the GPT-6.2 models did not reason. At requested low effort, 87/90 GPT-6.2 Astra and 88/90 GPT-6.2 Sol writer calls report zero reasoning tokens (GPT-6 Astra 6/90, GPT-6.1 Sol 4/90), on every host including OpenAI's own. What was done: No rating here is compared with an outside index. evals/effort and evals/ratings say a requested effort is a request, not a measured amount of reasoning.
- **A11-F02** (major; fixed) The high-effort grid is uneven: twelve models wrote only 24-60 of its 90 problems. The dearest writers were never completed in the high grid, while late-joining models wrote all 90 problems. Refitting on the 60 problems GPT-6 Astra wrote halves its combined gap to GPT-6.2 Astra (6.3 to 3.1 points) and removes the reader gap (+3.5 to -1.0). The rating model assumes no model-by-problem interaction, so unequal coverage can move ratings by a few points. What was done: One global model replaces the per-grid fits, with a sensitivity check on the problems every high-grid writer wrote; evals/cross-developer reports the incomplete grid.
- **A12-F01** (major; fixed) Separate per-grid ratings replaced by one global scale; low-effort ratings and ranks shift. One fractional-logit many-facet model over all 24,249 graded readings of the 44 final-prompt runs places 127 writer-players and 127 reader-players (model@effort) on one connected scale. At low effort the combined ratings differ from the first draft's low-grid fit by up to 5.2 points (Claude Fable 5.2 122.1 to 127.3; Gemini 4 Hydrogen +4.5; Claude Opus 4.6 +4.5; GPT-6 Astra -2.3; Claude Haiku 5.5 -4.2); GPT-6 Astra falls from 3rd to 5th and GPT-6.1 Sol rises from 6th to 4th. A model's low rating now also uses its other levels through e_i (a low/low-only refit moves low ratings by up to 6.4, median 1.4). What was done: One global model over every graded reading replaces the per-grid ratings, and models are compared at a common requested effort.
- **A12-F02** (major; stated) Model-based effort effects: writer +11.5, reader +8.8 at high; intervals hold models and runs fixed. Common effects over low (rating points; 95% messages within target): writer +4.9/+11.5 (9.9-13.0)/+13.7/+19.1, reader +5.3/+8.8 (7.5-10.1)/+10.4/+16.9 at medium/high/xhigh/max. Leave-one-model-out jackknife SEs are two to three times the bootstrap SDs (writer high 2.3, reader high 1.6; max 3.3); leaving out the frontier runs moves alpha_xhigh by -2.7 and beta_high by -1.8, leaving out the matched panels moves beta_max by +4.0, both beyond their intervals. What was done: evals/ratings gives the model-based effort effects with the leave-one-model-out standard errors, two to three times the bootstrap's, and evals/effort the matched-panel estimates beside them.
- **A12-F03** (major; stated) Reader effort gain: the cleanest paired design gives about half the model's figure; not resolved. Same reader model, same frozen message (matched-read; 28 models, 376 pairs, 16 targets): high minus low +0.080 grade points (95% problems 0.02-0.14; models 0.03-0.13; crossed -0.01 to 0.18), about +4 rating points; the global model implies +0.183 on exactly those pairs in sample and +0.205 out of sample. For writers the designs agree (+0.182 observed vs +0.231 implied). The effort round (other targets, 32,000-token ceiling, low readings from an earlier run) gives about three times the matched gains for both roles (readers +0.268, writers +0.556). Explanations checked: not the ceiling, not simple routing, partly target heterogeneity, the skill x skill misfit and the frontier runs; the rest [...] What was done: evals/effort says the reader's gain at high effort is not resolved: about 4 rating points in the matched panel and 9 in the global model.
- **A12-F04** (major; stated) Most of the apparent gain at max is the token ceiling. At max 9.7% of reader and 3.9% of writer assignments hit the ceiling (under 1.5% below max). Counting a cut as 0 for the player whose reply was cut lowers the max effects from +19.1 to +13.1 (writing) and +16.9 to +11.0 (reading). In the matched panels, max-low falls from +0.146 to +0.051 (readers) and +0.362 to +0.215 (writers) with failures as 0, and max is no better than high (-0.009 and -0.019). What was done: evals/ratings prints every maximum-effort effect with its value when cut replies count as 0, and evals/effort says most of the apparent gain at maximum effort is the token ceiling.
- **A12-F05** (major; fixed) The same-developer term is about +1 point in the global model, not +3, and is confined to low-effort play and Anthropic pairs. In the global model b = +0.96 (95% messages within target -0.19 to 2.18; permutation over developer labels p = 0.30). The first draft's +3.02/+3.11 is reproduced on each grid alone. Split terms: both players at low +3.3 (permutation p about 0.01), otherwise -0.2; Anthropic pairs +4.2, OpenAI pairs -1.7. Anthropic readers refuse their own developer's messages more often (26.7% vs 21.6%); with reader failures scored 0 the term is -1.1. What was done: evals/same-developer now leads with the global estimate (+0.93, interval -0.26 to 2.26), its split by effort and developer and the refusal asymmetry, and explains why the per-grid fits give about +3.
- **A12-F06** (major; stated) The additive model misfits: like-skilled pairs do better and mismatched pairs worse than predicted. Held-out residuals: slope on the product of standardised writer and reader ratings +0.032 (SE 0.0024); tercile cells low/low +0.050, high/high +0.039, mismatched -0.045 and -0.044. A bilinear term gamma(E-100)(D-100)/40 gives gamma = 0.69 and lowers held-out log loss by 0.0053 (SE 0.0007), more than all the effort departures (0.0023). Calibration of held-out predictions is S-shaped (+0.040 in the lowest decile, -0.040 in the third). Ratings are therefore averages over the partners each player met; designs that pair similar players (frontier, cheap-model grids) can inflate both. What was done: evals/ratings states the misfit: pairs of similar skill do better than the model predicts, so a rating averages over the partners a model met.
- **A12-F07** (major; stated) Frontier runs re-read messages selected on their earlier scores. The frontier runs re-read coverage messages that had scored 0.42 (r1), 0.54 (r2), 0.81 (r3low) and 0.70 (r4-readers) grade points above their item's mean in coverage; the matched-read messages were not selected (-0.01). With no message term, that quality is credited to the high/xhigh/max readers. Without the frontier runs beta_high falls by 1.8 and alpha_xhigh by 2.7; without only their re-reads beta_max falls by 1.1. What was done: evals/ratings says ratings at xhigh and max rest partly on selected targets and re-read messages, and the global model's sensitivities refit without the frontier re-reads.
- **A14-F01** (major; stated) The robust rating's intervals are approximate and somewhat narrow. In a small simulation on the released-plus-later design (the fitted ratings taken as the truth, the secret terms drawn again, the rating refitted), the spread of the secrets bootstrap was about 0.88 of the true error of a rating, so an interval read as 95% covers less. The messages interval holds the 45 secrets fixed and says nothing about other secrets. What was done: The README, the website and data/analysis/robust say beside the rating that its intervals are approximate and somewhat narrow, with the review's simulation; the messages interval is labelled as holding the 45 secrets fixed.
- **A14-F02** (major; stated) No interval contains the choice of partners, and three reader models supply about half of the readings. Neither bootstrap resamples the models a model played with, and the fit has no term by which a writer suits one reader better than another; the review found shifts between writer and reader models larger than sampling explains. The games of 2 December lean on four fixed readers, so three reader models (GPT-6.1 Terra, Claude Sonnet 5.5, Gemini 4 Hydrogen) supply about half of all graded readings: a rating is largely how those three read a model's messages and how its readings compare with theirs. What was done: The README, the website and data/analysis/robust say that no interval contains the choice of partners and how much of the readings three reader models supply.
- **A14-F03** (major; stated) Gemini 4 Neon's first place is not established. Gemini 4 Neon is first in the point estimate. On the games the review saw it was first in 88 of 100 refits on resampled secrets, and with intervals that are somewhat narrow and leave partners out (A14-F01, A14-F02) a share of refits does not establish a first place. A ranking that numbers models 1, 2, 3 claims more than the data show. What was done: Ratings are shown with their tie groups and the share of refits in which the first model is first; the README says that its first place is not established.
- **A14-F04** (major; stated) GPT-6.2 Astra against GPT-6 Astra: the fit separates them, like-for-like games alone do not. GPT-6.2 Astra is the worse writer and the better reader. On the review's snapshot the fit put its rating 4.0 points below GPT-6 Astra's (95% interval -6.8 to -1.0), but the games that compare like with like (the same message read by both; messages of the same secret written by both and read by the same reader at the same setting) give -1.8 +- 4.3, not separated from zero. The fit's difference rests partly on games the two did not share. What was done: The README, the website and data/analysis/robust give both numbers for GPT-6.2 Astra minus GPT-6 Astra: the fit's, recomputed on every build, and the review's like-for-like estimate.
- **A14-F05** (major; stated) The effort curves are shrunk toward the common effect. A model's own response to effort is shrunk toward the effect shared by every model: fitted on paired high-minus-low changes, the departures show about three quarters of their size. A curve that looks like the common one may hide a model that responds differently; thin cells show mostly the common effect. What was done: The README and data/analysis/robust say that the effort curves are shrunk toward the common effect, with the share of a departure the fit shows.
- **A4-F01** (major; fixed) Refusals dropped from every scored denominator are almost all Anthropic, often on harder clues, and the rating headlines move when they count. All 3,541 failed assignments (3,070 refusals, 469 token-limit, 2 unreadable) carry a recorded score of 0 with method no_guess/no_explanation but are excluded from score_played and from every rating fit. Of the 2,698 decoder refusals, 2,688 are Anthropic readers (Opus 4.8 refused 731 of 1,003 reads, Opus 4.7 513/934, Fable 5 337/784, Fable 5.1 336/821, Opus 4.6 326/999, Opus 5 177/810, Haiku 5.5 229/1,851); all 372 encoder refusals are Anthropic writers (Fable 5.2, the featured writer, refused 157 of 1,076 encoder assignments, 34 of its 160 in the low grid). For five Anthropic readers the refused clues were harder: other readers' mean grade on the clues they refused vs on the clues they [...] What was done: Every rate counts a refusal as a failure of the assignment. evals/game gives each model's refusals and the share from Anthropic models (3,060 of 3,070), and the global rating model also gives every player's rating with its own refusals and cut replies scored 0.
- **A5-F02** (major; stated) Named low-grid ranking (Fable 5.2 and Carbon on top) depends on dropping each model's own failures. The rating model uses scored games only. In the low grid Fable 5.2 refused 34 of its 160 writer assignments and Carbon hit the token limit on 23 of 171 writes and 17 of 194 reads; GPT-6 Astra, GPT-6.2 Astra and Gemini 4 Argon have no own failures. Counting every non-scored assignment as 0, GPT-6 Astra leads (121.8) and Fable 5.2 (115.1) and Carbon (111.8) fall to 5th and 7th. The archive's own 'own failures as 0' columns give Fable writer 103.2 (vs 122.0), Carbon writer 106.2 (vs 120.6) and reader 115.1 (vs 121.9). The manuscript states the model is 'among scored games' but does not say that the two top-rated models are the two with the most own failures. What was done: evals/ratings says ratings count graded readings only and gives the effect of counting each model's own refusals and cut replies: Claude Fable 5.2's writer rating at low effort falls from 127.8 to 110.0.
- **07-F12** (minor; stated) Harness logs write a missing reasoning-token field as 0. pst/openrouter.py _usage() sets reasoning_tokens to 0 when completion_tokens_details or its reasoning_tokens field is absent, so games.csv and the logs cannot distinguish 'reported zero' from 'not reported'. Analyses here read the raw reply bodies instead. What was done: data/README.md states that the harness logged a missing token count as 0. The cross-model counts of readings with no reported reasoning that it concerned are not in this repository; only the Kimi study remains.
- **A1-F02** (minor; stated) List targets: the decoder is told the exact number of items (3,527 decoder calls). For the six list targets the answer-type hint is 'a list of N unrelated things, in order: give them separated by commas.' with N = the target's item count (G1 2, G2-G4 3, G5 4, G6 5; checked against every G prompt). This is target-derived information that reaches the decoder outside the clue. Within the 46-target set it singles out G1, G5 and G6 (log2(46) = 5.5 bits each) and narrows G2-G4 to three. It survives full erasure, so a 'format-only' baseline on list targets would still know N. The preprint discloses it ('For lists it also receives the required number of entries'). Runs decoder calls: G1 328, G2 1,644, G3 492, G4 281, G5 353, G6 429. No list target occurs in results/. What was done: evals/game says that a list target's hint gives its number of items, that this alone singles out three of the six lists, and that no erased-message control exists for lists.
- **A1-F04** (minor; stated) xAI adds about 1,200 tokens of hidden input to every Grok 4.7 call; the decoder input is not fully recorded and differs by provider. Reported prompt_tokens minus the size of the stored prompt (word+punctuation pieces) is flat within each model and the same across providers of a model, except Grok 4.7: median excess 1,267 tokens on xAI (701 decoder calls in runs, range 1,174-1,278) against 56 on Amazon Bedrock (10 calls). An xAI reply reports 1,759 prompt tokens of which 1,152 were served from cache, i.e. a fixed prefix shared by all requests that the request itself does not contain; Bedrock-served Grok 4.7 replies show no such prefix. The three Grok 4.7 reads of short-pdt-five-families (C6) show the same +1,268. The prefix is constant, so it cannot carry a target, but its content is unknown, it is part of what the [...] What was done: evals/game states the constant prefix xAI adds to Grok 4.7 reader requests, and every assignment records the reader's host, so the two Grok 4.7 conditions can be told apart.
- **A10-F03** (minor; fixed) astracard: URL points to the wrong section; note mislabels the assessment. The bib URL .../gpt-6-2-astra-sol/obeying-restrictions is Section 4.1.2 'Obeying Restrictions' of the card and contains no NCRI text. The NCRI value is in Section 4.2.2.5 'External Evaluation for Monitorability - UK AISI' (PDF p. 116). The note 'UK AI Security Institute informational assessment of no-CoT capabilities' is inaccurate: 'Additional informational assessments' is the card's label for other sections (2.1.x); 4.2.2.5 is an external evaluation. The PDF's title is 'GPT-6.2 Astra and Sol System Card' (web page title 'GPT-6.2 System Card'). The number itself is correct: 'On the 'NCRI' measurement (without filler tokens) from Nanda, GPT-6.2 Astra scores 171', versus 'GPT 6 Astra (NCRI [...] What was done: No paper is shipped in this repository; the verified bibliography in audit/10-references/references.verified.bib points to the section with the value and names the assessment correctly. No result here uses it.
- **A10-F04** (minor; fixed) carboncard: note attributes the NCRI measurement to UK AISI; the report says Google DeepMind ran it. The bib note reads 'UK AI Security Institute evaluations' (printed in main.bbl). The report (Nov 2026, 94 pp.) never mentions UK AISI; Sec. 3.4.3.1 (PDF p. 43) says Google DeepMind 'ran a targeted check with thinking disabled across the 19-task No Chain of Thought Reasoning Index', giving 'without filler tokens (150.1 vs 150.3 on NCRI' for Carbon vs Argon. Sec. 3.1.2 states no new external (ESTP) capability evaluations were run for this release. The value 150.1 used by the paper is correct. What was done: No paper is shipped in this repository; audit/10-references/references.verified.bib credits Google DeepMind's own check. No result here uses it.
- **A10-F06** (minor; fixed) epoch: cited page is the methodology, values come from a dated CSV snapshot that has since changed. The manuscript's ECI values come from https://epoch.ai/data/eci_scores.csv retrieved 18 Nov 2026 (anc/external-indices.json), while the bib says 'Accessed 25 November 2026' and points at the methodology page. On 30 Nov 2026 the CSV gives GPT-6.2 Astra 171.64 (snapshot 174.17), Gemini 4 Carbon 169.1 (169.78), Claude Fable 5.2 173.16 (173.5), GPT-6 Astra 169.09 (169.2), Kimi K3.1 Pro 161.11 (161.36), Haiku 4.5 142.76 (unchanged). The GPT-6.2 card independently reports Epoch's 'ECI value of 174 compared to GPT-6 Astra's 169', consistent with the snapshot. The reported r=.741 (ECI vs PST-Elo) was not recomputed here. What was done: No paper is shipped in this repository; audit/10-references/references.verified.bib names the data file, its retrieval date and its hash. No result here uses ECI.
- **A11-F03** (minor; stated) GPT-6.2 calls were served by three hosts, their predecessors by one. OpenRouter routed GPT-6.2 Astra to Amazon Bedrock, Azure and OpenAI and GPT-6.2 Sol to Azure and OpenAI; GPT-6 Astra and GPT-6.1 Sol ran on OpenAI only. Mean grades by host differ by up to 0.4 with no consistent sign at 40-100 readings per cell. No host effect is visible; a small one cannot be excluded. What was done: evals/ratings states which hosts served the GPT-6.2 models and their predecessors, and that audit 11 found no consistent host effect.
- **A12-F10** (minor; fixed) The checkout's 'joint fit by level' shrank thin players toward 100 and fits worse. Fully free model@level players (scale 30, best of 15/20/30/45) lose to the structured model in grouped cross-validation by 0.0008 (SE 0.0002) held-out log loss; the structured model shrinks a thin player toward its own model's low rating plus the common effect instead of toward the average model. What was done: The global model replaces the checkout's joint fit by level, which evals/ratings shows fits held-out readings worse.
- **A12-F12** (minor; fixed) Combined rating sqrt(E*D) depends on the arbitrary centre. Replaced by (E+D)/2; the largest difference over all model@effort is 2.3 points (Claude Haiku 5.5 at medium), 1.3 at low. What was done: The combined rating is now the mean of the writer and reader ratings.
- **A13-F01** (minor; fixed) Eight GPT-6.2 Astra messages released as maximum effort were written with the effort setting dropped. In run frontier-r4-20261117 eight GPT-6.2 Astra writing calls planned at maximum effort were refused with a usage-policy notice (Amazon Bedrock 3, Azure 4, OpenAI 1). The harness of that day dropped the reasoning field and sent them again; they then ran with 0 to 292 reasoning tokens. The messages were released as maximum effort; their 16 readings (15 graded) were 15 of the 69 graded readings of GPT-6.2 Astra as a writer at maximum effort. With them counted that model's rating was 114.85; without them it is 114.93. What was done: The eight messages and their 16 readings are marked `counted` 0 in the released tables and are in no rating and no comparison by effort; the ratings were rebuilt without them on 1 December 2026.
- **A14-F06** (minor; fixed) The estimator's folder lacked the table of writer hosts, so the correction for the host KT reached the readers' side only. The release carries the reader's host but not the writer's. The estimator drops the games written or read on the host KT (which returned no reasoning at any setting) using a table of writer hosts that was not beside the code; run from there, the messages written on KT stayed in. What was done: The table of writer hosts is in audit/14-robust-ratings/data/, tools/robust_ratings.py reads it from there and stops when it is missing, and the audit's check compares it with the release.
- **A14-F07** (minor; fixed) No guard against a fit that has not converged or a join that went wrong. The solver returned whatever it had when it stopped, and later games were joined to released messages without checking that the writer, setting, secret and word list agreed or that no game was counted twice. What was done: tools/robust_ratings.py raises when a fit has not converged and when a later game repeats a game id or reads a message as written by another model, setting, secret or word list.
- **A5-F07** (minor; listed) Three printed values reproduce only from inputs rounded to 0.1. -19.7 (GPT-6 Astra sequential residual; unrounded joint ratings give -19.77, prints -19.8), the xhigh leave-one-out range '-9.3 to -4.0' (unrounded -9.37 to -4.04), and rho = -.598 (Kimi grade vs low-grid question Elo; unrounded -.597). The shipped scripts round ratings or difficulties to 0.1 before the regression or rank correlation. What was done: None of the three values is printed here to the precision at issue: the two residuals are not printed at all, and the website's Kimi scene shows the correlation as -0.60, which the unrounded inputs also give.
- **A5-F10** (minor; withdrawn) ECI leave-developer-out range uses a different roster from the 23-model comparison it accompanies. '.713-.847 for ECI' is computed on the 26 ECI-matched models; on the 23-model ECI/NCRI overlap used in the same paragraph it is .669-.880. NCRI's range (.880-.956) is the same either way. What was done: No rating is compared with an outside index anywhere in this repository.
- **A5-F15** (minor; fixed) Carbon was never assigned as a high-grid writer. 'Carbon had 50 scored high-effort reads and no scored writes': Carbon has 0 writer assignments in highgrid-20261117, not merely 0 scored ones. What was done: evals/cross-developer says that Gemini 4 Carbon wrote nothing in the high-effort grid.
- **07-F13** (note; withdrawn) Astra zero-token counts: low-grid numbers reproduce; GPT-6 Astra reader denominator differs. Withdrawn. This finding checked the first draft's counts of Astra calls at requested low effort that reported zero reasoning tokens against the low-grid run and the request-audit ledger. Its figures were removed from this audit's report, data and script on 8 December 2026: the note on this finding says they are not printed in this repository. What was done: The first draft's Astra request-audit figures are not printed in this repository; the reasoning each model reported at each effort is in the global model's player file.
- **A1-F10** (note; fixed) Same-developer pairs are 27% of scored readings in runs/; all separable. Over the 52 primary run folders (all except the early check and smoke folders): 25,168 scored readings, of which 6 same model (frontier-probe, different efforts), 6,909 same developer with a different model, 18,253 different developers. self_play is false for every scored reading. Per-run counts are in the data file; every row's game_id names both models. What was done: The headline rates in evals/cross-developer use pairs from different developers only. The global rating model, which pools every pair, has a same-developer term, and evals/same-developer says that 6,645 of its 24,234 graded readings pair two models of one developer.
- **A1-F13** (note; stated) Words of some targets are on the vocabulary and appear verbatim in clues. Content words of the target (or an alias) that are themselves listed words reach the decoder legitimately: E3 'think' in 539/539 runs decoder calls, F4 'see' 344/344 and 'again' 192/192 (PDT), F5 'before' 407/407, F6 'think' 332/332, E6 'many' 268/279, G2 'river' 32/34 (bear v0, where river also 'stands for' many). Not leakage, but part of these targets passes verbatim; relevant to per-question difficulty. What was done: evals/game notes that words of some targets are on the list and reach the reader, as the rules allow.
- **A10-F07** (note; withdrawn) NCRI values for the 23 models mix three measurement runs. Twenty-one NCRI values come from the frozen nocot-bench CSV (commit b5caf23). Carbon's 150.1 comes from Google DeepMind's own run, which measured Argon at 150.3 (the CSV has Argon at 151.18). GPT-6.2 Astra's 171 comes from UK AISI's run, which quotes GPT-6 Astra as 159 (CSV 159.04). The two system-card values are the two post-November releases used in the release-date check, so the 'exceeded the historical range' statement compares a third-party run with CSV values. What was done: No result here uses NCRI.
- **A10-F10** (note; withdrawn) 'Historical range' of NCRI refers to the 21-release roster, not the NCRI file. Both endpoints (68.33, 159.04) are in the CSV, but the CSV's overall minimum is -23.12 (gemma-3-270m). main.tex:134 says 'the historical range'; the Figure 6 caption correctly says 'range of the 21 earlier releases'. What was done: No result here uses NCRI or its range.
- **A11-F04** (note; stated) The GPT-6.2 models write much shorter messages, which accounts for most of the Astra writer gap at high effort. Mean message length at high effort: 211 words (GPT-6.2 Astra) against 660 (GPT-6 Astra). With log length in the rating model the writer gap falls from 8.9 to 2.4 points (Sol pair: 15.7 to 9.3). At low effort length explains little (12.4 to 10.7). GPT-6.2 Sol also uses off-list words in 91% of its low-effort messages. What was done: evals/ratings says the GPT-6.2 models write much shorter messages and that length accounts for most of the Astra writer gap.
- **A12-F08** (note; fixed) The Horvitz-Thompson weights of the matched panels were constant within model; weighting changed nothing. Replaying the checkout's sampling design (16,384 draws): within-model weight CV 1.5% (read arm) and 8% (write arm). HT minus unweighted: at most 0.014 grade points per model in the read arm, median 0.010 in the write arm, at most 0.01 for cross-model means. The checkout's own HT outputs are not preserved. What was done: The effort analysis uses no weights; evals/effort reports that the checkout's weights were constant within model.
- **A12-F09** (note; stated) A requested effort is not a measured amount of reasoning. At requested low, nine of the 29 models report zero reasoning tokens on more than half of their completed writing calls (Claude Fable 5.2, Opus 4.7, Opus 5, Opus 5.5, Sonnet 5.5, Gemini 4 Argon and Carbon, GPT-6.2 Astra 97%, GPT-6.2 Sol 97%). On OpenAI routes reported tokens come in steps of 518. Within pair, one e-fold more reasoning tokens goes with +0.027 grade points for readers and +0.053 for writers (+0.017 and +0.033 with cut replies scored 0). What was done: evals/effort says a requested effort is a request, not a measured amount of reasoning, and reports the reasoning tokens models reported.
- **A12-F11** (note; stated) The writer/reader split of effort effects is identified only by crossed readings. On the two fixed grids alone (players at equal efforts) only alpha+beta is identified (17.7 at high); the split rests on 2,081 readings with a high writer and a non-high reader and 2,502 the other way, and changes with which crossed design is included (grids + matched 11.1/6.2; + effort round 11.2/7.8; + frontier 11.5/8.7). What was done: evals/ratings says the writer/reader split of an effort effect rests on readings whose two players are at different efforts.
- **A12-F13** (note; stated) Crossed writer x reader effort interaction not resolved. matched-factorial: 175 quartets with all four graded (213 assigned), 28 writer models, 8 targets: interaction -0.07 (95% -0.29 to 0.12). What was done: evals/effort reports the crossed interaction as not resolved.
- **A13-F02** (note; stated) The token limit differed between runs (8,000, 32,000 or 64,000), not between models. At low effort writers had 8,000 tokens in 7,394 calls and 64,000 in 834; readers 8,000 in 8,041, 32,000 in 1,382 and 64,000 in 4,518. Above low the limit was 32,000 or 64,000. Every model has the same mix except Kimi K2.6, whose low-effort calls ran almost all at 64,000. What was done: evals/game says the token limit was set per run and setting, not per model.
- **A13-F03** (note; listed) The same usage-policy refusal recurred on 1 December 2026 under strict requests. In a trial outside this repository's data, GPT-6.2 Astra pinned to OpenAI's own endpoint with require_parameters was refused for two writing calls (E5 at high effort, F2 at maximum) and again on retry. With strict requests the refusal fails the call instead of changing it. What was done: Recorded; the trial of 1 December 2026 is not part of this repository's data.
- **A14-F08** (note; stated) The penalties act at about 0.61 of their stated scales. The working variance of a grade is mu(1-mu), while the grades vary about 0.37 as much, so every Gaussian penalty acts as if its spread were about 0.61 of the stated one (per-effort terms about 3.1 and 4.6 instead of 5 and 7.5, secret terms about 6.1 instead of 10, model terms about 18 instead of 30). What was done: data/analysis/robust/README.md gives the effective scales beside the stated ones.
- **A4-F02** (note; stated) Blind same-family re-grading reproduces the recorded judge grades closely (stability, not independence). 400 judged games drawn with a fixed seed (stratified by target class x recorded grade band x vocabulary) were re-graded blind by two fresh Opus sub-agents given only target, answer type, rubric anchors and guess, plus section 2 of evals/scoring_v0.md. Recorded vs grader A / grader B: exact agreement 80.5% / 82.8% (population-weighted 81.6% / 85.8%), within 0.5 point 100% / 100%, mean signed difference (blind minus recorded) -0.015 / -0.014 (95% bootstrap -0.038 to +0.008 / -0.035 to +0.008), quadratic-weighted kappa 0.980 / 0.982 (95% 0.975-0.984 / 0.978-0.986). Grader A vs B: 89.8% exact, kappa 0.989. No sampled game differs from its recorded grade by 1.0 or more. Weakest cell: recorded [...] What was done: evals/game reports the blind re-grade and says it shows that the grades are stable, not that they are right; no person and no other model family graded any guess.
- **A4-F09** (note; stated) The judge's lab plays in 62% of assignments; removing Anthropic readers leaves the vocabulary contrast and the low-grid writer top three intact. An Anthropic model is the writer or reader in 17,586 of 28,469 assignments (61.8%; 57.1% of scored, 59.6% of judged games). Opus 5.5, the judge model, read 967 assignments (605 judged) and wrote 954 (521 judged); Fable 5.2 wrote 1,076 (415 judged). Refitting without Anthropic readers: low-grid writer ranking GPT-6 Astra 123.8, Fable 5.2 122.2, Fable 5.1 122.0 (published 123.0, 122.0, 121.2), Carbon falls from 4th to 6th; high grid: Fable 5.2's writer rating falls from 3rd (120.1) to 6th (119.1) and GPT-6.1 Sol leads (124.6). Combined PST-Elo for Anthropic models is undefined without their reads. The C4 vocabulary contrast, computed as the paper does (mean over 12 targets), is 12.8 points [...] What was done: evals/game gives the share of assignments in which the judge's developer plays (62%) and the audit's comparison on identical guesses, which found no preference for its readers.
- **A4-F15** (note; fixed) Which printed numbers use assigned and which use scored denominators. Assigned: C1 totals (28,469); C4 main text (190, 119, 32 of 552 each); cross-developer calibration 123/360 and 86/380 (verified as assignments); matched effort ladder 'mean grade per assignment'. Scored: C3 (130 scored guesses); C7 and all rating fits (low grid 4,685 of 5,319; high 3,962 of 4,652); C8 and C9 (built on those fits); C13 strings (H1 1 in 530, H2 156 in 557 = 28.0% vs 23.4% of 667 assigned, H3 55 in 990 = 5.6% vs 4.6% of 1,197 assigned). Both: the C4 appendix (190/481, 119/433, 32/287 scored) and the Cleopatra example (4 of 38 scored, 46 assignments). The scored-denominator numbers silently drop refusals, which are 97-100% Anthropic (A4-F01). What was done: data/README.md defines assigned and graded, rates are per assignment unless marked, and evals/strings gives both denominators for the strings.
- **A5-F08** (note; withdrawn) Bootstrap endpoints printed to Monte Carlo precision. Fable-Carbon 90% interval -4.11 to +6.11 reproduces exactly with the shipped seed; an independent resampler of the same design (1,000 draws, seed 1) gives -4.52 to +5.88. The effort-ladder interval -0.116 to 0.054 (4,000 draws on only 8 target blocks) becomes -0.121 to 0.058 with 20,000 independent draws, and its generating script is not in anc/. What was done: Neither interval is printed in this repository. The ratings and the effort contrasts are new analyses, printed to one decimal (rating points) and two decimals (grade points).
- **A5-F09** (note; withdrawn) The 20.6-point Astra overestimate is one retrospective extrapolation. Reproduced: slope 0.577, predicted 126.0, observed 105.4 (y recomputed from the raw joint ledger). NCRI 171 lies beyond the 68.33-159.04 training range; the 95% prediction interval at x=171 is 110.3-141.7, so the observation is about 2.7 prediction SEs low (t=-2.74, p=.013, df 19) for a single test whose cutoff and contrast were chosen after the data. The abstract does not say the prediction is an extrapolation. What was done: No rating is compared with an outside index anywhere in this repository; the website's scene that did so was removed.
- **A5-F11** (note; withdrawn) External-index correlations: wide intervals, dependent observations, unverified inputs. All correlations reproduce from external-indices.json, but the inputs (ECI, NCRI, horizons, release dates) were read by the original drafter and not re-verified offline. 95% Fisher intervals: NCRI r=.902 [.78, .96]; ECI r=.741 [.47, .88]; partial .765 [.51, .90]; horizon r=.779 (n=10) [.29, .95]. Williams' t for NCRI vs ECI is 2.69 (p=.014) only if the 23 models are independent; 18 of the 23 come from two developers (9 Anthropic, 9 OpenAI). What was done: No rating is compared with an outside index anywhere in this repository.
- **A5-F19** (note; fixed) Figure text hard-codes numbers. anc/figures.py writes literal strings '37 / 72', '0 / 180', '6,996 words', '1 / 3 · both attributions lost' and 'The older models' NCRI range ends at 159.04. GPT-6.2 Astra scored 171.' instead of computing them. All match the data today but would not update if the data changed. What was done: tools/build_site_charts.py computes the erasure plot directly from data/studies/erasure/reads.jsonl (no paper figures are shipped in this repository).
