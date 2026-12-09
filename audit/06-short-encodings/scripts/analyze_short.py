#!/usr/bin/env python3
"""Rates, grids and controls for the short-encoding studies, from data/short_games.jsonl alone.

Usage (from the audit repository root):
    python3 -B audit/06-short-encodings/scripts/analyze_short.py [--data audit/06-short-encodings/data]

Writes into the data directory:
    outcome_grid.csv        every target x vocabulary x requested length x reader x clue cohort, all grades
    vocab_rates.csv         full-credit rates by vocabulary x length x relation (primary design and all reads)
    marginals.json          marginal rates by vocabulary, length, reader, target class, relation
    design_inventory.csv    one row per design (clue cohort x vocabulary)
and prints a summary. Standard library only.
"""
import argparse
import collections
import csv
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data"))
PRIMARY = {"original-36", "followup-panel", "named-idea", "e7-new-target", "gen-z-grid", "near-twins-gen-z",
           "ten-word-sweep"}
VOC = ["person-do-thing", "gen-z-v2", "bear-eat-fish-v1", "brain-fuck-v1"]


def load(data):
    rows = [json.loads(l) for l in open(os.path.join(data, "short_games.jsonl"), encoding="utf-8")]
    rep = json.load(open(os.path.join(data, "build_report.json"), encoding="utf-8"))
    return rows, rep


def no_clue_slots(rep):
    """Reader slots that existed but had nothing to read because the writer refused."""
    out = []
    for w in rep["writer_refusals"]:
        sid = w["study"]
        coh = {"short-encodings-followup-20261118": "followup-panel"}.get(sid)
        if coh is None:
            if sid == "short-encodings-gen-z-20261121":
                coh = {"gen-z": "gen-z-grid", "new-target": "e7-new-target"}.get(w["group"], w["group"])
            else:
                coh = {"named-idea": "named-idea", "short-original": "length-rerun"}.get(w["group"], w["group"])
        for slot, model in (("carbon", "google/gemini-4-carbon"), ("astra", "openai/gpt-6.2-astra"),
                            ("fable", "anthropic/claude-fable-5.2")):
            out.append({"vocabulary": w["vocabulary"], "target_id": w["target_id"],
                        "requested_length": w["requested_length"], "reader_slot": slot, "reader_model": model,
                        "relation": "self" if slot == "fable" else "cross-developer", "clue_cohort": coh,
                        "reader_added_later": False, "target_class": tclass(w["target_id"]), "grade": None,
                        "grading_method": "no_clue", "reader_state": "no_clue_writer_refused"})
    return out


def tclass(q):
    return {"H": "string", "F": "statement", "D": "statement", "E": "statement", "A": "named-idea", "C": "near-twin"}[q[0]]


def tally(items):
    assigned = len(items)
    returned = sum(1 for r in items if r["reader_state"] in ("answered", "refused"))
    scored = sum(1 for r in items if r["grade"] is not None and r["grading_method"] in ("exact", "evaluator"))
    full = sum(1 for r in items if r["grade"] == 3.0)
    refusals = sum(1 for r in items if r["reader_state"] == "refused")
    no_clue = sum(1 for r in items if r["reader_state"] == "no_clue_writer_refused")
    mean = None
    g = [r["grade"] for r in items if r["grade"] is not None]
    if g:
        mean = round(sum(g) / len(g), 3)
    return {"assigned": assigned, "returned": returned, "scored": scored, "full": full, "reader_refusals": refusals,
            "no_clue_slots": no_clue, "full_per_assigned": round(full / assigned, 4) if assigned else None,
            "full_per_scored": round(full / scored, 4) if scored else None, "mean_grade_incl_refusal0": mean}


