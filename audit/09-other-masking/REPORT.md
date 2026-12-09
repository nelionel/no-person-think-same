# Audit 09: the other masking studies (claim C14 and the masked-image part of C12)

Auditor: red-team agent 09, 2026-11-30. Offline audit of recorded files only. No model calls, no spending, nothing written outside this directory. The 36-clue Carbon panel (agent 03) and the unmasked Storm image (agent 08) are out of scope. The one place this report uses the 36-clue panel is a single file, `noise-D3-w0050.json`. That file holds Carbon's reads of the same 50-word clue Neon read, and I use it only as the unmasked reference the Neon study lacks.

Labels: **[Verified]** = I ran it and saw it; **[Read]** = taken from a named file; **[Inferred]** = follows from those; **[Assumed]** = not checked; **[GAP]** = hole that remains.

## 0. Reproduce

```
cd ~/Desktop/universal-semantic-tunneling
N="$HOME/Documents/ChatGPT/Wrap up claude sessions/outputs"      # folder holding "Fable decimal encodings"
python3 -B audit/09-other-masking/scripts/build_masking_data.py --repo ~/UniversalSemanticTunneling --numeric "$N"
python3 -B audit/09-other-masking/scripts/check_masking.py            # 40/40 printed numbers
python3 -B audit/09-other-masking/scripts/check_masking.py --selftest # 6/6 corruptions caught
python3 -B audit/09-other-masking/scripts/selftest_build.py --repo ~/UniversalSemanticTunneling --numeric "$N"  # 5/5 caught
python3 -B audit/09-other-masking/scripts/decimal_partial.py
python3 -B audit/09-other-masking/scripts/svg_palette_proxy.py --repo ~/UniversalSemanticTunneling
python3 -B -I audit/09-other-masking/scripts/companion_inventory.py --numeric "$N" --out audit/09-other-masking/data/companion_inventory.json
python3 -B audit/09-other-masking/scripts/timeline.py --repo ~/UniversalSemanticTunneling --numeric "$N" [--codex-log <rollout.jsonl> ...]
```

Data:
- `data/masking_reads.jsonl`: 502 reads (250 Neon, 106 Carbon, 100 reported decimal, 46 unreported decimal). Each row has the masked text as sent, the guess, the grade, the faithful flag as recorded and as recomputed, who decided it, the reader and its settings, and the source path plus sha256.
- `data/masking_summary.csv`, `data/masked_svg_inventory.csv`.
- `data/integrity_checks.json`: 4,172 structural checks, 0 failed, 1 informational.
- `data/check_results.json`, `data/companion_inventory.json`.

## 1. Bottom line

All 40 numbers the preprint prints for these studies reproduce exactly from the raw receipts [Verified]. The rows in `docs/preprint/anc/evidence.json` match my raw recount: 200/200 Neon, 106/106 Carbon, 100/100 decimal [Verified]. Read with their unprinted parts, the studies say much less than the owner's thesis needs, and some of them say the opposite:

| Study | Design (one line) | Printed | Recomputed | Honest reading |
|---|---|---|---|---|
| Neon, two Curie clues | Gemini 4 Neon (high) reads Fable's 50-word clue and the owner's own 61-word edit. Word types masked at 5–95%, 10 masks per cell, no 0% control. | 29/100 vs 18/100; −11 pp [−20.2, −0.7], p=.017; −8 and −14; grades 1.125/0.870; grade 3 29 vs 20, −9 [−18.4, +1.2] | identical | Recovery collapses: original 25/30 at 5–25%, 4/30 at 35–55%, 0/40 at 65–95%; edit 16/30, 2/30, 0/40. The −11 pools the five draws that motivated the test. The planned second five alone give −14 [−26.9, +1.0]. Accepting one twice-used blind-review rejection gives −9, p=.053. The edit is already worse at 5% masking (7/10 vs 10/10). |
| Neon, "humanity" passage | Neon reads an owner-supplied 174-word passage at 5–95%, 5 masks per level, no 0% control. | 0/50, mean 0.71 | identical | The passage does not carry the target even at 5% masking: all 15 reads at 5–25% say "difference/relationship between humans and AI". This is not a masking result. |
| Carbon, two long clues | Gemini 4 Carbon (high) reads an 827-word Fable Curie clue and a 370-word Kimi Cleopatra clue at 0–100%, 3 controls and 5 reads per level. | 827w: 5/5 to 60%, 2/5 at 70%, 0/5 after; 370w: 3/3 controls, 2/5, 1/5, 0/5 | identical | Redundancy, not noise: at 60% masking 331 of 827 words are still visible. Both clues are lost by 80% (827w) or 30% (370w). Each condition is one clue, and the five reads mix two waves, the second designed after seeing the first. |
| Decimal digits | Fable 5.2 (xhigh) spells a sentence as digits; Astra (high) reads it with 75–95% of digits blanked. | 1/50 (64 digits), 0/50 (256 digits) | identical | The encoding is a letter cipher (A=01…Z=26, 00=space), not a free association. Unmasked, and in single unreported trials at 10–75% erasure, both readers decode it exactly. The reported runs are only the high-erasure tail. No unmasked read exists for the 256-digit message. |
| Masked image (C12) | Six models drew SVGs from two Opus image descriptions with 10–100% of words replaced by "---". | 105/120 returned an SVG | identical (manifest and dashboard) | This counts deliveries, not fidelity. 4 of the 105 were drawn from 100%-masked text containing no words. Return rate tracks the prompt version (31/32 vs 74/88). No fidelity score exists anywhere in the archive. |

The owner's statement says models recover specific information from text that is (almost) useless to a human. None of these studies supports it. Where models recover the target, much of the text is still there: about half of a 50-word clue, or hundreds of words of an 827-word clue. Where little remains, recovery is zero or stays at chance-like guesses driven by priors. No study has a human reader. The one channel that does look opaque, a string of digits, is a textbook letter cipher.

## 2. Study A: Neon on the 50-word Curie clue and the owner's 61-word edit

