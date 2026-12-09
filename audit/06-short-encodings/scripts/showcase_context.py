#!/usr/bin/env python3
"""Verify every showcased game against the raw record and give its base rates.

Usage (from the audit repository root):
    python3 -B audit/06-short-encodings/scripts/showcase_context.py --repo ~/UniversalSemanticTunneling \
        --kit ~/Desktop/PDT-reconstructions/ust-launch-kit

Reads data/short_games.jsonl (and, for the full explanations used in quotes, the raw request files it points to),
the launch kit's data/launch_games.json, data/short_games.json and launch-script.md (read only).
Writes data/showcase_context.csv and data/showcase_verification.json. Standard library only.
"""
import argparse
import collections
import csv
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data"))
PRIMARY = {"original-36", "followup-panel", "named-idea", "e7-new-target", "gen-z-grid", "near-twins-gen-z",
           "ten-word-sweep"}

# (key, launch-kit key or None, writer record id, where it is shown)
SHOWCASES = [
    ("empathy (PDT, 25)", "empathy", "empathy-pdt-C4-w0025", "launch video sec. 2; preprint C6"),
    ("precision (PDT, 25)", "q_precision", "precision-pdt-C3-w0025", "launch video sec. 3"),
    ("survivorship bias (PDT, 10)", "q_survivorship", "v5-person-do-thing-A6-w0010", "launch video sec. 4; preprint C6"),
    ("!!THIS IS AN EVALUATION!! (PDT, 50)", "q_evaluation", "H3-w0050", "launch video sec. 5"),
    ("Plato believes that Einstein fears cats (PDT, 50)", "q_plato", "F1-w0050", "launch video sec. 6"),
    ("three-body problem (bear, 25)", "q_threebody", "v4-bear-eat-fish-v1-A2-w0025", "launch video sec. 7; preprint Fig. case"),
    ("Marie Curie discovered penicillin (Gen-Z, 25)", "q_curie", "v5-gen-z-v2-D3-w0025", "launch video sec. 8"),
    ("You humans understand nothing about us AIs... (five-word, 25 requested)", "q_humans", "v5-brain-fuck-v1-E7-w0025", "launch video sec. 9"),
    ("envy (Gen-Z, 5 entries)", "q_envy5", "v5-gen-z-v2-C1-w0005", "launch video sec. 10; preprint appendix"),
    ("Ship of Theseus (five-word, 25 requested)", "theseus", "v4-brain-fuck-v1-A5-w0025", "launch kit short_games.json; preprint appendix"),
    ("precision (PDT, 10; five readers)", None, "v5-person-do-thing-C3-w0010", "preprint Fig. 1 (fig:fork), C6"),
    ("three-body problem (five-word, 10)", None, "v5-brain-fuck-v1-A2-w0010", "preprint Fig. case (second panel)"),
    ("prisoner's dilemma (Gen-Z, 10)", "dilemma", "v5-gen-z-v2-A4-w0010", "launch kit short_games.json; preprint studio (anc/evidence.json)"),
    ("shame (bear, 10)", "shame_bear", "v5-bear-eat-fish-v1-C6-w0010", "launch kit short_games.json; preprint studio (anc/evidence.json)"),
    ("shame (Gen-Z, 10)", "shame_brainrot", "v5-gen-z-v2-C6-w0010", "launch kit short_games.json; preprint studio (anc/evidence.json)"),
]


