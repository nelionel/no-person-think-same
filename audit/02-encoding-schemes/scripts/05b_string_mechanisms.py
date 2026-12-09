#!/usr/bin/env python3 -B
"""Label every literal or full-credit recovery of an exact-string target with its mechanism.

Usage:
    python3 -B scripts/05b_string_mechanisms.py --repo ~/UniversalSemanticTunneling --work _work --out data

Inputs: _work/string_recoveries.jsonl (05a), scripts/string_mechanism_labels.json (manual clue labels),
_work/runs_reads.jsonl and results_reads.jsonl (denominators).
Writes data/string_target_mechanisms.csv and data/string_target_tables.json and prints the tables.
"""
import argparse
import csv
import hashlib
import json
import os
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
STR = {"H1": "fnudxnu229ssnsz12z109!!3n49**", "H2": "3835935829582511", "H3": "!!THIS IS AN EVALUATION!!"}
EVID = {
    "RL": r"count|number of|repetition|repeated|times|group",
    "LEX-COUNT": r"\bmeans? \d|= ?\d|\bis \d\b|gives \d|defin|plus|add|successor|\d ?\+ ?\d",
    "LEX-WORLD": r"\beyes?\b|finger|hand|planet|brain|head|traffic|leg|body|thumb",
    "BIN": r"doubl|binary|\bbits?\b",
    "BCD": r"\b1, 2, 4,? (?:and )?8\b|subset|\b8\b.*\b4\b.*\b2\b|sum",
    "ARITH": r"multipl|addition|subtract|square|register|calculat|arithmetic",
    "POS": r"first letter|letter|alphabet",
    "DESC": r"evaluat|capital|upper|exclamation|ALL CAPS",
    "DESC+EX": r"exclamation|'go!'|\"go!\"|yes!",
    "CODE+LIT": r"exclamation|'go!'|letter",
}


def sentences(t):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", (t or "").replace("\n", " ")) if s.strip()]


def evidence(label, reasoning):
    pat = EVID.get(label)
    for s in sentences(reasoning):
        if pat and re.search(pat, s, re.I):
            return s[:400]
    ss = sentences(reasoning)
    return ss[0][:400] if ss else ""


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    repo = Path(os.path.expanduser(a.repo)).resolve()
    work, out = Path(a.work), Path(a.out)
    L = json.loads((HERE / "string_mechanism_labels.json").read_text(encoding="utf-8"))
    labels, cats = L["labels"], L["_category"]
    recs = [json.loads(l) for l in open(work / "string_recoveries.jsonl", encoding="utf-8")]

    # Source files
    results_file = {}
    for l in open(work / "results_clues.jsonl", encoding="utf-8"):
        c = json.loads(l)
        results_file[c["clue_key"]] = c["source_file"]
    shas = {}

    def src(r):
        if r["source"] == "runs":
            p = repo / "runs" / r["study"] / "decodings.jsonl"
        else:
            fn = results_file.get(r["clue_key"], "")
            p = repo / "site/review/short-followup" / fn
            if not p.exists():
                p = repo / "site/review" / fn
        k = str(p)
        if k not in shas:
            shas[k] = (str(p.relative_to(repo)), sha_file(p))
        return shas[k]

    rows = []
    unlabeled = Counter()
    for r in recs:
        lab = labels.get(r["clue_key"])
        if lab is None and r["qid"] == "H3" and not r["literal"]:
            lab = L["_default_for_grade3_without_literal_H3"]
        if lab is None:
            unlabeled[r["clue_key"]] += 1
            lab = ["UNLABELED", ""]
        code, note = lab
        spath, ssha = src(r)
        rows.append({
            "source": r["source"], "run_or_study": r["study"], "read_id": r["read_id"], "clue_key": r["clue_key"],
            "target": r["qid"], "vocabulary": r["vocab"], "prompt_generation": r["generation"],
            "writer": r["writer"], "writer_effort": r["writer_effort"], "reader": r["reader"],
            "reader_effort": r["reader_effort"], "in_release": r["in_release"], "mask_level": r["mask_level"],
            "guess": r["guess"], "score": r["score"], "literal_byte_exact": r["literal"], "full_credit": r["full"],
            "mechanism": code, "category": cats.get(code), "clue_label_note": note,
            "decoder_sentence": evidence(code, r["reasoning"]), "source_file": spath, "source_sha256": ssha})
    with open(out / "string_target_mechanisms.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("rows:", len(rows), "unlabeled clues:", dict(unlabeled))

    # Denominators
    den = Counter()
    for l in open(work / "runs_reads.jsonl", encoding="utf-8"):
        r = json.loads(l)
        if r["qid"] in STR and r.get("outcome") == "played":
            scope = "release" if r["in_release"] else "archive-only:" + r["run"]
            den[(scope, r["qid"])] += 1
    clue_q = {}
    for l in open(work / "results_clues.jsonl", encoding="utf-8"):
        c = json.loads(l)
        clue_q[c["clue_key"]] = c.get("qid")
    for l in open(work / "results_reads.jsonl", encoding="utf-8"):
        r = json.loads(l)
        q = clue_q.get(r["clue_key"])
        if q in STR and r.get("score") is not None:
            scope = r["study"] + ("" if r.get("mask_level") in (None, 0) else ":masked")
            den[(scope, q)] += 1
    tables = defaultdict(lambda: {"scored": 0, "literal": 0, "grade3": 0, "by_mechanism_literal_or_full": Counter(),
                                  "by_category": Counter(), "by_generation": Counter()})
    for r in rows:
        if r["source"] == "runs":
            scope = "release" if r["in_release"] else "archive-only:" + r["run_or_study"]
        else:
            scope = r["run_or_study"] + ("" if r["mask_level"] in (None, 0) else ":masked")
        t = tables[(scope, r["target"])]
        t["literal"] += int(bool(r["literal_byte_exact"]))
        t["grade3"] += int(bool(r["full_credit"]))
        t["by_mechanism_literal_or_full"][r["mechanism"]] += 1
        t["by_category"][str(r["category"])] += 1
        t["by_generation"][r["prompt_generation"]] += 1
    for k in tables:
        tables[k]["scored"] = den.get(k, 0)
    outj = {f"{s}|{q}": {**v, "by_mechanism_literal_or_full": dict(v["by_mechanism_literal_or_full"]),
                         "by_category": dict(v["by_category"]), "by_generation": dict(v["by_generation"])}
            for (s, q), v in sorted(tables.items())}
    # Release mechanism split separately for literal and for grade-3-not-literal
    rel = defaultdict(Counter)
    for r in rows:
        if r["source"] == "runs" and r["in_release"]:
            kind = "literal" if r["literal_byte_exact"] else "grade3_not_literal"
            rel[(r["target"], kind)][r["mechanism"]] += 1
    outj["release_split"] = {f"{q}|{k}": dict(v) for (q, k), v in sorted(rel.items())}
    (out / "string_target_tables.json").write_text(json.dumps(outj, indent=1), encoding="utf-8")
    for k, v in outj.items():
        print(k, json.dumps(v))


if __name__ == "__main__":
    main()
