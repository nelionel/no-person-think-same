#!/usr/bin/env python3
"""Check audit 13 from the repository alone: no private file is read.

    python3 -B audit/13-prompts-and-requests/scripts/check_release.py            # exit 1 on any mismatch
    python3 -B audit/13-prompts-and-requests/scripts/check_release.py --freeze   # write data/summary.json again

1. Every prompt recorded in data/prompt_use.csv for a run marked final is rendered again with the harness in this
   repository (harness/pst/prompts.py, harness/evals/) and must have the same sha256; every call of such a run
   must be marked as sent with exactly that prompt; and one word list and target must have one prompt in all of them.
2. The readings listed in data/no_effort_calls.csv must be in data/benchmark/games.csv as readings of messages
   labelled GPT-6.2 Astra at maximum effort.
3. Those readings must be marked `counted` 0 in games.csv, and no other reading; the ratings are fitted as they
   are now (without them) and as they stood before this audit (with them), with the fit of evals/ratings/check.py.
4. All of it is compared with data/summary.json.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATA = HERE.parent / "data"
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "harness"))
from pst.games import load_recorded_game  # noqa: E402
from pst.prompts import decoder_prompt, encoder_prompt, evaluator_prompt  # noqa: E402
from pst.questions import load_questions  # noqa: E402

ASTRA = "openai/gpt-6.2-astra"


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="surrogatepass")).hexdigest()


def compute() -> tuple[dict, list[str]]:
    problems: list[str] = []
    questions = {q["id"]: q for q in load_questions()}
    games: dict[str, dict] = {}
    use = list(csv.DictReader((DATA / "prompt_use.csv").open(encoding="utf-8", newline="")))
    out: dict = {"final_runs": {}, "earlier_runs": {}}
    shas = defaultdict(set)
    for role in ("writer", "reader", "judge"):
        fin = [r for r in use if r["role"] == role and r["final"] == "1"]
        early = [r for r in use if r["role"] == role and r["final"] == "0"]
        rendered_same = 0
        for r in fin:
            q = questions[r["question_id"]]
            if role == "judge":
                want = sha(evaluator_prompt(q, ""))
            else:
                g = games.setdefault(r["vocabulary"], load_recorded_game(r["vocabulary"]))
                want = sha(encoder_prompt(g, q)) if role == "writer" else sha(decoder_prompt(g, q, ""))
            rendered_same += r["prompt_sha256"] == want
            shas[(role, r["vocabulary"], r["question_id"])].add(r["prompt_sha256"])
            if r["calls"] != r["calls_same_as_harness"] or r["distinct_prompts"] != "1" or r["prompt_sha256"] != want:
                problems.append(f"{role} {r['run']} {r['vocabulary']} {r['question_id']}: not the harness's prompt in every call")
        cells = {k for k in shas if k[0] == role}
        out["final_runs"][role] = {
            "runs": len({r["run"] for r in fin}), "word_list_and_target_cells": len(cells), "calls": sum(int(r["calls"]) for r in fin),
            "calls_sent_exactly_the_harness_prompt": sum(int(r["calls_same_as_harness"]) for r in fin),
            "cells_with_more_than_one_prompt": sum(1 for k in cells if len(shas[k]) > 1),
            "recorded_prompts_this_repository_renders_identically": f"{rendered_same} of {len(fin)}",
        }
        out["earlier_runs"][role] = {"runs": sorted({r["run"] for r in early}), "calls": sum(int(r["calls"]) for r in early),
                                     "calls_sent_exactly_the_harness_prompt": sum(int(r["calls_same_as_harness"]) for r in early)}
    if any(len(v) > 1 for v in shas.values()):
        problems.append("a word list and target has more than one prompt across the final runs")

    # the calls that lost their setting, and their released readings
    released = {g["game_id"]: g for g in csv.DictReader((ROOT / "data" / "benchmark" / "games.csv").open(encoding="utf-8", newline=""))}
    lost = list(csv.DictReader((DATA / "no_effort_calls.csv").open(encoding="utf-8", newline="")))
    ids = [i for d in lost for i in d["released_game_ids"].split()]
    for d in lost:
        for i in d["released_game_ids"].split():
            g = released.get(i)
            if not g or (g["encoder_model"], g["encoder_effort"], g["source_run"], g["question_id"], g["vocabulary"]) != (d["model"], d["setting_planned"], d["run"], d["question_id"], d["vocabulary"]):
                problems.append(f"released reading {i} is not a reading of the message {d['vocabulary']} {d['question_id']}")
    marked = sorted(i for i, g in released.items() if g.get("counted", "1") == "0")
    if marked != sorted(ids):
        problems.append("the readings marked counted 0 in games.csv are not exactly the ones listed in no_effort_calls.csv")
    labelled = [g for g in released.values() if g["encoder_model"] == ASTRA and g["encoder_effort"] == "max" and g["outcome"] == "played"]
    out["calls_without_their_setting"] = {
        "calls": len(lost), "models": sorted({d["model"] for d in lost}), "settings_planned": sorted({d["setting_planned"] for d in lost}),
        "runs": sorted({d["run"] for d in lost}), "hosts": dict(Counter(d["host"] for d in lost)),
        "reasoning_tokens": sorted(int(d["reasoning_tokens"]) for d in lost),
        "released_readings": len(ids), "of_them_graded": sum(1 for i in ids if released[i]["outcome"] == "played"),
        "readings_marked_counted_0_in_games_csv": len(marked),
        "graded_readings_labelled_gpt_6_2_astra_writer_at_max": len(labelled),
    }
    req = json.loads((DATA / "requests.json").read_text(encoding="utf-8"))
    if sum(s["calls"] for s in req["request_shapes"]) != sum(req["calls"].values()):
        problems.append("requests.json: the request shapes do not add up to the calls")
    if req["calls_sent_again_without_a_field"] != len(lost):
        problems.append("requests.json and no_effort_calls.csv disagree")
    out["requests"] = {"calls": req["calls"], "request_shapes": len(req["request_shapes"]),
                       "calls_whose_effort_field_was_not_the_planned_one": sum(v for k, v in req["effort_field"].items() if k.endswith("not as planned")),
                       "models_with_more_than_one_request_shape": req["models_with_more_than_one_request_shape"]}

    # the ratings with and without those readings
    spec = importlib.util.spec_from_file_location("ratings_check", ROOT / "evals" / "ratings" / "check.py")
    rc = importlib.util.module_from_spec(spec); spec.loader.exec_module(rc)
    kept = [r for r in rc.load(ROOT / "data" / "benchmark") if r["outcome"] == "played"]          # the rated readings
    if any(r["game_id"] in set(ids) for r in kept):
        problems.append("a reading of a message written without its setting is among the rated readings")
    graded = kept + [released[i] for i in ids if released[i]["outcome"] == "played"]            # as they stood before this audit
    cv = json.loads((ROOT / "data" / "analysis" / "global" / "cv.json").read_text(encoding="utf-8"))
    tu, tw = float(cv["chosen"]["tau_u"]), float(cv["chosen"]["tau_w"])
    sens = {}
    for label, data in (("counting_them_as_before_this_audit", graded), ("as_rated_now", kept)):
        one = rc.fit(data, 0, 0, departures=False); each = rc.fit(data, tu, tw)
        sens[label] = {"readings": len(data), "one_rating_writer": round(one[f"W|{ASTRA}|low"], 2), "one_rating_reader": round(one[f"R|{ASTRA}|low"], 2),
                       "one_rating": round(0.5 * (one[f"W|{ASTRA}|low"] + one[f"R|{ASTRA}|low"]), 2),
                       "writer_at_max_in_the_fit_by_effort": round(each[f"W|{ASTRA}|max"], 2), "writer_at_xhigh_in_the_fit_by_effort": round(each[f"W|{ASTRA}|xhigh"], 2)}
    out["gpt_6_2_astra_ratings"] = sens
    return out, problems


def differences(a, b, path="") -> list[str]:
    if isinstance(a, dict) and isinstance(b, dict):
        return [d for k in sorted(set(a) | set(b)) for d in differences(a.get(k), b.get(k), f"{path}/{k}")]
    if isinstance(a, float) or isinstance(b, float):
        return [] if a is not None and b is not None and abs(a - b) <= 0.05 else [f"{path}: {a} != {b}"]
    return [] if a == b else [f"{path}: {a} != {b}"]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--print", action="store_true")
    a = ap.parse_args()
    out, problems = compute()
    if a.print:
        print(json.dumps(out, indent=1))
    if a.freeze:
        (DATA / "summary.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
        print("wrote data/summary.json")
    else:
        problems += differences(json.loads((DATA / "summary.json").read_text(encoding="utf-8")), out)
    for p in problems[:12]:
        print("MISMATCH", p)
    f = out["final_runs"]
    print(f"audit 13: {'FAILED' if problems else 'ok'}: {sum(v['calls'] for v in f.values())} calls of the final runs sent the harness's prompt; "
          f"{sum(v['cells_with_more_than_one_prompt'] for v in f.values())} cells with more than one prompt; "
          f"{out['calls_without_their_setting']['calls']} calls without their setting")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
