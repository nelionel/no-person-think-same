#!/usr/bin/env python3 -B
"""Survey every prompt file sent to an encoder or a decoder and extract the rule sentences.

Usage (from the new repository root):
    python3 -B audit/02-encoding-schemes/scripts/01_prompt_generations.py --repo ~/UniversalSemanticTunneling \
        --out audit/02-encoding-schemes/data

Reads runs/*/prompts/*.txt and every *.txt below a folder whose name contains "prompt" in results/.
Writes:
    prompt_rule_variants.csv   one row per distinct (role, slot, text): how many files, in which folders
    prompt_generation_by_folder.csv   one row per folder: number of encoder/decoder prompt files per generation label
    prompt_hash_generation.csv.gz     (folder, sha256 of file, role, generation, code_permissive) for joining to games
The checkout is only read.
"""
import argparse
import csv
import gzip
import hashlib
import os
import re
from collections import Counter, defaultdict
from pathlib import Path

GEN_RULES = {
    # The encoder's meaning rule (rule 5) in each prompt generation, keyed by a distinctive fragment.
    "pilot/common (counting allowed)": "Saying how many of something there are is fine.",
    "no-counting/final": "no repeating a word or a mark a number of times to stand for a digit or a letter",
    "pilot string exception (codes allowed)": "You may signal its characters in any way the allowed words and marks permit.",
}
SMALL_WORDS = 'The small words of ordinary English are not on the list either'


def role_of(text):
    if text.startswith("You are scoring one guess") or "You are scoring" in text[:200]:
        return "evaluator"
    if "Another player was given a SECRET" in text or "\nEXPLANATION:" in text:
        return "decoder"
    if "SECRET (" in text or "You are given a SECRET" in text:
        return "encoder"
    return "other"


def numbered_rules(text, header=None):
    """Return {n: text of rule n} for lines starting 'n. ' (continuation lines joined)."""
    block = text
    if header and header in text:
        block = text.split(header, 1)[1]
    rules = {}
    cur = None
    for line in block.splitlines():
        m = re.match(r"^(\d)\. (.*)$", line)
        if m:
            cur = int(m.group(1))
            rules[cur] = m.group(2).strip()
        elif cur is not None and line.startswith("   ") and line.strip():
            rules[cur] += " " + line.strip()
        elif not line.strip():
            continue
        elif line.isupper() or line.startswith("FORMAT") or line.startswith("WHAT TO WRITE"):
            cur = None
    return rules


def encoder_generation(text, rules):
    r5 = " ".join(v for v in rules.values())
    if GEN_RULES["pilot string exception (codes allowed)"] in text:
        return "G0-pilot-string-codes-allowed", True
    if GEN_RULES["pilot/common (counting allowed)"] in text:
        return "G0/G1-pilot-or-common (counting allowed)", False
    if GEN_RULES["no-counting/final"] in text:
        if SMALL_WORDS in text:
            return "G3-final (no counting, small words named)", False
        return "G2-no-counting (small words not named)", False
    if "Meaning only" in r5 or "meaning" in r5.lower():
        return "other-meaning-rule", False
    return "no-meaning-rule", False


def decoder_generation(text):
    if "may signal characters through its words in any way" in text:
        return "D0-pilot-string-codes-allowed", True
    if "(first letters, counts, repeated words, patterns)" in text:
        return "D2-no-counting/final reading rule", False
    if "Read for meaning only" in text:
        return "D1-pilot-or-common reading rule", False
    return "D?-no-reading-rule", False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    repo = Path(os.path.expanduser(a.repo)).resolve()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    files = []
    for p in sorted((repo / "runs").glob("*/prompts/*.txt")):
        files.append(("runs/" + p.parent.parent.name, p))
    for p in sorted((repo / "results").rglob("*.txt")):
        rel = p.relative_to(repo / "results")
        if any("prompt" in part for part in rel.parts[:-1]):
            files.append(("results/" + rel.parts[0], p))

    variants = defaultdict(Counter)       # (role, slot, text) -> folder counts
    example = {}
    by_folder = defaultdict(Counter)
    hash_rows = []
    for folder, p in files:
        raw = p.read_bytes()
        text = raw.decode("utf-8", "replace")
        digest = hashlib.sha256(raw).hexdigest()
        role = role_of(text)
        if role == "encoder":
            rules = numbered_rules(text, "RULES")
            gen, permissive = encoder_generation(text, rules)
            for n, t in rules.items():
                slot = f"encoder rule {n}"
                # Normalise the parts that legitimately vary (word count, max words, budgets).
                tnorm = re.sub(r"\b\d+\b", "<n>", t) if n in (1, 4) else t
                variants[(role, slot, tnorm)][folder] += 1
                example.setdefault((role, slot, tnorm), str(p.relative_to(repo)))
            title = text.splitlines()[0]
            variants[(role, "title", re.sub(r"\b\d+\b", "<n>", title))][folder] += 1
            m = re.search(r"^SECRET \(([^)]*)\)", text, re.M)
            kind = m.group(1) if m else ""
            variants[(role, "secret kind", re.sub(r"\b\d+\b", "<n>", kind))][folder] += 1
        elif role == "decoder":
            rules = numbered_rules(text, "\nRULES")
            gen, permissive = decoder_generation(text)
            for n, t in rules.items():
                variants[(role, f"decoder rule {n}", t)][folder] += 1
                example.setdefault((role, f"decoder rule {n}", t), str(p.relative_to(repo)))
            m = re.search(r"^The secret is (.*)$", text, re.M)
            if m:
                variants[(role, "kind hint", re.sub(r"\b\d+\b", "<n>", m.group(1)))][folder] += 1
            if "Each listed entry counts as one game word." in text:
                variants[(role, "entry note", "Each listed entry counts as one game word.")][folder] += 1
            title = text.splitlines()[0]
            variants[(role, "title", title)][folder] += 1
        else:
            gen, permissive = role, False
        by_folder[folder][(role, gen)] += 1
        hash_rows.append((folder, str(p.relative_to(repo)), digest, role, gen, int(permissive)))

    with open(out / "prompt_rule_variants.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["role", "slot", "text", "n_files", "n_folders", "folders", "example_file"])
        for (role, slot, text), c in sorted(variants.items(), key=lambda kv: (kv[0][0], kv[0][1], -sum(kv[1].values()))):
            w.writerow([role, slot, text, sum(c.values()), len(c),
                        "; ".join(f"{k}={v}" for k, v in sorted(c.items())), example.get((role, slot, text), "")])
    with open(out / "prompt_generation_by_folder.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["folder", "role", "generation", "n_prompt_files"])
        for folder in sorted(by_folder):
            for (role, gen), n in sorted(by_folder[folder].items()):
                w.writerow([folder, role, gen, n])
    with gzip.open(out / "prompt_hash_generation.csv.gz", "wt", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["folder", "file", "sha256_of_file", "role", "generation", "code_permissive"])
        w.writerows(hash_rows)
    print("prompt files read:", len(files))
    tot = Counter()
    for folder, c in by_folder.items():
        for (role, gen), n in c.items():
            tot[(role, gen)] += n
    for k, v in sorted(tot.items()):
        print(k, v)


if __name__ == "__main__":
    main()
