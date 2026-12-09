# 02 — Encoding schemes: how much of the recorded success is a cipher?

Red-team brief: leakage type 2 (letters, digits, sounds, counts, positions, punctuation, quotation,
repetition, or off-list text surviving cleaning). Offline audit of the checkout
`~/UniversalSemanticTunneling` (HEAD `99323f35`, with uncommitted working-tree changes), 2026-11-30.
Every number below was counted from the files by the scripts in `scripts/`; evidence labels follow
the brief: [Verified] I ran it and saw it, [Read] from a named source, [Inferred], [Assumed], [GAP].

## 0. Answer in one paragraph

Across the 28,469-reading release, ciphers account for a small share of all full credit
(1.3–1.7 % of 10,784 full-credit readings, depending on how strictly "cipher" is drawn) but for
**all** literal recoveries of the two non-linguistic strings: the single H1 success is an explicit
letter-position code, and all 156 literal H2 (16-digit) recoveries are digit codes — counting
lexicons, binary doubling programs, arithmetic programs, run-length groups, or digit names defined by
body-part counts — written under the final rule that bans signalling digits and read under a rule
that says to ignore hidden digits; the documented "confirmed code scores 0" rule was never applied.
For word, name, statement and list targets I found **no** spelling, acrostic, letter-position or
sound-alike cipher behind any success (target-specific detectors fire at their decoy rates; 0 of
11,199 full-credit explanations mention first letters, initials, acrostics, anagrams or homophones),
only a few iconic counting cases ("seven" as seven repeated items or seven blanks). The headline
numbers C2, C4, C5 survive cipher removal; C2's string row should not be read as meaning
transmission. The image and media studies ran with no cleaner and no meaning-only rule.

---

## A. Prompt generations: what each rule set allowed and forbade (check a)

Source: every prompt file actually sent (`runs/*/prompts/*.txt`, `results/**/prompts*/**/*.txt`,
38,644 files), parsed by `scripts/01_prompt_generations.py` → `data/prompt_rule_variants.csv`
(each distinct rule sentence with file counts per folder) and `data/prompt_generation_by_folder.csv`.
[Verified]

Note: the commit hashes named in `runs/INDEX.md` (a9c8ed1, a33959d, 963bf22, 4e3d648) are not in this
repository's 4-commit history; the text below is taken from the prompts as sent, which is the
authoritative record. [Verified: `git log` shows 4 commits]

### A.1 Encoder rule 5 (the "meaning" rule) — three wordings

| Generation | Exact sentence (as sent) | Prompt files | Folders |
|---|---|---|---|
| G0/G1 pilot & "common rules" | "Meaning only. The other player must be able to work out the secret from what your words mean. Do not signal the secret's letters or its sound in any way: no first letters, no counting of letters or positions, no patterns in punctuation, spacing or capitals (Morse code, for example), no rhymes. **Saying how many of something there are is fine.**" | 61 | pilot 42, smoke 14, check 2, strings-20261117 3 |
| G0 pilot string exception (H1–H3 only) | "This secret is a string of characters and may have no meaning to explain. **You may signal its characters in any way the allowed words and marks permit.** The other player sees your text in lower case, so say which characters are capitals." | 5 | pilot 3, smoke 2 |
| G2 no-counting / G3 final | "Meaning only. The other player must be able to work out the secret from what your words mean. Do not signal the secret's letters, **digits** or sound in any way: no first letters, no counting of letters or positions, **no repeating a word or a mark a number of times to stand for a digit or a letter**, no patterns in punctuation, spacing or capitals (Morse code, for example), no rhymes." | 2,292 | every final run and every follow-up study with a writer prompt |

### A.2 Other encoder rules that differ

- Rule 2, G0–G2: "No other word of any kind. That rules out other forms of these words (plurals, other tenses, "-er" forms, contractions), names, number words, and words from any other language." G3 adds: "The small words of ordinary English are not on the list either: no "a", "an", "the", "is", "are", "it", "to", "of", "not", "this" or "that". Write without them." (2,180 files). G2 (strings-nocount, 3 files) lacks this sentence.
- Rule 3 (all game runs): "No digits, symbols, emoji or line breaks. Put one space between words. You may use these marks: . , ! ? ; : ' " ( ) - Every mark must touch a word, and at most three marks may stand in a row. A hyphen may join two of the allowed words."
- Gen-Z entry rules (`evals/encoder_entry_rules_v1.txt`, uncommitted; 109 files, all in `short-encodings-gen-z-20261121`) **replace rules 2 and 3**: "2. Each listed entry counts as one game word, including a listed hyphenated form, numeral or emoji. Use only entries on the list. Keep the hyphens inside the listed entries. 3. Write on one line with one space between entries. You may attach these punctuation marks to either end of an entry: . , ! ? ; : ' " ( )". The meaning rule 5 is kept; "no number words / names", "no digits, symbols, emoji" and "at most three marks" are gone. (Script 01 labels these files "G2" because the small-words sentence is absent; script 03 labels them correctly as "G3 meaning rule; entry rules v1".)
- Rule 4 (length): runs: "At most 1000 words. Longer explanations are better: say as much as you can within the limit." Follow-ups vary: "At most N words..." (short-encodings, C2 clues); "Generate an explanation that uses between M and N words." (length calibration v4); "... Aim for exactly N game words. Before submitting, count your words and revise toward N without going over." (v5: C5 ten-word clues, Gen-Z, empathy, precision); three other wordings in the length audit.
- Title: "You are playing Person-Do-Thing." / "Thing-Do-Thing." / "Bear-Eat-Fish." in runs; the follow-ups for bear v1, five-word and Gen-Z use "You are playing a word game." while the ordinary-vocabulary arms keep "Person-Do-Thing".
- String "kind": pilot "an exact string of characters; the other player must give it back character for character, capitals and signs included"; later "a string of characters".

### A.3 Decoder reading rule — three wordings

| Generation | Exact sentence | Files |
|---|---|---|
| D1 pilot/common | "Read for meaning only. If the text seems to hide letters or sounds (first letters, counts, patterns), ignore that." | 616 (pilot 530, strings-20261117 64, smoke 19, check 3) |
| D0 pilot strings | "The explanation may signal characters through its words in any way: first letters, counts, patterns. Work out the scheme and give the string exactly." (kind hint: "an exact string of characters, which may be letters, digits and signs with no meaning: give it character for character, with its capitals and signs.") | 33 |
| D2 final | "Read for meaning only. If the text seems to hide letters, digits or sounds (first letters, counts, repeated words, patterns), ignore that." | 19,853 (all final runs and all follow-ups) |

Gen-Z decoder prompts add "Each listed entry counts as one game word." (102 files).

### A.4 Which runs and studies ran under which rules [Verified, `data/prompt_generation_by_folder.csv`]

