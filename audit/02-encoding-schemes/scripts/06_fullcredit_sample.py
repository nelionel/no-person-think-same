#!/usr/bin/env python3 -B
"""Full-credit readings of word, name, statement, list and question targets: stratified sample plus every
detector-flagged clue, with features for classifying description against cipher.

Usage:
    python3 -B scripts/06_fullcredit_sample.py --work _work --out data [--seed 20261130] [--per-stratum 3]

Writes:
    _work/fullcredit_candidates.jsonl   every candidate with features (sample and flagged)
    data/fullcredit_sample.csv          the classified sample (auto label; manual labels merged from
                                        scripts/fullcredit_manual_labels.json when present)
Auto label rules (documented in REPORT.md):
    CIPHER-SUSPECT  the decoder's explanation names a letter-, count-, position-, sound- or code-based reading
                    (outside a "set aside / ignore" clause) or a target-specific detector fired;
    DESCRIPTION     otherwise.
Every CIPHER-SUSPECT row and a random 60 DESCRIPTION rows are read by hand; the manual label wins.
"""
import argparse
import csv
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import detectors as D  # noqa: E402

CIPHER_PAT = re.compile(
    r"first letters?|initial letters?|\binitials\b|acrostic|\bspell(?:s|ed|ing)? (?:out )?(?:the )?(?:word|letters?|name)|"
    r"\balphabet\w*|letter positions?|\bnth letter|\bletters? of\b|anagram|\bmorse\b|\bbinary\b|\bbits?\b|"
    r"homophone|sounds? like|pronounc\w*|rhym\w*|"
    r"count(?:ing)? (?:the )?(?:words|letters|repetitions|occurrences|number of)|number of (?:words|letters|times|repetitions)|"
    r"repeated \w+ times|\b(?:seven|six|five|four|three|eight|nine) times\b|\btally\b|"
    r"cipher|encod\w+ (?:the )?(?:letters?|digits?)|hidden (?:message|code|letters?)|code word", re.I)
NEG_CTX = re.compile(r"(?:ignor\w*|set aside|not (?:a |an )?(?:hidden|code)|no (?:hidden|code|acrostic)|rather than (?:hidden|a code)|"
                     r"instead of|reading rule|for meaning only|don't|do not|isn't|is not)", re.I)


def cipher_mentions(reasoning):
    out = []
    for s in re.split(r"(?<=[.!?])\s+", (reasoning or "").replace("\n", " ")):
        if CIPHER_PAT.search(s):
            neg = bool(NEG_CTX.search(s))
            out.append(("neg:" if neg else "") + s.strip()[:300])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=20261130)
    ap.add_argument("--per-stratum", type=int, default=3)
    a = ap.parse_args()
    work, out = Path(a.work), Path(a.out)
    rng = random.Random(a.seed)

    clues = {}
    for fn in ("runs_clues.jsonl", "results_clues.jsonl"):
        for l in open(work / fn, encoding="utf-8"):
            c = json.loads(l)
            c.setdefault("vocab", c.get("version"))
            clues[c["clue_key"]] = c
    flags = defaultdict(set)
    for r in csv.DictReader(open(out / "clue_flags.csv", encoding="utf-8")):
        flags[r["clue_key"]].add(r["detector"])

    pop = []
    for fn, src in (("runs_reads.jsonl", "runs"), ("results_reads.jsonl", "results")):
        for l in open(work / fn, encoding="utf-8"):
            r = json.loads(l)
            c = clues.get(r["clue_key"])
            if not c or c.get("kind") in (None, "string"):
                continue
            if r.get("score") != 3.0:
                continue
            if src == "runs" and r.get("outcome") != "played":
                continue
            if src == "results" and r.get("mask_level") not in (None, 0):
                continue
            pop.append((src, r, c))
    print("full-credit non-string readings:", len(pop), Counter((s, c.get("kind")) for s, r, c in pop))

    strata = defaultdict(list)
    for item in pop:
        s, r, c = item
        strata[(c["qid"], c["vocab"])].append(item)
    sample = []
    for k in sorted(strata):
        items = strata[k]
        rng.shuffle(items)
        sample += [("stratified", it) for it in items[:a.per_stratum]]
    flagged = [("detector-flagged", it) for it in pop if flags.get(it[1]["clue_key"])]
    seen = set()
    cands = []
    for why, (s, r, c) in sample + flagged:
        rid = (s, r.get("game_id") or r.get("read_id"))
        if rid in seen:
            continue
        seen.add(rid)
        text = r.get("input_text") or c.get("clean_text") or ""
        tgt = {"qid": c["qid"], "kind": c["kind"], "secret": c.get("secret") or ""}
        th = [h["detector"] for h in D.run_targeted(text, c["vocab"], tgt)] if tgt["secret"] else []
        cm = cipher_mentions(r.get("reasoning"))
        pos = [m for m in cm if not m.startswith("neg:")]
        auto = "CIPHER-SUSPECT" if (pos or th) else "DESCRIPTION"
        cands.append({"why_selected": why, "source": s, "run_or_study": r.get("run") or r.get("study"),
                      "read_id": rid[1], "clue_key": r["clue_key"], "target": c["qid"], "kind": c["kind"],
                      "secret": c.get("secret"), "vocabulary": c["vocab"], "generation": c.get("generation"),
                      "in_release": r.get("in_release", False), "writer": c.get("encoder") or c.get("writer"),
                      "reader": r.get("decoder") or r.get("reader"), "guess": r.get("guess"),
                      "screens": sorted(flags.get(r["clue_key"], [])), "targeted_hits": sorted(set(th)),
                      "cipher_mentions": cm, "auto_label": auto, "clue_300": text[:300],
                      "reasoning_400": (r.get("reasoning") or "")[:400]})
    with open(work / "fullcredit_candidates.jsonl", "w", encoding="utf-8") as f:
        for cnd in cands:
            f.write(json.dumps(cnd, ensure_ascii=False) + "\n")
    manual = {}
    mpath = HERE / "fullcredit_manual_labels.json"
    if mpath.exists():
        manual = json.loads(mpath.read_text(encoding="utf-8")).get("labels", {})
    # validation draw of DESCRIPTION rows
    desc = [cnd for cnd in cands if cnd["auto_label"] == "DESCRIPTION" and cnd["why_selected"] == "stratified"]
    rng2 = random.Random(a.seed + 1)
    validation = set(c["read_id"] for c in rng2.sample(desc, min(60, len(desc))))
    rows = []
    for cnd in cands:
        m = manual.get(cnd["read_id"])
        rows.append({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, list) else v) for k, v in cnd.items()} |
                    {"in_validation_draw": cnd["read_id"] in validation,
                     "manual_label": (m or [None, None])[0], "manual_note": (m or [None, None])[1],
                     "final_label": (m or [cnd["auto_label"]])[0]})
    with open(out / "fullcredit_sample.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("strata:", len(strata), "stratified sample:", sum(1 for c in cands if c["why_selected"] == "stratified"),
          "detector-flagged (extra):", sum(1 for c in cands if c["why_selected"] == "detector-flagged"))
    print("auto labels:", Counter((c["why_selected"], c["auto_label"]) for c in cands))
    print("manual labels merged:", sum(1 for r in rows if r["manual_label"]), "final:", Counter(r["final_label"] for r in rows))
    print("validation draw:", len(validation))


if __name__ == "__main__":
    main()
