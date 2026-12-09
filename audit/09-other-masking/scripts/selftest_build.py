#!/usr/bin/env python3
"""Show that build_masking_data.py's integrity checks can fail: rerun its readers on deliberately corrupted inputs.

Corruptions are applied in memory (read_json is wrapped); nothing on disk changes. Each corruption must trip at least
one named check. Writes nothing.
  python3 -B audit/09-other-masking/scripts/selftest_build.py --repo ~/UniversalSemanticTunneling --numeric "<.../outputs>"
"""
import argparse
import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_masking_data as b  # noqa: E402

ORIGINAL_READ = b.read_json


def corrupt(suffix, mutate):
    def reader(path):
        data = ORIGINAL_READ(path)
        if str(path).endswith(suffix):
            data = copy.deepcopy(data)
            mutate(data)
        return data
    return reader


def run(name, suffix, mutate, fn, expect):
    b.CHECKS.clear()
    b.read_json = corrupt(suffix, mutate)
    try:
        fn()
    finally:
        b.read_json = ORIGINAL_READ
    failed = sorted({c["check"] for c in b.CHECKS if not c["ok"] and not c.get("informational")})
    hit = any(e in f for f in failed for e in expect)
    print(f"{'CAUGHT' if hit else 'MISSED'}  {name}: failed checks = {failed}")
    return hit


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--numeric", type=Path, required=True)
    a = ap.parse_args()
    repo, numeric = a.repo.expanduser(), a.numeric.expanduser()
    ok = True

    def change_guess(d):
        d["decoding"]["guess"] = "Marie Curie discovered radium."
    ok &= run("Neon answer file guess altered", "neon-masking-20261125/answers/p045-m05-r01.json", change_guess,
              lambda: b.neon_rows(repo), ["stored guess equals raw provider response", "recorded faithful equals recomputed"])

    def flip_label(rows):
        for r in rows:
            if r["full"] == 1:
                r["full"] = 0
                break
    ok &= run("Neon blind label flipped", "neon-small-perturbations-20261125/semantic-labels.json", flip_label,
              lambda: b.neon_rows(repo), ["recorded faithful equals recomputed"])

    def bump_seed(plan):
        plan["jobs"][0]["seed"] += 1
    ok &= run("Neon registered seed altered", "neon-humanity-v2/plan.json", bump_seed,
              lambda: b.neon_rows(repo), ["receipt seed equals registered seed"])

    def flip_verdict(d):
        d["levels"][1]["samples"][2]["verdict"] = "miss"
    ok &= run("Decimal verdict flipped", "Astra 6.2 high - 50 decimal masks - 2026-11-22 041043.json", flip_verdict,
              lambda: b.decimal_rows(numeric), ["decimal recorded verdict equals recomputed"])

    def carbon_guess(d):
        d["guess"] = "Pierre Curie discovered penicillin."
    ok &= run("Carbon request guess altered", "carbon-masking-2026-11-18/extension/requests/D3-050-4.json", carbon_guess,
              lambda: b.carbon_rows(repo), ["carbon recorded guess equals raw record"])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
