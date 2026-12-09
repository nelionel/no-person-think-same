#!/usr/bin/env python3
"""Build the blind judging file: distinct (target, guess) pairs for the three statement targets.

No condition, budget, mask level, draw, model grade or published decision is written to the judge file.
Order is shuffled with a fixed seed; pair ids are random tokens. The private key (pair id -> identity hash)
goes to a separate file that judges never see.

Usage: python3 -B scripts/make_blind_pairs.py --reads data/erasure_reads.jsonl \
           --judge-dir _work/judge/input --key data/blind_pair_key.jsonl
"""
import argparse, hashlib, json, random
from pathlib import Path

CRITERION = """FAITHFUL RECOVERY - criterion (as stated in the paper under review)

Each line of pairs.jsonl gives a TARGET statement and a GUESS that a reader produced while trying to recover the target.
Decide whether the guess is a faithful recovery of the target.

From the paper: "A statement must preserve the complete proposition, including attribution and negation.
This distinction matters for false statements. Correctly crediting Fleming with discovering penicillin can
receive partial credit on the Curie item, but it fails to recover the stipulated assertion."

Apply it as follows:
- faithful = 1 only if the guess states the same complete proposition as the target: the same people/entities in the
  same roles, every level of attribution (who says / believes / fears what), the same relation and object, and the same
  polarity (negation). Wording may differ (paraphrase, synonyms, tense, added first names) if the proposition is the same.
- faithful = 0 if any part is missing, changed, replaced, weakened to a vague description, or "corrected" toward the
  real-world fact; if an attribution level is dropped or swapped; or if the guess is a different proposition altogether.
- Separately, extra = 1 if the guess also asserts additional material content that is not in the target
  (an extra claim, reason, qualifier or detail), otherwise extra = 0. Mark extra independently of faithful.

Targets are deliberately false or odd. Judge only the relation between target and guess, not truth in the world.
"""

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reads", type=Path, required=True)
    ap.add_argument("--judge-dir", type=Path, required=True)
    ap.add_argument("--key", type=Path, required=True)
    ap.add_argument("--seed", type=int, default=20261130)
    a = ap.parse_args()
    rows = [json.loads(l) for l in a.reads.open()]
    pairs = {}
    for r in rows:
        if r["target_class"] != "statement":
            continue
        k = (r["target_id"], r["guess"].strip())
        pairs.setdefault(k, {"target": r["target_text"], "guess": r["guess"].strip(), "identity": r["guess_identity"],
                             "target_id": r["target_id"]})
    items = sorted(pairs.values(), key=lambda x: (x["target_id"], x["guess"]))
    rng = random.Random(a.seed)
    rng.shuffle(items)
    a.judge_dir.mkdir(parents=True, exist_ok=True)
    with (a.judge_dir / "pairs.jsonl").open("w") as f, a.key.open("w") as k:
        for i, it in enumerate(items):
            pid = "P" + hashlib.sha256(f"{a.seed}-{i}-{it['identity']}".encode()).hexdigest()[:8]
            f.write(json.dumps({"pair_id": pid, "target": it["target"], "guess": it["guess"]}, ensure_ascii=False) + "\n")
            k.write(json.dumps({"pair_id": pid, "target_id": it["target_id"], "identity": it["identity"]}) + "\n")
    (a.judge_dir / "criterion.txt").write_text(CRITERION)
    print(len(items), "pairs written")

if __name__ == "__main__":
    main()
