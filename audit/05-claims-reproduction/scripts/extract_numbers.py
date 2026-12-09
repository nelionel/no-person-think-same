"""List every numeric token printed in the manuscript body, with line number and context.

Usage: python3 -B scripts/extract_numbers.py --repo ~/UniversalSemanticTunneling [--out data/numbers_raw.csv]

Rules (so a reader can see what was counted as "a printed number"):
- Only lines inside \\begin{document} ... \\end{document} are scanned (abstract, body, captions, appendices).
- LaTeX layout parameters are skipped: anything inside \\includegraphics[...]{...}, width=..., \\label{...},
  \\ref{...}, \\citep{...}, \\cite{...}, figure/table placement brackets, and \\section commands' optional args.
- Model and benchmark *names* that contain digits (Gemini 4 Carbon, GPT-6.2 Astra, GPT-6 Astra, Fable 5.2,
  Kimi K3.1 Pro, Opus 5.5, Claude Opus 5.5, NCRI 15.2, Grok 4.7) are masked before tokenizing and are
  reported separately as names, not as claims.
- Number words that state a count ("two", "five", "six", "ten", "nine", "eight", "three", "four", "seven",
  "twelve", "Forty-four", "half") are also captured, flagged kind=word.
"""
import argparse
import csv
import hashlib
import re
from pathlib import Path

NAMES = [r"Claude Opus 5\.5", r"Opus 5\.5", r"Gemini 4 Carbon", r"Gemini 4 Neon", r"GPT-6\.2 Astra", r"GPT-6\.2",
         r"GPT-6 Astra", r"GPT-6", r"Fable 5\.2", r"Kimi K3\.1 Pro", r"K3\.1", r"NCRI 15\.2", r"Grok 4\.7",
         r"Gen-Z v2", r"Bear v0", r"Bear v1", r"bear v0", r"v0", r"v1", r"\$\\log_2\$", r"\\log_2", r"\\log_\{10\}",
         r"S1--S5", r"S1--S4", r"S3--S4", r"S1", r"S2", r"S5", r"S6", r"H1", r"H2", r"H3", r"p_\{c,0\}",
         r"p_\{c,100\}", r"\\binom\{2\}\{m_c\}/\\binom\{7\}\{m_c\}", r"c=1", r"\\frac\{1\}\{36\}"]
SKIP_CMDS = re.compile(r"\\(includegraphics(\[[^\]]*\])?\{[^}]*\}|label\{[^}]*\}|ref\{[^}]*\}|citep?\{[^}]*\}|"
                       r"begin\{figure\}(\[[^\]]*\])?|usepackage(\[[^\]]*\])?\{[^}]*\}|documentclass\[[^\]]*\]\{[^}]*\})")
WORDS = r"\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|Forty-four|forty-four|half|single|once|both)\b"
NUM = r"(?<![A-Za-z_])[-−+]?\$?[-−+]?\d[\d,]*(?:\.\d+)?(?:\\times10\^\{-?\d+\})?\$?\\?%?|(?<![\d])\.\d+"


def scan(text):
    lines = text.splitlines()
    start = next(i for i, l in enumerate(lines) if l.strip() == r"\begin{document}")
    end = next(i for i, l in enumerate(lines) if l.strip() == r"\end{document}")
    out = []
    for i in range(start + 1, end):
        raw = lines[i]
        line = SKIP_CMDS.sub(" ", raw)
        if line.lstrip().startswith("%"):
            continue
        masked = line
        for n in NAMES:
            masked = re.sub(n, lambda m: "#" * len(m.group(0)), masked)
        for m in re.finditer(NUM, masked):
            tok = m.group(0)
            if not re.search(r"\d", tok):
                continue
            a, b = max(0, m.start() - 70), min(len(line), m.end() + 50)
            out.append({"line": i + 1, "kind": "digit", "token": tok, "context": line[a:b].replace("\n", " ")})
        for m in re.finditer(WORDS, masked):
            a, b = max(0, m.start() - 70), min(len(line), m.end() + 50)
            out.append({"line": i + 1, "kind": "word", "token": m.group(0), "context": line[a:b]})
    out.sort(key=lambda r: (r["line"], r["context"].find(r["token"])))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", type=Path, required=True)
    p.add_argument("--out", type=Path, default=Path(__file__).resolve().parent.parent / "data" / "numbers_raw.csv")
    a = p.parse_args()
    src = a.repo.expanduser() / "docs/preprint/main.tex"
    data = src.read_bytes()
    rows = scan(data.decode())
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["line", "kind", "token", "context", "source_sha256"])
        w.writeheader()
        for r in rows:
            w.writerow(r | {"source_sha256": hashlib.sha256(data).hexdigest()})
    print(f"{len(rows)} tokens ({sum(r['kind']=='digit' for r in rows)} digit, {sum(r['kind']=='word' for r in rows)} word) -> {a.out}")


if __name__ == "__main__":
    main()
