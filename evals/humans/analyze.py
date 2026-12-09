#!/usr/bin/env python3
"""Compare people's saved answers with the recorded model readers, message by message.

    python3 -B evals/humans/analyze.py my-answers.json [more files ...]
    python3 -B evals/humans/analyze.py                    # every file in data/human/

Each file is what the website's "Save my answers" button downloads; one file is taken as one person.

What counts
  messages   only those of the fixed sample (site/play/data/challenge-*.json), which was drawn by seed without
             looking at any model's answer, one message per secret; a person's first answer to a message, never a
             later one, and never an answer given after the page had already shown that person the secret
             (the page records this as secret_seen_before)
  people     full credit if the harness's exact matcher accepts the guess (checked again here), or if the file
             carries a judged score of 3 (the page asks the judge only when the visitor brought a key).
             A guess that is right in other words and was never judged is "not graded": it is counted as no
             credit and reported, so the people's rate is a lower bound until those guesses are judged
  models     every recorded reading of the same message by a model from a developer other than the writer's;
             a refusal or a cut reply counts as a failure, as everywhere in this repository

The comparison is per message: the share of people with full credit against the share of model readings with
full credit, then the mean difference over messages with an interval from resampling messages.
This script grades nothing with a model and needs no key.
"""
from __future__ import annotations

import base64
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "harness"))
from pst.score import shortcut  # noqa: E402  (the same exact matcher the benchmark used)

LISTS = {"person-do-thing": "33 words", "thing-do-thing": "20 words", "bear-eat-fish-v1": "20 bear words",
         "gen-z-v2": "Gen-Z slang", "brain-fuck-v1": "5 words"}


def recorded() -> dict[str, dict]:
    out = {}
    for vocab in LISTS:
        for c in json.loads((ROOT / "site/data/recorded" / f"{vocab}.json").read_text(encoding="utf-8"))["clues"]:
            c["answer"] = json.loads(base64.b64decode(c["answer"]))
            out[c["id"]] = c
    return out


def sample_ids() -> list[str]:
    ids = []
    for name in ("challenge-quick.json", "challenge-standard.json"):
        for item in json.loads((ROOT / "site/play/data" / name).read_text(encoding="utf-8"))["items"]:
            if item["clue_id"] not in ids:
                ids.append(item["clue_id"])
    return ids


def lab(model: str) -> str:
    return model.split("/")[0]


def models_on(clue: dict) -> tuple[int, int]:
    """(full-credit readings, all readings) by models of a developer other than the writer's."""
    rows = [r for r in clue["readings"] if lab(r["reader"]) != lab(clue["writer"]["model"])]
    return sum(1 for r in rows if r["state"] == "answered" and r["grade"] == 3), len(rows)


def person(path: Path, clues: dict, sample: set[str]) -> dict[str, str]:
    """message id -> 'full', 'no', 'not graded' or 'secret known', for this person's first answer to each sample message."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("format") != "ust-human-answers-v1":
        raise SystemExit(f"{path}: not a file saved by the website (format {data.get('format')!r})")
    out: dict[str, str] = {}
    for a in sorted(data["answers"], key=lambda a: a.get("at", "")):
        mid = a.get("message")
        if mid not in sample or mid in out or mid not in clues:
            continue
        if a.get("secret_seen_before"):
            out[mid] = "secret known"
            continue
        ans = clues[mid]["answer"]
        score, _ = shortcut({"secret": ans["secret"], "anchors": {"3": ans.get("aliases") or []}}, a.get("guess") or "")
        if score == 3:
            out[mid] = "full"
        elif a.get("judged_score") is None:
            out[mid] = "not graded"
        else:
            out[mid] = "full" if a["judged_score"] == 3 else "no"
    return out


def interval(diffs: list[float], draws: int = 5000) -> tuple[float, float]:
    rng = random.Random(20261130)
    means = sorted(sum(rng.choice(diffs) for _ in diffs) / len(diffs) for _ in range(draws))
    return means[int(0.025 * draws)], means[int(0.975 * draws) - 1]


def main() -> int:
    paths = [Path(p) for p in sys.argv[1:]] or sorted((ROOT / "data" / "human").glob("*.json"))
    if not paths:
        print("No answer files yet. Play at the website, press \"Save my answers\", and pass the file to this script.")
        return 0
    clues, order = recorded(), sample_ids()
    people = [person(p, clues, set(order)) for p in paths]
    rows = []
    spoiled = sum(v == "secret known" for p in people for v in p.values())
    for mid in order:
        got = [p[mid] for p in people if mid in p and p[mid] != "secret known"]
        if not got:
            continue
        hit, n = models_on(clues[mid])
        rows.append({"id": mid, "list": LISTS[clues[mid]["vocabulary"]], "words": clues[mid]["counts"]["words"],
                     "full": got.count("full"), "ungraded": got.count("not graded"), "people": len(got), "m_hit": hit, "m_n": n})
    if not rows:
        print("None of these files answers a message of the fixed sample.")
        return 0
    print(f"{len(paths)} file(s), taken as {len(paths)} person(s); {len(rows)} of the {len(order)} sample messages answered"
          + (f"; {spoiled} answer(s) left out because the page had already shown the secret" if spoiled else "") + "\n")
    print(f"{'message':<26}{'word list':<15}{'words':>5}   {'people: full credit':<26}{'models from other developers'}")
    for r in rows:
        note = f" ({r['ungraded']} not graded)" if r["ungraded"] else ""
        print(f"{r['id']:<26}{r['list']:<15}{r['words']:>5}   {str(r['full']) + ' of ' + str(r['people']) + note:<26}"
              + (f"{r['m_hit']} of {r['m_n']}" if r["m_n"] else "no reading"))
    both = [r for r in rows if r["m_n"]]
    p_rate = [r["full"] / r["people"] for r in both]
    m_rate = [r["m_hit"] / r["m_n"] for r in both]
    diffs = [m - p for m, p in zip(m_rate, p_rate)]
    answers, full, ungraded = sum(r["people"] for r in rows), sum(r["full"] for r in rows), sum(r["ungraded"] for r in rows)
    print(f"\nPeople: full credit in {full} of {answers} answers" + (f"; {ungraded} answers were never judged and count as no credit here" if ungraded else ""))
    print(f"Mean over {len(both)} messages: people {sum(p_rate) / len(both):.0%}, models {sum(m_rate) / len(both):.0%}, "
          f"models minus people {100 * sum(diffs) / len(both):+.0f} points")
    if len(both) >= 8:
        lo, hi = interval(diffs)
        print(f"95% interval for that difference, resampling messages: {100 * lo:+.0f} to {100 * hi:+.0f} points")
    else:
        print("Fewer than 8 messages: no interval.")
    print("\nRead it with care: " + ("one person is an anecdote. " if len(paths) < 20 else "") +
          "The protocol in this folder's README asks for 20 people who have not seen the results, one timed guess per message.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
