#!/usr/bin/env python3
"""Write data/analysis/robust/README.md from the tables beside it (called by tools/robust_tables.py; can be run alone).

Every number in it is read from ratings.csv and summary.json of that folder, or from
audit/14-robust-ratings/data/review_numbers.json (the review's numbers that this repository does not recompute).

    python3 -B tools/robust_readme.py            # rewrite README.md from the tables on disk
    python3 -B tools/robust_readme.py --check    # fail if README.md is not what the tables give
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "analysis" / "robust"
REVIEW = ROOT / "audit" / "14-robust-ratings" / "data" / "review_numbers.json"
MSG = "messages_given_these_45_secrets"

COLUMNS = {   # ratings.csv
    "rank": "place in the order of rating",
    "model": "the OpenRouter model id", "developer": "its developer",
    "in_the_release": "1 for the 29 models of the November release (they set the origin), 0 for Gemini 4 Neon",
    "rating": "PELO, the rating: mean of the writer and reader values on the reference population (low and high effort, the 45 secrets, both word lists, equal weights); 100 is the mean of the 29 released models, 40 points are tenfold odds of the expected grade",
    "tie_group": "the ranks this model shares: neighbours are tied when their rating difference is smaller than the SD of that difference over the secrets refits, and ties chain (\"2-4\": tied with ranks 2 to 4; a single number: not tied)",
    "gap_to_next": "rating minus the next model's", "gap_to_next_sd_secrets": "SD of that gap over the secrets refits",
    "share_of_secrets_refits_first": "share of the refits on resampled secrets in which this model has the highest rating",
    "lo_secrets": "95% interval over refits on resampled secrets (whole secrets drawn with replacement), widened by the shrinkage error; approximate and somewhat narrow",
    "hi_secrets": "upper end of that interval",
    f"lo_{MSG}": "95% interval over refits on messages resampled within each of the 45 secrets: conditional on these secrets",
    f"hi_{MSG}": "upper end of that interval",
    "halfwidth_secrets": "half-width of the secrets interval", f"halfwidth_{MSG}": "half-width of the messages interval",
    "monte_carlo_se_of_halfwidth_secrets": "Monte Carlo standard error of that half-width (finite refits)",
    "shrinkage_sd_in_the_intervals": "SD added to each side for what a refit cannot show: the prior-expected shrinkage error",
    "writer": "the writer value (same scale)", "writer_lo": "its secrets interval, lower", "writer_hi": "upper",
    "reader": "the reader value", "reader_lo": "its secrets interval, lower", "reader_hi": "upper",
    "graded_as_writer": "graded readings of its messages in the fit", "of_which_later_as_writer": "of them, games of 2 December",
    "graded_as_reader": "graded readings it made in the fit", "of_which_later_as_reader": "of them, games of 2 December",
    "reference_efforts_without_games": "reference cells (role at low or high) with no graded reading: their value is the model's shrunk prediction",
    "reference_cells_under_30_graded": "reference cells with fewer than 30 graded readings",
    "reference_cells_selected_by_a_ceiling": "reference cells with 10% or more of their calls cut at a token ceiling",
    "selection_allowance": "points added to each side of the interval for those cut calls",
    "lo_widened": "the secrets interval with that allowance, lower", "hi_widened": "upper",
    "released_games_alone_rating": "the same rating fitted on the November games alone", "released_games_alone_rank": "its rank",
    "released_games_alone_writer": "writer value on the November games alone", "released_games_alone_reader": "reader value",
    "change": "rating minus the November-games-alone rating", "writer_change": "the same for the writer value", "reader_change": "the same for the reader value",
    "rating_low_high": "alias for `rating` (low-and-high mean on the common scale)",
    "writer_low_high": "alias for `writer` (low-and-high writer value)",
    "reader_low_high": "alias for `reader` (low-and-high reader value)",
    "flagged_cells_behind_rating_low_high": "ceiling-selected cells carrying >= 0.10 leverage on the low-and-high rating",
    "rank_top": "place in the order of top-setting rating (`rating_top`)",
    "top_setting": "highest effort at which this model has graded readings in both roles",
    "rating_top": "rating at the model's top setting, on the same scale (no shift; average over the 29 released models is above 100)",
    "tie_group_top": "tie group in top-setting order (same tie rule over the secrets refits)",
    "gap_to_next_top": "rating_top minus the next model's rating_top",
    "gap_to_next_sd_secrets_top": "SD of that top-setting gap over the secrets refits",
    "share_of_secrets_refits_first_top": "share of secrets refits in which this model is first at its top setting",
    "lo_secrets_top": "95% secrets interval for rating_top, lower",
    "hi_secrets_top": "95% secrets interval for rating_top, upper",
    "selection_allowance_top": "points added to each side of the top-setting interval for ceiling-selected cells",
    "lo_widened_top": "top-setting secrets interval widened by selection_allowance_top, lower",
    "hi_widened_top": "top-setting secrets interval widened by selection_allowance_top, upper",
    "flagged_cells_behind_rating_top": "ceiling-selected cells carrying >= 0.10 leverage on rating_top",
    f"lo_{MSG}_top": "95% messages interval for rating_top (conditional on these 45 secrets), lower",
    f"hi_{MSG}_top": "95% messages interval for rating_top (conditional on these 45 secrets), upper",
    "halfwidth_secrets_top": "half-width of the top-setting secrets interval",
    f"halfwidth_{MSG}_top": "half-width of the top-setting messages interval",
    "monte_carlo_se_of_halfwidth_secrets_top": "Monte Carlo SE of the top-setting secrets half-width",
    "shrinkage_sd_in_the_intervals_top": "prior-expected shrinkage SD added to the top-setting intervals",
    "writer_top": "writer value at top_setting (same scale)",
    "writer_top_lo": "its secrets interval, lower",
    "writer_top_hi": "its secrets interval, upper",
    "reader_top": "reader value at top_setting (same scale)",
    "reader_top_lo": "its secrets interval, lower",
    "reader_top_hi": "its secrets interval, upper",
    "top_cells_graded": "graded readings in the model's writer and reader top-setting cells",
    "top_cells_under_30_graded": "top-setting cells with fewer than 30 graded readings",
    "top_cells_selected_by_a_ceiling": "top-setting cells with 10% or more calls cut at a token ceiling",
}


def display_name(model: str) -> str:
    """For a model the site's model list does not name: google/gemini-4-neon -> Gemini 4 Neon."""
    parts = model.split("/")[-1].split("-")
    if parts[0] == "gpt":
        return "GPT-" + " ".join([parts[1]] + [x.capitalize() for x in parts[2:]])
    return " ".join(x.upper() if x[:1] == "k" and x[1:2].isdigit() else x.capitalize() for x in parts)


