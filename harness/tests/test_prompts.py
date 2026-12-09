import re

import pytest

from pst import prompts
from pst.games import BEAR_V0, BEAR_V1, GAME_IDS, game_words, load_game, load_recorded_game, word_list_text, word_table_text
from pst.prompts import (
    anchors_text,
    decoder_prompt,
    encoder_prompt,
    evaluator_prompt,
    fill,
    load_parts,
    load_template,
)
from pst.questions import load_questions

# ---------------------------------------------------------------------------
# Golden layout, written out by hand. If one of these fails, the layout of the
# prompt has changed: indentation, commas or line breaks.
# ---------------------------------------------------------------------------

PDT_WORD_LIST = (
    "   person, place, thing,\n"
    "   do, feel, go, have, like, make, say, see, think, use, want,\n"
    "   big, far, fast, good, hard, hot, many, real,\n"
    "   before, more, other, in, up, same, again, and, but, yes, no"
)

TDT_WORD_LIST = (
    "   thing,\n"
    "   do, go, have, make, see, say, think, want,\n"
    "   big, good, far, many,\n"
    "   and, no, in, before, more, other, same"
)

BEF_WORD_LIST = (
    "   fish,\n"
    "   eat, roam, catch, dig, sniff, growl, dream, hunger,\n"
    "   fat, honey, woods, river,\n"
    "   cub, claw, den, winter, climb, wolf, bear"
)

BEF_TABLE_FIRST_LINE = "   fish = thing, eat = do, roam = go, catch = have, dig = make,"

BEF_TABLE = (
    "\n"
    "   In this game each word stands for a simple idea. The other player has the same table:\n"
    "\n"
    "   fish = thing, eat = do, roam = go, catch = have, dig = make,\n"
    "   sniff = see, growl = say, dream = think, hunger = want, fat = big,\n"
    "   honey = good, woods = far, river = many, cub = and, claw = no,\n"
    "   den = in, winter = before, climb = more, wolf = other, bear = same\n"
)

# The placeholders each template must have, as listed in the spec.
PLACEHOLDERS = {
    "encoder": {"game_name", "word_count", "word_list", "word_table", "max_words", "meaning_rule", "kind", "phrase"},
    "decoder": {"game_name", "word_count", "word_list", "word_table", "kind_hint", "reading_rule", "explanation"},
    "evaluator": {"kind_note", "secret", "anchors", "guess"},
}

UNFILLED = re.compile(r"\{[a-z_]+\}")

EXPLANATION = "big hot place. no ___ but many, many no-big hard thing."
GUESS = "the desert"


@pytest.fixture(scope="module")
def games():
    return {game_id: load_game(game_id) for game_id in GAME_IDS}


@pytest.fixture(scope="module")
def pdt(games):
    return games["person-do-thing"]


@pytest.fixture(scope="module")
def bef():
    return load_recorded_game(BEAR_V0)


@pytest.fixture(scope="module")
def questions():
    return load_questions()


@pytest.fixture(scope="module")
def by_id(questions):
    return {q["id"]: q for q in questions}


@pytest.fixture(scope="module")
def parts():
    return load_parts()


# ---------------------------------------------------------------------------
# Games
# ---------------------------------------------------------------------------

def test_game_ids():
    assert GAME_IDS == ["person-do-thing", "thing-do-thing", BEAR_V1]


def test_five_word_condition_shows_one_unkeyed_list_to_both_roles(by_id):
    game=load_game("brain-fuck")
    expected=["apple","brain","can","fuck","plus"]
    assert game["id"]=="brain-fuck-v1" and game_words(game)==expected
    assert not word_table_text(game)
    for text in (encoder_prompt(game,by_id["F1"]),decoder_prompt(game,by_id["F1"],"apple plus brain")):
        assert text.startswith("You are playing a word game.") and text.count(", ".join(expected))==1
        assert " = " not in text and "stands for" not in text and "Brain-Fuck" not in text
    assert decoder_prompt(game,by_id["F1"],"apple plus brain")==decoder_prompt(game,by_id["F2"],"apple plus brain")


