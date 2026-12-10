# Evaluation: do models from the same developer understand each other better?

## In brief

- **Claim:** Once each model's skill is accounted for, a writer and a reader from the same developer do only slightly better than a mixed pair.
- **Result:** +0.9 rating points (95% interval -0.3 to 2.3; shuffled labels match it 32% of the time); +3.3 when both models are at low effort, +4.1 for Anthropic pairs.
- **The catch:** Anthropic readers refuse their own developer's messages more often; with reader failures scored 0 the term is -1.1.
- **Check it:** `python3 -B evals/same-developer/check.py`

---

## Details for reviewers

**Claims:** `GL1`–`GL3` (the global term) and `S-*` (the per-grid fits) in [CLAIMS.md](../../CLAIMS.md).
**Audit:** [`audit/12-global-ratings`](../../audit/12-global-ratings/REPORT.md), section 14.

### Question

If the effect rested on habits private to one developer's models, a writer and a reader from the same
developer would do much better than a mixed pair. How much better do they do, once each model's skill as a
writer and as a reader is accounted for?

### Design

- **Data:** the 24,234 graded readings of the global rating model (the 44 runs with the final prompt wording,
  33- and 20-word lists; [`evals/ratings`](../ratings/)). 6,645 of them pair two models of one developer; a
  model reading its own message counts as the same developer.
- **Model:** the global rating model ([`data/analysis/global/README.md`](../../data/analysis/global/README.md),
  section 1) with one added term `b`, in rating points (40 points = tenfold odds), added when writer and reader
  share a developer and left unpenalised.
- **Uncertainty:** 1,000 bootstrap resamples of messages within target, keeping all readings of a message
  together. A permutation test: developer labels shuffled over the 29 models 2,000 times, keeping the number of
  models per developer. A leave-one-model-out jackknife: standard error 1.0.
- **Where it comes from:** the same model with `b` split into unpenalised terms by effort (both players at low,
  or not) and by developer, and one joint fit in which a reader's refusal, cut reply or unreadable reply scores 0.
- **Not planned in advance.** The question was asked after the data were collected.

### Result

| Same-developer pairs | Readings | b (rating points) | 95% interval | Permutation p |
|---|---|---|---|---|
| All | 6,645 | +0.93 | -0.26 to +2.26 | 0.32 |
| Both players at low effort | 2,077 | +3.3 | +1.9 to +5.2 | 0.004 |
| Otherwise | 4,568 | -0.3 | -1.7 to +1.1 | 0.78 |
| Anthropic | 2,682 | +4.1 | +1.8 to +6.6 | 0.028 |
| OpenAI | 3,739 | -1.7 | -4.0 to +0.5 | 0.35 |

Each split is one fit with one term per group; its permutation p-values come from 285 shuffles. Google, Moonshot AI
and xAI pairs have 55 to 104 readings each, and their terms are not distinguishable from zero.

**Refusals point the other way.** Anthropic readers refused 986 of 3,689 messages from Anthropic writers (26.7%)
and 1,538 of 7,113 from other developers (21.6%). Scoring every reader failure as 0 in one joint fit gives
`b` = -1.1: a shared developer helps graded readings at low effort, mostly between Claude models, and hurts
completion.

### What the first draft's model gives, and why it differs

The first draft fitted its rating model to each grid separately and had no same-developer term.
`tools/ratings.py` adds one to that model:

| Grid | b (points) | 95% interval | Share of shuffles at least as large | 20-word handicap (points) |
|---|---|---|---|---|
| low effort | +3.0 | +0.7 to +5.2 | 1.4% | 18 |
| high effort | +3.1 | +0.6 to +5.4 | 10.7% | 16 |

The global model fitted to the two grids alone gives +2.94, close to these. Over all 44 runs it gives +0.93:
the 4,171 same-developer readings outside the two grids show +0.5, and the advantage sits in readings where
both players are at low effort, which is every reading of the low grid.

### What this shows, and what it does not

Shows: on one scale fitted to every graded reading, sharing a developer adds about one rating point, which shuffled
labels match in 32% of shuffles; the advantage is clearer when both players are at low effort and between Anthropic
models.

Does not show: why. A shared developer can mean shared training data, shared style or shared refusal behaviour.
Pairs were assigned by the design of each run, not at random with respect to developer. Two developers supply 21
of the 29 models, so the term is mostly about Anthropic-Anthropic and OpenAI-OpenAI pairs. The additive model
misfits (pairs of similar skill do better than it predicts; [`evals/ratings`](../ratings/)), and same-developer
pairs may be such pairs.

### Check it

```bash
python3 -B evals/same-developer/check.py          # the global term and its splits, refitted independently; the per-grid fits (a few seconds)
python3 -B evals/same-developer/check.py --full   # also the per-grid bootstrap interval and shuffle test (about 90 s)
python3 -B tools/global_ratings.py --boot 1000 --perm 2000   # rebuilds data/analysis/global/, same_developer.json included (about 15 minutes)
```

The check does not import `tools/global_ratings.py`. It refits the global model with its own code and recomputes
the overall term, the splits by effort and by developer, the joint fit with reader failures scored 0, the fit on
the two grids alone and the refusal counts, and compares them with `data/analysis/global/same_developer.json`
(tolerance 0.05 rating points). The intervals and permutation p-values, which need bootstraps, are compared with
`expected.json`. It then refits the first draft's model on each grid with `tools/ratings.py`.

**It was shown to fail.** On a copy of `games.csv` in which 40 full-credit same-developer readings with both
players at low effort were set to 0, it reported 9 mismatches (the overall term fell from 0.96 to 0.18) and exited
with code 1. With the true data and a copy of `same_developer.json` whose estimate was raised by 0.3, it reported
2 mismatches and exited with code 1.

### Questions a reviewer should ask

1. Is `b` driven by one developer? The split by developer answers it: Anthropic pairs +4.2, OpenAI pairs -1.7.
2. Is it a refusal artefact? The fit uses graded readings; Anthropic readers refuse their own developer's messages
   more often, and scoring reader failures as 0 turns the term negative.
3. Does it survive a different model of skill, for example a writer-skill by reader-skill interaction?
4. Are the readings of one message treated as independent anywhere? The bootstrap resamples messages, and the
   permutation spread also includes differences between pairs of models.

### Files

| File | What |
|---|---|
| `data/analysis/global/same_developer.json` | the term in the global model: intervals, permutation test, splits, refusal counts |
| `data/analysis/same_developer.json` | the first draft's model fitted on each grid alone, with the term; its `combined` is the first draft's sqrt(E × D), not PELO |
| `tools/global_ratings.py`, `tools/ratings.py` | the code that wrote them |
| `evals/same-developer/expected.json` | the values the check compares against |
