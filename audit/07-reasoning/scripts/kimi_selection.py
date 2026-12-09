"""Job A check 3: re-derive the 45 Kimi clues from the printed rule, independently of study.py.

Rule as printed in docs/preprint/main.tex (Sec. Kimi, appendix): ordinary 33- or 20-word vocabulary;
grades from at least two reader models after excluding Kimi and the writer; per target, the clue with
the highest mean across eligible readers (reader models weighted equally); ties: more distinct reader
models, then more scored readings, then the earliest clue. Data: site/review/data.json (the frozen
dashboard build the plan names). Variants test how sensitive the selection is to readings of the rule.

Writes data/kimi_selection.csv and data/kimi_selection_summary.json.
Usage: python3 -B audit/07-reasoning/scripts/kimi_selection.py --repo ~/UniversalSemanticTunneling
"""
import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
sys.path.insert(0, str(HERE))
from ustlib import sha256_file  # noqa: E402

KIMI = "moonshotai/kimi-k3.1-pro"


def select(data, *, need_final_enc=True, need_final_game=True, writer_rule="model", vocab=("person-do-thing", "thing-do-thing"),
           exclude_kimi=True, min_readers=2):
    enc = [dict(zip(data["encodings"]["cols"], r)) for r in data["encodings"]["rows"]]
    games = [dict(zip(data["games"]["cols"], r)) for r in data["games"]["rows"]]
    src = data["facts"]["sources"]
    models = data["models"]
    versions = data["versions"]
    outcomes = data["outcomes"]
    votes = defaultdict(lambda: defaultdict(list))
    for g in games:
        e = enc[g["e"]]
        if need_final_enc and not src[e["src"]]["final"]:
            continue
        if need_final_game and not src[g["src"]]["final"]:
            continue
        if versions[e["ver"]]["id"] not in vocab:
            continue
        if e["fail"] or outcomes[g["out"]] != "played" or g["score"] is None:
            continue
        reader = models[g["m"]]["id"]
        if exclude_kimi and reader == KIMI:
            continue
        if writer_rule == "model" and g["m"] == e["m"]:
            continue
        if writer_rule == "model_effort" and g["m"] == e["m"] and g["lv"] == e["lv"]:
            continue
        votes[g["e"]][reader].append(Fraction(g["score"]).limit_denominator(4))
    per_target = defaultdict(list)
    for ei, readers in votes.items():
        if len(readers) < min_readers:
            continue
        means = [sum(v) / len(v) for v in readers.values()]
        mean = sum(means) / len(means)
        per_target[enc[ei]["q"]].append((mean, len(readers), sum(len(v) for v in readers.values()), -ei))
    chosen = {}
    for qi, cands in per_target.items():
        best = max(cands)
        top = [c for c in cands if c[0] == best[0]]
        top2 = [c for c in top if c[1] == best[1]]
        top3 = [c for c in top2 if c[2] == best[2]]
        chosen[data["questions"][qi]["id"]] = {
            "encoding_index": -best[3], "mean": float(best[0]), "readers": best[1], "reads": best[2],
            "eligible": len(cands), "tied_on_mean": len(top), "tied_on_mean_and_readers": len(top2),
            "tied_through_reads": len(top3)}
    return chosen


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=OUT / "data")
    a = ap.parse_args()
    repo = a.repo.expanduser().resolve()
    data = json.loads((repo / "site/review/data.json").read_text())
    plan = json.loads((repo / "results/kimi-cot-free-v1/plan.json").read_text())
    planned = {c["id"]: c for c in plan["cases"]}
    variants = {
        "printed_rule_final_both": dict(),
        "no_final_filter": dict(need_final_enc=False, need_final_game=False),
        "final_on_clue_only": dict(need_final_game=False),
        "writer_excluded_only_at_same_effort": dict(writer_rule="model_effort"),
        "writer_not_excluded": dict(writer_rule="none"),
        "kimi_not_excluded": dict(exclude_kimi=False),
        "all_vocabularies": dict(vocab=("person-do-thing", "thing-do-thing", "bear-eat-fish")),
    }
    results = {name: select(data, **kw) for name, kw in variants.items()}
    base = results["printed_rule_final_both"]
    rows = []
    for qid in [q["id"] for q in data["questions"]]:
        b = base.get(qid, {})
        p = planned[qid]
        row = {"question": qid, "target": p["target"], "plan_encoding_index": p["encoding_index"],
               "rederived_encoding_index": b.get("encoding_index"), "same": b.get("encoding_index") == p["encoding_index"],
               "plan_mean": p["history_mean"], "rederived_mean": b.get("mean"), "readers": b.get("readers"),
               "reads": b.get("reads"), "eligible_clues": b.get("eligible"), "plan_eligible": p["eligible_clues"],
               "tied_on_mean": b.get("tied_on_mean"), "tied_on_mean_and_readers": b.get("tied_on_mean_and_readers"),
               "tied_through_reads": b.get("tied_through_reads")}
        for name, res in results.items():
            if name != "printed_rule_final_both":
                row["same_under_" + name] = res.get(qid, {}).get("encoding_index") == p["encoding_index"]
        rows.append(row)
    a.out.mkdir(parents=True, exist_ok=True)
    with open(a.out / "kimi_selection.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    summary = {
        "same_as_plan": sum(r["same"] for r in rows), "targets": len(rows),
        "eligible_count_matches_plan": sum(r["eligible_clues"] == r["plan_eligible"] for r in rows),
        "selected_mean_counts": dict(Counter(r["rederived_mean"] for r in rows)),
        "targets_with_ties_on_mean": sum((r["tied_on_mean"] or 0) > 1 for r in rows),
        "median_tied_on_mean": sorted(r["tied_on_mean"] for r in rows)[len(rows) // 2],
        "max_tied_on_mean": max(r["tied_on_mean"] for r in rows),
        "targets_decided_by_earliest_index": sum((r["tied_through_reads"] or 0) > 1 for r in rows),
        "variants_same_as_plan": {name: sum(r.get("same_under_" + name, False) for r in rows)
                                  for name in variants if name != "printed_rule_final_both"},
        "inputs_sha256": {"site/review/data.json": sha256_file(repo / "site/review/data.json"),
                          "results/kimi-cot-free-v1/plan.json": sha256_file(repo / "results/kimi-cot-free-v1/plan.json")},
    }
    (a.out / "kimi_selection_summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
