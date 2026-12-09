"""Per-model trace availability: what private reasoning is recorded (raw / provider summary / encrypted / none)
and whether a public explanation exists, with counts. Reads data/trace_availability_raw.csv (scan_patterns.py)
and the runs/ call records (scan_runs.py) for the characters-per-reasoning-token test that separates raw text
(about 4 characters per reasoning token, like visible text) from condensed summaries (about 1).

Writes data/trace_availability.csv (one row per model) and renames the per-role table to
data/trace_availability_by_role.csv.
Usage: python3 -B audit/07-reasoning/scripts/trace_availability.py
"""
import csv
import glob
import gzip
import json
import statistics
from collections import defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]
raw_path = OUT / "data" / "trace_availability_raw.csv"
by_role = list(csv.DictReader(open(raw_path)))
ratio = defaultdict(list)
labels = defaultdict(set)
seen = set()
for fn in glob.glob(str(OUT / "_work" / "runs-scan" / "calls-*.jsonl.gz")):
    with gzip.open(fn, "rt") as fh:
        for line in fh:
            r = json.loads(line)
            if r.get("error_reply") or not r.get("body_is_completion") or r["response_id"] in seen:
                continue
            seen.add(r["response_id"])
            if r["role"] not in ("encoder", "decoder"):
                continue
            rt = r.get("reasoning_tokens_raw")
            if rt and rt > 50 and r.get("private_chars"):
                ratio[r["model"]].append(r["private_chars"] / rt)
            if r.get("private_kind") not in (None, "none"):
                labels[r["model"]].add(r["private_kind"])
agg = defaultdict(lambda: defaultdict(int))
for row in by_role:
    m = row["model"]
    if row["role"] not in ("encoder", "decoder"):
        agg[m]["other_role_replies"] += int(row["replies"])
        continue
    for k in ("replies", "private_text", "private_summary", "private_text+summary", "private_field_only",
              "private_encrypted_only", "private_none", "private_not_in_checkout", "public_text_present"):
        agg[m][k + "_" + row["role"]] += int(row[k] or 0)
rows = []
for m, d in sorted(agg.items(), key=lambda kv: str(kv[0])):
    rr = ratio.get(m, [])
    med = statistics.median(rr) if rr else None
    txt = sum(d[f"private_text_{r}"] + d[f"private_text+summary_{r}"] + d[f"private_field_only_{r}"] for r in ("encoder", "decoder"))
    summ = sum(d[f"private_summary_{r}"] for r in ("encoder", "decoder"))
    enc = sum(d[f"private_encrypted_only_{r}"] for r in ("encoder", "decoder"))
    none = sum(d[f"private_none_{r}"] for r in ("encoder", "decoder"))
    nic = sum(d[f"private_not_in_checkout_{r}"] for r in ("encoder", "decoder"))
    if m and "kimi" in m and txt:
        kind = "raw reasoning text (characters per reasoning token close to visible text)"
    elif summ and not txt:
        kind = "provider summary (labelled reasoning.summary) or encrypted only"
    elif txt:
        kind = "provider-condensed text labelled reasoning.text (about 1-2 characters per reasoning token: a summary, not the full chain)"
    elif enc:
        kind = "encrypted only"
    elif nic:
        kind = "not in checkout (raw replies stored off-disk)"
    else:
        kind = "none recorded"
    rows.append({
        "model": m, "private_reasoning_recorded": kind, "envelope_labels": ";".join(sorted(labels.get(m, []))),
        "median_private_chars_per_reasoning_token": round(med, 2) if med else "", "n_ratio": len(rr),
        "encoder_replies": d["replies_encoder"], "decoder_replies": d["replies_decoder"],
        "with_private_text": txt, "with_private_summary_only": summ, "encrypted_only": enc, "no_private_reasoning": none,
        "private_not_in_checkout": nic,
        "decoder_public_explanations": d["public_text_present_decoder"], "encoder_clues": d["public_text_present_encoder"],
        "other_role_replies": d["other_role_replies"],
    })
with open(OUT / "data" / "trace_availability.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
raw_path.rename(OUT / "data" / "trace_availability_by_role.csv")
for r in rows:
    print(r["model"], "|", r["private_reasoning_recorded"][:40], "|", r["median_private_chars_per_reasoning_token"], "|",
          r["encoder_replies"], r["decoder_replies"], "| text", r["with_private_text"], "summ", r["with_private_summary_only"],
          "enc", r["encrypted_only"], "none", r["no_private_reasoning"], "nic", r["private_not_in_checkout"], "| pub", r["decoder_public_explanations"])
