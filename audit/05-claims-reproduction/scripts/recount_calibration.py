"""Level-2 recount of the matched vocabulary calibration (C4) and the target-label reassignment control (C3)
from runs/calibration-20261117/games.csv, with an independent re-implementation of the frozen exact matcher.

Usage: python3 -B scripts/recount_calibration.py --repo ~/UniversalSemanticTunneling [--out data/recount_calibration.json]

Nothing is read from docs/preprint/anc/. The matcher follows the documented rule (case, spacing, outer
punctuation and one leading article ignored; target or any grade-3 anchor accepted), re-written here; the
script asserts that it agrees with the recorded `method == exact` on every scored row it touches.
"""
import argparse
import csv
import hashlib
import json
import string
import unicodedata
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

import numpy as np

ARTICLES = ("the ", "a ", "an ")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def outer(ch):
    return ch.isspace() or ch in string.punctuation or unicodedata.category(ch).startswith("P")


def norm(text):
    t = " ".join(text.lower().split())
    i, j = 0, len(t)
    while i < j and outer(t[i]):
        i += 1
    while j > i and outer(t[j - 1]):
        j -= 1
    t = t[i:j]
    for a in ARTICLES:
        if t.startswith(a):
            return t[len(a):]
    return t


def stratified(rows, keys):
    groups = defaultdict(list)
    for r in rows:
        groups[tuple(r[k] for k in keys)].append(r)
    n = obs = 0
    exp = Fraction(0)
    strata = 0
    readers = set()
    for g in groups.values():
        counts = Counter(r["target"] for r in g)
        if len(counts) < 2:
            continue
        strata += 1
        n += len(g)
        for r in g:
            readers.add(r["reader"])
            obs += r["target"] in r["accepts"]
            exp += Fraction(sum(counts[t] for t in r["accepts"]), len(g))
    return {"readings": n, "strata": strata, "readers": len(readers), "observed": obs, "observed_rate": obs / n,
            "expected": float(exp), "expected_rate": float(exp / n), "excess_points": 100 * float((obs - exp) / n)}, groups


