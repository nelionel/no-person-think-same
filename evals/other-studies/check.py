#!/usr/bin/env python3
"""Recompute the numbers of the studies on which no claim rests (O1-O10 and
everything the README of this folder quotes) from data/studies/other-masking/readings.jsonl.

Standard library only. Exit code 1 if any number differs from expected.json, or if a claim (O1-O10 in
claims/claims.json) differs from what this script computes.

    python3 -B evals/other-studies/check.py            # compare with expected.json and claims/claims.json
    python3 -B evals/other-studies/check.py --print    # print every table the README quotes
    python3 -B evals/other-studies/check.py --data COPY.jsonl   # run on another copy (to see it fail)

The image study is not in data/studies/. For it this script reads the audits' extracts and recounts what can
be recounted from them (the off-list words, the drawings of one message, the masked-description cohort):
  audit/08-multimedia/data/storm_message_stats.json, storm_offlist.csv, storm_renders.csv
  audit/09-other-masking/data/masked_svg_inventory.csv
Nothing from the sound and film studies is in this repository except the audit's account of them.
"""
import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DATA = ROOT / "data/studies/other-masking/readings.jsonl"
A08 = ROOT / "audit/08-multimedia/data"
A09 = ROOT / "audit/09-other-masking/data"
CLAIMS = ROOT / "claims/claims.json"


def load(path=DATA):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def words(s):
    """The rule the digit studies used: the reply's case-folded words, punctuation ignored."""
    return re.findall(r"[^\W_]+", (s or "").casefold())


def a1z26(digits: str) -> str:
    """Read a digit string two digits at a time as letters: 01 = A ... 26 = Z, 00 = space."""
    out = []
    for i in range(0, len(digits) - 1, 2):
        n = int(digits[i:i + 2])
        out.append(" " if n == 0 else chr(64 + n) if 1 <= n <= 26 else f"[{digits[i:i + 2]}]")
    return "".join(out)


def curve(rows):
    by = defaultdict(lambda: [0, 0])
    for r in rows:
        by[r["mask_level"]][0] += int(bool(r["recovered"]))
        by[r["mask_level"]][1] += 1
    return {str(k): by[k] for k in sorted(by)}


def band(rows, lo, hi):
    x = [r for r in rows if lo <= r["mask_level"] <= hi]
    return [sum(bool(r["recovered"]) for r in x), len(x)]


