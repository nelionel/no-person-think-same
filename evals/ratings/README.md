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
