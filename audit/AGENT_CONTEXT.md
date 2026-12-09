# Shared context for every red-team and build agent

Written 2026-11-30 by the orchestrating session. Every agent reads this file first.
It is kept in the repository so a reader can see exactly how the audit was briefed.

## The project in five sentences

"Universal Semantic Tunneling" (UST; earlier public name "Person Say Thing") is a benchmark built on the
party game Person Do Thing. An **encoder** model sees a secret **target** (a word, a name, a statement, a list
or an exact string) and must describe it using only a tiny fixed vocabulary (the standard list has 33 words;
others: a 20-word subset, 20 "bear" words, a 33-entry Gen-Z list, and a five-word list: apple, brain, can,
fuck, plus). A program cleans the text (off-list words become `___`). A **decoder** model, in a fresh call
with no feedback and no shared key, reads the cleaned clue plus the vocabulary and the answer type, and
submits one guess. A score 0-3 is given by an exact matcher when the guess is the target or a listed alias,
otherwise by an LLM **judge** (Claude Opus 5.5) that sees the target and a rubric.

## Where things are

| What | Path | Rule |
|---|---|---|
| Research checkout (13 GB) | `~/UniversalSemanticTunneling` | **READ ONLY** |
| - raw benchmark runs | `runs/` (5.6 GB; `runs/README.md` documents every file and field; `runs/INDEX.md` lists runs) | read only |
| - follow-up studies | `results/` (3.7 GB; erasure/masking, short encodings, five-family, Kimi no-CoT, image) | read only |
| - harness | `pst/` (prompts, cleaning, parsing, scoring, runner), `evals/` (prompt templates, format + scoring rules), `games/` (vocabularies), `questions/` (45 targets + rubric), `configs/` | read only |
| - review dashboard data | `site/review/`, `site/pilot/` | read only |
| - earlier audits | `docs/audits/` (protocol audit of 2026-11-18, Astra NCRI audit) | read only |
| - the preprint being revised | `docs/preprint/` (`main.tex`, `anc/` = extracted evidence JSON + analysis scripts, `research-plan.txt`) | read only |
| Launch kit (HTML scenes used for videos) | `~/Desktop/PDT-reconstructions/ust-launch-kit` | **READ ONLY** |
| Media folder (sound/film reconstructions) | `~/Documents/ChatGPT/Sound&Video/Person Say Thing` | read only |
| **The new repository** | `~/Desktop/universal-semantic-tunneling` | write **only inside the directory your brief names** |

The checkout has uncommitted changes and other sessions use it. Never write into it, never run a script
whose working directory or output path is inside it (many scripts write next to themselves: copy the script
and its inputs into your own `_work/` directory first), and run Python with `-B` so no `__pycache__` appears
there. Any git read there must be prefixed `GIT_OPTIONAL_LOCKS=0`. Do not run git write commands anywhere.

## Hard limits

- **No spending, no model APIs, no inference over the network.** This is an offline audit of recorded data.
  No OpenRouter / Anthropic / OpenAI / Google / ElevenLabs calls. Credentials stay untouched; never print,
  copy or open `.env` files.
- **No browser MCP tools** (Playwright MCP, Chrome MCP, computer-use): they drive the owner's real browser.
  If you need a headless browser, launch the cached binary yourself
  (`~/Library/Caches/ms-playwright/chromium_headless_shell-1181/`) against your own files.