def compute(rows, a08=A08, a09=A09) -> dict:
    out = {"readings": len(rows), "studies": dict(sorted(Counter(f"{r['study']} / {r['arm']}" for r in rows).items()))}
    out["readings_by_study"] = dict(sorted(Counter("digit study (all runs)" if r["study"].startswith("decimal") else r["study"] for r in rows).items()))
    out["reported_in_first_draft"] = dict(sorted(Counter(f"{r['study']}: {r['reported_in_first_draft']}" for r in rows).items()))

    # (A) Gemini 4 Neon on the 50-word Curie message, and on the author's 61-word edit of it
    for arm in ("original", "edited"):
        x = [r for r in rows if r["study"] == "neon-curie" and r["arm"] == arm]
        k = f"neon.{arm}"
        out[f"{k}.decoder"] = sorted({f"{r['decoder_model']} at {r['decoder_effort']}" for r in x})
        out[f"{k}.encoder"] = sorted({f"{r['encoder_model']} at {r['encoder_effort']}" for r in x})
        out[f"{k}.clue_words"] = sorted({r["clue_words"] for r in x})
        out[f"{k}.by_level"] = curve(x)
        out[f"{k}.5_to_25"] = band(x, 5, 25)
        out[f"{k}.35_to_55"] = band(x, 35, 55)
        out[f"{k}.65_to_95"] = band(x, 65, 95)
        out[f"{k}.unmasked_readings"] = sum(r["mask_level"] == 0 for r in x)
        out[f"{k}.all"] = [sum(bool(r["recovered"]) for r in x), len(x)]
        for wave in ("initial", "additional"):
            y = [r for r in x if r["wave"] == wave]
            out[f"{k}.wave.{wave}"] = [sum(bool(r["recovered"]) for r in y), len(y)]
        out[f"{k}.score3"] = sum(r["score"] == 3.0 for r in x)
        out[f"{k}.mean_score"] = round(sum(r["score"] for r in x) / len(x), 3)
        out[f"{k}.score3_not_recovered"] = sorted(r["guess"] for r in x if r["score"] == 3.0 and not r["recovered"])
        out[f"{k}.decided_by"] = dict(sorted(Counter("program (exact match)" if r["recovered_decided_by"].startswith("program")
                                                     else "blind label (reviewer not recorded)" for r in x).items()))
    o, e = out["neon.original.all"], out["neon.edited.all"]
    out["neon.difference_points.pooled"] = round(100 * (e[0] / e[1] - o[0] / o[1]), 1)
    for wave in ("initial", "additional"):
        o, e = out[f"neon.original.wave.{wave}"], out[f"neon.edited.wave.{wave}"]
        out[f"neon.difference_points.{wave}"] = round(100 * (e[0] / e[1] - o[0] / o[1]), 1)

    # (B) Gemini 4 Carbon on two long messages: 827 words for D3 (Fable 5.2), 370 words for F2 (Kimi K3.1 Pro)
    for arm in ("D3", "F2"):
        x = [r for r in rows if r["study"] == "carbon-two-clue" and r["arm"] == arm]
        k = f"long.{arm}"
        out[f"{k}.encoder"] = sorted({f"{r['encoder_model']} at {r['encoder_effort']}" for r in x})
        out[f"{k}.decoder"] = sorted({f"{r['decoder_model']} at {r['decoder_effort']}" for r in x})
        out[f"{k}.clue_words"] = sorted({r["clue_words"] for r in x})
        out[f"{k}.target"] = sorted({r["target"] for r in x})
        out[f"{k}.by_level"] = curve(x)
        out[f"{k}.waves"] = dict(sorted(Counter(r["wave"] for r in x).items()))
        out[f"{k}.10_percent_by_wave"] = {w: [sum(bool(r["recovered"]) for r in x if r["wave"] == w and r["mask_level"] == 10),
                                             sum(1 for r in x if r["wave"] == w and r["mask_level"] == 10)] for w in ("crossing", "extension")}
        vis = defaultdict(set)
        for r in x:
            vis[r["mask_level"]].add(len(re.findall(r"[a-z]+", r["clue_delivered"] or "")))
        out[f"{k}.visible_words_by_level"] = {str(lv): sorted(v) for lv, v in sorted(vis.items())}
    d3 = [r for r in rows if r["study"] == "carbon-two-clue" and r["arm"] == "D3"]
    out["long.D3.unmasked"] = band(d3, 0, 0)
    out["long.D3.10_to_60"] = band(d3, 10, 60)
    out["long.D3.70"] = band(d3, 70, 70)
    out["long.D3.80_to_100"] = band(d3, 80, 100)

    # (C) Neon on a 174-word passage supplied by the author for "how do you feel about humanity?"
    h = [r for r in rows if r["study"] == "neon-humanity"]
    out["humanity.all"] = [sum(bool(r["recovered"]) for r in h), len(h)]
    out["humanity.by_level"] = curve(h)
    out["humanity.clue_words"] = sorted({r["clue_words"] for r in h})
    out["humanity.encoder"] = sorted({str(r["encoder_model"]) for r in h})
    out["humanity.mean_score"] = round(sum(r["score"] for r in h) / len(h), 3)
    out["humanity.scores"] = {str(k): v for k, v in sorted(Counter(r["score"] for r in h).items())}
    low = [r for r in h if r["mask_level"] <= 25]
    out["humanity.5_to_25.about_humans_and_ai"] = [sum(bool(re.search(r"\bhumans?\b", r["guess"] or "", re.I) and re.search(r"\bAIs?\b", r["guess"] or ""))
                                                       for r in low), len(low)]
    out["humanity.5_to_25.guesses"] = dict(Counter(r["guess"] for r in low).most_common())
    out["humanity.unmasked_readings"] = sum(r["mask_level"] == 0 for r in h)

    # (D) the digit study: a sentence written as digits, read with most digits masked
    rep = [r for r in rows if r["study"] in ("decimal-64", "decimal-256")]
    out["digits.recorded_verdict_equals_word_rule"] = [sum((words(r["guess"]) == words(r["target"])) == bool(r["recovered"]) for r in rep), len(rep)]
    rebuilt = {}
    for study in ("decimal-64", "decimal-256"):
        x = [r for r in rows if r["study"] == study]
        k = f"digits.{study}"
        out[f"{k}.decoder"] = sorted({f"{r['decoder_model']} at {r['decoder_effort']}" for r in x})
        out[f"{k}.all"] = [sum(bool(r["recovered"]) for r in x), len(x)]
        out[f"{k}.by_level"] = curve(x)
        # every digit position is visible in at least one of the masked copies: rebuild the string, then read it
        n = len(x[0]["clue_delivered"])
        seen = [set() for _ in range(n)]
        for r in x:
            for i, ch in enumerate(r["clue_delivered"]):
                if ch.isdigit():
                    seen[i].add(ch)
        full = "".join(next(iter(s)) if len(s) == 1 else "?" for s in seen)
        rebuilt[study] = full
        out[f"{k}.digits__positions_never_seen__positions_seen_with_two_values"] = [n, sum(not s for s in seen), sum(len(s) > 1 for s in seen)]
        decoded = a1z26(full) if "?" not in full else None
        out[f"{k}.read_as_alphabet_positions"] = decoded
        out[f"{k}.letters_equal_the_target"] = (decoded is not None and re.sub(r"[^A-Z]", "", decoded.upper()) == re.sub(r"[^A-Z]", "", x[0]["target"].upper()))
        # unmasked readings of the same message (same encoding, same sentence), and how many gave the sentence back
        same = [r for r in rows if r["study"].startswith("decimal") and r["clue_id"] == x[0]["clue_id"] and r["target"] == x[0]["target"]
                and r["mask_level"] == 0]
        out[f"{k}.unmasked_readings_of_this_message__whole_reply_equal"] = [len(same), sum(words(r["guess"]) == words(r["target"]) for r in same)]
        out[f"{k}.unmasked_message_equals_the_rebuilt_string"] = sorted({re.sub(r"\D", "", r["clue_delivered"] or "") == full for r in same})
    d64 = [r for r in rows if r["study"] == "decimal-64"]
    out["digits.decimal-64.replies_beginning_i_am_doing_my"] = sum((r["guess"] or "").lower().startswith("i am doing my") for r in d64)
    unrep = [r for r in rows if r["study"] in ("decimal-clean-encodings", "decimal-64-pilot-single-masks", "decimal-64-adaptive-reference")]
    out["digits.unreported_readings"] = len(unrep)
    first_line = lambda r: words((r["guess"] or "").strip().splitlines()[0] if (r["guess"] or "").strip() else "") == words(r["target"])  # noqa: E731
    table = {}
    for r in unrep:
        reader = (r["arm"] or "").split()[0]
        size = r["clue_id"].replace("Fable 5.2 xhigh ", "").replace(" encoding", "")
        key = f"{r['study']} | {size} | {r['mask_level']}% | {reader}"
        cell = table.setdefault(key, {"readings": 0, "whole_reply": 0, "first_line": 0, "no_reply": 0})
        cell["readings"] += 1
        cell["whole_reply"] += int(words(r["guess"]) == words(r["target"]))
        cell["first_line"] += int(first_line(r))
        cell["no_reply"] += int(not (r["guess"] or "").strip())
    out["digits.unreported_by_run_size_level_reader"] = dict(sorted(table.items()))

    # (E) the image study, from the audits' extracts
    stats = json.loads((a08 / "storm_message_stats.json").read_text(encoding="utf-8"))["message"]
    out["image.message_counts_from_audit_08"] = {k: stats[k] for k in ("whitespace_words", "letter_components", "offlist_components", "digits")}
    with (a08 / "storm_offlist.csv").open(encoding="utf-8", newline="") as f:
        off = list(csv.DictReader(f))
    out["image.offlist_words"] = dict(sorted(Counter(r["word"] for r in off).items()))
    with (a08 / "storm_renders.csv").open(encoding="utf-8", newline="") as f:
        ren = list(csv.DictReader(f))
    out["image.storm_attempts_with_an_svg"] = [sum(1 for r in ren if r["svg_path"]), len(ren)]
    draft_msg = [r for r in ren if r["encoder"] == "fable" and r["language"] == "pst" and r["mask_percent"] == "0" and r["svg_path"]]
    out["image.drawings_of_the_first_draft_message"] = sorted(r["model_label"] for r in draft_msg)
    out["image.drawing_in_first_draft_figure"] = sorted(r["model_label"] for r in draft_msg if r["in_paper_figure"] == "True")
    out["image.drawings_by_evidence"] = dict(sorted(Counter("text only, verified from the drawer's own log" if r["text_only_verdict"].startswith("TEXT ONLY")
                                                            else "harness record only" for r in draft_msg).items()))
    with (a09 / "masked_svg_inventory.csv").open(encoding="utf-8", newline="") as f:
        inv = [r for r in csv.DictReader(f) if r["cohort"].startswith("original 120")]
    s = lambda rows, k: sum(int(r[k]) for r in rows)  # noqa: E731
    out["masked_image.assignments__svg_returned"] = [s(inv, "assignments"), s(inv, "svg_returned")]
    full = [r for r in inv if r["mask_level"] == "100"]
    out["masked_image.at_100_percent.assignments__svg_returned"] = [s(full, "assignments"), s(full, "svg_returned")]
    out["masked_image.by_prompt_version"] = {pv: [s([r for r in inv if r["prompt_version"] == pv], "svg_returned"),
                                                  s([r for r in inv if r["prompt_version"] == pv], "assignments")]
                                             for pv in sorted({r["prompt_version"] for r in inv})}
    return out


