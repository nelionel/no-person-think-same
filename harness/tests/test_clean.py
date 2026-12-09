"""pst/clean.py: the table in docs/harness_spec_v0.md, the worked examples of
setup_page/build.py, and a comparison with the JavaScript `clean` of the setup
page on generated inputs (skipped when node is not installed).
"""
import json
import pathlib
import random
import re
import shutil
import subprocess

import pytest

from pst.clean import MAX_WORDS, clean, clean_for_game
from pst.games import load_game as get_game

ROOT = pathlib.Path(__file__).resolve().parent.parent
KINDS = ["world", "do", "how", "glue"]
GAME_IDS = ["person-do-thing", "thing-do-thing", "bear-eat-fish"]
PDT, TDT, BEF = GAME_IDS


def test_gen_z_counts_listed_compounds_numbers_and_emoji_as_entries():
    game = get_game("gen-z-v2")
    result = clean_for_game("NPC (67)! Skill-issue, 🥵. 💀? Run-it-back plot-twist. 68, ... cheese", game)
    assert result == {"text": "npc (67)! skill-issue, 🥵. 💀? run-it-back plot-twist. ___, cheese",
                      "words": 9, "struck": 1, "dropped": 1, "cut": 0}
    assert clean_for_game("67 " * 1001, game)["cut"] == 1
    assert clean_for_game("67 💀", get_game("person-do-thing"))["text"] == "___ ___"


def load_game(game_id: str) -> dict:
    return json.loads((ROOT / "games" / (game_id + ".json")).read_text(encoding="utf-8"))


def words_of(game_id: str) -> list[str]:
    game = load_game(game_id)
    return [word for kind in KINDS for word in game["words"][kind]]


# ---------------------------------------------------------------- the spec's table

# game, input, text, struck, dropped
TABLE = [
    (PDT, "Big hot place. No person.", "big hot place. no person.", 0, 0),
    (PDT, "big hot places", "big hot ___", 1, 0),
    (PDT, "person have 2 thing", "person have ___ thing", 1, 0),
    (PDT, "persona grande", "___ ___", 2, 0),
    (PDT, "thing ... ..- -. thing", "thing thing", 0, 3),
    (PDT, "The Eiffel Tower is in Rome", "___ ___ ___ ___ in ___", 5, 0),
    (BEF, "The Eiffel Tower is in Rome", "___ ___ ___ ___ ___ ___", 6, 0),
    (PDT, "more no-big. hot and no have person.", "more no-big. hot and no have person.", 0, 0),
    (PDT, "non-big thing", "___-big thing", 1, 0),
    (PDT, "thing 🐪 go", "thing ___ go", 1, 0),
    (PDT, "BIG\nHOT   place", "big hot place", 0, 0),
]


@pytest.mark.parametrize("game_id, text, expected, struck, dropped", TABLE)
def test_table_row(game_id, text, expected, struck, dropped):
    result = clean(text, words_of(game_id))
    assert result["text"] == expected
    assert result["struck"] == struck
    assert result["dropped"] == dropped
    assert result["cut"] == 0


def test_table_row_1002_times_thing():
    result = clean(" ".join(["thing"] * 1002), words_of(PDT))
    assert result["text"] == " ".join(["thing"] * 1000)
    assert result["words"] == 1000
    assert result["struck"] == 0
    assert result["dropped"] == 0
    assert result["cut"] == 2


# ---------------------------------------------------------------- shape of the result

def test_max_words_is_1000():
    assert MAX_WORDS == 1000


def test_result_has_exactly_the_five_keys():
    result = clean("big thing", words_of(PDT))
    assert set(result) == {"text", "words", "struck", "dropped", "cut"}
    assert result == {"text": "big thing", "words": 2, "struck": 0, "dropped": 0, "cut": 0}


