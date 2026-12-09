# Evaluation: one model reading with its reasoning switched off

## In brief

- **Claim:** One model, Kimi K3.1 Pro, decoded selected messages with its reasoning switched off.
- **Result:** With `reasoning: {"effort": "none"}` and zero reported reasoning tokens, it earned full credit on 14 of 45 selected messages, partial credit on 23 and nothing on 8.
- **The catch:** The 45 messages were chosen for being readable, and no run gave the same prompts with reasoning on, so this is not a rate of reading without reasoning.
- **Check it:** `python3 -B evals/no-reasoning/check.py`

---

## Details for reviewers

**Claims:** `N1`–`N7` in [CLAIMS.md](../../CLAIMS.md). **Audit:** [`audit/07-reasoning`](../../audit/07-reasoning/REPORT.md)
(`findings.json`).

Every number below is printed by `python3 -B evals/no-reasoning/check.py --print`, except those marked with an
audit finding id: those were counted by audit 07 from the private raw logs and receipts.

This evaluation is the Kimi study alone. On 2 December 2026 the author decided that reasoning switched off is
analysed for Kimi only: the repository no longer holds an analysis of readings with and without reported reasoning
across models (audit 07's findings on it stay on record, `audit/ISSUES.md`).

### Question

Can a model read these messages with its reasoning switched off?

### Design and result

**Design** (`data/studies/no-reasoning/kimi.jsonl`, one row per target; `SOURCE.md` says how it was built).
For each of the 45 targets, the benchmark message that other reader models had decoded best was given once to
Kimi K3.1 Pro with `reasoning: {"effort": "none"}`. "Best" is the mean over other reader models of each
model's mean grade, with Kimi and the writer's model left out and ties broken by more readers, then more
readings, then the earliest message; audit 07 re-derived the same 45 messages from that rule (REPORT section
A3, finding 07-F04). The request went only to one provider (Alibaba) with no fallback (finding 07-F01). The
guess was graded as in the benchmark: exact matcher first, then the judge.

**What the provider reported.** All 45 replies report zero reasoning tokens and carry no reasoning text
(claim `N5`); all 45 begin with the guess, with nothing before the reply object (`N6`); each took one HTTP
attempt, and the file has one row per target.

**Result** (claims `N1`–`N4`): full credit on 14, partial credit on 23, nothing on 8; mean grade 1.58. Ten of
the 14 full credits came from the exact matcher and 4 from the judge.
Its scores follow how hard a secret is for models in general: the rank correlation between its 45 scores and
the mean score that every graded reading of the same secret earned in the low-effort grid is 0.60 (computed by
`check.py`; the website's scene shows it as −0.60 against difficulty).

| Family | Full credit / targets |
|---|---|
| Named ideas | 3 / 6 |
| Abstract words | 3 / 6 |
| Near-twin words | 3 / 6 |
| Maxims | 2 / 6 |
| False statements | 1 / 6 |
| Nested statements | 1 / 6 |
| Lists | 1 / 6 |
| Exact strings | 0 / 3 |

**Cautions.**

1. **One attempt per target is on file.** The study folder holds exactly one reply per target and the
   collector keeps every attempt, but the folder was never under version control and no outside log covers
   the run, so a discarded earlier batch cannot be ruled out from the files. No sign of one was found
   (finding 07-F02).
2. **The selection was mostly a tie-break, on thin evidence.** 44 of the 45 chosen messages had a perfect
   mean grade from other readers (`N7`; the other, H1, had 2.5). The choice was among a median of 135 eligible
   messages per target (88 to 363). Behind each chosen message stand a median of 4 other reader models (2 to
   8; only 2 for 4 targets) and a median of 4 graded readings (2 to 30; 3 or fewer for 15 targets). In 44
   targets many messages tied at a perfect mean (median 32, at most 221), and 17 targets were settled by the
   earliest message (finding 07-F05). The messages were chosen for being readable, so 14 of 45 leans high for
   this model.
3. **The three string targets got no full credit.** The guesses were "2^64" for H1 (0.5), an object listing
   the numbers 0 to 16 for H2 (0) and the four characters `"\n"` for H3 (0).
4. **The line between partial credit and none moves under re-grading; the 14 full credits do not.** The 35
   judged readings were graded again, blind, by two fresh instances of the judge's model (the example games
   in `data/studies/judge-regrade/regrades.jsonl`; all 35 are there, with the recorded grade unchanged).
   With the 10 exact matches kept, full / partial / zero is 14 / 23 / 8 as recorded, 14 / 21 / 10 with
   re-grader A and 14 / 19 / 12 with re-grader B.
5. **No independent check of what the provider ran, and no matched condition with reasoning on.** The reply
   sizes and billing fit zero hidden tokens, but the archive has no other call served by this provider, and
   its throughput was lower than that of every provider that served Kimi with reasoning in the benchmark runs
   (finding 07-F03), which fits slower serving as well as unreported work. No run gave the same 45 prompts to
   the same model and provider with reasoning on. In the benchmark itself Kimi K3.1 Pro reported reasoning
   tokens in all 772 of its graded readings (none with zero); four earlier readings of the same prompts by
   this model ran with reasoning on other providers and at other efforts, which makes them a curiosity, not a
   control (finding 07-F07).

What this part shows: this model, asked not to reason and reporting no reasoning, named the target on 14
messages that other models had found readable. What it does not show: how much reasoning helps (there is no
matched comparison), what the model would do on messages not chosen for readability, or anything about the
provider's internal processing.

**What zero reported reasoning tokens establishes for these replies, and what it does not.**

- It establishes that the provider's usage report said zero and that no private reasoning text came back.
- It does not establish that the provider did no work outside the count. That is the provider's word.
- It says nothing about computation inside the model's forward passes. A long guess is itself written token
  by token, which is serial computation in the open (audit 07 notes this for the Kimi replies, finding
  07-F03).

### What this shows, and what it does not

Shows: one model recovered some targets with reasoning disabled.

Does not show: a rate of reading without reasoning (the 45 messages were selected for readability); that no
hidden computation took place (the token counts are the provider's reports, and nothing is known about
computation within a forward pass); that reasoning does not help. Nothing here says anything about human
readers.

### Check it

```bash
python3 -B evals/no-reasoning/check.py            # 24 entries against expected.json, 7 claims against claims/claims.json; exit 1 on any mismatch
python3 -B evals/no-reasoning/check.py --print    # every number
```

It reads `data/studies/no-reasoning/kimi.jsonl`, `data/studies/judge-regrade/regrades.jsonl`,
`data/benchmark/games.csv` (for the ease of each secret in the low-effort grid and for this model's benchmark
readings), `data/benchmark/rating_sets.json` and `claims/claims.json`.

**It was shown to fail.** Each of two corrupted copies, made in a scratch directory and passed with
`--data DIR`, made the check exit 1:

- `kimi.jsonl`, one full credit (A4) changed to 2.5: 8 entries and claims `N2`, `N3` reported.
- `regrades.jsonl`, re-grader A's grade of one judged Kimi reading (item I133) changed from 0.5 to 0: the
  re-graded split reported.

### Questions a reviewer should ask

1. Are the zero counts real? They are the provider's reports; audit 07 found the replies' sizes and billing
   consistent with zero hidden tokens (finding 07-F03) but could not see inside the provider.
2. Would the Kimi result hold on messages chosen at random? Nobody has run that, nor the same 45 prompts with
   reasoning on.
3. Which successes are only partial credit under a different grader? Compare the recorded and re-graded
   grades of the 35 judged Kimi readings in `regrades.jsonl`.

### Files

| File | What |
|---|---|
| `data/studies/no-reasoning/kimi.jsonl` | the reasoning-disabled study: request settings, what the provider reported, guess, grade, how each message was chosen |
| `data/studies/judge-regrade/regrades.jsonl` | blind re-grades, including the 35 judged Kimi readings |
| `data/benchmark/games.csv` | the benchmark readings, for the ease of each secret and this model's own benchmark readings |
| `audit/07-reasoning/` | the audit of recorded reasoning and of the Kimi receipts |
| `evals/no-reasoning/expected.json` | the values the check compares against |