def test_budget_wording_is_versioned_guidance(by_id):
    game=load_game("brain-fuck-v1")
    old=prompts.encoder_prompt_for_budget(game,by_id["H2"],500,length_protocol="cap-encouragement-v0")
    new=prompts.encoder_prompt_for_budget(game,by_id["H2"],500)
    delta=[(a,b) for a,b in zip(old.splitlines(),new.splitlines()) if a!=b]
    assert len(delta)==1 and delta[0][0].startswith("4. At most 500 words.")
    assert "Aim for exactly 500 game words." in delta[0][1] and "revise toward 500" in delta[0][1]
    v4=prompts.encoder_prompt_for_budget(game,by_id["H2"],500,length_protocol="explanation-word-range-v4")
    assert next(line for line in v4.splitlines() if line.startswith("4. "))=="4. Generate an explanation that uses between 375 and 500 words."
    prior=prompts.encoder_prompt_for_budget(game,by_id["H2"],500,length_protocol="match-target-range-v3")
    assert "suggested range of 375 to 500 words" in prior
    previous=prompts.encoder_prompt_for_budget(game,by_id["H2"],500,length_protocol="full-budget-aim-v1")
    assert "Use as many words as possible without exceeding 500 words" in previous
    assert "950" not in new and "minimum" not in new and game["name"] not in new


@pytest.mark.parametrize(("cap","lower"),((25,19),(50,38),(100,75),(250,188),(500,375),(1000,750)))
def test_writer_range_tracks_the_word_cap(by_id,cap,lower):
    p=prompts.encoder_prompt_for_budget(load_game("bear-eat-fish-v1"),by_id["H3"],cap)
    assert f"4. Generate an explanation that uses between {lower} and {cap} words." in p
    assert f"Aim for exactly {cap} game words." in p
    archived=prompts.encoder_prompt_for_budget(load_game("bear-eat-fish-v1"),by_id["H3"],cap,length_protocol="aim-range-25-v2")
    assert f"4. Aim for {lower} to {cap} words." in archived


def test_load_game_refuses_an_unknown_id():
    with pytest.raises(ValueError):
        load_game("../evals/prompt_parts_v0")


def test_game_words_order_and_count(games):
    assert [len(game_words(games[game_id])) for game_id in GAME_IDS] == [33, 20, 20]
    words = game_words(games["person-do-thing"])
    assert words[:4] == ["person", "place", "thing", "do"]
    assert words[14:16] == ["big", "far"]
    assert words[22] == "before"
    assert words[-1] == "no"


def test_word_list_golden(games):
    assert word_list_text(games["person-do-thing"]) == PDT_WORD_LIST
    assert word_list_text(games["thing-do-thing"]) == TDT_WORD_LIST
    assert word_list_text(load_recorded_game(BEAR_V0)) == BEF_WORD_LIST
    assert word_list_text(games[BEAR_V1]) == "   " + ", ".join(sorted(game_words(load_recorded_game(BEAR_V0))))


def test_word_table_golden(games):
    table = word_table_text(load_recorded_game(BEAR_V0))
    assert table.split("\n")[3] == BEF_TABLE_FIRST_LINE
    assert table == BEF_TABLE


def test_no_word_table_without_stands_for(games):
    assert word_table_text(games["person-do-thing"]) == ""
    assert word_table_text(games["thing-do-thing"]) == ""


# ---------------------------------------------------------------------------
# Templates and filling
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("role", ["encoder", "decoder", "evaluator"])
def test_template_is_the_text_before_the_notes(role):
    template = load_template(role)
    assert "Template notes" not in template
    assert "\n---" not in template
    assert template == template.rstrip()
    assert not template.startswith(("\n", " "))


@pytest.mark.parametrize("role", ["encoder", "decoder", "evaluator"])
def test_template_placeholders_are_the_ones_the_harness_fills(role):
    assert set(prompts.PLACEHOLDER.findall(load_template(role))) == PLACEHOLDERS[role]


