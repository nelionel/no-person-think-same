#!/usr/bin/env python3
"""What was done about each audit finding. Writes audit/dispositions.json.

Kept as a script so that each decision sits on a few lines next to its finding id and can be reviewed in a diff.
Each entry is (status, what is true now, where), with where a list of (file, a phrase quoted from it).
tools/build_issues.py fails if a file is missing or no longer contains its phrase.

Statuses (tools/build_issues.py defines them):
  fixed       the data, a check, the website or a document in this repository changed because of the finding
  stated      the limit is stated in this repository where the result is reported (the phrase quotes it)
  withdrawn   the first draft made a claim that this repository does not make anywhere
  listed      recorded only; it bears on no claim made here
  open        needs new data or a decision by the author

    python3 -B tools/_internal/dispositions_src.py && python3 -B tools/build_issues.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATUSES = ("fixed", "stated", "withdrawn", "listed", "open")

GAME = "evals/game/README.md"
CROSS = "evals/cross-developer/README.md"
ERASURE = "evals/erasure/README.md"
SAME = "evals/same-developer/README.md"
NOREAS = "evals/no-reasoning/README.md"
NARROW = "evals/narrow-channel/README.md"
STRINGS = "evals/strings/README.md"
RATINGS = "evals/ratings/README.md"
EFFORT = "evals/effort/README.md"
OTHER = "evals/other-studies/README.md"
HUMANS = "evals/humans/README.md"
GLOBAL = "data/analysis/global/README.md"
ROBUST = "data/analysis/robust/README.md"
BIB = "audit/10-references/references.verified.bib"
MULTIMEDIA = "data/studies/multimedia-exploratory/README.md"

D = {
    # ---- 01 what reached the reader ---------------------------------------------------------------------
    "A1-F01": ("stated", "The 552 assignments of the keyed bear list are flagged and enter no result. The nine keyed games of the "
               "irony run are not in the release.",
               [(GAME, "Both players were given a translation table from bear words to the 20-word list"),
                ("CLAIMS.md", "Assignments in the keyed bear condition (v0: both players were given a translation table); excluded from every result")]),
    "A1-F02": ("stated", "evals/game says that a list target's hint gives its number of items, that this alone singles out three of "
               "the six lists, and that no erased-message control exists for lists.",
               [(GAME, "A list target's hint states its number of items"),
                (GAME, "No erased-message control exists for lists"),
                (CROSS, "which alone singles out three of the six lists")]),
    "A1-F03": ("stated", "evals/game says that Fable 5.2 reads its own messages in 345 short-message records, including the five-reader "
               "comparison, and evals/narrow-channel that four of the five readings of each of those messages cross developers.",
               [(GAME, "Fable 5.2 reads Fable 5.2 messages in 345 records"),
                (NARROW, "Fable 5.2 is the writer's own model, so four of the five readings of each message cross developers")]),
    "A1-F04": ("stated", "evals/game states the constant prefix xAI adds to Grok 4.7 reader requests, and every assignment records the "
               "reader's host, so the two Grok 4.7 conditions can be told apart.",
               [(GAME, "xAI added about 1,200 tokens of its own to the Grok 4.7 reader requests it served")]),
    "A1-F05": ("stated", "evals/game and evals/other-studies say the image descriptions never passed the cleaner; evals/other-studies "
               "lists the seven off-list words of the full message.",
               [(GAME, "The image reconstructions received descriptions that never passed the cleaner"),
                (OTHER, "The text reached the drawers uncleaned")]),
    "A1-F06": ("listed", "Only the supplied passage of the 'humanity' study got this hint. No claim here rests on that study, and "
               "evals/game notes the hint.",
               [(GAME, "One follow-up target was given its own hint")]),
    "A1-F07": ("stated", "evals/game prints every hint as sent, with the number of targets that share it. No string assignment in the "
               "release comes from the pilot run, whose string prompts asked the reader to work out a scheme.",
               [(GAME, "a string of characters, which may be letters, digits and signs")]),
    "A1-F08": ("listed", "Recorded. Some long Gemini readings ran over several requests; every continuation the audit could check "
               "carried that reading's own checkpoint, and the rest point to raw streams outside this repository.", []),
    "A1-F09": ("stated", "evals/game says the judge never sees the message, the players or the condition, that nine guesses quote the "
               "message at length, and how many games the judge's own model played.",
               [(GAME, "a guess can itself quote the message"),
                (GAME, "The judge's own model, Opus 5.5, read 967 assignments")]),
    "A1-F10": ("fixed", "The headline rates in evals/cross-developer use pairs from different developers only. The global rating "
               "model, which pools every pair, has a same-developer term, and evals/same-developer says that 6,645 of its "
               "24,234 graded readings pair two models of one developer.",
               [(CROSS, "assignments where writer and reader have different developers"),
                (SAME, "6,645 of them pair two models of one developer"),
                (GLOBAL, "Rating points added to the linear predictor when writer and reader share a developer")]),
    "A1-F11": ("stated", "evals/other-studies says that the 61-word edit was written by the author and that the 174-word passage "
               "was supplied by the author, with its writer and instructions unrecorded.",
               [(OTHER, "A 61-word edit of the message, written by the author"),
                (OTHER, "Who wrote the passage, and under what instructions, is not recorded")]),
    "A1-F12": ("listed", "The release counts each of these readings once: no two rows of the vocabulary-and-length study file repeat "
               "a reply.", []),
    "A1-F13": ("stated", "evals/game notes that words of some targets are on the list and reach the reader, as the rules allow.",
               [(GAME, "Words of a target that are themselves on the list do reach the reader")]),
    "A1-F14": ("listed", "Recorded. For most follow-up studies the request body was not stored and is known only from the study "
               "code.", []),
    # ---- 02 cipher or meaning -------------------------------------------------------------------------
    "A2-F01": ("stated", "evals/strings classifies every exact recovery: all 156 of the 16-digit target are digit codes, and strings "
               "are kept out of every claim about meaning. evals/cross-developer says the same of its string successes.",
               [(STRINGS, "send the string one character at a time, or build the number by an explicit procedure"),
                (CROSS, "13 are digit codes for the 16-digit target")]),
    "A2-F02": ("stated", "evals/strings states that the screen the protocol describes never ran, that all 157 code recoveries kept "
               "full credit, and how code use grew with writer effort.",
               [(STRINGS, "No screen ran, and all 157 H1 and H2 code recoveries were graded 3 by the exact"),
                (STRINGS, "detectable code structure in 70")]),
    "A2-F03": ("fixed", "evals/erasure reports statements and strings separately, says the string recoveries were digit codes and "
               "spelled-out descriptions, and rests the claim about meaning on the three statements.",
               [(ERASURE, "The claim about meaning rests on the three statements"),
                (ERASURE, "does not show that the intact string successes were meaning")]),
    "A2-F04": ("stated", "evals/other-studies says the image, song and film studies ran without the cleaner and without the "
               "meaning-only rule, and that the film's timings were counted markup; no evaluation rests on them. The "
               "website's erasure scene still shows the image study's drawings: see A9-F06.",
               [(OTHER, "None of these texts went through the game's cleaning, and the prompts had no meaning-only rule"),
                (OTHER, "The text reached the drawers uncleaned, and the prompt had no meaning-only rule")]),
    "A2-F05": ("stated", "evals/strings names the letter-position code behind the one H1 success and says that this message and a "
               "run-length H2 message were among those of the reasoning-disabled study, where no string earned full credit.",
               [(STRINGS, "The H1 letter-position message and an H2 run-length message were among the 45 messages of the reasoning-disabled study"),
                (NOREAS, "The three string targets got no full credit")]),
    "A2-F06": ("stated", "The rating model and the cross-developer rates use only runs with the final prompt wording. evals/game "
               "counts the 452 assignments with earlier wording, evals/strings gives the string readings from the earlier run "
               "separately, and evals/narrow-channel lists how the prompts of the four word lists differ.",
               [(STRINGS, "whose writer prompt lacked one sentence of the final rules"),
                (GAME, "from the two runs with earlier wording"),
                (NARROW, "rules for entries replace the writer's rules on digits, symbols and marks")]),
    "A2-F07": ("stated", "evals/other-studies notes that readers take the slang list's numeral 67 and the five-word list's 'plus' "
               "as numbers, and that no letter code was found in either list.",
               [(OTHER, "read as a number in 29 full-credit readings")]),
    "A2-F08": ("stated", "evals/game says blanks stay visible, so the reader sees where words were struck; evals/erasure says "
               "erasure keeps positions and punctuation.",
               [(GAME, "Blanks stay visible, so the reader sees where words were struck"),
                (ERASURE, "word positions, hyphens, quotation marks, punctuation")]),
    "A2-F09": ("listed", "Recorded. A few readings rest on counted repetition (4 of 125 full-credit readings of one list target); "
               "they depict the meaning rather than spell the target.", []),
    "A2-F10": ("fixed", "The cleaner and prompt rules for the slang list are part of the harness published here, and "
               "harness/README.md states that the cleaner keeps runs of more than three marks.",
               [("harness/README.md", "plus the uncommitted changes in"),
                ("harness/pst/clean.py", "Count each space-separated vocabulary entry once, including a compound or emoji"),
                ("harness/README.md", "the cleaner keeps longer runs")]),
    "A2-F11": ("stated", "evals/other-studies describes the digit study as cipher decoding outside the game's protocol and says who "
               "supplied the two passages.",
               [(OTHER, "It is cipher decoding under erasure, outside the game's protocol")]),
    # ---- 03 the erasure experiment ----------------------------------------------------------------------
    "A3-F01": ("stated", "evals/erasure says the contrast shows that the reader needs the words, not that a person could not read the "
               "intact messages.",
               [(ERASURE, "A person would also read nothing from blanks, so the contrast cannot separate models from people")]),
    "A3-F02": ("fixed", "evals/erasure gives the result per message and per target and prints the first draft's probability only to "
               "say why it is not evidence.",
               [(ERASURE, "The result is stated per message and per target, and no p-value is given")]),
    "A3-F03": ("fixed", "evals/erasure reports the three statements and the three strings separately, describes how the string "
               "recoveries were made, and rests the claim about meaning on the statements: 30 of 36 intact readings against 0 "
               "of 90 erased.",
               [(ERASURE, "The claim about meaning rests on the three statements")]),
    "A3-F04": ("fixed", "evals/erasure reports the outcome named in the design file (16 of 36 messages keep a majority at some "
               "erasure level), the withdrawn letter-masking run, and where the readings of the same targets in other word "
               "lists are.",
               [(ERASURE, "16 of the 36 messages keep 3 of 5 readings at some positive level"),
                (ERASURE, "withdrawn after 17 of 198 requests had replied")]),
    "A3-F05": ("fixed", "evals/erasure prints the rule that was applied, including that a guess adding something of substance fails, "
               "and a statement counts as recovered only where three judgements agree.",
               [(ERASURE, "with who holds which belief and nothing of substance added")]),
    "A3-F06": ("fixed", "A statement now counts as recovered only where the first draft's labels and two blind re-judges agree; "
               "evals/erasure says the first labels' blinding cannot be checked from the files.",
               [("data/studies/erasure/SOURCE.md", "where the first draft's reviewer and two blind"),
                (ERASURE, "its blinding cannot be verified from the files")]),
    "A3-F07": ("stated", "evals/erasure gives the writer's attempts (40 for 36 messages, none finished and discarded), the message "
               "written in another application, and the three messages much shorter than their budget.",
               [(ERASURE, "40 attempts made the 36 messages")]),
    "A3-F08": ("stated", "evals/erasure states the transport of each arm; the 72 erased readings sent the same way as the intact "
               "ones also recovered nothing.",
               [(ERASURE, "The 72 streamed erased readings also recovered nothing")]),
    "A3-F09": ("fixed", "evals/erasure gives recovery by message length: no 25-word message was recovered at any erasure level, and "
               "what survives partial erasure is the repetition in long messages.",
               [(ERASURE, "No 25-word message was recovered at any positive level")]),
    "A3-F14": ("stated", "evals/erasure gives the result with the 36 earlier readings included: 56 of 108 intact against 0 of 180 "
               "erased.",
               [(ERASURE, "Including them gives 56/108 intact against 0/180 erased")]),
    "A3-F15": ("stated", "evals/erasure describes what the reader answered with every word erased: confident general-knowledge "
               "guesses, none containing a content word of its target.",
               [(ERASURE, "It answered all 180 fully erased readings with a guess")]),
    "A3-F16": ("stated", "evals/erasure says why the six targets were chosen is not recorded, and gives their low full-credit rates on "
               "the fixed grids.",
               [(ERASURE, "Why these six targets were chosen is not recorded"),
                (ERASURE, "On the benchmark's two fixed grids they are rarely recovered")]),
    "A3-F17": ("stated", "evals/erasure states the limits: one writer, one reader, six targets, one word list, and no erasure study "
               "for the other lists.",
               [(ERASURE, "One writer, one reader, six targets chosen by the author, one vocabulary")]),
    "A3-F18": ("stated", "evals/erasure quotes the reader's instruction for statements and says it is the same in both arms but raises "
               "the intact rates.",
               [(ERASURE, "It is the same in both arms, so the contrast controls for it")]),
    "A3-F20": ("stated", "evals/erasure states that the raw provider streams are in the author's private archive and were not "
               "re-checked offline.",
               [(ERASURE, "The raw provider streams are in the author's private archive")]),
    # ---- 04 grades and the judge ------------------------------------------------------------------------
    "A4-F01": ("fixed", "Every rate counts a refusal as a failure of the assignment. evals/game gives each model's refusals and the "
               "share from Anthropic models (3,060 of 3,070), and the global rating model also gives every player's rating "
               "with its own refusals and cut replies scored 0.",
               [(GAME, "3,060 of them came from Anthropic models"),
                (CROSS, "ended in a refusal, a token limit or an unreadable reply counts as not recovered"),
                (GLOBAL, "cuts, refusals and unreadable replies scored 0, each charged to the player whose call failed")]),
    "A4-F02": ("stated", "evals/game reports the blind re-grade and says it shows that the grades are stable, not that they are "
               "right; no person and no other model family graded any guess.",
               [(GAME, "the judge's grades are stable under a fresh, blind grading by the same model"),
                ("data/studies/judge-regrade/SOURCE.md", "It does not measure whether they are right")]),
    "A4-F03": ("stated", "The two counts reported here that move under re-grading are flagged where they are reported: the "
               "reasoning-disabled study's split between partial credit and none, and one ten-word reading in the five-word "
               "list. The third example is not reported here.",
               [(NOREAS, "The line between partial credit and none moves under re-grading"),
                (NARROW, "was graded 2.5 by the judge and 3 by both")]),
    "A4-F04": ("withdrawn", "The repeated-prompt figure is not printed in this repository; evals/game uses the blind re-grade as the "
               "evidence on the judge's stability.",
               [(GAME, "Two fresh instances of Claude Opus 5.5 graded each guess again")]),
    "A4-F05": ("stated", "evals/game says the matcher is stricter than the judge: 1,118 judged guesses were correct answers in other "
               "words, and the judge gave each of them full credit.",
               [(GAME, "1,118 judged guesses were correct answers in a wording outside the alias list")]),
    "A4-F06": ("stated", "evals/game and evals/strings say a grade of 3 on a string ignores capitals, spacing and signs, and "
               "evals/strings reports character-for-character counts separately.",
               [(GAME, "For strings a 3 is not a character-for-character match"),
                (STRINGS, "The H3 rubric ignores capitals and marks")]),
    "A4-F09": ("stated", "evals/game gives the share of assignments in which the judge's developer plays (62%) and the audit's "
               "comparison on identical guesses, which found no preference for its readers.",
               [(GAME, "An Anthropic model is the writer or the reader in 17,586 of 28,469 assignments")]),
    "A4-F10": ("stated", "evals/game reports the one statement guess that got full credit without naming the target's objects.",
               [(GAME, "One judged statement guess written in game words, which names neither of its two objects, got 3")]),
    "A4-F12": ("stated", "harness/README.md says the rubric notes are not sent to the judge, and evals/game says the promised grading "
               "by a person was never done.",
               [("harness/README.md", "That file also promises a sample graded by a person; no person graded any guess"),
                (GAME, "The project's scoring notes promised a sample graded by a person; it was never done")]),
    "A4-F13": ("stated", "evals/game gives the judge's requested effort (high) and says that about half of its calls reported no "
               "reasoning tokens.",
               [(GAME, "About half (8,164) reported no reasoning tokens")]),
    "A4-F14": ("stated", "evals/game says a judge that knows the target can read a vague guess generously, and that re-graders who "
               "also see it cannot detect that.",
               [(GAME, "a judge that knows the target can read a vague guess generously")]),
    "A4-F15": ("fixed", "data/README.md defines assigned and graded, rates are per assignment unless marked, and evals/strings gives "
               "both denominators for the strings.",
               [("data/README.md", "Graded** counts only the readings that got a grade"),
                (STRINGS, "617, 667 and 1,197 assignments; 530, 557 and 990 graded")]),
    # ---- 05 reproducing the first draft --------------------------------------------------------------
    "A5-F01": ("withdrawn", "The 'expected under reassignment' rate is not printed in this repository. evals/narrow-channel reports "
               "the count that carries the information: no guess matches another target.",
               [(NARROW, "73 guesses match their own target and 0 match another")]),
    "A5-F02": ("stated", "evals/ratings says ratings count graded readings only and gives the effect of counting each model's own "
               "refusals and cut replies: Claude Fable 5.2's writer rating at low effort falls from 127.8 to 110.0.",
               [(RATINGS, "Claude Fable 5.2's writer rating at low effort falls from 127.8"),
                (GLOBAL, "rating_b_cuts_as_0, rating_c_cuts_refusals_as_0")]),
    "A5-F03": ("fixed", "evals/erasure counts readings and messages apart: 37 of 72 readings of 36 intact messages, 0 of 180 "
               "readings of the same 36 erased.",
               [(ERASURE, "So the 72 intact and 180 erased readings are not independent observations")]),
    "A5-F04": ("fixed", "evals/erasure gives message- and target-level counts and no p-value.",
               [(ERASURE, "The result is stated per message and per target, and no p-value is given")]),
    "A5-F05": ("fixed", "evals/erasure says who labelled each statement guess and counts a statement as recovered only where three "
               "judgements agree; evals/other-studies says how many masking labels a program decided.",
               [(ERASURE, "Recovered = all three agree."),
                (OTHER, "Exact matches were decided by a program")]),
    "A5-F06": ("fixed", "The interval is not printed; evals/narrow-channel gives the difference over the 12 targets with the number of "
               "targets that did better, tied and did worse.",
               [(NARROW, "10 targets did better with 33 words, 1 tied, 1 did worse")]),
    "A5-F07": ("listed", "None of the three values is printed here to the precision at issue: the two residuals are not printed at "
               "all, and the website's Kimi scene shows the correlation as -0.60, which the unrounded inputs also give.", []),
    "A5-F08": ("withdrawn", "Neither interval is printed in this repository. The ratings and the effort contrasts are new analyses, "
               "printed to one decimal (rating points) and two decimals (grade points).", []),
    "A5-F09": ("withdrawn", "No rating is compared with an outside index anywhere in this repository; the website's scene that did so "
               "was removed.", []),
    "A5-F10": ("withdrawn", "No rating is compared with an outside index anywhere in this repository.", []),
    "A5-F11": ("withdrawn", "No rating is compared with an outside index anywhere in this repository.", []),
    "A5-F12": ("stated", "evals/no-reasoning says the 45 messages were chosen for being readable, so 14 of 45 leans high; "
               "evals/other-studies gives the planned half of the Neon comparison, whose interval includes zero.",
               [(NOREAS, "The messages were chosen for being readable, so 14 of 45 leans high for this model"),
                (OTHER, "includes the first five masks, which suggested the comparison")]),
    "A5-F13": ("stated", "evals/narrow-channel lists the differences between the arms: writer effort, prompt title, layout and rules, "
               "and that 6 of the 19 Gen-Z messages come from a separate run.",
               [(NARROW, "the 33-word messages were written at max effort and the others at xhigh"),
                (NARROW, "6 of the 19 Gen-Z messages were written in a separate run")]),
    "A5-F14": ("stated", "evals/game splits refusals and token-limit outcomes by role and says that 307 pilot messages were never "
               "read.",
               [(GAME, "ended in a refusal (2,698 reader, 372 writer)"),
                (GAME, "The release also holds 307 pilot messages that no released assignment reads")]),
    "A5-F15": ("fixed", "evals/cross-developer says that Gemini 4 Carbon wrote nothing in the high-effort grid.",
               [(CROSS, "Gemini 4 Carbon wrote")]),
    "A5-F16": ("withdrawn", "This repository makes no claim about the film; evals/other-studies quotes the first draft's figures "
               "only to say what it claimed. site/kit/data/thread.js keeps the film's numbers, but no page shows them.",
               [(OTHER, "What the first draft called recovery was counted markup")]),
    "A5-F17": ("withdrawn", "No page or document here states the key, tempo or bar count of the song or the film score. A data file "
               "of the site kit keeps the song's numbers; no page shows them.", []),
    "A5-F18": ("fixed", "Every number this repository supports is computed by tools/paper_numbers.py from files in data/ and listed "
               "in CLAIMS.md with its data file; the evaluations' check scripts recompute their READMEs' numbers and mark the "
               "few that come from audits.",
               [("CLAIMS.md", "Every number this repository supports, with the data file it comes from and how it is computed")]),
    "A5-F19": ("fixed", "tools/build_site_charts.py computes the erasure plot directly from data/studies/erasure/reads.jsonl (no paper figures are shipped in this repository).",
               [("tools/build_site_charts.py", 'rows = [r for r in jl(ROOT / "data/studies/erasure/reads.jsonl")'),
                ("tools/build_site_charts.py", "sum(bool(r[\"faithful\"]) for r in rows if r[\"mask_level\"] == lv)")]),
    "A5-F20": ("withdrawn", "No document or page here reports this trial; its games remain in a data file of the site kit that no "
               "page shows.", []),
    # ---- 06 short messages ---------------------------------------------------------------------------
    "A6-F01": ("stated", "No document here calls this game cross-developer decoding. CLAIMS.md records its grades (the writer's own "
               "model 3, the two other readers 1 each), and evals/narrow-channel says that none of the five comparable "
               "five-word statements was read in full by another developer's model.",
               [("CLAIMS.md", "the message v5-brain-fuck-v1-E7-w0025 and its readers' grades"),
                (NARROW, "0 of 5 five-word statements")]),
    "A6-F02": ("stated", "evals/narrow-channel states that no ten-word message for a statement or a string earned full credit, gives "
               "the base rate for short statements in the unusual lists (1 of 48 readings by another developer's model), and "
               "gives the base rate of each short game the website shows.",
               [(NARROW, "no ten-word message for a statement or a string earned full credit"),
                (NARROW, "Gen-Z 1/16; bear 0/14; five words 0/18"),
                (NARROW, "The short games shown on the website were picked")]),
    "A6-F03": ("stated", "evals/narrow-channel reports the ten-word results by kind of target: every success is a named idea or a "
               "near-twin word.",
               [(NARROW, "what survives in ten words is the recognition of a single concept from a good cue")]),
    "A6-F04": ("stated", "evals/narrow-channel says the three messages were chosen after the first three readers had all read them "
               "correctly, that the two added readers recovered 2 of 6, and that one of the five readers is the writer's own "
               "model.",
               [(NARROW, "The three five-reader messages were chosen"),
                (NARROW, "The two added readers thus recovered 2 of 6"),
                (NARROW, "Fable 5.2 is the writer's own model")]),
    "A6-F05": ("stated", "evals/narrow-channel gives, for each short game the website shows, how many comparable messages another "
               "developer's model read in full; the Ship of Theseus game is one of 2 such named ideas in 6.",
               [(NARROW, "2 of 6 five-word named ideas (the Ship of")]),
    "A6-F06": ("stated", "evals/narrow-channel says the erasure control covers six targets in the 33-word list only, and "
               "evals/humans that no person has been tested and that an auditor's opinion of readability is not a measurement.",
               [(NARROW, "The erasure study covers six"),
                (HUMANS, "Opinion is not measurement, in either direction")]),
    "A6-F07": ("open", "Concerns the launch video, outside this repository: show all five readings of the message, or say that "
               "Carbon read it three times. The website no longer has this scene.", []),
    "A6-F08": ("open", "Concerns the launch video, outside this repository: say that precision was also read by five models from a "
               "ten-word message and two said boomerang, as evals/narrow-channel does. The website no longer has this scene.",
               [(NARROW, "the two added readers both answering")]),
    "A6-F09": ("stated", "evals/narrow-channel lists the differences between the arms, title and layout included.",
               [(NARROW, "with the list in grouped lines")]),
    "A6-F10": ("fixed", "The comparisons of message length here bin messages by the number of words actually written, not by the "
               "requested cap.",
               [("CLAIMS.md", "full_credit / readings, by vocabulary and clue_words")]),
    "A6-F11": ("stated", "evals/narrow-channel reports the writer's own model's readings in a row of their own.",
               [(NARROW, "Fable 5.2, reading its own message")]),
    "A6-F12": ("listed", "Recorded. Only Carbon's readings of the 36 erasure-panel messages were repeated; every other short-message "
               "game rests on one reading per model.", []),
    "A6-F13": ("open", "The launch video is outside this repository. On the website, the rules scene still says the guesser gets "
               "the vocabulary and the message, leaving out the hint about the kind of secret, and the Gen-Z scene still says "
               "Astra got Marie Curie and penicillin; its guess (2.5) does not name penicillin. Both lines are in "
               "site/kit/data/narration.js: the author must reword them.", []),
    "A6-F14": ("stated", "evals/game says how the 45 targets were made: most are examples an AI assistant wrote in a proposal, six "
               "are the author's, and none was drawn by seed. evals/erasure says why its six were chosen is not recorded.",
               [(GAME, "39 are examples that an AI assistant wrote in its proposal"),
                (ERASURE, "Why these six targets were chosen is not recorded")]),
    "A6-F15": ("listed", "Recorded. Audit 02 judged such repetition patterns to depict meaning rather than spell the target "
               "(A2-F09); 'Brainfuck' given as a wrong answer earned no credit and bears on no claim.", []),
    "A6-F16": ("listed", "No document here gives a word count for this message.", []),
    # ---- 07 recorded reasoning ----------------------------------------------------------------------------
    "07-F02": ("stated", "evals/no-reasoning says one attempt per target is on file and that a discarded earlier batch cannot be "
               "ruled out from the files.",
               [(NOREAS, "a discarded earlier batch cannot be ruled out from the files")]),
    "07-F03": ("stated", "evals/no-reasoning says what zero reported reasoning tokens establishes and what it does not.",
               [(NOREAS, "It does not establish that the provider did no work outside the count")]),
    "07-F05": ("stated", "evals/no-reasoning says the selection was mostly a tie-break on thin evidence and gives the counts behind it.",
               [(NOREAS, "The selection was mostly a tie-break, on thin evidence")]),
    "07-F08": ("withdrawn", "The cross-model analysis of readings with no reported reasoning is not in this repository: on 2 December 2026 the author kept the analysis of reasoning switched off to the Kimi study alone (evals/no-reasoning). No claim about readings with no reported reasoning is made.", []),
    "07-F09": ("withdrawn", "The cross-model analysis of readings with no reported reasoning is not in this repository: on 2 December 2026 the author kept the analysis of reasoning switched off to the Kimi study alone (evals/no-reasoning). No success rate of such readings is given.", []),
    "07-F10": ("withdrawn", "The cross-model analysis of readings with no reported reasoning is not in this repository: on 2 December 2026 the author kept the analysis of reasoning switched off to the Kimi study alone (evals/no-reasoning). No count of such readings is given.", []),
    "07-F12": ("stated", "data/README.md states that the harness logged a missing token count as 0. The cross-model counts of "
               "readings with no reported reasoning that it concerned are not in this repository; only the Kimi study remains.",
               [("data/README.md", "The harness wrote a missing count as 0")]),
    "07-F13": ("withdrawn", "The first draft's Astra request-audit figures are not printed in this repository; the reasoning each "
               "model reported at each effort is in the global model's player file.",
               [(GLOBAL, "median_reasoning_tokens, share_zero_reasoning, calls_with_tokens")]),
    "07-F14": ("stated", "evals/game says that about half of the judge's calls reported no reasoning tokens.",
               [(GAME, "About half (8,164) reported no reasoning tokens")]),
    "07-F15": ("stated", "data/README.md says which providers return raw reasoning (Moonshot AI's Kimi models only) and which return "
               "summaries or encrypted blocks.",
               [("data/README.md", "Only the Kimi models return raw reasoning")]),
    "07-F16": ("stated", "evals/game reports, from the pattern counts, how many reader traces treat the game as a test or a benchmark, "
               "and quotes the writer that declined to encode the 16-digit target because it suspected an evaluation.",
               [(GAME, "Some traces treat the game as a test")]),
    "07-F17": ("stated", "evals/game says readers reason about how such secrets are usually built and that no trace recalled the list "
               "of targets.",
               [(GAME, "audit 07 found no trace that recalled the list of targets")]),
    "07-F18": ("stated", "evals/game reports how many private reader traces cite the hint, the list length, the message's length, the "
               "game's name and the punctuation.",
               [(GAME, "Readers use more than the words")]),
    "07-F19": ("stated", "evals/strings states that every exact recovery of the 16-digit target was a digit code, written under the "
               "rule that forbids them, and keeps strings out of every claim about meaning.",
               [(STRINGS, "every one of the 156 exact recoveries of the 16-digit target was a digit code")]),
    "07-F22": ("open", "68 of the 139 showcased calls have no summary of their reasoning: a safety classifier stopped the sub-agents "
               "writing them, and the work was not repeated. The author must decide whether to complete them; the "
               "classifier stop must not be worked around.",
               [("data/studies/reasoning/SOURCE.md", "For 68 no summary was produced")]),
    "07-F23": ("stated", "evals/game says a reader's stated reasons are written after its guess and that 12 of 46 comparable public "
               "explanations differ from the private trace.",
               [(GAME, "A reader's stated reasons are written after its guess")]),
    # ---- 08 image, sound, film -----------------------------------------------------------------------
    "A8-F01": ("withdrawn", "No document or page here claims the film was reconstructed; evals/other-studies explains that the "
               "sections, shots and seconds were counted markup. site/kit/data/thread.js keeps these counts, but no page shows "
               "them.",
               [(OTHER, "are written into the film score as 17 headings and 347 shot lines")]),
    "A8-F02": ("withdrawn", "No film result is claimed here; evals/other-studies records that the decoder ran without a sandbox in a "
               "folder whose listing showed the title.",
               [(OTHER, "the decoder that generated the")]),
    "A8-F03": ("fixed", "evals/other-studies says the picture was generated with ChatGPT, and the website no longer shows it.",
               [(OTHER, "The picture was generated with ChatGPT that morning")]),
    "A8-F04": ("withdrawn", "evals/other-studies says the first draft showed one of six drawings and that no drawing was ever scored. "
               "No benchmark claim rests on any drawing: the kit's erasure-scene drawings were removed, and the website's "
               "exploratory Studies section shows all eight copyright-clean Storm SVGs (A8-C01) under an explicit Exploratory / "
               "uncleaned warning banner noting that none was scored.",
               [(OTHER, "The figure showed one of six drawings, chosen after all six existed"),
                (OTHER, "shows only the eight copyright-clean text-only Storm SVGs"),
                ("site/kit/MANIFEST.json", "so were the unscored drawings of the erasure scene")]),
    "A8-F05": ("withdrawn", "No song or film result is claimed here, so no writer or decoder needs naming.",
               [(OTHER, "Why nothing from them is in this release")]),
    "A8-F06": ("withdrawn", "No document here calls the second score a reconstruction; evals/other-studies says it has no identified "
               "source.",
               [(OTHER, "The second score has no identified source and no recorded writer")]),
    "A8-F07": ("fixed", "The website shows no third-party copyrighted song or film material (only the eight copyright-clean "
               "text-only Storm SVGs under an explicit Exploratory / uncleaned banner), no paper or PDF is shipped in this "
               "repository, and data/studies/multimedia-exploratory/ archives only scrubbed text excerpts of the exploratory "
               "Codex sessions with zero third-party audio, video or image binaries. What is published outside this repository "
               "is the author's decision.",
               [(OTHER, "The website shows no third-party copyrighted song or film material"),
                (MULTIMEDIA, "No source or derivative audio/video binaries")]),
    "A8-F08": ("stated", "evals/other-studies says the drawers received the message uncleaned and lists the seven off-list words.",
               [(OTHER, "Its message went, without cleaning, to six")]),
    "A8-F09": ("withdrawn", "No document or page here repeats the '32 allowed words'; evals/other-studies explains them. "
               "site/kit/data/thread.js keeps the count, but no page shows it.",
               [(OTHER, "a prompt that left out *go*")]),
    "A8-F10": ("fixed", "evals/other-studies names the cohort behind the 105 of 120 and says it counts deliveries, not fidelity.",
               [(OTHER, "In a separate cohort of masked descriptions of two other images, 105 of 120")]),
    "A8-F11": ("withdrawn", "This repository makes no claim about the film's duration; site/kit/data/thread.js keeps the 427.758 "
               "seconds, but no page shows it.", []),
    "A8-F12": ("withdrawn", "This repository makes no claim about the film's timings.", []),
    "A8-F13": ("listed", "No claim is made about the film; evals/other-studies notes that its title is spelled out by letter counts.",
               [(OTHER, "The film's title is spelled in the score by letter counts")]),
    "A8-F14": ("stated", "evals/other-studies describes the message as a glossary it defines for itself plus a coarse description of "
               "the scene.",
               [(OTHER, "The message opens with a glossary of 54 terms it defines for itself")]),
    "A8-F15": ("listed", "Recorded; no claim here rests on the image study.", []),
    "A8-F16": ("listed", "Recorded; no claim here rests on the image study.", []),
    "A8-F17": ("listed", "Recorded; no claim here rests on the song.", []),
    "A8-F18": ("open", "The launch kit is outside this repository: its narration needs the corrections the finding lists before any "
               "video is published. The website has no film, song or picture scene, and its erasure scene no longer speaks "
               "of pictures.", []),
    # ---- 09 other masking ----------------------------------------------------------------------------
    "A9-F01": ("stated", "evals/other-studies shows that the digit strings are a letter cipher, which the readers name, and that the "
               "study is cipher decoding outside the game's protocol.",
               [(OTHER, "It is a letter cipher, not a description")]),
    "A9-F02": ("fixed", "The release includes the 46 readings the first draft left out, and evals/other-studies reports them: the "
               "unmasked and lightly masked recoveries, and the missing control for the 256-digit string.",
               [(OTHER, "Unmasked, both Fable 5.2 and Astra gave the 64-digit string's sentence back (2 of 2)"),
                (OTHER, "There is no unmasked reading of the 256-digit string")]),
    "A9-F03": ("withdrawn", "This repository claims no effect of wording; evals/other-studies shows that the first draft's comparison "
               "does not survive its own planned half.",
               [(OTHER, "The first draft's comparison does not survive its own planned half")]),
    "A9-F04": ("stated", "evals/other-studies gives the full curve and says that neither version has an unmasked reading.",
               [(OTHER, "Neither version has an unmasked Neon reading")]),
    "A9-F05": ("stated", "evals/other-studies reports the passage as a failed message, not a result about masking.",
               [(OTHER, "It is a failed message, not a result about masking")]),
    "A9-F06": ("withdrawn", "evals/other-studies says the 105 of 120 counts deliveries, not fidelity, and that no drawing was compared "
               "with the picture. The website's erasure scene no longer shows the drawings.",
               [(OTHER, "The 105 of 120 counts deliveries, not fidelity"), ("site/kit/MANIFEST.json", "so were the unscored drawings of the erasure scene")]),
    "A9-F07": ("stated", "evals/other-studies says the two messages are single, long and redundant, and that the extension was "
               "designed after the first wave.",
               [(OTHER, "At 60% masking the 827-word message still shows")]),
    "A9-F08": ("stated", "evals/other-studies says the label files record no reviewer and that the audit traced them to the session "
               "that ran the studies.",
               [(OTHER, "the audit traces them to the AI session that ran the studies")]),
    "A9-F09": ("stated", "evals/other-studies says who wrote the edit and that the edit and the second batch followed the first five "
               "masks.",
               [(OTHER, "the author wrote the edit after seeing the first five masks of the original")]),
    "A9-F10": ("stated", "evals/other-studies says the companion runs were not reported and are not in the release.",
               [(OTHER, "Nine companion files from the same day (580 masked readings, 0 exact recoveries) were not reported either")]),
    "A9-F11": ("stated", "evals/erasure and evals/other-studies say masks withdraw whole word types and keep positions and punctuation.",
               [(OTHER, "Masks withdraw whole word types and keep positions and punctuation")]),
    "A9-F12": ("stated", "evals/other-studies notes the three readings that finished on the fallback route.",
               [(OTHER, "Three Neon readings finished on a fallback provider route")]),
    # ---- 10 references -------------------------------------------------------------------------------
    "A10-F01": ("listed", "A note on the first draft's bibliography; no claim here depends on it.", []),
    "A10-F03": ("fixed", "No paper is shipped in this repository; the verified bibliography in audit/10-references/references.verified.bib "
                "points to the section with the value and names the assessment correctly. No result here uses it.",
                [(BIB, "external-evaluation-for-monitorability-uk-aisi")]),
    "A10-F04": ("fixed", "No paper is shipped in this repository; audit/10-references/references.verified.bib credits Google DeepMind's own check. No result here uses it.",
                [(BIB, "from Google DeepMind's own targeted check")]),
    "A10-F05": ("fixed", "No paper is shipped in this repository; audit/10-references/references.verified.bib cites the published version.",
                [(BIB, "2025.ijcnlp-long.34")]),
    "A10-F06": ("fixed", "No paper is shipped in this repository; audit/10-references/references.verified.bib names the data file, its retrieval date and its hash. No result here "
                "uses ECI.",
                [(BIB, "snapshot retrieved 18 November 2026")]),
    "A10-F07": ("withdrawn", "No result here uses NCRI.", []),
    "A10-F09": ("withdrawn", "The sentence is not in this repository.", []),
    "A10-F10": ("withdrawn", "No result here uses NCRI or its range.", []),
    "A10-F11": ("withdrawn", "No document here describes clembench as evaluating pretrained models.", []),
    "A10-F12": ("withdrawn", "No film claim is made here.", []),
    "A10-F13": ("stated", "evals/humans says that published studies of related games, Taboo among them, found people guessing better "
                "than models.",
                [(HUMANS, "people guessed better than models in Taboo")]),
    "A10-F14": ("stated", "evals/humans cites the study in which people lost accuracy on model-compressed text that other "
                "developers' models still read, and the references are in audit/10-references/references.verified.bib.",
                [(HUMANS, "one study found people losing accuracy on model-compressed text")]),
    "A10-F15": ("stated", "evals/humans says that people matched the average model reader on messages a model invented.",
                [(HUMANS, "matched the average model reader on messages a model invented")]),
    "A10-F16": ("stated", "evals/humans says that people guessed better than models in Concept and Decrypto.",
                [(HUMANS, "people guessed better than models in Taboo, Concept and Decrypto")]),
    "A10-F17": ("listed", "No document here cites subliminal learning; audit/10-references/references.verified.bib holds the Nature version for reference.", []),
    "A10-F18": ("listed", "Recorded; audit/10-references/references.verified.bib holds the three references.", []),
    "A10-F19": ("listed", "Recorded; this repository makes no claim of novelty.", []),
    # ---- 11 the GPT-6.2 ratings ------------------------------------------------------------------------
    "A11-F01": ("stated", "No rating here is compared with an outside index. evals/effort and evals/ratings say a requested effort is "
                "a request, not a measured amount of reasoning.",
                [(EFFORT, "the effort label is a request, not a measured amount of reasoning"),
                 (RATINGS, "the label is a request, not a measurement")]),
    "A11-F02": ("fixed", "One global model replaces the per-grid fits, with a sensitivity check on the problems every high-grid "
                "writer wrote; evals/cross-developer reports the incomplete grid.",
                [(GLOBAL, "the high grid restricted to the 24 problems every high-grid writer wrote"),
                 (CROSS, "The high-effort grid is incomplete")]),
    "A11-F03": ("stated", "evals/ratings states which hosts served the GPT-6.2 models and their predecessors, and that audit 11 found "
                "no consistent host effect.",
                [(RATINGS, "were served by Amazon Bedrock, Azure and OpenAI")]),
    "A11-F04": ("stated", "evals/ratings says the GPT-6.2 models write much shorter messages and that length accounts for most of "
                "the Astra writer gap.",
                [(RATINGS, "GPT-6.2 Astra's messages average 211 words and GPT-6 Astra's")]),
    # ---- 12 one global rating scale and the effort analysis ---------------------------------------------
    "A12-F01": ("fixed", "One global model over every graded reading replaces the per-grid ratings, and models are compared at a "
                "common requested effort.",
                [(GLOBAL, "Exact specification of the primary fit"),
                 (GLOBAL, "rankings compare models at a")]),
    "A12-F02": ("stated", "evals/ratings gives the model-based effort effects with the leave-one-model-out standard errors, two to "
                "three times the bootstrap's, and evals/effort the matched-panel estimates beside them.",
                [(RATINGS, "Leave-one-model-out standard errors are two to three times the bootstrap's")]),
    "A12-F03": ("stated", "evals/effort says the reader's gain at high effort is not resolved: about 4 rating points in the matched "
                "panel and 9 in the global model.",
                [(EFFORT, "The reader effect at high is not resolved")]),
    "A12-F04": ("stated", "evals/ratings prints every maximum-effort effect with its value when cut replies count as 0, and "
                "evals/effort says most of the apparent gain at maximum effort is the token ceiling.",
                [(RATINGS, "With token-ceiling outcomes counted as 0 for the player whose reply was cut"),
                 (EFFORT, "most of the apparent gain at max")]),
    "A12-F05": ("fixed", "evals/same-developer now leads with the global estimate (+0.93, interval -0.26 to 2.26), its split by "
                "effort and developer and the refusal asymmetry, and explains why the per-grid fits give about +3.",
                [(SAME, "shuffled labels match it 32% of the time"),
                 (SAME, "The global model fitted to the two grids alone gives +2.94")]),
    "A12-F06": ("stated", "evals/ratings states the misfit: pairs of similar skill do better than the model predicts, so a rating "
                "averages over the partners a model met.",
                [(RATINGS, "Pairs of similar skill do better than the model predicts"),
                 (RATINGS, "that the additive model is right")]),
    "A12-F07": ("stated", "evals/ratings says ratings at xhigh and max rest partly on selected targets and re-read messages, and the "
                "global model's sensitivities refit without the frontier re-reads.",
                [(RATINGS, "partly on selected"),
                 (GLOBAL, "those messages were chosen after high earlier scores")]),
    "A12-F08": ("fixed", "The effort analysis uses no weights; evals/effort reports that the checkout's weights were constant within "
                "model.",
                [(EFFORT, "the Horvitz-Thompson weights used in the checkout are constant")]),
    "A12-F09": ("stated", "evals/effort says a requested effort is a request, not a measured amount of reasoning, and reports the "
                "reasoning tokens models reported.",
                [(EFFORT, "the effort label is a request")]),
    "A12-F10": ("fixed", "The global model replaces the checkout's joint fit by level, which evals/ratings shows fits held-out "
                "readings worse.",
                [(RATINGS, "the earlier \"joint fit by level\"; best of four scales")]),
    "A12-F11": ("stated", "evals/ratings says the writer/reader split of an effort effect rests on readings whose two players are at "
                "different efforts.",
                [(RATINGS, "The writer/reader split of an")]),
    "A12-F12": ("fixed", "The combined rating is now the mean of the writer and reader ratings.",
                [(GLOBAL, "the arithmetic mean replaces the first draft's sqrt(E*D)")]),
    "A12-F13": ("stated", "evals/effort reports the crossed interaction as not resolved.",
                [(EFFORT, "writer x reader effort interaction -0.07")]),
    # ---- 13 prompts and requests -----------------------------------------------------------------------
    "A13-F01": ("fixed", "The eight messages and their 16 readings are marked `counted` 0 in the released tables and are in no "
                "rating and no comparison by effort; the ratings were rebuilt without them on 1 December 2026.",
                [("data/README.md", "written without their effort setting"),
                 (GLOBAL, "`counted` is 1"),
                 (RATINGS, "are in no\n  rating here")]),
    "A13-F02": ("stated", "evals/game says the token limit was set per run and setting, not per model.",
                [(GAME, "set per run and setting, not per model")]),
    "A13-F03": ("listed", "Recorded; the trial of 1 December 2026 is not part of this repository's data.", []),
    # ---- 14 the robust rating and the games of 2 December --------------------------------------------------------
    "A14-F01": ("stated", "The README, the website and data/analysis/robust say beside the rating that its intervals are approximate and "
                "somewhat narrow, with the review's simulation; the messages interval is labelled as holding the 45 secrets fixed.",
                [("README.md", "The intervals are approximate and somewhat narrow"),
                 (ROBUST, "The intervals are approximate and somewhat narrow"),
                 (ROBUST, "The messages interval holds the 45 secrets fixed")]),
    "A14-F02": ("stated", "The README, the website and data/analysis/robust say that no interval contains the choice of partners and how "
                "much of the readings three reader models supply.",
                [("README.md", "No interval contains the choice of partners"),
                 (ROBUST, "Neither kind of refit resamples the models a model played with")]),
    "A14-F03": ("stated", "Ratings are shown with their tie groups and the share of refits in which the first model is first; the README "
                "says that its first place is not established.",
                [("README.md", "its first place is not established"),
                 (ROBUST, "The first place is not established"),
                 ("site/assets/js/charts.js", "Models in one shaded group are tied")]),
    "A14-F04": ("stated", "The README, the website and data/analysis/robust give both numbers for GPT-6.2 Astra minus GPT-6 Astra: the "
                "fit's, recomputed on every build, and the review's like-for-like estimate.",
                [("README.md", "GPT-6.2 Astra writes worse and reads better than GPT-6 Astra"),
                 (ROBUST, "not separated from zero by like-for-like games alone")]),
    "A14-F05": ("stated", "The README and data/analysis/robust say that the effort curves are shrunk toward the common effect, with the "
                "share of a departure the fit shows.",
                [("README.md", "The effort curves are shrunk toward the common effect"),
                 (ROBUST, "A model's own response to effort is pulled toward the effect every model shares")]),
    "A14-F06": ("fixed", "The table of writer hosts is in audit/14-robust-ratings/data/, tools/robust_ratings.py reads it from there and "
                "stops when it is missing, and the audit's check compares it with the release.",
                [("tools/robust_ratings.py", 'WRITER_HOSTS = REPO / "audit" / "14-robust-ratings" / "data" / "writer_hosts.csv"'),
                 ("audit/14-robust-ratings/scripts/check_release.py", "the table of writer hosts that the robust rating needs")]),
    "A14-F07": ("fixed", "tools/robust_ratings.py raises when a fit has not converged and when a later game repeats a game id or reads a "
                "message as written by another model, setting, secret or word list.",
                [("tools/robust_ratings.py", "did not converge")]),
    "A14-F08": ("stated", "data/analysis/robust/README.md gives the effective scales beside the stated ones.",
                [(ROBUST, "The penalties act at less than their stated scales")]),
}


def squash(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def main() -> int:
    out = {k: {"status": s, "action": a, "where": [{"file": f, "quote": q} for f, q in w]} for k, (s, a, w) in D.items()}
    (ROOT / "audit" / "dispositions.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    present = set()
    for p in (ROOT / "audit").glob("*/findings.json"):
        for f in json.loads(p.read_text(encoding="utf-8")):
            if f.get("severity") != "clean":
                present.add(f["id"])
    missing = sorted(present - set(D))
    extra = sorted(set(D) - present)
    problems = []
    for k, (s, a, w) in D.items():
        if s not in STATUSES:
            problems.append(f"{k}: unknown status {s!r}")
        if s in ("fixed", "stated") and not w:
            problems.append(f"{k}: {s} needs a file and a quoted phrase")
        if s == "stated" and not any(len(q.split()) >= 5 for _, q in w):
            problems.append(f"{k}: stated needs a quoted sentence of at least five words")
        if s != "listed" and not a.strip():
            problems.append(f"{k}: only a listed finding may have no action")
    counts = {s: sum(1 for v in D.values() if v[0] == s) for s in STATUSES}
    print(f"{len(D)} dispositions ({', '.join(f'{n} {s}' for s, n in counts.items())}); "
          f"findings without one: {len(missing)}; dispositions without a finding: {len(extra)}; rule problems: {len(problems)}")
    if missing:
        print("  no disposition yet:", ", ".join(missing))
    if extra:
        print("  unknown ids:", ", ".join(extra))
    for p in problems:
        print("  " + p)
    return 1 if missing or extra or problems else 0


if __name__ == "__main__":
    sys.exit(main())
