#!/usr/bin/env python3
"""Recompute the narrow-channel numbers: 33 words against 20 (calibration run), ten-word messages in four
vocabularies, short statements, the five-reader cases, and whether any guess fits another target (in the two
tests the README reports, and across every graded guess of the release).

Standard library only (it imports the harness's own exact matcher from harness/pst). Exit code 1 on mismatch.

    python3 -B evals/narrow-channel/check.py
    python3 -B evals/narrow-channel/check.py --print
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "harness"))
from pst.questions import load_questions  # noqa: E402
from pst.score import shortcut  # noqa: E402

VOCABS = ("person-do-thing", "gen-z-v2", "bear-eat-fish-v1", "brain-fuck-v1")


def compute(games=None, short=None) -> dict:
    if games is None:
        with (ROOT / "data/benchmark/games.csv").open(encoding="utf-8", newline="") as f:
            games = list(csv.DictReader(f))
    if short is None:
        short = [json.loads(line) for line in (ROOT / "data/studies/vocabulary-and-length/readings.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    out = {}
    full = lambda g: g["outcome"] == "played" and float(g["score"]) == 3.0  # noqa: E731

    # (1) calibration run: the same 12 targets in the 33-word list and its 20-word subset
    cal = [g for g in games if g["source_run"] == "calibration-20261117"]
    out["calibration.targets"] = sorted({g["question_id"] for g in cal})
    out["calibration.writers"] = len({g["encoder_model"] for g in cal})
    for v in ("person-do-thing", "thing-do-thing", "bear-eat-fish"):
        x = [g for g in cal if g["vocabulary"] == v]
        xc = [g for g in x if g["relation"] == "cross_developer"]
        out[f"calibration.{v}"] = {"full_credit": sum(map(full, x)), "assigned": len(x), "graded": sum(g["outcome"] == "played" for g in x),
                                   "cross_developer_full_credit": sum(map(full, xc)), "cross_developer_assigned": len(xc)}
    per = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for g in cal:
        per[g["question_id"]][g["vocabulary"]][1] += 1
        per[g["question_id"]][g["vocabulary"]][0] += full(g)
    d = [per[q]["person-do-thing"][0] / per[q]["person-do-thing"][1] - per[q]["thing-do-thing"][0] / per[q]["thing-do-thing"][1] for q in sorted(per)]
    out["calibration.difference_points_mean_over_targets"] = round(100 * sum(d) / len(d), 2)
    out["calibration.targets_where_33_words_did_better"] = [sum(x > 0 for x in d), sum(x == 0 for x in d), sum(x < 0 for x in d)]

    # (2) ten-word messages: one per target and vocabulary
    ten = [r for r in short if r["word_budget"] == 10]
    first = [r for r in ten if not r["reading_added_later"]]
    # the four classes of target the ten-word design reports: named ideas (family A), near-twin words (family C),
    # statements and strings
    cls = lambda r: {"A": "named-idea", "C": "near-twin"}.get(r["family"]) or r["kind"]  # noqa: E731
    for v in VOCABS:
        for reader, tag in (("google/gemini-4-carbon", "carbon"), ("openai/gpt-6.2-astra", "astra"), ("anthropic/claude-fable-5.2", "writer_own_model")):
            x = [r for r in first if r["vocabulary"] == v and r["decoder_model"] == reader]
            if x:
                out[f"ten_word.{v}.{tag}"] = [sum(r["full_credit"] for r in x), len(x)]
        x = [r for r in first if r["vocabulary"] == v and r["decoder_model"] == "google/gemini-4-carbon"]
        out[f"ten_word.{v}.carbon.by_class"] = {c: [sum(r["full_credit"] for r in x if cls(r) == c), sum(cls(r) == c for r in x)]
                                                for c in ("named-idea", "near-twin", "statement", "string")}
        out[f"ten_word.{v}.every_message_has_exactly_ten_words"] = all(r["clue_words"] == 10 for r in x)
    hard = [r for r in ten if r["kind"] in ("statement", "string")]
    out["ten_word.statements_and_strings.any_reader"] = {"full_credit": sum(r["full_credit"] for r in hard), "readings": len(hard),
                                                         "messages": len({(r["vocabulary"], r["clue_id"]) for r in hard}),
                                                         "highest_grade": max(r["score"] for r in hard if r["score"] is not None)}
    out["ten_word.encoder_efforts"] = {v: sorted({r["encoder_effort"] for r in first if r["vocabulary"] == v}) for v in VOCABS}

    # (3) statements in 25 words or fewer, read by another developer's model
    for v in VOCABS:
        x = [r for r in short if r["vocabulary"] == v and r["kind"] == "statement" and r["word_budget"] <= 25 and r["relation"] == "cross_developer"]
        out[f"short_statements.{v}.cross_developer"] = [sum(r["full_credit"] for r in x), len(x)]

    # (3b) statements read in full by another developer's model, by word list and by how many words the message has
    bins = ((1, 15, "up to 15"), (16, 40, "16-40"), (41, 100, "41-100"), (101, 250, "101-250"), (251, 500, "251-500"), (501, 10 ** 6, "over 500"))
    st = [r for r in short if r["kind"] == "statement" and r["relation"] == "cross_developer"]
    for v in VOCABS:
        out[f"statements_by_length.{v}"] = {label: [sum(r["full_credit"] for r in st if r["vocabulary"] == v and lo <= r["clue_words"] <= hi),
                                                    sum(1 for r in st if r["vocabulary"] == v and lo <= r["clue_words"] <= hi)] for lo, hi, label in bins}
    out["statements_by_length.targets_and_readers"] = [sorted({r["question_id"] for r in st}), sorted({r["decoder_model"] for r in st})]

    # (4) the three messages given to five readers
    later = {(r["vocabulary"], r["clue_id"]) for r in short if r["reading_added_later"] and r["decoder_model"] in ("x-ai/grok-4.7", "moonshotai/kimi-k3.1-pro")}
    for key in sorted(later):
        x = [r for r in short if (r["vocabulary"], r["clue_id"]) == key]
        best = {}
        for r in x:  # one reading per reader model: the first recorded
            best.setdefault(r["decoder_model"], r)
        out[f"five_readers.{key[1]}"] = {m.split("/")[1]: [r["guess"], r["score"]] for m, r in sorted(best.items())}

    # (5) does any guess match a target other than its own?
    questions = {q["id"]: q for q in load_questions(include_additions=True)}
    calw = [g for g in cal if g["vocabulary"] == "person-do-thing" and g["relation"] == "cross_developer" and g["kind"] == "word" and g["outcome"] == "played"]
    ids = sorted({g["question_id"] for g in calw})
    out["cross_target.calibration"] = {"readings": len(calw),
                                       "match_own_target": sum(shortcut(questions[g["question_id"]], g["guess"])[0] == 3.0 for g in calw),
                                       "match_another_target": sum(any(shortcut(questions[o], g["guess"])[0] == 3.0 for o in ids if o != g["question_id"]) for g in calw)}
    sm = [r for r in short if r["guess"]]
    used = sorted({r["question_id"] for r in sm})
    out["cross_target.vocabulary_and_length"] = {"readings_with_a_guess": len(sm),
                                                 "match_another_target": sum(any(shortcut(questions[o], r["guess"])[0] == 3.0 for o in used if o != r["question_id"]) for r in sm)}
    # (6) the same test over every graded guess of the release, against the benchmark's other 44 targets
    played = [g for g in games if g["outcome"] == "played"]
    ids = sorted({g["question_id"] for g in games})
    pairs = {}
    hits = []
    for g in played:
        other = [o for o in ids if o != g["question_id"] and shortcut(questions[o], g["guess"])[0] == 3.0]
        if other:
            hits.append(g)
            for o in other:
                pairs[f"{g['question_id']} guessed as {o}"] = pairs.get(f"{g['question_id']} guessed as {o}", 0) + 1
    out["cross_target.release_wide"] = {"graded_readings": len(played), "match_another_target": len(hits),
                                        "of_which_in_the_keyed_bear_list": sum(g["vocabulary"] == "bear-eat-fish" for g in hits),
                                        "of_which_graded_3": sum(float(g["score"]) == 3.0 for g in hits),
                                        "by_target": dict(sorted(pairs.items(), key=lambda kv: (-kv[1], kv[0])))}
    return out


def main() -> int:
    got = compute()
    if "--print" in sys.argv:
        print(json.dumps(got, indent=1, ensure_ascii=False))
        return 0
    path = HERE / "expected.json"
    if "--write-expected" in sys.argv:
        path.write_text(json.dumps(got, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print("wrote", path)
        return 0
    expected = json.loads(path.read_text(encoding="utf-8"))
    bad = [k for k in expected if got.get(k) != expected[k]] + [k for k in got if k not in expected]
    for k in bad:
        print(f"MISMATCH {k}: expected {expected.get(k)}, got {got.get(k)}")
    print(f"narrow-channel: {len(expected) - len([k for k in bad if k in expected])} of {len(expected)} numbers reproduce")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
