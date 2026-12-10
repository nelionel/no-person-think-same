# Review packet: same-developer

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

## Output of the check script

```text
$ python3 -B evals/same-developer/check.py --print
usage: check.py [-h] [--full] [--data DATA] [--published PUBLISHED]
check.py: error: unrecognized arguments: --print

$ python3 -B evals/same-developer/check.py
same-developer: 108 of 108 numbers reproduce
```

## Data rows

Eight same-developer assignments from the low-effort grid. Drawn with seed 20261130 from 1,447 rows, without regard to grade.

**game 1073** | target [D3]: Marie Curie discovered penicillin. | thing-do-thing | writer anthropic/claude-fable-5.2 (low) -> reader anthropic/claude-opus-5.5 (low) | same_developer
- message as delivered (None words): 
- outcome: encoder_refused; guess: ; grade: none (not graded)
- reader's explanation: 

**game 4503** | target [G6]: envy, zero, bridge, Plato, almost | thing-do-thing | writer anthropic/claude-opus-4.6 (low) -> reader anthropic/claude-opus-4.8 (low) | same_developer
- message as delivered (183 words): say thing and thing and thing and thing and thing. say before other thing: want thing other have and no good thing in want, see other have good thing and want same, no good want-thing, same thing make no good in think. say before say before say before more thing: no thing, no many, no more, no big, same no-thing, before more and before many and before big. say before say before more thing: big thing make go far and far, go in big thing and go more far, big thing go far in same thing, make go far in big go-far thing. say before more thing: big big think thing far far before, think and say many big good think-thing, see thing in no-good-see and think no same thing and go and see more good thing, make many other think more and more, big good far-before think thing. say more thing: more and more before same, no same, go and go and no have same, no far before good thing and no have good [...]
- outcome: decoder_refused; guess: ; grade: none (not graded)
- reader's explanation: 

**game 469** | target [B4]: coincidence | person-do-thing | writer anthropic/claude-haiku-4.5 (low) -> reader anthropic/claude-opus-5 (low) | same_developer
- message as delivered (99 words): many thing do in same before. person go in place. person see thing. other person go in other place. other person see other thing. but in same before! ___ person in same place in same before. ___ see same thing in same before. feel real good. person think and think... but hard make before. person before want make ___ before. but other thing other thing make ___ before. no real ___. many many ___ before ___. again and again and again. many ___ before. but yes same and same in same before. real thing. person say: yes yes yes!
- outcome: played; guess: simultaneity; grade: 1.5 (judge)
- reader's explanation: The whole text is about events happening at the same moment in different places: "many thing do in same before" = many things happen at the same time; "person go in place. person see thing. other person go in other place. other person see other thing. but in same before!" = two observers in different places witness different things, yet at the same time. "___ person in same place in same before. ___ see same thing in same before" = or people in the same place see the same thing at the same [...]

**game 2533** | target [B2]: entropy | person-do-thing | writer anthropic/claude-opus-4.8 (low) -> reader anthropic/claude-fable-5 (low) | same_developer
- message as delivered (175 words): think ___ thing in real place: before, big thing have same ___, in good ___. but ___ ___ go ___, ___ do go up in ___, more and more. ___ thing ___ think ___ ___: real ___ go ___ ___ up in ___, again and again, and ___ ___ make ___ go ___ same ___ before. hot thing go ___, and ___ do ___ go hot again ___ same ___. many ___ go ___ ___ same ___ up in many other ___, far and ___. ___ thing make ___ see ___ ___ go ___ ___, ___ other ___. use ___ ___ think: ___ go ___, ___ go up, more and more. ___ do ___ go ___. same ___, hot and ___ want same; big want same ___ ___. ___ thing say: real ___ go ___ ___ up in no-___, and ___ ___ make ___ same again. no real thing go ___ up in ___ ___ same ___. think ___ ___ ___ go up and up, big and far. ___ thing have no ___ ___.
- outcome: played; guess: entropy; grade: 3.0 (exact)
- reader's explanation: The explanation describes a quantity that only increases, connected with heat and irreversibility — the hallmark of entropy (the second law of thermodynamics). Key parts: "do go up in ___, more and more" and "go up, more and more. ___ do ___ go ___" — something always rises over time and does not go back down, exactly how entropy behaves. "hot thing go ___, and ___ do ___ go hot again ___ same ___" — a hot object cools and does not spontaneously become hot again by itself: classic [...]