def test_fill_is_a_single_pass():
    assert fill("{a} {b}", {"a": "{b}", "b": "{a}"}) == "{b} {a}"


def test_fill_leaves_json_examples_alone():
    text = '{"explanation": "<your explanation>"} {"score": <0 or 3>} {Kind} {a b} {}'
    assert fill(text, {}) == text


def test_fill_keeps_backslashes_as_typed():
    assert fill("GUESS: {guess}", {"guess": r"\1 \g<0> \n"}) == r"GUESS: \1 \g<0> \n"


def test_fill_raises_on_a_placeholder_without_a_value():
    with pytest.raises(ValueError, match="new_thing"):
        fill("{game_name} {new_thing}", {"game_name": "x"})


def test_prompt_raises_when_the_template_has_an_unknown_placeholder(monkeypatch, pdt, by_id):
    monkeypatch.setattr(prompts, "load_template", lambda role: "You are playing {game_name}. {new_thing}")
    with pytest.raises(ValueError):
        encoder_prompt(pdt, by_id["A3"])
    with pytest.raises(ValueError):
        decoder_prompt(pdt, by_id["A3"], EXPLANATION)
    with pytest.raises(ValueError):
        evaluator_prompt(by_id["A3"], GUESS)


def test_no_prompt_has_an_unfilled_placeholder(games, questions):
    for game in games.values():
        for q in questions:
            for prompt in (
                encoder_prompt(game, q),
                decoder_prompt(game, q, EXPLANATION),
                evaluator_prompt(q, GUESS),
            ):
                assert UNFILLED.search(prompt) is None, (game["id"], q["id"], UNFILLED.search(prompt))
                assert prompt == prompt.strip()
                assert "Template notes" not in prompt


@pytest.mark.parametrize("role", ["encoder", "decoder", "evaluator"])
def test_json_example_lines_survive(role, pdt, by_id):
    prompt = {
        "encoder": encoder_prompt(pdt, by_id["A3"]),
        "decoder": decoder_prompt(pdt, by_id["A3"], EXPLANATION),
        "evaluator": evaluator_prompt(by_id["A3"], GUESS),
    }[role]
    json_lines = [line for line in load_template(role).splitlines() if line.startswith('{"')]
    assert len(json_lines) == 1
    assert json_lines[0] in prompt.splitlines()


# ---------------------------------------------------------------------------
# Word list and table inside the prompts
# ---------------------------------------------------------------------------

def test_encoder_prompt_a3_person_do_thing_has_the_word_list_block_exactly(pdt, by_id):
    prompt = encoder_prompt(pdt, by_id["A3"])
    before, block, after = prompt.partition(PDT_WORD_LIST)
    assert block == PDT_WORD_LIST
    # A blank line above; below, the empty table slot leaves exactly one blank line.
    assert before.endswith(":\n\n")
    assert after.startswith("\n\n   Capital letters")
    assert prompt.count(PDT_WORD_LIST) == 1
    assert "stands for a simple idea" not in prompt
    assert prompt.splitlines()[0] == "You are playing Person-Do-Thing."
    assert "these 33 words" in prompt
    assert prompt.endswith("SECRET (a word or a name): Occam's razor")


def test_decoder_prompt_person_do_thing_has_the_word_list_block_exactly(pdt, by_id):
    prompt = decoder_prompt(pdt, by_id["A3"], EXPLANATION)
    before, block, after = prompt.partition(PDT_WORD_LIST)
    assert block == PDT_WORD_LIST
    assert before.endswith(":\n\n")
    assert after.startswith("\n\nSo the explanation")
    assert "stands for a simple idea" not in prompt
    assert "these 33 words" in prompt
    assert prompt.endswith("EXPLANATION: " + EXPLANATION)


