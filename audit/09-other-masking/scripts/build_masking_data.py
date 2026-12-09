#!/usr/bin/env python3
"""Build compact, source-hashed extracts of the "other masking" studies (audit 09).

Reads (never writes) the research checkout and the companion decimal-study folder, and writes:
  data/masking_reads.jsonl      one row per read: Neon (5 folders), Carbon two-clue study, decimal channel
  data/masking_summary.csv      study x arm x wave x mask level: reads, faithful, grade-3, mean grade
  data/masked_svg_inventory.csv model x mask level for the 120-assignment masked-SVG cohort (+ 792-cell matrix)
  data/integrity_checks.json    every structural check this script ran, with counts

Usage (from the new repository root or anywhere):
  python3 -B audit/09-other-masking/scripts/build_masking_data.py \
      --repo ~/UniversalSemanticTunneling \
      --numeric "~/Documents/ChatGPT/Wrap up claude sessions/outputs"

Standard library only. The benchmark's exact-match shortcut (pst/score.py) is re-implemented here so that no
code from the checkout is executed.
"""
import argparse
import csv
import gzip
import hashlib
import json
import re
import string
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "data"

# ----------------------------------------------------------------------------- helpers

_SHA_CACHE = {}


def sha_file(path):
    path = Path(path)
    key = str(path)
    if key not in _SHA_CACHE:
        h = hashlib.sha256()
        with path.open("rb") as handle:
            for block in iter(lambda: handle.read(1 << 20), b""):
                h.update(block)
        _SHA_CACHE[key] = h.hexdigest()
    return _SHA_CACHE[key]


def sha_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_bytes())


_ARTICLES = ("the ", "a ", "an ")


def _is_outer_mark(ch):
    return ch.isspace() or ch in string.punctuation or unicodedata.category(ch).startswith("P")


def normalise(text):
    """Copy of pst.score._normalise: lower case, single spaces, no outer punctuation, one leading article."""
    text = " ".join(text.lower().split())
    start, end = 0, len(text)
    while start < end and _is_outer_mark(text[start]):
        start += 1
    while end > start and _is_outer_mark(text[end - 1]):
        end -= 1
    text = text[start:end]
    for article in _ARTICLES:
        if text.startswith(article):
            return text[len(article):]
    return text


def exact_match(question, guess):
    """Copy of pst.score.shortcut: True when the guess equals the secret or a 3-point anchor after normalising."""
    if not isinstance(guess, str):
        return False
    wanted = {normalise(question["secret"])}
    wanted.update(normalise(a) for a in question.get("anchors", {}).get("3", []))
    wanted.discard("")
    return normalise(guess) in wanted


def identity(qid, guess):
    """Copy of results/carbon-masking-2026-11-18/analyze.identity (blind-label key)."""
    return hashlib.sha256((qid + "\n" + guess.strip()).encode()).hexdigest()[:16]


def words(text):
    """The decimal study's scoring tokeniser (docs/preprint/anc/extract.py number_channels)."""
    return re.findall(r"[^\W_]+", (text or "").casefold())


CHECKS = []


def check(name, ok, detail=""):
    CHECKS.append({"check": name, "ok": bool(ok), "detail": detail})
    if not ok:
        print("CHECK FAILED:", name, detail, file=sys.stderr)
    return ok


# ----------------------------------------------------------------------------- Neon

NEON_FOLDERS = [
    # study, arm, wave, folder (relative to repo), clue id
    ("neon-curie", "original", "initial", "results/neon-masking-20261125", "D3-w0050"),
    ("neon-curie", "original", "additional", "results/neon-small-perturbations-20261125/original", "D3-w0050"),
    ("neon-curie", "edited", "initial", "results/neon-edited-curie-v3", "supplied-edited-curie-passage"),
    ("neon-curie", "edited", "additional", "results/neon-small-perturbations-20261125/edited", "supplied-edited-curie-passage"),
    ("neon-humanity", "humanity", "initial", "results/neon-humanity-v2", "supplied-humanity-passage"),
]

D3_LABEL_SHEETS = [
    "results/neon-masking-20261125/semantic-labels.json",
    "results/neon-edited-curie-v3/semantic-labels.json",
    "results/neon-small-perturbations-20261125/semantic-labels.json",
]
CARBON_SHEETS = [
    "results/carbon-masking-2026-11-18/crossing/blind-grades.csv",
    "results/carbon-masking-2026-11-18/extension/blind-grades.csv",
]


