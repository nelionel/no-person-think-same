"""Recount the manuscript's secondary numbers (C5, C6, C10, C12, C14, C15 and appendix items) from the most
primary file available, independently of the anc/ scripts.

Usage: python3 -B scripts/secondary_checks.py --repo ~/UniversalSemanticTunneling
          [--media "~/Documents/ChatGPT/Sound&Video/Person Say Thing"]
          [--numeric "~/Documents/ChatGPT/Wrap up claude sessions/outputs/Fable decimal encodings"]
          [--refit data/refit_ratings.json] [--out data/secondary_checks.json]
"""
import argparse
import csv
import gzip
import hashlib
import io
import json
import re
import struct
import wave
from collections import Counter, defaultdict
from math import sqrt
from pathlib import Path
from statistics import NormalDist

import numpy as np
from scipy.stats import hypergeom

H = {}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def rd(path, base=None):
    b = Path(path).read_bytes()
    H[str(path if base is None else Path(path).relative_to(base))] = sha(b)
    return b


def js(path, base=None):
    return json.loads(rd(path, base))


def games(path, base):
    return list(csv.DictReader(io.StringIO(rd(path, base).decode("utf-8-sig"))))


# ---------------- MOVER (Tang 2022-style, equal stratum weights) and exact stratified conditional test
def wilson(k, n, z=NormalDist().inv_cdf(.975)):
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return mid - half, mid + half


def mover_and_exact(cells):
    """cells: list of (a=successes arm A, b=successes arm B, n per arm). Estimand: mean over strata of (b-a)/n."""
    L = len(cells)
    d = sum((b - a) / n for a, b, n in cells) / L
    lo2 = hi2 = 0.0
    law = np.array([1.0])
    for a, b, n in cells:
        la, ua = wilson(a, n)
        lb, ub = wilson(b, n)
        lo2 += (b / n - lb) ** 2 + (ua - a / n) ** 2
        hi2 += (ub - b / n) ** 2 + (a / n - la) ** 2
        law = np.convolve(law, hypergeom.pmf(np.arange(n + 1), 2 * n, a + b, n))
    obs = sum(b for _, b, _ in cells)
    tot = sum(a + b for a, b, _ in cells)
    p = float(law[np.abs(2 * np.arange(len(law)) - tot) >= abs(2 * obs - tot)].sum())
    return {"delta": d, "lo95": max(-1, d - sqrt(lo2) / L), "hi95": min(1, d + sqrt(hi2) / L), "p_two_sided": p}


