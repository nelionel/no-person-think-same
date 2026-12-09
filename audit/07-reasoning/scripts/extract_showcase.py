"""Collect every showcased reading (and its writer) with its recorded traces, for the CoT summaries.

Collections:
  launch_games  ~/Desktop/PDT-reconstructions/ust-launch-kit/data/launch_games.json (every reading + writer)
  short_games   .../data/short_games.json
  games         .../data/games.json
  five_reader   docs/preprint/anc/reader-case.json (precision) and results/short-pdt-five-families-20261125
                (Kimi and Grok on empathy, survivorship, precision); the other three readers come from launch_games
  erasure_panel site/review/short-followup/noise-*.json: per target, two intact and two fully erased Carbon reads
                (rule: the smallest word budget whose two intact reads include a faithful recovery, else the smallest
                budget; intact draws r1,r2 and erased draws r1,r2 of that clue)
  carbon_masking results/carbon-masking-2026-11-18: D3 and F2, intact controls 000-1, 000-2 and fully crossed 100-1, 100-2

Private reasoning comes from the scan outputs (runs/ responses.jsonl and results/ stored replies) by response id.
Writes _work/showcase/items.jsonl.
Usage: python3 -B audit/07-reasoning/scripts/extract_showcase.py --repo ~/UniversalSemanticTunneling --kit ~/Desktop/PDT-reconstructions/ust-launch-kit
"""
import argparse
import csv
import glob
import gzip
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
sys.path.insert(0, str(HERE))
from ustlib import sha256_file  # noqa: E402

csv.field_size_limit(1 << 30)


def load_texts(work: Path, want: set):
    found = {}
    files = glob.glob(str(work / "runs-scan" / "texts-*.jsonl.gz")) + [str(work / "results-scan" / "results-texts.jsonl.gz")]
    for fn in files:
        with gzip.open(fn, "rt") as fh:
            for line in fh:
                i = line.find('"response_id": "')
                if i < 0:
                    continue
                rid = line[i + 16: line.find('"', i + 16)]
                if rid in want and rid not in found:
                    found[rid] = json.loads(line)
    return found


