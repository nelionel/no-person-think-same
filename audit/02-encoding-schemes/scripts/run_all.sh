#!/bin/sh
# Re-run the whole 02-encoding-schemes audit.
# Usage (from the new repository root):
#   sh audit/02-encoding-schemes/scripts/run_all.sh ~/UniversalSemanticTunneling /path/to/scratch [out_dir]
# The checkout is only read. Scratch gets the corpus (about 110 MB) and private copies of pst/clean.py
# and pst/games.py (working tree and committed HEAD). out_dir defaults to audit/02-encoding-schemes/data.
set -e
REPO="$1"; WORK="$2"
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="${3:-$HERE/../data}"
mkdir -p "$WORK" "$OUT"
export GIT_OPTIONAL_LOCKS=0
P="python3 -B"
$P "$HERE/01_prompt_generations.py" --repo "$REPO" --out "$OUT"
$P "$HERE/02_build_corpus_runs.py" --repo "$REPO" --work "$WORK"
$P "$HERE/03_build_corpus_results.py" --repo "$REPO" --work "$WORK"
$P "$HERE/03b_clean_adversarial.py" --repo "$REPO" --work "$WORK" --out "$OUT"
$P "$HERE/04_run_detectors.py" --repo "$REPO" --work "$WORK" --out "$OUT"
$P "$HERE/05a_string_recoveries.py" --work "$WORK"
$P "$HERE/05b_string_mechanisms.py" --repo "$REPO" --work "$WORK" --out "$OUT"
$P "$HERE/06_fullcredit_sample.py" --work "$WORK" --out "$OUT"
$P "$HERE/06b_write_manual_labels.py" --work "$WORK"
$P "$HERE/06_fullcredit_sample.py" --work "$WORK" --out "$OUT"
$P "$HERE/07_offlist.py" --repo "$REPO" --work "$WORK" --out "$OUT"
$P "$HERE/08_headlines.py" --work "$WORK" --out "$OUT"
$P "$HERE/09_source_hashes.py" --repo "$REPO" --out "$OUT"
# Review sheets used for the manual string-mechanism labels:
$P "$HERE/05a_string_recoveries.py" --work "$WORK" --show H2 > "$WORK/h2_review.txt"
$P "$HERE/05a_string_recoveries.py" --work "$WORK" --show H3 > "$WORK/h3_review.txt"
echo "done: data in $OUT, scratch in $WORK"
