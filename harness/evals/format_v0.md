# The format, v0

Status: a proposal. Nothing here has been run, and no code has been changed to match it.

The same rule for an explanation applies to a model and to a person typing on the website. Only the envelope differs: a model replies with JSON, a person fills a text box.

## 0. Game versions

The allowed words come from the game version (see `games/versions_v0.md`): 33 for Person-Do-Thing, 20 for Thing-Do-Thing, 20 for Bear-Eat-Fish. Every other step is the same in every version. The examples below use Person-Do-Thing.

## 1. The envelope (models only)

The whole reply must be one JSON object:

- encoder: `{"explanation": "<text>"}`
- decoder: `{"guess": "<top guess>", "reasoning": "<why, with quotes from the explanation>"}`

Where a model supports it, the request also asks the API for JSON output. A reply that cannot be read as that object gets one more try; this is the only retry left.

## 2. The explanation: nothing fails, and what is not allowed is struck out

Your decision of 16 Nov 2026: a word outside the list does not fail an encoding. So the program no longer passes or fails an explanation. It cleans it and counts what it removed:

1. **Words.** A word is an unbroken run of letters. A word that is not on the game's list, ignoring case, is replaced by `___`. That covers other forms of the listed words ("things", "said"), names, number words and other languages.
2. **Characters.** A chunk containing a digit, a symbol, an emoji or a non-English letter is replaced by `___`.
3. **Marks.** These stay: `. , ! ? ; : ' " ( ) -`. A chunk of marks with no word in it is dropped, which is what removes Morse-like patterns.
4. **Length.** Words after the 1000th are cut. The encoder prompt says that longer explanations are better.
5. **Case and layout.** Everything is put in lower case and on one line.

Striking out is my choice within your decision. The alternative is to leave the words in for the decoder to read, and then a model could simply write the secret.

What the decoder would see:

| The encoder wrote | The decoder sees | Struck |
|---|---|---|
| `Big hot place. No person.` | `big hot place. no person.` | 0 of 5 |
| `big hot places` | `big hot ___` | 1 of 3 |
| `person have 2 thing` | `person have ___ thing` | 1 of 4 |
| `persona grande` | `___ ___` | 2 of 2 |
| `thing ... ..- -. thing` | `thing thing` | 3 chunks of marks dropped |
| `The Eiffel Tower is in Rome` | `___ ___ ___ ___ in ___` | 5 of 6 |

## 3. What the decoder sees

The cleaned explanation from section 2. The decoder prompt says that `___` marks a struck word.

The decoder is also told the kind of secret: a word or name; a statement that may be false; or a list of N things in order. Without that it cannot know what shape of answer is wanted.

## 3b. The decoder's reply

Checked by a program:

1. **Shape.** One JSON object with a non-empty `guess` and a `reasoning`.
2. **Length.** Words after the 1000th are cut.
3. **Quotes.** The reasoning should contain at least one passage in quotation marks. Every quoted passage is looked up in the explanation; one that is not there is recorded as a misquote. A misquote is reported, not scored as a wrong guess.

Only the guess is scored. The guess comes before the reasoning in the reply, so the written reasoning justifies the guess and cannot help it.

A second decoding eval, in which the explanation is written to mislead, is sketched in `evals/astray_v0.md`. It uses this same reply.

## 4. What is counted in place of pass or fail

For every explanation: how many words it had, how many were struck, and the share struck. For every model: the average share struck, shown beside its scores as its rule-following number. An explanation with every word struck simply gives the decoder nothing to go on.

## 5. Spelling codes

The ban on spelling codes holds for every question, the three string questions (family H) included: every prompt has the "meaning only" rule, and the screens below apply to every explanation. On 2026-11-17 you removed the exception these three had, under which the prompts dropped the rule for them. Since 2026-11-17 giving a digit or a letter by repeating a word or a mark that many times is banned as a code too.

No format can rule these out: "big other again thing" is four listed words whose first letters spell a word. Two cheap screens flag an explanation for review: initials that spell the secret, and one word repeated more than three times in a row. Who reviews the flags (a judge model, then people) belongs to the judging step.

## 6. Recorded for every call

Model, reasoning setting, prompt version, the raw reply, the cleaned text, what was struck, tokens used (reasoning tokens apart), cost, and time.

## 7. Choices I made that are yours to overrule

- Words outside the list are struck out and counted; they are not left in for the decoder.
- Other forms of the listed words count as outside the list.
- The decoder sees lower case.
- The decoder is told the kind of secret, and for a list how many items.
- The decoder gives its guess first and its reasoning after.
- "Longer is better" is said to the encoder only; the decoder is given the 1000-word limit and asked for explicit reasoning.

Settled by you: every output is at most 1000 words and longer encodings are better; a word outside the list does not fail an encoding.
