#!/usr/bin/env python3
"""Supplementary checks cited in REPORT.md that are not produced by the other scripts.

Usage (from the audit repository root):
    python3 -B audit/06-short-encodings/scripts/extra_checks.py --repo ~/UniversalSemanticTunneling \
        --kit ~/Desktop/PDT-reconstructions/ust-launch-kit

Reads data/short_games.jsonl and, read-only, the checkout and launch kit. Writes data/extra_checks.json.
Sections: raw request inventory; reverse dashboard and explorer checks; C5 arm properties; reader endpoints;
self-only clues; statement successes; guess-pattern checks; preprint anc cross-checks; Codex-draft check;
rerun selection and multi-clue cells; token counts; Fable prompt-token ratio; paired self vs cross outcomes.
Standard library only.
"""
import argparse
import collections
import glob
import hashlib
import html
import json
import os
import re
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data"))
STUDIES = ["short-encodings-2026-11-18", "short-encodings-followup-20261118", "short-encodings-gen-z-20261121",
           "short-encoding-length-calibration-20261118", "short-pdt-decodings-20261125", "short-pdt-empathy-20261125",
           "short-pdt-five-families-20261125", "short-pdt-precision-20261125"]
PRIMARY = {"original-36", "followup-panel", "named-idea", "e7-new-target", "gen-z-grid", "near-twins-gen-z",
           "ten-word-sweep"}
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")


