#!/usr/bin/env python3
"""Recompute preprint claims C5 and C6 from data/short_games.jsonl alone (no checkout needed).

C5 (as printed): "Carbon received one ten-word Fable clue for each of 19 targets in four vocabularies.
Full-credit counts were 12/19 for ordinary words, 5/19 for Gen-Z, 4/19 for bear words and 2/19 for the
five-word vocabulary. Fable used max effort in the ordinary condition and xhigh in the other three."

C6 (as printed): five readers from five labs; empathy 5/5 from 25 words; precision 3/5 (two said boomerang)
on a ten-word clue; survivorship bias 3/5 on the ten-word clue, Kimi "kindness", Grok "Good Samaritan".

Usage:
    python3 -B audit/06-short-encodings/scripts/check_short.py [--data audit/06-short-encodings/data/short_games.jsonl]
    python3 -B audit/06-short-encodings/scripts/check_short.py --selftest   # runs the checks on deliberately broken copies
Exit status 0 when every printed number is reproduced, 1 otherwise. Standard library only.
"""
import argparse
import collections
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.normpath(os.path.join(HERE, "..", "data", "short_games.jsonl"))
VOCABS = {"person-do-thing": 12, "gen-z-v2": 5, "bear-eat-fish-v1": 4, "brain-fuck-v1": 2}
EFFORT = {"person-do-thing": "max", "gen-z-v2": "xhigh", "bear-eat-fish-v1": "xhigh", "brain-fuck-v1": "xhigh"}


def c5(rows):
    """The ten-word comparison: cohort ten-word-sweep, plus the six Gen-Z near-twin clues at 10 entries."""
    out, ok = {}, True
    ten = [r for r in rows if r["requested_length"] == 10 and r["clue_cohort"] in ("ten-word-sweep", "near-twins-gen-z")]
    for v, printed in VOCABS.items():
        carbon = [r for r in ten if r["vocabulary"] == v and r["reader_slot"] == "carbon"]
        targets = {r["target_id"] for r in carbon}
        clues_per_target = collections.Counter(r["target_id"] for r in carbon)
        full = sorted(r["target_id"] for r in carbon if r["grade"] == 3.0)
        efforts = collections.Counter(r["writer_effort"] for r in carbon)
        words = collections.Counter(r["actual_game_words_recorded"] for r in carbon)
        res = {"targets": len(targets), "reads": len(carbon), "full": len(full), "full_targets": full,
               "writer_efforts": dict(efforts), "game_words": dict(words),
               "one_clue_per_target": all(n == 1 for n in clues_per_target.values())}
        res["matches_print"] = (len(targets) == 19 and len(carbon) == 19 and len(full) == printed
                                and set(efforts) == {EFFORT[v]} and res["one_clue_per_target"])
        ok &= res["matches_print"]
        out[v] = res
    return ok, out


def c6(rows):
    want = {
        ("C4", 25): {"carbon": ("empathy", 3.0), "astra": ("empathy", 3.0), "fable": ("empathy", 3.0),
                     "kimi": ("empathy", 3.0), "grok": ("empathy", 3.0)},
        ("C3", 10): {"carbon": ("precision", 3.0), "astra": ("precision", 3.0), "fable": ("precision", 3.0),
                     "kimi": ("boomerang", 0.0), "grok": ("boomerang", 0.0)},
        ("A6", 10): {"carbon": ("survivorship bias", 3.0), "astra": ("survivorship bias", 3.0),
                     "fable": ("survivorship bias", 3.0), "kimi": ("kindness", 0.0), "grok": ("Good Samaritan", 0.0)},
    }
    out, ok = {}, True
    for (q, L), exp in want.items():
        rr = [r for r in rows if r["vocabulary"] == "person-do-thing" and r["target_id"] == q
              and r["requested_length"] == L and r["reader_slot"] in exp]
        # the five-reader clue is the one Kimi and Grok read
        clue = {r["clue_sha256"] for r in rr if r["reader_slot"] in ("kimi", "grok")}
        rr = [r for r in rr if r["clue_sha256"] in clue]
        got = {r["reader_slot"]: (r["guess"], r["grade"]) for r in rr}
        prompts = {r["decoder_prompt_sha256"] for r in rr}
        devs = {r["reader_model"].split("/")[0] for r in rr}
        full = sum(1 for r in rr if r["grade"] == 3.0)
        cross_full = sum(1 for r in rr if r["grade"] == 3.0 and r["relation"] == "cross-developer")
        res = {"reads": len(rr), "clues": len(clue), "full": full, "full_cross_developer": cross_full,
               "cross_developer_reads": sum(1 for r in rr if r["relation"] == "cross-developer"),
               "self_reads": sum(1 for r in rr if r["relation"] == "self"),
               "distinct_prompts": len(prompts), "developers": sorted(devs),
               "game_words": sorted({r["actual_game_words_recorded"] for r in rr}),
               "guesses": got}
        res["matches_print"] = (len(rr) == 5 and len(clue) == 1 and len(devs) == 5 and len(prompts) == 1
                                and all(got.get(k) == v for k, v in exp.items()))
        ok &= res["matches_print"]
        out[f"{q}@{L}"] = res
    return ok, out


