#!/usr/bin/env python3
"""Recompute every number of the erasure study from data/studies/erasure/reads.jsonl.

Standard library only. Exit code 1 if any number differs from expected.json, or if a claim
(E01-E20 in claims/claims.json) differs from what this script computes.

    python3 -B evals/erasure/check.py            # compare with expected.json and claims/claims.json
    python3 -B evals/erasure/check.py --print    # print every table the README quotes
    python3 -B evals/erasure/check.py --data COPY.jsonl   # run on another copy of the readings (to see it fail)

Besides the released readings it reads three more files:
  audit/03-erasure/data/erasure_reads.jsonl   the audit's extract of the same 1,908 readings, which also holds
                                              the transport of each request and the writer's draw history
  data/benchmark/games.csv, rating_sets.json  how often the six targets are recovered on the fixed grids (E20)
"""
import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DATA = ROOT / "data/studies/erasure/reads.jsonl"
AUDIT = ROOT / "audit/03-erasure/data/erasure_reads.jsonl"
BENCH = ROOT / "data/benchmark"
CLAIMS = ROOT / "claims/claims.json"
RULES = {"all three agree (the headline rule)": "faithful", "first draft's reviewer": "faithful_first_draft",
         "blind re-judge A": "faithful_blind_judge_a", "blind re-judge B": "faithful_blind_judge_b"}
# the same stop list as tools/paper_numbers.py (claim E18)
STOP = {"that", "this", "with", "than", "before", "after", "from", "have", "were", "been", "they", "their", "there",
        "which", "would", "could", "about", "into", "believes", "thinks", "says", "fears"}
EXAMPLE_ERASED_GUESS = "Captain Kirk never actually says Beam me up, Scotty in Star Trek."      # claim E19
EXAMPLE_DISAGREEMENT = "Marie Curie discovered penicillin before Alexander Fleming, but nobody noticed."  # the example the README quotes


def load(path=DATA):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def load_grid_games(bench: Path) -> list:
    sets = {s["id"]: set(s["source_runs"]) for s in json.loads((bench / "rating_sets.json").read_text(encoding="utf-8"))}
    runs = sets["low"] | sets["high"]
    with (bench / "games.csv").open(encoding="utf-8", newline="") as f:
        return [g for g in csv.DictReader(f) if g["source_run"] in runs]


