#!/usr/bin/env python3
"""Save an audit report that an agent returned as text.

The audit agents could not write their own REPORT.md: the harness hands a sub-agent's report back to the
orchestrating session as text. This helper finds that text (in a plain-text file, or as the longest string
containing the marker inside a JSON-lines transcript), cuts it from the marker to the end, optionally puts a
title line in front, and writes it into the audit folder. The report's wording is not changed.

    python3 -B tools/_internal/save_agent_report.py <file> "<marker: first words of the report>" audit/NN-name ["# Title to prepend"]
"""
import json
import sys
from pathlib import Path

src, marker, folder = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
title = sys.argv[4] if len(sys.argv) > 4 else None
raw = src.read_text(encoding="utf-8", errors="replace")
best = None
if raw.lstrip().startswith("{"):
    def walk(o):
        global best
        if isinstance(o, str):
            if marker in o and (best is None or len(o) > len(best)):
                best = o
        elif isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    for line in raw.splitlines():
        line = line.strip()
        if line:
            try:
                walk(json.loads(line))
            except json.JSONDecodeError:
                pass
else:
    best = raw if marker in raw else None
if best is None:
    sys.exit(f"marker not found in {src}")
body = best[best.index(marker):].rstrip() + "\n"
if title:
    body = title.rstrip() + "\n\n" + body
(folder / "REPORT.md").write_text(body, encoding="utf-8")
print(f"{folder}/REPORT.md: {len(body):,} characters, {body.count(chr(10))} lines; starts: {body.splitlines()[0][:90]}")
