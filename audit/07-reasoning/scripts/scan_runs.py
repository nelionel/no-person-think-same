"""Pass 1 over runs/: one record per model call, with the provider's raw usage and the recorded reasoning.

For every source run folder (it has responses.jsonl and is not DERIVED), read the three
logs (encode / decode / evaluate rows), games.csv (outcome, score) and stream
responses.jsonl. Each reply body is parsed into: visible content, private reasoning
(reasoning.text / reasoning.summary / encrypted / message.reasoning), and the usage
fields exactly as reported (reasoning_tokens_raw is None when the provider sent no
such field: the harness logs record that case as 0).

Writes to OUT (default: audit/07-reasoning/_work):
  calls.jsonl.gz   one row per reply line (HTTP error replies flagged), no long texts
  texts.jsonl.gz   encode/decode replies only: private reasoning text and public text
Usage: python3 -B audit/07-reasoning/scripts/scan_runs.py --repo ~/UniversalSemanticTunneling
"""
import argparse
import csv
import gzip
import json
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ustlib import parse_json_reply, private_text, sha256_file, trace_from_body  # noqa: E402

csv.field_size_limit(1 << 30)


def paper_sources(repo: Path) -> set:
    data = json.loads((repo / "site/review/data.json").read_text())
    return {s["run"] for s in data["facts"]["sources"]}


def source_runs(repo: Path) -> list:
    out = []
    for d in sorted((repo / "runs").iterdir()):
        if d.is_dir() and (d / "responses.jsonl").is_file() and not (d / "DERIVED").exists():
            out.append(d.name)
    return out


def load_rows(folder: Path) -> dict:
    rows = {}
    for name in ("encodings.jsonl", "decodings.jsonl", "evaluations.jsonl"):
        p = folder / name
        if not p.is_file():
            continue
        with p.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                rid = r.get("row_id")
                if not rid:
                    continue
                stage = r.get("stage")
                player = r.get("encoder") if stage == "encode" else r.get("decoder") if stage == "decode" else r.get("evaluator")
                req = r.get("request")
                if isinstance(req, str):
                    try:
                        req = json.loads(req)
                    except ValueError:
                        req = None
                reqd = req if isinstance(req, dict) else {}
                ft = r.get("first_try") if isinstance(r.get("first_try"), dict) else None
                rows[rid] = {
                    "stage": stage,
                    "model": (player or {}).get("model"),
                    "effort": (player or {}).get("effort"),
                    "encoder_model": (r.get("encoder") or {}).get("model"),
                    "encoder_effort": (r.get("encoder") or {}).get("effort"),
                    "question_id": r.get("question_id"),
                    "version": r.get("version"),
                    "game_id": r.get("game_id"),
                    "encoding_id": r.get("encoding_id"),
                    "calls": r.get("calls"),
                    "error": r.get("error"),
                    "fail_reason": r.get("fail_reason"),
                    "latency_s": r.get("latency_s"),
                    "first_try_latency_s": (ft or {}).get("latency_s"),
                    "max_tokens": r.get("max_tokens"),
                    "request_reasoning": reqd.get("reasoning"),
                    "request_provider": reqd.get("provider"),
                    "request_max_tokens": reqd.get("max_tokens"),
                    "downgrades": r.get("downgrades") or [],
                    "row_response_id": r.get("response_id"),
                    "log_reasoning_tokens": (r.get("usage") or {}).get("reasoning_tokens"),
                    "skipped": r.get("skipped"),
                    "guess": r.get("guess"),
                    "score": r.get("score"),
                    "method": r.get("method"),
                }
    return rows


def load_games(folder: Path, run: str):
    dec, enc = {}, defaultdict(list)
    p = folder / "games.csv"
    if not p.is_file():
        return dec, enc
    with p.open(newline="", encoding="utf-8") as fh:
        for g in csv.DictReader(fh):
            if g.get("source_run") and g["source_run"] != run:
                continue
            sp = g.get("score_played")
            score = float(sp) if sp not in (None, "") else None
            if g.get("decode_row_id"):
                dec[g["decode_row_id"]] = {"outcome": g.get("outcome"), "score_played": score,
                                           "decode_response_id": g.get("decode_response_id")}
            if g.get("encode_response_id"):
                enc[g["encode_response_id"]].append({"outcome": g.get("outcome"), "score_played": score,
                                                     "decoder_model": g.get("decoder_model"),
                                                     "decoder_effort": g.get("decoder_effort"),
                                                     "decode_response_id": g.get("decode_response_id")})
    return dec, dict(enc)


