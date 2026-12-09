# Evaluations

One folder per evaluation. Each `README.md` opens with the claim, the result, the catch and the command that
checks it.

| Folder | Question | Headline result |
|---|---|---|
| [`game`](game/) | What did each player see, and how were guesses graded? | No leak found in 28,263 reader requests; re-graders confirmed 50 of 61 full credits. |
| [`cross-developer`](cross-developer/) | How often does a reader from another developer get the target? | 39% of low-effort assignments with 33 words, 28% with 20. |
| [`erasure`](erasure/) | Is the information in the words? | Three statements: 30 of 36 intact readings recovered, 0 of 90 with every word erased. |
| [`same-developer`](same-developer/) | Do models from one developer read each other better? | +1.0 points (interval -0.2 to 2.2); +3.3 when both models are at low effort. |
| [`no-reasoning`](no-reasoning/) | Can a model read with its reasoning switched off? | Kimi K3.1 Pro, reasoning disabled, earned full credit on 14 of 45 selected messages. |
| [`narrow-channel`](narrow-channel/) | What do fewer words, shorter messages and stranger lists cost? | Fewer words: 119 against 190 full credits of 552; ten words carry single concepts. |
| [`strings`](strings/) | What carried exact strings when they got through? | 156 of 557 readings of the 16-digit target exact, all by digit codes. |
| [`ratings`](ratings/) | What is each model's one rating, in the November fit? | Fable 5.2 127.4, Gemini 4 Carbon 123.7; GPT-6.2 Astra 7th of 29 (November fit; the rating reported since 2 December is `data/analysis/robust/ratings.csv`). |
| [`effort`](effort/) | What does a higher requested effort change? | High effort: writers about +9 points, readers about +4, on matched problems. |
| [`other-studies`](other-studies/) | What do the other masking, digit and image studies show? | A second reader: 25 of 30 lightly masked, 0 of 40 heavily masked. |
| [`humans`](humans/) | Can people read these messages? | Not run: no person has been tested. |

```bash
python3 -B tools/check_all.py     # every check in the repository; exit code 1 if anything fails
```