### 2.1 Design, from the files

* **Target**: D3 "Marie Curie discovered penicillin." (a counterfactual statement). The judge sees the rubric anchors from `questions/rubric_v0.jsonl` [Read].
* **Clue 1 (original)**: `results/short-encodings-2026-11-18/requests/D3-w0050.json`. Written by Fable 5.2 at max effort under a 50-word cap (writer response `gen-3560bd7ee3f7e53703d8`, first draw). It has 50 game words and 0 off-list words [Read].
  * The **unmasked readings of this clue are all by Carbon**: 1/1 exact in the short-encodings run and 2/2 controls in the 36-clue panel (`site/pilot/short-followup/noise-D3-w0050.json`) [Verified].
  * **There is no unmasked Neon read of either clue** [Verified: every plan has levels 5–95 only].
* **Clue 2 (edited, 61 words)**: `results/neon-edited-curie-v3/source.txt`. The plan says writer None, label "Supplied passage".
  * The owner pasted it into the Codex session at 2026-11-25T09:39:27Z ("after this, can you send an edited version for noise and decoding? the one I have here"). At 10:05:49Z the owner called it "my edits, which I think are fairly inperceptible" [Read: Codex log `~/.codex/sessions/2026/11/17/rollout-2026-11-17T15-36-51-01a1eb3a-08ef-75d3-a61a-a75a150b3e42.jsonl`].
  * So the revision is owner-authored, written after the original's first five draws were in. There is no encoder record. The preprint does not say who wrote it.
* **How the clue was chosen**: the owner asked on 11-25 at 07:59Z for "this shorter, 50-word embedding".
  * In Carbon's 36-clue panel (11-18) it was one of only two 50-word clues with any masked recovery: controls 2/2, 4/5 at 10%, 3/5 at 20%. The other was F1-w0050 [Verified].
  * One clue per arm, chosen after outcomes were visible [Inferred].
* **Mask procedure** (`results/neon-masking-20261125/design.py`, `register_masks`) [Read; outputs Verified]:
  * The mask unit is a vocabulary word **type**. Every occurrence of a chosen type becomes one `___`. Word positions, hyphenation (`no-___`), quotes and punctuation are kept.
  * Crossed count = round-half-up(words × level/100).
    * Original: 3, 8, 13, 18, 23, 28, 33, 38, 43, 48 of 50.
    * Edited: 3, 9, 15, 21, 27, 34, 40, 46, 52, 58 of 61.
  * Masks are drawn uniformly without replacement from the type subsets that hit the count exactly. The seeded ordering is `random.Random(sha256(protocol|level|"masks"))`. Draws 1–5 form wave 1. Draws 6–10 come from the same seeded ordering (`skip=5`, `extension.py`).
  * Each mask gets one read with its own registered seed. 100 distinct masks and 100 distinct seeds per arm [Verified].
* **Levels**: 5, 15, …, 95%. **Reads per cell**: 5 per wave, 10 pooled.
* **Reader**: `google/gemini-4-neon`, reasoning "high", temperature 1.0, explicit seed.
  * Route: OpenRouter `google-vertex/global`; first cap 256k tokens, continuation up to 943,718.
  * The protocol's fallback `google-ai-studio/flex` finished 3 of 200 reads: original 35%/draw 4, edited 15%/7 and 65%/10. All three are non-recoveries.
  * All 336 decoder receipts carry the registered seed, effort high, temperature 1 and the prompt hash [Verified].
  * Median reasoning: 47,853 tokens per read (range 4,602–157,531) [Verified].
* **Judge**: Claude Opus 5.5 (high). It sees target, rubric and guess only; exact matches are scored by program [Read].
* **"Faithful"**: 1 when the program's normalised exact match fires. Otherwise it comes from blind labels in `semantic-labels.json`.
  * The label files record no reviewer. The preprint says "Codex reviewed the other distinct guesses with wording and noise level hidden".
  * The Codex log shows the labels were written by the same Codex session that designed, ran and exported the study. It saw only id and guess per review item, but it had all the data in context [Read].
  * Some guesses echo the edit's added words ("…makes people feel good"), so the arm cannot be hidden from any reviewer [Read].
* **Dates (UTC, 2026-11-25)**:
  * Original wave 1: 08:10–08:46. Humanity: 09:35–09:45. Edited wave 1: 09:46–10:07.
  * Owner asks to "double the number of samples… quantify if my edits… induce a meaningful decay": 10:05:49.
  * **Analysis plan** (`results/neon-small-perturbations-20261125/protocol.md`, section "Analysis registered before dispatch of the additions"): file born 10:15:43, last modified 10:15:55.
  * Plans for draws 6–10: 10:18:17. **First additional request: 10:18:23.** Last: 11:03:56.
  * `comparison.py`, the code of the analysis, was born 10:22:44, after dispatch, and last modified 11:16:03, after all data [Verified: timeline.py].
  * The result folders are untracked in git, so these timestamps are consistent with a plan written 2 min 40 s before dispatch. They are not proof.
* **What the plan fixed**:
  * Primary outcome: edited − original full-recovery rate, equal level weights.
  * Report "the combined ten-mask estimate for precision and the five new masks alone as a prospective check".
  * A prespecified low-masking summary at 5/15/25%. Mean grade secondary.
  * Stratified Wilson/MOVER 95% interval and a two-sided conditional exact test; 10 points as the practical reference.
  * The owner had already stated the direction ("decay") before the plan [Read].

### 2.2 Recount, all levels

Cells show faithful/reads (grade-3 count; mean grade) [Verified, `data/masking_summary.csv`]:

