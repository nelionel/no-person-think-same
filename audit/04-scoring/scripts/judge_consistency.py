"""Checks 1, 4 and 6 (matched content): judge test-retest and grades by decoder lab on identical guesses.

Usage:  python3 -B scripts/judge_consistency.py --repo ~/UniversalSemanticTunneling

1. Byte-identical judge prompts (grouped by prompt sha256, evaluator model, effort and token cap, as the
   2026-11-18 protocol audit did): groups with >= 2 judgments, groups with differing grades, spread.
4. Identical (target, normalised guess) pairs judged in different calls: same statistics, pairwise agreement.
   Also: normalised-identical guesses that received different grades anywhere (exact or judged).
6. Matched content: within (target, normalised guess) groups judged for both Anthropic and other decoders,
   the mean grade difference Anthropic minus other, for byte-identical prompts (where the judge input is
   literally the same, so any gap is noise) and for normalised-identical but byte-different guesses
   (case, punctuation, article), where surface style differs.
Writes data/judge_consistency.json and data/norm_identical_different_grades.csv
"""
import csv
import json
import random
from collections import Counter, defaultdict
from itertools import combinations

from common import DATA, args_with_repo, load_games


def group_stats(groups):
    rep = {k: v for k, v in groups.items() if len(v) >= 2}
    dis = {k: v for k, v in rep.items() if len({x["score"] for x in v}) > 1}
    pairs = agree = 0
    for v in rep.values():
        for a, b in combinations(v, 2):
            pairs += 1
            agree += a["score"] == b["score"]
    off_mode = sum(len(v) - Counter(x["score"] for x in v).most_common(1)[0][1] for v in rep.values())
    spread = Counter(max(x["score"] for x in v) - min(x["score"] for x in v) for v in dis.values())
    kinds = Counter(x["kind"] for v in rep.values() for x in v)
    return {"groups_ge2": len(rep), "judgments_in_groups": sum(map(len, rep.values())),
            "groups_with_different_grades": len(dis), "judgments_in_disagreeing_groups": sum(map(len, dis.values())),
            "spread_counts": {str(k): v for k, v in sorted(spread.items())},
            "pairwise_agreement": round(agree / pairs, 4) if pairs else None, "pairs": pairs,
            "judgments_not_at_group_mode": off_mode, "judgments_in_groups_by_kind": dict(kinds)}


def main():
    a = args_with_repo(__doc__).parse_args()
    G = load_games()
    P = [g for g in G if g["outcome"] == "played"]
    J = [g for g in P if g["method"] == "evaluator"]
    out = {"judged": len(J), "exact": sum(1 for g in P if g["method"] == "exact")}
    by_prompt = defaultdict(list)
    for g in J:
        ev = g["evaluator"] or {}
        by_prompt[(g["eval_prompt"], ev.get("model"), ev.get("effort"), g["eval_max_tokens"])].append(g)
    out["identical_prompt"] = group_stats(by_prompt)
    by_norm = defaultdict(list)
    for g in J:
        by_norm[(g["qid"], g["norm_guess"])].append(g)
    out["identical_normalised_guess_judged"] = group_stats(by_norm)
    # anywhere (exact or judged)
    any_norm = defaultdict(list)
    for g in P:
        any_norm[(g["qid"], g["norm_guess"])].append(g)
    diff = {k: v for k, v in any_norm.items() if len({x["score"] for x in v}) > 1}
    out["normalised_identical_any_method"] = {
        "groups_ge2": sum(1 for v in any_norm.values() if len(v) >= 2),
        "groups_with_different_grades": len(diff),
        "groups_mixing_exact_and_judged": sum(1 for v in diff.values() if len({x["method"] for x in v}) > 1),
        "max_spread": max((max(x["score"] for x in v) - min(x["score"] for x in v)) for v in diff.values()) if diff else 0}
    with open(DATA / "norm_identical_different_grades.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["qid", "normalised_guess", "n", "grade_counts", "distinct_raw_forms", "methods", "decoder_labs"])
        for (q, ng), v in sorted(diff.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            w.writerow([q, ng, len(v), json.dumps(dict(sorted(Counter(x["score"] for x in v).items()))),
                        len({x["dec_guess"] for x in v}), "|".join(sorted({x["method"] for x in v})),
                        json.dumps(dict(Counter(x["dec_lab"] for x in v)))])
    # disagreement and the judge's own reasoning tokens
    dis_calls = [x for v in by_prompt.values() if len(v) >= 2 and len({y["score"] for y in v}) > 1 for x in v]
    out["zero_reasoning_token_calls"] = {"all_judged": sum(1 for g in J if (g["eval_reasoning_tokens"] or 0) == 0),
                                         "in_disagreeing_identical_prompt_groups": sum(1 for g in dis_calls if (g["eval_reasoning_tokens"] or 0) == 0),
                                         "judgments_in_disagreeing_groups": len(dis_calls)}
    out["judge_providers"] = dict(Counter(g["eval_provider"] for g in J))
    out["judge_requests"] = dict(Counter(f"{(g['evaluator'] or {}).get('model')}|{(g['evaluator'] or {}).get('effort')}|{g['eval_max_tokens']}" for g in J))
    # ---------- check 6: matched content by decoder lab ----------
    def lab_gap(groups, need_byte_identical):
        diffs, weights, n_groups = [], [], 0
        for k, v in groups.items():
            an = [x for x in v if x["dec_lab"] == "Anthropic"]
            ot = [x for x in v if x["dec_lab"] != "Anthropic"]
            if not an or not ot:
                continue
            if need_byte_identical is False and len({x["dec_guess"] for x in v}) < 2:
                continue
            n_groups += 1
            d = sum(x["score"] for x in an) / len(an) - sum(x["score"] for x in ot) / len(ot)
            diffs.append(d)
            weights.append(min(len(an), len(ot)))
        if not diffs:
            return {"groups": 0}
        wm = sum(d * w for d, w in zip(diffs, weights)) / sum(weights)
        rng = random.Random(11)
        boots = []
        idx = list(range(len(diffs)))
        for _ in range(2000):
            s = [idx[rng.randrange(len(idx))] for _ in idx]
            boots.append(sum(diffs[i] * weights[i] for i in s) / sum(weights[i] for i in s))
        boots.sort()
        return {"groups": n_groups, "weighted_mean_gap_anthropic_minus_other": round(wm, 4),
                "unweighted_mean_gap": round(sum(diffs) / len(diffs), 4),
                "groups_anthropic_higher": sum(d > 0 for d in diffs), "groups_anthropic_lower": sum(d < 0 for d in diffs),
                "groups_equal": sum(d == 0 for d in diffs), "ci95": [round(boots[50], 4), round(boots[1949], 4)]}
    out["matched_content_by_lab"] = {
        "byte_identical_prompts": lab_gap(by_prompt, True),
        "normalised_identical_with_surface_differences": lab_gap(by_norm, False),
        "normalised_identical_all": lab_gap(by_norm, True)}
    # decoder-lab mean grade on targets matched by target only (descriptive)
    tq = defaultdict(lambda: defaultdict(list))
    for g in J:
        tq[g["qid"]]["Anthropic" if g["dec_lab"] == "Anthropic" else "other"].append(g["score"])
    out["judged_mean_by_target_and_lab"] = {q: {k: round(sum(v) / len(v), 3) for k, v in d.items()} for q, d in sorted(tq.items())}
    (DATA / "judge_consistency.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "judged_mean_by_target_and_lab"}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
