<!-- Rendered by tools/render_post.py from tools/README.tmpl.md. Edit the template, not this file. -->
# Universal Semantic Tunneling

One language model gets a secret and a list of 33 allowed words. It writes a message. A model from a
different developer reads the message cold, with no examples, no shared key and no feedback, and names the
secret.

![How the game works: one model writes a message in a restricted vocabulary, other models read it alone and guess, a judge grades each guess from 0 to 3](site/assets/img/how-the-game-works.png)

![The secret was "Marie Curie discovered penicillin." Claude Fable 5.2 wrote it with a Gen-Z word list: "Chat, plot-twist: OG bigbrain (aura stan, cook 💀 aura, collab, twin bigbrain bag) OG peep ohio cheese spawn buff, opp 🥵, opp 💀. Frfr, bet!" Gemini 4 Carbon and Claude Fable 5.2 each answered with the secret word for word (3 of 3). GPT-6.2 Astra answered "Marie Curie was the first to discover that mold growing on cheese produces an antibiotic that can fight fever and save lives." (2.5 of 3)](site/assets/img/a-surprising-decoding.png)

A picked example, from the start of the video on the website: of the 25-word Gen-Z messages for statements, models from another developer read 1 of 4 in full.

**Play it:** the website, https://universal-semantic-tunneling.github.io (source in [`site/`](site/)), lets you guess
a secret, write for a model, or watch two models.
**Check it:** `python3 -B tools/check_all.py` recomputes every number below from the data.

## What the data show

1. **It works between developers.** On a grid of 28 models from five developers, a reader from another
   developer earned full credit in 39% of assignments. For false statements, which cannot be guessed, 17%.
2. **The information is in the words.** One reader recovered three statements in 30 of 36 readings of intact
   messages and in 0 of 90 readings of the same messages with every word erased and the punctuation kept.
3. **Sharing a developer barely helps.** In the November fit, with one rating per model on one scale, a writer and a reader from the same
   developer do about 0.9 point better than a mixed pair (95% interval -0.3 to 2.3). For scale:
   setting the writer to high effort instead of low adds about 11 points, and removing 13 of the 33 words costs about 17.
4. **Stranger word lists need longer messages.** With 20 bear-themed words and no key, readers from two other
   developers recovered a whole statement in 27 of 30 readings of messages longer than 250 words. With a list of
   five words: 5 of 22.

**No person has been tested.** Nothing here supports a claim about what people can or cannot read. The
instrument exists: the site serves a fixed sample of messages first and saves a visitor's answers, and
[`evals/humans`](evals/humans/) scores them against the models on the same messages. Nothing has been run, and
a web page cannot enforce test conditions.

## The rating: PELO

PELO is one number per model, the mean of its Encoder ELO (its rating as writer) and its Decoder ELO (as reader),
from every valid game of November and of 2 December (62,012 graded readings, 30 models): the column
`rating` of [`data/analysis/robust/ratings.csv`](data/analysis/robust/ratings.csv), beside `writer`, `reader`, the intervals
and the tie groups.
Models that the data do not separate share a tie group. On one common scale (100 = mean of the 29 released models
averaged over low and high effort):

- **Top tested effort setting (primary):** Claude Fable 5.2 and Gemini 4 Neon share the first tie group
  (Claude Fable 5.2 at 136.7, first in 48 of 100 refits
  on resampled secrets; 13 groups for 30 models).
- **Low-and-high average (same scale):** Gemini 4 Neon is first in the point estimate (129.2)
  and in 97 of 100 refits (15 groups); with intervals that are
  somewhat narrow and leave partners out, its first place is not established.

What PELO cannot show:

- **The intervals are approximate and somewhat narrow.** In a small simulation their spread was 0.88
  of the true error.
- **No interval contains the choice of partners**, and three reader models supply 57% of the graded
  readings.
- **GPT-6.2 Astra writes worse and reads better than GPT-6 Astra.** At top effort (`max`) the fit gives
  -3.6 points (-11.0 to +3.8); over low and high effort
  -4.7 points (-7.4 to -1.8); like-for-like games alone give
  -1.8 +- 4.3, not separated from zero. On a separate test of
  24 fresh random secrets ([`data/studies/new-secrets-20261202/`](data/studies/new-secrets-20261202/),
  1,536 graded readings), GPT-6.2 Astra as writer trails GPT-6 Astra by -0.26 grade points
  (-0.41 to -0.14, about -8.3 rating points).
- **The effort curves are shrunk toward the common effect.**

The November fit, which the audits used, stays in `data/analysis/global/unified.csv`. Every limit:
[`data/analysis/robust/README.md`](data/analysis/robust/README.md) and [`KNOWN_ISSUES.md`](KNOWN_ISSUES.md).

## What is here

| | |
|---|---|
| [`site/`](site/) | the website: play the game with a model, interactive exposition and plots of the findings |
| [`data/`](data/) | the 28,469 games of the November release, the 38,878 games of 2 December, Test B on 24 fresh random secrets (1,536 readings), the follow-up studies, and 52 archived exploratory multimedia Codex sessions (labelled `exploratory_uncontrolled`), with a dictionary of every column |
| [`evals/`](evals/) | one folder per evaluation: the claim, the catch, and a script that recomputes it |
| [`CLAIMS.md`](CLAIMS.md), [`claims/`](claims/) | every number, its data file and how it is computed, plus JSON numbers and prompt texts |
| [`KNOWN_ISSUES.md`](KNOWN_ISSUES.md), [`audit/`](audit/) | what the data cannot show, on one page; behind it, our own red-team of the first draft |
| [`harness/`](harness/) | the code that ran the games, unchanged |

To review it with an AI, start from [`REVIEW.md`](REVIEW.md).

## Run things

```bash
python3 -B tools/check_all.py
```

```bash
python3 -B tools/browse.py --random 5
```

```bash
python3 -B tools/build_workbench_data.py --out site/inspect/data
python3 -m http.server 8850 --bind 127.0.0.1 --directory site
```

The first line builds what the site's games, studies and audit pages read (about 80 MB, under a minute); the
second serves the site. Python 3.11 or later, with numpy and scipy. No network and no API key are needed to check
anything.

## Status

Prepared from 30 November to 3 December 2026 by the author with AI systems (Claude Fable 5.2, Claude Opus 5.5, and
Antigravity agents); the games of 2 December, Test B, the robust rating, and the exploratory multimedia archive were
added on 2–3 December 2026. The raw provider logs (13 GB) are in the author's private archive, and every released row
carries the hash of the record it came from.

Code: MIT ([LICENSE](LICENSE)). Data and text: CC BY 4.0 ([LICENSE-DATA.md](LICENSE-DATA.md)). The 33 words come
from the party game Person Do Thing (persondothing.com). This project is not affiliated with the game or with
any model developer.
