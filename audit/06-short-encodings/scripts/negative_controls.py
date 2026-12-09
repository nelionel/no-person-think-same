#!/usr/bin/env python3
"""Show that the cross-checks used by build_short_games.py and showcase_context.py can fail.

Usage (from the audit repository root):
    python3 -B audit/06-short-encodings/scripts/negative_controls.py --repo ~/UniversalSemanticTunneling \
        --kit ~/Desktop/PDT-reconstructions/ust-launch-kit

Each test applies one deliberate corruption in memory (nothing on disk changes) and reports whether the
corresponding check flags it. Standard library only.
"""
import argparse
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_short_games as B  # noqa: E402

DATA = os.path.normpath(os.path.join(HERE, "..", "data"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, type=os.path.expanduser)
    ap.add_argument("--kit", required=True, type=os.path.expanduser)
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(os.path.join(DATA, "short_games.jsonl"), encoding="utf-8")]
    results = []

    # 1. dashboard guess/grade cross-check
    dash, _ = B.dashboard_index(a.repo)
    r = next(x for x in rows if x["writer_record_id"] == "v5-gen-z-v2-D3-w0025" and x["reader_slot"] == "astra")
    ents = dash[r["reader_response_id"]]
    ok_true = all(e["guess"] == r["guess"] and e["score"] == r["grade"] for e in ents)
    ok_bad_grade = all(e["guess"] == r["guess"] and e["score"] == 3.0 for e in ents)  # pretend the raw grade were 3.0
    ok_bad_guess = all(e["guess"] == r["guess"] + " " and e["score"] == r["grade"] for e in ents)
    results.append(("dashboard match on the true row", ok_true, True))
    results.append(("dashboard match after changing the raw grade 2.5 -> 3.0", ok_bad_grade, False))
    results.append(("dashboard match after appending a space to the guess", ok_bad_guess, False))

    # 2. prompt checks: prompt ends with the clue; input sha equals the clue sha; secret absent from header
    p = os.path.join(a.repo, r["decoder_prompt_path"])
    txt = open(p, encoding="utf-8").read()
    clue = r["clue_clean"]
    results.append(("prompt ends with clue (true)", txt.endswith("EXPLANATION: " + clue), True))
    bad = clue.replace("cheese", "bread")
    results.append(("prompt ends with clue after changing one clue word", txt.endswith("EXPLANATION: " + bad), False))
    raw = json.load(open(os.path.join(a.repo, r["source_path"]), encoding="utf-8"))
    results.append(("input sha matches clue (true)", B.sha_text(clue) == raw["decoder_input_sha256"], True))
    results.append(("input sha matches altered clue", B.sha_text(bad) == raw["decoder_input_sha256"], False))
    header = txt.rsplit("\nEXPLANATION: ", 1)[0]
    planted = header + "\nHint: marie curie discovered penicillin."
    results.append(("secret absent from header (true)", r["target_text"].lower() not in header.lower(), True))
    results.append(("secret absent from header with the secret planted", r["target_text"].lower() not in planted.lower(), False))

    # 3. independent word counter
    pdt = set(w for k in ("world", "do", "how", "glue")
              for w in json.load(open(os.path.join(a.repo, "games/person-do-thing.json")))["words"][k])
    w, b, o = B.my_count("far-before think-person, see ___ thing.", pdt, False)
    results.append(("counter: 'far-before think-person, see ___ thing.' counts 7 words, 1 blank", (w, b) == (7, 1), True))
    w, b, o = B.my_count("plot-twist: og 💀 ___", {"plot-twist", "og", "💀"}, True)
    results.append(("counter (entries): 'plot-twist: og 💀 ___' counts 4 units, 1 blank", (w, b) == (4, 1), True))
    recorded = r["actual_game_words_recorded"]
    w2, _, _ = B.my_count(clue + " og", {"og"}, True)
    results.append(("counter disagrees with the recorded count after adding one entry", w2 == recorded, False))

    # 4. launch-kit text comparison
    kit = json.load(open(os.path.join(a.kit, "data/launch_games.json"), encoding="utf-8"))["games"]["q_curie"]
    results.append(("kit clue text equals raw clue (true)", kit["encoding"]["text"] == r["clue_raw"], True))
    results.append(("kit clue text equals raw clue after deleting the final '!'", kit["encoding"]["text"][:-1] == r["clue_raw"], False))

    allgood = True
    for name, got, expected in results:
        good = got == expected
        allgood &= good
        print(f"  [{'ok' if good else 'UNEXPECTED'}] {name}: check returned {got} (expected {expected})")
    print("All negative and positive controls behaved as expected." if allgood else "SOME CONTROLS DID NOT BEHAVE AS EXPECTED")
    sys.exit(0 if allgood else 1)


if __name__ == "__main__":
    main()
