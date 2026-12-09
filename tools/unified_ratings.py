#!/usr/bin/env python3
"""One rating per model.

Every model gets one rating as a writer and one as a reader, on one scale. The effort a model was asked for is
not part of its rating: it is a condition of the game, like the word list, with one effect that is the same for
every model.

    log10 odds of the expected grade / 3  =  [ W_i + R_j - 200 + alpha_a + beta_b - q_k - v_l ] / 40

    W_i      writer rating of model i          R_j      reader rating of model j
    alpha_a  what the writer's requested effort a adds over low; beta_b the same for the reader
    q_k      difficulty of target k            v_l      handicap of the 20-word list

The rows, the outcome and the penalties are those of the model in tools/global_ratings.py (data/analysis/global/
README.md, section 1): the 24,234 graded readings of the final-prompt runs in the two ordinary word lists; Gaussian
penalties of 30 points on the ratings and on the centred difficulties, 100 on the handicap, none on the effort
effects. That model has, in addition, a term for every model at every effort (shrunk); this one has none, which is
that tool's structure "common". So 100 is the average model, and a difference of 40 points is tenfold odds.

Writes data/analysis/global/unified.csv (one row per model) and unified.json (the effort effects, the handicap,
what the single number costs in fit, and how far a model's rating at one effort can sit from it).
evals/ratings/check.py fits this model again with its own code and compares the ratings and the effects.

    python3 -B tools/unified_ratings.py                 # about two minutes (1,000 + 500 refits for the intervals)
    python3 -B tools/unified_ratings.py --boot 0        # point estimates only (seconds)

numpy and scipy, through tools/global_ratings.py.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import global_ratings as G  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "analysis" / "global"
SEED = 20261201
SPEC = dict(structure="common", sd_main=30.0, sd_q=30.0, sd_v=100.0)
LEVELS = ["low", "medium", "high", "xhigh", "max"]


def r2(x):
    return None if x is None else round(float(x), 2)


def interval(draws: list[dict], key: str) -> list:
    v = np.array([d[key] for d in draws if key in d])
    return [r2(np.percentile(v, 2.5)), r2(np.percentile(v, 97.5))] if len(v) else [None, None]


def build(boot: int) -> tuple[str, str]:
    rows = G.load_rows()
    labs = G.model_labs()
    primary = G.select(rows)
    assigned = G.select(rows, played_only=False)
    design = G.Design(primary, **SPEC)
    theta = design.fit()
    s = design.summary(theta)
    models = sorted({m for m, _ in design.wplayers} | {m for m, _ in design.rplayers})

    def point(summary, m):
        w, r = summary.get(f"W|{m}|low"), summary.get(f"R|{m}|low")
        return w, r, None if w is None or r is None else 0.5 * (w + r)

    # a model with no reading at low still has its rating: W|m|low is 100 + e_m whatever efforts it played
    for m in models:
        s.setdefault(f"W|{m}|low", design.writer_rating(theta, m, "low"))
        s.setdefault(f"R|{m}|low", design.reader_rating(theta, m, "low"))

    def draws_of(kind, n, seed):
        out = []
        for d in G.run_bootstrap(design, theta, assigned, kind, n, seed) if n else []:
            flat = {}
            # the summary is taken from theta inside run_bootstrap; read the ratings again so that every model is there
            for k, v in d.items():
                flat[k] = v
            out.append(flat)
        return out

    msg = draws_of("message", boot, SEED)
    tgt = draws_of("target", boot // 2, SEED + 1)
    for d in msg + tgt:
        for m in models:
            w, r = d.get(f"W|{m}|low"), d.get(f"R|{m}|low")
            if w is not None and r is not None:
                d[f"C|{m}"] = 0.5 * (w + r)

    # the same ratings with each model's own failures counted as grade 0 (cut replies, refusals, unreadable replies),
    # the other side held as fitted above: what a user gets, not skill given a reply
    ts = G.TwoStage(design, assigned, SPEC, treatments=("c",))
    fail = ts.point(theta)["c"]

    graded = Counter()
    efforts = defaultdict(set)
    for r in primary:
        graded[("W", r["encoder_model"])] += 1
        graded[("R", r["decoder_model"])] += 1
        efforts[("W", r["encoder_model"])].add(r["encoder_effort"])
        efforts[("R", r["decoder_model"])].add(r["decoder_effort"])

    # how far the model with a term for each model at each effort puts a model from "its rating + the common effect"
    departures = defaultdict(list)
    with (OUT / "players.csv").open(encoding="utf-8", newline="") as fh:
        for p in csv.DictReader(fh):
            if p["fewer_than_30_graded"] != "1" and p["effort"] != "low" and p["departure_from_common_effect"] not in ("", None):
                departures[p["model"]].append((abs(float(p["departure_from_common_effect"])), p["role"], p["effort"], float(p["departure_from_common_effect"])))

    table = []
    for m in models:
        w, r, c = point(s, m)
        fw, fr = fail["writer"].get((m, "low")), fail["reader"].get((m, "low"))
        big = max(departures.get(m, []), default=None)
        table.append({
            "model": m, "developer": labs.get(m, ""),
            "rating": r2(c), "rating_ci95": interval(msg, f"C|{m}"), "rating_ci95_new_targets": interval(tgt, f"C|{m}"),
            "writer": r2(w), "writer_ci95": interval(msg, f"W|{m}|low"),
            "reader": r2(r), "reader_ci95": interval(msg, f"R|{m}|low"),
            "graded_as_writer": graded[("W", m)], "graded_as_reader": graded[("R", m)],
            "efforts_as_writer": " ".join(a for a in LEVELS if a in efforts[("W", m)]),
            "efforts_as_reader": " ".join(a for a in LEVELS if a in efforts[("R", m)]),
            "writer_counting_own_failures": r2(fw), "reader_counting_own_failures": r2(fr),
            "rating_counting_own_failures": r2(None if fw is None or fr is None else 0.5 * (fw + fr)),
            "largest_departure_at_one_effort": "" if big is None else f"{big[3]:+.1f} ({big[1]} at {big[2]})",
        })
    table.sort(key=lambda x: -x["rating"])
    for n, row in enumerate(table, 1):
        row["rank"] = n

    cols = ["rank", "model", "developer", "rating", "rating_lo", "rating_hi", "rating_new_targets_lo", "rating_new_targets_hi",
            "writer", "writer_lo", "writer_hi", "reader", "reader_lo", "reader_hi", "graded_as_writer", "graded_as_reader",
            "efforts_as_writer", "efforts_as_reader", "writer_counting_own_failures", "reader_counting_own_failures",
            "rating_counting_own_failures", "largest_departure_at_one_effort"]
    buf = io.StringIO()
    wr = csv.writer(buf, lineterminator="\n")
    wr.writerow(cols)
    for row in table:
        flat = dict(row)
        flat["rating_lo"], flat["rating_hi"] = row["rating_ci95"]
        flat["rating_new_targets_lo"], flat["rating_new_targets_hi"] = row["rating_ci95_new_targets"]
        flat["writer_lo"], flat["writer_hi"] = row["writer_ci95"]
        flat["reader_lo"], flat["reader_hi"] = row["reader_ci95"]
        wr.writerow(["" if flat[c] is None else flat[c] for c in cols])

    # the term for a writer and a reader of one developer, in this model
    same = G.Design(primary, same_dev=True, lab_of=labs, **SPEC)
    same_dev = same.summary(same.fit()).get("same_dev")

    ladder = {x["key"]: x for x in json.loads((OUT / "cv.json").read_text(encoding="utf-8"))["ladder"]}
    chosen = next(x for x in ladder.values() if x["difference_vs_chosen"] == 0)
    all_dep = sorted(d for v in departures.values() for d in v)
    with (OUT / "models.csv").open(encoding="utf-8", newline="") as fh:
        low = {r["model"]: float(r["combined_low"]) for r in csv.DictReader(fh)}
    diffs = [row["rating"] - low[row["model"]] for row in table if row["model"] in low]
    info = {
        "what": "One rating per model and role; requested effort is one effect shared by every model (tools/unified_ratings.py).",
        "graded_readings": len(primary), "assigned_readings": len(assigned), "models": len(models), "parameters": int(design.p),
        "bootstrap": {"message_draws": len(msg), "target_draws": len(tgt), "seed": SEED,
                      "message": "messages resampled within target, every reading of a message kept together",
                      "new_targets": "whole targets resampled, then their messages"},
        "effort_effect_over_low": {
            role: {lev: {"estimate": r2(s.get(f"{key}|{lev}")), "ci95": interval(msg, f"{key}|{lev}")}
                   for lev in LEVELS[1:] if f"{key}|{lev}" in s}
            for role, key in (("writer", "alpha"), ("reader", "beta"))},
        "twenty_word_list_handicap": {"estimate": r2(s.get("v|thing-do-thing")), "ci95": interval(msg, "v|thing-do-thing")},
        "same_developer_term": r2(same_dev),
        "held_out_loss": {"note": "data/analysis/global/cv.json: log loss on readings held out by message, 10 folds, 3 repeats",
                          "this_model": ladder["common"]["heldout_logloss"],
                          "with_a_term_for_each_model_at_each_effort": chosen["heldout_logloss"],
                          "difference": ladder["common"]["difference_vs_chosen"], "se_of_difference": ladder["common"]["se_difference_vs_chosen"],
                          "ratings_only_no_effort_effect": ladder["main"]["heldout_logloss"]},
        "against_a_term_for_each_model_at_each_effort": {
            "note": "players.csv, players with 30 or more graded readings above low effort: how far that model puts a model "
                    "at one effort from its low-effort rating plus the common effect",
            "players": len(all_dep), "median_abs": r2(np.median([d[0] for d in all_dep])) if all_dep else None,
            "largest": None if not all_dep else {"model": next(m for m, v in departures.items() if all_dep[-1] in v),
                                                 "role": all_dep[-1][1], "effort": all_dep[-1][2], "points": r2(all_dep[-1][3])},
            "rating_minus_low_effort_rating_of_that_model": {"largest_abs": r2(max(abs(d) for d in diffs)), "median_abs": r2(np.median(np.abs(diffs)))}},
    }
    return buf.getvalue(), json.dumps(info, indent=1, ensure_ascii=False) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--boot", type=int, default=1000)
    args = ap.parse_args()
    table, info = build(args.boot)
    targets = {OUT / "unified.csv": table, OUT / "unified.json": info}
    for p, text in targets.items():
        p.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}/unified.csv ({table.count(chr(10)) - 1} models) and unified.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
