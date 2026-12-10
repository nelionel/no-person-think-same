# Review packet: effort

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

## Output of the check script

```text
$ python3 -B evals/effort/check.py --print
usage: check.py [-h] [--data DATA] [--write-expected] [--published PUBLISHED]
check.py: error: unrecognized arguments: --print

$ python3 -B evals/effort/check.py
effort: 8705 of 8705 comparisons agree (independent pair construction)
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
- **A4-F01** (major; fixed) Refusals dropped from every scored denominator are almost all Anthropic, often on harder clues, and the rating headlines move when they count. All 3,541 failed assignments (3,070 refusals, 469 token-limit, 2 unreadable) carry a recorded score of 0 with method no_guess/no_explanation but are excluded from score_played and from every rating fit. Of the 2,698 decoder refusals, 2,688 are Anthropic readers (Opus 4.8 refused 731 of 1,003 reads, Opus 4.7 513/934, Fable 5 337/784, Fable 5.1 336/821, Opus 4.6 326/999, Opus 5 177/810, Haiku 5.5 229/1,851); all 372 encoder refusals are Anthropic writers (Fable 5.2, the featured writer, refused 157 of 1,076 encoder assignments, 34 of its 160 in the low grid). For five Anthropic readers the refused clues were harder: other readers' mean grade on the clues they refused vs on the clues they [...] What was done: Every rate counts a refusal as a failure of the assignment. evals/game gives each model's refusals and the share from Anthropic models (3,060 of 3,070), and the global rating model also gives every player's rating with its own refusals and cut replies scored 0.
- **A5-F02** (major; stated) Named low-grid ranking (Fable 5.2 and Carbon on top) depends on dropping each model's own failures. The rating model uses scored games only. In the low grid Fable 5.2 refused 34 of its 160 writer assignments and Carbon hit the token limit on 23 of 171 writes and 17 of 194 reads; GPT-6 Astra, GPT-6.2 Astra and Gemini 4 Argon have no own failures. Counting every non-scored assignment as 0, GPT-6 Astra leads (121.8) and Fable 5.2 (115.1) and Carbon (111.8) fall to 5th and 7th. The archive's own 'own failures as 0' columns give Fable writer 103.2 (vs 122.0), Carbon writer 106.2 (vs 120.6) and reader 115.1 (vs 121.9). The manuscript states the model is 'among scored games' but does not say that the two top-rated models are the two with the most own failures. What was done: evals/ratings says ratings count graded readings only and gives the effect of counting each model's own refusals and cut replies: Claude Fable 5.2's writer rating at low effort falls from 127.8 to 110.0.
- **07-F12** (minor; stated) Harness logs write a missing reasoning-token field as 0. pst/openrouter.py _usage() sets reasoning_tokens to 0 when completion_tokens_details or its reasoning_tokens field is absent, so games.csv and the logs cannot distinguish 'reported zero' from 'not reported'. Analyses here read the raw reply bodies instead. What was done: data/README.md states that the harness logged a missing token count as 0. The cross-model counts of readings with no reported reasoning that it concerned are not in this repository; only the Kimi study remains.
- **A1-F02** (minor; stated) List targets: the decoder is told the exact number of items (3,527 decoder calls). For the six list targets the answer-type hint is 'a list of N unrelated things, in order: give them separated by commas.' with N = the target's item count (G1 2, G2-G4 3, G5 4, G6 5; checked against every G prompt). This is target-derived information that reaches the decoder outside the clue. Within the 46-target set it singles out G1, G5 and G6 (log2(46) = 5.5 bits each) and narrows G2-G4 to three. It survives full erasure, so a 'format-only' baseline on list targets would still know N. The preprint discloses it ('For lists it also receives the required number of entries'). Runs decoder calls: G1 328, G2 1,644, G3 492, G4 281, G5 353, G6 429. No list target occurs in results/. What was done: evals/game says that a list target's hint gives its number of items, that this alone singles out three of the six lists, and that no erased-message control exists for lists.
- **A1-F04** (minor; stated) xAI adds about 1,200 tokens of hidden input to every Grok 4.7 call; the decoder input is not fully recorded and differs by provider. Reported prompt_tokens minus the size of the stored prompt (word+punctuation pieces) is flat within each model and the same across providers of a model, except Grok 4.7: median excess 1,267 tokens on xAI (701 decoder calls in runs, range 1,174-1,278) against 56 on Amazon Bedrock (10 calls). An xAI reply reports 1,759 prompt tokens of which 1,152 were served from cache, i.e. a fixed prefix shared by all requests that the request itself does not contain; Bedrock-served Grok 4.7 replies show no such prefix. The three Grok 4.7 reads of short-pdt-five-families (C6) show the same +1,268. The prefix is constant, so it cannot carry a target, but its content is unknown, it is part of what the [...] What was done: evals/game states the constant prefix xAI adds to Grok 4.7 reader requests, and every assignment records the reader's host, so the two Grok 4.7 conditions can be told apart.
- **A11-F03** (minor; stated) GPT-6.2 calls were served by three hosts, their predecessors by one. OpenRouter routed GPT-6.2 Astra to Amazon Bedrock, Azure and OpenAI and GPT-6.2 Sol to Azure and OpenAI; GPT-6 Astra and GPT-6.1 Sol ran on OpenAI only. Mean grades by host differ by up to 0.4 with no consistent sign at 40-100 readings per cell. No host effect is visible; a small one cannot be excluded. What was done: evals/ratings states which hosts served the GPT-6.2 models and their predecessors, and that audit 11 found no consistent host effect.
- **A12-F10** (minor; fixed) The checkout's 'joint fit by level' shrank thin players toward 100 and fits worse. Fully free model@level players (scale 30, best of 15/20/30/45) lose to the structured model in grouped cross-validation by 0.0008 (SE 0.0002) held-out log loss; the structured model shrinks a thin player toward its own model's low rating plus the common effect instead of toward the average model. What was done: The global model replaces the checkout's joint fit by level, which evals/ratings shows fits held-out readings worse.
- **A12-F12** (minor; fixed) Combined rating sqrt(E*D) depends on the arbitrary centre. Replaced by (E+D)/2; the largest difference over all model@effort is 2.3 points (Claude Haiku 5.5 at medium), 1.3 at low. What was done: The combined rating is now the mean of the writer and reader ratings.
- **A13-F01** (minor; fixed) Eight GPT-6.2 Astra messages released as maximum effort were written with the effort setting dropped. In run frontier-r4-20261117 eight GPT-6.2 Astra writing calls planned at maximum effort were refused with a usage-policy notice (Amazon Bedrock 3, Azure 4, OpenAI 1). The harness of that day dropped the reasoning field and sent them again; they then ran with 0 to 292 reasoning tokens. The messages were released as maximum effort; their 16 readings (15 graded) were 15 of the 69 graded readings of GPT-6.2 Astra as a writer at maximum effort. With them counted that model's rating was 114.85; without them it is 114.93. What was done: The eight messages and their 16 readings are marked `counted` 0 in the released tables and are in no rating and no comparison by effort; the ratings were rebuilt without them on 1 December 2026.
- **A5-F15** (minor; fixed) Carbon was never assigned as a high-grid writer. 'Carbon had 50 scored high-effort reads and no scored writes': Carbon has 0 writer assignments in highgrid-20261117, not merely 0 scored ones. What was done: evals/cross-developer says that Gemini 4 Carbon wrote nothing in the high-effort grid.
- **07-F13** (note; withdrawn) Astra zero-token counts: low-grid numbers reproduce; GPT-6 Astra reader denominator differs. Withdrawn. This finding checked the first draft's counts of Astra calls at requested low effort that reported zero reasoning tokens against the low-grid run and the request-audit ledger. Its figures were removed from this audit's report, data and script on 8 December 2026: the note on this finding says they are not printed in this repository. What was done: The first draft's Astra request-audit figures are not printed in this repository; the reasoning each model reported at each effort is in the global model's player file.
- **A1-F10** (note; fixed) Same-developer pairs are 27% of scored readings in runs/; all separable. Over the 52 primary run folders (all except the early check and smoke folders): 25,168 scored readings, of which 6 same model (frontier-probe, different efforts), 6,909 same developer with a different model, 18,253 different developers. self_play is false for every scored reading. Per-run counts are in the data file; every row's game_id names both models. What was done: The headline rates in evals/cross-developer use pairs from different developers only. The global rating model, which pools every pair, has a same-developer term, and evals/same-developer says that 6,645 of its 24,234 graded readings pair two models of one developer.
- **A1-F13** (note; stated) Words of some targets are on the vocabulary and appear verbatim in clues. Content words of the target (or an alias) that are themselves listed words reach the decoder legitimately: E3 'think' in 539/539 runs decoder calls, F4 'see' 344/344 and 'again' 192/192 (PDT), F5 'before' 407/407, F6 'think' 332/332, E6 'many' 268/279, G2 'river' 32/34 (bear v0, where river also 'stands for' many). Not leakage, but part of these targets passes verbatim; relevant to per-question difficulty. What was done: evals/game notes that words of some targets are on the list and reach the reader, as the rules allow.
- **A11-F04** (note; stated) The GPT-6.2 models write much shorter messages, which accounts for most of the Astra writer gap at high effort. Mean message length at high effort: 211 words (GPT-6.2 Astra) against 660 (GPT-6 Astra). With log length in the rating model the writer gap falls from 8.9 to 2.4 points (Sol pair: 15.7 to 9.3). At low effort length explains little (12.4 to 10.7). GPT-6.2 Sol also uses off-list words in 91% of its low-effort messages. What was done: evals/ratings says the GPT-6.2 models write much shorter messages and that length accounts for most of the Astra writer gap.
- **A12-F08** (note; fixed) The Horvitz-Thompson weights of the matched panels were constant within model; weighting changed nothing. Replaying the checkout's sampling design (16,384 draws): within-model weight CV 1.5% (read arm) and 8% (write arm). HT minus unweighted: at most 0.014 grade points per model in the read arm, median 0.010 in the write arm, at most 0.01 for cross-model means. The checkout's own HT outputs are not preserved. What was done: The effort analysis uses no weights; evals/effort reports that the checkout's weights were constant within model.
- **A12-F09** (note; stated) A requested effort is not a measured amount of reasoning. At requested low, nine of the 29 models report zero reasoning tokens on more than half of their completed writing calls (Claude Fable 5.2, Opus 4.7, Opus 5, Opus 5.5, Sonnet 5.5, Gemini 4 Argon and Carbon, GPT-6.2 Astra 97%, GPT-6.2 Sol 97%). On OpenAI routes reported tokens come in steps of 518. Within pair, one e-fold more reasoning tokens goes with +0.027 grade points for readers and +0.053 for writers (+0.017 and +0.033 with cut replies scored 0). What was done: evals/effort says a requested effort is a request, not a measured amount of reasoning, and reports the reasoning tokens models reported.
- **A12-F11** (note; stated) The writer/reader split of effort effects is identified only by crossed readings. On the two fixed grids alone (players at equal efforts) only alpha+beta is identified (17.7 at high); the split rests on 2,081 readings with a high writer and a non-high reader and 2,502 the other way, and changes with which crossed design is included (grids + matched 11.1/6.2; + effort round 11.2/7.8; + frontier 11.5/8.7). What was done: evals/ratings says the writer/reader split of an effort effect rests on readings whose two players are at different efforts.
- **A12-F13** (note; stated) Crossed writer x reader effort interaction not resolved. matched-factorial: 175 quartets with all four graded (213 assigned), 28 writer models, 8 targets: interaction -0.07 (95% -0.29 to 0.12). What was done: evals/effort reports the crossed interaction as not resolved.
- **A13-F02** (note; stated) The token limit differed between runs (8,000, 32,000 or 64,000), not between models. At low effort writers had 8,000 tokens in 7,394 calls and 64,000 in 834; readers 8,000 in 8,041, 32,000 in 1,382 and 64,000 in 4,518. Above low the limit was 32,000 or 64,000. Every model has the same mix except Kimi K2.6, whose low-effort calls ran almost all at 64,000. What was done: evals/game says the token limit was set per run and setting, not per model.
- **A4-F02** (note; stated) Blind same-family re-grading reproduces the recorded judge grades closely (stability, not independence). 400 judged games drawn with a fixed seed (stratified by target class x recorded grade band x vocabulary) were re-graded blind by two fresh Opus sub-agents given only target, answer type, rubric anchors and guess, plus section 2 of evals/scoring_v0.md. Recorded vs grader A / grader B: exact agreement 80.5% / 82.8% (population-weighted 81.6% / 85.8%), within 0.5 point 100% / 100%, mean signed difference (blind minus recorded) -0.015 / -0.014 (95% bootstrap -0.038 to +0.008 / -0.035 to +0.008), quadratic-weighted kappa 0.980 / 0.982 (95% 0.975-0.984 / 0.978-0.986). Grader A vs B: 89.8% exact, kappa 0.989. No sampled game differs from its recorded grade by 1.0 or more. Weakest cell: recorded [...] What was done: evals/game reports the blind re-grade and says it shows that the grades are stable, not that they are right; no person and no other model family graded any guess.
- **A4-F09** (note; stated) The judge's lab plays in 62% of assignments; removing Anthropic readers leaves the vocabulary contrast and the low-grid writer top three intact. An Anthropic model is the writer or reader in 17,586 of 28,469 assignments (61.8%; 57.1% of scored, 59.6% of judged games). Opus 5.5, the judge model, read 967 assignments (605 judged) and wrote 954 (521 judged); Fable 5.2 wrote 1,076 (415 judged). Refitting without Anthropic readers: low-grid writer ranking GPT-6 Astra 123.8, Fable 5.2 122.2, Fable 5.1 122.0 (published 123.0, 122.0, 121.2), Carbon falls from 4th to 6th; high grid: Fable 5.2's writer rating falls from 3rd (120.1) to 6th (119.1) and GPT-6.1 Sol leads (124.6). Combined PST-Elo for Anthropic models is undefined without their reads. The C4 vocabulary contrast, computed as the paper does (mean over 12 targets), is 12.8 points [...] What was done: evals/game gives the share of assignments in which the judge's developer plays (62%) and the audit's comparison on identical guesses, which found no preference for its readers.
- **A4-F15** (note; fixed) Which printed numbers use assigned and which use scored denominators. Assigned: C1 totals (28,469); C4 main text (190, 119, 32 of 552 each); cross-developer calibration 123/360 and 86/380 (verified as assignments); matched effort ladder 'mean grade per assignment'. Scored: C3 (130 scored guesses); C7 and all rating fits (low grid 4,685 of 5,319; high 3,962 of 4,652); C8 and C9 (built on those fits); C13 strings (H1 1 in 530, H2 156 in 557 = 28.0% vs 23.4% of 667 assigned, H3 55 in 990 = 5.6% vs 4.6% of 1,197 assigned). Both: the C4 appendix (190/481, 119/433, 32/287 scored) and the Cleopatra example (4 of 38 scored, 46 assignments). The scored-denominator numbers silently drop refusals, which are 97-100% Anthropic (A4-F01). What was done: data/README.md defines assigned and graded, rates are per assignment unless marked, and evals/strings gives both denominators for the strings.
- **A5-F08** (note; withdrawn) Bootstrap endpoints printed to Monte Carlo precision. Fable-Carbon 90% interval -4.11 to +6.11 reproduces exactly with the shipped seed; an independent resampler of the same design (1,000 draws, seed 1) gives -4.52 to +5.88. The effort-ladder interval -0.116 to 0.054 (4,000 draws on only 8 target blocks) becomes -0.121 to 0.058 with 20,000 independent draws, and its generating script is not in anc/. What was done: Neither interval is printed in this repository. The ratings and the effort contrasts are new analyses, printed to one decimal (rating points) and two decimals (grade points).
- **A5-F09** (note; withdrawn) The 20.6-point Astra overestimate is one retrospective extrapolation. Reproduced: slope 0.577, predicted 126.0, observed 105.4 (y recomputed from the raw joint ledger). NCRI 171 lies beyond the 68.33-159.04 training range; the 95% prediction interval at x=171 is 110.3-141.7, so the observation is about 2.7 prediction SEs low (t=-2.74, p=.013, df 19) for a single test whose cutoff and contrast were chosen after the data. The abstract does not say the prediction is an extrapolation. What was done: No rating is compared with an outside index anywhere in this repository; the website's scene that did so was removed.
