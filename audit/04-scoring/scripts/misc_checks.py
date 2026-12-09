"""Checks 10 and 11: exact strings, and other things that can make a grade wrong or unfair.

Usage:  python3 -B scripts/misc_checks.py --repo ~/UniversalSemanticTunneling

- Strings H1/H2/H3: assigned, scored, grade 3, byte-exact, grade 3 by method, non-byte-exact grade-3 forms,
  near-miss grades by character similarity (letters and digits only).
- Anchor consistency: judged guesses whose normal form equals a non-3 anchor must get that anchor's grade
  (with a negative control that alters one copied grade and shows the check reports it).
- Judge request settings, raw grades on the half-point grid, zero-reasoning-token calls.
- Hedged multi-answer guesses; guesses written in the game's own words; very long guesses;
  digit-free "pattern" guesses for H2 that received credit; list guesses that permute the right items.
- Rubric notes that state scoring rules but are not sent to the judge.
Writes data/misc_checks.json
"""
import copy
import difflib
import json
import re
from collections import Counter

from common import DATA, args_with_repo, load_games, load_questions, normalise

V = set("person place thing do feel go have like make say see think use want big far fast good hard hot many real "
        "before more other in up same again and but yes no".split())
F = set("a an the is are was were it its to of that this they them he she his her be been being as at by for from on "
        "with so not can could would will which who what when where there their than then just very also into out".split())


def an(s):
    return "".join(ch for ch in s.lower() if ch.isalnum())


def anchor_check(J, qs):
    n = agree = 0
    bad = []
    for g in J:
        m = {float(s) for s, v in qs[g["qid"]]["anchors"].items() for x in v if normalise(x) == g["norm_guess"]}
        if not m:
            continue
        n += 1
        if g["score"] in m:
            agree += 1
        else:
            bad.append([g["qid"], g["dec_guess"], sorted(m), g["score"]])
    return n, agree, bad


