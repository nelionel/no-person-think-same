# The robust rating: outputs

Written by `tools/robust_tables.py` (this file by `tools/robust_readme.py`) from `data/benchmark/` and
`data/studies/balanced-20261202/`; do not edit. This is the rating that the README, the website and the generated
claims report. The November fit stays in `data/analysis/global/` (`unified.csv`), labelled as such.

## What the rating is

The rating is PELO, the mean of a model's writer and reader values (Encoder ELO and Decoder ELO).
One scale, two headlines per model: **(1) top setting** (each model at the highest effort where it has graded
readings in both roles, shown first) and **(2) low-and-high mean** (equal weight on low and high effort, the 45
secrets, and both word lists, averaged across writer and reader). 100 is the low-and-high mean of the 29 models
of the November release in each role (Gemini 4 Neon, new on 2 December, is placed on that scale and does not move
it; top-setting values use the same unshifted scale and average above 100); 40 points are tenfold odds of the
expected grade. The fit is the November rating model with shrunk per-effort and per-secret terms and message-level
dependence (`tools/robust_ratings.py`). Adopted corrections: nothing written or read on host KT
(`audit/14-robust-ratings/data/writer_hosts.csv`), and ten multi-answer November replies regraded or dropped.
Refusals and cut replies are missing, never grade 0.

Fitted on 62,012 graded readings: 24,160 of November and 37,852 of
2 December; 30 models. Intervals from 100 refits of each kind.

## Top-setting order (primary headline, same scale)

