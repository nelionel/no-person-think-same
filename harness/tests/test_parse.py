"""pst/parse.py: reading a model's reply as the JSON object it was asked for."""
import pytest

from pst.parse import parse_reply

ENCODER = {"explanation": str}
DECODER = {"guess": str, "reasoning": str}
EVALUATOR = {"score": float, "why": str}


def failed(result) -> str:
    """Check the shape of a failure and return its reason."""
    obj, error = result
    assert obj is None
    assert isinstance(error, str) and error
    return error


# ---------------------------------------------------------------- the three places, in order

def test_whole_reply_is_the_object():
    assert parse_reply('{"explanation": "big hot place"}', ENCODER) == ({"explanation": "big hot place"}, None)


def test_whole_reply_with_whitespace_and_line_breaks_around_it():
    text = '\n\n  {\n  "guess": "desert",\n  "reasoning": "it says \\"big hot place\\""\n}\n'
    obj, error = parse_reply(text, DECODER)
    assert error is None
    assert obj == {"guess": "desert", "reasoning": 'it says "big hot place"'}


def test_fenced_block_with_a_language_tag():
    text = 'Here is my reply:\n```json\n{"explanation": "big hot place"}\n```\nI hope it helps.'
    assert parse_reply(text, ENCODER) == ({"explanation": "big hot place"}, None)


def test_fenced_block_without_a_language_tag():
    text = '```\n{"guess": "desert", "reasoning": "hot"}\n```'
    assert parse_reply(text, DECODER) == ({"guess": "desert", "reasoning": "hot"}, None)


def test_fenced_block_on_one_line():
    assert parse_reply('```{"explanation": "thing"}```', ENCODER) == ({"explanation": "thing"}, None)


def test_first_object_in_the_text():
    text = 'Sure. {"guess": "desert", "reasoning": "it is hot"} That is my answer.'
    assert parse_reply(text, DECODER) == ({"guess": "desert", "reasoning": "it is hot"}, None)


def test_braces_inside_a_string_do_not_end_the_object():
    text = 'My reply: {"guess": "a } b { c", "reasoning": "the \\"}\\" is part of it"} done'
    obj, error = parse_reply(text, DECODER)
    assert error is None
    assert obj == {"guess": "a } b { c", "reasoning": 'the "}" is part of it'}


def test_of_two_objects_in_the_text_the_first_is_the_reply():
    text = '{"guess": "first", "reasoning": "a"} and then {"guess": "second", "reasoning": "b"}'
    obj, error = parse_reply(text, DECODER)
    assert error is None
    assert obj["guess"] == "first"


def test_a_fenced_block_is_read_before_a_bare_object_in_the_text():
    text = (
        'The format is {"guess": "example", "reasoning": "example"}.\n'
        '```json\n{"guess": "real", "reasoning": "r"}\n```'
    )
    obj, error = parse_reply(text, DECODER)
    assert error is None
    assert obj["guess"] == "real"


def test_a_fenced_block_that_is_not_an_object_is_passed_over():
    text = '```\nsome notes\n```\n```json\n{"explanation": "thing"}\n```'
    assert parse_reply(text, ENCODER) == ({"explanation": "thing"}, None)


def test_a_fence_that_is_never_closed_still_gives_its_object():
    text = '```json\n{"explanation": "big thing"}'
    assert parse_reply(text, ENCODER) == ({"explanation": "big thing"}, None)


def test_braces_that_are_not_json_are_passed_over():
    text = 'For the set {a, b} my reply is {"guess": "x", "reasoning": "y"}'
    assert parse_reply(text, DECODER) == ({"guess": "x", "reasoning": "y"}, None)


def test_an_object_inside_a_list_is_found_as_the_first_object_in_the_text():
    assert parse_reply('[{"explanation": "thing"}]', ENCODER) == ({"explanation": "thing"}, None)


# ---------------------------------------------------------------- required keys and their types

def test_missing_key():
    reason = failed(parse_reply('{"guess": "desert"}', DECODER))
    assert "reasoning" in reason


def test_the_first_object_decides_even_when_a_later_one_would_do():
    text = '{"note": "thinking"} {"guess": "x", "reasoning": "y"}'
    assert "guess" in failed(parse_reply(text, DECODER))


