"""Job A checks 1, 2, 4, 5, 6: the 45 Kimi K3.1 Pro "effort none" receipts.

Reads results/kimi-cot-free-v1 (plan.json, answers/, receipts/), site/review/data.json (question
difficulty), site/review/cot-free-decoding.json and docs/preprint/anc/kimi-depth.json (published
numbers), and the per-call records from scan_runs.py (Kimi calls with reasoning, for the latency and
characters-per-token comparisons).

Writes data/kimi_receipts.csv (45 rows) and data/kimi_audit_summary.json.
Usage: python3 -B audit/07-reasoning/scripts/kimi_audit.py --repo ~/UniversalSemanticTunneling
"""
import argparse
import csv
import glob
import gzip
import hashlib
import json
import statistics
import sys
from collections import Counter, OrderedDict
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
sys.path.insert(0, str(HERE))
from ustlib import sha256_file  # noqa: E402

KIMI = "moonshotai/kimi-k3.1-pro"


def read(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def pearson(x, y):
    mx, my = statistics.mean(x), statistics.mean(y)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    sx = sum((a - mx) ** 2 for a in x) ** .5
    sy = sum((b - my) ** 2 for b in y) ** .5
    return sxy / (sx * sy)


def ranks(v):
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(x, y):
    return pearson(ranks(x), ranks(y))


def audit_receipt(path: Path):
    rec = read(path)
    reply = rec["reply"]
    raw = reply.get("raw") or {}
    msg = (raw.get("choices") or [{}])[0].get("message") or {}
    usage_raw = raw.get("usage") or {}
    det = usage_raw.get("completion_tokens_details") or {}
    content = msg.get("content") or ""
    try:
        obj = json.loads(content, object_pairs_hook=OrderedDict)
        keys = list(obj)
        parsed_ok = True
    except ValueError:
        obj, keys, parsed_ok = None, [], False
    guess = obj.get("guess") if isinstance(obj, dict) else None
    expl = obj.get("reasoning") if isinstance(obj, dict) else None
    stripped = content.lstrip()
    req = reply.get("request") or {}
    return rec, {
        "receipt_sha256": sha256_file(path),
        "recorded_utc": rec.get("recorded_utc"),
        "accepted": rec.get("accepted") is not None,
        "problem": rec.get("problem"),
        "req_model": req.get("model"),
        "req_reasoning": json.dumps(req.get("reasoning"), sort_keys=True),
        "req_max_tokens": req.get("max_tokens"),
        "req_provider": json.dumps(req.get("provider"), sort_keys=True),
        "req_response_format": json.dumps(req.get("response_format"), sort_keys=True),
        "req_temperature": req.get("temperature"),
        "req_extra_keys": ",".join(sorted(k for k in req if k not in ("model", "messages", "max_tokens", "reasoning", "provider", "response_format"))),
        "req_prompt_sha256": (req.get("messages") or [{}])[0].get("content_sha256"),
        "model_returned": reply.get("model_returned"),
        "raw_model": raw.get("model"),
        "provider": reply.get("provider"),
        "http_status": reply.get("http_status"),
        "http_attempts": reply.get("attempts"),
        "tries": len(reply.get("tries") or []),
        "earlier_replies": len(reply.get("earlier_replies") or []),
        "downgrades": ",".join(reply.get("downgrades") or []),
        "error": reply.get("error"),
        "finish_reason": reply.get("finish_reason"),
        "native_finish_reason": reply.get("native_finish_reason"),
        "reasoning_tokens_usage_raw": det.get("reasoning_tokens") if "reasoning_tokens" in det else "ABSENT",
        "generation_native_tokens_reasoning": (rec.get("generation") or {}).get("native_tokens_reasoning", ""),
        "msg_keys": ",".join(sorted(msg.keys())),
        "msg_reasoning_value": json.dumps(msg.get("reasoning")),
        "msg_has_reasoning_details": "reasoning_details" in msg,
        "msg_has_reasoning_content": "reasoning_content" in msg,
        "completion_tokens": usage_raw.get("completion_tokens"),
        "prompt_tokens": usage_raw.get("prompt_tokens"),
        "latency_s": reply.get("latency_s"),
        "content_chars": len(content),
        "content_starts_with_guess_key": stripped.startswith('{"guess"') or stripped.startswith('{ "guess"'),
        "json_parsed": parsed_ok,
        "json_keys": "|".join(keys),
        "guess_first": bool(keys) and keys[0] == "guess",
        "guess_chars": len(guess) if isinstance(guess, str) else "",
        "explanation_chars": len(expl) if isinstance(expl, str) else "",
        "guess": guess,
        "chars_before_json": len(content) - len(stripped),
        "cost_usd": usage_raw.get("cost"),
        "system_fingerprint": reply.get("system_fingerprint"),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--scan", type=Path, default=OUT / "_work" / "runs-scan")
    ap.add_argument("--out", type=Path, default=OUT / "data")
    a = ap.parse_args()
    repo = a.repo.expanduser().resolve()
    study = repo / "results/kimi-cot-free-v1"
    plan = read(study / "plan.json")
    data = read(repo / "site/review/data.json")
    published = read(repo / "site/review/cot-free-decoding.json")
    depth = read(repo / "docs/preprint/anc/kimi-depth.json")
    qdiff = {q["id"]: q for q in data["questions"]}
    pub = {c["id"]: c for c in published["cases"]}
    dep = {c["question"]: c for c in depth["cases"]}

    rows, problems = [], []
    receipt_files = sorted(glob.glob(str(study / "receipts/*/*.json")))
    role_counts = Counter(Path(f).name.rsplit("-", 1)[0] for f in receipt_files)
    for case in plan["cases"]:
        qid = case["id"]
        folder = study / "receipts" / qid
        dec_files = sorted(folder.glob("decoder-*.json"))
        eva_files = sorted(folder.glob("evaluator-*.json"))
        ans = read(study / "answers" / f"{qid}.json")
        rec, row = audit_receipt(dec_files[-1])
        grade = ans.get("grade") or {}
        q = qdiff[qid]
        row.update({
            "question": qid, "target": case["target"], "family": case["family"], "vocabulary": case["vocabulary"],
            "writer": case["writer"], "writer_effort": case["writer_effort"], "source_run": case["source_run"],
            "encoding_index": case["encoding_index"], "clue_words": case["words"], "clue_crossed": case["crossed"],
            "history_mean": case["history_mean"], "history_readers": case["history_readers"],
            "history_reads": case["history_reads"], "eligible_clues": case["eligible_clues"],
            "decoder_receipts": len(dec_files), "evaluator_receipts": len(eva_files),
            "receipt_path": str(dec_files[-1].relative_to(repo)),
            "prompt_sha256_plan": case["prompt_sha256"],
            "prompt_hash_matches": case["prompt_sha256"] == row["req_prompt_sha256"] == rec["reply"].get("prompt_sha256"),
            "prompt_text_hash_ok": hashlib.sha256(rec["prompt"].encode()).hexdigest() == case["prompt_sha256"],
            "grade": grade.get("score"), "grade_method": grade.get("method"),
            "grade_model": grade.get("model", "exact-matcher" if grade.get("method") != "evaluator" else ""),
            "literal_match": ans.get("literal_match", ""),
            "psi_low": round(100 + q["sets"]["low"]["difficulty"], 3),
            "psi_high": round(100 + q["sets"]["high"]["difficulty"], 3),
            "published_grade": (pub.get(qid, {}).get("grade") or {}).get("score"),
            "kimi_depth_grade": dep.get(qid, {}).get("score"),
            "accepted_explanation_matches_content": (rec.get("accepted") or {}).get("explanation") == (json.loads(rec["reply"]["raw"]["choices"][0]["message"]["content"]).get("reasoning")),
        })
        if eva_files:
            erec = read(eva_files[-1])
            row["evaluator_model_returned"] = erec["reply"].get("model_returned")
            row["evaluator_req_reasoning"] = json.dumps(erec["reply"]["request"].get("reasoning"))
            row["evaluator_http_attempts"] = erec["reply"].get("attempts")
            row["evaluator_accepted"] = erec.get("accepted") is not None
        rows.append(row)

    cols = ["question", "target", "family", "vocabulary", "writer", "writer_effort", "source_run", "encoding_index",
            "clue_words", "clue_crossed", "history_mean", "history_readers", "history_reads", "eligible_clues",
            "decoder_receipts", "evaluator_receipts", "accepted", "problem", "recorded_utc",
            "req_model", "req_reasoning", "req_max_tokens", "req_provider", "req_response_format", "req_temperature",
            "req_extra_keys", "req_prompt_sha256", "prompt_hash_matches", "prompt_text_hash_ok",
            "model_returned", "raw_model", "provider", "http_status", "http_attempts", "tries", "earlier_replies",
            "downgrades", "error", "finish_reason", "native_finish_reason", "reasoning_tokens_usage_raw",
            "generation_native_tokens_reasoning", "msg_keys", "msg_reasoning_value", "msg_has_reasoning_details",
            "msg_has_reasoning_content", "completion_tokens", "prompt_tokens", "latency_s", "content_chars",
            "chars_before_json", "content_starts_with_guess_key", "json_parsed", "json_keys", "guess_first",
            "guess_chars", "explanation_chars", "guess", "grade", "grade_method", "grade_model", "literal_match",
            "published_grade", "kimi_depth_grade", "psi_low", "psi_high", "evaluator_model_returned",
            "evaluator_req_reasoning", "evaluator_http_attempts", "evaluator_accepted",
            "accepted_explanation_matches_content", "cost_usd", "system_fingerprint", "receipt_path", "receipt_sha256"]
    a.out.mkdir(parents=True, exist_ok=True)
    with open(a.out / "kimi_receipts.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    grades = [r["grade"] for r in rows]
    psi = [r["psi_low"] for r in rows]
    psih = [r["psi_high"] for r in rows]
    summary = {
        "n_cases": len(rows), "receipt_files": dict(role_counts),
        "all_one_decoder_receipt": all(r["decoder_receipts"] == 1 for r in rows),
        "all_accepted": all(r["accepted"] for r in rows),
        "http_attempts": dict(Counter(r["http_attempts"] for r in rows)),
        "earlier_replies_total": sum(r["earlier_replies"] for r in rows),
        "req_reasoning": dict(Counter(r["req_reasoning"] for r in rows)),
        "req_max_tokens": dict(Counter(r["req_max_tokens"] for r in rows)),
        "req_provider": dict(Counter(r["req_provider"] for r in rows)),
        "req_response_format": dict(Counter(r["req_response_format"] for r in rows)),
        "req_temperature": dict(Counter(str(r["req_temperature"]) for r in rows)),
        "model_returned": dict(Counter(r["model_returned"] for r in rows)),
        "provider": dict(Counter(r["provider"] for r in rows)),
        "finish_reason": dict(Counter(r["finish_reason"] for r in rows)),
        "native_finish_reason": dict(Counter(r["native_finish_reason"] for r in rows)),
        "reasoning_tokens_usage_raw": dict(Counter(str(r["reasoning_tokens_usage_raw"]) for r in rows)),
        "msg_reasoning_value": dict(Counter(r["msg_reasoning_value"] for r in rows)),
        "msg_keys": dict(Counter(r["msg_keys"] for r in rows)),
        "any_reasoning_details": sum(r["msg_has_reasoning_details"] for r in rows),
        "any_reasoning_content": sum(r["msg_has_reasoning_content"] for r in rows),
        "guess_first": sum(r["guess_first"] for r in rows),
        "json_keys": dict(Counter(r["json_keys"] for r in rows)),
        "chars_before_json": dict(Counter(r["chars_before_json"] for r in rows)),
        "prompt_hash_matches": sum(r["prompt_hash_matches"] for r in rows),
        "completion_tokens": {"min": min(r["completion_tokens"] for r in rows), "median": statistics.median(r["completion_tokens"] for r in rows),
                              "max": max(r["completion_tokens"] for r in rows), "sum": sum(r["completion_tokens"] for r in rows)},
        "content_chars": {"min": min(r["content_chars"] for r in rows), "median": statistics.median(r["content_chars"] for r in rows),
                          "max": max(r["content_chars"] for r in rows)},
        "explanation_chars": {"min": min(r["explanation_chars"] for r in rows), "median": statistics.median(r["explanation_chars"] for r in rows),
                              "max": max(r["explanation_chars"] for r in rows)},
        "guess_chars": {"min": min(r["guess_chars"] for r in rows), "median": statistics.median(r["guess_chars"] for r in rows),
                        "max": max(r["guess_chars"] for r in rows)},
        "chars_per_completion_token": {"median": round(statistics.median(r["content_chars"] / r["completion_tokens"] for r in rows), 3),
                                       "min": round(min(r["content_chars"] / r["completion_tokens"] for r in rows), 3),
                                       "max": round(max(r["content_chars"] / r["completion_tokens"] for r in rows), 3)},
        "latency_s": {"min": min(r["latency_s"] for r in rows), "median": statistics.median(r["latency_s"] for r in rows),
                      "max": max(r["latency_s"] for r in rows)},
        "completion_tokens_per_s": {"median": round(statistics.median(r["completion_tokens"] / r["latency_s"] for r in rows), 2),
                                    "min": round(min(r["completion_tokens"] / r["latency_s"] for r in rows), 2),
                                    "max": round(max(r["completion_tokens"] / r["latency_s"] for r in rows), 2)},
        "grade_counts": dict(sorted(Counter(str(g) for g in grades).items())),
        "full": sum(g == 3 for g in grades), "zero": sum(g == 0 for g in grades),
        "partial": sum(0 < g < 3 for g in grades), "mean": statistics.mean(grades),
        "grade_methods": dict(Counter(r["grade_method"] for r in rows)),
        "strings": {r["question"]: r["grade"] for r in rows if r["question"].startswith("H")},
        "history_mean_counts": dict(Counter(r["history_mean"] for r in rows)),
        "pearson_low": pearson(psi, grades), "spearman_low": spearman(psi, grades),
        "pearson_high": pearson(psih, grades), "spearman_high": spearman(psih, grades),
        "published_grade_mismatch": [r["question"] for r in rows if r["published_grade"] != r["grade"]],
        "kimi_depth_grade_mismatch": [r["question"] for r in rows if r["kimi_depth_grade"] != r["grade"]],
        "recorded_utc_range": [min(r["recorded_utc"] for r in rows), max(r["recorded_utc"] for r in rows)],
        "plan_created_utc": plan["created_utc"],
    }

    # Comparison: Kimi K3.1 Pro calls with reasoning in runs/ (from scan_runs.py)
    ref = []
    for fn in glob.glob(str(a.scan / "calls-*.jsonl.gz")):
        with gzip.open(fn, "rt") as fh:
            for line in fh:
                r = json.loads(line)
                if r.get("model") == KIMI and r.get("final") and r.get("body_is_completion") and r.get("completion_tokens"):
                    ref.append(r)
    seen = set()
    ref = [r for r in ref if not (r["response_id"] in seen or seen.add(r["response_id"]))]
    by_prov = {}
    for r in ref:
        lat = r.get("row_latency_s")
        if r.get("calls") == 2 and r.get("first_try_latency_s"):
            lat = lat - r["first_try_latency_s"]
        key = (r.get("provider"), r.get("effort"), r.get("role"))
        d = by_prov.setdefault(key, {"n": 0, "tps": [], "vis_cpt": [], "all_cpt": [], "rt0": 0, "lat": []})
        d["n"] += 1
        if lat and lat > 0:
            d["tps"].append(r["completion_tokens"] / lat)
            d["lat"].append(lat)
        rt = r.get("reasoning_tokens_raw")
        if rt == 0:
            d["rt0"] += 1
        if rt is not None and r["completion_tokens"] - rt > 20 and r.get("content_chars"):
            d["vis_cpt"].append(r["content_chars"] / (r["completion_tokens"] - rt))
        if r.get("private_chars") and r.get("content_chars"):
            d["all_cpt"].append((r["content_chars"] + r["private_chars"]) / r["completion_tokens"])
    comp = []
    for (prov, eff, role), d in sorted(by_prov.items(), key=lambda kv: tuple(str(x) for x in kv[0])):
        comp.append({"provider": prov, "effort": eff, "role": role, "calls": d["n"], "zero_reported": d["rt0"],
                     "median_completion_tokens_per_s": round(statistics.median(d["tps"]), 2) if d["tps"] else None,
                     "median_latency_s": round(statistics.median(d["lat"]), 2) if d["lat"] else None,
                     "median_visible_chars_per_visible_token": round(statistics.median(d["vis_cpt"]), 3) if d["vis_cpt"] else None,
                     "median_all_chars_per_completion_token": round(statistics.median(d["all_cpt"]), 3) if d["all_cpt"] else None})
    summary["kimi_reasoning_calls_in_runs"] = comp
    summary["kimi_reasoning_calls_in_runs_total"] = len(ref)
    # earlier same-prompt readings
    prompts = {c["prompt_sha256"]: c["id"] for c in plan["cases"]}
    same = []
    for fn in glob.glob(str(repo / "runs/*/decodings.jsonl")):
        run = Path(fn).parent.name
        if (Path(fn).parent / "DERIVED").exists():
            continue
        with open(fn) as fh:
            for line in fh:
                if '"prompt_sha256"' not in line:
                    continue
                r = json.loads(line)
                if r.get("prompt_sha256") in prompts:
                    same.append({"run": run, "question": prompts[r["prompt_sha256"]], "decoder": r["decoder"]["model"],
                                 "effort": r["decoder"]["effort"], "response_id": r.get("response_id"),
                                 "guess": r.get("guess"), "reasoning_tokens_log": (r.get("usage") or {}).get("reasoning_tokens"),
                                 "provider": r.get("provider"), "max_tokens": r.get("max_tokens")})
    seen = set()
    same = [s for s in same if not (s["response_id"] in seen or seen.add(s["response_id"]))]
    summary["same_prompt_earlier_reads_total"] = len(same)
    summary["same_prompt_earlier_reads_by_decoder"] = dict(Counter(s["decoder"] for s in same))
    summary["same_prompt_earlier_kimi_reads"] = [s for s in same if s["decoder"] == KIMI]
    summary["inputs_sha256"] = {
        "results/kimi-cot-free-v1/plan.json": sha256_file(study / "plan.json"),
        "site/review/data.json": sha256_file(repo / "site/review/data.json"),
        "site/review/cot-free-decoding.json": sha256_file(repo / "site/review/cot-free-decoding.json"),
        "docs/preprint/anc/kimi-depth.json": sha256_file(repo / "docs/preprint/anc/kimi-depth.json"),
    }
    (a.out / "kimi_audit_summary.json").write_text(json.dumps(summary, indent=1, default=str))
    print(json.dumps({k: v for k, v in summary.items() if k not in ("kimi_reasoning_calls_in_runs",)}, indent=1, default=str)[:9000])
    for c in comp:
        print(c)


if __name__ == "__main__":
    main()
