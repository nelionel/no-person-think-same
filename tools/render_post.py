#!/usr/bin/env python3
"""Render README.md from tools/README.tmpl.md, filling every number from the generated numbers (claims/numbers.json).

A template writes a number as {{MacroName}}: the name it has in claims/numbers.json and CLAIMS.md, both written by
tools/paper_numbers.py. So the README cannot state a number that the data do not give.
Announcement drafts under the local, untracked folder _drafts/post/ are rendered the same way when it exists.

    python3 -B tools/render_post.py            # write README.md
    python3 -B tools/render_post.py --check    # fail if README.md is stale or a number is unknown
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def macros() -> dict[str, str]:
    raw = json.loads((ROOT / "claims" / "numbers.json").read_text(encoding="utf-8"))
    out = {}
    for k, value in raw.items():
        s = str(value)
        if "[pending:" in s or len(s) > 60:
            continue  # prose macros and pending markers are not numbers
        out[k] = s
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    table = macros()
    bad, stale = [], []
    for tmpl in sorted((ROOT / "tools").glob("*.tmpl.md")) + sorted((ROOT / "_drafts" / "post").glob("*.tmpl.md")):
        text = tmpl.read_text(encoding="utf-8")

        def fill(m):
            name = m.group(1)
            if name not in table:
                bad.append(f"{tmpl.name}: unknown macro {name}")
                return m.group(0)
            return table[name]
        out = re.sub(r"\{\{([A-Za-z]+)\}\}", fill, text)
        out = out.replace("<!-- rendered-note -->",
                          f"<!-- Rendered by tools/render_post.py from {tmpl.relative_to(ROOT)}. Edit the template, not this file. -->")
        target = (ROOT if tmpl.parent == ROOT / "tools" else tmpl.parent) / tmpl.name.replace(".tmpl.md", ".md")
        if args.check:
            if not target.exists() or target.read_text(encoding="utf-8") != out:
                stale.append(target.name)
        else:
            target.write_text(out, encoding="utf-8")
            words = len(re.sub(r"<!--.*?-->", "", out, flags=re.S).split())
            print(f"{target.relative_to(ROOT)}: {words} words")
    for b in bad:
        print("ERROR " + b)
    if stale:
        print("STALE: " + ", ".join(stale))
    return 1 if bad or stale else 0


if __name__ == "__main__":
    sys.exit(main())
