"""Read a model's reply as the one JSON object it was asked for."""
import json
import math
import re

# ```json ... ``` or ``` ... ```; the language tag is optional.
_FENCED_BLOCK = re.compile(r"```[A-Za-z0-9_-]*\s*(.*?)```", re.DOTALL)


def parse_reply(text, required: dict) -> tuple[dict | None, str | None]:
    """Return (obj, None) when the reply holds the wanted JSON object, else (None, reason).

    `required` maps each key the object must have to its type, `str` or `float`.
    An int is accepted where a float is asked and is returned as a float.
    Other keys in the object are kept as they are.

    The object is looked for in three places, in this order:
      1. the whole reply;
      2. the content of a fenced code block;
      3. the first `{...}` in the text that reads as a JSON object.
    The first object found is the reply; it is then checked against `required`.
    """
    if not isinstance(text, str):
        return None, "the reply is not text"
    if not text.strip():
        return None, "the reply is empty"

    obj = _find_object(text)
    if obj is None:
        return None, "no JSON object found in the reply"

    out = dict(obj)
    for key, wanted in required.items():
        if key not in obj:
            return None, f"the key {key!r} is missing"
        value, problem = _as_type(obj[key], wanted)
        if problem:
            return None, f"the key {key!r} {problem}"
        out[key] = value
    return out, None


def _find_object(text: str) -> dict | None:
    whole = _loads_object(text)
    if whole is not None:
        return whole

    for match in _FENCED_BLOCK.finditer(text):
        fenced = _loads_object(match.group(1))
        if fenced is not None:
            return fenced

    # The first `{` from which a complete JSON object can be read. The JSON
    # decoder does the balancing, so a brace inside a string does not count.
    decoder = json.JSONDecoder(strict=False)   # a real line break inside a string is read, as a person would
    start = text.find("{")
    while start != -1:
        try:
            value, _end = decoder.raw_decode(text, start)
        except ValueError:
            value = None
        except RecursionError:
            return None  # nested far too deep to be a reply; do not try every brace
        if isinstance(value, dict):
            return value
        start = text.find("{", start + 1)
    return None


def _loads_object(text: str) -> dict | None:
    try:
        value = json.loads(text.strip(), strict=False)
    except (ValueError, RecursionError):
        return None
    return value if isinstance(value, dict) else None


def _as_type(value, wanted: type):
    """Return (value, None) when the value has the wanted type, else (None, what is wrong)."""
    got = type(value).__name__
    if wanted is float:
        # A bool is an int in Python; it is not a number here.
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None, f"should be a number, got {got}"
        try:
            number = float(value)
        except OverflowError:
            return None, "is not a finite number"
        if not math.isfinite(number):
            return None, "is not a finite number"
        return number, None
    if wanted is str and not isinstance(value, (str, bool)):
        # A guess given as a JSON number (the secret may be a number) or as a list
        # of plain values (the secret may be a list) is read as its text.
        if isinstance(value, int):
            return str(value), None
        if isinstance(value, float) and math.isfinite(value):
            return (str(int(value)) if value == int(value) else repr(value)), None
        if isinstance(value, list) and value and all(
                isinstance(item, (str, int, float)) and not isinstance(item, bool) for item in value):
            return ", ".join(str(item) for item in value), None
    if isinstance(value, bool) and wanted is not bool:
        return None, f"should be {wanted.__name__}, got {got}"
    if not isinstance(value, wanted):
        return None, f"should be {wanted.__name__}, got {got}"
    return value, None
