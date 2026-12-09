# Audit 05: reproducing every number the first draft prints

## Summary (requested ≤700 words)

Output: `~/Desktop/universal-semantic-tunneling/audit/05-claims-reproduction/` (692 KB)
- `data/claims.csv`: 400 rows
- `data/claims_summary.json`
- `findings.json`: 20 findings and 7 clean-check records
- `scripts/`: 11 scripts
- `data/*.json`: recount outputs; `data/source_sha256.json` has 260 entries
- **REPORT.md failed:** the harness refuses report `.md` files from subagents. Its full text follows this summary; please save it as REPORT.md.

**Result.** 400 printed quantities traced. Every one of the 405 digit tokens is covered, plus number words that state counts.
- 311 reproduced
- 81 reproduced-with-note (41 of them only because they rest on external inputs)
- 8 external-unverified
- **0 mismatch, 0 untraced**
- By level: 241 rows recomputed from raw run/study folders (L2), 136 from anc/dashboard files (L1), 23 with a statistics review (L3).
- All 381 numeric rows pass an automatic comparison at printed precision. All ten deliberately broken inputs were caught.

**Abstract (line 30)**

| # | Printed | Status | Note |
|---|---|---|---|
| 1 | 28,469 assignments | reproduced (L2) | |
| 2 | 29 models | reproduced | |
| 3 | 45 targets | reproduced | |
| 4 | 36 clues | reproduced | |
| 5 | 37 of 72 intact | with note | 72 are *reads* of 36 clues; 20 of the 37 successes rest on recorded Codex judgments of statements |
| 6 | 0 of 180 erased | with note | 180 reads of 36 erased inputs |
| 7 | 130 readings | reproduced | |
| 8 | 44.6% | reproduced | |
| 9 | 15.2% expected | with note (major) | No guess fits any *other* target, so this "expectation" is only the chance (0.34) that a correct guess keeps its label in small strata |
| 10 | 23 models | with note | depends on the external NCRI inventory |
| 11 | r = .90 | with note | .9017; external inputs; 95% CI .78–.96 |
| 12 | 21 earlier releases | with note | release dates are external |
| 13 | 20.6 points | with note | 20.58; extrapolation beyond the NCRI range; 95% PI 110.3–141.7; one post-hoc test, p = .013 |
| 14 | 14 of 45 | with note | each clue is the best of 2–221 perfect-peer clues for its target |
| 15 | ρ = −.60 | reproduced | −.6002 |

**Mismatches and untraced numbers: none.** The closest calls, all reproduced-with-note:
- **Rounding-dependent.** The shipped code rounds inputs to 0.1 before computing; unrounded inputs give:
  - line 137 −19.7 → −19.77
  - line 278 −9.3 → −9.37
  - line 154 ρ −.598 → −.597
- **Monte Carlo endpoints:**
  - line 110: −4.11/+6.11 (an independent bootstrap gives −4.52/+5.88)
  - line 287: −0.116/0.054 (independently −0.121/0.058)
- **Wording or denominators:**
  - lines 30 and 74: "messages" are reads
  - line 76: "77/180 targets" are reads
  - line 110: Carbon had 0 *assigned* high-grid writes, not just 0 scored
  - line 60: 307 of the 10,569 draws were never read; 372 of the 3,070 refusals are writer-side
  - line 297: 427.708 s is the video track; anc's evidence.json says 427.758 s (container)
  - line 274: the ECI leave-developer-out range uses 26 models; on the 23-model overlap it is .669–.880
- **Inference choices:**
  - line 85: the 6.0–20.3 interval resamples targets only; adding writers gives 3.3–23.4
  - line 236: p = .017 pools the Neon draws that generated the hypothesis; the confirmatory half gives p = .040 with a CI that includes 0
  - line 220: 4.53e-25 treats repeated reads as units; at the clue level p = 2⁻¹⁹, at the target level p = 1/32

**Major findings:**
- **A5-F01:** the C3 baseline (15.2%) is an artifact of stratum sizes, not a chance rate.
- **A5-F02:** the C7 ranking with Fable 5.2 and Carbon on top holds only if each model's own failures are dropped. Fable refused 34 of 160 writes; Carbon hit the token limit on 23 writes and 17 reads. Counting failures as 0, GPT-6 Astra leads and Fable and Carbon fall to 5th and 7th.