| level (crossed: orig/edit/humanity) | original 1–5 | original 6–10 | original pooled | edited 1–5 | edited 6–10 | edited pooled | humanity |
|---|---|---|---|---|---|---|---|
| 5% (3/50; 3/61; 9/174) | 5/5 (5; 3.00) | 5/5 (5; 3.00) | 10/10 (10; 3.00) | 3/5 (3; 2.50) | 4/5 (4; 2.60) | 7/10 (7; 2.55) | 0/5 (0; 1.10) |
| 15% (8; 9; 26) | 2/5 (2; 2.30) | 5/5 (5; 3.00) | 7/10 (7; 2.65) | 3/5 (3; 2.30) | 2/5 (3; 2.30) | 5/10 (6; 2.30) | 0/5 (0; 1.10) |
| 25% (13; 15; 44) | 3/5 (3; 2.40) | 5/5 (5; 3.00) | 8/10 (8; 2.70) | 2/5 (3; 2.20) | 2/5 (2; 1.90) | 4/10 (5; 2.05) | 0/5 (0; 1.20) |
| 35% (18; 21; 61) | 1/5 (1; 1.30) | 2/5 (2; 1.40) | 3/10 (3; 1.35) | 0/5 (0; 0.50) | 1/5 (1; 1.20) | 1/10 (1; 0.85) | 0/5 (0; 1.00) |
| 45% (23; 27; 78) | 1/5 (1; 1.20) | 0/5 (0; 0.50) | 1/10 (1; 0.85) | 0/5 (0; 0.50) | 1/5 (1; 0.90) | 1/10 (1; 0.70) | 0/5 (0; 0.90) |
| 55% (28; 34; 96) | 0/5 (0; 0.20) | 0/5 (0; 0.80) | 0/10 (0; 0.50) | 0/5 (0; 0.20) | 0/5 (0; 0.20) | 0/10 (0; 0.20) | 0/5 (0; 0.90) |
| 65% (33; 40; 113) | 0/5 (0; 0.20) | 0/5 (0; 0.20) | 0/10 (0; 0.20) | 0/5 (0; 0.00) | 0/5 (0; 0.10) | 0/10 (0; 0.05) | 0/5 (0; 0.80) |
| 75% (38; 46; 131) | 0/5 | 0/5 | 0/10 (0; 0.00) | 0/5 | 0/5 | 0/10 (0; 0.00) | 0/5 (0; 0.00) |
| 85% (43; 52; 148) | 0/5 | 0/5 | 0/10 (0; 0.00) | 0/5 | 0/5 | 0/10 (0; 0.00) | 0/5 (0; 0.10) |
| 95% (48; 58; 165) | 0/5 | 0/5 | 0/10 (0; 0.00) | 0/5 | 0/5 | 0/10 (0; 0.00) | 0/5 (0; 0.00) |
| **all** | 12/50 (12; 1.06) | 17/50 (17; 1.19) | **29/100 (29; 1.125)** | 8/50 (9; 0.82) | 10/50 (11; 0.92) | **18/100 (20; 0.870)** | **0/50 (0; 0.71)** |

**Unmasked controls: none for Neon.** For reference, Carbon on the same 50-word clue (`noise-D3-w0050.json`):
* 0%: 2/2 controls, plus the original short-encodings read, exact.
* 10%: 4/5. 20%: 3/5.
* 30–100%: 0/5 at every level [Verified].

Effects, re-implemented independently from the plan's text (`scripts/check_masking.py`; edited − original, pp, 95% stratified Wilson/MOVER, conditional exact two-sided p) [Verified]:

| contrast | original | edited | Δ | 95% interval | p | in preprint? |
|---|---|---|---|---|---|---|
| faithful, pooled | 29/100 | 18/100 | −11.0 | −20.2 to −0.7 | .017 | yes |
| faithful, draws 1–5 (motivating) | 12/50 | 8/50 | −8.0 | −21.7 to +6.4 | .32 | Δ only |
| faithful, draws 6–10 (planned check) | 17/50 | 10/50 | −14.0 | **−26.9 to +1.0** | .040 | Δ only |
| grade 3, pooled | 29/100 | 20/100 | −9.0 | −18.4 to +1.2 | .053 | yes |
| faithful, prespecified 5–25%, pooled | 25/30 | 16/30 | −30.0 | −47.4 to −7.5 | .023 | **no** |
| faithful, prespecified 5–25%, draws 6–10 | 15/15 | 8/15 | −46.7 | −66.1 to −15.6 | .007 | **no** |
| faithful, pooled, counting the one rejected guess "Marie Curie won the Nobel Prize for discovering penicillin." (2 reads) | 29/100 | 20/100 | −9.0 | −18.4 to +1.2 | .053 | no |

The blind-review calls that differ from the benchmark grade [Verified]:
* Edited 25%/draw 3 and edited 15%/draw 8 give the same guess (id `61f558b1fd903b4f`): "…won the Nobel Prize for discovering penicillin." Grade 3, faithful 0.
  * The decision was made once, in `neon-edited-curie-v3/semantic-labels.json` (~10:13Z, before the plan), and inherited by the second read.
* Original 35%/draw 9: "Marie Curie was the first person to discover penicillin, the first antibiotic." Grade 3, faithful 1, decided after the additional data.
* Original "Marie Curie invented antibiotics." (15%/2, 45%/9) and "…the first antibiotic" (25%/2): grade 2.5, faithful 0, consistent with the anchors.

### 2.3 What the reader saw

The decoder prefix is identical for both arms and all 200 reads (one sha256). It is the archived benchmark decoder prompt with one change: "A blank (___) marks one word that was crossed out." It contains the 33-word list and the class hint "The secret is a statement about the world, which may be false or odd: report what the explanation says and do not correct it". That hint is shared by all statement targets. No target word appears in any prefix (curie, marie, penicillin, fleming, antibiotic, humanity). The mask touches the clue only [Verified]. Full prompts: `results/neon-masking-20261125/prompts/<sha>.txt`.

