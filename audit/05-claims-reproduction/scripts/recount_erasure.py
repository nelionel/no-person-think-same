"""Level-2 recount of the 36-clue erasure panel (C2) from the raw study folder.

Usage: python3 -B scripts/recount_erasure.py --repo ~/UniversalSemanticTunneling [--out data/recount_erasure.json]

Reads results/short-encodings-followup-20261118/noise-jobs.json (the plan), the raw request receipts in its
requests/, native/requests/ and native/parallel/requests/ folders, the recorded fidelity judgments
(manual-fidelity.json and results/carbon-masking-2026-11-18/{crossing,extension}/blind-grades.csv) and the
question table/rubric. Faithful recovery is recomputed: strings byte-exact; statements = exact matcher, else the
recorded blinded judgment keyed by sha256(qid + "\\n" + guess.strip())[:16] (the study's own key). The dashboard
shards site/review/short-followup/noise-*.json are read only to compare.
"""
import argparse
import csv
import hashlib
import json
import math
import re
import string
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path


def sha(b):
    return hashlib.sha256(b).hexdigest()


def outer(ch):
    return ch.isspace() or ch in string.punctuation or unicodedata.category(ch).startswith("P")


def norm(text):
    t = " ".join(text.lower().split())
    i, j = 0, len(t)
    while i < j and outer(t[i]):
        i += 1
    while j > i and outer(t[j - 1]):
        j -= 1
    t = t[i:j]
    for a in ("the ", "a ", "an "):
        if t.startswith(a):
            return t[len(a):]
    return t