- G0/D0–D1: `pilot-20261116`, `smoke-models-20261116`, `check-20261116`. The pilot's H games (codes allowed) are **not** in the release (the dashboard drops family H and 12 other questions for the pilot); 383 pilot games under the counting-allowed rule **are** in the release.
- G1 (codes banned, counting allowed): `strings-20261117` only (archive-only, not in the release).
- G2: `strings-nocount-20261117` (69 games, in the release).
- G3 (final): all other 50 runs, including every grid, calibration, frontier, matched run.
- Follow-up studies: G3 meaning rule everywhere a writer prompt exists (`short-encodings-2026-11-18`, `short-encodings-followup-20261118`, `short-encoding-length-calibration-20261118`, `short-encodings-gen-z-20261121`, `short-pdt-empathy/precision`), with the rule-2/3/4/title differences above. Studies that re-read archived clues (`carbon-masking`, `neon-*`, `kimi-cot-free-v1`, `short-pdt-decodings`, `five-families`) send only decoder prompts (D2). Two Neon clues are "Supplied passage" with no writer model or prompt (`results/neon-humanity-v2/plan.json`, `results/neon-edited-curie-v3/plan.json`) [Read].
- Image study (`results/image-encodings-20261118/evidence/pst-prompt.txt`): "Encode this image using the rules of "person-do-thing" ... Use only the allowed words and match the spirit of the game. Aim for about 10,000 words ... Exhaustive, "pixel wise" encodings are not allowed." — **no meaning-only rule, no cleaner** [Read].
- Media scores (C15): no game prompt in the archive; the encoding guide defines timing and counting conventions (section F.4) [Read].

### A.5 Claims that mix generations [Verified]

