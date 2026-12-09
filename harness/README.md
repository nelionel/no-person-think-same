# The harness

The code that ran every game in the benchmark, copied byte for byte from the research working tree on
30 November 2026 (base commit `99323f35` of the private research repository plus the uncommitted changes in
`working-tree-vs-99323f35.patch`). It is here as the record of what ran and so that a game can be replayed.
It is not edited in this repository.

```
pst/         the harness: prompts, cleaning, parsing, scoring, the OpenRouter client, the sampler, the runner
evals/       the three prompt templates and their slot texts, the cleaning rules (format_v0.md), the scoring rules (scoring_v0.md)
games/       the vocabularies (one JSON file each) and their history (versions_v0.md)
questions/   the 45 targets (proposed_v0.md), the judge's examples at every score (rubric_v0.jsonl), one later target (added_v1.jsonl)
configs/     the model roster with prices (models_v0.json) and a few example run configs
setup_page/  a generated page that shows every template with its slots filled
tests/       the harness's own tests; no network
```

## What each role is sent

- Writer: `evals/encoder_prompt_v0.txt`. Reader: `evals/decoder_prompt_v0.txt`. Judge:
  `evals/evaluator_prompt_v0.txt`. The text after the line `---` in each file is notes and is not sent.
- Slot texts (the kind of target, the meaning-only rule, the reading rule): `evals/prompt_parts_v0.json`.
- The judge is sent the target and the examples at each score from `questions/rubric_v0.jsonl`. The `notes` field of
  that file (scoring remarks for 17 targets) is **not** sent, and neither is the wrong-order rule for lists in
  `evals/scoring_v0.md`. That file also promises a sample graded by a person; no person graded any guess
  (`audit/04-scoring`, finding A4-F12).
- A request is one user message with that prompt, a `max_tokens` value, a `reasoning.effort` value and
  `response_format: json_object`. No system prompt, no examples, no earlier turns.
- `pst/clean.py` is the channel: lower-case, keep the allowed marks, replace every off-list word with `___`,
  cut after 1,000 game words.

## Run the tests

```bash
cd harness
python3 -B -m pytest -q -p no:cacheprovider     # 921 pass, 5 skipped, 3 expected failures
```

The three expected failures are stale tests in the working tree as copied (two concern the fake client used
for dry runs, one patches a function under a name that was later changed). They touch no recorded data and
are listed in `conftest.py` with their reasons instead of being edited away. The skipped tests replay paid
runs from their run folders, which stay in the private archive.

## Play a game yourself

Needs Python 3.11 or later with `httpx`, and an OpenRouter key in `OPENROUTER_API_KEY` (never committed).

```bash
cd harness
python3 -m pst.run plan --config configs/smoke_v0.json --run dry-example
python3 -m pst.run go   --run dry-example --dry-run        # the fake client: no key, no cost
python3 -m pst.run plan --config configs/smoke_v0.json --run my-run
python3 -m pst.run go   --run my-run --max-usd 2 --workers 8
python3 -m pst.run export --run my-run                      # runs/my-run/games.csv
```

The website in `site/play/` is a JavaScript port of the same prompts, cleaning and scoring, tested against
this code's recorded prompts.

## Known limits of the harness (see KNOWN_ISSUES.md)

- When a provider rejects a request field with HTTP 400, the client drops the field and retries. Eight
  max-effort writer requests lost their `reasoning` field this way and were still labelled max.
- The writer's prompt allows at most three punctuation marks in a row; the cleaner keeps longer runs.
- Vocabulary `bear-eat-fish` (v0) sends a translation table to both players. Later lists do not.
