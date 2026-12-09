#!/usr/bin/env python3
"""Recompute the exact-string results (H1, H2, H3) from the released benchmark files, and the counts by the
mechanism audit 02 assigned to every success.

Standard library only. Exit code 1 if any number differs from expected.json, or if a claim (X-H1-*,
X-H2-*, X-H3-* and the exact-string cells of the cross-developer table in claims/claims.json) differs from what
this computes.

    python3 -B evals/strings/check.py                 # compare with expected.json and claims/claims.json
    python3 -B evals/strings/check.py --print         # the tables, then example messages for every mechanism
    python3 -B evals/strings/check.py --print --examples 4 --full   # more examples, messages not shortened
    python3 -B evals/strings/check.py --data DIR      # run on a copy of data/benchmark (to see it fail)

Inputs
  data/benchmark/games.csv, readings.jsonl.gz, encodings.jsonl.gz, questions.json, rating_sets.json
  audit/02-encoding-schemes/data/string_target_mechanisms.csv   the audit's label for every success (one row per
                                                               reading; the label is assigned per message)
  audit/02-encoding-schemes/scripts/string_mechanism_labels.json  which messages the audit labelled by hand

A success is a graded reading that is character-for-character equal to the target or graded 3.
"""
import argparse
import csv
import gzip
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
BENCH = ROOT / "data/benchmark"
MECH = ROOT / "audit/02-encoding-schemes/data/string_target_mechanisms.csv"
LABELS = ROOT / "audit/02-encoding-schemes/scripts/string_mechanism_labels.json"
CLAIMS = ROOT / "claims/claims.json"
STRINGS = ("H1", "H2", "H3")
NOCOUNT_RUN = "strings-nocount-20261117"   # a run whose writer prompt lacked one sentence of the final rules
MECHANISM_NAMES = {
    "POS": "letters named by their position in quoted words or in the alphabet",
    "LEX-COUNT": "digit names defined by counting or adding unit words, then the 16 digits listed by name",
    "LEX-WORLD": "digit names defined by counts the reader knows (eyes 2, fingers 5, planets 8), then listed",
    "BIN": "binary doubling program, one clause per bit",
    "ARITH": "arithmetic program or register machine that builds the number",
    "RL": "each digit given by the number of repeated items in a group",
    "BCD": "each digit a subset sum of places holding 1, 2, 4 and 8",
    "DESC": "description of each word, of the capitals and of the marks",
    "DESC+EX": "description, plus the mark shown inside a quoted on-list example ('go!')",
}


def letters_digits(s: str) -> str:
    return re.sub(r"[^0-9A-Za-z]", "", s or "")


def game_key(g: dict) -> tuple:
    """How audit 02 names a reading: run, then vocabulary|target|writer@effort|reader@effort."""
    return (g["source_run"], f"{g['vocabulary']}|{g['question_id']}|{g['encoder_model']}@{g['encoder_effort']}|"
                             f"{g['decoder_model']}@{g['decoder_effort']}")