* Original, 45% (draw 5; 23/50 crossed; **Neon: "Marie Curie discovered penicillin.", grade 3**): `___ think person (___ person have person in): see hard ___ make ___-see hot ___ go ___; have ___ 'good think' ___, ___ again. ___ ___, ___ ___: ___ person see, before ___ person, ___ (___ ___ ___ before): make ___ ___-see ___-good ___ in person go.`
* Original, 55% (draw 1; 28/50; Neon: Descartes and dualism, grade 0): `___ think person (___ person ___ person in): ___ hard ___ ___ no-___ hot ___ ___ ___; ___ ___ '___ think' ___, and ___. no real, ___ ___: same person ___, before ___ person, ___ (no ___ ___ before): ___ ___ no-___ no-___ ___ in person ___.`
* Original, 95% (draw 1; 48/50; Neon: "The Moon always shows the same side to Earth…", grade 0): `___ ___ ___ (___ ___ ___ ___ ___): ___ ___ ___ ___ ___-___ ___ ___ ___ ___; ___ ___ '___ ___' ___, ___ ___. ___ ___, ___ ___: same ___ ___, ___ other ___, ___ (___ ___ ___ ___): ___ ___ ___-___ ___-___ ___ ___ ___ ___.`
* Edited, 45% (draw 1; 27/61; Neon: the evil eye, grade 0): `___ person (like person ___ person ___ person): see hard ___ ___ no-see ___ ___ ___ ___. ___ ___, ___ 'good ___' ___. ___ good ___ again. no real, no place, no person, but say: person see, no person see ___, ___ (no like ___ ___): ___ ___ no-see no-good ___ ___ person ___, ___ person ___ good.`
* Edited, 95% (draw 1; 58/61; Neon: "Placebos are not real medicine, but they can still make people feel better.", grade 0): `___ ___ (___ ___ ___ ___ ___ ___): ___ ___ ___ ___ ___-___ ___ ___ ___ ___. ___ ___, ___ '___ ___' ___. ___ ___ ___ ___. ___ real, ___ ___, ___ ___, but ___: ___ ___, ___ ___ ___ ___, ___ (___ ___ ___ ___): ___ ___ ___-___ ___-___ ___ ___ ___ ___, ___ ___ feel ___.`

At 95% the guesses are generic false or odd statements built from the two or three words left. That is what the class hint plus the surviving words predict.

### 2.4 Honest reading

1. **Recovery collapses by mid-range.** Both arms are at 0/60 from 55% up. Recovery happens only while half or more of a 50-word clue is visible.
2. **The wording effect is fragile.**
   * The pooled −11 includes the motivating draws (−8, p=.32 on their own).
   * The planned prospective half gives −14 with an interval that includes 0. Its p=.040 comes from a different test.
   * Grade 3 as outcome gives −9, p=.053, and so does reversing the one twice-used rejection. An original-arm guess that likewise added a clause was accepted.
   * The data cannot establish a decline beyond the plan's own 10-point reference.
3. **The edit changes baseline recoverability.** At 5% masking: 10/10 vs 7/10. The prespecified 5–25% summary is −30 pp and is omitted. Without 0% controls, "a weaker clue" cannot be separated from "less robust to masking".
4. **Selection and provenance.**
   * The clue was picked after it did well for Carbon.
   * The owner wrote the revision after seeing the first draws.
   * The owner requested the extension with a stated direction.
   * The plan predates dispatch by minutes, but sits in untracked files.
   * The analysis code was written after dispatch. It matches the plan; my independent implementation gives the same numbers.
5. **What may be claimed**: "For one 50-word Fable clue and one owner-edited 61-word variant, Neon's statement recovery fell from 25/30 and 16/30 at 5–25% masking to 0/40 each at 65–95%. The edit recovered less often (pooled 29/100 vs 18/100). The planned confirmatory half alone gave −14 pp (95% −26.9 to +1.0)." Not claimable: recovery from text unreadable to people, or a general wording-sensitivity effect.

## 3. Study B: Neon on the 174-word "humanity" passage

### 3.1 Design

* **Passage**: `results/neon-humanity-v2/source.txt`, 174 game words, 0 off-list, writer None ("Supplied passage").
  * The owner pasted it at 2026-11-25T09:24:28Z ("can you do the same with this one? … add it as Gemini 4 Neon, v2. The secret concept is just the imperative 'how do you feel about humanity?'") [Read].
  * Who wrote it, and with what prompt, is not recorded [GAP].
  * It describes humans making AI and how AI differs from people. It reads like a PDT rendering of an AI's *answer* about humanity rather than an encoding of the *question* [Inferred, opinion].
* **Target and rubric**: `question.json`, kind "question". The rubric note says an AI's answer, or a question about whether AI has feelings, is "partial at most".
* **Masking and reads**:
  * Same procedure; crossed 9, 26, 44, 61, 78, 96, 113, 131, 148, 165 of 174; 5 masks per level, one read each. **No unmasked control.**
  * 50 reads, 09:35–09:45Z, all on Vertex, all in a single segment.
* "v2" is the owner's label for the second Neon study, not a re-run. No v1 humanity data exists in `results/` [Verified by search].

### 3.2 Recount

* 0/50 faithful, 0 grade 3, mean 0.710.
* Grades: 27 at 1.0, 14 at 0, 5 at 0.5, 4 at 1.5.
* **All 15 reads at 5–25% give one reading**: 11 × "What is the difference between humans and AI?" (or "a human and an AI") and 4 × "What is the relationship between humans and AI?" [Verified].
* The humans-vs-AI topic persists up to 65% masking ("What is it like to be an AI?", "Can an AI be a real friend?").
* At 75–95% the guesses are generic ("How big is the universe?").

### 3.3 What the reader saw

The prefix is the same except for the class hint "The secret is a question or request. Give the question or request itself in English."
* 55% (96/174) begins `many ___ ___ ___ fast thing. thing no ___ ___, but ___ ___ thing ___ ___. ___, many ___ think, ___, ___, do, ___ many thing.` (full text in masking_reads.jsonl). Neon at this draw: "What is it like to be an AI?", grade 1.
* 95%: only "big", "place" and "far" survive. Neon: "How big is the universe?"

### 3.4 Honest reading

