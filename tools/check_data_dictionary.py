#!/usr/bin/env python3
"""Check that data/README.md describes every file of data/benchmark/ and data/studies/ and every column in it.

data/README.md has one section per file, headed `### `<file>`` (benchmark files by name, study files as
`studies/<folder>/<file>`), with a table whose first column lists the columns or fields in backticks. This
script reads every data file, collects its columns (CSV header; JSON Lines keys; JSON list-of-objects keys;
JSON object top-level keys) and fails if a file has no section, if a column has no line, or if a line names a
column the file does not have.

    python3 -B tools/check_data_dictionary.py
    python3 -B tools/check_data_dictionary.py --readme COPY.md     # check another copy (to see it fail)
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SKIP = {"SOURCE.md", "README.md", "MANIFEST.json", ".DS_Store"}     # a study's own description is not a data file


def columns(path: Path) -> list[str]:
    name = path.name
    if name.endswith(".csv"):
        with path.open(encoding="utf-8", newline="") as f:
            return next(csv.reader(f))
    if name.endswith(".jsonl") or name.endswith(".jsonl.gz"):
        opener = gzip.open if name.endswith(".gz") else open
        keys: dict[str, None] = {}
        with opener(path, "rt", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    keys.update(dict.fromkeys(json.loads(line)))
        return list(keys)
    if name.endswith(".json"):
        d = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(d, list):
            keys = {}
            for item in d:
                keys.update(dict.fromkeys(item))
            return list(keys)
        return list(d)
    raise ValueError(f"no rule for {path}")


def sections(readme: str) -> dict[str, list[str]]:
    """{heading path: [names in the first column of its tables headed "Column" or "Field"]}."""
    out: dict[str, list[str]] = {}
    current, in_table, column_table = None, False, False
    for line in readme.splitlines():
        m = re.match(r"^### `([^`]+)`\s*$", line)
        if m:
            current = m.group(1)
            out[current] = []
            continue
        if line.startswith("#"):
            current = None
            continue
        if not line.startswith("|"):
            in_table = False
            continue
        if not in_table:                       # the header row of a new table
            in_table = True
            column_table = line.split("|")[1].strip() in ("Column", "Field")
            continue
        if current and column_table and line.startswith("| `"):
            out[current] += re.findall(r"`([^`]+)`", line.split("|")[1])
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--readme", type=Path, default=DATA / "README.md")
    args = ap.parse_args()
    documented = sections(args.readme.read_text(encoding="utf-8"))
    files = sorted(p for d in ("benchmark", "studies") for p in (DATA / d).rglob("*") if p.is_file() and p.name not in SKIP)
    problems, n_cols = [], 0
    for p in files:
        rel = p.relative_to(DATA)
        key = rel.name if rel.parts[0] == "benchmark" else str(rel)
        if key not in documented:
            problems.append(f"{rel}: no section `### `{key}`` in data/README.md")
            continue
        have, said = columns(p), documented[key]
        n_cols += len(have)
        missing = [c for c in have if c not in said]
        extra = [c for c in said if c not in have]
        if missing:
            problems.append(f"{rel}: undocumented column(s) {missing}")
        if extra:
            problems.append(f"{rel}: data/README.md names column(s) the file does not have: {extra}")
    stray = [k for k in documented if not ((DATA / "benchmark" / k).is_file() or (DATA / k).is_file())]
    problems += [f"data/README.md has a section for {k}, which is not a data file" for k in stray]
    for line in problems:
        print("MISSING " + line if "undocumented" in line or "no section" in line else "EXTRA " + line)
    print(f"data dictionary: {len(files)} files, {n_cols} columns; {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