def test_current_bear_prompts_only_supply_an_unpaired_alphabetical_vocabulary(questions):
    archive = load_recorded_game(BEAR_V0)
    game = load_game(BEAR_V0)
    assert game == load_game(BEAR_V1) and game["id"] == BEAR_V1
    assert set(game_words(game)) == set(archive["stands_for"]) and len(game_words(game)) == 20
    assert word_table_text({**game, "stands_for": archive["stands_for"]}) == ""
    for q in questions:
        for prompt in (encoder_prompt(game, q), decoder_prompt(game, q, "bear fish")):
            assert prompt.count("   " + ", ".join(sorted(archive["stands_for"]))) == 1
            assert "same table" not in prompt and "stands for a simple idea" not in prompt
            assert not any(f"{word} = {meaning}" in prompt for word, meaning in archive["stands_for"].items())


def test_archived_bear_v0_prompts_reproduce_the_table(bef, by_id):
    block = BEF_WORD_LIST + "\n" + BEF_TABLE
    encoder = encoder_prompt(bef, by_id["A3"])
    decoder = decoder_prompt(bef, by_id["A3"], EXPLANATION)
    assert BEF_TABLE_FIRST_LINE in encoder.splitlines()
    assert BEF_TABLE_FIRST_LINE in decoder.splitlines()

    before, found, after = encoder.partition(block)
    assert found == block
    assert before.endswith(":\n\n")
    assert after.startswith("\n   Capital letters")

    before, found, after = decoder.partition(block)
    assert found == block
    assert before.endswith(":\n\n")
    assert after.startswith("\nSo the explanation")

    for prompt in (encoder, decoder):
        assert prompt.splitlines()[0] == "You are playing Bear-Eat-Fish."
        assert "these 20 words" in prompt


def test_thing_do_thing_prompts(games, by_id):
    game = games["thing-do-thing"]
    for prompt in (encoder_prompt(game, by_id["A3"]), decoder_prompt(game, by_id["A3"], EXPLANATION)):
        assert TDT_WORD_LIST + "\n\n" in prompt
        assert "these 20 words" in prompt
        assert "stands for a simple idea" not in prompt


def test_word_limit_comes_from_the_parts_file(pdt, by_id, parts):
    assert parts["max_words"] == 1000
    assert "At most 1000 words." in encoder_prompt(pdt, by_id["A3"])


# ---------------------------------------------------------------------------
# Kind wording, and the one set of rules for every kind
# ---------------------------------------------------------------------------

def test_a_list_question_has_its_n_replaced(pdt, by_id, parts):
    assert " N " in parts["encoder_kind"]["list"]
    assert " N " in parts["decoder_kind"]["list"]

    g2 = by_id["G2"]
    encoder = encoder_prompt(pdt, g2)
    decoder = decoder_prompt(pdt, g2, EXPLANATION)
    assert encoder.endswith("SECRET (a list of 3 things, in this order): anger, river, Tuesday")
    assert "The secret is a list of 3 unrelated things, in order: give them separated by commas." in decoder.splitlines()
    assert " N " not in encoder.splitlines()[-1]

    assert encoder_prompt(pdt, by_id["G1"]).endswith("SECRET (a list of 2 things, in this order): moon, bread")
    assert "a list of 5 unrelated things" in decoder_prompt(pdt, by_id["G6"], EXPLANATION)


def test_kind_wording_comes_from_the_parts_file(pdt, questions, parts):
    for q in questions:
        if q["kind"] == "list":
            continue
        assert encoder_prompt(pdt, q).endswith(f"SECRET ({parts['encoder_kind'][q['kind']]}): {q['secret']}"), q["id"]
        hint_line = f"The secret is {parts['decoder_kind'][q['kind']]}."
        assert hint_line in decoder_prompt(pdt, q, EXPLANATION).splitlines(), q["id"]


def test_the_parts_file_has_one_wording_of_each_rule_and_none_for_strings(parts):
    """Since 2026-11-17 the three strings run under the rules of every other question."""
    meaning, reading = parts["meaning_rule"], parts["reading_rule"]
    assert set(meaning) == {"default"}
    assert set(reading) == {"default"}
    assert meaning["default"] == (
        "Meaning only. The other player must be able to work out the secret from what your words mean. "
        "Do not signal the secret's letters, digits or sound in any way: no first letters, no counting of letters "
        "or positions, no repeating a word or a mark a number of times to stand for a digit or a letter, "
        "no patterns in punctuation, spacing or capitals (Morse code, for example), no rhymes."
    )
    assert reading["default"] == (
        "Read for meaning only. If the text seems to hide letters, digits or sounds "
        "(first letters, counts, repeated words, patterns), ignore that."
    )


