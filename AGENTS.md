# Notes for AI agents working in this repository

This is the public record behind "Universal Semantic Tunneling". One model explains a secret using a tiny vocabulary,
another model guesses it. The repository holds every recorded game, the code that ran the games, one folder per
evaluation, a red-team audit of the first draft, generated claim tables, and a website. Read [REVIEW.md](REVIEW.md) first.

## Map

| Path | What | May you change it? |
|---|---|---|
| `data/benchmark/` | Every game, flat: `games.csv`, `encodings.jsonl.gz`, `readings.jsonl.gz`, `reasoning.jsonl.gz` | No. Rebuilt only by `tools/build_benchmark_export.py` from the private archive |
| `data/studies/` | Compact extracts of the follow-up studies (erasure, vocabulary and length, no-reasoning, ...), the games of 2 December 2026 (`balanced-20261202/`, `new-secrets-20261202/`), and exploratory multimedia Codex sessions (`multimedia-exploratory/`) | No. Rebuilt only by `tools/promote_studies.py`, `tools/build_balanced_study.py`, `tools/build_newsecrets_study.py`, and `tools/build_multimedia_exploratory.py` |
| `data/README.md` | Every file and every column of `data/`, one line each | Yes, whenever a column changes |
| `data/analysis/` | Outputs of analysis scripts. The rating, one number per model, is `robust/ratings.csv` (`tools/robust_tables.py`, from the benchmark and the games of 2 December); the November fit is `global/unified.csv` (`tools/unified_ratings.py`), with the fit by effort behind it, `global/players.csv` | Only by re-running the script named in the file |
| `evals/<id>/` | One evaluation: README, `check.py`, `expected.json`, `packet.md` | Yes, with care: a check must fail on corrupted data |
| `claims/`, `CLAIMS.md` | Every number this repository supports (`claims/numbers.json`, `claims/claims.json`, `claims/tables/`, `claims/prompts/`, `CLAIMS.md`), generated | No: run `tools/paper_numbers.py` |
| `audit/` | Red-team reports, one folder per audit, each with `REPORT.md`, `findings.json`, scripts | Add a new folder; do not rewrite an existing report |
| `KNOWN_ISSUES.md`, `audit/ISSUES.md` | What the data cannot show, on one page, and every audit finding with what was done. Generated from `audit/*/findings.json`, `audit/dispositions.json` and `audit/limits.json` | Edit `tools/_internal/dispositions_src.py` or `audit/limits.json`, run `tools/build_issues.py`. A "fixed" or "stated" entry must quote the file that carries it |
| `README.md` | Rendered from `tools/README.tmpl.md`, with every number filled in from the generated numbers | Edit the template, run `tools/render_post.py` |
| `harness/` | The code that ran the games, copied byte for byte from the research working tree | No. It is the record of what ran |
| `site/` | The static website (play the game, interactive exposition and plots of the findings) | Yes |
| `_drafts/` | Drafts of the announcement, kept on the author's machine (not part of the release) | Yes |

## Rules

1. **No number is typed.** Numbers are written by `tools/paper_numbers.py` from `data/`, into `claims/numbers.json` and
   `CLAIMS.md`. To add one, add it to that script with its data file and its computation, run the script, use the macro.
   `python3 -B tools/paper_numbers.py --check` must pass before a commit.
2. **Data is read-only.** If a data file looks wrong, write the evidence into a new `audit/` folder. Do not
   fix it in place.
3. **Say what the denominator is.** "Assigned" counts every planned reading, including refusals and token
   limits; "graded" counts only readings that got a grade. Rates are per assignment unless stated.
4. **Keep the vocabularies apart.** `bear-eat-fish` (v0) gave both players a translation key and enters no
   result (`"keyed": true, "used_in_results": false` in `data/benchmark/vocabularies.json`). `bear-eat-fish-v1`,
   `gen-z-v2` and `brain-fuck-v1` give the bare list and appear only in the follow-up studies.
5. **No claims about people.** No human reader was tested. Do not write that people cannot read these
   messages, here or on the site.
6. **A check that cannot fail is not a check.** When you add one, run it on a corrupted copy and record what
   it reported.
7. **No keys, no spending.** Nothing here needs a model API. Never commit a key; the site keeps a visitor's
   key in their browser only.

## Commands

```bash
python3 -B tools/check_all.py                  # everything below, with a summary table
python3 -B tools/paper_numbers.py --check      # the macros, tables and CLAIMS.md are current
python3 -B tools/check_data_dictionary.py      # data/README.md describes every data file and column
python3 -B evals/<id>/check.py                 # one evaluation
python3 -B tools/browse.py --game 12345        # one game in full
python3 -B tools/browse.py --question F1 --full-credit --cross-developer --limit 5
python3 -B tools/browse.py --vocabularies      # every word list in the release
(cd harness && python3 -B -m pytest -q)        # the harness's own tests (offline)
(cd site/play && node --test)                  # the site's game engine against the harness
```

## Vocabulary of this repository

Every data file uses the same column names; `data/README.md` describes each one.

- **writer / encoder**: the model that sees the target and writes the message. Data: `encoder_model`,
  `encoder_effort`; the READMEs say writer.
- **reader / decoder**: the model that reads the message and guesses. Data: `decoder_model`, `decoder_effort`.
- **message / clue / explanation / encoding**: the writer's text. `clue_raw` is as written, `clue_delivered`
  is what the reader saw (after cleaning, off-list words replaced by `___`; in the masking studies, after
  masking); `clue_words` counts its words, blanks included. A study names a message by `clue_id`.
- **target / secret / question**: what the writer was given. `question_id` like `F1`; the letter is the family.
  The targets a study used that are not among the benchmark's 45 are in `data/studies/targets.json`.
- **score / grade**: 0 to 3 in half points (`score`), given by the alias matcher or by the LLM judge (`grading`:
  `exact` or `judge`); empty when the reading failed (`outcome` says how).
- **full credit**: score 3 of 3, given by the alias matcher or by the judge. **strict recovery** (erasure study
  only, `faithful`): the whole proposition, or the exact characters.
- **cross-developer**: writer and reader made by different companies (`relation`: `cross_developer`,
  `same_developer`, `same_model`).
- **grid**: one of two planned sets of games, low effort and high effort. The low-effort grid has every model
  in both roles for every problem; in the high-effort grid one model wrote nothing and 12 writers wrote for only
  some problems (`evals/cross-developer`).
