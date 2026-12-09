"""Check 5, step 2 (and part of check 6): agreement between the recorded judge grades and two blind re-grades.

Usage:  python3 -B scripts/regrade_stats.py --repo ~/UniversalSemanticTunneling

Inputs: data/regrade/key.json (from build_sample.py) and data/regrade/grades_A.tsv, grades_B.tsv
(the two blind graders' files, copied unchanged from their isolated folders).
Writes data/regrade_sample.csv and data/regrade_stats.json.
"""
import csv
import json
import random
from collections import Counter, defaultdict

from common import DATA, WORK, args_with_repo, grade_band, lab, load_questions, sha256_file

GRADES = [0, 0.5, 1, 1.5, 2, 2.5, 3]


def qwk(a, b):
    """Quadratic-weighted kappa on the seven half-point grades."""
    k = len(GRADES)
    idx = {g: i for i, g in enumerate(GRADES)}
    n = len(a)
    if n == 0:
        return None
    O = [[0.0] * k for _ in range(k)]
    for x, y in zip(a, b):
        O[idx[x]][idx[y]] += 1
    ra = [sum(O[i]) for i in range(k)]
    rb = [sum(O[i][j] for i in range(k)) for j in range(k)]
    num = den = 0.0
    for i in range(k):
        for j in range(k):
            w = (i - j) ** 2 / (k - 1) ** 2
            num += w * O[i][j]
            den += w * ra[i] * rb[j] / n
    return None if den == 0 else 1 - num / den


def stats(rows, x, y, weight=None):
    if not rows:
        return {"n": 0}
    w = [r[weight] if weight else 1.0 for r in rows]
    W = sum(w)
    d = [r[y] - r[x] for r in rows]
    return {
        "n": len(rows),
        "exact_agreement": round(sum(wi for wi, di in zip(w, d) if di == 0) / W, 4),
        "within_0.5": round(sum(wi for wi, di in zip(w, d) if abs(di) <= 0.5) / W, 4),
        "mean_signed_diff_(second_minus_first)": round(sum(wi * di for wi, di in zip(w, d)) / W, 4),
        "mean_abs_diff": round(sum(wi * abs(di) for wi, di in zip(w, d)) / W, 4),
        "qwk": None if weight else (round(qwk([r[x] for r in rows], [r[y] for r in rows]), 4)
                                    if qwk([r[x] for r in rows], [r[y] for r in rows]) is not None else None),
        "n_diff_ge_1": sum(1 for di in d if abs(di) >= 1),
    }


def boot_ci(rows, fn, B=2000, seed=7):
    rng = random.Random(seed)
    vals = []
    for _ in range(B):
        s = [rows[rng.randrange(len(rows))] for _ in rows]
        v = fn(s)
        if v is not None:
            vals.append(v)
    vals.sort()
    return [round(vals[int(0.025 * len(vals))], 4), round(vals[int(0.975 * len(vals)) - 1], 4)]