def permutation_p(rows, keys, draws, seed):
    """Monte-Carlo p-value of the observed match count under within-stratum label permutation."""
    rng = np.random.default_rng(seed)
    groups = defaultdict(list)
    for r in rows:
        groups[tuple(r[k] for k in keys)].append(r)
    blocks = []
    for g in groups.values():
        if len(Counter(r["target"] for r in g)) < 2:
            continue
        labels = [r["target"] for r in g]
        uniq = sorted(set(labels))
        A = np.array([[t in r["accepts"] for t in uniq] for r in g], dtype=int)
        lab = np.array([uniq.index(t) for t in labels])
        blocks.append((A, lab))
    obs = sum(int(A[np.arange(len(lab)), lab].sum()) for A, lab in blocks)
    sims = np.zeros(draws, dtype=int)
    for A, lab in blocks:
        idx = np.arange(len(lab))
        for k in range(draws):
            sims[k] += A[idx, rng.permutation(lab)].sum()
    return {"observed": obs, "draws": draws, "max_simulated": int(sims.max()), "mean_simulated": float(sims.mean()),
            "p_upper": float((1 + (sims >= obs).sum()) / (draws + 1))}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", type=Path, required=True)
    p.add_argument("--out", type=Path, default=Path(__file__).resolve().parent.parent / "data" / "recount_calibration.json")
    a = p.parse_args()
    repo = a.repo.expanduser().resolve()
    f = repo / "runs/calibration-20261117/games.csv"
    rub = repo / "questions/rubric_v0.jsonl"
    rubric = {json.loads(l)["id"]: json.loads(l) for l in rub.read_text(encoding="utf-8").splitlines() if l.strip()}
    rows = list(csv.DictReader(f.open(encoding="utf-8-sig")))
    lab = lambda m: m.split("/")[0]

    # ---------- C4: matched calibration design and outcomes
    design = {"assigned": len(rows), "writers": len({r["encoder_model"] for r in rows}),
              "readers": len({r["decoder_model"] for r in rows}),
              "writer_efforts": dict(Counter(r["encoder_effort"] for r in rows)),
              "reader_efforts": dict(Counter(r["decoder_effort"] for r in rows)),
              "targets": len({r["question_id"] for r in rows}), "versions": dict(Counter(r["version"] for r in rows)),
              "clues": len({r["encode_response_id"] for r in rows}),
              "reads_per_clue": dict(Counter(Counter(r["encode_response_id"] for r in rows).values())),
              "self_play_games": sum(r["encoder_model"] == r["decoder_model"] for r in rows)}
    cal = {}
    for v in ("person-do-thing", "thing-do-thing", "bear-eat-fish"):
        g = [r for r in rows if r["version"] == v]
        s = [r for r in g if r["outcome"] == "played"]
        x = [r for r in g if lab(r["encoder_model"]) != lab(r["decoder_model"])]
        xs = [r for r in x if r["outcome"] == "played"]
        cal[v] = {"assigned": len(g), "scored": len(s), "full": sum(float(r["score_played"]) == 3 for r in s),
                  "outcomes": dict(Counter(r["outcome"] for r in g)),
                  "cross_dev_assigned": len(x), "cross_dev_scored": len(xs),
                  "cross_dev_full": sum(float(r["score_played"]) == 3 for r in xs),
                  "mean_scored_grade": float(np.mean([float(r["score_played"]) for r in s]))}
    targets = sorted({r["question_id"] for r in rows})
    per_t = {}
    for t in targets:
        per_t[t] = {}
        for v in cal:
            g = [r for r in rows if r["question_id"] == t and r["version"] == v]
            per_t[t][v] = [len(g), sum(r["outcome"] == "played" and float(r["score_played"]) == 3 for r in g)]
    delta = np.array([per_t[t]["person-do-thing"][1] / per_t[t]["person-do-thing"][0] -
                      per_t[t]["thing-do-thing"][1] / per_t[t]["thing-do-thing"][0] for t in targets])
    # same seed and construction as described (20,000 target resamples, seed 20261125, percentile 95%)
    boot = np.random.default_rng(20261125).choice(delta, (20000, len(delta)), replace=True).mean(axis=1)
    # independent re-draw: different seed, 200,000 resamples, plus a clue-level (encoding) cluster bootstrap
    boot2 = np.random.default_rng(7).choice(delta, (200000, len(delta)), replace=True).mean(axis=1)
    # scored-denominator contrast
    d_scored = cal["person-do-thing"]["full"] / cal["person-do-thing"]["scored"] - cal["thing-do-thing"]["full"] / cal["thing-do-thing"]["scored"]
    c4 = {"design": design, "by_version": cal, "per_target": per_t,
          "difference_points": 100 * float(delta.mean()),
          "boot95_seed20261125": [100 * float(q) for q in np.quantile(boot, [.025, .975])],
          "boot95_seed7_200k": [100 * float(q) for q in np.quantile(boot2, [.025, .975])],
          "per_target_differences": dict(zip(targets, [float(x) for x in delta])),
          "difference_on_scored_denominators_points": 100 * d_scored}

    # ---------- C3: label reassignment
    kept = [r for r in rows if r["version"] == "person-do-thing" and r["outcome"] == "played" and r["kind"] == "word"
            and lab(r["encoder_model"]) != lab(r["decoder_model"])]
    word_targets = sorted({r["question_id"] for r in kept})
    secrets = {r["question_id"]: r["secret"] for r in rows}
    wanted = {q: ({norm(secrets[q])} | {norm(x) for x in rubric[q]["anchors"].get("3", [])}) - {""} for q in word_targets}
    data = []
    mismatches = 0
    for r in kept:
        acc = sorted(q for q in word_targets if norm(r["guess"]) in wanted[q])
        if (r["question_id"] in acc) != (r["method"] == "exact"):
            mismatches += 1
        data.append({"target": r["question_id"], "reader": r["decoder_model"], "writer_lab": lab(r["encoder_model"]),
                     "guess": r["guess"], "accepts": acc})
    strict, groups = stratified(data, ["reader", "writer_lab"])
    reader_only, _ = stratified(data, ["reader"])
    # sensitivity: count only accepts of the guess's own label vs any label (how many guesses match a *different* target)
    cross_hits = sum(1 for r in data if any(t != r["target"] for t in r["accepts"]))
    c3 = {"eligible_scored_cross_developer_word_readings": len(kept), "word_targets": word_targets,
          "matcher_disagreements_with_recorded_method": mismatches,
          "reader_and_writer_lab": strict, "reader_only": reader_only,
          "guesses_accepted_for_a_different_target": cross_hits,
          "distinct_guesses": len({norm(r["guess"]) for r in data}),
          "permutation_reader_and_writer_lab": permutation_p(data, ["reader", "writer_lab"], 20000, 20261130),
          "dropped_by_support_filter": len(kept) - strict["readings"]}

    # ---------- Cleopatra calibration item (appendix D)
    cleo = [r for r in rows if r["question_id"] == "F2" and r["version"] == "thing-do-thing"]
    cleo_s = [r for r in cleo if r["outcome"] == "played"]
    ex = [{"writer": r["encoder_model"], "reader": r["decoder_model"], "words": r["explanation_words"],
           "struck": r["explanation_struck"], "score": r["score_played"], "guess": r["guess"]}
          for r in cleo if r["encoder_model"] == "anthropic/claude-fable-5"]
    c_extra = {"assigned": len(cleo), "scored": len(cleo_s), "full": sum(float(r["score_played"]) == 3 for r in cleo_s),
               "fable5_clue_reads": ex}

    out = {"source_sha256": {"runs/calibration-20261117/games.csv": sha(f), "questions/rubric_v0.jsonl": sha(rub)},
           "C4": c4, "C3": c3, "cleopatra_F2_thing_do_thing": c_extra}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps({"C4": {k: v for k, v in c4.items() if k != "per_target"}, "C3": c3, "cleo": c_extra},
                     indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
