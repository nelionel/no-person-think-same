#!/usr/bin/env python3
"""A1 audit: negative controls. Every scan is run twice on small copies made in _work/neg/: once on the untouched copy
and once after a deliberate plant. A check that reports nothing on the copy and reports the plant afterwards can fail.

    python3 -B audit/01-decoder-inputs/scripts/negative_controls.py --repo ~/UniversalSemanticTunneling

Copies (a few MB, deleted again by the caller's cleanup): runs grok-reader-20261117, launch-readers-20261117,
irony-readers-20261117, plato-points-20261117; results short-pdt-precision-20261125, short-pdt-five-families-20261125,
and from neon-masking-20261125 the plan, the prompts and the receipts of two decodes. Writes data/negative_controls.json.
"""
import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a1lib as L  # noqa: E402

HERE = Path(__file__).resolve().parent


def replace_in_tree(root, old, new):
    for p in Path(root).rglob("*"):
        if p.is_file() and p.suffix in (".json", ".jsonl"):
            t = p.read_text(encoding="utf-8")
            if old in t:
                p.write_text(t.replace(old, new), encoding="utf-8")


def replant_prompt(study_root, prompt_path, new_text):
    """Write new prompt text under its new sha256 name and repoint every record of the copy to it."""
    old_sha = Path(prompt_path).stem
    new_sha = L.sha256_text(new_text)
    Path(prompt_path).unlink()
    (Path(prompt_path).parent / f"{new_sha}.txt").write_text(new_text, encoding="utf-8")
    replace_in_tree(study_root, old_sha, new_sha)
    return old_sha, new_sha


