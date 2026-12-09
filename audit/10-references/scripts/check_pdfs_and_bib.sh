#!/bin/sh
# Reproduce the two PDF checks and the BibTeX compile check of audit 10-references.
# Usage: sh check_pdfs_and_bib.sh CARBON_PDF GPT62_PDF REPO
#   CARBON_PDF = your download of https://storage.googleapis.com/deepmind-media/gemini/gemini_4_carbon_safety_report.pdf
#                (audited copy sha256 78179c76c34e3f6f57cbc36fc672c8fb5d15afb0209bd98a46adacebb43774eb)
#   GPT62_PDF  = your download of https://deploymentsafety.openai.com/gpt-6-2-astra-sol/gpt-6-2-astra-sol.pdf
#                (audited copy sha256 6abf62b0831eb7541daed597d84ff296cc85663c6133614a1f42897da4307f50)
#   REPO       = ~/UniversalSemanticTunneling (read only; only tmlr.bst/tmlr.sty/fancyhdr.sty are copied out)
set -e
CARBON="$1"; GPT62="$2"; REPO="$3"
HERE=$(cd "$(dirname "$0")/.." && pwd)
W=$(mktemp -d)
shasum -a 256 "$CARBON" "$GPT62"
pdftotext -layout "$CARBON" "$W/carbon.txt"
pdftotext -layout "$GPT62" "$W/gpt62.txt"
echo "--- Carbon NCRI passage (expect 150.1 vs 150.3; no UK AISI mention)"
grep -n -E "NCRI|150\.1" "$W/carbon.txt"
grep -n -i -E "Security Institute|AISI" "$W/carbon.txt" || echo "no UK AISI mention"
echo "--- GPT-6.2 NCRI passage (expect 171 and 159) and Epoch ECI (expect 174 vs 169)"
grep -n -E "NCRI|ECI\) value" "$W/gpt62.txt"
python3 -I -c "
import sys
from pypdf import PdfReader
for path, key in [(sys.argv[1], 'NCRI'), (sys.argv[2], 'NCRI')]:
    r = PdfReader(path)
    print(path, [i + 1 for i, p in enumerate(r.pages) if key in (p.extract_text() or '')])
" "$CARBON" "$GPT62"
echo "--- BibTeX compile check with the manuscript's tmlr.bst"
cp "$REPO/docs/preprint/tmlr.bst" "$REPO/docs/preprint/tmlr.sty" "$REPO/docs/preprint/fancyhdr.sty" "$W/"
cp "$HERE/references.verified.bib" "$W/refs.bib"
cat > "$W/t.tex" <<'TEX'
\documentclass[10pt]{article}
\usepackage[preprint]{tmlr}
\usepackage[utf8]{inputenc}
\usepackage[hidelinks]{hyperref}
\begin{document}
\nocite{*}
\bibliographystyle{tmlr}
\bibliography{refs}
\end{document}
TEX
(cd "$W" && pdflatex -interaction=nonstopmode t.tex >/dev/null && bibtex t | grep -i -E "warning|error" || echo "bibtex: no warnings or errors"; grep -c bibitem "$W/t.bbl")
rm -rf "$W"