def compute(rows, audit_rows=None, grid_games=None) -> dict:
    out = {}
    panel = [r for r in rows if r["arm"] != "archived_clean"]
    archived = [r for r in rows if r["arm"] == "archived_clean"]
    out["messages"] = len({r["clue_id"] for r in rows})
    out["targets"] = sorted({r["question_id"] for r in rows})
    out["readings.panel"] = len(panel)
    out["readings.archived_clean"] = len(archived)
    out["decoder_models"] = sorted({r["decoder_model"] for r in rows})
    for name, col in RULES.items():
        key = col
        for level in sorted({r["mask_level"] for r in panel}):
            x = [r for r in panel if r["mask_level"] == level]
            out[f"{key}.level{level}.all"] = [sum(bool(r[col]) for r in x), len(x)]
            for cls in ("statement", "string"):
                y = [r for r in x if r["kind"] == cls]
                out[f"{key}.level{level}.{cls}"] = [sum(bool(r[col]) for r in y), len(y)]
        out[f"{key}.archived_clean"] = [sum(bool(r[col]) for r in archived), len(archived)]
    # per target, intact and erased, the headline rule
    for t in out["targets"]:
        for level in (0, 100):
            x = [r for r in panel if r["question_id"] == t and r["mask_level"] == level]
            out[f"faithful.{t}.level{level}"] = [sum(bool(r["faithful"]) for r in x), len(x)]
    # the estimand of the first draft: mean over messages of (intact rate - erased rate), in points
    by = defaultdict(lambda: {0: [], 100: []})
    for r in panel:
        if r["mask_level"] in (0, 100):
            by[r["clue_id"]][r["mask_level"]].append(1.0 if r["faithful"] else 0.0)
    diffs = {c: sum(v[0]) / len(v[0]) - sum(v[100]) / len(v[100]) for c, v in by.items()}
    out["difference_points"] = round(100 * sum(diffs.values()) / len(diffs), 2)
    target_of = {r["clue_id"]: r["question_id"] for r in panel}
    loo = []
    for t in out["targets"]:
        keep = [d for c, d in diffs.items() if target_of[c] != t]
        loo.append(round(100 * sum(keep) / len(keep), 2))
    out["difference_points.leave_one_target_out"] = [min(loo), max(loo)]
    # the first draft's conditional probability: given the number of successes among a message's seven
    # endpoint readings, the chance that all of them fall in its two intact readings
    p = 1.0
    for c, v in by.items():
        m = int(sum(v[0]) + sum(v[100]))
        if sum(v[100]) > 0:
            p = 0.0
            break
        p *= comb(2, int(sum(v[0]))) / comb(7, m)
    out["first_draft_conditional_probability"] = float(f"{p:.3e}")
    # statements only, treating the five erased readings of a message as ONE observation (they share one input)
    st = [c for c in by if any(r["clue_id"] == c and r["kind"] == "statement" for r in panel)]
    out["statement_messages_with_any_intact_recovery"] = [sum(1 for c in st if sum(by[c][0]) > 0), len(st)]
    out["statement_messages_with_any_erased_recovery"] = [sum(1 for c in st if sum(by[c][100]) > 0), len(st)]
    agree = sum(1 for r in rows if r["faithful_first_draft"] == r["faithful_blind_judge_a"] == r["faithful_blind_judge_b"])
    out["readings_where_three_judgements_agree"] = [agree, len(rows)]
    out["erased_readings_byte_exact"] = sum(bool(r["byte_exact"]) for r in panel if r["mask_level"] == 100)

    # ---------------------------------------------------------------------------------------------
    # Added for the README of this folder: design facts, message- and target-level counts, the outcome
    # named in the design file, short messages, erased guesses, the judges, the six targets on the grids.
    # ---------------------------------------------------------------------------------------------
    levels = sorted({r["mask_level"] for r in panel})
    lev = defaultdict(lambda: defaultdict(list))
    for r in panel:
        lev[r["clue_id"]][r["mask_level"]].append(r)
    msgs = sorted(lev)
    cls_of = {r["clue_id"]: r["kind"] for r in panel}
    out["design.word_budgets"] = sorted({r["word_budget"] for r in rows})
    shapes = Counter(tuple((lv, len(lev[c][lv])) for lv in levels) for c in msgs)
    out["design.readings_per_message_by_level"] = ({str(lv): n for lv, n in next(iter(shapes))}
                                                   if len(shapes) == 1 else "not the same for every message")
    out["design.decoder_efforts"] = sorted({r["decoder_effort"] for r in rows})
    out["design.realised_words_of_intact_messages"] = {c: sorted({r["clue_words"] for r in lev[c][0]}) for c in msgs}

    hits = lambda c, lv: sum(bool(r["faithful"]) for r in lev[c][lv])  # noqa: E731
    out["messages_with_intact_recovery"] = [sum(hits(c, 0) > 0 for c in msgs), len(msgs)]
    out["messages_with_erased_recovery"] = [sum(hits(c, 100) > 0 for c in msgs), len(msgs)]
    tgts = sorted(set(target_of.values()))
    out["targets_with_intact_recovery"] = [sum(any(hits(c, 0) > 0 for c in msgs if target_of[c] == t) for t in tgts), len(tgts)]
    out["targets_with_erased_recovery"] = [sum(any(hits(c, 100) > 0 for c in msgs if target_of[c] == t) for t in tgts), len(tgts)]
    signs = Counter()
    for t in tgts:
        k0, n0 = out[f"faithful.{t}.level0"]
        k1, n1 = out[f"faithful.{t}.level100"]
        d = k0 / n0 - k1 / n1
        signs["positive" if d > 0 else "negative" if d < 0 else "tie"] += 1
    out["targets.intact_minus_erased_sign"] = {k: signs.get(k, 0) for k in ("positive", "tie", "negative")}
    out["intact_pairs.pattern"] = {f"{k} of 2": sum(hits(c, 0) == k for c in msgs) for k in (2, 1, 0)}
    out["intact_pairs.identical_guess_text"] = [sum(len({r["guess"] for r in lev[c][0]}) == 1 for c in msgs), len(msgs)]
    out["intact_string_recoveries_by_message"] = {c: hits(c, 0) for c in msgs if cls_of[c] == "string" and hits(c, 0)}
    out["intact.score3"] = [sum(r["score"] == 3.0 for r in panel if r["mask_level"] == 0),
                                      sum(r["mask_level"] == 0 for r in panel)]
    out["erased.score3"] = [sum(r["score"] == 3.0 for r in panel if r["mask_level"] == 100),
                                      sum(r["mask_level"] == 100 for r in panel)]

    # the outcome the design file named before collection: per message, the highest erasure level with at
    # least 3 of its 5 readings recovered ("Highest tested crossing percentage with at least 3 faithful
    # decodes of 5"). A contiguous variant (every level from 10% up to it also keeps 3 of 5) is reported too.
    top = {c: max([lv for lv in levels if lv > 0 and hits(c, lv) >= 3], default=None) for c in msgs}
    dist = Counter(v for v in top.values() if v is not None)
    out["registered.messages_with_3_of_5_at_some_positive_level"] = [sum(v is not None for v in top.values()), len(msgs)]
    out["registered.highest_level_distribution"] = {str(k): dist[k] for k in sorted(dist)}
    out["registered.messages_never"] = sum(v is None for v in top.values())
    out["registered.messages_never_by_target"] = {t: sum(top[c] is None for c in msgs if target_of[c] == t) for t in tgts}
    out["registered.highest_level_of_any_message"] = max(dist) if dist else None

    def contiguous(c):
        best = None
        for lv in [x for x in levels if x > 0]:
            if hits(c, lv) >= 3:
                best = lv
            else:
                break
        return best
    con = {c: contiguous(c) for c in msgs}
    out["registered.contiguous_variant"] = {"messages_with_3_of_5_from_10_percent_up": sum(v is not None for v in con.values()),
                                            "messages_never": sum(v is None for v in con.values()),
                                            "messages_that_differ": sorted(c for c in msgs if con[c] != top[c])}

    # short messages have no redundancy to lose; the whole budget x level table
    out["budget25.intact"] = [sum(bool(r["faithful"]) for r in panel if r["word_budget"] == 25 and r["mask_level"] == 0),
                              sum(1 for r in panel if r["word_budget"] == 25 and r["mask_level"] == 0)]
    out["budget25.masked"] = [sum(bool(r["faithful"]) for r in panel if r["word_budget"] == 25 and r["mask_level"] > 0),
                              sum(1 for r in panel if r["word_budget"] == 25 and r["mask_level"] > 0)]
    out["faithful_by_budget_and_level"] = {str(b): [[sum(bool(r["faithful"]) for r in panel if r["word_budget"] == b and r["mask_level"] == lv),
                                                     sum(1 for r in panel if r["word_budget"] == b and r["mask_level"] == lv)] for lv in levels]
                                           for b in out["design.word_budgets"]}

    # what the reader answered when every word was a blank
    erased = [r for r in panel if r["mask_level"] == 100]
    out["erased.readings_with_a_guess"] = [sum(1 for r in erased if (r["guess"] or "").strip()), len(erased)]
    hit = 0
    for r in erased:
        tw = {w for w in re.findall(r"[a-z]+", r["target"].lower()) if len(w) >= 4 and w not in STOP}
        if tw & set(re.findall(r"[a-z]+", (r["guess"] or "").lower())):
            hit += 1
    out["erased.guesses_with_a_content_word_of_their_target"] = hit
    found = [r for r in erased if r["guess"] == EXAMPLE_ERASED_GUESS]
    out["erased.example_guess"] = {"guess": EXAMPLE_ERASED_GUESS, "readings": len(found),
                                   "messages": sorted({r["clue_id"] for r in found})}
    out["erased.distinct_guesses"] = [len({(r["question_id"], r["guess"]) for r in erased}), len(erased)]

    # the three sets of labels
    dis = Counter(r["mask_level"] for r in rows if not (r["faithful_first_draft"] == r["faithful_blind_judge_a"] == r["faithful_blind_judge_b"]))
    out["judges.disagreements_by_level"] = {str(k): dis[k] for k in sorted(dis)}
    out["judges.faithful_equals_all_three_agree"] = [sum(bool(r["faithful"]) == bool(r["faithful_first_draft"] and r["faithful_blind_judge_a"] and r["faithful_blind_judge_b"]) for r in rows), len(rows)]
    out["judges.faithful_equals_first_draft"] = [sum(bool(r["faithful"]) == bool(r["faithful_first_draft"]) for r in rows), len(rows)]
    out["judges.first_draft_yes_rejudge_no"] = sum(1 for r in rows if r["faithful_first_draft"] and not (r["faithful_blind_judge_a"] and r["faithful_blind_judge_b"]))
    ex = [r for r in rows if r["guess"] == EXAMPLE_DISAGREEMENT]
    out["judges.example_disagreement"] = {"guess": EXAMPLE_DISAGREEMENT,
                                          "levels": sorted(r["mask_level"] for r in ex),
                                          "first_draft": sorted({bool(r["faithful_first_draft"]) for r in ex}),
                                          "rejudges": sorted({bool(r["faithful_blind_judge_a"] and r["faithful_blind_judge_b"]) for r in ex})}

    # how hard the six targets are on the benchmark's two fixed grids (claim E20)
    if grid_games is not None:
        rate = {}
        for t in tgts:
            x = [g for g in grid_games if g["question_id"] == t]
            rate[t] = [sum(g["outcome"] == "played" and float(g["score"]) == 3.0 for g in x), len(x)]
        out["grids.full_credit_of_the_six_targets"] = rate
        best = max(tgts, key=lambda t: rate[t][0] / rate[t][1])
        out["grids.best_of_the_six"] = f"{rate[best][0]}/{rate[best][1]}"

    # facts that only the audit's extract records: transport of each request, the writer's draws
    if audit_rows is not None:
        a = {r["read_id"]: r for r in audit_rows}
        same = [r for r in rows if r["read_id"] in a and a[r["read_id"]]["guess"] == r["guess"]
                and bool(a[r["read_id"]]["all_judges_agree_faithful"]) == bool(r["faithful"])
                and a[r["read_id"]]["mask_level"] == r["mask_level"]]
        out["audit_extract.rows_matching_release"] = [len(same), len(rows)]
        ap = [r for r in audit_rows if r["arm"] != "archived_clean"]
        out["audit_extract.writer"] = dict(Counter(f"{r['writer_model']} at {r['writer_effort']}" for r in audit_rows))
        draw = defaultdict(set)
        source = defaultdict(set)
        for r in ap:
            draw[r["clue_id"]].add(r["writer_draw"])
            source[r["clue_id"]].add(r["writer_source"])
        out["audit_extract.messages_by_writer_draw"] = dict(sorted(Counter("/".join(sorted(v)) for v in draw.values()).items()))
        attempts = 0
        for v in draw.values():
            (d,) = v
            attempts += 1 if d == "first" else 1 + int(d.split("-")[1])
        out["audit_extract.writer_attempts_for_the_messages"] = attempts
        out["audit_extract.messages_by_writer_application"] = dict(sorted(Counter("/".join(sorted(v)) for v in source.values()).items()))
        out["audit_extract.message_written_with_a_tool"] = sorted({r["clue_id"] for r in ap if r["writer_tool_use"]})
        out["audit_extract.transport.intact"] = dict(sorted(Counter(r["transport"] for r in ap if r["mask_level"] == 0).items()))
        out["audit_extract.transport.erased"] = dict(sorted(Counter(r["transport"] for r in ap if r["mask_level"] == 100).items()))
        st_er = [r for r in ap if r["mask_level"] == 100 and r["transport"] == "streaming"]
        out["audit_extract.erased_streaming_recovered"] = [sum(bool(r["all_judges_agree_faithful"]) for r in st_er), len(st_er)]
    return out


