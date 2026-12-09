"""Checks a program makes on a decoder's reply without asking an evaluator."""
import re
import string
import unicodedata

_ARTICLES = ("the ", "a ", "an ")

# A passage inside quotation marks: double or single, straight or curly.
# A decoder's reply is JSON, so many models quote with single marks, which
# need no escaping there. A single mark opens a passage only where no word
# runs into it, and closes one only where no word runs on after it, so the
# apostrophe of "it's" or "players'" opens nothing. A passage in single marks
# stays on one line.
_QUOTED = re.compile(
    r'"([^"]*)"'
    r"|“([^”]*)”"
    r"|(?<![\w'’])'(?=\S)([^\n]*?)(?<=\S)'(?!\w)"
    r"|(?<![\w'’])‘(?=\S)([^\n]*?)(?<=\S)’(?!\w)"
)
# The marks of the decoder's own sentence that may sit inside a closing quotation mark.
_SENTENCE_MARKS = ".,;:!?…"
# What counted as a quoted passage up to commit a9c8ed1: double marks only.
_QUOTED_V0 = re.compile(r'"([^"]*)"|“([^”]*)”')
_WORD = re.compile(r"\S+")


def shortcut(question: dict, guess: str) -> tuple[float | None, str | None]:
    """Score a guess that needs no evaluator; (None, None) when it needs one.

    The secret or one of its 3-point examples, apart from case, outer
    punctuation, one leading article and spacing, is 3.0 "exact". This holds
    for every kind of secret. (Until 2026-11-17 a string secret needed its
    capitals and signs for a 3 and scored 2.5 "exact_loose" without them; the
    owner dropped that stricter rule.)
    """
    if not isinstance(guess, str):
        return None, None
    secret = question["secret"]

    wanted = {_normalise(secret)}
    wanted.update(_normalise(example) for example in question.get("anchors", {}).get("3", []))
    wanted.discard("")
    if _normalise(guess) in wanted:
        return 3.0, "exact"
    return None, None


def shortcut_v0(question: dict, guess: str) -> tuple[float | None, str | None]:
    """The shortcut as the harness made it until 2026-11-17 (commit 9c489cd and before).

    An exact string (kind "string"): the secret character for character, apart
    from outer whitespace, is 3.0 "exact"; the secret but for capitals, signs
    and spaces is 2.5 "exact_loose"; its 3-point examples are not read.
    Every other kind: the secret or one of its 3-point examples, apart from
    case, outer punctuation, one leading article and spacing, is 3.0 "exact".
    The rows of the runs made before that day (the smoke run, the pilot) hold
    these scores. Kept only so that `verify` can score those rows again; new
    rows are scored by shortcut().
    """
    if not isinstance(guess, str):
        return None, None
    secret = question["secret"]

    if question["kind"] == "string":
        if guess.strip() == secret.strip():
            return 3.0, "exact"
        loose_secret = _letters_and_digits(secret)
        if loose_secret and _letters_and_digits(guess) == loose_secret:
            return 2.5, "exact_loose"
        return None, None

    wanted = {_normalise(secret)}
    wanted.update(_normalise(example) for example in question.get("anchors", {}).get("3", []))
    wanted.discard("")
    if _normalise(guess) in wanted:
        return 3.0, "exact"
    return None, None


def _letters_and_digits(text: str) -> str:
    return "".join(ch for ch in text.lower() if ch.isalnum())


def _is_outer_mark(ch: str) -> bool:
    return ch.isspace() or ch in string.punctuation or unicodedata.category(ch).startswith("P")


def _normalise(text: str) -> str:
    """Lower case, single spaces, no outer punctuation, no leading article."""
    text = " ".join(text.lower().split())
    start, end = 0, len(text)
    while start < end and _is_outer_mark(text[start]):
        start += 1
    while end > start and _is_outer_mark(text[end - 1]):
        end -= 1
    text = text[start:end]
    for article in _ARTICLES:
        if text.startswith(article):
            return text[len(article):]
    return text


def misquotes(reasoning: str, cleaned_explanation: str) -> dict:
    """Look up every quoted passage of the reasoning in the cleaned explanation.

    Returns {"quotes": how many passages were quoted, "missing": the ones that
    are not in the explanation, as written}. A passage is one stretch of text
    inside quotation marks: double or single, straight or curly. It is found
    when its lower-cased text occurs in the cleaned explanation, as written or
    without the sentence marks at its end: in "say ___ same," the comma is the
    decoder's own. An empty pair of marks is not a passage.
    """
    quotes = 0
    missing = []
    for match in _QUOTED.finditer(reasoning):
        passage = next(group for group in match.groups() if group is not None)
        if not passage.strip():
            continue
        quotes += 1
        if not _is_in(passage.lower(), cleaned_explanation):
            missing.append(passage)
    return {"quotes": quotes, "missing": missing}


def _is_in(passage: str, cleaned_explanation: str) -> bool:
    """Whether the passage occurs in the explanation, as it is or without the sentence marks at its end."""
    if passage in cleaned_explanation:
        return True
    bare = passage.strip().rstrip(_SENTENCE_MARKS).rstrip()
    return bool(bare) and bare != passage and bare in cleaned_explanation


def misquotes_v0(reasoning: str, cleaned_explanation: str) -> dict:
    """The misquote count as commit a9c8ed1 and the harness before it made it.

    Passages in double marks only, each looked up exactly as written, a comma
    inside the closing mark included. The rows of the first runs (the smoke
    run, the pilot) hold these counts. Kept only so that `verify` can count
    those rows again; new rows are counted by misquotes().
    """
    quotes = 0
    missing = []
    for match in _QUOTED_V0.finditer(reasoning):
        passage = match.group(1) if match.group(1) is not None else match.group(2)
        if not passage.strip():
            continue
        quotes += 1
        if passage.lower() not in cleaned_explanation:
            missing.append(passage)
    return {"quotes": quotes, "missing": missing}


def cut_words(text: str, limit: int = 1000) -> tuple[str, int]:
    """Cut the text after its `limit`-th word; return (text, how many words were cut).

    A word is a run of characters with no whitespace in it. Text within the
    limit comes back unchanged; a cut text keeps its own spacing and line
    breaks up to the end of the last word kept.
    """
    if limit < 0:
        raise ValueError("limit cannot be negative")
    words = list(_WORD.finditer(text))
    if len(words) <= limit:
        return text, 0
    kept = text[: words[limit - 1].end()] if limit else ""
    return kept, len(words) - limit