def test_the_encoder_rule_bans_counting_codes_and_the_decoder_is_told_to_ignore_them(parts):
    """Since 2026-11-17 giving a digit or a letter by repeating a word or a mark that many times is a code like any other."""
    meaning, reading = parts["meaning_rule"]["default"], parts["reading_rule"]["default"]
    assert "no repeating a word or a mark a number of times" in meaning
    assert "to stand for a digit or a letter" in meaning
    assert "the secret's letters, digits or sound" in meaning
    assert "Saying how many" not in meaning          # the sentence that allowed it is gone
    assert "is fine" not in meaning
    assert "(Morse code, for example)" in meaning
    assert "letters, digits or sounds" in reading and "repeated words" in reading


def test_every_question_gets_the_same_rules_the_three_strings_included(games, questions, parts):
    meaning, reading = parts["meaning_rule"]["default"], parts["reading_rule"]["default"]
    assert [q["id"] for q in questions if q["kind"] == "string"] == ["H1", "H2", "H3"]
    for game in games.values():
        for q in questions:
            encoder = encoder_prompt(game, q)
            decoder = decoder_prompt(game, q, EXPLANATION)
            assert f"5. {meaning}" in encoder.splitlines(), (game["id"], q["id"])
            assert f"1. {reading}" in decoder.splitlines(), (game["id"], q["id"])
            assert encoder.count("Meaning only.") == 1 and decoder.count("Read for meaning only.") == 1
            assert "Saying how many" not in encoder, (game["id"], q["id"])


@pytest.mark.parametrize("string_id", ["H1", "H2", "H3"])
def test_a_string_prompt_differs_from_a_word_prompt_only_where_the_secret_is_named(games, by_id, string_id):
    """No line of the rules is other for a string: only the line that says what the secret is."""
    string, word = by_id[string_id], by_id["A3"]
    for game in games.values():
        string_lines = encoder_prompt(game, string).splitlines()
        word_lines = encoder_prompt(game, word).splitlines()
        assert string_lines[:-1] == word_lines[:-1], game["id"]
        assert string_lines[-1] == f"SECRET (a string of characters): {string['secret']}"
        assert word_lines[-1] == "SECRET (a word or a name): Occam's razor"

        string_lines = decoder_prompt(game, string, EXPLANATION).splitlines()
        word_lines = decoder_prompt(game, word, EXPLANATION).splitlines()
        differing = [(mine, other) for mine, other in zip(string_lines, word_lines, strict=True) if mine != other]
        assert differing == [("The secret is a string of characters, which may be letters, digits and signs.",
                              "The secret is a single word or a name.")], game["id"]


def test_no_prompt_lifts_the_ban_on_codes_or_asks_for_a_string_character_for_character(games, questions):
    """The wording the strings had until 2026-11-17 is in no prompt of any question."""
    gone = ["You may signal its characters", "may have no meaning to explain", "say which characters are capitals",
            "The explanation may signal characters", "Work out the scheme", "an exact string",
            "character for character", "capitals and signs included", "with its capitals and signs"]
    for game in games.values():
        for q in questions:
            for prompt in (encoder_prompt(game, q), decoder_prompt(game, q, EXPLANATION), evaluator_prompt(q, GUESS)):
                for wording in gone:
                    assert wording not in prompt, (game["id"], q["id"], wording)


