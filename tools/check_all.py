#!/usr/bin/env python3
"""Run every check in the repository and print one summary table. Exit code 1 if anything fails.

    python3 -B tools/check_all.py            # the data checks (seconds to a minute)
    python3 -B tools/check_all.py --all      # also the harness tests, the site's engine tests and the slow re-fits

What runs:
  data integrity    every file under data/ matches the sha256 recorded in data/MANIFEST.json
  data dictionary   tools/check_data_dictionary.py: data/README.md describes every data file and every column
  claims numbers    tools/paper_numbers.py --check: claims/numbers.json, tables and CLAIMS.md are current
  robust ratings    tools/check_robust_ratings.py: a refit from data/ gives data/analysis/robust/ratings.csv (0.011 points),
                    and tools/robust_readme.py --check: its README.md is what the tables give
  evaluations       evals/<id>/check.py for every evaluation folder that has one
  issues            tools/build_issues.py --check: KNOWN_ISSUES.md matches audit/*/findings.json
  readme numbers    tools/render_post.py --check: README.md carries the current generated numbers
  site numbers      tools/build_site_charts.py --check: the website's plots and core data are drawn from current data
  review packets    tools/build_packets.py --check: evals/*/packet.md are current
  (--all) harness   the game harness's own offline tests
  (--all) site      the browser game engine against the harness's recorded prompts and cleaning
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

if sys.version_info < (3, 11):
    sys.exit(f"tools/check_all.py needs Python 3.11 or later; this is {sys.version.split()[0]}")
for _module in ("numpy", "scipy"):
    try:
        __import__(_module)
    except ImportError:
        sys.exit(f"tools/check_all.py needs numpy and scipy, and {_module} is missing: python3 -m pip install numpy scipy")

ROOT = Path(__file__).resolve().parent.parent


def run(cmd: list[str], cwd: Path = ROOT, timeout: int = 1800) -> tuple[bool, str]:
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, "timed out"
    tail = (p.stdout.strip().splitlines() or p.stderr.strip().splitlines() or [""])[-1]
    return p.returncode == 0, tail[:110]


def manifest() -> tuple[bool, str]:
    path = ROOT / "data" / "MANIFEST.json"
    if not path.exists():
        return False, "data/MANIFEST.json is missing (run tools/build_manifest.py)"
    m = json.loads(path.read_text(encoding="utf-8"))
    bad = []
    for rel, meta in m["files"].items():
        f = ROOT / rel
        if not f.exists():
            bad.append(f"missing {rel}")
            continue
        h = hashlib.sha256()
        with f.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        if h.hexdigest() != meta["sha256"]:
            bad.append(f"changed {rel}")
    listed = set(m["files"])
    extra = [str(p.relative_to(ROOT)) for p in (ROOT / "data").rglob("*")
             if p.is_file() and p.name not in ("MANIFEST.json", ".DS_Store") and str(p.relative_to(ROOT)) not in listed]
    bad += [f"unlisted {x}" for x in extra]
    return (not bad), (f"{len(m['files'])} files match" if not bad else "; ".join(bad[:3]) + (" ..." if len(bad) > 3 else ""))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    py = [sys.executable, "-B"]
    results: list[tuple[str, bool, str, float]] = []

    def record(name: str, fn) -> None:
        t = time.time()
        ok, note = fn()
        results.append((name, ok, note, time.time() - t))

    record("data integrity", manifest)
    record("data dictionary", lambda: run(py + ["tools/check_data_dictionary.py"]))
    record("claims numbers", lambda: run(py + ["tools/paper_numbers.py", "--check"]))
    record("robust ratings", lambda: run(py + ["tools/check_robust_ratings.py"]))
    record("robust readme", lambda: run(py + ["tools/robust_readme.py", "--check"]))
    for check in sorted((ROOT / "evals").glob("*/check.py")):
        cmd = py + [str(check.relative_to(ROOT))]
        if args.all and check.parent.name == "same-developer":
            cmd.append("--full")
        record(f"evals/{check.parent.name}", lambda c=cmd: run(c))
    for check in sorted((ROOT / "audit").glob("*/scripts/check_release.py")):
        record(f"audit/{check.parents[1].name}", lambda c=check: run(py + [str(c.relative_to(ROOT))]))
    if (ROOT / "tools" / "build_issues.py").exists():
        record("known issues", lambda: run(py + ["tools/build_issues.py", "--check"]))
    record("readme numbers", lambda: run(py + ["tools/render_post.py", "--check"]))
    if (ROOT / "tools" / "build_site_charts.py").exists():
        record("site numbers", lambda: run(py + ["tools/build_site_charts.py", "--check"]))
    if (ROOT / "tools" / "build_packets.py").exists():
        record("review packets", lambda: run(py + ["tools/build_packets.py", "--check"]))
    if args.all:
        record("harness tests", lambda: run(py + ["-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=ROOT / "harness"))
        if shutil.which("node") and (ROOT / "site" / "play" / "tests").exists():
            record("site engine tests", lambda: run(["node", "--test"], cwd=ROOT / "site" / "play"))
        else:
            results.append(("site engine tests", True, "skipped: node or site/play/tests not found", 0.0))

    width = max(len(r[0]) for r in results)
    print()
    for name, ok, note, secs in results:
        print(f"  {'ok  ' if ok else 'FAIL'}  {name:<{width}}  {secs:6.1f}s  {note}")
    failed = [r[0] for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)} of {len(results)} checks passed" + (": FAILED " + ", ".join(failed) if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
