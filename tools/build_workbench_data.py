#!/usr/bin/env python3
"""Build gzipped JSON shards for the UST Inspect workbench (untracked output dir; built locally or in CI for gh-pages).

Outputs under --out (default: _site_build/inspect/data):
  index.json.gz                     69 secrets (45 benchmark + 24 Test B N01..N24), 30 models, vocabularies, shard map
  games/<QID>.json.gz               per-secret metadata, segmented prompts & told map, msgs (Nov + Dec + Test B) with
                                    row_id & decode_elo, and reads with cot metadata, judge rationale, host/cost/retry
  traces/<QID>.<part>.json.gz       verbatim private CoT / summary text chunks (<= 8 MB gzipped per part)
  studies/short_encodings.json.gz   vocabulary & length study + 1 Dec length arm
  studies/noise_erasure.json.gz     erasure study + other-masking study
  studies/cot_free_kimi.json.gz     Kimi K3.1 Pro reasoning-off study (Kimi only)
  studies/exploratory_multimedia.json.gz   archived Codex multimedia sessions (labelled exploratory_uncontrolled)
  audit.json.gz                     all 14 audits' findings + dispositions + limits + reasoning summaries + judge regrades

Usage:
  python3 -B tools/build_workbench_data.py                        # full build into _site_build/inspect/data
  python3 -B tools/build_workbench_data.py --smoke-qids A1,D3,N01 # fast smoke build for selected secrets + studies/audit
"""
from __future__ import annotations

import argparse
import base64
import copy
import csv
import gzip
import hashlib
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "_site_build" / "inspect" / "data"
MAX_TRACE_PART_RAW_BYTES = 20 * 1024 * 1024  # ~4-7 MB gzipped per trace part
VOCAB_IDX_TO_NAME = {"0": "person-do-thing", "1": "thing-do-thing", "2": "bear-eat-fish"}


def write_gz_json(path: Path, obj) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    with gzip.open(path, "wb", compresslevel=6) as fh:
        fh.write(raw)
    return path.stat().st_size


def read_jsonl(path: Path) -> list[dict]:
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            return [json.loads(line) for line in fh if line.strip()]
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def format_anchors(anchors: dict) -> str:
    order = ["3", "2.5", "2", "1", "0"]
    lines = []
    for k in order:
        vals = anchors.get(k) or []
        if vals:
            lines.append(f"{k:<4} {' | '.join(vals)}")
    return "\n".join(lines)


def build_testb_prompts(q: dict, by_kind: dict, vocabs_meta: dict) -> tuple[dict, dict]:
    """Synthesize benchmark-identical segmented prompts & told map for Test B secrets (N01..N24)."""
    kind = q["kind"]
    tpl = by_kind.get(kind) or by_kind["word"]
    enc_list, dec_list = [], []
    told = {}
    for idx, vname in enumerate(("person-do-thing", "thing-do-thing")):
        vm = vocabs_meta[vname]
        gname = "Person-Do-Thing" if vname == "person-do-thing" else "Thing-Do-Thing"
        wcount = str(len(vm["words"]))
        wlist = vm.get("formatted_words") or ("   " + ", ".join(vm["words"]) + "\n")

        def sub(seg_list, is_enc: bool):
            out = []
            for item in seg_list:
                if isinstance(item, str):
                    out.append(item)
                else:
                    slot, val = item[0], item[1]
                    if slot == "game_name":
                        val = gname
                    elif slot == "word_count":
                        val = wcount
                    elif slot == "word_list":
                        val = wlist
                    elif slot in ("phrase", "secret"):
                        val = q["target"]
                    elif slot == "anchors":
                        val = format_anchors(q.get("anchors") or {})
                    out.append([slot, val])
            return out

        enc_list.append(sub(tpl["enc"], True))
        dec_list.append(sub(tpl["dec"], False))
        told[vname] = {"enc": idx, "dec": idx, "eva": 0}
    eva_one = []
    for item in tpl["eva"]:
        if isinstance(item, str):
            eva_one.append(item)
        else:
            slot, val = item[0], item[1]
            if slot == "secret":
                val = q["target"]
            elif slot == "anchors":
                val = format_anchors(q.get("anchors") or {})
            eva_one.append([slot, val])
    return told, {"enc": enc_list, "dec": dec_list, "eva": [eva_one]}


