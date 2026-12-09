"""Pass 1 over results/ (follow-up studies): every recorded provider reply, wherever it is stored.

Walks results/** for *.sse.gz / *.sse (streamed replies), *.json.gz, *.json and *.jsonl (receipts
that embed whole reply bodies). Each reply becomes one flat trace (ustlib). Request records
(any JSON object with a gen- response_id, or a 'hops' list of them, plus role/model/effort fields)
are indexed so a reply can be given its role, model, effort, question and clue id. When no request
record names a reply, the role is inferred from the reply's JSON keys (guess -> decoder,
explanation -> encoder, score -> evaluator).

Writes OUT/results-calls.jsonl.gz, OUT/results-texts.jsonl.gz, OUT/results-requests.json.
Usage: python3 -B audit/07-reasoning/scripts/scan_results.py --repo ~/UniversalSemanticTunneling
"""
import argparse
import gzip
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ustlib import find_bodies, parse_json_reply, parse_sse, private_text, role_from_content, sha256_file, trace_from_body  # noqa: E402

ROLE = {"decode": "decoder", "decoder": "decoder", "reader": "decoder", "read": "decoder",
        "encode": "encoder", "encoder": "encoder", "writer": "encoder", "write": "encoder",
        "evaluate": "evaluator", "evaluator": "evaluator", "judge": "evaluator", "grade": "evaluator"}
META = ("role", "stage", "model", "effort", "question", "question_id", "qid", "clue_id", "word_list", "version",
        "word_cap", "percent", "level", "slot", "study", "series", "id", "mask_percent", "draw", "seed", "decoding_seed")


def collect_requests(obj, path, out, depth=0):
    if depth > 8:
        return
    if isinstance(obj, dict):
        ids = []
        rid = obj.get("response_id")
        if isinstance(rid, str) and rid.startswith("gen-"):
            ids.append(rid)
        for h in obj.get("hops") or []:
            if isinstance(h, dict) and isinstance(h.get("response_id"), str):
                ids.append(h["response_id"])
        if ids and any(k in obj for k in ("role", "stage", "model", "question", "clue_id")):
            meta = {k: obj.get(k) for k in META if k in obj and not isinstance(obj.get(k), (dict, list))}
            meta["request_file"] = path
            for i in ids:
                out.setdefault(i, meta)
        for v in obj.values():
            if isinstance(v, (dict, list)):
                collect_requests(v, path, out, depth + 1)
    elif isinstance(obj, list):
        for v in obj:
            if isinstance(v, (dict, list)):
                collect_requests(v, path, out, depth + 1)


def process(args):
    repo, paths = args
    calls, texts, reqs = [], [], {}
    for rel in paths:
        p = Path(repo) / rel
        name = p.name
        try:
            if name.endswith(".sse.gz") or name.endswith(".sse"):
                raw = gzip.open(p, "rt", encoding="utf-8", errors="replace").read() if name.endswith(".gz") else p.read_text(errors="replace")
                tr = parse_sse(raw)
                found = [("$", tr)] if tr else []
            else:
                if name.endswith(".json.gz"):
                    raw = gzip.open(p, "rt", encoding="utf-8", errors="replace").read()
                else:
                    if p.stat().st_size > 200_000_000:
                        continue
                    raw = p.read_text(encoding="utf-8", errors="replace")
                objs = []
                if name.endswith(".jsonl"):
                    for line in raw.splitlines():
                        line = line.strip()
                        if line:
                            try:
                                objs.append(json.loads(line))
                            except ValueError:
                                pass
                else:
                    try:
                        objs.append(json.loads(raw))
                    except ValueError:
                        objs = []
                found = []
                for o in objs:
                    collect_requests(o, rel, reqs)
                    for jp, body in find_bodies(o):
                        tr = trace_from_body(body)
                        if tr:
                            found.append((jp, tr))
        except (OSError, EOFError, ValueError) as exc:
            calls.append({"path": rel, "read_error": str(exc)[:200]})
            continue
        if not found:
            continue
        sha = sha256_file(p)
        for jp, tr in found:
            kind, ptext = private_text(tr)
            role_c = role_from_content(tr.get("content") or "")
            calls.append({
                "path": rel, "json_path": jp, "source_sha256": sha, "study": rel.split("/")[1] if rel.count("/") >= 1 else rel,
                "response_id": tr.get("response_id"), "model_returned": tr.get("model_returned"), "provider": tr.get("provider"),
                "finish_reason": tr.get("finish_reason"), "streamed": tr.get("streamed"),
                "completion_tokens": tr.get("completion_tokens"), "reasoning_tokens_raw": tr.get("reasoning_tokens_raw"),
                "content_chars": len(tr.get("content") or ""), "private_kind": kind, "private_chars": len(ptext),
                "summary_chars": len(tr.get("reasoning_summary") or ""), "text_chars": len(tr.get("reasoning_text") or tr.get("reasoning_content") or ""),
                "encrypted_blocks": tr.get("encrypted_blocks"), "role_from_content": role_c,
            })
            parsed = parse_json_reply(tr.get("content") or "")
            guess = public = None
            if isinstance(parsed, dict):
                if isinstance(parsed.get("guess"), str):
                    guess = parsed["guess"]
                for k in ("reasoning", "explanation"):
                    if isinstance(parsed.get(k), str):
                        public = parsed[k]
                        break
            texts.append({"path": rel, "json_path": jp, "source_sha256": sha, "response_id": tr.get("response_id"),
                          "model_returned": tr.get("model_returned"), "role_from_content": role_c,
                          "private_kind": kind, "private_text": ptext,
                          "public_text": public if public is not None else (tr.get("content") or ""),
                          "public_parsed": public is not None, "guess": guess})
    return calls, texts, reqs


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[1] / "_work" / "results-scan")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    repo = a.repo.expanduser().resolve()
    a.out.mkdir(parents=True, exist_ok=True)
    rels = []
    for root, dirs, files in os.walk(repo / "results"):
        dirs[:] = [d for d in dirs if d not in ("__pycache__", "gallery-cache")]
        for f in files:
            if f.endswith((".sse.gz", ".sse", ".json.gz", ".json", ".jsonl")):
                rels.append(str((Path(root) / f).relative_to(repo)))
    rels.sort()
    chunks = [rels[i:i + 400] for i in range(0, len(rels), 400)]
    allreq = {}
    n_calls = n_texts = 0
    with gzip.open(a.out / "results-calls.jsonl.gz", "wt") as fc, gzip.open(a.out / "results-texts.jsonl.gz", "wt") as ft, \
            ProcessPoolExecutor(max_workers=a.workers) as ex:
        for calls, texts, reqs in ex.map(process, [(str(repo), c) for c in chunks]):
            for c in calls:
                fc.write(json.dumps(c) + "\n")
            for t in texts:
                ft.write(json.dumps(t) + "\n")
            n_calls += len(calls)
            n_texts += len(texts)
            for k, v in reqs.items():
                allreq.setdefault(k, v)
    (a.out / "results-requests.json").write_text(json.dumps(allreq))
    print("files", len(rels), "replies", n_calls, "texts", n_texts, "request records", len(allreq))


if __name__ == "__main__":
    main()
