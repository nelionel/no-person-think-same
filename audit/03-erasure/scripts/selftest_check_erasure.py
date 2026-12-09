#!/usr/bin/env python3
"""Negative control for check_erasure.py: it must exit 0 on the real extract and 1 on each corrupted copy.

Corruptions (each in its own temporary copy, deleted afterwards):
  A  one intact success flipped to failure (pdt-F1-w0100-p000-r1)
  B  one fully erased read marked as a success (pdt-D3-w0250-p100-r3)
  C  one word left visible in the fully erased input of F2-w0025 (all five reads)
Usage: python3 -B scripts/selftest_check_erasure.py [--reads data/erasure_reads.jsonl] [--tmp _work]
"""
import argparse, json, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reads", type=Path, default=HERE.parent / "data" / "erasure_reads.jsonl")
    ap.add_argument("--tmp", type=Path, default=HERE.parent / "_work")
    a = ap.parse_args()
    a.tmp.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in a.reads.open(encoding="utf-8")]
    checker = [sys.executable, "-B", str(HERE / "check_erasure.py"), "--reads"]

    def corrupt_A(rs):
        r = next(r for r in rs if r["read_id"] == "pdt-F1-w0100-p000-r1"); assert r["published_faithful"] == 1
        r["published_faithful"] = 0

    def corrupt_B(rs):
        next(r for r in rs if r["read_id"] == "pdt-D3-w0250-p100-r3")["published_faithful"] = 1

    def corrupt_C(rs):
        for r in rs:
            if r["clue_id"] == "F2-w0025" and r["arm"] == "erased":
                r["clue_as_sent"] = r["clue_as_sent"].replace("___", "person", 1)

    ok = True
    real = subprocess.run(checker + [str(a.reads)], capture_output=True, text=True)
    print(f"real extract: exit {real.returncode} ({real.stdout.strip().splitlines()[-1]})")
    ok &= real.returncode == 0
    d = Path(tempfile.mkdtemp(prefix="selftest-", dir=a.tmp))
    try:
        for name, fn in (("A flip intact success", corrupt_A), ("B erased success", corrupt_B), ("C letter survives", corrupt_C)):
            rs = [dict(r) for r in rows]
            fn(rs)
            p = d / "copy.jsonl"
            with p.open("w", encoding="utf-8") as f:
                for r in rs:
                    f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
            res = subprocess.run(checker + [str(p)], capture_output=True, text=True)
            fails = [l for l in res.stdout.splitlines() if l.startswith("FAIL")]
            print(f"corruption {name}: exit {res.returncode}; {len(fails)} failing line(s)")
            for l in fails:
                print("    " + " ".join(l.split()))
            ok &= res.returncode == 1
    finally:
        shutil.rmtree(d)
    print("SELF-TEST", "PASSED" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