def compute_decode_elos() -> dict[str, float]:
    """Run the canonical 62,012-reading ROBUST point fit and return msg_key -> decode_elo on the published reader scale."""
    sys.path.insert(0, str(ROOT / "tools"))
    import robust_ratings as RR  # noqa: E402
    import robust_tables as RT  # noqa: E402

    rel_assigned = RR.load_games(played_only=False, **RT.ADOPTED)
    rel = RR.graded(rel_assigned)
    rel_models = {r["encoder_model"] for r in rel} | {r["decoder_model"] for r in rel}
    new_all = RR.normalise_rows(RR.study_rows())
    kt_msgs = {i for i, h in RR.writer_hosts(required=True).items() if h["writer_host"] == "KT"}

    def on_kt(r):
        return (
            (r["encoding_id"] in kt_msgs and r["encoder_model"] == RR.KT_MODEL)
            or (r["encoder_model"] == RR.KT_MODEL and r.get("encoder_host") == "KT")
            or (r["decoder_model"] == RR.KT_MODEL and r.get("decoder_host") == "KT")
        )

    rows = RR.graded(RR.add_rows(rel_assigned, [r for r in new_all if not on_kt(r)]))
    f = RR.fit(rows, RR.ROBUST)
    t = RR.standardise(f, centre=rel_models)
    m_terms = f.model.message_terms(f.theta)
    cr = float(t.get(("centre", "R")))
    col = f.model.col
    th = f.theta

    elos: dict[str, float] = {}
    seen_mi = set()
    for idx, r in enumerate(f.rows):
        mi = int(f.model.mi[idx])
        if mi in seen_mi:
            continue
        seen_mi.add(mi)
        m, a, k, v = r["encoder_model"], r["encoder_effort"], r["question_id"], r["vocabulary"]
        w_raw = float(th[col[("e", m)]])
        if ("alpha", a) in col:
            w_raw += float(th[col[("alpha", a)]])
        if ("u", m, a) in col:
            w_raw += float(th[col[("u", m, a)]])
        if ("ws", m, k) in col:
            w_raw += float(th[col[("ws", m, k)]])
        if ("wl", m) in col:
            w_raw += (-0.5 if v == "person-do-thing" else 0.5) * float(th[col[("wl", m)]])
        q_k = float(th[col[("q", k)]]) / RR.UNIT
        v_l = (float(th[col[("v", v)]]) / RR.UNIT) if ("v", v) in col else 0.0
        decode_elo = round(100.0 - cr + q_k + v_l - (w_raw / RR.UNIT) - float(m_terms[mi]), 1)
        eid = int(r["encoding_id"])
        if not r.get("is_new") or r.get("message_source") == "recorded":
            elos[f"nov:{eid}"] = decode_elo
        else:
            erun = r.get("encoding_run") or r.get("source_run")
            elos[f"dec:{erun}:{eid}"] = decode_elo
            elos[f"dec_id:{eid}"] = decode_elo
    return elos


def build_recorded_row_id_map() -> dict[tuple, tuple[str, str]]:
    """Map (source_run, vocabulary, qid, encoder_model, encoder_effort, clue_delivered) -> (recorded_id, row_id)."""
    out = {}
    for p in sorted((ROOT / "site" / "data" / "recorded").glob("*.json")):
        if p.name == "index.json":
            continue
        for c in json.loads(p.read_text(encoding="utf-8")).get("clues", []):
            ans = json.loads(base64.b64decode(c["answer"]))
            key = (c["study"], c["vocabulary"], ans["question_id"], c["writer"]["model"], c["writer"]["effort"], c["clue"])
            out[key] = (c["id"], c.get("row_id") or "")
    return out