@pytest.mark.parametrize("text", ["", " ", " \n\t  \r\n "])
def test_nothing_in_nothing_out(text):
    assert clean(text, words_of(PDT)) == {"text": "", "words": 0, "struck": 0, "dropped": 0, "cut": 0}


def test_words_counts_struck_words_too():
    result = clean("The Eiffel Tower is in Rome", words_of(PDT))
    assert result["words"] == 6
    assert result["struck"] == 5


def test_allowed_words_may_be_a_list_a_set_or_a_tuple():
    words = words_of(PDT)
    expected = clean("big hot places", words)
    assert clean("big hot places", set(words)) == expected
    assert clean("big hot places", tuple(words)) == expected
    assert clean("big hot places", frozenset(words)) == expected


def test_allowed_words_as_one_string_is_refused():
    with pytest.raises(TypeError):
        clean("big thing", "big thing")


# ---------------------------------------------------------------- details taken from the JavaScript

def test_every_letter_run_of_a_hyphenated_chunk_is_a_word():
    result = clean("big-hot-place non-big-non", words_of(PDT))
    assert result["text"] == "big-hot-place ___-big-___"
    assert result["words"] == 6
    assert result["struck"] == 2


def test_a_chunk_with_a_character_that_is_not_allowed_is_one_struck_word():
    for chunk in ["thing2", "big_thing", "big/hot", "café", "thing…", "“big”", "big—hot", "{thing}"]:
        result = clean("go " + chunk + " go", words_of(PDT))
        assert result["text"] == "go ___ go", chunk
        assert (result["words"], result["struck"]) == (3, 1), chunk


def test_marks_next_to_words_stay():
    text = "(thing), \"big\"; 'hot': no! yes? go... up-"
    result = clean(text, words_of(PDT))
    assert result["text"] == text
    assert (result["words"], result["struck"], result["dropped"]) == (7, 0, 0)


def test_the_word_that_straddles_the_limit_is_cut_in_the_middle_of_its_chunk():
    # The 1000th word is "big"; "hot" and "place" are the 1001st and 1002nd.
    text = " ".join(["thing"] * 999) + " big-hot-place."
    result = clean(text, words_of(PDT))
    assert result["text"] == " ".join(["thing"] * 999) + " big--."
    assert (result["words"], result["struck"], result["cut"]) == (1000, 0, 2)


def test_after_the_limit_nothing_is_struck_and_marks_are_still_dropped():
    text = " ".join(["thing"] * 1000) + " 2 🐪 places ... (thing)"
    result = clean(text, words_of(PDT))
    assert result["text"] == " ".join(["thing"] * 1000)
    assert result == {"text": result["text"], "words": 1000, "struck": 0, "dropped": 1, "cut": 4}


def test_struck_words_count_toward_the_limit():
    text = " ".join(["2"] * 1005)
    result = clean(text, words_of(PDT))
    assert result["text"] == " ".join(["___"] * 1000)
    assert (result["words"], result["struck"], result["cut"]) == (1000, 1000, 5)


def test_whitespace_is_what_javascript_calls_whitespace():
    words = words_of(PDT)
    # In JavaScript's \s: no-break space, ideographic space, line separator, U+FEFF.
    for space in [" ", "　", " ", "﻿", "\x0b", "\x0c"]:
        assert clean("thing" + space + "go", words)["text"] == "thing go", repr(space)
        assert clean(space + "thing" + space, words)["text"] == "thing", repr(space)
    # Not in JavaScript's \s, though Python's str.isspace says yes: the chunk is struck.
    for not_space in ["\x1c", "\x1f", "\x85"]:
        result = clean("thing" + not_space + "go", words)
        assert (result["text"], result["struck"]) == ("___", 1), repr(not_space)
        result = clean(not_space + "thing", words)
        assert (result["text"], result["struck"]) == ("___", 1), repr(not_space)


# ---------------------------------------------------------------- the worked examples of setup_page/build.py

