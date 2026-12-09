"""Job A check 7: whether a call that reports zero reasoning tokens hides tokens, and how often the judge
reported zero.

Changed on 8 December 2026, twice.
First, this script used to compute, across models, how readings with no reported reasoning scored against
readings with reported reasoning (per-model full-credit rates, a game-level table and a difficulty
comparison). The author reports reasoning switched off for one model only, in the Kimi K3.1 Pro study
(evals/no-reasoning), so that code and its output columns were removed.
Second, it used to count calls with zero reported reasoning tokens for every model, effort and role
(data/zero_reasoning_by_model.csv), to total them for readers and writers, and to check the first draft's
Astra counts on the low grid. The notes on findings 07-F10, 07-F12 and 07-F13 say this repository gives no
such counts, so that code and that file were removed too.
What is left: the number of calls per role, the judge's calls by reasoning status (one model, Claude Opus
5.5 at requested high effort), and the check that a reported zero is a real zero. It gives no grades and
no count of zero-reported calls for any writer or reader.

Reads the per-call records written by scan_runs.py (run it first). Counts each provider reply
once (dedupe by response_id, first occurrence in source-run order; reader runs re-copy writer
replies). Only the final reply of a settled log row is counted as "the call".

reasoning_tokens_raw is the provider's own completion_tokens_details.reasoning_tokens:
  0      -> "zero reported"
  None   -> "not reported" (no field; the harness logs write this as 0)
  >0     -> "reported reasoning"

Usage: python3 -B audit/07-reasoning/scripts/zero_reasoning.py --repo ~/UniversalSemanticTunneling
Writes data/zero_reasoning_summary.json.
"""
import argparse
import glob
import gzip
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUTDIR = HERE.parent


def load_calls(scan_dir: Path, repo: Path):
    order = json.loads((repo / "site/review/data.json").read_text())["facts"]["sources"]
    rank = {s["run"]: i for i, s in enumerate(order)}
    files = sorted(glob.glob(str(scan_dir / "calls-*.jsonl.gz")),
                   key=lambda f: (rank.get(Path(f).name[6:-9], 999), f))
    seen, calls = set(), []
    for fn in files:
        with gzip.open(fn, "rt") as fh:
            for line in fh:
                r = json.loads(line)
                if r.get("unparseable_line") or r.get("error_reply") or not r.get("body_is_completion"):
                    continue
                rid = r.get("response_id")
                if rid in seen:
                    continue
                seen.add(rid)
                calls.append(r)
    enc_games = defaultdict(list)
    for fn in glob.glob(str(scan_dir / "encgames-*.json")):
        for rid, games in json.loads(Path(fn).read_text()).items():
            enc_games[rid].extend(games)
    return calls, enc_games


def release_drops(repo: Path) -> dict:
    """Runs whose games the release (site/review/data.json) drops in part: {run: {questions, letters}}."""
    out = {}
    for s in json.loads((repo / "site/review/data.json").read_text())["facts"]["sources"]:
        if s.get("dropped") or s.get("dropped_questions"):
            out[s["run"]] = {"questions": set(s.get("dropped_questions") or []), "letters": list(s.get("dropped") or "")}
    return out


def status(r):
    v = r.get("reasoning_tokens_raw")
    if v is None:
        return "absent"
    return "zero" if v == 0 else "positive"


def hidden_token_check(calls, scope_filter):
    """Visible characters per completion token: zero-reported calls vs the visible part of reasoning calls."""
    per = defaultdict(lambda: {"zero": [], "positive_visible": []})
    for r in calls:
        if not r.get("final") or not scope_filter(r) or not r.get("completion_tokens") or not r.get("content_chars"):
            continue
        st = status(r)
        if st == "zero":
            per[r.get("model")]["zero"].append(r["content_chars"] / r["completion_tokens"])
        elif st == "positive":
            vis = r["completion_tokens"] - r["reasoning_tokens_raw"]
            if vis > 20:
                per[r.get("model")]["positive_visible"].append(r["content_chars"] / vis)
    out = []
    for m, d in sorted(per.items(), key=lambda kv: str(kv[0])):
        out.append({"model": m, "n_zero": len(d["zero"]),
                    "median_chars_per_token_zero": round(statistics.median(d["zero"]), 3) if d["zero"] else None,
                    "p10_chars_per_token_zero": round(sorted(d["zero"])[len(d["zero"]) // 10], 3) if d["zero"] else None,
                    "n_positive": len(d["positive_visible"]),
                    "median_chars_per_visible_token_positive": round(statistics.median(d["positive_visible"]), 3) if d["positive_visible"] else None})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--scan", type=Path, default=OUTDIR / "_work" / "runs-scan")
    ap.add_argument("--out", type=Path, default=OUTDIR / "data")
    a = ap.parse_args()
    repo = a.repo.expanduser().resolve()
    calls, _enc_games = load_calls(a.scan, repo)
    dropped = release_drops(repo)

    def in_release(r):
        if not r.get("paper46"):
            return False
        rule = dropped.get(r.get("run"))
        if not rule:
            return True
        q = r.get("question_id") or ""
        return not (q in rule["questions"] or any(q.startswith(x) for x in rule["letters"] if x))

    # release scope: the paper's 46 sources minus the pilot's dropped questions
    counted = [r for r in calls if r.get("final") and r.get("settled") is not False and in_release(r)]
    by_role = Counter(r["role"] for r in counted)
    judge = [r for r in counted if r["role"] == "evaluator"]
    zero_players = [r for r in counted if r["role"] in ("encoder", "decoder") and status(r) == "zero"]
    ratios = [r["content_chars"] / r["completion_tokens"] for r in zero_players
              if r.get("completion_tokens") and r.get("content_chars")]
    summary = {
        "calls_after_dedupe": len(calls),
        "release": {
            "calls_by_role": {k: by_role[k] for k in ("encoder", "decoder", "evaluator")},
            "judge_models": sorted({f"{r.get('model')}@{r.get('effort')}" for r in judge}),
            "judge_calls_by_status": dict(Counter(status(r) for r in judge)),
            "judge_zero_reported_calls_with_private_text": sum(
                1 for r in judge if status(r) == "zero" and r.get("private_chars", 0) > 0),
            # the next two are checks on writer and reader calls; each is a number of failures, expected 0
            "zero_reported_writer_reader_calls_with_private_text": sum(
                1 for r in zero_players if r.get("private_chars", 0) > 0),
            "zero_reported_writer_reader_calls_below_1.5_chars_per_token": sum(1 for x in ratios if x < 1.5),
            # per model: ratios only, without the number of calls behind each
            "hidden_token_check": [{k: v for k, v in row.items() if k not in ("n_zero", "n_positive")}
                                   for row in hidden_token_check(calls, in_release)],
        },
    }
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "zero_reasoning_summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1)[:6000])


if __name__ == "__main__":
    main()
