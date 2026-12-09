#!/usr/bin/env python3
"""Build data/studies/new-secrets-20261202/ (Test B: 24 fresh random secrets N01-N24) from the run folder.

Test B checks whether the writer gaps GPT-6.2 Astra minus GPT-6 Astra and GPT-6.2 Sol minus GPT-6.1 Sol hold on
24 secrets drawn at random from public lists (Wikipedia Vital Articles Level 3, Brysbaert concreteness nouns,
Wiktionary English proverbs) with seed 20261202, rather than on the 45 benchmark secrets.

Writes to data/studies/new-secrets-20261202/:
  questions.json      the 24 secrets (N01-N24), sources, draw ranks, and judge anchors
  encodings.jsonl.gz  384 messages (4 writers x 2 efforts x 2 word lists x 24 secrets)
  readings.jsonl.gz   1,536 readings (4 fixed readers per message), response ids hashed
  summary.json        counts, paired writer gaps (overall, by effort, by word list, by kind) with secret-cluster CIs
  README.md           design, results, and limits

Reads only the run folder, questions file, and draw record; never writes there. No network, no key.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import math
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "studies" / "new-secrets-20261202"
RESP_RE = re.compile(r"\bgen-[0-9]{9,}-[A-Za-z0-9]{12,}\b")
PAIRS = [
    ("openai/gpt-6.2-astra", "openai/gpt-6-astra", "gpt-6.2-astra minus gpt-6-astra"),
    ("openai/gpt-6.2-sol", "openai/gpt-6.1-sol", "gpt-6.2-sol minus gpt-6.1-sol"),
]
SEED = 20261202
N_BOOT = 4000


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def hash_resp_id(rid: str | None) -> str | None:
    if not rid or not isinstance(rid, str):
        return rid
    return "gen-" + hashlib.sha256(rid.encode("utf-8")).hexdigest()[:20]


def write_gz_jsonl(path: Path, rows: list[dict]) -> int:
    n = 0
    with path.open("wb") as raw:
        with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0, compresslevel=9) as gz:
            with io.TextIOWrapper(gz, encoding="utf-8", newline="\n") as out:
                for row in rows:
                    out.write(json.dumps(row, ensure_ascii=False, sort_keys=True))
                    out.write("\n")
                    n += 1
    return n


def read_jsonl(path: Path) -> list[dict]:
    out = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                out.append(json.loads(line))
    return out


def num(v) -> float:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0.0


def cost_of(row: dict | None) -> float | None:
    if not row:
        return None
    total = num((row.get("usage") or {}).get("cost"))
    first = row.get("first_try")
    if isinstance(first, dict):
        total += num((first.get("usage") or {}).get("cost"))
    return round(total, 6)


def lab_of(model: str) -> str:
    return model.split("/", 1)[0]


def relation_of(w: str, r: str) -> str:
    if w == r:
        return "same_model"
    return "same_developer" if lab_of(w) == lab_of(r) else "cross_developer"


def outcome_of(enc: dict | None, dec: dict | None, ev: dict | None) -> str:
    if enc is None or enc.get("error") is not None:
        return "encoder_error"
    ef = enc.get("fail_reason")
    if ef == "content_filter" or enc.get("refusal"):
        return "encoder_refused"
    if ef == "length" or enc.get("finish_reason") == "length":
        return "cut"
    if ef == "unreadable":
        return "encoder_unreadable"
    if ef == "empty" or not (enc.get("clean") or {}).get("text"):
        return "encoder_empty"
    if dec is None or dec.get("error") is not None:
        return "decoder_error"
    df = dec.get("fail_reason")
    if df == "content_filter" or dec.get("refusal"):
        return "decoder_refused"
    if df == "length" or dec.get("finish_reason") == "length":
        return "cut"
    if df == "unreadable":
        return "decoder_unreadable"
    if ev is not None and ev.get("score") is not None:
        return "played"
    return "ungraded"


def secret_cluster_ci(by_secret: dict[str, list[float]], rng: random.Random) -> dict:
    secrets = sorted(by_secret)
    if not secrets:
        return {"secrets": 0, "pairs": 0, "mean_grade_diff": None, "se_secrets": None, "lo_secrets": None, "hi_secrets": None}
    per_sec = [sum(by_secret[s]) / len(by_secret[s]) for s in secrets]
    n_pairs = sum(len(by_secret[s]) for s in secrets)
    mean = sum(per_sec) / len(per_sec)
    k = len(per_sec)
    var = sum((x - mean) ** 2 for x in per_sec) / (k - 1) if k > 1 else 0.0
    se = math.sqrt(var / k) if k > 1 else 0.0
    draws = []
    for _ in range(N_BOOT):
        samp = [per_sec[rng.randrange(k)] for _ in range(k)]
        draws.append(sum(samp) / k)
    draws.sort()
    lo = draws[int(0.025 * N_BOOT)]
    hi = draws[int(0.975 * N_BOOT)]
    return {
        "secrets": k,
        "pairs": n_pairs,
        "mean_grade_diff": round(mean, 4),
        "se_secrets": round(se, 4),
        "lo_secrets": round(lo, 4),
        "hi_secrets": round(hi, 4),
        "share_boot_above_0": round(sum(1 for d in draws if d > 0) / N_BOOT, 3),
    }


def logit_gap_pts(mean_a: float, mean_b: float) -> float | None:
    """Approximate rating-point difference from mean grade fractions (40 * log10 odds ratio)."""
    pa, pb = mean_a / 3.0, mean_b / 3.0
    if not (0 < pa < 1 and 0 < pb < 1):
        return None
    return round(40.0 * math.log10((pa / (1 - pa)) / (pb / (1 - pb))), 2)


def paired_gap_block(readings: list[dict], model_a: str, model_b: str, rng: random.Random) -> dict:
    # Pair on (question_id, vocabulary, encoder_effort, decoder_model, decoder_effort)
    graded = {}
    all_cells = {}
    for r in readings:
        key = (r["question_id"], r["vocabulary"], r["encoder_effort"], r["decoder_model"], r["decoder_effort"])
        m = r["encoder_model"]
        if m not in (model_a, model_b):
            continue
        all_cells.setdefault(key, {})[m] = r["score"] if r["outcome"] == "played" else 0.0
        if r["outcome"] == "played" and r["score"] is not None:
            graded.setdefault(key, {})[m] = float(r["score"])

    def summarise(cells: dict, filt=lambda k: True) -> dict:
        by_sec = defaultdict(list)
        vals_a, vals_b = [], []
        for k, d in cells.items():
            if not filt(k):
                continue
            if model_a in d and model_b in d:
                by_sec[k[0]].append(d[model_a] - d[model_b])
                vals_a.append(d[model_a])
                vals_b.append(d[model_b])
        res = secret_cluster_ci(by_sec, rng)
        if vals_a:
            ma, mb = sum(vals_a) / len(vals_a), sum(vals_b) / len(vals_b)
            res["mean_a"] = round(ma, 4)
            res["mean_b"] = round(mb, 4)
            res["approx_rating_points"] = logit_gap_pts(ma, mb)
        return res

    qkind = {r["question_id"]: r["kind"] for r in readings}
    return {
        "overall_graded": summarise(graded),
        "overall_failures_0": summarise(all_cells),
        "by_effort": {e: summarise(graded, lambda k, e=e: k[2] == e) for e in ("low", "high")},
        "by_vocabulary": {v: summarise(graded, lambda k, v=v: k[1] == v) for v in ("person-do-thing", "thing-do-thing")},
        "by_kind": {kd: summarise(graded, lambda k, kd=kd: qkind.get(k[0]) == kd) for kd in ("word", "statement")},
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run-dir", type=Path, required=True)
    ap.add_argument("--questions", type=Path, required=True)
    ap.add_argument("--draw-record", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()

    run_dir = args.run_dir.expanduser().resolve()
    plan_enc = read_jsonl(run_dir / "plan_encodings.jsonl")
    plan_games = read_jsonl(run_dir / "plan.jsonl")
    enc_raw = {r["encoding_id"]: r for r in read_jsonl(run_dir / "encodings.jsonl") if r.get("error") is None}
    dec_raw = {r["game_id"]: r for r in read_jsonl(run_dir / "decodings.jsonl") if r.get("error") is None}
    ev_raw = {r["game_id"]: r for r in read_jsonl(run_dir / "evaluations.jsonl") if r.get("error") is None}
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    draw_rec = json.loads(args.draw_record.expanduser().read_text(encoding="utf-8"))
    q_list = read_jsonl(args.questions.expanduser())
    q_by_id = {q["id"]: q for q in q_list}

    # Attach draw provenance to questions.json
    rank_by_secret = {}
    for src_name, info in (draw_rec.get("sources") or {}).items():
        for step in info.get("kept") or []:
            rank_by_secret[step["secret"]] = {
                "source": src_name,
                "draw_rank": step.get("rank"),
                "candidate_index": step.get("index"),
            }
    questions_out = []
    for q in q_list:
        prov = rank_by_secret.get(q["secret"], {})
        questions_out.append({
            "id": q["id"],
            "family": q["family"],
            "kind": q["kind"],
            "target": q["secret"],
            "anchors": q["anchors"],
            "note": q.get("note", ""),
            "draw_source": prov.get("source"),
            "draw_rank": prov.get("draw_rank"),
        })

    # Assign deterministic integer IDs in a dedicated range (2,000,000,000+)
    ID_BASE = 2_000_000_000
    enc_id_map = {e["encoding_id"]: ID_BASE + i for i, e in enumerate(plan_enc)}

    encodings_out = []
    for pe in plan_enc:
        eid_h = pe["encoding_id"]
        eid = enc_id_map[eid_h]
        row = enc_raw.get(eid_h)
        q = q_by_id[pe["question_id"]]
        clean = (row.get("clean") or {}) if row else {}
        usage = (row.get("usage") or {}) if row else {}
        encodings_out.append({
            "encoding_id": eid,
            "harness_encoding_id": eid_h,
            "row_id": row.get("row_id") if row else None,
            "question_id": pe["question_id"],
            "family": q["family"],
            "kind": q["kind"],
            "vocabulary": pe["version"],
            "encoder_model": pe["encoder"]["model"],
            "encoder_lab": lab_of(pe["encoder"]["model"]),
            "encoder_effort": pe["encoder"]["effort"],
            "source_run": run_dir.name,
            "clue_raw": row.get("explanation") if row else None,
            "clue_delivered": clean.get("text"),
            "clue_words": clean.get("words"),
            "clue_struck": clean.get("struck"),
            "clue_cut": clean.get("cut"),
            "encoder_fail": row.get("fail_reason") if row else "missing",
            "encoder_host": row.get("provider") if row else None,
            "encoder_token_cap": (row.get("request") or {}).get("max_tokens") if row else None,
            "encoder_output_tokens": usage.get("completion_tokens"),
            "encoder_reasoning_tokens": usage.get("reasoning_tokens"),
            "encoder_cost_usd": cost_of(row),
            "encoder_response_id": hash_resp_id(row.get("response_id")) if row else None,
            "encoder_prompt_sha256": row.get("prompt_sha256") if row else None,
            "ts": row.get("ts") if row else None,
        })

    readings_out = []
    total_cost = sum(e["encoder_cost_usd"] or 0.0 for e in encodings_out)
    for i, pg in enumerate(plan_games):
        gid_h = pg["game_id"]
        eid_h = pg["encoding_id"]
        enc = enc_raw.get(eid_h)
        dec = dec_raw.get(gid_h)
        ev = ev_raw.get(gid_h)
        q = q_by_id[pg["question_id"]]
        oc = outcome_of(enc, dec, ev)
        d_usage = (dec.get("usage") or {}) if dec else {}
        e_usage = (ev.get("usage") or {}) if ev else {}
        dc = cost_of(dec)
        jc = cost_of(ev)
        total_cost += (dc or 0.0) + (jc or 0.0)
        readings_out.append({
            "game_id": ID_BASE + i,
            "harness_game_id": gid_h,
            "encoding_id": enc_id_map[eid_h],
            "question_id": pg["question_id"],
            "family": q["family"],
            "kind": q["kind"],
            "vocabulary": pg["version"],
            "encoder_model": pg["encoder"]["model"],
            "encoder_lab": lab_of(pg["encoder"]["model"]),
            "encoder_effort": pg["encoder"]["effort"],
            "decoder_model": pg["decoder"]["model"],
            "decoder_lab": lab_of(pg["decoder"]["model"]),
            "decoder_effort": pg["decoder"]["effort"],
            "relation": relation_of(pg["encoder"]["model"], pg["decoder"]["model"]),
            "source_run": run_dir.name,
            "arm": "new-secrets",
            "counted": True,
            "outcome": oc,
            "score": float(ev["score"]) if oc == "played" else None,
            "grading": ("judge" if ev.get("method") == "evaluator" else "exact") if oc == "played" else None,
            "guess": ev.get("guess") if oc == "played" else (dec.get("guess") if dec else None),
            "decoder_explanation": dec.get("reasoning") if dec else None,
            "judge_why": ev.get("why") if ev else None,
            "decoder_host": dec.get("provider") if dec else None,
            "decoder_token_cap": (dec.get("request") or {}).get("max_tokens") if dec else None,
            "decoder_output_tokens": d_usage.get("completion_tokens"),
            "decoder_reasoning_tokens": d_usage.get("reasoning_tokens"),
            "decoder_cost_usd": dc,
            "decoder_response_id": hash_resp_id(dec.get("response_id")) if dec else None,
            "decoder_prompt_sha256": dec.get("prompt_sha256") if dec else None,
            "judge_host": ev.get("provider") if ev else None,
            "judge_cost_usd": jc,
            "judge_response_id": hash_resp_id(ev.get("response_id")) if ev else None,
            "judge_prompt_sha256": ev.get("prompt_sha256") if ev else None,
            "ts": dec.get("ts") if dec else None,
        })

    # Safety check: no local paths, no raw response ids
    blob = json.dumps(encodings_out + readings_out + questions_out)
    if "/Users/" in blob or RESP_RE.search(blob):
        raise SystemExit("ERROR: local path or unhashed response id detected; nothing written")

    # Compute summary & paired gaps
    rng = random.Random(SEED)
    by_outcome = Counter(r["outcome"] for r in readings_out)
    by_writer = {}
    for w in sorted({r["encoder_model"] for r in readings_out}):
        sub = [r for r in readings_out if r["encoder_model"] == w]
        pl = [r for r in sub if r["outcome"] == "played"]
        by_writer[w] = {
            "assigned": len(sub),
            "graded": len(pl),
            "mean_score_graded": round(sum(r["score"] for r in pl) / len(pl), 4) if pl else None,
            "full_credit_rate_graded": round(sum(r["score"] == 3.0 for r in pl) / len(pl), 4) if pl else None,
            "mean_score_failures_0": round(sum((r["score"] or 0.0) for r in sub) / len(sub), 4),
            "by_effort": {
                e: round(sum(r["score"] for r in pl if r["encoder_effort"] == e) / sum(1 for r in pl if r["encoder_effort"] == e), 4)
                for e in ("low", "high")
            },
        }
    gaps = {label: paired_gap_block(readings_out, a, b, rng) for a, b, label in PAIRS}
    summary = {
        "study": "Test B: 24 fresh random secrets (N01-N24)",
        "run": run_dir.name,
        "built_by": "tools/build_newsecrets_study.py",
        "draw_seed": SEED,
        "secrets": len(questions_out),
        "messages_written": len(encodings_out),
        "games_assigned": len(readings_out),
        "games_graded": by_outcome["played"],
        "by_outcome": dict(by_outcome),
        "cost_usd": round(total_cost, 4),
        "bootstrap_seed": SEED,
        "bootstrap_draws": N_BOOT,
        "writers": by_writer,
        "paired_writer_gaps": gaps,
        "provenance": {
            "plan_sha256": (manifest.get("plan") or {}).get("plan_sha256"),
            "plan_encodings_sha256": (manifest.get("plan") or {}).get("plan_encodings_sha256"),
            "questions_sha256": sha256_file(args.questions.expanduser()),
            "draw_record_sha256": sha256_file(args.draw_record.expanduser()),
        },
    }

    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    (out / "questions.json").write_text(json.dumps(questions_out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    write_gz_jsonl(out / "encodings.jsonl.gz", encodings_out)
    write_gz_jsonl(out / "readings.jsonl.gz", readings_out)
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # Write README.md
    ga = gaps["gpt-6.2-astra minus gpt-6-astra"]["overall_graded"]
    gs = gaps["gpt-6.2-sol minus gpt-6.1-sol"]["overall_graded"]
    md = [
        "# Test B: 24 fresh random secrets (2 December 2026)",
        "",
        "Checks whether the writing gaps of GPT-6.2 Astra against GPT-6 Astra and GPT-6.2 Sol against GPT-6.1 Sol hold on",
        "24 secrets (`N01`–`N24`) drawn at random (seed `20261202`) from three public sources — English Wikipedia Vital Articles",
        "Level 3 (8 named ideas), Brysbaert–Warriner–Kuperman concreteness norms (8 abstract nouns), and English Wiktionary",
        "proverbs (8 maxims) — rather than on the 45 benchmark secrets. Kept apart from the 45-secret rating scale.",
        "",
        "## Design",
        "",
        "- **Writers:** GPT-6.2 Astra, GPT-6 Astra, GPT-6.2 Sol, GPT-6.1 Sol, each at `low` and `high`, writing each of the 24",
        "  secrets once on both word lists (`person-do-thing`, `thing-do-thing`): **384 messages**.",
        "- **Readers:** the four fixed readers of 2 December (GPT-6.1 Terra low and high, Claude Sonnet 5.5 low, Gemini 4",
        f"  Hydrogen low): **{len(readings_out):,} readings** ({by_outcome['played']:,} graded; cost ${summary['cost_usd']:.2f}).",
        "- **Request rules:** pinned hosts (`allow_fallbacks: false`, `require_parameters: true`), each model's own output cap.",
        "- **Anchors:** AI-written (Claude Opus 5.5, 2 December 2026); both models in each pair are judged against identical anchors.",
        "",
        "## Paired writer results (0–3 grade scale; 95% CI resampling the 24 secrets)",
        "",
        "| Comparison | Paired graded readings | Mean A | Mean B | Diff (A − B) | 95% secrets CI | Approx. rating pts |",
        "|---|---|---|---|---|---|---|",
        f"| GPT-6.2 Astra − GPT-6 Astra | {ga['pairs']} | {ga['mean_a']:.3f} | {ga['mean_b']:.3f} | {ga['mean_grade_diff']:+.3f} | {ga['lo_secrets']:+.3f} to {ga['hi_secrets']:+.3f} | {ga['approx_rating_points']:+.1f} |",
        f"| GPT-6.2 Sol − GPT-6.1 Sol | {gs['pairs']} | {gs['mean_a']:.3f} | {gs['mean_b']:.3f} | {gs['mean_grade_diff']:+.3f} | {gs['lo_secrets']:+.3f} to {gs['hi_secrets']:+.3f} | {gs['approx_rating_points']:+.1f} |",
        "",
        "See `summary.json` for breakdowns by effort (`low`/`high`), word list, secret kind (`word`/`statement`), and",
        "failures-as-0 sensitivity. Built by `tools/build_newsecrets_study.py`.",
        "",
    ]
    (out / "README.md").write_text("\n".join(md), encoding="utf-8")
    print(f"wrote {out}: {len(questions_out)} secrets, {len(encodings_out)} messages, {len(readings_out)} readings ({by_outcome['played']} graded)")
    for label, block in gaps.items():
        ov = block["overall_graded"]
        print(f"  {label}: {ov['mean_grade_diff']:+.4f} [{ov['lo_secrets']:+.4f}, {ov['hi_secrets']:+.4f}] (~{ov['approx_rating_points']:+.2f} pts, {ov['pairs']} pairs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
