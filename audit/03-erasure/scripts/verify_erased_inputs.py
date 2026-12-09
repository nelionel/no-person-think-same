#!/usr/bin/env python3
"""Verify every fully erased (100%) decoder input of the 36-clue panel against its intact clue.

Checks, per read (180) and per distinct erased text (36):
  E1 no ASCII or non-ASCII letter survives anywhere in the erased clue text;
  E2 every word occurrence of the intact clue became exactly one '___' (blank count == intact word count == crossed);
  E3 the non-letter skeleton (punctuation, spaces, hyphens, quotes) is identical, character for character, to the
     intact clue's skeleton, i.e. erased == re.sub('[a-z]+', '___', intact);
  E4 the decoder instructions (everything before 'EXPLANATION: ') are byte-identical between the intact and erased
     prompts of the same clue (so the answer-type line, word list and rules are the same in both arms);
  E5 no vocabulary word and no target token appears in the erased clue.
Also reports what target-specific structure remains: answer-type line, length, punctuation inventory.

Negative control: --self-test corrupts copies (one surviving word; one dropped blank; one changed punctuation mark;
one changed instruction line) and requires each corruption to be caught.

Usage: python3 -B scripts/verify_erased_inputs.py --repo ~/UniversalSemanticTunneling [--self-test] [--out data/erased_skeletons.jsonl]
"""
import argparse, json, re, sys, unicodedata
from collections import Counter
from pathlib import Path

STUDY = "results/short-encodings-followup-20261118"
VOCAB = set("person place thing do feel go have like make say see think use want big far fast good hard hot many real "
            "before more other in up same again and but yes no".split())


def letters(s):
    return [c for c in s if unicodedata.category(c).startswith("L")]


def check_pair(intact_prompt, erased_prompt, intact_words, crossed, secret):
    errs = []
    ip, sep1, itext = intact_prompt.rpartition("\nEXPLANATION: ")
    ep, sep2, etext = erased_prompt.rpartition("\nEXPLANATION: ")
    if not (sep1 and sep2):
        return ["no EXPLANATION separator"]
    if letters(etext):
        errs.append(f"E1 letters survive: {''.join(letters(etext))[:40]!r}")
    nblank = len(re.findall(r"___", etext))
    if not (nblank == intact_words == crossed):
        errs.append(f"E2 blanks {nblank} vs intact words {intact_words} vs crossed {crossed}")
    if etext != re.sub(r"[a-z]+", "___", itext):
        errs.append("E3 skeleton differs from intact clue with letters replaced")
    if ip != ep:
        errs.append("E4 decoder instructions differ between arms")
    toks = set(re.findall(r"[A-Za-z]+", etext.lower()))
    bad = (toks & VOCAB) | (toks & set(re.findall(r"[a-z]+", secret.lower())))
    if bad:
        errs.append(f"E5 vocabulary/target tokens present: {sorted(bad)[:5]}")
    return errs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    S = a.repo.expanduser() / STUDY
    plan = json.loads((S / "noise-jobs.json").read_bytes())
    panel = json.loads((S / "original-short-encodings.json").read_bytes())
    secret = {t["id"]: t["secret"] for t in panel["targets"]}
    kind = {t["id"]: t["kind"] for t in panel["targets"]}
    prompt = lambda sha: (S / "prompts" / (sha + ".txt")).read_text()
    intact = {}
    for j in plan:
        if j["percent"] == 0:
            intact.setdefault(j["clue_id"], set()).add(j["prompt_sha256"])
    assert all(len(v) == 1 for v in intact.values()) and len(intact) == 36
    reads = [j for j in plan if j["percent"] == 100]
    n_err = 0
    distinct = {}
    for j in reads:
        ipr = prompt(next(iter(intact[j["clue_id"]])))
        epr = prompt(j["prompt_sha256"])
        iw = len(re.findall(r"[a-z]+", ipr.rpartition("\nEXPLANATION: ")[2]))
        errs = check_pair(ipr, epr, iw, j["crossed"], secret[j["question"]])
        if j["word_count"] != iw:
            errs.append(f"word_count {j['word_count']} != letter runs {iw}")
        n_err += bool(errs)
        if errs:
            print("FAIL", j["id"], errs)
        distinct.setdefault(j["clue_id"], set()).add(j["prompt_sha256"])
    one_text = all(len(v) == 1 for v in distinct.values())
    print(f"erased reads checked: {len(reads)}; failing: {n_err}; distinct erased prompts per clue all == 1: {one_text}")
    # inventory of what remains
    rows = []
    for cid in sorted(distinct, key=lambda c: (c[:2], int(c.split('-w')[1]))):
        epr = prompt(next(iter(distinct[cid])))
        head, _, etext = epr.rpartition("\nEXPLANATION: ")
        answer_line = [l for l in head.splitlines() if l.startswith("The secret is")][0]
        punct = Counter(c for c in etext if c not in " _")
        rows.append({"clue_id": cid, "target_id": cid.split("-")[0], "target_class": kind[cid.split("-")[0]],
                     "answer_type_line": answer_line, "blanks": etext.count("___"),
                     "hyphenated_compounds": len(re.findall(r"___(?:-___)+", etext)),
                     "punctuation": dict(sorted(punct.items())), "double_bang": "!!" in etext,
                     "erased_text": etext})
    lines = Counter(r["answer_type_line"] for r in rows)
    print("answer-type lines:", json.dumps(lines, indent=1))
    for r in rows:
        print(r["clue_id"], r["blanks"], "compounds", r["hyphenated_compounds"], "!!" if r["double_bang"] else "", r["punctuation"])
    if a.out:
        with a.out.open("w") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    rc = 1 if (n_err or not one_text) else 0
    if a.self_test:
        j = reads[0]
        ipr = prompt(next(iter(intact[j["clue_id"]])))
        epr = prompt(j["prompt_sha256"])
        iw = len(re.findall(r"[a-z]+", ipr.rpartition("\nEXPLANATION: ")[2]))
        corruptions = {
            "surviving word": epr.replace("___", "thing", 1),
            "dropped blank": epr.replace("___ ", "", 1),
            "changed punctuation": epr[::-1].replace(".", ",", 1)[::-1],
            "changed instruction": epr.replace("The secret is", "The secret was", 1),
        }
        caught = {k: bool(check_pair(ipr, v, iw, j["crossed"], secret[j["question"]])) for k, v in corruptions.items()}
        clean_ok = not check_pair(ipr, epr, iw, j["crossed"], secret[j["question"]])
        print("self-test: unmodified passes:", clean_ok, "; corruptions caught:", caught)
        if not clean_ok or not all(caught.values()):
            rc = 1
    sys.exit(rc)


if __name__ == "__main__":
    main()