- Do not start or stop anything on ports 8794 or 8767 (the owner's servers). Use ports 8850-8899 for your own.
- **Disk is nearly full (about 9 GB free).** Never copy run folders or media. Write compact extracts only.
  Keep your output directory under 40 MB unless your brief says otherwise. Delete your own temp files.
- Do not delete or modify any file you did not create.
- Tools on this Mac: python3.13 (numpy, scipy, pandas, matplotlib), node 22, rg, jq, pdflatex. No ffmpeg.

## The claims under audit (preprint of 2026-11-25, `docs/preprint/main.tex`)

| ID | Claim as printed |
|---|---|
| C1 | Archive: 46 source runs, 10,569 writer draws, 28,469 assigned readings of 45 targets across 29 models; 24,928 graded; 3,070 refusals, 469 token-limit outcomes, 2 unreadable |
| C2 | Erasure: 36 Fable 5.2 clues (6 targets x 6 word budgets); Gemini 4 Carbon (high) recovered 37/72 intact and 0/180 fully erased (word positions and punctuation kept); statements 10/12 each; strings 0/12, 4/12, 3/12; intermediate masks 77/180 at 10%, 43/180 at 50%, 1/180 at 80% |
| C3 | Label reassignment: 130 cross-developer calibration guesses in 28 strata; 58 matched (44.6%) vs 19.74 expected (15.2%) |
| C4 | Vocabulary calibration: 23 low-effort writers x 12 targets x 3 vocabularies, 2 reads per clue: full credit 190/552 (33 words), 119/552 (20 words), 32/552 (bear v0, which gave BOTH players a translation key) |
| C5 | Ten-word clues: 19 targets x 4 vocabularies, Carbon reader: full credit 12/19 ordinary, 5/19 Gen-Z, 4/19 bear, 2/19 five-word |
| C6 | Five readers from five labs on shared clues: empathy 5/5; precision 3/5 (two said boomerang); survivorship bias 3/5 |
| C7 | Role ratings (fractional-logistic fit): low grid 4,685 scored of 5,319; Fable 5.2 122.1, Carbon 121.3, GPT-6 Astra 119.8, GPT-6.2 Astra 113.2 |
| C8 | External indices: PST-Elo vs NCRI r=.902, vs ECI r=.741 (23 models) |
| C9 | Release check: NCRI regression on 21 earlier releases overpredicts GPT-6.2 Astra low-effort rating by 20.6 points |
| C10 | Astra request audit: 1,584 calls; 8 max-effort writer requests lost their effort field on retry |
| C11 | Kimi K3.1 Pro with API reasoning disabled: 45 clues selected for high peer scores; 14 full credit, 23 partial, 8 zero; zero reported reasoning tokens on all 45 |
| C12 | Image: a 6,996-word message by Fable 5.2 describing an image; GPT-6.2 Astra drew an SVG from it; 7 off-list components among 10,659 |
| C13 | Grading: 8,989 automatic full-credit matches, 15,939 judged; 94 of 1,212 repeated identical judge prompts got different grades (always by half a point); string H1 byte-exact once in 530 scored reads (via letter positions, against the rules); H2 literal 156/557; H3 grade 3 in 55/990, 23 byte-exact |
| C14 | Other masking studies: Neon on two Curie clues 29/100 vs 18/100; Carbon on an 827-word Curie clue 5/5 through 60% masking; decimal-digit channel 1/50 and 0/50 |
| C15 | Sound and film reconstructions (word counts, durations, section timings) |

The owner wants the revised paper to centre on one statement: **language models, out of the box, recover
specific information from messages that carry (almost) nothing a human reader can use.** Treat that statement
as a hypothesis under attack, not as a conclusion: your job is to find every reason the recorded data does
*not* support it, or supports something narrower.

## What "leakage" means here (check all that apply to your brief)

1. The target, an alias, the rubric, or anything derived from them reaching the **decoder's** input by any
   route other than the encoder's cleaned words (prompt templates, examples, system prompts, file names,
   metadata, answer-type hints that are too specific, list lengths, retries, caches, shared conversations).
2. Off-list words, letters, digits, counts, acrostics, punctuation or capitalisation patterns that carry the
   answer past the cleaning step (a cipher instead of meaning).
3. The judge seeing who played or which condition a guess came from; the judge being a player; grades that
   depend on wording rather than content.
4. Selection: targets, clues, readers or examples chosen after seeing outcomes; excluded or re-run calls;
   denominators that silently drop refusals or failures.
5. Protocol drift: prompts, effort settings, providers or token caps that differ between the arms being
   compared (for example a retry that silently changed the reasoning setting).
6. Familiarity: targets a model could guess from the answer type alone, or could know from training data.

## What to hand back

Write, inside the output directory your brief names:

- `REPORT.md`: the full report (long is fine; omission is not).
- `findings.json`: a list of objects
  `{"id": "A3-F01", "severity": "critical|major|minor|note", "title": "...", "what": "...",
    "evidence": [{"path": "...", "detail": "..."}], "affects": ["C2", "..."],
    "label": "Verified|Read|Inferred|Assumed", "recommended_action": "..."}`.
  Severity: **critical** = invalidates or reverses a headline claim; **major** = changes a reported number or
  its interpretation; **minor** = wording, precision or denominator slip; **note** = a caveat worth printing.
  Also record checks that came back clean: `"severity": "clean"` with what was checked and how many items.
- `scripts/`: every script you ran, runnable from the repository root with the checkout path as an argument
  (`--repo ~/UniversalSemanticTunneling`), standard library plus numpy/scipy/pandas only.
- `data/`: small machine-readable extracts that let a third party repeat your check without the 13 GB
  checkout (JSON Lines or CSV, UTF-8; include the sha256 of every source file a row came from).

Count from the files, never from memory or from another document's summary. When you quote a number, say
which file and which filter produced it. A check that cannot fail is not a check: before you report "N of N
passed", run the same check on a deliberately broken input and say what it reported.