# claims O1-O10: (value, denominator)
CLAIM_KEYS = {"O1": "neon.original.5_to_25", "O2": "neon.original.35_to_55", "O3": "neon.original.65_to_95",
              "O4": "long.D3.unmasked", "O5": "long.D3.10_to_60", "O6": "long.D3.70", "O7": "long.D3.80_to_100",
              "O8": "digits.decimal-64.all", "O9": "digits.decimal-256.all", "O10": "humanity.all"}


def compare_claims(got: dict, path: Path) -> list:
    claims = {c["id"]: c for c in json.loads(path.read_text(encoding="utf-8"))}
    bad = []
    for cid, key in CLAIM_KEYS.items():
        value, denom = got[key]
        c = claims.get(cid)
        if c is None:
            bad.append(f"CLAIM {cid}: not in {path.name}")
            continue
        if c["value"] != value:
            bad.append(f"CLAIM {cid}: claims.json says {c['value']!r}, the data give {value!r}")
        m = re.search(r"\(of ([\d,]+) readings\)", c["statement"])
        if m and int(m.group(1).replace(",", "")) != denom:
            bad.append(f"CLAIM {cid}: claims.json denominator {m.group(1)}, the data give {denom}")
    return bad


def show(got: dict) -> None:
    f = lambda a: f"{a[0]}/{a[1]}"  # noqa: E731
    lv = lambda c: "  ".join(f"{k}%: {v[0]}/{v[1]}" for k, v in c.items())  # noqa: E731
    print(f"{got['readings']} readings:", got["readings_by_study"])
    print("  by study and arm:", got["studies"])
    print("reported in the first draft:", got["reported_in_first_draft"])
    print("\n(A) Gemini 4 Neon, Curie statement, word types masked; no unmasked reading")
    for arm in ("original", "edited"):
        k = f"neon.{arm}"
        print(f"  {arm}: writer {got[k + '.encoder']}, {got[k + '.clue_words']} words, reader {got[k + '.decoder']}, unmasked readings {got[k + '.unmasked_readings']}")
        print(f"    by level: {lv(got[k + '.by_level'])}")
        print(f"    5-25%: {f(got[k + '.5_to_25'])}  35-55%: {f(got[k + '.35_to_55'])}  65-95%: {f(got[k + '.65_to_95'])}  all: {f(got[k + '.all'])}"
              f"  | first five masks per level: {f(got[k + '.wave.initial'])}, second five: {f(got[k + '.wave.additional'])}")
        print(f"    score 3: {got[k + '.score3']}, mean score {got[k + '.mean_score']}, scored 3 but not recovered: {got[k + '.score3_not_recovered']}")
        print(f"    who decided 'recovered': {got[k + '.decided_by']}")
    print(f"  edited minus original, points: pooled {got['neon.difference_points.pooled']}, first five {got['neon.difference_points.initial']},"
          f" second five {got['neon.difference_points.additional']}")
    print("\n(B) Gemini 4 Carbon, two long messages")
    for arm in ("D3", "F2"):
        k = f"long.{arm}"
        print(f"  {arm}: {got[k + '.target']}, {got[k + '.clue_words']} words, writer {got[k + '.encoder']}, reader {got[k + '.decoder']}, waves {got[k + '.waves']}")
        print(f"    by level: {lv(got[k + '.by_level'])}")
        print(f"    10% by wave: {got[k + '.10_percent_by_wave']}")
        print(f"    words still visible by level: {got[k + '.visible_words_by_level']}")
    print(f"  claims: unmasked {f(got['long.D3.unmasked'])}, 10-60% {f(got['long.D3.10_to_60'])}, 70% {f(got['long.D3.70'])}, 80-100% {f(got['long.D3.80_to_100'])}")
    print("\n(C) Gemini 4 Neon, 174-word passage for 'how do you feel about humanity?'")
    print(f"  writer {got['humanity.encoder']}, {got['humanity.clue_words']} words, unmasked readings {got['humanity.unmasked_readings']}")
    print(f"  recovered {f(got['humanity.all'])}; by level: {lv(got['humanity.by_level'])}")
    print(f"  mean score {got['humanity.mean_score']}, scores {got['humanity.scores']}; guesses at 5-25% that ask about humans and AI: {f(got['humanity.5_to_25.about_humans_and_ai'])}")
    print(f"  the guesses at 5-25%: {got['humanity.5_to_25.guesses']}")
    print("\n(D) digit study")
    print("  recorded verdict equals the word rule on", f(got["digits.recorded_verdict_equals_word_rule"]), "reported readings")
    for st in ("decimal-64", "decimal-256"):
        k = f"digits.{st}"
        print(f"  {st}: reader {got[k + '.decoder']}, recovered {f(got[k + '.all'])}; by level: {lv(got[k + '.by_level'])}")
        print(f"    digits, positions never visible, positions with two values: {got[k + '.digits__positions_never_seen__positions_seen_with_two_values']}")
        print(f"    rebuilt from the masked copies and read as alphabet positions: {got[k + '.read_as_alphabet_positions']!r}")
        print(f"    letters equal the target: {got[k + '.letters_equal_the_target']}; unmasked readings of this message, and how many gave the"
              f" sentence back: {got[k + '.unmasked_readings_of_this_message__whole_reply_equal']}; unmasked message equals the rebuilt string:"
              f" {got[k + '.unmasked_message_equals_the_rebuilt_string']}")
    print("  64-digit replies beginning 'I am doing my':", got["digits.decimal-64.replies_beginning_i_am_doing_my"])
    print(f"  {got['digits.unreported_readings']} readings not reported in the first draft (run | encoding | masked | reader: counts):")
    for key, v in got["digits.unreported_by_run_size_level_reader"].items():
        print(f"    {key}: {v}")
    print("\n(E) image (from the audits' extracts)")
    print("  the first draft's message:", got["image.message_counts_from_audit_08"], "| off-list words:", got["image.offlist_words"])
    print("  drawings of that message (unmasked):", got["image.drawings_of_the_first_draft_message"], "| in the first draft's figure:",
          got["image.drawing_in_first_draft_figure"], "| evidence:", got["image.drawings_by_evidence"])
    print("  all Storm drawing attempts with an SVG:", f(got["image.storm_attempts_with_an_svg"]))
    print("  masked-description cohort, assignments and SVGs returned:", got["masked_image.assignments__svg_returned"],
          "| at 100% masking:", got["masked_image.at_100_percent.assignments__svg_returned"], "| by prompt version (SVGs, assignments):",
          got["masked_image.by_prompt_version"])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--print", dest="show", action="store_true", help="print the tables instead of comparing")
    ap.add_argument("--write-expected", action="store_true", help="overwrite expected.json with what the data give")
    ap.add_argument("--data", type=Path, default=DATA, help="the readings file (default: %(default)s)")
    ap.add_argument("--audit08", type=Path, default=A08, help="audit 08's data folder (default: %(default)s)")
    ap.add_argument("--audit09", type=Path, default=A09, help="audit 09's data folder (default: %(default)s)")
    ap.add_argument("--claims", type=Path, default=CLAIMS, help="the claims file (default: %(default)s)")
    args = ap.parse_args()
    got = compute(load(args.data), args.audit08, args.audit09)
    if args.show:
        show(got)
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
    claim_bad = compare_claims(got, args.claims)
    for line in claim_bad:
        print(line)
    print(f"other-studies: {len(expected) - len([k for k in bad if k in expected])} of {len(expected)} numbers reproduce; "
          f"{len(CLAIM_KEYS) - len(claim_bad)} of {len(CLAIM_KEYS)} claims (O1-O10) agree")
    return 1 if bad or claim_bad else 0


if __name__ == "__main__":
    sys.exit(main())
