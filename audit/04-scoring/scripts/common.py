"""Shared helpers for the 04-scoring audit. Standard library only.

Every script takes --repo PATH (the read-only research checkout). Nothing is
ever written inside the checkout. Python should be run with -B.
"""
import argparse
import gzip
import hashlib
import json
import string
import unicodedata
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent          # audit/04-scoring
WORK = OUT / "_work"
DATA = OUT / "data"

KIND_BY_LETTER = {"A": "word", "B": "word", "C": "word", "D": "statement", "E": "statement",
                  "F": "statement", "G": "list", "H": "string"}

LAB_OF_PREFIX = {"anthropic": "Anthropic", "openai": "OpenAI", "google": "Google",
                 "x-ai": "xAI", "moonshotai": "Moonshot"}


def lab(model):
    if not model:
        return None
    return LAB_OF_PREFIX.get(model.split("/")[0], model.split("/")[0])


def args_with_repo(description):
    p = argparse.ArgumentParser(description=description)
    p.add_argument("--repo", type=Path, required=True, help="path to ~/UniversalSemanticTunneling (read only)")
    return p


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def jsonlines(path):
    path = Path(path)
    if not path.exists():
        return
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def settled(path, key):
    """{key: newest row whose error is null}, as pst.verify.load_run builds it (file order, last wins)."""
    out = {}
    for row in jsonlines(path):
        if key in row and row.get("error") is None:
            out[row[key]] = row
    return out


# ---- copies of the harness's own rules (pst/score.py, pst/export.py, pst/verify.py, pst/run.py) ----
_ARTICLES = ("the ", "a ", "an ")


def _is_outer_mark(ch):
    return ch.isspace() or ch in string.punctuation or unicodedata.category(ch).startswith("P")


def normalise(text):
    """pst.score._normalise: lower case, single spaces, no outer punctuation, no leading article."""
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


def fail_reason_of(row):
    if "fail_reason" in row:
        return row["fail_reason"]
    wanted = {"encode": "explanation", "decode": "guess", "evaluate": "score"}.get(row.get("stage"))
    if wanted is None or row.get(wanted) is not None:
        return None
    if row.get("error") is not None and row.get("parse_error") is None:
        return "call_error"
    if not row.get("calls"):
        return None
    if row.get("finish_reason") in ("content_filter", "length"):
        return row["finish_reason"]
    return "unreadable"


REASON_WORDS = {"content_filter": "refused", "length": "out_of_tokens", "unreadable": "unreadable",
                "call_error": "call_error"}


def outcome_of(encoding, decoding, evaluation):
    if evaluation is None or evaluation.get("score") is None:
        return "not_played"
    reason = fail_reason_of(encoding) if encoding else None
    if reason:
        return "encoder_" + REASON_WORDS.get(reason, reason)
    if (decoding or {}).get("skipped"):
        return "encoder_empty"
    reason = fail_reason_of(decoding) if decoding else None
    if reason:
        return "decoder_" + REASON_WORDS.get(reason, reason)
    if (decoding or {}).get("guess") is None:
        return "decoder_unreadable"
    return "played"


def to_scale(score):
    import math
    score = min(3.0, max(0.0, score))
    return math.floor(score * 2 + 0.5) / 2


def grade_band(g):
    if g is None:
        return None
    g = float(g)
    if g == 0:
        return "0"
    if g <= 1.0:
        return "0.5-1"
    if g <= 2.0:
        return "1.5-2"
    if g == 2.5:
        return "2.5"
    return "3"


def load_games(work=WORK):
    """The cached release table written by build_games.py."""
    with gzip.open(work / "games.jsonl.gz", "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def load_questions(repo):
    """Questions as pst.questions.load_questions() builds them (table + rubric), plus E7 when present."""
    import re
    repo = Path(repo)
    rubric = {}
    for line in (repo / "questions" / "rubric_v0.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            rubric[r["id"]] = r
    qs = {}
    for line in (repo / "questions" / "proposed_v0.md").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not (line.startswith("|") and line.endswith("|")):
            continue
        cells = [c.strip() for c in line[1:-1].split("|")]
        if not re.fullmatch(r"[A-H]\d+", cells[0]):
            continue
        qid, family, cell = cells[0], cells[1], cells[2]
        secret = cell.replace("*(yours)*", "").strip().strip("`")
        q = {"id": qid, "family": family, "kind": KIND_BY_LETTER[qid[0]], "secret": secret}
        if qid[0] == "C":
            q["secret"], q["twin"] = secret.split(", not ")
        if qid[0] == "G":
            q["items"] = [i.strip() for i in secret.split(",")]
        q["anchors"] = rubric[qid]["anchors"]
        q["note"] = rubric[qid].get("note", "")
        qs[qid] = q
    add = repo / "questions" / "added_v1.jsonl"
    if add.exists():
        for line in add.read_text(encoding="utf-8").splitlines():
            if line.strip():
                q = json.loads(line)
                qs.setdefault(q["id"], q)
    return qs


SCORES = ["3", "2.5", "2", "1.5", "1", "0.5", "0"]


def anchors_text(anchors):
    return "\n".join(s.ljust(5) + " | ".join(anchors[s]) for s in SCORES if anchors.get(s))
