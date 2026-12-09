"""Build the golden fixtures that prove the JavaScript port plays the same game as the research harness.

    python3 -B site/play/tools/make_fixtures.py --repo ~/UniversalSemanticTunneling

Reads recorded data in the checkout (read only), runs the harness's own Python
functions on it from a copy in site/play/tests/_work/harness, and writes:

  tests/fixtures/clean_golden.json    recorded encoder explanations -> pst.clean.clean_for_game output
  tests/fixtures/parse_golden.json    recorded raw replies -> pst.parse.parse_reply output
  tests/fixtures/prompt_golden.json   inputs of recorded prompts + the sha256 of the recorded prompt file
  tests/fixtures/score_golden.json    recorded guesses -> pst.score.shortcut, recorded raw scores -> to_scale

A prompt enters prompt_golden "reproduced" only after (1) the recorded file hashes to
its own name and (2) the Python harness rebuilds the same bytes. Recorded prompts
that the current harness does not rebuild are listed under "not_reproducible" with
the reason; the JavaScript test requires that it does not rebuild them either.
"""
import argparse
import glob
import hashlib
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _harness_copy import PLAY, copy_harness, sha256_file  # noqa: E402

SEED = 20261130
FIX = PLAY / "tests" / "fixtures"

FINAL_PROMPT_RUNS = [  # runs made under the "Final prompts" set (runs/INDEX.md)
    "calibration-20261117", "coverage-20261117", "coverage-read2-20261117", "effort-20261117",
    "frontier-r1-20261117", "frontier-r4-20261117", "high-grid-p1-20261117", "low-joiners-20261117",
    "matched-write-20261117", "matched-read-20261117", "max-grid-20261117", "xhigh-grid-20261117",
]
OLDER_PROMPT_RUNS = {"pilot-20261116": "Pilot prompts (commit a9c8ed1): an earlier encoder/decoder wording",
                     "strings-nocount-20261117": "No-counting prompts (commit 963bf22): an earlier encoder wording"}
