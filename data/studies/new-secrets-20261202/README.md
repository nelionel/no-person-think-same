# Test B: 24 fresh random secrets (2 December 2026)

Checks whether the writing gaps of GPT-6.2 Astra against GPT-6 Astra and GPT-6.2 Sol against GPT-6.1 Sol hold on
24 secrets (`N01`–`N24`) drawn at random (seed `20261202`) from three public sources — English Wikipedia Vital Articles
Level 3 (8 named ideas), Brysbaert–Warriner–Kuperman concreteness norms (8 abstract nouns), and English Wiktionary
proverbs (8 maxims) — rather than on the 45 benchmark secrets. Kept apart from the 45-secret rating scale.

## Design

- **Writers:** GPT-6.2 Astra, GPT-6 Astra, GPT-6.2 Sol, GPT-6.1 Sol, each at `low` and `high`, writing each of the 24
  secrets once on both word lists (`person-do-thing`, `thing-do-thing`): **384 messages**.
- **Readers:** the four fixed readers of 2 December (GPT-6.1 Terra low and high, Claude Sonnet 5.5 low, Gemini 4
  Hydrogen low): **1,536 readings** (1,536 graded; cost $23.66).
- **Request rules:** pinned hosts (`allow_fallbacks: false`, `require_parameters: true`), each model's own output cap.
- **Anchors:** AI-written (Claude Opus 5.5, 2 December 2026); both models in each pair are judged against identical anchors.

## Paired writer results (0–3 grade scale; 95% CI resampling the 24 secrets)

| Comparison | Paired graded readings | Mean A | Mean B | Diff (A − B) | 95% secrets CI | Approx. rating pts |
|---|---|---|---|---|---|---|
| GPT-6.2 Astra − GPT-6 Astra | 384 | 2.129 | 2.393 | -0.264 | -0.411 to -0.139 | -8.3 |
| GPT-6.2 Sol − GPT-6.1 Sol | 384 | 1.871 | 2.315 | -0.444 | -0.617 to -0.279 | -12.4 |

See `summary.json` for breakdowns by effort (`low`/`high`), word list, secret kind (`word`/`statement`), and
failures-as-0 sensitivity. Built by `tools/build_newsecrets_study.py`.
