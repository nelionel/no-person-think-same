#!/usr/bin/env python3
"""A1 audit, part 1: every decoder, encoder and evaluator call recorded in runs/.

    python3 -B audit/01-decoder-inputs/scripts/scan_runs.py --repo ~/UniversalSemanticTunneling

Reads only. Writes CSV / JSONL extracts to audit/01-decoder-inputs/data/ and a summary JSON to
audit/01-decoder-inputs/_work/runs_summary.json (copied into data/ as runs_summary.json).

What it checks, per decoder call (every row of every decodings.jsonl that holds a prompt, plus the
three decoder replays of replay-20261116):
  * the prompt file hashes to its name;
  * the prompt splits into the harness layout: frame (template), vocabulary block, answer-type hint,
    reading rule, clue (text after the last "\nEXPLANATION: ");
  * own target, its full-credit aliases, 2.5 examples / twin / known wrong answers, and its content
    words, searched (normalised) in each segment and in the clue; other targets' phrases in the non-clue part;
  * the clue equals the clean.text of the settled encoding row the game read, and re-cleaning that
    row's explanation with the committed pst/clean.py gives the same text and counts; the explanation is
    what the committed parser reads from the encoder's raw reply;
  * no letter run outside the vocabulary and no character outside the allowed set in the clue;
  * the request body: keys, one user message whose content hash is the prompt, model and effort as planned;
    first_try request equal to the final request; dropped fields.
Per encoder call: the SECRET line names the planned target; the frame is shared across targets; other
targets / rubric examples in the frame. Per evaluator call: frame (all but the guess) depends on the
question only; identity / condition terms; the clue in the judge prompt; judge model vs players.
Derived folders (DERIVED marker) are checked row-for-row against their source runs.
"""
import argparse
import collections
import csv
import json
import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a1lib as L  # noqa: E402

HERE = Path(__file__).resolve().parent
EXPECTED_REQ_KEYS = {"max_tokens", "messages", "model", "reasoning", "response_format"}


def read_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def settled_newest(rows):
    good = [r for r in rows if r.get("error") is None]
    return sorted(good, key=lambda r: r.get("ts") or "")


class PromptStore:
    def __init__(self, run_dir):
        self.dir = Path(run_dir) / "prompts"
        self.cache = {}
        self.bad_hash = set()

    def get(self, sha):
        if sha in self.cache:
            return self.cache[sha]
        p = self.dir / f"{sha}.txt"
        if not p.exists():
            self.cache[sha] = None
            return None
        b = p.read_bytes()
        if L.sha256_bytes(b) != sha:
            self.bad_hash.add(sha)
        t = b.decode("utf-8")
        self.cache[sha] = t
        return t


def request_issues(req, prompt_sha, player, max_tokens):
    issues = []
    if req is None:
        return ["no request recorded"]
    keys = set(req)
    if keys - EXPECTED_REQ_KEYS:
        issues.append("extra keys: " + ",".join(sorted(keys - EXPECTED_REQ_KEYS)))
    if EXPECTED_REQ_KEYS - keys:
        issues.append("missing keys: " + ",".join(sorted(EXPECTED_REQ_KEYS - keys)))
    msgs = req.get("messages") or []
    if len(msgs) != 1:
        issues.append(f"{len(msgs)} messages")
    for m in msgs:
        if m.get("role") != "user":
            issues.append("role " + str(m.get("role")))
        if set(m) != {"role", "content_sha256"}:
            issues.append("message keys " + ",".join(sorted(m)))
        if m.get("content_sha256") != prompt_sha:
            issues.append("message content is not the stored prompt")
    if player and req.get("model") != player.get("model"):
        issues.append(f"model {req.get('model')} != planned {player.get('model')}")
    if ":" in str(req.get("model")):
        issues.append("model id has a suffix (" + str(req.get("model")) + ")")
    eff = (req.get("reasoning") or {}).get("effort") if isinstance(req.get("reasoning"), dict) else None
    if player and "reasoning" in req and eff != player.get("effort"):
        issues.append(f"effort {eff} != planned {player.get('effort')}")
    if player and "reasoning" not in req:
        issues.append(f"no reasoning field (planned effort {player.get('effort')})")
    if max_tokens is not None and req.get("max_tokens") != max_tokens:
        issues.append(f"max_tokens {req.get('max_tokens')} != row {max_tokens}")
    rf = req.get("response_format")
    if rf is not None and rf != {"type": "json_object"}:
        issues.append("response_format " + json.dumps(rf))
    return issues


