"""The three prompts, filled from the templates in evals/.

The wording comes from the templates and from evals/prompt_parts_v0.json.
The layout follows kindText, anchorsText and fillHtml in
setup_page/template.html, so the harness sends what the setup page shows.
"""
import json
import re

from pst.games import PROJECT_ROOT, game_words, word_list_text, word_table_text
from pst.questions import SCORES

EVALS_DIR = PROJECT_ROOT / "evals"
PARTS_FILE = EVALS_DIR / "prompt_parts_v0.json"

# A placeholder is "{" + lower-case letters and underscores + "}". The JSON
# examples in the templates, such as {"explanation": "..."}, do not match.
PLACEHOLDER = re.compile(r"\{([a-z_]+)\}")

# In a template file, the prompt ends where these notes begin.
NOTES_MARKER = "\n---\nTemplate notes"

SCORE_COLUMN_WIDTH = 5


def load_template(role: str) -> str:
    """The prompt template for "encoder", "decoder" or "evaluator", without its notes."""
    text = (EVALS_DIR / f"{role}_prompt_v0.txt").read_text(encoding="utf-8")
    body, marker, _notes = text.partition(NOTES_MARKER)
    if not marker:
        raise ValueError(f"{role} template: the '---' line before 'Template notes' is missing")
    return body.rstrip()


def load_parts() -> dict:
    """The kind wordings, the rule variants and the word limit."""
    return json.loads(PARTS_FILE.read_text(encoding="utf-8"))


def fill(template: str, values: dict[str, str]) -> str:
    """Put the values into the template in one pass.

    Inserted text is never scanned again, so a secret or a guess that contains
    braces stays as it is. A placeholder with no value raises.
    """
    def value_for(match: re.Match) -> str:
        name = match.group(1)
        if name not in values:
            raise ValueError(f"the prompt template has a placeholder with no value: {{{name}}}")
        return values[name]

    return PLACEHOLDER.sub(value_for, template)


def kind_text(wording_by_kind: dict[str, str], question: dict) -> str:
    """The wording for the question's kind; a list has its N replaced by the number of items."""
    text = wording_by_kind[question["kind"]]
    if question["kind"] == "list":
        text = text.replace("N", str(len(question["items"])), 1)
    return text


def rule_text(wording: dict[str, str], question: dict) -> str:
    """The rule's wording for this question: the same "default" for every kind, unless the file gives a kind its own.

    Since 2026-11-17 the file gives none: every question, the three strings included, runs under one set of rules.
    """
    return wording.get(question["kind"], wording["default"])


def anchors_text(question: dict) -> str:
    """One line per score that has examples, highest first: the score, padded, then the examples."""
    anchors = question["anchors"]
    return "\n".join(
        score.ljust(SCORE_COLUMN_WIDTH) + " | ".join(anchors[score])
        for score in SCORES
        if anchors.get(score)
    )


def _game_values(game: dict) -> dict[str, str]:
    return {
        "game_name": game.get("prompt_name", game["name"]),
        "word_count": str(len(game_words(game))),
        "word_list": word_list_text(game),
        "word_table": word_table_text(game),
    }


def encoder_prompt(game: dict, question: dict) -> str:
    parts = load_parts()
    values = _game_values(game)
    values.update(
        max_words=str(parts["max_words"]),
        meaning_rule=rule_text(parts["meaning_rule"], question),
        kind=kind_text(parts["encoder_kind"], question),
        phrase=question["secret"],
    )
    template = load_template("encoder")
    if game.get("word_units") == "vocabulary-entries":
        start = template.index("\n2. ")
        end = template.index("\n4. ", start)
        rules = (EVALS_DIR / "encoder_entry_rules_v1.txt").read_text(encoding="utf-8").strip()
        template = template[:start] + "\n" + rules + "\n" + template[end:]
    return fill(template, values)


def encoder_prompt_for_budget(game: dict, question: dict, word_cap: int, *, length_protocol: str = "count-target-range-v5") -> str:
    """Render a budget-specific writer prompt. The earlier encoder template remains replayable."""
    if type(word_cap) is not int or not 1 <= word_cap <= 1000:
        raise ValueError("The game word budget must be an integer between 1 and 1000")
    original = encoder_prompt(game, question)
    old_cap = load_parts()["max_words"]
    old_rule = f"4. At most {old_cap} words. Longer explanations are better: say as much as you can within the limit."
    if original.count(old_rule) != 1:
        raise ValueError("The archived encoder length rule is missing or ambiguous")
    if length_protocol == "cap-encouragement-v0":
        rule = old_rule.replace(f"At most {old_cap} words.", f"At most {word_cap} words.")
    elif length_protocol == "full-budget-aim-v1":
        template = (EVALS_DIR / "encoder_length_full_budget_v1.txt").read_text(encoding="utf-8").strip()
        rule = fill(template, {"max_words": str(word_cap)})
    elif length_protocol in ("aim-range-25-v2", "match-target-range-v3", "explanation-word-range-v4", "count-target-range-v5"):
        minimum = (3 * word_cap + 3) // 4
        filenames = {
            "aim-range-25-v2": "encoder_length_range_25_v2.txt",
            "match-target-range-v3": "encoder_length_match_target_v3.txt",
            "explanation-word-range-v4": "encoder_length_between_v4.txt",
            "count-target-range-v5": "encoder_length_count_target_v5.txt",
        }
        if length_protocol in ("explanation-word-range-v4","count-target-range-v5") and minimum == word_cap:
            unit = "word" if word_cap == 1 else "words"
            rule = f"4. Generate an explanation that uses exactly {word_cap} {unit}."
        else:
            template = (EVALS_DIR / filenames[length_protocol]).read_text(encoding="utf-8").strip()
            rule = fill(template, {"min_words": str(minimum), "max_words": str(word_cap)})
    else:
        raise ValueError(f"Unknown writer length protocol {length_protocol!r}")
    return original.replace(old_rule, rule)


def decoder_prompt(game: dict, question: dict, cleaned_explanation: str) -> str:
    parts = load_parts()
    values = _game_values(game)
    values.update(
        kind_hint=kind_text(parts["decoder_kind"], question),
        reading_rule=rule_text(parts["reading_rule"], question),
        explanation=cleaned_explanation,
    )
    template = load_template("decoder")
    if game.get("word_units") == "vocabulary-entries":
        template = template.replace("\nSo the explanation", "\nEach listed entry counts as one game word.\n\nSo the explanation", 1)
    return fill(template, values)


def evaluator_prompt(question: dict, guess: str) -> str:
    parts = load_parts()
    values = {
        "kind_note": kind_text(parts["evaluator_kind_note"], question),
        "secret": question["secret"],
        "anchors": anchors_text(question),
        "guess": guess,
    }
    return fill(load_template("evaluator"), values)
