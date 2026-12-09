"""Split the unique showcase items into batches for summarization; fill missing clue text from stored prompts.

Reads _work/showcase/items.jsonl and unique_ids.json; writes _work/showcase/batch-<n>.jsonl.
Usage: python3 -B audit/07-reasoning/scripts/make_summary_batches.py --repo ~/UniversalSemanticTunneling --batches 4
"""
import argparse
import csv
import glob
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]
csv.field_size_limit(1 << 30)

ap = argparse.ArgumentParser()
ap.add_argument("--repo", type=Path, required=True)
ap.add_argument("--batches", type=int, default=4)
a = ap.parse_args()
repo = a.repo.expanduser().resolve()
work = OUT / "_work" / "showcase"
items = {json.loads(l)["item_id"]: json.loads(l) for l in open(work / "items.jsonl")}
uniq = json.loads((work / "unique_ids.json").read_text())
# appears_in
allrows = [json.loads(l) for l in open(work / "items.jsonl")]
appears = {}
for r in allrows:
    appears.setdefault((r.get("response_id"), r["role"]), []).append(f"{r['collection']}:{r['game_key']}")
prompt_dirs = [Path(p) for p in glob.glob(str(repo / "results/*/prompts"))] + [Path(p) for p in glob.glob(str(repo / "results/*/*/prompts"))]


def clue_from_prompt(sha):
    for d in prompt_dirs:
        p = d / f"{sha}.txt"
        if p.exists():
            t = p.read_text(errors="replace")
            i = t.rfind("EXPLANATION: ")
            return t[i + 13:] if i >= 0 else None
    return None


samples = {}
with open(repo / "results/carbon-masking-2026-11-18/crossing/samples.csv", newline="") as fh:
    for r in csv.DictReader(fh):
        samples[r["id"]] = r
out = []
for iid in uniq:
    it = items[iid]
    if it["role"] == "decoder" and not it.get("clue"):
        sha = None
        if it["collection"] == "carbon_masking":
            sha = (samples.get(it["game_key"]) or {}).get("prompt_sha256")
        elif it.get("kit_file", "").startswith("results/"):
            req = json.loads((repo / it["kit_file"]).read_text())
            sha = req.get("prompt_sha256")
        if sha:
            it["clue"] = clue_from_prompt(sha)
            it["clue_from"] = f"prompt {sha}"
    it["appears_in"] = appears.get((it.get("response_id"), it["role"]), [f"{it['collection']}:{it['game_key']}"])
    keep = {k: it.get(k) for k in ("item_id", "appears_in", "role", "model", "effort", "question_id", "target", "clue", "guess",
                                   "score", "faithful", "private_trace_type", "private_kind_envelope", "private_chars",
                                   "private_text", "public_from", "public_chars", "public_text")}
    if keep["clue"] and len(keep["clue"]) > 12000:
        keep["clue"] = keep["clue"][:12000] + f" [... clue truncated for this batch file; {len(it['clue'])} characters in all]"
    out.append(keep)
# balance batches by characters
out.sort(key=lambda r: -(r["private_chars"] + r["public_chars"]))
bins = [[] for _ in range(a.batches)]
loads = [0] * a.batches
for r in out:
    i = loads.index(min(loads))
    bins[i].append(r)
    loads[i] += r["private_chars"] + r["public_chars"] + len(r["clue"] or "")
for i, b in enumerate(bins, 1):
    b.sort(key=lambda r: r["item_id"])
    with open(work / f"batch-{i}.jsonl", "w") as fh:
        for r in b:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"batch-{i}: {len(b)} items, {loads[i - 1]} chars")
