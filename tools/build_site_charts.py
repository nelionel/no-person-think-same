#!/usr/bin/env python3
"""Build site/data/charts.json and site/data/core.json from the same canonical files as CLAIMS.md.

    python3 -B tools/build_site_charts.py            # write site/data/charts.json and site/data/core.json
    python3 -B tools/build_site_charts.py --check    # fail if either file on disk is stale

Sources
  claims/tables/family.csv                             full credit by kind of secret, cross-developer, fixed grids
  claims/claims.json, claims/numbers.json              canonical claim & number counts
  data/benchmark/games.csv, encodings.jsonl.gz         November benchmark assignments, refusals, and clue join
  data/studies/erasure/reads.jsonl                     recovery as words are erased (statements & strings)
  data/studies/vocabulary-and-length/readings.jsonl    statements by word list and message length (clue_words)
  data/studies/balanced-20261202/readings.jsonl.gz, runs.json   2 December balanced games & refusals
  data/studies/new-secrets-20261202/summary.json       Test B (24 fresh random secrets, N01-N24)
  data/studies/no-reasoning/kimi.jsonl                 Kimi K3.1 Pro reasoning-off study (Kimi only)
  data/studies/multimedia-exploratory/codex_sessions.csv   archived exploratory multimedia Codex sessions
  data/analysis/robust/{ratings.csv,effort_curves.csv,effort_common.csv,cuts.csv,summary.json}
  data/analysis/global/{effort_effects.json,unified.json,same_developer.json}
  audit/14-robust-ratings/data/review_numbers.json     the review's numbers that the repository does not recompute
"""
from __future__ import annotations

import argparse
import base64
import csv
import gzip
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_CHARTS = ROOT / "site" / "data" / "charts.json"
OUT_CORE = ROOT / "site" / "data" / "core.json"
EFFORTS = ("low", "medium", "high", "xhigh", "max")


def jl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def r1(v) -> float | None:
    if v in ("", None):
        return None
    return round(float(v), 1)


def r2(v) -> float | None:
    if v in ("", None):
        return None
    return round(float(v), 2)


def display_name(model: str) -> str:
    """For a model the site's model list does not name: google/gemini-4-neon -> Gemini 4 Neon."""
    parts = model.split("/")[-1].split("-")
    if parts[0] == "gpt":
        return "GPT-" + " ".join([parts[1]] + [x.capitalize() for x in parts[2:]])
    return " ".join(x.upper() if x[:1] == "k" and x[1:2].isdigit() else x.capitalize() for x in parts)


