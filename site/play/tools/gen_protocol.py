"""Generate the protocol data the browser game uses, byte-exact from the research harness.

    python3 -B site/play/tools/gen_protocol.py --repo ~/UniversalSemanticTunneling

Writes
  site/play/js/harness/protocol-data.js   templates, prompt parts, length rules, the five vocabularies
  site/play/data/benchmark.json           the 45 benchmark targets + E7 with their rubric anchors (base64-wrapped)

The templates are taken through the harness's own load_template (the text before
the "Template notes" line, right-stripped), so the JavaScript fills exactly the
text the Python harness fills. Bear-Eat-Fish v1 gets prompt_name "a word game":
every recorded Bear v1 prompt (all of them in results/) was rendered that way by
the studies' game_for(); games/bear-eat-fish-v1.json itself has no prompt_name.
"""
import argparse
import base64
import json
import os
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _harness_copy import PLAY, copy_harness  # noqa: E402

OFFERED = ["person-do-thing", "thing-do-thing", "bear-eat-fish-v1", "gen-z-v2", "brain-fuck-v1"]
NEUTRAL_TITLE_OVERRIDES = {"bear-eat-fish-v1": "a word game"}
LENGTH_FILES = {
    "full-budget-aim-v1": "encoder_length_full_budget_v1.txt",
    "aim-range-25-v2": "encoder_length_range_25_v2.txt",
    "match-target-range-v3": "encoder_length_match_target_v3.txt",
    "explanation-word-range-v4": "encoder_length_between_v4.txt",
    "count-target-range-v5": "encoder_length_count_target_v5.txt",
}


def git(repo: Path, *args: str) -> str:
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    try:
        return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, env=env,
                              check=True).stdout.strip()
    except Exception as problem:  # the checkout may not be a repository
        return f"unavailable: {problem}"


def wrap(obj) -> dict:
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return {"format": "ust-play-b64-v1",
            "note": "base64 of UTF-8 JSON, so that answers are not readable at a glance. This is not encryption.",
            "data": base64.b64encode(raw).decode("ascii")}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    args = ap.parse_args()
    repo = Path(args.repo).expanduser().resolve()
    work, sources = copy_harness(repo)
    sys.path.insert(0, str(work))
    from pst import prompts, games, questions  # noqa: E402  (imported from the copy)

    parts = prompts.load_parts()
    templates = {role: prompts.load_template(role) for role in ("encoder", "decoder", "evaluator")}
    entry_rules = (work / "evals" / "encoder_entry_rules_v1.txt").read_text(encoding="utf-8").strip()
    length_rules = {name: (work / "evals" / f).read_text(encoding="utf-8").strip() for name, f in LENGTH_FILES.items()}

    vocabularies = {}
    for gid in OFFERED:
        g = games.load_recorded_game(gid)
        entry = {"id": g["id"], "name": g["name"], "version": g.get("version"),
                 "prompt_name": NEUTRAL_TITLE_OVERRIDES.get(gid, g.get("prompt_name", g["name"])),
                 "words": g["words"], "word_units": g.get("word_units"), "about": g.get("about", "")}
        if gid in NEUTRAL_TITLE_OVERRIDES:
            entry["prompt_name_note"] = ("Not in games/bear-eat-fish-v1.json: every recorded Bear v1 prompt was rendered "
                                         "with this neutral title by the studies' game_for() (results/short-encodings-"
                                         "followup-20261118/design.py and later studies).")
        # The harness itself must agree on the word list and its layout.
        assert entry["words"] == g["words"]
        entry["word_list_text"] = games.word_list_text(g)
        assert games.word_table_text(g) == ""
        vocabularies[gid] = entry

    commit = git(repo, "rev-parse", "HEAD")
    dirty = git(repo, "status", "--porcelain", "--", "pst", "evals", "games", "questions")
    meta = {
        "generated_by": "site/play/tools/gen_protocol.py",
        "repo_commit": commit,
        "working_tree_changes_in_harness_dirs": [line for line in dirty.splitlines() if line.strip()],
        "sources_sha256": sources,
        "protocol": {
            "benchmark_prompts": "Final prompts (text of commit 4e3d648; the working tree differs only in template notes and adds the 'question' kind)",
            "budget_rules": sorted(["cap-encouragement-v0", *LENGTH_FILES]),
            "latest_budget_rule": "count-target-range-v5",
        },
    }
    data = {"meta": meta, "templates": templates, "parts": parts, "entry_rules": entry_rules,
            "length_rules": length_rules, "vocabularies": vocabularies, "offered": OFFERED,
            "scores": questions.SCORES}
    out_js = PLAY / "js" / "harness" / "protocol-data.js"
    out_js.parent.mkdir(parents=True, exist_ok=True)
    out_js.write_text(
        "// Generated by site/play/tools/gen_protocol.py from the research harness. Do not edit by hand.\n"
        "// Every string here is byte-exact from evals/, games/ in the checkout named in meta.\n"
        "export const PROTOCOL = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n",
        encoding="utf-8")

    qs = questions.load_questions(include_additions=True)
    bench = {"meta": {"generated_by": "site/play/tools/gen_protocol.py", "repo_commit": commit,
                      "sources_sha256": {k: v for k, v in sources.items() if k.startswith("questions/")},
                      "count": len(qs)},
             "questions": qs}
    out_q = PLAY / "data" / "benchmark.json"
    out_q.parent.mkdir(parents=True, exist_ok=True)
    out_q.write_text(json.dumps(wrap(bench), indent=1) + "\n", encoding="utf-8")
    print(f"wrote {out_js.relative_to(PLAY.parent.parent)} and {out_q.relative_to(PLAY.parent.parent)}: "
          f"{len(qs)} questions, {len(vocabularies)} vocabularies, commit {commit[:12]}")


if __name__ == "__main__":
    main()
