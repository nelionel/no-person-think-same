"""The questions: the table in questions/proposed_v0.md, joined with the
example guesses in questions/rubric_v0.jsonl.
"""
import json
import re

from pst.games import PROJECT_ROOT

QUESTIONS_FILE = PROJECT_ROOT / "questions" / "proposed_v0.md"
RUBRIC_FILE = PROJECT_ROOT / "questions" / "rubric_v0.jsonl"
ADDITIONS_FILE = PROJECT_ROOT / "questions" / "added_v1.jsonl"

KIND_BY_LETTER = {
    "A": "word", "B": "word", "C": "word",
    "D": "statement", "E": "statement", "F": "statement",
    "G": "list",
    "H": "string",
}

# The scores an example guess may be filed under, highest first.
SCORES = ["3", "2.5", "2", "1.5", "1", "0.5", "0"]

# The rubric's worked example. It is not a question.
WORKED_EXAMPLE_ID = "W0"

QUESTION_ID = re.compile(r"[A-H]\d+")


def _table_rows(text: str) -> list[list[str]]:
    """The cells of every table row whose first cell is a question id."""
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if not (line.startswith("|") and line.endswith("|")):
            continue
        cells = [cell.strip() for cell in line[1:-1].split("|")]
        if not QUESTION_ID.fullmatch(cells[0]):
            continue
        if len(cells) != 4:
            raise ValueError(f"question {cells[0]}: expected 4 table cells, found {len(cells)}")
        rows.append(cells)
    return rows


def _load_rubric() -> dict[str, dict]:
    rubric = {}
    for line in RUBRIC_FILE.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        if record["id"] in rubric:
            raise ValueError(f"rubric: {record['id']} appears twice")
        rubric[record["id"]] = record
    return rubric


def load_questions(*, include_additions: bool = False) -> list[dict]:
    """The original table in order, with newer registered targets when requested."""
    rubric = _load_rubric()
    questions = []
    seen = set()
    for qid, family, cell, _what_counts_as_right in _table_rows(QUESTIONS_FILE.read_text(encoding="utf-8")):
        if qid in seen:
            raise ValueError(f"question {qid} appears twice in the table")
        seen.add(qid)

        letter = qid[0]
        secret = cell.replace("*(yours)*", "").strip().strip("`")
        question = {"id": qid, "family": family, "kind": KIND_BY_LETTER[letter], "secret": secret}

        if letter == "C":
            # The cell reads "target, not twin": the target is the secret.
            parts = secret.split(", not ")
            if len(parts) != 2:
                raise ValueError(f"question {qid}: expected 'target, not twin', found {secret!r}")
            question["secret"], question["twin"] = parts
        if letter == "G":
            question["items"] = [item.strip() for item in secret.split(",")]

        if qid not in rubric:
            raise ValueError(f"question {qid} has no record in {RUBRIC_FILE.name}")
        record = rubric[qid]
        if record["secret"].rstrip(".") != question["secret"].rstrip("."):
            raise ValueError(
                f"question {qid}: the table says {question['secret']!r}, the rubric says {record['secret']!r}"
            )
        unknown = [score for score in record["anchors"] if score not in SCORES]
        if unknown:
            raise ValueError(f"question {qid}: the rubric has examples under unknown scores {unknown}")
        question["anchors"] = record["anchors"]
        question["note"] = record.get("note", "")
        questions.append(question)

    extra = set(rubric) - seen - {WORKED_EXAMPLE_ID}
    if extra:
        raise ValueError(f"rubric records with no question in the table: {sorted(extra)}")
    if include_additions:
        for line in ADDITIONS_FILE.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            question = json.loads(line)
            qid = question["id"]
            if not QUESTION_ID.fullmatch(qid) or qid in seen:
                raise ValueError(f"invalid or duplicate additional target {qid!r}")
            if question["kind"] != KIND_BY_LETTER[qid[0]] or set(question["anchors"]) - set(SCORES):
                raise ValueError(f"invalid type or score anchors for {qid}")
            questions.append(question)
            seen.add(qid)
    return questions