def dict_diff(a, b):
    out = []
    for k in sorted(set(a) | set(b)):
        if a.get(k) != b.get(k):
            out.append(f"{k}: {json.dumps(a.get(k))[:80]} -> {json.dumps(b.get(k))[:80]}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", default=str(HERE.parent / "data"))
    ap.add_argument("--work", default=str(HERE.parent / "_work"))
    ap.add_argument("--runs-dir", default=None, help="scan this folder instead of <repo>/runs (negative controls)")
    args = ap.parse_args()
    repo = Path(args.repo).expanduser().resolve()
    out = Path(args.out)
    work = Path(args.work)
    out.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    runs_dir = Path(args.runs_dir).resolve() if args.runs_dir else repo / "runs"

    clean_mod = L.load_committed_clean(repo)
    parse_mod, parse_sha = L.load_committed_parse(repo)
    clean = clean_mod["clean"]
    parse_reply = parse_mod["parse_reply"]

    rubric_versions = {
        "bfe8d2e5 (55e53bd8, pilot)": L.git_show(repo, "55e53bd8", "questions/rubric_v0.jsonl"),
        "c25ac4a1 (a33959dc and after)": L.git_show(repo, "a33959dc", "questions/rubric_v0.jsonl"),
    }
    questions = L.load_benchmark_questions(repo, list(rubric_versions.values()))
    needles = {qid: L.needles_for(q) for qid, q in questions.items()}
    games = L.load_games(repo)
    vocab = {gid: L.game_words(g) for gid, g in games.items()}

    source_files = {}

    def note_file(p):
        p = Path(p)
        try:
            key = str(p.relative_to(repo))
        except ValueError:
            key = str(p)
        source_files[key] = L.sha256_file(p)
        return source_files[key]

    for p in ["questions/proposed_v0.md", "questions/rubric_v0.jsonl", "questions/added_v1.jsonl"] + \
             [f"games/{g}.json" for g in games]:
        note_file(repo / p)

    run_names = sorted(d.name for d in runs_dir.iterdir() if d.is_dir())
    derived = [r for r in run_names if (runs_dir / r / "DERIVED").exists()]
    primary = [r for r in run_names if r not in derived and (runs_dir / r / "decodings.jsonl").exists()]

    # ------------------------------------------------------------- manifests: which code each run used
    manifest_files = {}
    for r in primary:
        mp = runs_dir / r / "manifest.json"
        if mp.exists():
            m = json.loads(mp.read_text())
            f = m.get("files", {})
            manifest_files[r] = {k: f.get(k) for k in ["pst/clean.py", "pst/prompts.py", "pst/parse.py",
                                                        "evals/decoder_prompt_v0.txt", "evals/encoder_prompt_v0.txt",
                                                        "evals/evaluator_prompt_v0.txt", "evals/prompt_parts_v0.json",
                                                        "questions/rubric_v0.jsonl", "games/bear-eat-fish.json"]}
            manifest_files[r]["commit"] = m.get("code", {}).get("commit")
            changed = set()
            for inv in m.get("invocations", []):
                for c in inv.get("files_changed_since_plan") or []:
                    changed.add(c.get("path") if isinstance(c, dict) else str(c))
            manifest_files[r]["files_changed_since_plan"] = sorted(changed)
            manifest_files[r]["code_diffs"] = m.get("code_diffs")
    clean_hashes = collections.Counter(v.get("pst/clean.py") for v in manifest_files.values())

    # ------------------------------------------------------------- accumulators
    dec_rows_out = []
    prompt_info = {}          # (source, sha) -> dict
    frames = {}               # frame_sha -> {...}
    hints = {}                # hint text -> {...}
    enc_frames = {}
    judge_frames = {}
    enc_rows_out = []
    judge_rows_out = []
    self_play_rows = []
    issues = collections.defaultdict(list)
    counters = collections.Counter()
    tokens_points = []        # (model, n_pieces, prompt_tokens)

    def add_frame(store, text, source, qid, version, n_req=1, extra=None):
        fsha = L.sha256_text(text)
        f = store.setdefault(fsha, {"frame_sha256": fsha, "text": text, "n_prompts": 0, "n_requests": 0,
                                    "sources": collections.Counter(), "qids": collections.Counter(),
                                    "versions": collections.Counter()})
        f["n_requests"] += n_req
        f["sources"][source] += n_req
        f["qids"][qid] += n_req
        f["versions"][version] += n_req
        return fsha

    def analyse_decoder_prompt(source, sha, prompt, qid, version, game_entries_mode=False):
        """Analyse one distinct decoder prompt (cached per source+sha)."""
        key = (source, sha)
        if key in prompt_info:
            return prompt_info[key]
        info = {"source": source, "prompt_sha256": sha, "question_id": qid, "version": version, "n_requests": 0,
                "notes": []}
        seg = L.parse_decoder_prompt(prompt)
        nd = needles[qid]
        if seg is None:
            info["parsed"] = False
            info["notes"].append("layout not recognised")
            info["clue"] = None
            sc = nd.scan(prompt)
            info["target_outside_clue"] = bool(sc["phrases"])
            prompt_info[key] = info
            return info
        info["parsed"] = True
        info["clue"] = seg["clue"]
        info["hint"] = seg["hint"]
        info["rule"] = seg["rule"]
        info["game_name"] = seg["game_name"]
        info["vocab_block"] = seg["vocab_block"]
        info["frame"] = seg["frame"]
        info["frame_sha256"] = L.sha256_text(seg["frame"])
        if seg["n_hints"] != 1:
            info["notes"].append(f"{seg['n_hints']} 'The secret is' lines")
        # segment scans
        outside = nd.scan(seg["prefix"])
        inside = nd.scan(seg["clue"])
        seg_hits = {}
        for name, text in [("frame", seg["frame"]), ("vocab", seg["vocab_block"] or ""),
                           ("hint", seg["hint"] or ""), ("rule", seg["rule"] or ""),
                           ("game_name", seg["game_name"] or "")]:
            s = nd.scan(text)
            if any(s.values()):
                seg_hits[name] = s
        info["outside"] = outside
        info["inside"] = inside
        info["segment_hits"] = seg_hits
        info["target_outside_clue"] = bool(outside["phrases"])
        info["secondary_outside_clue"] = bool(outside["secondary"])
        info["target_inside_clue"] = bool(inside["phrases"])
        # other targets' phrases in the non-clue part
        other = []
        h = L.norm(seg["prefix"])
        for oq, ond in needles.items():
            if oq == qid:
                continue
            for p in ond.phrases:
                if L.phrase_in(p, h):
                    other.append(f"{oq}:{p}")
        info["other_targets_outside_clue"] = other
        # clue tokens
        tc = L.clue_token_check(seg["clue"], vocab[version], entries_mode=game_entries_mode)
        info["offlist"] = tc["offlist"]
        info["badchars"] = tc["badchars"]
        info["blanks"] = tc["blanks"]
        # content words of the target inside the clue that are not on the list = cleaning failure
        offlist_target_words = [w for w in inside["words"] if w not in set(vocab[version])]
        info["target_words_in_clue_offlist"] = offlist_target_words
        prompt_info[key] = info
        return info

    # ------------------------------------------------------------- primary runs
    for run in primary:
        rd = runs_dir / run
        dec_path, enc_path, ev_path = rd / "decodings.jsonl", rd / "encodings.jsonl", rd / "evaluations.jsonl"
        dec_sha, enc_sha = note_file(dec_path), note_file(enc_path)
        ev_sha = note_file(ev_path) if ev_path.exists() else None
        decs, encs = read_jsonl(dec_path), read_jsonl(enc_path)
        evs = read_jsonl(ev_path) if ev_path.exists() else []
        store = PromptStore(rd)
        enc_by_id = collections.defaultdict(list)
        for e in encs:
            enc_by_id[e["encoding_id"]].append(e)

        # ---- encoder calls
        for e in encs:
            sha = e.get("prompt_sha256")
            if not sha:
                continue
            counters["enc_calls"] += 1
            prompt = store.get(sha)
            q = questions[e["question_id"]]
            row = {"run": run, "row_id": e.get("row_id"), "encoding_id": e["encoding_id"], "version": e["version"],
                   "question_id": e["question_id"], "prompt_sha256": sha, "prompt_found": prompt is not None,
                   "secret_matches": None, "frame_sha256": None, "request_issues": "",
                   "first_try_request_differs": "", "error": e.get("error"), "encodings_sha256": enc_sha}
            if prompt is None:
                issues["encoder prompt file missing"].append(f"{run} {e.get('row_id')}")
            else:
                pe = L.parse_encoder_prompt(prompt)
                if pe is None:
                    issues["encoder prompt layout not recognised"].append(f"{run} {sha}")
                else:
                    row["secret_matches"] = pe["phrase"] == q["secret"]
                    if not row["secret_matches"]:
                        issues["encoder SECRET line differs from the planned target"].append(
                            f"{run} {e.get('row_id')} {pe['phrase']!r} vs {q['secret']!r}")
                    row["frame_sha256"] = add_frame(enc_frames, pe["frame"], run, e["question_id"], e["version"])
                    enc_frames[row["frame_sha256"]].setdefault("kinds", collections.Counter())[pe["kind"]] += 1
            ri = request_issues(e.get("request"), sha, e.get("encoder"), e.get("max_tokens"))
            row["request_issues"] = "; ".join(ri)
            ft = e.get("first_try")
            if ft and ft.get("request") is not None and e.get("request") is not None and ft["request"] != e["request"]:
                row["first_try_request_differs"] = "; ".join(dict_diff(ft["request"], e["request"]))
            dropped = [t.get("dropped") for t in (e.get("tries") or []) if t.get("dropped")]
            if ft:
                dropped += [t.get("dropped") for t in (ft.get("tries") or []) if t.get("dropped")]
            row["dropped_fields"] = ";".join(json.dumps(d) for d in dropped)
            enc_rows_out.append(row)

        # ---- decoder calls
        for d in decs:
            counters["dec_rows"] += 1
            sha = d.get("prompt_sha256")
            if d.get("skipped"):
                counters["dec_skipped"] += 1
            if not sha:
                continue
            counters["dec_calls"] += 1
            prompt = store.get(sha)
            qid, version = d["question_id"], d["version"]
            row = {"run": run, "row_id": d.get("row_id"), "game_id": d["game_id"], "version": version,
                   "question_id": qid, "encoder": d["encoder"]["model"], "encoder_effort": d["encoder"]["effort"],
                   "decoder": d["decoder"]["model"], "decoder_effort": d["decoder"]["effort"],
                   "self_play_field": d.get("self_play"), "prompt_sha256": sha, "prompt_found": prompt is not None,
                   "calls": d.get("calls"), "has_first_try": bool(d.get("first_try")), "error": d.get("error"),
                   "fail_reason": d.get("fail_reason"), "response_id": d.get("response_id"),
                   "decodings_sha256": dec_sha}
            if prompt is None:
                issues["decoder prompt file missing"].append(f"{run} {d.get('row_id')}")
                dec_rows_out.append(row)
                continue
            info = analyse_decoder_prompt(run, sha, prompt, qid, version)
            info["n_requests"] += 1
            if not info["parsed"]:
                issues["decoder prompt layout not recognised"].append(f"{run} {sha}")
                dec_rows_out.append(row)
                continue
            if info.get("_counted_frame") is None:
                add_frame(frames, info["frame"], run, qid, version, n_req=0)
                frames[info["frame_sha256"]]["n_prompts"] += 1
                info["_counted_frame"] = True
            frames[info["frame_sha256"]]["n_requests"] += 1
            frames[info["frame_sha256"]]["sources"][run] += 1
            frames[info["frame_sha256"]]["qids"][qid] += 1
            frames[info["frame_sha256"]]["versions"][version] += 1
            hk = info["hint"]
            hrec = hints.setdefault(hk, {"hint": hk, "qids": collections.Counter(), "sources": collections.Counter(),
                                         "n_requests": 0, "prompts": set()})
            hrec["qids"][qid] += 1
            hrec["sources"][run] += 1
            hrec["n_requests"] += 1
            hrec["prompts"].add((run, sha))
            row["frame_sha256"] = info["frame_sha256"]
            row["hint"] = hk
            row["target_outside_clue"] = info["target_outside_clue"]
            row["target_inside_clue"] = info["target_inside_clue"]
            row["offlist_in_clue"] = len(info["offlist"])
            row["badchars_in_clue"] = len(info["badchars"])
            row["blanks_in_clue"] = info["blanks"]
            # ---- pipeline integrity: which encoding row did the game read?
            erows = enc_by_id.get(d["encoding_id"], [])
            good = settled_newest(erows)
            before = [e for e in good if (e.get("ts") or "") <= (d.get("ts") or "")]
            used = before[-1] if before else (good[-1] if good else None)
            row["n_settled_encodings"] = len(good)
            if used is None or used.get("clean") is None:
                row["clue_equals_clean"] = None
                issues["decoder row with no settled readable encoding"].append(f"{run} {d.get('row_id')}")
            else:
                ct = used["clean"]["text"]
                row["clue_equals_clean"] = info["clue"] == ct
                row["clue_equals_any_settled_clean"] = any((e.get("clean") or {}).get("text") == info["clue"] for e in good)
                if not row["clue_equals_clean"]:
                    issues["clue differs from the encoding's clean.text"].append(f"{run} {d.get('row_id')}")
                rc = clean(used["explanation"], vocab[version])
                row["reclean_equals_clean"] = (rc["text"] == ct and all(rc[k] == used["clean"].get(k)
                                                                       for k in ("words", "struck", "dropped", "cut")))
                if not row["reclean_equals_clean"]:
                    issues["re-cleaning the explanation does not give the stored clean"].append(f"{run} {d.get('row_id')}")
                row["clean_struck"] = used["clean"].get("struck")
                row["clean_words"] = used["clean"].get("words")
                row["clean_cut"] = used["clean"].get("cut")
                if used["clean"].get("struck") is not None and used["clean"]["struck"] != info["blanks"]:
                    row["blank_count_note"] = f"struck {used['clean']['struck']} vs ___ {info['blanks']}"
                raw = used.get("raw")
                if raw is not None:
                    obj, prob = parse_reply(raw, {"explanation": str})
                    row["explanation_is_parsed_raw"] = (obj is not None and obj["explanation"] == used["explanation"])
                    if not row["explanation_is_parsed_raw"]:
                        issues["explanation is not what the parser reads from raw"].append(f"{run} {used.get('row_id')}")
                else:
                    row["explanation_is_parsed_raw"] = None
                row["encoding_row_id"] = used.get("row_id")
                row["encoding_response_id"] = used.get("response_id")
            # ---- request
            ri = request_issues(d.get("request"), sha, d.get("decoder"), d.get("max_tokens"))
            row["request_issues"] = "; ".join(ri)
            if ri and d.get("request") is not None:
                issues["decoder request issue"].append(f"{run} {d.get('row_id')}: {'; '.join(ri)}")
            ft = d.get("first_try")
            row["first_try_request_differs"] = ""
            if ft:
                if ft.get("request") is not None and d.get("request") is not None:
                    if ft["request"] != d["request"]:
                        row["first_try_request_differs"] = "; ".join(dict_diff(ft["request"], d["request"]))
                        issues["decoder first_try request differs from final"].append(f"{run} {d.get('row_id')}: {row['first_try_request_differs']}")
                row["first_try_parse_error"] = ft.get("parse_error")
            dropped = [t.get("dropped") for t in (d.get("tries") or []) if t.get("dropped")]
            if ft:
                dropped += [t.get("dropped") for t in (ft.get("tries") or []) if t.get("dropped")]
            row["dropped_fields"] = ";".join(json.dumps(x) for x in dropped)
            if dropped:
                issues["decoder request had a field dropped after HTTP 400"].append(f"{run} {d.get('row_id')}: {row['dropped_fields']}")
            # prompt-token consistency
            u = d.get("usage") or {}
            if u.get("prompt_tokens"):
                pt = u["prompt_tokens"] // (2 if d.get("calls") == 2 else 1)
                pieces = len(re.findall(r"\w+|[^\w\s]", prompt))
                tokens_points.append((d["decoder"]["model"], pieces, pt, len(prompt), run, d.get("row_id")))
            dec_rows_out.append(row)

        # ---- evaluator calls
        dec_by_game = collections.defaultdict(list)
        for d in decs:
            dec_by_game[d["game_id"]].append(d)
        for ev in evs:
            sha = ev.get("prompt_sha256")
            if not sha:
                continue
            counters["judge_calls"] += 1
            prompt = store.get(sha)
            qid = ev["question_id"]
            row = {"run": run, "row_id": ev.get("row_id"), "game_id": ev["game_id"], "question_id": qid,
                   "prompt_sha256": sha, "prompt_found": prompt is not None, "evaluator": (ev.get("evaluator") or {}).get("model"),
                   "evaluator_effort": (ev.get("evaluator") or {}).get("effort"), "error": ev.get("error"),
                   "evaluations_sha256": ev_sha}
            if prompt is None:
                issues["judge prompt file missing"].append(f"{run} {ev.get('row_id')}")
                judge_rows_out.append(row)
                continue
            pj = L.parse_judge_prompt(prompt)
            if pj is None:
                issues["judge prompt layout not recognised"].append(f"{run} {sha}")
                judge_rows_out.append(row)
                continue
            row["guess_matches_row"] = pj["guess"] == ev.get("guess")
            if not row["guess_matches_row"]:
                issues["judge prompt guess differs from the evaluation row's guess"].append(f"{run} {ev.get('row_id')}")
            row["secret_matches"] = (pj["secret"] or "").rstrip(".") == questions[qid]["secret"].rstrip(".")
            fsha = add_frame(judge_frames, pj["frame"], run, qid, ev["version"])
            row["frame_sha256"] = fsha
            ih = L.term_hits(pj["frame"], L.IDENTITY_TERMS)
            ch = L.term_hits(pj["frame"], L.CONDITION_TERMS)
            row["identity_terms_in_frame"] = ",".join(ih)
            row["condition_terms_in_frame"] = ",".join(ch)
            row["identity_terms_in_guess"] = ",".join(L.term_hits(pj["guess"], L.IDENTITY_TERMS))
            # the clue in the judge prompt?
            ds = [x for x in dec_by_game.get(ev["game_id"], []) if x.get("prompt_sha256")]
            clue = None
            if ds:
                dp = store.get(ds[-1]["prompt_sha256"])
                if dp and L.EXPL_MARK in dp:
                    clue = dp.rsplit(L.EXPL_MARK, 1)[1]
            row["clue_in_frame"] = None
            row["clue_window_in_guess"] = None
            if clue:
                words = clue.split()
                windows = {" ".join(words[i:i + 6]) for i in range(max(0, len(words) - 5))} if len(words) >= 6 else {clue}
                row["clue_in_frame"] = any(w in pj["frame"] for w in windows)
                row["clue_window_in_guess"] = any(w in pj["guess"] for w in windows)
                if row["clue_in_frame"]:
                    issues["six consecutive clue words in a judge prompt frame"].append(f"{run} {ev.get('row_id')}")
            enc_m, dec_m = ev["encoder"]["model"], ev["decoder"]["model"]
            row["judge_is_encoder_model"] = row["evaluator"] == enc_m
            row["judge_is_decoder_model"] = row["evaluator"] == dec_m
            ri = request_issues(ev.get("request"), sha, ev.get("evaluator"), ev.get("max_tokens"))
            row["request_issues"] = "; ".join(ri)
            if ri:
                issues["judge request issue"].append(f"{run} {ev.get('row_id')}: {'; '.join(ri)}")
            judge_rows_out.append(row)

        # ---- self-play and same-developer counts (scored readings: newest settled evaluation with a score)
        ev_settled = {}
        for ev in evs:
            if ev.get("error") is None:
                prev = ev_settled.get(ev["game_id"])
                if prev is None or (ev.get("ts") or "") >= (prev.get("ts") or ""):
                    ev_settled[ev["game_id"]] = ev
        c = collections.Counter()
        for ev in ev_settled.values():
            scored = ev.get("method") in ("exact", "exact_loose", "evaluator") and ev.get("score") is not None
            em, dm = ev["encoder"]["model"], ev["decoder"]["model"]
            cat = "same_model" if em == dm else ("same_lab" if L.lab_of(em) == L.lab_of(dm) else "cross_lab")
            c[("all", cat)] += 1
            if scored:
                c[("scored", cat)] += 1
                if ev.get("self_play"):
                    c[("scored", "self_play_field")] += 1
                if em == dm and ev["encoder"]["effort"] == ev["decoder"]["effort"]:
                    c[("scored", "same_model_same_effort")] += 1
        self_play_rows.append({"run": run, "games_settled": len(ev_settled),
                               "scored": sum(v for (k, _), v in c.items() if k == "scored" and _ in ("same_model", "same_lab", "cross_lab")),
                               "scored_same_model": c[("scored", "same_model")],
                               "scored_same_model_same_effort": c[("scored", "same_model_same_effort")],
                               "scored_self_play_field": c[("scored", "self_play_field")],
                               "scored_same_developer_other_model": c[("scored", "same_lab")],
                               "scored_cross_developer": c[("scored", "cross_lab")],
                               "all_same_model": c[("all", "same_model")], "all_same_developer_other_model": c[("all", "same_lab")],
                               "all_cross_developer": c[("all", "cross_lab")]})
        if store.bad_hash:
            issues["prompt file does not hash to its name"].extend(f"{run} {s}" for s in store.bad_hash)

    # ------------------------------------------------------------- replay-20261116: three decoder replays of smoke prompts
    rp = runs_dir / "replay-20261116" / "replays.jsonl"
    if rp.exists():
        rp_sha = note_file(rp)
        smoke_store = PromptStore(runs_dir / "smoke-models-20261116")
        for r in read_jsonl(rp):
            ro = r.get("replay_of") or {}
            if ro.get("stage") != "decode":
                counters["replay_non_decoder"] += 1
                continue
            counters["dec_calls_replay"] += 1
            sha = ro.get("prompt_sha256")
            prompt = smoke_store.get(sha)
            if prompt is None:
                issues["replayed decoder prompt not found"].append(sha)
                continue
            parts = ro["game_id"].split("|")
            version, qid = parts[0], parts[1]
            dec_m, dec_e = parts[3].rsplit("@", 1)
            info = analyse_decoder_prompt("replay-20261116", sha, prompt, qid, version)
            info["n_requests"] += 1
            ri = request_issues(r.get("request"), sha, {"model": dec_m, "effort": dec_e}, None)
            dec_rows_out.append({"run": "replay-20261116", "row_id": None, "game_id": ro["game_id"], "version": version,
                                 "question_id": qid, "encoder": parts[2].rsplit("@", 1)[0],
                                 "encoder_effort": parts[2].rsplit("@", 1)[1], "decoder": dec_m, "decoder_effort": dec_e,
                                 "prompt_sha256": sha, "prompt_found": prompt is not None,
                                 "frame_sha256": info.get("frame_sha256"), "hint": info.get("hint"),
                                 "target_outside_clue": info.get("target_outside_clue"),
                                 "target_inside_clue": info.get("target_inside_clue"),
                                 "offlist_in_clue": len(info.get("offlist", [])), "request_issues": "; ".join(ri),
                                 "decodings_sha256": rp_sha, "response_id": (r.get("body") or {}).get("id")})
            if info.get("parsed") and info.get("_counted_frame") is None:
                add_frame(frames, info["frame"], "replay-20261116", qid, version)
                frames[info["frame_sha256"]]["n_prompts"] += 1
                info["_counted_frame"] = True
            hk = info.get("hint")
            hrec = hints.setdefault(hk, {"hint": hk, "qids": collections.Counter(), "sources": collections.Counter(),
                                         "n_requests": 0, "prompts": set()})
            hrec["qids"][qid] += 1
            hrec["sources"]["replay-20261116"] += 1
            hrec["n_requests"] += 1
            hrec["prompts"].add(("replay-20261116", sha))

    # ------------------------------------------------------------- connectivity-20261116: 23 encoder calls (prompt inline)
    cp = runs_dir / "connectivity-20261116" / "calls.jsonl"
    if cp.exists():
        cp_sha = note_file(cp)
        for r in read_jsonl(cp):
            counters["enc_calls_connectivity"] += 1
            pe = L.parse_encoder_prompt(r["prompt"])
            q = questions[r["question_id"]]
            ok = pe is not None and pe["phrase"] == q["secret"]
            fsha = add_frame(enc_frames, pe["frame"], "connectivity-20261116", r["question_id"], r["game"]) if pe else None
            enc_rows_out.append({"run": "connectivity-20261116", "row_id": None, "encoding_id": f"{r['game']}|{r['question_id']}|{r['model']}@{r['effort']}",
                                 "version": r["game"], "question_id": r["question_id"], "prompt_sha256": L.sha256_text(r["prompt"]),
                                 "prompt_found": True, "secret_matches": ok, "frame_sha256": fsha, "request_issues": "not recorded",
                                 "first_try_request_differs": "", "error": None, "encodings_sha256": cp_sha, "dropped_fields": ""})

    # ------------------------------------------------------------- derived folders: row-for-row copies?
    derived_report = []
    src_cache = {}

    def src_rows(run, fname):
        k = (run, fname)
        if k not in src_cache:
            p = runs_dir / run / fname
            src_cache[k] = {r.get("row_id") or r.get("game_id"): r for r in read_jsonl(p)} if p.exists() else {}
        return src_cache[k]

    for run in derived:
        rd = runs_dir / run
        plan = {p["game_id"]: p for p in read_jsonl(rd / "plan.jsonl")}
        for fname in ("decodings.jsonl", "evaluations.jsonl", "encodings.jsonl"):
            if not (rd / fname).exists():
                continue
            note_file(rd / fname)
            n = same = missing = differ = 0
            for r in read_jsonl(rd / fname):
                n += 1
                srun = r.get("source_run") or (plan.get(r.get("game_id")) or {}).get("source_run")
                cands = [srun] if srun else list(primary)
                a = {k: v for k, v in r.items() if k not in ("source_run", "source_order")}
                found_any, found_same, first_diff = False, False, None
                for s in cands:
                    src = src_rows(s, fname).get(r.get("row_id") or r.get("game_id"))
                    if src is None:
                        continue
                    found_any = True
                    b = {k: v for k, v in src.items() if k not in ("source_run", "source_order")}
                    if a == b:
                        found_same = True
                        break
                    if first_diff is None:
                        first_diff = dict_diff(b, a)[:3]
                if found_same:
                    same += 1
                elif found_any:
                    differ += 1
                    if differ <= 3:
                        issues["derived row differs from its source row"].append(f"{run}/{fname} {r.get('row_id')}: {first_diff}")
                else:
                    missing += 1
            derived_report.append({"folder": run, "file": fname, "rows": n, "identical_to_source": same,
                                   "differ": differ, "source_not_found": missing})

    # ------------------------------------------------------------- encoder-response consistency across runs (copied encodings)
    resp_expl = {}
    resp_conflicts = 0
    for run in primary:
        for e in read_jsonl(runs_dir / run / "encodings.jsonl"):
            rid = e.get("response_id")
            if not rid:
                continue
            v = (e.get("explanation"), json.dumps(e.get("clean"), sort_keys=True))
            if rid in resp_expl and resp_expl[rid] != v:
                resp_conflicts += 1
                issues["one encoder response_id with different explanations in two runs"].append(f"{run} {rid}")
            resp_expl.setdefault(rid, v)

    # ------------------------------------------------------------- reuse of one decoder response for several games
    rid_games = collections.defaultdict(set)
    for r in dec_rows_out:
        if r.get("response_id"):
            rid_games[r["response_id"]].add((r["run"], r["game_id"]))
    reused = {k: sorted(v) for k, v in rid_games.items() if len(v) > 1}
    # replays legitimately carry new response ids; any repeat is a reuse
    counters["decoder_response_ids"] = len(rid_games)
    counters["decoder_response_ids_reused"] = len(reused)

    # ------------------------------------------------------------- prompt-token consistency per decoder model
    fits = []
    by_model = collections.defaultdict(list)
    for m, pieces, pt, chars, run, rid in tokens_points:
        by_model[m].append((pieces, pt, run, rid))
    for m, pts in sorted(by_model.items()):
        n = len(pts)
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        mx, my = sum(xs) / n, sum(ys) / n
        sxx = sum((x - mx) ** 2 for x in xs) or 1.0
        b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
        a = my - b * mx
        res = [y - (a + b * x) for x, y in zip(xs, ys)]
        sd = (sum(r * r for r in res) / max(1, n - 2)) ** 0.5
        big = [(r, pts[i][2], pts[i][3]) for i, r in enumerate(res) if r > max(60, 0.15 * (a + b * xs[i]))]
        fits.append({"decoder_model": m, "n_calls": n, "intercept_tokens": round(a, 1), "tokens_per_piece": round(b, 4),
                     "residual_sd": round(sd, 1), "max_positive_residual": round(max(res), 1),
                     "n_positive_outliers": len(big),
                     "outlier_examples": "; ".join(f"{run} {rid} +{r:.0f}" for r, run, rid in sorted(big, reverse=True)[:3])})

    # ------------------------------------------------------------- write outputs
    def write_csv(path, rows, fields=None):
        if not rows:
            return
        if fields is None:
            fields = []
            for r in rows:
                for k in r:
                    if k not in fields:
                        fields.append(k)
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            for r in rows:
                w.writerow(r)

    write_csv(out / "runs_decoder_calls.csv", dec_rows_out)
    write_csv(out / "runs_encoder_calls.csv", enc_rows_out)
    write_csv(out / "runs_judge_calls.csv", judge_rows_out)
    write_csv(out / "self_play_counts_runs.csv", self_play_rows)
    write_csv(out / "derived_folders_check.csv", derived_report)
    write_csv(out / "prompt_tokens_fit_runs.csv", fits)

    # distinct decoder prompts (runs part of decoder_prompts.csv; scan_results.py appends the results part)
    dp_rows = []
    for (source, sha), info in sorted(prompt_info.items()):
        notes = list(info.get("notes", []))
        sh = info.get("segment_hits", {})
        for segname, s in sh.items():
            parts = []
            for k in ("phrases", "secondary", "words", "stems"):
                if s[k]:
                    parts.append(f"{k}={'/'.join(s[k])}")
            notes.append(f"{segname}: {' '.join(parts)}")
        if info.get("other_targets_outside_clue"):
            notes.append("other targets outside clue: " + "; ".join(info["other_targets_outside_clue"]))
        if info.get("target_words_in_clue_offlist"):
            notes.append("off-list target words in clue: " + "/".join(info["target_words_in_clue_offlist"]))
        inside = info.get("inside") or {}
        dp_rows.append({
            "source": source, "prompt_sha256": sha, "question_id": info["question_id"],
            "target": questions[info["question_id"]]["secret"], "vocabulary": info["version"],
            "answer_type_hint": info.get("hint"), "n_requests": info["n_requests"],
            "target_outside_clue": info.get("target_outside_clue"),
            "target_inside_clue": info.get("target_inside_clue"),
            "off_list_tokens_in_clue": len(info.get("offlist", [])),
            "bad_chars_in_clue": len(info.get("badchars", [])),
            "blanks_in_clue": info.get("blanks"),
            "secondary_outside_clue": info.get("secondary_outside_clue"),
            "target_words_inside_clue": "/".join(inside.get("words", [])),
            "frame_sha256": info.get("frame_sha256"),
            "notes": " | ".join(notes),
        })
    write_csv(out / "decoder_prompts_runs.csv", dp_rows)

    with open(out / "decoder_frames_runs.jsonl", "w", encoding="utf-8") as f:
        for fsha, fr in sorted(frames.items(), key=lambda kv: -kv[1]["n_requests"]):
            f.write(json.dumps({"frame_sha256": fsha, "n_prompts": fr["n_prompts"], "n_requests": fr["n_requests"],
                                "n_targets": len(fr["qids"]), "qids": dict(fr["qids"]), "versions": dict(fr["versions"]),
                                "sources": dict(fr["sources"]), "text": fr["text"]}, ensure_ascii=False) + "\n")
    with open(out / "encoder_frames_runs.jsonl", "w", encoding="utf-8") as f:
        for fsha, fr in sorted(enc_frames.items(), key=lambda kv: -kv[1]["n_requests"]):
            f.write(json.dumps({"frame_sha256": fsha, "n_requests": fr["n_requests"], "n_targets": len(fr["qids"]),
                                "qids": dict(fr["qids"]), "versions": dict(fr["versions"]), "kinds": dict(fr.get("kinds", {})),
                                "sources": dict(fr["sources"]), "text": fr["text"]}, ensure_ascii=False) + "\n")
    with open(out / "judge_frames_runs.jsonl", "w", encoding="utf-8") as f:
        for fsha, fr in sorted(judge_frames.items(), key=lambda kv: (sorted(kv[1]["qids"])[0], -kv[1]["n_requests"])):
            f.write(json.dumps({"frame_sha256": fsha, "n_requests": fr["n_requests"], "qids": dict(fr["qids"]),
                                "sources": dict(fr["sources"]), "text": fr["text"]}, ensure_ascii=False) + "\n")

    hint_rows = []
    for hk, h in sorted(hints.items(), key=lambda kv: str(kv[0])):
        hint_rows.append({"hint": hk, "question_ids": " ".join(sorted(h["qids"])),
                          "n_distinct_prompts": len(h["prompts"]), "n_requests": h["n_requests"],
                          "sources": " ".join(f"{s}:{n}" for s, n in sorted(h["sources"].items()))})
    write_csv(out / "hint_texts_runs.csv", hint_rows)

    with open(out / "needles_benchmark.json", "w", encoding="utf-8") as f:
        json.dump({qid: nd.to_json() for qid, nd in needles.items()}, f, ensure_ascii=False, indent=1)

    # ------------------------------------------------------------- summary
    def count(rows, key, val=True):
        return sum(1 for r in rows if r.get(key) == val)

    real_dec = [r for r in dec_rows_out]
    summary = {
        "primary_runs": primary, "derived_runs": derived,
        "counters": dict(counters),
        "manifest_clean_py_hashes": dict(clean_hashes),
        "manifest_files": manifest_files,
        "rubric_versions": list(rubric_versions),
        "decoder_calls": len(real_dec),
        "distinct_decoder_prompts": len(prompt_info),
        "distinct_decoder_frames": len(frames),
        "decoder_prompts_target_outside_clue": sum(1 for i in prompt_info.values() if i.get("target_outside_clue")),
        "decoder_prompts_secondary_outside_clue": sum(1 for i in prompt_info.values() if i.get("secondary_outside_clue")),
        "decoder_prompts_target_inside_clue": sum(1 for i in prompt_info.values() if i.get("target_inside_clue")),
        "decoder_calls_target_inside_clue": count(real_dec, "target_inside_clue"),
        "decoder_prompts_with_offlist_in_clue": sum(1 for i in prompt_info.values() if i.get("offlist")),
        "decoder_prompts_with_badchars_in_clue": sum(1 for i in prompt_info.values() if i.get("badchars")),
        "decoder_prompts_other_targets_outside_clue": sum(1 for i in prompt_info.values() if i.get("other_targets_outside_clue")),
        "decoder_prompts_unparsed": sum(1 for i in prompt_info.values() if not i.get("parsed")),
        "decoder_calls_clue_equals_clean": count(real_dec, "clue_equals_clean"),
        "decoder_calls_clue_not_equal_clean": count(real_dec, "clue_equals_clean", False),
        "decoder_calls_reclean_equal": count(real_dec, "reclean_equals_clean"),
        "decoder_calls_reclean_not_equal": count(real_dec, "reclean_equals_clean", False),
        "decoder_calls_explanation_is_parsed_raw": count(real_dec, "explanation_is_parsed_raw"),
        "decoder_calls_explanation_not_parsed_raw": count(real_dec, "explanation_is_parsed_raw", False),
        "decoder_calls_with_request_issues": sum(1 for r in real_dec if r.get("request_issues")),
        "decoder_calls_with_first_try": count(real_dec, "has_first_try"),
        "decoder_calls_first_try_request_differs": sum(1 for r in real_dec if r.get("first_try_request_differs")),
        "decoder_calls_with_dropped_fields": sum(1 for r in real_dec if r.get("dropped_fields")),
        "blanks_in_clues_total_over_calls": sum(r.get("blanks_in_clue") or 0 for r in real_dec),
        "blanks_in_clues_total_over_distinct_prompts": sum(i.get("blanks") or 0 for i in prompt_info.values()),
        "struck_total_over_calls": sum(r.get("clean_struck") or 0 for r in real_dec),
        "words_total_over_calls": sum(r.get("clean_words") or 0 for r in real_dec),
        "blank_count_notes": sum(1 for r in real_dec if r.get("blank_count_note")),
        "encoder_calls": len(enc_rows_out),
        "encoder_secret_matches": count(enc_rows_out, "secret_matches"),
        "encoder_secret_mismatch": count(enc_rows_out, "secret_matches", False),
        "encoder_distinct_frames": len(enc_frames),
        "encoder_calls_with_request_issues": sum(1 for r in enc_rows_out if r.get("request_issues") and r["request_issues"] != "not recorded"),
        "encoder_request_issue_kinds": dict(collections.Counter(r["request_issues"] for r in enc_rows_out if r.get("request_issues"))),
        "encoder_first_try_request_differs": sum(1 for r in enc_rows_out if r.get("first_try_request_differs")),
        "judge_calls": len(judge_rows_out),
        "judge_distinct_frames": len(judge_frames),
        "judge_frames_per_question": dict(collections.Counter(q for fr in judge_frames.values() for q in fr["qids"])),
        "judge_guess_matches": count(judge_rows_out, "guess_matches_row"),
        "judge_secret_matches": count(judge_rows_out, "secret_matches"),
        "judge_identity_terms_in_frame": collections.Counter(r.get("identity_terms_in_frame") for r in judge_rows_out).most_common(10),
        "judge_condition_terms_in_frame": collections.Counter(r.get("condition_terms_in_frame") for r in judge_rows_out).most_common(10),
        "judge_calls_identity_terms_in_guess": sum(1 for r in judge_rows_out if r.get("identity_terms_in_guess")),
        "judge_clue_in_frame": count(judge_rows_out, "clue_in_frame"),
        "judge_clue_window_in_guess": count(judge_rows_out, "clue_window_in_guess"),
        "judge_is_encoder_model": count(judge_rows_out, "judge_is_encoder_model"),
        "judge_is_decoder_model": count(judge_rows_out, "judge_is_decoder_model"),
        "judge_models": dict(collections.Counter(f"{r.get('evaluator')}@{r.get('evaluator_effort')}" for r in judge_rows_out).most_common()),
        "decoder_response_reuse": {k: v for k, v in list(reused.items())[:20]},
        "encoder_response_conflicts": resp_conflicts,
        "issues": {k: {"count": len(v), "examples": v[:12]} for k, v in issues.items()},
        "source_files": source_files,
    }
    with open(work / "runs_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1, default=str)
    with open(out / "runs_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1, default=str)
    # cache for the self-test and the report
    with open(work / "runs_prompt_info.json", "w", encoding="utf-8") as f:
        json.dump({f"{k[0]}|{k[1]}": {kk: vv for kk, vv in v.items() if kk not in ("frame", "vocab_block")}
                   for k, v in prompt_info.items()}, f, ensure_ascii=False, default=str)
    print(json.dumps({k: v for k, v in summary.items() if k not in ("source_files", "manifest_files", "issues")},
                     indent=1, default=str)[:6000])
    print("ISSUES:")
    for k, v in summary["issues"].items():
        print(" ", k, v["count"], v["examples"][:3])


if __name__ == "__main__":
    main()
