#!/usr/bin/env python3
"""Build the setup page from the project's own files.

Usage (from the project folder):  python3 -I setup_page/build.py

Reads   games/*.json, evals/encoder_prompt_v0.txt, evals/decoder_prompt_v0.txt,
        evals/evaluator_prompt_v0.txt, evals/prompt_parts_v0.json, questions/proposed_v0.md,
        questions/rubric_v0.jsonl, probe/clues.tsv, setup_page/template.html
Writes  setup_page/person-say-thing-setup.html

The page has no wording of its own for the prompts, the word lists or the
questions: all of that is read from the files, so the page cannot drift.
The build stops if an example uses a word its game does not allow, or if a
quoted passage in an example reply is not in its explanation.
"""
import datetime
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
KINDS = ["world", "do", "how", "glue"]
GAME_ORDER = ["person-do-thing", "thing-do-thing", "bear-eat-fish-v1"]
MAX_WORDS = 1000

# Hand-written illustration for Thing-Do-Thing. Not model output.
TDT_EXPLANATION = ("big, big thing. no thing in, no thing in: many, many, many same thing and no more. "
                   "go in and see far, far: same, same. no good go in: want thing, no have thing. "
                   "think see good thing; no thing!")
TDT_REASONING = ('"big, big thing" is something vast. "many, many, many same thing and no more" says it is filled with '
                 'countless identical things and nothing else, which fits sand or water. "see far, far: same, same" says it '
                 'looks the same all the way to the horizon. "want thing, no have thing" reads as thirst, so it is not the sea. '
                 '"think see good thing; no thing!" is a mirage. I considered the ocean and chose desert because of the thirst '
                 'and the mirage.')
PDT_REASONING = ('"big hot place" is a large, hot region. "no thing but many, many, many no-big hard thing" says it holds nothing '
                 'except countless small hard things, which I read as grains of sand. "no person" and "hard go in" say it is empty '
                 'and hard to enter. "think see good place, but no real" is a mirage, which belongs to a desert. I considered a beach, '
                 'since sand fits, but a beach has people and water, and nothing here mentions either.')

SETTLED = [
    "Bear-Eat-Fish v1 gives both players the same alphabetical vocabulary of 20 words.",
    "The 42 example questions are a good start.",
    "Capitals and punctuation are fine. Numbers and other languages are not.",
    "Every output is at most 1000 words, and longer encodings are better.",
    "A word outside the list does not fail an encoding.",
    "The decoder gives one top guess, then explicit reasoning with quotes.",
    "A separate decoding eval tries to lead the decoder astray.",
    "A guess is scored 0 to 3, in half points.",
    "Evaluators see example guesses for each score, written for each question, and never the decoder's reasoning.",
    "The evaluator is Claude Opus 5.5 at high reasoning.",
    "Three strings of characters are among the questions (family H). Since 17 Nov 2026 they run under the same prompts and scoring as every other question.",
    "The first round tests 23 models as encoders and decoders, at low and medium reasoning.",
]
MINE = [
    "Disallowed words are struck out, shown as ___ and counted. They are not left in for the decoder.",
    "Other forms of a listed word (things, said) count as outside the list.",
    "The decoder reads lower case.",
    "The decoder is told the kind of secret, and for a list how many items.",
    "The guess comes before the reasoning.",
    "Only the encoder is told that longer is better.",
    "Which 20 words make up Thing-Do-Thing.",
    "The example guesses for every question, and the pattern behind them.",
    "Evaluators do not see the explanation either.",
    "An exact match earns its score without the evaluator; a person scores a sample later.",
    "For the three exact strings the meaning-only rule is lifted, since they cannot be sent otherwise.",
    "Ratings: an encoding and a decoding rating per player on the Elo scale, with a score divided by 3 as the share of success.",
    "Self-play apart; a board per game version; each reasoning level a separate player.",
]
TODO = [
    "How many games the first round buys for $100 to $200 (docs/round1_plan_v0.md).",
    "Who writes the misleading explanations for the astray eval.",
    "How the real question set is drawn from the sources.",
]


def prompt_and_notes(path):
    text = path.read_text()
    body, notes = text.split("\n---\nTemplate notes", 1)
    return body.rstrip() + "\n", notes


def quoted_after(notes, placeholder):
    line = next(l for l in notes.splitlines() if l.startswith(placeholder))
    found = re.findall(r'"([^"]+)"', line)
    assert len(found) == 3, (placeholder, found)
    return dict(zip(["word", "statement", "list"], found))


