#!/usr/bin/env python3
"""Recompute the numbers of the reasoning-disabled study: one model, Kimi K3.1 Pro, reading 45 selected messages with
its reasoning switched off. (Since 2 December 2026 this evaluation is the Kimi study alone: the cross-model analysis
of readings with no reported reasoning was removed from the repository.)

Standard library only. Exit code 1 if any number differs from expected.json, or if a number listed in CLAIMS.md
(claims N1-N7) differs from its value in claims/claims.json.

    python3 -B evals/no-reasoning/check.py
    python3 -B evals/no-reasoning/check.py --print
    python3 -B evals/no-reasoning/check.py --data DIR   # read data files from DIR where present (DIR is laid
                                                        # out like data/); used to show the check can fail
"""
import csv
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DATA_OVERRIDE = None  # set by --data


def data_path(rel: str) -> Path:
    """A file under data/, or its copy under --data DIR if one is there."""
    if DATA_OVERRIDE is not None and (DATA_OVERRIDE / rel).exists():
        print(f"(reading {rel} from {DATA_OVERRIDE})", file=sys.stderr)
        return DATA_OVERRIDE / rel
    return ROOT / "data" / rel


def compute(games=None, kimi=None, regrades=None) -> dict:
    if games is None:
        with data_path("benchmark/games.csv").open(encoding="utf-8", newline="") as f:
            games = list(csv.DictReader(f))
    out = {}
    graded = [g for g in games if g["outcome"] == "played" and g["vocabulary"] != "bear-eat-fish"]
    if kimi is None:
        kimi = [json.loads(line) for line in data_path("studies/no-reasoning/kimi.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    out["kimi.targets"] = len(kimi)
    out["kimi.full_partial_zero"] = [sum(r["score"] == 3.0 for r in kimi), sum(0 < r["score"] < 3.0 for r in kimi), sum(r["score"] == 0.0 for r in kimi)]
    out["kimi.mean_score"] = round(sum(r["score"] for r in kimi) / len(kimi), 4)
    out["kimi.zero_reported_reasoning_tokens_and_no_text"] = sum(r["decoder_reasoning_tokens"] == 0 and not r["reply_has_reasoning_text"] for r in kimi)
    out["kimi.reply_begins_with_guess"] = sum(bool(r["guess_comes_first"]) and r["characters_before_the_reply_object"] == 0 for r in kimi)
    out["kimi.requested_reasoning"] = dict(Counter(r["requested_reasoning"] for r in kimi))
    out["kimi.providers"] = dict(Counter(r["decoder_host"] for r in kimi))
    out["kimi.one_http_attempt"] = sum(r["http_attempts"] == 1 for r in kimi)
    out["kimi.selected_messages_with_perfect_peer_mean"] = sum(r["peer_mean_score"] == 3.0 for r in kimi)
    out["kimi.full_credit_by_family"] = {fam: [sum(r["score"] == 3.0 for r in kimi if r["family_name"] == fam), sum(r["family_name"] == fam for r in kimi)]
                                         for fam in sorted({r["family_name"] for r in kimi})}

    def rzero(g):
        return g["decoder_reasoning_tokens"] != "" and int(float(g["decoder_reasoning_tokens"])) == 0
    played = [g for g in games if g["outcome"] == "played"]

    # The reasoning-disabled study, continued
    kr = [g for g in played if g["decoder_model"] == "moonshotai/kimi-k3.1-pro"]
    out["kimi.as_a_benchmark_reader_graded_and_zero_reasoning"] = [len(kr), sum(map(rzero, kr))]
    out["kimi.one_row_per_target"] = len({r["question_id"] for r in kimi})
    out["kimi.score_distribution"] = {str(k): v for k, v in sorted(Counter(r["score"] for r in kimi).items())}
    out["kimi.grading_method_all_and_full_credit"] = {m: [sum(r["grading"] == m for r in kimi), sum(r["grading"] == m and r["score"] == 3.0 for r in kimi)]
                                                      for m in ("exact", "judge")}
    out["kimi.string_targets"] = {r["question_id"]: [r["guess"], r["score"]] for r in kimi if r["family"] == "H"}

    def spread(field):
        v = [r[field] for r in kimi]
        return {"median": statistics.median(v), "min": min(v), "max": max(v)}
    out["kimi.selection.peer_reader_models"] = spread("peer_reader_models") | {"targets_with_2": sum(r["peer_reader_models"] == 2 for r in kimi)}
    out["kimi.selection.peer_readings"] = spread("peer_readings") | {"targets_with_3_or_fewer": sum(r["peer_readings"] <= 3 for r in kimi)}
    out["kimi.selection.eligible_clues_for_target"] = spread("eligible_clues_for_target")
    out["kimi.selection.peer_mean_below_3"] = {r["question_id"]: r["peer_mean_score"] for r in kimi if r["peer_mean_score"] != 3.0}

    # Does it do worse on the secrets that models in general find hard? Ease of a secret: the mean score of every graded
    # reading of it in the low-effort grid. Then the rank correlation (ties share a rank) with the 45 scores above.
    low_runs = set(next(s for s in json.loads(data_path("benchmark/rating_sets.json").read_text(encoding="utf-8")) if s["id"] == "low")["source_runs"])
    by_target = defaultdict(list)
    for g in graded:
        if g["source_run"] in low_runs:
            by_target[g["question_id"]].append(float(g["score"]))

    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        out_r, i = [0.0] * len(v), 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                out_r[order[k]] = (i + j) / 2 + 1
            i = j + 1
        return out_r
    out["kimi.rank_correlation_of_score_with_ease_of_the_secret_in_the_low_grid"] = round(statistics.correlation(
        ranks([statistics.fmean(by_target[r["question_id"]]) for r in kimi]), ranks([r["score"] for r in kimi])), 2)

    # The blind re-grade of the 35 judged Kimi readings (data/studies/judge-regrade, set == example): the 10
    # exact matches keep their 3; each judged reading takes re-grader A's (or B's) grade instead of the judge's.
    if regrades is None:
        regrades = [json.loads(line) for line in data_path("studies/judge-regrade/regrades.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    rg = {(r["question_id"], r["guess"]): r for r in regrades if r["set"] == "example" and r["decoder_model"] == "moonshotai/kimi-k3.1-pro"}
    judged = [r for r in kimi if r["grading"] == "judge"]
    out["kimi.regrade.judged_readings_with_a_blind_regrade"] = [sum((r["question_id"], r["guess"]) in rg for r in judged), len(judged)]
    out["kimi.regrade.recorded_score_matches_release"] = sum(rg[(r["question_id"], r["guess"])]["score"] == r["score"]
                                                             for r in judged if (r["question_id"], r["guess"]) in rg)
    for col in ("regrade_a", "regrade_b"):
        gs = [rg[(r["question_id"], r["guess"])][col] if (r["question_id"], r["guess"]) in rg and r["grading"] == "judge" else r["score"] for r in kimi]
        out[f"kimi.regrade.full_partial_zero.{col}"] = [sum(g == 3.0 for g in gs), sum(0 < g < 3.0 for g in gs), sum(g == 0.0 for g in gs)]
    return out


def claim_values(got: dict) -> dict:
    """The numbers above that CLAIMS.md lists, in the form claims/claims.json stores them."""
    k = got["kimi.full_partial_zero"]
    return {
        "N1": got["kimi.targets"], "N2": k[0], "N3": k[1], "N4": k[2], "N5": got["kimi.zero_reported_reasoning_tokens_and_no_text"],
        "N6": got["kimi.reply_begins_with_guess"], "N7": got["kimi.selected_messages_with_perfect_peer_mean"],
    }


def main() -> int:
    global DATA_OVERRIDE
    if "--data" in sys.argv:
        DATA_OVERRIDE = Path(sys.argv[sys.argv.index("--data") + 1]).resolve()
    got = compute()
    if "--print" in sys.argv:
        print(json.dumps(got, indent=1))
        return 0
    path = HERE / "expected.json"
    if "--write-expected" in sys.argv:
        path.write_text(json.dumps(got, indent=1) + "\n", encoding="utf-8")
        print("wrote", path)
        return 0
    expected = json.loads(path.read_text(encoding="utf-8"))
    bad = [k for k in expected if got.get(k) != expected[k]] + [k for k in got if k not in expected]
    for k in bad:
        print(f"MISMATCH {k}: expected {expected.get(k)}, got {got.get(k)}")
    claims = {c["id"]: c["value"] for c in json.loads((ROOT / "claims" / "claims.json").read_text(encoding="utf-8"))}
    mine = claim_values(got)
    cbad = [k for k, v in mine.items() if k in claims and claims[k] != v]
    missing = [k for k in mine if k not in claims]
    for k in cbad:
        print(f"CLAIM MISMATCH {k}: claims/claims.json has {claims[k]!r}, recomputed {mine[k]!r}")
    if missing:
        print("not in claims/claims.json (not compared): " + ", ".join(missing))
    print(f"no-reasoning: {len(expected) - len([k for k in bad if k in expected])} of {len(expected)} numbers reproduce; "
          f"{len(mine) - len(cbad) - len(missing)} of {len(mine) - len(missing)} claims agree with claims/claims.json")
    return 1 if bad or cbad else 0


if __name__ == "__main__":
    sys.exit(main())