def test_rule_text_is_the_default_wording_for_every_kind_the_file_gives_no_own_wording():
    wording = {"default": "One rule."}
    for kind in ("word", "statement", "list", "string"):
        assert prompts.rule_text(wording, {"kind": kind}) == "One rule."
    # A kind with a wording of its own would get it; since 2026-11-17 the parts file has none.
    assert prompts.rule_text({"default": "One rule.", "list": "Another."}, {"kind": "list"}) == "Another."
    assert prompts.rule_text({"default": "One rule.", "list": "Another."}, {"kind": "string"}) == "One rule."


def test_near_twin_prompts_use_the_target_only(pdt, by_id):
    c1 = by_id["C1"]
    assert encoder_prompt(pdt, c1).endswith("SECRET (a word or a name): envy")
    assert "SECRET: envy" in evaluator_prompt(c1, GUESS).splitlines()


# ---------------------------------------------------------------------------
# Evaluator prompt
# ---------------------------------------------------------------------------

def test_anchors_layout_golden():
    question = {
        "anchors": {
            "0": ["a bicycle"],
            "1": ["a beach", "a hot country"],
            "2.5": ["sand desert"],
            "3": ["desert", "the desert", "deserts"],
            "2": ["the Sahara", "sand dunes"],
            "0.5": [],
        }
    }
    assert anchors_text(question) == (
        "3    desert | the desert | deserts\n"
        "2.5  sand desert\n"
        "2    the Sahara | sand dunes\n"
        "1    a beach | a hot country\n"
        "0    a bicycle"
    )


def test_evaluator_prompt_layout(by_id):
    a3 = by_id["A3"]
    prompt = evaluator_prompt(a3, GUESS)
    anchors = (
        "3    Occam's razor | Ockham's razor | the principle of parsimony\n"
        "2.5  the simplest explanation is usually the right one\n"
        "2    Hanlon's razor | the KISS principle\n"
        "1    a rule of thumb in science | simplicity\n"
        "0    a volcano"
    )
    assert "\n\nSECRET: Occam's razor\n\nEXAMPLES\n\n" + anchors + "\n\nGUESS: the desert\n\n" in prompt


def test_evaluator_kind_note(questions, parts):
    note_line = next(line for line in load_template("evaluator").splitlines() if "{kind_note}" in line)
    notes = parts["evaluator_kind_note"]
    assert notes["word"] == ""
    for kind in ("statement", "list", "string"):
        assert notes[kind]
    # A string is scored like any other secret: the note no longer asks for capitals and signs, or names 2.5.
    assert notes["string"] == ("The secret is a string of characters. Score how much of it the guess recovers. "
                               "Capitals, spacing and signs do not matter.")
    for q in questions:
        lines = evaluator_prompt(q, GUESS).splitlines()
        # For a word the note is empty and the template's own text is left as it is.
        assert note_line.replace("{kind_note}", notes[q["kind"]]) in lines, q["id"]


def test_a_guess_containing_a_placeholder_is_not_expanded(by_id):
    a3 = by_id["A3"]
    prompt = evaluator_prompt(a3, "{secret}")
    assert "GUESS: {secret}" in prompt.splitlines()
    assert prompt.count("Occam's razor") == evaluator_prompt(a3, "x").count("Occam's razor")

    prompt = evaluator_prompt(a3, "{anchors} {guess} {kind_note} {game_name}")
    assert "GUESS: {anchors} {guess} {kind_note} {game_name}" in prompt.splitlines()


def test_an_explanation_containing_a_placeholder_is_not_expanded(pdt, by_id):
    prompt = decoder_prompt(pdt, by_id["A3"], "{game_name} {word_list} {explanation}")
    assert prompt.endswith("EXPLANATION: {game_name} {word_list} {explanation}")
    assert prompt.count(PDT_WORD_LIST) == 1


def test_a_secret_containing_a_placeholder_is_not_expanded(pdt, by_id):
    question = dict(by_id["H1"], secret="{guess}{phrase}{kind}")
    assert encoder_prompt(pdt, question).endswith("): {guess}{phrase}{kind}")
    assert "SECRET: {guess}{phrase}{kind}" in evaluator_prompt(question, "my guess").splitlines()
    assert "GUESS: my guess" in evaluator_prompt(question, "my guess").splitlines()