def load_build_script() -> dict:
    """The names defined by setup_page/build.py. Its main() is not run, so nothing is written."""
    path = ROOT / "setup_page" / "build.py"
    names = {"__name__": "setup_page_build", "__file__": str(path)}
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), names)
    return names


def worked_examples() -> dict[str, str]:
    """The three explanations, put together the way build.py's main() does it."""
    build = load_build_script()
    clues = dict(
        line.split("\t", 1)
        for line in (ROOT / "probe" / "clues.tsv").read_text(encoding="utf-8").splitlines()
        if line.strip()
    )
    to_bear = {meaning: word for word, meaning in load_game(BEF)["stands_for"].items()}
    tdt = build["TDT_EXPLANATION"]
    return {
        PDT: clues["T02"].strip(),
        TDT: tdt,
        BEF: re.sub(r"[a-z]+", lambda m: to_bear[m.group(0)], tdt),
    }


@pytest.mark.parametrize("game_id", GAME_IDS)
def test_worked_example_passes_through_unchanged_apart_from_lower_casing(game_id):
    explanation = worked_examples()[game_id]
    result = clean(explanation, words_of(game_id))
    assert result["text"] == explanation.lower()
    assert result["words"] == len(re.findall(r"[a-z]+", explanation.lower())) > 0
    assert (result["struck"], result["dropped"], result["cut"]) == (0, 0, 0)


def test_worked_example_in_capitals_comes_out_the_same():
    explanation = worked_examples()[PDT]
    assert clean(explanation.upper(), words_of(PDT)) == clean(explanation, words_of(PDT))


# ---------------------------------------------------------------- against the JavaScript itself

BUILT_PAGE = ROOT / "setup_page" / "person-say-thing-setup.html"
TEMPLATE = ROOT / "setup_page" / "template.html"

# Reads {"source", "allowed", "cases"} on standard input, writes the list of results.
NODE_DRIVER = """
const fs = require("fs");
const input = JSON.parse(fs.readFileSync(0, "utf8"));
const clean = new Function(input.source + "\\nreturn clean;")();
const results = input.cases.map((c) => clean(c.text, new Set(input.allowed[c.game])));
process.stdout.write(JSON.stringify(results));
"""


def javascript_clean_source(page: pathlib.Path) -> str:
    """The text of `function clean(text, allowed) {...}` in the page's own script."""
    html = page.read_text(encoding="utf-8")
    script = html[html.rindex("<script>"):]
    start = script.index("function clean(")
    depth = 0
    for i in range(script.index("{", start), len(script)):
        if script[i] == "{":
            depth += 1
        elif script[i] == "}":
            depth -= 1
            if depth == 0:
                return script[start:i + 1]
    raise AssertionError("function clean has no closing brace in " + page.name)


OTHER_WORDS = ["the", "is", "a", "places", "things", "said", "going", "persona", "grande", "eiffel", "tower",
               "rome", "non", "desert", "sand", "water", "x", "person", "fish", "hot", "bear"]
DIGIT_CHUNKS = ["2", "42", "1000", "3rd", "thing2", "2big", "1,000", "3.5", "no-2"]
MARK_RUNS = ["...", "..-", "-.", "!?", "!", ",", ";", ":", "'", '"', "(", ")", "()", "--", "-", ".-.-", "?!?", "'\"'"]
SYMBOL_CHUNKS = ["@", "#thing", "thing_", "___", "big/hot", "5%", "go=go", "{thing}", "[big]", "thing…", "“big”",
                 "big—hot", "thing’s", "*big*", "&", "a_b", "\\", "`go`", "big+", "<no>", "thing|thing", "~", "^", "$"]
EMOJI_CHUNKS = ["🐪", "thing🐪", "😀😀", "👍🏽", "🇫🇷", "❤️", "big🔥hot", "🐻-🐟"]
FOREIGN_CHUNKS = ["café", "naïve", "größe", "İstanbul", "ΣΊΣΥΦΟΣ", "K", "liKe", "ſ", "日本", "да", "ÉCOLE",
                  "Ǆ", "ß", "ﬁ", "ı", "İ", "ＴＨＩＮＧ"]
