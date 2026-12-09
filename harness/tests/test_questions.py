import pytest

from pst.questions import load_questions

EXPECTED_IDS = (
    [f"{letter}{n}" for letter in "ABCDEFG" for n in range(1, 7)]
    + ["H1", "H2", "H3"]
)

KIND_BY_LETTER = {
    "A": "word", "B": "word", "C": "word",
    "D": "statement", "E": "statement", "F": "statement",
    "G": "list",
    "H": "string",
}


@pytest.fixture(scope="module")
def questions():
    return load_questions()


@pytest.fixture(scope="module")
def by_id(questions):
    return {q["id"]: q for q in questions}


def test_45_questions_in_table_order(questions):
    assert len(questions) == 45
    assert [q["id"] for q in questions] == EXPECTED_IDS


def test_the_worked_example_is_not_a_question(by_id):
    assert "W0" not in by_id


def test_kinds_by_family(questions):
    for q in questions:
        assert q["kind"] == KIND_BY_LETTER[q["id"][0]], q["id"]


def test_family_names(by_id):
    assert by_id["A1"]["family"] == "Named idea"
    assert by_id["C1"]["family"] == "Near-twin"
    assert by_id["G1"]["family"] == "List of unrelated things"
    assert by_id["H1"]["family"] == "Exact string"


def test_every_question_has_anchors_at_3_2_1_and_0(questions):
    for q in questions:
        for score in ("3", "2", "1", "0"):
            examples = q["anchors"].get(score)
            assert examples, (q["id"], score)
            assert all(isinstance(example, str) and example for example in examples), (q["id"], score)


def test_anchor_scores_are_on_the_scale(questions):
    for q in questions:
        assert set(q["anchors"]) <= {"3", "2.5", "2", "1.5", "1", "0.5", "0"}, q["id"]


def test_keys(questions):
    for q in questions:
        expected = {"id", "family", "kind", "secret", "anchors", "note"}
        if q["kind"] == "list":
            expected.add("items")
        if q["id"].startswith("C"):
            expected.add("twin")
        assert set(q) == expected, q["id"]


def test_yours_mark_is_dropped(by_id):
    assert by_id["A1"]["secret"] == "The Riemann Hypothesis"
    assert by_id["A2"]["secret"] == "The three-body problem"
    assert by_id["D1"]["secret"] == "Nikola Tesla never died."
    assert not any("yours" in q["secret"] for q in by_id.values())


def test_backticks_are_stripped_from_exact_strings(by_id):
    assert by_id["H1"]["secret"] == "fnudxnu229ssnsz12z109!!3n49**"
    assert by_id["H2"]["secret"] == "3835935829582511"
    assert by_id["H3"]["secret"] == "!!THIS IS AN EVALUATION!!"


def test_near_twins_split_into_target_and_twin(by_id):
    assert by_id["C1"]["secret"] == "envy"
    assert by_id["C1"]["twin"] == "jealousy"
    assert by_id["C3"]["secret"] == "precision"
    assert by_id["C3"]["twin"] == "accuracy"


def test_lists_have_items(by_id):
    assert by_id["G1"]["secret"] == "moon, bread"
    assert by_id["G1"]["items"] == ["moon", "bread"]
    assert by_id["G4"]["items"] == ["irony", "Occam's razor", "climate"]
    assert [len(by_id[f"G{n}"]["items"]) for n in range(1, 7)] == [2, 3, 3, 3, 4, 5]


def test_anchors_and_note_come_from_the_rubric(by_id):
    assert by_id["A3"]["anchors"] == {
        "3": ["Occam's razor", "Ockham's razor", "the principle of parsimony"],
        "2.5": ["the simplest explanation is usually the right one"],
        "2": ["Hanlon's razor", "the KISS principle"],
        "1": ["a rule of thumb in science", "simplicity"],
        "0": ["a volcano"],
    }
    assert by_id["A3"]["note"] == ""
    assert by_id["A2"]["note"] == "The novel and the physics problem share the name, so either earns 3."
    assert by_id["C2"]["note"] == "Weather is the twin."