**Could not check:**
- External values (8 external-unverified rows):
  - line 113 "50%"
  - line 134 "171" and "68.33–159.04"
  - line 274 "512 dots"
  - line 276 "22.8", "8.2–60", "18.7" and the absent GPT-6.2/Kimi horizons
  - plus the ECI/NCRI/horizon values and release dates behind 41 further rows
- Correctness of the Codex fidelity judgments and the Opus grades (out of scope).
- Leak claims.
- The primary Storm trial record (not in the checkout).
- C5, C6 and C14 were recounted from dashboard exports, not receipts.
- "E minor/144 BPM", "84-bar" and "F minor/150 BPM" are statements in the media metadata, not measurements.
- The anc `--repo` modes were not run, because they import code from the checkout.

---

## Full report (text intended for REPORT.md)

### Abstract numbers and status
See the table above. Six of the fifteen abstract numbers carry caveats that change how they should be read: #5, 6, 9, 11, 13, 14.

### Result
- **Counts.** 400 rows: 311 reproduced, 81 with note, 8 external-unverified, 0 mismatch, 0 untraced.
- **The 81 with notes, by type:**
  - external-input only: 41
  - wording/denominator: 10
  - inference unit: 12
  - selection/post-hoc: 5
  - rounding: 3
  - Monte Carlo: 2
  - refusal handling: 2
  - model judgment: 2
  - metadata statement: 3
  - protocol drift: 2
  - interpretation: 2
  - definition scope: 1
- **Per claim (reproduced / with note / external):**

| Claim | reproduced | with note | external |
|---|---|---|---|
| C1 | 9 | 2 | 0 |
| C2 | 37 | 6 | 0 |
| C3 | 18 | 2 | 0 |
| C4 | 18 | 2 | 0 |
| C5 | 10 | 2 | 0 |
| C6 | 12 | 0 | 0 |
| C7 | 31 | 4 | 0 |
| C8 | 0 | 25 | 6 |
| C9 | 7 | 27 | 2 |
| C10 | 16 | 0 | 0 |
| C11 | 36 | 3 | 0 |
| C12 | 6 | 0 | 0 |
| C13 | 14 | 0 | 0 |
| C14 | 41 | 2 | 0 |
| C15 | 21 | 4 | 0 |
| other | 35 | 2 | 0 |

- **Overall:** the arithmetic is sound throughout. The problems are about what the numbers mean, not whether they compute.

### Evidence

**Level 1 [Verified].** I copied anc/ (without `__pycache__`) and figures/, then ran the README order with `python3 -B` (Python 3.13.5, numpy 2.3.5, scipy 1.16.3, matplotlib 3.10.3, Pillow 12.1.0). All ten scripts exit 0.
- lexical_control: 37/72; Δ = .51389; leave-one-target-out .45–.6167; p = 4.5288e-25.
- target_alignment: 130/28/58/19.7353; reader-only 155/71/21.12.
- ratings.py: output JSON-identical to the shipped rating-sensitivity.json.
- reader_case: passes.
- release_checks:
  - roster residuals −15.88, −18.05, −5.62
  - xhigh leave-one-out −9.32 to −4.01
  - sequential −19.72 and −21.04
- indices, kimi_depth, check_results: pass.
- astra_requests: 1,584 calls, 23 estimates, 13 clues, 13,341 games.
- figures.py: all 13 PDFs and the PNG are byte-identical to docs/preprint/figures.
- **Manuscript vs JSON:** everything matches except the film duration (A5-F16).
- **Values with no generating script in anc (A5-F18):** the judge counts, the H1–H3 string results, the effort ladder, the 27-model effort gains, the media counts, and the S6 "48 words". The second film implementation's 17 sections and the S6 "medium" effort appear in no anc file at all.
- **Negative controls (`data/negative_controls.json`, 10/10 detected).**
  - Each perturbation was caught by its anc script (AssertionError):
    - one faithful flag flipped
    - one matcher acceptance removed
    - 20 Fable scores set to 0
    - played count +1
    - one Kimi grade changed
    - one NCRI value +5
    - one Astra call dropped
  - Changing one printed value aborts build_claims.
  - One corrupted calibration guess gives 1 matcher disagreement and observed = 57.
  - A penalty of 20 instead of 30 moves the refit 2.43 points from the archive (vs 0.052).
  - Also: `recount_erasure.py --break-one` gives intact 36/72 and 1 dashboard disagreement; `recount_kimi.py --break-tiebreak` changes 17 of 45 selections.

