"""The cleaning step between the encoder and the decoder.

A port of the JavaScript function `clean` in setup_page/template.html, which
is the reference. The rule in words is in evals/format_v0.md, section 2.
tests/test_clean.py runs both on the same inputs and requires equal results.
"""
import re
from collections.abc import Iterable
from pst.games import game_words

MAX_WORDS = 1000

# What JavaScript's \s matches. Python's \s is not the same set: it leaves out
# U+FEFF and adds U+001C to U+001F and U+0085. The port has to split text into
# chunks exactly where the page does, so the set is written out here.
_JS_WHITESPACE = "\t\n\x0b\x0c\r    -     　﻿"
_WHITESPACE_RUN = re.compile("[" + _JS_WHITESPACE + "]+")

# A chunk with any character outside these is struck whole.
_NOT_ALLOWED = re.compile(r"""[^a-z.,!?;:'"()\-]""")
_LETTER = re.compile(r"[a-z]")
_LETTERS_OR_MARKS = re.compile(r"[a-z]+|[^a-z]+")
_LETTER_OR_UNDERSCORE = re.compile(r"[a-z_]")
ENTRY_PUNCTUATION = """.,!?;:'"()"""


def clean_for_game(text: str, game: dict) -> dict:
    if game.get("word_units") == "vocabulary-entries":
        return _clean_entries(text, set(game_words(game)))
    return clean(text, game_words(game))


def _clean_entries(text: str, allowed: set[str]) -> dict:
    """Count each space-separated vocabulary entry once, including a compound or emoji."""
    normalized = _WHITESPACE_RUN.sub(" ", text.lower()).strip(" ")
    out = []
    words = struck = dropped = cut = 0
    for chunk in normalized.split(" ") if normalized else []:
        after_leading = chunk.lstrip(ENTRY_PUNCTUATION)
        entry = after_leading.rstrip(ENTRY_PUNCTUATION)
        if not entry:
            dropped += 1
            continue
        if words == MAX_WORDS:
            cut += 1
            continue
        words += 1
        if entry in allowed:
            out.append(chunk)
        else:
            struck += 1
            leading = chunk[:len(chunk) - len(after_leading)]
            trailing = after_leading[len(entry):]
            out.append(leading + "___" + trailing)
    return {"text": " ".join(out), "words": words, "struck": struck, "dropped": dropped, "cut": cut}


def clean(text: str, allowed_words: Iterable[str]) -> dict:
    """Strike out what the game does not allow, and count it.

    Returns a dict with:
      text     what the decoder sees: lower case, on one line
      words    words counted, not including the ones cut
      struck   words replaced by ___
      dropped  chunks of marks with no word in them, removed
      cut      words past the MAX_WORDS-th, removed
    """
    if isinstance(allowed_words, str):
        raise TypeError("allowed_words must be a collection of words, not one string")
    allowed = set(allowed_words)

    s = _WHITESPACE_RUN.sub(" ", text.lower()).strip(" ")
    out = []
    n_words = struck = dropped = cut = 0

    for chunk in s.split(" ") if s else []:
        if _NOT_ALLOWED.search(chunk):
            # A digit, a symbol, an emoji or a non-English letter: one word, struck whole.
            n_words += 1
            if n_words > MAX_WORDS:
                cut += 1
                continue
            struck += 1
            out.append("___")
            continue

        if not _LETTER.search(chunk):
            dropped += 1
            continue

        piece = ""
        for part in _LETTERS_OR_MARKS.findall(chunk):
            if not _LETTER.match(part):
                piece += part  # a run of marks stays as it is
                continue
            n_words += 1
            if n_words > MAX_WORDS:
                cut += 1
                continue
            if part in allowed:
                piece += part
            else:
                piece += "___"
                struck += 1
        if _LETTER_OR_UNDERSCORE.search(piece):
            out.append(piece)

    return {"text": " ".join(out), "words": n_words - cut, "struck": struck, "dropped": dropped, "cut": cut}