def main():
    a = args_with_repo(__doc__).parse_args()
    repo = a.repo.expanduser().resolve()
    qs = load_questions(repo)
    key = json.loads((DATA / "regrade/key.json").read_text())
    grades = {}
    for x in ("A", "B"):
        with open(DATA / f"regrade/grades_{x}.tsv", encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                grades.setdefault(r["item_id"], {})[x] = (float(r["grade"]), r["reason"])
    srcsha = {}
    with open(DATA / "source_sha256.csv") as f:
        for r in csv.DictReader(f):
            srcsha[r["path"]] = r["sha256"]
    rows = []
    for it in key["items"]:
        g = grades[it["item_id"]]
        r = dict(it)
        r["A"], r["reason_A"] = g["A"]
        r["B"], r["reason_B"] = g["B"]
        r["blind_mean"] = (r["A"] + r["B"]) / 2
        r["recorded"] = float(r["recorded"])
        r["band"] = grade_band(r["recorded"])
        r["dec_lab"] = lab(r.get("dec_model"))
        r["secret"] = qs[r["qid"]]["secret"]
        rows.append(r)
    S = [r for r in rows if r["set"] == "sample"]
    E = [r for r in rows if r["set"] == "example"]
    out = {"n_sample": len(S), "n_examples": len(E)}
    for name, R in (("sample", S), ("examples", E)):
        res = {}
        res["recorded_vs_A"] = stats(R, "recorded", "A")
        res["recorded_vs_B"] = stats(R, "recorded", "B")
        res["A_vs_B"] = stats(R, "A", "B")
        res["recorded_vs_blind_mean_rounded_down"] = None
        if name == "sample":
            res["recorded_vs_A_population_weighted"] = stats(R, "recorded", "A", weight="weight")
            res["recorded_vs_B_population_weighted"] = stats(R, "recorded", "B", weight="weight")
            res["A_vs_B_population_weighted"] = stats(R, "A", "B", weight="weight")
            for fld in ("A", "B"):
                res[f"qwk_recorded_vs_{fld}_95ci"] = boot_ci(R, lambda s, fld=fld: qwk([r["recorded"] for r in s], [r[fld] for r in s]))
                res[f"mean_diff_{fld}_minus_recorded_95ci"] = boot_ci(R, lambda s, fld=fld: sum(r[fld] - r["recorded"] for r in s) / len(s))
        by_kind, by_band, by_kb = {}, {}, {}
        for k in ("word", "statement", "list", "string", "question"):
            sub = [r for r in R if r["kind"] == k]
            if sub:
                by_kind[k] = {"vs_A": stats(sub, "recorded", "A"), "vs_B": stats(sub, "recorded", "B"), "A_vs_B": stats(sub, "A", "B")}
        for b in ("0", "0.5-1", "1.5-2", "2.5", "3"):
            sub = [r for r in R if r["band"] == b]
            if sub:
                by_band[b] = {"vs_A": stats(sub, "recorded", "A"), "vs_B": stats(sub, "recorded", "B"), "A_vs_B": stats(sub, "A", "B")}
        res["by_kind"], res["by_band"] = by_kind, by_band
        # confusion of recorded band vs blind-mean band
        conf = Counter((r["band"], grade_band(r["blind_mean"]) if r["blind_mean"] in GRADES else grade_band(r["blind_mean"] - 0.25)) for r in R)
        res["band_confusion_recorded_x_blindmean"] = {f"{k[0]} -> {k[1]}": v for k, v in sorted(conf.items())}
        # agreement on full credit (grade 3) as a binary outcome
        for fld in ("A", "B"):
            tp = sum(1 for r in R if r["recorded"] == 3 and r[fld] == 3)
            fp = sum(1 for r in R if r["recorded"] == 3 and r[fld] != 3)
            fn = sum(1 for r in R if r["recorded"] != 3 and r[fld] == 3)
            res[f"full_credit_{fld}"] = {"recorded3_and_blind3": tp, "recorded3_blind_not3": fp, "recorded_not3_blind3": fn}
        out[name] = res
    # ---- check 6: does the recorded judge favour Claude-family decoders relative to the blind re-grade? ----
    fam = {}
    for name, R in (("sample", S), ("examples", E)):
        g = defaultdict(list)
        for r in R:
            g["Anthropic" if r["dec_lab"] == "Anthropic" else "other"].append(r)
        res = {}
        for k, sub in g.items():
            res[k] = {"n": len(sub),
                      "mean_recorded_minus_blindmean": round(sum(r["recorded"] - r["blind_mean"] for r in sub) / len(sub), 4),
                      "mean_recorded_minus_A": round(sum(r["recorded"] - r["A"] for r in sub) / len(sub), 4),
                      "mean_recorded_minus_B": round(sum(r["recorded"] - r["B"] for r in sub) / len(sub), 4)}
        if "Anthropic" in g and "other" in g:
            def gap(s):
                an = [r["recorded"] - r["blind_mean"] for r in s if r["dec_lab"] == "Anthropic"]
                ot = [r["recorded"] - r["blind_mean"] for r in s if r["dec_lab"] != "Anthropic"]
                if not an or not ot:
                    return None
                return sum(an) / len(an) - sum(ot) / len(ot)
            res["difference_Anthropic_minus_other"] = round(gap(R), 4)
            res["difference_95ci_bootstrap"] = boot_ci(R, gap)
        by_lab = defaultdict(list)
        for r in R:
            by_lab[r["dec_lab"] or "unknown"].append(r["recorded"] - r["blind_mean"])
        res["by_decoder_lab"] = {k: {"n": len(v), "mean_recorded_minus_blindmean": round(sum(v) / len(v), 4)} for k, v in by_lab.items()}
        fam[name] = res
    out["family_check"] = fam
    # ---- every case that differs by 1.0 or more ----
    big = []
    for r in rows:
        if abs(r["A"] - r["recorded"]) >= 1 or abs(r["B"] - r["recorded"]) >= 1:
            big.append({k: r.get(k) for k in ("item_id", "set", "example", "run", "game_id", "qid", "secret", "guess",
                                              "recorded", "why", "A", "reason_A", "B", "reason_B", "dec_model")})
    out["cases_diff_ge_1"] = big
    out["n_cases_diff_ge_1"] = {"sample": sum(1 for b in big if b["set"] == "sample"),
                                "examples": sum(1 for b in big if b["set"] == "example"),
                                "both_graders_ge_1_sample": sum(1 for r in S if abs(r["A"] - r["recorded"]) >= 1 and abs(r["B"] - r["recorded"]) >= 1),
                                "both_graders_ge_1_examples": sum(1 for r in E if abs(r["A"] - r["recorded"]) >= 1 and abs(r["B"] - r["recorded"]) >= 1)}
    (DATA / "regrade_stats.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    cols = ["item_id", "set", "example", "run", "game_id", "version", "kind", "qid", "secret", "guess", "recorded",
            "recorded_why", "grade_A", "reason_A", "grade_B", "reason_B", "stratum", "weight", "enc_model", "enc_effort",
            "dec_model", "dec_effort", "eval_prompt_sha256", "eval_row_id", "src", "plan_sha256", "decodings_sha256",
            "evaluations_sha256"]
    with open(DATA / "regrade_sample.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in sorted(rows, key=lambda r: r["item_id"]):
            run = r.get("run")
            w.writerow([r["item_id"], r["set"], r.get("example", ""), run or "", r.get("game_id", ""), r.get("version", ""),
                        r["kind"], r["qid"], r["secret"], r["guess"], r["recorded"], r.get("why", ""), r["A"], r["reason_A"],
                        r["B"], r["reason_B"], r.get("stratum", ""), round(r["weight"], 4) if r.get("weight") else "",
                        r.get("enc_model", ""), r.get("enc_effort", ""), r.get("dec_model", ""), r.get("dec_effort", ""),
                        r.get("eval_prompt", ""), r.get("eval_row", ""), r.get("src", ""),
                        srcsha.get(f"runs/{run}/plan.jsonl", "") if run else "",
                        srcsha.get(f"runs/{run}/decodings.jsonl", "") if run else "",
                        srcsha.get(f"runs/{run}/evaluations.jsonl", "") if run else ""])
    brief = {k: v for k, v in out.items() if k not in ("cases_diff_ge_1",)}
    print(json.dumps(brief, indent=1, ensure_ascii=False)[:12000])


if __name__ == "__main__":
    main()