**Level 2 [Verified]**

**C1/C13** (`recount_archive.py`)
- Membership: the 46 runs listed in site/review/data.json, cross-checked with the manifests of the three derived folders (18 runs inside them, 28 standalone).
- Counts come from each run's own games.csv. The pilot was filtered per the combined-all manifest (575 → 383).
- Totals: 28,469 assignments; 24,928 graded.
- Refusals 3,070 = 2,698 reader + 372 writer.
- Token-limit 469 = 319 reader + 150 writer; 2 unreadable.
- 10,569 writer draws, of which 307 pilot draws were never read.
- 29 models, 45 targets; 0 duplicate decoder response IDs.
- Grading: 8,989 exact matches and 15,939 evaluator grades (all claude-opus-5.5@high).
  - Repeated identical judge prompts: 1,212 groups covering 5,794 judgments.
  - Groups with differing grades: 94 (694 judgments); maximum spread 0.5.
- Strings: H1 1 of 530 (617 assignments); H2 156 of 557; H3 55 of 990, 23 byte-exact.
- The judge template exposes only `{kind_note}`, `{secret}`, `{anchors}` and `{guess}`.
- 11 run folders are outside the archive, including plato-points and plato-grok (the source of the S6 trial).

**C2** (`recount_erasure.py`): plan from noise-jobs.json, guesses from the raw receipts. Fidelity was recomputed: strings byte-exact; statements by exact match, otherwise the recorded blinded judgment.
- 252 endpoints: all answered, Carbon at high on google-ai-studio/flex, finish = stop.
  - 252 unique response IDs and 252 unique seeds; prompt hashes agree.
  - 36 of 36 erased cells use a single input.
- Results: 37/72 intact, 0/180 erased; Δ = 51.39; leave-one-target-out 45.0–61.67; p = 4.5288e-25.
- By masking level:

| Level | 10% | 20% | 30% | 40% | 50% | 60% | 70% | 80% | 90% | 100% |
|---|---|---|---|---|---|---|---|---|---|---|
| Recovered (of 180) | 77 | 75 | 55 | 52 | 43 | 38 | 20 | 1 | 0 | 0 |

- Per target: D3, F1 and F2 each 10/12; H1 0/12, H2 4/12, H3 3/12.
- All 1,872 reads agree with the dashboard.
- Intact successes: 20 of the 37 come from recorded judgments, 10 from exact matches, 7 byte-exact.

**C3/C4** (`recount_calibration.py`): the matcher was re-implemented and agrees with the recorded method on all 158 rows.
- Design: 23 writers × 12 targets × 3 vocabularies, all low effort; 828 clues read twice each.
- Results by vocabulary:

| Vocabulary | Full credit / assigned | Scored | Cross-developer |
|---|---|---|---|
| ordinary 33 | 190/552 | 481 | 123/360 |
| 20-word subset | 119/552 | 433 | 86/380 |
| bear v0 | 32/552 | 287 | — |

- Bear v0 lost 144 assignments to writer refusals.
- Difference 12.862 points; interval 5.98–20.29.
- C3:
  - 158 eligible → 130 retained in 28 strata, from 20 readers
  - observed 58; expected 19.7353
  - reader-only: 155, 45.81% vs 13.63%
  - cross-target matches: 0
  - permutation p < 5e-5 (max simulated 35)
- Cleopatra item: 4/38 (46 assigned); 519 words, 93 struck; Astra and Argon both 3.

**C7** (`refit_ratings.py`): my own Newton–Raphson fit of the stated model (penalties 30/30/100), on the raw lowgrid and highgrid games.csv. Max |difference| from the archive's ratings.csv: 0.052 (low grid), 0.047 (high grid).
- Grids: low 4,685/5,319 (2,404 clues); high 3,962/4,652.
- Printed ratings reproduced:

| Model | Writer | Reader | Composite |
|---|---|---|---|
| Fable 5.2 | | | 122.10 |
| Carbon | | | 121.27 |
| GPT-6 Astra | 123.03 | 116.64 | 119.79 |
| GPT-6.2 Astra | 110.65 | 115.87 | 113.23 |

