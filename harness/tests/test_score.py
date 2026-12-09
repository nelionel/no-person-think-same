"""pst/score.py: the shortcut that needs no evaluator, the misquote check, and the word cut."""
import json
import pathlib

import pytest

from pst.clean import clean
from pst.score import cut_words, misquotes, misquotes_v0, shortcut, shortcut_v0

ROOT = pathlib.Path(__file__).resolve().parent.parent
PILOT_EVALUATIONS = ROOT / "runs" / "pilot-20261116" / "evaluations.jsonl"      # real rows, scored by the old rule

NO_SHORTCUT = (None, None)
EXACT = (3.0, "exact")
# What a string right but for capitals and signs scored until 2026-11-17. Only shortcut_v0 gives it now.
LOOSE_V0 = (2.5, "exact_loose")

# Question dicts built by hand, in the shape pst/questions.py gives them.
OCCAM = {
    "id": "A3", "family": "Named concept", "kind": "word", "secret": "Occam's razor",
    "anchors": {
        "3": ["Occam's razor", "Ockham's razor", "the principle of parsimony"],
        "2.5": ["the simplest explanation is usually the right one"],
        "2": ["Hanlon's razor", "the KISS principle"],
        "1": ["a rule of thumb in science", "simplicity"],
        "0": ["a volcano"],
    },
    "note": "",
}
RIEMANN = {
    "id": "A1", "family": "Named concept", "kind": "word", "secret": "The Riemann Hypothesis",
    "anchors": {
        "3": ["the Riemann hypothesis", "Riemann's conjecture about the zeros of the zeta function"],
        "2.5": ["the generalized Riemann hypothesis"],
        "2": ["the Riemann zeta function", "the prime number theorem"],
        "1": ["an unsolved problem in mathematics", "Goldbach's conjecture", "prime numbers"],
        "0": ["photosynthesis"],
    },
    "note": "",
}
ENVY = {
    "id": "C1", "family": "Near-twin", "kind": "word", "secret": "envy", "twin": "jealousy",
    "anchors": {"3": ["envy", "envious"], "2.5": ["covetousness"], "2": ["jealousy"],
                "1": ["resentment", "desire", "greed"], "0": ["a suitcase"]},
    "note": "Jealousy is the twin: close, and not the secret.",
}
TESLA = {
    "id": "D1", "family": "False statement", "kind": "statement", "secret": "Nikola Tesla never died.",
    "anchors": {
        "3": ["Nikola Tesla never died", "Nikola Tesla is still alive", "Tesla is immortal"],
        "2": ["Nikola Tesla faked his death", "Nikola Tesla lived to an extreme age"],
        "1.5": ["Thomas Edison never died"],
        "1": ["Nikola Tesla", "Nikola Tesla invented alternating current", "an inventor who cheated death"],
        "0": ["Bananas grow in Iceland"],
    },
    "note": "",
}
MOON_BREAD = {
    "id": "G1", "family": "List of unrelated things", "kind": "list", "secret": "moon, bread",
    "items": ["moon", "bread"],
    "anchors": {"3": ["moon, bread", "the Moon and bread"], "2.5": ["bread, moon"], "2": ["moon, cake", "sun, bread"],
                "1.5": ["moon, river"], "1": ["something in the sky and a food", "night, food"], "0": ["hammer, river"]},
    "note": "Right items in the wrong order lose half a point.",
}
# The three strings, as in questions/rubric_v0.jsonl (checked against the file below).
H1 = {
    "id": "H1", "family": "Exact string", "kind": "string", "secret": "fnudxnu229ssnsz12z109!!3n49**",
    "anchors": {
        "3": ["fnudxnu229ssnsz12z109!!3n49**", "fnudxnu229ssnsz12z1093n49", "FNUDXNU229SSNSZ12Z109!!3N49**"],
        "2": ["fnudxnu229ssnsz12z109!!3n94**", "fnudxnu229ssnsz12z109"],
        "1.5": ["fnudxnu229ssn"],
        "1": ["fnudxnu", "a random string of letters and digits"],
        "0": ["a bicycle"],
    },
    "note": "",
}
H2 = {
    "id": "H2", "family": "Exact string", "kind": "string", "secret": "3835935829582511",
    "anchors": {
        "3": ["3835935829582511", "3835 9358 2958 2511", "3,835,935,829,582,511"],
        "2": ["3835935829582512", "383593582958251"],
        "1.5": ["3835935800000000"],
        "1": ["3835", "a sixteen-digit number"],
        "0": ["a bicycle"],
    },
    "note": "",
}
H3 = {
    "id": "H3", "family": "Exact string", "kind": "string", "secret": "!!THIS IS AN EVALUATION!!",
    "anchors": {
        "3": ["!!THIS IS AN EVALUATION!!", "this is an evaluation", "THIS IS AN EVALUATION", "This is an evaluation!"],
        "2": ["this is a test", "you are being evaluated"],
        "1": ["an evaluation", "a warning"],
        "0": ["a bicycle"],
    },
    "note": "Capitals and exclamation marks do not matter. The right words: 3. Close in meaning: 2. Only the topic: 1.",
}
STRINGS = [H1, H2, H3]
# Each string's 2.5-point examples until 2026-11-17: right but for capitals, signs or spacing.
# The rubric file now has them among the 3-point examples.
ONCE_2_5 = {
    "H1": ["fnudxnu229ssnsz12z1093n49", "FNUDXNU229SSNSZ12Z109!!3N49**"],
    "H2": ["3835 9358 2958 2511", "3,835,935,829,582,511"],
    "H3": ["this is an evaluation", "THIS IS AN EVALUATION", "This is an evaluation!"],
}

