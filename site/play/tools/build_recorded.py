"""Build the recorded clues the play page serves, as compact JSON under site/data/recorded/.

    python3 -B site/play/tools/build_recorded.py --repo ~/UniversalSemanticTunneling

Sources (read only):
  results/short-encodings-2026-11-18                 Fable 5.2 Max, Person-Do-Thing, budgets 25-1000, Carbon reads
  results/short-encodings-followup-20261118 (+xhigh) Bear-Eat-Fish v1 and five-word clues, three readers
  results/short-encoding-length-calibration-20261118 word-range (v4) clues, named ideas, three readers
  results/short-encodings-gen-z-20261121             v5 clues: Gen-Z v2 grid, near-twins, ten-word sweep, E7
  results/short-pdt-*                                extra readers (Astra, Fable, Grok, Kimi) and new C3/C4 clues
  runs/calibration-20261117                          23 low-effort writers x 12 targets, two readers per clue
                                                     (Person-Do-Thing and Thing-Do-Thing only; Bear v0 is not shipped)

A reading is shipped only if its decoder prompt, rebuilt by the harness from the
shipped clue, has the sha256 the reading recorded: so every shipped reading saw
exactly the clue, word list and answer-type hint the page shows. Masking-study
readings (which used an edited blank sentence and masked clues) fail that check
and are left out. No chain-of-thought, request headers, keys or account ids are
read or written: only the submitted guess, the public explanation the reader was
asked to write, and the judge's grade and one-sentence reason.
"""
import argparse
import base64
import glob
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _harness_copy import PLAY, copy_harness, sha256_file  # noqa: E402

OUT = PLAY.parent / "data" / "recorded"
OFFERED = ["person-do-thing", "thing-do-thing", "bear-eat-fish-v1", "gen-z-v2", "brain-fuck-v1"]
NEUTRAL = {"bear-eat-fish-v1": "a word game"}
EXPLANATION_CHARS = 1500
MASKED_ID = re.compile(r"-p\d{3}-r\d+$")
STUDY_PROTOCOL = {
    "short-encodings-2026-11-18": "cap-encouragement-v0",
    "short-encodings-followup-20261118": "cap-encouragement-v0",
    "short-encoding-length-calibration-20261118": "explanation-word-range-v4",
    "short-encodings-gen-z-20261121": "count-target-range-v5",
    "short-pdt-empathy-20261125": "count-target-range-v5",
    "short-pdt-precision-20261125": "count-target-range-v5",
}
CAL_RUN = "calibration-20261117"


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def b64(obj) -> str:
    return base64.b64encode(json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).decode("ascii")