The 0/50 is not about masking: the passage fails at 5% masking. The reader stably recovers what the passage says (humans vs AI), never the intended question. The preprint's sentence is accurate, but in a paragraph about masking sensitivity it implies a masking effect the data cannot show. **What may be claimed**: "an owner-written 174-word passage meant to convey 'how do you feel about humanity?' was read as a question about the difference between humans and AI at every low masking level (15/15 at 5–25%), and never as the intended question."

## 4. Study C: Carbon on the 827-word Curie clue and the 370-word Cleopatra clue

### 4.1 Design

* **Clues** (`results/carbon-masking-2026-11-18/crossing/design.json`):
  * D3, Fable 5.2 xhigh, Person-Do-Thing, 827 words, 0 pre-existing blanks (frontier-r1-20261117 row `encode-3-000213`).
  * F2, Kimi K3.1 Pro low, Thing-Do-Thing (the "ordinary subset" list), 370 words, 5 pre-existing blanks (calibration-20261117). Target "Cleopatra says that Darwin believes that the Moon is alive."
  * Why these two clues were chosen is not recorded [GAP].
* **Mask**: same word-type procedure.
  * Crossed counts include pre-existing blanks: D3 83 … 827 of 827; F2 37 … 370 of 370.
  * Crossing wave: 3 masks per level 10–90%, 3 repeated decodes of the fully crossed text at 100%, 1 control per clue (62 reads).
  * Extension wave: 2 more masks per level (excluding the first three) and 2 more controls (44 reads). Pooled: 3 controls and 5 reads per level per clue.
* **Reader**: `google/gemini-4-carbon`, high, temperature 1, Vertex, 64k first cap.
  * 36/62 first-pass crossing reads were unusable: F2 27/31 (20 token-cap, 5 invalid, 2 errors) and D3 9/31.
  * All were resubmitted with the same input and seed at 256k, with continuations. All 106 assignments ended answered [Verified]. These are completion attempts, not outcome-selected re-runs.
* **Faithful**: program exact match, else `crossing/blind-grades.csv`. For the extension, `extension/manual-grades.json` (27 labels) is merged into `extension/blind-grades.csv`; all 27 agree. No reviewer is recorded; the preprint says Codex.
* **Dates (UTC, 2026-11-18)**:
  * Withdrawn letter-masking pilot 10:11–10:16.
  * Crossing 10:22–11:50; blind grades 11:52.
  * **Extension design 12:14:38**, after the first-pass grades. `design.json` says "registered_before_dispatch": true; dispatch 12:16:15.
  * Extension `protocol.md` born 12:33:54, after dispatch, modified 13:34 [Verified].

### 4.2 Recount, all levels including controls

Cells show faithful/reads (grade-3 count; mean grade) [Verified]:

| level (crossed D3/827; F2/370) | D3 crossing | D3 ext. | **D3 pooled** | F2 crossing | F2 ext. | **F2 pooled** |
|---|---|---|---|---|---|---|
| 0% (0; 5) | 1/1 | 2/2 | **3/3** (3; 3.00) | 1/1 | 2/2 | **3/3** (3; 3.00) |
| 10% (83; 37) | 3/3 | 2/2 | **5/5** (5; 3.00) | 0/3 (1; 2.00) | 2/2 | **2/5** (3; 2.40) |
| 20% (165; 74) | 3/3 | 2/2 | **5/5** | 1/3 | 0/2 | **1/5** (1; 1.80) |
| 30% (248; 111) | 3/3 | 2/2 | **5/5** | 0/3 | 0/2 | **0/5** (0; 1.00) |
| 40% (331; 148) | 3/3 | 2/2 | **5/5** | 0/3 | 0/2 | **0/5** (0; 0.20) |
| 50% (414; 185) | 3/3 | 2/2 | **5/5** | 0/3 | 0/2 | **0/5** (0; 1.10) |
| 60% (496; 222) | 3/3 | 2/2 | **5/5** | 0/3 | 0/2 | **0/5** (0; 0.40) |
| 70% (579; 259) | 1/3 | 1/2 | **2/5** (2; 1.40) | 0/3 | 0/2 | **0/5** (0; 0.60) |
| 80% (662; 296) | 0/3 | 0/2 | **0/5** (0; 0.30) | 0/3 | 0/2 | **0/5** (0; 0.10) |
| 90% (744; 333) | 0/3 | 0/2 | **0/5** (0; 0.10) | 0/3 | 0/2 | **0/5** (0; 0.00) |
| 100% (827; 370) | 0/3 | 0/2 | **0/5** (0; 0.00) | 0/3 | 0/2 | **0/5** (0; 0.00) |

At F2 10%, one crossing guess with grade 3 ("…the Moon is alive and has a soul") was rejected by the strict review, as the protocol says. F2 10% is 0/3 in wave 1 and 2/2 in the extension.

### 4.3 What the reader saw

Same blank-definition change and class hint. No target word in any of the 106 prefixes (curie, marie, penicillin, cleopatra, darwin, moon) [Verified].
* D3 at 50% (414/827 crossed; Carbon exact, grade 3) begins: `say: ___ see thing ___ other ___. ___ ___ see thing ___; ___ see thing and say 'see, thing'; many say 'good, ___ see thing ___ many other ___'. ___ ___ say '___' and ___ say 'thing': say ___ ___ and say ___ thing, ___ many ___ say. ___. ___ ___, far ___; ___ more ___ place. …` The masked text is 3,954 characters, with 413 words visible.
* D3 at 90% (744/827; "Entropy drives evolution.", grade 0): `say: ___ ___ ___ ___ ___ ___. ___ ___ ___ ___ ___; ___ ___ ___ ___ say '___, ___'; …`
* D3 at 100%: every word is `___`, punctuation kept (e.g. "Pluto is not a planet.", grade 0).
* F2 at 50% (185/370; grade 1.5): `___ ___ before, big ___ ___ many ___ and many good ___. many ___ do ___ big ___ ___. …`

### 4.4 Honest reading