def lenbin(n):
    return "<=10" if n <= 10 else ("25-50" if n <= 50 else ("100-250" if n <= 250 else "500-1000"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=DATA)
    a = ap.parse_args()
    rows, rep = load(a.data)
    slots = no_clue_slots(rep)
    allrows = rows + slots
    prim = [r for r in allrows if r["clue_cohort"] in PRIMARY and not r["reader_added_later"]]

    # ---------------- outcome grid
    grid = collections.defaultdict(list)
    for r in allrows:
        grid[(r["target_id"], r["vocabulary"], r["requested_length"], r["reader_slot"], r["clue_cohort"],
              r["reader_added_later"])].append(r)
    with open(os.path.join(a.data, "outcome_grid.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["target_id", "target_class", "vocabulary", "requested_length", "reader", "relation", "clue_cohort",
                    "reader_added_later", "n_slots", "grades", "full_credit", "guesses"])
        for k in sorted(grid, key=lambda k: (k[0], VOC.index(k[1]), k[2], k[3], k[4], k[5])):
            items = grid[k]
            w.writerow([k[0], tclass(k[0]), k[1], k[2], k[3], items[0]["relation"], k[4], k[5], len(items),
                        "|".join("NA" if r["grade"] is None else f"{r['grade']:g}" for r in items),
                        sum(1 for r in items if r["grade"] == 3.0),
                        " || ".join((r.get("guess") or ("<writer refused>" if r["reader_state"] == "no_clue_writer_refused" else "<no guess>")).replace("\n", " ")[:120] for r in items)])

    # ---------------- vocabulary x length x relation
    out = []
    for scope, src in (("primary", prim), ("all", allrows)):
        keys = collections.defaultdict(list)
        for r in src:
            for L in (str(r["requested_length"]), lenbin(r["requested_length"]), "any"):
                keys[(r["vocabulary"], L, r["relation"])].append(r)
                keys[(r["vocabulary"], L, "any")].append(r)
        for (v, L, rel), items in keys.items():
            t = tally(items)
            out.append({"scope": scope, "vocabulary": v, "requested_length": L, "relation": rel, **t})
    order = {"5": 0, "10": 1, "25": 2, "50": 3, "100": 4, "250": 5, "500": 6, "1000": 7, "<=10": 8, "25-50": 9,
             "100-250": 10, "500-1000": 11, "any": 12}
    out.sort(key=lambda d: (d["scope"], VOC.index(d["vocabulary"]), order[d["requested_length"]], d["relation"]))
    with open(os.path.join(a.data, "vocab_rates.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)

    # ---------------- marginals
    marg = {}
    for scope, src in (("primary", prim), ("all", allrows)):
        m = {}
        for name, fn in (("vocabulary", lambda r: r["vocabulary"]), ("length", lambda r: str(r["requested_length"])),
                         ("length_bin", lambda r: lenbin(r["requested_length"])), ("reader", lambda r: r["reader_slot"]),
                         ("target_class", lambda r: r["target_class"]), ("relation", lambda r: r["relation"]),
                         ("vocabulary_x_relation", lambda r: r["vocabulary"] + " | " + r["relation"]),
                         ("vocabulary_x_reader", lambda r: r["vocabulary"] + " | " + r["reader_slot"]),
                         ("vocabulary_x_class", lambda r: r["vocabulary"] + " | " + r["target_class"]),
                         ("vocabulary_x_lengthbin_x_relation", lambda r: f"{r['vocabulary']} | {lenbin(r['requested_length'])} | {r['relation']}")):
            g = collections.defaultdict(list)
            for r in src:
                g[fn(r)].append(r)
            m[name] = {k: tally(v) for k, v in sorted(g.items())}
        marg[scope] = m
    json.dump(marg, open(os.path.join(a.data, "marginals.json"), "w"), indent=1)

    # ---------------- design inventory
    inv = collections.defaultdict(list)
    for r in allrows:
        inv[(r["clue_cohort"], r["vocabulary"])].append(r)
    with open(os.path.join(a.data, "design_inventory.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["clue_cohort", "vocabulary", "targets", "requested_lengths", "writer_efforts(clues)",
                    "writer_sources(clues)", "length_protocols", "clues", "writer_refusals", "readers(reads)",
                    "reads_per_clue", "reader_added_later_reads", "writer_dates", "reader_dates", "studies"])
        for k in sorted(inv):
            items = inv[k]
            real = [r for r in items if r["reader_state"] != "no_clue_writer_refused"]
            clues = {r["clue_sha256"]: r for r in real}
            nref = len({(r["target_id"], r["requested_length"]) for r in items if r["reader_state"] == "no_clue_writer_refused"})
            per = collections.Counter(collections.Counter(r["clue_sha256"] for r in real).values())
            wd = sorted(r["writer_start"][:10] for r in clues.values() if r.get("writer_start"))
            rd = sorted(r["reader_start"][:10] for r in real if r.get("reader_start"))
            w.writerow([k[0], k[1], " ".join(sorted({r["target_id"] for r in items})),
                        " ".join(str(x) for x in sorted({r["requested_length"] for r in items})),
                        dict(collections.Counter(r["writer_effort"] for r in clues.values())),
                        dict(collections.Counter(r["writer_source"] for r in clues.values())),
                        " ".join(sorted({r["length_protocol"] for r in clues.values()})),
                        len(clues), nref,
                        dict(collections.Counter(f"{r['reader_slot']}@{r['reader_effort']}" for r in real)),
                        dict(per), sum(1 for r in real if r["reader_added_later"]),
                        f"{wd[0]}..{wd[-1]}" if wd else "", f"{rd[0]}..{rd[-1]}" if rd else "",
                        " ".join(sorted({r["study"] for r in real}))])

    # ---------------- printed summary
    def pr(title, d):
        print("\n== " + title)
        for k, t in d.items():
            print(f"  {k:<55} full {t['full']:>4} / assigned {t['assigned']:>4} ({100*(t['full_per_assigned'] or 0):5.1f}%)"
                  f"  / scored {t['scored']:>4} ({100*(t['full_per_scored'] or 0):5.1f}%)  refusals {t['reader_refusals']}, no-clue {t['no_clue_slots']}")
    for scope in ("primary", "all"):
        print(f"\n############ scope = {scope}")
        for name in ("vocabulary", "length", "reader", "target_class", "relation", "vocabulary_x_relation",
                     "vocabulary_x_reader", "vocabulary_x_lengthbin_x_relation"):
            pr(f"{scope}: by {name}", marg[scope][name])


if __name__ == "__main__":
    main()
