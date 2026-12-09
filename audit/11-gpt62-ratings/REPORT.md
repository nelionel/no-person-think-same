# Are the GPT-6.2 Astra and GPT-6.2 Sol ratings accurate?

Raised by the owner on 2026-11-30: "their ELOs seem much smaller than expected. importance sampling may
have messed things up." Checked the same day by the orchestrating session (Claude Fable 5.2).
Everything below is reproduced by `scripts/check_gpt62.py`; its output is `data/gpt62_checks.json`.

## Answer

The ratings are computed correctly from what was recorded, and no importance sampling is involved. But they
are low for reasons that make them a poor measure of what these two models can do, and in the high-effort
grid an uneven design accounts for about half of the gap to GPT-6 Astra.

| | GPT-6 Astra | GPT-6.2 Astra | GPT-6.1 Sol | GPT-6.2 Sol |
|---|---|---|---|---|
| Low grid: writer / reader / combined | 123.0 / 116.6 / 119.8 | 110.7 / 115.9 / 113.2 | 119.9 / 113.1 / 116.4 | 100.5 / 106.8 / 103.6 |
| High grid: writer / reader / combined | 116.1 / 118.4 / 117.2 | 107.2 / 114.8 / 110.9 | 119.7 / 114.8 / 117.2 | 104.1 / 115.3 / 109.5 |

## The five checks

1. **The fit.** An independent re-implementation of the rating model (`tools/ratings.py`), run on the flat
   export, reproduces all four models' ratings on both grids. `[Verified]`

2. **The sampling.** In the low grid every one of the four models wrote all 90 problems (45 targets x 2
   vocabularies) with an identical family mix, and readers were dealt by lot from a ring
   (`tools/make_joiners_plan.py` in the archive). There is no weighting anywhere in the planning or fitting
   code (searched the archive's docs, tools and harness for importance / weight / oversample / enrich: no
   hits). The gap is already in the raw scores: readers gave GPT-6.2 Astra's low-effort messages a mean grade
   of 1.84 against 2.24 for GPT-6 Astra's, on the same 90 problems. `[Verified]`

3. **The high grid is uneven.** Twelve models wrote only 24 to 60 of its 90 problems (the dearest writers
   were not completed); the two GPT-6.2 models wrote all 90. GPT-6 Astra wrote 60. Refitting the high grid on
   those 60 problems only, the combined gap between GPT-6 Astra and GPT-6.2 Astra falls from 6.3 to 3.1 points
   and the reader gap from +3.5 to -1.0. The rating model assumes a model's skill is the same on every
   problem; where that fails, unequal coverage moves ratings. For the Sol pair both models wrote all 90, and
   nothing changes. `[Verified]`

4. **The requests.** In the seven runs that put the GPT-6.2 models into the two grids, every one of their
   1,033 settled calls carried the planned `reasoning.effort`, and none had a field dropped on retry (the fault
   that affected eight max-effort requests elsewhere; see issue on the Astra effort fallback). `[Verified]`
   Two things do differ from their predecessors:
   - **Reasoning.** At requested "low", 87 of 90 GPT-6.2 Astra writer calls and 88 of 90 GPT-6.2 Sol writer
     calls report zero reasoning tokens (GPT-6 Astra: 6 of 90; GPT-6.1 Sol: 4 of 90). On OpenAI's own route the
     share is 24 of 24.
   - **Hosts.** GPT-6.2 calls were served by OpenAI, Azure and Amazon Bedrock; their predecessors by OpenAI
     alone. Mean grades by host differ by up to 0.4 in either direction with 40 to 100 readings per cell and
     no consistent sign, so we see no host effect, and cannot exclude a small one. `[GAP: host effect not
     resolved at this sample size]`

5. **Message length.** The GPT-6.2 models write far shorter messages although the prompt says "longer
   explanations are better": 211 words against 660 at high effort for the Astra pair. Adding log message
   length to the rating model (5.7 points per e-fold of words) cuts the Astra writer gap at high from 8.9 to
   2.4 points and the Sol gap from 15.7 to 9.3. At low the adjustment does little (12.4 to 10.7). Length is
   the writer's own choice, so this describes the gap and does not excuse it. GPT-6.2 Sol also uses off-list
   words in 91% of its low-effort messages (6.4% of its words are struck). The struck tokens are ordinary
   English ("you", "what", "can", "how"), not a cleaning fault: none contains a non-ASCII character. `[Verified]`

As **readers** the GPT-6.2 models match their predecessors: low grid mean grade 1.98 against 1.99 for the
Astra pair; high grid on common problems, reader rating 118.6 against 117.6.

## What follows

- A rating at a requested effort is a statement about that API setting, not a capability ranking. The paper
  no longer leads with any comparison of the GPT-6.2 ratings to external indices.
- Comparisons between models in the high grid should be made on common problems, or reported with the
  coverage of each model.

## Not checked

- Whether "low" maps to a different internal setting for GPT-6.2 than for GPT-6 (only the provider knows).
- A matched-compute comparison (same reasoning-token budget) was never run.
- Whether the uneven high-grid coverage moves other models' ratings; only the two pairs above were refitted.