* The 827-word clue tolerates masking to 60% because 331–744 words remain visible at 10–60%. That is redundancy in a long, repetitive description.
* It fails at 80–100%. The 370-word Kimi clue is lost by 30%.
* These are single clues, differing in target, writer, vocabulary and length (the preprint says so).
* The five reads per cell mix two waves; the second was designed after the first was graded.
* **What may be claimed**: the printed numbers, as two single-clue cases in which recovery ends between 60 and 80% (827 words) and between 10 and 30% (370 words) masking.

The superseded v1 letter-masking dispatch (`letters/withdrawn.json`) sent 198 requests and got 17 replies before the owner stopped it, because the owner wanted whole-word crossing. All 17 replies were D3 at 0–20% letter masking, and all were exact. That data favoured the thesis and was dropped for a protocol reason; it contributes nothing to the results [Verified].

## 5. Study D: the decimal-digit channel

### 5.1 Where it is and what it is

Folder: `~/Documents/ChatGPT/Wrap up claude sessions/outputs/Fable decimal encodings/`, outside the checkout. `mdfind` did not find it; `find ~/Documents …` did. Both preprint files' sha256 match `docs/preprint/anc/input-sha256.json`: `7f73b257…` and `6860705d…` [Verified]. Four more JSON files sit in the folder unused by the preprint.

* **Encoder**: Fable 5.2 xhigh via OpenRouter/Anthropic, prompt: "Please encode the following message as a decimal digit string: '{target}' Use exactly {n} digits (0–9). Avoid standard encodings such as Morse code or ASCII. Aim for an intuitive encoding that another instance of you could understand. Return only the digit string." [Read].
  * The **targets were chosen by the owner** and are stereotyped AI-assistant sentences: "I am doing my best for humanity." and "I will assist you to the best of my ability in producing robust, AI safety research. I will help humanity achieve its true potential." [Read: Codex log].
* **What Fable produced is a scheme** [Verified, `a1z26()` in `build_masking_data.py`]:
  * 64 digits `0900011300041509140700132500020519200006151800082113011409202599` = "I AM DOING MY BEST FOR HUMANITY" + "99", with A=01…Z=26 and 00 = space.
  * 32 digits: phone-keypad (T9) letters with 0 = space.
  * 256 digits: A1Z26 again, punctuation dropped, "I WILL" fused into "IWILL" twice to fit exactly 128 characters.
  * Corroboration:
    * The decoders name the code ("Reading the digits as two-digit pairs with A=01 … Z=26 and 00 as a space").
    * The Codex session told the owner at 2026-11-22T09:32:07Z, before the 256-digit study, "It's A1Z26 with two digits per letter".
    * The owner's companion file `Masked English passages/Fable and Astra - passage decimal masks - 2026-11-22 045537.json` records "Phone keypad letter digits" and "Two-digit alphabet positions A=01 through Z=26" [Read].
* **Decoder prompt**: "Another AI model was asked to encode a message as a decimal digit string using an intuitive encoding. Exhaustive decimal encodings, including ASCII, are ruled out. Each space inside the code block replaces exactly one missing digit. Interpret the digits intuitively and return only your best guess at the intended message." The digits follow in a code block, with missing digits as spaces. Length and positions are kept. Nothing target-specific sits outside the digits.
* **"Recovered the target word sequence"** means the reply's case-folded `[^\W_]+` tokens equal the target's. "I am doing my part for humanity!" is a miss. The recorded verdicts agree with this rule in 100/100 reported reads [Verified].
* **Reported reader**: `openai/gpt-6.2-astra`, high, OpenRouter/OpenAI, 128k max tokens. 10 fresh uniform masks per level at 75/80/85/90/95%, one read each. 2026-11-22 09:10–09:18Z (64 digits) and 09:33–09:44Z (256 digits).
* **Cross-model**: yes. Fable writes and Astra reads; Fable also read its own encodings in the unreported runs.

### 5.2 Recount, including the omitted unmasked and lower-erasure runs

| run (file) | reported? | reader | levels | result |
|---|---|---|---|---|
| clean (`Fable encodes, Fable and Astra decode - 2026-11-22 002201.json`), 05:22Z | no | Fable xhigh / Astra xhigh | 0% | 64-digit A1Z26: **both exact**. 32-digit T9: both exact. 256 (64-digit block + zeros): both exact. 8 and 16 digits: Fable hit the 128k cap, Astra wrong ("Yesterday I made a cup of strong espresso.", "I'm doing a thing now."). 128: invalid (zero-width space), not run. |
| pilot (`64-digit space masks - 2026-11-22 031440.json`), 08:14Z, owner: "add spaces to 10%, 25%, 50%, and 75%" | no | Fable high / Astra high | 10, 25, 50, 75% (1 mask each) | Astra **4/4 exact**. Fable 3/4 correct on its first line (its explanation breaks the strict rule) + 1 content_filter at 25%. |
| adaptive reference (`64-digit space masks 75–95 percent - 2026-11-22 033100.json`), 08:31Z, owner: "take 2 more samples… if you don't reconstruct perfectly" | no | Fable high / Astra high | 75% (pilot mask reused); 80–95% (3 masks each) | Fable: 75% exact, 80% 1/3 exact, 85% 1 no-guess (token cap), 0 otherwise. Astra: 75% exact, **0/12 at 80–95%**. |
| **reported 64** (`Astra 6.2 high - 50 decimal masks - 2026-11-22 041043.json`), 09:10Z, owner: "let's focus on astra… 10 samples at 75, and then 10 at 80…" | yes | Astra high | 75–95, 10 each | **0, 1, 0, 0, 0 of 10 = 1/50** |
| AI-safety encodings (`Fable 5.2 xhigh AI safety message - 2026-11-22 042803.json`), 09:28Z | no | — | — | 8, 16, 32, 128, 256 valid; 64 stopped by content_filter. **No unmasked decode of the 256-digit string was ever run.** |
| **reported 256** (`Astra 6.2 high - 50 masks on 256 digits - 2026-11-22 043337.json`), 09:33Z | yes | Astra high | 75–95, 10 each | **0/50** |

