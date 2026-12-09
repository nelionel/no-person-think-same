"""Merge the per-script source_sha256 maps into data/source_sha256.json (path -> sha256 of every source file read).

Usage: python3 -B scripts/collect_hashes.py --repo ~/UniversalSemanticTunneling
Receipt folders (thousands of small files) are summarized by the digests stored in recount_erasure.json and
recount_kimi.json; main.tex and the shipped anc/ files are hashed directly here.
"""
import argparse
import hashlib
import json
from pathlib import Path

D = Path(__file__).resolve().parent.parent / "data"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, required=True)
    a = ap.parse_args()
    repo = a.repo.expanduser().resolve()
    merged = {}
    for name in ("recount_archive.json", "recount_calibration.json", "recount_erasure.json", "refit_ratings.json",
                 "recount_kimi.json", "secondary_checks.json"):
        d = json.loads((D / name).read_bytes())
        for k, v in (d.get("source_sha256") or {}).items():
            merged.setdefault(k, v)
        for extra in ("receipts_sha256_digest", "receipts_and_answers_sha256_digest"):
            if extra in d:
                merged[f"{name}:{extra}"] = d[extra]
    for p in sorted((repo / "docs/preprint/anc").iterdir()):
        if p.is_file():
            merged[str(p.relative_to(repo))] = hashlib.sha256(p.read_bytes()).hexdigest()
    merged["docs/preprint/main.tex"] = hashlib.sha256((repo / "docs/preprint/main.tex").read_bytes()).hexdigest()
    (D / "source_sha256.json").write_text(json.dumps(dict(sorted(merged.items())), indent=1, ensure_ascii=False) + "\n")
    print(len(merged), "entries")


if __name__ == "__main__":
    main()