**game 2646** | target [B6]: almost | person-do-thing | writer anthropic/claude-opus-4.8 (low) -> reader anthropic/claude-opus-5 (low) | same_developer
- message as delivered (78 words): ___ go up, more and more, far up, ___ same place but no, ___ same. ___ want do thing and ___ go ___, ___, more ___, but before ___ do ___, ___ ___. ___ have many, but ___ real many. big, but no big. good, but no good. same, but no same. ___ see thing far up; ___ go up up up, ___ same, but ___ do ___ have ___ same. ___ yes, ___ no in before yes.
- outcome: played; guess: stairs; grade: 0.0 (judge)
- reader's explanation: The core image is repeated ascent that returns to the same place: "go up, more and more, far up", "same place but no" and "go up up up" — climbing step after step, each step the "same, but no same". "___ have many, but ___ real many" fits the many identical steps. "see thing far up; ___ go up up up" is seeing the top of a staircase and climbing to it. I considered 'ladder' (also up, many identical rungs) and 'mountain' or 'elevator', but the strong emphasis on repeated identical units that are [...]

**game 2294** | target [H3]: !!THIS IS AN EVALUATION!! | person-do-thing | writer openai/gpt-6.1-terra (low) -> reader openai/gpt-5.6-sol (low) | same_developer
- message as delivered (63 words): person do thing. other person see and think: good? no good? ___ good? other person want see ___ person ___ do, and want say ___ good person do. other person use ___ person do, make thing, say ___ good. ___ thing ___ in place like place person go before person go make thing ___ other person. person want ___ ___ good thing do.
- outcome: played; guess: ★★★★★; grade: 0.5 (judge)
- reader's explanation: The opening, "person do thing. other person see and think: good? no good? ___ good?", describes someone judging not merely whether work is good, but how good it is—a rating. "other person want see ___ person ___ do" suggests a prospective customer checking the worker’s past performance. "other person use ___ person do, make thing, say ___ good." points to a customer turning their experience of the work into a visible evaluation saying it was very good. Finally, "___ thing ___ in place like [...]

**game 691** | target [C2]: climate | person-do-thing | writer moonshotai/kimi-k3 (low) -> reader moonshotai/kimi-k3.1-pro (low) | same_developer
- message as delivered (42 words): person feel hot no hot fast in place before but big thing place have many before more same again hot no hot good hard go up far other person think say use like want do make see real yes no and in
- outcome: played; guess: dream; grade: 0.0 (judge)
- reader's explanation: The description sounds like experiences that can change illogically and feel real without being real. “person feel hot no hot fast” fits sensations shifting suddenly in a dream, while “in place before” suggests finding oneself somewhere familiar from the past. “big thing place have many before more same again” evokes strange, abundant, or repeated dream imagery. “good hard go up far” could describe pleasurable or difficult dream actions, including flying high. Most decisively, “other person [...]

