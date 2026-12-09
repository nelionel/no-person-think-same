#!/usr/bin/env python3 -B
"""sha256 of every source file the extracts in data/ were built from (read-only).

Usage: python3 -B scripts/09_source_hashes.py --repo ~/UniversalSemanticTunneling --out data
Writes data/source_files_sha256.json. Prompt files (about 38,600) are summarised per folder by a digest
of the sorted (file name, sha256) list; per-file hashes are in data/prompt_hash_generation.csv.gz.
"""
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

DERIVED = {"combined-20261117", "combined-all-20261117", "lowgrid-20261117", "highgrid-20261117"}


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    repo = Path(os.path.expanduser(a.repo)).resolve()
    out = {"repo_head": subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"],
                                                env=dict(os.environ, GIT_OPTIONAL_LOCKS="0")).decode().strip(),
           "files": {}, "prompt_folders": {}}
    files = []
    for run in sorted(p for p in (repo / "runs").iterdir() if p.is_dir()):
        if run.name in DERIVED:
            continue
        for fn in ("encodings.jsonl", "decodings.jsonl", "evaluations.jsonl", "games.csv"):
            if (run / fn).exists():
                files.append(run / fn)
    site = repo / "site/review"
    for fn in ["data.json", "short-encodings.json", "encoding-robustness.json", "neon-robustness.json",
               "neon-v2-robustness.json", "neon-v3-robustness.json", "neon-perturbations.json", "cot-free-decoding.json"]:
        files.append(site / fn)
    files += sorted((site / "short-followup").glob("*.json"))
    files += sorted((repo / "games").glob("*.json"))
    files += [repo / "pst/clean.py", repo / "pst/games.py", repo / "pst/prompts.py", repo / "tests/test_clean.py",
              repo / "evals/prompt_parts_v0.json", repo / "evals/encoder_prompt_v0.txt", repo / "evals/decoder_prompt_v0.txt",
              repo / "evals/encoder_entry_rules_v1.txt", repo / "questions/rubric_v0.jsonl", repo / "questions/added_v1.jsonl",
              repo / "results/image-encodings-20261118/runs/storm/fable/pst/description.txt",
              repo / "results/masked-svg-20261118/full-matrix.json",
              repo / "docs/preprint/anc/evidence.json", repo / "docs/preprint/anc/lexical-control.json",
              repo / "docs/audits/protocol-2026-11-18/evidence.json"]
    for p in files:
        out["files"][str(p.relative_to(repo))] = sha_file(p)
    for label in ("pst/clean.py", "pst/games.py"):
        blob = subprocess.check_output(["git", "-C", str(repo), "show", f"HEAD:{label}"],
                                       env=dict(os.environ, GIT_OPTIONAL_LOCKS="0"))
        out["files"]["HEAD:" + label] = hashlib.sha256(blob).hexdigest()
    media = Path(os.path.expanduser("~/Documents/ChatGPT/Sound&Video/Person Say Thing/scores"))
    if media.exists():
        for p in sorted(media.glob("*.txt")):
            out["files"]["MEDIA:scores/" + p.name] = sha_file(p)
    folders = {}
    for p in sorted((repo / "runs").glob("*/prompts/*.txt")):
        folders.setdefault("runs/" + p.parent.parent.name, []).append(p)
    for p in sorted((repo / "results").rglob("*.txt")):
        rel = p.relative_to(repo / "results")
        if any("prompt" in part for part in rel.parts[:-1]):
            folders.setdefault("results/" + rel.parts[0], []).append(p)
    for folder, ps in folders.items():
        h = hashlib.sha256()
        for p in sorted(ps):
            h.update((str(p.relative_to(repo)) + " " + sha_file(p) + "\n").encode())
        out["prompt_folders"][folder] = {"n_files": len(ps), "digest_of_sorted_name_sha_list": h.hexdigest()}
    (Path(a.out) / "source_files_sha256.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("files hashed:", len(out["files"]), "prompt folders:", len(out["prompt_folders"]))


if __name__ == "__main__":
    main()
