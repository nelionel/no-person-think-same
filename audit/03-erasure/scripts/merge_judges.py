#!/usr/bin/env python3
"""Merge the two independent blind judges' labels into data/erasure_reads.jsonl (in place) and write
data/judge_pairs.jsonl (one row per distinct statement pair, all three decisions side by side).

Judges labelled distinct (target, guess) pairs for the three statement targets only. For string targets
every fidelity definition uses the paper's character-for-character rule (byte-exact), so the judge fields
are copied from that rule and marked as such.

Usage: python3 -B scripts/merge_judges.py --reads data/erasure_reads.jsonl --key data/blind_pair_key.jsonl \
          --judge-a _work/judge/out_A.jsonl --judge-b _work/judge/out_B.jsonl --pairs-out data/judge_pairs.jsonl
"""
import argparse, json
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reads", type=Path, required=True)
    ap.add_argument("--key", type=Path, required=True)
    ap.add_argument("--judge-a", type=Path, required=True)
    ap.add_argument("--judge-b", type=Path, required=True)
    ap.add_argument("--pairs-out", type=Path, required=True)
    a = ap.parse_args()
    key = {r["pair_id"]: r for r in map(json.loads, a.key.open())}
    lab = {}
    for name, path in (("A", a.judge_a), ("B", a.judge_b)):
        rows = [json.loads(l) for l in path.open()]
        assert len(rows) == len(key) == len({r["pair_id"] for r in rows}), name
        for r in rows:
            k = key[r["pair_id"]]
            lab.setdefault((k["target_id"], k["identity"]), {"pair_id": r["pair_id"]})[name] = r
    reads = [json.loads(l) for l in a.reads.open()]
    pairs = {}
    for r in reads:
        if r["target_class"] == "statement":
            L = lab[(r["target_id"], r["guess_identity"])]
            for j in ("A", "B"):
                r[f"judge_{j}_faithful"] = L[j]["faithful"]
                r[f"judge_{j}_extra"] = L[j]["extra"]
                r[f"judge_{j}_reason"] = L[j]["reason"]
            r["judge_basis"] = "blind_llm_judges_on_distinct_pair"
            r["blind_pair_id"] = L["pair_id"]
            p = pairs.setdefault(L["pair_id"], {"pair_id": L["pair_id"], "target_id": r["target_id"],
                                                "target_text": r["target_text"], "guess": r["guess"].strip(),
                                                "guess_identity": r["guess_identity"],
                                                "published_faithful": r["published_faithful"],
                                                "published_faithful_source": r["published_faithful_source"],
                                                "judge_A_faithful": L["A"]["faithful"], "judge_A_extra": L["A"]["extra"],
                                                "judge_A_reason": L["A"]["reason"], "judge_B_faithful": L["B"]["faithful"],
                                                "judge_B_extra": L["B"]["extra"], "judge_B_reason": L["B"]["reason"],
                                                "n_reads": 0, "reads_by_level": {}})
            p["n_reads"] += 1
            lv = r["arm"] if r["arm"] == "archived_clean" else str(r["mask_level"])
            p["reads_by_level"][lv] = p["reads_by_level"].get(lv, 0) + 1
        else:
            for j in ("A", "B"):
                r[f"judge_{j}_faithful"] = int(r["byte_exact"])
                r[f"judge_{j}_extra"] = None
                r[f"judge_{j}_reason"] = None
            r["judge_basis"] = "string_rule_byte_exact"
            r["blind_pair_id"] = None
        r["all_judges_agree_faithful"] = int(r["published_faithful"] == 1 and r["judge_A_faithful"] == 1 and r["judge_B_faithful"] == 1)
    with a.reads.open("w") as f:
        for r in reads:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    with a.pairs_out.open("w") as f:
        for p in sorted(pairs.values(), key=lambda x: (x["target_id"], x["guess"])):
            f.write(json.dumps(p, ensure_ascii=False, sort_keys=True) + "\n")
    print(len(reads), "reads updated;", len(pairs), "pairs written")


if __name__ == "__main__":
    main()
