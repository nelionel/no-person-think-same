"""Copy the research harness files this site ports into site/play/tests/_work/harness.

The research checkout is read only: nothing is ever run inside it. Scripts in
this folder copy the few files they need and import them from the copy, with
python3 -B so that no __pycache__ is written anywhere.
"""
import hashlib
import shutil
from pathlib import Path

PLAY = Path(__file__).resolve().parent.parent
WORK = PLAY / "tests" / "_work" / "harness"

PST_FILES = ["__init__.py", "clean.py", "games.py", "parse.py", "prompts.py", "questions.py", "score.py"]
EVAL_FILES = [
    "encoder_prompt_v0.txt", "decoder_prompt_v0.txt", "evaluator_prompt_v0.txt", "prompt_parts_v0.json",
    "encoder_entry_rules_v1.txt", "encoder_length_full_budget_v1.txt", "encoder_length_range_25_v2.txt",
    "encoder_length_match_target_v3.txt", "encoder_length_between_v4.txt", "encoder_length_count_target_v5.txt",
]
GAME_FILES = ["person-do-thing.json", "thing-do-thing.json", "bear-eat-fish.json", "bear-eat-fish-v1.json",
              "brain-fuck-v1.json", "gen-z-v1.json", "gen-z-v2.json"]
QUESTION_FILES = ["proposed_v0.md", "rubric_v0.jsonl", "added_v1.jsonl"]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def copy_harness(repo: Path) -> tuple[Path, dict]:
    """Copy the files into WORK (fresh) and return (WORK, {relative path: sha256 of the source file})."""
    repo = Path(repo).expanduser().resolve()
    if WORK.exists():
        shutil.rmtree(WORK)
    sources = {}
    for folder, names in (("pst", PST_FILES), ("evals", EVAL_FILES), ("games", GAME_FILES), ("questions", QUESTION_FILES)):
        (WORK / folder).mkdir(parents=True, exist_ok=True)
        for name in names:
            src = repo / folder / name
            shutil.copyfile(src, WORK / folder / name)
            sources[f"{folder}/{name}"] = sha256_file(src)
    return WORK, sources