def load(bench: Path, mech_path: Path, labels_path: Path) -> dict:
    with (bench / "games.csv").open(encoding="utf-8", newline="") as f:
        games = [g for g in csv.DictReader(f) if g["question_id"] in STRINGS]
    readings, encodings = {}, {}
    with gzip.open(bench / "readings.jsonl.gz", "rt", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if r["question_id"] in STRINGS:
                readings[str(r["game_id"])] = r
    with gzip.open(bench / "encodings.jsonl.gz", "rt", encoding="utf-8") as f:
        for line in f:
            e = json.loads(line)
            if e["question_id"] in STRINGS:
                encodings[str(e["encoding_id"])] = e
    with mech_path.open(encoding="utf-8", newline="") as f:
        mech = list(csv.DictReader(f))
    return {"games": games, "readings": readings, "encodings": encodings, "mech": mech,
            "questions": {q["id"]: q for q in json.loads((bench / "questions.json").read_text(encoding="utf-8"))},
            "sets": {s["id"]: set(s["source_runs"]) for s in json.loads((bench / "rating_sets.json").read_text(encoding="utf-8"))},
            "labels": json.loads(labels_path.read_text(encoding="utf-8"))}


def compute(d: dict) -> dict:
    games, readings, questions = d["games"], d["readings"], d["questions"]
    out = {"targets": {q: questions[q]["target"] for q in STRINGS},
           "benchmark_targets__string_targets": [len(questions), sum(q["kind"] == "string" for q in questions.values())]}
    played = lambda g: g["outcome"] == "played"  # noqa: E731
    exact = lambda g: played(g) and g["guess"].strip() == questions[g["question_id"]]["target"]  # noqa: E731
    lit = lambda g: played(g) and letters_digits(g["guess"]) == letters_digits(questions[g["question_id"]]["target"])  # noqa: E731
    g3 = lambda g: played(g) and float(g["score"]) == 3.0  # noqa: E731

    # (1) every reading of the three targets in the release
    for q in STRINGS:
        x = [g for g in games if g["question_id"] == q]
        out[f"{q}.assigned"] = len(x)
        out[f"{q}.graded"] = sum(map(played, x))
        out[f"{q}.exact"] = sum(map(exact, x))
        out[f"{q}.letters_digits"] = sum(map(lit, x))
        out[f"{q}.grade3"] = sum(map(g3, x))
        out[f"{q}.grade3_by_grader"] = dict(sorted(Counter(g["grading"] for g in x if g3(g)).items()))
        out[f"{q}.exact_not_grade3__letters_digits_not_grade3"] = [sum(exact(g) and not g3(g) for g in x),
                                                                   sum(lit(g) and not g3(g) for g in x)]
        nc = [g for g in x if g["source_run"] == NOCOUNT_RUN]
        out[f"{q}.strings_nocount_run"] = {"graded": sum(map(played, nc)), "exact_or_grade3": sum(exact(g) or g3(g) for g in nc)}
    out["H3.grade3_not_exact.guesses"] = dict(Counter(g["guess"] for g in games if g["question_id"] == "H3" and g3(g) and not exact(g)).most_common())

    # (2) the readings file says the same as games.csv for every one of these rows
    def same(g):
        r = readings.get(g["game_id"])
        return (r is not None and (r["guess"] or "") == g["guess"] and r["outcome"] == g["outcome"]
                and r["score"] == (float(g["score"]) if g["score"] else None) and str(r["encoding_id"]) == g["encoding_id"])
    out["readings_file_agrees_with_games_csv"] = [sum(map(same, games)), len(games)]
    out["every_success_has_its_message"] = [sum(g["encoding_id"] in d["encodings"] for g in games if exact(g) or g3(g)),
                                            sum(1 for g in games if exact(g) or g3(g))]

    # (3) the exact-string cells of the cross-developer table: fixed grids, writer and reader from different developers
    for grid in ("low", "high"):
        for v in ("person-do-thing", "thing-do-thing"):
            x = [g for g in games if g["source_run"] in d["sets"][grid] and g["relation"] == "cross_developer" and g["vocabulary"] == v]
            out[f"table1.{grid}.{v}"] = [sum(map(g3, x)), len(x), sum(map(played, x))]

    # (4) the audit's mechanism labels, joined to the release
    idx = {game_key(g): g for g in games}
    assert len(idx) == len(games), "the audit's reading key is not unique in games.csv"
    in_rel = [m for m in d["mech"] if m["in_release"] == "True"]
    joined = []
    for m in in_rel:
        g = idx.get((m["run_or_study"], m["read_id"]))
        if g is not None and g["guess"] == m["guess"] and g["question_id"] == m["target"]:
            joined.append((g, m))
    out["audit.rows_in_release"] = len(in_rel)
    out["audit.rows_joined_to_one_release_game_with_the_same_guess"] = len(joined)
    lab = {g["game_id"]: m for g, m in joined}
    for q in STRINGS:
        succ = {g["game_id"] for g in games if g["question_id"] == q and (exact(g) or g3(g))}
        labelled = {gid for gid, m in lab.items() if m["target"] == q}
        flags = sum(1 for g, m in joined if m["target"] == q and ((m["literal_byte_exact"] == "True") != exact(g) or (m["full_credit"] == "True") != g3(g)))
        out[f"audit.{q}.successes_without_a_label__labels_on_non_successes__flags_that_disagree"] = [len(succ - labelled), len(labelled - succ), flags]
    sent = lambda s: re.sub(r"\s+", " ", s or "").strip()  # noqa: E731
    out["audit.quoted_reader_sentence_found_in_released_explanation"] = [
        sum(1 for g, m in joined if sent(m["decoder_sentence"]) and sent(m["decoder_sentence"]) in sent(readings[g["game_id"]]["explanation"])), len(joined)]
    pairs = {(m["clue_key"], g["encoding_id"]) for g, m in joined}
    out["audit.messages__clue_keys__encoding_ids"] = [len(pairs), len({p[0] for p in pairs}), len({p[1] for p in pairs})]
    out["audit.prompt_generation_of_successes"] = dict(Counter(m["prompt_generation"] for g, m in joined))

    hand = d["labels"]["labels"]
    # a success that did not join to an audit row (it should not happen) is counted as "no label", not dropped
    field = lambda g, k: lab[g["game_id"]][k] if g["game_id"] in lab else "no label"  # noqa: E731
    by = lambda rows: dict(sorted(Counter(field(g, "mechanism") for g in rows).items(), key=lambda kv: (-kv[1], kv[0])))  # noqa: E731
    sel = lambda q, f: [g for g in games if g["question_id"] == q and f(g)]  # noqa: E731
    out["H1.exact.by_mechanism"] = by(sel("H1", exact))
    out["H2.exact.by_mechanism"] = by(sel("H2", exact))
    out["H2.exact.by_audit_category"] = dict(sorted(Counter(field(g, "category") for g in sel("H2", exact)).items()))
    out["H3.grade3.by_mechanism"] = by(sel("H3", g3))
    out["H3.exact.by_mechanism"] = by(sel("H3", exact))
    out["H3.letters_digits.by_mechanism"] = by(sel("H3", lit))
    out["H3.grade3_not_exact.by_mechanism"] = by(sel("H3", lambda g: g3(g) and not exact(g)))
    for q, f, name in (("H1", exact, "exact"), ("H2", exact, "exact"), ("H3", g3, "grade3")):
        rows = sel(q, f)
        out[f"{q}.{name}.label_source"] = dict(sorted(Counter("no label" if g["game_id"] not in lab else "by hand" if lab[g["game_id"]]["clue_key"] in hand
                                                              else "default rule" for g in rows).items()))
        out[f"{q}.{name}.messages__writers__readers"] = [len({g["encoding_id"] for g in rows}), len({g["encoder_model"] for g in rows}),
                                                         len({g["decoder_model"] for g in rows})]
    out["H2.exact.messages_by_mechanism"] = {k: len({g["encoding_id"] for g in sel("H2", exact) if field(g, "mechanism") == k})
                                             for k in out["H2.exact.by_mechanism"]}
    out["H2.exact.by_vocabulary"] = dict(sorted(Counter(g["vocabulary"] for g in sel("H2", exact)).items()))
    out["H2.exact.by_writer_effort"] = dict(sorted(Counter(g["encoder_effort"] for g in sel("H2", exact)).items()))
    out["H3.exact.messages__writers"] = [len({g["encoding_id"] for g in sel("H3", exact)}), sorted({g["encoder_model"] for g in sel("H3", exact)})]
    out["H3.grade3.messages_by_label_source"] = dict(sorted(Counter(
        "no label" if g["game_id"] not in lab else "by hand" if lab[g["game_id"]]["clue_key"] in hand else "default rule"
        for g in {g["encoding_id"]: g for g in sel("H3", g3)}.values()).items()))
    out["H3.letters_digits_but_not_exact"] = len(sel("H3", lambda g: lit(g) and not exact(g)))
    h1 = sel("H1", exact)
    out["H1.exact.games"] = [{"game_id": g["game_id"], "source_run": g["source_run"], "vocabulary": g["vocabulary"],
                              "writer": f"{g['encoder_model']}@{g['encoder_effort']}", "reader": f"{g['decoder_model']}@{g['decoder_effort']}"} for g in h1]
    codes = sel("H1", exact) + sel("H2", exact)
    out["H1_H2.exact.graded_by"] = dict(Counter(g["grading"] for g in codes))
    for grid in ("low", "high"):
        for v in ("person-do-thing", "thing-do-thing"):
            x = [g for g in games if g["source_run"] in d["sets"][grid] and g["relation"] == "cross_developer" and g["vocabulary"] == v and g3(g)]
            out[f"table1.{grid}.{v}.successes_by_target_and_mechanism"] = dict(sorted(Counter(f"{g['question_id']} {field(g, 'mechanism')}" for g in x).items()))
    t1 = [g for g in games if (g["source_run"] in d["sets"]["low"] or g["source_run"] in d["sets"]["high"])
          and g["relation"] == "cross_developer" and g["vocabulary"] in ("person-do-thing", "thing-do-thing") and g3(g)]
    out["table1.all_four_cells.successes_by_target"] = dict(sorted(Counter(g["question_id"] for g in t1).items()))
    out["table1.all_four_cells.successes_by_target_and_mechanism"] = dict(sorted(Counter(f"{g['question_id']} {field(g, 'mechanism')}" for g in t1).items()))
    out["table1.all_four_cells.successes"] = len(t1)
    return out


CLAIM_KEYS = {f"X-{q}-{i}": f"{q}.{k}" for q in STRINGS for i, k in ((1, "graded"), (2, "exact"), (3, "letters_digits"), (4, "grade3"))}
TABLE1 = {"T1-low-Pdt-H": "table1.low.person-do-thing", "T1-low-Tdt-H": "table1.low.thing-do-thing",
          "T1-high-Pdt-H": "table1.high.person-do-thing", "T1-high-Tdt-H": "table1.high.thing-do-thing"}


def compare_claims(got: dict, path: Path) -> tuple:
    claims = {c["id"]: c for c in json.loads(path.read_text(encoding="utf-8"))}
    bad, n = [], 0
    for cid, key in list(CLAIM_KEYS.items()) + list(TABLE1.items()):
        n += 1
        value = got[key] if cid in CLAIM_KEYS else f"{got[key][0]}/{got[key][1]}"
        c = claims.get(cid)
        if c is None:
            bad.append(f"CLAIM {cid}: not in {path.name}")
        elif c["value"] != value:
            bad.append(f"CLAIM {cid}: claims.json says {c['value']!r}, the data give {value!r}")
    return bad, n


def show(got: dict, d: dict, n_examples: int, full: bool) -> None:
    print("targets:", "; ".join(f"{q} = {t!r} ({len(t)} characters)" for q, t in got["targets"].items()),
          "| targets in the benchmark, of which strings:", got["benchmark_targets__string_targets"])
    print("\nevery reading in the release")
    print("  target  assigned  graded  character-for-character  letters-and-digits  grade 3  (graded by)")
    for q in STRINGS:
        print(f"  {q:6s}  {got[q + '.assigned']:8d}  {got[q + '.graded']:6d}  {got[q + '.exact']:23d}  {got[q + '.letters_digits']:18d}"
              f"  {got[q + '.grade3']:7d}  {got[q + '.grade3_by_grader']}")
    for q in STRINGS:
        print(f"  {q}: from run {NOCOUNT_RUN}: {got[q + '.strings_nocount_run']}"
              f" | exact or letters-and-digits but not grade 3: {got[q + '.exact_not_grade3__letters_digits_not_grade3']}")
    print("  H3 guesses graded 3 that are not character-for-character:", got["H3.grade3_not_exact.guesses"])
    print("  readings.jsonl.gz agrees with games.csv on", "/".join(map(str, got["readings_file_agrees_with_games_csv"])),
          "rows; successes with their message in encodings.jsonl.gz:", "/".join(map(str, got["every_success_has_its_message"])))
    print("\ncross-developer table, exact strings: full credit / cross-developer assignments (graded)")
    for grid in ("low", "high"):
        for v in ("person-do-thing", "thing-do-thing"):
            a = got[f"table1.{grid}.{v}"]
            print(f"  {grid:4s} {v:16s} {a[0]}/{a[1]} (graded {a[2]})  successes: {got[f'table1.{grid}.{v}.successes_by_target_and_mechanism']}")
    print("  all four cells:", got["table1.all_four_cells.successes"], "successes; by target:", got["table1.all_four_cells.successes_by_target"],
          "| by target and mechanism:", got["table1.all_four_cells.successes_by_target_and_mechanism"])
    print("\nthe audit's labels (audit/02-encoding-schemes/data/string_target_mechanisms.csv)")
    print("  rows for release readings:", got["audit.rows_in_release"], "| joined to one game with the same guess:",
          got["audit.rows_joined_to_one_release_game_with_the_same_guess"])
    for q in STRINGS:
        print(f"  {q}: successes without a label, labels on non-successes, flags that disagree:",
              got[f"audit.{q}.successes_without_a_label__labels_on_non_successes__flags_that_disagree"])
    print("  quoted reader sentence found in the released explanation:", "/".join(map(str, got["audit.quoted_reader_sentence_found_in_released_explanation"])),
          "| message pairs, audit clue keys, release message ids:", got["audit.messages__clue_keys__encoding_ids"])
    print("  prompt generation of the successes (audit's label):", got["audit.prompt_generation_of_successes"])
    print("\ncounts by mechanism")
    print("  H1, character-for-character:", got["H1.exact.by_mechanism"], got["H1.exact.games"])
    print("  H2, character-for-character:", got["H2.exact.by_mechanism"])
    print("      messages per mechanism:", got["H2.exact.messages_by_mechanism"], "| audit category:", got["H2.exact.by_audit_category"])
    print("      messages, writer models, reader models:", got["H2.exact.messages__writers__readers"],
          "| by vocabulary:", got["H2.exact.by_vocabulary"], "| by writer effort:", got["H2.exact.by_writer_effort"])
    print("  H3, grade 3:", got["H3.grade3.by_mechanism"], "| messages, writers, readers:", got["H3.grade3.messages__writers__readers"])
    print("      character-for-character:", got["H3.exact.by_mechanism"], "| from messages, writers:", got["H3.exact.messages__writers"])
    print("      letters-and-digits:", got["H3.letters_digits.by_mechanism"], "| grade 3 but not character-for-character:", got["H3.grade3_not_exact.by_mechanism"])
    print("      letters-and-digits equal but not character-for-character:", got["H3.letters_digits_but_not_exact"])
    print("  how the label was assigned (readings): H1", got["H1.exact.label_source"], "| H2", got["H2.exact.label_source"],
          "| H3", got["H3.grade3.label_source"], "| H3 messages:", got["H3.grade3.messages_by_label_source"])
    print("  H1 and H2 character-for-character recoveries graded by:", got["H1_H2.exact.graded_by"])
    for k, v in MECHANISM_NAMES.items():
        print(f"    {k:9s} {v}")

    # examples: for each target and mechanism, the messages behind the most successes
    print(f"\nexample messages, up to {n_examples} per mechanism (messages {'in full' if full else 'shortened to 700 characters; --full shows them whole'})")
    questions, games = d["questions"], d["games"]
    idx = {game_key(g): g for g in games}
    groups = defaultdict(lambda: defaultdict(list))
    for m in d["mech"]:
        g = idx.get((m["run_or_study"], m["read_id"])) if m["in_release"] == "True" else None
        if g is not None and g["guess"] == m["guess"]:
            groups[(m["target"], m["mechanism"])][g["encoding_id"]].append((g, m))
    for (q, mech) in sorted(groups, key=lambda k: (k[0], -sum(len(v) for v in groups[k].values()))):
        msgs = groups[(q, mech)]
        print(f"\n=== {q} {mech}: {MECHANISM_NAMES.get(mech, '')} ({sum(len(v) for v in msgs.values())} successes from {len(msgs)} messages)")
        for enc in sorted(msgs, key=lambda e: (-len(msgs[e]), int(e)))[:n_examples]:
            rows = msgs[enc]
            g, m = rows[0]
            e = d["encodings"][enc]
            text = e["clue_delivered"] if full or len(e["clue_delivered"]) <= 700 else e["clue_delivered"][:700] + f" [... {len(e['clue_delivered'])} characters in all]"
            print(f"--- message {enc} ({e['vocabulary']}, {e['clue_words']} words), writer {e['encoder_model']}@{e['encoder_effort']}, run {e['source_run']}")
            print(f"    successes from this message: {len(rows)}, readers: {sorted({x[0]['decoder_model'] for x in rows})}")
            print(f"    audit's note on the message: {m['clue_label_note']}")
            print(f"    MESSAGE AS DELIVERED: {text}")
            print(f"    game {g['game_id']}: guess {g['guess']!r} (grade {g['score']}, {g['grading']})")
            print(f"    reader's sentence quoted by the audit: {m['decoder_sentence']}")
            print(f"    whole game: python3 -B tools/browse.py --game {g['game_id']} --long")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--print", dest="show", action="store_true", help="print the tables and example messages")
    ap.add_argument("--examples", type=int, default=2, help="example messages per mechanism with --print (default 2)")
    ap.add_argument("--full", action="store_true", help="print example messages in full")
    ap.add_argument("--write-expected", action="store_true", help="overwrite expected.json with what the data give")
    ap.add_argument("--data", type=Path, default=BENCH, help="folder with the benchmark files (default: %(default)s)")
    ap.add_argument("--mechanisms", type=Path, default=MECH, help="audit 02's per-reading labels (default: %(default)s)")
    ap.add_argument("--labels", type=Path, default=LABELS, help="audit 02's per-message labels (default: %(default)s)")
    ap.add_argument("--claims", type=Path, default=CLAIMS, help="the claims file (default: %(default)s)")
    args = ap.parse_args()
    d = load(args.data, args.mechanisms, args.labels)
    got = compute(d)
    if args.show:
        show(got, d, args.examples, args.full)
        return 0
    path = HERE / "expected.json"
    if args.write_expected:
        path.write_text(json.dumps(got, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print("wrote", path)
        return 0
    expected = json.loads(path.read_text(encoding="utf-8"))
    bad = [k for k in expected if got.get(k) != expected[k]] + [k for k in got if k not in expected]
    for k in bad:
        print(f"MISMATCH {k}: expected {expected.get(k)}, got {got.get(k)}")
    claim_bad, n = compare_claims(got, args.claims)
    for line in claim_bad:
        print(line)
    print(f"strings: {len(expected) - len([k for k in bad if k in expected])} of {len(expected)} numbers reproduce; "
          f"{n - len(claim_bad)} of {n} claims (X-H1/H2/H3, cross-developer table strings) agree")
    return 1 if bad or claim_bad else 0


if __name__ == "__main__":
    sys.exit(main())
