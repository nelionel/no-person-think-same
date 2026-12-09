#!/usr/bin/env python3
"""Inventory the companion (outside-checkout) masking studies next to 'Fable decimal encodings'.

For every JSON file in the listed sibling folders: size, sha256, top-level target/model/scoring fields, and a count
of recorded 'verdict' values grouped by decoder model and mask level wherever such fields exist. Read-only.
  python3 -B -I audit/09-other-masking/scripts/companion_inventory.py --numeric "<.../outputs>" [--out data/companion_inventory.json]
"""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

FOLDERS = ["Fable decimal encodings", "Masked English passages", "Person-Do-Thing summary masks",
           "Fable binary encodings", "Fable decoding retries", "person-do-thing-bit-erasure"]


def walk(obj, ctx, out):
    if isinstance(obj, dict):
        ctx = dict(ctx)
        for key in ("target_percent", "percent", "mask_percent", "level", "digits", "length"):
            if key in obj and isinstance(obj[key], (int, float, str)):
                ctx[key] = obj[key]
        req = obj.get("request")
        if isinstance(req, dict) and "model" in req:
            ctx["model"] = req["model"]
        if "model" in obj and isinstance(obj["model"], str):
            ctx.setdefault("model", obj["model"])
        if "verdict" in obj and isinstance(obj["verdict"], str):
            key = tuple(sorted((k, str(v)) for k, v in ctx.items() if k != "target"))
            out[key][obj["verdict"]] += 1
        for k, v in obj.items():
            if k != "request":
                walk(v, ctx, out)
    elif isinstance(obj, list):
        for v in obj:
            walk(v, ctx, out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--numeric", type=Path, required=True)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    report = []
    for folder in FOLDERS:
        base = args.numeric.expanduser() / folder
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*.json")):
            raw = path.read_bytes()
            try:
                data = json.loads(raw)
            except ValueError:
                continue
            top = data if isinstance(data, dict) else {}
            verdicts = defaultdict(Counter)
            walk(data, {}, verdicts)
            report.append({
                "file": str(path.relative_to(args.numeric.expanduser())), "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "started_utc": top.get("started_utc"), "target": top.get("target") or top.get("targets"),
                "model": top.get("model"), "scoring": top.get("scoring"), "sampling": top.get("sampling"),
                "top_keys": sorted(top)[:25],
                "verdicts": [{"context": dict(k), "counts": dict(v)} for k, v in sorted(verdicts.items())],
            })
    text = json.dumps(report, indent=1, ensure_ascii=False)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    for r in report:
        tot = Counter()
        for v in r["verdicts"]:
            tot.update(v["counts"])
        print(f"{r['file']} | {r['started_utc']} | target={str(r['target'])[:80]!r} | model={r['model']} | verdicts={dict(tot)}")


if __name__ == "__main__":
    main()
