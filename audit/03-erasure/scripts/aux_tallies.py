#!/usr/bin/env python3
"""Auxiliary tallies quoted in the audit report that are not produced by the other scripts.

Reads data/erasure_reads.jsonl plus (read-only) files in the checkout. Standard library only.
  T1 hop-level retries per arm: multi-hop reads, failed hops by error type, visible content on failed hops
  T2 cached prompt tokens on endpoint hops
  T3 transport x arm, and erased faithful by transport
  T4 dispatch windows per arm; first/last hop
  T5 erased guesses: string-like, sentence-like, target-word hits, top guesses per target
  T6 read-level and pair-level judge agreement with Cohen's kappa
  T7 full-credit rate by target in docs/preprint/anc/rating-fit-input.csv.gz
  T8 evidence snapshots: noise-jobs.json identity, manual-fidelity.json growth and flips, collector temperature/seed line
  T9 withdrawn letter-masking dispatch: received responses and their guesses
  T10 cross-lane hop files for held records
Usage: python3 -B scripts/aux_tallies.py --repo ~/UniversalSemanticTunneling [--reads data/erasure_reads.jsonl]
"""
import argparse, csv, glob, gzip, hashlib, io, json, re, zipfile
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = "results/short-encodings-followup-20261118"


def kappa(pairs):
    n = len(pairs); o = sum(a == b for a, b in pairs) / n
    pa = sum(a for a, _ in pairs) / n; pb = sum(b for _, b in pairs) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return round(o * n), n, round((o - pe) / (1 - pe), 3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--reads", type=Path, default=HERE.parent / "data" / "erasure_reads.jsonl")
    a = ap.parse_args()
    repo = a.repo.expanduser()
    R = [json.loads(l) for l in a.reads.open(encoding="utf-8")]
    P = [r for r in R if r["arm"] != "archived_clean"]
    out = {}
    # T1
    t1 = {}
    for arm in ("intact", "erased", "partial"):
        S = [r for r in P if r["arm"] == arm]
        failed = [r for r in S if any(h not in ("STOP", "CONTINUATION") for h in r["hop_finish"])]
        kinds = Counter(); visible = 0
        for r in S:
            for h in r["hop_receipts"]:
                d = json.loads((repo / h["path"]).read_bytes())
                if d.get("native_finish_reason") in ("STOP", "CONTINUATION"):
                    continue
                err = d.get("error")
                code = err.get("code") if isinstance(err, dict) else (re.search(r'"code\\?":\s*(\d+)', err).group(1) if isinstance(err, str) and re.search(r'"code\\?":\s*(\d+)', err) else err)
                kinds[f"{d.get('state')}:{code}"] += 1
                visible += bool((d.get("returned_content") or "").strip())
        t1[arm] = {"reads": len(S), "multi_hop": sum(r["n_hops"] > 1 for r in S), "with_failed_hops": len(failed),
                   "failed_hops": sum(kinds.values()), "failed_hop_kinds": dict(kinds), "failed_hops_with_visible_content": visible,
                   "continuation_only": sum(1 for r in S if r["n_hops"] > 1 and r not in failed),
                   "faithful_with_failed_hops": f"{sum(r['published_faithful'] for r in failed)}/{len(failed)}"}
    out["T1_retries"] = t1
    # T2
    cached = Counter()
    for r in P:
        if r["arm"] in ("intact", "erased"):
            for h in r["hop_receipts"]:
                u = json.loads((repo / h["path"]).read_bytes()).get("usage") or {}
                cached[(r["arm"], (u.get("prompt_tokens_details") or {}).get("cached_tokens"))] += 1
    out["T2_cached_tokens_endpoint_hops"] = {f"{k[0]}:{k[1]}": v for k, v in cached.items()}
    # T3
    out["T3_transport"] = {f"{k[0]}:{k[1]}": v for k, v in Counter((r["arm"], r["transport"]) for r in P if r["arm"] != "partial").items()}
    E = [r for r in P if r["arm"] == "erased"]
    out["T3_erased_faithful_by_transport"] = {t: f"{sum(r['published_faithful'] for r in E if r['transport'] == t)}/{sum(1 for r in E if r['transport'] == t)}" for t in sorted({r['transport'] for r in E})}
    # T4
    t4 = {}
    for arm in ("intact", "erased", "partial"):
        S = [r for r in P if r["arm"] == arm]
        t4[arm] = {"first_start": min(r["start"] for r in S), "last_start": max(r["start"] for r in S), "last_end": max(r["end"] for r in S),
                   "mean_completion_tokens": round(sum(r["completion_tokens"] or 0 for r in S) / len(S))}
    out["T4_windows"] = t4
    # T5
    words = ["curie", "penicillin", "fleming", "plato", "einstein", "cleopatra", "darwin", "moon", "evaluation", "3835", "fnud"]
    stringlike = lambda g: bool(re.search(r"[0-9!@#$%^&*_]", g)) or (g.isupper() and len(g) > 1)
    t5 = {"target_word_hits": {w: sum(w in r["guess"].lower() for r in E) for w in words}}
    for cls in ("string", "statement"):
        S = [r for r in E if r["target_class"] == cls]
        t5[cls] = {"n": len(S), "string_like": sum(stringlike(r["guess"]) for r in S), "sentences_gt4_words": sum(len(r["guess"].split()) > 4 for r in S),
                   "distinct": len({(r["target_id"], r["guess"]) for r in S})}
    t5["top_by_target"] = {t: Counter(r["guess"] for r in E if r["target_id"] == t).most_common(5) for t in ("H1", "H2", "H3", "F1", "F2", "D3")}
    t5["grades"] = dict(Counter(r["benchmark_grade"] for r in E))
    out["T5_erased_guesses"] = t5
    # T6
    S = [r for r in R if r["target_class"] == "statement"]
    t6 = {}
    for x, y in (("published_faithful", "judge_A_faithful"), ("published_faithful", "judge_B_faithful"), ("judge_A_faithful", "judge_B_faithful")):
        pairs = {}
        for r in S:
            pairs[(r["target_id"], r["guess_identity"])] = (r[x], r[y])
        t6[f"{x}~{y}"] = {"reads": kappa([(r[x], r[y]) for r in S]),
                          "endpoint_reads": kappa([(r[x], r[y]) for r in S if r["arm"] in ("intact", "erased")]),
                          "distinct_pairs": kappa(list(pairs.values()))}
    t6["reads_with_any_disagreement_by_level"] = dict(Counter(("archived" if r["arm"] == "archived_clean" else r["mask_level"]) for r in S
                                                             if len({r["published_faithful"], r["judge_A_faithful"], r["judge_B_faithful"]}) > 1))
    out["T6_agreement"] = t6
    # T7
    rows = list(csv.DictReader(gzip.open(repo / "docs/preprint/anc/rating-fit-input.csv.gz", "rt")))
    agg = defaultdict(list)
    for r in rows:
        agg[r["question"]].append(float(r["score"]))
    rank = sorted(((q, round(sum(v == 3 for v in vs) / len(vs), 3), len(vs)) for q, vs in agg.items()), key=lambda x: -x[1])
    out["T7_full_credit_rank"] = {"n_scored": len(rows), "targets": len(rank),
                                  "panel": {q: {"rank": i + 1, "full_credit": f, "n": n} for i, (q, f, n) in enumerate(rank) if q in ("H1", "H2", "H3", "F1", "F2", "D3")}}
    # T8
    S8 = repo / STUDY
    snaps = sorted(glob.glob(str(S8 / "github-archive/snapshots/*.zip")), key=lambda p: Path(p).name.split("-")[3])
    cur_plan = (S8 / "noise-jobs.json").read_bytes()
    t8 = []; prev = None
    for z in snaps:
        zf = zipfile.ZipFile(z)
        names = zf.namelist()
        mf = [n for n in names if n.endswith("study/manual-fidelity.json")]
        nj = [n for n in names if n.endswith("study/noise-jobs.json")]
        cp = [n for n in names if n.endswith("study/collect.py")]
        m = json.loads(zf.read(mf[0])) if mf else None
        flips = [k for k in (prev or {}) if m and k in m and prev[k] != m[k]] if prev else []
        t8.append({"snapshot": Path(z).name, "noise_jobs_identical": bool(nj) and zf.read(nj[0]) == cur_plan,
                   "manual_fidelity_entries": len(m) if m else None, "manual_fidelity_positives": sum(m.values()) if m else None,
                   "flips_vs_previous": flips, "collector_carbon_line": [l.strip() for l in zf.read(cp[0]).decode().splitlines() if "temperature" in l] if cp else None})
        prev = m or prev
    out["T8_snapshots"] = t8
    # T9
    L = repo / "results/carbon-masking-2026-11-18/letters"
    got = [json.loads(Path(p).read_bytes()) for p in glob.glob(str(L / "requests/*.json"))]
    out["T9_letters"] = {"requests": len(got), "with_guess": sum(bool(g.get("guess")) for g in got),
                         "guesses": dict(Counter(g["guess"] for g in got if g.get("guess"))),
                         "withdrawn": json.loads((L / "withdrawn.json").read_bytes()).get("reason")}
    # T10
    held = Counter()
    for lane, folder in (("top", S8), ("native", S8 / "native")):
        for p in (folder / "requests").glob("pdt-*.json"):
            d = json.loads(p.read_bytes())
            if d.get("administrative_hold"):
                files = glob.glob(str(folder / "hop-*" / "requests" / (p.stem + ".json"))) + glob.glob(str(folder / "hop-*" / "responses" / (p.stem + "*")))
                held[f"{lane}:{'has_hop_files' if files else 'no_hop_files'}"] += 1
    out["T10_held_records"] = dict(held)
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
