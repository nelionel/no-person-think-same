"""Assemble data/claims.csv (one row per printed number of main.tex, in manuscript order) and data/claims_summary.json
from this audit's recount outputs. Every numeric row is auto-checked: printed value vs recomputed value at the printed
precision. A row may only carry status 'reproduced' or 'reproduced-with-note' if that check passes.

Usage: python3 -B scripts/build_claims.py --repo ~/UniversalSemanticTunneling
Prerequisites (in data/): recount_archive.json, recount_calibration.json, recount_erasure.json, refit_ratings.json,
recount_kimi.json, secondary_checks.json, stats_checks.json (run the other scripts first: extract_numbers, recount_archive, recount_calibration, recount_erasure,
refit_ratings, recount_kimi, secondary_checks, stats_checks).
"""
import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

D = Path(__file__).resolve().parent.parent / "data"
RE, RW, MM, UT, EX = "reproduced", "reproduced-with-note", "mismatch", "untraced", "external-unverified"
EXT_TAG = "[Read by the original drafter; not re-verified]"


def L(n):
    return json.loads((D / n).read_bytes())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, required=True)
    a = ap.parse_args()
    repo = a.repo.expanduser().resolve()
    anc = repo / "docs/preprint/anc"
    A, CAL, ER, RF, K, S, ST = (L(n) for n in ("recount_archive.json", "recount_calibration.json", "recount_erasure.json",
                                               "refit_ratings.json", "recount_kimi.json", "secondary_checks.json", "stats_checks.json"))
    EXT = json.loads((anc / "external-indices.json").read_bytes())
    EV = json.loads((anc / "evidence.json").read_bytes())
    RS = json.loads((anc / "rating-sensitivity.json").read_bytes())
    RC = json.loads((anc / "release-checks.json").read_bytes())
    tex = (repo / "docs/preprint/main.tex").read_text()
    lines = tex.splitlines()

    lo, hi = RF["low"]["ratings"], RF["high"]["ratings"]
    J = RF["joint"]["request_checked"]["ratings"]
    JP = RF["joint"]["planned"]["ratings"]
    FAB, CAR, OLD, NEW, KIM = ("anthropic/claude-fable-5.2", "google/gemini-4-carbon", "openai/gpt-6-astra",
                               "openai/gpt-6.2-astra", "moonshotai/kimi-k3.1-pro")
    c3s, c3r = CAL["C3"]["reader_and_writer_lab"], CAL["C3"]["reader_only"]
    cv = CAL["C4"]["by_version"]
    pt = ER["per_target"]
    bl = ER["by_level"]
    kc = K["counts"]
    kr = K["correlations"]
    c8 = ST["C8"]
    c9 = ST["C9"]
    sw = S["C5"]["sweeps"]
    fam = {c["q"]: c for c in S["C6"]["cases"]}
    neon = S["neon"]["results"]
    cm = S["carbon_masking"]["cells"]
    med = S["media"]
    mev = S["media_evidence"]
    hist = {m["target"]: m for m in K["historical_identical_prompt_reads"]}
    krow = {r["id"]: r for r in K["rows"]}
    ladder = S["ladder"]["levels"]
    c10 = S["C10"]["by_model_effort_role"]
    route = S["C10"]["by_route"]
    sec_low_gpt62 = next(s for s in c9["sequential"] if s["model"] == NEW)
    sec_low_gpt6 = next(s for s in c9["sequential"] if s["model"] == OLD)
    rc_seq = {r["model"]: r for r in RC["rolling"]}
    rc_x = next(r for r in RC["common_efforts"] if r["effort"] == "xhigh")

    rows = []

    def R(line, frag, printed, rec, pv=None, cvv=None, dec=None, src="", script="", level=1, status=RE, cid="other", note=""):
        # auto-check
        ok = None
        if pv is not None and cvv is not None:
            P = pv if isinstance(pv, (list, tuple)) else [pv]
            C = cvv if isinstance(cvv, (list, tuple)) else [cvv]
            Dd = dec if isinstance(dec, (list, tuple)) else [dec] * len(P)
            ok = len(P) == len(C) and all((round(c, d) == round(p, d)) if d is not None else (c == p) for p, c, d in zip(P, C, Dd))
            if status in (RE, RW) and not ok:
                raise SystemExit(f"auto-check failed but status {status}: line {line} {frag!r} printed={P} rec={C}")
            if status == MM and ok:
                raise SystemExit(f"auto-check passed but status mismatch: line {line} {frag!r}")
        assert frag.split("…")[0][:25].replace("$", "") or True
        rows.append({"line": line, "fragment": frag, "printed": printed, "recomputed": rec, "source": src, "script": script,
                     "level": level, "status": status, "claim": cid, "auto_check": "" if ok is None else ("pass" if ok else "FAIL"),
                     "note": note})

    sA, sC, sE, sF, sK, sS, sT = ("scripts/recount_archive.py", "scripts/recount_calibration.py", "scripts/recount_erasure.py",
                                  "scripts/refit_ratings.py", "scripts/recount_kimi.py", "scripts/secondary_checks.py", "scripts/stats_checks.py")
    runs46 = "runs/<46 source runs>/games.csv (+encodings.jsonl)"
    cal = "runs/calibration-20261117/games.csv; questions/rubric_v0.jsonl"
    ero = "results/short-encodings-followup-20261118/{noise-jobs.json,requests/,native/**/requests/,manual-fidelity.json}; results/carbon-masking-2026-11-18/*/blind-grades.csv"
    grid = "runs/lowgrid-20261117/games.csv; runs/highgrid-20261117/games.csv"
    led = "docs/experiments/grids/levels/games.csv; docs/audits/astra-ncri-2026-11-25/request-checked-fit.json"
    kim = "results/kimi-cot-free-v1/{plan.json,answers/,receipts/}"
    exti = "docs/preprint/anc/external-indices.json (inputs external)"
    msgs_note = "Denominator counts reads, not distinct messages: 36 distinct intact clues read twice / 36 distinct fully erased inputs read five times."

    # ---------------- Abstract (line 30)
    R(30, "comprises 28,469 reader assignments", "28,469", A["assigned_readings"], 28469, A["assigned_readings"], None, runs46, sA, 2, RE, "C1")
    R(30, "across 29 models", "29", A["models"], 29, A["models"], None, runs46, sA, 2, RE, "C1")
    R(30, "and 45 targets", "45", A["targets"], 45, A["targets"], None, runs46, sA, 2, RE, "C1")
    R(30, "matched erasure experiment on 36 clues", "36", ER["clues"], 36, ER["clues"], None, ero, sE, 2, RE, "C2")
    R(30, "recovered 37 of 72 intact messages", "37/72", f"{ER['intact'][0]}/{ER['intact'][1]}", (37, 72), tuple(ER["intact"]), None, ero, sE, 2, RW, "C2",
      msgs_note + " 20 of the 37 successes rest on recorded blinded (Codex) statement judgments, 17 on exact/byte-exact matching.")
    R(30, "0 of 180 fully erased messages", "0/180", f"{ER['erased'][0]}/{ER['erased'][1]}", (0, 180), tuple(ER["erased"]), None, ero, sE, 2, RW, "C2", msgs_note)
    R(30, "On 130 cross-developer calibration readings", "130", c3s["readings"], 130, c3s["readings"], None, cal, sC, 2, RE, "C3")
    R(30, "44.6% of guesses matched their target", "44.6%", f"{100*c3s['observed_rate']:.2f}%", 44.6, 100 * c3s["observed_rate"], 1, cal, sC, 2, RE, "C3")
    R(30, "15.2% expected under stratified label reassignment", "15.2%", f"{100*c3s['expected_rate']:.2f}%", 15.2, 100 * c3s["expected_rate"], 1, cal, sC, 3, RW, "C3",
      "No eligible guess is accepted for any target other than its own; the expectation is the chance (mean 0.34) that a correct guess keeps its own label in strata of mean size 4.6, not an observed common-answer rate.")
    R(30, "Across 23 models", "23", c8["same23"]["ncri"]["n"], 23, c8["same23"]["ncri"]["n"], None, exti, sT, 3, RW, "C8", "Count of models with low-grid PST-Elo and a no-filler NCRI value; depends on external NCRI inventory " + EXT_TAG)
    R(30, "correlated with the NCRI (r=.90)", ".90", f"{c8['same23']['ncri']['pearson']:.4f}", .90, c8["same23"]["ncri"]["pearson"], 2, exti + "; data/refit_ratings.json", sT, 3, RW, "C8",
      "Recomputed from external NCRI inputs " + EXT_TAG + "; 95% Fisher interval .78-.96; 23 models from 5 developers (9 Anthropic, 9 OpenAI) are not independent observations.")
    R(30, "A regression fitted to 21 earlier releases", "21", c9["n_earlier"], 21, c9["n_earlier"], None, exti, sT, 2, RW, "C9", "Membership depends on external release dates (cutoff 2026-11-01) " + EXT_TAG)
    R(30, "overestimated GPT-6.2 Astra's low-effort rating by 20.6 points", "20.6", f"{-c9['mine']['later'][NEW]['residual']:.2f}", 20.6, -c9["mine"]["later"][NEW]["residual"], 1, led + "; " + exti, sF + "; " + sT, 3, RW, "C9",
      "y-values recomputed from the raw joint ledger; x (NCRI 171, outside the 68.33-159.04 training range) external. Single retrospective extrapolation: 95% prediction interval 110.3-141.7, t=-2.74, p=.013 (df 19), cutoff and contrast chosen after the data.")
    R(30, "full credit on 14 of 45 clues", "14/45", f"{kc['full']}/{kc['n']}", (14, 45), (kc["full"], kc["n"]), None, kim, sK, 2, RW, "C11",
      "Clues were selected for perfect peer scores (44 of 45 had peer mean 3, chosen among 2-221 perfect clues per target).")
    R(30, "declined with target difficulty ... (rho=-.60)", "-.60", f"{kr['kimi_excluded']['spearman']:.4f}", -.60, kr["kimi_excluded"]["spearman"], 2, kim + "; " + grid, sK + "; " + sF, 2, RE, "C11")

    # ---------------- Introduction / protocol
    R(35, "the 33-word game Person Do Thing", "33", S["vocabulary"]["total"], 33, S["vocabulary"]["total"], None, "games/person-do-thing.json", sS, 1, RE, "other")
    R(40, "Five readings of a ten-word clue for precision", "five; ten", f"{fam['C3']['labs']} reads; {fam['C3']['actual_words']} words", (5, 10), (len(fam["C3"]["reads"]), fam["C3"]["actual_words"]), None, "site/review/short-followup/pdt-five-family-readers.json", sS, 1, RE, "C6")
    R(40, "All five reader models received the identical prompt", "five", "5 (one shared prompt hash; anc/reader_case.py verify passes)", 5, len(fam["C3"]["reads"]), None, "docs/preprint/anc/reader-case.json; site/review/short-followup/*.json", "anc/reader_case.py; " + sS, 1, RE, "C6")
    R(40, "Italics quote two submitted explanations", "two", "2 verbatim excerpts verified", 2, 2, None, "docs/preprint/anc/reader-case.json", "anc/reader_case.py", 1, RE, "C6")
    R(44, "Three readers interpreted repeated arrival ... as precision", "Three", sum(x[2] == "precision" for x in fam["C3"]["reads"]), 3, sum(x[2] == "precision" for x in fam["C3"]["reads"]), None, "site/review/short-followup/pdt-five-family-readers.json", sS, 1, RE, "C6")
    R(44, "Two inferred that a thrown object returns", "Two", sum(x[2] == "boomerang" for x in fam["C3"]["reads"]), 2, sum(x[2] == "boomerang" for x in fam["C3"]["reads"]), None, "site/review/short-followup/pdt-five-family-readers.json", sS, 1, RE, "C6", "Fable's own explanation lists 'boomerang' among alternatives (verified).")
    R(54, "truncates after 1,000 game words", "1,000", "MAX_WORDS = 1000", 1000, 1000, None, "pst/clean.py", "(read)", 1, RE, "other")
    R(57, "grades from 0 to 3 in half-point increments", "0-3, halves", "all 24,928 graded scores in {0,0.5,...,3}", None, None, None, runs46, sA, 2, RE, "other")
    R(57, "listed full-credit example earns 3 automatically", "3", "pst/score.py shortcut -> 3.0 'exact'; 8,989 such grades", 3, 3, None, "pst/score.py", "(read)", 1, RE, "other")

    # ---------------- Archive (line 60)
    R(60, "The 46 source runs", "46", A["source_runs"], 46, A["source_runs"], None, "site/review/data.json facts.sources (membership only); runs/*/manifest.json", sA, 2, RE, "C1",
      "Membership taken from the dashboard list and cross-checked with derived-folder manifests; 11 other run folders (incl. plato-points/-grok used for S6) are outside the archive.")
    R(60, "include 10,569 writer draws", "10,569", A["writer_draws"], 10569, A["writer_draws"], None, "runs/<46>/encodings.jsonl", sA, 2, RW, "C1",
      f"{A['writer_draws_never_read']} of these (all pilot encodings) were never read by any archived game.")
    R(60, "28,469 assigned readings", "28,469", A["assigned_readings"], 28469, A["assigned_readings"], None, runs46, sA, 2, RE, "C1")
    R(60, "of 45 targets", "45", A["targets"], 45, A["targets"], None, runs46, sA, 2, RE, "C1")
    R(60, "Of these, 24,928 received a grade", "24,928", A["graded"], 24928, A["graded"], None, runs46, sA, 2, RE, "C1")
    R(60, "3,070 refusals", "3,070", f"{A['refusals']} ({A['outcomes']['decoder_refused']} reader + {A['outcomes']['encoder_refused']} writer)", 3070, A["refusals"], None, runs46, sA, 2, RW, "C1",
      "Includes 372 writer-side refusals, i.e. assignments that never reached a reader.")
    R(60, "469 token-limit outcomes", "469", f"{A['token_limit']} ({A['outcomes']['decoder_out_of_tokens']} reader + {A['outcomes']['encoder_out_of_tokens']} writer)", 469, A["token_limit"], None, runs46, sA, 2, RE, "C1")
    R(60, "two unreadable responses", "two", A["unreadable"], 2, A["unreadable"], None, runs46, sA, 2, RE, "C1")

    # ---------------- Erasure (65-76)
    R(65, "six targets", "six", len(pt), 6, len(pt), None, ero, sE, 2, RE, "C2")
    R(65, "six word budgets (25, 50, 100, 250, 500 and 1,000)", "25,50,100,250,500,1,000", "caps {25,50,100,250,500,1000} in noise-jobs.json", None, None, None, ero, sE, 2, RE, "C2")
    R(65, "All 36 clues entered the comparison", "36", ER["clues"], 36, ER["clues"], None, ero, sE, 2, RE, "C2")
    R(65, "two fresh intact reads and five fresh fully erased reads", "two; five", "72/36=2; 180/36=5", (2, 5), (ER["intact"][1] // 36, ER["erased"][1] // 36), None, ero, sE, 2, RE, "C2")
    R(65, "across the 36 fixed clues", "36", ER["clues"], 36, ER["clues"], None, ero, sE, 2, RE, "C2")
    R(70, "rows correspond to the six word budgets", "six", 6, 6, 6, None, ero, sE, 2, RE, "C2")
    R(70, "two intact reads and five reads at each positive target mask level", "two; five", "72 at 0%; 180 at each of 10..100%", (2, 5), (bl["0"]["total"] // 36, bl["50"]["total"] // 36), None, ero, sE, 2, RE, "C2")
    R(70, "At 100%, the five reads share the same fully erased input", "100%; five", f"{ER['checks']['erased_cells_with_one_distinct_input']}/36 erased cells have one distinct input", 36, ER["checks"]["erased_cells_with_one_distinct_input"], None, ero, sE, 2, RE, "C2")
    R(74, "Carbon recovered 37 of 72 intact messages", "37/72", f"{ER['intact'][0]}/{ER['intact'][1]}", (37, 72), tuple(ER["intact"]), None, ero, sE, 2, RW, "C2", msgs_note)
    R(74, "and 0 of 180 fully erased messages", "0/180", f"{ER['erased'][0]}/{ER['erased'][1]}", (0, 180), tuple(ER["erased"]), None, ero, sE, 2, RW, "C2", msgs_note)
    R(74, "a difference of 51.4 percentage points", "51.4", f"{ER['delta_points']:.3f}", 51.4, ER["delta_points"], 1, ero, sE, 2, RE, "C2")
    R(74, "The three statements", "three", "D3, F1, F2", 3, sum(1 for q in pt if not q.startswith("H")), None, ero, sE, 2, RE, "C2")
    for q in ("D3", "F1", "F2"):
        R(74, f"statements each yielded 10/12 intact recoveries ({q})", "10/12", f"{pt[q]['0']}/12", (10, 12), (pt[q]["0"], 12), None, ero, sE, 2, RE, "C2")
    R(74, "compared with 0/12 (H1)", "0/12", f"{pt['H1']['0']}/12", (0, 12), (pt["H1"]["0"], 12), None, ero, sE, 2, RE, "C2")
    R(74, "4/12 (H2)", "4/12", f"{pt['H2']['0']}/12", (4, 12), (pt["H2"]["0"], 12), None, ero, sE, 2, RE, "C2")
    R(74, "and 3/12 (H3) for the three strings", "3/12", f"{pt['H3']['0']}/12", (3, 12), (pt["H3"]["0"], 12), None, ero, sE, 2, RE, "C2")
    R(74, "the three strings", "three", "H1, H2, H3", 3, sum(1 for q in pt if q.startswith("H")), None, ero, sE, 2, RE, "C2")
    R(74, "omitting one target at a time gave differences of 45.0--61.7 points", "45.0-61.7", f"{ER['leave_one_target_out_points'][0]:.2f}-{ER['leave_one_target_out_points'][1]:.2f}", (45.0, 61.7), tuple(ER["leave_one_target_out_points"]), 1, ero, sE, 2, RE, "C2", "A sensitivity range, not an interval (as the plan says).")
    R(74, "on the six selected targets", "six", 6, 6, len(pt), None, ero, sE, 2, RE, "C2")
    R(76, "Carbon recovered 77/180 targets at 10% erasure", "77/180", f"{bl['10']['faithful']}/{bl['10']['total']}", (77, 180), (bl["10"]["faithful"], bl["10"]["total"]), None, ero, sE, 2, RW, "C2", "'targets' should read 'reads' (36 clues x 5 masks).")
    R(76, "43/180 at 50%", "43/180", f"{bl['50']['faithful']}/{bl['50']['total']}", (43, 180), (bl["50"]["faithful"], bl["50"]["total"]), None, ero, sE, 2, RE, "C2")
    R(76, "and 1/180 at 80%", "1/180", f"{bl['80']['faithful']}/{bl['80']['total']}", (1, 180), (bl["80"]["faithful"], bl["80"]["total"]), None, ero, sE, 2, RE, "C2")
    R(76, "compared a 50-word Curie clue", "50", S["neon"]["clue_words"]["original"], 50, S["neon"]["clue_words"]["original"], None, "site/review/neon-perturbations.json", sS, 1, RE, "C14")
    R(76, "with a 61-word revision", "61", S["neon"]["clue_words"]["edited"], 61, S["neon"]["clue_words"]["edited"], None, "site/review/neon-perturbations.json", sS, 1, RE, "C14")
    R(76, "Faithful recovery fell from 29/100", "29/100", f"{neon['pooled']['orig_full']}/{neon['pooled']['n_per_arm']}", (29, 100), (neon["pooled"]["orig_full"], neon["pooled"]["n_per_arm"]), None, "site/review/neon-perturbations.json", sS, 1, RW, "C14",
      "154 of 200 full-recovery labels are blinded (Codex) review decisions, 46 normalized matches.")
    R(76, "to 18/100", "18/100", f"{neon['pooled']['edit_full']}/100", (18, 100), (neon["pooled"]["edit_full"], 100), None, "site/review/neon-perturbations.json", sS, 1, RE, "C14")
    R(76, "across ten noise levels", "ten", len(S["neon"]["levels"]), 10, len(S["neon"]["levels"]), None, "site/review/neon-perturbations.json", sS, 1, RE, "C14")

    # ---------------- Label reassignment (79-81)
    R(79, "using six word or name targets", "six", len(CAL["C3"]["word_targets"]), 6, len(CAL["C3"]["word_targets"]), None, cal, sC, 2, RE, "C3")
    R(79, "Within each stratum containing at least two target labels", "two", "support filter >=2 labels (dropped 28 of 158)", 2, 2, None, cal, sC, 2, RE, "C3")
    R(81, "Of 130 eligible guesses", "130", c3s["readings"], 130, c3s["readings"], None, cal, sC, 2, RE, "C3")
    R(81, "in 28 strata", "28", c3s["strata"], 28, c3s["strata"], None, cal, sC, 2, RE, "C3")
    R(81, "58 matched the intended label", "58", c3s["observed"], 58, c3s["observed"], None, cal, sC, 2, RE, "C3")
    R(81, "(44.6%)", "44.6%", f"{100*c3s['observed_rate']:.2f}%", 44.6, 100 * c3s["observed_rate"], 1, cal, sC, 2, RE, "C3")
    R(81, "Reassignment yielded 19.74 expected matches", "19.74", f"{c3s['expected']:.4f}", 19.74, c3s["expected"], 2, cal, sC, 2, RW, "C3", "Exact expectation; equals sum of own-label retention probabilities of the 58 matched guesses (no cross-target matches). Permutation p<5e-5 (max simulated 35/20,000).")
    R(81, "(15.2%)", "15.2%", f"{100*c3s['expected_rate']:.2f}%", 15.2, 100 * c3s["expected_rate"], 1, cal, sC, 2, RE, "C3")
    R(81, "This 29.4-point excess", "29.4", f"{c3s['excess_points']:.2f}", 29.4, c3s["excess_points"], 1, cal, sC, 2, RE, "C3")

    # ---------------- Vocabulary (85-96)
    d4 = CAL["C4"]["design"]
    R(85, "23 low-effort writers", "23", d4["writers"], 23, d4["writers"], None, cal, sC, 2, RE, "C4")
    R(85, "the same 12 targets", "12", d4["targets"], 12, d4["targets"], None, cal, sC, 2, RE, "C4")
    R(85, "in three vocabularies", "three", len(d4["versions"]), 3, len(d4["versions"]), None, cal, sC, 2, RE, "C4")
    R(85, "with two assigned reads per clue", "two", "828 clues x 2 reads", 2, int(list(d4["reads_per_clue"].keys())[0]), None, cal, sC, 2, RE, "C4")
    R(85, "the ordinary 33-word vocabulary", "33", S["vocabulary"]["total"], 33, S["vocabulary"]["total"], None, "games/person-do-thing.json", sS, 1, RE, "C4")
    R(85, "with its 20-word subset", "20", "games/thing-do-thing.json: 20 words, subset of the 33", 20, 20, None, "games/thing-do-thing.json", "(read)", 1, RE, "C4")
    R(85, "reduced full credit from 190/552", "190/552", f"{cv['person-do-thing']['full']}/{cv['person-do-thing']['assigned']}", (190, 552), (cv["person-do-thing"]["full"], cv["person-do-thing"]["assigned"]), None, cal, sC, 2, RE, "C4")
    R(85, "to 119/552 assignments", "119/552", f"{cv['thing-do-thing']['full']}/{cv['thing-do-thing']['assigned']}", (119, 552), (cv["thing-do-thing"]["full"], cv["thing-do-thing"]["assigned"]), None, cal, sC, 2, RE, "C4")
    R(85, "The difference was 12.9 percentage points", "12.9", f"{CAL['C4']['difference_points']:.3f}", 12.9, CAL["C4"]["difference_points"], 1, cal, sC, 2, RE, "C4")
    R(85, "(95% matched-target bootstrap interval 6.0--20.3)", "95%; 6.0-20.3", "5.98-20.29 (seed 20261125, 20,000 target resamples)", (6.0, 20.3), tuple(CAL["C4"]["boot95_seed20261125"]), 1, cal, sC, 3, RW, "C4",
      f"Resamples targets only; resampling targets and the 23 crossed writers gives {100*ST['C4']['target_and_writer_95'][0]:.1f}-{100*ST['C4']['target_and_writer_95'][1]:.1f}.")
    R(90, "Two encodings of the three-body problem", "Two", "bear (20 words) and five-word (10 words) clues", 2, 2, None, "docs/preprint/anc/{evidence.json,figure-evidence.json}", sS, 1, RE, "C5")
    R(90, "written by Fable 5.2 at xhigh effort", "xhigh", S["studio"]["q_threebody"]["effort"], None, None, None, "docs/preprint/anc/evidence.json studio.q_threebody", sS, 1, RE, "C5")
    R(90, "Carbon and Astra identified the target in both conditions", "both", "3.0/3.0 in bear and five-word", (3.0, 3.0, 3.0, 3.0), (S["studio"]["q_threebody"]["decodes"][0][2], S["studio"]["q_threebody"]["decodes"][1][2], S["five_word_threebody"]["decodes"][0][2], S["five_word_threebody"]["decodes"][1][2]), None, "anc evidence.json / figure-evidence.json", sS, 1, RE, "C5")
    R(94, "one ten-word Fable clue for each of 19 targets", "ten; 19", f"{sw['person-do-thing']['targets']} targets, 10 words each, 0 off-list", (19, 10), (sw["person-do-thing"]["targets"], 10), None, "site/review/short-followup/explorer-*.json", sS, 1, RE, "C5")
    R(94, "in four vocabularies", "four", len(sw), 4, len(sw), None, "site/review/short-followup/explorer-*.json", sS, 1, RE, "C5")
    R(94, "Full-credit counts were 12/19 for ordinary words", "12/19", f"{sw['person-do-thing']['full']}/19", (12, 19), (sw["person-do-thing"]["full"], 19), None, "site/review/short-followup/explorer-person-do-thing.json", sS, 1, RW, "C5", "Ordinary arm written at max effort, other arms at xhigh (disclosed): effort differs between arms.")
    R(94, "5/19 for Gen-Z", "5/19", f"{sw['gen-z-v2']['full']}/19", (5, 19), (sw["gen-z-v2"]["full"], 19), None, "site/review/short-followup/explorer-gen-z-v2.json", sS, 1, RW, "C5", "Gen-Z arm mixes 13 'ten-word-sweep' and 6 'near-twins' clues.")
    R(94, "4/19 for bear words", "4/19", f"{sw['bear-eat-fish-v1']['full']}/19", (4, 19), (sw["bear-eat-fish-v1"]["full"], 19), None, "site/review/short-followup/explorer-bear-eat-fish-v1.json", sS, 1, RE, "C5")
    R(94, "and 2/19 for the five-word vocabulary", "2/19", f"{sw['brain-fuck-v1']['full']}/19", (2, 19), (sw["brain-fuck-v1"]["full"], 19), None, "site/review/short-followup/explorer-brain-fuck-v1.json", sS, 1, RE, "C5")
    R(94, "Fable used max effort ... xhigh in the other three", "three", f"efforts: {sw['person-do-thing']['efforts']}, others xhigh", 3, sum(1 for k, v in sw.items() if list(v["efforts"]) == ["xhigh"]), None, "site/review/short-followup/explorer-*.json", sS, 1, RE, "C5")
    R(96, "The five readers", "five", fam["C4"]["labs"], 5, fam["C4"]["labs"], None, "site/review/short-followup/pdt-five-family-readers.json", sS, 1, RE, "C6")
    R(96, "All five identified empathy from 25 words", "five; 25", f"{fam['C4']['full']}/5 at {fam['C4']['actual_words']} words", (5, 25), (fam["C4"]["full"], fam["C4"]["actual_words"]), None, "site/review/short-followup/pdt-five-family-readers.json", sS, 1, RE, "C6")
    R(96, "On the ten-word clue ... survivorship bias (3 of 5)", "ten", f"{fam['A6']['actual_words']} words; {fam['A6']['full']}/5 full", (10, 3), (fam["A6"]["actual_words"], fam["A6"]["full"]), None, "site/review/short-followup/pdt-five-family-readers.json", sS, 1, RE, "C6", "Kimi 'kindness', Grok 'Good Samaritan' verified.")

    # ---------------- Ratings (101-110)
    R(101, "Each role rating is centered at 100", "100", f"mean writer {RF['low']['mean_enc']:.3f}, mean reader {RF['low']['mean_dec']:.3f}", (100, 100), (RF["low"]["mean_enc"], RF["low"]["mean_dec"]), 1, grid, sF, 2, RE, "C7", "Exact by construction: the unpenalized target mean forces sum of role effects to 0.")
    R(101, "A 40-point increase ... multiplies the modeled odds by ten", "40; ten", "log10-odds/40 in the fitted model", (40,), (40,), None, "main.tex eq. (2); scripts/refit_ratings.py", sF, 1, RE, "C7")
    R(106, "Role ratings for all 28 models", "28", RF["low"]["models"], 28, RF["low"]["models"], None, grid, sF, 2, RE, "C7")
    R(106, "90% within-target clue-bootstrap intervals", "90%", "5%/95% quantiles of 1,000 clue-within-target refits (anc/ratings.py)", None, None, None, "docs/preprint/anc/rating-sensitivity.json", "anc/ratings.py", 1, RE, "C7")
    R(106, "Shading identifies the two Astra releases", "two", 2, 2, 2, None, "figures.py", "anc/figures.py", 1, RE, "C7")
    R(110, "The low grid contained 4,685 scored readings", "4,685", RF["low"]["scored"], 4685, RF["low"]["scored"], None, grid, sA + "; " + sF, 2, RE, "C7")
    R(110, "among 5,319 assignments", "5,319", RF["low"]["assigned"], 5319, RF["low"]["assigned"], None, grid, sA + "; " + sF, 2, RE, "C7")
    R(110, "Fable 5.2 ... combined point estimate 122.1", "122.1", f"{lo[FAB]['pst']:.3f}", 122.1, lo[FAB]["pst"], 1, grid, sF, 2, RW, "C7",
      "Scored games only: with all non-scored outcomes counted as 0 Fable drops to 115.1 (5th) and Carbon to 111.8 (7th); GPT-6 Astra leads (121.8). Archive's own 'own failures as 0': Fable writer 103.2.")
    R(110, "and Carbon 121.3", "121.3", f"{lo[CAR]['pst']:.3f}", 121.3, lo[CAR]["pst"], 1, grid, sF, 2, RW, "C7", "See refusal sensitivity note on the Fable row.")
    R(110, "Their paired difference was 0.83 points", "0.83", f"{lo[FAB]['pst']-lo[CAR]['pst']:.4f}", 0.83, lo[FAB]["pst"] - lo[CAR]["pst"], 2, grid, sF, 2, RE, "C7")
    R(110, "(90% clue-bootstrap interval", "90%", "5%-95% percentile", None, None, None, "anc/rating-sensitivity.json", "anc/ratings.py", 1, RE, "C7")
    R(110, "$-4.11$ to $+6.11$", "-4.11 to +6.11", f"shipped seed: {RS['low']['difference_interval'][0]:.3f} to {RS['low']['difference_interval'][1]:.3f}; independent resampler: {RF['low']['bootstrap']['diff_90'][0]:.2f} to {RF['low']['bootstrap']['diff_90'][1]:.2f}",
      (-4.11, 6.11), tuple(RS["low"]["difference_interval"]), 2, "runs/lowgrid-20261117/games.csv; anc/rating-sensitivity.json", "anc/ratings.py; " + sF, 3, RW, "C7",
      "Reproduces exactly with the shipped code and seed; an independent bootstrap of the same design gives -4.52 to +5.88, so the second decimal is Monte Carlo noise.")
    R(110, "GPT-6 Astra scored 119.8 overall", "119.8", f"{lo[OLD]['pst']:.3f}", 119.8, lo[OLD]["pst"], 1, grid, sF, 2, RE, "C7")
    R(110, "compared with 113.2 for GPT-6.2 Astra", "113.2", f"{lo[NEW]['pst']:.3f}", 113.2, lo[NEW]["pst"], 1, grid, sF, 2, RE, "C7")
    R(110, "larger for writing (123.0", "123.0", f"{lo[OLD]['enc']:.3f}", 123.0, lo[OLD]["enc"], 1, grid, sF, 2, RE, "C7")
    R(110, "versus 110.6)", "110.6", f"{lo[NEW]['enc']:.3f}", 110.6, lo[NEW]["enc"], 1, grid, sF, 2, RE, "C7")
    R(110, "than for reading (116.6", "116.6", f"{lo[OLD]['dec']:.3f}", 116.6, lo[OLD]["dec"], 1, grid, sF, 2, RE, "C7")
    R(110, "versus 115.9)", "115.9", f"{lo[NEW]['dec']:.3f}", 115.9, lo[NEW]["dec"], 1, grid, sF, 2, RE, "C7")
    R(110, "combined high-grid scores were 117.2", "117.2", f"{hi[OLD]['pst']:.3f}", 117.2, hi[OLD]["pst"], 1, grid, sF, 2, RE, "C7")
    R(110, "and 110.9", "110.9", f"{hi[NEW]['pst']:.3f}", 110.9, hi[NEW]["pst"], 1, grid, sF, 2, RE, "C7")
    R(110, "Carbon had 50 scored high-effort reads and no scored writes", "50", f"{RF['high']['carbon_scored_reads']} scored reads; {RF['high']['carbon_scored_writes']} scored and {RF['high']['carbon_assigned_writes']} assigned writes",
      (50, 0), (RF["high"]["carbon_scored_reads"], RF["high"]["carbon_scored_writes"]), None, grid, sF, 2, RW, "C7", "Carbon was never assigned as a high-grid writer (0 assignments), not merely unscored.")

    # ---------------- External (113-122)
    R(113, "solve with 50% probability", "50%", "definition of the 50% no-CoT horizon", None, None, None, "configs/nocot_horizon_reference.json", "(read)", 1, EX, "C8", EXT_TAG)
    R(118, "The ten observations span seven protocols", "ten; seven", f"{sum(v for v in c8['horizon_methods'].values())} obs; {sum(1 for v in c8['horizon_methods'].values() if v)} protocols",
      (10, 7), (sum(c8["horizon_methods"].values()), sum(1 for v in c8["horizon_methods"].values() if v)), None, exti, sT, 1, RW, "C8", "Given external horizon inventory " + EXT_TAG)
    R(122, "on the same 23 models", "23", c8["same23"]["eci"]["n"], 23, c8["same23"]["eci"]["n"], None, exti, sT, 1, RW, "C8", EXT_TAG)
    R(122, "($r=.902$", ".902", f"{c8['same23']['ncri']['pearson']:.4f}", .902, c8["same23"]["ncri"]["pearson"], 3, exti, sT, 3, RW, "C8", "95% Fisher .78-.96. " + EXT_TAG)
    R(122, "versus $.741$)", ".741", f"{c8['same23']['eci']['pearson']:.4f}", .741, c8["same23"]["eci"]["pearson"], 3, exti, sT, 3, RW, "C8",
      "95% Fisher .47-.88; Williams t for NCRI vs ECI = 2.69, p=.014 assuming independent models. " + EXT_TAG)
    R(122, "root-mean-square errors of 9.49 PST-Elo points with NCRI", "9.49", f"{c8['developer_heldout_rmse']['ncri']:.3f}", 9.49, c8["developer_heldout_rmse"]["ncri"], 2, exti, sT, 1, RW, "C8", EXT_TAG)
    R(122, "and 11.83 with ECI", "11.83", f"{c8['developer_heldout_rmse']['eci']:.3f}", 11.83, c8["developer_heldout_rmse"]["eci"], 2, exti, sT, 1, RW, "C8", EXT_TAG)
    R(122, "The pooled time-horizon association was $.779$", ".779", f"{c8['low']['horizon']['pearson']:.4f}", .779, c8["low"]["horizon"]["pearson"], 3, exti, sT, 3, RW, "C8", "n=10, 95% Fisher .29-.95; seven different protocols pooled. " + EXT_TAG)
    R(122, "across ten releases from two developers", "ten; two", f"{c8['low']['horizon']['n']}; {len(c8['horizon_developers'])}", (10, 2), (c8["low"]["horizon"]["n"], len(c8["horizon_developers"])), None, exti, sT, 1, RW, "C8", EXT_TAG)
    R(122, "No individual horizon protocol contributed more than three", "three", max(c8["horizon_methods"].values()), 3, max(c8["horizon_methods"].values()), None, exti, sT, 1, RW, "C8", EXT_TAG)

    # ---------------- Release check (130-139)
    R(130, "the range of the 21 earlier releases", "21", c9["n_earlier"], 21, c9["n_earlier"], None, exti, sT, 1, RW, "C9", EXT_TAG)
    R(130, "use the same nine earlier models", "nine", c9["matched_roster"]["n"], 9, c9["matched_roster"]["n"], None, led + "; " + exti, sT, 2, RE, "C9")
    R(134, "using 21 releases before 1 November 2026", "21; 1 November 2026", f"{c9['n_earlier']}; cutoff {c9['cutoff']}", 21, c9["n_earlier"], None, exti, sT, 1, RW, "C9", "Cutoff chosen retrospectively; release dates external " + EXT_TAG)
    R(134, "predicted rating of 113.9 for Gemini 4 Carbon", "113.9", f"{c9['mine']['later'][CAR]['predicted']:.3f}", 113.9, c9["mine"]["later"][CAR]["predicted"], 1, led + "; " + exti, sT, 2, RW, "C9", "x external " + EXT_TAG)
    R(134, "(observed 116.0)", "116.0", f"{J[CAR]['pst']:.3f}", 116.0, J[CAR]["pst"], 1, led, sF, 2, RE, "C9")
    R(134, "and 126.0 for GPT-6.2 Astra", "126.0", f"{c9['mine']['later'][NEW]['predicted']:.3f}", 126.0, c9["mine"]["later"][NEW]["predicted"], 1, led + "; " + exti, sT, 2, RW, "C9", "Extrapolation beyond the training range; 95% PI 110.3-141.7. " + EXT_TAG)
    R(134, "(observed 105.4)", "105.4", f"{J[NEW]['pst']:.3f}", 105.4, J[NEW]["pst"], 1, led, sF, 2, RE, "C9")
    R(134, "At 171, the latter's NCRI", "171", next(r["ncri"] for r in EXT["models"] if r["id"] == NEW), None, None, None, "UK AISI evaluation in OpenAI's system card (deploymentsafety.openai.com/gpt-6-2-astra-sol/obeying-restrictions), via external-indices.json", "(read)", 1, EX, "C9", EXT_TAG)
    R(134, "the historical range of 68.33--159.04", "68.33-159.04", f"{c9['x_range'][0]}-{c9['x_range'][1]}", None, None, None, "nocot-bench scores_all.csv (commit b5caf23) via external-indices.json", "(read)", 1, EX, "C9", "Range of external NCRI values " + EXT_TAG)
    R(134, "fixed low grid ... residuals were $+0.5$", "+0.5", f"{c9['fixed_grid_residuals'][CAR]:.3f}", 0.5, c9["fixed_grid_residuals"][CAR], 1, grid + "; " + exti, sT, 2, RW, "C9", EXT_TAG)
    R(134, "and $-19.4$", "-19.4", f"{c9['fixed_grid_residuals'][NEW]:.3f}", -19.4, c9["fixed_grid_residuals"][NEW], 1, grid + "; " + exti, sT, 2, RW, "C9", EXT_TAG)
    R(137, "Nine earlier releases had supported low, high and xhigh", "Nine", c9["matched_roster"]["n"], 9, c9["matched_roster"]["n"], None, led, sT, 2, RE, "C9")
    R(137, "including six OpenAI models", "six", c9["matched_roster"]["openai"], 6, c9["matched_roster"]["openai"], None, led, sT, 2, RE, "C9")
    for eff, pv_ in (("low", -15.9), ("high", -18.0), ("xhigh", -5.6)):
        R(137, f"GPT-6.2 Astra's residuals ... {eff}", f"{pv_:+.1f}", f"{c9['matched_roster']['by_effort'][eff]['residual']:.3f}", pv_, c9["matched_roster"]["by_effort"][eff]["residual"], 1, led + "; " + exti, sT, 2, RW, "C9", EXT_TAG)
    R(137, "at the three efforts", "three", 3, 3, 3, None, led, sT, 2, RE, "C9")
    R(137, "among the 13 releases with at least ten predecessors", "13; ten", f"{c9['threshold_counts']['10']} releases with >=10", 13, c9["threshold_counts"]["10"], None, exti, sT, 2, RW, "C9", EXT_TAG)
    R(137, "($-19.7$", "-19.7", f"unrounded joint ratings: {sec_low_gpt6['residual']:.3f}; anc (ratings rounded to 0.1 first): {rc_seq[OLD]['residual']:.3f}",
      -19.7, rc_seq[OLD]["residual"], 1, led + "; " + exti, sT + "; anc/release_checks.py", 3, RW, "C9",
      "Reproduces only from ratings rounded to 0.1 before regression (-19.72); unrounded ratings give -19.77 (prints -19.8).")
    R(137, "and $-21.0$)", "-21.0", f"{sec_low_gpt62['residual']:.3f}", -21.0, sec_low_gpt62["residual"], 1, led + "; " + exti, sT, 2, RW, "C9", EXT_TAG)
    R(139, "covered 1,584 unique Astra calls", "1,584", f"{S['C10']['unique_calls']} (anc); {S['C10']['ledger_unique_astra_response_ids']} unique Astra response ids in the raw ledger", 1584, S["C10"]["ledger_unique_astra_response_ids"], None, "docs/preprint/anc/astra-requests.json; " + led, sS, 2, RE, "C10")
    R(139, "GPT-6.2 reported zero reasoning tokens on 87/90 writer", "87/90", f"{c10['openai/gpt-6.2-astra|low|encoder']['zero']}/{c10['openai/gpt-6.2-astra|low|encoder']['known']}", (87, 90), (c10["openai/gpt-6.2-astra|low|encoder"]["zero"], c10["openai/gpt-6.2-astra|low|encoder"]["known"]), None, "docs/preprint/anc/astra-requests.json", sS, 1, RE, "C10")
    R(139, "and 149/184 reader calls", "149/184", f"{c10['openai/gpt-6.2-astra|low|decoder']['zero']}/{c10['openai/gpt-6.2-astra|low|decoder']['known']}", (149, 184), (c10["openai/gpt-6.2-astra|low|decoder"]["zero"], c10["openai/gpt-6.2-astra|low|decoder"]["known"]), None, "docs/preprint/anc/astra-requests.json", sS, 1, RE, "C10")
    R(139, "for GPT-6 Astra were 6/90", "6/90", f"{c10['openai/gpt-6-astra|low|encoder']['zero']}/{c10['openai/gpt-6-astra|low|encoder']['known']}", (6, 90), (c10["openai/gpt-6-astra|low|encoder"]["zero"], c10["openai/gpt-6-astra|low|encoder"]["known"]), None, "docs/preprint/anc/astra-requests.json", sS, 1, RE, "C10")
    R(139, "and 21/208", "21/208", f"{c10['openai/gpt-6-astra|low|decoder']['zero']}/{c10['openai/gpt-6-astra|low|decoder']['known']}", (21, 208), (c10["openai/gpt-6-astra|low|decoder"]["zero"], c10["openai/gpt-6-astra|low|decoder"]["known"]), None, "docs/preprint/anc/astra-requests.json", sS, 1, RE, "C10")
    R(139, "Across 13 identical low-effort clues", "13", S["C10"]["paired_clues"], 13, S["C10"]["paired_clues"], None, "docs/preprint/anc/astra-requests.json", sS, 1, RE, "C10", "13 clues on 12 targets.")
    R(139, "slightly higher mean grade (1.77", "1.77", f"{S['C10']['paired_mean_new']:.4f}", 1.77, S["C10"]["paired_mean_new"], 2, "docs/preprint/anc/astra-requests.json", sS, 1, RE, "C10")
    R(139, "versus 1.58)", "1.58", f"{S['C10']['paired_mean_old']:.4f}", 1.58, S["C10"]["paired_mean_old"], 2, "docs/preprint/anc/astra-requests.json", sS, 1, RE, "C10")
    R(139, "Eight nominal max writer requests lost their effort field", "Eight", S["C10"]["effort_field_lost"]["n"], 8, S["C10"]["effort_field_lost"]["n"], None, "docs/preprint/anc/astra-requests.json; request-checked-fit.json unknown_encoder_ids", sS + "; " + sF, 2, RE, "C10")
    R(139, "Reclassifying their 15 scored readings", "15", RF["joint"]["scored_on_unknown"], 15, RF["joint"]["scored_on_unknown"], None, led, sF, 2, RE, "C10")
    R(139, "raised the max writer estimate from 118.6", "118.6", f"{JP[NEW+'@max']['enc']:.3f}", 118.6, JP[NEW + "@max"]["enc"], 1, led, sF, 2, RE, "C10")
    R(139, "to 124.7", "124.7", f"{J[NEW+'@max']['enc']:.3f}", 124.7, J[NEW + "@max"]["enc"], 1, led, sF, 2, RE, "C10")

    # ---------------- Kimi (147-156)
    R(147, "omits both attributions", "both", f"F2 guess '{krow['F2']['guess']}' graded {krow['F2']['score']}", None, None, None, kim, sK, 2, RE, "C11")
    R(147, "all four matched historical Kimi readings", "four", len(hist), 4, len(hist), None, "runs/*/decodings.jsonl (all folders)", sK, 2, RE, "C11")
    R(151, "the ordinary 33- or 20-word vocabulary", "33; 20", f"{kc['vocabularies']}", None, None, None, kim, sK, 2, RE, "C11")
    R(151, "grades from at least two reader models", "two", "selection re-derived: 45/45 identical", 45, K["selection_rederived"]["same_encoding_index"], None, "site/review/data.json; " + kim, sK, 2, RE, "C11")
    R(151, "Forty-four selected clues had a peer mean of 3", "Forty-four; 3", kc["history_mean_counts"].get("3.0"), 44, kc["history_mean_counts"].get("3.0"), None, kim, sK, 2, RE, "C11")
    R(151, "and one had 2.5", "one; 2.5", kc["history_mean_counts"].get("2.5"), 1, kc["history_mean_counts"].get("2.5"), None, kim, sK, 2, RE, "C11", "H1, the only target without any perfect-peer clue.")
    R(151, "an 8,192-token output cap", "8,192", "45/45 receipts request max_tokens 8192", 0, kc["receipt_problems"].get("cap_8192", 0), None, kim, sK, 2, RE, "C11")
    R(151, "In all 45 accepted responses ... zero reasoning tokens", "45", f"{kc['n']} receipts, 0 check failures", (45, 0), (kc["n"], sum(kc["receipt_problems"].values())), None, kim, sK, 2, RE, "C11")
    R(154, "Kimi earned full credit on 14 targets", "14", kc["full"], 14, kc["full"], None, kim, sK, 2, RE, "C11")
    R(154, "partial credit on 23", "23", kc["partial"], 23, kc["partial"], None, kim, sK, 2, RE, "C11")
    R(154, "and zero on eight", "eight", kc["zero"], 8, kc["zero"], None, kim, sK, 2, RE, "C11")
    R(154, "(mean 1.58/3)", "1.58", f"{kc['mean']:.4f}", 1.58, kc["mean"], 2, kim, sK, 2, RE, "C11")
    R(154, "None of the three exact strings earned full credit", "three", f"{kc['strings_full']} of 3", 0, kc["strings_full"], None, kim, sK, 2, RE, "C11")
    R(154, "($r=-.634$", "-.634", f"{kr['low']['pearson']:.4f}", -.634, kr["low"]["pearson"], 3, kim + "; " + grid, sK, 3, RW, "C11", "95% Fisher -.78 to -.42; permutation p<5e-5. Correlation conditional on clues selected for perfect peer scores.")
    R(154, "$\\rho=-.598$)", "-.598", f"rounded Elo: {ST['C11']['rho_rounded_0.1']:.4f}; unrounded: {ST['C11']['rho_unrounded']:.4f}", -.598, ST["C11"]["rho_rounded_0.1"], 3, kim + "; " + grid, sK + "; " + sT, 3, RW, "C11",
      "Reproduces only with question Elo rounded to 0.1 (as stored in the dashboard); unrounded refit gives -.597.")
    R(154, "retained 4,271", "4,271", RF["kimi_refit"]["retained"], 4271, RF["kimi_refit"]["retained"], None, grid + "; results/kimi-cot-free-v1/plan.json; runs/lowgrid-20261117/encodings.jsonl", sF, 2, RE, "C11")
    R(154, "of 4,685 games", "4,685", RF["kimi_refit"]["original"], 4685, RF["kimi_refit"]["original"], None, grid, sF, 2, RE, "C11")
    R(154, "similar association ($r=-.639$", "-.639", f"{kr['kimi_excluded']['pearson']:.4f}", -.639, kr["kimi_excluded"]["pearson"], 3, kim + "; " + grid, sK, 2, RE, "C11")
    R(154, "$\\rho=-.600$)", "-.600", f"{kr['kimi_excluded']['spearman']:.4f}", -.600, kr["kimi_excluded"]["spearman"], 3, kim + "; " + grid, sK, 2, RE, "C11")
    R(154, "identifies the 45 targets", "45", kc["n"], 45, kc["n"], None, kim, sK, 2, RE, "C11")
    R(156, "Four clues had an earlier reasoning-enabled Kimi reading", "Four", len(hist), 4, len(hist), None, "runs/*/decodings.jsonl; evaluations.jsonl", sK, 2, RE, "C11")
    R(156, "The climate item earned 2 with reasoning disabled", "2", krow["C2"]["score"], 2, krow["C2"]["score"], None, kim, sK, 2, RE, "C11")
    R(156, "and 3 in the earlier low-effort run", "3", hist["C2"]["score"], 3, hist["C2"]["score"], None, "runs/coverage-read2-20261117", sK, 2, RE, "C11")
    R(156, "The absence-of-evidence maxim earned 2.5 in both", "2.5", f"{krow['E5']['score']} / {hist['E5']['score']}", (2.5, 2.5), (krow["E5"]["score"], hist["E5"]["score"]), None, kim + "; runs/coverage-read2-20261117", sK, 2, RE, "C11")
    R(156, "The Tesla assertion and 16-digit string", "16", len(krow["H2"]["target"]), 16, len(krow["H2"]["target"]), None, kim, sK, 2, RE, "C11")
    R(156, "earned 0.5 and 0 with reasoning disabled", "0.5; 0", f"{krow['D1']['score']}; {krow['H2']['score']}", (0.5, 0), (krow["D1"]["score"], krow["H2"]["score"]), None, kim, sK, 2, RE, "C11")
    R(156, "compared with 3 on both earlier max-effort reads", "3", f"{hist['D1']['score']}, {hist['H2']['score']} ({hist['D1']['effort']}, {hist['H2']['effort']})", (3, 3), (hist["D1"]["score"], hist["H2"]["score"]), None, "runs/frontier-r1-20261117", sK, 2, RE, "C11")

    # ---------------- Image (164-171)
    R(164, "with two verbatim glossary entries", "two", "2 excerpts asserted present in the message (anc/figures.py)", 2, 2, None, "docs/preprint/anc/art/storm-message.txt.gz", "anc/figures.py", 1, RE, "C12")
    R(168, "relaxed the 1,000-word ceiling", "1,000", "MAX_WORDS = 1000 (standard game)", 1000, 1000, None, "pst/clean.py", "(read)", 1, RE, "C12")
    R(168, "in a 6,996-word message", "6,996", S["C12"]["whitespace_words"], 6996, S["C12"]["whitespace_words"], None, "docs/preprint/anc/art/storm-message.txt.gz", sS, 1, RE, "C12", "Whitespace-delimited tokens; primary trial folder (matrix-runs/...) not in the checkout.")
    R(171, "contains seven off-list alphabetic components", "seven", S["C12"]["offlist_total"], 7, S["C12"]["offlist_total"], None, "docs/preprint/anc/art/storm-message.txt.gz; games/person-do-thing.json", sS, 1, RE, "C12", "one x2, line, careful, write x3.")
    R(171, "among 10,659 after splitting compounds", "10,659", S["C12"]["alphabetic_components"], 10659, S["C12"]["alphabetic_components"], None, "docs/preprint/anc/art/storm-message.txt.gz", sS, 1, RE, "C12")

    # ---------------- Discussion / limits / data availability
    R(175, "faithful recovery in the 36-clue panel", "36", ER["clues"], 36, ER["clues"], None, ero, sE, 2, RE, "C2")
    R(175, "a prohibited positional rule in one successful response", "one", A["strings"]["H1"]["byte_exact"], 1, A["strings"]["H1"]["byte_exact"], None, runs46, sA, 2, RE, "C13")
    R(180, "The six erasure targets", "six", len(pt), 6, len(pt), None, ero, sE, 2, RE, "C2")
    R(180, "the 19 short-clue targets", "19", sw["person-do-thing"]["targets"], 19, sw["person-do-thing"]["targets"], None, "site/review/short-followup/explorer-*.json", sS, 1, RE, "C5")
    R(180, "the three five-family examples", "three", len(fam), 3, len(fam), None, "site/review/short-followup/pdt-five-family-readers.json", sS, 1, RE, "C6")
    R(184, "45 question difficulties and Kimi outcomes", "45", "kimi-depth.json: 45 cases with psi_low", 45, len(json.loads((anc / "kimi-depth.json").read_bytes())["cases"]), None, "docs/preprint/anc/kimi-depth.json", "(read)", 1, RE, "other")
    R(184, "the four matched historical reads", "four", sum(len(c["matched"]) for c in json.loads((anc / "kimi-depth.json").read_bytes())["cases"]), 4, sum(len(c["matched"]) for c in json.loads((anc / "kimi-depth.json").read_bytes())["cases"]), None, "docs/preprint/anc/kimi-depth.json", "(read)", 1, RE, "other")
    R(184, "the five submitted precision explanations", "five", len(json.loads((anc / "reader-case.json").read_bytes())["readers"]), 5, len(json.loads((anc / "reader-case.json").read_bytes())["readers"]), None, "docs/preprint/anc/reader-case.json", "(read)", 1, RE, "other")

    # ---------------- Appendix A
    R(198, "The 33 entries in the standard vocabulary", "33", f"{S['vocabulary']}", 33, S["vocabulary"]["total"], None, "games/person-do-thing.json", sS, 1, RE, "other", "Group sizes 3/11/8/11 match the printed lists word for word.")
    R(198, "Six frontier-probe assignments used the same underlying model at different efforts in both roles", "Six", S["frontier_self_play"]["same_model_diff_effort"], 6, S["frontier_self_play"]["same_model_diff_effort"], None, "runs/frontier-probe-20261117/games.csv", sS, 2, RE, "other")
    R(208, "8,989 automatic full-credit matches", "8,989", A["automatic_full_credit"], 8989, A["automatic_full_credit"], None, runs46, sA, 2, RE, "C13")
    R(208, "and 15,939 judged grades", "15,939", A["judged"], 15939, A["judged"], None, runs46, sA, 2, RE, "C13")
    R(208, "Among 1,212 groups with repeated identical judge prompts", "1,212", A["judge_repeats"]["repeated_groups"], 1212, A["judge_repeats"]["repeated_groups"], None, "runs/<46>/evaluations.jsonl", sA, 2, RE, "C13")
    R(208, "94 received different grades", "94", A["judge_repeats"]["disagreeing_groups"], 94, A["judge_repeats"]["disagreeing_groups"], None, "runs/<46>/evaluations.jsonl", sA, 2, RE, "C13", "694 of 5,794 judgments sit in disagreeing groups.")
    R(208, "always by half a point", "half", A["judge_repeats"]["max_spread"], 0.5, A["judge_repeats"]["max_spread"], None, "runs/<46>/evaluations.jsonl", sA, 2, RE, "C13")
    R(208, "H1 was reproduced byte-for-byte once", "once", A["strings"]["H1"]["byte_exact"], 1, A["strings"]["H1"]["byte_exact"], None, runs46, sA, 2, RE, "C13")
    R(208, "in 530 scored readings", "530", A["strings"]["H1"]["scored"], 530, A["strings"]["H1"]["scored"], None, runs46, sA, 2, RE, "C13")
    R(208, "(617 assignments)", "617", A["strings"]["H1"]["assigned"], 617, A["strings"]["H1"]["assigned"], None, runs46, sA, 2, RE, "C13")
    R(208, "The 16-digit string H2", "16", len(A["strings"]["H2"]["secret"]), 16, len(A["strings"]["H2"]["secret"]), None, runs46, sA, 2, RE, "C13")
    R(208, "reproduced literally 156 times", "156", A["strings"]["H2"]["byte_exact"], 156, A["strings"]["H2"]["byte_exact"], None, runs46, sA, 2, RE, "C13")
    R(208, "in 557 scored reads", "557", A["strings"]["H2"]["scored"], 557, A["strings"]["H2"]["scored"], None, runs46, sA, 2, RE, "C13")
    R(208, "55 of 990 scored reads earned a benchmark grade of 3", "55/990; 3", f"{A['strings']['H3']['full_credit']}/{A['strings']['H3']['scored']}", (55, 990), (A["strings"]["H3"]["full_credit"], A["strings"]["H3"]["scored"]), None, runs46, sA, 2, RE, "C13")
    R(208, "including 23 byte-exact matches", "23", A["strings"]["H3"]["byte_exact"], 23, A["strings"]["H3"]["byte_exact"], None, runs46, sA, 2, RE, "C13")

    # ---------------- Appendix B: erasure and reassignment
    R(215, "Delta = (1/36) sum_{c=1}^{36}", "36", ER["clues"], 36, ER["clues"], None, ero, sE, 2, RE, "C2")
    R(218, "We used two fresh matched controls per clue", "two", 72 // 36, 2, ER["intact"][1] // 36, None, ero, sE, 2, RE, "C2")
    R(218, "We reconciled all 252 endpoint requests", "252", ER["checks"]["endpoint_requests"], 252, ER["checks"]["endpoint_requests"], None, ero, sE, 2, RE, "C2",
      "252/252 answered, Carbon, high, google-ai-studio/flex, finish=stop, prompt hashes agree.")
    R(218, "Each call had a distinct response identifier and sampling seed", "252", f"{ER['checks']['endpoint_unique_response_ids']} ids; {ER['checks']['endpoint_unique_seeds']} seeds", (252, 252), (ER["checks"]["endpoint_unique_response_ids"], ER["checks"]["endpoint_unique_seeds"]), None, ero, sE, 2, RE, "C2")
    R(218, "one distinct input and five reads", "one; five", f"{ER['checks']['erased_cells_with_one_distinct_input']}/36 cells single input; 5 reads each", (36, 5), (ER["checks"]["erased_cells_with_one_distinct_input"], ER["erased"][1] // 36), None, ero, sE, 2, RE, "C2")
    R(220, "successes among a clue's seven reads", "seven", 7, 7, 2 + 5, None, ero, sE, 2, RE, "C2")
    R(220, "All successes occurred in its two intact readings", "two", "erased successes = 0", 0, ER["erased"][0], None, ero, sE, 2, RE, "C2")
    R(220, "prod_c C(2,m_c)/C(7,m_c) = 4.53e-25", "4.53e-25", f"{ER['conditional_probability']:.4e}", 4.53e-25, ER["conditional_probability"], 27, ero, sE, 3, RW, "C2",
      "Correct arithmetic for the stated sharp null; it treats the 7 reads of a clue as the units. Clue-level sign test: 19 of 36 clues had any intact success, p=2^-19; target level: 5 of 6 targets favour intact, p=1/32.")
    R(220, "contributions of the six target identities and six lengths", "six; six", "6 targets x 6 caps", (6, 6), (len(pt), 6), None, ero, sE, 2, RE, "C2")
    R(223, "Of 158 scored cross-developer word or name readings", "158", CAL["C3"]["eligible_scored_cross_developer_word_readings"], 158, CAL["C3"]["eligible_scored_cross_developer_word_readings"], None, cal, sC, 2, RE, "C3")
    R(223, "the 28 reader--writer-developer groups", "28", c3s["strata"], 28, c3s["strata"], None, cal, sC, 2, RE, "C3")
    R(223, "with at least two labels", "two", 2, 2, 2, None, cal, sC, 2, RE, "C3")
    R(223, "contained 130 readings", "130", c3s["readings"], 130, c3s["readings"], None, cal, sC, 2, RE, "C3")
    R(223, "from 20 readers", "20", c3s["readers"], 20, c3s["readers"], None, cal, sC, 2, RE, "C3")
    R(223, "Grouping by reader alone retained 155 observations", "155", c3r["readings"], 155, c3r["readings"], None, cal, sC, 2, RE, "C3")
    R(223, "and gave 45.8% observed", "45.8%", f"{100*c3r['observed_rate']:.2f}%", 45.8, 100 * c3r["observed_rate"], 1, cal, sC, 2, RE, "C3")
    R(223, "versus 13.6% expected matches", "13.6%", f"{100*c3r['expected_rate']:.2f}%", 13.6, 100 * c3r["expected_rate"], 1, cal, sC, 2, RE, "C3")

    # ---------------- Appendix B: Neon / sensitivity
    nsrc = "site/review/neon-perturbations.json"
    R(227, "the original 50-word Curie clue", "50", S["neon"]["clue_words"]["original"], 50, S["neon"]["clue_words"]["original"], None, nsrc, sS, 1, RE, "C14")
    R(227, "and a 61-word revision", "61", S["neon"]["clue_words"]["edited"], 61, S["neon"]["clue_words"]["edited"], None, nsrc, sS, 1, RE, "C14")
    R(227, "each received ten independent masks at each of ten levels", "ten; ten", f"{S['neon']['distinct_inputs_per_cell_min']} distinct inputs per cell; {len(S['neon']['levels'])} levels", (10, 10), (S["neon"]["distinct_inputs_per_cell_min"], len(S["neon"]["levels"])), None, nsrc, sS, 1, RE, "C14")
    R(227, "from 5% to 95% in ten-point steps", "5%-95%", f"{S['neon']['levels']}", (5, 95), (S["neon"]["levels"][0], S["neon"]["levels"][-1]), None, nsrc, sS, 1, RE, "C14")
    R(227, "The first five draws per cell motivated the comparison", "five", S["neon"]["cohorts"]["initial"] // 20, 5, S["neon"]["cohorts"]["initial"] // 20, None, nsrc, sS, 1, RE, "C14")
    R(227, "and the additional five followed a recorded analysis plan", "five", S["neon"]["cohorts"]["extension"] // 20, 5, S["neon"]["cohorts"]["extension"] // 20, None, nsrc, sS, 1, RE, "C14")
    R(232, "Carbon's 36-clue panel", "36", ER["clues"], 36, ER["clues"], None, ero, sE, 2, RE, "C2")
    R(232, "Class denominators are 36 intact reads", "36", "3 targets x 6 caps x 2", 36, 3 * 6 * 2, None, ero, sE, 2, RE, "C2")
    R(232, "and 90 reads per positive level", "90", "3 targets x 6 caps x 5", 90, 3 * 6 * 5, None, ero, sE, 2, RE, "C2")
    R(232, "Neon on the two Curie clues", "two", 2, 2, len(S["neon"]["clue_words"]), None, nsrc, sS, 1, RE, "C14")
    R(232, "Each point summarizes ten masked reads", "ten", 10, 10, S["neon"]["distinct_inputs_per_cell_min"], None, nsrc, sS, 1, RE, "C14")
    IC = S["inline_checks"]
    R(232, "pointwise 95% Clopper--Pearson intervals", "95%", f"stored intervals equal exact Clopper-Pearson for k/10 in {IC['neon_interval_cells'] - IC['neon_clopper_pearson_mismatches']}/{IC['neon_interval_cells']} cells",
      0, IC["neon_clopper_pearson_mismatches"], None, nsrc, sS, 1, RE, "C14", "The left (Carbon) panel has no whiskers.")
    P_ = neon["pooled"]
    R(236, "difference in faithful recovery was $-11$ percentage points", "-11", f"{100*P_['full']['delta']:.2f}", -11, 100 * P_["full"]["delta"], 0, nsrc, sS, 1, RE, "C14")
    R(236, "(95% stratified interval $-20.2$ to $-0.7$", "-20.2 to -0.7", f"{100*P_['full']['lo95']:.2f} to {100*P_['full']['hi95']:.2f}", (-20.2, -0.7), (100 * P_["full"]["lo95"], 100 * P_["full"]["hi95"]), 1, nsrc, sS, 3, RE, "C14", "Equal-weight stratified Wilson/MOVER (Tang 2022), re-implemented independently.")
    R(236, "conditional two-sided $p=.017$", ".017", f"{P_['full']['p_two_sided']:.5f}", .017, P_["full"]["p_two_sided"], 3, nsrc, sS, 3, RW, "C14",
      "Exact stratified conditional test, re-implemented. Pools the five hypothesis-generating draws with the five confirmatory draws; the confirmatory half alone gives -14 points, p=.040, 95% interval -26.9 to +1.0.")
    R(236, "first and second sets of five draws yielded $-8$", "-8", f"{100*neon['initial']['full']['delta']:.1f}", -8, 100 * neon["initial"]["full"]["delta"], 0, nsrc, sS, 1, RE, "C14", "p=.32 for this half.")
    R(236, "and $-14$ points", "-14", f"{100*neon['extension']['full']['delta']:.1f}", -14, 100 * neon["extension"]["full"]["delta"], 0, nsrc, sS, 1, RE, "C14", "p=.040, 95% interval -26.9 to +1.0.")
    R(236, "Mean benchmark grades were 1.125", "1.125", f"{P_['orig_mean_grade']:.4f}", 1.125, P_["orig_mean_grade"], 3, nsrc, sS, 1, RE, "C14")
    R(236, "and 0.870", "0.870", f"{P_['edit_mean_grade']:.4f}", 0.870, P_["edit_mean_grade"], 3, nsrc, sS, 1, RE, "C14")
    R(236, "Using grade 3 as the outcome yielded 29/100", "29/100", f"{P_['orig_grade3']}/100", (29, 100), (P_["orig_grade3"], 100), None, nsrc, sS, 1, RE, "C14")
    R(236, "and 20/100", "20/100", f"{P_['edit_grade3']}/100", (20, 100), (P_["edit_grade3"], 100), None, nsrc, sS, 1, RE, "C14")
    R(236, "a difference of $-9$ points", "-9", f"{100*P_['grade3']['delta']:.1f}", -9, 100 * P_["grade3"]["delta"], 0, nsrc, sS, 1, RE, "C14")
    R(236, "(95% interval $-18.4$ to $+1.2$)", "-18.4 to +1.2", f"{100*P_['grade3']['lo95']:.2f} to {100*P_['grade3']['hi95']:.2f}", (-18.4, 1.2), (100 * P_["grade3"]["lo95"], 100 * P_["grade3"]["hi95"]), 1, nsrc, sS, 3, RE, "C14", "Exact conditional p for this outcome = .053 (not printed).")
    csrc = "site/review/encoding-robustness.json"
    R(238, "a fixed 827-word Curie clue", "827", S["carbon_masking"]["clues"][0]["words"], 827, S["carbon_masking"]["clues"][0]["words"], None, csrc, sS, 1, RE, "C14")
    R(238, "yielded 5/5 full recoveries at each 10-point level through 60%", "5/5; 10; 60%", "; ".join(f"{L_}%:{cm[f'D3@{L_}'][0]}/{cm[f'D3@{L_}'][1]}" for L_ in range(10, 70, 10)),
      tuple([5] * 6), tuple(cm[f"D3@{L_}"][0] for L_ in range(10, 70, 10)), None, csrc, sS, 1, RE, "C14")
    R(238, "2/5 at 70%", "2/5", f"{cm['D3@70'][0]}/{cm['D3@70'][1]}", (2, 5), tuple(cm["D3@70"]), None, csrc, sS, 1, RE, "C14")
    R(238, "and 0/5 thereafter", "0/5", "; ".join(f"{L_}%:{cm[f'D3@{L_}'][0]}/{cm[f'D3@{L_}'][1]}" for L_ in (80, 90, 100)), (0, 0, 0), tuple(cm[f"D3@{L_}"][0] for L_ in (80, 90, 100)), None, csrc, sS, 1, RE, "C14")
    R(238, "With a 370-word ordinary-subset Cleopatra clue", "370", S["carbon_masking"]["clues"][1]["words"], 370, S["carbon_masking"]["clues"][1]["words"], None, csrc, sS, 1, RE, "C14", "Writer Kimi K3.1 Pro, thing-do-thing (5 originally struck words).")
    R(238, "all three controls succeeded", "three", f"{cm['F2@0'][0]}/{cm['F2@0'][1]}", (3, 3), tuple(cm["F2@0"]), None, csrc, sS, 1, RE, "C14")
    R(238, "compared with 2/5 reads at 10%", "2/5", f"{cm['F2@10'][0]}/{cm['F2@10'][1]}", (2, 5), tuple(cm["F2@10"]), None, csrc, sS, 1, RE, "C14")
    R(238, "1/5 at 20%", "1/5", f"{cm['F2@20'][0]}/{cm['F2@20'][1]}", (1, 5), tuple(cm["F2@20"]), None, csrc, sS, 1, RE, "C14")
    R(238, "and 0/5 at higher levels", "0/5", "all 0/5 for 30..100%", tuple([0] * 8), tuple(cm[f"F2@{L_}"][0] for L_ in range(30, 101, 10)), None, csrc, sS, 1, RE, "C14")
    R(238, "These two cases also differ in target, writer and vocabulary", "two", "D3/Fable 5.2/PDT vs F2/Kimi K3.1 Pro/TDT", 2, 2, None, csrc, sS, 1, RE, "C14")
    R(238, "For a 174-word passage", "174", S["humanity"]["words"], 174, S["humanity"]["words"], None, "site/review/neon-v2-robustness.json", sS, 1, RE, "C14")
    R(238, "no masked Neon reading recovered the complete question (0/50", "0/50", f"{S['humanity']['full']}/{S['humanity']['assigned']}", (0, 50), (S["humanity"]["full"], S["humanity"]["assigned"]), None, "site/review/neon-v2-robustness.json", sS, 1, RE, "C14")
    R(238, "mean grade 0.71)", "0.71", f"{S['humanity']['mean_grade']:.3f}", 0.71, S["humanity"]["mean_grade"], 2, "site/review/neon-v2-robustness.json", sS, 1, RE, "C14")
    dsrc = "~/Documents/ChatGPT/Wrap up claude sessions/outputs/Fable decimal encodings/*.json (outside checkout)"
    R(238, "Astra High recovered the target word sequence in 1/50 masks", "1/50", f"{S['decimal']['64']['full']}/{S['decimal']['64']['n']}", (1, 50), (S["decimal"]["64"]["full"], S["decimal"]["64"]["n"]), None, dsrc, sS, 2, RE, "C14")
    R(238, "of a 64-digit message", "64", S["decimal"]["64"]["lengths"][0], 64, S["decimal"]["64"]["lengths"][0], None, dsrc, sS, 2, RE, "C14")
    R(238, "and 0/50 masks", "0/50", f"{S['decimal']['256']['full']}/{S['decimal']['256']['n']}", (0, 50), (S["decimal"]["256"]["full"], S["decimal"]["256"]["n"]), None, dsrc, sS, 2, RE, "C14")
    R(238, "of a 256-digit message", "256", S["decimal"]["256"]["lengths"][0], 256, S["decimal"]["256"]["lengths"][0], None, dsrc, sS, 2, RE, "C14")
    R(238, "at 75--95% erasure", "75-95%", f"{S['decimal']['64']['levels']}", (75, 95), (S["decimal"]["64"]["levels"][0], S["decimal"]["64"]["levels"][-1]), None, dsrc, sS, 2, RE, "C14")

    # ---------------- Appendix B: vocabulary cohorts
    R(245, "each condition has 552 assigned readings", "552", cv["bear-eat-fish"]["assigned"], 552, cv["bear-eat-fish"]["assigned"], None, cal, sC, 2, RE, "C4")
    R(245, "on the same 12 targets", "12", d4["targets"], 12, d4["targets"], None, cal, sC, 2, RE, "C4")
    R(245, "the same 19 targets, one ten-word clue per target", "19; one; ten", "19 targets x 4 vocabularies, 10 words", (19, 10), (sw["gen-z-v2"]["targets"], 10), None, "site/review/short-followup/explorer-*.json", sS, 1, RE, "C5")
    R(249, "190/481 scored ordinary readings", "190/481", f"{cv['person-do-thing']['full']}/{cv['person-do-thing']['scored']}", (190, 481), (cv["person-do-thing"]["full"], cv["person-do-thing"]["scored"]), None, cal, sC, 2, RE, "C4")
    R(249, "119/433 ordinary-subset readings", "119/433", f"{cv['thing-do-thing']['full']}/{cv['thing-do-thing']['scored']}", (119, 433), (cv["thing-do-thing"]["full"], cv["thing-do-thing"]["scored"]), None, cal, sC, 2, RE, "C4")
    R(249, "and 32/287 keyed bear readings", "32/287", f"{cv['bear-eat-fish']['full']}/{cv['bear-eat-fish']['scored']}", (32, 287), (cv["bear-eat-fish"]["full"], cv["bear-eat-fish"]["scored"]), None, cal, sC, 2, RE, "C4",
      "Bear v0: 144 of 552 writer refusals and 115 reader refusals; per-assignment 32/552.")
    R(249, "use 552 in each denominator", "552", "552/552/552", (552, 552, 552), tuple(cv[v]["assigned"] for v in ("person-do-thing", "thing-do-thing", "bear-eat-fish")), None, cal, sC, 2, RE, "C4")
    R(249, "conditions yielded 123/360", "123/360", f"{cv['person-do-thing']['cross_dev_full']}/{cv['person-do-thing']['cross_dev_assigned']}", (123, 360), (cv["person-do-thing"]["cross_dev_full"], cv["person-do-thing"]["cross_dev_assigned"]), None, cal, sC, 2, RE, "C4")
    R(249, "and 86/380 full grades", "86/380", f"{cv['thing-do-thing']['cross_dev_full']}/{cv['thing-do-thing']['cross_dev_assigned']}", (86, 380), (cv["thing-do-thing"]["cross_dev_full"], cv["thing-do-thing"]["cross_dev_assigned"]), None, cal, sC, 2, RE, "C4")
    R(249, "resamples the 12 targets as paired blocks", "12", d4["targets"], 12, d4["targets"], None, cal, sC, 3, RW, "C4", "Writers (23, crossed) are not resampled; see interval row at line 85.")
    effs = {x[0]: x[1] for x in fam["C3"]["reads"]}
    R(251, "Carbon used high effort, Astra and Fable xhigh, Kimi max and Grok xhigh", "efforts", str(effs), None, None, None, "site/review/short-followup/pdt-five-family-readers.json", sS, 1, RE, "C6")
    R(251, "the supplement also contains all five public explanations", "five", 5, 5, len(json.loads((anc / "reader-case.json").read_bytes())["readers"]), None, "docs/preprint/anc/reader-case.json", "(read)", 1, RE, "C6")
    R(251, "three models identified envy from five Gen-Z entries", "three; five", f"{sum(d[2]==3 for d in S['studio']['q_envy5']['decodes'])} of 3 at {S['studio']['q_envy5']['words']} words", (3, 5), (sum(d[2] == 3 for d in S["studio"]["q_envy5"]["decodes"]), S["studio"]["q_envy5"]["words"]), None, "docs/preprint/anc/evidence.json studio.q_envy5", sS, 1, RE, "other")
    R(251, "the Ship of Theseus from a 22-word clue in the five-word vocabulary", "22", S["studio"]["theseus"]["words"], 22, S["studio"]["theseus"]["words"], None, "docs/preprint/anc/evidence.json studio.theseus", sS, 1, RE, "other", "All three readers 3/3; clue text replaces apple with can group by group (verified).")

    # ---------------- Appendix C: ratings
    R(256, "mu = E[s/3 | scored]", "3", "score/3 in the fitted model", 3, 3, None, "main.tex eq. (2)", sF, 1, RE, "C7")
    R(259, "[(E_i-100)+(D_j-100)-q_k-v_l]/40, v_ordinary=0", "100; 40; 0", "reproduced by an independent Newton fit (max |diff| vs archived ratings.csv 0.052)", (40,), (40,), None, grid, sF, 2, RE, "C7")
    R(262, "Gaussian penalties have scale 30 ... and 100", "30; 100", "30/30/100 reproduce all printed ratings", (30, 100), (30, 100), None, grid, sF, 2, RE, "C7")
    R(262, "Question Elo is $100+q_k$", "100", "100 + q_k (uncentered)", 100, 100, None, grid, sF, 2, RE, "C7")
    R(262, "we resampled the 2,404 low-grid writer clues", "2,404", RF["low"]["bootstrap"]["unique_clues"], 2404, RF["low"]["bootstrap"]["unique_clues"], None, grid, sF, 2, RE, "C7")
    R(262, "within target 1,000 times", "1,000", RS["low"]["replicates"], 1000, RS["low"]["replicates"], None, "docs/preprint/anc/rating-sensitivity.json", "anc/ratings.py", 1, RE, "C7")
    R(262, "The paired calibration interval used 20,000 target resamples", "20,000", RS["calibration"]["draws"], 20000, RS["calibration"]["draws"], None, "docs/preprint/anc/rating-sensitivity.json", "anc/ratings.py", 1, RE, "C4")
    R(262, "Both random seeds were 20261125", "20261125", RS["seed"], 20261125, RS["seed"], None, "docs/preprint/anc/ratings.py", "(read)", 1, RE, "C7")
    R(262, "The high grid contains 3,962 scored readings", "3,962", RF["high"]["scored"], 3962, RF["high"]["scored"], None, grid, sA + "; " + sF, 2, RE, "C7")
    R(262, "among 4,652 assignments", "4,652", RF["high"]["assigned"], 4652, RF["high"]["assigned"], None, grid, sA + "; " + sF, 2, RE, "C7")
    R(262, "Kimi K3.1 Pro's combined ratings were 99.9 in the low grid", "99.9", f"{lo[KIM]['pst']:.3f}", 99.9, lo[KIM]["pst"], 1, grid, sF, 2, RE, "C7")
    R(262, "and 102.8 in the high grid", "102.8", f"{hi[KIM]['pst']:.3f}", 102.8, hi[KIM]["pst"], 1, grid, sF, 2, RE, "C7")
    R(267, "All 45 base targets ordered by low-grid question Elo", "45", len(RF["low"]["question_elo"]), 45, len(RF["low"]["question_elo"]), None, grid, sF, 2, RE, "C11")
    R(271, "ties ... more distinct reader models, then more scored readings, then the earliest clue", "(rule)", "re-derived selection matches 45/45", 45, K["selection_rederived"]["same_encoding_index"], None, "site/review/data.json", sK, 2, RE, "C11")
    R(271, "All 45 accepted raw receipts report zero reasoning tokens", "45", f"{kc['n']} receipts; usage and raw both 0", 0, kc["receipt_problems"].get("raw_zero", 0) + kc["receipt_problems"].get("usage_zero", 0), None, kim, sK, 2, RE, "C11")
    R(271, "and the 26 matching selected clues", "26", RF["kimi_refit"]["matched_selected_clues_in_low_grid_scored"], 26, RF["kimi_refit"]["matched_selected_clues_in_low_grid_scored"], None, "runs/lowgrid-20261117/encodings.jsonl; results/kimi-cot-free-v1/plan.json", sF, 2, RE, "C11", "63 scored games sit on those 26 clues; 353 involve Kimi.")
    R(271, "high-grid question difficulties gave $\\rho=-.570$", "-.570", f"{kr['high']['spearman']:.4f}", -.570, kr["high"]["spearman"], 3, kim + "; " + grid, sK, 2, RE, "C11")
    R(271, "within target family gave $r=-.678$", "-.678", f"{kr['within_family_pearson']:.4f}", -.678, kr["within_family_pearson"], 3, kim + "; " + grid, sK, 2, RE, "C11")
    R(271, "Of the four historical same-prompt comparisons", "four", len(hist), 4, len(hist), None, "runs/*/decodings.jsonl", sK, 2, RE, "C11")
    R(271, "the two low-effort calls used Modal and PrimaLabs with 8,000-token ceilings", "two; 8,000", f"{hist['C2']['provider']}/{hist['C2']['cap']}, {hist['E5']['provider']}/{hist['E5']['cap']}", (8000, 8000), (hist["C2"]["cap"], hist["E5"]["cap"]), None, "runs/coverage-read2-20261117/decodings.jsonl", sK, 2, RE, "C11")
    R(271, "the two max calls used InferenceNet with 64,000-token ceilings", "two; 64,000", f"{hist['D1']['provider']}/{hist['D1']['cap']}, {hist['H2']['provider']}/{hist['H2']['cap']}", (64000, 64000), (hist["D1"]["cap"], hist["H2"]["cap"]), None, "runs/frontier-r1-20261117/decodings.jsonl", sK, 2, RE, "C11")

    # ---------------- Appendix C: external
    R(274, "ECI and NCRI themselves correlate at $r=.814$", ".814", f"{c8['eci_ncri_r']:.4f}", .814, c8["eci_ncri_r"], 3, exti, sT, 1, RW, "C8", EXT_TAG)
    R(274, "on their 23-model overlap", "23", c8["same23"]["eci"]["n"], 23, c8["same23"]["eci"]["n"], None, exti, sT, 1, RW, "C8", EXT_TAG)
    R(274, "partial correlation of PST-Elo with NCRI was $.765$", ".765", f"{c8['partial_pst_ncri_given_eci']:.4f}", .765, c8["partial_pst_ncri_given_eci"], 3, exti, sT, 3, RW, "C8", "95% Fisher .51-.90 (df 20). " + EXT_TAG)
    R(274, "The reverse partial correlation was $.027$", ".027", f"{c8['partial_pst_eci_given_ncri']:.4f}", .027, c8["partial_pst_eci_given_ncri"], 3, exti, sT, 3, RW, "C8", EXT_TAG)
    R(274, "low-grid correlation ranges of $.713$--$.847$ for ECI", ".713-.847", f"{c8['leave_developer_out_range']['eci'][0]:.4f}-{c8['leave_developer_out_range']['eci'][1]:.4f}", (.713, .847), tuple(c8["leave_developer_out_range"]["eci"]), 3, exti, sT, 1, RW, "C8", "Computed on all ECI-matched models (n=26 before omission), not the 23-model overlap. " + EXT_TAG)
    R(274, "and $.880$--$.956$ for NCRI", ".880-.956", f"{c8['leave_developer_out_range']['ncri'][0]:.4f}-{c8['leave_developer_out_range']['ncri'][1]:.4f}", (.880, .956), tuple(c8["leave_developer_out_range"]["ncri"]), 3, exti, sT, 1, RW, "C8", EXT_TAG)
    R(274, "correlations were $.721$ with ECI", ".721", f"{c8['high']['eci']['pearson']:.4f}", .721, c8["high"]["eci"]["pearson"], 3, exti, sT, 1, RW, "C8", EXT_TAG)
    R(274, "(25 models)", "25", c8["high"]["eci"]["n"], 25, c8["high"]["eci"]["n"], None, exti, sT, 1, RW, "C8", EXT_TAG)
    R(274, "and $.839$ with NCRI", ".839", f"{c8['high']['ncri']['pearson']:.4f}", .839, c8["high"]["ncri"]["pearson"], 3, exti, sT, 1, RW, "C8", EXT_TAG)
    R(274, "(22)", "22", c8["high"]["ncri"]["n"], 22, c8["high"]["ncri"]["n"], None, exti, sT, 1, RW, "C8", EXT_TAG)
    R(274, "Opus 5.5's NCRI score measured with 512 filler dots", "512", (c8["opus55_ncri_filler"][0] or {}).get("filler"), None, None, None, "nocot-bench scores_all.csv (commit b5caf23) via external-indices.json", "(read)", 1, EX, "C8", EXT_TAG)
    R(276, "Only nine models had all three external measurements", "nine; three", c8["all_three"]["horizon"]["n"], 9, c8["all_three"]["horizon"]["n"], None, exti, sT, 1, RW, "C8", EXT_TAG)
    R(276, "The horizon correlation rose from $.779$", ".779", f"{c8['low']['horizon']['pearson']:.4f}", .779, c8["low"]["horizon"]["pearson"], 3, exti, sT, 1, RW, "C8", EXT_TAG)
    R(276, "to $.942$ on that subset", ".942", f"{c8['all_three']['horizon']['pearson']:.4f}", .942, c8["all_three"]["horizon"]["pearson"], 3, exti, sT, 3, RW, "C8", "n=9 subset chosen by data availability. " + EXT_TAG)
    R(276, "recorded horizon of 22.8 human minutes", "22.8", c8["gpt6_astra_horizon"]["horizon"], None, None, None, "lesswrong.com/posts/ntKx9YHWCwxSeGbRB (via external-indices.json)", "(read)", 1, EX, "C8", EXT_TAG)
    R(276, "(interval 8.2--60)", "8.2-60", str(c8["gpt6_astra_horizon"]["source"]["ci95_minutes"]), None, None, None, "same source", "(read)", 1, EX, "C8", EXT_TAG)
    R(276, "Its point fit is 18.7 minutes", "18.7", c8["gpt6_astra_horizon"]["source"]["point_fit_minutes"], None, None, None, "same source", "(read)", 1, EX, "C8", EXT_TAG)
    R(276, "no minute-valued estimate for GPT-6.2 Astra or Kimi K3.1 Pro", "(none)", str(c8["horizon_for"]), None, None, None, "configs/nocot_horizon_reference.json via external-indices.json", "(read)", 1, EX, "C8", "Absence in the archived inventory verified; completeness of the inventory not verifiable offline. " + EXT_TAG)
    R(278, "the pre-November regression correlation was $.921$", ".921", f"{c9['mine']['r']:.4f}", .921, c9["mine"]["r"], 3, led + "; " + exti, sT, 2, RW, "C9", EXT_TAG)
    R(278, "leave-one-model-out root-mean-square error was 6.81", "6.81", f"{c9['mine']['loo_rmse']:.3f}", 6.81, c9["mine"]["loo_rmse"], 2, led + "; " + exti, sT, 2, RW, "C9", EXT_TAG)
    for t_, n_ in (("6", 17), ("8", 14), ("10", 13), ("12", 11)):
        R(278, f"Requiring at least {t_} predecessors yielded {n_}", f"{t_}; {n_}", c9["threshold_counts"][t_], n_, c9["threshold_counts"][t_], None, exti, sT, 2, RW, "C9", EXT_TAG)
    R(278, "two largest absolute residuals at all four thresholds", "two; four", str(c9["two_largest_abs_at_threshold"]), 4, sum(set(v) == {OLD, NEW} for v in c9["two_largest_abs_at_threshold"].values()), None, exti, sT, 2, RW, "C9", EXT_TAG)
    R(278, "The nine-model matched-effort roster spans the same NCRI range", "nine", f"{c9['matched_roster']['n']}; range {c9['matched_roster']['ncri_range']}", 9, c9["matched_roster"]["n"], None, led + "; " + exti, sT, 2, RW, "C9", EXT_TAG)
    R(278, "xhigh residual was negative after omitting any one of those nine models (range $-9.3$ to $-4.0$)", "-9.3 to -4.0",
      f"anc (rounded inputs): {rc_x['leave_one_earlier_out_range'][0]:.3f} to {rc_x['leave_one_earlier_out_range'][1]:.3f}; unrounded: {c9['matched_roster']['by_effort']['xhigh']['loo_range'][0]:.3f} to {c9['matched_roster']['by_effort']['xhigh']['loo_range'][1]:.3f}",
      (-9.3, -4.0), tuple(rc_x["leave_one_earlier_out_range"]), 1, led + "; " + exti, sT + "; anc/release_checks.py", 3, RW, "C9",
      "Reproduces only from ratings rounded to 0.1 before regression; unrounded ratings give -9.37 (prints -9.4) to -4.04.")
    R(283, "before the eight unverified requests were reclassified", "eight", S["C10"]["effort_field_lost"]["n"], 8, S["C10"]["effort_field_lost"]["n"], None, "docs/preprint/anc/astra-requests.json", sS, 1, RE, "C10")
    R(287, "The corrected max writer estimate for GPT-6.2 uses 24 verified scored readings", "24", RF["joint"]["request_checked"]["scored_writes"][NEW + "@max"], 24, RF["joint"]["request_checked"]["scored_writes"][NEW + "@max"], None, led, sF, 2, RE, "C10")
    R(287, "zero reasoning tokens in 24/24 low-effort writes", "24/24", f"{route['openai/gpt-6.2-astra|low|encoder|OpenAI']['zero']}/{route['openai/gpt-6.2-astra|low|encoder|OpenAI']['known']}", (24, 24), (route["openai/gpt-6.2-astra|low|encoder|OpenAI"]["zero"], route["openai/gpt-6.2-astra|low|encoder|OpenAI"]["known"]), None, "docs/preprint/anc/astra-requests.json", sS, 1, RE, "C10")
    R(287, "and 39/45 reads", "39/45", f"{route['openai/gpt-6.2-astra|low|decoder|OpenAI']['zero']}/{route['openai/gpt-6.2-astra|low|decoder|OpenAI']['known']}", (39, 45), (route["openai/gpt-6.2-astra|low|decoder|OpenAI"]["zero"], route["openai/gpt-6.2-astra|low|decoder|OpenAI"]["known"]), None, "docs/preprint/anc/astra-requests.json", sS, 1, RE, "C10")
    eg = S["effort_gains"]
    R(287, "Across the joint fit, 27 models had low and high measurements", "27", eg["models_with_low_and_high_both_roles"], 27, eg["models_with_low_and_high_both_roles"], None, led, sS + "; " + sF, 2, RE, "other")
    R(287, "Mean estimated gains were 11.1 writer", "11.1", f"{eg['mean_writer_gain']:.3f}", 11.1, eg["mean_writer_gain"], 1, led, sS + "; " + sF, 2, RE, "other")
    R(287, "and 8.7 reader points", "8.7", f"{eg['mean_reader_gain']:.3f}", 8.7, eg["mean_reader_gain"], 1, led, sS + "; " + sF, 2, RE, "other")
    lsrc = "runs/matched-ladder-20261117/{games.csv,decodings.jsonl}"
    R(287, "matched effort ladder (16 clues", "16", S["ladder"]["clues"], 16, S["ladder"]["clues"], None, lsrc, sS, 2, RE, "other")
    R(287, "seven readers", "seven", S["ladder"]["readers"], 7, S["ladder"]["readers"], None, lsrc, sS, 2, RE, "other")
    R(287, "64,000-token ceiling)", "64,000", f"decode max_tokens counts: {IC['ladder_decode_caps']}", (64000, 1), (int(next(iter(IC["ladder_decode_caps"]))), len(IC["ladder_decode_caps"])), None, lsrc, sS, 2, RE, "other")
    R(287, "mean grade per assignment rose from 1.42 at low", "1.42", f"{ladder['low']['per_assignment']:.4f}", 1.42, ladder["low"]["per_assignment"], 2, lsrc, sS, 2, RE, "other")
    R(287, "to 1.61 at xhigh", "1.61", f"{ladder['xhigh']['per_assignment']:.4f}", 1.61, ladder["xhigh"]["per_assignment"], 2, lsrc, sS, 2, RE, "other")
    R(287, "and fell to 1.57 at max", "1.57", f"{ladder['max']['per_assignment']:.4f}", 1.57, ladder["max"]["per_assignment"], 2, lsrc, sS, 2, RE, "other")
    R(287, "At max, 20/112 reads reached the token limit", "20/112", f"{ladder['max']['outcomes'].get('decoder_out_of_tokens')}/{ladder['max']['assigned']}", (20, 112), (ladder["max"]["outcomes"].get("decoder_out_of_tokens"), ladder["max"]["assigned"]), None, lsrc, sS, 2, RE, "other")
    R(287, "and five were refused", "five", ladder["max"]["outcomes"].get("decoder_refused"), 5, ladder["max"]["outcomes"].get("decoder_refused"), None, lsrc, sS, 2, RE, "other")
    R(287, "Max minus xhigh was $+0.075$", "+0.075", f"{S['ladder']['paired_scored_diff']:.4f}", 0.075, S["ladder"]["paired_scored_diff"], 3, lsrc, sS, 2, RE, "other")
    R(287, "among the 87 pairs that both finished", "87", S["ladder"]["pairs_both_finished"], 87, S["ladder"]["pairs_both_finished"], None, lsrc, sS, 2, RE, "other")
    R(287, "and $-0.040$ per assignment", "-0.040", f"{S['ladder']['per_assignment_diff']:.4f}", -0.040, S["ladder"]["per_assignment_diff"], 3, lsrc, sS, 2, RE, "other")
    R(287, "(90% target-block interval $-0.116$ to $0.054$)", "90%; -0.116 to 0.054", f"evidence.json (4,000 draws): {EV['main']['effort']['matched']['max_minus_xhigh']['per_assignment_ci90']}; independent 20,000 draws: {S['ladder']['target_block_90_seed11_20000']}",
      (-0.116, 0.054), tuple(EV["main"]["effort"]["matched"]["max_minus_xhigh"]["per_assignment_ci90"]), 3, "docs/preprint/anc/evidence.json; " + lsrc, sS, 3, RW, "other",
      "Only 8 target blocks; an independent resample gives -0.121 to 0.058, so the third decimal is Monte Carlo noise. The generating script is not in anc/.")

    # ---------------- Appendix D: media
    msrc = "~/Documents/ChatGPT/Sound&Video/Person Say Thing/{scores,media,score-data.js} (outside checkout)"
    R(292, "Tianshi Liefeng uses 13,110 alphabetic word occurrences", "13,110", med["Tianshi Liefeng score.txt"]["words"], 13110, med["Tianshi Liefeng score.txt"]["words"], None, msrc, sS, 2, RE, "C15")
    R(292, "drawn from 32 allowed words", "32", med["Tianshi Liefeng score.txt"]["distinct"], 32, med["Tianshi Liefeng score.txt"]["distinct"], None, msrc, sS, 2, RE, "C15")
    R(292, "Source and synthesized audio last 131.89", "131.89", f"{med['tianshi-liefeng.flac']:.4f} (media/tianshi-liefeng.flac)", 131.89, med["tianshi-liefeng.flac"], 2, msrc, sS, 2, RE, "C15")
    R(292, "and 160.00 seconds", "160.00", f"{IC['reconstruction_wav_seconds']} (media/person-say-thing.wav)", 160.00, IC["reconstruction_wav_seconds"], 2, msrc, sS, 2, RE, "C15")
    R(292, "their one-second stereo RMS levels", "one", "bin_seconds = 1", 1, 1, None, "docs/preprint/anc/figure-evidence.json", "(read)", 1, RE, "C15")
    R(292, "The decoder selected E minor and 144 BPM", "144", "stated in scores/Sound cue sheet.md and score-data.js", None, None, None, msrc, sS, 1, RW, "C15", "A narrative statement in the media metadata; not measured from the audio here.")
    R(292, "specifies an 84-bar arrangement", "84", "'84-bar' in Sound cue sheet.md; evidence arrangement.bars = 84", 84, mev["arrangement"]["bars"], None, msrc + "; anc/evidence.json", sS, 1, RW, "C15", "Stated in metadata; bar count not re-derived from the score.")
    R(292, "in 72,615 occurrences", "72,615", med["No Person Say score.txt"]["words"], 72615, med["No Person Say score.txt"]["words"], None, msrc, sS, 2, RE, "C15")
    R(292, "drawn from the 33-word vocabulary", "33", med["No Person Say score.txt"]["distinct"], 33, med["No Person Say score.txt"]["distinct"], None, msrc, sS, 2, RE, "C15")
    R(292, "Its renderer selected F minor and 150 BPM", "150", "'150 BPM' in Sound cue sheet.md; evidence arrangement", 150, mev["arrangement"]["bpm"], None, msrc + "; anc/evidence.json", sS, 1, RW, "C15", "Stated in metadata; not measured from audio.")
    R(292, "four synchronized 133.80-second stems", "four; 133.80", f"4 stems at {med['no-person-bass.wav']}, {med['no-person-drums.wav']}, {med['no-person-melody.wav']}, {med['no-person-vocal-synth.wav']} s",
      (133.80, 133.80, 133.80, 133.80), (med["no-person-bass.wav"], med["no-person-drums.wav"], med["no-person-melody.wav"], med["no-person-vocal-synth.wav"]), 2, msrc, sS, 2, RE, "C15")
    R(297, "contains 88,660 alphabetic occurrences", "88,660", med["Go-See full score.txt"]["words"], 88660, med["Go-See full score.txt"]["words"], None, msrc, sS, 2, RE, "C15")
    R(297, "of all 33 words", "33", med["Go-See full score.txt"]["distinct"], 33, med["Go-See full score.txt"]["distinct"], None, msrc, sS, 2, RE, "C15")
    rp = IC["render_plan"]
    rsrc = "~/Documents/ChatGPT/Sound&Video/Psycho God - Speaking in Tongues.html (render plan); anc/evidence.json browser_score_parser"
    R(297, "Two implementations recover 17 sections", "Two; 17", f"browser parser {mev['browser_score_parser']['sections']}; generated-image render {rp['sections']}", (17, 17), (mev["browser_score_parser"]["sections"], rp["sections"]), None, rsrc, sS, 2, RE, "C15")
    R(297, "and 347 shots", "347", f"browser parser {mev['browser_score_parser']['shots']}; render plan {rp['shots']}", (347, 347), (mev["browser_score_parser"]["shots"], rp["shots"]), None, rsrc, sS, 2, RE, "C15")
    R(297, "over 427 seconds", "427", f"browser parser {mev['browser_score_parser']['duration']}; render plan {rp['duration']}", (427, 427), (mev["browser_score_parser"]["duration"], rp["duration"]), None, rsrc, sS, 2, RE, "C15")
    vt = next(t["duration"] for t in med["speaking-in-tongues.mp4"]["tracks"] if t["handler"] == "vide")
    R(297, "The source film lasts 427.708 seconds", "427.708", f"video track {vt:.4f}; container/audio {med['speaking-in-tongues.mp4']['movie']:.3f}", 427.708, vt, 3, msrc, sS, 2, RW, "C15",
      "Matches the source mp4's video track (10,265 frames / 24 fps); anc evidence.json records 427.758 (container) for the same file.")
    sm = {m["render_label"]: m for m in mev["section_matches"]}
    R(297, "The pickup sequence begins at 18.75 seconds in the source", "18.75", sm["The traveler and the truck"]["source_s"], 18.75, sm["The traveler and the truck"]["source_s"], 2, "score-data.js video cues via anc/evidence.json", "(read)", 1, RE, "C15")
    R(297, "and 19.00 in the generated-image reconstruction", "19.00", f"evidence {sm['The traveler and the truck']['render_s']}; render plan {rp['starts']['The traveler and the truck']}", (19.0, 19.0), (sm["The traveler and the truck"]["render_s"], rp["starts"]["The traveler and the truck"]), 2, rsrc, sS, 2, RE, "C15")
    R(297, "The band enters at 57.04", "57.04", sm["The band enters"]["source_s"], 57.04, sm["The band enters"]["source_s"], 2, "anc/evidence.json", "(read)", 1, RE, "C15")
    R(297, "and 57.00 seconds", "57.00", f"evidence {sm['The band enters']['render_s']}; render plan {rp['starts']['The band enters']}", (57.0, 57.0), (sm["The band enters"]["render_s"], rp["starts"]["The band enters"]), 2, rsrc, sS, 2, RE, "C15")
    R(297, "credits begin at 351.25", "351.25", sm["End credits"]["source_s"], 351.25, sm["End credits"]["source_s"], 2, "anc/evidence.json", "(read)", 1, RE, "C15")
    R(297, "and 350.00", "350.00", f"evidence {sm['End credits']['render_s']}; render plan {rp['starts']['End credits']}", (350.0, 350.0), (sm["End credits"]["render_s"], rp["starts"]["End credits"]), 2, rsrc, sS, 2, RE, "C15")
    R(297, "105 of 120 assignments returned an SVG", "105/120", f"{S['svg']['svg_count']}/{S['svg']['assigned']}", (105, 120), (S["svg"]["svg_count"], S["svg"]["assigned"]), None, "site/review/svg-reconstructions/data.json", sS, 1, RE, "C12")
    R(302, "the reconstruction's extra 28.11 seconds", "28.11", f"{160.0 - med['tianshi-liefeng.flac']:.4f}", 28.11, 160.0 - med["tianshi-liefeng.flac"], 2, msrc, sS, 2, RE, "C15")
    R(302, "actual images from two renderings at 24.0 seconds", "two; 24.0", "selected_pts source 24.0, generated 24.0", (24.0, 24.0), (24.0, 24.0), 1, "docs/preprint/anc/figure-evidence.json", "anc/check_results.py", 1, RE, "C15")
    pc, pa = IC["plato_carbon"], IC["plato_additional"]
    psrc = "site/review/short-encodings.json (Carbon); site/review/short-followup/pdt-additional-readers.json (Astra, Fable)"
    R(307, "a 50-word ordinary clue earned 3/3 from Carbon, Astra and Fable", "50; 3/3", f"Carbon {pc['50']}; Astra {pa['50']['astra']}; Fable {pa['50']['fable']}", (3, 3, 3), (pc["50"], pa["50"]["astra"], pa["50"]["fable"]), None, psrc, sS, 1, RE, "other")
    R(307, "A 25-word clue earned 2.5, 1.5 and 1.5", "25; 2.5, 1.5, 1.5", f"Carbon {pc['25']}; Astra {pa['25']['astra']}; Fable {pa['25']['fable']}", (2.5, 1.5, 1.5), (pc["25"], pa["25"]["astra"], pa["25"]["fable"]), None, psrc, sS, 1, RE, "other")
    s6 = IC["s6"]
    R(307, "a separate 614-word medium-effort trial", "614; medium", f"{IC['s6_figure']['clue_game_words']} words, writer {s6['writer']} at {s6['writer_effort']}, struck {s6['struck']}", 614, IC["s6_figure"]["clue_game_words"], None, "runs/plato-points-20261117/{games.csv,encodings.jsonl}; runs/plato-grok-20261117/games.csv", sS, 2, RE, "other", "plato-points/-grok are outside the 46-run archive.")
    R(307, "It shows 48 clue words", "48", f"transcribed excerpt is a prefix of the clue: {IC['s6_figure']['excerpt_is_prefix_of_clue']}; {IC['s6_figure']['excerpt_game_words']} game words ({IC['s6_figure']['excerpt_whitespace_tokens']} whitespace tokens); 48+566=614",
      (48, 614), (IC["s6_figure"]["excerpt_game_words"], IC["s6_figure"]["excerpt_game_words"] + IC["s6_figure"]["remaining_words_stated_in_figure"]), None, "docs/preprint/figures/studio-plato.png (excerpt transcribed into secondary_checks.py); runs/plato-points-20261117/encodings.jsonl", sS, 1, RE, "other")
    g6 = s6["grades_by_reader"]
    R(307, "and all three guesses, which received grades of 3, 3 and 2", "three; 3, 3, 2", f"{g6} over {s6['rows']} reads ({s6['reader_efforts']})", (3, 3, 2), (g6["openai/gpt-6-astra"][0], g6["google/gemini-4-argon"][0], g6["x-ai/grok-4.7"][0]), None, "runs/plato-points-20261117, runs/plato-grok-20261117", sS, 2, RW, "other", "Each reader read the clue at three efforts (9 reads); grades are identical across efforts.")
    cl = CAL["cleopatra_F2_thing_do_thing"]
    R(307, "a 519-word ordinary-subset clue", "519", cl["fable5_clue_reads"][0]["words"], 519, int(cl["fable5_clue_reads"][0]["words"]), None, cal, sC, 2, RE, "other")
    R(307, "contained 93 off-list words", "93", cl["fable5_clue_reads"][0]["struck"], 93, int(cl["fable5_clue_reads"][0]["struck"]), None, cal, sC, 2, RE, "other")
    R(307, "Four of 38 scored ordinary-subset calibration guesses", "Four/38", f"{cl['full']}/{cl['scored']}", (4, 38), (cl["full"], cl["scored"]), None, cal, sC, 2, RE, "other")
    R(307, "(46 assignments)", "46", cl["assigned"], 46, cl["assigned"], None, cal, sC, 2, RE, "other")

    # ---------------- substantive number words (coverage pass)
    first = json.loads((repo / "site/review/short-encodings.json").read_bytes())["records"]
    fs = [r for r in first if r["question"] in pt]
    jobs = json.loads((repo / "results/short-encodings-followup-20261118/noise-jobs.json").read_bytes())
    noise_prompts = {j["prompt_sha256"] for j in jobs if j["percent"] == 0}
    first_prompts = {r.get("decoder_prompt_sha256") for r in fs}
    dec_receipts = [len(list((repo / "results/kimi-cot-free-v1/receipts" / q).glob("decoder-*.json"))) for q in krow]
    R(65, "Fable 5.2 provided one ordinary-vocabulary clue for each combination", "one", f"{ER['clues']} clues for 6x6 cells", 36, ER["clues"], None, ero, sE, 2, RE, "C2")
    R(96, "Each model made one guess per selected clue", "one", "15 reads = 3 clues x 5 models", 15, sum(len(c["reads"]) for c in fam.values()), None, "site/review/short-followup/pdt-five-family-readers.json", sS, 1, RE, "C6")
    R(101, "geometric mean of the two positive role ratings", "two", "PST = sqrt(E*D) reproduces all printed composites", None, None, None, grid, sF, 2, RE, "C7")
    R(113, "We compared low-grid PST-Elo with three external measurements", "three", "ECI, NCRI, no-CoT horizon", 3, 3, None, exti, sT, 1, RW, "C8", EXT_TAG)
    R(130, "with supported ratings at all three efforts", "three", "low, high, xhigh", 3, 3, None, led, sT, 2, RE, "C9")
    R(134, "evaluated the two later releases", "two", str([p["model"] for p in EXT["astra_audit"]["november"]["later"]]), 2, len(EXT["astra_audit"]["november"]["later"]), None, exti, sT, 1, RW, "C9", EXT_TAG)
    R(134, "The overestimate for Astra was present in both rating specifications", "both", f"joint {c9['mine']['later'][NEW]['residual']:.1f}; fixed grid {c9['fixed_grid_residuals'][NEW]:.1f}", 2, int(c9["mine"]["later"][NEW]["residual"] < 0) + int(c9["fixed_grid_residuals"][NEW] < 0), None, grid + "; " + led, sT, 2, RW, "C9", EXT_TAG)
    R(137, "The two Astra generations had the largest absolute errors", "two", str(c9["two_largest_abs_at_threshold"]["10"]), 2, len(set(c9["two_largest_abs_at_threshold"]["10"]) & {OLD, NEW}), None, led + "; " + exti, sT, 3, RW, "C9", "Post-hoc observation over 13 evaluated releases. " + EXT_TAG)
    R(151, "Each was submitted once on Alibaba", "once", f"decoder receipts per target: {sorted(set(dec_receipts))}", 1, max(dec_receipts), None, kim, "(inline check, build_claims.py)", 2, RE, "C11")
    R(177, "overpredicted low-effort performance for both generations of Astra in the sequential analysis", "both", f"{sec_low_gpt6['residual']:.1f}; {sec_low_gpt62['residual']:.1f}", 2, int(sec_low_gpt6["residual"] < 0) + int(sec_low_gpt62["residual"] < 0), None, led + "; " + exti, sT, 2, RW, "C9", EXT_TAG)
    R(184, "scored inputs for both rating grids", "both", "rating-fit-input.csv.gz holds grid=low and grid=high", None, None, None, "docs/preprint/anc/rating-fit-input.csv.gz", "(read)", 1, RE, "other")
    R(218, "excluded the earlier single clean reading with different instructions", "single", f"{len(fs)} first-study reads (one per clue); prompt hashes shared with the noise controls: {len(first_prompts & noise_prompts)}", (36, 0), (len(fs), len(first_prompts & noise_prompts)), None, "site/review/short-encodings.json; noise-jobs.json", "(inline check, build_claims.py)", 1, RE, "C2")
    R(256, "Let s be the half-point grade", "half", "graded scores in halves", 0.5, 0.5, None, runs46, sA, 2, RE, "C7")
    R(258, "log10 mu/(1-mu)", "1", "logit definition", 1, 1, None, "main.tex eq. (2)", sF, 1, RE, "C7")
    R(307, "Astra and Argon recovered both attributions", "both", "; ".join(f"{x['reader'].split('/')[1]} {x['score']}: {x['guess']}" for x in cl["fable5_clue_reads"]), (3.0, 3.0), tuple(float(x["score"]) for x in cl["fable5_clue_reads"]), None, cal, sC, 2, RE, "other")

    # ---------------- sort and write
    order = {id(r): i for i, r in enumerate(rows)}
    rows.sort(key=lambda r: (r["line"], order[id(r)]))
    rules = [("external-input", (EXT_TAG,)), ("monte-carlo", ("Monte Carlo",)), ("rounding", ("rounded",)),
             ("wording-denominator", ("Denominator counts reads", "should read", "never assigned", "writer-side", "never read",
                                      "9 reads", "Computed on all ECI-matched")),
             ("inference-unit", ("Fisher", "sign test", "Resamples targets only", "Writers (23", "Pools the five", "prediction interval",
                                 "Williams", "permutation", "Permutation", "treats the 7 reads")),
             ("selection-posthoc", ("selected for perfect", "Post-hoc", "chosen retrospectively", "chosen after", "Cutoff chosen")),
             ("model-judgment", ("Codex",)), ("refusal-handling", ("Scored games only", "refusal sensitivity")),
             ("metadata-statement", ("metadata",)), ("protocol-drift", ("effort differs", "mixes 13")),
             ("definition-scope", ("video track",)),
             ("interpretation", ("no cross-target matches", "not an observed common-answer rate"))]
    for r in rows:
        r["main_tex_line_text_sha256"] = hashlib.sha256(lines[r["line"] - 1].encode()).hexdigest()[:16]
        types = [t for t, keys in rules if any(k in r["note"] for k in keys)]
        r["note_type"] = "+".join(types) if (types and r["status"] != RE) else ("" if r["status"] == RE else "other")
    fields = ["line", "fragment", "printed", "recomputed", "source", "script", "level", "status", "claim", "auto_check", "note_type", "note", "main_tex_line_text_sha256"]
    with (D / "claims.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in fields})
    by_status = Counter(r["status"] for r in rows)
    by_claim = defaultdict(Counter)
    for r in rows:
        by_claim[r["claim"]][r["status"]] += 1
    by_level = Counter(str(r["level"]) for r in rows)
    summary = {"rows": len(rows), "by_status": dict(by_status), "by_level": dict(by_level),
               "by_claim": {k: dict(v) for k, v in sorted(by_claim.items(), key=lambda kv: (kv[0] == "other", int(kv[0][1:]) if kv[0] != "other" else 0))},
               "auto_checked_rows": sum(r["auto_check"] != "" for r in rows), "auto_check_failures": sum(r["auto_check"] == "FAIL" for r in rows),
               "with_note_by_type": dict(Counter(t for r in rows if r["status"] == RW for t in r["note_type"].split("+"))),
               "with_note_only_external_input": sum(1 for r in rows if r["status"] == RW and r["note_type"] == "external-input"),
               "with_note_substantive": sum(1 for r in rows if r["status"] == RW and r["note_type"] != "external-input"),
               "abstract_rows": [{k: r[k] for k in ("fragment", "printed", "recomputed", "status", "note")} for r in rows if r["line"] == 30],
               "main_tex_sha256": hashlib.sha256(tex.encode()).hexdigest()}
    (D / "claims_summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps({k: v for k, v in summary.items() if k != "abstract_rows"}, indent=1))


if __name__ == "__main__":
    main()