def trim(text, n=EXPLANATION_CHARS):
    if not isinstance(text, str):
        return None
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    args = ap.parse_args()
    repo = Path(args.repo).expanduser().resolve()
    work, sources = copy_harness(repo)
    sys.path.insert(0, str(work))
    from pst import games as pgames, prompts as pprompts, questions as pq

    Q = {q["id"]: q for q in pq.load_questions(include_additions=True)}

    def game(gid):
        g = pgames.load_recorded_game(gid)
        return {**g, "prompt_name": NEUTRAL[gid]} if gid in NEUTRAL else g

    file_sha = {}

    def fsha(path: Path) -> str:
        key = str(path)
        if key not in file_sha:
            file_sha[key] = sha256_file(path)
        return file_sha[key]

    def relp(path: Path) -> str:
        return str(Path(path).resolve().relative_to(repo))

    stats = Counter()
    excluded = Counter()
    clues = {}  # identity -> clue dict

    def clue_identity(vocab, qid, text, response_id):
        # A writer receipt identifies a clue; a browser-written clue has none, and is then the same item
        # wherever its exact text is reused for the same target and vocabulary.
        return response_id or f"{vocab}|{qid}|{sha(text)}"

    def add_clue(*, study, vocab, qid, text, cleanc, writer, word_cap, protocol, group, response_id, path, extra=None):
        ident = clue_identity(vocab, qid, text, response_id)
        c = clues.get(ident)
        if c is None:
            q = Q[qid]
            c = clues[ident] = {
                "id": None, "study": study, "group": group, "vocabulary": vocab,
                "kind_hint": pprompts.kind_text(pprompts.load_parts()["decoder_kind"], q),
                "kind": q["kind"], "word_cap": word_cap, "length_rule": protocol,
                "writer": writer, "clue": text,
                "counts": {k: cleanc[k] for k in ("words", "struck", "dropped", "cut")},
                "answer": b64({"question_id": qid, "secret": q["secret"], "kind": q["kind"],
                               "aliases": q["anchors"].get("3", []), "items": q.get("items"), "twin": q.get("twin")}),
                "_qid": qid,
                "readings": [], "_reading_keys": set(),
                "provenance": {"writer_file": relp(path), "writer_response_id": response_id, "also_in": []},
            }
            if extra:
                c.update(extra)
        else:
            if relp(path) != c["provenance"]["writer_file"] and relp(path) not in c["provenance"]["also_in"]:
                c["provenance"]["also_in"].append(relp(path))
            fsha(path)
            if extra:
                for k, v in extra.items():
                    c.setdefault(k, v)
        return ident

    def add_reading(ident, *, reader, effort, state, guess, explanation, grade, method, why, prompt_sha, path, eval_path,
                    response_id, source):
        c = clues[ident]
        key = response_id or (reader, effort, guess, relp(path))
        if key in c["_reading_keys"]:
            stats["duplicate_reading_skipped"] += 1
            return
        # Verify: the reading's decoder prompt must be the harness prompt for exactly this clue.
        expected = sha(pprompts.decoder_prompt(game(c["vocabulary"]), Q[c["_qid"]], c["clue"]))
        if prompt_sha != expected:
            excluded["reading: decoder prompt differs from the standard prompt for the shipped clue"] += 1
            return
        c["_reading_keys"].add(key)
        fsha(path)
        r = {"reader": reader, "effort": effort, "state": state, "guess": guess, "grade": grade, "method": method,
             "why": why, "explanation": trim(explanation),
             "provenance": {"file": relp(path), "decoder_prompt_sha256": prompt_sha, "response_id": response_id}}
        if eval_path is not None:
            fsha(eval_path)
            r["provenance"]["evaluation_file"] = relp(eval_path)
        c["readings"].append(r)
        stats["readings"] += 1

    # ------------------------------------------------------------------ follow-up studies
    writers = {}   # writer job id -> (ident, record)
    reader_records = []
    panels = []
    for study_dir in sorted((repo / "results").glob("short-*")):
        for panel in (study_dir, study_dir / "xhigh", *sorted(study_dir.glob("retry-*"))):
            if (panel / "requests").is_dir():
                panels.append((study_dir.name, panel))
    for study, panel in panels:
        for f in sorted(glob.glob(str(panel / "requests" / "*.json"))):
            path = Path(f)
            r = json.loads(path.read_text(encoding="utf-8"))
            if MASKED_ID.search(r.get("id", "")):
                excluded["masking-study reading (not the delivered clue)"] += 1
                continue
            vocab = r.get("word_list")
            if r.get("role") == "encode":
                if vocab not in OFFERED:
                    excluded[f"writer in vocabulary {vocab}"] += 1
                    continue
                if r.get("state") != "answered" or not r.get("clean") or r["clean"].get("words", 0) < 1:
                    excluded[f"writer without a clue (state {r.get('state')})"] += 1
                    continue
                browser = bool(r.get("evidence_sha256") or r.get("writer_tool_use") or r.get("writer_format")
                               or "claude code" in str(r.get("source") or r.get("writer_source") or "").lower())
                extra = {"writer_tool_assisted": browser} if browser else None
                protocol = r.get("length_protocol") or STUDY_PROTOCOL.get(study)
                ident = add_clue(study=study, vocab=vocab, qid=r["question"], text=r["clean"]["text"], cleanc=r["clean"],
                                 writer={"model": r.get("model"), "effort": r.get("effort")}, word_cap=r.get("word_cap"),
                                 protocol=protocol, group=r.get("group") or study, response_id=r.get("response_id"),
                                 path=path, extra=extra)
                writers[r["id"]] = (ident, r)
                stats["writer_records"] += 1
            elif r.get("role") == "decode":
                reader_records.append((study, panel, path, r))

    for study, panel, path, r in reader_records:
        wid = r.get("clue_id") or r.get("writer_job")
        if wid not in writers:
            excluded["reader of a clue not shipped (other vocabulary, masked or missing writer)"] += 1
            continue
        ident, w = writers[wid]
        if r.get("writer_response_id") and w.get("response_id") and r["writer_response_id"] != w["response_id"]:
            excluded["reader whose writer receipt does not match"] += 1
            continue
        if r.get("decoder_input_sha256") and r["decoder_input_sha256"] != sha(clues[ident]["clue"]):
            excluded["reader whose clue digest does not match"] += 1
            continue
        ev_path = panel / "evaluations" / path.name
        ev = json.loads(ev_path.read_text(encoding="utf-8")) if ev_path.exists() else None
        state = r.get("state")
        guess = r.get("guess") if state == "answered" else None
        grade = method = why = None
        if ev and ev.get("state") == "scored":
            grade, method, why = ev.get("score"), ev.get("method"), ev.get("why")
        add_reading(ident, reader=r.get("model"), effort=r.get("effort"), state=state, guess=guess,
                    explanation=r.get("submitted_explanation") or r.get("reasoning"), grade=grade, method=method, why=why,
                    prompt_sha=r.get("prompt_sha256"), path=path, eval_path=ev_path if ev else None,
                    response_id=r.get("response_id"), source=study)

    # ------------------------------------------------------------------ calibration run (cross-developer games)
    run = repo / "runs" / CAL_RUN
    encs = {}
    for line in (run / "encodings.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r.get("error"):
            continue
        encs[r["encoding_id"]] = r  # the newest settled row wins
    enc_ident = {}
    for eid, r in encs.items():
        if r["version"] not in OFFERED:
            excluded[f"calibration encoding in {r['version']} (historical Bear v0: not shipped)"] += 1
            continue
        if not r.get("clean") or r["clean"]["words"] < 1:
            excluded["calibration encoding without a clue (refused, out of tokens or empty)"] += 1
            continue
        enc_ident[eid] = add_clue(study=CAL_RUN, vocab=r["version"], qid=r["question_id"], text=r["clean"]["text"],
                                  cleanc=r["clean"], writer=r["encoder"], word_cap=None, protocol="benchmark-1000",
                                  group="calibration", response_id=r.get("response_id"),
                                  path=run / "encodings.jsonl", extra={"row_id": r.get("row_id")})
    evals = {}
    for line in (run / "evaluations.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if not r.get("error"):
            evals[r["game_id"]] = r
    decs = {}
    for line in (run / "decodings.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if not r.get("error"):
            decs[r["game_id"]] = r
    for gid, r in decs.items():
        ident = enc_ident.get(r["encoding_id"])
        if ident is None or r.get("skipped"):
            continue
        e = evals.get(gid) or {}
        fail = r.get("fail_reason")
        state = "answered" if r.get("guess") is not None else {"content_filter": "refused", "length": "out_of_tokens"}.get(fail, fail or "unreadable")
        add_reading(ident, reader=r["decoder"]["model"], effort=r["decoder"]["effort"], state=state,
                    guess=r.get("guess"), explanation=r.get("reasoning"),
                    grade=e.get("score") if state == "answered" else None, method=e.get("method"), why=e.get("why"),
                    prompt_sha=r.get("prompt_sha256"), path=run / "decodings.jsonl", eval_path=run / "evaluations.jsonl",
                    response_id=r.get("response_id"), source=CAL_RUN)

    # ------------------------------------------------------------------ finish and write
    by_vocab = defaultdict(list)
    for ident, c in clues.items():
        if not c["readings"]:
            excluded["clue with no verified reading"] += 1
            continue
        c["readings"].sort(key=lambda r: (r["reader"] or "", r["effort"] or "", r["guess"] or ""))
        by_vocab[c["vocabulary"]].append(c)
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.json"):
        old.unlink()
    index = {"format": "ust-recorded-v1", "built_by": "site/play/tools/build_recorded.py",
             "repo": "~/UniversalSemanticTunneling (read only)",
             "harness_sources_sha256": sources, "vocabularies": {}, "excluded": dict(excluded), "stats": {},
             "notes": ["every provenance path is relative to the research checkout; its sha256 is in files_sha256",
                       "answer fields are base64 of UTF-8 JSON (not encryption)",
                       "explanations are the readers' submitted public explanations, cut to 1,500 characters; no chain-of-thought",
                       "every reading's decoder prompt was rebuilt from the shipped clue and matched its recorded sha256"]}
    for vocab in OFFERED:
        items = sorted(by_vocab[vocab], key=lambda c: (c["study"], c["_qid"], c["word_cap"] or 9999, c["provenance"]["writer_file"], c["provenance"]["writer_response_id"] or ""))
        for n, c in enumerate(items, 1):
            c["id"] = f"{vocab}-{n:04d}"
            del c["_reading_keys"]
            del c["_qid"]
        path = OUT / f"{vocab}.json"
        path.write_text(json.dumps({"format": "ust-recorded-v1", "vocabulary": vocab, "clues": items},
                                   ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        index["vocabularies"][vocab] = {"file": path.name, "clues": len(items),
                                        "readings": sum(len(c["readings"]) for c in items),
                                        "by_study": dict(Counter(c["study"] for c in items)),
                                        "bytes": path.stat().st_size}
    index["stats"] = dict(stats)
    index["files_sha256"] = {relp(Path(k)): v for k, v in sorted(file_sha.items())}
    (OUT / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    total = sum(p.stat().st_size for p in OUT.glob("*.json"))
    print(json.dumps({v: {k: x for k, x in d.items() if k != "by_study"} for v, d in index["vocabularies"].items()}, indent=1))
    print("excluded:", json.dumps(dict(excluded), indent=1))
    print("stats:", dict(stats), f"total {total / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