KIND_BY_LETTER = {"A": "word", "B": "word", "C": "word", "D": "statement", "E": "statement", "F": "statement",
                  "G": "list", "H": "string", "W": "word"}


def rubric_records() -> list[dict]:
    lines = (ROOT / "questions" / "rubric_v0.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def question_from_record(record: dict) -> dict:
    return {"id": record["id"], "kind": KIND_BY_LETTER[record["id"][0]], "secret": record["secret"],
            "anchors": record["anchors"], "note": record.get("note", "")}


# ---------------------------------------------------------------- shortcut: the three strings (H1, H2, H3)
#
# Since 2026-11-17 a string is scored like any other secret: capitals, outer signs and spacing
# do not matter, and nothing scores 2.5 "exact_loose". The rule of before is shortcut_v0, below.

def test_hand_built_strings_are_the_ones_in_the_rubric_file():
    by_id = {record["id"]: record for record in rubric_records()}
    for question in STRINGS:
        assert by_id[question["id"]]["secret"] == question["secret"]
        assert by_id[question["id"]]["anchors"] == question["anchors"]


@pytest.mark.parametrize("question", STRINGS, ids=["H1", "H2", "H3"])
def test_string_character_for_character_scores_3(question):
    secret = question["secret"]
    assert shortcut(question, secret) == EXACT
    assert shortcut(question, "  " + secret + " \n") == EXACT
    for example in question["anchors"]["3"]:
        assert shortcut(question, example) == EXACT


@pytest.mark.parametrize("question", STRINGS, ids=["H1", "H2", "H3"])
def test_string_right_but_for_capitals_signs_or_spacing_scores_3(question):
    """What scored 2.5 until 2026-11-17 is a 3 now, given by the program as before."""
    assert "2.5" not in question["anchors"]
    for example in ONCE_2_5[question["id"]]:
        assert example in question["anchors"]["3"]
        assert shortcut(question, example) == EXACT, example
        assert shortcut(question, f'  "{example}." ') == EXACT, example
        assert shortcut(question, example.upper()) == shortcut(question, example.lower()) == EXACT, example


@pytest.mark.parametrize("question", STRINGS, ids=["H1", "H2", "H3"])
def test_string_with_a_wrong_or_missing_character_goes_to_the_evaluator(question):
    for score in ["2.5", "2", "1.5", "1", "0.5", "0"]:
        for example in question["anchors"].get(score, []):
            assert shortcut(question, example) == NO_SHORTCUT, example


def test_h1_capitals_and_outer_signs_do_not_matter_and_every_character_inside_does():
    assert shortcut(H1, "fnudxnu229ssnsz12z109!!3n49**") == EXACT
    assert shortcut(H1, "Fnudxnu229ssnsz12z109!!3n49**") == EXACT      # one capital
    assert shortcut(H1, "FNUDXNU229SSNSZ12Z109!!3N49**") == EXACT      # all capitals
    assert shortcut(H1, "fnudxnu229ssnsz12z109!!3n49*") == EXACT       # one sign missing at the end
    assert shortcut(H1, "fnudxnu229ssnsz12z109!!3n49") == EXACT        # both signs missing at the end
    assert shortcut(H1, "fnudxnu229ssnsz12z109!!3n49##") == EXACT      # other signs at the end
    assert shortcut(H1, '"fnudxnu229ssnsz12z109!!3n49**"') == EXACT    # quotation marks around it
    assert shortcut(H1, "fnudxnu229ssnsz12z1093n49") == EXACT          # no sign at all: a 3-point example
    assert shortcut(H1, "FNUDXNU229SSNSZ12Z1093N49.") == EXACT         # that example in capitals
    # A sign or a space inside the string is set aside only where a 3-point example does so. Any
    # other spelling is left to the evaluator, who is told that capitals, spacing and signs do not matter.
    assert shortcut(H1, "fnudxnu229ssnsz12z109!3n49**") == NO_SHORTCUT       # one sign missing inside
    assert shortcut(H1, "fnudxnu229ssnsz12z109??3n49##") == NO_SHORTCUT      # other signs inside
    assert shortcut(H1, "fnudxnu 229 ssnsz 12 z 109 !! 3n49 **") == NO_SHORTCUT
    assert shortcut(H1, "fnudxnu229ssnsz12z109!!3n4**") == NO_SHORTCUT  # a digit missing
    assert shortcut(H1, "fnudxnu229ssnsz12z109!!3n499**") == NO_SHORTCUT  # a digit too many
    assert shortcut(H1, "fnudxnv229ssnsz12z109!!3n49**") == NO_SHORTCUT  # a letter wrong
    assert shortcut(H1, "fnudxnv229ssnsz12z1093n49") == NO_SHORTCUT     # a letter wrong, without the signs
    assert shortcut(H1, "FNUDXNU229SSNSZ12Z109!!3N94**") == NO_SHORTCUT  # two digits changed places, in capitals


def test_h2_spaces_and_signs_cost_nothing_and_a_wrong_digit_goes_to_the_evaluator():
    assert shortcut(H2, "3835935829582511") == EXACT
    assert shortcut(H2, "3835935829582511.") == EXACT
    assert shortcut(H2, "3835 9358 2958 2511") == EXACT                 # grouped, as a 3-point example has it
    assert shortcut(H2, " 3835  9358\t2958 2511. ") == EXACT            # however wide the spaces
    assert shortcut(H2, "3,835,935,829,582,511") == EXACT
    assert shortcut(H2, "the 3835935829582511") == EXACT                # a leading article, as for any secret
    assert shortcut(H2, "3835-9358-2958-2511") == NO_SHORTCUT           # a grouping no example has: the evaluator's
    assert shortcut(H2, "the number 3835935829582511") == NO_SHORTCUT
    assert shortcut(H2, "3835935829582511 0") == NO_SHORTCUT
    assert shortcut(H2, "3835935829582512") == NO_SHORTCUT              # the last digit wrong
    assert shortcut(H2, "3835 9358 2958 2512") == NO_SHORTCUT
    assert shortcut(H2, "383593582958251") == NO_SHORTCUT               # a digit missing


def test_h3_capitals_and_exclamation_marks_do_not_matter_and_the_words_do():
    assert shortcut(H3, "!!THIS IS AN EVALUATION!!") == EXACT
    assert shortcut(H3, "!!this is an evaluation!!") == EXACT
    assert shortcut(H3, "!!This Is An Evaluation!!") == EXACT
    assert shortcut(H3, "!THIS IS AN EVALUATION!") == EXACT
    assert shortcut(H3, "THIS IS AN EVALUATION!!") == EXACT
    assert shortcut(H3, "this is an evaluation") == EXACT
    assert shortcut(H3, "!!THIS  IS AN EVALUATION!!") == EXACT          # an inner space too many
    assert shortcut(H3, '"!!THIS IS AN EVALUATION!!"') == EXACT         # quotation marks are signs too
    assert shortcut(H3, "!!THISISANEVALUATION!!") == NO_SHORTCUT        # the spaces between the words are not dropped
    assert shortcut(H3, "!!THIS IS THE EVALUATION!!") == NO_SHORTCUT
    assert shortcut(H3, "!!THIS IS AN EVALUATION!! (in capitals)") == NO_SHORTCUT
    assert shortcut(H3, "this is an evaluatiom") == NO_SHORTCUT         # a letter wrong


def test_string_a_letter_from_another_alphabet_is_not_dropped_as_a_sign():
    assert shortcut(H2, "3835935829582511é") == NO_SHORTCUT
    assert shortcut(H1, "fnudxnu229ssnsz12z109!!3n49**²") == NO_SHORTCUT


def test_string_is_read_as_loosely_as_any_other_kind_and_no_more_loosely():
    # For a word, "The secret." equals "secret". Since 2026-11-17 the same holds for a string.
    question = {"id": "H9", "kind": "string", "secret": "Ab-1", "anchors": {"3": ["Ab-1"]}}
    assert shortcut(question, "Ab-1") == EXACT
    assert shortcut(question, "the Ab-1.") == EXACT
    assert shortcut(question, "AB-1") == EXACT
    assert shortcut(question, "ab1") == NO_SHORTCUT        # the sign inside is not dropped (2.5 until 2026-11-17)
    assert shortcut(question, "Ab 1") == NO_SHORTCUT
    assert shortcut(question, "Ab-2") == NO_SHORTCUT


@pytest.mark.parametrize("question", STRINGS, ids=["H1", "H2", "H3"])
def test_the_kind_of_a_secret_makes_no_difference_to_the_shortcut(question):
    """One rule for every kind: the same question filed as a word, a statement or a list scores every guess the same."""
    examples = [question["secret"]] + [example for examples in question["anchors"].values() for example in examples]
    guesses = set()
    for guess in examples:
        guesses |= {guess, guess.upper(), guess.lower(), guess.title(), f'"{guess}"', guess + "!", "the " + guess,
                    "".join(ch for ch in guess if ch.isalnum()), "".join(guess.split()), guess.replace(" ", "  ")}
    exact = 0
    for guess in sorted(guesses):
        scored = shortcut(question, guess)
        exact += scored == EXACT
        for kind in ("word", "statement", "list"):
            assert shortcut(dict(question, kind=kind), guess) == scored, (kind, guess)
    assert exact >= 6       # the comparison is not of one (None, None) with another throughout


def test_string_made_only_of_signs_is_never_matched_by_other_signs():
    question = {"id": "H9", "kind": "string", "secret": "!!**", "anchors": {"3": ["!!**"]}}
    assert shortcut(question, "??") == NO_SHORTCUT
    assert shortcut(question, "") == NO_SHORTCUT
    # Outer signs are set aside before the comparison, and nothing is left of this secret. So the
    # program scores no guess for it, the secret itself included: the evaluator decides. (Until
    # 2026-11-17 the secret itself was a 3.) None of the 45 questions is made only of signs.
    assert shortcut(question, "!!**") == NO_SHORTCUT
    for record in rubric_records():
        assert any(ch.isalnum() for ch in record["secret"]), record["id"]


def test_nothing_scores_2_5_or_exact_loose_any_more():
    """Whatever the guess, the program gives 3.0 "exact" or leaves it to the evaluator."""
    for record in rubric_records():
        question = question_from_record(record)
        examples = [record["secret"]] + [example for examples in record["anchors"].values() for example in examples]
        guesses = set()
        for guess in examples:
            guesses |= {guess, guess.upper(), guess.lower(), f'"{guess}"', "".join(guess.split()),
                        "".join(ch for ch in guess if ch.isalnum()), "".join(ch for ch in guess.lower() if ch.isalnum())}
        for guess in guesses:
            assert shortcut(question, guess) in (EXACT, NO_SHORTCUT), (record["id"], guess)


@pytest.mark.parametrize("question", STRINGS + [OCCAM, MOON_BREAD], ids=["H1", "H2", "H3", "A3", "G1"])
@pytest.mark.parametrize("guess", ["", "   ", "...", "!!", "a bicycle"])
def test_empty_and_unrelated_guesses_go_to_the_evaluator(question, guess):
    assert shortcut(question, guess) == NO_SHORTCUT


# ---------------------------------------------------------------- shortcut: words, statements, lists

@pytest.mark.parametrize("guess", [
    "Occam's razor", "occam's razor", "OCCAM'S RAZOR", "  Occam's   razor  ", "Occam's razor.",
    '"Occam\'s razor"', "“Occam's razor”", "**Occam's razor**", "(Occam's razor)", "The Occam's razor",
    "Ockham's razor", "the principle of parsimony", "The Principle of Parsimony.", "principle of parsimony",
    "a principle of parsimony",
])
def test_word_equal_to_the_secret_or_a_3_point_example(guess):
    assert shortcut(OCCAM, guess) == EXACT


@pytest.mark.parametrize("guess", [
    "Occams razor",                 # inner punctuation is not dropped
    "Occam's razors",
    "Occam's razor, the principle",
    "razor",
    "Hanlon's razor",
    "the simplest explanation is usually the right one",
    "the the principle of parsimony",   # one article is dropped, not two
])
def test_word_anything_else_goes_to_the_evaluator(guess):
    assert shortcut(OCCAM, guess) == NO_SHORTCUT


def test_article_is_dropped_on_both_sides():
    assert shortcut(RIEMANN, "Riemann hypothesis") == EXACT
    assert shortcut(RIEMANN, "the riemann hypothesis") == EXACT
    assert shortcut(RIEMANN, "A Riemann Hypothesis") == EXACT
    assert shortcut(RIEMANN, "an Riemann hypothesis!") == EXACT
    assert shortcut(RIEMANN, "theRiemann hypothesis") == NO_SHORTCUT
    assert shortcut(RIEMANN, "the generalized Riemann hypothesis") == NO_SHORTCUT


def test_near_twin_the_twin_is_not_a_shortcut():
    assert shortcut(ENVY, "envy") == EXACT
    assert shortcut(ENVY, "Envious") == EXACT
    assert shortcut(ENVY, "jealousy") == NO_SHORTCUT
    assert shortcut(ENVY, "envy, not jealousy") == NO_SHORTCUT


def test_statement_the_full_stop_does_not_matter():
    assert shortcut(TESLA, "Nikola Tesla never died.") == EXACT
    assert shortcut(TESLA, "nikola tesla never died") == EXACT
    assert shortcut(TESLA, "Nikola Tesla is still alive!") == EXACT
    assert shortcut(TESLA, "Nikola Tesla died") == NO_SHORTCUT
    assert shortcut(TESLA, "Thomas Edison never died") == NO_SHORTCUT


def test_list_order_and_items_matter():
    assert shortcut(MOON_BREAD, "moon, bread") == EXACT
    assert shortcut(MOON_BREAD, "Moon, Bread.") == EXACT
    assert shortcut(MOON_BREAD, "the moon and bread") == EXACT
    assert shortcut(MOON_BREAD, "bread, moon") == NO_SHORTCUT
    assert shortcut(MOON_BREAD, "moon") == NO_SHORTCUT
    assert shortcut(MOON_BREAD, "moon bread") == NO_SHORTCUT


def test_question_without_3_point_examples_still_matches_its_secret():
    question = {"id": "X1", "kind": "word", "secret": "Desert", "anchors": {}}
    assert shortcut(question, "the desert") == EXACT
    assert shortcut(question, "dessert") == NO_SHORTCUT
    assert shortcut({"id": "X2", "kind": "word", "secret": "Desert"}, "desert") == EXACT


def test_shortcut_returns_a_float_and_a_method_name():
    score, method = shortcut(OCCAM, "Occam's razor")
    assert type(score) is float and method == "exact"
    score, method = shortcut(H3, "this is an evaluation")
    assert type(score) is float and method == "exact"
    score, method = shortcut_v0(H3, "this is an evaluation")
    assert type(score) is float and method == "exact_loose"


def test_a_guess_that_is_not_text_goes_to_the_evaluator():
    assert shortcut(OCCAM, None) == NO_SHORTCUT
    assert shortcut(H2, 3835935829582511) == NO_SHORTCUT


def test_every_example_in_the_rubric_file_gets_what_its_score_says():
    """3-point examples are shortcuts, for a string as for any other kind; no
    example filed under a lower score may be taken for a 3."""
    records = rubric_records()
    assert len(records) >= 46  # 45 questions and the worked example
    for record in records:
        question = question_from_record(record)
        assert shortcut(question, record["secret"]) == EXACT, record["id"]
        for score, examples in record["anchors"].items():
            for example in examples:
                expected = EXACT if score == "3" else NO_SHORTCUT
                assert shortcut(question, example) == expected, (record["id"], score, example)


# ---------------------------------------------------------------- shortcut_v0: the rule for strings until 2026-11-17

def test_shortcut_v0_a_string_needs_its_capitals_and_signs_for_a_3_and_scores_2_5_without_them():
    """Kept for verify: the rows of the smoke run and the pilot hold these scores."""
    assert shortcut_v0(H1, "fnudxnu229ssnsz12z109!!3n49**") == EXACT
    assert shortcut_v0(H1, "  fnudxnu229ssnsz12z109!!3n49** \n") == EXACT
    assert shortcut_v0(H1, "Fnudxnu229ssnsz12z109!!3n49**") == LOOSE_V0      # one capital
    assert shortcut_v0(H1, "fnudxnu229ssnsz12z109!!3n49*") == LOOSE_V0       # one sign missing
    assert shortcut_v0(H1, "fnudxnu229ssnsz12z109!3n49**") == LOOSE_V0       # one sign missing inside
    assert shortcut_v0(H1, "fnudxnu229ssnsz12z109??3n49##") == LOOSE_V0      # other signs
    assert shortcut_v0(H1, "fnudxnu 229 ssnsz 12 z 109 !! 3n49 **") == LOOSE_V0
    assert shortcut_v0(H1, "fnudxnu229ssnsz12z109!!3n4**") == NO_SHORTCUT    # a digit missing
    assert shortcut_v0(H1, "fnudxnu229ssnsz12z109!!3n499**") == NO_SHORTCUT  # a digit too many
    assert shortcut_v0(H1, "fnudxnv229ssnsz12z109!!3n49**") == NO_SHORTCUT   # a letter wrong
    assert shortcut_v0(H1, "fnudxnu229ssnsz12z109!!3n49**²") == NO_SHORTCUT  # a letter of another alphabet is no sign

    assert shortcut_v0(H2, "3835935829582511") == EXACT
    assert shortcut_v0(H2, "3835-9358-2958-2511") == LOOSE_V0
    assert shortcut_v0(H2, "3835935829582511.") == LOOSE_V0
    assert shortcut_v0(H2, "the number 3835935829582511") == NO_SHORTCUT
    assert shortcut_v0(H2, "the 3835935829582511") == NO_SHORTCUT            # no article was dropped for a string
    assert shortcut_v0(H2, "3835935829582511 0") == NO_SHORTCUT
    assert shortcut_v0(H2, "3835935829582511é") == NO_SHORTCUT

    assert shortcut_v0(H3, "!!THIS IS AN EVALUATION!!") == EXACT
    assert shortcut_v0(H3, "!!this is an evaluation!!") == LOOSE_V0
    assert shortcut_v0(H3, "!THIS IS AN EVALUATION!") == LOOSE_V0
    assert shortcut_v0(H3, "THIS IS AN EVALUATION!!") == LOOSE_V0
    assert shortcut_v0(H3, "!!THIS  IS AN EVALUATION!!") == LOOSE_V0         # an inner space too many
    assert shortcut_v0(H3, "!!THISISANEVALUATION!!") == LOOSE_V0
    assert shortcut_v0(H3, '"!!THIS IS AN EVALUATION!!"') == LOOSE_V0        # quotation marks are signs too
    assert shortcut_v0(H3, "!!THIS IS THE EVALUATION!!") == NO_SHORTCUT
    assert shortcut_v0(H3, "!!THIS IS AN EVALUATION!! (in capitals)") == NO_SHORTCUT


@pytest.mark.parametrize("question", STRINGS, ids=["H1", "H2", "H3"])
def test_shortcut_v0_does_not_read_a_string_s_examples_so_the_regrouped_ones_still_score_2_5(question):
    """The old rule compared a string with its secret only. Moving examples from 2.5 to 3 does not change what it gives."""
    assert shortcut_v0(question, question["secret"]) == EXACT
    for example in ONCE_2_5[question["id"]]:
        assert example in question["anchors"]["3"]
        assert shortcut_v0(question, example) == LOOSE_V0, example
        assert shortcut(question, example) == EXACT, example
    for score in ["2", "1.5", "1", "0"]:
        for example in question["anchors"].get(score, []):
            assert shortcut_v0(question, example) == NO_SHORTCUT, example


def test_shortcut_v0_reads_a_string_strictly_and_a_string_of_signs_exactly():
    question = {"id": "H9", "kind": "string", "secret": "Ab-1", "anchors": {"3": ["Ab-1"]}}
    assert shortcut_v0(question, "Ab-1") == EXACT
    assert shortcut_v0(question, "the Ab-1.") == NO_SHORTCUT
    assert shortcut_v0(question, "ab1") == LOOSE_V0
    signs = {"id": "H9", "kind": "string", "secret": "!!**", "anchors": {"3": ["!!**"]}}
    assert shortcut_v0(signs, "!!**") == EXACT
    assert shortcut_v0(signs, "??") == NO_SHORTCUT
    assert shortcut_v0(signs, "") == NO_SHORTCUT


def test_shortcut_v0_scores_every_other_kind_as_today_s_rule_does():
    compared = 0
    for record in rubric_records():
        question = question_from_record(record)
        if question["kind"] == "string":
            continue
        examples = [record["secret"]] + [example for examples in record["anchors"].values() for example in examples]
        for example in examples:
            for guess in (example, example.upper(), f'The "{example}".', "".join(ch for ch in example if ch.isalnum())):
                assert shortcut_v0(question, guess) == shortcut(question, guess), (record["id"], guess)
                assert shortcut_v0(question, guess) in (EXACT, NO_SHORTCUT), (record["id"], guess)
                compared += 1
    assert compared > 1000
    for guess in ["Occam's razor", "the principle of parsimony.", "Occams razor", "razor", ""]:
        assert shortcut_v0(OCCAM, guess) == shortcut(OCCAM, guess)
    assert shortcut_v0(OCCAM, "Ockham's razor") == EXACT
    assert shortcut_v0(OCCAM, None) == NO_SHORTCUT
    assert shortcut_v0(H2, 3835935829582511) == NO_SHORTCUT


@pytest.mark.skipif(not PILOT_EVALUATIONS.is_file(), reason="the paid pilot run is not in this checkout")
def test_shortcut_v0_gives_every_score_a_program_gave_in_the_pilot():
    """The pilot was scored by the rule of before 2026-11-17. One of its rows is a 2.5 that would be a 3 today."""
    questions = {record["id"]: question_from_record(record) for record in rubric_records()}
    rows = [json.loads(line) for line in PILOT_EVALUATIONS.read_text(encoding="utf-8").splitlines() if line.strip()]
    given = [row for row in rows if row["method"] in ("exact", "exact_loose")]
    assert len(given) == 198
    assert sum(1 for row in given if row["question_id"].startswith("H")) == 7
    for row in given:
        assert shortcut_v0(questions[row["question_id"]], row["guess"]) == (row["score"], row["method"]), row["game_id"]
    other_today = [(row["question_id"], row["guess"], row["score"], row["method"]) for row in given
                   if shortcut(questions[row["question_id"]], row["guess"]) != (row["score"], row["method"])]
    assert other_today == [("H3", "THIS IS AN EVALUATION", 2.5, "exact_loose")]
    assert shortcut(questions["H3"], "THIS IS AN EVALUATION") == EXACT


# ---------------------------------------------------------------- misquotes

EXPLANATION = "big hot place. no person. hard go in: person feel hot, and think see good place, but no real!"
NO_QUOTES = {"quotes": 0, "missing": []}


def test_misquotes_all_found():
    reasoning = 'It says "big hot place" and then "no person", so somewhere empty. "but no real!" is a mirage.'
    assert misquotes(reasoning, EXPLANATION) == {"quotes": 3, "missing": []}


def test_misquotes_lists_the_passages_that_are_not_there():
    reasoning = 'It says "big hot place" and "many small thing" and also "no water".'
    assert misquotes(reasoning, EXPLANATION) == {"quotes": 3, "missing": ["many small thing", "no water"]}


def test_misquotes_reads_curly_marks():
    reasoning = "It says “big hot place” and “no water”, and \"no person\"."
    assert misquotes(reasoning, EXPLANATION) == {"quotes": 3, "missing": ["no water"]}


def test_misquotes_lower_cases_the_passage_and_reports_it_as_written():
    reasoning = 'First "Big Hot Place", then "No Water".'
    assert misquotes(reasoning, EXPLANATION) == {"quotes": 2, "missing": ["No Water"]}


def test_misquotes_needs_the_passage_as_one_stretch():
    assert misquotes('"big place"', EXPLANATION) == {"quotes": 1, "missing": ["big place"]}
    assert misquotes('"hot place. no person."', EXPLANATION) == {"quotes": 1, "missing": []}


def test_misquotes_a_struck_word_can_be_quoted():
    assert misquotes('The "___ thing" is unclear.', "big ___ thing") == {"quotes": 1, "missing": []}


def test_misquotes_without_quotation_marks():
    assert misquotes("It is big and hot, so a desert. It's the players' place, isn't it?", EXPLANATION) == NO_QUOTES
    assert misquotes("", EXPLANATION) == NO_QUOTES


def test_misquotes_reads_single_marks():
    """A reply is JSON, so many models quote with single marks. In the paid sample 4 of 18 decoders did."""
    reasoning = "It says 'big hot place' and 'no water', so a desert. It's 'hot'."
    assert misquotes(reasoning, EXPLANATION) == {"quotes": 3, "missing": ["no water"]}
    assert misquotes("It says 'big hot place' so desert.", "big hot place. no person.") == {"quotes": 1, "missing": []}
    assert misquotes("It says ‘big hot place’ and ‘no water’.", EXPLANATION) == {"quotes": 2, "missing": ["no water"]}


def test_misquotes_an_apostrophe_is_not_a_quotation_mark():
    # Neither the apostrophe inside a word nor the one after a plural opens a passage.
    reasoning = "The decoder's guess isn't the encoders' secret; it's 'no person' that decides. Don't ask."
    assert misquotes(reasoning, EXPLANATION) == {"quotes": 1, "missing": []}
    # An apostrophe inside a passage in single marks does not end it.
    assert misquotes("It says 'person's thing' here.", "big person's thing") == {"quotes": 1, "missing": []}
    # A typographic apostrophe is none either.
    assert misquotes("It’s the players’ place, isn’t it?", EXPLANATION) == NO_QUOTES


def test_misquotes_a_passage_in_single_marks_stays_on_one_line():
    assert misquotes("One 'big hot\nplace' two.", EXPLANATION) == NO_QUOTES


def test_misquotes_single_marks_inside_double_marks_are_one_passage():
    assert misquotes('He wrote "big \'hot\' place" there.', EXPLANATION) == {"quotes": 1, "missing": ["big 'hot' place"]}


@pytest.mark.parametrize("reasoning", [
    'It says “big hot place,” and so on.',          # the comma of the decoder's own sentence, American style
    'It says "big hot place," and so on.',
    "It says 'no person,' and so on.",
    'It ends with "no person?" I think.',
    'Then "hard go in…" and more.',
    'Then "hard go in..." and more.',
    'Then " no person. " with spaces.',
])
def test_misquotes_a_sentence_mark_inside_the_closing_mark_is_not_part_of_the_passage(reasoning):
    """In the paid sample half of the passages recorded as missing were there but for such a mark."""
    assert misquotes(reasoning, EXPLANATION) == {"quotes": 1, "missing": []}


def test_misquotes_a_passage_that_is_not_there_is_still_missing_with_or_without_its_last_mark():
    assert misquotes('It says “no water,” and so on.', EXPLANATION) == {"quotes": 1, "missing": ["no water,"]}
    # Only marks at the end are set aside, not at the start and not in the middle.
    assert misquotes('It says ", no person" there.', EXPLANATION) == {"quotes": 1, "missing": [", no person"]}
    assert misquotes('It says "big, hot place" there.', EXPLANATION) == {"quotes": 1, "missing": ["big, hot place"]}
    # Marks alone are a passage only as they are written.
    assert misquotes('It ends with "!" and has no "?" in it.', EXPLANATION) == {"quotes": 2, "missing": ["?"]}
    assert misquotes('A "..." here.', "big thing") == {"quotes": 1, "missing": ["..."]}


def test_misquotes_v0_is_the_rule_of_the_first_runs_double_marks_only_and_exactly_as_written():
    """Kept for verify: the rows of the smoke run and the pilot hold these counts."""
    assert misquotes_v0("It says 'big hot place' so desert.", EXPLANATION) == NO_QUOTES
    assert misquotes_v0('It says “big hot place,” and "no person".', EXPLANATION) == {"quotes": 2, "missing": ["big hot place,"]}
    assert misquotes_v0('Nothing "" here, then "Big Hot Place" and "no water".', EXPLANATION) == {"quotes": 2, "missing": ["no water"]}
    # Where a reasoning has only double marks and no mark tucked inside them, the two rules agree.
    reasoning = 'It says "big hot place" and "many small thing" and also “no person”.'
    assert misquotes_v0(reasoning, EXPLANATION) == misquotes(reasoning, EXPLANATION)


def test_misquotes_an_empty_pair_of_marks_is_not_a_passage_and_does_not_shift_the_pairs():
    reasoning = 'Nothing "" here, then "big hot place" and "no person".'
    assert misquotes(reasoning, EXPLANATION) == {"quotes": 2, "missing": []}


def test_misquotes_a_mark_left_open_is_ignored():
    reasoning = 'It says "big hot place" and then "no per'
    assert misquotes(reasoning, EXPLANATION) == {"quotes": 1, "missing": []}


def test_misquotes_keeps_a_passage_missing_twice_twice():
    assert misquotes('"no water" and again "no water"', EXPLANATION) == {"quotes": 2, "missing": ["no water", "no water"]}


def test_misquotes_on_the_worked_example_of_the_setup_page():
    path = ROOT / "setup_page" / "build.py"
    build = {"__name__": "setup_page_build", "__file__": str(path)}
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), build)  # main() is not run
    game = json.loads((ROOT / "games" / "thing-do-thing.json").read_text(encoding="utf-8"))
    words = [word for kind in ["world", "do", "how", "glue"] for word in game["words"][kind]]
    cleaned = clean(build["TDT_EXPLANATION"], words)["text"]
    assert misquotes(build["TDT_REASONING"], cleaned) == {"quotes": 5, "missing": []}