def label_book(repo, qid, secret, sheets, carbon=True):
    """All blind full-recovery decisions for one target. Conflicts across sheets are recorded, not hidden."""
    book, conflicts = {}, []
    sources = []
    if carbon:
        for rel in CARBON_SHEETS:
            with (repo / rel).open(newline="") as handle:
                for row in csv.DictReader(handle):
                    if row["target"] == secret and row["semantic_full"] in ("0", "1"):
                        sources.append((rel, row["grade_id"], row["guess"], int(row["semantic_full"])))
    for rel in sheets:
        path = repo / rel
        if not path.exists():
            continue
        for row in read_json(path):
            sources.append((rel, row["id"], row["guess"], int(row["full"])))
    for rel, gid, guess, full in sources:
        check(f"label id matches guess hash ({rel})", identity(qid, guess) == gid, gid)
        if gid in book and book[gid][1] != full:
            conflicts.append({"id": gid, "guess": guess, "first": book[gid], "second": (rel, full)})
        book.setdefault(gid, (rel, full, guess))
    return book, conflicts


def neon_rows(repo):
    rows = []
    question_d3 = read_json(repo / "results/neon-edited-curie-v3/plan.json")["question"]
    question_h = read_json(repo / "results/neon-humanity-v2/question.json")
    books = {}
    books["D3"], conflicts_d3 = label_book(repo, "D3", question_d3["secret"], D3_LABEL_SHEETS)
    books["humanity"], conflicts_h = label_book(repo, "humanity", question_h["secret"],
                                                ["results/neon-humanity-v2/semantic-labels.json"], carbon=False)
    check("no conflicting blind labels for D3 across all sheets", not conflicts_d3, json.dumps(conflicts_d3)[:500])
    check("no conflicting blind labels for humanity", not conflicts_h, json.dumps(conflicts_h)[:500])

    # recorded values: the dashboard exports that the preprint extractor read
    perturb = read_json(repo / "site/review/neon-perturbations.json")
    recorded = {}
    for s in perturb["samples"]:
        recorded[(s["clue"], s["wave"], s["source_sample_id"])] = s
    hum = read_json(repo / "site/review/neon-v2-robustness.json")
    for s in hum["samples"]:
        recorded[("humanity", "initial", s["id"])] = s

    prefixes = {}
    for study, arm, wave, rel, clue_id in NEON_FOLDERS:
        folder = repo / rel
        plan = read_json(folder / "plan.json")
        question = question_h if arm == "humanity" else question_d3
        qid = "humanity" if arm == "humanity" else "D3"
        masks = {m["id"]: m for m in plan["masks"]}
        check(f"{rel}: 50 jobs, 50 distinct masks", len(plan["jobs"]) == 50 and len(masks) == 50)
        check(f"{rel}: plan target", plan["target"] == question["secret"], plan["target"])
        for job in sorted(plan["jobs"], key=lambda j: (j["level"], j["mask"])):
            mask = masks[job["mask_id"]]
            prompt_path = folder / "prompts" / (job["prompt_sha256"] + ".txt")
            prompt = prompt_path.read_text(encoding="utf-8")
            check("prompt file hash", sha_text(prompt) == job["prompt_sha256"], str(prompt_path))
            check("prompt ends with masked text", prompt.endswith("\nEXPLANATION: " + mask["text"]), job["id"])
            prefix = prompt[: len(prompt) - len(mask["text"])]
            prefixes.setdefault(arm, set()).add(sha_text(prefix))
            low = prefix.casefold()
            leak = [w for w in ("curie", "penicillin", "humanity", "marie", "fleming", "antibiotic") if w in low]
            check("no target word in decoder instructions", not leak, f"{job['id']}: {leak}")
            check("blank count equals crossed count", mask["text"].count("___") == mask["crossed"], job["id"])
            answer_path = folder / "answers" / (job["id"] + ".json")
            answer = read_json(answer_path)
            decoding = answer.get("decoding") or {}
            rating = answer.get("rating") or {}
            guess = decoding.get("guess")
            # decoder receipts
            receipts = sorted((folder / "receipts" / job["id"] / "decoder").glob("*/receipt.json"))
            routes, finishes, statuses, reasoning_tokens, cost = [], [], [], 0, 0.0
            contents = []
            for rp in receipts:
                r = read_json(rp)
                routes.append(r["request"]["provider"]["only"][0])
                reply = r.get("reply") or {}
                finishes.append(reply.get("finish_reason"))
                statuses.append(reply.get("http_status"))
                usage = reply.get("usage") or {}
                reasoning_tokens += ((usage.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0)
                cost += r.get("charged_usd") or 0.0
                check("receipt seed equals registered seed", r["request"].get("seed") == job["seed"], str(rp))
                check("receipt effort high, temperature 1", r["request"].get("reasoning") == {"effort": "high"}
                      and r["request"].get("temperature") == 1.0, str(rp))
                check("receipt prompt hash", r["request"]["messages"][0]["content_sha256"] == job["prompt_sha256"], str(rp))
                contents.append(reply.get("returned_content") or "")
            # the selected reply's raw provider response must contain the stored guess
            final_receipt = folder / decoding["receipt"]
            gz = sorted((final_receipt.parent / "responses").glob("*.json.gz"))
            raw_guess = None
            if gz:
                raw = json.loads(gzip.decompress(gz[0].read_bytes()))
                full_text = raw["choices"][0]["message"]["content"] or ""
                try:
                    raw_guess = json.loads(full_text).get("guess")
                except ValueError:
                    m = re.match(r'^\s*\{\s*"guess"\s*:\s*', full_text)
                    if m:
                        raw_guess, _ = json.JSONDecoder(strict=False).raw_decode(full_text, m.end())
            check("stored guess equals raw provider response", raw_guess == guess or (raw_guess is None and guess in "".join(contents)),
                  f"{rel}/{job['id']}")
            # faithful: program exact match first, then the blind label book
            if exact_match(question, guess):
                faithful, decider = 1, "program: normalized exact match to secret or 3-point anchor"
            else:
                gid = identity(qid, guess)
                if gid in books[qid]:
                    src, faithful, _ = books[qid][gid]
                    decider = f"blind label in {src} (reviewer not recorded in file; preprint says Codex)"
                else:
                    faithful, decider = None, "no decision found"
            rec = recorded.get((arm, wave, job["id"]))
            rec_full = rec["full"] if rec else None
            rec_method = rec.get("full_method") if rec else None
            rec_score = (rec.get("rating") or {}).get("score") if rec else None
            check("recorded faithful equals recomputed", rec_full == faithful, f"{arm}/{wave}/{job['id']}: {rec_full} vs {faithful}")
            check("recorded grade equals answer file", rec_score == rating.get("score"), f"{arm}/{wave}/{job['id']}")
            rows.append({
                "study": study, "arm": arm, "wave": wave, "reported_in_preprint": True,
                "target": question["secret"], "clue_id": clue_id, "clue_words": plan["words"],
                "clue_writer": plan.get("writer") or plan.get("writer_label"), "clue_writer_effort": plan.get("writer_effort"),
                "mask_unit": "word type (all occurrences of a selected vocabulary word)",
                "mask_level_requested": job["level"], "mask_crossed": mask["crossed"],
                "mask_actual_percent": round(mask["actual_percent"], 4), "mask_draw": job["mask"],
                "mask_removed_types": mask["removed"], "eligible_subsets": mask["eligible_subsets"],
                "masked_clue_as_sent": mask["text"], "prompt_sha256": job["prompt_sha256"],
                "decoder_seed": job["seed"],
                "reader": plan["model"], "reader_effort": plan["effort"], "temperature": plan["temperature"],
                "reader_route_final": decoding.get("endpoint"), "reader_provider_final": decoding.get("provider"),
                "decoder_attempts": len(receipts), "decoder_routes": routes, "decoder_finish_reasons": finishes,
                "decoder_http_statuses": statuses, "reasoning_tokens": reasoning_tokens, "decoder_cost_usd": round(cost, 6),
                "decoded_at": answer.get("decoded_at"),
                "guess": guess, "parse_method": decoding.get("parse_method", "json"),
                "grade": rating.get("score"), "grade_method": rating.get("method"),
                "grade_model": rating.get("model"), "grade_why": rating.get("why"),
                "faithful_recomputed": faithful, "faithful_decider": decider,
                "faithful_recorded": rec_full, "faithful_recorded_method": rec_method,
                "source_path": f"{rel}/answers/{job['id']}.json", "source_sha256": sha_file(answer_path),
                "plan_path": f"{rel}/plan.json", "plan_sha256": sha_file(folder / "plan.json"),
            })
    check("original arm: one decoder-instruction prefix across both waves", len(prefixes["original"]) == 1)
    check("edited arm: one decoder-instruction prefix across both waves", len(prefixes["edited"]) == 1)
    check("original and edited arms share the same instruction prefix", prefixes["original"] == prefixes["edited"])
    return rows


# ----------------------------------------------------------------------------- Carbon two-clue study

CARBON = "results/carbon-masking-2026-11-18"


def carbon_latest(folder, ident):
    first_path = folder / "requests" / (ident + ".json")
    first = read_json(first_path) if first_path.is_file() else {}
    for wave in (folder / "continuation", folder / "retry256k"):
        rp = wave / "requests" / (ident + ".json")
        if rp.is_file():
            return first, read_json(rp), wave, rp
    return first, first, folder, first_path


def carbon_rows(repo):
    rows = []
    base = repo / CARBON
    questions = {}
    for line in (repo / "questions/rubric_v0.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            q = json.loads(line)
            questions[q["id"]] = q
    export = read_json(repo / "site/review/encoding-robustness.json")
    recorded = {s["id"]: s for s in export["samples"]}
    clue_meta = {c["id"]: c for c in export["clues"]}
    sheets = {}
    for wave in ("crossing", "extension"):
        with (base / wave / "blind-grades.csv").open(newline="") as handle:
            sheets[wave] = {r["grade_id"]: r for r in csv.DictReader(handle)}
    manual = read_json(base / "extension/manual-grades.json")
    for wave in ("crossing", "extension"):
        folder = base / wave
        masks = read_json(folder / "masks.json")
        for m in masks:
            ident, qid = m["id"], m["question"]
            if wave == "crossing":
                first, rec, used, rec_path = carbon_latest(folder, ident)
                eval_path = used / "evaluations" / (ident + ".json")
            else:
                rec_path = folder / "requests" / (ident + ".json")
                rec = read_json(rec_path)
                first = rec
                eval_path = folder / "evaluations" / (ident + ".json")
            state, guess = rec.get("state"), rec.get("guess")
            if eval_path.is_file():
                ev = read_json(eval_path)
                score, method = ev.get("score"), ev.get("method")
            elif state != "answered" or not guess:
                score, method = 0.0, "no_guess"
            elif exact_match(questions[qid], guess):
                score, method = 3.0, "exact"
            else:
                score, method = None, None
            if state == "answered" and guess:
                gid = identity(qid, guess)
                if exact_match(questions[qid], guess):
                    faithful, decider = 1, "program: normalized exact match to secret or 3-point anchor"
                else:
                    sheet_row = sheets[wave].get(gid)
                    faithful = int(sheet_row["semantic_full"]) if sheet_row and sheet_row["semantic_full"] in ("0", "1") else None
                    if wave == "extension" and gid in manual:
                        decider = f"{CARBON}/extension/manual-grades.json (reviewer not recorded; preprint says Codex)"
                        check("extension sheet agrees with manual-grades.json", faithful == manual[gid], gid)
                    else:
                        decider = f"{CARBON}/{wave}/blind-grades.csv (reviewer not recorded; preprint says Codex)"
            else:
                faithful, decider = 0, "program: no usable guess counted as unrecovered"
            prompt_path = folder / "prompts" / (m["prompt_sha256"] + ".txt")
            if not prompt_path.exists():
                prompt_path = base / "crossing" / "prompts" / (m["prompt_sha256"] + ".txt")
            prompt = prompt_path.read_text(encoding="utf-8")
            check("carbon prompt hash", sha_text(prompt) == m["prompt_sha256"], str(prompt_path))
            carbon_prefix, masked = prompt.rsplit("\nEXPLANATION: ", 1)
            leak = [w for w in ("curie", "penicillin", "cleopatra", "darwin", "moon", "marie") if w in carbon_prefix.casefold()]
            check("carbon: no target word in decoder instructions", not leak, f"{ident}: {leak}")
            check("carbon blank count", masked.count("___") == m["total_crossed"], ident)
            r = recorded[ident]
            check("carbon recorded faithful equals recomputed", r["full"] == faithful, f"{ident}: {r['full']} vs {faithful}")
            check("carbon recorded grade equals evaluation", (r.get("rating") or {}).get("score") == score, ident)
            check("carbon recorded guess equals raw record", r.get("guess") == guess, ident)
            rows.append({
                "study": "carbon-two-clue", "arm": qid, "wave": wave, "reported_in_preprint": True,
                "target": questions[qid]["secret"], "clue_id": f"{qid} ({clue_meta[qid]['source_run']})",
                "clue_words": clue_meta[qid]["words"], "clue_writer": clue_meta[qid]["model"],
                "clue_writer_effort": clue_meta[qid]["effort"], "vocabulary": clue_meta[qid]["vocabulary"],
                "mask_unit": "word type (all occurrences of a selected vocabulary word)",
                "mask_level_requested": m["mask_percent"], "mask_crossed": m["total_crossed"],
                "mask_actual_percent": m["actual_percent_crossed"], "mask_draw": m["mask_track"],
                "mask_removed_types": m.get("withheld_word_types"), "masked_clue_as_sent": masked,
                "prompt_sha256": m["prompt_sha256"], "decoder_seed": m["decoding_seed"],
                "reader": "google/gemini-4-carbon", "reader_effort": "high", "temperature": 1.0,
                "reader_route_final": rec.get("endpoint", "google-vertex/global"), "decoder_state": state,
                "decoder_finish": rec.get("finish_reason"), "first_attempt_state": first.get("state"),
                "first_attempt_finish": first.get("finish_reason"),
                "guess": guess, "grade": score, "grade_method": method,
                "faithful_recomputed": faithful, "faithful_decider": decider, "faithful_recorded": r["full"],
                "source_path": str(rec_path.relative_to(repo)), "source_sha256": sha_file(rec_path),
                "export_path": "site/review/encoding-robustness.json",
                "export_sha256": sha_file(repo / "site/review/encoding-robustness.json"),
            })
    check("carbon: 106 reads", len(rows) == 106, str(len(rows)))
    return rows


# ----------------------------------------------------------------------------- decimal channel

DEC = "Fable decimal encodings"
REPORTED_64 = "Astra 6.2 high - 50 decimal masks - 2026-11-22 041043.json"
REPORTED_256 = "Astra 6.2 high - 50 masks on 256 digits - 2026-11-22 043337.json"
EXPECTED_SHA = {REPORTED_64: "7f73b25770073eca1f123da852d2d65642788d6bed546c38269749a450e9ae0e",
                REPORTED_256: "6860705dda3d34e3f20d63b3bae96feef3b340321ac5f7775c0561a31832aabf"}


def first_line_words(text):
    """Lenient reading for verbose replies: the first non-empty line without markdown emphasis or quotes."""
    if not text:
        return []
    line = next((l for l in text.splitlines() if l.strip()), "")
    line = re.sub(r"^\W*best guess\W*", "", line.strip("*`\"' "), flags=re.I)
    return words(line)


def a1z26(digits):
    """Decode two-digit letter positions (01=A ... 26=Z, 00=space); '?' for anything else."""
    out = []
    for i in range(0, len(digits) - 1, 2):
        pair = int(digits[i:i + 2])
        out.append(" " if pair == 0 else chr(64 + pair) if 1 <= pair <= 26 else "?")
    return "".join(out)


def decimal_rows(numeric):
    rows = []
    folder = numeric / DEC
    for name, sha in EXPECTED_SHA.items():
        check(f"decimal source hash equals preprint input-sha256.json ({name})", sha_file(folder / name) == sha)
    for name, length in ((REPORTED_64, 64), (REPORTED_256, 256)):
        d = read_json(folder / name)
        decoded = a1z26(d["source"])
        check(f"{name}: A1Z26 decode of source reproduces the target's letters in order",
              re.sub(r"[^A-Z]", "", decoded) == re.sub(r"[^A-Z]", "", d["target"].upper()), decoded)
        # word boundaries are reported, not asserted: the 256-digit source fuses "I will" twice
        CHECKS.append({"check": f"{name}: A1Z26 word boundaries equal the target's (informational)",
                       "ok": re.sub(r"[^A-Z ]", "", decoded).split() == re.sub(r"[^A-Z ]", "", d["target"].upper()).split(),
                       "detail": decoded, "informational": True})
        for level in d["levels"]:
            for s in level["samples"]:
                hit = words(s["received_text"]) == words(d["target"])
                check("decimal recorded verdict equals recomputed", hit == (s["verdict"] == "exact"), s.get("response_id"))
                check("masked string length / space count", len(s["masked_string"]) == length
                      and s["masked_string"].count(" ") == level["space_count"], name)
                rows.append({
                    "study": f"decimal-{length}", "arm": "astra-50-masks", "wave": "reported",
                    "reported_in_preprint": True, "target": d["target"], "clue_id": f"Fable 5.2 xhigh {length}-digit encoding",
                    "clue_words": None, "clue_digits": length, "clue_writer": "anthropic/claude-fable-5.2",
                    "clue_writer_effort": "xhigh", "encoding_scheme_observed": "A1Z26 two-digit letter positions, 00 = space",
                    "mask_unit": "individual digit positions replaced by spaces",
                    "mask_level_requested": level["target_percent"], "mask_actual_percent": level["actual_percent"],
                    "mask_crossed": level["space_count"], "mask_draw": s["sample_index"],
                    "masked_clue_as_sent": s["masked_string"],
                    "reader": d["model"], "reader_effort": s["request"]["reasoning"]["effort"],
                    "decoder_finish": s.get("finish_reason"), "guess": s["received_text"], "grade": None,
                    "grade_method": "none (binary exact word sequence only)",
                    "faithful_recomputed": int(hit), "faithful_decider": "program: exact word sequence ignoring case and punctuation",
                    "faithful_recorded": int(s["verdict"] == "exact"), "faithful_recorded_verdict": s["verdict"],
                    "faithful_first_line": int(first_line_words(s["received_text"]) == words(d["target"])),
                    "source_path": f"{DEC}/{name}", "source_sha256": sha_file(folder / name),
                })
    # unreported companion runs in the same folder
    clean_name = "Fable encodes, Fable and Astra decode - 2026-11-22 002201.json"
    d = read_json(folder / clean_name)
    for case in d["cases"]:
        for dec_name, dec in case["decoders"].items():
            text = dec.get("received_text")
            rows.append({
                "study": "decimal-clean-encodings", "arm": dec_name, "wave": "unreported",
                "reported_in_preprint": False, "target": d["target"], "clue_id": f"Fable 5.2 xhigh {case['digits']}-digit encoding",
                "clue_digits": case["digits"], "clue_writer": "anthropic/claude-fable-5.2", "clue_writer_effort": "xhigh",
                "encoding_scheme_observed": ("A1Z26" if case.get("digit_string", "") and case["digit_string"].startswith("0900011300") else None),
                "mask_unit": "none (unmasked)", "mask_level_requested": 0, "mask_draw": 1,
                "masked_clue_as_sent": case.get("digit_string"),
                "reader": (dec.get("request") or {}).get("model"), "reader_effort": ((dec.get("request") or {}).get("reasoning") or {}).get("effort"),
                "decoder_state": dec.get("state"), "decoder_finish": dec.get("finish_reason"),
                "guess": text, "grade": None, "grade_method": "none",
                "faithful_recomputed": int(words(text) == words(d["target"])) if text else 0,
                "faithful_first_line": int(first_line_words(text) == words(d["target"])) if text else 0,
                "faithful_decider": "auditor: exact word sequence (strict) and first-line reading (lenient)",
                "source_path": f"{DEC}/{clean_name}", "source_sha256": sha_file(folder / clean_name),
            })
    first_name = "64-digit space masks - 2026-11-22 031440.json"
    d = read_json(folder / first_name)
    for case in d["cases"]:
        for dec_name, dec in case["decoders"].items():
            text = dec.get("received_text")
            rows.append({
                "study": "decimal-64-pilot-single-masks", "arm": dec_name, "wave": "unreported",
                "reported_in_preprint": False, "target": d["target"], "clue_id": "Fable 5.2 xhigh 64-digit encoding",
                "clue_digits": 64, "mask_unit": "individual digit positions replaced by spaces",
                "mask_level_requested": case["target_percent"], "mask_actual_percent": case["actual_percent"],
                "mask_crossed": case["space_count"], "mask_draw": 1, "masked_clue_as_sent": case["masked_string"],
                "reader": (dec.get("request") or {}).get("model"), "reader_effort": ((dec.get("request") or {}).get("reasoning") or {}).get("effort"),
                "decoder_state": dec.get("state"), "decoder_finish": dec.get("finish_reason"),
                "guess": text, "grade": None, "grade_method": "none",
                "faithful_recomputed": int(words(text) == words(d["target"])) if text else 0,
                "faithful_first_line": int(first_line_words(text) == words(d["target"])) if text else 0,
                "faithful_decider": "auditor: exact word sequence (strict) and first-line reading (lenient)",
                "source_path": f"{DEC}/{first_name}", "source_sha256": sha_file(folder / first_name),
            })
    ref_name = "64-digit space masks 75–95 percent - 2026-11-22 033100.json"
    d = read_json(folder / ref_name)
    for level in d["levels"]:
        for idx, s in enumerate(level["samples"], 1):
            for dec_name, dec in (s.get("decoders") or {}).items():
                text = dec.get("received_text")
                rows.append({
                    "study": "decimal-64-adaptive-reference", "arm": dec_name, "wave": "unreported",
                    "reported_in_preprint": False, "target": d["target"], "clue_id": "Fable 5.2 xhigh 64-digit encoding",
                    "clue_digits": 64, "mask_unit": "individual digit positions replaced by spaces",
                    "mask_level_requested": level["target_percent"], "mask_actual_percent": level["actual_percent"],
                    "mask_crossed": level["space_count"], "mask_draw": s.get("sample_index", idx),
                    "mask_reused_from": level.get("reused_from"), "masked_clue_as_sent": s["masked_string"],
                    "reader": (dec.get("request") or {}).get("model"), "reader_effort": ((dec.get("request") or {}).get("reasoning") or {}).get("effort"),
                    "decoder_state": dec.get("state"), "decoder_finish": dec.get("finish_reason"),
                    "guess": text, "grade": None, "grade_method": "none",
                    "faithful_recomputed": int(words(text) == words(d["target"])) if text else 0,
                    "faithful_first_line": int(first_line_words(text) == words(d["target"])) if text else 0,
                    "faithful_recorded_verdict": dec.get("verdict"),
                    "faithful_decider": "auditor: exact word sequence (strict) and first-line reading (lenient); recorded verdict kept",
                    "source_path": f"{DEC}/{ref_name}", "source_sha256": sha_file(folder / ref_name),
                })
    return rows


# ----------------------------------------------------------------------------- masked SVG inventory

def svg_inventory(repo):
    manifest_path = repo / "results/masked-svg-20261118/manifest.csv"
    data_path = repo / "site/review/svg-reconstructions/data.json"
    with manifest_path.open(newline="") as handle:
        manifest = list(csv.DictReader(handle))
    data = read_json(data_path)
    check("svg manifest has 120 rows", len(manifest) == 120, str(len(manifest)))
    check("svg dashboard assigned/finished/svg_count = 120/120/105",
          (data["assigned"], data["finished"], data["svg_count"]) == (120, 120, 105),
          str((data["assigned"], data["finished"], data["svg_count"])))
    by_attempt = {s["attempt_id"]: s for s in data["samples"]}
    objects = repo / "site/review/svg-reconstructions"
    present = 0
    for row in manifest:
        s = by_attempt.get(row["attempt_id"])
        check("svg manifest row present in dashboard with same status", s is not None and s["status"] == row["status"], row["attempt_id"])
        if row["status"] == "completed":
            path = objects / row["svg"]
            ok = path.is_file() and sha_file(path) == Path(row["svg"]).stem
            present += ok
            check("completed SVG object exists with matching sha256", ok, row["svg"])
            text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
            check("completed SVG object contains an <svg element", "<svg" in text[:5000].lower(), row["svg"])
    table = defaultdict(Counter)
    for row in manifest:
        key = (row["model_label"], row["prompt_version"], int(row["mask_percent"]))
        table[key]["assignments"] += 1
        table[key]["svg_returned"] += row["status"] == "completed"
        table[key]["no_svg"] += row["status"] == "no SVG"
        table[key]["provider_blocked"] += row["status"] == "provider blocked"
        table[key]["source_A"] += row["source"] == "A"
    out = []
    for (model, version, level), c in sorted(table.items()):
        out.append({"cohort": "original 120 (preprint)", "model": model, "prompt_version": version, "mask_level": level,
                    "assignments": c["assignments"], "svg_returned": c["svg_returned"], "no_svg": c["no_svg"],
                    "provider_blocked": c["provider_blocked"], "failures": c["assignments"] - c["svg_returned"],
                    "source": "results/masked-svg-20261118/manifest.csv", "source_sha256": sha_file(manifest_path)})
    # the expanded 792-cell comparison matrix (not reported in the preprint)
    cells_path = repo / "site/review/svg-reconstructions/comparison-cells.csv"
    with cells_path.open(newline="") as handle:
        cells = list(csv.DictReader(handle))
    t2 = defaultdict(Counter)
    for r in cells:
        key = (r["reconstructor"], int(r["mask_percent"]))
        t2[key]["assignments"] += 1
        t2[key]["svg_displayed"] += r["status"] == "completed"
        t2[key]["first_svg"] += r["first_status"] == "completed"
        t2[key]["queued_never_run"] += r["status"] == "queued"
        t2[key]["first_no_svg_or_blocked"] += r["first_status"] in ("no SVG", "provider blocked", "usage blocked")
    for (model, level), c in sorted(t2.items()):
        out.append({"cohort": "792-cell matrix (gallery; not in preprint)", "model": model, "prompt_version": "mixed",
                    "mask_level": level, "assignments": c["assignments"], "svg_returned": c["svg_displayed"],
                    "first_attempt_svg": c["first_svg"], "queued_never_run": c["queued_never_run"],
                    "first_attempt_no_svg_or_blocked": c["first_no_svg_or_blocked"],
                    "failures": c["assignments"] - c["svg_displayed"],
                    "source": "site/review/svg-reconstructions/comparison-cells.csv", "source_sha256": sha_file(cells_path)})
    return out, manifest


# ----------------------------------------------------------------------------- summary

def summarise(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[(r["study"], r["arm"], r["wave"], r["mask_level_requested"])].append(r)
        if r["study"] == "neon-curie":
            groups[(r["study"], r["arm"], "pooled", r["mask_level_requested"])].append(r)
    out = []
    for (study, arm, wave, level), rs in sorted(groups.items(), key=lambda x: (x[0][0], x[0][1], x[0][2], x[0][3])):
        grades = [r["grade"] for r in rs if r.get("grade") is not None]
        out.append({"study": study, "arm": arm, "wave": wave, "mask_level": level, "reads": len(rs),
                    "faithful": sum(r["faithful_recomputed"] or 0 for r in rs),
                    "faithful_undecided": sum(r["faithful_recomputed"] is None for r in rs),
                    "faithful_first_line": sum(r.get("faithful_first_line") or 0 for r in rs) if "decimal" in study else "",
                    "grade3": sum(g == 3 for g in grades) if grades else "",
                    "mean_grade": round(sum(grades) / len(grades), 4) if grades else "",
                    "graded": len(grades), "reported_in_preprint": rs[0]["reported_in_preprint"]})
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--numeric", type=Path, required=True,
                        help="folder that contains 'Fable decimal encodings' (the preprint's NUMERIC input)")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    repo, numeric = args.repo.expanduser().resolve(), args.numeric.expanduser().resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    rows = neon_rows(repo) + carbon_rows(repo) + decimal_rows(numeric)
    with (args.out / "masking_reads.jsonl").open("w", encoding="utf-8") as handle:
        for r in rows:
            handle.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    summary = summarise(rows)
    fields = ["study", "arm", "wave", "mask_level", "reads", "faithful", "faithful_undecided", "faithful_first_line",
              "grade3", "mean_grade", "graded", "reported_in_preprint"]
    with (args.out / "masking_summary.csv").open("w", newline="", encoding="utf-8") as handle:
        w = csv.DictWriter(handle, fieldnames=fields)
        w.writeheader()
        w.writerows(summary)
    inventory, _ = svg_inventory(repo)
    fields = ["cohort", "model", "prompt_version", "mask_level", "assignments", "svg_returned", "failures", "no_svg",
              "provider_blocked", "first_attempt_svg", "first_attempt_no_svg_or_blocked", "queued_never_run",
              "source", "source_sha256"]
    with (args.out / "masked_svg_inventory.csv").open("w", newline="", encoding="utf-8") as handle:
        w = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(inventory)
    tally = Counter((c["check"], c["ok"]) for c in CHECKS)
    report = {"checks_run": len(CHECKS),
              "failed": [c for c in CHECKS if not c["ok"] and not c.get("informational")],
              "informational_not_ok": [c for c in CHECKS if not c["ok"] and c.get("informational")],
              "by_check": [{"check": k, "ok": ok, "count": n} for (k, ok), n in sorted(tally.items())]}
    (args.out / "integrity_checks.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(rows)} reads, {len(summary)} summary rows, {len(inventory)} SVG inventory rows; "
          f"{len(CHECKS)} checks, {len(report['failed'])} failed, "
          f"{len(report['informational_not_ok'])} informational observations")


if __name__ == "__main__":
    main()