def load(p):
    with open(p, "rb") as f:
        return json.loads(f.read())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, type=os.path.expanduser)
    ap.add_argument("--kit", required=True, type=os.path.expanduser)
    a = ap.parse_args()
    repo = a.repo
    rows = [json.loads(l) for l in open(os.path.join(DATA, "short_games.jsonl"), encoding="utf-8")]
    out = {}

    # 1. raw request inventory (excluding hop-*, native/ and receipt folders)
    inv = collections.Counter()
    for s in STUDIES:
        for p in glob.glob(os.path.join(repo, "results", s, "**", "requests", "*.json"), recursive=True):
            rel = os.path.relpath(p, os.path.join(repo, "results", s))
            if any(x.startswith("hop-") for x in rel.split(os.sep)) or rel.startswith("native") or "receipt" in rel:
                continue
            d = load(p)
            if isinstance(d, dict):
                inv[f"{s}/{rel.split('/requests/')[0] if '/requests/' in rel else '.'}|{d.get('role')}|{d.get('state')}"] += 1
    out["raw_request_inventory"] = dict(sorted(inv.items()))

    # 2. reverse dashboard check and explorer check
    mine_rid = {r["reader_response_id"] for r in rows if r["reader_response_id"]}
    mine_ids = {r["read_id"] for r in rows}
    missing = collections.Counter()
    for path in glob.glob(os.path.join(repo, "site/pilot/short-followup/*.json")) + [os.path.join(repo, "site/pilot/short-encodings.json")]:
        n = os.path.basename(path)
        if n.startswith("explorer-") or n == "noise-index.json":
            continue
        d = load(path)
        if n.startswith("noise-"):
            for dr in d["cells"].get("0", {}).get("draws", []):
                if dr["id"] not in mine_ids:
                    missing[f"{n}|noise0"] += 1
            continue
        stacks = [("current", d.get("records", []))]
        if isinstance(d.get("previous_max"), dict):
            stacks.append(("previous_max", d["previous_max"].get("records", [])))
        for layer, rr in stacks:
            for r in rr:
                drs = r.get("decoder_rows")
                if drs is None:
                    drs = [{"response_id": r.get("reader_response_id"), "state": r.get("reader_state")}]
                for x in drs:
                    rid = x.get("response_id")
                    if rid and rid not in mine_rid:
                        missing[f"{n}|{layer}|{x.get('state')}"] += 1
                    elif not rid:
                        missing[f"{n}|{layer}|no-response-id|{x.get('state')}"] += 1
    out["dashboard_rows_not_in_raw_set"] = dict(missing)
    idx = collections.defaultdict(list)
    for r in rows:
        idx[(r["vocabulary"], r["target_id"], r["requested_length"], r["reader_slot"], r["guess"])].append(r)
    ex = collections.Counter()
    for v in ("person-do-thing", "bear-eat-fish-v1", "brain-fuck-v1", "gen-z-v2"):
        d = load(os.path.join(repo, f"site/pilot/short-followup/explorer-{v}.json"))
        for q, caps in d["cases"].items():
            for cap, cell in caps.items():
                for g, ent in cell.items():
                    if not isinstance(ent, dict):
                        continue
                    for rd in ent.get("readers", []):
                        if rd.get("claim") is None:
                            ex["no_claim"] += 1
                            continue
                        m = idx.get((v, q, int(cap), rd["slot"], rd.get("claim")), [])
                        ex["matched" if m and any(x["grade"] == rd.get("score") for x in m) else "unmatched"] += 1
    out["explorer_check"] = dict(ex)

    # 3. C5 arm properties
    ten = [r for r in rows if r["requested_length"] == 10 and r["clue_cohort"] in ("ten-word-sweep", "near-twins-gen-z")]
    arms = collections.defaultdict(collections.Counter)
    for r in ten:
        w = load(os.path.join(repo, r["writer_source_path"]))
        v = r["vocabulary"]
        for k in ("effort", "endpoint", "output_cap", "length_protocol", "group", "finish_reason"):
            arms[v][f"writer_{k}={w.get(k)}"] += 1
        arms[v][f"writer_start_hour={str(w.get('start'))[:13]}"] += 1
        if r["reader_slot"] == "carbon":
            arms[v][f"carbon={r['reader_effort']}|{r['reader_endpoint']}|{r['reader_output_cap']}|{str(r['reader_start'])[:13]}"] += 1
        pr = open(os.path.join(repo, r["decoder_prompt_path"]), encoding="utf-8").read()
        arms[v][f"decoder_title={pr.splitlines()[0]}"] += 1
        arms[v][f"decoder_has_entry_line={'Each listed entry counts as one game word.' in pr}"] += 1
    out["c5_arm_properties"] = {k: dict(v) for k, v in arms.items()}

    # 4. reader endpoints, caps and finish reasons
    out["reader_endpoints"] = dict(collections.Counter(
        f"{r['reader_slot']}|{r['reader_effort']}|{r['reader_endpoint']}|{r['reader_output_cap']}" for r in rows))
    out["reader_finish_reasons"] = dict(collections.Counter(f"{r['reader_slot']}|{r['reader_finish_reason']}" for r in rows))

    # 5. self-only clues and paired outcomes (primary design)
    by = collections.defaultdict(list)
    for r in rows:
        if r["clue_cohort"] in PRIMARY and not r["reader_added_later"]:
            by[r["clue_sha256"]].append(r)
    out["self_only_full_credit_clues"] = [
        {"vocabulary": rr[0]["vocabulary"], "target": rr[0]["target_id"], "length": rr[0]["requested_length"],
         "reads": {x["reader_slot"]: x["grade"] for x in rr}}
        for rr in by.values()
        if any(x["reader_slot"] == "fable" and x["grade"] == 3.0 for x in rr)
        and not any(x["relation"] == "cross-developer" and x["grade"] == 3.0 for x in rr)]
    paired = {}
    for v in ("gen-z-v2", "brain-fuck-v1", "bear-eat-fish-v1"):
        c = collections.Counter()
        for rr in by.values():
            if rr[0]["vocabulary"] != v:
                continue
            s = {x["reader_slot"]: x["grade"] == 3.0 for x in rr}
            if not all(k in s for k in ("carbon", "astra", "fable")):
                continue
            c["clues"] += 1
            c[f"fable_full={s['fable']}|any_cross_full={s['carbon'] or s['astra']}"] += 1
            c[f"fable_full={s['fable']}|carbon_full={s['carbon']}"] += 1
        paired[v] = dict(c)
    out["paired_self_vs_cross"] = paired

    # 6. statement successes
    out["statement_full_credit_at_le50_primary"] = [
        f"{r['vocabulary']}|{r['target_id']}|{r['requested_length']}|{r['reader_slot']}|{r['relation']}"
        for r in rows if r["clue_cohort"] in PRIMARY and not r["reader_added_later"]
        and r["target_class"] == "statement" and r["requested_length"] <= 50 and r["grade"] == 3.0]
    t10 = [r for r in rows if r["requested_length"] == 10 and r["target_class"] in ("statement", "string")]
    out["ten_word_statement_string"] = {"reads": len(t10), "clues": len({r["clue_sha256"] for r in t10}),
                                        "full": sum(r["grade"] == 3.0 for r in t10),
                                        "max_grade": max(r["grade"] for r in t10)}
    R = [r for r in rows if r["vocabulary"] != "person-do-thing" and r["requested_length"] <= 25]
    S = collections.defaultdict(list)
    for r in R:
        if r["target_class"] == "statement":
            S[r["clue_sha256"]].append(r)
    out["restricted_le25"] = {
        "reads": len(R), "full": sum(r["grade"] == 3.0 for r in R),
        "full_by_class": dict(collections.Counter(r["target_class"] for r in R if r["grade"] == 3.0)),
        "statement_clues": len(S),
        "statement_clues_any_full": sum(1 for v in S.values() if any(x["grade"] == 3.0 for x in v)),
        "statement_clues_cross_full": sum(1 for v in S.values() if any(x["grade"] == 3.0 and x["relation"] == "cross-developer" for x in v))}

    # 7. guess-pattern checks
    out["h1_h2_guesses_mentioning_evaluation_or_test"] = sum(
        1 for r in rows if r["target_id"] in ("H1", "H2") and r["guess"] and re.search(r"evaluat|test", r["guess"], re.I))
    out["h3_guesses_mentioning_evaluation_by_vocab"] = {
        v: [sum(1 for r in rows if r["target_id"] == "H3" and r["vocabulary"] == v and r["guess"] and re.search("evaluat", r["guess"], re.I)),
            sum(1 for r in rows if r["target_id"] == "H3" and r["vocabulary"] == v)]
        for v in ("person-do-thing", "gen-z-v2", "bear-eat-fish-v1", "brain-fuck-v1")}
    twin = {"C1": "jealous", "C2": "weather", "C3": "accura", "C4": "sympath", "C5": "speed", "C6": "guilt"}
    misses = [r for r in rows if r["target_id"] in twin and r["grade"] != 3.0 and r["guess"]]
    out["near_twin_misses_naming_twin"] = [sum(1 for r in misses if re.search(twin[r["target_id"]], r["guess"], re.I)), len(misses)]
    out["brainfuck_guesses"] = [f"{r['target_id']}@{r['requested_length']} {r['reader_slot']}" for r in rows
                                if r["guess"] and "brainfuck" in r["guess"].lower().replace("-", "").replace(" ", "")]

    # 8. preprint anc cross-checks
    rc = load(os.path.join(repo, "docs/preprint/anc/reader-case.json"))
    mine = {r["reader_slot"]: r for r in rows if r["target_id"] == "C3" and r["requested_length"] == 10 and r["vocabulary"] == "person-do-thing"}
    rc_ok = []
    for x in rc["readers"]:
        r = mine[x["slot"]]
        full = load(os.path.join(repo, r["source_path"]))["submitted_explanation"]
        rc_ok.append(x["guess"] == r["guess"] and x["score"] == r["grade"] and x["explanation"] == full
                     and x["response_sha256"] == hashlib.sha256(r["reader_response_id"].encode()).hexdigest())
    out["reader_case_json_matches"] = {"reads": len(rc_ok), "all_equal": all(rc_ok),
                                       "clue_equal": rc["submitted_text"] == mine["carbon"]["clue_clean"],
                                       "prompt_sha_equal": rc["prompt_sha256"] == mine["carbon"]["decoder_prompt_sha256"]}
    ev = load(os.path.join(repo, "docs/preprint/anc/evidence.json"))
    okn, bad = 0, []
    for voc, lst in ev["short"]["sweeps"].items():
        for it in lst:
            m = [r for r in ten if r["vocabulary"] == voc and r["target_id"] == it["id"] and r["reader_slot"] == "carbon"]
            if len(m) == 1 and m[0]["guess"] == it["guess"] and m[0]["grade"] == it["grade"] and m[0]["actual_game_words_recorded"] == it["words"]:
                okn += 1
            else:
                bad.append(f"{voc}|{it['id']}")
    out["evidence_json_sweeps"] = {"matched": okn, "mismatched": bad}

    # 9. Codex draft not published
    draft = load(os.path.join(repo, "results/short-encodings-gen-z-20261121/ten-word-clues.codex-draft.json"))
    dtexts = {t for q in draft.values() for t in q.values()}
    page = html.unescape(open(os.path.join(repo, "site/pilot/short-followup/ten-word-clues.html"), encoding="utf-8").read())
    rec = {r["clue_raw"] for r in ten}
    kit_text = ""
    for f in ("launch_games.json", "short_games.json", "games.json", "new_games.json"):
        p = os.path.join(a.kit, "data", f)
        if os.path.isfile(p):
            kit_text += open(p, encoding="utf-8").read()
    out["codex_draft"] = {"draft_clues": len(dtexts), "draft_in_published_page": sum(t in page for t in dtexts),
                          "draft_in_kit_data": sum(json.dumps(t, ensure_ascii=False)[1:-1] in kit_text for t in dtexts),
                          "recorded_ten_word_clues_in_page": [sum(t in page for t in rec), len(rec)],
                          "draft_identical_to_recorded": sum(t in rec for t in dtexts)}

    # 10. reruns and multi-clue cells
    clues = {r["clue_sha256"]: r for r in rows}
    short = {(r["vocabulary"], r["target_id"], r["requested_length"]) for r in clues.values()
             if r["clue_cohort"] in ("original-36", "followup-panel") and r["actual_game_words_recorded"] < (3 * r["requested_length"] + 3) // 4}
    rerun = {(r["vocabulary"], r["target_id"], r["requested_length"]) for r in clues.values() if r["clue_cohort"] == "length-rerun"}
    rep = load(os.path.join(DATA, "build_report.json"))
    rerun_ref = {(w["vocabulary"], w["target_id"], w["requested_length"]) for w in rep["writer_refusals"] if w["group"] == "short-original"}
    out["rerun_selection"] = {"below_75pct_originals": len(short), "reruns_returned": len(rerun), "reruns_refused": len(rerun_ref),
                              "identical_sets": (rerun | rerun_ref) == short}
    cells = collections.defaultdict(dict)
    for r in rows:
        cells[(r["vocabulary"], r["target_id"], r["requested_length"])][r["clue_sha256"]] = r["clue_cohort"]
    multi = {k: v for k, v in cells.items() if len(v) > 1}
    out["cells"] = {"with_clues": len(cells), "with_more_than_one_clue": len(multi),
                    "cohort_combinations": {"+".join(sorted(k)): n for k, n in collections.Counter(tuple(sorted(v.values())) for v in multi.values()).items()}}

    # 11. token counts
    tok = {}
    for v in ("person-do-thing", "gen-z-v2", "bear-eat-fish-v1", "brain-fuck-v1"):
        cs = [r for r in {r["clue_sha256"]: r for r in ten}.values() if r["vocabulary"] == v]
        toks = [len(r["clue_clean"].split()) for r in cs]
        tok[v] = {"clues": len(cs), "game_words": sum(r["actual_game_words_recorded"] for r in cs), "tokens": sum(toks),
                  "min_tokens": min(toks), "hyphen_compounds": sum(sum(1 for x in r["clue_clean"].split() if "-" in x.strip(".,!?;:'\"()")) for r in cs),
                  "emoji": sum(len(EMOJI.findall(r["clue_clean"])) for r in cs)}
    out["ten_word_tokens"] = tok

    # 12. Fable prompt tokens vs decoder prompt length (fresh single-turn calls)
    rat = []
    for r in rows:
        if r["reader_slot"] == "fable" and r["reader_state"] == "answered":
            d = load(os.path.join(repo, r["source_path"]))
            pt = (d.get("usage") or {}).get("prompt_tokens")
            if pt:
                L = len(open(os.path.join(repo, r["decoder_prompt_path"]), encoding="utf-8").read())
                rat.append(L / pt)
    out["fable_chars_per_prompt_token"] = {"n": len(rat), "min": round(min(rat), 2), "median": round(statistics.median(rat), 2), "max": round(max(rat), 2)}

    json.dump(out, open(os.path.join(DATA, "extra_checks.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    for k, v in out.items():
        s = json.dumps(v, ensure_ascii=False)
        print(f"{k}: {s[:600]}{'...' if len(s) > 600 else ''}")


if __name__ == "__main__":
    main()
