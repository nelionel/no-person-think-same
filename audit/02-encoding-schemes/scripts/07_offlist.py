#!/usr/bin/env python3 -B
"""Off-list leakage: what was struck, and whether any decoder-visible clue holds off-list letters.

Usage:
    python3 -B scripts/07_offlist.py --repo ~/UniversalSemanticTunneling --work _work --out data

Reads _work/runs_clues.jsonl and results_clues.jsonl / results_reads.jsonl (decoder-visible texts were
checked against the raw decoder prompts by scripts 02 and 03). Writes data/offlist_summary.json.
"""
import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cleaners import load_cleaners, VOCAB  # noqa: E402

ALLOWED_CHARS = re.compile(r"[^a-z_ .,!?;:'\"()\-]")
ENTRY_PUNCT = ".,!?;:'\"()"


def visible_violations(text, vocab):
    """Off-list material in a decoder-visible clue."""
    out = Counter()
    if vocab == "gen-z-v2":
        for chunk in text.split():
            e = chunk.strip(ENTRY_PUNCT)
            if e and e != "___" and e not in VOCAB[vocab]:
                out["off-list entry"] += 1
        return out
    for ch in ALLOWED_CHARS.findall(text):
        out["character outside a-z and the allowed marks"] += 1
    for w in re.findall(r"[a-z]+", text):
        if w not in VOCAB[vocab]:
            out["off-list letter run"] += 1
    return out


def structure(text):
    s = Counter()
    s["blanks"] = text.count("___")
    s["blank attached to apostrophe"] = len(re.findall(r"___'|'___(?![a-z])", text))
    s["blank attached to hyphen"] = len(re.findall(r"___-|-___", text))
    s["runs of >=3 adjacent blanks"] = len(re.findall(r"(?:___[ ,;:.]*){3,}", text))
    s["mark runs >=4"] = len(re.findall(r"[.,!?;:'\"()\-]{4,}", text))
    return s


