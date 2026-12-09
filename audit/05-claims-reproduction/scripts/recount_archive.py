"""Level-2 recount of the archive totals (C1), grading counts (C13), string results and grid sizes (C7)
directly from the source run folders, without using site/review/data.json counts or anc/ files.

Usage: python3 -B scripts/recount_archive.py --repo ~/UniversalSemanticTunneling [--out data/recount_archive.json]

Only the *membership* of the 46 source runs is taken from site/review/data.json (facts.sources), because that
list is the manuscript's definition of "the archive". Membership is cross-checked against the derived folders'
own manifests (runs/combined-all, lowgrid, highgrid) and runs/labels.json. Everything else is counted from each
source run's own games.csv / encodings.jsonl / evaluations.jsonl.
"""
import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def jsonl(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


def settled(rows, key):
    """README rule: a row whose error is null settles its key; if several, the newest (last written) wins."""
    out = {}
    for r in rows:
        if r.get("error") is None:
            out[r[key]] = r
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", type=Path, required=True)
    p.add_argument("--out", type=Path, default=Path(__file__).resolve().parent.parent / "data" / "recount_archive.json")
    a = p.parse_args()
    repo = a.repo.expanduser().resolve()
    runs = repo / "runs"
    hashes = {}

    data_json = repo / "site/review/data.json"
    hashes["site/review/data.json"] = sha(data_json)
    d = json.loads(data_json.read_bytes())
    sources = [s["run"] for s in d["facts"]["sources"]]

    # --- cross-check membership against derived manifests and labels.json
    derived = {}
    for name in ("combined-all-20261117", "lowgrid-20261117", "highgrid-20261117"):
        m = json.loads((runs / name / "manifest.json").read_bytes())
        hashes[f"runs/{name}/manifest.json"] = sha(runs / name / "manifest.json")
        for s in m["sources"]:
            derived[s["run"]] = {"in": name, "dropped_families": s.get("dropped_families") or "",
                                 "dropped_questions": s.get("dropped_questions") or []}
    labels = json.loads((runs / "labels.json").read_bytes())
    hashes["runs/labels.json"] = sha(runs / "labels.json")
    lab = labels.get("runs", labels) if isinstance(labels, dict) else {}
    standalone = sorted(set(sources) - set(derived))
    all_folders = sorted(x.name for x in runs.iterdir() if x.is_dir())
    not_in_archive = sorted(set(all_folders) - set(sources) - {"combined-all-20261117", "lowgrid-20261117", "highgrid-20261117"})

    # --- games, from each source run's own games.csv
    games = []
    per_run = {}
    for run in sources:
        f = runs / run / "games.csv"
        hashes[f"runs/{run}/games.csv"] = sha(f)
        rows = list(csv.DictReader(f.open(encoding="utf-8-sig")))
        drop = derived.get(run, {"dropped_families": "", "dropped_questions": []})
        fams = set(drop["dropped_families"].replace(",", ""))
        # NB: games.csv's `family` column holds a descriptive name ("Exact string"); the manifest's dropped family
        # is the question-id letter ("H"), so filter on question_id[0]. (A first version filtered on `family` and
        # kept 39 pilot H games; that error is the deliberately-broken control recorded in the audit report and findings.json A5-C02.)
        kept = [r for r in rows if r["question_id"][0] not in fams and r["question_id"] not in set(drop["dropped_questions"])
                and r["outcome"] != "not_played"]
        for r in kept:
            r["_run"] = run
        games.extend(kept)
        per_run[run] = {"rows_in_games_csv": len(rows), "kept": len(kept), "dropped_by_filter": len(rows) - len(kept)}

    # duplicates across runs (by decoder response id)
    ids = Counter(r["decode_response_id"] for r in games if r["decode_response_id"])
    dup_ids = {k: v for k, v in ids.items() if v > 1}
    outcomes = Counter(r["outcome"] for r in games)
    played = [r for r in games if r["outcome"] == "played"]
    methods = Counter(r["method"] for r in played)
    models = {r["encoder_model"] for r in games} | {r["decoder_model"] for r in games}
    questions = {r["question_id"] for r in games}

    # --- writer draws: settled encodings from every source run's own encodings.jsonl (copies deduplicated by
    #     response id, exactly the rule the dashboard states, but recomputed here from the run folders)
    enc_keys = {}
    enc_models, enc_q = set(), set()
    copied_rows = 0
    for run in sources:
        f = runs / run / "encodings.jsonl"
        if not f.exists():
            continue
        hashes[f"runs/{run}/encodings.jsonl"] = sha(f)
        drop = derived.get(run, {"dropped_families": "", "dropped_questions": []})
        fams = set(drop["dropped_families"].replace(",", ""))
        for eid, r in settled(jsonl(f), "encoding_id").items():
            if r["question_id"][0] in fams or r["question_id"] in set(drop["dropped_questions"]):
                continue
            home = r.get("source_run", run)
            if home != run:
                copied_rows += 1
            key = r.get("response_id") or f"{run}|{r.get('row_id')}|{eid}"
            if key not in enc_keys:
                enc_keys[key] = (home, r["question_id"], r["encoder"]["model"], r["version"])
                enc_models.add(r["encoder"]["model"])
                enc_q.add(r["question_id"])
    read_encodings = {r["encode_response_id"] for r in games if r["encode_response_id"]}
    never_read = [k for k in enc_keys if k not in read_encodings]
    never_read_by_home = Counter(enc_keys[k][0] for k in never_read)

    # --- strings H1-H3 (assigned, scored, full credit, byte-exact) on the archive's games
    strings = {}
    for q in ("H1", "H2", "H3"):
        g = [r for r in games if r["question_id"] == q]
        sc = [r for r in g if r["outcome"] == "played"]
        secret = {r["secret"] for r in g}
        assert len(secret) == 1
        secret = secret.pop()
        strings[q] = {"secret": secret, "assigned": len(g), "scored": len(sc),
                      "full_credit": sum(float(r["score_played"]) == 3 for r in sc),
                      "byte_exact": sum(r["guess"] == secret for r in sc),
                      "byte_exact_strip": sum(r["guess"].strip() == secret for r in sc)}

    # --- repeated identical judge prompts, from evaluations.jsonl of the kept games
    keep_by_run = defaultdict(set)
    for r in played:
        keep_by_run[r["_run"]].add(r["game_id"])
    judged = []
    for run, gids in keep_by_run.items():
        f = runs / run / "evaluations.jsonl"
        hashes[f"runs/{run}/evaluations.jsonl"] = sha(f)
        ev = settled(jsonl(f), "game_id")
        for gid in gids:
            e = ev.get(gid)
            if e and e.get("method") == "evaluator":
                judged.append((e["prompt_sha256"], float(e["score"]), run, gid, (e.get("evaluator") or {}).get("model"),
                               (e.get("evaluator") or {}).get("effort")))
    groups = defaultdict(list)
    for h, s, run, gid, m, eff in judged:
        groups[h].append(s)
    rep = {h: v for h, v in groups.items() if len(v) > 1}
    disagree = {h: v for h, v in rep.items() if len(set(v)) > 1}
    spread = max((max(v) - min(v)) for v in disagree.values()) if disagree else 0
    evaluators = Counter((m, eff) for _, _, _, _, m, eff in judged)

    # --- grid sizes from the derived grid folders and, independently, from their source runs
    grids = {}
    for grid, name in (("low", "lowgrid-20261117"), ("high", "highgrid-20261117")):
        rows = list(csv.DictReader((runs / name / "games.csv").open(encoding="utf-8-sig")))
        hashes[f"runs/{name}/games.csv"] = sha(runs / name / "games.csv")
        srcs = [s for s, v in derived.items() if v["in"] == name]
        from_src = [r for r in games if r["_run"] in srcs]
        grids[grid] = {"derived_assigned": len(rows), "derived_scored": sum(r["outcome"] == "played" for r in rows),
                       "sources": srcs, "source_assigned": len(from_src),
                       "source_scored": sum(r["outcome"] == "played" for r in from_src),
                       "distinct_scored_clues": len({r["encode_response_id"] for r in rows if r["outcome"] == "played"}),
                       "writers": len({r["encoder_model"] for r in rows}), "readers": len({r["decoder_model"] for r in rows}),
                       "efforts": dict(Counter(r["encoder_effort"] + "/" + r["decoder_effort"] for r in rows))}

    out = {
        "source_runs": len(sources), "standalone_runs": len(standalone), "runs_inside_derived": len(set(derived) & set(sources)),
        "membership_check": {"derived_sources_not_in_list": sorted(set(derived) - set(sources)),
                             "folders_not_in_archive": not_in_archive},
        "per_run": per_run,
        "assigned_readings": len(games), "duplicate_decode_response_ids": len(dup_ids),
        "outcomes": dict(outcomes),
        "graded": len(played),
        "refusals": outcomes["decoder_refused"] + outcomes["encoder_refused"],
        "token_limit": outcomes["decoder_out_of_tokens"] + outcomes["encoder_out_of_tokens"],
        "unreadable": outcomes["decoder_unreadable"] + outcomes.get("encoder_empty", 0),
        "methods_among_graded": dict(methods),
        "automatic_full_credit": methods["exact"] + methods.get("exact_loose", 0),
        "judged": methods["evaluator"],
        "models": len(models), "models_list": sorted(models), "targets": len(questions),
        "writer_draws": len(enc_keys), "writer_draws_never_read": len(never_read),
        "writer_draws_never_read_by_home_run": dict(never_read_by_home),
        "encoding_rows_copied_from_other_runs": copied_rows,
        "encoder_models": len(enc_models), "encoding_targets": len(enc_q),
        "strings": strings,
        "judge_repeats": {"judged_rows": len(judged), "repeated_groups": len(rep),
                          "judgments_in_repeated_groups": sum(len(v) for v in rep.values()),
                          "disagreeing_groups": len(disagree),
                          "judgments_in_disagreeing_groups": sum(len(v) for v in disagree.values()),
                          "max_spread": spread, "evaluators": {f"{m}@{e}": n for (m, e), n in evaluators.items()}},
        "grids": grids,
        "source_sha256": hashes,
    }
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    show = {k: v for k, v in out.items() if k not in ("per_run", "source_sha256", "models_list")}
    print(json.dumps(show, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
