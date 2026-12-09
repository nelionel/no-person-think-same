#!/usr/bin/env python3
"""Run the whole A1 audit in order:  python3 -B audit/01-decoder-inputs/scripts/run_all.py --repo ~/UniversalSemanticTunneling"""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STEPS = ["scan_runs.py", "scan_results.py", "check_results_clues.py", "check_continuations.py", "prompt_tokens_by_provider.py",
         "check_bear_key_and_templates.py", "svg_inputs.py", "build_deliverables.py", "negative_controls.py"]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    a = ap.parse_args()
    for s in STEPS:
        print("==", s, flush=True)
        subprocess.run([sys.executable, "-B", str(HERE / s), "--repo", a.repo], check=True, stdout=subprocess.DEVNULL)
    print("done")
