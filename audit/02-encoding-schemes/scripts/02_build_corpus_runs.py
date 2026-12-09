#!/usr/bin/env python3 -B
"""Build a compact corpus of every recorded clue and reading in runs/ (read-only).

Usage:
    python3 -B scripts/02_build_corpus_runs.py --repo ~/UniversalSemanticTunneling --work _work

Writes (to --work, scratch):
    runs_clues.jsonl   one row per distinct writer draw (deduplicated on the encoder response id)
    runs_reads.jsonl   one row per game (assigned reading) in a non-derived run folder
and prints integrity counts (release totals, decoder-visible clue == stored clean text, ...).

Derived folders (combined-*, lowgrid, highgrid) are skipped: they hold copies.
A game is "in the release" when its run is one of the 46 source runs listed in
site/review/data.json facts.sources and its question was not dropped for that run.
"""
import argparse
import csv
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

DERIVED = {"combined-20261117", "combined-all-20261117", "lowgrid-20261117", "highgrid-20261117"}


def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def jsonl(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def settled(path, key):
    """Last settled row (error is None) per key."""
    out = {}
    if not path.exists():
        return out
    for r in jsonl(path):
        if r.get("error") is None:
            out[r[key]] = r
    return out


def encoder_generation(text):
    if text is None:
        return "unknown (no prompt file)"
    if "You may signal its characters in any way the allowed words and marks permit." in text:
        return "G0-pilot-string-codes-allowed"
    if "Saying how many of something there are is fine." in text:
        return "G0/G1-counting-allowed"
    if "no repeating a word or a mark a number of times to stand for a digit or a letter" in text:
        if "The small words of ordinary English are not on the list either" in text:
            return "G3-final"
        return "G2-no-counting"
    return "other"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--work", required=True)
    a = ap.parse_args()
    repo = Path(os.path.expanduser(a.repo)).resolve()
    work = Path(a.work)
    work.mkdir(parents=True, exist_ok=True)

    dash = json.loads((repo / "site/review/data.json").read_text(encoding="utf-8"))
    sources = {s["run"]: s for s in dash["facts"]["sources"]}
    qkind = {q["id"]: q["kind"] for q in dash["questions"]}
    qsecret = {q["id"]: q["secret"] for q in dash["questions"]}
    # E7 and later targets are not in the 45-target release; add from questions/added_v1.jsonl when present.
    for line in (repo / "questions/added_v1.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            qkind.setdefault(r["id"], r["kind"])
            qsecret.setdefault(r["id"], r["secret"])

    def in_release(run, qid):
        s = sources.get(run)
        if not s:
            return False
        dropped = s.get("dropped") or ""
        dq = s.get("dropped_questions") or []
        if dropped and qid.startswith(tuple(dropped)):
            return False
        if qid in dq:
            return False
        return True

    clues = {}              # clue_key -> row
    reads = []
    stats = Counter()
    mismatch_examples = []
    runs = sorted(p.name for p in (repo / "runs").iterdir() if p.is_dir() and (p / "encodings.jsonl").exists())
    prompt_cache = {}

    def prompt_text(run, digest):
        if not digest:
            return None
        k = (run, digest)
        if k not in prompt_cache:
            p = repo / "runs" / run / "prompts" / (digest + ".txt")
            prompt_cache[k] = p.read_text(encoding="utf-8") if p.exists() else None
        return prompt_cache[k]

    for run in runs:
        if run in DERIVED:
            continue
        rdir = repo / "runs" / run
        enc = settled(rdir / "encodings.jsonl", "encoding_id")
        dec = settled(rdir / "decodings.jsonl", "game_id")
        ev = settled(rdir / "evaluations.jsonl", "game_id")
        games = {}
        if (rdir / "games.csv").exists():
            with open(rdir / "games.csv", encoding="utf-8", newline="") as f:
                for g in csv.DictReader(f):
                    games[g["game_id"]] = g
        # Clues
        local_key = {}
        for eid, r in enc.items():
            rid = r.get("response_id")
            expl = r.get("explanation")
            ck = rid or ("noresp:" + run + ":" + r.get("row_id", eid) + ":" + sha(expl or ""))
            local_key[eid] = ck
            ptxt = prompt_text(run, r.get("prompt_sha256"))
            gen = encoder_generation(ptxt)
            cl = r.get("clean") or {}
            row = clues.get(ck)
            if row is None:
                row = {
                    "clue_key": ck, "first_run": run, "runs": [run], "encoding_id": eid,
                    "version": r["version"], "qid": r["question_id"], "kind": qkind.get(r["question_id"]),
                    "secret": qsecret.get(r["question_id"]),
                    "encoder": r["encoder"]["model"], "encoder_effort": r["encoder"]["effort"],
                    "generation": gen, "encoder_prompt_sha256": r.get("prompt_sha256"),
                    "explanation": expl, "clean_text": cl.get("text"), "words": cl.get("words"),
                    "struck": cl.get("struck"), "dropped": cl.get("dropped"), "cut": cl.get("cut"),
                    "fail_reason": r.get("fail_reason"), "raw_len": len(r.get("raw") or ""),
                    "in_release_any": False,
                }
                clues[ck] = row
            else:
                if run not in row["runs"]:
                    row["runs"].append(run)
                if row["clean_text"] != cl.get("text") and expl is not None:
                    stats["copied clue with different clean text"] += 1
        # Reads
        for gid, d in dec.items():
            e = ev.get(gid)
            g = games.get(gid, {})
            eid = d["encoding_id"]
            ck = local_key.get(eid)
            qid = d["question_id"]
            rel = in_release(run, qid)
            src = g.get("source_run") or run
            visible = None
            dpt = prompt_text(run, d.get("prompt_sha256"))
            if dpt is not None:
                marker = "\nEXPLANATION: "
                if marker in dpt:
                    visible = dpt.split(marker, 1)[1]
                    if visible.endswith("\n"):
                        visible = visible[:-1]
            crow = clues.get(ck) if ck else None
            if crow is not None and rel:
                crow["in_release_any"] = True
            if visible is not None and crow is not None:
                stats["decoder prompts checked"] += 1
                if visible != (crow["clean_text"] or ""):
                    stats["decoder-visible clue != stored clean text"] += 1
                    if len(mismatch_examples) < 5:
                        mismatch_examples.append((run, gid, visible[:120], (crow["clean_text"] or "")[:120]))
            reads.append({
                "game_id": gid, "run": run, "source_run": src, "clue_key": ck, "version": d["version"], "qid": qid,
                "kind": qkind.get(qid), "secret": qsecret.get(qid),
                "encoder": d["encoder"]["model"], "encoder_effort": d["encoder"]["effort"],
                "decoder": d["decoder"]["model"], "decoder_effort": d["decoder"]["effort"],
                "skipped": d.get("skipped"), "decode_fail_reason": d.get("fail_reason"),
                "guess": d.get("guess"), "reasoning": d.get("reasoning"),
                "decoder_prompt_sha256": d.get("prompt_sha256"),
                "visible_clue_sha256": sha(visible) if visible is not None else None,
                "score": (e or {}).get("score"), "method": (e or {}).get("method"),
                "why": (e or {}).get("why"), "outcome": g.get("outcome"),
                "score_played": g.get("score_played"), "in_release": rel,
                "generation": (crow or {}).get("generation"),
            })
            stats["reads"] += 1
            if rel:
                stats["release reads"] += 1
                if g.get("outcome") == "played":
                    stats["release played"] += 1

    with open(work / "runs_clues.jsonl", "w", encoding="utf-8") as f:
        for row in clues.values():
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    with open(work / "runs_reads.jsonl", "w", encoding="utf-8") as f:
        for row in reads:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    rel_clues = sum(1 for c in clues.values() if c["in_release_any"])
    print("runs read:", len([r for r in runs if r not in DERIVED]))
    print("distinct writer draws (all runs):", len(clues), " in release:", rel_clues)
    for k, v in sorted(stats.items()):
        print(k, v)
    by_run = Counter(r["run"] for r in reads if r["in_release"])
    bad = {r: (by_run.get(r, 0), s["games"]) for r, s in sources.items() if by_run.get(r, 0) != s["games"]}
    print("release runs whose game count differs from facts.sources:", bad)
    print("generation of release reads:", Counter(r["generation"] for r in reads if r["in_release"]))
    print("mismatch examples:", mismatch_examples)


if __name__ == "__main__":
    main()