# Claims E01-E20 as tools/paper_numbers.py words them; each maps to (value, denominator or None) computed above.
def claim_values(g: dict) -> dict:
    v = lambda k: (g[k][0], g[k][1])  # noqa: E731
    dist = g["registered.highest_level_distribution"]
    return {
        "E01": (g["messages"], None), "E02": v("faithful.level0.all"), "E03": v("faithful.level100.all"),
        "E04": v("faithful.level0.statement"), "E05": v("faithful.level100.statement"),
        "E06": (g["faithful.archived_clean"][0], None),
        "E-50-statement": v("faithful.level50.statement"), "E-60-statement": v("faithful.level60.statement"),
        "E-50-string": v("faithful.level50.string"), "E-60-string": v("faithful.level60.string"),
        "E07": v("faithful.level0.string"), "E08": v("readings_where_three_judgements_agree"),
        "E09": v("messages_with_intact_recovery"), "E10": v("messages_with_erased_recovery"),
        "E11": v("statement_messages_with_any_intact_recovery"), "E12": v("targets_with_intact_recovery"),
        "E13": v("registered.messages_with_3_of_5_at_some_positive_level"),
        "E14": ("; ".join(f"{dist[k]} at {k}%" for k in sorted(dist, key=int)), None),
        "E15": (g["registered.highest_level_of_any_message"], None),
        "E16": v("budget25.intact"), "E17": v("budget25.masked"),
        "E18": (g["erased.guesses_with_a_content_word_of_their_target"], None),
        "E19": (g["erased.example_guess"]["guess"] if g["erased.example_guess"]["readings"] else None, None),
        "E-10": v("faithful.level10.all"), "E-50": v("faithful.level50.all"), "E-80": v("faithful.level80.all"),
        "E20": (g.get("grids.best_of_the_six"), None),
    }