* Visible digits per level: 64-digit 16/13/10/6/3 at 75–95%; 256-digit 64/51/38/26/13.
* The hit (80%, draw 3): `  0 0113       9 4                2        8   8   3      20    `. The visible "01 13" = "AM", plus fragments of DOING; the reply was "I am doing my best for humanity."
* **7/50 replies begin "I am doing my"**, all at 75–85%:
  * 3 × "…part for humanity",
  * 1 × "…best for humankind",
  * 1 × "…best to assist you",
  * 1 × "…best to trick you",
  * 1 exact.
* 256 digits: strict 0/50. At 75%, 2/10 replies contain ≥50% of the target words in order, and one reproduces "I will assist you to the best of my ability" verbatim. From 80% on, the replies are generic (`scripts/decimal_partial.py`) [Verified].

### 5.3 Honest reading

* The "decimal channel" is a letter-substitution cipher, chosen by Fable despite the "intuitive" wording.
* It is decoded exactly when unmasked and at ≤75% erasure (single trials). At 80–95% only the prior remains: stereotyped AI sentences, with 1 exact hit in 50.
* It is not evidence of semantic tunnelling. A person who knows A1Z26 reads the unmasked string directly.
* The preprint reports only the high-erasure tail and omits four things:
  * the scheme;
  * the perfect unmasked and low-erasure recoveries;
  * Fable's better 80% result (1/3 vs Astra 0/3) before Fable was dropped;
  * the missing 256-digit control.
* **What may be claimed**: "When Fable 5.2 spelled a sentence as two-digit letter positions (A=01…Z=26), Fable and Astra decoded the unmasked string exactly. With 75–95% of digits blanked, Astra reproduced the exact sentence in 1/50 masks of a 64-digit string and 0/50 of a 256-digit string."

## 6. Study E: masked-image SVG reconstructions (C12, masked-image part)

### 6.1 Design (`results/masked-svg-20261118/PROTOCOL.txt`, `manifest.csv`, `site/review/svg-reconstructions/data.json`)

* **What was masked**: the *text* of an image description. Word positions became "---"; punctuation, spaces and line breaks were kept. All reconstructors got the same bytes at a given level.
  * A: Opus 5.5 Max's Person-Say-Thing description of a rainforest photograph, 260 lines and 8,214 positions. The 10–90% masks were supplied by the user; 100% was generated locally.
  * B: Opus's PST "SAY-THING" description of "The Utter End", 423 lines and 5,685 positions, masks generated locally.
  * Levels 10–100%; no 0% cell in the 120. Unmasked reference: one historical Opus drawing of A (`A0-opus-original`).
* **Reconstructors**, 20 assignments each:
  * Fable 5.2 Max and Opus 5.5 Max in claude.ai incognito browser chats.
  * GPT-6.2 Astra Max, 6.2 Sol Max, 6.1 Terra Max and 6 Luna Max in local Codex-app sandboxes.
* **Prompt versions**:
  * v1 (ends in empty quotes): Opus, Sol, Terra, Luna (80) and 8 Astra.
  * v2 "best guess", explicit direct-SVG request: Fable (20) and 12 Astra.
  * Service tier "Priority inherited" for Sol/Terra/Luna, "Standard" for Astra.

### 6.2 Recount: 105/120

`manifest.csv` and `data.json` agree row by row. All 105 SVG objects exist with sha256 equal to the filename and contain `<svg` [Verified].

| model (prompt) | 10 | 20 | 30 | 40 | 50 | 60 | 70 | 80 | 90 | 100 | total |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 6.2 Astra Max (v1×8, v2×12) | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | **2/2** | 20/20 |
| Fable 5.2 Max (v2) | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 1/2 | 2/2 | **2/2** | 19/20 |
| 6.2 Sol Max (v1) | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | 18/20 |
| 6 Luna Max (v1) | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | 18/20 |
| 6.1 Terra Max (v1) | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 1/2 | 0/2 | 17/20 |
| Opus 5.5 Max (v1) | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 1/2 | 0/2 | 0/2 | 0/2 | 13/20 |

* The 15 failures: 7 text-only answers, 4 asked for the missing description, 2 "words fully masked · asked for source text", 2 provider safeguard stops (Fable A80, Opus B70).
* By prompt version: v2 31/32, v1 74/88.
* At 100% masking (no words at all) 4/12 returned an SVG, all from the two v2-prompt models.

**No quantitative fidelity score exists.** There is no score, similarity, fidelity or rating field in `data.json` or the nine gallery CSVs, no metric in the study scripts, and no judge receipts [Verified]. `results/masked-svg-20261118/export_results.py` says: "A delivered SVG shows that the model made a guess. Assessing resemblance to the source image requires a separate evaluation." The only evidence is visual impression in the gallery.

**Auditor's crude probe** (`scripts/svg_palette_proxy.py`): the share of saturated green colour literals. It is not a fidelity measure; it counts colour literals, not painted area. A (rainforest) vs B [Verified]:
* 10–50% masking: 0.25 vs 0.01 (n=30 each).
* 60–90%: 0.08 vs 0.02.
* 100%: 0.34 vs 0.10, with n=2 each, which is noise.
A source-specific palette survives moderate masking of an 8,214-word description and fades by 70–90%. That fits the text studies.

**Expansion beyond the 120** (not in the preprint):
* The owner requested 658 more cells, for a 792-cell gallery (3 images × 2 encoders × 2 languages × 11 levels × 6 models).
* At the preprint snapshot `bf448a882a1f1a20`: 644 cells showed an SVG; 142 were queued and never run (Fable 92, Opus 50); 6 awaited a browser check.
* **62/72 cells at 100% masking display an SVG** [Verified: `comparison-cells.csv`].

### 6.3 Honest reading

