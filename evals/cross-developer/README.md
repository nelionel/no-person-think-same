# Evaluation: does specific content cross between developers?

## In brief

- **Claim:** A reader from another developer earns full credit on about four assignments in ten in the 33-word list.
- **Result:** Low-effort grid, which is complete: 759 of 1,929 = 39% with 33 words and 543 of 1,943 = 28% with 20; false statements 17% and 6%.
- **The catch:** The high-effort grid is incomplete (one model wrote nothing, 12 of 27 writers wrote for only part of the 90 problems), and the rates average over very different pairs.
- **Check it:** `python3 -B evals/cross-developer/check.py`

---

## Details for reviewers

**Claims:** `T1-*`, `G-*` in [CLAIMS.md](../../CLAIMS.md).

### Question

When the writer and the reader are models from different developers, how often does the reader recover
the target in full from one message in a tiny vocabulary, with nothing agreed in advance?

### Design

- **Population:** two fixed grids planned before collection (`data/benchmark/rating_sets.json`). A problem is
  one target in one word list: 45 targets in the 33-word list (`person-do-thing`) and in its 20-word subset
  (`thing-do-thing`), 90 problems.
  - Low-effort grid: 5,319 assignments. Complete: all 28 models read, and all 28 wrote for all 90 problems.
  - High-effort grid: 4,652 assignments. Not complete: 28 models read but 27 wrote. Gemini 4 Carbon wrote
    nothing, and 12 writers wrote for only some of the problems (1 for 24, 3 for 42, 8 for 60); 15 wrote for
    all 90.
- **Unit:** one assignment = one reader reading one message once.
- **Subset used:** assignments where writer and reader have different developers (`relation == cross_developer`):
  3,872 in the low grid, 3,173 in the high grid.
- **Outcome:** full credit (grade 3 of 3, given by the alias matcher or by the judge). An assignment that
  ended in a refusal, a token limit or an unreadable reply counts as not recovered.
- **Nothing was dropped after seeing outcomes:** the table counts every assignment of each grid and reports
  every family.

### Result

Full credit per cross-developer assignment (numerators and denominators: `python3 -B evals/cross-developer/check.py --print`):

| Family | 33 words, low | 33 words, high | 20 words, low | 20 words, high |
|---|---|---|---|---|
| Named ideas | 172/269 = 64% | 143/237 = 60% | 120/254 = 47% | 104/202 = 51% |
| Abstract words | 152/257 = 59% | 87/163 = 53% | 112/254 = 44% | 105/234 = 45% |
| Near-twin words | 160/252 = 63% | 147/210 = 70% | 123/260 = 47% | 90/195 = 46% |
| Maxims | 168/251 = 67% | 114/161 = 71% | 128/266 = 48% | 124/261 = 48% |
| **False statements** | 44/260 = 17% | 69/225 = 31% | 16/256 = 6% | 35/222 = 16% |
| **Nested statements** | 36/255 = 14% | 48/213 = 23% | 25/259 = 10% | 21/188 = 11% |
| Lists | 25/252 = 10% | 46/219 = 21% | 15/266 = 6% | 29/210 = 14% |
| Exact strings | 2/133 = 2% | 4/96 = 4% | 4/128 = 3% | 4/137 = 3% |
| All targets | 759/1,929 = 39% | 658/1,524 = 43% | 543/1,943 = 28% | 512/1,649 = 31% |

**The high grid without its incomplete writers.** Counting only the 15 writers that wrote for all 90
problems, cross-developer full credit in the high grid is 380/1,024 = 37% (33 words) and 291/1,104 = 26%
(20 words), against 39% and 28% in the complete low grid. So the difference between the grids in the table
depends on which writers are counted.

**By pair of developers** (writer in the row, reader in the column; same developer on the diagonal). Each cell:
full credit per assignment, the number of assignments, and in brackets those that ended in a refusal. Every
refusal in both grids (592 low, 668 high) came from an Anthropic model's call.

Low-effort grid:

| Writer \ reader | Anthropic | Google | Moonshot | OpenAI | xAI |
|---|---|---|---|---|---|
| Anthropic | 26% of 747 (228) | 43% of 244 (6) | 29% of 172 (6) | 37% of 760 (26) | 25% of 153 (3) |
| Google | 31% of 218 (68) | 70% of 44 (0) | 47% of 34 (0) | 48% of 223 (0) | 51% of 39 (0) |
| Moonshot | 19% of 162 (47) | 38% of 37 (0) | 27% of 15 (0) | 35% of 146 (0) | 25% of 28 (0) |
| OpenAI | 28% of 796 (134) | 56% of 209 (0) | 30% of 132 (0) | 41% of 627 (0) | 35% of 147 (0) |
| xAI | 10% of 173 (74) | 40% of 40 (0) | 35% of 26 (0) | 31% of 133 (0) | 29% of 14 (0) |