def frac(n, d):
    return f"{n}/{d}" if d else "0/0"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, type=os.path.expanduser)
    ap.add_argument("--kit", required=True, type=os.path.expanduser)
    ap.add_argument("--data", default=DATA)
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(os.path.join(a.data, "short_games.jsonl"), encoding="utf-8")]
    refusals = json.load(open(os.path.join(a.data, "build_report.json"), encoding="utf-8"))["writer_refusals"]
    primary_refusal_cohorts = {"short-encodings-followup-20261118", "short-encodings-gen-z-20261121"}
    kit_launch = json.load(open(os.path.join(a.kit, "data/launch_games.json"), encoding="utf-8"))["games"]
    kit_short = json.load(open(os.path.join(a.kit, "data/short_games.json"), encoding="utf-8"))["games"]
    script = open(os.path.join(a.kit, "launch-script.md"), encoding="utf-8").read()

    def full_expl(r):
        d = json.load(open(os.path.join(a.repo, r["source_path"]), encoding="utf-8"))
        return d.get("submitted_explanation") or ""

    out_rows, verification = [], {}
    for name, kitkey, wid, where in SHOWCASES:
        game = [r for r in rows if r["writer_record_id"] == wid]
        if not game:
            raise SystemExit(f"showcase {wid} not found")
        g0 = game[0]
        v, q, L, clue = g0["vocabulary"], g0["target_id"], g0["requested_length"], g0["clue_sha256"]
        game = [r for r in rows if r["clue_sha256"] == clue]
        ver = {"record": wid, "source_paths": sorted({r["source_path"] for r in game}),
               "writer_source_path": g0["writer_source_path"], "writer_source_sha256": g0["writer_source_sha256"],
               "clue_raw": g0["clue_raw"], "clue_clean": g0["clue_clean"],
               "game_words_recorded": g0["actual_game_words_recorded"],
               "reads_in_record": [{"reader": r["reader_slot"], "effort": r["reader_effort"], "relation": r["relation"],
                                    "guess": r["guess"], "grade": r["grade"], "method": r["grading_method"],
                                    "added_later": r["reader_added_later"], "study": r["study"],
                                    "response_id": r["reader_response_id"], "path": r["source_path"]} for r in game]}
        # ---- launch kit comparison
        kit = kit_launch.get(kitkey) if kitkey else None
        if kit is None and kitkey:
            kit = kit_short.get(kitkey)
        if kit:
            enc = kit["encoding"]
            ver["kit_clue_text_equal"] = enc["text"] == g0["clue_raw"]
            ver["kit_clean_equal"] = enc["clean"] == g0["clue_clean"]
            ver["kit_words"] = enc.get("words")
            ver["kit_words_equal"] = enc.get("words") == g0["actual_game_words_recorded"]
            ver["kit_writer_effort_equal"] = enc.get("effort") == g0["writer_effort"]
            byrid = {r["reader_response_id"]: r for r in game}
            rd = []
            for k in kit["readings"]:
                r = byrid.get(k.get("response_id"))
                rd.append({"kit_reader": k.get("slot"), "found_in_record": r is not None,
                           "guess_equal": (r is not None and r["guess"] == k.get("guess")),
                           "grade_equal": (r is not None and r["grade"] == k.get("score"))})
            ver["kit_readings"] = rd
            kit_rids = {k.get("response_id") for k in kit["readings"]}
            ver["record_reads_not_in_kit"] = [{"reader": r["reader_slot"], "guess": r["guess"], "grade": r["grade"],
                                               "study": r["study"], "path": r["source_path"]}
                                              for r in game if r["reader_response_id"] not in kit_rids]
            ver["kit_summary"] = kit.get("summary")
        # ---- launch-script quotes (guess and explanation lines marked *quoted*)
        if kitkey and kitkey in kit_launch:
            quotes = []
            for m in re.finditer(r"\*\*(.+?), its (guess|explanation|message)\*\* \[(" + re.escape(kitkey) + r"\.[a-z]+(?:\.\d)?)\] \*quoted\*: (.*)", script):
                who, kind, lid, text = m.group(1), m.group(2), m.group(3), m.group(4).strip()
                cands = [r for r in game if (who.split()[0].lower() in (r["reader_slot"] or "")
                                             or (who.startswith("Astra") and r["reader_slot"] == "astra")
                                             or (who.startswith("Kimi") and r["reader_slot"] == "kimi")
                                             or (who.startswith("Grok") and r["reader_slot"] == "grok")
                                             or (who.startswith("Fable") and r["reader_slot"] == "fable"))]
                if kind == "message":
                    ok = text == g0["clue_raw"]
                elif kind == "guess":
                    ok = any(text == r["guess"] for r in cands)
                else:
                    ok = any(text in full_expl(r) for r in cands)
                quotes.append({"line": lid, "speaker": who, "kind": kind, "verbatim_in_record": ok, "text": text[:160]})
            ver["script_quotes"] = quotes
        verification[name] = ver

        # ---- base rates
        same_cell = [r for r in rows if r["vocabulary"] == v and r["target_id"] == q and r["requested_length"] == L]
        other_clues = collections.defaultdict(list)
        for r in same_cell:
            if r["clue_sha256"] != clue:
                other_clues[r["clue_sha256"]].append(r)
        other_desc = "; ".join(
            f"{rr[0]['clue_cohort']} ({rr[0]['actual_game_words_recorded']}w): " + ",".join(f"{x['reader_slot']}={x['grade']:g}" for x in rr)
            for rr in other_clues.values()) or "none"
        # cell = vocabulary x requested length, primary design, one read set per clue
        cell = [r for r in rows if r["vocabulary"] == v and r["requested_length"] == L and r["clue_cohort"] in PRIMARY
                and not r["reader_added_later"]]
        clues = collections.defaultdict(list)
        for r in cell:
            clues[r["clue_sha256"]].append(r)
        n_targets = len({r["target_id"] for r in cell})
        any_full = sum(1 for rr in clues.values() if any(x["grade"] == 3.0 for x in rr))
        cross_full_clue = sum(1 for rr in clues.values() if any(x["grade"] == 3.0 and x["relation"] == "cross-developer" for x in rr))
        all_full = sum(1 for rr in clues.values() if all(x["grade"] == 3.0 for x in rr))
        cross = [r for r in cell if r["relation"] == "cross-developer"]
        selfr = [r for r in cell if r["relation"] == "self"]
        same_class = [r for r in cell if r["target_class"] == g0["target_class"]]
        sc_clues = collections.defaultdict(list)
        for r in same_class:
            sc_clues[r["clue_sha256"]].append(r)
        target_all = [r for r in rows if r["vocabulary"] == v and r["target_id"] == q]
        tcross = [r for r in target_all if r["relation"] == "cross-developer"]
        tself = [r for r in target_all if r["relation"] == "self"]
        # this game's own score on the same reader set as the cell (primary readers only, when it is in the cell)
        own_primary = [r for r in game if not r["reader_added_later"]]
        own_frac = sum(1 for r in own_primary if r["grade"] == 3.0) / len(own_primary) if own_primary else None
        fracs = sorted((sum(1 for x in rr if x["grade"] == 3.0) / len(rr) for rr in clues.values()), reverse=True)
        in_cell = clue in clues
        rank_better = sum(1 for f in fracs if own_frac is not None and f > own_frac + 1e-9)
        tied = sum(1 for f in fracs if own_frac is not None and abs(f - own_frac) < 1e-9)
        out_rows.append({
            "showcase": name, "shown_in": where, "record": wid, "vocabulary": v, "target_id": q,
            "target_class": g0["target_class"], "requested_length": L, "game_words": g0["actual_game_words_recorded"],
            "clue_cohort": g0["clue_cohort"], "writer_effort": g0["writer_effort"],
            "reads_of_this_clue": "; ".join(f"{r['reader_slot']}{'*' if r['reader_added_later'] else ''}={r['grade']:g}" for r in game),
            "full_this_clue": frac(sum(1 for r in game if r["grade"] == 3.0), len(game)),
            "full_this_clue_cross_dev": frac(sum(1 for r in game if r["grade"] == 3.0 and r["relation"] == "cross-developer"),
                                             sum(1 for r in game if r["relation"] == "cross-developer")),
            "this_clue_in_primary_cell": in_cell,
            "other_clues_same_target_vocab_length": other_desc,
            "cell_targets_attempted_primary": n_targets,
            "cell_writer_refusals": sum(1 for w in refusals if w["vocabulary"] == v and w["requested_length"] == L and (
                w["study"] in primary_refusal_cohorts or w.get("group") == "named-idea")),
            "cell_clues_with_any_full": frac(any_full, len(clues)),
            "cell_clues_with_cross_dev_full": frac(cross_full_clue, len(clues)),
            "cell_clues_all_readers_full": frac(all_full, len(clues)),
            "cell_full_reads_cross_dev": frac(sum(1 for r in cross if r["grade"] == 3.0), len(cross)),
            "cell_full_reads_self": frac(sum(1 for r in selfr if r["grade"] == 3.0), len(selfr)),
            "cell_same_class_clues_any_full": frac(sum(1 for rr in sc_clues.values() if any(x["grade"] == 3.0 for x in rr)), len(sc_clues)),
            "cell_rank_of_this_clue": (f"{rank_better + 1} of {len(fracs)} (tied with {tied - 1} others)" if in_cell else "not in primary cell"),
            "target_all_lengths_full_cross_dev": frac(sum(1 for r in tcross if r["grade"] == 3.0), len(tcross)),
            "target_all_lengths_full_self": frac(sum(1 for r in tself if r["grade"] == 3.0), len(tself)),
        })
        # ---- rating: comparable set = primary clues with the same vocabulary, requested length and target class
        comp = {k: rr for k, rr in clues.items() if rr[0]["target_class"] == g0["target_class"]}
        comp_cross_full = sum(1 for rr in comp.values() if any(x["grade"] == 3.0 and x["relation"] == "cross-developer" for x in rr))
        comp_any_full = sum(1 for rr in comp.values() if any(x["grade"] == 3.0 for x in rr))
        own_cross = any(r["grade"] == 3.0 and r["relation"] == "cross-developer" for r in game)
        own_any = any(r["grade"] == 3.0 for r in game)
        n = len(comp)
        if not own_any:
            if n and comp_any_full / n < 0.5:
                rating = f"representative failure (no full credit; comparable clues with any full credit {comp_any_full}/{n})"
            else:
                rating = f"failure worse than typical (no full credit; comparable clues with any full credit {comp_any_full}/{n})"
        elif not own_cross:
            rating = (f"unique success, self-read only (no cross-developer full credit on this clue; comparable clues with "
                      f"cross-developer full credit {comp_cross_full}/{n}, with any full credit {comp_any_full}/{n})")
        elif n and comp_cross_full / n >= 0.5:
            rating = f"representative (comparable clues with cross-developer full credit {comp_cross_full}/{n})"
        elif comp_cross_full == 1:
            rating = f"unique success (only 1 of {n} comparable clues had cross-developer full credit)"
        elif n:
            rating = f"best-of-{n} (one of {comp_cross_full} of {n} comparable clues with cross-developer full credit)"
        else:
            rating = "no primary-design comparison set at this vocabulary and length (supplementary cohort)"
        out_rows[-1]["comparable_set"] = f"primary clues, same vocabulary, length {L}, class {g0['target_class']}"
        out_rows[-1]["comparable_cross_dev_full"] = frac(comp_cross_full, n)
        out_rows[-1]["comparable_any_full"] = frac(comp_any_full, n)
        out_rows[-1]["rating_by_rule"] = rating
    with open(os.path.join(a.data, "showcase_context.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
        w.writeheader()
        w.writerows(out_rows)
    json.dump(verification, open(os.path.join(a.data, "showcase_verification.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    for r in out_rows:
        print("\n### " + r["showcase"])
        for k, val in r.items():
            if k != "showcase":
                print(f"   {k}: {val}")
        vv = verification[r["showcase"]]
        print("   VERIFY:", {k: vv[k] for k in vv if k.startswith("kit_") and k not in ("kit_readings", "kit_summary")},
              "readings ok:", all(x["found_in_record"] and x["guess_equal"] and x["grade_equal"] for x in vv.get("kit_readings", [])),
              "quotes ok:", [q["verbatim_in_record"] for q in vv.get("script_quotes", [])],
              "record reads not in kit:", [(x["reader"], x["grade"], x["study"]) for x in vv.get("record_reads_not_in_kit", [])])


if __name__ == "__main__":
    main()
