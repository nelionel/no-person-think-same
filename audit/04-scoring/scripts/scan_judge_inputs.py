"""Check 2: exactly what the judge sees, over every evaluator prompt in runs/ and results/.

Usage:  python3 -B scripts/scan_judge_inputs.py --repo ~/UniversalSemanticTunneling

For every stored evaluator prompt (runs/*/prompts/<sha>.txt referenced by any evaluations.jsonl row,
every results/**/evaluator-prompts/*.txt, and evaluator prompts embedded in results/kimi-cot-free-v1
answers/receipts) this script:
  1. checks the file hashes to its name;
  2. splits it into template / kind note / secret / anchors / guess and checks that everything except the
     guess is the canonical rendering of the evaluator template for that secret (current rubric, or the
     pilot rubric of commit a9c8ed1 read with `git show`, read-only);
  3. scans the whole text and the guess part for model or lab names, effort / vocabulary / mask labels;
  4. for run prompts, checks whether the cleaned clue or the decoder's reasoning of any game that used the
     prompt appears in it.
A negative control plants a model name, a condition label, a clue and a template change in copies of one
prompt and shows that the same scan reports each.

Writes data/judge_inputs_scan.csv, data/judge_inputs_scan_summary.json, data/judge_prompt_examples.txt
"""
import csv
import json
import os
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

from common import DATA, WORK, args_with_repo, jsonlines, load_games, load_questions, sha256_text, anchors_text

TEMPLATE_HEAD = "You are scoring one guess in a guessing game."

# distinctive model / lab tokens (word-boundary, case-insensitive)
MODEL_TOKENS = ["claude", "anthropic", "opus", "sonnet", "haiku", "fable", "gemini", "gpt", "openai", "chatgpt",
                "grok", "xai", "x-ai", "kimi", "moonshot", "moonshotai", "deepseek", "llama", "mistral", "qwen",
                "codex", "astra", "bard", "copilot"]
# model-line names that are also ordinary words: reported separately and reviewed by hand
AMBIGUOUS_TOKENS = ["sol", "terra", "luna", "carbon", "argon", "hydrogen", "neon", "google", "meta"]
CONDITION_PATTERNS = {
    "effort": [r"\bxhigh\b", r"\bx-high\b", r"\b(?:low|medium|high|max|xhigh|minimal)[- ](?:effort|reasoning)\b",
               r"\breasoning effort\b", r"\beffort\b", r"@(?:low|medium|high|xhigh|max)\b"],
    "vocabulary": [r"person[- ]do[- ]thing", r"thing[- ]do[- ]thing", r"bear[- ]eat[- ]fish", r"\bgen[- ]?z\b",
                   r"brain[- ]?fuck", r"\bfive[- ]word\b", r"\b(?:33|20)[- ]word", r"\bvocabular", r"\bword list\b",
                   r"\ballowed words\b", r"\bbear\b"],
    "mask": [r"\bmask", r"\berasure\b", r"\berased\b", r"\bnoise\b", r"\b\d{1,3}\s?%", r"\bpercent\b",
             r"___"],
    "role": [r"\bencoder\b", r"\bdecoder\b", r"\bwriter\b", r"\breader\b", r"\bself[- ]play\b"],
}

SPLIT = re.compile(
    r"\A(?P<pre>You are scoring one guess in a guessing game\..*?gets that example's score\. )(?P<kind_note>.*?)"
    r"\n\nSECRET: (?P<secret>.*?)\n\nEXAMPLES\n\n(?P<anchors>.*?)\n\nGUESS: (?P<guess>.*)"
    r"\n\nReply with one JSON object and nothing else:\n\n(?P<post>\{\"score\": <0, 0\.5, 1, 1\.5, 2, 2\.5 or 3>, \"why\": \"<one sentence>\"\})\Z",
    re.S)


def template_parts(repo):
    raw = (repo / "evals/evaluator_prompt_v0.txt").read_text(encoding="utf-8")
    body = raw.split("\n\n---\nTemplate notes")[0].rstrip()
    pre = body.split("{kind_note}")[0]
    return body, pre


def git_show(repo, spec):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    return subprocess.check_output(["git", "-C", str(repo), "show", spec], env=env).decode("utf-8")