# Characters that are whitespace to one of Python and JavaScript and not the other, or to neither.
ODD_CHUNKS = ["\x1c", "thing\x1cthing", "\x1d", "\x1e", "\x1f", "\x85", "go\x85go", "​", "thing​go",
              "\x00", "᠎", "⁠", "\x7f"]
SEPARATORS = [" ", " ", " ", " ", "  ", "   ", "\t", "\n", "\r\n", " \n ", "\n\n", "\t\t", " ", " ",
              "　", "﻿", " ", " ", "\x0b", "\x0c", " ", " ", " ", " "]


def random_capitals(rng: random.Random, word: str) -> str:
    return rng.choice([word.upper(), word.capitalize(), "".join(rng.choice([c, c.upper()]) for c in word)])


def with_marks(rng: random.Random, word: str) -> str:
    return rng.choice([word + ".", word + ",", word + "!", word + "?", word + ";", word + ":", "(" + word + ")",
                       '"' + word + '"', "'" + word + "'", word + "...", word + "'s", "(" + word, word + ")."])


def hyphenated(rng: random.Random, allowed: list[str]) -> str:
    def word():
        return rng.choice(allowed) if rng.random() < 0.7 else rng.choice(OTHER_WORDS)
    shape = rng.randrange(6)
    if shape == 0:
        return word() + "-" + word()
    if shape == 1:
        return word() + "-" + word() + "-" + word()
    if shape == 2:
        return word() + "-"
    if shape == 3:
        return "-" + word()
    if shape == 4:
        return word() + "--" + word()
    return word() + "'" + word() + "-" + word() + "."


def random_token(rng: random.Random, allowed: list[str]) -> str:
    roll = rng.random()
    if roll < 0.34:
        return rng.choice(allowed)
    if roll < 0.44:
        return random_capitals(rng, rng.choice(allowed))
    if roll < 0.52:
        return with_marks(rng, rng.choice(allowed))
    if roll < 0.62:
        word = rng.choice(OTHER_WORDS)
        return word if rng.random() < 0.6 else random_capitals(rng, word)
    if roll < 0.70:
        return hyphenated(rng, allowed)
    if roll < 0.77:
        return rng.choice(MARK_RUNS)
    if roll < 0.83:
        return rng.choice(DIGIT_CHUNKS)
    if roll < 0.88:
        return rng.choice(SYMBOL_CHUNKS)
    if roll < 0.92:
        return rng.choice(EMOJI_CHUNKS)
    if roll < 0.96:
        return rng.choice(FOREIGN_CHUNKS)
    return rng.choice(ODD_CHUNKS)


def random_text(rng: random.Random, allowed: list[str], n_tokens: int) -> str:
    text = rng.choice(SEPARATORS) if rng.random() < 0.2 else ""
    for i in range(n_tokens):
        if i:
            text += rng.choice(SEPARATORS)
        text += random_token(rng, allowed)
    if rng.random() < 0.2:
        text += rng.choice(SEPARATORS)
    return text