def r(x, d=1):
    try:
        return f"{float(x):.{d}f}"
    except (TypeError, ValueError):
        return "n/a"


def build(out: Path = OUT) -> str:
    with (out / "ratings.csv").open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    s = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    rev = json.loads(REVIEW.read_text(encoding="utf-8")) if REVIEW.exists() else {}
    name = {m["id"]: m["name"] for m in json.loads((ROOT / "site" / "play" / "data" / "models.json").read_text(encoding="utf-8"))["openrouter"]}
    nm = lambda m: name.get(m, display_name(m))  # noqa: E731
    with_iv = any(x.get("lo_secrets") not in ("", None) for x in rows)
    g = s.get("graded_readings", {})
    rows_top = sorted(rows, key=lambda x: int(x.get("rank_top") or x["rank"]))
    rows_lh = sorted(rows, key=lambda x: int(x["rank"]))
    first_top = rows_top[0]
    first = rows_lh[0]
    w = s.get("what_no_interval_contains", {})
    share3 = w.get("share_of_all_graded_readings_by_those_three")
    three = ", ".join(w.get("reader_models_with_most_readings") or {})
    gaps = {(x["gap"], x["of"]): x for x in s.get("gaps", [])}
    astra = gaps.get(("gpt-6.2-astra minus gpt-6-astra", "rating"), {})
    aw = gaps.get(("gpt-6.2-astra minus gpt-6-astra", "writer"), {})
    ar = gaps.get(("gpt-6.2-astra minus gpt-6-astra", "reader"), {})
    top_sec = s.get("headline_top_setting") or {}
    gaps_top = {(x["gap"], x["of"]): x for x in top_sec.get("gaps", [])}
    astra_top = next((v for (gk, of), v in gaps_top.items() if gk.startswith("gpt-6.2-astra ") and of == "rating"), {})
    lfl = rev.get("gpt62_astra_minus_gpt6_astra_like_for_like", {})
    cov = (rev.get("interval_coverage") or {}).get("secrets_bootstrap_sd_over_true_error")
    dep = (s.get("effort") or {}).get("departure_share_shown_high_minus_low_median_and_range")
    L = ["# The robust rating: outputs", "",
         "Written by `tools/robust_tables.py` (this file by `tools/robust_readme.py`) from `data/benchmark/` and",
         "`data/studies/balanced-20261202/`; do not edit. This is the rating that the README, the website and the generated",
         "claims report. The November fit stays in `data/analysis/global/` (`unified.csv`), labelled as such.", "",
         "## What the rating is", "",
         "The rating is PELO, the mean of a model's writer and reader values (Encoder ELO and Decoder ELO).",
         "One scale, two headlines per model: **(1) top setting** (each model at the highest effort where it has graded",
         "readings in both roles, shown first) and **(2) low-and-high mean** (equal weight on low and high effort, the 45",
         "secrets, and both word lists, averaged across writer and reader). 100 is the low-and-high mean of the 29 models",
         "of the November release in each role (Gemini 4 Neon, new on 2 December, is placed on that scale and does not move",
         "it; top-setting values use the same unshifted scale and average above 100); 40 points are tenfold odds of the",
         "expected grade. The fit is the November rating model with shrunk per-effort and per-secret terms and message-level",
         "dependence (`tools/robust_ratings.py`). Adopted corrections: nothing written or read on host KT",
         "(`audit/14-robust-ratings/data/writer_hosts.csv`), and ten multi-answer November replies regraded or dropped.",
         "Refusals and cut replies are missing, never grade 0.", "",
         f"Fitted on {g.get('fitted', 0):,} graded readings: {g.get('released', 0):,} of November and {g.get('later', 0):,} of",
         f"2 December; {s.get('models', len(rows))} models. "
         + (f"Intervals from {s.get('intervals', {}).get('refits_each', 0)} refits of each kind." if with_iv else
            "**These tables have no intervals and no tie groups (built with `--boot 0`): not for release.**"), "",
         "## Top-setting order (primary headline, same scale)", "",
         "| rank | tie group | model | top setting | top rating | 95% over secrets | writer | reader | low-high rating (rank) | first in refits |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for x in rows_top:
        sh = x.get("share_of_secrets_refits_first_top")
        L.append(f"| {x.get('rank_top') or x['rank']} | {x.get('tie_group_top') or ''} | {nm(x['model'])} | {x.get('top_setting') or ''} | "
                 f"{r(x.get('rating_top'))} | {r(x.get('lo_secrets_top'))} to {r(x.get('hi_secrets_top'))} | "
                 f"{r(x.get('writer_top'))} | {r(x.get('reader_top'))} | {r(x['rating'])} (#{x['rank']}) | "
                 f"{r(sh, 2) if sh not in ('', None) else ''} |")
    L += ["", "## Low-and-high order (same scale, equal weight on low and high)", "",
          "| rank | tie group | model | rating | 95% over secrets | writer | reader | first in refits |", "|---|---|---|---|---|---|---|---|"]
    for x in rows_lh:
        sh = x.get("share_of_secrets_refits_first")
        L.append(f"| {x['rank']} | {x.get('tie_group') or ''} | {nm(x['model'])} | {r(x['rating'])} | "
                 f"{r(x.get('lo_secrets'))} to {r(x.get('hi_secrets'))} | {r(x['writer'])} | {r(x['reader'])} | "
                 f"{r(sh, 2) if sh not in ('', None) else ''} |")
    L += ["", "## What the rating cannot show", "",
          "- **The intervals are approximate and somewhat narrow.** In a small simulation by the review of 2 December",
          f"  (`audit/14-robust-ratings`) the spread of the secrets refits was about {r(cov, 2)} of the true error of a rating,",
          "  so a 95% interval covers less than 95%. The messages interval holds the 45 secrets fixed and says nothing about",
          "  other secrets.",
          "- **No interval contains the choice of partners.** Neither kind of refit resamples the models a model played with,",
          "  and the fit has no term by which a writer suits one reader better than another. Three reader models supply",
          f"  {r(100 * share3, 0) if share3 is not None else 'n/a'}% of the graded readings ({three}), the fixed readers of",
          "  2 December: a rating is largely how those three read a model's messages.",
          f"- **The first place is not established.** At top setting, {nm(first_top['model'])} is first in the point estimate"
          f" ({r(100 * float(first_top.get('share_of_secrets_refits_first_top') or 0), 0)}% of secrets refits, tie group"
          f" {first_top.get('tie_group_top') or 'n/a'}); on the low-and-high mean, {nm(first['model'])} is first in"
          f" {r(100 * float(first.get('share_of_secrets_refits_first') or 0), 0)}% of secrets refits (tie group"
          f" {first.get('tie_group') or 'n/a'}). With narrow intervals that leave partners out, first place is not established.",
          f"- **GPT-6.2 Astra against GPT-6 Astra.** GPT-6.2 Astra is the worse writer ({r(aw.get('value'))} points low-high) and"
          f" the better reader ({r(ar.get('value'))}). Combined, GPT-6.2 Astra minus GPT-6 Astra is {r(astra_top.get('value'))}"
          f" points ({r(astra_top.get('lo_secrets'))} to {r(astra_top.get('hi_secrets'))}) at top setting (`max`) and"
          f" {r(astra.get('value'))} points ({r(astra.get('lo_secrets'))} to {r(astra.get('hi_secrets'))}) on the low-and-high"
          f" mean, not separated from zero by like-for-like games alone ({r(lfl.get('estimate'))} +- {r(lfl.get('half_width_95'))}).",
          "- **The effort curves are shrunk toward the common effect.** A model's own response to effort is pulled toward the",
          "  effect every model shares; on paired high-minus-low changes the fit shows "
          + (f"a median of {r(dep[0], 2)} of a model's own departure" if dep else "part of a model's own departure")
          + " (`effort_contrasts.csv`, `departure_share_shown`).",
          "- **The penalties act at less than their stated scales**: " + str(w.get("effective_scales", "see summary.json")) + ".",
          "- **Refusals and cut replies** are missing, not graded and not counted as 0; `cuts.csv` lists them by model, role",
          "  and effort. **One judge** graded every guess the matcher did not settle. **The 45 secrets** are not a sample.",
          "- **The games of 2 December were chosen, not sampled** (`data/studies/balanced-20261202/README.md`); no arm is",
          "  weighted.", "",
          "## Files", "",
          "| File | What |", "|---|---|",
          "| `ratings.csv` | one row per model, in order of rating: the rating, its tie group and intervals, the writer and reader values, the readings behind them, flags, and the same rating on the November games alone |",
          "| `effort_curves.csv` | one row per model, role (writer, reader, mean) and effort: where the model sits on the same scale when asked for that effort, with its interval, its graded readings, the common-effect value, the share of calls cut and a selection flag |",
          "| `effort_contrasts.csv` | per model and role: high minus low and each adjacent pair of efforts, its interval, the same minus the common effect, `departure_share_shown` |",
          "| `effort_common.csv` | the common effect of each effort over low, per role, with intervals |",
          "| `cuts.csv` | per model, role and effort: calls, calls cut at a token limit, the limits in force, graded readings |",
          "| `summary.json` | the fit (readings, parameters, convergence), the top ten, ties, first place, the gaps between named models, what no interval contains, the effort effects, thin and selected cells, the half-widths of the intervals, two sensitivities (a pairing term; other reference efforts) |",
          "", "### `ratings.csv`", "", "| Column | Meaning |", "|---|---|"]
    for col in rows[0].keys():
        L.append(f"| `{col}` | {COLUMNS.get(col, 'see tools/robust_tables.py')} |")
    L += ["", "## Reproduce", "",
          "```bash",
          "python3 -B tools/robust_tables.py              # every table, 100 refits of each kind, one process",
          "python3 -B tools/check_robust_ratings.py       # refits the point estimates and compares them with ratings.csv",
          "```", ""]
    return "\n".join(L)


def write(out: Path = OUT, boot: int | None = None) -> None:
    (out / "README.md").write_text(build(out), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    text = build(args.out)
    if args.check:
        ok = (args.out / "README.md").exists() and (args.out / "README.md").read_text(encoding="utf-8") == text
        print("data/analysis/robust/README.md is current" if ok else "STALE: data/analysis/robust/README.md")
        return 0 if ok else 1
    (args.out / "README.md").write_text(text, encoding="utf-8")
    print(f"wrote {args.out / 'README.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