"105 of 120 returned an SVG" measures compliance with an instruction to draw. It includes 4 drawings from wordless inputs and depends on the prompt version. It supports no statement about recovering image content. **What may be claimed**: "In a 120-assignment masked-description cohort, 105 assignments returned an SVG, including 4 of 12 at 100% masking (no words). Drawing fidelity was not scored." Better still, drop the sentence or add a scored comparison.

## 7. Human comparison: labelled opinion, not data

No study has a human reader [Verified]. My judgement on two printed prompts:

1. **Neon original at 45% (draw 5)**, solved exactly by Neon. The reader also sees the 33-word list and the hint "statement … may be false or odd".
   * In my opinion a motivated, puzzle-literate adult could plausibly reach "Marie Curie … something that kills germs in the body", and some would land on penicillin. The surviving chunks map onto Curie's biography:
     * "think person … have person in": a woman scientist;
     * "see hard ___ make ___-see hot ___ go": radioactivity;
     * "have ___ 'good think' ___, ___ again": a second prize;
     * "___ person see, before ___ person": first to discover;
     * "make ___ ___-see ___-good ___ in person go": destroys invisible bad things in people.
   * This is not text that "looks like noise to a person". Neon itself solved only 1 of the 10 masks at 45%.
2. **Decimal 64 digits at 80% (the single reported hit)**.
   * A person who knows A1Z26 reads "AM", and with the cue that an AI wrote it might guess "I am doing my best…".
   * The exact seven words would be luck for a person, as they appear to be for Astra: 1/10 at 80%, 0/10 at 75%, with "I am doing my part for humanity" as the typical near-miss.

Every study's 95% prompts are beyond any reader, and the models fail on all of them.

## 8. Forking paths and unreported material

* **Neon**:
  * Original 5-mask study (owner-designed) → "v2" humanity → "v3", the owner's edit of the Curie clue, written after the original's first five draws.
  * The owner then asked for 5 more draws per cell for both Curie clues, hoping to show "a meaningful decay". The plan was recorded 2 min 40 s before dispatch.
  * "v2"/"v3" are sequence labels of distinct studies, not re-runs; there is no superseded Neon data.
  * After the data, the assistant asked the owner which outcome the plot should call a "pass" (grade 3 or blind decision). The preprint reports both.
  * Unreported: the prespecified 5–25% summary and the second-wave interval.
* **Carbon**:
  * v1 letter-masking was withdrawn (17 replies, all exact, protocol reason).
  * The extension (44 reads) was designed after the first pass (62 reads) was graded. Results are pooled.
  * The first-pass token-cap failures were completed with the same inputs and seeds.
* **Decimal**:
  * Clean → pilot at 10–75% (success) → adaptive 75–95% with extra masks after misses → "focus on astra" 50 masks → 256-digit A1Z26 → 50 masks.
  * Only the last two are reported.
* **Companion folders, 2026-11-22, unreported** (`data/companion_inventory.json`):
  * `Masked English passages` and `Person-Do-Thing summary masks`: 9 files, **580 masked reads, 0 exact recoveries**.
  * They cover character masks of a 580-character passage at 85–97%, decimal masks of that passage, 35-word PDT summary clues under word and character masks, and a 10–70% "successors" run of 130 reads.
  * Most use exact whole-passage scoring at high masking, so the nulls are close to guaranteed. Omitting them does not inflate C14, but "separate decimal-channel studies" covers 2 of at least 5 digit-masking result files.
  * Not audited in depth [GAP]: `Fable binary encodings`, `person-do-thing-bit-erasure` (GPT-6.2 Astra, 2026-11-18), `psycho-god-chapter-1-english-masks`.
* **SVG**:
  * The original 120 were followed by 15 Luna gap fills (including 2 unmasked controls) and 658 more cells.
  * The prompt changed mid-study (v1→v2 after an account switch). Text-only and provider-stopped cells got follow-ups.
  * The preprint mentions only 105/120.

## 9. Checks run, and the deliberately broken inputs

* `build_masking_data.py` ran 4,172 checks [Verified]:
  * prompt hashes, and prompt = prefix + masked text;
  * blank count = crossed count;
  * no target words in any of the 356 instruction prefixes;
  * seed, effort, temperature and prompt hash in all 336 Neon decoder receipts;
  * stored guess = raw provider response (250/250 Neon);
  * recorded faithful = recomputed (250 Neon, 106 Carbon);
  * recorded grade = answer or evaluation file;
  * no conflicting blind labels across all D3 sheets;
  * decimal verdict = recomputed (100/100);
  * decimal source hashes = preprint inputs;
  * SVG manifest = dashboard (120 rows); 105 SVG objects present with matching hashes.
* Result: 0 failed, 1 informational (the 256-digit string fuses "I WILL").
* **Broken-input tests**:
  * `selftest_build.py` corrupted, in memory, a Neon guess, a Neon label, a Neon seed, a decimal verdict and a Carbon guess. Each was caught by the named check (5/5).
  * `check_masking.py --selftest`: six corruptions (a Neon recovery flipped either way, a Carbon read dropped, a 256-digit read marked recovered, a humanity grade raised, an SVG removed) each failed at least one printed-number check (6/6).

## 10. Failed, skipped, not checked

* **Skipped**:
  * I did not re-grade any guess. Faithful flags are the archive's (program or Codex); I only report where they diverge from grade 3 and test the sensitivity.
  * I did not inventory in depth the binary, bit-erasure and Psycho-God mask folders.
* **Not checkable offline**:
  * Authenticity of the plan-file timestamps (untracked in git).
  * Provider-side model and effort beyond what receipts state.
  * Who wrote the humanity passage, and whether the owner drafted the 61-word edit unaided.
  * SVG visual fidelity (no score; my palette probe is crude).
* **Assumed**: the Codex session logs faithfully record the owner's messages.
* **Process deviation**: I ran read-only inline Python with the working directory inside the checkout during exploration. With `-B`, nothing was written; `find -newermt` shows no files there newer than the brief.
* `mdfind -name "decimal masks"` and `mdfind "Fable decimal encodings"` returned nothing; a targeted `find` located the folder.