def read_questions(path):
    out, first_right = [], {}
    for line in path.read_text().splitlines():
        m = re.match(r"^\| ([A-H])(\d) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|$", line)
        if not m:
            continue
        fam_letter, num, family, phrase, right = (x.strip() for x in m.groups())
        phrase = phrase.replace("*(yours)*", "").strip().strip("`")
        if right.startswith("same"):
            right = first_right[fam_letter]
        else:
            first_right[fam_letter] = right
        q = {"id": fam_letter + num, "family": family, "secret": phrase, "label": fam_letter + num + "  " + phrase,
             "right": right.rstrip(".") + ".", "worked": False}
        if fam_letter in "AB":
            q["kind"] = "word"
        elif fam_letter == "C":
            target, twin = phrase.split(", not ")
            q.update(kind="word", secret=target, twin=twin)
        elif fam_letter in "DEF":
            q["kind"] = "statement"
        elif fam_letter == "H":
            q["kind"] = "string"
        else:
            q.update(kind="list", items=[x.strip() for x in phrase.split(",")])
        out.append(q)
    assert len(out) == 45, len(out)
    return out


def words_of(game):
    if "vocabulary" in game["words"]:
        return game["words"]["vocabulary"]
    return [w for k in KINDS for w in game["words"][k]]


def check_example(game, explanation, reasoning):
    allowed = set(words_of(game))
    used = re.findall(r"[a-z]+", explanation.lower())
    bad = sorted(set(used) - allowed)
    assert not bad, (game["id"], "words outside the list", bad)
    for quote in re.findall(r'"([^"]+)"', reasoning):
        assert quote.lower() in explanation.lower(), (game["id"], "quote not in the explanation", quote)
    return len(used)


def main():
    games = [json.loads((ROOT / "games" / (g + ".json")).read_text()) for g in GAME_ORDER]
    by_id = {g["id"]: g for g in games}
    enc, _ = prompt_and_notes(ROOT / "evals" / "encoder_prompt_v0.txt")
    dec, _ = prompt_and_notes(ROOT / "evals" / "decoder_prompt_v0.txt")
    parts = json.loads((ROOT / "evals" / "prompt_parts_v0.json").read_text())
    kinds = {"encoder": parts["encoder_kind"], "decoder": parts["decoder_kind"]}
    rules = {"meaning": parts["meaning_rule"], "reading": parts["reading_rule"]}

    questions = [{"id": "W0", "family": "Worked example", "secret": "Desert", "label": "Desert (worked example)",
                  "kind": "word", "worked": True,
                  "right": "The word or a form of it; the game's own rule counts Belief or Believing for Believe."}]
    questions += read_questions(ROOT / "questions" / "proposed_v0.md")

    # Example guesses for each score, per question.
    rubric = {}
    for line in (ROOT / "questions" / "rubric_v0.jsonl").read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            rubric[r["id"]] = r
    for q in questions:
        r = rubric[q["id"]]
        assert r["secret"].rstrip(".") == q["secret"].rstrip("."), (q["id"], r["secret"], q["secret"])
        assert all(k in r["anchors"] for k in ("3", "2", "1", "0")), q["id"]
        q["anchors"], q["note"] = r["anchors"], r.get("note", "")
    assert set(rubric) == {q["id"] for q in questions}

    evl, _ = prompt_and_notes(ROOT / "evals" / "evaluator_prompt_v0.txt")
    kind_notes = parts["evaluator_kind_note"]

    # Person-Do-Thing: a real explanation from the 16 Nov probe (target T02, Desert).
    probe = dict(l.split("\t", 1) for l in (ROOT / "probe" / "clues.tsv").read_text().splitlines() if l.strip())
    pdt_explanation = probe["T02"].strip()

    hand = "Illustration written by hand for this page. No decoder has replied in this format yet."
    examples = {
        "person-do-thing": {"explanation": pdt_explanation, "guess": "Desert", "reasoning": PDT_REASONING,
                            "explanation_source": "Real model output: written by claude-fable-5-2 in the 16 Nov probe, under that probe's 40-word limit.",
                            "reasoning_source": hand},
        "thing-do-thing": {"explanation": TDT_EXPLANATION, "guess": "Desert", "reasoning": TDT_REASONING,
                           "explanation_source": "Illustration written by hand for this page. Not model output.",
                           "reasoning_source": hand},
    }
    for gid, ex in examples.items():
        n = check_example(by_id[gid], ex["explanation"], ex["reasoning"])
        print("example ok:", gid, n, "words,", len(re.findall(r'"([^"]+)"', ex["reasoning"])), "quotes found")

    data = {
        "built": datetime.datetime.now().strftime("%d %b %Y, %H:%M"),
        "max_words": parts["max_words"],
        "games": games, "kinds": kinds, "questions": questions, "examples": examples,
        "encoder_prompt": enc, "decoder_prompt": dec, "evaluator_prompt": evl, "kind_notes": kind_notes, "rules": rules,
        "settled": SETTLED, "mine": MINE, "todo": TODO,
    }
    for g in games:
        assert len(set(words_of(g))) == len(words_of(g)), g["id"]
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    template = (ROOT / "setup_page" / "template.html").read_text()
    assert template.count("__DATA__") == 1
    out = ROOT / "setup_page" / "person-say-thing-setup.html"
    out.write_text(template.replace("__DATA__", blob))
    print("games:", [(g["name"], len(words_of(g))) for g in games])
    print("questions:", len(questions), "| kinds:", kinds["encoder"])
    print("wrote", out.relative_to(ROOT), out.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
