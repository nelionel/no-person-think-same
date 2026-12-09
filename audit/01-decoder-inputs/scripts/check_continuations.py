#!/usr/bin/env python3
"""A1 audit, part 4: multi-turn decoder requests in results/ (Gemini continuation checkpoints).

    python3 -B audit/01-decoder-inputs/scripts/check_continuations.py --repo ~/UniversalSemanticTunneling

Some long Carbon / Neon decodes were sent as several requests: the second and later requests repeat the user prompt
and add one assistant turn carrying an opaque provider checkpoint (`reasoning_details` item `gemini-continuation`).
That turn is the only content beyond the prompt. If a checkpoint from another decode (another mask level of the same
target, say) were appended, the decoder would see another reading's state. This script:
  1. indexes every checkpoint the providers returned, from every locally stored response (*.sse.gz streams, *.json and
     *.json.gz bodies), under both hash conventions the studies use: sha256(item["data"]) and
     sha256(json.dumps(item, sort_keys=True));
  2. for every request record that names a checkpoint_sha256 (hop-NN/requests/*.json, Neon receipts), finds which
     decode(s) produced it and whether that is the same decode (same job id);
  3. for every chain, compares the reported prompt tokens of hop n with hop 1's prompt tokens plus the completion
     tokens of earlier hops (an indirect check that works where the raw streams were moved off this machine).
"""
import argparse
import collections
import csv
import gzip
import json
import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a1lib as L  # noqa: E402

HERE = Path(__file__).resolve().parent
SKIP = {"__pycache__", ".runtime"}


def parts_from_obj(o, out):
    if isinstance(o, dict):
        if o.get("id") == "gemini-continuation" and o.get("data"):
            out.append(o)
        for v in o.values():
            parts_from_obj(v, out)
    elif isinstance(o, list):
        for v in o:
            parts_from_obj(v, out)


def checkpoints_in_file(p):
    found = []
    try:
        if p.name.endswith(".sse.gz"):
            with gzip.open(p, "rt", encoding="utf-8", errors="replace") as f:
                for line in f:
                    if line.startswith("data:") and "gemini-continuation" in line:
                        try:
                            parts_from_obj(json.loads(line[5:]), found)
                        except ValueError:
                            pass
        elif p.name.endswith(".json.gz"):
            with gzip.open(p, "rt", encoding="utf-8", errors="replace") as f:
                parts_from_obj(json.loads(f.read()), found)
        elif p.name.endswith(".json"):
            t = p.read_text(encoding="utf-8", errors="replace")
            if "gemini-continuation" in t:
                parts_from_obj(json.loads(t), found)
    except Exception as e:  # noqa: BLE001
        return None, str(e)
    return found, None