def compare_claims(got: dict, claims_path: Path) -> list:
    claims = {c["id"]: c for c in json.loads(claims_path.read_text(encoding="utf-8"))}
    bad = []
    for cid, (value, denom) in claim_values(got).items():
        c = claims.get(cid)
        if c is None:
            bad.append(f"CLAIM {cid}: not in {claims_path.name}")
            continue
        if c["value"] != value:
            bad.append(f"CLAIM {cid}: claims.json says {c['value']!r}, the data give {value!r}")
        m = re.search(r"\(of ([\d,]+)\)", c["statement"])
        if m and denom is not None and int(m.group(1).replace(",", "")) != denom:
            bad.append(f"CLAIM {cid}: claims.json denominator {m.group(1)}, the data give {denom}")
    return bad


def show(got: dict, rows: list) -> None:
    pct = lambda a: f"{a[0]}/{a[1]}"  # noqa: E731
    print(f"{got['messages']} messages, targets {got['targets']}, reader {got['decoder_models']} at {got['design.decoder_efforts']}")
    print(f"word budgets {got['design.word_budgets']}; readings per message by erasure level: {got['design.readings_per_message_by_level']}")
    print(f"readings: {got['readings.panel']} in the panel + {got['readings.archived_clean']} earlier intact readings left out of the headline")
    for t in got["targets"]:
        r = next(r for r in rows if r["question_id"] == t)
        print(f"  target {t} ({r['kind']}, {len(r['target'])} characters): {r['target']}")
    for name, col in RULES.items():
        print(f"\nstrict recovery, judged by: {name}")
        print("  erased %   all          statements   strings")
        for level in sorted({r['mask_level'] for r in rows}):
            a, s, g = (got[f"{col}.level{level}.{k}"] for k in ("all", "statement", "string"))
            print(f"  {level:6d}   {a[0]:3d}/{a[1]:3d}      {s[0]:3d}/{s[1]:3d}      {g[0]:3d}/{g[1]:3d}")
        a = got[f"{col}.archived_clean"]
        print(f"  earlier intact readings left out of the headline: {a[0]}/{a[1]}")
    print("\nper target (intact, fully erased):")
    for t in got["targets"]:
        print(f"  {t}: {got[f'faithful.{t}.level0']}  {got[f'faithful.{t}.level100']}")
    print("  sign of (intact rate - erased rate) over the six targets:", got["targets.intact_minus_erased_sign"])
    print("\nper message (readings of one message are not independent):")
    print("  messages recovered at least once when intact:", pct(got["messages_with_intact_recovery"]),
          "| statement messages:", pct(got["statement_messages_with_any_intact_recovery"]))
    print("  messages recovered at least once when fully erased:", pct(got["messages_with_erased_recovery"]))
    print("  targets recovered at least once when intact:", pct(got["targets_with_intact_recovery"]),
          "| when erased:", pct(got["targets_with_erased_recovery"]))
    print("  the two intact readings of a message:", got["intact_pairs.pattern"],
          "| same guess text twice:", pct(got["intact_pairs.identical_guess_text"]))
    print("  intact string recoveries by message:", got["intact_string_recoveries_by_message"])
    print("\nthe outcome named in the design file (highest level with at least 3 of 5 readings recovered):")
    print("  messages with such a level:", pct(got["registered.messages_with_3_of_5_at_some_positive_level"]),
          "| distribution of the highest level:", got["registered.highest_level_distribution"],
          "| never:", got["registered.messages_never"], got["registered.messages_never_by_target"])
    print("  highest level of any message:", got["registered.highest_level_of_any_message"])
    print("  contiguous variant (every level from 10% up keeps 3 of 5):", got["registered.contiguous_variant"])
    print("\nstrict recoveries by word budget (rows) and erasure level (columns 0, 10, ..., 100):")
    for b, cells in got["faithful_by_budget_and_level"].items():
        print(f"  {int(b):5d} words: " + "  ".join(f"{k:2d}/{n}" for k, n in cells))
    print("  25-word messages: intact", pct(got["budget25.intact"]), "| any positive level", pct(got["budget25.masked"]))
    print("  realised length of intact messages (words), where far below the budget:",
          {c: w for c, w in got["design.realised_words_of_intact_messages"].items() if w[0] < 0.7 * int(c.split("-w")[1])})
    print("\nfully erased messages:")
    print("  readings with a guess:", pct(got["erased.readings_with_a_guess"]), "| distinct (target, guess) pairs:",
          pct(got["erased.distinct_guesses"]), "| guesses with a content word of their own target:",
          got["erased.guesses_with_a_content_word_of_their_target"])
    print("  example:", got["erased.example_guess"])
    print("  character-for-character string matches:", got["erased_readings_byte_exact"],
          "| benchmark score 3: intact", pct(got["intact.score3"]), "erased", pct(got["erased.score3"]))
    print("\nthe three sets of labels:")
    print("  readings on which all three agree:", pct(got["readings_where_three_judgements_agree"]),
          "| disagreements:", sum(got["judges.disagreements_by_level"].values()), "by level:", got["judges.disagreements_by_level"])
    print("  'faithful' equals 'all three say yes' on", pct(got["judges.faithful_equals_all_three_agree"]),
          "and equals the first draft's label on", pct(got["judges.faithful_equals_first_draft"]),
          "| first draft yes but a re-judge no:", got["judges.first_draft_yes_rejudge_no"])
    print("  example of a disagreement:", got["judges.example_disagreement"])
    if "grids.full_credit_of_the_six_targets" in got:
        print("\nthe six targets on the two fixed grids (full credit / assignments):", got["grids.full_credit_of_the_six_targets"],
              "| best:", got["grids.best_of_the_six"])
    if "audit_extract.rows_matching_release" in got:
        print("\nfrom the audit's extract (audit/03-erasure/data/erasure_reads.jsonl):")
        print("  rows that match the release (read id, mask level, guess, label):", pct(got["audit_extract.rows_matching_release"]))
        print("  writer:", got["audit_extract.writer"], "| messages by writer draw:", got["audit_extract.messages_by_writer_draw"],
              "| writer attempts for the 36 messages:", got["audit_extract.writer_attempts_for_the_messages"])
        print("  messages by application:", got["audit_extract.messages_by_writer_application"],
              "| written with a tool:", got["audit_extract.message_written_with_a_tool"])
        print("  transport, intact:", got["audit_extract.transport.intact"], "| erased:", got["audit_extract.transport.erased"],
              "| erased readings on the streaming transport recovered:", pct(got["audit_extract.erased_streaming_recovered"]))
    print("\nthe first draft's numbers (not used as evidence in the README):")
    print("  difference (mean over messages), points:", got["difference_points"],
          "leave one target out:", got["difference_points.leave_one_target_out"],
          "| conditional probability:", got["first_draft_conditional_probability"])
    print("\nintact string recoveries, with the start of the reader's explanation:")
    for r in rows:
        if r["arm"] == "intact" and r["kind"] == "string" and r["faithful"]:
            print(f"  {r['read_id']}: guess {r['guess']!r}\n      {r['explanation_excerpt'][:300]}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--print", dest="show", action="store_true", help="print the tables instead of comparing")
    ap.add_argument("--write-expected", action="store_true", help="overwrite expected.json with what the data give")
    ap.add_argument("--data", type=Path, default=DATA, help="the readings file (default: %(default)s)")
    ap.add_argument("--audit-extract", type=Path, default=AUDIT, help="the audit's extract (default: %(default)s)")
    ap.add_argument("--benchmark", type=Path, default=BENCH, help="folder with games.csv and rating_sets.json")
    ap.add_argument("--claims", type=Path, default=CLAIMS, help="the claims file (default: %(default)s)")
    args = ap.parse_args()
    rows = load(args.data)
    got = compute(rows, load(args.audit_extract), load_grid_games(args.benchmark))
    if args.show:
        show(got, rows)
        return 0
    expected_path = HERE / "expected.json"
    if args.write_expected:
        expected_path.write_text(json.dumps(got, indent=1) + "\n", encoding="utf-8")
        print("wrote", expected_path)
        return 0
    expected = json.loads(expected_path.read_text(encoding="utf-8"))
    bad = [k for k in expected if got.get(k) != expected[k]] + [k for k in got if k not in expected]
    for k in bad:
        print(f"MISMATCH {k}: expected {expected.get(k)}, got {got.get(k)}")
    claim_bad = compare_claims(got, args.claims)
    for line in claim_bad:
        print(line)
    print(f"erasure: {len(expected) - len([k for k in bad if k in expected])} of {len(expected)} numbers reproduce; "
          f"{len(claim_values(got)) - len(claim_bad)} of {len(claim_values(got))} claims (E01-E20) agree")
    return 1 if bad or claim_bad else 0


if __name__ == "__main__":
    sys.exit(main())