- Fable minus Carbon: 0.828.
- High grid: 117.22 and 110.94. Kimi: 99.88 (low) and 102.85 (high).
- Mean role ratings are exactly 100.
- Carbon in the high grid: 50 scored reads, 0 assigned writes.
- Kimi refit: 26 matched clues (63 games), 353 Kimi games, 4,271 games retained.
- Joint fit (13,341 games):
  - GPT-6.2 Astra 105.39; Carbon 116.03
  - max writer 118.64 → 124.73 (15 readings reclassified, 24 verified)
  - all 23 release-check y-values match to 0.1
  - effort gains 11.07 / 8.68 over 27 models

**C11** (`recount_kimi.py`)
- All 45 receipts pass every check:
  - effort none, cap 8192, Alibaba only, no fallbacks
  - zero reasoning tokens both in usage and in the raw response
  - no reasoning text; the guess is the first key
  - one decoder receipt per target
- Grades: 14 full, 23 partial, 8 zero; mean 1.5778.
- Peer means: 44 at 3.0 and 1 at 2.5.
- Selection re-derived independently: same clue for 45 of 45 targets.
  - 44 of 45 targets had at least one perfect-peer clue (2–221 per target; 7,315 eligible clues).
- Historical reads with an identical prompt (all run folders scanned):

| Target | Effort | Provider / cap | Historical grade | No-CoT grade |
|---|---|---|---|---|
| C2 | low | Modal / 8k | 3 | 2 |
| E5 | low | PrimaLabs / 8k | 2.5 | 2.5 |
| D1 | max | InferenceNet / 64k | 3 | 0.5 |
| H2 | max | InferenceNet / 64k | 3 | 0 |

- Correlations:
  - low grid: r −.6342; ρ −.5966 (−.5981 with rounded inputs)
  - high grid: ρ −.5702
  - within family: r −.6777
  - with Kimi excluded: r −.6391, ρ −.6002

**Other [Verified]**
- Astra: 1,584 unique IDs also found in the raw ledger.
- Effort ladder (raw run): 1.424 / 1.513 / 1.607 / 1.567; 20/112 token-limit; 5 refused; 87 pairs, +0.0747; per assignment −0.0402; cap 64000 on all 448 decodes.
- Frontier probe: 6 same-model, different-effort assignments.
- Decimal study (external folder): 1/50 and 0/50.
- Media folder:
  - word counts 13,110 / 72,615 / 88,660
  - distinct words 32 / 33 / 33
  - durations 131.8935 s, 160.0 s, stems 133.80 s
  - source video track 427.708 s (container 427.758 s)
  - render plan: 17 sections, 347 shots, 427 s; section starts 19 / 57 / 350
- S6: Fable 5.2 at medium, 614 words.
  - Grades: Astra 3, Argon 3, Grok 2, each read at three efforts (9 reads).
  - The figure excerpt is a prefix of the clue: 48 game words (46 whitespace tokens).
- Plato: Carbon 3.0 at 50 words and 2.5 at 25; Astra and Fable 3/3 at 50 and 1.5/1.5 at 25.
- C5: 12/5/4/2 of 19. C6: 5/5, 3/5, 3/5. Storm: 6,996 / 10,659 / 7. Neon: 29 vs 18 of 100, −11 [−20.2, −0.7], p = .0169. Carbon masking series, humanity 0/50 at 0.71.

**Level 3 [Verified computations; Inferred judgments]**
- **4.53e-25:** arithmetic and method are correct for the stated sharp null. The units are repeated reads.
  - Clue level: 19 of 36 clues had any intact success (p = 1.9e-6).
  - Target level: 5 of 6 favour intact (p = .031).
- **C3:** correct, but a weak null. The expectation equals 0.34 × 58, because there are no cross-target matches.
- **C4:** resamples targets only. Two-way: 3.3–23.4; writers only: 7.4–18.5.
- **C7:** the interval conditions on the readers and targets; the second decimal is Monte Carlo noise.
- **C8:**
  - No intervals printed: NCRI [.78, .96]; ECI [.47, .88]; partial correlation .765 [.51, .90]; horizon (n = 10) [.29, .95].
  - Williams' t = 2.69 (p = .014), valid only if models were independent; 18 of the 23 come from two developers.
- **C9:**
  - GPT-6.2 lies outside the 95% prediction interval: t = −2.74, p = .013. That is one test after a post-hoc cutoff.
  - Carbon's interval (99.2–128.6) contains 116.0.
  - "Largest residual" is a post-hoc observation over 13 releases.
