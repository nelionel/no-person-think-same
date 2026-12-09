"""Negative controls: show that each verification used in this audit fails on a deliberately broken input.

Usage: python3 -B scripts/negative_controls.py --repo ~/UniversalSemanticTunneling [--work <dir>] [--out data/negative_controls.json]

All perturbations happen on copies inside --work (default: audit/05-claims-reproduction/_work/negctl), never in the
checkout. Each control records the exit status and the last line of stderr; 'detected' means the check failed.
"""
import argparse
import csv
import gzip
import io
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUTDIR = HERE.parent


def run(cmd, cwd, env=None):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env)
    tail = (p.stderr.strip().splitlines() or [""])[-1][:300]
    return p.returncode, tail, p.stdout[-300:]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--work", type=Path, default=OUTDIR / "_work" / "negctl")
    ap.add_argument("--out", type=Path, default=OUTDIR / "data" / "negative_controls.json")
    a = ap.parse_args()
    repo = a.repo.expanduser().resolve()
    work = a.work
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    results = []
    env = {"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "PATH": "/usr/bin:/bin:/usr/local/bin:/Library/Frameworks/Python.framework/Versions/3.13/bin"}

    def fresh(name):
        d = work / name
        shutil.copytree(repo / "docs/preprint/anc", d / "anc", ignore=shutil.ignore_patterns("__pycache__", "art", "avatars", "*.zip"))
        return d

    def control(name, perturb, script, args=()):
        d = fresh(name)
        what = perturb(d / "anc")
        code, tail, _ = run([sys.executable, "-B", f"anc/{script}", *args], d, env)
        results.append({"control": name, "perturbation": what, "check": f"anc/{script}", "exit": code, "stderr_tail": tail, "detected": code != 0})

    def p_lex(anc):
        f = anc / "lexical-control.json"; d = json.loads(f.read_bytes()); d["rows"][0]["faithful"] = 1 - d["rows"][0]["faithful"]
        f.write_text(json.dumps(d)); return "flipped faithful on one of 252 endpoint rows"
    def p_align(anc):
        f = anc / "target-alignment.json"; d = json.loads(f.read_bytes())
        r = next(r for r in d["rows"] if r["target"] in r["recognized"]); r["recognized"] = []
        f.write_text(json.dumps(d)); return "removed the matcher acceptance of one matched guess"
    def p_ratings(anc):
        f = anc / "rating-fit-input.csv.gz"; rows = list(csv.DictReader(io.StringIO(gzip.decompress(f.read_bytes()).decode())))
        n = 0
        for r in rows:
            if r["grid"] == "low" and r["encoder"] == "anthropic/claude-fable-5.2" and n < 20:
                r["score"] = "0.0"; n += 1
        s = io.StringIO(); w = csv.DictWriter(s, fieldnames=list(rows[0].keys()), lineterminator="\n"); w.writeheader(); w.writerows(rows)
        f.write_bytes(gzip.compress(s.getvalue().encode())); return "set 20 of Fable 5.2's low-grid writer scores to 0"
    def p_evidence(anc):
        f = anc / "evidence.json"; d = json.loads(f.read_bytes()); d["main"]["outcomes"]["played"] += 1
        f.write_text(json.dumps(d, ensure_ascii=False)); return "played outcomes +1"
    def p_kimi(anc):
        f = anc / "kimi-depth.json"; d = json.loads(f.read_bytes()); d["cases"][0]["score"] = 3.0 if d["cases"][0]["score"] != 3.0 else 0.0
        f.write_text(json.dumps(d)); return "changed one Kimi grade"
    def p_ext(anc):
        f = anc / "external-indices.json"; d = json.loads(f.read_bytes())
        m = next(m for m in d["models"] if m["ncri"] is not None); m["ncri"] += 5
        f.write_text(json.dumps(d)); return "NCRI of one model +5"
    def p_astra(anc):
        f = anc / "astra-requests.json"; d = json.loads(f.read_bytes()); d["calls"].pop(0)
        f.write_text(json.dumps(d)); return "dropped one of 1,584 Astra calls"

    control("lexical_control", p_lex, "lexical_control.py")
    control("target_alignment", p_align, "target_alignment.py")
    control("ratings_point_fit", p_ratings, "ratings.py", ("--draws", "0"))
    control("check_results", p_evidence, "check_results.py")
    control("kimi_depth", p_kimi, "kimi_depth.py")
    control("indices", p_ext, "indices.py")
    control("astra_requests", p_astra, "astra_requests.py")

    # this audit's own claims auto-check
    d = work / "claims"
    d.mkdir()
    src = (HERE / "build_claims.py").read_text()
    broken = src.replace('"28,469", A["assigned_readings"], 28469,', '"28,469", A["assigned_readings"], 28470,', 1)
    assert broken != src
    (d / "build_claims_broken.py").write_text(broken.replace('D = Path(__file__).resolve().parent.parent / "data"', f'D = Path({str(OUTDIR / "data")!r})'))
    # write outputs of the broken copy elsewhere: it raises before writing
    code, tail, _ = run([sys.executable, "-B", str(d / "build_claims_broken.py"), "--repo", str(repo)], d, env)
    results.append({"control": "claims_auto_check", "perturbation": "printed 28,469 replaced by 28,470 in one row",
                    "check": "scripts/build_claims.py auto-check", "exit": code, "stderr_tail": tail, "detected": code != 0})

    # this audit's calibration matcher consistency check, on a fake repo with one corrupted guess
    fr = work / "fakerepo"
    (fr / "runs/calibration-20261117").mkdir(parents=True)
    (fr / "questions").mkdir()
    shutil.copy(repo / "questions/rubric_v0.jsonl", fr / "questions/rubric_v0.jsonl")
    rows = list(csv.DictReader((repo / "runs/calibration-20261117/games.csv").open(encoding="utf-8-sig")))
    elig = [r for r in rows if r["version"] == "person-do-thing" and r["kind"] == "word" and r["outcome"] == "played"
            and r["encoder_model"].split("/")[0] != r["decoder_model"].split("/")[0]]
    labels = {}
    for r in elig:
        labels.setdefault((r["decoder_model"], r["encoder_model"].split("/")[0]), set()).add(r["question_id"])
    # corrupt a matched guess that sits inside a retained stratum (>= 2 target labels)
    r = next(r for r in elig if r["method"] == "exact" and len(labels[(r["decoder_model"], r["encoder_model"].split("/")[0])]) >= 2)
    r["guess"] = "photosynthesis"
    with (fr / "runs/calibration-20261117/games.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    out = work / "cal_broken.json"
    code, tail, _ = run([sys.executable, "-B", str(HERE / "recount_calibration.py"), "--repo", str(fr), "--out", str(out)], work, env)
    res = json.loads(out.read_bytes())
    results.append({"control": "calibration_matcher", "perturbation": "one exact-matched cross-developer guess replaced by 'photosynthesis'",
                    "check": "scripts/recount_calibration.py matcher-vs-recorded-method and C3 counts", "exit": code,
                    "matcher_disagreements": res["C3"]["matcher_disagreements_with_recorded_method"],
                    "observed_matches": res["C3"]["reader_and_writer_lab"]["observed"],
                    "detected": res["C3"]["matcher_disagreements_with_recorded_method"] > 0 and res["C3"]["reader_and_writer_lab"]["observed"] != 58})

    # this audit's independent refit: a mis-specified penalty (20 instead of 30 rating points) must stop matching
    import importlib.util
    import numpy as np
    spec = importlib.util.spec_from_file_location("refit_ratings", HERE / "refit_ratings.py")
    rr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rr)
    rows_l = rr.played(rr.read_games(repo / "runs/lowgrid-20261117/games.csv"))
    arch = rr.archived(repo / "runs/lowgrid-20261117/ratings.csv")
    diffs = {}
    for sd in (30, 20):
        pan = rr.Panel(rows_l)
        n, k = pan.n, pan.k
        pan.P[:2 * n, :2 * n] = np.eye(2 * n) / sd ** 2
        pan.P[2 * n:2 * n + k, 2 * n:2 * n + k] = (np.eye(k) - np.ones((k, k)) / k) / sd ** 2
        th, _ = pan.fit()
        rat, _, _ = pan.ratings(th)
        diffs[sd] = max(abs(rat[m][role] - arch[m][role]) for m in rat for role in ("enc", "dec", "pst")
                        if rat[m][role] is not None and arch.get(m, {}).get(role) is not None)
    results.append({"control": "refit_penalty_scale", "perturbation": "Gaussian penalty scale 20 instead of 30",
                    "check": "scripts/refit_ratings.py vs runs/lowgrid-20261117/ratings.csv (max |diff|)",
                    "max_abs_diff_sd30": diffs[30], "max_abs_diff_sd20": diffs[20], "detected": diffs[20] > 0.1 >= diffs[30]})

    a.out.write_text(json.dumps({"controls": results, "all_detected": all(r["detected"] for r in results)}, indent=1) + "\n")
    print(json.dumps(results, indent=1))
    shutil.rmtree(work)


if __name__ == "__main__":
    main()
