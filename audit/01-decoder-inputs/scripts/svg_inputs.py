#!/usr/bin/env python3
"""A1 audit, part 6: what the SVG reconstructors of results/masked-svg-20261118 received.

    python3 -B audit/01-decoder-inputs/scripts/svg_inputs.py --repo ~/UniversalSemanticTunneling

The reconstructor ("decoder") of this study receives an instruction file plus a (masked) image description. This
script: (1) searches every instruction version and every per-trial record's extra instruction text
(vector_construction_policy) for words that identify an image; (2) counts, in every Person-Say-Thing (pst) input of
full-matrix.json, gap-inputs.json and inputs.json, the word components that are not among the 33 listed words and
were therefore delivered un-blanked (these descriptions never went through the harness cleaner); (3) tabulates the
sandbox isolation probe recorded for every desktop trial (1 or 13 = errno EPERM / EACCES, i.e. denied; 0 = readable)
and the connector states recorded for browser trials.
"""
import argparse
import collections
import json
import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a1lib as L  # noqa: E402

HERE = Path(__file__).resolve().parent
VOCAB33 = set("person place thing do feel go have like make say see think use want big far fast good hard hot many real "
              "before more other in up same again and but yes no".split())
IMAGE_WORDS = ["rainforest", "forest", "jungle", "storm", "lightning", "collage", "utter end", "huli", "wigmen", "papua",
               "dance", "dancer", "hierarchy", "photograph", "image a", "image b", "image c"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", default=str(HERE.parent / "data"))
    args = ap.parse_args()
    repo = Path(args.repo).expanduser().resolve()
    root = repo / "results" / "masked-svg-20261118"
    out = {}

    # (1) instructions
    instr = {}
    for p in sorted((root / "sources").glob("prompt*.txt")):
        t = p.read_text(encoding="utf-8")
        instr[p.name] = {"sha256": L.sha256_text(t), "image_words": L.term_hits(t, IMAGE_WORDS), "text": t}
    out["instructions"] = instr
    policies = collections.Counter()
    policy_hits = collections.Counter()
    n_records = 0
    for p in root.rglob("record.json"):
        if ".runtime" in p.parts:
            continue
        try:
            r = json.loads(p.read_bytes())
        except Exception:
            continue
        n_records += 1
        pol = r.get("vector_construction_policy")
        if pol:
            policies[pol] += 1
            for w in L.term_hits(pol, IMAGE_WORDS):
                policy_hits[w] += 1
        if r.get("workspace"):
            policies["(workspace path) " + re.sub(r"[A-Za-z0-9_-]{6,}$", "<random>", r["workspace"])] += 1
    out["trial_records"] = n_records
    out["extra_instruction_texts"] = {k: v for k, v in policies.items()}
    out["image_words_in_extra_instructions"] = dict(policy_hits)

    # (2) off-list components in pst inputs
    fm = json.loads((root / "full-matrix.json").read_bytes())
    rows = []
    for cid, c in sorted(fm["conditions"].items()):
        p = root / c["input"]
        t = p.read_text(encoding="utf-8", errors="replace") if p.exists() else None
        if t is None:
            rows.append({"condition": cid, "missing": True})
            continue
        comps = re.findall(r"[^\W_]+", t)
        off = [w.lower() for w in comps if w.lower() not in VOCAB33]
        rows.append({"condition": cid, "language": c["language"], "encoding_id": c["encoding_id"], "mask_percent": c["mask_percent"],
                     "input": c["input"], "input_sha256": L.sha256_text(t), "components": len(comps),
                     "offlist_components": len(off) if c["language"] == "pst" else None,
                     "offlist_examples": dict(collections.Counter(off).most_common(10)) if c["language"] == "pst" else None,
                     "image_words": L.term_hits(t, IMAGE_WORDS)})
    out["pst_inputs_with_offlist"] = [r for r in rows if r.get("offlist_components")]
    out["pst_inputs_checked"] = sum(1 for r in rows if r.get("language") == "pst")
    out["english_inputs_checked"] = sum(1 for r in rows if r.get("language") == "english")
    out["pst_inputs_naming_image_words"] = [(r["condition"], r["image_words"]) for r in rows if r.get("language") == "pst" and r["image_words"]]
    assign = fm["assignments"]
    out["assignments"] = len(assign)
    out["assignments_by_model"] = dict(collections.Counter(a["model"] for a in assign))
    off_assign = [a for a in assign if any(r["condition"] == a["id"] and r.get("offlist_components") for r in rows)]
    out["assignments_receiving_offlist_components"] = len(off_assign)

    # (3) isolation probes and connector states
    probes = collections.Counter()
    for f in sorted((root / "method-audit").glob("*tools*.json")):
        try:
            o = json.loads(f.read_bytes())
        except Exception:
            continue
        for t in o.get("trials", []) or []:
            pr = t.get("shell_isolation_probe")
            if pr is None:
                probes[(f.name, "no probe recorded")] += 1
            else:
                probes[(f.name, "all denied" if all(v in (1, 13) for v in pr.values()) else "SOME READABLE " + json.dumps(pr))] += 1
    out["isolation_probes"] = {f"{a}|{b}": n for (a, b), n in probes.items()}
    rec_probe = collections.Counter()
    for p in root.rglob("record.json"):
        if ".runtime" in p.parts:
            continue
        try:
            r = json.loads(p.read_bytes())
        except Exception:
            continue
        pr = r.get("isolation_probe")
        if pr is not None:
            rec_probe["all denied" if all(v in (1, 13) for v in pr.values()) else "SOME READABLE"] += 1
    out["isolation_probes_in_trial_records"] = dict(rec_probe)
    obs = json.loads((root / "method-audit/fable-browser-observed.json").read_bytes())
    pre = json.loads((root / "method-audit/fable-connector-preflight.json").read_bytes())
    out["browser_connector_observation"] = {"observed_trial": obs.get("trial"), "visible_controls": obs.get("visible_controls"),
                                            "scope": obs.get("scope"), "preflight": pre}
    hist = json.loads((root / "method-audit/historical-opus-reference.json").read_bytes())
    out["historical_opus_reference"] = {k: hist.get(k) for k in ("url", "model", "effort", "settings_evidence",
                                                                  "submission_permission_settings", "input_delivery", "artifacts")}
    resp = (root / "sources/original-response.txt").read_text(encoding="utf-8")
    out["historical_opus_reference"]["response_mentions"] = L.term_hits(resp, IMAGE_WORDS)
    src_a = (root / "sources/encoding-a.txt").read_text(encoding="utf-8") if (root / "sources/encoding-a.txt").exists() else ""
    out["historical_opus_reference"]["its_input_mentions"] = L.term_hits(src_a, IMAGE_WORDS)
    Path(args.out).mkdir(parents=True, exist_ok=True)
    with open(Path(args.out) / "svg_decoder_inputs.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    with open(Path(args.out) / "svg_inputs_offlist.csv", "w", encoding="utf-8") as f:
        keys = ["condition", "language", "encoding_id", "mask_percent", "input", "input_sha256", "components", "offlist_components", "offlist_examples", "image_words"]
        f.write(",".join(keys) + "\n")
        for r in rows:
            f.write(",".join(json.dumps(r.get(k), ensure_ascii=False).replace(",", ";") if not isinstance(r.get(k), str) else r.get(k) for k in keys) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k not in ("instructions",)}, ensure_ascii=False, indent=1)[:6000])


if __name__ == "__main__":
    main()