def run(cmd):
    r = subprocess.run([sys.executable, "-B", *cmd], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("FAILED: " + " ".join(cmd) + "\n" + r.stderr[-3000:])
    return r.stdout


def read_csv(p):
    return list(csv.DictReader(open(p, encoding="utf-8"))) if Path(p).exists() else []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--work", default=str(HERE.parent / "_work"))
    ap.add_argument("--data", default=str(HERE.parent / "data"))
    args = ap.parse_args()
    repo = Path(args.repo).expanduser().resolve()
    neg = Path(args.work) / "neg"
    if neg.exists():
        shutil.rmtree(neg)
    runs_copy, res_copy = neg / "runs", neg / "results"
    runs_copy.mkdir(parents=True)
    res_copy.mkdir(parents=True)
    for r in ("grok-reader-20261117", "launch-readers-20261117", "irony-readers-20261117", "plato-points-20261117"):
        shutil.copytree(repo / "runs" / r, runs_copy / r, ignore=shutil.ignore_patterns("responses.jsonl"))
    for s in ("short-pdt-precision-20261125", "short-pdt-five-families-20261125"):
        shutil.copytree(repo / "results" / s, res_copy / s, ignore=shutil.ignore_patterns("__pycache__", "*.sse.gz"))
    nm = res_copy / "neon-masking-20261125"
    nm.mkdir()
    shutil.copy2(repo / "results/neon-masking-20261125/plan.json", nm / "plan.json")
    shutil.copytree(repo / "results/neon-masking-20261125/prompts", nm / "prompts")
    for j in ("p055-m01-r01", "p015-m03-r01"):
        shutil.copytree(repo / f"results/neon-masking-20261125/receipts/{j}", nm / "receipts" / j)

    scripts = HERE

    def scan_all(tag):
        o = neg / f"out-{tag}"
        o.mkdir()
        run([str(scripts / "scan_runs.py"), "--repo", str(repo), "--runs-dir", str(runs_copy), "--out", str(o), "--work", str(o / "w")])
        run([str(scripts / "check_bear_key_and_templates.py"), "--repo", str(repo), "--runs-dir", str(runs_copy),
             "--results-dir", str(res_copy), "--data", str(o)])
        run([str(scripts / "scan_results.py"), "--repo", str(repo), "--results-dir", str(res_copy), "--out", str(o), "--work", str(o / "w")])
        run([str(scripts / "check_results_clues.py"), "--repo", str(repo), "--results-dir", str(res_copy), "--out", str(o)])
        run([str(scripts / "check_continuations.py"), "--repo", str(repo), "--results-dir", str(res_copy), "--out", str(o)])
        return o

    def observe(o):
        """metric -> {run or study: count}"""
        from collections import Counter, defaultdict
        m = defaultdict(Counter)
        for r in read_csv(o / "runs_decoder_calls.csv"):
            w = r["run"]
            m["runs: decoder calls with target outside clue"][w] += r.get("target_outside_clue") == "True"
            m["runs: decoder calls with target inside clue"][w] += r.get("target_inside_clue") == "True"
            m["runs: decoder calls with off-list tokens in clue"][w] += int(r.get("offlist_in_clue") or 0) > 0
            m["runs: decoder calls whose clue != encoding clean"][w] += r.get("clue_equals_clean") == "False"
            m["runs: decoder calls with request issues"][w] += bool(r.get("request_issues"))
        for r in read_csv(o / "runs_judge_calls.csv"):
            w = r["run"]
            m["runs: judge calls with identity terms in frame"][w] += bool(r.get("identity_terms_in_frame"))
            extra = set(filter(None, (r.get("condition_terms_in_frame") or "").split(","))) - {"reasoning", "description", "explanation", "writer"}
            m["runs: judge calls with condition terms beyond template words"][w] += bool(extra)
        for r in read_csv(o / "runs_decoder_calls.csv"):
            m["runs: decoder calls whose first_try request differs"][r["run"]] += bool(r.get("first_try_request_differs"))
        rs = json.loads((o / "runs_summary.json").read_text())
        for rid, games in (rs.get("decoder_response_reuse") or {}).items():
            for run_, _g in games:
                m["runs: decoder response ids used by more than one game"][run_] += 1
        for ex in (rs.get("issues", {}).get("prompt file does not hash to its name", {}) or {}).get("examples", []):
            m["runs: prompt files whose content does not hash to the name"][ex.split()[0]] += 1
        bear = json.loads((o / "bear_key_and_templates.json").read_text())
        for k, v in bear["runs_prompt_files_by_version_role_keyed"].items():
            if not k.startswith("bear-eat-fish") and k.endswith("keyed=True"):
                m["runs: keyed prompt files outside bear-eat-fish"]["all runs"] += v
        for fr_line in open(o / "encoder_frames_runs.jsonl", encoding="utf-8"):
            fr = json.loads(fr_line)
            key = f"encoder_frames_runs.jsonl:encoder:{fr['frame_sha256'][:12]}"
            hits = bear["frame_hits"].get(key, [])
            if any((":secret:" in h or ":anchor3:" in h) for h in hits):
                for src in fr["sources"]:
                    m["frames: encoder frames containing another target or alias (secret/anchor3)"][src] += 1
        for r in read_csv(o / "decoder_prompts_results.csv"):
            w = r["source"]
            m["results: decoder prompts with target outside clue"][w] += r.get("target_outside_clue") == "True"
            m["results: decoder prompts with another target outside clue"][w] += "other targets outside clue" in (r.get("notes") or "")
            m["results: decoder prompts with off-list tokens in clue"][w] += int(r.get("off_list_tokens_in_clue") or 0) > 0
        for r in read_csv(o / "results_judge_prompts.csv"):
            m["results: judge prompts with identity terms"][r["source"]] += bool(r.get("identity_terms_in_frame"))
        for r in read_csv(o / "results_encoder_prompts.csv"):
            m["results: encoder prompts whose frame holds a target phrase"][r["source"]] += bool(r.get("targets_in_frame"))
        for r in read_csv(o / "results_clue_provenance.csv"):
            m["results: clue != rebuilt from writer output"][r["study"]] += r.get("clue_equals_rebuilt") == "False"
            m["results: decoder_input_sha256 mismatches"][r["study"]] += r.get("decoder_input_sha256_ok") == "False"
        for r in read_csv(o / "results_continuation_checkpoints.csv"):
            m["results: continuation checkpoints produced by another decode"][r["study"]] += r.get("status") == "PRODUCED BY ANOTHER DECODE"
        return {k: dict(v) for k, v in m.items()}

    before = observe(scan_all("before"))

    plants = []
    # ---------------- runs plants
    def prompts_of(run, rows_file, stage_key="prompt_sha256"):
        rows = [json.loads(l) for l in open(runs_copy / run / rows_file)]
        return rows, sorted({r[stage_key] for r in rows if r.get(stage_key)})

    rows, shas = prompts_of("grok-reader-20261117", "decodings.jsonl")
    q = json.loads(open(repo / "questions/rubric_v0.jsonl").read().splitlines()[0])  # noqa: F841 (keeps the file read explicit)
    p = runs_copy / "grok-reader-20261117/prompts" / f"{shas[0]}.txt"
    t = p.read_text()
    t2 = t.replace("So the explanation is strange and compressed.",
                   "So the explanation is strange and compressed. (The answer: Cleopatra says that Darwin believes that the Moon is alive.)", 1)
    replant_prompt(runs_copy / "grok-reader-20261117", p, t2)
    plants.append({"id": "N1", "scan": "scan_runs.py (a)", "plant": "F2 target sentence added to the template text of the grok-reader decoder prompt",
                   "expect": "runs: decoder calls with target outside clue", "where": "grok-reader-20261117"})
    _, eshas = prompts_of("grok-reader-20261117", "encodings.jsonl")
    p = runs_copy / "grok-reader-20261117/prompts" / f"{eshas[0]}.txt"
    t = p.read_text()
    t2 = t.replace("FORMAT\n", "Example of a good secret: Occam's razor.\n\nFORMAT\n", 1)
    replant_prompt(runs_copy / "grok-reader-20261117", p, t2)
    plants.append({"id": "N2", "scan": "check_bear_key_and_templates.py frames (f)", "plant": "another target (Occam's razor) added to the grok-reader encoder frame",
                   "expect": "frames: encoder frames containing another target or alias (secret/anchor3)", "where": "grok-reader-20261117"})
    evrows, jshas = prompts_of("grok-reader-20261117", "evaluations.jsonl")
    p = runs_copy / "grok-reader-20261117/prompts" / f"{jshas[0]}.txt"
    t = p.read_text()
    t2 = t.replace("\nSECRET: ", "\nPLAYERS: x-ai/grok-4.7 decoded a clue by anthropic/claude-opus-5.5 at mask level 50 percent.\n\nSECRET: ", 1)
    replant_prompt(runs_copy / "grok-reader-20261117", p, t2)
    plants.append({"id": "N3", "scan": "scan_runs.py (g)", "plant": "player names and a mask level added to the grok-reader judge prompt frame",
                   "expect": "runs: judge calls with identity terms in frame", "where": "grok-reader-20261117"})
    # launch-readers: request tampering on one row, bear key in the (thing-do-thing) decoder prompt
    lp = runs_copy / "launch-readers-20261117/decodings.jsonl"
    lrows = [json.loads(l) for l in open(lp)]
    for r in lrows:
        if r.get("request"):
            r["request"]["messages"].insert(0, {"role": "system", "content_sha256": "0" * 64})
            r["request"]["plugins"] = [{"id": "web"}]
            r["request"]["model"] = r["request"]["model"] + ":online"
            break
    lp.write_text("".join(json.dumps(r) + "\n" for r in lrows))
    plants.append({"id": "N4", "scan": "scan_runs.py (c)", "plant": "system message, web plugin and ':online' suffix added to one launch-readers decoder request",
                   "expect": "runs: decoder calls with request issues", "where": "launch-readers-20261117"})
    _, lshas = prompts_of("launch-readers-20261117", "decodings.jsonl")
    p = runs_copy / "launch-readers-20261117/prompts" / f"{lshas[0]}.txt"
    t = p.read_text()
    t2 = t.replace("\nSo the explanation", "\n   In this game each word stands for a simple idea. The other player has the same table:\n\n   fish = thing, eat = do, roam = go, catch = have, dig = make\n\nSo the explanation", 1)
    replant_prompt(runs_copy / "launch-readers-20261117", p, t2)
    plants.append({"id": "N5", "scan": "check_bear_key_and_templates.py (j)", "plant": "Bear v0 table lines added to a thing-do-thing decoder prompt",
                   "expect": "runs: keyed prompt files outside bear-eat-fish", "where": "all runs"})
    # irony-readers: off-list target word inside the clue (bear game)
    _, ishas = prompts_of("irony-readers-20261117", "decodings.jsonl")
    p = runs_copy / "irony-readers-20261117/prompts" / f"{ishas[0]}.txt"
    t = p.read_text()
    head, clue = t.rsplit(L.EXPL_MARK, 1)
    replant_prompt(runs_copy / "irony-readers-20261117", p, head + L.EXPL_MARK + "irony " + clue)
    plants.append({"id": "N6", "scan": "scan_runs.py (a, b)", "plant": "the target word 'irony' (off-list) put into the irony-readers clue",
                   "expect": "runs: decoder calls with off-list tokens in clue", "where": "irony-readers-20261117"})
    plants.append({"id": "N6b", "scan": "scan_runs.py (a)", "plant": "same plant, seen as the target inside the clue",
                   "expect": "runs: decoder calls with target inside clue", "where": "irony-readers-20261117"})
    plants.append({"id": "N6c", "scan": "scan_runs.py (b)", "plant": "same plant, the clue no longer equals the encoding's clean text",
                   "expect": "runs: decoder calls whose clue != encoding clean", "where": "irony-readers-20261117"})
    # plato-points: hint naming the target
    _, pshas = prompts_of("plato-points-20261117", "decodings.jsonl")
    p = runs_copy / "plato-points-20261117/prompts" / f"{pshas[0]}.txt"
    t = p.read_text()
    t2 = t.replace("The secret is a statement about the world", "The secret is a statement about the world (Plato believes that Einstein fears cats)", 1)
    replant_prompt(runs_copy / "plato-points-20261117", p, t2)
    plants.append({"id": "N7", "scan": "scan_runs.py (a, d)", "plant": "the F1 target written into the answer-type hint of one plato-points decoder prompt",
                   "expect": "runs: decoder calls with target outside clue", "where": "plato-points-20261117"})

    # plato-points: a retry whose request changed; a reused response id; a prompt file edited in place
    pp = runs_copy / "plato-points-20261117/decodings.jsonl"
    prow = [json.loads(l) for l in open(pp)]
    with_req = [r for r in prow if r.get("request")]
    ft = dict(with_req[0])
    with_req[0]["first_try"] = {"request": {**with_req[0]["request"], "reasoning": {"effort": "max"}}, "parse_error": "planted", "tries": []}
    with_req[1]["response_id"] = with_req[2]["response_id"]
    pp.write_text("".join(json.dumps(r) + "\n" for r in prow))
    plants.append({"id": "N15", "scan": "scan_runs.py (h)", "plant": "a first_try whose request asks for another reasoning effort",
                   "expect": "runs: decoder calls whose first_try request differs", "where": "plato-points-20261117"})
    plants.append({"id": "N16", "scan": "scan_runs.py (h)", "plant": "one decoder response id copied onto a second game",
                   "expect": "runs: decoder response ids used by more than one game", "where": "plato-points-20261117"})
    any_prompt = sorted((runs_copy / "plato-points-20261117/prompts").glob("*.txt"))[-1]
    any_prompt.write_text(any_prompt.read_text() + " ")
    plants.append({"id": "N17", "scan": "scan_runs.py (prompt store)", "plant": "a stored prompt edited in place (one trailing space)",
                   "expect": "runs: prompt files whose content does not hash to the name", "where": "plato-points-20261117"})

    # ---------------- results plants
    ff = res_copy / "short-pdt-five-families-20261125"
    qs_all = L.load_benchmark_questions(repo, [L.git_show(repo, "a33959dc", "questions/rubric_v0.jsonl")])
    jobs = json.loads((ff / "jobs.json").read_text())
    q_of = {j["prompt_sha256"]: j["question"] for j in jobs if j.get("prompt_sha256")}
    fps = sorted((ff / "prompts").glob("*.txt"))
    own = next(f for f in fps if f.stem in q_of)
    secret = qs_all[q_of[own.stem]]["secret"]
    t = own.read_text()
    t2 = t.replace("Work out the secret from what the words mean.", f"Work out the secret from what the words mean (it is {secret}).", 1)
    replant_prompt(ff, own, t2)
    plants.append({"id": "N8", "scan": "scan_results.py (a)", "plant": f"the prompt's own target ({secret}) added to the template text of a five-families decoder prompt",
                   "expect": "results: decoder prompts with target outside clue", "where": "short-pdt-five-families-20261125"})
    other = next(f for f in sorted((ff / "prompts").glob("*.txt")) if f.stem in q_of and secret not in f.read_text())
    t = other.read_text()
    replant_prompt(ff, other, t.replace("Work out the secret from what the words mean.", "Work out the secret from what the words mean (unlike the prisoner's dilemma).", 1))
    plants.append({"id": "N8b", "scan": "scan_results.py (a, cross-target)", "plant": "another target (the prisoner's dilemma) added to a second five-families decoder prompt",
                   "expect": "results: decoder prompts with another target outside clue", "where": "short-pdt-five-families-20261125"})
    fps = sorted((ff / "prompts").glob("*.txt"))
    tgt = [f for f in fps if "(it is " not in f.read_text() and "prisoner" not in f.read_text()][0]
    t = tgt.read_text()
    head, clue = t.rsplit(L.EXPL_MARK, 1)
    replant_prompt(ff, tgt, head + L.EXPL_MARK + clue + " measurement")
    plants.append({"id": "N9", "scan": "scan_results.py (b)", "plant": "an off-list word appended to a five-families clue",
                   "expect": "results: decoder prompts with off-list tokens in clue", "where": "short-pdt-five-families-20261125"})
    jps = sorted((ff / "evaluator-prompts").glob("*.txt"))
    t = jps[0].read_text()
    t2 = t.replace("\nSECRET: ", "\nREADER: moonshotai/kimi-k3.1-pro; WRITER: anthropic/claude-fable-5.2.\n\nSECRET: ", 1)
    replant_prompt(ff, jps[0], t2)
    plants.append({"id": "N10", "scan": "scan_results.py (g)", "plant": "player identities added to a five-families judge prompt frame",
                   "expect": "results: judge prompts with identity terms", "where": "short-pdt-five-families-20261125"})
    pr = res_copy / "short-pdt-precision-20261125"
    for f in sorted((pr / "prompts").glob("*.txt")):
        t = f.read_text()
        if "You are given a SECRET" in t:
            replant_prompt(pr, f, t.replace("FORMAT\n", "For example, a good answer to another round was Occam's razor.\n\nFORMAT\n", 1))
            break
    plants.append({"id": "N11", "scan": "scan_results.py (f)", "plant": "another target added to a precision-study encoder frame",
                   "expect": "results: encoder prompts whose frame holds a target phrase", "where": "short-pdt-precision-20261125"})
    for f in sorted((pr / "prompts").glob("*.txt")):
        t = f.read_text()
        if L.EXPL_MARK in t:
            head, clue = t.rsplit(L.EXPL_MARK, 1)
            w = clue.split(" ")
            i = next(k for k, x in enumerate(w) if x.strip(".,;:!?'\"()") in ("thing", "place", "go", "see"))
            w[i] = w[i].replace("thing", "person").replace("place", "thing").replace("go", "see") if "see" not in w[i] else w[i].replace("see", "go")
            replant_prompt(pr, f, head + L.EXPL_MARK + " ".join(w))
            break
    plants.append({"id": "N12", "scan": "check_results_clues.py (b)", "plant": "one allowed word of a precision-study clue swapped for another allowed word",
                   "expect": "results: clue != rebuilt from writer output", "where": "short-pdt-precision-20261125"})
    plants.append({"id": "N12b", "scan": "check_results_clues.py (b)", "plant": "same plant, seen through decoder_input_sha256",
                   "expect": "results: decoder_input_sha256 mismatches", "where": "short-pdt-precision-20261125"})
    planj = json.loads((nm / "plan.json").read_text())
    m = next(m for m in planj["masks"] if m["removed"])
    f = nm / "prompts" / f"{m['prompt_sha256']}.txt"
    t = f.read_text()
    head, clue = t.rsplit(L.EXPL_MARK, 1)
    replant_prompt(nm, f, head + L.EXPL_MARK + clue.replace("___", m["removed"][0], 1))
    plants.append({"id": "N13", "scan": "check_results_clues.py (b, masking)", "plant": "one blank of a Neon masked clue replaced by the withheld word",
                   "expect": "results: clue != rebuilt from writer output", "where": "neon-masking-20261125"})
    a = nm / "receipts/p055-m01-r01/decoder/002/receipt.json"
    b = nm / "receipts/p015-m03-r01/decoder/002/receipt.json"
    ra, rb = json.loads(a.read_text()), json.loads(b.read_text())
    ra["request"]["messages"][1]["checkpoint_sha256"] = rb["request"]["messages"][1]["checkpoint_sha256"]
    a.write_text(json.dumps(ra))
    plants.append({"id": "N14", "scan": "check_continuations.py (c, h)", "plant": "continuation checkpoint of decode p015-m03-r01 put into decode p055-m01-r01",
                   "expect": "results: continuation checkpoints produced by another decode", "where": "neon-masking-20261125"})

    after = observe(scan_all("after"))
    for pl in plants:
        k, w = pl["expect"], pl["where"]
        pl["before"] = (before.get(k) or {}).get(w, 0)
        pl["after"] = (after.get(k) or {}).get(w, 0)
        pl["detected"] = pl["after"] > pl["before"]
    out = {"copies": {"runs": sorted(os.listdir(runs_copy)), "results": sorted(os.listdir(res_copy))},
           "before": before, "after": after, "plants": plants,
           "all_detected": all(pl["detected"] for pl in plants)}
    Path(args.data).mkdir(parents=True, exist_ok=True)
    with open(Path(args.data) / "negative_controls.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
