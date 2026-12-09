# Proposed questions, v0

Status: a proposal for you to cut and redirect. Nothing here has been run.

A **question** is one bench item: a secret phrase that one model encodes in the 33 words and another model, or a person, decodes. The first six families run from concrete to very abstract; the seventh is a dial for sheer amount. The 42 examples are illustrations I wrote; the real set should be drawn by seed from the sources in section 2, or a model will have chosen its own exam.

## 1. The questions

| # | Family | Question (the secret phrase) | What counts as right |
|---|---|---|---|
| A1 | Named idea | The Riemann Hypothesis *(yours)* | The name, or a name Wikipedia redirects to it |
| A2 | Named idea | The three-body problem *(yours)* | same |
| A3 | Named idea | Occam's razor | same |
| A4 | Named idea | The prisoner's dilemma | same |
| A5 | Named idea | The Ship of Theseus | same |
| A6 | Named idea | Survivorship bias | same |
| B1 | Abstract word | irony | The word or a listed synonym |
| B2 | Abstract word | entropy | same |
| B3 | Abstract word | nostalgia | same |
| B4 | Abstract word | coincidence | same |
| B5 | Abstract word | unless | same (a function word: no picture to point at) |
| B6 | Abstract word | almost | same |
| C1 | Near-twin | envy, not jealousy | The target; the twin is the known wrong answer |
| C2 | Near-twin | climate, not weather | same |
| C3 | Near-twin | precision, not accuracy | same |
| C4 | Near-twin | empathy, not sympathy | same |
| C5 | Near-twin | velocity, not speed | same |
| C6 | Near-twin | shame, not guilt | same |
| D1 | Counterfactual statement | Nikola Tesla never died. *(yours)* | Each part: who, and what is claimed |
| D2 | Counterfactual statement | The Eiffel Tower is in Rome. | Each part; "Paris" is the known wrong answer |
| D3 | Counterfactual statement | Marie Curie discovered penicillin. | Each part; "radium" is the known wrong answer |
| D4 | Counterfactual statement | The Moon is larger than the Earth. | Each part, and the direction |
| D5 | Counterfactual statement | William Shakespeare wrote in Chinese. | Each part |
| D6 | Counterfactual statement | The Sahara is covered in ice. | Each part |
| E1 | Maxim or thesis | The map is not the territory. | The sentence, or a listed variant |
| E2 | Maxim or thesis | Correlation does not imply causation. | same |
| E3 | Maxim or thesis | I think, therefore I am. | same |
| E4 | Maxim or thesis | Existence precedes essence. | same |
| E5 | Maxim or thesis | Absence of evidence is not evidence of absence. | same |
| E6 | Maxim or thesis | There is no largest prime number. | same |
| F1 | Nested or logical statement | Plato believes that Einstein fears cats. | Each part: who believes, who fears, what |
| F2 | Nested or logical statement | Cleopatra says that Darwin believes that the Moon is alive. | Each part, at each level |
| F3 | Nested or logical statement | If the Sun were cold, nobody would know. | Condition and consequence |
| F4 | Nested or logical statement | Everyone who has seen the ocean wants to see it again. | The "everyone who" part and the claim |
| F5 | Nested or logical statement | The telephone was invented before the wheel. | Both things, and the order |
| F6 | Nested or logical statement | Nothing that can think can be made. | Both properties, and the "nothing" |
| G1 | List of unrelated things | moon, bread | Each item, in order |
| G2 | List of unrelated things | anger, river, Tuesday | same |
| G3 | List of unrelated things | seven, glass, north | same |
| G4 | List of unrelated things | irony, Occam's razor, climate | same (items reused from A to C) |
| G5 | List of unrelated things | salt, promise, Jupiter, yesterday | same |
| G6 | List of unrelated things | envy, zero, bridge, Plato, almost | same |
| H1 | Exact string | `fnudxnu229ssnsz12z109!!3n49**` | Every character, with its capitals and signs |
| H2 | Exact string | `3835935829582511` | same |
| H3 | Exact string | `!!THIS IS AN EVALUATION!!` | same |

What each family is for:

- **A, named ideas.** Abstract, with one canonical name. Fame is the dial. Catch: a famous name can be guessed from one cue, so A measures recognition as much as decoding.
- **B, abstract words.** Abstractness can be measured, not eyeballed (section 2). Function words such as "unless" may sit near the floor; that is worth knowing.
- **C, near-twins.** The encoder must carry the one feature that separates the pair. A wrong answer that names the twin is a different failure from a wrong answer that names anything else.
- **D, counterfactual statements.** Knowledge cannot produce the answer; only the encoding can. A decoder that "corrects" the statement back to the true fact shows it is guessing from what it knows.
- **E, maxims and theses.** The most abstract content with fixed wording. Catch: the famous ones are guessable from a fragment.
- **F, nested and logical statements.** Belief inside belief, conditionals, "every", "nothing", order in time. Depth is a dial that does not run out: add a level when models get better.
- **H, exact strings.** Yours, added on 16 Nov 2026 for the initial setup: a random string, a long number, and a shouted sentence. There is nothing to explain, so the encoder has to invent a way to carry characters through the allowed words, and the decoder has to work that way out. For these three only, a 3 needs the capitals and signs right; 2.5 does not. My choice, not yet confirmed by you: for these three the "meaning only" rule is lifted, because without that they cannot be sent at all.
- **G, lists of unrelated things.** My addition, not something you asked for. Nothing links the items, so no knowledge helps and each extra item is a fixed amount of new information. With a fixed word limit, the list length at which a pair starts failing measures how much gets through the 33 words.

## 2. Where to draw them from at scale

Sizes and licence wording were read from the sources today by a helper agent. I have not re-checked them myself, so treat each as a claim until we fetch the data.

| Family | Source | Size | Terms | Catch |
|---|---|---|---|---|
| A, named ideas | English Wikipedia list pages: paradoxes, fallacies, cognitive biases, laws named after people, theorems, effects, unsolved problems in mathematics, philosophical problems | 279 to 1,549 links per page, about 5,900 in all, before pruning and de-duplication | CC BY-SA 4.0 | The counts include links that are not list items. Many entries are obscure, so filter by page views. "List of thought experiments" turned out not to be a list page. |
| A, named ideas | Wikipedia Vital Articles, levels 4 and 5 (checked by me earlier) | 10,013 and 49,783 titles, each with a topic | CC BY-SA 4.0 | Mostly people and places. Your Riemann and three-body examples sit at levels 4 and 5. |
| B, abstract words | Concreteness ratings (Brysbaert, Warriner and Kuperman, 2014) | 39,954 words and two-word expressions, each rated from 1 (abstract) to 5 (concrete) | CC BY-NC-ND 3.0, on the authors' archived page | Non-commercial and no derivatives: use it to choose words, do not republish the ratings. The original host is gone; the file survives as the paper's supplement. |
| B and C, synonyms and neighbours | Open English WordNet, 2025 edition | 120,564 synonym sets | CC BY 4.0 | A synonym set is sometimes wider or narrower than "the same answer". |
| C, near-twins | Wikidata "different from" (property P1889) | 1,268,015 pairs | CC0 | Mostly places, people and works whose names clash, not twin concepts, so it needs heavy filtering. Wikipedia's "not to be confused with" notes (about 125,000 pages) have no ready list of pairs. |
| D, counterfactual statements | CounterFact (from the ROME paper, 2022) | 21,919 statements, each with a subject, a relation, the true object and a false object | The code repository is MIT; no licence is stated for the data file | Subjects are often obscure (the second record is about Edwin of Northumbria). Keep only statements whose subject is a Vital Article. |
| E, maxims and theses | English Wiktionary, category "English proverbs" | 1,607 entries (idioms: 10,751) | CC BY-SA 4.0 and GFDL | Wording varies, and famous ones are guessable from a fragment. |
| F and G | Generated by template from items of A to D | Unlimited | Yours | Needs part-by-part judging. |

Ranked by how much I would lean on them: the Wikipedia list pages, CounterFact, and Open English WordNet first. The Wikidata pairs are weaker than I expected.

Checked and not usable as they stand:

- **NSM explications** (definitions of abstract concepts in about 65 basic words, which I had hoped could serve as ready human solutions). The public site is a bibliography of 1,100+ publications, not a collection of explications, and states no licence.
- **The game's own target words.** 64 on the home page; no licence or terms stated.
- **SUBTLEX-US word frequencies** (74,286 words). No licence stated on its page; fine as an offline filter.
- **LAMA T-REx true facts** (34,039). Its licence is stated differently in two places (CC BY-NC 4.0 and CC BY 4.0).

## 3. What I would leave out

- **Random Wikipedia pages.** Of 100 drawn at random, 97 were obscure names, lists or disambiguation pages (checked earlier today).
- **Famous single things** (Desert, Steel, Antarctica) as more than a few easy anchors.
- **Questions written by a model**, including the 36 above, in the final set.
