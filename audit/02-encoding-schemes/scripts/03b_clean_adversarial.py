#!/usr/bin/env python3 -B
"""Adversarial inputs through both versions of the game cleaner (working tree and committed HEAD).

Usage: python3 -B scripts/03b_clean_adversarial.py --repo ~/UniversalSemanticTunneling --work _work --out data
Writes data/clean_adversarial.csv: input, game, working-tree output, HEAD output, what survived.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cleaners import load_cleaners  # noqa: E402

CASES = [
    ("hyphen compound", "person-do-thing", "say-thing big-hot-place no-big"),
    ("hyphen with off-list part", "person-do-thing", "non-big thing anti-person"),
    ("apostrophe contraction", "person-do-thing", "don't thing's it's"),
    ("apostrophe joins two list words", "person-do-thing", "thing'good say'no"),
    ("digits", "person-do-thing", "2 thing2 3.5 1,000"),
    ("emoji", "person-do-thing", "thing \U0001F480 go \U0001F975"),
    ("straight quotes kept", "person-do-thing", "'yes!' \"go!\""),
    ("curly quotes strike the chunk", "person-do-thing", "“yes” ‘go’"),
    ("round brackets kept", "person-do-thing", "(thing) ((thing))"),
    ("square/curly brackets strike", "person-do-thing", "[thing] {thing} <thing>"),
    ("capitals lost", "person-do-thing", "THING Thing tHiNg"),
    ("Kelvin sign K lowercases to ASCII k", "person-do-thing", "liKe thinK maKe"),
    ("Cyrillic look-alike a", "person-do-thing", "аnd sаy"),
    ("fullwidth letters", "person-do-thing", "ＴＨＩＮＧ"),
    ("ligature fi", "person-do-thing", "ﬁve"),
    ("long s", "person-do-thing", "ſay"),
    ("zero-width space inside word", "person-do-thing", "thi​ng go"),
    ("no-break space is a separator", "person-do-thing", "thing go"),
    ("combining accent", "person-do-thing", "théing"),
    ("repeated marks attached (prompt allows <=3)", "person-do-thing", "thing!!!!!!!! go?????"),
    ("standalone mark runs dropped", "person-do-thing", "thing ... !!! go"),
    ("morse attached to a word", "person-do-thing", "thing.-.-.- go-.-."),
    ("line breaks and spacing", "person-do-thing", "big\n\nthing\t\tgo   up"),
    ("literal triple underscore", "person-do-thing", "___ thing ___"),
    ("struck words keep count and position", "person-do-thing", "one and one and one and one and one and one and one"),
    ("struck word keeps attached marks", "person-do-thing", "Rome! (Paris) 'Eiffel'"),
    ("thing-do-thing strikes PDT-only words", "thing-do-thing", "person place thing feel"),
    ("bear v1 list", "bear-eat-fish-v1", "bear eat fish thing"),
    ("five-word list", "brain-fuck-v1", "apple plus apple, can! brain-fuck thing"),
    ("gen-z entries kept", "gen-z-v2", "NPC (67)! Skill-issue, \U0001F975. \U0001F480? Run-it-back"),
    ("gen-z unlimited trailing marks", "gen-z-v2", "67!!!!!!!!!! og...... npc?!?!?!"),
    ("gen-z leading hyphen strikes", "gen-z-v2", "-67 67- skill-issue-skill"),
    ("gen-z emoji with variation selector", "gen-z-v2", "\U0001F480️ \U0001F975️"),
    ("gen-z digits other than 67", "gen-z-v2", "6 7 68 676 67 67"),
    ("gen-z partial entries", "gen-z-v2", "skill issue run it back plot twist"),
    ("gen-z apostrophe inside entry", "gen-z-v2", "npc's og's"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cl = load_cleaners(a.repo, a.work)
    rows = []
    for name, game, text in CASES:
        w = cl["working"](text, game)
        try:
            h = cl["head"](text, game)
        except Exception as e:  # noqa: BLE001
            h = {"text": f"ERROR {e}"}
        rows.append({"case": name, "game": game, "input": text, "working_tree_output": w["text"],
                     "working_words": w.get("words"), "working_struck": w.get("struck"), "working_dropped": w.get("dropped"),
                     "head_output": h["text"], "differs": w["text"] != h["text"]})
    with open(Path(a.out) / "clean_adversarial.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)
    for r in rows:
        print(f"{r['case'][:42]:42} | {r['input'][:40]!r:44} -> {r['working_tree_output'][:50]!r}" + ("" if not r["differs"] else f"   [HEAD: {r['head_output'][:40]!r}]"))


if __name__ == "__main__":
    main()
