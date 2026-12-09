#!/usr/bin/env python3
"""Write data/MANIFEST.json: the sha256 and size of every file under data/.

`tools/check_all.py` compares the files against it, so a data file cannot change without the change showing
up in a diff of the manifest.

    python3 -B tools/build_manifest.py
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    files = {}
    for p in sorted((ROOT / "data").rglob("*")):
        if not p.is_file() or p.name in ("MANIFEST.json", ".DS_Store"):
            continue
        h = hashlib.sha256()
        with p.open("rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        files[str(p.relative_to(ROOT))] = {"sha256": h.hexdigest(), "bytes": p.stat().st_size}
    out = {"what": "Every file under data/ with its sha256 and size. Written by tools/build_manifest.py.",
           "files": files, "total_bytes": sum(v["bytes"] for v in files.values())}
    (ROOT / "data" / "MANIFEST.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(f"{len(files)} files, {out['total_bytes'] / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