def classify(model, kind):
    if kind in ("none", "", None):
        return "none"
    if kind == "encrypted":
        return "encrypted_only"
    if kind == "not_in_checkout":
        return "not_in_checkout"
    if model and "kimi" in model:
        return "raw"
    return "provider_summary"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--kit", type=Path, required=True)
    ap.add_argument("--work", type=Path, default=OUT / "_work")
    a = ap.parse_args()
    repo, kit = a.repo.expanduser().resolve(), a.kit.expanduser().resolve()
    targets = {}
    for f in ("questions/rubric_v0.jsonl", "questions/added_v1.jsonl"):
        for line in (repo / f).read_text().splitlines():
            if line.strip():
                q = json.loads(line)
                targets[q["id"]] = q["secret"]
    items = []

    def add(**kw):
        items.append(kw)

    # launch kit files
    for coll, fname in (("launch_games", "launch_games.json"), ("short_games", "short_games.json"), ("games", "games.json")):
        path = kit / "data" / fname
        sha = sha256_file(path)
        d = json.loads(path.read_text())
        for key, g in d["games"].items():
            enc = g["encoding"]
            add(collection=coll, kit_file=f"data/{fname}", kit_sha256=sha, game_key=key, role="encoder",
                model=enc.get("model"), effort=enc.get("effort"), question_id=g.get("question_id"),
                target=g.get("secret"), clue=enc.get("clean") or enc.get("text"), guess=None, score=None,
                response_id=enc.get("response_id"), run=enc.get("run"), kit_public=enc.get("text"))
            for r in g["readings"]:
                add(collection=coll, kit_file=f"data/{fname}", kit_sha256=sha, game_key=key, role="decoder",
                    model=r.get("model"), effort=r.get("effort"), question_id=g.get("question_id"),
                    target=g.get("secret"), clue=enc.get("clean") or enc.get("text"), guess=r.get("guess"),
                    score=r.get("score"), response_id=r.get("response_id"), run=r.get("run"),
                    game_id=r.get("game_id"), reading_id=r.get("id"), kit_public=r.get("reasoning"))
    # games.json readings carry run + game_id but no response id: look them up in the run's decodings.jsonl
    for it in items:
        if it["collection"] == "games" and it["role"] == "decoder" and not it.get("response_id"):
            fn = repo / "runs" / it["run"] / "decodings.jsonl"
            cands = []
            with fn.open() as fh:
                for line in fh:
                    if it["game_id"] not in line:
                        continue
                    r = json.loads(line)
                    if r.get("game_id") == it["game_id"] and r.get("error") is None and r.get("response_id"):
                        cands.append(r)
            m = [r for r in cands if (r.get("guess") or "").strip() == (it["guess"] or "").strip()]
            pick = m or cands
            if pick:
                it["response_id"] = pick[-1]["response_id"]
                it["lookup_note"] = f"{len(cands)} candidate rows, {len(m)} with the same guess"
    # five-reader cases: precision readers from reader-case.json (by sha256 of response id); Kimi/Grok from five-families
    rc_path = repo / "docs/preprint/anc/reader-case.json"
    rc = json.loads(rc_path.read_text())
    # five families requests
    ff = repo / "results/short-pdt-five-families-20261125/requests"
    for p in sorted(ff.glob("*.json")):
        r = json.loads(p.read_text())
        qid = r.get("question")
        add(collection="five_reader", kit_file=str(p.relative_to(repo)), kit_sha256=sha256_file(p), game_key=r.get("clue_id"),
            role="decoder", model=r.get("model"), effort=r.get("effort"), question_id=qid, target=targets.get(qid),
            clue=None, guess=r.get("guess"), score=None, response_id=r.get("response_id"), run=None,
            kit_public=r.get("submitted_explanation"))
    # the three other precision readers of the 10-word clue (reader-case.json); match by sha256(response id)
    want_sha = {x["response_sha256"]: x for x in rc["readers"]}
    # erasure panel
    noise = sorted(glob.glob(str(repo / "site/review/short-followup/noise-*-w*.json")))
    by_target = {}
    for f in noise:
        s = json.loads(Path(f).read_text())
        by_target.setdefault(s["question"], []).append((s["cap"], f, s))
    for q, lst in sorted(by_target.items()):
        lst.sort()
        chosen = None
        for cap, f, s in lst:
            if any(d.get("faithful") for d in s["cells"]["0"]["draws"]):
                chosen = (cap, f, s)
                break
        chosen = chosen or lst[0]
        cap, f, s = chosen
        sha = sha256_file(f)
        for level in ("0", "100"):
            draws = sorted(s["cells"][level]["draws"], key=lambda d: d.get("draw", 0))[:2]
            for d in draws:
                add(collection="erasure_panel", kit_file=str(Path(f).relative_to(repo)), kit_sha256=sha,
                    game_key=f"{s['id']}-{'intact' if level == '0' else 'erased'}", role="decoder",
                    model="google/gemini-4-carbon", effort="high", question_id=q, target=s.get("secret") or targets.get(q),
                    clue=d.get("input"), guess=d.get("guess"), score=(d.get("rating") or {}).get("score"),
                    faithful=d.get("faithful"), response_id=d.get("response_id"), run=None, kit_public=d.get("reasoning"),
                    reading_id=d.get("id"))
    # carbon masking D3 / F2
    cm = repo / "results/carbon-masking-2026-11-18"
    samples = {}
    with (cm / "crossing/samples.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            samples[r["id"]] = r
    ext_samples = {}
    if (cm / "extension/pooled-samples.csv").exists():
        with (cm / "extension/pooled-samples.csv").open(newline="") as fh:
            for r in csv.DictReader(fh):
                ext_samples[r.get("id") or r.get("sample_id")] = r
    for q in ("D3", "F2"):
        for sid in (f"{q}-000-1", f"{q}-000-2", f"{q}-100-1", f"{q}-100-2"):
            r = samples.get(sid) or ext_samples.get(sid)
            src = "crossing/samples.csv" if sid in samples else "extension/pooled-samples.csv"
            if not r:
                add(collection="carbon_masking", kit_file=None, game_key=sid, role="decoder", model="google/gemini-4-carbon",
                    effort="high", question_id=q, target=targets.get(q), missing=True)
                continue
            add(collection="carbon_masking", kit_file=f"results/carbon-masking-2026-11-18/{src}",
                kit_sha256=sha256_file(cm / src), game_key=sid, role="decoder", model="google/gemini-4-carbon",
                effort="high", question_id=q, target=targets.get(q), clue=None, guess=r.get("guess"),
                score=r.get("benchmark_rating") or r.get("rating") or r.get("score"), faithful=r.get("semantic_full"),
                response_id=r.get("response_id"), run=None, kit_public=r.get("submitted_reasoning") or r.get("reasoning"))
    # hop ids for long decodes (all replies whose request id equals the sample id)
    reqs = json.loads((a.work / "results-scan" / "results-requests.json").read_text())
    hops = {}
    for rid, meta in reqs.items():
        if "carbon-masking" in meta.get("request_file", "") and meta.get("id"):
            hops.setdefault(meta["id"], set()).add(rid)
    want = {it["response_id"] for it in items if it.get("response_id")}
    for it in items:
        if it["collection"] == "carbon_masking" and not it.get("missing"):
            it["hop_ids"] = sorted(hops.get(it["game_key"], set()) | ({it["response_id"]} if it.get("response_id") else set()))
            want |= set(it["hop_ids"])
    # precision readers via sha
    texts_all = load_texts(a.work, want | set())
    sha_index = {}
    files = glob.glob(str(a.work / "runs-scan" / "texts-*.jsonl.gz")) + [str(a.work / "results-scan" / "results-texts.jsonl.gz")]
    for fn in files:
        with gzip.open(fn, "rt") as fh:
            for line in fh:
                i = line.find('"response_id": "')
                if i < 0:
                    continue
                rid = line[i + 16: line.find('"', i + 16)]
                h = hashlib.sha256(rid.encode()).hexdigest()
                if h in want_sha:
                    sha_index[h] = json.loads(line)
    for h, rd in want_sha.items():
        t = sha_index.get(h)
        add(collection="five_reader", kit_file="docs/preprint/anc/reader-case.json", kit_sha256=sha256_file(rc_path),
            game_key="precision-10-word", role="decoder", model=rd["model"], effort=rd["effort"], question_id="C3",
            target="precision", clue=rc["submitted_text"], guess=rd["guess"], score=rd["score"],
            response_id=t.get("response_id") if t else None, run=None, kit_public=rd["explanation"],
            response_sha256=h)
        if t:
            texts_all[t["response_id"]] = t
    out_dir = a.work / "showcase"
    out_dir.mkdir(parents=True, exist_ok=True)
    n_found = 0
    with open(out_dir / "items.jsonl", "w") as fh:
        for k, it in enumerate(items):
            it["item_id"] = f"S{k:03d}"
            ids = it.get("hop_ids") or ([it["response_id"]] if it.get("response_id") else [])
            privs, pubs, srcs, kinds = [], [], [], []
            for rid in ids:
                t = texts_all.get(rid)
                if not t:
                    continue
                privs.append(t.get("private_text") or "")
                if t.get("public_text"):
                    pubs.append(t["public_text"])
                srcs.append({"path": t.get("source") or t.get("path"), "sha256": t.get("source_sha256"),
                             "locator": f"line {t['line']}" if t.get("line") else t.get("json_path"), "response_id": rid})
                kinds.append(t.get("private_kind"))
            if it["collection"] == "erasure_panel":
                kinds = ["not_in_checkout"]
            it["private_text"] = "\n\n[next hop]\n\n".join(p for p in privs if p)
            it["private_kind_envelope"] = ",".join(sorted(set(k for k in kinds if k))) or ("not_found" if not srcs else "none")
            it["private_trace_type"] = classify(it.get("model"), (kinds[0] if kinds else ("not_in_checkout" if it["collection"] == "erasure_panel" else None)) if not it["private_text"] else ("summary" if "summary" in it["private_kind_envelope"] else "text"))
            it["public_text"] = pubs[-1] if pubs else (it.get("kit_public") or "")
            it["public_from"] = "provider reply" if pubs else ("showcase file" if it.get("kit_public") else "none")
            it["sources"] = srcs
            it["private_chars"] = len(it["private_text"])
            it["public_chars"] = len(it["public_text"])
            n_found += bool(srcs)
            fh.write(json.dumps(it, ensure_ascii=False) + "\n")
    print(len(items), "items;", n_found, "with a stored provider reply")


if __name__ == "__main__":
    main()