def scan_text(text, guess_part):
    hits = {"model": [], "ambiguous": [], **{k: [] for k in CONDITION_PATTERNS}}
    low = text.lower()
    for t in MODEL_TOKENS:
        for m in re.finditer(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", low):
            hits["model"].append(t)
    for t in AMBIGUOUS_TOKENS:
        for m in re.finditer(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", low):
            hits["ambiguous"].append(t)
    for k, pats in CONDITION_PATTERNS.items():
        for p in pats:
            for m in re.finditer(p, low):
                hits[k].append(m.group(0))
    return hits


def main():
    a = args_with_repo(__doc__).parse_args()
    repo = a.repo.expanduser().resolve()
    body, pre_canon = template_parts(repo)
    post_canon = body.split("{guess}")[1].lstrip("\n").strip() if "{guess}" in body else None
    qs = load_questions(repo)
    parts_now = json.loads((repo / "evals/prompt_parts_v0.json").read_text())["evaluator_kind_note"]
    # pilot (commit a9c8ed1) rubric and kind notes, read-only
    pilot_rubric = {json.loads(l)["id"]: json.loads(l) for l in git_show(repo, "a9c8ed1:questions/rubric_v0.jsonl").splitlines() if l.strip()}
    pilot_parts = json.loads(git_show(repo, "a9c8ed1:evals/prompt_parts_v0.json"))["evaluator_kind_note"]
    canon = {}   # secret -> set of acceptable (kind_note, anchors)
    by_secret = {}
    for qid, q in qs.items():
        kind = q["kind"]
        note_now = parts_now.get(kind, "")
        if kind == "list":
            note_now = note_now.replace("N", str(len(q.get("items", []) or q["secret"].split(","))), 1) if "N" in note_now else note_now
        canon.setdefault(q["secret"], set()).add((note_now, anchors_text(q["anchors"])))
        by_secret[q["secret"]] = qid
        if qid in pilot_rubric:
            note_p = pilot_parts.get(kind, "")
            canon[q["secret"]].add((note_p, anchors_text(pilot_rubric[qid]["anchors"])))
    # 'question' kind (humanity study) uses its own record; accept its notes when the secret is not a benchmark target
    q_note = parts_now.get("question")

    # ---------- collect prompts ----------
    prompts = {}   # sha -> dict(text, sources Counter, uses)
    run_rows = defaultdict(list)   # sha -> list of (run, game_id)

    def add(sha, text, source, uses=1):
        p = prompts.setdefault(sha, {"text": text, "sources": Counter(), "uses": 0, "hash_ok": sha256_text(text) == sha})
        p["sources"][source] += uses
        p["uses"] += uses

    runs_dir = repo / "runs"
    run_eval_rows = 0
    for d in sorted(runs_dir.iterdir()):
        if not d.is_dir() or not (d / "evaluations.jsonl").exists():
            continue
        if not (d / "prompts").is_dir() or not any((d / "prompts").iterdir()):
            continue  # derived folders: their rows are copies of source-run rows
        for row in jsonlines(d / "evaluations.jsonl"):
            sha = row.get("prompt_sha256")
            if not sha:
                continue
            run_eval_rows += 1
            f = d / "prompts" / (sha + ".txt")
            text = f.read_text(encoding="utf-8") if f.exists() else None
            if text is None:
                prompts.setdefault(sha, {"text": None, "sources": Counter(), "uses": 0, "hash_ok": False})
                prompts[sha]["sources"]["runs/" + d.name + " (MISSING FILE)"] += 1
                continue
            add(sha, text, "runs/" + d.name)
            run_rows[sha].append((d.name, row.get("game_id")))
    # any prompt file in runs that looks like an evaluator prompt but is referenced by no evaluation row
    orphan_run_prompts = 0
    for d in sorted(runs_dir.iterdir()):
        pd = d / "prompts"
        if not pd.is_dir():
            continue
        for f in pd.iterdir():
            if f.suffix != ".txt":
                continue
            with f.open(encoding="utf-8") as fh:
                head = fh.read(len(TEMPLATE_HEAD))
            if head == TEMPLATE_HEAD and f.stem not in prompts:
                orphan_run_prompts += 1
                add(f.stem, f.read_text(encoding="utf-8"), "runs/" + d.name + " (unreferenced)", 0)

    results_dir = repo / "results"
    res_uses = Counter()
    for f in results_dir.rglob("evaluations/*.json"):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(d, dict) and d.get("prompt_sha256"):
            res_uses[d["prompt_sha256"]] += 1
    res_prompt_files = 0
    for f in results_dir.rglob("evaluator-prompts/*.txt"):
        res_prompt_files += 1
        text = f.read_text(encoding="utf-8")
        rel = str(f.parent.relative_to(repo))
        add(f.stem, text, rel, 0)
    for sha, n in res_uses.items():
        if sha in prompts:
            prompts[sha]["uses"] += n
    # prompts embedded in JSON receipts (kimi-cot-free-v1 and any other)
    embedded = 0

    def walk(x):
        if isinstance(x, dict):
            for v in x.values():
                yield from walk(v)
        elif isinstance(x, list):
            for v in x:
                yield from walk(v)
        elif isinstance(x, str) and x.startswith(TEMPLATE_HEAD):
            yield x

    for f in list(results_dir.rglob("*.json")):
        if "evaluator-responses" in f.parts or f.stat().st_size > 50_000_000:
            continue
        try:
            raw = f.read_text(encoding="utf-8")
        except Exception:
            continue
        if TEMPLATE_HEAD not in raw:
            continue
        try:
            d = json.loads(raw)
        except Exception:
            continue
        for text in walk(d):
            embedded += 1
            add(sha256_text(text), text, str(f.parent.relative_to(repo)) + " (embedded)", 1)

    # ---------- games for clue / reasoning checks ----------
    G = load_games()
    by_key = {(g["run"], g["game_id"]): g for g in G}

    def shingles(text, n):
        w = re.findall(r"[a-z']+", text.lower())
        return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}

    rows = []
    summary = Counter()
    hit_examples = defaultdict(list)
    for sha, p in prompts.items():
        text = p["text"]
        rec = {"prompt_sha256": sha, "source": ";".join(sorted(p["sources"])), "n_uses": p["uses"],
               "hash_ok": p["hash_ok"]}
        if text is None:
            rec.update(parsed=False)
            rows.append(rec)
            summary["missing_file"] += 1
            continue
        m = SPLIT.match(text)
        if not m:
            rec.update(parsed=False, canonical_template=False)
            summary["unparsed"] += 1
            rows.append(rec)
            continue
        secret, guess = m.group("secret"), m.group("guess")
        qid = by_secret.get(secret)
        ok_pre = m.group("pre") == pre_canon
        pair = (m.group("kind_note"), m.group("anchors"))
        ok_body = pair in canon.get(secret, set())
        if not ok_body and qid is None and m.group("kind_note") == q_note:
            ok_body = True   # the 'question' kind target of a follow-up study (secret is not a benchmark target)
        rec.update(parsed=True, qid=qid or "", secret_is_benchmark_target=qid is not None,
                   canonical_template=bool(ok_pre and ok_body), guess_chars=len(guess))
        hits_all = scan_text(text, guess)
        hits_guess = scan_text(guess, guess)
        # the canonical template text itself, scanned the same way, gives the baseline hits to subtract
        rec["contains_model_name"] = bool(hits_guess["model"]) or (bool(hits_all["model"]) and not ok_body)
        rec["model_name_hits_in_guess"] = "|".join(sorted(set(hits_guess["model"])))
        rec["ambiguous_model_token_hits_in_guess"] = "|".join(sorted(set(hits_guess["ambiguous"])))
        cond = sorted(set(sum((hits_guess[k] for k in CONDITION_PATTERNS), [])))
        rec["contains_condition_label"] = bool(cond)
        rec["condition_hits_in_guess"] = "|".join(cond)
        rec["condition_hits_in_template_part"] = "|".join(sorted(set(sum((hits_all[k] for k in CONDITION_PATTERNS), [])) - set(cond)))
        # clue / reasoning checks for run prompts
        contains_clue, contains_reason, checked = False, False, 0
        reason_in_guess, reason_outside_guess = False, False
        max_clue_overlap = 0.0
        for run, gid in run_rows.get(sha, []):
            g = by_key.get((run, gid))
            if not g:
                continue
            checked += 1
            clue = g.get("clean") or ""
            if clue and len(clue.split()) >= 5 and clue.lower() in text.lower():
                contains_clue = True
            cs = shingles(clue, 5)
            if cs:
                ov = len(cs & shingles(guess, 5)) / len(cs)
                max_clue_overlap = max(max_clue_overlap, ov)
            reason = g.get("reasoning") or ""
            rs = shingles(reason, 10)
            # a 10-word run of the reasoning anywhere in the prompt; then split by where it sits
            if rs and (rs & shingles(text, 10)):
                contains_reason = True
                if rs & shingles(guess, 10):
                    reason_in_guess = True
                outside = text.replace(guess, " ")
                if rs & shingles(outside, 10):
                    reason_outside_guess = True
        rec["games_checked_for_clue"] = checked
        rec["contains_clue"] = contains_clue if checked else ""
        rec["max_clue_5gram_share_in_guess"] = round(max_clue_overlap, 3) if checked else ""
        rec["contains_decoder_reasoning"] = contains_reason if checked else ""
        rec["reasoning_10gram_in_guess"] = reason_in_guess if checked else ""
        rec["reasoning_10gram_outside_guess"] = reason_outside_guess if checked else ""
        if reason_outside_guess and len(hit_examples["reasoning_outside_guess"]) < 40:
            hit_examples["reasoning_outside_guess"].append({"sha": sha[:16], "qid": qid, "secret": secret,
                                                            "source": rec["source"][:80]})
        summary["reasoning_10gram_in_guess"] += bool(reason_in_guess)
        summary["reasoning_10gram_outside_guess"] += bool(reason_outside_guess)
        rows.append(rec)
        summary["parsed"] += 1
        summary["canonical"] += rec["canonical_template"]
        summary["model_name"] += rec["contains_model_name"]
        summary["condition_label"] += rec["contains_condition_label"]
        summary["ambiguous_token"] += bool(rec["ambiguous_model_token_hits_in_guess"])
        summary["clue_checked"] += bool(checked)
        summary["contains_clue"] += bool(contains_clue)
        summary["contains_reasoning"] += bool(contains_reason)
        summary["hash_ok"] += p["hash_ok"]
        for key in ("model_name_hits_in_guess", "ambiguous_model_token_hits_in_guess", "condition_hits_in_guess"):
            if rec[key] and len(hit_examples[key]) < 400:
                hit_examples[key].append({"sha": sha[:16], "qid": qid, "hits": rec[key], "guess": guess[:300],
                                          "source": rec["source"][:120], "uses": p["uses"]})
        if not rec["canonical_template"] and len(hit_examples["noncanonical"]) < 50:
            hit_examples["noncanonical"].append({"sha": sha[:16], "secret": secret, "source": rec["source"][:160],
                                                 "kind_note": m.group("kind_note")[:200], "pre_ok": ok_pre})

    # ---------- negative control ----------
    sample_sha = next(s for s, p in prompts.items() if p["text"] and SPLIT.match(p["text"]) and run_rows.get(s))
    base = prompts[sample_sha]["text"]
    g0 = by_key[run_rows[sample_sha][0]]
    controls = {}
    planted = {
        "model_in_guess": base.replace("\n\nGUESS: ", "\n\nGUESS: [anthropic/claude-opus-5.5] ", 1),
        "model_in_template": base.replace("Score the guess only.", "Score the guess only. The player was GPT-6.2 Astra.", 1),
        "effort_label": base.replace("\n\nGUESS: ", "\n\nGUESS: (reader effort: xhigh) ", 1),
        "vocabulary_label": base.replace("\n\nEXAMPLES", "\n\nVOCABULARY: bear-eat-fish\n\nEXAMPLES", 1),
        "mask_label": base.replace("\n\nGUESS: ", "\n\nGUESS: [masked 50%] ", 1),
        "clue_planted": base.replace("\n\nGUESS: ", "\n\nGUESS: " + (g0.get("clean") or "") + " ", 1),
    }
    for name, text in planted.items():
        m = SPLIT.match(text)
        canon_ok = bool(m) and m.group("pre") == pre_canon and (m.group("kind_note"), m.group("anchors")) in canon.get(m.group("secret"), set())
        guess = m.group("guess") if m else text
        hg = scan_text(guess, guess)
        controls[name] = {
            "parsed": bool(m), "canonical_template": canon_ok,
            "model_hits_in_guess": sorted(set(hg["model"])),
            "condition_hits_in_guess": sorted(set(sum((hg[k] for k in CONDITION_PATTERNS), []))),
            "clue_contained": bool((g0.get("clean") or "") and (g0.get("clean") or "").lower() in text.lower()),
            "flagged": (not canon_ok) or bool(hg["model"]) or bool(sum((hg[k] for k in CONDITION_PATTERNS), [])) or
                       ((g0.get("clean") or "").lower() in text.lower() and name == "clue_planted"),
        }
    controls["_base_prompt_sha"] = sample_sha
    controls["_base_prompt_flagged"] = {"model": scan_text(SPLIT.match(base).group("guess"), "")["model"],
                                        "clue_contained": (g0.get("clean") or "").lower() in base.lower()}
    # keep the planted copies on disk so a reader can see exactly what the control fed the scan
    with (DATA / "negative_control_planted_prompts.txt").open("w", encoding="utf-8") as f:
        f.write(f"Base prompt: sha256 {sample_sha} (unchanged copy first, then each planted variant)\n\n")
        f.write("===== base (not flagged)\n" + base + "\n\n")
        for name, text in planted.items():
            f.write(f"===== {name} -> flagged={controls[name]['flagged']} canonical_template={controls[name]['canonical_template']} "
                    f"model_hits={controls[name]['model_hits_in_guess']} condition_hits={controls[name]['condition_hits_in_guess']} "
                    f"clue_contained={controls[name]['clue_contained']}\n" + text + "\n\n")

    cols = ["prompt_sha256", "source", "n_uses", "hash_ok", "parsed", "qid", "secret_is_benchmark_target",
            "canonical_template", "guess_chars", "contains_model_name", "model_name_hits_in_guess",
            "ambiguous_model_token_hits_in_guess", "contains_condition_label", "condition_hits_in_guess",
            "condition_hits_in_template_part", "games_checked_for_clue", "contains_clue",
            "max_clue_5gram_share_in_guess", "contains_decoder_reasoning", "reasoning_10gram_in_guess", "reasoning_10gram_outside_guess"]
    with (DATA / "judge_inputs_scan.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in sorted(rows, key=lambda r: r["prompt_sha256"]):
            w.writerow(r)
    out = {"distinct_prompts": len(prompts), "run_evaluation_rows_with_prompt": run_eval_rows,
           "orphan_run_evaluator_prompt_files": orphan_run_prompts, "results_prompt_files": res_prompt_files,
           "embedded_prompts_found": embedded, "summary": dict(summary), "negative_control": controls,
           "hit_examples": hit_examples,
           "sources": dict(Counter(s.split(" (")[0].split("/")[0] + "/" + s.split(" (")[0].split("/")[1]
                                   for p in prompts.values() for s in p["sources"]))}
    (DATA / "judge_inputs_scan_summary.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "hit_examples"}, indent=1, ensure_ascii=False))

    # one full prompt per target class, as sent (from the main archive)
    ex = {}
    for g in G:
        if g["outcome"] == "played" and g["method"] == "evaluator" and g["kind"] not in ex and g["eval_prompt"] in prompts:
            if g["kind"] == "statement" and g["qid"] != "D3":
                continue
            ex[g["kind"]] = (g, prompts[g["eval_prompt"]]["text"])
    with (DATA / "judge_prompt_examples.txt").open("w", encoding="utf-8") as f:
        for kind in ("word", "statement", "list", "string"):
            g, text = ex[kind]
            f.write(f"===== {kind}: {g['run']} | {g['game_id']} | prompt sha256 {g['eval_prompt']} | recorded grade {g['score']}\n")
            f.write(text + "\n\n")


if __name__ == "__main__":
    main()