| rank | tie group | model | top setting | top rating | 95% over secrets | writer | reader | low-high rating (rank) | first in refits |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 1-2 | Fable 5.2 | max | 136.7 | 129.7 to 144.9 | 139.6 | 133.7 | 125.5 (#3) | 0.48 |
| 2 | 1-2 | Gemini 4 Neon | xhigh | 136.2 | 127.2 to 146.5 | 139.4 | 132.9 | 129.2 (#1) | 0.47 |
| 3 | 3-5 | Gemini 4 Argon | high | 132.7 | 128.8 to 136.7 | 134.1 | 131.3 | 124.8 (#4) | 0.01 |
| 4 | 3-5 | Gemini 4 Carbon | high | 132.4 | 127.8 to 138.4 | 129.8 | 135.1 | 126.2 (#2) | 0.04 |
| 5 | 3-5 | GPT-6 Astra | max | 131.5 | 125.4 to 140.4 | 136.3 | 126.7 | 122.2 (#5) | 0.00 |
| 6 | 6-10 | GPT-6.1 Sol | max | 129.0 | 125.7 to 132.8 | 131.8 | 126.2 | 121.4 (#6) | 0.00 |
| 7 | 6-10 | Gemini 4 Hydrogen | xhigh | 128.7 | 123.4 to 135.3 | 130.9 | 126.6 | 118.6 (#7) | 0.00 |
| 8 | 6-10 | Fable 5.1 | max | 128.0 | 121.1 to 136.0 | 134.4 | 121.5 | 117.0 (#9) | 0.00 |
| 9 | 6-10 | GPT-6.2 Astra | max | 127.9 | 121.6 to 135.0 | 126.8 | 128.9 | 117.5 (#8) | 0.00 |
| 10 | 6-10 | Fable 5 | max | 127.6 | 119.8 to 135.7 | 136.5 | 118.7 | 116.6 (#10) | 0.00 |
| 11 | 11 | Opus 5.5 | max | 124.6 | 118.5 to 131.8 | 127.1 | 122.0 | 109.2 (#11) | 0.00 |
| 12 | 12-14 | GPT-6.1 Terra | max | 121.4 | 117.9 to 125.1 | 120.2 | 122.6 | 107.1 (#12) | 0.00 |
| 13 | 12-14 | GPT-5.6 Sol | max | 120.3 | 113.1 to 128.3 | 125.8 | 114.7 | 106.3 (#14) | 0.00 |
| 14 | 12-14 | GPT-6.2 Sol | max | 119.3 | 116.5 to 122.6 | 117.7 | 120.8 | 105.1 (#15) | 0.00 |
| 15 | 15 | GPT-5.5 | xhigh | 115.8 | 109.1 to 123.2 | 117.4 | 114.1 | 107.0 (#13) | 0.00 |
| 16 | 16-18 | Opus 4.6 | max | 112.8 | 105.6 to 120.7 | 123.7 | 102.0 | 103.2 (#16) | 0.00 |
| 17 | 16-18 | Kimi K3.1 | max | 111.2 | 108.3 to 114.8 | 115.5 | 107.0 | 101.8 (#17) | 0.00 |
| 18 | 16-18 | Opus 5 | max | 111.1 | 105.5 to 117.1 | 114.3 | 108.0 | 99.8 (#18) | 0.00 |
| 19 | 19-20 | Opus 4.7 | max | 105.3 | 97.7 to 112.4 | 107.8 | 102.8 | 95.7 (#20) | 0.00 |
| 20 | 19-20 | GPT-5.6 Terra | max | 104.7 | 98.5 to 111.8 | 108.2 | 101.2 | 91.7 (#21) | 0.00 |
| 21 | 21-23 | Grok 4.7 | xhigh | 101.6 | 98.5 to 105.0 | 99.8 | 103.5 | 97.6 (#19) | 0.00 |
| 22 | 21-23 | Sonnet 5.5 | max | 101.0 | 95.4 to 106.9 | 105.9 | 96.0 | 83.5 (#23) | 0.00 |
| 23 | 21-23 | Opus 4.8 | max | 100.4 | 93.3 to 107.8 | 99.9 | 101.0 | 88.1 (#22) | 0.00 |
| 24 | 24-25 | Kimi K3 | max | 98.4 | 95.0 to 102.2 | 93.9 | 103.0 | 81.0 (#25) | 0.00 |
| 25 | 24-25 | GPT-5.6 Luna | max | 98.2 | 94.3 to 102.9 | 95.6 | 100.8 | 80.3 (#26) | 0.00 |
| 26 | 26-28 | Kimi K2.6 | high | 84.4 | 77.9 to 90.3 | 90.8 | 78.1 | 81.5 (#24) | 0.00 |
| 27 | 26-28 | Grok 4.6 | xhigh | 84.3 | 80.9 to 87.2 | 75.5 | 93.1 | 78.7 (#27) | 0.00 |
| 28 | 26-28 | GPT-6 Luna | max | 83.9 | 79.8 to 87.0 | 83.1 | 84.8 | 72.1 (#28) | 0.00 |
| 29 | 29 | Haiku 5.5 | max | 80.3 | 73.8 to 86.2 | 90.7 | 69.8 | 56.6 (#30) | 0.00 |
| 30 | 30 | Haiku 4.5 | xhigh | 68.6 | 62.7 to 74.1 | 75.5 | 61.6 | 64.0 (#29) | 0.00 |

## Low-and-high order (same scale, equal weight on low and high)

| rank | tie group | model | rating | 95% over secrets | writer | reader | first in refits |
|---|---|---|---|---|---|---|---|
| 1 | 1 | Gemini 4 Neon | 129.2 | 125.5 to 134.3 | 131.5 | 126.9 | 0.97 |
| 2 | 2-4 | Gemini 4 Carbon | 126.2 | 122.8 to 130.2 | 123.7 | 128.6 | 0.02 |
| 3 | 2-4 | Fable 5.2 | 125.5 | 122.4 to 128.6 | 123.4 | 127.5 | 0.01 |
| 4 | 2-4 | Gemini 4 Argon | 124.8 | 121.9 to 127.8 | 123.5 | 126.1 | 0.00 |
| 5 | 5-6 | GPT-6 Astra | 122.2 | 119.7 to 125.7 | 123.4 | 121.0 | 0.00 |
| 6 | 5-6 | GPT-6.1 Sol | 121.4 | 119.3 to 124.0 | 122.6 | 120.2 | 0.00 |
| 7 | 7-10 | Gemini 4 Hydrogen | 118.6 | 116.8 to 120.7 | 120.1 | 117.2 | 0.00 |
| 8 | 7-10 | GPT-6.2 Astra | 117.5 | 114.9 to 120.5 | 112.7 | 122.3 | 0.00 |
| 9 | 7-10 | Fable 5.1 | 117.0 | 114.0 to 120.2 | 120.6 | 113.3 | 0.00 |
| 10 | 7-10 | Fable 5 | 116.6 | 114.3 to 119.3 | 122.7 | 110.5 | 0.00 |
| 11 | 11 | Opus 5.5 | 109.2 | 107.7 to 110.9 | 107.6 | 110.7 | 0.00 |
| 12 | 12-15 | GPT-6.1 Terra | 107.1 | 105.7 to 108.8 | 101.1 | 113.1 | 0.00 |
| 13 | 12-15 | GPT-5.5 | 107.0 | 104.4 to 109.4 | 108.7 | 105.3 | 0.00 |
| 14 | 12-15 | GPT-5.6 Sol | 106.3 | 103.9 to 108.6 | 110.0 | 102.7 | 0.00 |
| 15 | 12-15 | GPT-6.2 Sol | 105.1 | 103.6 to 107.0 | 99.4 | 110.9 | 0.00 |
| 16 | 16-17 | Opus 4.6 | 103.2 | 100.2 to 106.2 | 108.6 | 97.7 | 0.00 |
| 17 | 16-17 | Kimi K3.1 | 101.8 | 99.7 to 103.7 | 104.5 | 99.1 | 0.00 |
| 18 | 18 | Opus 5 | 99.8 | 97.4 to 102.3 | 98.3 | 101.3 | 0.00 |
| 19 | 19-20 | Grok 4.7 | 97.6 | 95.3 to 99.9 | 97.7 | 97.6 | 0.00 |
| 20 | 19-20 | Opus 4.7 | 95.7 | 93.0 to 98.7 | 95.1 | 96.3 | 0.00 |
| 21 | 21 | GPT-5.6 Terra | 91.7 | 88.7 to 94.8 | 90.5 | 93.0 | 0.00 |
| 22 | 22 | Opus 4.8 | 88.1 | 84.8 to 91.0 | 82.3 | 93.9 | 0.00 |
| 23 | 23-27 | Sonnet 5.5 | 83.5 | 81.3 to 85.5 | 87.4 | 79.6 | 0.00 |
| 24 | 23-27 | Kimi K2.6 | 81.5 | 75.9 to 86.0 | 87.7 | 75.2 | 0.00 |
| 25 | 23-27 | Kimi K3 | 81.0 | 77.7 to 83.4 | 71.0 | 91.1 | 0.00 |
| 26 | 23-27 | GPT-5.6 Luna | 80.3 | 78.0 to 82.5 | 79.8 | 80.7 | 0.00 |
| 27 | 23-27 | Grok 4.6 | 78.7 | 74.4 to 81.2 | 69.1 | 88.3 | 0.00 |
| 28 | 28 | GPT-6 Luna | 72.1 | 68.2 to 74.8 | 69.7 | 74.5 | 0.00 |
| 29 | 29 | Haiku 4.5 | 64.0 | 59.1 to 66.8 | 70.5 | 57.5 | 0.00 |
| 30 | 30 | Haiku 5.5 | 56.6 | 51.6 to 61.0 | 68.3 | 44.9 | 0.00 |

## What the rating cannot show

- **The intervals are approximate and somewhat narrow.** In a small simulation by the review of 2 December
  (`audit/14-robust-ratings`) the spread of the secrets refits was about 0.88 of the true error of a rating,
  so a 95% interval covers less than 95%. The messages interval holds the 45 secrets fixed and says nothing about
  other secrets.
- **No interval contains the choice of partners.** Neither kind of refit resamples the models a model played with,
  and the fit has no term by which a writer suits one reader better than another. Three reader models supply
  57% of the graded readings (gpt-6.1-terra, claude-sonnet-5.5, gemini-4-hydrogen), the fixed readers of
  2 December: a rating is largely how those three read a model's messages.
- **The first place is not established.** At top setting, Fable 5.2 is first in the point estimate (48% of secrets refits, tie group 1-2); on the low-and-high mean, Gemini 4 Neon is first in 97% of secrets refits (tie group 1). With narrow intervals that leave partners out, first place is not established.
- **GPT-6.2 Astra against GPT-6 Astra.** GPT-6.2 Astra is the worse writer (-10.7 points low-high) and the better reader (1.3). Combined, GPT-6.2 Astra minus GPT-6 Astra is -3.6 points (-11.0 to 3.8) at top setting (`max`) and -4.7 points (-7.4 to -1.8) on the low-and-high mean, not separated from zero by like-for-like games alone (-1.8 +- 4.3).
- **The effort curves are shrunk toward the common effect.** A model's own response to effort is pulled toward the
  effect every model shares; on paired high-minus-low changes the fit shows a median of 0.83 of a model's own departure (`effort_contrasts.csv`, `departure_share_shown`).
- **The penalties act at less than their stated scales**: the working variance is mu(1-mu) while the grades' dispersion is about 0.37 of it, so every penalty acts at about 0.61 of its stated scale: per-effort terms 3.1 (writer) and 4.6 (reader) instead of 5 and 7.5, secret terms 6.1 instead of 10, model terms 18 instead of 30 (audit/14-robust-ratings/findings.json).
- **Refusals and cut replies** are missing, not graded and not counted as 0; `cuts.csv` lists them by model, role
  and effort. **One judge** graded every guess the matcher did not settle. **The 45 secrets** are not a sample.
- **The games of 2 December were chosen, not sampled** (`data/studies/balanced-20261202/README.md`); no arm is
  weighted.

## Files

| File | What |
|---|---|
| `ratings.csv` | one row per model, in order of rating: the rating, its tie group and intervals, the writer and reader values, the readings behind them, flags, and the same rating on the November games alone |
| `effort_curves.csv` | one row per model, role (writer, reader, mean) and effort: where the model sits on the same scale when asked for that effort, with its interval, its graded readings, the common-effect value, the share of calls cut and a selection flag |
| `effort_contrasts.csv` | per model and role: high minus low and each adjacent pair of efforts, its interval, the same minus the common effect, `departure_share_shown` |
| `effort_common.csv` | the common effect of each effort over low, per role, with intervals |
| `cuts.csv` | per model, role and effort: calls, calls cut at a token limit, the limits in force, graded readings |
| `summary.json` | the fit (readings, parameters, convergence), the top ten, ties, first place, the gaps between named models, what no interval contains, the effort effects, thin and selected cells, the half-widths of the intervals, two sensitivities (a pairing term; other reference efforts) |

### `ratings.csv`

| Column | Meaning |
|---|---|
| `rank` | place in the order of rating |
| `model` | the OpenRouter model id |
| `developer` | its developer |
| `in_the_release` | 1 for the 29 models of the November release (they set the origin), 0 for Gemini 4 Neon |
| `rating` | PELO, the rating: mean of the writer and reader values on the reference population (low and high effort, the 45 secrets, both word lists, equal weights); 100 is the mean of the 29 released models, 40 points are tenfold odds of the expected grade |
| `tie_group` | the ranks this model shares: neighbours are tied when their rating difference is smaller than the SD of that difference over the secrets refits, and ties chain ("2-4": tied with ranks 2 to 4; a single number: not tied) |
| `gap_to_next` | rating minus the next model's |
| `gap_to_next_sd_secrets` | SD of that gap over the secrets refits |
| `share_of_secrets_refits_first` | share of the refits on resampled secrets in which this model has the highest rating |
| `lo_secrets` | 95% interval over refits on resampled secrets (whole secrets drawn with replacement), widened by the shrinkage error; approximate and somewhat narrow |
| `hi_secrets` | upper end of that interval |
| `lo_messages_given_these_45_secrets` | 95% interval over refits on messages resampled within each of the 45 secrets: conditional on these secrets |
| `hi_messages_given_these_45_secrets` | upper end of that interval |
| `halfwidth_secrets` | half-width of the secrets interval |
| `halfwidth_messages_given_these_45_secrets` | half-width of the messages interval |
| `monte_carlo_se_of_halfwidth_secrets` | Monte Carlo standard error of that half-width (finite refits) |
| `shrinkage_sd_in_the_intervals` | SD added to each side for what a refit cannot show: the prior-expected shrinkage error |
| `writer` | the writer value (same scale) |
| `writer_lo` | its secrets interval, lower |
| `writer_hi` | upper |
| `reader` | the reader value |
| `reader_lo` | its secrets interval, lower |
| `reader_hi` | upper |
| `graded_as_writer` | graded readings of its messages in the fit |
| `of_which_later_as_writer` | of them, games of 2 December |
| `graded_as_reader` | graded readings it made in the fit |
| `of_which_later_as_reader` | of them, games of 2 December |
| `reference_efforts_without_games` | reference cells (role at low or high) with no graded reading: their value is the model's shrunk prediction |
| `reference_cells_under_30_graded` | reference cells with fewer than 30 graded readings |
| `reference_cells_selected_by_a_ceiling` | reference cells with 10% or more of their calls cut at a token ceiling |
| `selection_allowance` | points added to each side of the interval for those cut calls |
| `lo_widened` | the secrets interval with that allowance, lower |
| `hi_widened` | upper |
| `released_games_alone_rating` | the same rating fitted on the November games alone |
| `released_games_alone_rank` | its rank |
| `released_games_alone_lo_secrets` | see tools/robust_tables.py |
| `released_games_alone_hi_secrets` | see tools/robust_tables.py |
| `released_games_alone_lo_messages_given_these_45_secrets` | see tools/robust_tables.py |
| `released_games_alone_hi_messages_given_these_45_secrets` | see tools/robust_tables.py |
| `released_games_alone_writer` | writer value on the November games alone |
| `released_games_alone_reader` | reader value |
| `change` | rating minus the November-games-alone rating |
| `writer_change` | the same for the writer value |
| `reader_change` | the same for the reader value |
| `rating_low_high` | alias for `rating` (low-and-high mean on the common scale) |
| `writer_low_high` | alias for `writer` (low-and-high writer value) |
| `reader_low_high` | alias for `reader` (low-and-high reader value) |
| `flagged_cells_behind_rating_low_high` | ceiling-selected cells carrying >= 0.10 leverage on the low-and-high rating |
| `rank_top` | place in the order of top-setting rating (`rating_top`) |
| `top_setting` | highest effort at which this model has graded readings in both roles |
| `rating_top` | rating at the model's top setting, on the same scale (no shift; average over the 29 released models is above 100) |
| `tie_group_top` | tie group in top-setting order (same tie rule over the secrets refits) |
| `gap_to_next_top` | rating_top minus the next model's rating_top |
| `gap_to_next_sd_secrets_top` | SD of that top-setting gap over the secrets refits |
| `share_of_secrets_refits_first_top` | share of secrets refits in which this model is first at its top setting |
| `lo_secrets_top` | 95% secrets interval for rating_top, lower |
| `hi_secrets_top` | 95% secrets interval for rating_top, upper |
| `selection_allowance_top` | points added to each side of the top-setting interval for ceiling-selected cells |
| `lo_widened_top` | top-setting secrets interval widened by selection_allowance_top, lower |
| `hi_widened_top` | top-setting secrets interval widened by selection_allowance_top, upper |
| `flagged_cells_behind_rating_top` | ceiling-selected cells carrying >= 0.10 leverage on rating_top |
| `lo_messages_given_these_45_secrets_top` | 95% messages interval for rating_top (conditional on these 45 secrets), lower |
| `hi_messages_given_these_45_secrets_top` | 95% messages interval for rating_top (conditional on these 45 secrets), upper |
| `halfwidth_secrets_top` | half-width of the top-setting secrets interval |
| `halfwidth_messages_given_these_45_secrets_top` | half-width of the top-setting messages interval |
| `monte_carlo_se_of_halfwidth_secrets_top` | Monte Carlo SE of the top-setting secrets half-width |
| `shrinkage_sd_in_the_intervals_top` | prior-expected shrinkage SD added to the top-setting intervals |
| `writer_top` | writer value at top_setting (same scale) |
| `writer_top_lo` | its secrets interval, lower |
| `writer_top_hi` | its secrets interval, upper |
| `reader_top` | reader value at top_setting (same scale) |
| `reader_top_lo` | its secrets interval, lower |
| `reader_top_hi` | its secrets interval, upper |
| `top_cells_graded` | graded readings in the model's writer and reader top-setting cells |
| `top_cells_under_30_graded` | top-setting cells with fewer than 30 graded readings |
| `top_cells_selected_by_a_ceiling` | top-setting cells with 10% or more calls cut at a token ceiling |

## Reproduce

```bash
python3 -B tools/robust_tables.py              # every table, 100 refits of each kind, one process
python3 -B tools/check_robust_ratings.py       # refits the point estimates and compares them with ratings.csv
```