def questions(repo):
    table = (repo / "questions/proposed_v0.md").read_text(encoding="utf-8")
    rub = {json.loads(l)["id"]: json.loads(l) for l in (repo / "questions/rubric_v0.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
    out = {}
    for line in table.splitlines():
        line = line.strip()
        if not (line.startswith("|") and line.endswith("|")):
            continue
        cells = [c.strip() for c in line[1:-1].split("|")]
        if not re.fullmatch(r"[A-H]\d+", cells[0]):
            continue
        secret = cells[2].replace("*(yours)*", "").strip().strip("`")
        if cells[0][0] == "C":
            secret = secret.split(", not ")[0]
        out[cells[0]] = {"secret": secret, "kind": "string" if cells[0][0] == "H" else "other",
                         "anchors3": rub[cells[0]]["anchors"].get("3", [])}
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", type=Path, required=True)
    p.add_argument("--out", type=Path, default=Path(__file__).resolve().parent.parent / "data" / "recount_erasure.json")
    p.add_argument("--break-one", action="store_true", help="negative control: flip one recorded fidelity judgment used at 0%%")
    a = p.parse_args()
    repo = a.repo.expanduser().resolve()
    study = repo / "results/short-encodings-followup-20261118"
    site = repo / "site/review/short-followup"
    hashes = {}

    def load(path):
        b = path.read_bytes()
        hashes[str(path.relative_to(repo))] = sha(b)
        return json.loads(b)

    Q = questions(repo)
    jobs = load(study / "noise-jobs.json")
    known = {}
    for sub in ("crossing", "extension"):
        f = repo / "results/carbon-masking-2026-11-18" / sub / "blind-grades.csv"
        hashes[str(f.relative_to(repo))] = sha(f.read_bytes())
        for r in csv.DictReader(f.open(newline="")):
            if r["semantic_full"] in ("0", "1"):
                known[r["grade_id"]] = int(r["semantic_full"])
    manual = load(study / "manual-fidelity.json")
    known.update({k: int(v) for k, v in manual.items()})
    flipped = None
    if a.break_one:
        # negative control: flip the recorded judgment behind the first intact (0%) statement read that is not
        # an exact match, so the recount must then disagree with the dashboard in at least one row
        for j in jobs:
            if j["percent"] != 0 or Q[j["question"]]["kind"] == "string":
                continue
            recs = [json.loads((fo / (j["id"] + ".json")).read_bytes()) for fo in
                    (study / "requests", study / "native/requests", study / "native/parallel/requests") if (fo / (j["id"] + ".json")).is_file()]
            live = [r for r in recs if not r.get("administrative_hold")]
            if not live:
                continue
            g = live[-1].get("guess") or ""
            q = Q[j["question"]]
            if norm(g) in ({norm(q["secret"])} | {norm(x) for x in q["anchors3"]}):
                continue
            ident = hashlib.sha256((j["question"] + "\n" + g.strip()).encode()).hexdigest()[:16]
            if ident in known:
                known[ident] = 1 - known[ident]
                flipped = j["id"]
                break

    def faithful(qid, guess):
        if not isinstance(guess, str):
            return None, "no_guess"
        q = Q[qid]
        if q["kind"] == "string":
            return int(guess == q["secret"]), "byte_exact"
        wanted = ({norm(q["secret"])} | {norm(x) for x in q["anchors3"]}) - {""}
        if norm(guess) in wanted:
            return 1, "exact_matcher"
        ident = hashlib.sha256((qid + "\n" + guess.strip()).encode()).hexdigest()[:16]
        if ident in known:
            return known[ident], "recorded_judgment"
        return None, "unjudged"

    folders = [study / "requests", study / "native/requests", study / "native/parallel/requests"]
    rows, problems, conflicts = [], Counter(), 0
    for j in jobs:
        recs = []
        for fo in folders:
            f = fo / (j["id"] + ".json")
            if f.is_file():
                b = f.read_bytes()
                hashes[str(f.relative_to(repo))] = sha(b)
                recs.append(json.loads(b))
        live = [r for r in recs if not r.get("administrative_hold")]
        if not live:
            problems["no_record"] += 1
            continue
        if len({(r.get("guess"), r.get("response_id")) for r in live if r.get("state") == "answered"}) > 1:
            conflicts += 1
        rec = live[-1]   # most specific folder last (native/parallel > native > requests), as the study's own reader does
        fa, how = faithful(j["question"], rec.get("guess"))
        rows.append({"id": j["id"], "question": j["question"], "cap": j["word_cap"], "level": j["percent"], "draw": j["draw"],
                     "state": rec.get("state"), "model": rec.get("model_returned"), "effort": rec.get("effort"),
                     "endpoint": rec.get("endpoint"), "finish": rec.get("finish_reason"), "response_id": rec.get("response_id"),
                     "seed": j["decoding_seed"], "input_sha256": j["decoder_input_sha256"], "prompt_sha256": j["prompt_sha256"],
                     "rec_prompt_sha256": rec.get("prompt_sha256"), "guess": rec.get("guess"), "faithful": fa, "how": how,
                     "crossed_percent": j.get("crossed_percent")})

    by_level = defaultdict(lambda: [0, 0, 0])   # faithful, judged, total
    for r in rows:
        c = by_level[r["level"]]
        c[2] += 1
        if r["faithful"] is not None:
            c[1] += 1
            c[0] += r["faithful"]
    endpoint_rows = [r for r in rows if r["level"] in (0, 100)]
    per_target = {}
    for q in sorted({r["question"] for r in rows}):
        per_target[q] = {str(L): sum(r["faithful"] or 0 for r in rows if r["question"] == q and r["level"] == L) for L in (0, 10, 50, 80, 100)}
    cells = defaultdict(lambda: {0: [], 100: []})
    for r in endpoint_rows:
        cells[(r["question"], r["cap"])][r["level"]].append(r["faithful"] or 0)
    deltas = {k: sum(v[0]) / len(v[0]) - sum(v[100]) / len(v[100]) for k, v in cells.items()}
    delta = sum(deltas.values()) / len(deltas)
    loo = []
    for q in sorted({k[0] for k in cells}):
        ks = [k for k in cells if k[0] != q]
        loo.append(sum(deltas[k] for k in ks) / len(ks))
    pcond = math.prod(math.comb(2, sum(v[0])) / math.comb(7, sum(v[0])) for v in cells.values())
    erased_inputs = defaultdict(set)
    for r in endpoint_rows:
        if r["level"] == 100:
            erased_inputs[(r["question"], r["cap"])].add(r["input_sha256"])

    # compare with dashboard shards
    shard_diff = 0
    shard_counts = defaultdict(lambda: [0, 0])
    idx = load(site / "noise-index.json")
    by_id = {r["id"]: r for r in rows}
    for entry in idx["rows"]:
        shard = load(site / f"noise-{entry['id']}.json")
        for level, cell in shard["cells"].items():
            for dr in cell["draws"]:
                shard_counts[int(level)][0] += dr["faithful"] or 0
                shard_counts[int(level)][1] += 1
                mine = by_id.get(dr["id"])
                if mine is None or mine["faithful"] != dr["faithful"] or mine["guess"] != dr["guess"]:
                    shard_diff += 1

    checks = {"negative_control_flipped_job": flipped,
              "jobs": len(jobs), "rows": len(rows), "problems": dict(problems), "receipt_conflicts": conflicts,
              "endpoint_requests": len(endpoint_rows),
              "endpoint_states": dict(Counter(r["state"] for r in endpoint_rows)),
              "endpoint_models": dict(Counter(r["model"] for r in endpoint_rows)),
              "endpoint_efforts": dict(Counter(r["effort"] for r in endpoint_rows)),
              "endpoint_endpoints": dict(Counter(r["endpoint"] for r in endpoint_rows)),
              "endpoint_finish": dict(Counter(r["finish"] for r in endpoint_rows)),
              "endpoint_unique_response_ids": len({r["response_id"] for r in endpoint_rows}),
              "endpoint_unique_seeds": len({r["seed"] for r in endpoint_rows}),
              "endpoint_prompt_hash_agree": sum(r["prompt_sha256"] == r["rec_prompt_sha256"] for r in endpoint_rows),
              "erased_cells_with_one_distinct_input": sum(len(v) == 1 for v in erased_inputs.values()),
              "faithful_basis": dict(Counter(r["how"] for r in rows)),
              "faithful_basis_endpoints": {f"{k[0]}:{k[1]}": v for k, v in Counter((r["level"], r["how"]) for r in endpoint_rows).items()},
              "dashboard_rows_disagreeing": shard_diff,
              "dashboard_counts": {str(k): v for k, v in sorted(shard_counts.items())}}
    out = {"by_level": {str(k): {"faithful": v[0], "judged": v[1], "total": v[2]} for k, v in sorted(by_level.items())},
           "intact": [by_level[0][0], by_level[0][2]], "erased": [by_level[100][0], by_level[100][2]],
           "delta_points": 100 * delta, "leave_one_target_out_points": [100 * min(loo), 100 * max(loo)],
           "conditional_probability": pcond, "per_target": per_target,
           "clues": len(cells), "checks": checks, "source_sha256_count": len(hashes),
           "source_sha256": {k: v for k, v in hashes.items() if "/requests/" not in k},
           "receipts_sha256_digest": sha("".join(f"{k}:{v}\n" for k, v in sorted(hashes.items()) if "/requests/" in k).encode())}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k not in ("source_sha256",)}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