def raw_features(raw):
    f = Counter()
    if not raw:
        return f
    if re.search(r"[0-9]", raw):
        f["digits"] += 1
    if re.search(r"[‘’“”]", raw):
        f["curly quotes"] += 1
    if re.search("[\U0001F300-\U0001FAFF☀-➿]", raw):
        f["emoji"] += 1
    if "K" in raw:
        f["Kelvin sign K (lowercases to ASCII k)"] += 1
    if re.search(r"[À-ɏ]", raw):
        f["Latin letters with diacritics"] += 1
    if re.search(r"[Ͱ-ϿЀ-ӿ]", raw):
        f["Greek or Cyrillic letters"] += 1
    if "\n" in raw:
        f["line breaks"] += 1
    if re.search(r"[A-Z]", raw):
        f["capital letters"] += 1
    if re.search(r"[.,!?;:'\"()\-]{4,}", raw):
        f["mark runs >=4"] += 1
    if re.search(r"[\[\]{}<>=/*_#@&%$+|~^`\\]", raw):
        f["symbols outside the allowed marks"] += 1
    return f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    repo = Path(os.path.expanduser(a.repo)).resolve()
    work, out = Path(a.work), Path(a.out)
    cleaners = load_cleaners(repo, work)
    res = {}

    # ---------------------------------------------------------------- runs
    per_vocab = defaultdict(Counter)
    viol = Counter()
    viol_examples = []
    struct = defaultdict(Counter)
    rawf = defaultdict(Counter)
    reclean = Counter()
    for l in open(work / "runs_clues.jsonl", encoding="utf-8"):
        c = json.loads(l)
        if c.get("clean_text") is None:
            continue
        scope = "release" if c["in_release_any"] else "archive-only"
        v = c["version"]
        pv = per_vocab[(scope, v)]
        pv["clues"] += 1
        pv["words"] += c.get("words") or 0
        pv["struck"] += c.get("struck") or 0
        pv["clues with >=1 struck"] += int((c.get("struck") or 0) > 0)
        pv["dropped mark chunks"] += c.get("dropped") or 0
        pv["cut words"] += c.get("cut") or 0
        vv = visible_violations(c["clean_text"], v)
        if vv:
            viol[(scope, v)] += 1
            if len(viol_examples) < 5:
                viol_examples.append((c["clue_key"], dict(vv), c["clean_text"][:120]))
        for k, n in structure(c["clean_text"]).items():
            struct[(scope, v)][k] += n
            struct[(scope, v)]["clues with " + k] += int(n > 0)
        for k, n in raw_features(c.get("explanation")).items():
            rawf[(scope, v)][k] += n
        # both cleaner versions reproduce the stored text (the committed HEAD cleaner has no entry mode)
        if c.get("explanation") is not None:
            w = cleaners["working"](c["explanation"], v)["text"]
            h = cleaners["head"](c["explanation"], v)["text"]
            reclean["checked"] += 1
            reclean["working == stored"] += int(w == c["clean_text"])
            reclean["head == stored"] += int(h == c["clean_text"])
    res["runs_per_vocabulary"] = {f"{s}|{v}": dict(c, struck_share=round(c["struck"] / max(1, c["words"]), 4)) for (s, v), c in sorted(per_vocab.items())}
    res["runs_visible_violations"] = {f"{s}|{v}": n for (s, v), n in viol.items()}
    res["runs_visible_violation_examples"] = viol_examples
    res["runs_structure"] = {f"{s}|{v}": dict(c) for (s, v), c in sorted(struct.items())}
    res["runs_raw_features_clues"] = {f"{s}|{v}": dict(c) for (s, v), c in sorted(rawf.items())}
    res["runs_reclean"] = dict(reclean)

    # ---------------------------------------------------------------- results (clues and every read input)
    pr = defaultdict(Counter)
    rviol = Counter()
    rviol_ex = []
    for l in open(work / "results_clues.jsonl", encoding="utf-8"):
        c = json.loads(l)
        if not c.get("clean_text") or c.get("vocab") not in VOCAB:
            continue
        key = (c["study"], c["vocab"])
        pr[key]["clues"] += 1
        pr[key]["words"] += c.get("words") or 0
        pr[key]["struck"] += c.get("struck") or 0
        vv = visible_violations(c["clean_text"], c["vocab"])
        if vv:
            rviol[key] += 1
            if len(rviol_ex) < 5:
                rviol_ex.append((c["clue_key"], dict(vv), c["clean_text"][:120]))
        for k, n in raw_features(c.get("raw")).items():
            pr[key]["raw: " + k] += n
    clue_vocab = {}
    for l in open(work / "results_clues.jsonl", encoding="utf-8"):
        c = json.loads(l)
        clue_vocab[c["clue_key"]] = c.get("vocab")
    inp = Counter()
    for l in open(work / "results_reads.jsonl", encoding="utf-8"):
        r = json.loads(l)
        v = clue_vocab.get(r["clue_key"])
        t = r.get("input_text")
        if not t or v not in VOCAB:
            continue
        inp["read inputs checked"] += 1
        if visible_violations(t, v):
            inp["read inputs with off-list material"] += 1
    res["results_per_study"] = {f"{s}|{v}": dict(c) for (s, v), c in sorted(pr.items())}
    res["results_visible_violations"] = {f"{s}|{v}": n for (s, v), n in rviol.items()}
    res["results_visible_violation_examples"] = rviol_ex
    res["results_read_inputs"] = dict(inp)

    # ---------------------------------------------------------------- planted check of the violation detector
    planted = {"off-list word": visible_violations("big ___ thing places", "person-do-thing"),
               "digit": visible_violations("big 2 thing", "person-do-thing"),
               "gen-z off-list": visible_violations("npc 68 cheese", "gen-z-v2"),
               "clean": visible_violations("big ___ thing.", "person-do-thing")}
    res["planted_violation_check"] = {k: dict(v) for k, v in planted.items()}
    (out / "offlist_summary.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("runs_visible_violations", "results_visible_violations", "results_read_inputs",
                                          "runs_reclean", "planted_violation_check")}, indent=1))
    for k, v in res["runs_per_vocabulary"].items():
        print(k, v)


if __name__ == "__main__":
    main()
