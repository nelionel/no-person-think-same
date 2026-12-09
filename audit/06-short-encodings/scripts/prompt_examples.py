#!/usr/bin/env python3
"""Copy one recorded decoder prompt per vocabulary, verbatim, with hash checks (audit check 5).

Usage (from the audit repository root):
    python3 -B audit/06-short-encodings/scripts/prompt_examples.py --repo ~/UniversalSemanticTunneling
Writes data/decoder_prompt_examples.json and prints the four prompts. Standard library only.
"""
import argparse
import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data"))
PICK = [("person-do-thing", "F1-w0050-read", "Plato sentence, 50 words (statement hint)"),
        ("gen-z-v2", "v5-gen-z-v2-D3-w0025-carbon", "Marie Curie sentence, 25 entries"),
        ("bear-eat-fish-v1", "v4-bear-eat-fish-v1-A2-w0025-carbon", "three-body problem, 25 words requested (word/name hint)"),
        ("brain-fuck-v1", "v5-brain-fuck-v1-E7-w0025-carbon", "'You humans...' sentence, 25 words requested")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, type=os.path.expanduser)
    a = ap.parse_args()
    rows = {json.loads(l)["read_id"]: json.loads(l) for l in open(os.path.join(DATA, "short_games.jsonl"), encoding="utf-8")}
    out = []
    for vocab, rid, label in PICK:
        r = rows[rid]
        path = os.path.join(a.repo, r["decoder_prompt_path"])
        raw = open(path, "rb").read()
        text = raw.decode("utf-8")
        assert hashlib.sha256(raw).hexdigest() == r["decoder_prompt_sha256"]
        assert text.endswith("EXPLANATION: " + r["clue_clean"])
        out.append({"vocabulary": vocab, "read_id": rid, "label": label, "prompt_path": r["decoder_prompt_path"],
                    "prompt_sha256": r["decoder_prompt_sha256"], "prompt": text})
    json.dump(out, open(os.path.join(DATA, "decoder_prompt_examples.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    for o in out:
        print(f"=== {o['vocabulary']}: {o['label']} ({o['prompt_path']}, sha256 {o['prompt_sha256']})\n{o['prompt']}\n")


if __name__ == "__main__":
    main()
