# Reviewing this work, with or without an AI

This repository is laid out so that a claim can be checked in minutes by a person, by a chat model you paste
files into, or by a coding agent that can run scripts. Nothing here asks you to trust a summary: every
number in this repository is produced by a script from files in `data/`, and every evaluation has a folder that
says what was claimed, what was done, and how to break it.

## The ten-minute path

```bash
git clone https://github.com/nelionel/universal-semantic-tunneling && cd universal-semantic-tunneling
python3 -B tools/check_all.py            # recompute every number this repository prints; exit code 1 if any differs
python3 -B tools/browse.py --random 5    # print five random games in full: target, message, guess, grade, reasons
```

Python 3.11 or later. The checks use only the standard library, except the rating fits (numpy and scipy).
No network, no API key and no model call is needed to verify anything.

Then read, in this order: [KNOWN_ISSUES.md](KNOWN_ISSUES.md) (what is wrong or weak, found by our own
red-team), [CLAIMS.md](CLAIMS.md) (every number, its data file and its computation), and the folder of the
evaluation you care about in [`evals/`](evals/).

## One folder per evaluation

| Folder | What it lets you check | Files besides `README.md` |
|---|---|---|
| [`evals/game`](evals/game/) | What each player saw, whether a target could leak, what a grade means and how stable the judge is | check, expected, packet |
| [`evals/cross-developer`](evals/cross-developer/) | How often a reader from another developer earns full credit (grade 3 of 3, given by the alias matcher or by the judge); what each grid covers; rates by pair of developers | check, expected, packet |
| [`evals/erasure`](evals/erasure/) | With every word erased and punctuation kept, recovery is zero | check, expected, packet |
| [`evals/same-developer`](evals/same-developer/) | How much better same-developer pairs do, on the global rating scale and on each grid alone | check, expected, packet |
| [`evals/ratings`](evals/ratings/) | One rating per model on one scale, with its own failures counted and not; the fit by effort that tests it | check, expected, packet |
| [`evals/effort`](evals/effort/) | What a higher requested effort changes, on matched problems and in the rating model | check, expected, packet |
| [`evals/no-reasoning`](evals/no-reasoning/) | One model, Kimi K3.1 Pro, reading selected messages with its reasoning switched off | check, expected, packet |
| [`evals/narrow-channel`](evals/narrow-channel/) | Fewer words in the list and in the message; stranger lists; whether a guess fits another target | check, expected, packet |
| [`evals/strings`](evals/strings/) | Exact strings mostly fail, and their successes are codes | check, expected, packet |
| [`evals/other-studies`](evals/other-studies/) | Studies on which no claim rests: other masking, digits, image, sound, film | check, expected, packet |
| [`evals/humans`](evals/humans/) | Nothing yet: no person has been tested. The protocol, and a script that scores saved answers against the models | analyze, packet |

What the files are:

- `README.md` (every folder): first the claim, the result, the catch and the command that checks it; then
  the question, the design, the result with numerators and denominators, what it does and does not show, the
  known issues, and **questions a reviewer should ask**.
- `check.py` (every folder with data): recomputes the numbers from `data/` and exits with code 1 on any
  mismatch. Each README records what its check reported on a deliberately corrupted copy of its data.
- `expected.json` (next to every `check.py`): the numbers the check compares against.
- `packet.md` (every folder): one self-contained file (claim, design, a fixed sample of the data rows,
  the check's output, the known issues) sized to paste into a chat model that cannot run code. Built by
  `tools/build_packets.py`.

## Which numbers come from `audit/`

Most numbers are computed from `data/`. These claims in [CLAIMS.md](CLAIMS.md) are computed from files under
`audit/` instead:

- `A8`-`A13`, `A9b`, `A10b`: the leak scan of audit 01 (`audit/01-decoder-inputs/data/`). Its counts come from
  the private raw logs: the files here are the scan's summaries and its row-level list of reader prompts, not
  the prompts themselves.
- `A1`-`A5`: how many numbers of the first draft the audit traced (`audit/05-claims-reproduction/data/claims.csv`).
- `A6`, `A7-*`: how many findings the audits recorded (`audit/*/findings.json`).
- `GL8`: the 20-word-list handicap from the independent refit of the rating model
  (`audit/12-global-ratings/data/independent_fit.json`).
- `RB16`-`RB18`: two numbers of the review of the robust rating, the spread of its intervals in a small simulation and
  GPT-6.2 Astra against GPT-6 Astra on like-for-like games (`audit/14-robust-ratings/data/review_numbers.json`). They are
  transcribed from the review, which ran outside this repository; nothing here recomputes them.

The study files in `data/studies/` are themselves built from the audits' extracts under `audit/*/data/` by
`tools/promote_studies.py`.

## Reviewing with a chat model

Paste an evaluation's `packet.md` and a prompt like this one. It is written to produce objections, not
agreement: a model handed a claim tends to confirm it.

```text
You are reviewing one evaluation from a research repository about language models communicating
through tiny vocabularies. Below is the claim, the design, the data and the authors' own list of known issues.
Your job is to find the strongest reason the claim is wrong, overstated, or explained by something
other than what the authors say. Work from the data rows, not from the summary. For each objection:
quote the rows or the design detail it rests on, say what result would settle it, and say whether
the authors' known issues already cover it. If after a real attempt you find nothing, say what you
checked. Do not suggest improvements to the writing.

<paste packet.md here>
```

Useful follow-ups: "Recount the headline number from the rows yourself." "Read twenty of the guesses the
judge gave full credit and tell me which you would not have." "Which of the known issues, if it were worse
than the authors say, would reverse the result?"

## Reviewing with a coding agent

Point the agent at the repository. [`AGENTS.md`](AGENTS.md) tells it where things are and what it may not
change. A good first instruction:

```text
Read REVIEW.md, KNOWN_ISSUES.md and CLAIMS.md. Run tools/check_all.py. Then pick the evaluation the
main results lean on most, read its folder in evals/, and try to break its claim using the data in data/.
Write your own check script instead of trusting evals/<id>/check.py. Report what you could not verify.
```

Things worth asking an agent to do that we did with our own red-team (reports in [`audit/`](audit/)):
scan every reader prompt for the target; look for ciphers in the messages; re-grade a sample of guesses
blind; recount the erasure study from its rows; read the recorded reasoning for signs that a reader knew
the answer before reading.

## What you cannot check from this repository

- The raw provider logs (13 GB: every request and reply body) are in the author's private archive. Each study
  row names the archive file it came from and that file's sha256 (`source_file`, `source_file_sha256`);
  `data/benchmark/EXPORT.json` gives the sha256 of every archive file the benchmark export was built from. Ask
  for the archive to follow a row back. The leak scan (claims `A8`-`A13`) ran on these logs.
- Whether a model's reported reasoning-token count reflects what it did. That is the provider's word.
- Anything about human readers. There is no human data. [`evals/humans`](evals/humans/) has the protocol and
  the site has the instrument.
- The outside sources in `audit/10-references/references.verified.bib`. Audit 10 checked them against their sources; no result here uses
  an outside benchmark number.

## Reporting a problem

Open an issue with the claim ID from `CLAIMS.md`, the rows or the script that show the problem, and what you
expected. A problem we can reproduce goes into `KNOWN_ISSUES.md` with your name, whether or not it helps
the results.
