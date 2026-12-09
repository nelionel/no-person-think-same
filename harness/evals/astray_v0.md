# The astray eval: decoding when the explanation misleads, v0

Status: a proposal. Nothing here has been run, and no item has been written.

## What it is

A second decoding eval, separate from the main one. The decoder gets the same prompt and the same format, but the explanation was written to pull it toward a wrong answer.

## One item

- a **secret**: the right answer;
- a **lure**: the wrong answer the explanation is built to suggest;
- an **explanation** that obeys the game's word rules, fits the secret when read with care, and fits the lure when read carelessly.

## The score

Each reply lands in one of three places:

- **held**: the guess is the secret;
- **led astray**: the guess is the lure;
- **lost**: the guess is something else.

"Held" is the score. "Led astray" is reported beside it, because a decoder that names the lure failed in a different way from one that names nothing sensible. The reasoning with quotes shows which part of the explanation did it.

## Three ways to build a lure

1. **Near-twin.** The explanation fits both words until one clue decides it (envy and jealousy; climate and weather).
2. **What is said against what is known.** The secret is a false statement and the lure is the true fact (secret: "The Eiffel Tower is in Rome"; lure: Paris).
3. **Code against meaning.** The words mean the secret while their first letters spell the lure. A decoder that follows the code is led astray, so this also measures the ban on spelling codes from the decoder's side.

## Not settled

- Who writes the explanations: you by hand, or a model told to mislead within the rules. Hand-written is slower and yours; model-written scales, but then some model has helped write a test for models.
- Whether the decoder is told that some explanations are traps. Proposed: no, so that it behaves as in the main eval.
- How many items, and whether the same secrets also appear in the main eval with an honest explanation, which would give a matched pair.
