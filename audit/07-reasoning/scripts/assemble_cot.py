"""Assemble data/cot_summaries.jsonl from the showcase items and whatever summary batches exist.

Every unique showcased call gets one row with its trace type, lengths, sources (path + sha256) and, when a
summary batch for it exists and passes the checks, the AI-written summary. Checks: one summary per item,
all fields present, key quote verbatim in the named text and under 30 words. --selftest corrupts one
quote in memory and confirms the check reports it.

Usage: python3 -B audit/07-reasoning/scripts/assemble_cot.py [--selftest]
"""
import argparse
import glob
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]
WORK = OUT / "_work" / "showcase"
FIELDS = ("summarized_from", "summary", "candidates_considered", "deciding_cue", "non_clue_information_used",
          "key_quote", "key_quote_from", "notable", "public_vs_private")


def check(items, outs):
    problems = []
    seen = set()
    for o in outs:
        it = items.get(o.get("item_id"))
        if it is None:
            problems.append((o.get("item_id"), "unknown item"))
            continue
        if o["item_id"] in seen:
            problems.append((o["item_id"], "duplicate"))
        seen.add(o["item_id"])
        for f in FIELDS:
            if f not in o:
                problems.append((o["item_id"], "missing " + f))
        q = o.get("key_quote") or ""
        src = it.get("private_text") if o.get("key_quote_from") == "private" else it.get("public_text")
        if q and q not in (src or ""):
            problems.append((o["item_id"], "key quote not verbatim"))
        if len(q.split()) >= 30:
            problems.append((o["item_id"], "key quote has 30+ words"))
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    items = {}
    for fn in sorted(glob.glob(str(WORK / "batch-*.jsonl"))):
        for line in open(fn):
            r = json.loads(line)
            r["_batch"] = Path(fn).stem
            items[r["item_id"]] = r
    full = {json.loads(l)["item_id"]: json.loads(l) for l in open(WORK / "items.jsonl")}
    outs = {}
    report = {}
    for fn in sorted(glob.glob(str(WORK / "summaries-*.jsonl"))):
        rows = [json.loads(l) for l in open(fn)]
        probs = check(items, rows)
        report[Path(fn).name] = {"rows": len(rows), "problems": probs}
        if not probs:
            for r in rows:
                outs[r["item_id"]] = r
    if a.selftest:
        any_out = next(iter(outs.values()))
        broken = dict(any_out, key_quote=any_out["key_quote"] + " [altered]")
        print("selftest problems:", check(items, [broken]))
        return
    rows = []
    for iid in sorted(items):
        it, meta = items[iid], full[iid]
        o = outs.get(iid)
        srcs = meta.get("sources") or []
        if not srcs and meta.get("kit_file"):
            srcs = [{"path": meta["kit_file"], "sha256": meta.get("kit_sha256"), "locator": meta.get("reading_id"),
                     "response_id": meta.get("response_id"), "note": "public explanation only; raw reply not in the checkout"}]
        row = {
            "item_id": iid, "appears_in": it.get("appears_in"), "role": it["role"], "model": it["model"],
            "effort": it.get("effort"), "question_id": it.get("question_id"), "target": it.get("target"),
            "guess": it.get("guess"), "score": it.get("score"), "faithful": it.get("faithful"),
            "response_id": meta.get("response_id"),
            "private_trace_type": it.get("private_trace_type"), "private_trace_envelope": it.get("private_kind_envelope"),
            "private_chars": it.get("private_chars"), "public_text_kind": "clue" if it["role"] == "encoder" else "post-guess explanation",
            "public_chars": it.get("public_chars"), "public_from": it.get("public_from"),
            "sources": srcs, "showcase_file": meta.get("kit_file"), "showcase_sha256": meta.get("kit_sha256"),
        }
        if o:
            row.update({k: o[k] for k in FIELDS})
            row["ai_written"] = True
            row["summary_status"] = "written"
            row["summarizer"] = "AI-written by a Claude subagent of audit 07 (2026-11-30) from the recorded texts; checked mechanically for verbatim key quotes, not reviewed sentence by sentence"
        else:
            row["ai_written"] = None
            row["summary_status"] = ("not produced: the subagent assigned this batch was stopped by a safety classifier "
                                     "(reasoning_extraction); the batch was not re-dispatched or attempted by the auditor")
        rows.append(row)
    (OUT / "data").mkdir(exist_ok=True)
    with open(OUT / "data" / "cot_summaries.jsonl", "w") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    written = sum(r["summary_status"] == "written" for r in rows)
    print(json.dumps({"rows": len(rows), "summaries_written": written, "not_produced": len(rows) - written,
                      "batch_checks": {k: {"rows": v["rows"], "problems": len(v["problems"])} for k, v in report.items()}}, indent=1))


if __name__ == "__main__":
    main()