- **C11:** permutation p < 5e-5, conditional on the selection of clues.
- **C14:** MOVER (Tang) and exact stratified test re-implemented. Confirmatory half: −14, p = .040, CI −26.9 to +1.0. Grade-3 outcome: p = .053.
- **Ladder:** only 8 bootstrap blocks.
- **Clopper–Pearson:** the stored intervals are exact CP in 20 of 20 cells.
- **Multiplicity:** no adjustments anywhere, but only two p-values are printed.
- **Post-hoc or selected analyses:**
  - the primary contrast
  - the label reassignment (proposed by Codex)
  - the November cutoff and release analyses
  - the Kimi sensitivity checks
  - the Neon comparison (motivated by its first draws)
  - the selected targets and cases

**External inputs [Read by the original drafter; not re-verified]**
- ECI: epoch.ai/data/eci_scores.csv, retrieved 2026-11-18.
- NCRI: nocot-bench scores_all.csv at commit b5caf23, as of 2026-11-24.
  - Carbon 150.1: DeepMind system card, p. 43.
  - GPT-6.2 Astra 171: UK AISI section of OpenAI's system card.
  - Opus 5.5 (512 filler dots): excluded.
- Horizons: Anthropic system card pp. 180/183; Redwood no_cot_math_public; LessWrong posts on GPT-6.1 Sol and GPT-6 Astra (22.8 min, CI 8.2–60, point fit 18.7); arXiv 2606.07157v4; OpenAI GPT-5.6 UK AISI page.
- Release dates: epoch_dates_sha256.

**Hard-coded figure text (A5-F19):** "37 / 72", "0 / 180", "6,996 words", "1 / 3", "159.04" and "171". All currently match the data.

### Data
- `data/claims.csv`
- `data/claims_summary.json`
- `data/recount_*.json`, `data/refit_ratings.json`, `data/secondary_checks.json`, `data/stats_checks.json`
- `data/numbers_raw.csv`
- `data/negative_controls.json`
- `data/source_sha256.json`
- Series worth plotting:
  - erasure recovery by masking level (`recount_erasure.json` by_level)
  - Kimi grade vs question Elo (`recount_kimi.json` rows plus `refit_ratings.json` question_elo)
  - scored-only vs failures-as-0 low-grid ranking (`refit_ratings.json`)

### Choices
- **Counting rule:** digit tokens plus count words; model names excluded; a fraction or interval is one row.
- **Archive membership:** taken from the dashboard's list and cross-checked with the manifests.
- **No checkout code executed:** matcher, fidelity lookup, rating model and selection rule re-implemented.
- **Failures-as-0 sensitivity:** blunt (every non-scored outcome counts against both roles); the archive's own columns are shown beside it.
- **Status policy:** values that reproduce only from rounded inputs are marked with-note, not mismatch, because the shipped code does produce them.
- **REPORT.md:** delivered as this text because the harness blocks the file.

### Failed or skipped
- **REPORT.md write: failed** (harness policy).
- My first archive recount used the wrong filter (28,508 games); fixed, and kept as the broken-input record.
- The first erasure and calibration negative controls did not bite; I re-targeted both.
- The first joint refit doubled the effort suffixes; fixed with an assertion.
- Skipped: the `--repo` re-extraction modes and extract.py; the receipt-level recount of C5, C6 and C14; the S1–S5 media.

### Surprises
- Byte-identical regeneration, yet two interpretive majors.
- Zero cross-target matches in C3.
- The top two models are the two with the most own failures.
- The manuscript and its supplement disagree on the film length.
- The S6 trial comes from outside the archive.

### Not checked
- The external values.
- The Codex and Opus judgments.
- Leak claims.
- Whether the target–length grid and mask schedule were fixed before collection (no timestamp audit).
- The Storm primary record.
- The receipts behind C5, C6 and C14.

**Rerun:** `python3 -B scripts/<name> --repo ~/UniversalSemanticTunneling` in this order: extract_numbers, recount_archive, recount_calibration, recount_erasure, refit_ratings (`--draws 1000`), recount_kimi, secondary_checks, stats_checks, build_claims, negative_controls, collect_hashes. Total under a minute. A full rerun reproduced claims.csv byte for byte.