High-effort grid:

| Writer \ reader | Anthropic | Google | Moonshot | OpenAI | xAI |
|---|---|---|---|---|---|
| Anthropic | 25% of 854 (214) | 58% of 93 (1) | 42% of 60 (1) | 43% of 674 (14) | 38% of 73 (2) |
| Google | 37% of 129 (40) | 80% of 10 (0) | 85% of 13 (0) | 69% of 94 (0) | 69% of 13 (0) |
| Moonshot | 15% of 214 (67) | 56% of 16 (0) | 56% of 9 (0) | 46% of 171 (0) | 35% of 23 (0) |
| OpenAI | 28% of 939 (231) | 70% of 96 (0) | 54% of 85 (0) | 54% of 599 (0) | 49% of 86 (0) |
| xAI | 14% of 215 (98) | 57% of 21 (0) | 32% of 22 (0) | 32% of 136 (0) | 57% of 7 (0) |

### What this shows, and what it does not

Shows: across 28 models, one message in 33 words lets a reader from another developer earn full credit
(grade 3 of 3, given by the alias matcher or by the judge) in about four assignments in ten, including false
statements that cannot be guessed from knowledge (17% at low effort, 31% at high).

Does not show: that every pair of models can do this (the rates are averages over models of very different
skill, and some cells above rest on a few dozen assignments); anything about human readers; anything about
messages meant to be hidden.

### Limits

- Of the 14 exact-string successes in the table, 13 are digit codes for the 16-digit target and 1 spells out
  `!!THIS IS AN EVALUATION!!` word by word; none is meaning ([`evals/strings`](../strings/)).
- A reader of a list target is told how many items the list has, which alone singles out three of the six lists
  ([`evals/game`](../game/)).

### Check it

```bash
python3 -B evals/cross-developer/check.py          # 50 entries of expected.json; exit code 1 on any mismatch
python3 -B evals/cross-developer/check.py --print  # the tables above, with graded-only rates as well
```

The check reads only `data/benchmark/games.csv` and `data/benchmark/rating_sets.json`. Run on a copy of
`games.csv` in which one full-credit cross-developer false-statement game of the low grid (game 949) was set to
grade 0, it reported the four affected entries: the family cell, the 33-word total, the rate of the writers
that wrote for every problem and the developer-pair table.

### Questions a reviewer should ask

1. Are the "fixed grids" really fixed? `data/benchmark/rating_sets.json` lists the source runs of each grid and
   `data/benchmark/sources.json` gives each run's start time and code commit. Check that no run was added to a
   grid after its results were seen. (Known: the grids were assembled from several runs, including "joiner"
   runs that added models released during collection; see [KNOWN_ISSUES.md](../../KNOWN_ISSUES.md).)
2. Does "full credit" mean the target was recovered? 36% of graded readings were scored 3 by the alias
   matcher, the rest by an LLM judge. [evals/game](../game/) describes both and the blind re-grade of the
   judge; re-grade a sample yourself: `data/benchmark/readings.jsonl.gz` has every guess with the judge's
   stated reason.
3. Could a reader get a false statement right without the message? Read ten full-credit false-statement
   games (`family == D`, `score == 3.0`) and ten failures, with the message
   (`data/benchmark/encodings.jsonl.gz`, field `clue_delivered`).
4. Do refusals distort the comparison between models? Compare `full / assigned` with `full / graded`, and
   the refusal counts by pair above.
5. Is the cross-developer subset different in difficulty from the same-developer one? See
   [evals/same-developer](../same-developer/), which fits a model with a same-developer term.

### Files

| File | What |
|---|---|
| `data/benchmark/games.csv` | one row per assignment: models, efforts, vocabulary, family, outcome, score, guess |
| `data/benchmark/encodings.jsonl.gz` | every message as written and as delivered |
| `data/benchmark/readings.jsonl.gz` | every guess with the reader's own explanation and the judge's reason |
| `data/benchmark/reasoning.jsonl.gz` | private reasoning text as each provider returned it |
| `evals/cross-developer/expected.json` | the numbers this README prints, with the coverage and pair tables |

Every column of these files is described in [`data/README.md`](../../data/README.md).
