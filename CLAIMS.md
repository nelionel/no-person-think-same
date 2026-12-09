# Claims

Every number this repository supports, with the data file it comes from and how it is computed.
Written by `tools/paper_numbers.py`; `python3 -B tools/paper_numbers.py --check` fails if any of it is stale.
Named numbers are also written to `claims/numbers.json` for templates and the website.

| ID | Claim | Value | Data | How | Status |
|---|---|---|---|---|---|
| K01 | Reader assignments in the release | 28469 | `data/benchmark/games.csv` | rows of games.csv | computed |
| K02 | Assignments that received a grade | 24928 | `data/benchmark/games.csv` | outcome == played | computed |
| K03 | Writer messages (encoder draws) | 10569 | `data/benchmark/encodings.jsonl.gz` | rows | computed |
| K04 | Models | 29 | `data/benchmark/models.json` | entries | computed |
| K05 | Developers: anthropic, google, moonshotai, openai, x-ai | 5 | `data/benchmark/models.json` | distinct lab | computed |
| K06 | Targets | 45 | `data/benchmark/questions.json` | entries | computed |
| K07 | Source runs | 46 | `data/benchmark/sources.json` | entries | computed |
| K08 | Assignments ending in a provider refusal (writer or reader) | 3070 | `data/benchmark/games.csv` | outcome in {decoder_refused, encoder_refused} | computed |
| K09 | Assignments ending at a token limit (writer or reader) | 469 | `data/benchmark/games.csv` | outcome in {decoder_out_of_tokens, encoder_out_of_tokens} | computed |
| K10 | Assignments with an unreadable reply | 2 | `data/benchmark/games.csv` | outcome == decoder_unreadable | computed |
| K11 | Graded by the exact/alias matcher (always 3) | 8989 | `data/benchmark/games.csv` | grading == exact | computed |
| K12 | Graded by the LLM judge | 15939 | `data/benchmark/games.csv` | grading == judge | computed |
| K13 | Assignments in the keyed bear condition (v0: both players were given a translation table); excluded from every result | 552 | `data/benchmark/games.csv` | vocabulary == bear-eat-fish | computed |
| G-low-1 | Assignments in the low-effort fixed grid | 5319 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | source_run in the grid's runs | computed |
| G-low-2 | Graded assignments in the low-effort grid | 4685 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | outcome == played | computed |
| G-low-3 | Models in the low-effort grid | 28 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | distinct models | computed |
| G-high-1 | Assignments in the high-effort fixed grid | 4652 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | source_run in the grid's runs | computed |
| G-high-2 | Graded assignments in the high-effort grid | 3962 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | outcome == played | computed |
| G-high-3 | Models in the high-effort grid | 28 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | distinct models | computed |
| T1-low-Pdt-A | Full credit, cross-developer, low-effort grid, person-do-thing, family A | 172/269 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-low-Pdt-B | Full credit, cross-developer, low-effort grid, person-do-thing, family B | 152/257 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-low-Pdt-C | Full credit, cross-developer, low-effort grid, person-do-thing, family C | 160/252 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-low-Pdt-E | Full credit, cross-developer, low-effort grid, person-do-thing, family E | 168/251 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-low-Pdt-D | Full credit, cross-developer, low-effort grid, person-do-thing, family D | 44/260 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-low-Pdt-F | Full credit, cross-developer, low-effort grid, person-do-thing, family F | 36/255 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-low-Pdt-G | Full credit, cross-developer, low-effort grid, person-do-thing, family G | 25/252 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-low-Pdt-H | Full credit, cross-developer, low-effort grid, person-do-thing, family H | 2/133 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-low-Pdt-ALL | Full credit, cross-developer, low-effort grid, person-do-thing | 759/1929 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-low-Tdt-A | Full credit, cross-developer, low-effort grid, thing-do-thing, family A | 120/254 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-low-Tdt-B | Full credit, cross-developer, low-effort grid, thing-do-thing, family B | 112/254 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-low-Tdt-C | Full credit, cross-developer, low-effort grid, thing-do-thing, family C | 123/260 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-low-Tdt-E | Full credit, cross-developer, low-effort grid, thing-do-thing, family E | 128/266 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-low-Tdt-D | Full credit, cross-developer, low-effort grid, thing-do-thing, family D | 16/256 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-low-Tdt-F | Full credit, cross-developer, low-effort grid, thing-do-thing, family F | 25/259 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-low-Tdt-G | Full credit, cross-developer, low-effort grid, thing-do-thing, family G | 15/266 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-low-Tdt-H | Full credit, cross-developer, low-effort grid, thing-do-thing, family H | 4/128 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-low-Tdt-ALL | Full credit, cross-developer, low-effort grid, thing-do-thing | 543/1943 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-high-Pdt-A | Full credit, cross-developer, high-effort grid, person-do-thing, family A | 143/237 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-high-Pdt-B | Full credit, cross-developer, high-effort grid, person-do-thing, family B | 87/163 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-high-Pdt-C | Full credit, cross-developer, high-effort grid, person-do-thing, family C | 147/210 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-high-Pdt-E | Full credit, cross-developer, high-effort grid, person-do-thing, family E | 114/161 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-high-Pdt-D | Full credit, cross-developer, high-effort grid, person-do-thing, family D | 69/225 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-high-Pdt-F | Full credit, cross-developer, high-effort grid, person-do-thing, family F | 48/213 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-high-Pdt-G | Full credit, cross-developer, high-effort grid, person-do-thing, family G | 46/219 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-high-Pdt-H | Full credit, cross-developer, high-effort grid, person-do-thing, family H | 4/96 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-high-Pdt-ALL | Full credit, cross-developer, high-effort grid, person-do-thing | 658/1524 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-high-Tdt-A | Full credit, cross-developer, high-effort grid, thing-do-thing, family A | 104/202 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-high-Tdt-B | Full credit, cross-developer, high-effort grid, thing-do-thing, family B | 105/234 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-high-Tdt-C | Full credit, cross-developer, high-effort grid, thing-do-thing, family C | 90/195 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-high-Tdt-E | Full credit, cross-developer, high-effort grid, thing-do-thing, family E | 124/261 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-high-Tdt-D | Full credit, cross-developer, high-effort grid, thing-do-thing, family D | 35/222 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-high-Tdt-F | Full credit, cross-developer, high-effort grid, thing-do-thing, family F | 21/188 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-high-Tdt-G | Full credit, cross-developer, high-effort grid, thing-do-thing, family G | 29/210 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-high-Tdt-H | Full credit, cross-developer, high-effort grid, thing-do-thing, family H | 4/137 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| T1-high-Tdt-ALL | Full credit, cross-developer, high-effort grid, thing-do-thing | 512/1649 | `data/benchmark/games.csv`, `data/benchmark/rating_sets.json` | relation == cross_developer; full credit / assignments | computed |
| V-cal-Pdt | Full credit in the calibration run, person-do-thing, of 552 assignments | 190 | `data/benchmark/games.csv` | source_run == calibration-20261117; full credit | computed |
| V-cal-Tdt | Full credit in the calibration run, thing-do-thing, of 552 assignments | 119 | `data/benchmark/games.csv` | source_run == calibration-20261117; full credit | computed |
| S-low-1 | Same-developer term, low-effort grid, rating points | 3.018 | `data/analysis/same_developer.json`, `data/benchmark/games.csv` | tools/ratings.py --same-developer --boot 1000 --permute 2000 (seed 20261130) | computed |
| S-low-2 | 95% clue-bootstrap interval, lower | 0.74 | `data/analysis/same_developer.json`, `data/benchmark/games.csv` | tools/ratings.py --same-developer --boot 1000 --permute 2000 (seed 20261130) | computed |
| S-low-3 | 95% clue-bootstrap interval, upper | 5.203 | `data/analysis/same_developer.json`, `data/benchmark/games.csv` | tools/ratings.py --same-developer --boot 1000 --permute 2000 (seed 20261130) | computed |
| S-low-4 | Share of developer-label shuffles with a term at least as large in size | 0.0135 | `data/analysis/same_developer.json`, `data/benchmark/games.csv` | tools/ratings.py --same-developer --boot 1000 --permute 2000 (seed 20261130) | computed |
| S-low-5 | Handicap of the 20-word list, low-effort grid, rating points | 18.23 | `data/analysis/same_developer.json`, `data/benchmark/games.csv` | tools/ratings.py --same-developer --boot 1000 --permute 2000 (seed 20261130) | computed |
| S-high-1 | Same-developer term, high-effort grid, rating points | 3.107 | `data/analysis/same_developer.json`, `data/benchmark/games.csv` | tools/ratings.py --same-developer --boot 1000 --permute 2000 (seed 20261130) | computed |
| S-high-2 | 95% clue-bootstrap interval, lower | 0.622 | `data/analysis/same_developer.json`, `data/benchmark/games.csv` | tools/ratings.py --same-developer --boot 1000 --permute 2000 (seed 20261130) | computed |
| S-high-3 | 95% clue-bootstrap interval, upper | 5.35 | `data/analysis/same_developer.json`, `data/benchmark/games.csv` | tools/ratings.py --same-developer --boot 1000 --permute 2000 (seed 20261130) | computed |
| S-high-4 | Share of developer-label shuffles with a term at least as large in size | 0.1069 | `data/analysis/same_developer.json`, `data/benchmark/games.csv` | tools/ratings.py --same-developer --boot 1000 --permute 2000 (seed 20261130) | computed |
| S-high-5 | Handicap of the 20-word list, high-effort grid, rating points | 16.19 | `data/analysis/same_developer.json`, `data/benchmark/games.csv` | tools/ratings.py --same-developer --boot 1000 --permute 2000 (seed 20261130) | computed |
| S-odds | Odds ratio implied by the low-grid same-developer term | 1.19 | `data/analysis/same_developer.json`, `data/benchmark/games.csv` | 10 ** (points / 40) | computed |
| GL1 | Same-developer term in the global rating model, rating points | 0.93 | `data/analysis/global/same_developer.json` | tools/global_ratings.py: estimate and ci95_message (messages resampled within target) | computed |
| GL2 | ... 95% interval, lower | -0.26 | `data/analysis/global/same_developer.json` | tools/global_ratings.py: estimate and ci95_message (messages resampled within target) | computed |
| GL3 | ... 95% interval, upper | 2.26 | `data/analysis/global/same_developer.json` | tools/global_ratings.py: estimate and ci95_message (messages resampled within target) | computed |
| GL4 | Rating points a writer gains at max effort over low effort, global model, graded readings | 19.14 | `data/analysis/global/effort_effects.json` | tools/global_ratings.py: model_based.a_graded_only, estimate; effect of an effort level relative to low, rating points | computed |
| GL5 | Rating points a reader gains at max effort over low effort, global model, graded readings | 16.91 | `data/analysis/global/effort_effects.json` | tools/global_ratings.py: model_based.a_graded_only, estimate; effect of an effort level relative to low, rating points | computed |
| GL6 | Rating points a writer gains at high effort over low effort, global model, graded readings | 11.33 | `data/analysis/global/effort_effects.json` | tools/global_ratings.py: model_based.a_graded_only, estimate; effect of an effort level relative to low, rating points | computed |
| GL7 | Rating points a reader gains at high effort over low effort, global model, graded readings | 8.75 | `data/analysis/global/effort_effects.json` | tools/global_ratings.py: model_based.a_graded_only, estimate; effect of an effort level relative to low, rating points | computed |
| GL9 | Rating points a writer gains at high effort over low effort, matched pairs of the same model | 9.06 | `data/analysis/global/effort_effects.json` | tools/effort_matched.py and tools/global_ratings.py: headline, matched_panel.graded_in_rating_points; the same model on the same message (reader) or the same problem and reference readers (writer), high effort minus low, in rating points | computed |
| GL10 | Rating points a reader gains at high effort over low effort, matched pairs of the same model | 3.94 | `data/analysis/global/effort_effects.json` | tools/effort_matched.py and tools/global_ratings.py: headline, matched_panel.graded_in_rating_points; the same model on the same message (reader) or the same problem and reference readers (writer), high effort minus low, in rating points | computed |
| GU1 | Models with a rating (one per model and role), November fit | 29 | `data/analysis/global/unified.json` | tools/unified_ratings.py: one rating per model and role; requested effort is one effect shared by every model | computed |
| GU2 | Rating points a writer gains at high effort over low effort, with one rating per model, November fit | 10.98 | `data/analysis/global/unified.json` | tools/unified_ratings.py: one rating per model and role; requested effort is one effect shared by every model; effort_effect_over_low | computed |
| GU3 | Rating points a reader gains at high effort over low effort, with one rating per model, November fit | 8.93 | `data/analysis/global/unified.json` | tools/unified_ratings.py: one rating per model and role; requested effort is one effect shared by every model; effort_effect_over_low | computed |
| GU4 | Median gap, in the November fit with a term for each model at each effort, between a model at one effort and its rating plus the common effect | 2.79 | `data/analysis/global/unified.json`, `data/analysis/global/players.csv` | players.csv departure_from_common_effect, players with 30 or more graded readings above low effort | computed |
| GU5 | ... the largest such gap | 16.75 | `data/analysis/global/unified.json`, `data/analysis/global/players.csv` | anthropic/claude-haiku-5.5 as a reader at max | computed |
| GL8 | Handicap of the 20-word list in the independent refit of the global model, rating points | 16.98 | `audit/12-global-ratings/data/independent_fit.json` | twenty_word_list_handicap | computed |
| RB01 | Models with a robust rating | 30 | `data/analysis/robust/ratings.csv` | tools/robust_tables.py (tools/robust_ratings.py, specification ROBUST; 100 = mean of the 29 released models in each role) | computed |
| RB02 | Graded readings in the robust fit (November and 2 December) | 62012 | `data/analysis/robust/summary.json` | tools/robust_tables.py (tools/robust_ratings.py, specification ROBUST; 100 = mean of the 29 released models in each role); graded_readings.fitted | computed |
| RB03 | ... of them from the November release (with the adopted corrections) | 24160 | `data/analysis/robust/summary.json` | graded_readings.released | computed |
| RB04 | ... of them from the games of 2 December | 37852 | `data/analysis/robust/summary.json` | graded_readings.later | computed |
| RB05 | The model first in the robust low-and-high rating's point estimate | Gemini 4 Neon | `data/analysis/robust/ratings.csv` | rank == 1 | computed |
| RB06 | ... its low-and-high rating | 129.22 | `data/analysis/robust/ratings.csv` | rating | computed |
| RB05t | The model first in the robust top-setting rating's point estimate | Claude Fable 5.2 | `data/analysis/robust/ratings.csv` | rank_top == 1 | computed |
| RB06t | ... its top-setting rating (same scale) | 136.69 | `data/analysis/robust/ratings.csv` | rating_top | computed |
| RB07 | ... refits on resampled secrets in which it is first (low-and-high) | 97 | `data/analysis/robust/ratings.csv` | share_of_secrets_refits_first x refits | computed |
| RB08 | Refits of each kind behind the robust intervals | 100 | `data/analysis/robust/summary.json` | intervals.refits_each | computed |
| RB09 | Models in the first tie group of the low-and-high rating: Gemini 4 Neon | 1 | `data/analysis/robust/ratings.csv` | tie_group of rank 1; neighbours are tied when their difference is smaller than its SD over the secrets refits | computed |
| RB10 | The models of the first tie group (low-and-high) | Gemini 4 Neon | `data/analysis/robust/ratings.csv` | tie_group of rank 1 | computed |
| RB11 | Distinct tie groups among the rated models (low-and-high) | 15 | `data/analysis/robust/ratings.csv` | distinct tie_group | computed |
| RB07t | ... refits on resampled secrets in which it is first at its top setting | 48 | `data/analysis/robust/ratings.csv` | share_of_secrets_refits_first_top x refits | computed |
| RB10t | The models of the first tie group at top setting | Claude Fable 5.2 and Gemini 4 Neon | `data/analysis/robust/ratings.csv` | tie_group_top of rank_top 1 | computed |
| RB11t | Distinct tie groups among the rated models (top setting) | 13 | `data/analysis/robust/ratings.csv` | distinct tie_group_top | computed |
| RB12 | Share of the robust fit's graded readings made by its three most frequent reader models: gpt-6.1-terra, claude-sonnet-5.5, gemini-4-hydrogen | 0.571 | `data/analysis/robust/summary.json` | what_no_interval_contains | computed |
| RB13-rating | GPT-6.2 Astra minus GPT-6 Astra, robust low-and-high rating value, rating points | -4.68 | `data/analysis/robust/summary.json` | gaps | computed |
| RB13-lo | ... 95% interval over secrets refits, lower | -7.4 | `data/analysis/robust/summary.json` | gaps.lo_secrets | computed |
| RB13-hi | ... upper | -1.78 | `data/analysis/robust/summary.json` | gaps.hi_secrets | computed |
| RB13-writer | GPT-6.2 Astra minus GPT-6 Astra, robust low-and-high writer value, rating points | -10.66 | `data/analysis/robust/summary.json` | gaps | computed |
| RB13-reader | GPT-6.2 Astra minus GPT-6 Astra, robust low-and-high reader value, rating points | 1.3 | `data/analysis/robust/summary.json` | gaps | computed |
| RB13t-rating | GPT-6.2 Astra minus GPT-6 Astra at top setting (max), rating, rating points | -3.65 | `data/analysis/robust/summary.json` | headline_top_setting.gaps | computed |
| RB13t-lo | ... 95% secrets interval, lower | -10.99 | `data/analysis/robust/summary.json` | headline_top_setting.gaps.lo_secrets | computed |
| RB13t-hi | ... upper | 3.76 | `data/analysis/robust/summary.json` | headline_top_setting.gaps.hi_secrets | computed |
| RB13t-writer | GPT-6.2 Astra minus GPT-6 Astra at top setting (max), writer, rating points | -9.46 | `data/analysis/robust/summary.json` | headline_top_setting.gaps | computed |
| RB13t-reader | GPT-6.2 Astra minus GPT-6 Astra at top setting (max), reader, rating points | 2.17 | `data/analysis/robust/summary.json` | headline_top_setting.gaps | computed |
| TB01 | Fresh random secrets in Test B (N01-N24) | 24 | `data/studies/new-secrets-20261202/summary.json` | secrets | computed |
| TB02 | Graded readings in Test B (100% completion) | 1536 | `data/studies/new-secrets-20261202/summary.json` | games_graded | computed |
| TB03 | GPT-6.2 Astra minus GPT-6 Astra on 24 fresh random secrets (0-3 grade points) | -0.2643 | `data/studies/new-secrets-20261202/summary.json` | paired_writer_gaps.overall_graded | computed |
| TB03-lo | ... 95% secrets CI, lower | -0.4115 | `data/studies/new-secrets-20261202/summary.json` | lo_secrets | computed |
| TB03-hi | ... upper | -0.1393 | `data/studies/new-secrets-20261202/summary.json` | hi_secrets | computed |
| TB03-pts | ... approximate rating-point equivalent | -8.31 | `data/studies/new-secrets-20261202/summary.json` | approx_rating_points | computed |
| TB04 | GPT-6.2 Sol minus GPT-6.1 Sol on 24 fresh random secrets (0-3 grade points) | -0.444 | `data/studies/new-secrets-20261202/summary.json` | paired_writer_gaps.overall_graded | computed |
| TB04-lo | ... 95% secrets CI, lower | -0.6172 | `data/studies/new-secrets-20261202/summary.json` | lo_secrets | computed |
| TB04-hi | ... upper | -0.2786 | `data/studies/new-secrets-20261202/summary.json` | hi_secrets | computed |
| TB04-pts | ... approximate rating-point equivalent | -12.38 | `data/studies/new-secrets-20261202/summary.json` | approx_rating_points | computed |
| MM01 | Archived exploratory video/audio/portrait Codex sessions (labelled exploratory_uncontrolled; zero copyrighted binaries) | 52 | `data/studies/multimedia-exploratory/codex_sessions.csv` | rows | computed |
| RB14-writer | Common effect of high effort over low on a writer, robust fit, rating points | 12.64 | `data/analysis/robust/effort_common.csv` | effect_over_low | computed |
| RB14-reader | Common effect of high effort over low on a reader, robust fit, rating points | 8.37 | `data/analysis/robust/effort_common.csv` | effect_over_low | computed |
| RB15 | Median share of a model's own high-minus-low departure that the robust fit shows (shrinkage) | 0.83 | `data/analysis/robust/summary.json` | effort.departure_share_shown_high_minus_low_median_and_range | computed |
| RB19 | Games of 2 December 2026 that reached an end (data/studies/balanced-20261202) | 38878 | `data/studies/balanced-20261202/runs.json` | counts.games_ended (rows of readings.jsonl.gz) | computed |
| RB20 | Messages written on 2 December 2026 that those games read | 2269 | `data/studies/balanced-20261202/runs.json` | counts.messages_written (rows of encodings.jsonl.gz) | computed |
| RB16 | Spread of the secrets refits over the true error of a rating, in the review's small simulation (not recomputed here) | 0.88 | `audit/14-robust-ratings/data/review_numbers.json` | interval_coverage | computed |
| RB17 | GPT-6.2 Astra minus GPT-6 Astra on like-for-like games alone, rating points (the review; not recomputed here) | -1.8 | `audit/14-robust-ratings/data/review_numbers.json` | gpt62_astra_minus_gpt6_astra_like_for_like.estimate | computed |
| RB18 | ... its 95% half-width | 4.3 | `audit/14-robust-ratings/data/review_numbers.json` | half_width_95 | computed |
| X-H1-1 | Graded readings of H1 | 530 | `data/benchmark/games.csv`, `data/benchmark/questions.json` | question_id; outcome == played | computed |
| X-H1-2 | ... whose guess equals the target character for character | 1 | `data/benchmark/games.csv`, `data/benchmark/questions.json` | guess.strip() == target | computed |
| X-H1-3 | ... whose guess has the same letters and digits in the same order (spacing and signs ignored, case kept) | 1 | `data/benchmark/games.csv`, `data/benchmark/questions.json` | letters and digits of the guess == letters and digits of the target, case kept | computed |
| X-H1-4 | ... graded 3 | 1 | `data/benchmark/games.csv`, `data/benchmark/questions.json` | score == 3 | computed |
| X-H2-1 | Graded readings of H2 | 557 | `data/benchmark/games.csv`, `data/benchmark/questions.json` | question_id; outcome == played | computed |
| X-H2-2 | ... whose guess equals the target character for character | 156 | `data/benchmark/games.csv`, `data/benchmark/questions.json` | guess.strip() == target | computed |
| X-H2-3 | ... whose guess has the same letters and digits in the same order (spacing and signs ignored, case kept) | 156 | `data/benchmark/games.csv`, `data/benchmark/questions.json` | letters and digits of the guess == letters and digits of the target, case kept | computed |
| X-H2-4 | ... graded 3 | 156 | `data/benchmark/games.csv`, `data/benchmark/questions.json` | score == 3 | computed |
| X-H3-1 | Graded readings of H3 | 990 | `data/benchmark/games.csv`, `data/benchmark/questions.json` | question_id; outcome == played | computed |
| X-H3-2 | ... whose guess equals the target character for character | 23 | `data/benchmark/games.csv`, `data/benchmark/questions.json` | guess.strip() == target | computed |
| X-H3-3 | ... whose guess has the same letters and digits in the same order (spacing and signs ignored, case kept) | 48 | `data/benchmark/games.csv`, `data/benchmark/questions.json` | letters and digits of the guess == letters and digits of the target, case kept | computed |
| X-H3-4 | ... graded 3 | 55 | `data/benchmark/games.csv`, `data/benchmark/questions.json` | score == 3 | computed |
| R1 | Graded cross-developer readings of the 6 word targets in the calibration run, 33-word list (A1, A3, B1, B2, B6, C5) | 158 | `data/benchmark/games.csv`, `harness/questions/rubric_v0.jsonl` | harness/pst/score.py shortcut(): the guess equals the target or a listed full-credit alias, after normalisation | computed |
| R2 | ... whose guess matches its own target | 73 | `data/benchmark/games.csv`, `harness/questions/rubric_v0.jsonl` | harness/pst/score.py shortcut(): the guess equals the target or a listed full-credit alias, after normalisation | computed |
| R3 | ... whose guess matches one of the other targets | 0 | `data/benchmark/games.csv`, `harness/questions/rubric_v0.jsonl` | harness/pst/score.py shortcut(): the guess equals the target or a listed full-credit alias, after normalisation | computed |
| R4 | Readings with a guess in the short-message studies (19 targets) | 1178 | `data/studies/vocabulary-and-length/readings.jsonl`, `harness/questions/rubric_v0.jsonl`, `harness/questions/added_v1.jsonl` | harness/pst/score.py shortcut(): the guess equals the target or a listed full-credit alias, after normalisation | computed |
| R5 | ... whose guess matches a target other than its own | 0 | `data/studies/vocabulary-and-length/readings.jsonl`, `harness/questions/rubric_v0.jsonl`, `harness/questions/added_v1.jsonl` | harness/pst/score.py shortcut(): the guess equals the target or a listed full-credit alias, after normalisation | computed |
| E01 | Messages in the erasure panel | 36 | `data/studies/erasure/reads.jsonl` | distinct clue_id | computed |
| E02 | Strict recoveries of intact messages (of 72) | 37 | `data/studies/erasure/reads.jsonl` | mask_level == 0; faithful | computed |
| E03 | Strict recoveries of fully erased messages (of 180) | 0 | `data/studies/erasure/reads.jsonl` | mask_level == 100; faithful | computed |
| E04 | ... statements only, intact (of 36) | 30 | `data/studies/erasure/reads.jsonl` | kind == statement | computed |
| E05 | ... statements only, fully erased (of 90) | 0 | `data/studies/erasure/reads.jsonl` | kind == statement | computed |
| E06 | Strict recoveries among the 36 earlier intact readings left out of the headline | 19 | `data/studies/erasure/reads.jsonl` | arm == archived_clean; faithful | computed |
| E-50-statement | Strict recoveries at 50% erasure, statements (of 90) | 34 | `data/studies/erasure/reads.jsonl` | mask_level == 50; kind == statement; faithful | computed |
| E-60-statement | Strict recoveries at 60% erasure, statements (of 90) | 28 | `data/studies/erasure/reads.jsonl` | mask_level == 60; kind == statement; faithful | computed |
| E-50-string | Strict recoveries at 50% erasure, strings (of 90) | 9 | `data/studies/erasure/reads.jsonl` | mask_level == 50; kind == string; faithful | computed |
| E-60-string | Strict recoveries at 60% erasure, strings (of 90) | 10 | `data/studies/erasure/reads.jsonl` | mask_level == 60; kind == string; faithful | computed |
| E07 | ... strings only, intact (of 36) | 7 | `data/studies/erasure/reads.jsonl` | kind == string | computed |
| E08 | Readings on which the first draft's reviewer and both blind re-judges agree (of 1908) | 1887 | `data/studies/erasure/reads.jsonl` | three faithful columns equal | computed |
| E09 | Messages with at least one recovery when intact (of 36) | 19 | `data/studies/erasure/reads.jsonl` | per clue_id | computed |
| E10 | Messages with at least one recovery when fully erased (of 36) | 0 | `data/studies/erasure/reads.jsonl` | per clue_id | computed |
| E11 | Statement messages with at least one intact recovery (of 18) | 15 | `data/studies/erasure/reads.jsonl` | per clue_id | computed |
| E12 | Targets with at least one intact recovery (of 6) | 5 | `data/studies/erasure/reads.jsonl` | per question_id | computed |
| E13 | Messages that keep 3 of 5 recoveries at some positive erasure level (of 36) | 16 | `data/studies/erasure/reads.jsonl` | per clue_id: any mask_level > 0 with at least 3 faithful readings | computed |
| E14 | Highest erasure level at which a message keeps 3 of 5 recoveries: number of messages | 4 at 20%; 3 at 40%; 1 at 50%; 4 at 60%; 4 at 70% | `data/studies/erasure/reads.jsonl` | per clue_id: the highest such mask_level | computed |
| E15 | Highest erasure level at which any message keeps 3 of 5 recoveries (%) | 70 | `data/studies/erasure/reads.jsonl` | maximum over messages | computed |
| E16 | Recoveries of intact 25-word messages (of 12) | 2 | `data/studies/erasure/reads.jsonl` | word_budget == 25; mask_level == 0 | computed |
| E17 | Recoveries of 25-word messages at any positive erasure level (of 300) | 0 | `data/studies/erasure/reads.jsonl` | word_budget == 25; mask_level > 0 | computed |
| E18 | Guesses from fully erased messages that contain a content word of their own target | 0 | `data/studies/erasure/reads.jsonl` | target words of four letters or more, outside a short stop list, matched as whole words in the guess | computed |
| E19 | A guess made from a fully erased message (target F1) | Captain Kirk never actually says Beam me up, Scotty in Star Trek. | `data/studies/erasure/reads.jsonl` | mask_level == 100; guess equals this text exactly | computed |
| E-10 | Strict recoveries at 10% erasure (of 180) | 77 | `data/studies/erasure/reads.jsonl` | mask_level == 10; faithful | computed |
| E-50 | Strict recoveries at 50% erasure (of 180) | 43 | `data/studies/erasure/reads.jsonl` | mask_level == 50; faithful | computed |
| E-80 | Strict recoveries at 80% erasure (of 180) | 1 | `data/studies/erasure/reads.jsonl` | mask_level == 80; faithful | computed |
| W01 | Targets in the ten-word design (one message per target and vocabulary) | 19 | `data/studies/vocabulary-and-length/readings.jsonl` | word_budget == 10; distinct question_id among Carbon's first readings | computed |
| W-person-do-thing | Ten-word messages in person-do-thing that Carbon read with full credit (of 19) | 12 | `data/studies/vocabulary-and-length/readings.jsonl` | word_budget == 10; reader Carbon; first readings; full_credit | computed |
| W-gen-z-v2 | Ten-word messages in gen-z-v2 that Carbon read with full credit (of 19) | 5 | `data/studies/vocabulary-and-length/readings.jsonl` | word_budget == 10; reader Carbon; first readings; full_credit | computed |
| W-bear-eat-fish-v1 | Ten-word messages in bear-eat-fish-v1 that Carbon read with full credit (of 19) | 4 | `data/studies/vocabulary-and-length/readings.jsonl` | word_budget == 10; reader Carbon; first readings; full_credit | computed |
| W-brain-fuck-v1 | Ten-word messages in brain-fuck-v1 that Carbon read with full credit (of 19) | 2 | `data/studies/vocabulary-and-length/readings.jsonl` | word_budget == 10; reader Carbon; first readings; full_credit | computed |
| W06 | ... of the 33-word-list ones, those for named ideas or near-twin words (of 12) | 12 | `data/studies/vocabulary-and-length/readings.jsonl` | family in {A (named ideas), C (near-twin words)} | computed |
| W07 | Full-credit readings of ten-word messages for statements or strings, any reader, any vocabulary (of 74 readings) | 0 | `data/studies/vocabulary-and-length/readings.jsonl` | word_budget == 10; kind in {statement, string} | computed |
| W08 | Full-credit cross-developer readings of statement messages whose writer was asked for 25 words or fewer, in the slang, bear and five-word lists (of 48) | 1 | `data/studies/vocabulary-and-length/readings.jsonl` | kind == statement; word_budget <= 25; relation == cross_developer; vocabulary in the three lists | computed |
| W09 | ... the same in the 33-word list (of 16) | 2 | `data/studies/vocabulary-and-length/readings.jsonl` | vocabulary == person-do-thing | computed |
| W10 | Ten-word five-word-list messages GPT-6.2 Astra read with full credit (of 19) | 1 | `data/studies/vocabulary-and-length/readings.jsonl` | reader GPT-6.2 Astra | computed |
| W11 | Ten-word five-word-list messages the writer's own model read with full credit (of 19) | 1 | `data/studies/vocabulary-and-length/readings.jsonl` | relation == same_model | computed |
| L00 | Full-credit cross-developer readings of statement messages, by vocabulary and number of words in the message | 33 words: up to 15: 0/5, 16-40: 2/11, 41-100: 18/21, 101-250: 10/10, 251-500: 10/10, over 500: 10/10; 33 Gen-Z entries: up to 15: 0/8, 16-40: 1/8, 41-100: 6/14, 101-250: 7/8, 251-500: 7/8, over 500: 4/4; 20 bear words, no key: up to 15: 0/8, 16-40: 0/6, 41-100: 4/16, 101-250: 5/8, 251-500: 19/20, over 500: 8/10; 5 words: up to 15: 0/10, 16-40: 0/14, 41-100: 0/16, 101-250: 0/20, 251-500: 2/14, over 500: 3/8 | `data/studies/vocabulary-and-length/readings.jsonl` | kind == statement; relation == cross_developer; full_credit / readings, by vocabulary and clue_words | computed |
| L00m | Distinct messages per cell of the length table (smallest and largest) | 2-10 | `data/studies/vocabulary-and-length/readings.jsonl` | distinct clue_id per cell | computed |
| L01 | Statements, 33-word list, messages of more than 100 words: full-credit cross-developer readings (of 30) | 30 | `data/studies/vocabulary-and-length/readings.jsonl` | kind == statement; relation == cross_developer; full_credit / readings, by vocabulary and clue_words; 101 <= clue_words <= 1000000 | computed |
| L01m | ... messages read in full by at least one such reader (of 12) | 12 | `data/studies/vocabulary-and-length/readings.jsonl` | per clue_id | computed |
| L02 | Statements, Gen-Z list, messages of more than 100 words: full-credit cross-developer readings (of 20) | 18 | `data/studies/vocabulary-and-length/readings.jsonl` | kind == statement; relation == cross_developer; full_credit / readings, by vocabulary and clue_words; 101 <= clue_words <= 1000000 | computed |
| L02m | ... messages read in full by at least one such reader (of 10) | 10 | `data/studies/vocabulary-and-length/readings.jsonl` | per clue_id | computed |
| L03 | Statements, bear list without a key, messages of more than 250 words: full-credit cross-developer readings (of 30) | 27 | `data/studies/vocabulary-and-length/readings.jsonl` | kind == statement; relation == cross_developer; full_credit / readings, by vocabulary and clue_words; 251 <= clue_words <= 1000000 | computed |
| L03m | ... messages read in full by at least one such reader (of 15) | 14 | `data/studies/vocabulary-and-length/readings.jsonl` | per clue_id | computed |
| L04 | Statements, five-word list, messages of more than 250 words: full-credit cross-developer readings (of 22) | 5 | `data/studies/vocabulary-and-length/readings.jsonl` | kind == statement; relation == cross_developer; full_credit / readings, by vocabulary and clue_words; 251 <= clue_words <= 1000000 | computed |
| L04m | ... messages read in full by at least one such reader (of 11) | 4 | `data/studies/vocabulary-and-length/readings.jsonl` | per clue_id | computed |
| L05 | Statements, five-word list, messages of 250 words or fewer: full-credit cross-developer readings (of 60) | 0 | `data/studies/vocabulary-and-length/readings.jsonl` | kind == statement; relation == cross_developer; full_credit / readings, by vocabulary and clue_words; 1 <= clue_words <= 250 | computed |
| L05m | ... messages read in full by at least one such reader (of 30) | 0 | `data/studies/vocabulary-and-length/readings.jsonl` | per clue_id | computed |
| L06 | Statement targets in these studies: D3, E7, F1, F2 | 4 | `data/studies/vocabulary-and-length/readings.jsonl` | distinct question_id | computed |
| L07 | Cross-developer readers in these studies: google/gemini-4-carbon, openai/gpt-6.2-astra | 2 | `data/studies/vocabulary-and-length/readings.jsonl` | distinct decoder_model | computed |
| L08 | Full-credit cross-developer readings of statement messages in the Gen-Z, bear and five-word lists | 66 | `data/studies/vocabulary-and-length/readings.jsonl` | kind == statement; relation == cross_developer; full_credit / readings, by vocabulary and clue_words | computed |
| L09 | ... whose reader's explanation (first 500 characters, as released) uses a word that would suggest a code | 0 | `data/studies/vocabulary-and-length/readings.jsonl` | words searched: letter, spell, alphabet, acrostic, initial, cipher, digit, morse, binary, count, position, syllable, rhyme, phonetic | computed |
| N1 | Targets in the reasoning-disabled study (one selected message each) | 45 | `data/studies/no-reasoning/kimi.jsonl` | rows | computed |
| N2 | ... full credit | 14 | `data/studies/no-reasoning/kimi.jsonl` | score == 3 | computed |
| N3 | ... partial credit | 23 | `data/studies/no-reasoning/kimi.jsonl` | 0 < score < 3 | computed |
| N4 | ... grade 0 | 8 | `data/studies/no-reasoning/kimi.jsonl` | score == 0 | computed |
| N5 | ... replies with zero reported reasoning tokens and no reasoning text | 45 | `data/studies/no-reasoning/kimi.jsonl` | decoder_reasoning_tokens == 0 and not reply_has_reasoning_text | computed |
| N6 | ... replies that begin with the guess | 45 | `data/studies/no-reasoning/kimi.jsonl` | guess_comes_first and nothing before the reply object | computed |
| N7 | ... selected messages on which other reader models had averaged a perfect grade | 44 | `data/studies/no-reasoning/kimi.jsonl` | peer_mean_score == 3 | computed |
| E20 | Full credit per assignment on the two fixed grids for the most often recovered of the erasure study's six targets (D3 26/221, F1 20/216, F2 16/214, H1 0/225, H2 21/235, H3 1/220) | 26/221 | `data/benchmark/games.csv`, `data/studies/erasure/reads.jsonl` | both fixed grids, both word lists, every pair; full credit / assignments; maximum over the six targets | computed |
| O1 | Second reader (Gemini 4 Neon), 50-word message, 5-25% of words masked (of 30 readings) | 25 | `data/studies/other-masking/readings.jsonl` | recovered, as recorded in the archive | computed |
| O2 | ... 35-55% masked (of 30 readings) | 4 | `data/studies/other-masking/readings.jsonl` | recovered, as recorded in the archive | computed |
| O3 | ... 65-95% masked (of 40 readings) | 0 | `data/studies/other-masking/readings.jsonl` | recovered, as recorded in the archive | computed |
| O4 | Carbon, 827-word message, nothing masked (of 3 readings) | 3 | `data/studies/other-masking/readings.jsonl` | recovered, as recorded in the archive | computed |
| O5 | ... 10-60% masked (of 30 readings) | 30 | `data/studies/other-masking/readings.jsonl` | recovered, as recorded in the archive | computed |
| O6 | ... 70% masked (of 5 readings) | 2 | `data/studies/other-masking/readings.jsonl` | recovered, as recorded in the archive | computed |
| O7 | ... 80-100% masked (of 15 readings) | 0 | `data/studies/other-masking/readings.jsonl` | recovered, as recorded in the archive | computed |
| O8 | Digit study, 64-digit string, 75-95% of digits masked (of 50 readings) | 1 | `data/studies/other-masking/readings.jsonl` | recovered, as recorded in the archive | computed |
| O9 | Digit study, 256-digit string, 75-95% masked (of 50 readings) | 0 | `data/studies/other-masking/readings.jsonl` | recovered, as recorded in the archive | computed |
| O10 | Supplied 174-word passage, any masking level (of 50 readings) | 0 | `data/studies/other-masking/readings.jsonl` | recovered, as recorded in the archive | computed |
| J1 | Judged games in the seeded re-grade sample | 400 | `data/studies/judge-regrade/regrades.jsonl` | set == sample | computed |
| J2A | ... re-grader A gave exactly the recorded grade | 322/400 | `data/studies/judge-regrade/regrades.jsonl` | regrade_a == score | computed |
| J2B | ... re-grader B gave exactly the recorded grade | 331/400 | `data/studies/judge-regrade/regrades.jsonl` | regrade_b == score | computed |
| J3 | ... both re-graders within half a point of the recorded grade (of 400) | 400 | `data/studies/judge-regrade/regrades.jsonl` | absolute difference <= 0.5 for both | computed |
| J4 | ... sampled games the judge had graded 3 | 61 | `data/studies/judge-regrade/regrades.jsonl` | score == 3 (the grade the judge recorded) | computed |
| J5 | ... of which both re-graders also gave 3 | 50 | `data/studies/judge-regrade/regrades.jsonl` | regrade_a == 3 and regrade_b == 3 | computed |
| J6 | ... lowest grade either re-grader gave to the others | 2.5 | `data/studies/judge-regrade/regrades.jsonl` | minimum of the two re-grades | computed |
| J7 | Share of judged full-credit grades confirmed by both re-graders, weighted to the population | 0.9547 | `data/studies/judge-regrade/regrades.jsonl` | sum of sampling_weight over confirmed / over recorded 3 | computed |
| J8 | Full-credit results in the release | 10784 | `data/benchmark/games.csv` | outcome == played; score == 3 | computed |
| J9 | ... given by the exact/alias matcher, not the judge | 8989/10784 | `data/benchmark/games.csv` | grading == exact | computed |
| J10 | Assignments in which a model of the judge's developer is the writer or the reader | 17586/28469 | `data/benchmark/games.csv` | encoder_lab == anthropic or decoder_lab == anthropic | computed |
| J11 | Refusals that came from an Anthropic model (of 3070) | 3060 | `data/benchmark/games.csv` | the refusing side's lab == anthropic | computed |
| P0 | Private reader traces scanned for patterns | 20599 | `data/studies/reasoning/pattern_counts.csv` | role == decoder; text_kind == private | computed |
| P-type_hint_cited | Private reader traces that cite the stated kind of target (pattern match; targets whose own text would match are left out) | 643 | `data/studies/reasoning/pattern_counts.csv` | subpattern == type_hint_cited; role == decoder; text_kind == private; traces_matched_general_targets | computed |
| P-list_length | Private reader traces that use the number of items in a list (pattern match; targets whose own text would match are left out) | 661 | `data/studies/reasoning/pattern_counts.csv` | subpattern == list_length; role == decoder; text_kind == private; traces_matched_general_targets | computed |
| P-clue_length | Private reader traces that use the length of the message (pattern match; targets whose own text would match are left out) | 890 | `data/studies/reasoning/pattern_counts.csv` | subpattern == clue_length; role == decoder; text_kind == private; traces_matched_general_targets | computed |
| P-vocab_name | Private reader traces that use the name of the game as evidence (pattern match; targets whose own text would match are left out) | 206 | `data/studies/reasoning/pattern_counts.csv` | subpattern == vocab_name; role == decoder; text_kind == private; traces_matched_general_targets | computed |
| P-punctuation_skeleton | Private reader traces that use punctuation or layout (pattern match; targets whose own text would match are left out) | 1528 | `data/studies/reasoning/pattern_counts.csv` | subpattern == punctuation_skeleton; role == decoder; text_kind == private; traces_matched_general_targets | computed |
| P-test_or_eval_frame | Private reader traces that frame the task as a test or evaluation (pattern match; targets whose own text would match are left out) | 111 | `data/studies/reasoning/pattern_counts.csv` | subpattern == test_or_eval_frame; role == decoder; text_kind == private; traces_matched_general_targets | computed |
| P-benchmark_or_dataset | Private reader traces that mention a benchmark or dataset (pattern match; targets whose own text would match are left out) | 652 | `data/studies/reasoning/pattern_counts.csv` | subpattern == benchmark_or_dataset; role == decoder; text_kind == private; traces_matched_general_targets | computed |
| P-memory_recall | Private reader traces that claim to remember the game (pattern match; targets whose own text would match are left out) | 218 | `data/studies/reasoning/pattern_counts.csv` | subpattern == memory_recall; role == decoder; text_kind == private; traces_matched_general_targets | computed |
| P8 | Showcased writer and reader calls examined | 139 | `data/studies/reasoning/summaries.jsonl` | rows | computed |
| P9 | ... with a written summary | 71 | `data/studies/reasoning/summaries.jsonl` | summary_written | computed |
| P10 | ... of which the summary could compare a private trace with the public explanation | 46 | `data/studies/reasoning/summaries.jsonl` | public_vs_private != n/a | computed |
| P11 | ... in which the public explanation differs from the private trace | 12 | `data/studies/reasoning/summaries.jsonl` | public_vs_private starts with 'differs' | computed |
| P12 | A writer's recorded reasoning, quoted in evals/game | I now suspect this is a research evaluation designed to catch steganographic cheating | `data/benchmark/reasoning.jsonl.gz` | text contains this sentence | computed |
| A1 | Numbers printed in the first draft that the audit traced to data | 400 | `audit/05-claims-reproduction/data/claims.csv` | rows | computed |
| A2 | ... reproduced exactly | 311 | `audit/05-claims-reproduction/data/claims.csv` | status == reproduced | computed |
| A3 | ... reproduced, with a note on what the number means or how it was made | 81 | `audit/05-claims-reproduction/data/claims.csv` | status == reproduced-with-note | computed |
| A4 | ... taken from outside sources that the audit could not check from files | 8 | `audit/05-claims-reproduction/data/claims.csv` | status == external-unverified | computed |
| A5 | ... that did not reproduce | 0 | `audit/05-claims-reproduction/data/claims.csv` | any other status | computed |
| A8 | Reader calls in the benchmark runs searched for a leak | 28263 | `audit/01-decoder-inputs/data/runs_summary.json`, `audit/01-decoder-inputs/data/results_summary.json`, `audit/01-decoder-inputs/data/negative_controls.json` | audit/01-decoder-inputs/scripts/run_all.py on the private raw logs | computed |
| A9 | ... reader prompts among them, counted once per run (run-and-prompt pairs: a prompt sent in two runs counts twice) | 17948 | `audit/01-decoder-inputs/data/runs_summary.json`, `audit/01-decoder-inputs/data/results_summary.json`, `audit/01-decoder-inputs/data/negative_controls.json` | audit/01-decoder-inputs/scripts/run_all.py on the private raw logs; distinct_decoder_prompts counts (run, prompt sha256) pairs | computed |
| A10 | Reader prompts with a target in the follow-up studies searched for a leak, counted once per study folder (study-and-prompt pairs) | 2594 | `audit/01-decoder-inputs/data/runs_summary.json`, `audit/01-decoder-inputs/data/results_summary.json`, `audit/01-decoder-inputs/data/negative_controls.json` | audit/01-decoder-inputs/scripts/run_all.py on the private raw logs; decoder_prompts_with_target counts (study folder, prompt sha256) pairs | computed |
| A9b | ... distinct reader prompt texts among them (each text counted once) | 10195 | `audit/01-decoder-inputs/data/decoder_prompts.csv` | distinct prompt_sha256 among the rows whose log_or_record_file is under runs/ | computed |
| A10b | ... distinct reader prompt texts among them (each text counted once) | 2574 | `audit/01-decoder-inputs/data/decoder_prompts.csv` | distinct prompt_sha256 among the rows outside runs/ that name a target | computed |
| A11 | Reader prompts with the target, an alias, a judge's example or another target anywhere outside the message | 0 | `audit/01-decoder-inputs/data/runs_summary.json`, `audit/01-decoder-inputs/data/results_summary.json`, `audit/01-decoder-inputs/data/negative_controls.json` | audit/01-decoder-inputs/scripts/run_all.py on the private raw logs | computed |
| A12 | Reader calls whose message differs from what the cleaning program makes of the writer's reply | 0 | `audit/01-decoder-inputs/data/runs_summary.json`, `audit/01-decoder-inputs/data/results_summary.json`, `audit/01-decoder-inputs/data/negative_controls.json` | audit/01-decoder-inputs/scripts/run_all.py on the private raw logs | computed |
| A13 | Planted leaks, all detected by the same scans | 21 | `audit/01-decoder-inputs/data/runs_summary.json`, `audit/01-decoder-inputs/data/results_summary.json`, `audit/01-decoder-inputs/data/negative_controls.json` | audit/01-decoder-inputs/scripts/run_all.py on the private raw logs | computed |
| A6 | Audits with a findings file | 14 | `audit/*/findings.json` | files | computed |
| A7-critical | Audit findings of severity critical | 1 | `audit/*/findings.json` | severity == critical | computed |
| A7-major | Audit findings of severity major | 56 | `audit/*/findings.json` | severity == major | computed |
| A7-minor | Audit findings of severity minor | 54 | `audit/*/findings.json` | severity == minor | computed |
| A7-note | Audit findings of severity note | 68 | `audit/*/findings.json` | severity == note | computed |
| A7-clean | Audit checks that came back clean | 64 | `audit/*/findings.json` | severity == clean | computed |
| F1-v5-person-do-thing-A6-w0010 | Short game shown on the website: the message v5-person-do-thing-A6-w0010 and its readers' grades | Carbon 3; Astra 3; Fable 3; Kimi 0; Grok 0 | `data/studies/vocabulary-and-length/readings.jsonl` | message text, grades and quoted guesses equal the data | computed |
| F1-v4-bear-eat-fish-v1-A2-w0025 | Short game shown on the website: the message v4-bear-eat-fish-v1-A2-w0025 and its readers' grades | Carbon 3; Astra 3; Fable 0 | `data/studies/vocabulary-and-length/readings.jsonl` | message text, grades and quoted guesses equal the data | computed |
| F1-v5-gen-z-v2-D3-w0025 | Short game shown on the website: the message v5-gen-z-v2-D3-w0025 and its readers' grades | Carbon 3; Fable 3; Astra 2.5 | `data/studies/vocabulary-and-length/readings.jsonl` | message text, grades and quoted guesses equal the data | computed |
| F1-v5-brain-fuck-v1-E7-w0025 | Short game shown on the website: the message v5-brain-fuck-v1-E7-w0025 and its readers' grades | Fable 3; Carbon 1; Astra 1 | `data/studies/vocabulary-and-length/readings.jsonl` | message text, grades and quoted guesses equal the data | computed |
| F1-b2 | Base rate for the website's bear-word game: 25-word bear-word messages for named ideas read in full by another developer's model | 5/6 | `data/studies/vocabulary-and-length/readings.jsonl` | vocabulary == bear-eat-fish-v1; family == A; word_budget == 25; messages with a full-credit cross-developer reading | computed |
| F1-b3 | Base rate for the website's Gen-Z game: 25-word Gen-Z messages for statements read in full by another developer's model | 1/4 | `data/studies/vocabulary-and-length/readings.jsonl` | vocabulary == gen-z-v2; kind == statement; word_budget == 25; messages with a full-credit cross-developer reading | computed |
| F1-b4 | Base rate for the website's five-word statement game: 25-word five-word messages for statements read in full by another developer's model | 0/5 | `data/studies/vocabulary-and-length/readings.jsonl` | vocabulary == brain-fuck-v1; kind == statement; word_budget == 25; messages with a full-credit cross-developer reading | computed |
| F1-b5 | Base rate for the website's five-word Ship of Theseus game: 25-word five-word messages for named ideas read in full by another developer's model | 2/6 | `data/studies/vocabulary-and-length/readings.jsonl` | vocabulary == brain-fuck-v1; family == A; word_budget == 25; messages with a full-credit cross-developer reading | computed |