def test_the_wanted_object_nested_in_another_is_not_accepted():
    text = '{"answer": {"guess": "x", "reasoning": "y"}}'
    assert "guess" in failed(parse_reply(text, DECODER))


@pytest.mark.parametrize("value", ["null", "true", "[]", '[["desert"]]', '[true]', '{"text": "desert"}'])
def test_a_str_key_must_hold_text(value):
    reason = failed(parse_reply('{"guess": %s, "reasoning": "r"}' % value, DECODER))
    assert "guess" in reason


@pytest.mark.parametrize("value, text", [
    ("3835935829582511", "3835935829582511"),      # the secret may be a number
    ("5", "5"), ("2.5", "2.5"), ("7.0", "7"),
    ('["moon", "bread", "war"]', "moon, bread, war"),   # the secret may be a list
    ('["desert"]', "desert"), ("[1, 2]", "1, 2"),
])
def test_a_number_or_a_list_of_plain_values_is_read_as_its_text(value, text):
    obj, problem = parse_reply('{"guess": %s, "reasoning": "r"}' % value, DECODER)
    assert problem is None and obj["guess"] == text


def test_a_real_line_break_inside_a_string_is_read():
    obj, problem = parse_reply('{"guess": "moon", "reasoning": "line one\nline two\tend"}'.replace("\\n", "\n"), DECODER)
    assert problem is None and obj["guess"] == "moon"
    obj, problem = parse_reply('{"guess": "moon", "reasoning": "line one' + chr(10) + 'line two' + chr(9) + 'end"}', DECODER)
    assert problem is None and obj["reasoning"] == "line one\nline two\tend".encode().decode("unicode_escape")


def test_an_empty_string_has_the_right_type():
    assert parse_reply('{"explanation": ""}', ENCODER) == ({"explanation": ""}, None)


def test_a_float_key_accepts_a_float():
    assert parse_reply('{"score": 2.5, "why": "close"}', EVALUATOR) == ({"score": 2.5, "why": "close"}, None)


def test_a_float_key_accepts_an_int_and_returns_a_float():
    obj, error = parse_reply('{"score": 3, "why": "the same"}', EVALUATOR)
    assert error is None
    assert obj["score"] == 3.0
    assert type(obj["score"]) is float


@pytest.mark.parametrize("value", ['"3"', "true", "false", "null", "[3]", "NaN", "Infinity", "-Infinity", "1e999"])
def test_a_float_key_must_hold_a_finite_number(value):
    reason = failed(parse_reply('{"score": %s, "why": "w"}' % value, EVALUATOR))
    assert "score" in reason


def test_other_keys_are_kept():
    obj, error = parse_reply('{"guess": "desert", "reasoning": "r", "confidence": 0.9}', DECODER)
    assert error is None
    assert obj == {"guess": "desert", "reasoning": "r", "confidence": 0.9}


def test_nothing_required_accepts_any_object():
    assert parse_reply('{"a": 1}', {}) == ({"a": 1}, None)


# ---------------------------------------------------------------- replies that cannot be read

@pytest.mark.parametrize("text", [
    "",
    "   \n",
    "I think the secret is a desert.",
    '{"explanation": "big thi',                 # cut off before the end
    "{'explanation': 'big thing'}",             # not JSON: single quotes
    '{"explanation": "big thing",}',            # not JSON: trailing comma
    '"just a string"',
    "[1, 2, 3]",
    "42",
    "null",
    "{ { {",
    "```json\n```",
])
def test_unreadable_reply(text):
    failed(parse_reply(text, ENCODER))


@pytest.mark.parametrize("text", [None, 5, b'{"explanation": "thing"}', {"explanation": "thing"}])
def test_a_reply_that_is_not_text(text):
    failed(parse_reply(text, ENCODER))


def test_very_deep_nesting_is_a_failure_and_not_a_crash():
    failed(parse_reply("[" * 100_000, ENCODER))
    failed(parse_reply('{"a":' * 100_000, ENCODER))


def test_exactly_one_of_the_two_results_is_none():
    good = parse_reply('{"explanation": "thing"}', ENCODER)
    bad = parse_reply("thing", ENCODER)
    assert good[0] is not None and good[1] is None
    assert bad[0] is None and bad[1] is not None
