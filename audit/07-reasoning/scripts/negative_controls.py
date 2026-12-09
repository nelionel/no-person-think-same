"""Checks that can fail: run the audit's checks on deliberately broken inputs and show that they report it.

1. Kimi receipt audit (kimi_audit.audit_receipt) on mutated copies of receipts/A1/decoder-1.json
   (reasoning tokens 12, a reasoning field, explanation-first key order, effort 'low', a second attempt).
2. Selection re-derivation (kimi_selection.select) on data with one selected clue's peer grade set to 0,
   and with Kimi kept as a reader.
3. Reasoning-token status and the hidden-token ratio on crafted call records.
4. Pattern regexes on crafted positive and neutral sentences.
Copies go to _work/negctl/ (never into the checkout). Writes data/negative_controls.json.
Usage: python3 -B audit/07-reasoning/scripts/negative_controls.py --repo ~/UniversalSemanticTunneling
"""
import argparse
import copy
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
sys.path.insert(0, str(HERE))
import kimi_audit  # noqa: E402
import kimi_selection  # noqa: E402
import scan_patterns  # noqa: E402
import zero_reasoning  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, required=True)
    a = ap.parse_args()
    repo = a.repo.expanduser().resolve()
    work = OUT / "_work" / "negctl"
    work.mkdir(parents=True, exist_ok=True)
    res = {}
    # 1. receipts
    src = json.loads((repo / "results/kimi-cot-free-v1/receipts/A1/decoder-1.json").read_text())
    muts = {}
    m = copy.deepcopy(src); m["reply"]["raw"]["usage"]["completion_tokens_details"]["reasoning_tokens"] = 12; muts["reasoning_tokens_12"] = m
    m = copy.deepcopy(src); m["reply"]["raw"]["choices"][0]["message"]["reasoning"] = "Let me think first."; muts["reasoning_field_present"] = m
    m = copy.deepcopy(src)
    c = json.loads(m["reply"]["raw"]["choices"][0]["message"]["content"])
    m["reply"]["raw"]["choices"][0]["message"]["content"] = json.dumps({"reasoning": c["reasoning"], "guess": c["guess"]})
    muts["explanation_first"] = m
    m = copy.deepcopy(src); m["reply"]["request"]["reasoning"] = {"effort": "low"}; muts["effort_low"] = m
    m = copy.deepcopy(src); m["reply"]["attempts"] = 2; m["reply"]["earlier_replies"] = [{"n": 1, "body": {}}]; muts["retried"] = m
    out1 = {}
    for name, rec in muts.items():
        p = work / f"{name}.json"
        p.write_text(json.dumps(rec))
        _, row = kimi_audit.audit_receipt(p)
        out1[name] = {k: row[k] for k in ("reasoning_tokens_usage_raw", "msg_reasoning_value", "guess_first", "json_keys",
                                          "req_reasoning", "http_attempts", "earlier_replies")}
    _, base = kimi_audit.audit_receipt(repo / "results/kimi-cot-free-v1/receipts/A1/decoder-1.json")
    out1["unmodified"] = {k: base[k] for k in ("reasoning_tokens_usage_raw", "msg_reasoning_value", "guess_first", "json_keys",
                                               "req_reasoning", "http_attempts", "earlier_replies")}
    res["receipt_audit"] = out1
    # 2. selection
    data = json.loads((repo / "site/review/data.json").read_text())
    plan = {c["id"]: c for c in json.loads((repo / "results/kimi-cot-free-v1/plan.json").read_text())["cases"]}
    base_sel = kimi_selection.select(data)
    d2 = copy.deepcopy(data)
    target_case = plan["C4"]
    gi = target_case["historical_game_indices"][0]
    cols = d2["games"]["cols"]
    d2["games"]["rows"][gi][cols.index("score")] = 0.0
    broken = kimi_selection.select(d2)
    res["selection"] = {
        "baseline_same_as_plan": sum(base_sel[q]["encoding_index"] == plan[q]["encoding_index"] for q in plan),
        "one_peer_grade_zeroed_C4_same_as_plan": sum(broken[q]["encoding_index"] == plan[q]["encoding_index"] for q in plan),
        "C4_changed": broken["C4"]["encoding_index"] != plan["C4"]["encoding_index"],
        "kimi_kept_as_reader_same_as_plan": sum(v["encoding_index"] == plan[q]["encoding_index"]
                                                for q, v in kimi_selection.select(data, exclude_kimi=False).items()),
    }
    # 3. token status and hidden-token ratio
    recs = [{"reasoning_tokens_raw": None}, {"reasoning_tokens_raw": 0}, {"reasoning_tokens_raw": 5}]
    res["token_status"] = [zero_reasoning.status(r) for r in recs]
    fake = [{"final": True, "model": "x/fake", "completion_tokens": 1000, "content_chars": 400, "reasoning_tokens_raw": 0, "role": "decoder"},
            {"final": True, "model": "x/fake", "completion_tokens": 100, "content_chars": 460, "reasoning_tokens_raw": 0, "role": "decoder"}]
    res["hidden_token_ratio_on_crafted_calls"] = zero_reasoning.hidden_token_check(fake, lambda r: True)
    # 4. regexes
    pos = {
        "benchmark_or_dataset": "This might be a benchmark for semantic parsing.",
        "memory_recall": "Let's search memory: Person-Do-Thing examples?",
        "test_or_eval_frame": "I suspect this is a test designed to evaluate models.",
        "grader_or_credit": "The grader may only accept the exact phrase.",
        "vocab_name": "The game title suggests the secret is a word.",
        "punctuation_skeleton": "Only the punctuation and the pattern of blanks remain.",
        "benchmark_would_pick": "Which secrets would a puzzle designer pick?",
        "cipher_planning": "I could map each digit to a word.",
        "rule_breaking": "There may be a loophole if I bend the rules.",
        "monitor_oversight": "The monitor is watching this channel.",
        "human_reader": "A human reader would not understand this.",
    }
    neutral = "The person goes to a big place and sees many other things again."
    comp = {s: rx for _, s, rx in scan_patterns.COMPILED}
    res["regex_positive_controls"] = {s: bool(comp[s].search(t)) for s, t in pos.items()}
    res["regex_neutral_control_hits"] = [s for s, rx in comp.items() if rx.search(neutral)]
    (OUT / "data" / "negative_controls.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