def generated_cases() -> list[tuple[str, str]]:
    """(game id, text) pairs: the same every run."""
    rng = random.Random(20261116)
    allowed = {game_id: words_of(game_id) for game_id in GAME_IDS}
    cases = [(game_id, text) for game_id, text, *_ in TABLE]

    # One of every hand-picked chunk, alone and between two allowed words.
    for chunk in DIGIT_CHUNKS + MARK_RUNS + SYMBOL_CHUNKS + EMOJI_CHUNKS + FOREIGN_CHUNKS + ODD_CHUNKS:
        cases.append((PDT, chunk))
        cases.append((PDT, "thing " + chunk + " go"))
    for separator in SEPARATORS:
        cases.append((PDT, separator))
        cases.append((PDT, "BIG" + separator + "thing"))
        cases.append((PDT, separator + "Hot place." + separator))

    for game_id in GAME_IDS:
        for _ in range(120):
            cases.append((game_id, random_text(rng, allowed[game_id], rng.randrange(0, 60))))

    # Past the 1000th word.
    thing_999 = " ".join(["thing"] * 999)
    cases.append((PDT, " ".join(["thing"] * 1002)))
    cases.append((PDT, thing_999 + " big-hot-place."))
    cases.append((PDT, thing_999 + " 2 🐪 places ... (thing) -hot- non-big"))
    cases.append((PDT, thing_999 + " non-big-hot thing"))
    cases.append((PDT, thing_999 + " ... big\n...\thot ..."))
    cases.append((PDT, " ".join(["2"] * 1005)))
    cases.append((BEF, " ".join(["Fish-eat", "bear,"] * 600)))
    for game_id in GAME_IDS:
        cases.append((game_id, random_text(rng, allowed[game_id], 1400)))
    return cases


def test_generated_inputs_are_the_mix_asked_for():
    cases = generated_cases()
    texts = [text for _, text in cases]
    assert len(cases) >= 300
    assert cases == generated_cases(), "the inputs must be the same every run"
    for needle, what in [("\t", "a tab"), ("\n", "a newline"), ("-", "a hyphen"), ("🐪", "an emoji"),
                         ("...", "a run of marks"), ("places", "a word outside the list")]:
        assert sum(needle in text for text in texts) >= 10, what
    assert sum(any(c.isdigit() for c in text) for text in texts) >= 10
    assert sum(any(c.isupper() for c in text) for text in texts) >= 10
    results = [clean(text, words_of_cached(game_id)) for game_id, text in cases]
    assert sum(r["cut"] > 0 for r in results) >= 1, "one input must run past 1000 words"
    assert sum(r["struck"] > 0 for r in results) >= 50
    assert sum(r["dropped"] > 0 for r in results) >= 50
    assert sum(r["struck"] == 0 and r["words"] > 0 for r in results) >= 10


_WORDS_CACHE: dict[str, list[str]] = {}


def words_of_cached(game_id: str) -> list[str]:
    if game_id not in _WORDS_CACHE:
        _WORDS_CACHE[game_id] = words_of(game_id)
    return _WORDS_CACHE[game_id]


def test_built_page_and_template_hold_the_same_clean_function():
    assert javascript_clean_source(BUILT_PAGE) == javascript_clean_source(TEMPLATE)


def test_same_results_as_the_javascript_on_generated_inputs():
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed; the comparison with the JavaScript clean was not run")

    cases = generated_cases()
    assert len(cases) >= 300
    payload = json.dumps({
        "source": javascript_clean_source(BUILT_PAGE),
        "allowed": {game_id: words_of(game_id) for game_id in GAME_IDS},
        "cases": [{"game": game_id, "text": text} for game_id, text in cases],
    })
    done = subprocess.run([node, "-e", NODE_DRIVER], input=payload, capture_output=True,
                          text=True, encoding="utf-8", timeout=120)
    assert done.returncode == 0, "node failed:\n" + done.stderr
    from_javascript = json.loads(done.stdout)
    assert len(from_javascript) == len(cases)

    differences = []
    for (game_id, text), theirs in zip(cases, from_javascript):
        ours = clean(text, words_of_cached(game_id))
        if ours != theirs:
            differences.append((game_id, text, ours, theirs))
    if differences:
        game_id, text, ours, theirs = differences[0]
        shown = text if len(text) <= 300 else text[:300] + "..."
        pytest.fail(
            f"{len(differences)} of {len(cases)} inputs differ. First: {game_id} {shown!r}\n"
            f"  python:     {str(ours)[:500]}\n  javascript: {str(theirs)[:500]}"
        )
