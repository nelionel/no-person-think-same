#!/usr/bin/env python3
"""Reconstruct the order of design, data and analysis files for the masking studies (audit 09, check 1 and 7).

Prints, in UTC: filesystem birth and modification times of protocol/plan/label/analysis files, plan 'created_utc'
fields, and the first and last provider receipt of each wave. Optionally (--codex-log) prints the timestamps and the
first 400 characters of the owner's chat messages that supplied passages or asked for the extensions, found by fixed
search strings. Filesystem times can be altered and the result folders are untracked in git; treat them as
consistent-with, not proof-of, ordering.
  python3 -B audit/09-other-masking/scripts/timeline.py --repo ~/UniversalSemanticTunneling [--numeric DIR] [--codex-log FILE ...]
"""
import argparse
import glob
import json
import os
from datetime import datetime, timezone
from pathlib import Path

FILES = [
    "results/neon-masking-20261125/plan.json", "results/neon-masking-20261125/protocol.md",
    "results/neon-masking-20261125/semantic-labels.json",
    "results/neon-humanity-v2/source.txt", "results/neon-humanity-v2/plan.json", "results/neon-humanity-v2/semantic-labels.json",
    "results/neon-edited-curie-v3/source.txt", "results/neon-edited-curie-v3/plan.json",
    "results/neon-edited-curie-v3/semantic-labels.json",
    "results/neon-small-perturbations-20261125/protocol.md", "results/neon-small-perturbations-20261125/opening-usage.json",
    "results/neon-small-perturbations-20261125/original/plan.json", "results/neon-small-perturbations-20261125/edited/plan.json",
    "results/neon-small-perturbations-20261125/extension.py", "results/neon-small-perturbations-20261125/comparison.py",
    "results/neon-small-perturbations-20261125/semantic-labels.json",
    "results/carbon-masking-2026-11-18/letters/withdrawn.json", "results/carbon-masking-2026-11-18/crossing/design.json",
    "results/carbon-masking-2026-11-18/crossing/blind-grades.csv", "results/carbon-masking-2026-11-18/extension/design.json",
    "results/carbon-masking-2026-11-18/extension/protocol.md", "results/carbon-masking-2026-11-18/extension/manual-grades.json",
    "results/carbon-masking-2026-11-18/extension/blind-grades.csv",
]
NEEDLES = ["BIG, BIG 'good think' thing", "Many person make big fast thing", "my edits", "double the number of samples",
           "do the masking thing", "add spaces to 10%", "do all intervals from 75%", "let's focus on astra",
           "generate the equivalent", "is it just ascii again"]


def utc(ts):
    return datetime.fromtimestamp(ts, timezone.utc).isoformat(timespec="seconds")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--numeric", type=Path)
    ap.add_argument("--codex-log", type=Path, nargs="*", default=[])
    a = ap.parse_args()
    repo = a.repo.expanduser()
    events = []
    for rel in FILES:
        st = os.stat(repo / rel)
        events.append((utc(st.st_birthtime), "file born", rel))
        if int(st.st_mtime) != int(st.st_birthtime):
            events.append((utc(st.st_mtime), "file modified", rel))
        if rel.endswith("plan.json"):
            events.append((json.loads((repo / rel).read_bytes())["created_utc"][:19] + "+00:00", "plan created_utc", rel))
    for folder in ["results/neon-masking-20261125", "results/neon-humanity-v2", "results/neon-edited-curie-v3",
                   "results/neon-small-perturbations-20261125/original", "results/neon-small-perturbations-20261125/edited"]:
        times = []
        for p in glob.glob(str(repo / folder / "receipts/*/*/*/receipt.json")):
            r = json.loads(Path(p).read_bytes())
            times += [r["start"], r.get("end") or r["start"]]
        events.append((min(times)[:19] + "+00:00", "first receipt", folder))
        events.append((max(times)[:19] + "+00:00", "last receipt", folder))
    for wave in ("crossing", "extension"):
        times = []
        for p in glob.glob(str(repo / f"results/carbon-masking-2026-11-18/{wave}/**/requests/*.json"), recursive=True):
            r = json.loads(Path(p).read_bytes())
            times += [t for t in (r.get("start"), r.get("end")) if t]
        events.append((min(times)[:19] + "+00:00", "first request", f"carbon {wave}"))
        events.append((max(times)[:19] + "+00:00", "last request", f"carbon {wave}"))
    if a.numeric:
        for p in sorted((a.numeric.expanduser() / "Fable decimal encodings").glob("*.json")):
            d = json.loads(p.read_bytes())
            events.append((d.get("started_utc", "")[:19] + "+00:00", "decimal run started", p.name))
            events.append(((d.get("finished_utc") or "")[:19] + "+00:00", "decimal run finished", p.name))
    for log in a.codex_log:
        with log.open(encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if '"role":"user"' not in line or not any(n in line for n in NEEDLES):
                    continue
                rec = json.loads(line)
                for c in rec.get("payload", {}).get("content", []):
                    if c.get("type") == "input_text" and any(n in c["text"] for n in NEEDLES) and not c["text"].startswith("<"):
                        events.append((rec["timestamp"][:19] + "+00:00", "owner message", c["text"][:400].replace("\n", " ")))
    for t, kind, what in sorted(events):
        print(f"{t}  {kind:<20} {what}")


if __name__ == "__main__":
    main()