def job_of_path(study, rel):
    m = re.search(r"/responses/(.+?)(?:-\d+)?\.(?:sse\.gz|json\.gz|json)$", "/" + rel)
    if m:
        name = m.group(1)
        if "/receipts/" in "/" + rel:
            return rel.split("receipts/")[1].split("/")[0]
        return name
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", default=str(HERE.parent / "data"))
    ap.add_argument("--results-dir", default=None, help="check this folder instead of <repo>/results (negative controls)")
    args = ap.parse_args()
    repo = Path(args.repo).expanduser().resolve()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    res = Path(args.results_dir).resolve() if args.results_dir else repo / "results"

    producers = collections.defaultdict(set)   # sha -> {(study, job)}
    files_scanned = collections.Counter()
    errors = []
    remote_pointers = collections.Counter()
    for study_dir in sorted(d for d in res.iterdir() if d.is_dir()):
        study = study_dir.name
        if study == "masked-svg-20261118":
            continue
        for p in study_dir.rglob("*"):
            if not p.is_file() or any(x in SKIP for x in p.parts):
                continue
            rel = str(p.relative_to(study_dir))
            if "/responses/" not in "/" + rel and "evaluator-responses" not in rel:
                continue
            if p.name.endswith(".remote.json"):
                remote_pointers[study] += 1
                continue
            if not (p.name.endswith(".sse.gz") or p.name.endswith(".json.gz") or p.name.endswith(".json")):
                continue
            found, err = checkpoints_in_file(p)
            files_scanned[study] += 1
            if err:
                errors.append(f"{study}/{rel}: {err[:100]}")
                continue
            job = job_of_path(study, rel)
            for part in found:
                producers[L.sha256_text(part["data"])].add((study, job, rel))
                producers[L.sha256_text(json.dumps(part, sort_keys=True))].add((study, job, rel))

    # consumers
    consumers = []
    chains = collections.defaultdict(dict)   # (study, folder, job) -> {index: record}
    for study_dir in sorted(d for d in res.iterdir() if d.is_dir()):
        study = study_dir.name
        if study == "masked-svg-20261118":
            continue
        for p in study_dir.rglob("*.json"):
            if any(x in SKIP for x in p.parts):
                continue
            rel = str(p.relative_to(study_dir))
            m = re.search(r"(^|.*/)hop-(\d+)/requests/(.+)\.json$", rel)
            if m:
                try:
                    r = json.loads(p.read_bytes())
                except Exception:
                    continue
                folder, idx, job = m.group(1), int(m.group(2)), m.group(3)
                chains[(study, folder, job)][idx] = {"usage": r.get("usage") or {}, "checkpoint": r.get("checkpoint_sha256"),
                                                     "role": r.get("role"), "prompt_sha256": r.get("prompt_sha256"), "file": rel}
                if r.get("checkpoint_sha256"):
                    consumers.append({"study": study, "job": job, "hop": idx, "file": rel, "checkpoint": r["checkpoint_sha256"],
                                      "role": r.get("role") or ("decode" if "-read" in job or "crossing" in rel or "extension" in rel else None)})
            elif "/receipts/" in "/" + rel and p.name == "receipt.json":
                try:
                    r = json.loads(p.read_bytes())
                except Exception:
                    continue
                req = r.get("request") or {}
                msgs = req.get("messages") or []
                job = rel.split("receipts/")[1].split("/")[0]
                stage = r.get("stage")
                num = rel.split("/")[-2]
                chains[(study, rel.split("receipts/")[0] + "receipts/" + stage, job)][int(num) if num.isdigit() else 0] = {
                    "usage": (r.get("reply") or {}).get("usage") or {}, "checkpoint": next((m_.get("checkpoint_sha256") for m_ in msgs[1:] if m_.get("checkpoint_sha256")), None),
                    "role": stage, "file": rel}
                for m_ in msgs[1:]:
                    consumers.append({"study": study, "job": job, "hop": num, "file": rel, "checkpoint": m_.get("checkpoint_sha256"),
                                      "role": stage, "extra_message_keys": ",".join(sorted(m_)), "extra_message_role": m_.get("role"),
                                      "extra_message_content_len": len(m_.get("content") or "")})

    rows = []
    c = collections.Counter()
    for k in consumers:
        prod = producers.get(k["checkpoint"]) if k.get("checkpoint") else None
        if not prod:
            status = "producer not on this machine"
        else:
            jobs = {j for (_, j, _) in prod}
            if k["job"] in jobs:
                status = "same decode" if len(jobs) == 1 else "same decode (also seen in other files of the same id)"
            else:
                status = "PRODUCED BY ANOTHER DECODE"
        c[(k["study"], status)] += 1
        rows.append({**k, "status": status, "producers": "; ".join(sorted(f"{s}:{j}:{f}" for s, j, f in (prod or [])))[:400]})

    # token continuity
    tok_rows = []
    for (study, folder, job), hops in chains.items():
        if len(hops) < 2:
            continue
        idxs = sorted(hops)
        first = hops[idxs[0]]
        base = (first["usage"] or {}).get("prompt_tokens")
        cum = 0
        prev_comp = None
        for i in idxs:
            u = hops[i]["usage"] or {}
            if i != idxs[0] and base is not None and u.get("prompt_tokens") is not None:
                tok_rows.append({"study": study, "folder": folder, "job": job, "hop": i, "checkpoint": bool(hops[i]["checkpoint"]),
                                 "prompt_tokens": u.get("prompt_tokens"), "hop1_prompt_tokens": base,
                                 "previous_completion_tokens": prev_comp, "cumulative_completion_tokens": cum,
                                 "excess_over_hop1_plus_previous": (u["prompt_tokens"] - base - prev_comp) if prev_comp is not None else None,
                                 "excess_over_hop1_plus_cumulative": u["prompt_tokens"] - base - cum})
            comp = u.get("completion_tokens")
            if comp is not None:
                cum += comp
                prev_comp = comp

    def write(path, rs):
        if not rs:
            return
        fields = []
        for r in rs:
            for kk in r:
                if kk not in fields:
                    fields.append(kk)
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            for r in rs:
                w.writerow(r)

    write(out / "results_continuation_checkpoints.csv", rows)
    write(out / "results_continuation_token_continuity.csv", tok_rows)
    ex_prev = [r["excess_over_hop1_plus_previous"] for r in tok_rows if r["checkpoint"] and r["excess_over_hop1_plus_previous"] is not None]
    ex_cum = [r["excess_over_hop1_plus_cumulative"] for r in tok_rows if r["checkpoint"]]

    def q(xs):
        xs = sorted(xs)
        return [xs[int(p * (len(xs) - 1))] for p in (0, .05, .25, .5, .75, .95, 1)] if xs else []
    summary = {"response_files_scanned": dict(files_scanned), "remote_pointer_files_not_scanned": dict(remote_pointers),
               "scan_errors": errors[:10], "distinct_checkpoint_hashes_indexed": len(producers),
               "consumer_requests": len(consumers), "status_by_study": {f"{s}|{st}": n for (s, st), n in sorted(c.items())},
               "token_continuity_rows": len(tok_rows),
               "excess_over_hop1_plus_previous_completion_quantiles": q(ex_prev),
               "excess_over_hop1_plus_cumulative_completion_quantiles": q(ex_cum)}
    with open(out / "results_continuation_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