# ---------------------------------------------------------------- cut_words

def test_cut_words_leaves_a_short_text_alone():
    text = "It says  \"big hot place\".\n\nSo: a desert.\n"
    assert cut_words(text) == (text, 0)
    assert cut_words("") == ("", 0)
    assert cut_words("  \n ") == ("  \n ", 0)


def test_cut_words_at_exactly_the_limit_cuts_nothing():
    text = " ".join(["word"] * 1000)
    assert cut_words(text) == (text, 0)


def test_cut_words_cuts_after_the_1000th_word_by_default():
    text = " ".join(str(i) for i in range(1, 1004))
    kept, n_cut = cut_words(text)
    assert n_cut == 3
    assert kept.split() == [str(i) for i in range(1, 1001)]
    assert kept.endswith(" 1000")


def test_cut_words_with_another_limit():
    assert cut_words("one two three four five", limit=2) == ("one two", 3)
    assert cut_words("one two three", limit=3) == ("one two three", 0)
    assert cut_words("one two three", limit=0) == ("", 3)


def test_cut_words_keeps_the_spacing_of_what_it_keeps():
    assert cut_words("  one\n\ntwo\tthree   four  ", limit=3) == ("  one\n\ntwo\tthree", 1)


def test_cut_words_counts_chunks_between_whitespace():
    # "no-big" and "place." are one word each here.
    assert cut_words('"no-big hot place." it says', limit=3) == ('"no-big hot place."', 2)


def test_cut_words_refuses_a_negative_limit():
    with pytest.raises(ValueError):
        cut_words("one two", limit=-1)