def mp4_tracks(raw):
    """Return movie (mvhd) duration and per-track (mdhd) durations from an MP4/M4A file."""
    def boxes(s, e):
        while s + 8 <= e:
            size, tag = struct.unpack_from(">I4s", raw, s)
            off = 8
            if size == 1:
                size = struct.unpack_from(">Q", raw, s + 8)[0]
                off = 16
            size = size or (e - s)
            yield tag, s + off, s + size
            s += size
    out = {"tracks": []}
    for tag, s, e in boxes(0, len(raw)):
        if tag == b"moov":
            for t2, a, b in boxes(s, e):
                if t2 == b"mvhd":
                    v = raw[a]
                    sc, du = struct.unpack_from(">IQ" if v else ">II", raw, a + (20 if v else 12))
                    out["movie"] = du / sc
                if t2 == b"trak":
                    tr = {}
                    for t3, c, d in boxes(a, b):
                        if t3 == b"mdia":
                            for t4, f, g in boxes(c, d):
                                if t4 == b"mdhd":
                                    v = raw[f]
                                    sc, du = struct.unpack_from(">IQ" if v else ">II", raw, f + (20 if v else 12))
                                    tr["duration"] = du / sc
                                    tr["timescale"] = sc
                                if t4 == b"hdlr":
                                    tr["handler"] = raw[f + 8:f + 12].decode()
                    out["tracks"].append(tr)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--media", type=Path, default=Path("~/Documents/ChatGPT/Sound&Video/Person Say Thing"))
    ap.add_argument("--numeric", type=Path, default=Path("~/Documents/ChatGPT/Wrap up claude sessions/outputs/Fable decimal encodings"))
    ap.add_argument("--refit", type=Path, default=Path(__file__).resolve().parent.parent / "data" / "refit_ratings.json")
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent.parent / "data" / "secondary_checks.json")
    a = ap.parse_args()
    repo = a.repo.expanduser().resolve()
    media = a.media.expanduser()
    numeric = a.numeric.expanduser()
    anc = repo / "docs/preprint/anc"
    out = {}

    # ---------------- C5 ten-word clues (dashboard explorer files, the same study exports extract.py reads)
    sweeps = {}
    for vocab in ("person-do-thing", "gen-z-v2", "bear-eat-fish-v1", "brain-fuck-v1"):
        idx = js(repo / f"site/review/short-followup/explorer-{vocab}.json", repo)
        rows = []
        for q, levels in idx["cases"].items():
            draws = levels.get("10", {})
            row = draws.get("near-twins") or draws.get("ten-word-sweep")
            if row:
                src = "near-twins" if draws.get("near-twins") else "ten-word-sweep"
                c = [d for d in row["readers"] if d["slot"] == "carbon"]
                rows.append({"q": q, "src": src, "words": row["written"], "crossed": row["crossed"], "effort": row["effort"],
                             "grade": c[0]["score"] if c else None, "n_carbon": len(c)})
        sweeps[vocab] = {"targets": len(rows), "full": sum(r["grade"] == 3 for r in rows),
                         "efforts": dict(Counter(r["effort"] for r in rows)), "sources": dict(Counter(r["src"] for r in rows)),
                         "words": dict(Counter(r["words"] for r in rows)), "crossed": dict(Counter(r["crossed"] for r in rows)),
                         "ids": sorted(r["q"] for r in rows)}
    out["C5"] = {"sweeps": sweeps, "same_19_targets": len({tuple(v["ids"]) for v in sweeps.values()}) == 1}

    # ---------------- C6 five-family readers
    five = js(repo / "site/review/short-followup/pdt-five-family-readers.json", repo)
    fam = []
    for r in five["records"]:
        reads = [{"model": v["model"], "effort": v["effort"], "guess": v["guess"], "score": v["score"]} for v in r["original_readers"]]
        reads += [{"model": v["model"], "effort": v["effort"], "guess": v["guess"], "score": v["rating"]["score"]} for v in r["decoder_rows"]]
        fam.append({"q": r["question"], "target": r["target"], "cap": r["cap"], "actual_words": r["actual_words"],
                    "clean": r["clean"]["text"] if isinstance(r.get("clean"), dict) else None,
                    "labs": len({x["model"].split("/")[0] for x in reads}), "full": sum(x["score"] == 3 for x in reads),
                    "reads": [(x["model"].split("/")[1], x["effort"], x["guess"], x["score"]) for x in reads],
                    "prompt_sha256": r.get("prompt_sha256")})
    prec = js(repo / "site/review/short-followup/precision-person-do-thing.json", repo)
    base = next(r for r in prec["records"] if r["cap"] == 10)
    out["C6"] = {"cases": fam, "precision_first_study": {"writer": base["writer"], "writer_effort": base["writer_effort"],
                 "clean": base["clean"]["text"], "words": base["clean"]["words"],
                 "readers": [(x["model"], x["guess"], x["rating"]["score"]) for x in base["decoder_rows"]]}}

    # ---------------- C10 Astra request audit (anc compact data; independent recount) + ledger cross-check
    ar = js(anc / "astra-requests.json", repo)
    calls = ar["calls"]
    by = defaultdict(lambda: {"calls": 0, "known": 0, "zero": 0})
    route = defaultdict(lambda: {"known": 0, "zero": 0})
    for c in calls:
        k = (c["model"], c["planned"], c["role"])
        by[k]["calls"] += 1
        if c["reasoning_tokens"] is not None:
            by[k]["known"] += 1
            by[k]["zero"] += c["reasoning_tokens"] == 0
            route[k + (c["provider"],)]["known"] += 1
            route[k + (c["provider"],)]["zero"] += c["reasoning_tokens"] == 0
    bad = [c for c in calls if c["planned"] != c["requested"]]
    paired = ar["paired"]
    m_old = np.mean([np.mean(p["grades"]["openai/gpt-6-astra"]) for p in paired])
    m_new = np.mean([np.mean(p["grades"]["openai/gpt-6.2-astra"]) for p in paired])
    led = games(repo / "docs/experiments/grids/levels/games.csv", repo)
    astra_ids = set()
    for r in led:
        if "astra" in r["encoder_model"] and r["encode_response_id"]:
            astra_ids.add(("enc", r["encode_response_id"]))
        if "astra" in r["decoder_model"] and r["decode_response_id"]:
            astra_ids.add(("dec", r["decode_response_id"]))
    out["C10"] = {"unique_calls": len(calls), "unique_ids": len({c["id_sha256"] for c in calls}),
                  "by_model_effort_role": {"|".join(k): v for k, v in sorted(by.items())},
                  "by_route": {"|".join(map(str, k)): v for k, v in sorted(route.items()) if k[1] == "low"},
                  "effort_field_lost": {"n": len(bad), "all_new_max_writer_requested_none": all(c["model"] == "openai/gpt-6.2-astra" and c["role"] == "encoder" and c["planned"] == "max" and c["requested"] is None for c in bad)},
                  "paired_clues": len(paired), "paired_targets": len({p["question"] for p in paired}),
                  "paired_mean_old": float(m_old), "paired_mean_new": float(m_new),
                  "ledger_unique_astra_response_ids": len(astra_ids)}

    # ---------------- effort ladder (appendix C) from the raw run folder
    lad = games(repo / "runs/matched-ladder-20261117/games.csv", repo)
    levels = {}
    for L in ("low", "high", "xhigh", "max"):
        g = [r for r in lad if r["decoder_effort"] == L]
        sc = [float(r["score_played"]) if r["outcome"] == "played" else 0.0 for r in g]
        levels[L] = {"assigned": len(g), "scored": sum(r["outcome"] == "played" for r in g), "outcomes": dict(Counter(r["outcome"] for r in g)),
                     "per_assignment": float(np.mean(sc)), "scored_mean": float(np.mean([float(r["score_played"]) for r in g if r["outcome"] == "played"]))}
    key = lambda r: (r["encode_response_id"], r["decoder_model"])
    X = {key(r): r for r in lad if r["decoder_effort"] == "xhigh"}
    M = {key(r): r for r in lad if r["decoder_effort"] == "max"}
    both = [k for k in M if k in X and M[k]["outcome"] == "played" and X[k]["outcome"] == "played"]
    pdiff = float(np.mean([float(M[k]["score_played"]) - float(X[k]["score_played"]) for k in both]))
    val = lambda r: float(r["score_played"]) if r["outcome"] == "played" else 0.0
    pa = {k: val(M[k]) - val(X[k]) for k in M if k in X}
    qof = {key(r): r["question_id"] for r in lad}
    byq = defaultdict(list)
    for k, v in pa.items():
        byq[qof[k]].append(v)
    qs = sorted(byq)
    rng = np.random.default_rng(11)
    boots = []
    for _ in range(20000):
        pick = rng.integers(0, len(qs), len(qs))
        vals = [v for i in pick for v in byq[qs[i]]]
        boots.append(np.mean(vals))
    out["ladder"] = {"levels": levels, "clues": len({r["encode_response_id"] for r in lad}), "readers": len({r["decoder_model"] for r in lad}),
                     "targets": len(qs), "caps": dict(Counter(r.get("decode_max_tokens", "") for r in lad)) if "decode_max_tokens" in lad[0] else None,
                     "pairs_both_finished": len(both), "paired_scored_diff": pdiff,
                     "per_assignment_diff": float(np.mean(list(pa.values()))), "pairs_total": len(pa),
                     "target_block_90_seed11_20000": np.quantile(boots, [.05, .95]).tolist()}

    # ---------------- frontier-probe self-play at different efforts
    fp = games(repo / "runs/frontier-probe-20261117/games.csv", repo)
    out["frontier_self_play"] = {"same_model_diff_effort": sum(r["encoder_model"] == r["decoder_model"] and r["encoder_effort"] != r["decoder_effort"] for r in fp),
                                 "same_model_same_effort": sum(r["encoder_model"] == r["decoder_model"] and r["encoder_effort"] == r["decoder_effort"] for r in fp),
                                 "assigned": len(fp)}

    # ---------------- effort gains from this audit's joint refit
    refit = json.loads(a.refit.read_bytes())
    J = refit["joint"]["request_checked"]["ratings"]
    base_models = sorted({k.split("@")[0] for k in J})
    gains = {"enc": [], "dec": []}
    members = []
    for m in base_models:
        lo, hi = J.get(m), J.get(m + "@high")
        if lo and hi and lo["enc"] is not None and hi["enc"] is not None and lo["dec"] is not None and hi["dec"] is not None:
            members.append(m)
            gains["enc"].append(hi["enc"] - lo["enc"])
            gains["dec"].append(hi["dec"] - lo["dec"])
    eff = js(repo / "site/review/effort.json", repo)
    out["effort_gains"] = {"models_with_low_and_high_both_roles": len(members), "mean_writer_gain": float(np.mean(gains["enc"])),
                           "mean_reader_gain": float(np.mean(gains["dec"])),
                           "dashboard_pooled": {"enc": eff["pooled"]["rest"]["enc"][-1]["gain"], "dec": eff["pooled"]["rest"]["dec"][-1]["gain"],
                                                "members": len(eff["pooled"]["rest"]["members"])},
                           "dashboard_pooled_definition_keys": list(eff["pooled"].keys())}

    # ---------------- C14 other masking studies
    neon = js(repo / "site/review/neon-perturbations.json", repo)
    S = neon["samples"]
    lv = sorted({s["level"] for s in S})
    def cells(rows, metric):
        cs = []
        for L in lv:
            o = [s for s in rows if s["level"] == L and s["clue"] == "original"]
            e = [s for s in rows if s["level"] == L and s["clue"] == "edited"]
            f = (lambda s: bool(s["full"])) if metric == "full" else (lambda s: s["rating"]["score"] == 3)
            cs.append((sum(map(f, o)), sum(map(f, e)), len(o)))
        return cs
    res = {}
    for cohort in ("pooled", "initial", "extension"):
        rows = S if cohort == "pooled" else [s for s in S if s["cohort"] == cohort]
        res[cohort] = {"full": mover_and_exact(cells(rows, "full")), "grade3": mover_and_exact(cells(rows, "grade3")),
                       "orig_full": sum(s["full"] for s in rows if s["clue"] == "original"),
                       "edit_full": sum(s["full"] for s in rows if s["clue"] == "edited"),
                       "orig_grade3": sum(s["rating"]["score"] == 3 for s in rows if s["clue"] == "original"),
                       "edit_grade3": sum(s["rating"]["score"] == 3 for s in rows if s["clue"] == "edited"),
                       "orig_mean_grade": float(np.mean([s["rating"]["score"] for s in rows if s["clue"] == "original"])),
                       "edit_mean_grade": float(np.mean([s["rating"]["score"] for s in rows if s["clue"] == "edited"])),
                       "n_per_arm": sum(s["clue"] == "original" for s in rows)}
    out["neon"] = {"levels": lv, "per_cell_sizes": dict(Counter(Counter((s["clue"], s["level"]) for s in S).values())),
                   "cohorts": dict(Counter(s["cohort"] for s in S)), "clue_words": {c["id"]: c["words"] for c in neon["clues"]},
                   "distinct_inputs_per_cell_min": min(len({s["input"] for s in S if s["clue"] == c and s["level"] == L}) for c in ("original", "edited") for L in lv),
                   "model": neon["model"], "effort": neon.get("effort"), "results": res,
                   "full_method": dict(Counter(s.get("full_method") for s in S))}
    car = js(repo / "site/review/encoding-robustness.json", repo)
    cr = defaultdict(lambda: [0, 0])
    for s in car["samples"]:
        cr[(s["clue"], s["level"])][0] += bool(s["full"])
        cr[(s["clue"], s["level"])][1] += 1
    out["carbon_masking"] = {"clues": [{k: c.get(k) for k in ("id", "words", "writer", "vocabulary", "original_crossed")} for c in car["clues"]],
                             "cells": {f"{k[0]}@{k[1]}": v for k, v in sorted(cr.items(), key=lambda kv: (kv[0][0], kv[0][1]))},
                             "samples": len(car["samples"]), "model": car.get("model"), "effort": car.get("effort")}
    hum = js(repo / "site/review/neon-v2-robustness.json", repo)
    out["humanity"] = {"target": hum["clues"][0].get("secret"), "words": hum["clues"][0].get("words"), "assigned": len(hum["samples"]),
                       "full": sum(bool(s["full"]) for s in hum["samples"]),
                       "mean_grade": float(np.mean([s["rating"]["score"] for s in hum["samples"]])), "model": hum.get("model")}
    dec = {}
    if numeric.exists():
        for length, name in [(64, "Astra 6.2 high - 50 decimal masks - 2026-11-22 041043.json"),
                             (256, "Astra 6.2 high - 50 masks on 256 digits - 2026-11-22 043337.json")]:
            d = js(numeric / name, numeric)
            words = lambda t: re.findall(r"[^\W_]+", t.casefold())
            hits = []
            for level in d["levels"]:
                for s in level["samples"]:
                    hits.append((level["target_percent"], words(s["received_text"]) == words(d["target"]), len(s["masked_string"])))
            dec[str(length)] = {"n": len(hits), "full": sum(h for _, h, _ in hits), "levels": sorted({l for l, _, _ in hits}),
                                "lengths": sorted({n for _, _, n in hits}), "target_words": len(words(d["target"]))}
    out["decimal"] = dec

    # ---------------- C12 Storm message (anc art file is the primary copy of the transmitted text)
    msg = gzip.decompress(rd(anc / "art/storm-message.txt.gz", repo)).decode()
    vocab = json.loads(rd(repo / "games/person-do-thing.json", repo))["words"]
    allowed = {w for grp in vocab.values() for w in grp}
    ws = msg.split()
    alpha = re.findall(r"[A-Za-z]+", msg)
    off = Counter(w.lower() for w in alpha if w.lower() not in allowed)
    out["C12"] = {"whitespace_words": len(ws), "alphabetic_components": len(alpha), "offlist": dict(off), "offlist_total": sum(off.values()),
                  "allowed_size": len(allowed)}

    # ---------------- protocol constants and vocabulary
    out["vocabulary"] = {g: len(v) for g, v in vocab.items()} | {"total": len(allowed)}

    # ---------------- appendix items from evidence/figure files and site exports
    fe = js(anc / "figure-evidence.json", repo)
    ev = js(anc / "evidence.json", repo)
    out["plato_S6"] = {k: fe["plato"].get(k) for k in fe["plato"] if k not in ("readings",)} | {
        "grades": [x["score"] for x in fe["plato"]["readings"]], "readers": [x["reader"] for x in fe["plato"]["readings"]]}
    wr = js(repo / "site/review/short-followup/word-range-person-do-thing.json", repo)
    pl = [r for r in wr["records"] if r["question"] == "F1"]
    out["plato_word_range"] = [{"cap": r["cap"], "words": r.get("actual_words"), "writer": r.get("writer"), "effort": r.get("writer_effort"),
                                "grades": {x["model"]: x["rating"]["score"] for x in r["decoder_rows"]}} for r in pl]
    out["studio"] = {k: {"words": v.get("words"), "cap": v.get("cap"), "vocabulary": v.get("vocabulary"), "effort": v.get("effort"),
                         "decodes": [(d["model"], d["guess"], d["score"]) for d in v.get("decodes", [])]}
                     for k, v in ev["studio"].items() if isinstance(v, dict) and "decodes" in v}
    out["five_word_threebody"] = {"words": fe["five_word"]["words"], "decodes": [(d["model"], d["guess"], d["score"]) for d in fe["five_word"]["decodes"]]}
    svg = js(repo / "site/review/svg-reconstructions/data.json", repo)
    out["svg"] = {k: svg.get(k) for k in ("assigned", "finished", "svg_count")}

    # ---------------- C15 media (from the owner's media folder, read-only), compared with evidence.json
    md = {}
    if media.exists():
        meta = json.loads(rd(media / "score-data.js", media).decode().split("=", 1)[1].strip().rstrip(";"))
        mv = set(meta["vocabulary"])
        for f in ("Go-See full score.txt", "No Person Say score.txt", "Tianshi Liefeng score.txt"):
            t = rd(media / "scores" / f, media).decode()
            w = re.findall(r"[^\W\d_]+", t.casefold())
            md[f] = {"words": len(w), "distinct": len(set(w)), "off_list": sum(x not in mv for x in w)}
        for wname in ("no-person-bass.wav", "no-person-drums.wav", "no-person-melody.wav", "no-person-vocal-synth.wav", "no-person-say.wav"):
            with open(media / "media" / wname, "rb") as fh:
                with wave.open(fh) as wv:
                    md[wname] = wv.getnframes() / wv.getframerate()
        raw = (media / "media" / "tianshi-liefeng.flac").read_bytes()[:64]
        field = int.from_bytes(raw[18:26], "big")
        md["tianshi-liefeng.flac"] = (field & ((1 << 36) - 1)) / (field >> 44)
        for name in ("tianshi-liefeng-source.m4a", "speaking-in-tongues.mp4", "compact-chinese.mp4", "go-see.mp4"):
            md[name] = mp4_tracks((media / "media" / name).read_bytes())
        txt = rd(media / "scores" / "Sound cue sheet.md", media).decode()
        md["sound_cue_mentions"] = {"E minor at 144 BPM": "E minor at 144 BPM" in txt, "84-bar": "84-bar" in txt, "150 BPM": "150 BPM" in txt}
    out["media"] = md
    out["media_evidence"] = {"movies": ev["media"]["movies"], "video_frames": ev["media"]["video_frames"], "fps": ev["media"]["video_fps"],
                             "section_matches": ev["media"]["section_matches"], "browser_score_parser": ev["media"]["browser_score_parser"],
                             "audio_tianshi": ev["media"]["audio"].get("天使裂縫"), "arrangement": ev["media"]["arrangement"]}
    # ---------------- small checks cited by individual claims rows (all script-backed)
    ic = {}
    se = js(repo / "site/review/short-encodings.json", repo)
    ic["plato_carbon"] = {str(int(r["cap"])): r["rating"]["score"] for r in se["records"] if r["question"] == "F1" and int(r["cap"]) in (25, 50)}
    ad = js(repo / "site/review/short-followup/pdt-additional-readers.json", repo)
    ic["plato_additional"] = {str(int(r["cap"])): {x["slot"]: x["rating"]["score"] for x in r["decoder_rows"]} for r in ad["records"] if r["question"] == "F1"}
    s6 = [r for run in ("plato-points-20261117", "plato-grok-20261117") for r in games(repo / "runs" / run / "games.csv", repo) if r["explanation_words"] == "614"]
    ic["s6"] = {"rows": len(s6), "writer": sorted({r["encoder_model"] for r in s6}), "writer_effort": sorted({r["encoder_effort"] for r in s6}),
                "struck": sorted({r["explanation_struck"] for r in s6}), "reader_efforts": dict(Counter(r["decoder_effort"] for r in s6)),
                "grades_by_reader": {m: sorted({float(r["score_played"]) for r in s6 if r["decoder_model"] == m}) for m in sorted({r["decoder_model"] for r in s6})}}
    # the excerpt printed in docs/preprint/figures/studio-plato.png, transcribed by eye from the PNG
    excerpt = ('Say thing like: "person think: other person feel no-good, see thing". But say real person, real other person, '
               'real thing. Thing no have real in? No make more good; say same. Person: far, far, far before. Person in hot place; '
               'place have many big think-person before.')
    s6enc = next(e for e in (json.loads(l) for l in rd(repo / "runs/plato-points-20261117/encodings.jsonl", repo).decode().splitlines() if l.strip())
                 if (e.get("clean") or {}).get("words") == 614 and e.get("error") is None)
    ic["s6_figure"] = {"excerpt_is_prefix_of_clue": s6enc["explanation"].startswith(excerpt),
                       "excerpt_game_words": len(re.findall(r"[a-z]+", excerpt.lower())), "excerpt_whitespace_tokens": len(excerpt.split()),
                       "clue_game_words": s6enc["clean"]["words"], "remaining_words_stated_in_figure": 566,
                       "png_sha256": sha(rd(repo / "docs/preprint/figures/studio-plato.png", repo))}
    caps = Counter()
    for l in rd(repo / "runs/matched-ladder-20261117/decodings.jsonl", repo).decode().splitlines():
        if l.strip():
            x = json.loads(l)
            if x.get("error") is None:
                caps[str(x.get("max_tokens"))] += 1
    ic["ladder_decode_caps"] = dict(caps)
    from scipy.stats import beta
    bad = 0
    for arm in ("original", "edited"):
        for L_, c in neon["intervals"][arm].items():
            rec = c["recovery"]
            k = round(rec["mean"] * 10)
            lo_ = 0.0 if k == 0 else beta.ppf(.025, k, 10 - k + 1)
            hi_ = 1.0 if k == 10 else beta.ppf(.975, k + 1, 10 - k)
            bad += abs(lo_ - rec["low"]) > 1e-6 or abs(hi_ - rec["high"]) > 1e-6
    ic["neon_clopper_pearson_mismatches"] = int(bad)
    ic["neon_interval_cells"] = sum(len(neon["intervals"][arm]) for arm in ("original", "edited"))
    if media.exists():
        with open(media / "media" / "person-say-thing.wav", "rb") as fh:
            with wave.open(fh) as wv:
                ic["reconstruction_wav_seconds"] = wv.getnframes() / wv.getframerate()
        raw = rd(media.parent / "Psycho God - Speaking in Tongues.html", media.parent)
        tag = b'<script type="application/json" id="score">'
        b0 = raw.index(tag) + len(tag)
        plan = json.loads(raw[b0:raw.index(b"</script>", b0)])
        ic["render_plan"] = {"sections": len(plan["sections"]), "shots": len(plan["shots"]), "duration": plan.get("duration"),
                             "starts": {s["title"]: s["start"] for s in plan["sections"]
                                        if s["title"] in ("The traveler and the truck", "The band enters", "End credits")}}
    out["inline_checks"] = ic

    out["source_sha256"] = H
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k not in ("source_sha256",)}, indent=1, ensure_ascii=False, default=str)[:30000])


if __name__ == "__main__":
    main()