def scan_run(args):
    repo, run, out_dir, paper = args
    folder = Path(repo) / "runs" / run
    rows = load_rows(folder)
    dec_games, enc_games = load_games(folder, run)
    resp_path = folder / "responses.jsonl"
    resp_sha = sha256_file(resp_path)
    calls_path = Path(out_dir) / f"calls-{run}.jsonl.gz"
    texts_path = Path(out_dir) / f"texts-{run}.jsonl.gz"
    n = 0
    with resp_path.open(encoding="utf-8") as fh, gzip.open(calls_path, "wt", encoding="utf-8") as fc, \
            gzip.open(texts_path, "wt", encoding="utf-8") as ft:
        for lineno, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                fc.write(json.dumps({"run": run, "line": lineno, "unparseable_line": True}) + "\n")
                continue
            body = rec.get("body")
            tr = trace_from_body(body) if isinstance(body, dict) else None
            row = rows.get(rec.get("row_id"), {})
            stage = rec.get("stage") or row.get("stage")
            role = {"encode": "encoder", "decode": "decoder", "evaluate": "evaluator"}.get(stage, stage)
            is_error_reply = "http_try" in rec
            final = (not is_error_reply) and (rec.get("try") == (row.get("calls") or 1))
            out = {
                "run": run, "paper46": run in paper, "line": lineno, "row_id": rec.get("row_id"),
                "role": role, "try": rec.get("try"), "http_try": rec.get("http_try"),
                "error_reply": is_error_reply, "final": final,
                "response_id": rec.get("response_id"),
                "model": row.get("model"), "effort": row.get("effort"),
                "encoder_model": row.get("encoder_model"), "encoder_effort": row.get("encoder_effort"),
                "question_id": row.get("question_id"), "version": row.get("version"),
                "game_id": row.get("game_id"), "encoding_id": row.get("encoding_id"),
                "row_found": bool(row), "settled": row.get("error") is None if row else None,
                "fail_reason": row.get("fail_reason"), "calls": row.get("calls"),
                "row_latency_s": row.get("latency_s"), "first_try_latency_s": row.get("first_try_latency_s"),
                "request_reasoning": row.get("request_reasoning"), "request_max_tokens": row.get("request_max_tokens"),
                "request_provider": row.get("request_provider"), "downgrades": row.get("downgrades"),
                "log_reasoning_tokens": row.get("log_reasoning_tokens"),
                "body_is_completion": tr is not None,
            }
            if tr is not None:
                kind, ptext = private_text(tr)
                out.update({
                    "model_returned": tr["model_returned"], "provider": tr["provider"],
                    "finish_reason": tr["finish_reason"], "native_finish_reason": tr["native_finish_reason"],
                    "completion_tokens": tr["completion_tokens"], "prompt_tokens": tr["prompt_tokens"],
                    "reasoning_tokens_raw": tr["reasoning_tokens_raw"], "details_present": tr["details_present"],
                    "usage_present": tr["usage_present"],
                    "content_chars": len(tr["content"]), "private_kind": kind, "private_chars": len(ptext),
                    "text_chars": len(tr["reasoning_text"] or tr["reasoning_content"]),
                    "summary_chars": len(tr["reasoning_summary"]), "field_chars": len(tr["reasoning_field"]),
                    "encrypted_blocks": tr["encrypted_blocks"], "encrypted_chars": tr["encrypted_chars"],
                    "detail_types_other": tr["detail_types_other"], "has_reasoning_content": bool(tr["reasoning_content"]),
                })
            else:
                out["body_keys"] = sorted(body.keys())[:12] if isinstance(body, dict) else None
            if role == "decoder" and final:
                g = dec_games.get(rec.get("row_id"))
                if g:
                    out["outcome"] = g["outcome"]
                    out["score_played"] = g["score_played"]
            fc.write(json.dumps(out) + "\n")
            if tr is not None and role in ("encoder", "decoder") and not is_error_reply:
                parsed = parse_json_reply(tr["content"])
                guess = public = None
                if isinstance(parsed, dict):
                    if role == "decoder":
                        guess = parsed.get("guess") if isinstance(parsed.get("guess"), str) else None
                        public = parsed.get("reasoning") if isinstance(parsed.get("reasoning"), str) else None
                    else:
                        public = parsed.get("explanation") if isinstance(parsed.get("explanation"), str) else None
                kind, ptext = private_text(tr)
                ft.write(json.dumps({
                    "source": f"runs/{run}/responses.jsonl", "source_sha256": resp_sha, "line": lineno,
                    "run": run, "paper46": run in paper, "row_id": rec.get("row_id"), "final": final,
                    "response_id": rec.get("response_id"), "role": role,
                    "model": row.get("model"), "effort": row.get("effort"),
                    "question_id": row.get("question_id"), "version": row.get("version"),
                    "game_id": row.get("game_id") or row.get("encoding_id"),
                    "private_kind": kind, "private_text": ptext,
                    "public_text": public if public is not None else tr["content"],
                    "public_parsed": public is not None, "guess": guess,
                    "score_played": (dec_games.get(rec.get("row_id")) or {}).get("score_played") if role == "decoder" else None,
                }) + "\n")
            n += 1
    with open(Path(out_dir) / f"encgames-{run}.json", "w") as fh:
        json.dump(enc_games, fh)
    return run, n, resp_sha


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[1] / "_work" / "runs-scan")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    repo = a.repo.expanduser().resolve()
    a.out.mkdir(parents=True, exist_ok=True)
    paper = paper_sources(repo)
    runs = a.only or source_runs(repo)
    jobs = [(str(repo), r, str(a.out), paper) for r in runs]
    manifest = {}
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        for run, n, sha in ex.map(scan_run, jobs):
            manifest[run] = {"lines": n, "responses_sha256": sha, "paper46": run in paper}
            print(run, n, flush=True)
    (a.out / "manifest.json").write_text(json.dumps(manifest, indent=1))


if __name__ == "__main__":
    main()
