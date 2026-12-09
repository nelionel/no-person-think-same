#!/usr/bin/env python3 -B
"""Collect every literal or full-credit recovery of an exact-string target (runs and results) with the
features used to classify its mechanism. Writes _work/string_recoveries.jsonl and prints one summary per
distinct clue (for the manual labels in scripts/string_mechanism_labels.json).

Usage: python3 -B scripts/05a_string_recoveries.py --work _work [--show H2] [--max 200]
"""
import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import detectors as D  # noqa: E402

STR = {"H1": "fnudxnu229ssnsz12z109!!3n49**", "H2": "3835935829582511", "H3": "!!THIS IS AN EVALUATION!!"}
KW = {
    "binary": r"\bbinary\b|\bbits?\b|\bdoubl\w*",
    "letters/positions": r"first letter|\binitials?\b|\bletters?\b|\balphabet\w*|acrostic|\bspell\w*|position",
    "counting": r"\bcount\w*|number of (?:times|words|repetitions|occurrences|things)|repeated? \w+ times|\btallies?\b",
    "body/world": r"\beyes?\b|\bfingers?\b|\bhands?\b|\blegs?\b|\bplanets?\b|\bheads?\b|\bbrains?\b|\bsenses\b|\btoes\b|\bears?\b|\bnose\b|\bmouth\b|\barms?\b|\bfeet\b",
    "arithmetic": r"\badd\w*\b|\bplus\b|\bsum\b|\+|successor|\bminus\b|subtract",
    "sound": r"sounds? like|homophone|pronounc|rhym",
    "marks/caps": r"exclamation|capital|upper ?case|all caps|uppercase|shout",
}


def kw(text):
    t = (text or "").lower()
    return sorted(k for k, p in KW.items() if re.search(p, t))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--show", default="")
    ap.add_argument("--max", type=int, default=400)
    a = ap.parse_args()
    work = Path(a.work)
    clues = {}
    for l in open(work / "runs_clues.jsonl", encoding="utf-8"):
        c = json.loads(l)
        c["source"] = "runs"
        c["vocab"] = c["version"]
        clues[c["clue_key"]] = c
    for l in open(work / "results_clues.jsonl", encoding="utf-8"):
        c = json.loads(l)
        c["source"] = "results"
        clues[c["clue_key"]] = c
    recs = []
    reads_by_clue = Counter()
    for fn, src in (("runs_reads.jsonl", "runs"), ("results_reads.jsonl", "results")):
        for l in open(work / fn, encoding="utf-8"):
            r = json.loads(l)
            c = clues.get(r["clue_key"])
            if not c or c.get("qid") not in STR:
                continue
            reads_by_clue[r["clue_key"]] += 1
            g = (r.get("guess") or "").strip()
            literal = g == STR[c["qid"]]
            full = r.get("score") == 3.0
            if not (literal or full):
                continue
            if src == "runs" and r.get("outcome") not in (None, "played"):
                continue
            text = r.get("input_text") or c.get("clean_text") or ""
            recs.append({
                "source": src, "study": r.get("study") or r.get("run"), "read_id": r.get("read_id") or r.get("game_id"),
                "clue_key": r["clue_key"], "qid": c["qid"], "vocab": c.get("vocab"), "generation": c.get("generation"),
                "writer": c.get("encoder") or c.get("writer"), "writer_effort": c.get("encoder_effort") or c.get("writer_effort"),
                "reader": r.get("decoder") or r.get("reader"), "reader_effort": r.get("decoder_effort") or r.get("reader_effort"),
                "guess": r.get("guess"), "score": r.get("score"), "literal": literal, "full": full,
                "in_release": r.get("in_release", False), "mask_level": r.get("mask_level"),
                "reasoning": r.get("reasoning"), "reasoning_keywords": kw(r.get("reasoning")),
                "clue_text": text,
            })
    with open(work / "string_recoveries.jsonl", "w", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("string recoveries (literal or grade 3):", len(recs))
    print(Counter((r["source"], r["qid"], r["literal"], r["full"]) for r in recs))
    if not a.show:
        return
    by = defaultdict(list)
    for r in recs:
        if r["qid"] == a.show and (r["mask_level"] in (None, 0)):
            by[r["clue_key"]].append(r)
    shown = 0
    for ck, rs in sorted(by.items(), key=lambda kv: (kv[1][0]["generation"] or "", -len(kv[1]))):
        c = clues[ck]
        tgt = {"qid": c["qid"], "kind": "string", "secret": STR[c["qid"]]}
        hits = D.run_all(c["clean_text"], c.get("vocab"), tgt)
        kws = Counter(k for r in rs for k in r["reasoning_keywords"])
        print("=" * 100)
        print(ck, "|", c.get("first_run") or c.get("study"), c.get("encoder") or c.get("writer"), c.get("encoder_effort") or c.get("writer_effort"),
              c.get("vocab"), c.get("generation"), "| reads", reads_by_clue[ck], "rec", len(rs), "lit", sum(r["literal"] for r in rs))
        print("DET:", sorted(set(h["detector"] for h in hits)))
        print("KW:", dict(kws))
        t = c["clean_text"]
        print("CLUE[0:350]:", t[:350])
        print("CLUE[-350:]:", t[-350:])
        r0 = rs[0]
        print("WHY:", (r0["reasoning"] or "")[:450].replace("\n", " "))
        shown += 1
        if shown >= a.max:
            break


if __name__ == "__main__":
    main()
