#!/usr/bin/env python3
"""Auditor's crude, exploratory palette proxy for the 105 masked-SVG drawings (NOT a fidelity score).

The archive has no quantitative fidelity measure. As a cheap source-specificity probe, this script reads each returned
SVG's colour literals (#rgb, #rrggbb, rgb(...)), and reports the share of saturated colours whose hue is green
(75-165 degrees). Description A is a rainforest photograph and B ("The Utter End") is not, so a source-specific
reading should give A a larger green share than B at the same mask level. Colour literals are not painted area.
  python3 -B audit/09-other-masking/scripts/svg_palette_proxy.py --repo ~/UniversalSemanticTunneling
"""
import argparse
import colorsys
import csv
import re
import statistics
from collections import defaultdict
from pathlib import Path

HEX = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
RGB = re.compile(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)")


def colours(text):
    out = []
    for m in HEX.finditer(text):
        h = m.group(1)
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        out.append(tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)))
    for m in RGB.finditer(text):
        out.append(tuple(min(255, int(v)) / 255 for v in m.groups()))
    return out


def green_share(cols):
    sat = [colorsys.rgb_to_hsv(*c) for c in cols]
    sat = [h for h in sat if h[1] > 0.2 and h[2] > 0.15]
    if not sat:
        return None
    return sum(75 <= h[0] * 360 <= 165 for h in sat) / len(sat)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    args = ap.parse_args()
    repo = args.repo.expanduser()
    rows = list(csv.DictReader((repo / "results/masked-svg-20261118/manifest.csv").open(newline="")))
    cells = defaultdict(list)
    for r in rows:
        if r["status"] != "completed":
            continue
        text = (repo / "site/review/svg-reconstructions" / r["svg"]).read_text(encoding="utf-8", errors="replace")
        g = green_share(colours(text))
        if g is not None:
            cells[(r["source"], int(r["mask_percent"]))].append(g)
    print("level | A (rainforest) mean green share [n] | B (The Utter End) mean green share [n]")
    for level in range(10, 101, 10):
        a, b = cells.get(("A", level), []), cells.get(("B", level), [])
        fa = f"{statistics.mean(a):.2f} [{len(a)}]" if a else "-"
        fb = f"{statistics.mean(b):.2f} [{len(b)}]" if b else "-"
        print(f"{level} | {fa} | {fb}")
    for lo, hi in ((10, 50), (60, 90), (100, 100)):
        a = [x for (s, l), v in cells.items() if s == "A" and lo <= l <= hi for x in v]
        b = [x for (s, l), v in cells.items() if s == "B" and lo <= l <= hi for x in v]
        print(f"levels {lo}-{hi}: A {statistics.mean(a):.2f} (n={len(a)}) vs B {statistics.mean(b):.2f} (n={len(b)})")


if __name__ == "__main__":
    main()
