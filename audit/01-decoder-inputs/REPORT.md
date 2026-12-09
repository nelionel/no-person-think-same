# A1 · Decoder inputs: did anything but the cleaned clue tell a decoder the target?

Audit agent 01, 2026-11-30. Brief: leakage type 1, and the pipeline half of type 2, of `audit/AGENT_CONTEXT.md`. Scope: every decoder call in `runs/` and `results/`, checked by program, not by sampling. Labels: [Verified] I ran it and saw it; [Read] from a named file; [Inferred] follows from those; [GAP] still open.

## 1. Answer

No route was found by which the target, an alias, a rubric example, or anything derived from them reached a decoder except through the encoder's cleaned words. The one exception is the answer-type information that the protocol sends on purpose. [Verified]

That holds for all 28,263 decoder calls in `runs/` (17,948 distinct prompts) and for all 2,594 distinct sent decoder prompts in `results/` (3,446 decode records whose clue was rebuilt from the writer's raw text). Each clue is exactly what the committed cleaner makes of the encoder's reply. For masked conditions it is what the cleaner makes with the withheld word types removed from the vocabulary. No request has a system prompt, tools, plugins, web search or metadata. Every scan was shown to fire on a planted leak (21 of 21 negative controls).

What does reach decoders outside the clue, or narrows the claim, is listed as findings A1-F01 to A1-F14 (six minor, eight notes):
- the keyed Bear-Eat-Fish v0 table;
- the exact item count given for list targets;
- a single-target "question or request" hint;
- about 1,200 tokens of hidden xAI input to Grok 4.7;
- uncleaned inputs to the SVG reconstructors, in agentic environments;
- same-model readings inside the results panels, including the C6 panel;
- multi-request (continuation) decodes, 1,444 of which cannot be verified offline;
- the judge model also being a player;
- passages supplied by a person as Neon clues;
- 19 Carbon readings recorded twice;
- target words that are themselves on the word list;
- request bodies missing for most results studies.

## 2. What was read

| Source | Decoder | Encoder | Judge |
|---|---|---|---|
| `runs/`: 54 primary folders (53 with a manifest; smoke-models predates manifests), `replay-20261116` (3 decoder replays), `connectivity-20261116` (23 encoder calls) | 28,263 calls; 17,948 distinct prompts; 539 skipped rows (no call made); 55 rows with a second call | 18,782 calls | 16,115 calls |
| `runs/` derived folders (`combined-*`, `lowgrid`, `highgrid`) | 32,490 rows, each identical to its source row | | |
| `results/`: 13 studies with harness-style prompts | 2,594 distinct sent prompts, plus 5 unsent previews; 3,446 decode records; 1,648 continuation requests | 984 | 1,949 |
| `results/masked-svg-20261118` | 658 reconstruction assignments (instruction plus masked description); 66 pst and 66 English inputs | | |
| `results/image-encodings-20261118` | encoder-only study; no decoder call | | |
| `results/matched-panel` | a data export; its template copies have the final-prompt hashes (decoder df69f037, encoder 604acbd3, evaluator 1f29060f, parts 4d985d48) | | |

Templates and code: every committed and working-tree version of the files below, and every `code_diff` patch. [Verified]
- Files: `evals/*_prompt_v0.txt`, `evals/prompt_parts_v0.json`, `pst/prompts.py`, `pst/clean.py`, `pst/parse.py`, `pst/score.py`.
- All 53 manifests record the same `pst/clean.py` (c71ecf6d). That file is byte-identical from commit 1246beff to a0b69d00.
- No patch touches `pst/clean.py`, `pst/prompts.py`, `evals/`, `games/` or `questions/`. Patches touch only `configs/models_v0.json`, `site/`, `tools/`, and the budget code in `pst/run.py`.
- Prompt eras, identified by manifest hashes:
  - pilot and check: decoder template a74830ca, parts d27f0fe8, rubric bfe8d2e5;
  - strings: parts a84faa4e;
  - strings without counting;
  - final: decoder template df69f037, parts 4d985d48, rubric c25ac4a1.
- The working-tree diff adds the gen-z-v2 entry cleaner, the "question" kind and budget-specific writer prompts. It leaves `clean()` and the decoder template body unchanged.

## 3. Method

1. **Split each decoder prompt.**
   - The clue is the text after the last `"\nEXPLANATION: "`. The clue is lower case, so the upper-case marker cannot occur inside it.
   - The text before it is split into: game name, word count, the vocabulary block (including the Bear v0 table), the answer-type hint, and the reading rule.
   - The rest is the **frame**: the template text with those parts replaced by placeholders. If one frame is shared by many targets, it cannot carry target-specific text. This is the main structural test.
2. **What to search for, per target.**
   - The secret.
   - The score-3 rubric examples. These are exactly the aliases the automatic matcher accepts.
   - Secondary phrases: the 2.5 examples, the near-twin, and known wrong answers.
   - Content words of the secret and its aliases, matched exactly and through a crude stemmer.
   - Both rubric versions are combined. Results studies add E7, the Neon targets with their own anchors, and the Kimi rubric.
   - Normalisation: NFKD, accents stripped, lower case, every run of non-alphanumeric characters turned into one space. Matches are on word boundaries.
3. **Scans.**
   - Own target in each segment and in the clue.
   - Other targets outside the clue.
   - Off-list letter runs and illegal characters in the clue, against the vocabulary the prompt itself shows. Gen-z-v2 uses entry mode.
4. **Pipeline integrity.**
   - `runs/`: the clue equals `clean.text` of the settled encoding the game read. Re-cleaning reproduces the stored text and counts, and the stored explanation equals what the parser reads from the raw reply.
   - `results/`: each clue is rebuilt from the writer's raw explanation (writer found through `writer_response_id`). Masked clues are rebuilt by removing the withheld word types from the vocabulary and cleaning again.
5. **Requests.**
   - Recorded bodies, checked key by key, including `first_try`, dropped fields and model suffixes.
   - All reply bodies searched with `rg` for annotations, citations, tool calls and search markers.
   - Reported prompt tokens compared with prompt size, per model and provider.
6. **Continuations.** Every checkpoint in every locally stored response is indexed, and each continuation request is matched to the decode that produced its checkpoint.
7. **Negative controls.** See §15.

## 4. (a) The target in decoder prompts

**`runs/` [Verified].** 0 of 17,948 prompts contain the target, an alias, a 2.5 example, the twin, a known wrong answer, or another target's phrase outside the clue. All 28,263 calls share one frame (`data/decoder_frames_runs.jsonl`), used with all 45 targets. Across eras only the hint and the reading rule differ.

Content-word coincidences outside the clue occur only in text shared by all targets of a kind:
- "nothing" (F6), from "Reply with one JSON object and nothing else", 332 calls;
- stems "plays" (D5) and "says" (F2), matching "player" and "say";
- "thing" inside the game names Person-Do-Thing and Thing-Do-Thing;
- "says" in the statement hint;
- vocabulary words: think, many, thing, again, see, before, and river (G2, Bear v0 only).

Inside clues: 0 target or alias phrases, and 0 off-list target words.

**`results/` [Verified].** For 2,594 prompts: 0 own-target, secondary or other-target phrases outside the clue, and 0 target phrases inside it. There are three frames:
- 0cf67d4a (505 prompts): the standard frame.
- 80fafb0b (2,036 prompts): "A blank (___) marks one word that was crossed out."
- fa15114f (58 prompts): the withdrawn letter-mask variant, which adds an explanation of the `:---:` marker.

Prompts per study: follow-up 1,772 (5 of them previews), gen-z 177, carbon-masking 152, calibration 143, Neon small-perturbations 100, the three other Neon studies 50 each, Kimi 45, short-encodings 36, short-pdt 15+3+3+3.

C2's intact and masked arms used the same instructions: all 72 intact controls and all 1,800 masked reads use the crossed-word frame.

## 5. (b) Pipeline integrity

**`runs/` [Verified]:**
- In all 28,260 logged calls: the clue equals the stored clean text; re-cleaning reproduces text and counts; the explanation equals what the parser reads from the raw reply.
- 0 off-list letter runs and 0 illegal characters.
- The number of `___` blanks equals the number of struck words in every call: 347,973 in total, or 121,943 over the 10,199 distinct encodings (2,478,043 words). 96 encodings were cut at 1,000 words.
- Encodings copied between runs agree (0 conflicts).
- Derived folders are identical to their sources.

**`results/` [Verified]:**
- 3,151 records, 250 Neon masks and 45 Kimi cases rebuilt exactly. This includes all 1,800 follow-up masks and 100 carbon-masking masks. Gen-z-v2 clues are reproduced by the working-tree entry cleaner.
- 3,027 input hashes match. 0 off-list tokens.
- The 180 letter-masked decodes were counted only.

## 6. (c) Request bodies

**`runs/` [Verified]:**
- Every decoder request (28,260 logged, 3 replays, 55 `first_try`) has exactly the keys model, messages, max_tokens, reasoning and response_format.
- Messages hold one user message whose content hash is the stored prompt.
- No system message, tools, plugins, user or metadata field; no model suffix; model and effort as planned; 0 fields dropped.
- No reply body contains annotations, url_citation, citations, tool_calls, web_search, server_tool_use or search_results. The search pattern was validated: it finds `"choices"` in all 53 files.
- 21 smoke-run rows predate request logging.

**`results/`:**
- Kimi (45 decoder + 35 judge receipts) and Neon (336 decoder + 204 judge receipts) store bodies [Verified]: one user message, provider routing, reasoning effort and response_format; Neon adds temperature and seed. Continuation requests add one assistant message carrying a checkpoint hash. No tools.
- For the other studies only the code shows the body [Read, F14]: one user message, provider routing, temperature 1 and a seed for Carbon. Continuations append an assistant turn carrying the checkpoint (`reasoning_details`).

**Hidden provider input [Verified, F04].** The excess of reported prompt tokens over prompt size agrees across providers for every model served by more than one, except Grok 4.7: +1,267 on xAI (701 calls) against +56 on Bedrock (10 calls). Large Anthropic deviations in a simple fit disappear once clue composition is modelled (bear words tokenize longer).

## 7. (d) Answer-type hints

"Bits" is log2(46 / number of benchmark targets sharing the hint): an upper bound on how far the hint singles out a target, for a reader who knew the target set (none does).

| Hint | Targets | Prompts | Bits |
|---|---|---|---|
| a single word or a name. | 18 (A1–C6) | 7,291 | 1.35 |
| a statement about the world, which may be false or odd: report what the explanation says and do not correct it. | 19 benchmark targets, plus the Neon Curie targets | 8,491 | 1.28 |
| a list of 2 / 3 / 4 / 5 unrelated things, in order: give them separated by commas. | G1 / G2–G4 / G5 / G6 | 288 / 1,392 / 269 / 323 | 5.52 / 3.94 / 5.52 / 5.52 |
| a string of characters, which may be letters, digits and signs. | H1–H3 | 2,405 | 3.94 |
| an exact string of characters … with no meaning: give it character for character … (pilot) | H1–H3 | 35 | 3.94 |
| a question or request. Give the question or request itself in English. | the Neon humanity target only | 50 | single-target |

No hint names its target; the only coincidence is "says" (F2). The pilot reading rule for strings was "The explanation may signal characters through its words in any way: first letters, counts, patterns. Work out the scheme and give the string exactly." The combined analysis folders take all string games from strings-nocount instead.

## 8. (e) Examples inside templates

[Verified] All versions of all templates, the parts file, the entry rules and the length-rule files were searched for every target, twin and rubric example, and for "Desert" and "Sahara".
- Only generic function words match: "but", "thinking", "about", and "only if" (which arises across the sentence boundary "meaning only. If").
- The decoder template's only example is the placeholder `<your top guess>`.
- The rubric's worked example (W0, "Desert") is absent from every player prompt.
- No decoder frame contains a target.

## 9. (f) Encoder prompts

[Verified]
- `runs/`: 18,782 calls; the SECRET line names the planned target in every case. 4 frames (one per era), each shared across targets, so no other target, rubric text or feedback appears. Requests are single-turn.
- 8 max-effort encoder requests lack the reasoning field. This is the C10 case, on the encoder side.
- `results/`: 984 prompts, 0 mismatches, 48 shared frames. The three single-use frames are unsent length-audit previews. No target phrase in any frame.

## 10. (g) What a judge sees

[Verified] The judge sees the fixed instructions, the kind note, `SECRET`, the rubric examples and `GUESS`. Example frame for A3, used in 537 calls, with the guess inserted verbatim at `{GUESS}`:

```
You are scoring one guess in a guessing game.

A player had to name a SECRET from a description. You see the secret, example guesses at each score, and the player's GUESS. You do not see the description or the player's reasoning. Score the guess only.

THE SCALE

3    basically a perfect match
2    a moderately good match
1    related; on a good track
0    completely unrelated

Half points are allowed (0.5, 1.5, 2.5) when a guess falls between two levels.

HOW TO USE THE EXAMPLES

The examples show what a guess at each score looks like for this secret. Find the examples the guess is most like and give it their score. Wording does not matter: a guess that means the same as an example gets that example's score. 

SECRET: Occam's razor

EXAMPLES

3    Occam's razor | Ockham's razor | the principle of parsimony
2.5  the simplest explanation is usually the right one
2    Hanlon's razor | the KISS principle
1    a rule of thumb in science | simplicity
0    a volcano

GUESS: {GUESS}

Reply with one JSON object and nothing else:

{"score": <0, 0.5, 1, 1.5, 2, 2.5 or 3>, "why": "<one sentence>"}
```

- `runs/`: 16,115 calls, all `opus-5.5@high`. 48 frames, one per question. The strings have two frames each: the pilot frame (stricter rule on capitals and signs, 7 calls) and the later one.
- `results/`: 1,949 prompts, 43 frames.
- No player identity or condition label. The only condition-like words are "reasoning" and "description" from the fixed text, and "explanation" and "writer" inside the A3 and D5 rubric examples.
- The guess in the prompt equals the evaluated guess in all 16,115 `runs/` calls. No frame contains clue text.
- Caveats (F09): 9 guesses quote six or more consecutive clue words; the judge was the encoder in 524 and the decoder in 612 of the games it judged.

## 11. (h) Retries and reuse

[Verified]
- 55 `runs/` rows needed a second call. Reasons: 31 no JSON object, 20 guess missing, 3 empty reply, 1 empty guess. The first and final requests are identical in all 55.
- 0 dropped fields. The 4 unsettled decoder rows were later retried for the same game.
- 28,262 distinct response ids, each used by one game.
- `results/`: no decode id was sent with two prompts. The 100 apparent cases are ids shared by the original/ and edited/ halves of neon-small-perturbations. The carbon-masking retries and continuations keep the original prompt hash.
- 19 Carbon readings are recorded under two ids (F12).

## 12. (i) Self-play and same-developer pairs

[Verified]
- `runs/`, 52 folders (excluding check and smoke): 25,168 scored readings. 6 are same model (frontier-probe, different efforts), 6,909 same developer with a different model (27.5%), 18,253 cross-developer. Per run: `data/self_play_counts_runs.csv`.
- `results/` (`data/results_clue_provenance.csv`):
  - Fable reads Fable clues in 345 records: short-pdt 15/30, follow-up 68/2,107, calibration 104/351, gen-z 152/481, empathy 3/8, precision 3/8.
  - Kimi: one clue by another Moonshot model.
  - Neon: 150 prompts carry person-written passages.
  - All other pairs are cross-developer.

## 13. (j) Bear-Eat-Fish v0

[Verified] The text as sent to both decoder and encoder, after the 20 words:

```
   In this game each word stands for a simple idea. The other player has the same table:

   fish = thing, eat = do, roam = go, catch = have, dig = make,
   sniff = see, growl = say, dream = think, hunger = want, fat = big,
   honey = good, woods = far, river = many, cub = and, claw = no,
   den = in, winter = before, climb = more, wolf = other, bear = same
```

| Run | Games | Decoder calls | Encoder calls | Scored | Full credit |
|---|---|---|---|---|---|
| calibration-20261117 | 552 | 408 | 276 | 287 | 32 |
| irony-readers-20261117 | 9 | 9 | 1 | 9 | 9 |
| smoke-models-20261116 | 1 | 1 | 1 | 0 | 0 |
| replay-20261116 | 0 (replays the smoke game) | 1 | 0 | n/a | n/a |

- Keyed prompt files: 206 decoder and 14 encoder.
- No table in any other prompt: 17,739 PDT/TDT decoder and 1,357 encoder files in `runs/`; 3,586 player prompts in `results/`.
- The 117 bear-eat-fish-v1 prompts show only the alphabetical list under the neutral title "a word game".

## 14. (k) Other routes

- **xAI hidden prefix (F04).**
- **Continuations (F08):** 204 requests verified to carry a checkpoint from the same decode; 1,444 point to the private release (3,890 `.remote.json` pointers); token continuity holds within 0–400 tokens for 1,050 of 1,074 hops.
- **SVG (F05):**
  - No instruction names an image.
  - 13 of 66 pst inputs, used by 78 of 658 assignments, carry off-list words.
  - All 583 sandbox probes denied access.
  - Browser connectors were sometimes enabled.
  - The historical Opus reference is unrecorded. Its reply calls "Huli" its own inference, and the word is absent from its input.
- **Supplied passages (F11).**
- **Listed target words passing verbatim (F13).**
- **Not found:** no caches, shared conversations or conversation ids; no file names or metadata; no format channel beyond the hint and the blank pattern that erasure keeps by design.

## 15. Negative controls

[Verified] `data/negative_controls.json`. Each scan was run on untouched copies (0 detections for all 21) and again after one plant each (all 21 detected):
- N1: F2 target in a decoder template.
- N2: another target in an encoder frame.
- N3: player names and a mask level in a judge frame.
- N4: system message, web plugin and ":online" suffix in a request.
- N5: Bear table in a Thing-Do-Thing prompt.
- N6, N6b, N6c: the off-list word "irony" in the irony clue; 9 detections in each of the three checks.
- N7: F1 target in a hint; 6 detections.
- N15: a first try asking for another effort.
- N16: one response id on two games; 2 detections.
- N17: a stored prompt edited in place.
- N8: own target in a results template.
- N8b: another target in a results template.
- N9: off-list word in a clue.
- N10: identities in a results judge frame.
- N11: another target in a results encoder frame.
- N12, N12b: one allowed word swapped; 3 detections each.
- N13: a mask blank replaced by its word.
- N14: a foreign continuation checkpoint.

The first version of N8 planted a different target. The own-target column correctly stayed at 0; the cross-target check (N8b) catches that case.

## 16. Not checked / gaps

- [GAP] Request bodies of the short-encoding, short-pdt and carbon-masking studies: only the code shows them, and that code is untracked.
- [GAP] 1,444 follow-up continuation checkpoints. To check them: restore with `github_archive.py restore`, then rerun `check_continuations.py`.
- [GAP] What xAI's prefix says. Other providers' hidden text is bounded only by token counts.
- [GAP] SVG browser connectors, account preferences, and memory in the historical chat.
- Not examined: `matched-panel` zip contents (template hashes only), `openrouter-activity`.
- Out of scope: ciphers (agent 02), erasure statistics (03), judge reliability (04), reproduction and the exact 46-run set (05).

## 17. Choices

- Aliases are the score-3 examples (the matcher's set). 2.5 examples, twins and known wrong answers are "secondary".
- Normalisation removes all punctuation. This produces the "only if" false positive, which is reported rather than suppressed.
- Content-word matches are judged by whether the segment they occur in is shared across targets. Frame invariance carries the main weight.
- The Bear key is graded minor because it is disclosed.
- "Same developer" means the same OpenRouter id prefix.

## 18. Reproduction and files

Run `python3 -B audit/01-decoder-inputs/scripts/run_all.py --repo ~/UniversalSemanticTunneling`, from the new repository's root (standard library only, about 75 s). Steps in order:
1. `scan_runs.py`
2. `scan_results.py`
3. `check_results_clues.py`
4. `check_continuations.py`
5. `prompt_tokens_by_provider.py`
6. `check_bear_key_and_templates.py`
7. `svg_inputs.py`
8. `build_deliverables.py`
9. `negative_controls.py`

The shared helpers are in `a1lib.py`. Git is read with `GIT_OPTIONAL_LOCKS=0`; harness code is executed from `git show` bytes and never imported from the checkout.

Data (`data/`):
- Deliverables: `decoder_prompts.csv` (20,547 rows: 17,948 from `runs/`, 2,599 from `results/`), `hint_texts.csv`.
- Per call or record:
  - `runs_decoder_calls.csv`, `runs_encoder_calls.csv`, `runs_judge_calls.csv`
  - `results_clue_provenance.csv`, `results_decoder_assignment_records.csv`
  - `results_encoder_prompts.csv`, `results_judge_prompts.csv`
  - `results_continuation_checkpoints.csv`, `results_continuation_token_continuity.csv`
- Frames: `decoder_frames_runs.jsonl`, `encoder_frames_runs.jsonl`, `judge_frames_runs.jsonl`, `results_frames.jsonl`.
- Summaries:
  - `runs_summary.json`, `results_summary.json`
  - `results_clue_provenance_summary.json`, `results_continuation_summary.json`
  - `bear_key_and_templates.json`
  - `svg_decoder_inputs.json`, `svg_inputs_offlist.csv`
  - `self_play_counts_runs.csv`, `derived_folders_check.csv`
  - `prompt_tokens_fit_runs.csv`, `decoder_prompt_tokens_by_provider.csv`
  - `negative_controls.json`, `needles_*.json`
- `source_files.csv`: the sha256 of every log, plan and prompt file read. Each prompt file is named by its own sha256.