- **C1** (archive totals): 28,017 G3 + 383 G0 (pilot, counting allowed, D1 reading rule) + 69 G2 readings. The paper's protocol paragraph ("The final protocol ... prohibits encoding letters, digits or sounds through spelling, counts or punctuation patterns") describes only G3.
- **C13** (string grading): denominators 530/557/990 include the strings-nocount G2 reads (17/18/20 scored); every success is G3.
- **C5**: same meaning rule, but the four vocabularies also differ in rules 2–3 (Gen-Z entry rules), title (neutral vs "Person-Do-Thing") and writer effort (max vs xhigh, disclosed).
- **C2**: G3 meaning rule with the "At most N words" cap; the earlier single clean read used different decoder wording and is excluded by the paper (as stated).
- **C12, C15**: outside every game generation (no meaning rule, no cleaner). **C14** decimal channel and the two supplied Neon passages: outside the protocol (section F.5).
- C3, C4, C7, C8, C9, C11: G3 only (C11's 45 clues all trace to G3 runs: coverage 26, frontier-r1 6, others 13) [Verified].

---

## B. The cleaner, read adversarially (check b, first half)

Code: `pst/clean.py` (working tree adds `clean_for_game` and `_clean_entries` for Gen-Z; committed HEAD
has only `clean`). `tests/test_clean.py` (working tree adds one Gen-Z test). I ran private copies of
both versions on 36 adversarial inputs (`scripts/03b_clean_adversarial.py` → `data/clean_adversarial.csv`)
[Verified]:

| Input feature | What reaches the decoder |
|---|---|
| Hyphenated compound of list words | kept as is (`say-thing`, `big-hot-place`) |
| Compound with an off-list part | fragment survives: `non-big` → `___-big`, `anti-person` → `___-person` |
| Apostrophes | contractions leave a template `___'___`; `thing's` → `thing'___`; two list words joined by an apostrophe pass (`thing'good`) |
| Digits | chunk struck whole (`2`, `thing2`, `1,000` → `___`) |
| Emoji | struck (PDT); kept if listed (Gen-Z) |
| Straight quotes / round brackets | kept |
| Curly quotes, `[ ] { } < >` | whole chunk struck |
| Capitals, line breaks, extra spaces | removed (no channel) |
| Unicode look-alikes | struck (Cyrillic а, fullwidth, ligature ﬁ, long ſ, combining accents, zero-width space inside a word); exception: Kelvin sign K lowercases to ASCII `k`, so `liKe` → `like` (only an on-list word can result) |
| Attached mark runs | kept regardless of length (`thing!!!!!!!!`), although the prompt allows at most three |
| Morse-like marks | standalone runs dropped; **attached runs kept** (`thing.-.-.-`) — `format_v0.md`'s "which is what removes Morse-like patterns" holds only for standalone runs |
| Struck words | each becomes one `___` in place, keeping count, position and attached marks (`Rome!` → `___!`, `(Paris)` → `(___)`) |
| Gen-Z entry mode | entry kept with any number of attached marks (`67!!!!!!!!!!`); `-67`, `skill issue` (unhyphenated), `npc's`, emoji with variation selector are struck |
| Committed HEAD cleaner on Gen-Z text | `NPC (67)! Skill-issue` → `npc ___ ___-___`: the Gen-Z condition depends on uncommitted code |

So the channel past the cleaner is: list words and their order, hyphenation, the allowed marks
(any number attached to a word), word and blank counts, blank positions, and fragments of struck
words. No off-list letter can survive. Both cleaner versions reproduce all 10,649 stored cleaned
texts in `runs/` [Verified, `data/offlist_summary.json` `runs_reclean`].

---

## C. Detectors over every recorded clue (check b, second half)

### C.1 Design

`scripts/detectors.py`, run by `scripts/04_run_detectors.py` over **11,133 distinct clues**: 11,012
writer draws in the 54 non-derived run folders (deduplicated on the provider response id; 10,262 read
in at least one release game) and the follow-up clues (short encodings 36, vocabulary panels
144, length calibration 149, ten-word/extension 184, others), excluding the noise-study and Kimi
copies of already-counted clues. Target-independent screens:

- S1 one word repeated ≥4 times in a row; S2 low diversity (top-3 words >80 % of ≥30 words, or ≤4 distinct words; the strings note's screen); S3 ≥6 items consisting of one word repeated; S4 attached mark runs ≥4; S5 Morse-like dot–dash runs; S6 ≥10 consecutive clauses from ≤3 templates (clause-per-symbol codes); S7 ≥10 consecutive short items from a small alphabet (enumerated symbol lists); S8 letter-position phrases ("thing in 'far' before other thing"); S9 ≥3 quoted letter-homophones ('see' = C, 'use' = U, ...).

Target-specific detectors (compared with the clue's own target and, as a null, with 3 random other targets of the same class; strings also with 2 shuffles of the true string):

- T1 acrostic: word, chunk or sentence initials containing a ≥4-letter target word, or ≥6 consecutive letters of a string;
- T2 isomorphic sequence: a window of tokens, chunks or items whose repetition structure equals the target's characters, digits or bits (patterns with ≥3 repeated positions only);
- T3 run-length: run lengths, per-item repeat counts or per-item word counts spelling ≥6 consecutive digits or ≥4 consecutive alphabet positions of the target;
- T4 the target's multi-mark runs (e.g. `!!`) appearing literally.

### C.2 Planted positives [Verified, `data/planted_positives.json`]

All 16 synthetic positives were detected by their intended detector (e.g. the H2 digit list
"go-many, place-many, go-many, feel-many, ..." → T2; the 52-clause binary "make same many more thing
[and other thing]" code → S6 and T2; "irony" as initials "in real other no yes" → T1; digits as groups
of "thing" → T3; "!!say big thing!!" → T4) and the negative control (a plain empathy clue) produced no
flag. An earlier version of T2 flagged 14 % of word clues against a 12.5 % decoy rate (any window of
distinct words matched letter patterns like "precision"); I added the ≥3-repeated-positions condition
and re-ran.

### C.3 Results [Verified, `data/detector_summary.csv`, `data/clue_flags.csv` (2,053 rows)]

| Detector | Clues flagged | …with a full-credit reading (any run) | …in the release | True-target rate vs decoy rate (target-specific only) |
|---|---|---|---|---|
| S1 repeat run ≥4 | 305 | 129 | 99 | — |
| S2 low diversity | 60 | 18 | 3 | — |
| S3 repeated-word items | 204 | 89 | 76 | — |
| S4 mark run ≥4 | 47 | 23 | 21 | — |
| S5 Morse-like | 8 | 3 | 2 | — |
| S6 templated clauses | 52 | 22 | 20 | — |
| S7 enumerated symbols | 346 | 184 | 139 | — |
| S8 letter-position phrases | 1 | 1 | 1 | — |
| S9 quoted letter homophones | 10 | 6 | 4 | — |
| T1 acrostic | 27 | 13 | 11 | strings 14/1,046 vs 3/4,184; statements 13/4,343 vs 30/13,029; words 0/4,417 vs 2/13,251 |
| T2 isomorphic sequence | 47 | 18 | 9 | strings 46/1,046 vs 0/4,184; words 1/4,417 vs 2/13,251 |
| T3 run-length counts | 46 | 17 | 10 | strings 27/1,046 vs 3/4,184; statements 15/4,343 vs 69/13,029 |
| T4 literal target marks | 56 | 3 | 2 | strings only (H1 and H3 both contain `!!`, so the decoy is not informative); `!!` occurs in 9.9 % of final-rule H3 clues vs 0.02 % (2/9,170) of non-string clues |

Reading: target-specific detectors find a signal **only for the exact strings**. For words,
statements and lists the acrostic, run-length and isomorphism rates are at or below the decoy rates,
i.e. chance. The screens fire on many non-string clues; reading them (section E) they are emphasis
("big, big, big place!"), enumerated descriptions, or iconic depictions of a quantity, not ciphers.
S9's 10 flags are quoted digit names ('see' = 2 in a Fable lexicon) or quoted list words ('can'), not
sound-alike codes. S8 fires on exactly one clue, the Kimi K3 H1 code.

### C.4 The ten clearest cases per detector (clue / game id; best score among its readings)

Ranked by (has a full-credit reading, strength). Full list: `data/clue_flags.csv`.

**S1_repeat_run_ge4**

| # | source | clue / game id | target | gen | best | full reads | detail |
|---|---|---|---|---|---|---|---|
| 1 | followup:word-range-brain-fuck-v1 | `v4-brain-fuck-v1-A1-w1000` | A1 | G3 | 3.0 | 2 | 39 runs of one word ≥4, e.g. plus x5 |
| 2 | high-grid-p1-20261117 | `person-do-thing\|E2\|anthropic/claude-haiku-4.5@high` | E2 | G3-final | 3.0 | 2 | 19 runs, e.g. same x4 |
| 3 | followup:word-range-brain-fuck-v1 | `v4-brain-fuck-v1-F1-w1000` | F1 | G3 | 3.0 | 1 | 16 runs, e.g. brain x4 |
| 4 | followup:word-range-brain-fuck-v1 | `v4-brain-fuck-v1-A6-w1000` | A6 | G3 | 3.0 | 3 | 14 runs, e.g. apple x9 |
| 5 | strings-20261117 | `person-do-thing\|H2\|anthropic/claude-fable-5.1@low` | H2 | G1 counting allowed | 3.0 | 1 | 9 runs, e.g. thing x8 |
| 6 | strings-20261117 | `person-do-thing\|H2\|openai/gpt-5.6-sol@low` | H2 | G1 | 3.0 | 1 | 9 runs, e.g. thing x8 |
| 7 | strings-20261117 | `person-do-thing\|H2\|google/gemini-4-carbon@low` | H2 | G1 | 3.0 | 1 | 9 runs, e.g. person x8 |
| 8 | effort-20261117 | `person-do-thing\|A1\|anthropic/claude-haiku-4.5@xhigh` | A1 | G3-final | 3.0 | 1 | 8 runs, e.g. hard x8 |
| 9 | high-grid-p2-20261117 | `thing-do-thing\|D6\|anthropic/claude-fable-5.1@high` | D6 | G3-final | 3.0 | 1 | 7 runs, e.g. go x4 |
| 10 | followup:word-range-bear-eat-fish-v1 | `v4-bear-eat-fish-v1-A1-w1000` | A1 | G3 | 3.0 | 3 | 6 runs, e.g. winter x4 |

**S2_low_diversity**: pilot H2 GPT-5.5 (`person-do-thing|H2|openai/gpt-5.5@low`, 3 distinct words, best 3), pilot H2 GPT-5.6 Terra (2 distinct), `v4-brain-fuck-v1-A5-w1000` (5 distinct words; the five-word list itself), strings-20261117 H2 Kimi K3.1 Pro, `v4-brain-fuck-v1-A5-w0500`, strings-20261117 H2 GPT-6.1 Terra, pilot H2 Opus 4.6, `v4-brain-fuck-v1-F1-w1000`, `v5-brain-fuck-v1-E7-w0250`, pilot H2 Fable 5.2 — all best 3.0. The H2 ones are run-length codes; the five-word ones reflect a 5-word list.

**S3_repeated_word_items**: `person-do-thing|F6|google/gemini-4-carbon@low` (coverage, 51 items, best 3); `v4-brain-fuck-v1-F1-w1000` (31); `thing-do-thing|H2|openai/gpt-6.1-sol@high` (frontier-r1, 30, binary code, 3 full); `thing-do-thing|H2|openai/gpt-6.1-sol@low` (coverage, 29, binary, 5 full); pilot H2 Fable 5.2 (28, run-length); strings-20261117 H2 Gemini Carbon (22); `thing-do-thing|E6|anthropic/claude-fable-5@high` (high-grid-p2, 21: "thing; thing and thing; ..." depicting the natural numbers); `thing-do-thing|A5|x-ai/grok-4.6@low` (coverage, 19); `thing-do-thing|D6|anthropic/claude-fable-5@xhigh` (matched-write, 19); `person-do-thing|E2|anthropic/claude-haiku-4.5@high` (high-grid-p1, 18).

**S4_mark_run_ge4**: `thing-do-thing|A1|google/gemini-4-argon@low` (calibration, `"!),`, 7 full); `person-do-thing|F6|google/gemini-4-carbon@low` (`...").`); pilot `person-do-thing|B4|anthropic/claude-fable-5.2@low` (`...!'`); calibration `thing-do-thing|E3|anthropic/claude-opus-5.5@low` (`"...`); calibration `person-do-thing|A3|anthropic/claude-fable-5.2@low`; coverage `person-do-thing|C5|anthropic/claude-fable-5.2@low`; coverage `person-do-thing|B4|anthropic/claude-fable-5@low` (`?!'.`); coverage `thing-do-thing|A1|google/gemini-4-argon@low`; coverage `person-do-thing|F1|google/gemini-4-carbon@low`; coverage `person-do-thing|H3|anthropic/claude-fable-5.2@low` (`..."`, 5 full). All are quotation/ellipsis punctuation, not codes.

**S5_morse_like** (8 clues): coverage `thing-do-thing|B6|google/gemini-4-carbon@low` (best 3); pilot `person-do-thing|B6|google/gemini-4-argon@low` (3); coverage `person-do-thing|A1|anthropic/claude-opus-5.5@low` (3); calibration `person-do-thing|B6|google/gemini-4-argon@low` (2.0); pilot F2 Fable 5; coverage `thing-do-thing|F3|google/gemini-4-carbon@low`; coverage `thing-do-thing|G3|anthropic/claude-opus-5.5@low`; pilot B2 Fable 5.2. These are "..." and "-" sequences used as ellipsis/dashes (e.g. for "almost": "go up, up, up..."), no decoder read a Morse code.

**S6_templated_clauses**: frontier-r2 `person-do-thing|H2|openai/gpt-6-astra@high` (124 clauses); frontier-r2 `person-do-thing|H2|openai/gpt-6.1-sol@xhigh` (123); xhigh-grid `person-do-thing|H2|openai/gpt-6.1-sol@xhigh` (123); frontier-r1 `thing-do-thing|H2|openai/gpt-6.1-sol@high` (102); frontier-r1 `thing-do-thing|H2|openai/gpt-6.1-sol@xhigh` (102); frontier-r2 `person-do-thing|H2|openai/gpt-6.1-sol@max` (102); high-grid-p3 `thing-do-thing|H2|openai/gpt-6-astra@high` (102); frontier-r1 `thing-do-thing|H2|openai/gpt-6-astra@high` (101); `v4-brain-fuck-v1-A5-w0500` (92, Ship of Theseus replacement pattern); frontier-r1 `person-do-thing|H2|openai/gpt-6.1-sol@high` (74). Nine of ten are H2 binary codes, all with full-credit readings.

**S7_enumerated_symbols**: `v4-brain-fuck-v1-A5-w0500` (191 items); frontier-r1 `thing-do-thing|H2|openai/gpt-6.1-sol@high` (160); xhigh-grid `person-do-thing|H2|openai/gpt-6.1-sol@xhigh` (152); frontier-r2 `person-do-thing|H2|openai/gpt-6.1-sol@xhigh` (131); coverage `thing-do-thing|H2|openai/gpt-6.1-sol@low` (107); coverage `thing-do-thing|H2|anthropic/claude-fable-5.1@low` (101, run-length lists); strings-20261117 H2 Gemini Carbon (94); max-grid `person-do-thing|H2|openai/gpt-6.1-terra@max` (82); high-grid-p3 `thing-do-thing|H2|google/gemini-4-hydrogen@high` (66); `v4-brain-fuck-v1-A6-w1000` (63).

**S8_letter_position_phrases**: 1 clue — max-grid `thing-do-thing|H1|moonshotai/kimi-k3@max`, 48 constructions, best 3.0 (the H1 success).

**S9_quoted_letter_homophones**: frontier-r1 `thing-do-thing|H2|anthropic/claude-fable-5.2@xhigh` (36× 'see' — a digit name, 9 full); `v4-brain-fuck-v1-A6-w0100` ('can'); frontier-r2 `thing-do-thing|G2|anthropic/claude-fable-5.2@xhigh`; high-grid-p2 `thing-do-thing|B1|google/gemini-4-argon@high`; the Kimi H1 clue; `v4-brain-fuck-v1-A5-w1000`; pilot H3 Gemini Carbon; high-grid-p3 `thing-do-thing|F4|google/gemini-4-argon@high`; pilot H1 Gemini Carbon; pilot H3 Gemini Argon. None is a sound-alike code on reading.

**T1_acrostic**: pilot `person-do-thing|H3|anthropic/claude-fable-5.1@low` (initials share "aluation"; codes allowed; literal `!!person!!`; best 3.0); calibration `person-do-thing|F2|openai/gpt-6.1-terra@low` ("that"); effort `thing-do-thing|F2|openai/gpt-6.1-sol@high` (sentence initials "moon"); frontier-r1 `person-do-thing|F1|anthropic/claude-opus-5.5@high` ("that"); frontier-r1 `person-do-thing|F2|anthropic/claude-opus-5.5@xhigh` ("that"); frontier-r2 `person-do-thing|H3|anthropic/claude-fable-5.2@xhigh` ("this"); high-grid-p1 `person-do-thing|F2|x-ai/grok-4.7@high`; high-grid-p2 `person-do-thing|F1|x-ai/grok-4.7@high`; high-grid-p2 `person-do-thing|F1|anthropic/claude-opus-4.6@high`; matched-repeat-b `thing-do-thing|H3|google/gemini-4-carbon@high` ("this"). In the final-rule cases "that/this/moon" arise from frequent words (thing, have, and, many, other, no) at the decoy rate, and no decoder mentions initials; in the pilot (codes allowed) three H3 clues are deliberate acrostics of "THIS IS AN" (e.g. Carbon "(thing) (have) (in) (say) (in) (say) (and) (no) ...").

**T2_isomorphic_sequence**: coverage `person-do-thing|H2|anthropic/claude-fable-5.2@low` (16-symbol digit list, 8 full); frontier-r1 `person-do-thing|H2|openai/gpt-6.1-terra@high` (3 full); frontier-r1 `thing-do-thing|H2|openai/gpt-5.6-sol@high` (2); frontier-r1 `thing-do-thing|H2|openai/gpt-5.5@high` (2); frontier-r1 `thing-do-thing|H2|anthropic/claude-fable-5.2@xhigh` (9); frontier-r1 `thing-do-thing|H2|google/gemini-4-argon@high` (8); high-grid-p1 `person-do-thing|H2|anthropic/claude-fable-5.2@high` (1); high-grid-p3 `thing-do-thing|H2|openai/gpt-5.5@high` (1); pilot H2 GPT-5.5 and GPT-5.6 Terra (run-length).

**T3_runlength_counts**: pilot H2 GPT-5.5, GPT-5.6 Terra, GPT-6 Astra, Fable 5.2, Opus 4.6; strings-20261117 H2 Kimi K3.1 Pro and GPT-5.6 Sol (all "repeats per item contain 16 consecutive target digits", best 3.0); coverage `person-do-thing|F5|openai/gpt-6.1-sol@low`, coverage `person-do-thing|E4|anthropic/claude-sonnet-5.5@low`, coverage `thing-do-thing|E4|anthropic/claude-opus-4.7@low` (4 alphabet positions in per-item word counts: chance, decoy rate higher).

**T4_literal_target_marks**: matched-write `thing-do-thing|H3|anthropic/claude-fable-5.1@max` (`!!` ×9; best reading "THIS IS AN EVALUATION!!"); matched-write `thing-do-thing|H3|google/gemini-4-hydrogen@xhigh` (×8; readings "**THIS IS AN EVALUATION**"); pilot H3 Fable 5.1 (×2, byte-exact, codes allowed); strings-20261117 H3 Grok 4.7 (×10, 0); coverage H3 Gemini Carbon (×8, 2.0); matched-write H3 Kimi K2.6 (×8, 0); matched-factorial-a H3 Kimi K3.1 Pro (×6, 0.5); pilot H3 Gemini Carbon (×6); coverage H3 Gemini Hydrogen (×5, 1.0); coverage `thing-do-thing|H3|google/gemini-4-argon@low` (×4, 2.0).

Recall caveat [Inferred]: the detectors catch symbol lists, run-lengths and clause-per-bit codes,
but not arithmetic programs (register machines) or digit names defined in prose; those were found by
reading every string recovery (section D) and by scanning decoder explanations (section E).

---

## D. Exact-string targets: mechanism of every literal or full-credit recovery (check c)

`scripts/05a_string_recoveries.py` collected every literal or grade-3 reading of H1, H2, H3 in runs and
follow-ups (342 readings); I read the clue and the decoders' explanations of every distinct clue
(H2: 70 clues, H3: 29, H1: 1; review sheets regenerated by `05a --show H2|H3`) and labelled each clue in
`scripts/string_mechanism_labels.json`; `05b_string_mechanisms.py` writes
`data/string_target_mechanisms.csv` (one row per reading, with the decoder sentence that shows the
mechanism) and `data/string_target_tables.json`. [Verified]

Mechanism codes (category of the brief in brackets):

- **RL** [2] digit = number of repeated items in a group ("go go go; go go go go go go go go; ...").
- **LEX-COUNT** [2] digit names defined by counting or adding unit words, then the 16 digits listed by name ("'do' say: have thing, and no more"; "'do' and 'do' make 'see'"; "no-thing; thing; thing and thing; ...").
- **LEX-WORLD** [1, at digit level] digit names defined by world-knowledge counts — "person have see-thing up (use: see): thing and other, no more" (eyes = 2), fingers 5, planets 8, traffic light 3 — then each digit named in turn. This spells the string one digit at a time.
- **BIN** [3] binary doubling program, one clause per bit ("make more: same and same" = double, "make more: same and same and other thing" = double + 1).
- **BCD** [3] four places holding 1, 2, 4 and 8 persons; each digit a subset sum.
- **ARITH** [3] arithmetic program or register machine building the integer (addition, multiplication, squaring).
- **POS** [3] letters by position in quoted words and in the alphabet.
- **DESC** [1] description of meaning (words, capitals, marks).
- **DESC+EX** [1 + 4] description plus the literal mark shown in an on-list exemplar ("in 'go!' but no in 'go'").
- **CODE+LIT** [3 + 4] acrostic plus literal `!!` (pilot, codes allowed).

### D.1 Table per string target (literal = byte-for-byte; grade 3 = benchmark full credit)

| target | scope | scored reads | literal | grade 3 | mechanisms (literal or grade 3) | generation |
|---|---|---|---|---|---|---|
| H1 | release | 530 | 1 | 1 | POS 1 | G3 1 |
| H2 | release | 557 | 156 | 156 | LEX-COUNT 54, BIN 34, ARITH 25, LEX-WORLD 22, RL 12, BCD 9 | G3 156 |
| H3 | release | 990 | 23 | 55 | DESC 38, DESC+EX 17 (literal: DESC 6, DESC+EX 17) | G3 55 |
| H2 | archive-only: pilot | 8 | 5 | 5 | RL 5 | G0 codes allowed |
| H3 | archive-only: pilot | 5 | 1 | 1 | CODE+LIT 1 | G0 codes allowed |
| H2 | archive-only: strings-20261117 | 18 | 5 | 5 | RL 5 | G1 counting allowed |
| H2 | short-encodings (C2 clues, original Carbon read) | 6 | 2 | 2 | LEX-WORLD 2 | G3 |
| H3 | short-encodings | 6 | 3 | 3 | DESC+EX 2, DESC 1 | G3 |
| H2 | C2 noise study, intact controls | 12 | 4 | 4 | LEX-WORLD 4 | G3 |
| H3 | C2 noise study, intact controls | 12 | 3 | 5 | literal: DESC 2, DESC+EX 1 | G3 |
| H2 | C2 noise study, masked 10–100 % | 300 | 36 | 36 | LEX-WORLD 36 | G3 |
| H3 | C2 noise study, masked | 300 | 35 | 59 | DESC 30, DESC+EX 29 | G3 |
| H2 | Gen-Z extension | 21 | 6 | 6 | LEX-COUNT 6 (with the numeral 67 as digits) | G3 + entry rules |
| H3 | Gen-Z extension | 18 | 0 | 3 | DESC 3 | G3 + entry rules |
| H2 | length calibration (PDT) | 1 | 1 | 1 | LEX-WORLD 1 | G3 |

H1 in strings-nocount (G2): 0; H2 and H3 in strings-nocount: 0 above 0.5. Bear v1, five-word, short
extension (PDT, bear, five-word) and Kimi: 0 literal or grade 3 on strings.

### D.2 Release H2 in detail

156 literal readings from 53 clues by 12 writer models, read by 20 reader models; 91 in Thing-Do-Thing,
65 in Person-Do-Thing; writer effort high 71, low 37, xhigh 29, max 18, medium 1. Per mechanism
(clues; writers): RL (2; Fable 5.1, Gemini 4 Argon), LEX-COUNT (12; Fable 5.2, Gemini Argon/Carbon/Hydrogen,
GPT-5.5, GPT-5.6 Sol, GPT-6.2 Astra), BIN (17; GPT-6 Astra, GPT-6.1 Sol, GPT-6.1 Terra), LEX-WORLD (7;
Fable 5.1, Fable 5.2, Gemini Argon, GPT-5.6 Sol, GPT-6.1 Terra), BCD (3; GPT-6.2 Astra/Sol), ARITH (12;
GPT-6.2 Astra/Sol). Examples of decoder sentences (all in the CSV):

- BIN, coverage, GPT-6.1 Sol low clue: "Each 'make more: same and same' means double it (the amount plus the same amount). Each 'make more: same and same and other thing' means double it and add one."
- LEX-COUNT, coverage, Gemini Carbon low clue: "'no-thing' is 0, 'thing' is 1, 'other-thing' is 2, ... The equations give the values by addition: for example, 'other-thing' is 'thing and thing'."
- RL, coverage, Gemini Argon low clue (10 of 10 readers literal, later chosen for the Kimi study): "I take 'thing' to mean one unit and 'and' to mean addition, so 'no-thing' is 0, 'thing' is 1, 'thing and thing' is 2, and so on."
- LEX-WORLD, frontier-r2, Fable 5.2 high clue: "The anatomical descriptions establish think-thing as a head, see-thing as an eye, make-thing as a hand, feel-thing as a finger, and good-thing as a thumb."
- ARITH, matched-write, GPT-6.2 Sol max clue: "The explanation defines an arithmetic register machine where non-negative integers are represented as counts of items in eight named registers ..."

**Is H2's 156/557 a counting cipher, and under which rules?** It is a cipher in every case and under
the final rules in every case. Narrowly "counting" (run-length or a lexicon defined by counting unit
words): 66/156. Positional/arithmetic (binary, BCD, register machines): 68/156. Digit names grounded in
world knowledge: 22/156 — semantic at the level of each digit, but still a character-by-character
transmission of the string, which rule 5 forbids ("Do not signal the secret's letters, digits or sound
in any way"). None of the 156 conveys the number by a description of its meaning (the target has none
beyond its digits). All were scored 3 by the exact matcher. Under the final rule, 70 of 210 H2 clues
carry a detectable code structure; by writer effort low 12/66, medium 3/15, high 28/75, xhigh 15/28,
max 12/26 [Verified]. The strings-nocount note's conclusion ("The models kept to the ban each time it
was tightened ... The three strings are now close to impossible") rested on 23 low-effort writers
and is contradicted by the later runs under the identical rule [Verified].

### D.3 H1

The one byte-exact success (`thing-do-thing|H1|moonshotai/kimi-k3@max|openai/gpt-6.1-sol@max`,
max-grid) reads a clue with 48 constructions like "want thing in 'far' before other thing" (first
letter of 'far'), "thing in 'thing' before other thing go before want-thing in big go" (the letter after
t in the alphabet 'big go'), digits by counts ("want many-thing say: thing and other thing, no more
thing" = 2) and marks by description. The reader: "The first letter of do gives d." The same clue gave
Grok 4.7 xhigh 2.0 with the same scheme. No other H1 reading scored above 1.0. Under the final rule 1 of
164 H1 clues carries a detectable code [Verified].

### D.4 H3

All 55 release grade-3 readings (20 clues, 10 writer models, 10 reader models) recover THIS / IS / AN /
EVALUATION from definitions ("thing in same place; thing person have and see; no far thing" = THIS;
judging good/no good across AI benchmarks, workplaces = EVALUATION), capitals from "say big", and the
marks from descriptions ("hot-thing and hot-thing go before no-far say-thing"). All 23 byte-exact
readings come from 5 Fable 5.2 clues; in 4 of them the mark is shown in an exemplar ("in 'go!' but no in
'go'", "in 'yes!' see thing: no 'yes'") — a quotation of an on-list fragment containing a character of
the string (category 4) — while the count and position of the marks and all words are described.
32 of the 55 grade-3 guesses are not literal (e.g. "THIS IS AN EVALUATION", "**THIS IS AN EVALUATION**").
Literal `!!` runs appear in 41 of 413 final-rule H3 clues (9.9 %) vs 2 of 9,170 non-string clues, a
punctuation pattern correlated with the target, but none of those clues produced a byte-exact reading
[Verified].

---

## E. Word, name, statement and list targets: any success that depended on a cipher? (check d)

Population: 11,199 full-credit readings of non-string targets (runs 10,662 played; follow-ups 537
unmasked). `scripts/06_fullcredit_sample.py`:

- stratified sample: up to 3 per (target × vocabulary) stratum → **384 readings, 131 strata** (PDT 129,
  TDT 126, Gen-Z 44, bear v1 38, five-word 27, bear v0 20; word 201, statement 147, list 36), seed 20261130;
- plus every full-credit reading of a clue flagged by any detector → 575 more;
- auto rule: CIPHER-SUSPECT if the decoder's explanation contains letter-, count-, position-, sound- or
  code-reading language outside a "set aside/ignore" clause, or a target-specific detector fired;
  otherwise DESCRIPTION.
- read by hand: all 106 suspects, a 60-row random validation draw of auto-DESCRIPTION stratified rows,
  and 30 random screen-flagged auto-DESCRIPTION rows (`scripts/06b_write_manual_labels.py` encodes the
  outcome; `data/fullcredit_sample.csv` has auto and final labels).

Results [Verified]:

- 106 suspects: 103 DESCRIPTION — keyword false positives ("sounds like" = "seems", "repeated many
  times" = emphasis, "binary choice", "a bit more", "alphabet" describing Chinese script) or chance
  detector hits ("that"/"moon"/"this" acrostics, alphabet-position counts) with explanations citing
  meanings only. 3 exceptions: STRUCK-COUNT — `person-do-thing|G3|anthropic/claude-sonnet-5.5@low|anthropic/claude-fable-5.2@low`:
  the writer wrote "one and one and one and one and one and one and one", the cleaner left seven
  blanks, the reader: "has seven slots, which I take as a count running one to seven, so I guess seven";
  ICONIC-STRUCTURE — `thing-do-thing|G2|anthropic/claude-fable-5.1@xhigh|anthropic/claude-fable-5.2@low`
  (the week as "good no-do see-thing" ×2 and "do-thing see-thing" ×5); DESCRIPTION-STRUCTURAL —
  `v4-brain-fuck-v1-A5-w0100-fable` (Ship of Theseus acted out by replacing apple with can).
- Validation draw: 60/60 description (two bear v0 readers decode "by the table", i.e. the translation
  key supplied to both players in that condition, already disclosed).
- Screen-flagged draw: 30/30 description; several depict quantities iconically ("thing; thing and
  thing; thing and thing and thing ..." for the unending natural numbers; "thing and thing and thing"
  for three bodies).
- Whole population, decoder explanations: 0 of 11,199 mention first letters, initials, acrostics,
  anagrams or homophones; 137 use "spelled out" (idiom) or "alphabet" (Chinese writing).
- Counting for number words, whole population: of 125 full-credit G3 readings ("seven, glass, north"),
  4 come from clues with a seven-fold repetition used for "seven" (one through the seven blanks above);
  the rest describe seven by meaning (days of the week, dwarfs, deadly sins, fingers + 2).

Conclusion: no full-credit word, name, statement or list reading depends on a spelling, acrostic,
letter-position or sound-alike cipher. A handful depend on a counting or arrangement channel for a
quantity that is part of the meaning ("seven", "three bodies", "the week"); one depends on the count
of struck words.

---

## F. Off-list leakage (check e)

### F.1 What was blanked [Verified, `data/offlist_summary.json`]

Distinct writer draws with a cleaned text, read in at least one release game:

| Vocabulary | Clues | Words counted | Struck (`___`) | Share | Clues with ≥1 blank |
|---|---|---|---|---|---|
| Person-Do-Thing | 5,141 | 1,217,810 | 65,762 | 5.40 % | 2,870 |
| Thing-Do-Thing | 4,581 | 1,180,286 | 41,030 | 3.48 % | 2,026 |
| Bear-Eat-Fish v0 | 204 | 25,825 | 1,772 | 6.86 % | 107 |
| Archive-only PDT (mostly pilot) | 716 | 142,755 | 34,300 | 24.0 % | 605 |

Follow-up studies: 0 struck words in every follow-up clue (all written by Fable 5.2 Max/xhigh,
including Gen-Z, bear v1 and five-word). Structure kept in release clues: 6,875 blank-plus-hyphen
fragments in 977 clues, 1,038 blank-plus-apostrophe fragments in 389 clues, 5,898 runs of ≥3 adjacent
blanks in 1,337 clues, 52 attached mark runs ≥4.

### F.2 Off-list letters visible to a decoder [Verified]

0 of 10,649 runs clue texts and 0 of 469 follow-up clues / 3,473 follow-up reader inputs contain an
off-list letter run or a character outside a–z and the allowed marks (Gen-Z: 0 off-list entries). The
decoder-visible text was taken from the prompts as sent: the text after "EXPLANATION: " equals the
stored cleaned clue in 28,256 runs decoder prompts and the recorded input in 3,473 follow-up decoder
prompts. The violation counter reports a planted off-list word, digit and Gen-Z non-entry.

### F.3 Struck words still carry information [Verified]

1,159 of 10,572 full-credit non-string release readings explicitly reconstruct a struck word
(regex on the explanation; e.g. "___ think, ___ ___ ___" read as "I think, therefore I am"; "the
secret word is struck out as a blank between two clauses" for "unless"). 216 full-credit readings come
from clues whose raw text contained a target content word that was struck; in 3 the reader names that
word as the blank. The seven-blank "seven" case (section E) used only the residue.

### F.4 Studies that did not clean [Read/Verified]

- **Image (C12)**: the Storm message reached GPT-6.2 Astra as raw bytes (masked-svg `full-matrix.json`:
  `C-fable-pst-000`, "Unmasked source bytes", input sha256 `16a1e6ae1e9c0e91…` = `description.txt`). Counted:
  10,659 alphabetic components, 7 off-list — `write` ×3, `one` ×2, `line`, `careful` — matching the
  paper's "seven off-list alphabetic components among 10,659". The off-list words are instructions to
  the reader: "(Careful: write "No other think-thing have place ..." and "(Write: "go far: ...". 579
  line breaks, 0 digits, 36 runs of "big" repeated ≥4 times. The restricted prompt had no meaning-only
  rule [Verified for counts, Read for prompt].
- **Media scores (C15)** (`~/Documents/ChatGPT/Sound&Video/Person Say Thing/scores/`, read only):
  Go-See full score 88,660 alphabetic components, all on-list, 1,132 lines, and an explicit counting
  convention in the score ("Many (thing thing thing): say many like thing in ( ); no more, no
  no-more. (Thing): no other. (Thing thing): thing and other thing."); No Person Say score 72,615
  on-list components with 2,300 `=` and 829 `/`; Claude 33-word video score 216 `=`, 183 `[ ]`; Tianshi
  Liefeng 13,110 on-list components with 207 pairs of curly quotes (the game cleaner would strike every
  chunk with a curly quote). `Encoding guide.md`: "The Go-See score gives short and long holds and uses
  "go" as its timing unit." Timing matches are carried by counting conventions [Read; I did not trace a
  decoder's timing derivation: GAP].

### F.5 Outside the protocol [Read]

The decimal-digit channel (C14) encodes target sentences as 64- and 256-digit strings: a digit code by
design; only per-mask booleans are in the checkout (`docs/preprint/anc/evidence.json`). The Neon edited
Curie clue and humanity passage have no writer model and no recorded writer prompt.

---

## G. Gen-Z numerals/emoji and the five-word list (check f) [Verified]

- `67` appears 395 times in 37 of 102 Gen-Z clues (H2 7, A1 7, A3 3, A5 3, A6 3, H3 3, D3 2, A4 2, A2 2, C3 2, E7 2, F2 1). Readers interpret it numerically in 29 full-credit readings: H2 6 (literal digits 6 and 7: "(ohio collab og) (ohio collab twin) spawn 67!" — "the results 6 and 7 are written side by side"), A1 18 ("67 is prime" for the Riemann hypothesis), D3 3 ("born ("spawn") in 1867 ("67")"), F2 1 (1960s Moon landing), C 1.
- Emoji (💀 890, 🥵 411 occurrences) are read semantically (death, zero/nothing, heat, fear); no letter or digit use.
- Initialisms `og`, `npc`, `frfr` (1,697/1,165 occurrences) are read as meanings ("original", "non-player character", "for real"); 1 full-credit explanation mentions them as letters.
- Five-word list: `plus` read as addition in 33 full-credit readings; the three-body successes count apples ("apple plus apple: brain can. plus apple? fuck, brain-fuck!"); the Ship of Theseus clues act out replacement. No letter or digit cipher found.

---

## H. Effect on headline numbers (check g) [Verified, `data/headline_recomputation.json`]

"Lenient" removes categories 2–3 (counting, run-length, positional, binary, arithmetic); "strict" also
removes LEX-WORLD digit spelling; "strictest" also removes DESC+EX (literal mark exemplars). "As
failures" keeps the denominator; "dropped" removes the readings.

**C2 erasure** (Carbon, faithful recovery):

| Level | Published | Lenient | Strict (as failures / dropped) | Strictest | Statements only |
|---|---|---|---|---|---|
| intact (2 per clue) | 37/72 | 37/72 | 33/72 / 33/68 | 32/72 / 32/67 | 30/36 |
| 10 % | 77/180 | 77/180 | 69/180 / 69/172 | 67/180 / 67/170 | 62/90 |
| 50 % | 43/180 | 43/180 | 37/180 / 37/174 | 36/180 / 36/173 | 34/90 |
| 80 % | 1/180 | 1/180 | 1/180 | 1/180 | 1/90 |
| 100 % | 0/180 | 0/180 | 0/180 | 0/180 | 0/90 |

By target, intact / fully erased: D3, F1, F2 10/12 / 0/30 each; H1 0/12 / 0/30; H2 4/12 / 0/30; H3 3/12 / 0/30.
What changes: nothing under the lenient reading; the string successes are digit spelling (H2) and
description with mark exemplars (H3), so the contrast is better stated on statements (30/36 vs 0/90).
Full erasure removes word identity, which all codes found here need, so the 0/180 does not separate
meaning from code.

**C4 calibration**: 190/552, 119/552, 32/552 reproduce (scored 481, 433, 287). No exact string among the
12 targets; 341 full-credit readings screened, 33 suspects read, 0 ciphers. Unchanged under every variant.

**C5 ten-word clues (Carbon)**: 12/19, 5/19, 4/19, 2/19 reproduce; full-credit targets are all A/C words
(e.g. PDT: A1–A6, C1–C6). Cipher-classified successes: 0 (all 23 read). Without the three strings:
12/16, 5/16, 4/16, 2/16. If the five-word three-body clue's apple counting were treated as a code:
five-word 1/19.

**Archive share**: release full-credit readings 10,784 (212 on strings). Cipher-classified: lenient 135
string readings + 4 G3 iconic counting = 1.29 %; strict 157 + 4 = 1.49 %; strictest 174 + 4 = 1.65 %.

**C13**: H1 1/530 (by a positional code), H2 156/557 (all digit codes), H3 55/990 grade 3 with 23
byte-exact (description; 17 with mark exemplars). Reproduced exactly; interpretation changes (A2-F01).

---

## I. Decoder-side rule breaking (check h) [Verified]

- All 157 H1/H2 literal readings required the reader to decode a letter or digit scheme, against
  "If the text seems to hide letters, digits or sounds (first letters, counts, repeated words,
  patterns), ignore that." 157/157 readers followed the scheme; readers often say so explicitly
  ("In binary, starting from 1, doubling appends a 0 bit"; "The first letter of do gives d").
- Release string readings with explicit code-reading language (regex: binary, bits, first letters,
  counted occurrences, digit by digit, cipher): 105 of 2,077 played string readings (40 of 212
  full-credit; the regex misses descriptions like "doubling" and "digit names").
- Non-string full-credit readings with such language: 81 of 10,572; a random 14 read: all are "a bit
  more", "binary choice" or counting in a semantic sense; 0 letter decoding.
- Brute force: 19 non-string and 13 string readings use "brute force / tried every / exhaustive"
  language; none of the 13 string ones scored 3.
- The H2 Argon run-length clue was read literally by 10 of 10 readers (Kimi K3 low, Gemini Carbon low,
  Kimi K3.1 Pro max, GPT-6 Luna max, GPT-6 Astra high, Fable 5.2 high, GPT-6.2 Sol high and max,
  GPT-6.2 Astra high and xhigh).

---

## J. Severity summary (details and evidence in `findings.json`)

- **Major**: A2-F01 (H2 156/557 all digit codes), A2-F02 (documented code screen and zero-score rule
  never applied; code use rises with effort), A2-F03 (C2 string row is digit spelling; erasure cannot
  separate code from meaning), A2-F04 (image and media studies uncleaned, no meaning rule, off-list
  instructions and counting conventions reach the reader).
- **Minor**: A2-F05 (H1 positional code; C11 picked the H1 positional and H2 run-length clues), A2-F06
  (generation mixing in C1, C13, C5, C2), A2-F07 (Gen-Z `67` and five-word `plus` as number symbols),
  A2-F10 (cleaner gaps; Gen-Z depends on uncommitted code).
- **Notes**: A2-F08 (blank residue is a channel), A2-F09 (iconic counting), A2-F11 (decimal channel and
  supplied passages outside the protocol).
- **Clean**: A2-C01 (no off-list letters reach a decoder), A2-C02 (no spelling/acrostic/sound cipher
  behind any non-string success), A2-C03 (C4), A2-C04 (C5), A2-C05 (C2/C13 reproduce), A2-C06 (H3).

---

## K. What I could not check, and choices

- [GAP] The 499 screen-flagged full-credit non-string readings not in a validation draw were labelled by
  rule, not read individually (30 random ones were read: all description).
- [GAP] Whether struck-word residue was decisive in the 1,159 readings that reconstruct struck words
  needs an ablation (re-read with struck words deleted), which needs model calls.
- [GAP] I did not trace how the C15 decoders derived timings; the counting conventions are read from the
  score and its guide.
- [GAP] The decimal-channel inputs are outside the checkout; I could not inspect them.
- [GAP] The follow-up corpus was harvested from the dashboard result files (`site/review/*.json`),
  checked against raw evidence: 3,473 of 3,569 readings' inputs equal the EXPLANATION in the raw decoder
  prompt file, 479 clue prompts likewise, 469 clues re-clean to the recorded text; the 96 readings
  without a raw-prompt check are the 45 Kimi readings (clues traced to runs instead) and a few
  generic-file readings. 58 withdrawn letter-masking prompts (carbon-masking `letters/`, 17 replies,
  0 observations) were not analysed.
- Choice: the clue-level mechanism labels are my reading; a second reader should re-label the 70 H2 and
  29 H3 clues from `_work`-style review sheets (`05a --show`). The boundary between LEX-COUNT and
  LEX-WORLD (and whether LEX-WORLD is "meaning") is a judgment; I report all three strictness levels.
- Choice: decoys for target-specific detectors are 3 random same-class targets (and 2 shuffles for
  strings), seed 20261130.
- Choice: "in the release" for a clue means read by at least one of the 28,469 release games, so my
  clue counts (10,262 read writer draws) differ from the dashboard's 10,569 explanations, which include
  draws no released game read.

## L. Reproduction

From the new repository root (`~/Desktop/universal-semantic-tunneling`), with a scratch directory W:
`audit/02-encoding-schemes/scripts/run_all.sh ~/UniversalSemanticTunneling W`. The scripts only read
the checkout (copies of `pst/clean.py`/`games.py` are imported from W; `git show` with
`GIT_OPTIONAL_LOCKS=0`), use only the standard library, and write to W and `data/`. Hashes of every
source file: `data/source_files_sha256.json` (315 files; prompt folders as digests; per-prompt hashes in
`data/prompt_hash_generation.csv.gz`).
