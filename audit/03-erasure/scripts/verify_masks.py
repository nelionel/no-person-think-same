#!/usr/bin/env python3
"""Recompute every one of the 1,872 decoder inputs from the raw writer text and the recorded withheld word list.

Uses a verbatim copy of pst/clean.py clean() (standard library only). For each planned read:
  M1 clean(raw, vocabulary - withheld)['text'] == the clue text inside the stored prompt (byte-exact);
  M2 struck count == recorded 'crossed'; word count == recorded 'word_count';
  M3 the raw writer text hashes to the frozen raw_sha256, and the intact clean text to clean_sha256;
  M4 at 0% nothing is withheld; at 100% every vocabulary type occurring in the clue is withheld;
  M5 realised crossed share vs requested level (reports the largest gap).
--self-test flips one withheld word in a copy and requires M1 to fail.

Usage: python3 -B scripts/verify_masks.py --repo ~/UniversalSemanticTunneling [--self-test]
"""
import argparse, hashlib, json, re, sys
from pathlib import Path

STUDY = "results/short-encodings-followup-20261118"
VOCAB = ["person", "place", "thing", "do", "feel", "go", "have", "like", "make", "say", "see", "think", "use", "want",
         "big", "far", "fast", "good", "hard", "hot", "many", "real", "before", "more", "other", "in", "up", "same",
         "again", "and", "but", "yes", "no"]

# ---- verbatim logic of pst/clean.py clean() ----
MAX_WORDS = 1000
_JS_WHITESPACE = "\t\n\x0b\x0c\r                  　﻿"
_WHITESPACE_RUN = re.compile("[" + _JS_WHITESPACE + "]+")
_NOT_ALLOWED = re.compile(r"""[^a-z.,!?;:'"()\-]""")
_LETTER = re.compile(r"[a-z]")
_LETTERS_OR_MARKS = re.compile(r"[a-z]+|[^a-z]+")
_LETTER_OR_UNDERSCORE = re.compile(r"[a-z_]")


def clean(text, allowed_words):
    allowed = set(allowed_words)
    s = _WHITESPACE_RUN.sub(" ", text.lower()).strip(" ")
    out = []
    n_words = struck = dropped = cut = 0
    for chunk in s.split(" ") if s else []:
        if _NOT_ALLOWED.search(chunk):
            n_words += 1
            if n_words > MAX_WORDS:
                cut += 1
                continue
            struck += 1
            out.append("___")
            continue
        if not _LETTER.search(chunk):
            dropped += 1
            continue
        piece = ""
        for part in _LETTERS_OR_MARKS.findall(chunk):
            if not _LETTER.match(part):
                piece += part
                continue
            n_words += 1
            if n_words > MAX_WORDS:
                cut += 1
                continue
            if part in allowed:
                piece += part
            else:
                piece += "___"
                struck += 1
        if _LETTER_OR_UNDERSCORE.search(piece):
            out.append(piece)
    return {"text": " ".join(out), "words": n_words - cut, "struck": struck, "dropped": dropped, "cut": cut}


def sha(t):
    return hashlib.sha256(t.encode()).hexdigest()


def run(repo, plan, src, mutate=None):
    S = repo / STUDY
    fails = []
    worst = 0.0
    for j in plan:
        r = src[j["clue_id"]]
        withheld = list(j["withheld_words"])
        if mutate is not None and j is plan[mutate]:
            withheld = withheld[1:] if withheld else ["thing"]
        sent = (S / "prompts" / (j["prompt_sha256"] + ".txt")).read_text().rpartition("\nEXPLANATION: ")[2]
        c = clean(r["raw"], set(VOCAB) - set(withheld))
        e = []
        if c["text"] != sent: e.append("M1")
        if c["struck"] != j["crossed"] or c["words"] != j["word_count"]: e.append("M2")
        if sha(r["raw"]) != r["raw_sha256"] or sha(clean(r["raw"], VOCAB)["text"]) != r["clean_sha256"]: e.append("M3")
        present = {w for w in VOCAB if clean(r["raw"], set(VOCAB) - {w})["struck"] > 0}
        if j["percent"] == 0 and withheld: e.append("M4a")
        if j["percent"] == 100 and set(withheld) != present: e.append("M4b")
        if 0 < j["percent"] < 100:
            worst = max(worst, abs(100 * c["struck"] / c["words"] - j["percent"]))
        if e: fails.append((j["id"], e))
    return fails, worst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    repo = a.repo.expanduser()
    S = repo / STUDY
    plan = json.loads((S / "noise-jobs.json").read_bytes())
    src = {r["id"]: r for r in json.loads((S / "original-short-encodings.json").read_bytes())["records"]}
    fails, worst = run(repo, plan, src)
    print(f"planned inputs recomputed: {len(plan)}; failures: {len(fails)}; largest |realised - requested| crossed share at intermediate levels: {worst:.2f} points")
    for f in fails[:20]: print("FAIL", f)
    rc = 1 if fails else 0
    if a.self_test:
        idx = next(i for i, j in enumerate(plan) if 0 < j["percent"] < 100)
        f2, _ = run(repo, plan, src, mutate=idx)
        caught = any(x[0] == plan[idx]["id"] and "M1" in x[1] for x in f2)
        print("self-test (one withheld word dropped from", plan[idx]["id"], "):", "caught" if caught else "NOT caught")
        if not caught: rc = 1
    sys.exit(rc)


if __name__ == "__main__":
    main()
