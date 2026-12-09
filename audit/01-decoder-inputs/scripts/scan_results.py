#!/usr/bin/env python3
"""A1 audit, part 2: every decoder prompt, encoder prompt and judge prompt stored in results/.

    python3 -B audit/01-decoder-inputs/scripts/scan_results.py --repo ~/UniversalSemanticTunneling

Generic layer (every study folder): every .txt file up to 3 MB is classified by content as a decoder prompt
(harness layout: "Another player was given a SECRET" / "\nEXPLANATION: "), an encoder prompt ("You are given a
SECRET"), a judge prompt ("You are scoring one guess") or other. Every JSON record holding "prompt_sha256" is indexed
(id, role, question, model, file). Each decoder prompt gets its target from those records (question id -> the 45
benchmark targets + E7 of questions/added_v1.jsonl), or from the study plan (Neon: plan.target and plan.question
anchors; Kimi: plan.cases). Then the same analysis as scan_runs.py: segments, own-target / alias / 2.5 / twin /
content-word scan inside and outside the clue, other targets outside the clue, off-list tokens in the clue (vocabulary
read from the prompt's own word list; entry mode for gen-z-v2), frame and hint.
Judge prompts: frame (all but the guess), identity / condition terms, any 6 consecutive words of any decoder clue of
the same study inside the frame. Encoder prompts: SECRET line vs planned target, other targets in the frame.
Request bodies: recorded ones (Neon receipts, Kimi receipts) are checked key by key; for the others the study code is
the only record (see REPORT.md) and the hop records' checkpoint fields are summarised here (multi-turn continuations).
masked-svg-20261118 and image-encodings-20261118 have no harness-style decoder prompt; see svg_inputs.py.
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
SKIP_DIRS = {"__pycache__", ".runtime"}
LETTER_MASK_LINE = "Each literal :---: replaces one missing letter."
ENTRY_LINE = "Each listed entry counts as one game word."


def iter_files(root, suffix, max_bytes):
    for p in sorted(Path(root).rglob("*" + suffix)):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        try:
            if p.stat().st_size > max_bytes:
                continue
        except OSError:
            continue
        yield p


def classify(text):
    if "You are scoring one guess" in text:
        return "judge"
    if "Another player was given a SECRET" in text or L.EXPL_MARK in text:
        return "decoder"
    if "You are given a SECRET" in text:
        return "encoder"
    return "other"


def vocab_from_block(block):
    if block is None:
        return []
    first = block.split("\n\n")[0]
    return [w.strip() for w in re.split(r"[,\n]", first) if w.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", default=str(HERE.parent / "data"))
    ap.add_argument("--work", default=str(HERE.parent / "_work"))
    ap.add_argument("--results-dir", default=None, help="scan this folder instead of <repo>/results (negative controls)")
    args = ap.parse_args()
    repo = Path(args.repo).expanduser().resolve()
    out, work = Path(args.out), Path(args.work)
    out.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    res = Path(args.results_dir).resolve() if args.results_dir else repo / "results"

    rubric_versions = [L.git_show(repo, "55e53bd8", "questions/rubric_v0.jsonl"),
                       L.git_show(repo, "a33959dc", "questions/rubric_v0.jsonl")]
    questions = L.load_benchmark_questions(repo, rubric_versions)
    bench_needles = {qid: L.needles_for(q) for qid, q in questions.items()}

    studies = sorted(d.name for d in res.iterdir() if d.is_dir())
    summary = {"studies": {}, "issues": collections.defaultdict(list)}
    dec_rows, enc_rows, judge_rows, assign_rows, hint_acc, frame_acc = [], [], [], [], {}, {}
    all_target_needles = dict(bench_needles)
    source_files = {}

    for study in studies:
        sd = res / study
        st = {"decoder_prompts": 0, "encoder_prompts": 0, "judge_prompts": 0, "other_txt": 0}
        prompts = {}          # sha -> {"text", "kind", "paths", "name_ok"}
        for p in iter_files(sd, ".txt", 3_000_000):
            t = p.read_text(encoding="utf-8", errors="replace")
            k = classify(t)
            if k == "other":
                st["other_txt"] += 1
                continue
            sha = L.sha256_text(t)
            rec = prompts.setdefault(sha, {"text": t, "kind": k, "paths": [], "name_ok": False})
            rel = str(p.relative_to(res.parent))
            rec["paths"].append(rel)
            if p.stem == sha:
                rec["name_ok"] = True
            source_files[rel] = sha if p.stem == sha else L.sha256_file(p)
        # JSON records
        refs = collections.defaultdict(list)
        hops = []
        plan = None
        for p in iter_files(sd, ".json", 50_000_000):
            try:
                o = json.loads(p.read_bytes())
            except Exception:
                continue
            rel = str(p.relative_to(sd))
            if rel in ("plan.json", "original/plan.json", "edited/plan.json"):
                plan = plan or {}
                plan[rel] = o

            def walk(x):
                if isinstance(x, dict):
                    sha = x.get("prompt_sha256")
                    if isinstance(sha, str) and len(sha) == 64:
                        refs[sha].append({"id": x.get("id"), "role": x.get("role") or x.get("stage"),
                                          "question": x.get("question") or x.get("question_id"),
                                          "model": x.get("model"), "effort": x.get("effort"),
                                          "word_list": x.get("word_list") or x.get("vocabulary"),
                                          "file": rel, "checkpoint": x.get("checkpoint_sha256"),
                                          "withheld": x.get("withheld_words") or x.get("removed"),
                                          "target": x.get("target")})
                    for v in x.values():
                        walk(v)
                elif isinstance(x, list):
                    for v in x:
                        walk(v)
            walk(o)

        # study-level targets (Neon, Kimi)
        study_targets = {}   # prompt sha -> Needles (overrides question mapping)
        study_target_label = {}
        if plan:
            for rel, pl in plan.items():
                if isinstance(pl, dict) and pl.get("target") and isinstance(pl.get("target"), str):
                    q = pl.get("question") if isinstance(pl.get("question"), dict) else None
                    anchors = (q or {}).get("anchors") or {}
                    if not anchors and pl["target"].rstrip(".") == questions["D3"]["secret"].rstrip("."):
                        anchors = questions["D3"]["anchors"]
                    secondary = list(anchors.get("2.5", []))
                    nd = L.Needles(f"{study}:{(q or {}).get('id') or 'target'}", pl["target"], aliases=anchors.get("3", []),
                                   secondary=secondary)
                    all_target_needles[nd.qid] = nd
                    for m in pl.get("masks", []) or []:
                        if m.get("prompt_sha256"):
                            study_targets[m["prompt_sha256"]] = nd
                            study_target_label[m["prompt_sha256"]] = pl.get("target_kind") or "statement"
                    for j in pl.get("jobs", []) or []:
                        if j.get("prompt_sha256"):
                            study_targets[j["prompt_sha256"]] = nd
                if isinstance(pl, dict) and pl.get("cases"):
                    for c in pl["cases"]:
                        rub = c.get("rubric") or {}
                        anchors = rub.get("anchors") or {}
                        nd = L.Needles(c["id"], c.get("target") or rub.get("secret"), aliases=anchors.get("3", []),
                                       secondary=anchors.get("2.5", []))
                        sha = c.get("prompt_sha256")
                        text = c.get("prompt")
                        if text:
                            real = L.sha256_text(text)
                            if real != sha:
                                summary["issues"]["kimi plan prompt_sha256 is not the sha256 of the prompt text"].append(f"{c['id']} {sha} {real}")
                            prompts.setdefault(real, {"text": text, "kind": classify(text), "paths": [], "name_ok": False})["paths"].append(f"{study}/plan.json#{c['id']}")
                            study_targets[real] = nd
                            refs[real].append({"id": c["id"], "role": "decode", "question": c["id"], "model": pl.get("decoder"),
                                               "effort": pl.get("effort"), "word_list": c.get("vocabulary"), "file": "plan.json",
                                               "checkpoint": None, "withheld": None, "target": c.get("target")})
        # Kimi / Neon receipts: request bodies and inline prompts
        receipts = []
        for p in iter_files(sd, ".json", 5_000_000):
            rel = str(p.relative_to(sd))
            if not rel.startswith(("receipts/", "original/receipts/", "edited/receipts/")):
                continue
            try:
                r = json.loads(p.read_bytes())
            except Exception:
                continue
            req = r.get("request") or (r.get("reply") or {}).get("request")
            prompt_text = r.get("prompt")
            if prompt_text:
                sha = L.sha256_text(prompt_text)
                prompts.setdefault(sha, {"text": prompt_text, "kind": classify(prompt_text), "paths": [], "name_ok": False})["paths"].append(f"{study}/{rel}")
            receipts.append({"file": rel, "request": req, "prompt_sha": L.sha256_text(prompt_text) if prompt_text else None,
                             "stage": r.get("stage") or ("decoder" if "decoder" in rel else "evaluator" if "evaluator" in rel else None),
                             "id": r.get("id") or rel.split("/")[1]})

        # ---------------- decoder prompts
        dec_shas = [s for s, v in prompts.items() if v["kind"] == "decoder"]
        st["decoder_prompts"] = len(dec_shas)
        clue_windows = set()
        for sha in dec_shas:
            v = prompts[sha]
            seg = L.parse_decoder_prompt(v["text"])
            rs = refs.get(sha, [])
            qids = collections.Counter(r["question"] for r in rs if r.get("question"))
            nd = study_targets.get(sha)
            qid = None
            if nd is None and qids:
                qid = qids.most_common(1)[0][0]
                if len(qids) > 1:
                    summary["issues"]["decoder prompt referenced with two different questions"].append(f"{study} {sha} {dict(qids)}")
                nd = bench_needles.get(qid)
            template_only = ("<CLEANED ENCODING>" in v["text"] or "{explanation}" in v["text"]) and not rs
            row = {"source": study, "prompt_sha256": sha, "files": len(v["paths"]), "first_path": v["paths"][0],
                   "filename_is_sha256": v["name_ok"], "question_id": nd.qid if nd else qid,
                   "target": nd.secret if nd else None, "template_preview": template_only}
            if seg is None:
                row["notes"] = "layout not recognised"
                dec_rows.append(row)
                continue
            letter_mask = LETTER_MASK_LINE in v["text"]
            entries = ENTRY_LINE in v["text"]
            vocab = vocab_from_block(seg["vocab_block"])
            row.update({"vocabulary_size": len(vocab), "vocabulary_first": ",".join(vocab[:3]),
                        "game_name": seg["game_name"], "answer_type_hint": seg["hint"], "rule": seg["rule"],
                        "frame_sha256": L.sha256_text(seg["frame"]), "letter_mask_prompt": letter_mask,
                        "entry_mode": entries})
            fr = frame_acc.setdefault(("decoder", row["frame_sha256"]), {"text": seg["frame"], "studies": collections.Counter(),
                                                                         "targets": collections.Counter(), "n": 0})
            fr["studies"][study] += 1
            fr["targets"][row["question_id"]] += 1
            fr["n"] += 1
            if not template_only:
                hk = seg["hint"]
                h = hint_acc.setdefault(hk, {"qids": collections.Counter(), "sources": collections.Counter(), "prompts": 0})
                h["qids"][row["question_id"]] += 1
                h["sources"][study] += 1
                h["prompts"] += 1
            notes = []
            if nd is None:
                notes.append("no target found for this prompt")
                summary["issues"]["decoder prompt with no target"].append(f"{study} {v['paths'][0]}")
            else:
                outside = nd.scan(seg["prefix"])
                inside = nd.scan(seg["clue"])
                row["target_outside_clue"] = bool(outside["phrases"])
                row["secondary_outside_clue"] = bool(outside["secondary"])
                row["target_inside_clue"] = bool(inside["phrases"])
                row["target_words_inside_clue"] = "/".join(inside["words"])
                for name, text in [("frame", seg["frame"]), ("vocab", seg["vocab_block"] or ""), ("hint", seg["hint"] or ""),
                                   ("rule", seg["rule"] or ""), ("game_name", seg["game_name"] or "")]:
                    s = nd.scan(text)
                    if any(s.values()):
                        notes.append(f"{name}: " + " ".join(f"{k}={'/'.join(s[k])}" for k in ("phrases", "secondary", "words", "stems") if s[k]))
                if outside["phrases"]:
                    summary["issues"]["target phrase outside the clue"].append(f"{study} {sha} {outside['phrases']}")
                if inside["phrases"]:
                    notes.append("target phrase inside clue: " + "/".join(inside["phrases"]))
            other = []
            h = L.norm(seg["prefix"])
            for oq, ond in all_target_needles.items():
                if nd is not None and oq == nd.qid:
                    continue
                for ph in ond.phrases:
                    if L.phrase_in(ph, h):
                        other.append(f"{oq}:{ph}")
            if other:
                notes.append("other targets outside clue: " + "; ".join(other))
            if letter_mask:
                masked_letters = seg["clue"].count(":---:")
                row["off_list_tokens_in_clue"] = None
                row["letter_mask_slots"] = masked_letters
                tc = L.clue_token_check(re.sub(r"(?::---:|[a-z])+", "___", seg["clue"]), vocab)
                row["bad_chars_in_clue"] = len(tc["badchars"])
                notes.append("letter-masked clue: partially shown words, letter positions visible")
            else:
                tc = L.clue_token_check(seg["clue"], vocab, entries_mode=entries)
                row["off_list_tokens_in_clue"] = len(tc["offlist"])
                row["bad_chars_in_clue"] = len(tc["badchars"])
                row["blanks_in_clue"] = tc["blanks"]
                if tc["offlist"]:
                    notes.append("off-list in clue: " + "/".join(sorted(set(tc["offlist"]))[:20]))
                    summary["issues"]["off-list token in a results clue"].append(f"{study} {sha} {sorted(set(tc['offlist']))[:10]}")
                if tc["badchars"]:
                    notes.append("bad chars in clue: " + " ".join(tc["badchars"][:5]))
            # decode assignments and hops
            dec_refs = [r for r in rs if (r.get("role") in ("decode", "decoder") or r.get("role") is None)
                        and not (r["file"].endswith("plan.json") and re.fullmatch(r"p\d{3}-m\d{2}", str(r.get("id"))))]
            ids = sorted({r["id"] for r in dec_refs if r.get("id") and not str(r["id"]).startswith("gen-")})  # gen-… = a provider response id, not an assignment
            hop_files = sorted({r["file"] for r in dec_refs if re.search(r"(^|/)hop-\d+/requests/", r["file"])})
            ckpt = sorted({r["file"] for r in dec_refs if r.get("checkpoint")})
            models = collections.Counter(r["model"] for r in dec_refs if r.get("model"))
            row["n_record_ids"] = len(ids)
            row["n_hop_request_records"] = len(hop_files)
            row["n_hop_records_with_checkpoint"] = len(ckpt)
            row["models"] = " ".join(f"{m}:{n}" for m, n in models.most_common())
            row["notes"] = " | ".join(notes)
            dec_rows.append(row)
            words = seg["clue"].split()
            for i in range(0, max(1, len(words) - 5)):
                if len(words) >= 6:
                    clue_windows.add(" ".join(words[i:i + 6]))
            for r in dec_refs:
                if r.get("id"):
                    assign_rows.append({"source": study, "id": r["id"], "prompt_sha256": sha, "question_id": row["question_id"],
                                        "model": r.get("model"), "effort": r.get("effort"), "record_file": r["file"],
                                        "checkpoint_sha256": r.get("checkpoint") or "", "withheld": json.dumps(r.get("withheld")) if r.get("withheld") else ""})

        # ---------------- encoder prompts
        for sha, v in prompts.items():
            if v["kind"] != "encoder":
                continue
            st["encoder_prompts"] += 1
            pe = L.parse_encoder_prompt(v["text"])
            rs = refs.get(sha, [])
            qids = collections.Counter(r["question"] for r in rs if r.get("question"))
            qid = qids.most_common(1)[0][0] if qids else None
            row = {"source": study, "prompt_sha256": sha, "first_path": v["paths"][0], "question_id": qid,
                   "filename_is_sha256": v["name_ok"]}
            if pe is None:
                row["notes"] = "layout not recognised"
                enc_rows.append(row)
                continue
            q = questions.get(qid) if qid else None
            row["secret_line"] = pe["phrase"]
            row["secret_matches_target"] = (q is not None and pe["phrase"] == q["secret"])
            if q is None:
                # template previews carry placeholders; a SECRET line naming a known target is still checked
                hit = [k for k, qq in questions.items() if pe["phrase"] == qq["secret"]]
                row["secret_matches_target"] = None
                row["notes"] = ("no planned question; SECRET names " + ",".join(hit)) if hit else "no planned question"
            elif not row["secret_matches_target"]:
                summary["issues"]["encoder SECRET line differs from planned target"].append(f"{study} {sha} {pe['phrase']!r} vs {q['secret']!r}")
            fsha = L.sha256_text(pe["frame"])
            row["frame_sha256"] = fsha
            fr = frame_acc.setdefault(("encoder", fsha), {"text": pe["frame"], "studies": collections.Counter(),
                                                          "targets": collections.Counter(), "n": 0})
            fr["studies"][study] += 1
            fr["targets"][qid] += 1
            fr["n"] += 1
            other = []
            h = L.norm(pe["frame"].replace("{SECRET}", ""))
            for oq, ond in all_target_needles.items():
                for ph in ond.phrases:
                    if L.phrase_in(ph, h):
                        other.append(f"{oq}:{ph}")
            row["targets_in_frame"] = "; ".join(other)
            if other:
                summary["issues"]["a target phrase inside an encoder frame"].append(f"{study} {sha} {other[:5]}")
            enc_rows.append(row)

        # ---------------- judge prompts
        for sha, v in prompts.items():
            if v["kind"] != "judge":
                continue
            st["judge_prompts"] += 1
            pj = L.parse_judge_prompt(v["text"])
            row = {"source": study, "prompt_sha256": sha, "first_path": v["paths"][0], "filename_is_sha256": v["name_ok"]}
            if pj is None:
                row["notes"] = "layout not recognised"
                judge_rows.append(row)
                continue
            row["secret"] = pj["secret"]
            hit = [k for k, nd in all_target_needles.items() if (pj["secret"] or "").strip().rstrip(".").lower() == nd.secret.strip().rstrip(".").lower()]
            row["target_ids"] = ",".join(hit)
            fsha = L.sha256_text(pj["frame"])
            row["frame_sha256"] = fsha
            fr = frame_acc.setdefault(("judge", fsha), {"text": pj["frame"], "studies": collections.Counter(),
                                                        "targets": collections.Counter(), "n": 0})
            fr["studies"][study] += 1
            fr["targets"][row["target_ids"]] += 1
            fr["n"] += 1
            row["identity_terms_in_frame"] = ",".join(L.term_hits(pj["frame"], L.IDENTITY_TERMS))
            row["condition_terms_in_frame"] = ",".join(L.term_hits(pj["frame"], L.CONDITION_TERMS))
            row["identity_terms_in_guess"] = ",".join(L.term_hits(pj["guess"], L.IDENTITY_TERMS))
            fw = pj["frame"].split()
            row["clue_window_in_frame"] = any(" ".join(fw[i:i + 6]) in clue_windows for i in range(max(0, len(fw) - 5)))
            gw = pj["guess"].split()
            row["clue_window_in_guess"] = any(" ".join(gw[i:i + 6]) in clue_windows for i in range(max(0, len(gw) - 5)))
            if row["clue_window_in_frame"]:
                summary["issues"]["clue text inside a judge frame"].append(f"{study} {sha}")
            judge_rows.append(row)

        # ---------------- recorded request bodies (receipts)
        req_keys = collections.Counter()
        req_issues = []
        for r in receipts:
            req = r["request"]
            if not req:
                continue
            req_keys[(r["stage"], tuple(sorted(req.keys())))] += 1
            msgs = req.get("messages") or []
            if len(msgs) != 1 or msgs[0].get("role") != "user" or set(msgs[0]) - {"role", "content_sha256", "content"}:
                req_issues.append(f"{r['file']}: messages {json.dumps(msgs)[:200]}")
            for bad in ("tools", "plugins", "tool_choice", "web_search_options", "user", "metadata", "transforms"):
                if bad in req:
                    req_issues.append(f"{r['file']}: has {bad}")
            if ":" in str(req.get("model")):
                req_issues.append(f"{r['file']}: model suffix {req.get('model')}")
            if r["prompt_sha"] and msgs and msgs[0].get("content_sha256") not in (None, r["prompt_sha"]):
                req_issues.append(f"{r['file']}: content hash is not the receipt prompt")
        st["receipts"] = len(receipts)
        st["receipt_request_keysets"] = {f"{k[0]}|{','.join(k[1])}": n for k, n in req_keys.items()}
        st["receipt_request_issues"] = req_issues[:20]
        st["receipt_request_issue_count"] = len(req_issues)
        st["hop_records_with_checkpoint"] = sum(1 for v in refs.values() for r in v if r.get("checkpoint"))
        summary["studies"][study] = st

    # ------------------------------------------------------------- write
    def write_csv(path, rows):
        if not rows:
            return
        fields = []
        for r in rows:
            for k in r:
                if k not in fields:
                    fields.append(k)
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            for r in rows:
                w.writerow(r)

    write_csv(out / "decoder_prompts_results.csv", dec_rows)
    write_csv(out / "results_encoder_prompts.csv", enc_rows)
    write_csv(out / "results_judge_prompts.csv", judge_rows)
    write_csv(out / "results_decoder_assignment_records.csv", assign_rows)
    hint_rows = [{"hint": k, "question_ids": " ".join(sorted(str(q) for q in v["qids"])),
                  "n_distinct_prompts": v["prompts"], "sources": " ".join(f"{s}:{n}" for s, n in sorted(v["sources"].items()))}
                 for k, v in sorted(hint_acc.items(), key=lambda kv: str(kv[0]))]
    write_csv(out / "hint_texts_results.csv", hint_rows)
    with open(out / "results_frames.jsonl", "w", encoding="utf-8") as f:
        for (kind, fsha), fr in sorted(frame_acc.items(), key=lambda kv: (kv[0][0], -kv[1]["n"])):
            f.write(json.dumps({"kind": kind, "frame_sha256": fsha, "n_prompts": fr["n"], "studies": dict(fr["studies"]),
                                "targets": {str(k): v for k, v in fr["targets"].items()},
                                "text": fr["text"] if kind != "judge" else fr["text"][:4000]}, ensure_ascii=False) + "\n")
    with open(out / "needles_results_targets.json", "w", encoding="utf-8") as f:
        json.dump({k: v.to_json() for k, v in all_target_needles.items() if k not in bench_needles}, f, ensure_ascii=False, indent=1)

    s = {"studies": summary["studies"],
         "decoder_prompts": len(dec_rows),
         "decoder_prompts_with_target": sum(1 for r in dec_rows if r.get("target")),
         "decoder_prompts_target_outside_clue": sum(1 for r in dec_rows if r.get("target_outside_clue")),
         "decoder_prompts_secondary_outside_clue": sum(1 for r in dec_rows if r.get("secondary_outside_clue")),
         "decoder_prompts_target_inside_clue": sum(1 for r in dec_rows if r.get("target_inside_clue")),
         "decoder_prompts_offlist_in_clue": sum(1 for r in dec_rows if (r.get("off_list_tokens_in_clue") or 0) > 0),
         "decoder_prompts_badchars_in_clue": sum(1 for r in dec_rows if (r.get("bad_chars_in_clue") or 0) > 0),
         "decoder_prompts_letter_masked": sum(1 for r in dec_rows if r.get("letter_mask_prompt")),
         "decoder_prompt_frames": len([k for k in frame_acc if k[0] == "decoder"]),
         "encoder_prompts": len(enc_rows),
         "encoder_secret_mismatch": sum(1 for r in enc_rows if r.get("secret_matches_target") is False),
         "judge_prompts": len(judge_rows),
         "judge_clue_window_in_frame": sum(1 for r in judge_rows if r.get("clue_window_in_frame")),
         "judge_clue_window_in_guess": sum(1 for r in judge_rows if r.get("clue_window_in_guess")),
         "judge_identity_terms_in_frame": collections.Counter(r.get("identity_terms_in_frame") for r in judge_rows).most_common(),
         "judge_condition_terms_in_frame": collections.Counter(r.get("condition_terms_in_frame") for r in judge_rows).most_common(),
         "issues": {k: {"count": len(v), "examples": v[:15]} for k, v in summary["issues"].items()},
         "source_files_count": len(source_files)}
    with open(out / "results_summary.json", "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=1, default=str)
    with open(out / "source_files_results_prompts.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["path", "sha256"])
        for k, v in sorted(source_files.items()):
            w.writerow([k, v])
    print(json.dumps(s, indent=1, default=str)[:12000])


if __name__ == "__main__":
    main()