def build_studies_and_audit(out: Path) -> dict:
    studies_dir = out / "studies"
    studies_dir.mkdir(parents=True, exist_ok=True)
    manifest = {}

    # 1. short_encodings
    vl_rows = read_jsonl(ROOT / "data/studies/vocabulary-and-length/readings.jsonl")
    len_dec_enc = read_jsonl(ROOT / "data/studies/balanced-20261202/length-20261201/encodings.jsonl.gz")
    len_dec_rd = read_jsonl(ROOT / "data/studies/balanced-20261202/length-20261201/readings.jsonl.gz")
    sz = write_gz_json(studies_dir / "short_encodings.json.gz", {
        "vocabulary_and_length": vl_rows,
        "length_20261201_encodings": len_dec_enc,
        "length_20261201_readings": len_dec_rd,
    })
    manifest["short_encodings"] = {"file": "studies/short_encodings.json.gz", "rows": len(vl_rows) + len(len_dec_rd), "bytes_gz": sz}

    # 2. noise_erasure
    era_rows = read_jsonl(ROOT / "data/studies/erasure/reads.jsonl")
    om_rows = read_jsonl(ROOT / "data/studies/other-masking/readings.jsonl")
    sz = write_gz_json(studies_dir / "noise_erasure.json.gz", {
        "erasure": era_rows,
        "other_masking": om_rows,
    })
    manifest["noise_erasure"] = {"file": "studies/noise_erasure.json.gz", "rows": len(era_rows) + len(om_rows), "bytes_gz": sz}

    # 3. cot_free_kimi (Kimi only)
    kimi_rows = read_jsonl(ROOT / "data/studies/no-reasoning/kimi.jsonl")
    sz = write_gz_json(studies_dir / "cot_free_kimi.json.gz", {
        "model": "moonshotai/kimi-k3.1-pro",
        "note": "Kimi K3.1 Pro reading 45 selected readable messages with reasoning switched off. No cross-model reasoning-off comparison is made.",
        "readings": kimi_rows,
    })
    manifest["cot_free_kimi"] = {"file": "studies/cot_free_kimi.json.gz", "rows": len(kimi_rows), "bytes_gz": sz}

    # 4. exploratory_multimedia
    with (ROOT / "data/studies/multimedia-exploratory/codex_sessions.csv").open(encoding="utf-8", newline="") as fh:
        mm_sessions = list(csv.DictReader(fh))
    mm_transcripts = read_jsonl(ROOT / "data/studies/multimedia-exploratory/codex_transcripts.jsonl.gz")
    mm_unsandboxed = sum(1 for r in mm_sessions if r["sandbox_policy"] == "danger-full-access")
    mm_with_title = sum(1 for r in mm_sessions if r["title_in_dir_listing"] == "1")
    # The site gets each session's record and nothing of its text: the prompts, replies, file lists and
    # previews in data/studies/multimedia-exploratory/ name local folders and downloaded media.
    mm_fields = ("session_id", "rollout_date", "is_fork", "in_audit_08", "medium", "subject", "model", "effort",
                 "sandbox_policy", "evidence_grade", "tool_calls", "web_search_calls", "imagegen_calls",
                 "title_in_dir_listing", "evidence_flags", "rights_status")
    mm_tools = {t["session_id"]: t.get("tool_names") or [] for t in mm_transcripts}

    def mm_flags(text):
        # a flag that lists the files a session opened keeps its kind and drops the file names
        flags = (f.strip() for f in (text or "").split(";"))
        return "; ".join(f.split(":", 1)[0] if f.startswith("source_or_downloads_referenced:") else f for f in flags if f)

    mm_site = [dict({k: r.get(k, "") for k in mm_fields}, evidence_flags=mm_flags(r.get("evidence_flags")),
                    tool_names=mm_tools.get(r["session_id"], [])) for r in mm_sessions]
    sz = write_gz_json(studies_dir / "exploratory_multimedia.json.gz", {
        "evidence_grade": "exploratory_uncontrolled",
        "warning": (
            f"{mm_unsandboxed} of {len(mm_sessions)} sessions ran unsandboxed (danger-full-access) in the source directory; "
            f"{mm_with_title} listed title-bearing filenames; "
            "zero third-party audio/video binaries are shipped (A8-F07). No benchmark rating or headline claim rests on these sessions."
        ),
        "sessions": mm_site,
    })
    manifest["exploratory_multimedia"] = {"file": "studies/exploratory_multimedia.json.gz", "rows": len(mm_sessions), "bytes_gz": sz}

    # 5. audit.json.gz
    import re
    disp = json.loads((ROOT / "audit/dispositions.json").read_text(encoding="utf-8"))
    limits_raw = json.loads((ROOT / "audit/limits.json").read_text(encoding="utf-8"))
    numbers = json.loads((ROOT / "claims/numbers.json").read_text(encoding="utf-8"))
    limits = []
    for lim in limits_raw:
        expanded = re.sub(r"\{\{([A-Za-z]+)\}\}", lambda m: str(numbers.get(m.group(1), m.group(0))), lim["text"])
        limits.append({**lim, "text": expanded})
    findings = []
    for fp in sorted((ROOT / "audit").glob("*/findings.json")):
        aud = fp.parent.name
        for f in json.loads(fp.read_text(encoding="utf-8")):
            d = disp.get(f["id"], {})
            findings.append({
                "id": f["id"],
                "audit": aud,
                "severity": str(f.get("severity", "note")).lower(),
                "title": f.get("title", ""),
                "what": f.get("what", ""),
                "affects": f.get("affects", []) or [],
                "status": d.get("status", "clean" if str(f.get("severity", "")).lower() == "clean" else "listed"),
                "action": d.get("action", ""),
                "where": d.get("where", []) or [],
            })
    summaries = read_jsonl(ROOT / "data/studies/reasoning/summaries.jsonl")
    regrades = read_jsonl(ROOT / "data/studies/judge-regrade/regrades.jsonl")
    sz_aud = write_gz_json(out / "audit.json.gz", {
        "findings": findings,
        "limits": limits,
        "reasoning_summaries": summaries,
        "judge_regrades": regrades,
    })
    manifest["audit"] = {"file": "audit.json.gz", "findings": len(findings), "bytes_gz": sz_aud}
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--smoke-qids", default="", help="Comma-separated QIDs to build (e.g. A1,D3,N01) instead of all 69")
    args = ap.parse_args()
    t0 = time.time()
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    want_qids = {x.strip() for x in args.smoke_qids.split(",") if x.strip()} if args.smoke_qids else None

    # Load canonical metadata
    robust_sum = json.loads((ROOT / "data/analysis/robust/summary.json").read_text(encoding="utf-8"))
    secret_diffs = robust_sum.get("secret_difficulties") or {}
    bench_qs = json.loads((ROOT / "data/benchmark/questions.json").read_text(encoding="utf-8"))
    testb_qs = json.loads((ROOT / "data/studies/new-secrets-20261202/questions.json").read_text(encoding="utf-8"))
    prompt_tpl = json.loads((ROOT / "data/benchmark/prompt_templates.json").read_text(encoding="utf-8"))
    vocabs_bench = json.loads((ROOT / "data/benchmark/vocabularies.json").read_text(encoding="utf-8"))
    vocabs_by_id = {v["id"]: v for v in vocabs_bench}
    # Extract formatted word_list from by_kind["word"]["enc"] / by_question["A1"] for Test B prompts
    a1_enc = prompt_tpl["by_question"]["A1"]["prompts"]["enc"]
    a1_told = prompt_tpl["by_question"]["A1"]["told"]
    for idx_str, vname in (("0", "person-do-thing"), ("1", "thing-do-thing")):
        seg = a1_enc[a1_told[idx_str]["enc"]]
        for item in seg:
            if isinstance(item, list) and item[0] == "word_list":
                vocabs_by_id[vname]["formatted_words"] = item[1]

    # Attach exact decode_elo for every fitted message
    decode_elos = compute_decode_elos()
    recorded_map = build_recorded_row_id_map()

    # Load November writer hosts (for metadata parity)
    writer_hosts = {}
    wh_path = ROOT / "audit/14-robust-ratings/data/writer_hosts.csv"
    if wh_path.exists():
        with wh_path.open(encoding="utf-8", newline="") as fh:
            for r in csv.DictReader(fh):
                writer_hosts[int(r["encoding_id"])] = r.get("writer_host", "")

    # Gather all questions (45 benchmark + 24 Test B)
    all_questions: dict[str, dict] = {}
    for q in bench_qs:
        all_questions[q["id"]] = {
            "id": q["id"],
            "family": q["family"],
            "kind": q["kind"],
            "target": q["target"],
            "aliases": q.get("aliases") or [],
            "anchors": q.get("anchors") or {},
            "period": "benchmark",
            "in_rating": True,
            "difficulty": secret_diffs.get(q["id"]),
        }
    for q in testb_qs:
        all_questions[q["id"]] = {
            "id": q["id"],
            "family": q["family"],
            "kind": q["kind"],
            "target": q["target"],
            "aliases": (q.get("anchors") or {}).get("3") or [],
            "anchors": q.get("anchors") or {},
            "period": "test_b",
            "in_rating": False,
            "difficulty": None,
        }

    selected_qids = sorted(all_questions) if want_qids is None else sorted(q for q in all_questions if q in want_qids)
    sel_set = set(selected_qids)

    # Index traces from data/benchmark/reasoning.jsonl.gz (streamed)
    # Build mapping encoding_id -> qid and game_id -> qid first so we only retain traces for selected_qids
    nov_enc_qid: dict[int, str] = {}
    nov_game_qid: dict[int, str] = {}
    msgs_by_q: dict[str, list[dict]] = defaultdict(list)
    reads_by_q: dict[str, list[dict]] = defaultdict(list)

    # 1. November encodings
    with gzip.open(ROOT / "data/benchmark/encodings.jsonl.gz", "rt", encoding="utf-8") as fh:
        for line in fh:
            e = json.loads(line)
            qid = e["question_id"]
            eid = int(e["encoding_id"])
            nov_enc_qid[eid] = qid
            if qid not in sel_set:
                continue
            mid = f"nov:{eid}"
            rec_key = (e["source_run"], e["vocabulary"], qid, e["encoder_model"], e["encoder_effort"], e["clue_delivered"])
            rec_id, row_id = recorded_map.get(rec_key, ("", ""))
            msgs_by_q[qid].append({
                "mid": mid,
                "encoding_id": eid,
                "recorded_id": rec_id or None,
                "row_id": row_id or None,
                "period": "nov",
                "in_rating": bool(e.get("counted", 1)) and e["vocabulary"] in ("person-do-thing", "thing-do-thing"),
                "source_run": e["source_run"],
                "arm": None,
                "vocabulary": e["vocabulary"],
                "writer": e["encoder_model"],
                "effort": e["encoder_effort"],
                "clue_delivered": e["clue_delivered"],
                "clue_raw": e["clue_raw"],
                "clue_words": e["clue_words"],
                "clue_struck": e["clue_words_struck"],
                "decode_elo": decode_elos.get(mid) or decode_elos.get(f"dec_id:{int(e['encoding_id'])}"),
                "host": writer_hosts.get(eid) or None,
                "cost_usd": None,
                "cot_kind": e.get("encoder_reasoning_kind"),
                "cot_tokens": e.get("encoder_reasoning_tokens"),
                "two_calls": bool(e.get("encoder_two_calls")),
                "trace_part": None,
                "outcome": "failed" if e.get("encoder_fail") else "ok",
            })

    # 2. November games.csv + readings.jsonl.gz
    nov_games_meta = {}
    with (ROOT / "data/benchmark/games.csv").open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            gid = int(r["game_id"])
            qid = r["question_id"]
            nov_game_qid[gid] = qid
            if qid in sel_set:
                nov_games_meta[gid] = r

    with gzip.open(ROOT / "data/benchmark/readings.jsonl.gz", "rt", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            gid = int(r["game_id"])
            meta = nov_games_meta.get(gid)
            if meta is None:
                continue
            qid = meta["question_id"]
            eid = int(meta["encoding_id"])
            reads_by_q[qid].append({
                "gid": f"nov:{gid}",
                "mid": f"nov:{eid}",
                "period": "nov",
                "in_rating": bool(int(meta.get("counted") or 0)) and meta["vocabulary"] in ("person-do-thing", "thing-do-thing"),
                "source_run": meta["source_run"],
                "arm": None,
                "vocabulary": meta["vocabulary"],
                "relation": meta["relation"],
                "writer": meta["encoder_model"],
                "writer_effort": meta["encoder_effort"],
                "reader": meta["decoder_model"],
                "reader_effort": meta["decoder_effort"],
                "outcome": r["outcome"],
                "score": r["score"],
                "grading": r["grading"],
                "guess": r["guess"],
                "explanation": r.get("explanation"),
                "judge_reason": r.get("judge_reason"),
                "cot_kind": r.get("decoder_reasoning_kind"),
                "cot_tokens": r.get("decoder_reasoning_tokens"),
                "trace_part": None,
                "host": meta.get("decoder_host") or None,
                "cost_usd": None,
                "two_calls": bool(int(meta.get("decoder_two_calls") or 0)),
                "counted": bool(int(meta.get("counted") or 0)),
            })

    # 3. 2 December balanced encodings & readings
    dec_mid_set = set()
    with gzip.open(ROOT / "data/studies/balanced-20261202/encodings.jsonl.gz", "rt", encoding="utf-8") as fh:
        for line in fh:
            e = json.loads(line)
            qid = e["question_id"]
            if qid not in sel_set:
                continue
            mid = f"dec:{e['source_run']}:{e['encoding_id']}"
            dec_mid_set.add(mid)
            msgs_by_q[qid].append({
                "mid": mid,
                "encoding_id": e["encoding_id"],
                "recorded_id": None,
                "row_id": None,
                "period": "dec",
                "in_rating": e["vocabulary"] in ("person-do-thing", "thing-do-thing"),
                "source_run": e["source_run"],
                "arm": e.get("arm"),
                "vocabulary": e["vocabulary"],
                "writer": e["encoder_model"],
                "effort": e["encoder_effort"],
                "clue_delivered": e.get("clue_delivered"),
                "clue_raw": e.get("clue_raw"),
                "clue_words": e.get("clue_words"),
                "clue_struck": e.get("clue_words_struck"),
                "decode_elo": decode_elos.get(mid) or decode_elos.get(f"dec_id:{int(e['encoding_id'])}"),
                "host": e.get("encoder_host"),
                "cost_usd": e.get("encoder_cost_usd"),
                "cot_kind": None,
                "cot_tokens": e.get("encoder_reasoning_tokens"),
                "two_calls": bool(e.get("encoder_two_calls")),
                "trace_part": None,
                "outcome": e.get("encoder_outcome") or ("failed" if e.get("encoder_fail") else "ok"),
            })

    with gzip.open(ROOT / "data/studies/balanced-20261202/readings.jsonl.gz", "rt", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            qid = r["question_id"]
            if qid not in sel_set:
                continue
            if r.get("message_source") == "recorded":
                mid = f"nov:{r['encoding_id']}"
            else:
                erun = r.get("encoding_run") or r.get("source_run")
                mid = f"dec:{erun}:{r['encoding_id']}"
            reads_by_q[qid].append({
                "gid": f"dec:{r['source_run']}:{r['game_id']}",
                "mid": mid,
                "period": "dec",
                "in_rating": bool(r.get("counted", True)) and r["vocabulary"] in ("person-do-thing", "thing-do-thing"),
                "source_run": r["source_run"],
                "arm": r.get("arm"),
                "vocabulary": r["vocabulary"],
                "relation": r.get("relation"),
                "writer": r["encoder_model"],
                "writer_effort": r["encoder_effort"],
                "reader": r["decoder_model"],
                "reader_effort": r["decoder_effort"],
                "outcome": r["outcome"],
                "score": r["score"],
                "grading": r["grading"],
                "guess": r["guess"],
                "explanation": r.get("explanation"),
                "judge_reason": r.get("judge_reason"),
                "cot_kind": r.get("decoder_reasoning_kind"),
                "cot_tokens": r.get("decoder_reasoning_tokens"),
                "trace_part": None,
                "host": r.get("decoder_host"),
                "cost_usd": r.get("decoder_cost_usd"),
                "two_calls": bool(r.get("decoder_two_calls")),
                "counted": bool(r.get("counted", True)),
            })

    # 4. Test B (N01..N24)
    tb_dir = ROOT / "data/studies/new-secrets-20261202"
    if tb_dir.exists():
        for e in read_jsonl(tb_dir / "encodings.jsonl.gz"):
            qid = e["question_id"]
            if qid not in sel_set:
                continue
            mid = f"tb:{e['encoding_id']}"
            msgs_by_q[qid].append({
                "mid": mid,
                "encoding_id": e["encoding_id"],
                "recorded_id": None,
                "row_id": e.get("row_id"),
                "period": "test_b",
                "in_rating": False,
                "source_run": e["source_run"],
                "arm": "test_b_new_secrets",
                "vocabulary": e["vocabulary"],
                "writer": e["encoder_model"],
                "effort": e["encoder_effort"],
                "clue_delivered": e["clue_delivered"],
                "clue_raw": e["clue_raw"],
                "clue_words": e["clue_words"],
                "clue_struck": e["clue_struck"],
                "decode_elo": None,
                "host": e.get("encoder_host"),
                "cost_usd": e.get("encoder_cost_usd"),
                "cot_kind": None,
                "cot_tokens": e.get("encoder_reasoning_tokens"),
                "two_calls": False,
                "trace_part": None,
                "outcome": "failed" if e.get("encoder_fail") else "ok",
            })
        for r in read_jsonl(tb_dir / "readings.jsonl.gz"):
            qid = r["question_id"]
            if qid not in sel_set:
                continue
            reads_by_q[qid].append({
                "gid": f"tb:{r['game_id']}",
                "mid": f"tb:{r['encoding_id']}",
                "period": "test_b",
                "in_rating": False,
                "source_run": r["source_run"],
                "arm": r.get("arm") or "test_b_new_secrets",
                "vocabulary": r["vocabulary"],
                "relation": r["relation"],
                "writer": r["encoder_model"],
                "writer_effort": r["encoder_effort"],
                "reader": r["decoder_model"],
                "reader_effort": r["decoder_effort"],
                "outcome": r["outcome"],
                "score": r["score"],
                "grading": r["grading"],
                "guess": r["guess"],
                "explanation": r.get("decoder_explanation"),
                "judge_reason": r.get("judge_why"),
                "cot_kind": None,
                "cot_tokens": r.get("decoder_reasoning_tokens"),
                "trace_part": None,
                "host": r.get("decoder_host"),
                "cost_usd": r.get("decoder_cost_usd"),
                "two_calls": False,
                "counted": bool(r.get("counted", True)),
            })

    # 5. Stream November private reasoning traces into per-question trace shards
    traces_by_q: dict[str, dict[str, dict]] = defaultdict(dict)
    with gzip.open(ROOT / "data/benchmark/reasoning.jsonl.gz", "rt", encoding="utf-8") as fh:
        for line in fh:
            tr = json.loads(line)
            role = tr["role"]
            tid = int(tr["id"])
            if role == "encoder":
                qid = nov_enc_qid.get(tid)
                key = f"nov:{tid}"
            elif role == "decoder":
                qid = nov_game_qid.get(tid)
                key = f"nov:{tid}"
            else:
                continue
            if qid in sel_set:
                traces_by_q[qid][f"{role}:{key}"] = {
                    "role": role,
                    "kind": tr.get("kind"),
                    "tokens": tr.get("reasoning_tokens"),
                    "text": tr.get("text") or "",
                }

    # Write traces/<QID>.<part>.json.gz and attach trace_part indices to msgs/reads
    trace_shards_map: dict[str, list[str]] = {}
    total_trace_bytes = 0
    for qid in selected_qids:
        tmap = traces_by_q.get(qid) or {}
        if not tmap:
            trace_shards_map[qid] = []
            continue
        parts: list[dict[str, dict]] = [{}]
        part_bytes = 0
        key_to_part: dict[str, int] = {}
        for k in sorted(tmap):
            entry = tmap[k]
            sz = len(entry["text"].encode("utf-8")) + 128
            if parts[-1] and part_bytes + sz > MAX_TRACE_PART_RAW_BYTES:
                parts.append({})
                part_bytes = 0
            parts[-1][k] = entry
            key_to_part[k] = len(parts) - 1
            part_bytes += sz
        shard_paths = []
        for idx, pdict in enumerate(parts):
            rel = f"traces/{qid}.{idx}.json.gz"
            total_trace_bytes += write_gz_json(out / rel, pdict)
            shard_paths.append(rel)
        trace_shards_map[qid] = shard_paths
        for m in msgs_by_q[qid]:
            pidx = key_to_part.get(f"encoder:{m['mid']}")
            if pidx is not None:
                m["trace_part"] = pidx
        for r in reads_by_q[qid]:
            pidx = key_to_part.get(f"decoder:{r['gid']}")
            if pidx is not None:
                r["trace_part"] = pidx

    # Write games/<QID>.json.gz
    game_shards_map: dict[str, str] = {}
    secret_index = []
    total_game_bytes = 0
    for qid in selected_qids:
        q = all_questions[qid]
        if q["period"] == "benchmark":
            pq = prompt_tpl["by_question"][qid]
            told = {VOCAB_IDX_TO_NAME.get(k, k): v for k, v in pq["told"].items()}
            prompts = pq["prompts"]
        else:
            told, prompts = build_testb_prompts(q, prompt_tpl["by_kind"], vocabs_by_id)
        msgs = msgs_by_q[qid]
        reads = reads_by_q[qid]
        rel = f"games/{qid}.json.gz"
        total_game_bytes += write_gz_json(out / rel, {
            "question": q,
            "told": told,
            "prompts": prompts,
            "msgs": msgs,
            "reads": reads,
        })
        game_shards_map[qid] = rel
        graded = [r for r in reads if r["outcome"] == "played" and r["score"] is not None]
        secret_index.append({
            **q,
            "n_msgs": len(msgs),
            "n_reads": len(reads),
            "n_graded": len(graded),
            "n_full": sum(1 for r in graded if float(r["score"]) == 3.0),
            "n_traces": len(traces_by_q.get(qid) or {}),
        })

    # Studies & Audit shards
    studies_manifest = build_studies_and_audit(out)

    # Models summary from robust ratings.csv
    names = {m["id"]: m["name"] for m in json.loads((ROOT / "site/play/data/models.json").read_text(encoding="utf-8"))["openrouter"]}
    models_index = []
    with (ROOT / "data/analysis/robust/ratings.csv").open(encoding="utf-8", newline="") as fh:
        for r in sorted(csv.DictReader(fh), key=lambda x: int(x["rank_top"])):
            models_index.append({
                "id": r["model"],
                "name": names.get(r["model"], r["model"]),
                "lab": r["developer"],
                "top_setting": r["top_setting"],
                "rank_top": int(r["rank_top"]),
                "rating_top": round(float(r["rating_top"]), 2),
                "rank_lh": int(r["rank"]),
                "rating_lh": round(float(r["rating"]), 2),
            })

    # Write index.json.gz
    idx_obj = {
        "schema_version": 2,
        "built_by": "tools/build_workbench_data.py",
        "smoke": bool(want_qids),
        "secrets": secret_index,
        "models": models_index,
        "vocabularies": vocabs_bench,
        "studies": studies_manifest,
        "shards": {"games": game_shards_map, "traces": trace_shards_map},
    }
    idx_bytes = write_gz_json(out / "index.json.gz", idx_obj)
    dt = time.time() - t0
    print(
        f"Built workbench shards in {out} ({dt:.1f}s): {len(selected_qids)} secrets, "
        f"index {idx_bytes:,}B, games {total_game_bytes:,}B, traces {total_trace_bytes:,}B, "
        f"studies+audit {sum(v['bytes_gz'] for v in studies_manifest.values()):,}B"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