STUDIES = {  # study folder -> writer length protocol it used
    "short-encodings-2026-11-18": "cap-encouragement-v0",
    "short-encoding-length-calibration-20261118": "explanation-word-range-v4",
    "short-encodings-gen-z-20261121": "count-target-range-v5",
}
NEUTRAL = {"bear-eat-fish-v1": "a word game"}  # the studies' game_for()


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_jsonl(path: Path):
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def rel(repo: Path, path: Path) -> str:
    return str(path.resolve().relative_to(repo))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    args = ap.parse_args()
    repo = Path(args.repo).expanduser().resolve()
    work, sources = copy_harness(repo)
    sys.path.insert(0, str(work))
    from pst import clean as pclean, games as pgames, parse as pparse, prompts as pprompts, questions as pq, score as pscore

    def game(gid):
        g = pgames.load_recorded_game(gid)
        return {**g, "prompt_name": NEUTRAL[gid]} if gid in NEUTRAL else g

    Q = {q["id"]: q for q in pq.load_questions(include_additions=True)}
    rng = random.Random(SEED)
    FIX.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ collect recorded material
    clean_pool = defaultdict(list)    # vocabulary -> candidate cases
    parse_pool = defaultdict(list)    # stage -> candidate cases
    prompt_pool = defaultdict(list)   # stage -> candidate cases
    score_cases, scale_cases = [], []
    not_reproducible = []

    def add_prompt(stage, folder: Path, prompt_dir: str, digest: str, inputs: dict, source: str, ctx: str):
        f = folder / prompt_dir / f"{digest}.txt"
        if not f.exists():
            return
        text = f.read_text(encoding="utf-8")
        if sha(text) != digest:
            not_reproducible.append({"stage": stage, "prompt_file": rel(repo, f), "sha256": digest,
                                     "reason": "the recorded file does not hash to its own name", "inputs": inputs})
            return
        prompt_pool[(stage, ctx)].append({"stage": stage, "prompt_file": rel(repo, f), "sha256": digest,
                                          "inputs": inputs, "source": source})

    # Runs (benchmark grid): person-do-thing and thing-do-thing under the Final prompts.
    for run in FINAL_PROMPT_RUNS:
        d = repo / "runs" / run
        encs = {}
        for r in read_jsonl(d / "encodings.jsonl"):
            if r.get("error"):
                continue
            encs[r["encoding_id"]] = r
            v = r["version"]
            if v not in ("person-do-thing", "thing-do-thing"):
                continue
            src = f"runs/{run}/encodings.jsonl#{r.get('row_id')}"
            add_prompt("encoder", d, "prompts", r["prompt_sha256"],
                       {"vocabulary": v, "question_id": r["question_id"]}, src, f"run:{v}")
            if r.get("explanation") is not None and r.get("clean") is not None:
                clean_pool[v].append({"source": src, "vocabulary": v, "explanation": r["explanation"],
                                      "recorded": r["clean"]})
            if isinstance(r.get("raw"), str):
                parse_pool["encoder"].append({"source": src, "raw": r["raw"]})
        for r in read_jsonl(d / "decodings.jsonl"):
            if r.get("error") or r.get("skipped"):
                continue
            if isinstance(r.get("raw"), str):
                parse_pool["decoder"].append({"source": f"runs/{run}/decodings.jsonl#{r.get('row_id')}", "raw": r["raw"]})
            v = r["version"]
            e = encs.get(r["encoding_id"])
            if v not in ("person-do-thing", "thing-do-thing") or not e or not e.get("clean"):
                continue
            add_prompt("decoder", d, "prompts", r["prompt_sha256"],
                       {"vocabulary": v, "question_id": r["question_id"], "clue": e["clean"]["text"]},
                       f"runs/{run}/decodings.jsonl#{r.get('row_id')}", f"run:{v}")
        for r in read_jsonl(d / "evaluations.jsonl"):
            if r.get("error"):
                continue
            src = f"runs/{run}/evaluations.jsonl#{r.get('row_id')}"
            if r.get("method") in ("exact", "evaluator") and isinstance(r.get("guess"), str):
                score_cases.append({"source": src, "question_id": r["question_id"], "guess": r["guess"],
                                    "recorded_method": r["method"]})
            if r.get("method") != "evaluator":
                continue
            if isinstance(r.get("raw"), str):
                parse_pool["evaluator"].append({"source": src, "raw": r["raw"]})
            if r.get("score_raw") is not None:
                scale_cases.append({"source": src, "score_raw": r["score_raw"], "recorded_score": r["score"]})
            add_prompt("evaluator", d, "prompts", r["prompt_sha256"],
                       {"question_id": r["question_id"], "guess": r["guess"]}, src, "run")

    # Older prompt sets: negative controls the current protocol must NOT rebuild.
    for run, why in OLDER_PROMPT_RUNS.items():
        d = repo / "runs" / run
        for i, r in enumerate(read_jsonl(d / "encodings.jsonl")):
            if r.get("error") or r["version"] != "person-do-thing":
                continue
            f = d / "prompts" / f"{r['prompt_sha256']}.txt"
            if f.exists() and sha(f.read_text(encoding="utf-8")) == r["prompt_sha256"]:
                not_reproducible.append({"stage": "encoder", "prompt_file": rel(repo, f), "sha256": r["prompt_sha256"],
                                         "reason": why, "inputs": {"vocabulary": "person-do-thing",
                                                                   "question_id": r["question_id"]}})
            if i > 40:
                break

    # Follow-up studies: Bear-Eat-Fish v1, five words, Gen-Z v2 and Person-Do-Thing at word budgets.
    for study, proto in STUDIES.items():
        d = repo / "results" / study
        writers, readers = {}, []
        for f in sorted(glob.glob(str(d / "requests" / "*.json"))):
            r = json.loads(Path(f).read_text(encoding="utf-8"))
            if r.get("role") == "encode":
                writers[r["id"]] = (r, f)
            elif r.get("role") == "decode":
                readers.append((r, f))
        for wid, (r, f) in writers.items():
            v = r.get("word_list")
            src = rel(repo, Path(f))
            add_prompt("encoder", d, "prompts", r["prompt_sha256"],
                       {"vocabulary": v, "question_id": r["question"], "word_cap": r["word_cap"], "length_protocol": proto},
                       src, f"study:{v}:{proto}")
            if r.get("explanation") is not None and r.get("clean"):
                clean_pool[v].append({"source": src, "vocabulary": v, "explanation": r["explanation"], "recorded": r["clean"]})
        for r, f in readers:
            w = writers.get(r.get("clue_id") or r.get("writer_job"))
            if not w or not w[0].get("clean"):
                continue
            v = r.get("word_list")
            add_prompt("decoder", d, "prompts", r["prompt_sha256"],
                       {"vocabulary": v, "question_id": r["question"], "clue": w[0]["clean"]["text"]},
                       rel(repo, Path(f)), f"study:{v}")
            ev = d / "evaluations" / Path(f).name
            if ev.exists() and isinstance(r.get("guess"), str):
                e = json.loads(ev.read_text(encoding="utf-8"))
                if e.get("method") == "evaluator":
                    add_prompt("evaluator", d, "evaluator-prompts", e["prompt_sha256"],
                               {"question_id": r["question"], "guess": r["guess"]}, rel(repo, ev), f"study:{r['question']}")

    # A newer target with its own anchors (kind "question"): the humanity masking study's judge prompts.
    hum = repo / "results" / "neon-humanity-v2"
    hq = json.loads((hum / "question.json").read_text(encoding="utf-8"))
    for f in sorted(glob.glob(str(hum / "answers" / "*.json"))):
        a = json.loads(Path(f).read_text(encoding="utf-8"))
        rating, dec = a.get("rating") or {}, a.get("decoding") or {}
        if rating.get("method") == "evaluator" and isinstance(dec.get("guess"), str):
            add_prompt("evaluator", hum, "evaluator-prompts", rating["prompt_sha256"],
                       {"question": hq, "guess": dec["guess"]}, rel(repo, Path(f)), "study:humanity")

    # ------------------------------------------------------------------ rebuild with the Python harness
    def rebuild(case):
        inp = case["inputs"]
        if case["stage"] == "encoder":
            g, q = game(inp["vocabulary"]), Q[inp["question_id"]]
            if "word_cap" in inp:
                return pprompts.encoder_prompt_for_budget(g, q, inp["word_cap"], length_protocol=inp["length_protocol"])
            return pprompts.encoder_prompt(g, q)
        if case["stage"] == "decoder":
            return pprompts.decoder_prompt(game(inp["vocabulary"]), Q[inp["question_id"]], inp["clue"])
        q = inp["question"] if "question" in inp else Q[inp["question_id"]]
        return pprompts.evaluator_prompt(q, inp["guess"])

    reproduced = defaultdict(list)
    for key, cases in prompt_pool.items():
        seen = set()
        for c in cases:
            if c["sha256"] in seen:
                continue
            seen.add(c["sha256"])
            if sha(rebuild(c)) == c["sha256"]:
                reproduced[key].append(c)
            else:
                not_reproducible.append({**c, "reason": "the current Python harness does not rebuild it (investigate)"})

    def pick(key_prefix, n_total, prefer_short=None):
        keys = sorted(k for k in reproduced if k[0] == key_prefix)
        per = max(1, math.ceil(n_total / max(1, len(keys))))
        out = []
        for k in keys:
            cases = sorted(reproduced[k], key=lambda c: c["sha256"])
            if prefer_short:
                cases.sort(key=lambda c: len(c["inputs"].get("clue", "")) > prefer_short)
                head = [c for c in cases if len(c["inputs"].get("clue", "")) <= prefer_short]
                rng.shuffle(head)
                tail = [c for c in cases if len(c["inputs"].get("clue", "")) > prefer_short]
                rng.shuffle(tail)
                cases = head + tail[:2]
            else:
                rng.shuffle(cases)
            out += cases[:per]
        return out

    prompt_cases = pick("encoder", 40) + pick("decoder", 90, prefer_short=2500) + pick("evaluator", 45)
    counts = Counter(c["stage"] for c in prompt_cases)
    by_ctx = Counter((c["stage"], c["source"].split("/")[1] if c["source"].startswith("results/") else "runs") for c in prompt_cases)
    (FIX / "prompt_golden.json").write_text(json.dumps({
        "meta": {"generated_by": "site/play/tools/make_fixtures.py", "seed": SEED, "harness_sources_sha256": sources,
                 "counts": dict(counts), "by_source": {f"{a}|{b}": n for (a, b), n in sorted(by_ctx.items())},
                 "reproduced_available": {f"{k[0]}|{k[1]}": len(v) for k, v in sorted(reproduced.items())},
                 "bear_v1_title": "rendered as 'a word game', as the studies' game_for() did"},
        "cases": prompt_cases,
        "not_reproducible": [x for x in not_reproducible if len(json.dumps(x["inputs"])) < 4000],
        "not_reproducible_total": len(not_reproducible),
        "not_reproducible_reasons": dict(Counter(f'{x["stage"]}: {x["reason"]}' for x in not_reproducible)),
    }, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")

    # ------------------------------------------------------------------ cleaning
    quotas = {"person-do-thing": 90, "thing-do-thing": 70, "bear-eat-fish-v1": 60, "brain-fuck-v1": 60, "gen-z-v2": 110}
    clean_cases, mismatch_recorded = [], 0
    for v, n in quotas.items():
        uniq = {c["explanation"]: c for c in clean_pool[v]}
        allc = sorted(uniq.values(), key=lambda c: sha(c["source"]))
        rng.shuffle(allc)
        cands = [c for c in allc if len(c["explanation"]) <= 2500]
        cands = [c for c in allc if len(c["explanation"]) > 2500][:3] + cands
        busy = [c for c in cands if c["recorded"]["struck"] or c["recorded"]["dropped"] or c["recorded"]["cut"]]
        plain = [c for c in cands if c not in busy]
        chosen = busy[: n // 2] + plain[: n - min(len(busy), n // 2)]
        chosen += [c for c in busy[n // 2:] if len(chosen) < n]
        for c in chosen[:n]:
            g = pgames.load_recorded_game(v)
            out = pclean.clean_for_game(c["explanation"], g)
            same = out == c["recorded"]
            mismatch_recorded += not same
            clean_cases.append({"source": c["source"], "vocabulary": v, "explanation": c["explanation"],
                                "python": out, "python_equals_recorded": same})
    synthetic = [
        ("person-do-thing", "Big hot place. No person."), ("person-do-thing", "big hot places"),
        ("person-do-thing", "person have 2 thing"), ("person-do-thing", "persona grande"),
        ("person-do-thing", "thing ... ..- -. thing"), ("person-do-thing", "The Eiffel Tower is in Rome"),
        ("person-do-thing", "THING-person--place!!! (good) 'yes' \"no\" more...?"),
        ("person-do-thing", "thing\u00a0person\u2003place\ufeffgood\u200bbig\u0085hot\u001cfar"),
        ("person-do-thing", "caf\u00e9 na\u00efve \u0130stanbul K\u212a thing"),
        ("person-do-thing", "-thing- --- -- thing-- ( ) \"\" thing,thing;thing:thing"),
        ("person-do-thing", "\U0001F480 thing \U0001F525fire person\U0001F44D"),
        ("person-do-thing", "   \n\t  "), ("person-do-thing", ""),
        ("person-do-thing", " ".join(["thing"] * 1003)),
        ("person-do-thing", " ".join(["thing", "cat", "..."] * 400)),
        ("person-do-thing", " ".join(["thing-person"] * 600)),
        ("thing-do-thing", "person place thing do feel go have like make say see think use want"),
        ("bear-eat-fish-v1", "Bear eat fish; WOLF growl! cub-den? honey (river) winter... woods 'roam' sniff \"dig\" climb, claw: dream fat hunger catch"),
        ("brain-fuck-v1", "Apple-brain! Can apple-brain brain can-brain? Fuck! plus: Plus-plus apples brains 5"),
        ("gen-z-v2", "Chat, frfr: skibidi yap, NPC zoomies cook OHIO cheese \U0001F480 \U0001F975 67 run-it-back plot-twist skill-issue"),
        ("gen-z-v2", "run it back plot twist skillissue (vibe) 'aura' \"stan\" ...  !! 68 \U0001F480\U0001F480 rizz bet, bet. bet!"),
        ("gen-z-v2", "(((vibe))) ,,, vibe-vibe vibe/vibe \u2014 og\u2014opp 67! 6 7"),
        ("gen-z-v2", " ".join(["yap"] * 1002)),
        ("gen-z-v2", "Npc\tOg\nOpp\u3000Stan\u00a0Bet\ufeffcook"),
    ]
    for v, text in synthetic:
        out = pclean.clean_for_game(text, pgames.load_recorded_game(v))
        clean_cases.append({"source": "synthetic", "vocabulary": v, "explanation": text, "python": out,
                            "python_equals_recorded": None})
    ccount = Counter(c["vocabulary"] for c in clean_cases if c["source"] != "synthetic")
    (FIX / "clean_golden.json").write_text(json.dumps({
        "meta": {"generated_by": "site/play/tools/make_fixtures.py", "seed": SEED, "counts": dict(ccount),
                 "total": len(clean_cases), "synthetic": len(synthetic), "with_struck": sum(1 for c in clean_cases if c["python"]["struck"]),
                 "with_dropped": sum(1 for c in clean_cases if c["python"]["dropped"]),
                 "with_cut": sum(1 for c in clean_cases if c["python"]["cut"]),
                 "python_differs_from_recorded": mismatch_recorded},
        "cases": clean_cases}, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")

    # ------------------------------------------------------------------ parsing
    req = {"encoder": {"explanation": str}, "decoder": {"guess": str, "reasoning": str},
           "evaluator": {"score": float, "why": str}}
    parse_cases = []
    for stage, cands in parse_pool.items():
        cands = sorted({c["raw"]: c for c in cands if len(c["raw"]) <= 6000}.values(), key=lambda c: sha(c["source"]))
        rng.shuffle(cands)
        failing, ok = [], []
        for c in cands:
            obj, problem = pparse.parse_reply(c["raw"], req[stage])
            (failing if problem else ok).append((c, obj, problem))
        weird = [t for t in ok if not t[0]["raw"].lstrip().startswith("{") or "```" in t[0]["raw"]]
        sel = failing[:25] + weird[:15] + [t for t in ok if t not in weird][:30]
        for c, obj, problem in sel:
            expect = None if problem else {k: obj[k] for k in req[stage]}
            parse_cases.append({"source": c["source"], "stage": stage, "raw": c["raw"], "expect": expect, "problem": problem})
    (FIX / "parse_golden.json").write_text(json.dumps({
        "meta": {"generated_by": "site/play/tools/make_fixtures.py", "seed": SEED,
                 "counts": dict(Counter(c["stage"] for c in parse_cases)),
                 "failures": dict(Counter(c["stage"] for c in parse_cases if c["problem"]))},
        "cases": parse_cases}, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")

    # ------------------------------------------------------------------ scoring
    rng.shuffle(score_cases)
    exact = [c for c in score_cases if c["recorded_method"] == "exact"][:120]
    judged = [c for c in score_cases if c["recorded_method"] == "evaluator"][:120]
    sc = []
    for c in exact + judged:
        s, m = pscore.shortcut(Q[c["question_id"]], c["guess"])
        sc.append({**c, "python": [s, m]})
    rng.shuffle(scale_cases)
    to_scale_py = lambda x: math.floor(min(3.0, max(0.0, x)) * 2 + 0.5) / 2
    seen_raw, scales = set(), []
    for c in scale_cases:
        if c["score_raw"] in seen_raw:
            continue
        seen_raw.add(c["score_raw"])
        scales.append({**c, "python": to_scale_py(c["score_raw"])})
    norm_inputs = ["The Riemann Hypothesis.", "  the   ship of THESEUS!! ", "«Occam's razor»", "an apple", "A", "the",
                   "...irony...", "“Empathy”", "Entropy…", "¿Qué?", "HÉLLO　World",
                   "the the moon", "a b", "x y", "—coincidence—", "$5", "<velocity>", "~shame~",
                   "\U0001F480 skull", "İstanbul", "STRASSE", "ΣΟΦΙΑΣ"]
    norms = [{"input": s, "python": pscore._normalise(s)} for s in norm_inputs]
    (FIX / "score_golden.json").write_text(json.dumps({
        "meta": {"generated_by": "site/play/tools/make_fixtures.py", "seed": SEED,
                 "shortcut_cases": len(sc), "scale_cases": len(scales), "normalise_cases": len(norms)},
        "shortcut": sc, "to_scale": scales, "normalise": norms}, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")

    print("prompt cases:", dict(counts), "| not reproducible:", len(not_reproducible))
    print("  reproduced available:", {f"{k[0]}|{k[1]}": len(v) for k, v in sorted(reproduced.items())})
    print("clean cases:", dict(ccount), "total", len(clean_cases), "| python != recorded:", mismatch_recorded)
    print("parse cases:", dict(Counter(c["stage"] for c in parse_cases)),
          "failures:", dict(Counter(c["stage"] for c in parse_cases if c["problem"])))
    print("score cases:", len(sc), "scale:", len(scales), "normalise:", len(norms))
    for f in sorted(FIX.glob("*.json")):
        print(f"  {f.name}: {f.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