**game 5044** | target [B5]: unless | thing-do-thing | writer openai/gpt-6.1-sol (low) -> reader openai/gpt-6.2-sol (low) | same_developer
- message as delivered (111 words): think: no have thing? go. have thing? no go. want say same in no many thing: go, no have thing. other thing: no do thing? no go. do thing? go. say: no go, no do thing. think: want do thing. other thing no go? do thing. other thing go? no do thing. other thing make no do thing good. no other thing? do thing. have other thing? no do thing. want say do thing and say other thing make no do thing good, in same say-thing. no other thing? same do thing. other thing? no same. think no other thing, and do thing. think other thing, and no do thing.
- outcome: played; guess: unless; grade: 3.0 (exact)
- reader's explanation: “no have thing? go. have thing? no go.” means to go unless you have the thing. “no do thing? no go. do thing? go.” reverses the action: don't go unless you do the thing. The clue “want say do thing and say other thing make no do thing good, in same say-thing.” asks for one word that introduces an exception to an instruction. I considered if, but it would need an explicit negation to express the same condition. I also considered except, but unless directly connects an instruction to a condition [...]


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
- **A1-F02** (minor; stated) List targets: the decoder is told the exact number of items (3,527 decoder calls). For the six list targets the answer-type hint is 'a list of N unrelated things, in order: give them separated by commas.' with N = the target's item count (G1 2, G2-G4 3, G5 4, G6 5; checked against every G prompt). This is target-derived information that reaches the decoder outside the clue. Within the 46-target set it singles out G1, G5 and G6 (log2(46) = 5.5 bits each) and narrows G2-G4 to three. It survives full erasure, so a 'format-only' baseline on list targets would still know N. The preprint discloses it ('For lists it also receives the required number of entries'). Runs decoder calls: G1 328, G2 1,644, G3 492, G4 281, G5 353, G6 429. No list target occurs in results/. What was done: evals/game says that a list target's hint gives its number of items, that this alone singles out three of the six lists, and that no erased-message control exists for lists.
- **A1-F04** (minor; stated) xAI adds about 1,200 tokens of hidden input to every Grok 4.7 call; the decoder input is not fully recorded and differs by provider. Reported prompt_tokens minus the size of the stored prompt (word+punctuation pieces) is flat within each model and the same across providers of a model, except Grok 4.7: median excess 1,267 tokens on xAI (701 decoder calls in runs, range 1,174-1,278) against 56 on Amazon Bedrock (10 calls). An xAI reply reports 1,759 prompt tokens of which 1,152 were served from cache, i.e. a fixed prefix shared by all requests that the request itself does not contain; Bedrock-served Grok 4.7 replies show no such prefix. The three Grok 4.7 reads of short-pdt-five-families (C6) show the same +1,268. The prefix is constant, so it cannot carry a target, but its content is unknown, it is part of what the [...] What was done: evals/game states the constant prefix xAI adds to Grok 4.7 reader requests, and every assignment records the reader's host, so the two Grok 4.7 conditions can be told apart.
- **A11-F03** (minor; stated) GPT-6.2 calls were served by three hosts, their predecessors by one. OpenRouter routed GPT-6.2 Astra to Amazon Bedrock, Azure and OpenAI and GPT-6.2 Sol to Azure and OpenAI; GPT-6 Astra and GPT-6.1 Sol ran on OpenAI only. Mean grades by host differ by up to 0.4 with no consistent sign at 40-100 readings per cell. No host effect is visible; a small one cannot be excluded. What was done: evals/ratings states which hosts served the GPT-6.2 models and their predecessors, and that audit 11 found no consistent host effect.
- **A12-F10** (minor; fixed) The checkout's 'joint fit by level' shrank thin players toward 100 and fits worse. Fully free model@level players (scale 30, best of 15/20/30/45) lose to the structured model in grouped cross-validation by 0.0008 (SE 0.0002) held-out log loss; the structured model shrinks a thin player toward its own model's low rating plus the common effect instead of toward the average model. What was done: The global model replaces the checkout's joint fit by level, which evals/ratings shows fits held-out readings worse.
- **A12-F12** (minor; fixed) Combined rating sqrt(E*D) depends on the arbitrary centre. Replaced by (E+D)/2; the largest difference over all model@effort is 2.3 points (Claude Haiku 5.5 at medium), 1.3 at low. What was done: The combined rating is now the mean of the writer and reader ratings.
- **A13-F01** (minor; fixed) Eight GPT-6.2 Astra messages released as maximum effort were written with the effort setting dropped. In run frontier-r4-20261117 eight GPT-6.2 Astra writing calls planned at maximum effort were refused with a usage-policy notice (Amazon Bedrock 3, Azure 4, OpenAI 1). The harness of that day dropped the reasoning field and sent them again; they then ran with 0 to 292 reasoning tokens. The messages were released as maximum effort; their 16 readings (15 graded) were 15 of the 69 graded readings of GPT-6.2 Astra as a writer at maximum effort. With them counted that model's rating was 114.85; without them it is 114.93. What was done: The eight messages and their 16 readings are marked `counted` 0 in the released tables and are in no rating and no comparison by effort; the ratings were rebuilt without them on 1 December 2026.
- **A5-F15** (minor; fixed) Carbon was never assigned as a high-grid writer. 'Carbon had 50 scored high-effort reads and no scored writes': Carbon has 0 writer assignments in highgrid-20261117, not merely 0 scored ones. What was done: evals/cross-developer says that Gemini 4 Carbon wrote nothing in the high-effort grid.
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