def families() -> dict:
    label = {
        "A": "Named ideas", "B": "Abstract words", "C": "Near-twin words", "E": "Sayings",
        "D": "False statements", "F": "Nested statements", "G": "Lists of unrelated things", "H": "Exact strings",
    }
    rows = defaultdict(dict)
    with (ROOT / "claims/tables/family.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["vocabulary"] == "person-do-thing" and r["family"] != "ALL":
                rows[r["family"]]["example"] = r["example"]
                rows[r["family"]][r["grid"]] = [int(r["full_credit"]), int(r["assigned"])]
    order = ["A", "B", "C", "E", "D", "F", "G", "H"]
    total = [sum(rows[k]["low"][0] for k in order), sum(rows[k]["low"][1] for k in order)]
    high_total = [sum(rows[k]["high"][0] for k in order), sum(rows[k]["high"][1] for k in order)]
    models = next(
        int(c["value"])
        for c in json.loads((ROOT / "claims/claims.json").read_text(encoding="utf-8"))
        if c["macro"] == "GridModels"
    )
    served = set()
    for path in sorted((ROOT / "site/data/recorded").glob("*.json")):
        if path.name != "index.json":
            for c in json.loads(path.read_text(encoding="utf-8"))["clues"]:
                if c["counts"]["words"] <= 100:
                    served.add(json.loads(base64.b64decode(c["answer"]))["question_id"])
    questions = json.loads((ROOT / "data/benchmark/questions.json").read_text(encoding="utf-8"))
    out = []
    for k in order:
        mine = sorted((q for q in questions if q["family"] == k), key=lambda q: q["id"])
        free = [q for q in mine if q["id"] not in served]
        if free:
            example, example_id = free[0]["target"], free[0]["id"]
        else:
            example = rows[k]["example"]
            example_id = next(q["id"] for q in mine if example == q["target"] or example.startswith(q["target"] + ","))
        out.append({
            "family": k,
            "label": label[k],
            "example": example,
            "example_id": example_id,
            "cell": rows[k]["low"],
            "high_cell": rows[k]["high"],
        })
    return {"rows": out, "all": total, "high_all": high_total, "models": models}


ERASURE_SHOWN_CLUE = "F1-w0050"          # the message the front page's erasure block shows
ERASURE_READING_RULE = (
    "At each share of words erased: among the recorded readings of the message shown (clue_id {clue}, "
    "archived_clean left out), the one with the lowest mask_draw; ties go to the first row in the order of "
    "data/studies/erasure/reads.jsonl. The outcome plays no part in the choice."
)


def erasure(names: dict[str, str] | None = None) -> dict:
    names = names or {}
    all_rows = jl(ROOT / "data/studies/erasure/reads.jsonl")
    rows = [r for r in jl(ROOT / "data/studies/erasure/reads.jsonl") if r["arm"] != "archived_clean" and r["kind"] == "statement"]
    levels = sorted({r["mask_level"] for r in rows})

    def cells_of(some: list[dict]) -> list[list[int]]:
        return [[sum(bool(r["faithful"]) for r in some if r["mask_level"] == lv), sum(1 for r in some if r["mask_level"] == lv)] for lv in levels]

    # written out, not through cells_of(): audit disposition A5-F19 (tools/_internal/dispositions_src.py) checks that
    # this expression stands in this file
    cells = [[sum(bool(r["faithful"]) for r in rows if r["mask_level"] == lv), sum(1 for r in rows if r["mask_level"] == lv)] for lv in levels]
    intact = next(r for r in rows if r["clue_id"] == ERASURE_SHOWN_CLUE and r["mask_level"] == 0)
    archived = [r for r in all_rows if r["arm"] == "archived_clean"]
    str_rows = [r for r in all_rows if r["arm"] != "archived_clean" and r["kind"] == "string"]
    str_cells = [[sum(bool(r["faithful"]) for r in str_rows if r["mask_level"] == lv), sum(1 for r in str_rows if r["mask_level"] == lv)] for lv in levels]

    # The block's own secret, and one recorded reading of the message shown at each level (the front page shows a
    # decoding beside the counts). `rows` keeps the order of reads.jsonl, so min() on (mask_draw, position) is the rule.
    def shown_name(model: str) -> str:
        return names.get(model) or display_name(model)

    own = [r for r in rows if r["question_id"] == intact["question_id"]]
    shown = [(i, r) for i, r in enumerate(rows) if r["clue_id"] == ERASURE_SHOWN_CLUE]
    readers = {(r["decoder_model"], r["decoder_effort"]) for r in own}
    writers = {(r["encoder_model"], r["encoder_effort"]) for r in own}
    if len(readers) != 1 or len(writers) != 1:
        raise SystemExit("erasure: the shown secret has more than one reader or writer setting; the front page names one")
    (reader_model, reader_effort), (writer_model, writer_effort) = next(iter(readers)), next(iter(writers))
    def as_reading(r: dict, n: int) -> dict:
        return {
            "mask_level": r["mask_level"],
            "mask_draw": r["mask_draw"],
            "draws_at_level": n,
            "read_id": r["read_id"],
            "clue_id": r["clue_id"],
            "arm": r["arm"],
            "clue_delivered": r["clue_delivered"],
            "blanks": r["clue_delivered"].count("___"),
            "mask_share_actual": r["mask_share_actual"],
            "guess": r["guess"],
            "score": r["score"],
            "grading": r["grading"],
            "faithful": bool(r["faithful"]),
            "decoder_model": r["decoder_model"],
            "decoder_name": shown_name(r["decoder_model"]),
            "decoder_effort": r["decoder_effort"],
        }

    # Every recorded reading of the shown message at each level, in the order (mask_draw, position in reads.jsonl):
    # the front page steps through them (the owner, 8 December 2026: a "see next, i / 5" button). `readings` is the
    # first of each level, as before.
    readings, draws = [], []
    for lv in levels:
        at = sorted(((r["mask_draw"], i, r) for i, r in shown if r["mask_level"] == lv), key=lambda t: (t[0], t[1]))
        if not at:
            raise SystemExit(f"erasure: no reading of {ERASURE_SHOWN_CLUE} at {lv}% erased")
        draws.append([as_reading(r, len(at)) for _, _, r in at])
        readings.append(draws[-1][0])
    return {
        "levels": levels,
        "cells": cells,
        "string_cells": str_cells,
        "archived_intact": [sum(bool(r["faithful"]) for r in archived), len(archived)],
        "message": intact["clue_delivered"],
        "secret": intact["target"],
        # added 8 December 2026 for the front page's erasure block; everything above is as it was
        "question_id": intact["question_id"],
        "clue_id": ERASURE_SHOWN_CLUE,
        "clue_words": intact["clue_words"],
        "vocabulary": intact["vocabulary"],
        "writer": {"model": writer_model, "name": shown_name(writer_model), "effort": writer_effort},
        "reader": {"model": reader_model, "name": shown_name(reader_model), "effort": reader_effort},
        "pooled": {"statements": len({r["target"] for r in rows}), "messages": len({r["clue_id"] for r in rows})},
        "secret_messages": len({r["clue_id"] for r in own}),
        "secret_cells": cells_of(own),                         # this secret alone, all of its messages
        "message_cells": cells_of([r for _, r in shown]),      # the message shown alone
        "readings": readings,
        "draws": draws,
        "reading_rule": ERASURE_READING_RULE.format(clue=ERASURE_SHOWN_CLUE),
    }


def length() -> dict:
    """Statements read in full by a model from another developer, by word list and by how long the message is."""
    rows = [r for r in jl(ROOT / "data/studies/vocabulary-and-length/readings.jsonl") if r["kind"] == "statement" and r["relation"] == "cross_developer"]
    # The owner, 8 December 2026, on this plot's axis ("up to 15", "16 to 40", ...): "relable the X axis with just count,
    # this is verbose, confusing." So the bins are named by their counts alone.
    bins = [(1, 15, "≤15"), (16, 40, "16–40"), (41, 100, "41–100"), (101, 250, "101–250"), (251, 500, "251–500"), (501, 10 ** 6, ">500")]
    series = []
    # The lists' names in the plot are the owner's (8 December 2026: "Say 33 Classic, 33 Gen-Z, 30 Bears, and 5 Brain++").
    # The number before each name is the list's count of words in data/benchmark/vocabularies.json; the bear list has
    # 20 words there, so it is "20 Bears".
    for vocab, name in (("person-do-thing", "33 Classic"), ("gen-z-v2", "33 Gen-Z"), ("bear-eat-fish-v1", "20 Bears"), ("brain-fuck-v1", "5 Brain++")):
        cells = []
        for lo, hi, _ in bins:
            y = [r for r in rows if r["vocabulary"] == vocab and lo <= r["clue_words"] <= hi]
            cells.append([sum(bool(r["full_credit"]) for r in y), len(y)])
        series.append({"label": name, "vocab": vocab, "cells": cells})
    return {"bins": [b[2] for b in bins], "series": series}


def collect_refusals() -> tuple[dict[str, dict], dict]:
    """Per-model and per-developer refusal counts across November benchmark and 2 December balanced games."""
    by_model = defaultdict(lambda: {"enc_refused": 0, "enc_asked": 0, "dec_refused": 0, "dec_asked": 0})
    nov_ref_lab = Counter()
    nov_tot_ref = 0
    dec_tot_ref = 0
    nov_enc_seen = set()
    with (ROOT / "data/benchmark/games.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            em, dm, out = r["encoder_model"], r["decoder_model"], r["outcome"]
            eid = r["encoding_id"]
            if eid not in nov_enc_seen:
                nov_enc_seen.add(eid)
                by_model[em]["enc_asked"] += 1
                if out == "encoder_refused":
                    by_model[em]["enc_refused"] += 1
            by_model[dm]["dec_asked"] += 1
            if out == "decoder_refused":
                by_model[dm]["dec_refused"] += 1
                nov_ref_lab[r["decoder_lab"]] += 1
                nov_tot_ref += 1
            elif out == "encoder_refused":
                nov_ref_lab[r["encoder_lab"]] += 1
                nov_tot_ref += 1

    dec_enc_seen = set()
    dec_path = ROOT / "data/studies/balanced-20261202/readings.jsonl.gz"
    if dec_path.exists():
        with gzip.open(dec_path, "rt", encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                em, dm, out = r["encoder_model"], r["decoder_model"], r["outcome"]
                eid = (r.get("encoding_run") or r.get("source_run"), r["encoding_id"])
                if eid not in dec_enc_seen:
                    dec_enc_seen.add(eid)
                    by_model[em]["enc_asked"] += 1
                    if out == "encoder_refused":
                        by_model[em]["enc_refused"] += 1
                by_model[dm]["dec_asked"] += 1
                if out == "decoder_refused":
                    by_model[dm]["dec_refused"] += 1
                    dec_tot_ref += 1
                elif out == "encoder_refused":
                    dec_tot_ref += 1

    table = {
        "nov_total_refused": nov_tot_ref,
        "nov_anthropic_refused": nov_ref_lab.get("anthropic", 0),
        "dec_total_refused": dec_tot_ref,
        "nov_by_developer": dict(sorted(nov_ref_lab.items())),
    }
    return {m: dict(v) for m, v in by_model.items()}, table


def compute_play_difficulty(names: dict[str, str]) -> tuple[dict[str, float], dict[str, float], list[dict]]:
    """Run the canonical 62,012-reading ROBUST point fit to attach exact decode_elo to every matched recorded Play clue."""
    sys.path.insert(0, str(ROOT / "tools"))
    import robust_ratings as RR  # noqa: E402
    import robust_tables as RT  # noqa: E402

    rel_assigned = RR.load_games(played_only=False, **RT.ADOPTED)
    rel = RR.graded(rel_assigned)
    rel_models = {r["encoder_model"] for r in rel} | {r["decoder_model"] for r in rel}
    new_all = RR.normalise_rows(RR.study_rows())
    kt_msgs = {i for i, h in RR.writer_hosts(required=True).items() if h["writer_host"] == "KT"}

    def on_kt(r):
        return (
            (r["encoding_id"] in kt_msgs and r["encoder_model"] == RR.KT_MODEL)
            or (r["encoder_model"] == RR.KT_MODEL and r.get("encoder_host") == "KT")
            or (r["decoder_model"] == RR.KT_MODEL and r.get("decoder_host") == "KT")
        )

    rows = RR.graded(RR.add_rows(rel_assigned, [r for r in new_all if not on_kt(r)]))
    f = RR.fit(rows, RR.ROBUST)
    t = RR.standardise(f, centre=rel_models)
    m_terms = f.model.message_terms(f.theta)
    cw = float(t.get(("centre", "W")))
    cr = float(t.get(("centre", "R")))
    col = f.model.col
    th = f.theta

    # Per-encoding decode_elo for every benchmark message in the fit
    enc_decode_elo: dict[int, float] = {}
    seen_mi = set()
    for idx, r in enumerate(f.rows):
        mi = int(f.model.mi[idx])
        if mi in seen_mi:
            continue
        seen_mi.add(mi)
        if r.get("is_new") and r.get("message_source") != "recorded":
            continue
        m, a, k, v = r["encoder_model"], r["encoder_effort"], r["question_id"], r["vocabulary"]
        w_raw = float(th[col[("e", m)]])
        if ("alpha", a) in col:
            w_raw += float(th[col[("alpha", a)]])
        if ("u", m, a) in col:
            w_raw += float(th[col[("u", m, a)]])
        if ("ws", m, k) in col:
            w_raw += float(th[col[("ws", m, k)]])
        if ("wl", m) in col:
            w_raw += (-0.5 if v == "person-do-thing" else 0.5) * float(th[col[("wl", m)]])
        q_k = float(th[col[("q", k)]]) / RR.UNIT
        v_l = (float(th[col[("v", v)]]) / RR.UNIT) if ("v", v) in col else 0.0
        decode_elo = 100.0 - cr + q_k + v_l - (w_raw / RR.UNIT) - float(m_terms[mi])
        enc_decode_elo[int(r["encoding_id"])] = round(decode_elo, 1)

    # Match site/data/recorded/{person-do-thing,thing-do-thing}.json clues -> decode_elo
    enc_by_key = {}
    with gzip.open(ROOT / "data/benchmark/encodings.jsonl.gz", "rt", encoding="utf-8") as fh:
        for line in fh:
            e = json.loads(line)
            key = (e["source_run"], e["vocabulary"], e["question_id"], e["encoder_model"], e["encoder_effort"], e["clue_delivered"])
            enc_by_key[key] = int(e["encoding_id"])

    clue_elo: dict[str, float] = {}
    for vocab in ("person-do-thing", "thing-do-thing"):
        p = ROOT / "site" / "data" / "recorded" / f"{vocab}.json"
        if not p.exists():
            continue
        for c in json.loads(p.read_text(encoding="utf-8"))["clues"]:
            ans = json.loads(base64.b64decode(c["answer"]))
            key = (c["study"], c["vocabulary"], ans["question_id"], c["writer"]["model"], c["writer"]["effort"], c["clue"])
            eid = enc_by_key.get(key)
            if eid is not None and eid in enc_decode_elo:
                clue_elo[c["id"]] = enc_decode_elo[eid]

    # Reader ladder for Play difficulty matching: every (model, effort) with graded reader readings
    ladder = []
    for (m, a), count in sorted(f.model.n_rcell.items()):
        if count <= 0:
            continue
        v = t.get(("Rc", m, a))
        if v is None:
            continue
        ladder.append({
            "model": m,
            "name": names.get(m, display_name(m)),
            "lab": m.split("/")[0],
            "effort": a,
            "elo": round(float(v), 1),
            "graded": int(count),
        })
    ladder.sort(key=lambda x: (x["elo"], x["model"], x["effort"]))
    return clue_elo, {"writer": round(cw, 2), "reader": round(cr, 2)}, ladder


REMARKABLE_SECRETS = 6
REMARKABLE_READINGS = 3
REMARKABLE_RULE = (
    "Chosen successes, not typical results. The six secrets with the highest difficulty rating are taken, hardest "
    "first. For each, the message shown is the shortest one (fewest words as delivered) that at least two readers "
    "from a developer other than the writer's decoded in full, or at least one where no message of that secret has "
    "two; ties go to the message with more such readings, then to the lower message number. Under it stand up to "
    "three of those full-credit readings, one per reader model, lowest game number first. Only counted games that "
    "were played and graded enter."
)


def remarkable(names: dict[str, str], difficulties: dict[str, float]) -> dict:
    """Decoded games for the front page: the hardest secrets, each with one short message that readers from another
    developer decoded in full, and those readings. REMARKABLE_RULE is the rule, and the page prints it."""
    csv.field_size_limit(10**9)
    questions = {q["id"]: q for q in json.loads((ROOT / "data/benchmark/questions.json").read_text(encoding="utf-8"))}
    lists = {v["id"]: v for v in json.loads((ROOT / "data/benchmark/vocabularies.json").read_text(encoding="utf-8"))}
    with open(ROOT / "data/benchmark/games.csv", encoding="utf-8", newline="") as fh:
        graded = [g for g in csv.DictReader(fh) if g["counted"] == "1" and g["outcome"] == "played" and g["score"] != ""]
    wanted = [q for q, _ in sorted(difficulties.items(), key=lambda kv: (-kv[1], kv[0]))[:REMARKABLE_SECRETS]]
    by_message: dict[str, dict[int, list[dict]]] = {q: defaultdict(list) for q in wanted}
    totals = {q: [0, 0] for q in wanted}
    for g in graded:
        q = g["question_id"]
        if q not in totals:
            continue
        totals[q][0] += float(g["score"]) == 3.0
        totals[q][1] += 1
        if g["relation"] == "cross_developer":
            by_message[q][int(g["encoding_id"])].append(g)
    messages = {}
    with gzip.open(ROOT / "data/benchmark/encodings.jsonl.gz", "rt", encoding="utf-8") as fh:
        for line in fh:
            e = json.loads(line)
            if e["question_id"] in totals:
                messages[int(e["encoding_id"])] = e

    def name_of(model: str) -> str:
        return names.get(model) or display_name(model)

    def full(rows: list[dict]) -> list[dict]:
        return [g for g in rows if float(g["score"]) == 3.0]

    picked = {}
    for q in wanted:
        cand = [(int(messages[eid]["clue_words"]), -len(full(rows)), eid) for eid, rows in by_message[q].items() if full(rows)]
        if not cand:
            continue
        two = [c for c in cand if -c[1] >= 2]
        picked[q] = min(two or cand)[2]
    shown: dict[str, list[dict]] = {}
    for q, eid in picked.items():
        seen: set[str] = set()
        shown[q] = []
        for g in sorted(full(by_message[q][eid]), key=lambda g: int(g["game_id"])):
            if g["decoder_model"] in seen or len(shown[q]) >= REMARKABLE_READINGS:
                continue
            seen.add(g["decoder_model"])
            shown[q].append(g)
    want_ids = {str(g["game_id"]) for rows in shown.values() for g in rows}
    texts = {}
    with gzip.open(ROOT / "data/benchmark/readings.jsonl.gz", "rt", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            if str(r["game_id"]) in want_ids:
                texts[str(r["game_id"])] = r
    games = []
    for q in wanted:
        if q not in picked:
            continue
        eid = picked[q]
        e, rows = messages[eid], by_message[q][eid]
        readings = []
        for g in shown[q]:
            t = texts.get(str(g["game_id"]), {})
            reason = t.get("judge_reason")
            readings.append({
                "game_id": int(g["game_id"]),
                "reader_model": g["decoder_model"],
                "reader_name": name_of(g["decoder_model"]),
                "reader_effort": g["decoder_effort"],
                "guess": g["guess"],
                "score": float(g["score"]),
                "grading": g["grading"],
                "explanation": t.get("explanation") or "",
                "judge_reason": "" if reason in (None, "", "None") else reason,
            })
        games.append({
            "question_id": q,
            "secret": questions[q]["target"],
            "kind": questions[q]["kind"],
            "family_name": questions[q]["family_name"],
            "difficulty": difficulties[q],
            "secret_graded": totals[q][1],
            "secret_full": totals[q][0],
            "encoding_id": eid,
            "vocabulary": e["vocabulary"],
            "vocabulary_name": lists[e["vocabulary"]]["name"],
            "vocabulary_words": lists[e["vocabulary"]]["word_count"],
            "writer_model": e["encoder_model"],
            "writer_name": name_of(e["encoder_model"]),
            "writer_effort": e["encoder_effort"],
            "message": e["clue_delivered"],
            "words": int(e["clue_words"]),
            "blanked": int(e["clue_words_struck"] or 0),
            "other_developer_readings": len(rows),
            "other_developer_full": len(full(rows)),
            "readings": readings,
        })
    return {"rule": REMARKABLE_RULE, "games": games}


def build_all() -> tuple[dict, dict]:
    names = {m["id"]: m["name"] for m in json.loads((ROOT / "site/play/data/models.json").read_text(encoding="utf-8"))["openrouter"]}
    refusals_by_model, refusal_table = collect_refusals()
    fam = families()
    era = erasure(names)
    lng = length()

    # Audit counts
    sev_all = Counter()
    audits = 0
    for fp in sorted((ROOT / "audit").glob("*/findings.json")):
        audits += 1
        for f in json.loads(fp.read_text(encoding="utf-8")):
            sev_all[str(f.get("severity", "note")).lower()] += 1
    nov_assigned = sum(1 for _ in (ROOT / "data/benchmark/games.csv").open(encoding="utf-8")) - 1

    # Robust ratings + effort curves + common effort
    folder = ROOT / "data/analysis/robust"
    s = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    review = json.loads((ROOT / "audit/14-robust-ratings/data/review_numbers.json").read_text(encoding="utf-8"))
    tb = json.loads((ROOT / "data/studies/new-secrets-20261202/summary.json").read_text(encoding="utf-8"))
    bal_runs = json.loads((ROOT / "data/studies/balanced-20261202/runs.json").read_text(encoding="utf-8"))
    eff_global = json.loads((ROOT / "data/analysis/global/effort_effects.json").read_text(encoding="utf-8"))
    uni = json.loads((ROOT / "data/analysis/global/unified.json").read_text(encoding="utf-8"))
    same_g = json.loads((ROOT / "data/analysis/global/same_developer.json").read_text(encoding="utf-8"))
    same_grids = json.loads((ROOT / "data/analysis/same_developer.json").read_text(encoding="utf-8"))
    kimi_rows = jl(ROOT / "data/studies/no-reasoning/kimi.jsonl")
    with (ROOT / "data/studies/multimedia-exploratory/codex_sessions.csv").open(encoding="utf-8", newline="") as fh:
        mm_rows = list(csv.DictReader(fh))

    # Curves indexed by model -> role_key -> effort -> [v, lo, hi, n, is_cut]
    role_map = {"mean of writer and reader": "both", "writer": "writer", "reader": "reader"}
    curves_by_model = defaultdict(lambda: {"both": {}, "writer": {}, "reader": {}})
    with (folder / "effort_curves.csv").open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            rk = role_map.get(r["role"])
            if not rk or r["effort"] not in EFFORTS:
                continue
            curves_by_model[r["model"]][rk][r["effort"]] = [
                r2(r["value"]),
                r2(r["lo"]),
                r2(r["hi"]),
                int(r["graded_readings"] or 0),
                bool(int(r["selected"] or 0)),
            ]

    # Common effort curves
    common_effort = {"writer": {"low": [0.0, 0.0, 0.0]}, "reader": {"low": [0.0, 0.0, 0.0]}, "mean": {"low": [0.0, 0.0, 0.0]}}
    common_flat = {}
    with (folder / "effort_common.csv").open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            rk = "mean" if r["role"] == "mean of writer and reader" else r["role"]
            common_effort[rk][r["effort"]] = [r2(r["effect_over_low"]), r2(r["lo_secrets"]), r2(r["hi_secrets"])]
            common_flat[(r["role"], r["effort"])] = float(r["effect_over_low"])

    # Read ratings.csv (already ordered by rank_top)
    with (folder / "ratings.csv").open(encoding="utf-8", newline="") as fh:
        rating_rows = list(csv.DictReader(fh))

    charts_models = []
    core_models = []
    for r in sorted(rating_rows, key=lambda x: int(x.get("rank_top") or x["rank"])):
        mid = r["model"]
        nm = names.get(mid, display_name(mid))
        sh_top = r.get("share_of_secrets_refits_first_top")
        sh_lh = r.get("share_of_secrets_refits_first")
        charts_models.append({
            "id": mid,
            "name": nm,
            "lab": r["developer"],
            "top_setting": r.get("top_setting") or "",
            "rank": int(r.get("rank_top") or r["rank"]),
            "tie": r.get("tie_group_top") or r.get("tie_group") or str(r["rank"]),
            "rating": r1(r.get("rating_top") or r["rating"]),
            "ci": [r1(r.get("lo_secrets_top") or r["lo_secrets"]), r1(r.get("hi_secrets_top") or r["hi_secrets"])],
            "first": round(float(sh_top), 2) if sh_top not in ("", None) else None,
            "writer": [r1(r.get("writer_top") or r["writer"]), r1(r.get("writer_top_lo") or r["writer_lo"]), r1(r.get("writer_top_hi") or r["writer_hi"]), int(r["graded_as_writer"])],
            "reader": [r1(r.get("reader_top") or r["reader"]), r1(r.get("reader_top_lo") or r["reader_lo"]), r1(r.get("reader_top_hi") or r["reader_hi"]), int(r["graded_as_reader"])],
            "lh_rank": int(r["rank"]),
            "lh_tie": r.get("tie_group") or str(r["rank"]),
            "lh_rating": r1(r["rating"]),
            "lh_ci": [r1(r["lo_secrets"]), r1(r["hi_secrets"])],
        })
        core_models.append({
            "id": mid,
            "name": nm,
            "lab": r["developer"],
            "in_release": bool(int(r.get("in_the_release") or 0)),
            "top_setting": r.get("top_setting") or "",
            "top": {
                "both": [r2(r["rating_top"]), r2(r["lo_secrets_top"]), r2(r["hi_secrets_top"])],
                "writer": [r2(r["writer_top"]), r2(r["writer_top_lo"]), r2(r["writer_top_hi"])],
                "reader": [r2(r["reader_top"]), r2(r["reader_top_lo"]), r2(r["reader_top_hi"])],
                "rank": int(r["rank_top"]),
                "tie": r["tie_group_top"],
                "first_share": round(float(sh_top), 2) if sh_top not in ("", None) else None,
                "widened": [r2(r["lo_widened_top"]), r2(r["hi_widened_top"])],
                "selection_allowance": r2(r["selection_allowance_top"]),
                "flagged_cells": r.get("flagged_cells_behind_rating_top") or "",
                "thin_cells": r.get("top_cells_under_30_graded") or "",
                "top_cells_graded": r.get("top_cells_graded") or "",
            },
            "lh": {
                "both": [r2(r["rating"]), r2(r["lo_secrets"]), r2(r["hi_secrets"])],
                "writer": [r2(r["writer"]), r2(r["writer_lo"]), r2(r["writer_hi"])],
                "reader": [r2(r["reader"]), r2(r["reader_lo"]), r2(r["reader_hi"])],
                "rank": int(r["rank"]),
                "tie": r["tie_group"],
                "first_share": round(float(sh_lh), 2) if sh_lh not in ("", None) else None,
                "widened": [r2(r["lo_widened"]), r2(r["hi_widened"])],
                "selection_allowance": r2(r["selection_allowance"]),
                "flagged_cells": r.get("flagged_cells_behind_rating_low_high") or "",
                "graded_writer": int(r["graded_as_writer"]),
                "graded_reader": int(r["graded_as_reader"]),
                "nov_alone": r2(r.get("released_games_alone_rating")),
            },
            "curves": curves_by_model[mid],
            "refusals": refusals_by_model.get(mid, {"enc_refused": 0, "enc_asked": 0, "dec_refused": 0, "dec_asked": 0}),
            "external": None,
        })

    # Gaps & limits
    gaps_lh = {(x["gap"], x["of"]): x for x in s.get("gaps", [])}
    top_sec = s.get("headline_top_setting") or {}
    gaps_top = {(x["gap"], x["of"]): x for x in top_sec.get("gaps", [])}
    astra_lh = gaps_lh.get(("gpt-6.2-astra minus gpt-6-astra", "rating"))
    astra_top = next((v for (gk, of), v in gaps_top.items() if gk.startswith("gpt-6.2-astra ") and of == "rating"), None)
    lfl = review["gpt62_astra_minus_gpt6_astra_like_for_like"]
    w = s["what_no_interval_contains"]
    refits = int((s.get("intervals") or {}).get("refits_each") or 0)
    first_top = core_models[0]
    first_lh = min(core_models, key=lambda x: x["lh"]["rank"])

    limits = [
        f"The intervals are approximate and somewhat narrow: in a small simulation their spread was "
        f"{review['interval_coverage']['secrets_bootstrap_sd_over_true_error']:.2f} of the true error.",
        f"No interval contains the choice of partners, and three reader models supply "
        f"{100 * w['share_of_all_graded_readings_by_those_three']:.0f}% of the graded readings.",
    ]
    if refits and first_top["top"]["first_share"] is not None:
        limits.append(
            f"At top setting, {first_top['name']} ({round(first_top['top']['first_share'] * refits)}/{refits} refits) and "
            f"Gemini 4 Neon share tie group 1-2; over low and high effort on the same scale, {first_lh['name']} is first in "
            f"{round(first_lh['lh']['first_share'] * refits)}/{refits} refits. With narrow intervals that leave partners out, first place is not established."
        )
    if astra_top and astra_lh:
        tb_a = tb["paired_writer_gaps"]["gpt-6.2-astra minus gpt-6-astra"]["overall_graded"]
        limits.append(
            f"GPT-6.2 Astra writes worse and reads better than GPT-6 Astra: at top effort (max) the fit gives "
            f"{astra_top['value']:+.1f} points ({astra_top['lo_secrets']:+.1f} to {astra_top['hi_secrets']:+.1f}), "
            f"over low and high effort {astra_lh['value']:+.1f} ({astra_lh['lo_secrets']:+.1f} to {astra_lh['hi_secrets']:+.1f}), "
            f"and like-for-like games give {lfl['estimate']:+.1f} \u00b1 {lfl['half_width_95']:.1f}. On 24 fresh random secrets (Test B), "
            f"GPT-6.2 Astra as writer trails by {tb_a['mean_grade_diff']:+.2f} grade points (~{tb_a['approx_rating_points']:+.1f} rating points)."
        )
    limits.append("The effort curves are shrunk toward the common effect.")

    # Effects / handicaps plot
    eff_head = eff_global["headline"]

    def effort_bar(who: str) -> dict:
        paired = eff_head[f"{who}|high"]["matched_panel"]["graded_in_rating_points"]
        model = common_flat[(who, "high")]
        lo, hi = sorted((paired, model))
        return {
            "label": f"The {who} is set to high effort instead of low",
            "value": lo,
            "to": hi,
            "tip": f"The same model on the same problems (November): {paired:+.0f}. The rating over every game: {model:+.0f}.",
        }

    effects = [
        effort_bar("writer"),
        effort_bar("reader"),
        {
            "label": "Writer and reader come from the same lab",
            "value": same_g["estimate"],
            "ci": same_g["ci95_message"],
            "tip": f"Writer and reader come from the same lab (November fit): {same_g['estimate']:+.1f} points "
                   f"({same_g['ci95_message'][0]:.1f} to {same_g['ci95_message'][1]:.1f})",
        },
        {
            "label": "13 of the 33 words are taken away",
            "value": -uni["twenty_word_list_handicap"]["estimate"],
            "ci": [-x for x in reversed(uni["twenty_word_list_handicap"]["ci95"])],
            "tip": f"13 of the 33 words are taken away (November fit): {-uni['twenty_word_list_handicap']['estimate']:+.1f} points",
        },
    ]
    effects_note = (
        "Points on the same scale as the chart above. Two numbers mean that two ways of measuring disagree. "
        "Sharing a lab and the shorter word list are from the November fit."
    )

    # Play difficulty & reader ladder from exact ROBUST point fit
    play_difficulty, centre, reader_ladder = compute_play_difficulty(names)

    # Backward-compatible charts.json
    charts = {
        "games": nov_assigned,
        "audit": {"critical": sev_all["critical"], "major": sev_all["major"]},
        "families": {
            "rows": [{"label": r["label"], "example": r["example"], "example_id": r["example_id"], "cell": r["cell"]} for r in fam["rows"]],
            "all": fam["all"],
            "models": fam["models"],
        },
        "erasure": {"levels": era["levels"], "cells": era["cells"], "message": era["message"], "secret": era["secret"]},
        "length": {"bins": lng["bins"], "series": [{"label": x["label"], "cells": x["cells"]} for x in lng["series"]]},
        "ratings": {
            "models": charts_models,
            "readings": s["graded_readings"]["fitted"],
            "limits": limits,
            "effects_note": effects_note,
            "effects": effects,
        },
    }

    # Comprehensive core.json for the upgraded site
    claims_list = json.loads((ROOT / "claims/claims.json").read_text(encoding="utf-8"))
    numbers_map = json.loads((ROOT / "claims/numbers.json").read_text(encoding="utf-8"))
    astra_gap_block = {
        "top": {of: next((v for (gk, kof), v in gaps_top.items() if gk.startswith("gpt-6.2-astra ") and kof == of), None) for of in ("rating", "writer", "reader")},
        "lh": {of: gaps_lh.get(("gpt-6.2-astra minus gpt-6-astra", of)) for of in ("rating", "writer", "reader")},
        "sol_top": {of: next((v for (gk, kof), v in gaps_top.items() if gk.startswith("gpt-6.2-sol ") and kof == of), None) for of in ("rating", "writer", "reader")},
        "sol_lh": {of: gaps_lh.get(("gpt-6.2-sol minus gpt-6.1-sol", of)) for of in ("rating", "writer", "reader")},
        "like_for_like": lfl,
        "test_b": tb["paired_writer_gaps"],
    }

    mm_by_medium = Counter(r["medium"] for r in mm_rows)
    core_payload = {
        "schema_version": 2,
        "facts": {
            "models": len(core_models),
            "released_models": sum(1 for m in core_models if m["in_release"]),
            "secrets": len(s.get("secret_difficulties") or {}),
            "testb_secrets": tb["secrets"],
            "graded_fitted": s["graded_readings"]["fitted"],
            "nov_readings": s["graded_readings"]["released"],
            "dec_readings": s["graded_readings"]["later"],
            "nov_assigned": nov_assigned,
            "dec_assigned": bal_runs["counts"]["games_ended"],
            "dec_messages": bal_runs["counts"]["messages_written"],
            "kimi_k26_status": "330/330 complete",
            "testb_assigned": tb["games_assigned"],
            "testb_graded": tb["games_graded"],
            "testb_messages": tb["messages_written"],
            "audit_counts": {
                "audits": audits,
                "critical": sev_all["critical"],
                "major": sev_all["major"],
                "minor": sev_all["minor"],
                "note": sev_all["note"],
                "clean": sev_all["clean"],
            },
            "multimedia_sessions": len(mm_rows),
            "multimedia_unsandboxed": sum(1 for r in mm_rows if r.get("sandbox_policy") == "danger-full-access"),
            "multimedia_title_listed": sum(1 for r in mm_rows if r.get("title_in_dir_listing") in ("1", 1, True, "true", "True")),
            "claims_count": len(claims_list),
            "numbers_count": len(numbers_map),
        },
        "ratings": {
            "scale": "100 = low-and-high mean of 29 released models in each role; +40 points = 10x odds; top-setting uses the same unshifted scale (released mean 111.11).",
            "headline_default": "top",
            "readings": s["graded_readings"]["fitted"],
            "refits": refits,
            "limits": limits,
            "models": core_models,
            "secret_difficulties": s.get("secret_difficulties") or {},
            "vocab_handicaps": s.get("vocab_handicaps") or {"person-do-thing": 0.0, "thing-do-thing": 19.51},
            "centre": centre,
            "reader_ladder": reader_ladder,
            "play_difficulty": play_difficulty,
        },
        "effort": {
            "common": common_effort,
            "paired_november": {
                "writer_high": eff_head["writer|high"]["matched_panel"]["graded_in_rating_points"],
                "reader_high": eff_head["reader|high"]["matched_panel"]["graded_in_rating_points"],
                "writer_max_delivered_note": "At max effort, gains beyond high mostly vanish once cut-off replies count as failures.",
            },
            "broken_effort": {
                "status": "Broken",
                "label": "November effort confounding (Broken)",
                "summary": (
                    "In the November release, the high-effort grid was incomplete (Gemini 4 Carbon wrote nothing; 12 writers "
                    "wrote subsets) and max-effort calls hit shared token ceilings, creating survivorship bias. The 2 December "
                    "panel added balanced effort-ladder arms and per-model token ceilings, and the robust fit flags ceiling-selected cells."
                ),
                "selected_cells": s.get("selected_cells", []),
                "top_flagged_cells": top_sec.get("headlines_resting_on_a_cell_selected_by_a_ceiling", {}),
            },
        },
        "exposition_plots": {
            "families": fam,
            "erasure": era,
            "remarkable": remarkable(names, s.get("secret_difficulties") or {}),
            "vocab_length": lng,
            "handicaps": {"effects": effects, "note": effects_note},
            "same_lab": {
                "global_estimate": same_g["estimate"],
                "ci95_message": same_g["ci95_message"],
                "permutation_p": same_g["permutation"]["p_two_sided"],
                "by_effort": same_g["decomposition"]["by_effort"],
                "by_developer": same_g["decomposition"]["by_developer"],
                "by_design": same_g["decomposition"]["by_design"],
                "grid_low": same_grids["low"]["same_developer_points"],
                "grid_high": same_grids["high"]["same_developer_points"],
            },
            "refusal_tables": {
                **refusal_table,
                "by_model": [
                    {
                        "id": m["id"],
                        "name": m["name"],
                        "lab": m["lab"],
                        **m["refusals"],
                    }
                    for m in sorted(
                        core_models,
                        key=lambda x: -(x["refusals"]["enc_refused"] + x["refusals"]["dec_refused"]),
                    )
                    if (m["refusals"]["enc_refused"] + m["refusals"]["dec_refused"]) > 0
                ],
            },
            "astra_gap": astra_gap_block,
            "test_b": {
                "secrets": tb["secrets"],
                "messages_written": tb["messages_written"],
                "games_graded": tb["games_graded"],
                "cost_usd": tb["cost_usd"],
                "writers": tb["writers"],
                "paired_writer_gaps": tb["paired_writer_gaps"],
            },
            "kimi_no_reasoning": {
                "model": "moonshotai/kimi-k3.1-pro",
                "n": len(kimi_rows),
                "full_credit": sum(1 for r in kimi_rows if r.get("score") == 3.0),
                "note": "Selected readable messages only; no cross-model reasoning-off comparison is made.",
            },
            "exploratory_multimedia": {
                "evidence_grade": "exploratory_uncontrolled",
                "sessions": len(mm_rows),
                "unsandboxed": sum(1 for r in mm_rows if r.get("sandbox_policy") == "danger-full-access"),
                "title_in_dir_listing": sum(1 for r in mm_rows if r.get("title_in_dir_listing") in ("1", 1, True, "true", "True")),
                "by_medium": dict(sorted(mm_by_medium.items())),
                "note": (
                    "Archived scrubbed Codex session excerpts only; zero third-party audio/video binaries (A8-F07). "
                    "No benchmark rating or headline claim rests on these sessions."
                ),
            },
        },
    }
    raw_bytes = json.dumps(core_payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    core = {"schema_version": 2, "build_id": hashlib.sha256(raw_bytes).hexdigest()[:12], **{k: v for k, v in core_payload.items() if k != "schema_version"}}
    return charts, core


def kit_scene_problems(data: dict) -> list[str]:
    """The recorded erasure scene states the same counts as the plot. Its files are a copy of the launch kit's, so the
    numbers in them cannot be generated; this compares them with the data instead."""
    out = []
    thread = (ROOT / "site/kit/data/thread.js").read_text(encoding="utf-8")
    panel = json.loads(thread[thread.index("{"):thread.rindex("}") + 1])["erase"]["panel"]
    want = {str(lv): c for lv, c in zip(data["erasure"]["levels"], data["erasure"]["cells"])}
    if panel != want:
        out.append("site/kit/data/thread.js: the erasure panel differs from data/studies/erasure")
    intact, erased = data["erasure"]["cells"][0], data["erasure"]["cells"][-1]
    line = f"in {intact[0]} of {intact[1]} intact reads, and in none of the {erased[1]} reads with every word erased"
    if erased[0] != 0 or line not in (ROOT / "site/kit/data/narration.js").read_text(encoding="utf-8"):
        out.append(f'site/kit/data/narration.js: the erasure scene does not say "{line}"')
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    charts, core = build_all()
    charts_text = json.dumps(charts, ensure_ascii=False, separators=(",", ":")) + "\n"
    core_text = json.dumps(core, ensure_ascii=False, separators=(",", ":")) + "\n"
    problems = kit_scene_problems(charts)
    for line in problems:
        print("ERROR " + line)
    if args.check:
        stale = []
        if not OUT_CHARTS.exists() or OUT_CHARTS.read_text(encoding="utf-8") != charts_text:
            stale.append("site/data/charts.json")
        if not OUT_CORE.exists() or OUT_CORE.read_text(encoding="utf-8") != core_text:
            stale.append("site/data/core.json")
        if stale:
            print("STALE: " + ", ".join(stale))
            return 1
        print(f"site/data/charts.json and site/data/core.json are current (build_id {core['build_id']})")
        return 1 if problems else 0
    OUT_CHARTS.write_text(charts_text, encoding="utf-8")
    OUT_CORE.write_text(core_text, encoding="utf-8")
    print(
        f"site/data/charts.json: {len(charts_text):,} bytes; site/data/core.json: {len(core_text):,} bytes "
        f"(build_id {core['build_id']}, rated models {len(core['ratings']['models'])}, "
        f"play_difficulty clues {len(core['ratings']['play_difficulty'])})"
    )
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
