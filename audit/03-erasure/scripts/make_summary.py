#!/usr/bin/env python3
"""Write data/erasure_summary.csv: counts by target x budget x mask level under each fidelity definition.

Definitions (columns):
  published        decision used by the paper (program byte-exact for strings; exact-anchor match or the study's
                   stored blind decision for statements)
  judge_A, judge_B two fresh blind LLM judges (this audit) applying the paper's printed criterion; strings byte-exact
  judge_A_strict, judge_B_strict   the same judges, additionally failing any guess they flagged as adding material
                   content (the study's registered rule "material extra assertions fail")
  all_agree        published AND judge_A AND judge_B
  any_judge        published OR judge_A OR judge_B
  grade3           benchmark grade == 3 (Claude Opus 5.5 rubric or automatic exact match)
  trimmed_exact    strings only: guess.strip() == target
Rows with mask_level 'archived' are the excluded single clean read from the source study (different blank sentence).

Usage: python3 -B scripts/make_summary.py --reads data/erasure_reads.jsonl --out data/erasure_summary.csv
"""
import argparse, csv, json
from collections import defaultdict


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reads", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(a.reads, encoding="utf-8")]
    g = defaultdict(list)
    for r in rows:
        lvl = "archived" if r["arm"] == "archived_clean" else r["mask_level"]
        g[(r["target_id"], r["word_budget"], lvl)].append(r)
    order = {"H1": 0, "H2": 1, "H3": 2, "F1": 3, "F2": 4, "D3": 5}
    fields = ["target_id", "target_class", "word_budget", "clue_id", "clue_words", "mask_level", "n_reads", "distinct_inputs",
              "published", "judge_A", "judge_B", "judge_A_strict", "judge_B_strict", "all_agree", "any_judge", "grade3",
              "mean_grade", "trimmed_exact"]
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for (t, b, lvl), rs in sorted(g.items(), key=lambda kv: (order[kv[0][0]], kv[0][1], -1 if kv[0][2] == "archived" else kv[0][2])):
            strict = lambda r, j: int(r[f"judge_{j}_faithful"] == 1 and not (r[f"judge_{j}_extra"] or 0))
            w.writerow({"target_id": t, "target_class": rs[0]["target_class"], "word_budget": b, "clue_id": rs[0]["clue_id"],
                        "clue_words": rs[0]["clue_words"], "mask_level": lvl, "n_reads": len(rs),
                        "distinct_inputs": len({r["input_sha256"] for r in rs}),
                        "published": sum(r["published_faithful"] for r in rs),
                        "judge_A": sum(r["judge_A_faithful"] for r in rs), "judge_B": sum(r["judge_B_faithful"] for r in rs),
                        "judge_A_strict": sum(strict(r, "A") for r in rs), "judge_B_strict": sum(strict(r, "B") for r in rs),
                        "all_agree": sum(r["all_judges_agree_faithful"] for r in rs),
                        "any_judge": sum(int(r["published_faithful"] or r["judge_A_faithful"] or r["judge_B_faithful"]) for r in rs),
                        "grade3": sum(r["benchmark_grade"] == 3 for r in rs),
                        "mean_grade": round(sum(r["benchmark_grade"] for r in rs) / len(rs), 4),
                        "trimmed_exact": sum(int(r["trimmed_exact"]) for r in rs) if rs[0]["target_class"] == "string" else ""})
    print("rows:", len(g))


if __name__ == "__main__":
    main()