def run(rows, quiet=False):
    ok5, r5 = c5(rows)
    ok6, r6 = c6(rows)
    if not quiet:
        print("C5 (ten-word comparison, Carbon reader):")
        for v, r in r5.items():
            print(f"  {v:<17} {r['full']}/{r['targets']} full credit; writer effort {r['writer_efforts']}; "
                  f"game words {r['game_words']}; one clue per target {r['one_clue_per_target']} -> "
                  f"{'REPRODUCED' if r['matches_print'] else 'NOT REPRODUCED'}")
        print("C6 (five readers on shared clues):")
        for k, r in r6.items():
            print(f"  {k:<7} {r['full']}/{r['reads']} full ({r['full_cross_developer']}/{r['cross_developer_reads']} cross-developer, "
                  f"{r['self_reads']} self-read); one prompt: {r['distinct_prompts'] == 1}; developers {r['developers']}; "
                  f"words {r['game_words']} -> {'REPRODUCED' if r['matches_print'] else 'NOT REPRODUCED'}")
            print("          " + "; ".join(f"{s}: {g!r} ({sc:g})" for s, (g, sc) in sorted(r["guesses"].items())))
    return ok5 and ok6, r5, r6


def selftest(rows):
    """Each mutation must make the check fail; otherwise the check could not fail."""
    muts = []
    m = copy.deepcopy(rows)  # flip one Gen-Z ten-word Carbon grade
    for r in m:
        if r["vocabulary"] == "gen-z-v2" and r["requested_length"] == 10 and r["reader_slot"] == "carbon" and r["grade"] == 3.0:
            r["grade"] = 2.5
            break
    muts.append(("one Gen-Z ten-word Carbon grade 3 -> 2.5", m))
    m = copy.deepcopy(rows)  # duplicate a five-word ten-word Carbon read (second clue for a target)
    dup = next(r for r in m if r["vocabulary"] == "brain-fuck-v1" and r["requested_length"] == 10 and r["reader_slot"] == "carbon")
    m.append(dict(dup, clue_sha256="x" * 64))
    muts.append(("an extra five-word ten-word Carbon read", m))
    m = copy.deepcopy(rows)  # change Grok's survivorship guess
    for r in m:
        if r["target_id"] == "A6" and r["requested_length"] == 10 and r["reader_slot"] == "grok":
            r["guess"] = "survivorship bias"
            r["grade"] = 3.0
    muts.append(("Grok survivorship guess replaced by the target", m))
    m = copy.deepcopy(rows)  # change one writer effort in the bear ten-word arm
    for r in m:
        if r["vocabulary"] == "bear-eat-fish-v1" and r["requested_length"] == 10 and r["reader_slot"] == "carbon":
            r["writer_effort"] = "max"
            break
    muts.append(("one bear ten-word writer effort xhigh -> max", m))
    m = [r for r in rows if not (r["target_id"] == "C4" and r["requested_length"] == 25 and r["reader_slot"] == "kimi")]
    muts.append(("Kimi's empathy read removed", m))
    allfail = True
    for name, mrows in muts:
        ok, _, _ = run(mrows, quiet=True)
        print(f"  broken input [{name}]: check {'PASSED (BAD: check cannot detect this)' if ok else 'FAILED as it should'}")
        allfail &= not ok
    return allfail


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=DEFAULT)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(a.data, encoding="utf-8")]
    ok, _, _ = run(rows)
    print("ALL PRINTED NUMBERS REPRODUCED" if ok else "SOME PRINTED NUMBERS NOT REPRODUCED")
    if a.selftest:
        print("Self-test on deliberately broken copies:")
        ok &= selftest(rows)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