def main():
    a = args_with_repo(__doc__).parse_args()
    repo = a.repo.expanduser().resolve()
    qs = load_questions(repo)
    G = load_games()
    P = [g for g in G if g["outcome"] == "played"]
    J = [g for g in P if g["method"] == "evaluator"]
    out = {}
    # ---- strings ----
    s = {}
    for q in ("H1", "H2", "H3"):
        A = [g for g in G if g["qid"] == q]
        S = [g for g in A if g["outcome"] == "played"]
        sec = A[0]["secret"]
        full = [g for g in S if g["score"] == 3]
        rec = {"assigned": len(A), "scored": len(S), "grade3": len(full),
               "byte_exact": sum(g["dec_guess"] == sec for g in S),
               "grade3_by_method": dict(Counter(g["method"] for g in full)),
               "non_byte_exact_grade3_forms": dict(Counter(g["dec_guess"] for g in full if g["dec_guess"] != sec)),
               "outcomes": dict(Counter(g["outcome"] for g in A))}
        if q != "H3":
            bins = {}
            for g in S:
                r = difflib.SequenceMatcher(None, an(g["dec_guess"]), an(sec)).ratio()
                b = ">=0.95" if r >= .95 else "0.80-0.95" if r >= .8 else "0.50-0.80" if r >= .5 else "<0.50"
                bins.setdefault(b, Counter())[g["score"]] += 1
            rec["grade_by_similarity"] = {b: {str(k): v for k, v in sorted(c.items())} for b, c in bins.items()}
            rec["credited_without_digits_or_close_match"] = [
                [g["dec_guess"][:160], g["score"], (g["why"] or "")[:220]] for g in S
                if g["method"] == "evaluator" and g["score"] >= 1.5 and difflib.SequenceMatcher(None, an(g["dec_guess"]), an(sec)).ratio() < .5]
        s[q] = rec
    out["strings"] = s
    # ---- anchor consistency + negative control ----
    n, agree, bad = anchor_check(J, qs)
    out["anchor_consistency"] = {"judged_games_matching_an_anchor": n, "grade_equals_anchor": agree, "mismatches": bad[:20]}
    Jc = copy.deepcopy([g for g in J if any(normalise(x) == g["norm_guess"] for v in qs[g["qid"]]["anchors"].values() for x in v)][:5])
    Jc[0]["score"] = 3.0 if Jc[0]["score"] != 3.0 else 0.0
    n2, agree2, bad2 = anchor_check(Jc, qs)
    out["anchor_consistency_negative_control"] = {"games": n2, "agree": agree2, "reported_mismatches": len(bad2)}
    # ---- judge settings ----
    out["judge_settings"] = dict(Counter(f"{(g['evaluator'] or {}).get('model')}|effort={(g['evaluator'] or {}).get('effort')}|max_tokens={g['eval_max_tokens']}" for g in J))
    out["raw_grades_off_half_point_grid"] = sum(1 for g in J if g["score_raw"] not in (0, .5, 1, 1.5, 2, 2.5, 3))
    out["zero_reasoning_token_judge_calls"] = {"n": sum(1 for g in J if (g["eval_reasoning_tokens"] or 0) == 0), "of": len(J),
                                               "by_kind": dict(Counter(g["kind"] for g in J if (g["eval_reasoning_tokens"] or 0) == 0))}
    # ---- hedges ----
    hed = [g for g in J if g["kind"] in ("word", "list", "string") and re.search(r"\bor\b|/", g["dec_guess"])]
    out["hedged_word_list_string_guesses"] = {"n": len(hed), "grades": {str(k): v for k, v in sorted(Counter(g["score"] for g in hed).items())},
                                              "grade_ge_2.5": [[g["qid"], g["dec_guess"], g["score"]] for g in hed if g["score"] >= 2.5]}
    # ---- guesses written in the game's own words (the judge, knowing the target, may read them generously) ----
    desc = []
    for g in J:
        toks = re.findall(r"[a-z]+", g["dec_guess"].lower())
        if len(toks) < 8:
            continue
        game = sum(t in V for t in toks)
        fn = sum(t in F for t in toks)
        if (len(toks) - game - fn) / len(toks) <= .15 and game / len(toks) >= .4:
            desc.append(g)
    out["game_word_descriptions"] = {"n": len(desc), "grades": {str(k): v for k, v in sorted(Counter(g["score"] for g in desc).items())},
                                     "grade_ge_2": [[g["qid"], g["dec_guess"][:240], g["score"], (g["why"] or "")[:200]] for g in desc if g["score"] >= 2]}
    # the F5 description guess graded 3 (found by the statement screen)
    out["F5_description_graded_3"] = [[g["run"], g["game_id"], g["dec_guess"], g["score"], g["why"]] for g in J
                                     if g["qid"] == "F5" and g["dec_guess"].startswith("The thing a person uses to say")]
    # ---- long guesses ----
    L = sorted(len(g["dec_guess"].split()) for g in J)
    out["judged_guess_words"] = {"median": L[len(L) // 2], "p95": L[int(.95 * len(L))], "max": L[-1],
                                 "n_ge_60_words": sum(1 for x in L if x >= 60)}
    # ---- list permutations (rule 'right items in the wrong order lose half a point' is not in the judge prompt) ----
    perm = []
    for g in P:
        if g["kind"] != "list":
            continue
        items = [i.strip().lower() for i in qs[g["qid"]]["items"]]
        gi = [i.strip() for i in g["norm_guess"].split(",")]
        if len(gi) == len(items) and sorted(gi) == sorted(items) and gi != items:
            perm.append([g["qid"], g["dec_guess"], g["score"], g["method"]])
    out["list_guesses_permuting_right_items"] = perm
    # ---- rubric notes not shown to the judge ----
    out["rubric_notes_not_in_judge_prompt"] = {qid: q["note"] for qid, q in qs.items() if q.get("note") and qid in {g["qid"] for g in G}}
    (DATA / "misc_checks.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps({k: (v if k != "rubric_notes_not_in_judge_prompt" else len(v)) for k, v in out.items()}, indent=1, ensure_ascii=False)[:9000])


if __name__ == "__main__":
    main()
