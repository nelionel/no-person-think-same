# Game versions and prompt history

## Five-word and Bear short encodings, 18 November 2026

`brain-fuck-v1` is an explicit experimental version with the flat vocabulary `apple, brain, can, fuck, plus`. The short-encoding comparison renders both this version and `bear-eat-fish-v1` under the neutral prompt title “a word game.” Both roles get the same alphabetical vocabulary and the regular meaning-only rule. The writer receives the target. The reader receives its type and the cleaned clue. Per-request prompt hashes and the six word caps are recorded in `results/short-encodings-followup-20261118/`.

`gen-z-v1` records the owner's initial 33-word Gen-Z list. The file preserves the proposed groups and capitalized forms. Game tokens use the lowercase alphabetical list, and both prompts use the neutral game title and the same vocabulary line. [Short Encodings extension](../results/short-encodings-gen-z-20261121/protocol.md)

`gen-z-v2` records the owner's revised list for the collected grid. Each listed entry counts once. For example, `run-it-back`, `67`, and each listed emoji are single game words. Punctuation may attach to the outside of an entry. The writer and decoder get the same list in lowercase and without category headings. [Gen-Z v2 vocabulary](gen-z-v2.json)

## Bear-Eat-Fish prompt change, 18 November 2026

| Stored condition ID | Encoder prompt | Decoder prompt | Evaluation record |
|---|---|---|---|
| `bear-eat-fish` (v0) | Grouped vocabulary and explicit word-to-meaning key | Same key and the cleaned clue | In the published calibration, 276 encoder prompts and 408 decoder prompts contained the key. Of 552 planned readings, 287 were scored. |
| `bear-eat-fish-v1` | The 20 allowed words, alphabetized in one list | The same list and the cleaned clue | Introduced after the calibration. No v1 observations in that release. |

New plans resolve the short name `bear-eat-fish` to v1 and put the explicit ID in the saved config, plan, sample IDs and run records. The archived v0 condition can be reconstructed with `load_recorded_game("bear-eat-fish")` and the original prompts are retained under their recorded hashes. Use `pst.run plan --replay-versions` with a fresh output folder to reconstruct an archived plan offline. Compare outcomes within a prompt version. The v0 calibration measures communication with an externally supplied key.

## Status of the versions (17 November 2026)

| Version | Words | Handicap measured | Status |
|---|---|---|---|
| Person-Do-Thing | 33 | 0 (the standard) | in use |
| Thing-Do-Thing | 20 | +17.5 (14.4 to 21.4) | in use |
| Bear-Eat-Fish | 20 | +35.4 (31.8 to 40.1) | listed, skipped for now |

Bear-Eat-Fish is skipped in the rated round by the owner's decision of 17 November 2026 ("skip it for now, but do not delete / edit code. make sure it is still listed"): a provider's content filter refuses 55% of the explanations and 57% of the decodings asked of Anthropic models in it, so it cannot rate them fairly. Nothing about it is removed or changed: its word list (`games/bear-eat-fish.json`), its place in the harness and on the setup page, and its games in `runs/calibration-20261117` all stay. To use it again, name it in a run's `versions`.

Status: a proposal. Nothing here has been run.

A game version is a word list. The rules, the format, the questions and the scoring are shared, so a score in one version can be set beside the same question's score in another.

## 1. Person-Do-Thing (standard, 33 words)

| Kind | Words |
|---|---|
| World | person, place, thing |
| Do | do, feel, go, have, like, make, say, see, think, use, want |
| How | big, far, fast, good, hard, hot, many, real |
| Glue | before, more, other, in, up, same, again, and, but, yes, no |

## 2. Thing-Do-Thing (hard, 20 words)

A subset of the 33: one word for each basic job, and no second word for any job.

| Kind | Words | Jobs |
|---|---|---|
| World | thing | the only noun |
| Do | do, go, have, make, see, say, think, want | act, move, own, cause, perceive, speak, think, desire |
| How | big, good, far, many | size, worth, distance, number |
| Glue | and, no, in, before, more, other, same | join, deny, contain, earlier, degree, different, identical |

Left out (13): person, place; feel, like, use; fast, hard, hot, real; up, again, but, yes.

What becomes hard: people and places have to be built from "thing"; feelings from "think" and "want"; height, heat, speed and hardness have no word; likeness has only "same".

The 20 are my choice. Swap any word you like; the only thing that matters downstream is that the list has 20.

## 3. Bear-Eat-Fish (20 words)

Thing-Do-Thing word for word, in bear words. Your sentence could be read two ways; on 16 Nov 2026 you chose the first. The other is kept below for the record.

### Historical v0 design (16 November 2026)

| Thing-Do-Thing | Bear-Eat-Fish | Why this bear word |
|---|---|---|
| thing | fish | what a bear deals with |
| do | eat | what a bear does |
| go | roam | |
| have | catch | |
| make | dig | |
| see | sniff | a bear's main sense |
| say | growl | |
| think | dream | |
| want | hunger | |
| big | fat | |
| good | honey | |
| far | woods | deep in the woods |
| many | river | a river of them |
| and | cub | comes along |
| no | claw | struck out |
| in | den | |
| before | winter | last winter |
| more | climb | higher |
| other | wolf | the other animal |
| same | bear | one's own kind |

Eighteen of these are from your 40-word example; "hunger" and "wolf" are new, and "sleep" from your example is unused. The last seven pairs are conventions, not meanings: nothing about a cub means "and". That is why the table has to be given to both players.

What it measures: the same game with every label changed. A gap between Thing-Do-Thing and Bear-Eat-Fish is then the cost of unfamiliar labels, and nothing else.

### Not chosen: bear words only where one means the same; plain glue kept

This is how your 40-word example is built. No table is needed.

| Kind | Words |
|---|---|
| World | fish |
| Do | eat, roam, catch, dig, sniff, growl, dream, want |
| How | fat, good, far, many |
| Glue | and, no, in, before, more, other, same |

Nine bear words of 20. What it measures: a themed vocabulary whose meanings drift a little (to sniff is not quite to see), so it is not the same game as Thing-Do-Thing.

## 4. What changes elsewhere

- The prompts take the game's name and its word list. For a table game they also print the table, to the encoder and to the decoder.
- The format file's checks are unchanged; the list of allowed words comes from the game.
- I assumed the same 42 questions are asked in every version.
- "Bear" is the describing player's title in your example. In the chosen version it is also a word, standing for "same".
- The three versions as data: `games/person-do-thing.json`, `games/thing-do-thing.json`, `games/bear-eat-fish.json`. If a word changes, change it there and in the tables above.
