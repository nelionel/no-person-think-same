"""Tests for what v0.1 added to pst/run.py.

The pilot's config and plan, the plan files and the manifest, running in
parallel within the limits per model, blocks, the provenance fields of a row,
responses.jsonl, and replies that are filtered, cut short or unreadable.

Nothing here touches the network or reads a real key: the client is the
harness's FakeClient, with a script where a test needs a special reply. Git
and OpenRouter's model list are stood in for.
"""
import hashlib
import json
import random
import socket
import sys
import threading
import time
import types
from collections import Counter
from pathlib import Path

import pytest

from pst import openrouter, provenance, run
from pst.openrouter import FakeClient, which_prompt
from pst.questions import load_questions

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODELS = json.loads((PROJECT_ROOT / "configs" / "models_v0.json").read_text(encoding="utf-8"))
EVALUATOR = MODELS["evaluator"]
QUESTION_IDS = [question["id"] for question in load_questions()]
PILOT = json.loads((PROJECT_ROOT / "configs" / "pilot_v0.json").read_text(encoding="utf-8"))

LUNA = "openai/gpt-6-luna"
HAIKU = "anthropic/claude-haiku-5.5"
LUNA56 = "openai/gpt-5.6-luna"
HAIKU45 = "anthropic/claude-haiku-4.5"


def players(*models):
    return [{"model": model, "effort": "low"} for model in models]


# The pilot's shape in small: 4 players, 6 questions, 24 encodings, 12 games in 3 blocks of 4.
SMALL = {
    "seed": 11,
    "versions": ["person-do-thing"],
    "questions": ["A3", "B2", "C4", "D2", "E6", "G1"],
    "players": players(LUNA, HAIKU, LUNA56, HAIKU45),
    "n_encodings": "all",
    "decodings_per_player": 3,
    "max_tokens": 8000,
    "evaluator_max_tokens": 6000,
}

FAKE_COMMIT = "c0ffee" + "0" * 34
SNAPSHOTS = []               # the model ids of every fetch of OpenRouter's model list a test asked for


def clean_git(root=None) -> dict:
    """What provenance.git_info says of a repository with nothing changed."""
    return {"is_repo": True, "commit": FAKE_COMMIT, "branch": "main", "dirty": False, "untracked": [], "error": None}


def fake_snapshot(model_ids, transport=None, timeout_s=30) -> dict:
    """Stands in for provenance.fetch_models_snapshot: the same shape, no network."""
    SNAPSHOTS.append(list(model_ids))
    return {"source": provenance.MODELS_URL, "fetched": "2026-11-16T00:00:00Z", "ok": True, "error": None,
            "models": {model_id: {"id": model_id} for model_id in model_ids}, "missing": []}


@pytest.fixture(autouse=True)
def sealed_off(monkeypatch, tmp_path):
    """No test may see a real key, reach the network, or write into the project's runs folder."""
    monkeypatch.delenv(openrouter.KEY_NAME, raising=False)
    monkeypatch.setattr(openrouter, "ENV_FILE", tmp_path / "no-such.env")

    def no_network(*args, **kwargs):
        raise AssertionError("a test tried to use the network")

    monkeypatch.setattr(socket.socket, "connect", no_network)
    monkeypatch.setattr(socket, "getaddrinfo", no_network)
    monkeypatch.setattr(run, "RUNS_DIR", tmp_path / "runs")
    # The manifest's view of the code: a clean commit, whatever this repository looks like today.
    monkeypatch.setattr(provenance, "git_info", clean_git)
    monkeypatch.setattr(provenance, "git_diff", lambda root=None: "")
    monkeypatch.setattr(provenance, "fetch_models_snapshot", fake_snapshot)
    SNAPSHOTS.clear()


# ---------------------------------------------------------------- helpers

def quiet(line):
    pass


def make_run(name="dry-test", config=SMALL, **changes) -> Path:
    """Plan a run in the temporary runs folder and return its folder."""
    run_dir = run.RUNS_DIR / name
    run.write_plan(run_dir, {**config, **changes})
    return run_dir


def go(run_dir, client, **options):
    options.setdefault("dry_run", True)
    options.setdefault("echo", quiet)
    return run.go(run_dir, client, **options)


def lines_of(path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def log(run_dir, stage) -> list[dict]:
    return lines_of(run_dir / run.LOG_FILES[stage])


def good(run_dir, stage) -> dict[str, dict]:
    """key -> the newest row with no error, as a reader of the logs is told to take it."""
    return {row[run.KEY[stage]]: row for row in log(run_dir, stage) if row["error"] is None}


def manifest_of(run_dir) -> dict:
    return json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))


def name_of(player) -> str:
    return f"{player['model']}@{player['effort']}"


def failures_line(run_dir, model, stage) -> list[str]:
    """The cells of one line of status's second table: failures by reason, words struck, dollars per call."""
    table = run.status_text(run_dir).split("Rows without a result by reason")[1].splitlines()
    assert table[1].split()[:7] == ["model", "stage", "rows", *run.FAIL_REASONS]
    return next(line.split() for line in table if line.startswith(model + " ") and line.split()[1] == stage)


def sha256_of(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Script:
    """A script for FakeClient that keeps every call it sees and answers some of them specially.

    `rules` maps "encoder", "decoder" or "evaluator" to a function (model, n)
    -> None for the fake's normal reply, or the dict FakeClient's script may
    return. n counts the calls of that kind to that model, from 1.
    """

    def __init__(self, **rules):
        self.rules = rules
        self.made = []               # (which prompt, model, when it came), in the order the calls came
        self._lock = threading.Lock()

    def __call__(self, model, prompt, effort):
        kind = which_prompt(prompt)
        with self._lock:
            self.made.append((kind, model, time.monotonic()))
            n = sum(1 for call in self.made if call[:2] == (kind, model))
        rule = self.rules.get(kind)
        return rule(model, n) if rule else None

    def count(self, kind, model=None) -> int:
        return sum(1 for made_kind, made_model, _when in self.made
                   if made_kind == kind and model in (None, made_model))


class Timed(FakeClient):
    """FakeClient whose calls take a short random time. It notes when each began and ended,

    and the most calls it ever had in flight at once: for each model as a
    player, for each model as the evaluator, and in all.
    """

    def __init__(self, models_config, longest_s=0.004, seed=0):
        super().__init__(models_config)
        self.longest_s = longest_s
        self.spans = []              # (which prompt, model, began, ended)
        self.most = Counter()        # (role, model) -> the most calls in flight at once; ("all", None) for all
        self._in_flight = Counter()
        self._random = random.Random(seed)
        self._guard = threading.Lock()

    def chat(self, model, prompt, effort, max_tokens, json_mode=True, timeout_s=300):
        kind = which_prompt(prompt)
        lanes = [("evaluator" if kind == "evaluator" else "player", model), ("all", None)]
        with self._guard:
            pause = self._random.uniform(0.0005, self.longest_s)
            for lane in lanes:
                self._in_flight[lane] += 1
                self.most[lane] = max(self.most[lane], self._in_flight[lane])
        began = time.monotonic()
        try:
            time.sleep(pause)
            return super().chat(model, prompt, effort, max_tokens, json_mode, timeout_s)
        finally:
            with self._guard:
                for lane in lanes:
                    self._in_flight[lane] -= 1
                self.spans.append((kind, model, began, time.monotonic()))


# ---------------------------------------------------------------- the config

def test_the_pilot_config_is_the_one_asked_for():
    assert PILOT == {
        "seed": 20261116,
        "versions": ["person-do-thing"],
        "questions": "all",
        "players": {"efforts": ["low"]},
        "n_encodings": "all",
        "decodings_per_player": 25,
        "max_tokens": 8000,
        "evaluator_max_tokens": 6000,
    }


def test_players_by_effort_are_every_model_at_those_of_its_levels():
    base = {**SMALL, "questions": "all"}
    low, _ = run.check_config({**base, "players": {"efforts": ["low"]}}, MODELS, QUESTION_IDS)
    # A model whose "efforts" is empty (the four added for the coverage round) plays only where a config names it.
    assert low == [{"model": entry["id"], "effort": "low"} for entry in MODELS["models"] if "low" in entry["efforts"]]
    assert len(low) == 23

    # A model that lacks a level is left out for that level: Kimi has no "medium".
    medium, _ = run.check_config({**base, "players": {"efforts": ["medium"]}}, MODELS, QUESTION_IDS)
    assert len(medium) == 22 and "moonshotai/kimi-k3.1-pro" not in {player["model"] for player in medium}
    both, _ = run.check_config({**base, "players": {"efforts": ["low", "medium"]}}, MODELS, QUESTION_IDS)
    assert len(both) == 45 and len({name_of(player) for player in both}) == 45
    assert both == run.check_config({**base, "players": "all"}, MODELS, QUESTION_IDS)[0]


@pytest.mark.parametrize("change, said", [
    ({"players": {"efforts": []}}, "efforts"),
    ({"players": {"efforts": ["lowest"]}}, "lowest"),
    ({"players": {"efforts": ["low", "low"]}}, "more than once"),
    ({"players": {"efforts": ["max"]}}, "no model"),
    ({"players": {"levels": ["low"]}}, "efforts"),
    ({"n_encodings": 24}, 'needs "n_encodings": "all"'),
    ({"decoders_per_encoding": 1}, "exactly one of the three"),
    ({"decodings_per_player": 0}, "decodings_per_player"),
    ({"decodings_per_player": 2.5}, "decodings_per_player"),
    ({"decodings_per_player": 7}, "only 6 to decode"),               # 1 version x 6 questions
    ({"players": players(LUNA)}, "at least 2 players"),
    ({"seed": -1}, "seed"),
])
def test_a_pilot_config_that_cannot_be_planned_is_refused_with_the_reason(change, said):
    with pytest.raises(run.RunError, match=said):
        run.build_plan({**SMALL, **change})


# ---------------------------------------------------------------- the pilot's plan

def test_the_pilot_plan_has_23_players_1035_encodings_and_575_games():
    plan = run.build_plan(PILOT)
    games, encodings = plan["games"], plan["encodings"]
    everyone = [{"model": entry["id"], "effort": "low"} for entry in MODELS["models"] if "low" in entry["efforts"]]
    names = [name_of(player) for player in everyone]
    assert len(names) == 23

    # Every player encodes every question once, whether or not anyone decodes it.
    assert len(encodings) == 1035 == 23 * 45
    assert {(row["question_id"], name_of(row["encoder"])) for row in encodings} == {
        (qid, name) for qid in QUESTION_IDS for name in names}
    for row in encodings:
        assert list(row) == ["encoding_id", "version", "question_id", "encoder", "games"]
        assert row["encoding_id"] == f"person-do-thing|{row['question_id']}|{name_of(row['encoder'])}"

    assert len(games) == 575 == 23 * 25
    assert Counter(name_of(game["decoder"]) for game in games) == {name: 25 for name in names}
    assert Counter(name_of(game["encoder"]) for game in games) == {name: 25 for name in names}
    assert all(game["encoder"] != game["decoder"] and game["self_play"] is False for game in games)
    assert len({game["game_id"] for game in games}) == 575            # no decoder gets the same encoding twice
    assert len({game["encoding_id"] for game in games}) == 575        # and no encoding is decoded twice

    # The encodings say how many games read them.
    readers = Counter(game["encoding_id"] for game in games)
    assert all(row["games"] == readers.get(row["encoding_id"], 0) for row in encodings)
    assert Counter(row["games"] for row in encodings) == {1: 575, 0: 460}

    # The games come in 25 blocks of 23: in each, every player decodes once and is decoded once.
    for order, game in enumerate(games):
        assert list(game) == list(run.PLAN_FIELDS)
        assert game["order"] == order and game["block"] == order // 23
        assert game["game_id"] == f"{game['encoding_id']}|{name_of(game['decoder'])}"
    for block in range(25):
        in_block = [game for game in games if game["block"] == block]
        assert sorted(name_of(game["decoder"]) for game in in_block) == sorted(names)
        assert sorted(name_of(game["encoder"]) for game in in_block) == sorted(names)


def test_the_same_seed_gives_the_same_pilot_plan_and_another_seed_another():
    plan = run.build_plan(PILOT)
    assert run.build_plan(dict(PILOT)) == plan
    other = run.build_plan({**PILOT, "seed": 20261117})
    assert other["games"] != plan["games"]
    # The encodings are the whole grid either way; which of them are read differs.
    assert [row["encoding_id"] for row in other["encodings"]] == [row["encoding_id"] for row in plan["encodings"]]


def test_build_plan_writes_nothing():
    run.build_plan(SMALL)
    assert not run.RUNS_DIR.exists()


# ---------------------------------------------------------------- the plan files and the manifest

def test_plan_writes_the_plan_files_and_the_manifest(tmp_path, capsys):
    config_file = tmp_path / "small.json"
    config_file.write_text(json.dumps(SMALL), encoding="utf-8")
    assert run.main(["plan", "--config", str(config_file), "--run", "dry-files"]) == 0
    out = capsys.readouterr().out
    assert "12 games on 24 encodings, 4 players taking part" in out
    assert "12 of the encodings are read by no game" in out and "3 blocks" in out

    run_dir = run.RUNS_DIR / "dry-files"
    plan = run.build_plan(SMALL)
    assert lines_of(run_dir / "plan.jsonl") == plan["games"]
    assert lines_of(run_dir / "plan_encodings.jsonl") == plan["encodings"]
    assert json.loads((run_dir / "config.json").read_text()) == SMALL

    manifest = manifest_of(run_dir)
    assert manifest["run"] == "dry-files" and manifest["seed"] == 11 and manifest["config"] == SMALL
    assert manifest["config_file"]["sha256"] == sha256_of(config_file)
    assert manifest["plan"] == {
        "sampler": "pilot_plan", "games": 12, "encodings": 24,
        "plan_sha256": sha256_of(run_dir / "plan.jsonl"),
        "plan_encodings_sha256": sha256_of(run_dir / "plan_encodings.jsonl"),
    }
    # The sha256 of every file the run depends on, and the code's commit.
    for name in ("pst/run.py", "pst/sample.py", "configs/models_v0.json", "games/person-do-thing.json",
                 "questions/rubric_v0.jsonl", "evals/prompt_parts_v0.json"):
        assert manifest["files"][name] == sha256_of(PROJECT_ROOT / name)
    assert manifest["code"]["commit"] == FAKE_COMMIT and manifest["code"]["dirty"] is False
    assert set(manifest["environment"]) >= {"python", "platform", "httpx"}

    # The plan command is the manifest's first entry.
    (entry,) = manifest["invocations"]
    assert (entry["n"], entry["command"], entry["outcome"]) == (1, "plan", "finished")
    assert entry["argv"] == ["pst.run", "plan", "--config", str(config_file), "--run", "dry-files"]
    assert entry["counts"] == {"games": 12, "encodings": 24} and entry["usd"] == 0.0


def test_the_manifest_gets_one_entry_for_every_plan_and_go(tmp_path, capsys):
    config_file = tmp_path / "small.json"
    config_file.write_text(json.dumps(SMALL), encoding="utf-8")
    run.main(["plan", "--config", str(config_file), "--run", "dry-entries"])
    assert run.main(["go", "--run", "dry-entries", "--dry-run", "--blocks", "1", "--workers", "8",
                     "--per-model", "2", "--evaluator-parallel", "3"]) == 0
    assert run.main(["go", "--run", "dry-entries", "--dry-run"]) == 0
    capsys.readouterr()
    run_dir = run.RUNS_DIR / "dry-entries"

    manifest = manifest_of(run_dir)
    first, second, third = manifest["invocations"]
    assert [entry["n"] for entry in manifest["invocations"]] == [1, 2, 3]
    assert [entry["command"] for entry in manifest["invocations"]] == ["plan", "go", "go"]
    assert all(entry["outcome"] == "finished" and entry["ended"] for entry in manifest["invocations"])

    assert second["argv"][1:] == ["go", "--run", "dry-entries", "--dry-run", "--blocks", "1", "--workers", "8",
                                  "--per-model", "2", "--evaluator-parallel", "3"]
    assert (second["workers"], second["dry_run"], second["max_usd"]) == (8, True, None)
    assert second["options"] == {"stage": "all", "per_model": 2, "evaluator_parallel": 3, "blocks": 1}
    assert second["counts"] == {
        "calls": 12, "failed_rows": 0, "all_done": True,                 # 4 games: 4 encodings, 4 decodings, 4 scores
        "left": {"encode": 20, "decode": 8, "evaluate": 8},
        "left_asked": {"encode": 0, "decode": 0, "evaluate": 0},
    }
    assert second["usd"] == 0.0 and second["usd_run_total"] == 0.0
    assert third["options"]["blocks"] is None and third["workers"] == run.DEFAULT_WORKERS == 32
    assert third["counts"]["calls"] == 36 and third["counts"]["left"] == {"encode": 0, "decode": 0, "evaluate": 0}

    # Every row says which go wrote it.
    by_go = Counter(row["invocation"] for stage in run.STAGES for row in log(run_dir, stage))
    assert by_go == {2: 12, 3: 36}

    # A new plan over the old one keeps the entries, so the numbers stay unique.
    assert run.main(["plan", "--config", str(config_file), "--run", "dry-entries", "--force"]) == 0
    assert run.main(["go", "--run", "dry-entries", "--dry-run"]) == 0
    assert [(entry["n"], entry["command"]) for entry in manifest_of(run_dir)["invocations"]] == [
        (1, "plan"), (2, "go"), (3, "go"), (4, "plan"), (5, "go")]


def test_a_dirty_tree_is_named_in_every_row_and_its_diff_is_kept(monkeypatch):
    dirty = dict(clean_git(), dirty=True)
    monkeypatch.setattr(provenance, "git_info", lambda root=None: dict(dirty))
    monkeypatch.setattr(provenance, "git_diff", lambda root=None: "diff --git a/pst/run.py b/pst/run.py\n+a change\n")
    run_dir = make_run()
    said = []
    go(run_dir, FakeClient(MODELS), blocks=1, echo=said.append)

    manifest = manifest_of(run_dir)
    assert manifest["code_diffs"] == ["code_diff_1.patch", "code_diff_2.patch"]
    assert [entry["code_diff"] for entry in manifest["invocations"]] == ["code_diff_1.patch", "code_diff_2.patch"]
    for name in manifest["code_diffs"]:
        assert (run_dir / name).read_text() == "diff --git a/pst/run.py b/pst/run.py\n+a change\n"
    assert any("code_diff_2.patch" in line for line in said)
    rows = [row for stage in run.STAGES for row in log(run_dir, stage)]
    assert len(rows) == 12 and all(row["harness_version"] == FAKE_COMMIT + "+dirty" for row in rows)


def test_a_folder_that_is_not_a_git_repository_is_a_warning_not_a_failure(monkeypatch):
    no_git = {"is_repo": False, "commit": None, "branch": None, "dirty": None, "untracked": [],
              "error": "not a git repository"}
    monkeypatch.setattr(provenance, "git_info", lambda root=None: dict(no_git))
    run_dir = make_run()
    said = []
    assert go(run_dir, FakeClient(MODELS), blocks=1, echo=said.append)["finished"]
    assert any(line.startswith("Warning:") and "not a git repository" in line for line in said)
    assert manifest_of(run_dir)["code"]["is_repo"] is False
    assert all(row["harness_version"] == "no-git" for row in log(run_dir, "encode"))


def test_go_refuses_a_plan_that_is_not_the_one_in_the_manifest(capsys):
    run_dir = make_run()
    client = FakeClient(MODELS)
    with open(run_dir / "plan.jsonl", "a", encoding="utf-8") as handle:
        handle.write(json.dumps(run.read_plan(run_dir)[0]) + "\n")
    with pytest.raises(run.RunError, match="not the file manifest.json describes"):
        go(run_dir, client)

    (run_dir / "manifest.json").unlink()
    with pytest.raises(run.RunError, match="older harness"):
        go(run_dir, client)
    assert run.main(["go", "--run", "dry-test", "--dry-run"]) == 2
    assert "plan --force" in capsys.readouterr().err
    assert client.calls == 0 and log(run_dir, "encode") == []


def test_the_model_list_is_fetched_at_the_first_go_that_is_not_a_dry_run(monkeypatch):
    run_dir = make_run("paid-snapshot")
    client = FakeClient(MODELS, script=lambda model, prompt, effort: {"cost": 0.001})
    go(run_dir, client, max_usd=5.0, dry_run=False, blocks=1)
    snapshot = json.loads((run_dir / "openrouter_models.json").read_text())
    used = sorted({LUNA, HAIKU, LUNA56, HAIKU45, EVALUATOR["model"]})
    assert SNAPSHOTS == [used]                                        # every model of the run, the evaluator included
    assert snapshot["ok"] is True and sorted(snapshot["models"]) == used

    go(run_dir, client, max_usd=5.0, dry_run=False, blocks=2)          # it is there: not fetched again
    assert len(SNAPSHOTS) == 1

    # A fetch that fails is recorded, the run goes on, and the next go tries again.
    other = make_run("paid-snapshot-2")
    failed = {"source": provenance.MODELS_URL, "fetched": "2026-11-16T00:00:00Z", "ok": False,
              "error": "ConnectError: no route", "models": {}, "missing": []}
    monkeypatch.setattr(provenance, "fetch_models_snapshot", lambda model_ids: dict(failed))
    said = []
    summary = go(other, client, max_usd=5.0, dry_run=False, blocks=1, echo=said.append)
    assert summary["finished"] and any("could not be fetched" in line for line in said)
    assert json.loads((other / "openrouter_models.json").read_text())["ok"] is False
    monkeypatch.setattr(provenance, "fetch_models_snapshot", fake_snapshot)
    go(other, client, max_usd=5.0, dry_run=False, blocks=2)
    assert json.loads((other / "openrouter_models.json").read_text())["ok"] is True


# ---------------------------------------------------------------- running the pilot

def test_a_dry_pilot_finishes_within_the_limits_and_its_stages_overlap():
    run_dir = make_run("dry-pilot", config=PILOT)
    client = Timed(MODELS)
    summary = go(run_dir, client, workers=64, per_model=2, evaluator_parallel=3)
    assert summary["finished"] and summary["failed_rows"] == 0
    assert summary["calls"] == client.calls == 1035 + 575 + 575
    assert summary["left"] == {"encode": 0, "decode": 0, "evaluate": 0}

    # Every game has all three rows, each once.
    plan = run.read_plan(run_dir)
    assert len(log(run_dir, "encode")) == len(good(run_dir, "encode")) == 1035
    for stage in ("decode", "evaluate"):
        assert len(log(run_dir, stage)) == 575
        assert set(good(run_dir, stage)) == {game["game_id"] for game in plan}
    encodings = good(run_dir, "encode")
    assert all(game["encoding_id"] in encodings for game in plan)
    assert all(row["score"] is not None for row in log(run_dir, "evaluate"))

    # One pool for all stages: decodings and evaluations began before the last encoding ended.
    began = {kind: min(span[2] for span in client.spans if span[0] == kind) for kind in ("decoder", "evaluator")}
    last_encoding_ended = max(span[3] for span in client.spans if span[0] == "encoder")
    assert began["decoder"] < last_encoding_ended and began["evaluator"] < last_encoding_ended
    # And the encodings nobody reads came last: every decoding had begun before the last 400 encodings ended.
    encoding_ends = sorted(span[3] for span in client.spans if span[0] == "encoder")
    assert max(span[2] for span in client.spans if span[0] == "decoder") < encoding_ends[-1]

    # --per-model, --evaluator-parallel and --workers were never exceeded, and the first two were reached.
    as_player = {model: most for (role, model), most in client.most.items() if role == "player"}
    assert len(as_player) == 23 and max(as_player.values()) == 2
    assert client.most[("evaluator", EVALUATOR["model"])] <= 3
    assert client.most[("evaluator", EVALUATOR["model"])] >= 2
    assert client.most[("all", None)] <= 64


def test_blocks_2_plays_exactly_the_46_games_of_the_first_two_blocks():
    run_dir = make_run("dry-pilot", config=PILOT)
    plan = run.read_plan(run_dir)
    first_two = [game for game in plan if game["block"] < 2]
    assert len(first_two) == 46

    client = FakeClient(MODELS)
    said = []
    summary = go(run_dir, client, blocks=2, echo=said.append)
    assert summary["finished"] and summary["calls"] == client.calls == 3 * 46
    assert set(good(run_dir, "decode")) == set(good(run_dir, "evaluate")) == {game["game_id"] for game in first_two}
    # Only the encodings those games read were made: none of the others, read or unread.
    assert set(good(run_dir, "encode")) == {game["encoding_id"] for game in first_two}
    assert len(log(run_dir, "encode")) == 46
    assert all(row["block"] in (0, 1) for stage in ("decode", "evaluate") for row in log(run_dir, stage))
    assert summary["left"] == {"encode": 1035 - 46, "decode": 529, "evaluate": 529}
    assert summary["left_asked"] == {"encode": 0, "decode": 0, "evaluate": 0}
    assert "Finished everything of the first 2 blocks." in said

    # Still balanced: every player has decoded twice and been decoded twice.
    assert set(Counter(row["decoder"]["model"] for row in log(run_dir, "decode")).values()) == {2}
    assert set(Counter(row["encoder"]["model"] for row in log(run_dir, "decode")).values()) == {2}

    # The same blocks again: nothing to do. Without --blocks: the rest of the plan.
    assert go(run_dir, client, blocks=2)["calls"] == 0
    summary = go(run_dir, client)
    assert summary["finished"] and summary["calls"] == 1035 + 575 + 575 - 3 * 46
    assert summary["left"] == {"encode": 0, "decode": 0, "evaluate": 0}


def test_blocks_needs_a_plan_made_in_blocks():
    old_style = {**SMALL, "n_encodings": 6, "decoders_per_encoding": 1}
    del old_style["decodings_per_player"]
    run_dir = make_run(config=old_style)
    with pytest.raises(run.RunError, match="--blocks needs a plan made in blocks"):
        go(run_dir, FakeClient(MODELS), blocks=1)
    with pytest.raises(run.RunError, match="--blocks must be 1 or more"):
        go(make_run("dry-other"), FakeClient(MODELS), blocks=0)
    for option in ("workers", "per_model", "evaluator_parallel"):
        with pytest.raises(run.RunError, match="must be 1 or more"):
            go(run.RUNS_DIR / "dry-other", FakeClient(MODELS), **{option: 0})


def test_encodings_that_a_game_needs_are_launched_first_in_the_order_of_the_games():
    run_dir = make_run()
    plan = run.read_plan(run_dir)
    needed = [game["encoding_id"] for game in plan]
    unread = [row["encoding_id"] for row in lines_of(run_dir / "plan_encodings.jsonl") if row["games"] == 0]
    assert len(needed) == len(unread) == 12

    # One worker, so that the log shows the order of launching.
    go(run_dir, FakeClient(MODELS), stage="encode", workers=1)
    assert [row["encoding_id"] for row in log(run_dir, "encode")] == needed + unread

    # With all stages, a game is finished before the next encoding is asked for, and the unread come last.
    other = make_run("dry-order")
    script = Script()
    go(other, FakeClient(MODELS, script=script), workers=1)
    kinds = [kind for kind, _model, _when in script.made]
    assert kinds == ["encoder", "decoder", "evaluator"] * 12 + ["encoder"] * 12
    assert [row["encoding_id"] for row in log(other, "encode")] == needed + unread
    assert [row["order"] for row in log(other, "decode")] == list(range(12))


# ---------------------------------------------------------------- what a row records

def test_every_row_carries_its_provenance_and_every_call_has_its_reply_body():
    run_dir = make_run()
    # One decoder's first reply cannot be read, so that one row stands for two calls.
    script = Script(decoder=lambda model, n: {"text": "Sure! Here it is."} if model == HAIKU and n == 1 else None)
    client = FakeClient(MODELS, script=script)
    summary = go(run_dir, client)
    assert summary["finished"] and client.calls == 24 + 12 + 12 + 1

    plan = {game["game_id"]: game for game in run.read_plan(run_dir)}
    rows = [row for stage in run.STAGES for row in log(run_dir, stage)]
    assert len(rows) == 48
    assert len({row["row_id"] for row in rows}) == 48                 # unique within the run
    for row in rows:
        stage, invocation, counter = row["row_id"].split("-")
        assert stage == row["stage"] and int(invocation) == row["invocation"] == 2
        assert len(counter) == 6 and counter.isdigit()
        assert row["harness_version"] == FAKE_COMMIT and row["fail_reason"] is None
        if stage != "encode":
            game = plan[row["game_id"]]
            assert (row["block"], row["order"]) == (game["block"], game["order"])
            assert row["block"] == row["order"] // 4

        # What the client said of the last call: the request without the prompt's text, the tries, the reply's marks.
        assert row["request"]["messages"] == [{"role": "user", "content_sha256": row["prompt_sha256"]}]
        assert row["request"]["model"] == row[run.ROLE[stage]]["model"]
        assert row["request"]["max_tokens"] == row["max_tokens"]
        assert [attempt["n"] for attempt in row["tries"]] == [1] and row["tries"][0]["status"] == 200
        assert row["tries"][0]["response_id"] == row["response_id"]
        assert (row["provider"], row["native_finish_reason"], row["refusal"]) == ("fake", "stop", None)
        assert row["created"] == openrouter.FAKE_CREATED and "system_fingerprint" in row
        assert "body" not in row                                       # the whole reply is in responses.jsonl

    # The row with two calls keeps the same fields for the first one.
    (twice,) = [row for row in rows if row["calls"] == 2]
    assert twice["stage"] == "decode" and twice["decoder"]["model"] == HAIKU and twice["guess"]
    first = twice["first_try"]
    assert first["raw"] == "Sure! Here it is." and first["parse_error"] and twice["parse_error"] is None
    for field in ("request", "tries", "provider", "native_finish_reason", "created", "system_fingerprint",
                  "refusal", "usage", "finish_reason", "response_id", "http_status"):
        assert field in first
    assert first["request"] == twice["request"] and first["finish_reason"] == "stop"
    assert all(row["first_try"] is None for row in rows if row["calls"] == 1)

    # responses.jsonl: one line per call, named by row and try, with the same response_id and the whole body.
    responses = lines_of(run_dir / "responses.jsonl")
    assert len(responses) == client.calls == 49
    by_call = {(line["row_id"], line["try"]): line for line in responses}
    assert len(by_call) == 49
    for row in rows:
        last = by_call[(row["row_id"], row["calls"])]
        assert list(last) == ["row_id", "stage", "try", "response_id", "body"]
        assert last["stage"] == row["stage"] and last["response_id"] == row["response_id"] == last["body"]["id"]
        assert last["body"]["choices"][0]["message"]["content"] == row["raw"]
        if row["calls"] == 2:
            earlier = by_call[(row["row_id"], 1)]
            assert earlier["response_id"] == row["first_try"]["response_id"]
            assert earlier["body"]["choices"][0]["message"]["content"] == "Sure! Here it is."


def test_rows_that_need_no_call_carry_the_same_fields_with_nothing_in_them():
    run_dir = make_run(questions=["A3"], decodings_per_player=1)
    # Every decoder guesses the secret itself, so a program gives the score and the evaluator is not called.
    script = Script(decoder=lambda model, n: {"text": json.dumps({"guess": "Occam's razor", "reasoning": "It is."})})
    client = FakeClient(MODELS, script=script)
    go(run_dir, client)
    rows = log(run_dir, "evaluate")
    assert len(rows) == 4 and script.count("evaluator") == 0
    for row in rows:
        assert (row["calls"], row["score"], row["method"], row["cause"]) == (0, 3.0, "exact", None)
        assert row["row_id"].startswith("evaluate-2-") and row["invocation"] == 2
        assert row["request"] is None and row["tries"] == [] and row["provider"] is None
        assert row["fail_reason"] is None and row["first_try"] is None and row["error"] is None
    assert not any(line["stage"] == "evaluate" for line in lines_of(run_dir / "responses.jsonl"))


# ---------------------------------------------------------------- replies that are filtered, cut short, unreadable

REFUSAL = "The provider declined to answer."


@pytest.mark.parametrize("finish_reason", ["content_filter", "length"])
def test_a_filtered_or_cut_encoding_is_asked_for_once_and_its_games_score_0(finish_reason):
    blocked = {"finish_reason": finish_reason, "refusal": REFUSAL if finish_reason == "content_filter" else None}
    script = Script(encoder=lambda model, n: dict(blocked) if model == HAIKU else None)
    run_dir = make_run()
    client = FakeClient(MODELS, script=script)
    summary = go(run_dir, client)
    assert summary["finished"] and summary["failed_rows"] == 0

    plan = run.read_plan(run_dir)
    lost = [row for row in log(run_dir, "encode") if row["encoder"]["model"] == HAIKU]
    assert len(lost) == 6 and script.count("encoder", HAIKU) == 6     # exactly one call each: no second try
    for row in lost:
        assert row["calls"] == 1 and row["first_try"] is None
        assert row["fail_reason"] == row["finish_reason"] == finish_reason
        assert row["error"] is None                                    # it settles: the next go does not ask again
        assert row["explanation"] is None and row["clean"] is None and row["raw"] == ""
        assert row["parse_error"] == "the reply is empty"
        if finish_reason == "content_filter":
            assert row["refusal"] == REFUSAL and row["native_finish_reason"] == "refusal"
    assert all(row["fail_reason"] is None for row in log(run_dir, "encode") if row["encoder"]["model"] != HAIKU)

    # Its games: no decoder is called, the game scores 0, and the evaluation says why.
    games = [game for game in plan if game["encoder"]["model"] == HAIKU]
    assert len(games) == 3
    decodings, evaluations = good(run_dir, "decode"), good(run_dir, "evaluate")
    for game in games:
        decoding = decodings[game["game_id"]]
        assert decoding["skipped"] is True and decoding["skip_reason"] == "encoding_unreadable"
        assert decoding["calls"] == 0 and decoding["fail_reason"] is None
        score = evaluations[game["game_id"]]
        assert (score["score"], score["method"], score["cause"]) == (0.0, "no_explanation", finish_reason)
        assert score["calls"] == 0 and score["error"] is None
    assert script.count("decoder") == 9 and script.count("evaluator") == 9
    assert all(evaluations[game["game_id"]]["cause"] is None for game in plan if game not in games)

    assert go(run_dir, client)["calls"] == 0
    # status counts them by reason, for the model and the stage they happened at.
    reasons = dict(zip(run.FAIL_REASONS, failures_line(run_dir, HAIKU, "encode")[3:7]))
    assert reasons == {**{reason: "0" for reason in run.FAIL_REASONS}, finish_reason: "6"}
    assert failures_line(run_dir, LUNA, "encode")[2:7] == ["6", "0", "0", "0", "0"]


@pytest.mark.parametrize("finish_reason", ["content_filter", "length"])
def test_a_filtered_or_cut_decoding_is_asked_for_once_and_scores_0(finish_reason):
    blocked = {"finish_reason": finish_reason, "refusal": REFUSAL if finish_reason == "content_filter" else None}
    script = Script(decoder=lambda model, n: dict(blocked) if model == LUNA else None)
    run_dir = make_run()
    client = FakeClient(MODELS, script=script)
    summary = go(run_dir, client)
    assert summary["finished"] and summary["failed_rows"] == 0

    lost = [row for row in log(run_dir, "decode") if row["decoder"]["model"] == LUNA]
    assert len(lost) == 3 and script.count("decoder", LUNA) == 3      # exactly one call each
    evaluations = good(run_dir, "evaluate")
    for row in lost:
        assert row["calls"] == 1 and row["first_try"] is None and row["skipped"] is False
        assert row["fail_reason"] == row["finish_reason"] == finish_reason
        assert row["guess"] is None and row["error"] is None
        score = evaluations[row["game_id"]]
        assert (score["score"], score["method"], score["cause"]) == (0.0, "no_guess", finish_reason)
        assert score["calls"] == 0
    assert script.count("evaluator") == 9
    assert Counter(row["cause"] for row in evaluations.values()) == {None: 9, finish_reason: 3}

    # Each of those calls has its reply body on file, refusal and all.
    by_row = {line["row_id"]: line for line in lines_of(run_dir / "responses.jsonl")}
    for row in lost:
        choice = by_row[row["row_id"]]["body"]["choices"][0]
        assert choice["finish_reason"] == finish_reason and choice["message"]["refusal"] == blocked["refusal"]
    assert go(run_dir, client)["calls"] == 0


def test_an_unreadable_reply_that_ended_normally_is_asked_for_twice():
    script = Script(decoder=lambda model, n: {"text": "I would rather not say."} if model == LUNA else None)
    run_dir = make_run()
    client = FakeClient(MODELS, script=script)
    summary = go(run_dir, client)
    assert summary["finished"]

    lost = [row for row in log(run_dir, "decode") if row["decoder"]["model"] == LUNA]
    assert len(lost) == 3 and script.count("decoder", LUNA) == 6      # two calls each
    for row in lost:
        assert row["calls"] == 2 and row["fail_reason"] == "unreadable" and row["finish_reason"] == "stop"
        assert row["guess"] is None and row["error"] is None
        assert row["first_try"]["raw"] == "I would rather not say."
        score = good(run_dir, "evaluate")[row["game_id"]]
        assert (score["score"], score["method"], score["cause"]) == (0.0, "no_guess", "unreadable")
    tries = Counter(line["try"] for line in lines_of(run_dir / "responses.jsonl") if line["stage"] == "decode")
    assert tries == {1: 12, 2: 3}

    # A reply with no finish reason and no text at all did not end normally: one call, and it is unreadable.
    other = make_run("dry-nothing")
    script = Script(encoder=lambda model, n: {"finish_reason": None, "text": ""} if model == LUNA else None)
    go(other, FakeClient(MODELS, script=script))
    lost = [row for row in log(other, "encode") if row["encoder"]["model"] == LUNA]
    assert len(lost) == 6 and script.count("encoder", LUNA) == 6
    assert all(row["calls"] == 1 and row["fail_reason"] == "unreadable" and row["error"] is None for row in lost)


def test_an_evaluator_reply_that_is_cut_short_settles_nothing_and_is_asked_again_next_go():
    run_dir = make_run(decodings_per_player=1)
    script = Script(evaluator=lambda model, n: {"finish_reason": "length"})
    summary = go(run_dir, FakeClient(MODELS, script=script))
    assert not summary["finished"] and summary["failed_rows"] == 4
    assert summary["left"] == {"encode": 0, "decode": 0, "evaluate": 4}
    rows = log(run_dir, "evaluate")
    assert len(rows) == 4 and script.count("evaluator") == 4          # one call each
    for row in rows:
        assert row["calls"] == 1 and row["fail_reason"] == "length" and row["score"] is None
        assert row["error"].startswith("unreadable reply (finish_reason length)")
    assert manifest_of(run_dir)["invocations"][-1]["counts"]["all_done"] is False

    summary = go(run_dir, FakeClient(MODELS))
    assert summary["finished"] and summary["calls"] == 4
    assert len(good(run_dir, "evaluate")) == 4 and len(log(run_dir, "evaluate")) == 8


def test_a_call_that_fails_is_a_call_error_and_is_tried_again_next_go():
    def encoder(model, n):
        if model == LUNA:
            return {"http_status": 503}                # a reply arrived, with an error
        if model == HAIKU:
            return {"http_status": None}               # no reply arrived at all
        return None

    run_dir = make_run()
    script = Script(encoder=encoder)
    summary = go(run_dir, FakeClient(MODELS, script=script))
    assert not summary["finished"] and summary["failed_rows"] == 12
    failed = [row for row in log(run_dir, "encode") if row["error"] is not None]
    assert len(failed) == 12 and all(row["fail_reason"] == "call_error" and row["calls"] == 1 for row in failed)
    assert all(row["explanation"] is None for row in failed)

    # A reply body is kept for every call that got one, and only for those.
    with_body = {line["row_id"] for line in lines_of(run_dir / "responses.jsonl")}
    for row in failed:
        assert (row["row_id"] in with_body) == (row["encoder"]["model"] == LUNA)
        assert (row["response_id"] is None) == (row["encoder"]["model"] == HAIKU)

    summary = go(run_dir, FakeClient(MODELS))
    assert summary["finished"] and len(good(run_dir, "encode")) == 24
    assert manifest_of(run_dir)["invocations"][-1]["counts"]["calls"] == 12 + 6 + 6


def test_status_shows_failures_by_reason_words_struck_and_dollars_per_call():
    def encoder(model, n):
        if model == LUNA:
            return {"text": json.dumps({"explanation": "big thing. Occam's razor"}), "cost": 0.03}
        return {"cost": 0.01}

    run_dir = make_run("paid-status", decodings_per_player=1)
    script = Script(encoder=encoder, decoder=lambda model, n: {"finish_reason": "length", "cost": 0.5})
    go(run_dir, FakeClient(MODELS, script=script), max_usd=50.0, dry_run=False)
    status = run.status_text(run_dir)
    assert "Rows without a result by reason, words struck, and dollars per call, by model and stage" in status

    # The words of Luna's explanation that are not in the game are struck; the fake's own words never are.
    row = next(row for row in log(run_dir, "encode") if row["encoder"]["model"] == LUNA)
    assert 0 < row["clean"]["struck"] < row["clean"]["words"]
    share = f"{row['clean']['struck'] / row['clean']['words']:.1%}"
    assert failures_line(run_dir, LUNA, "encode") == [LUNA, "encode", "6", "0", "0", "0", "0", share, "$0.0300"]
    assert failures_line(run_dir, HAIKU, "encode")[-2:] == ["0.0%", "$0.0100"]
    # Every decoding was cut short: one call each, no result, and the dollars still count.
    assert failures_line(run_dir, LUNA, "decode") == [LUNA, "decode", "1", "0", "1", "0", "0", "-", "$0.5000"]
    assert "no_guess 4" in status


# ---------------------------------------------------------------- a model that answers 429

def test_after_a_429_the_model_is_left_alone_for_a_while_and_the_others_go_on(monkeypatch):
    monkeypatch.setattr(run, "PAUSE_AFTER_429_S", 0.4)
    run_dir = make_run()
    script = Script(encoder=lambda model, n: {"http_status": 429} if model == LUNA and n == 1 else None)
    said = []
    # One worker, so that no call for the model is already in flight when its 429 comes back.
    summary = go(run_dir, FakeClient(MODELS, script=script), workers=1, echo=said.append)

    at_429 = next(when for kind, model, when in script.made if (kind, model) == ("encoder", LUNA))
    later_for_luna = [when for _kind, model, when in script.made if model == LUNA and when > at_429]
    for_others = [when for _kind, model, when in script.made if model != LUNA and when > at_429]
    assert later_for_luna and min(later_for_luna) >= at_429 + 0.39    # nothing more for it during the rest
    assert sum(1 for when in for_others if when < at_429 + 0.2) >= 10  # the other models went on at once
    assert any("HTTP 429 from " + LUNA in line for line in said)

    # The call that got the 429 is a failed row; everything else was done, and the next go does the rest.
    assert not summary["finished"] and summary["failed_rows"] == 1
    (failed,) = [row for row in log(run_dir, "encode") if row["error"] is not None]
    assert failed["fail_reason"] == "call_error" and failed["http_status"] == 429
    assert len(good(run_dir, "encode")) == 23
    assert go(run_dir, FakeClient(MODELS))["finished"]


# ---------------------------------------------------------------- how a go ends

def test_an_interrupted_go_is_recorded_as_interrupted_and_a_later_go_finishes_the_run():
    state = {"interrupted": False}

    def script(model, prompt, effort):
        if which_prompt(prompt) == "decoder" and not state["interrupted"]:
            state["interrupted"] = True
            raise KeyboardInterrupt        # stands in for Ctrl-C arriving while calls are in flight
        return None

    run_dir = make_run()
    said = []
    summary = go(run_dir, FakeClient(MODELS, script=script), workers=1, echo=said.append)
    assert summary["stopped"] == "interrupted" and not summary["finished"]
    assert summary["calls"] == 1 and len(good(run_dir, "encode")) == 1 and log(run_dir, "decode") == []
    assert "Stopped: interrupted." in said

    entry = manifest_of(run_dir)["invocations"][-1]
    assert (entry["n"], entry["command"], entry["outcome"]) == (2, "go", "interrupted")
    assert entry["ended"] and entry["counts"]["calls"] == 1 and entry["counts"]["all_done"] is False
    assert entry["counts"]["left"] == {"encode": 23, "decode": 12, "evaluate": 12}

    summary = go(run_dir, FakeClient(MODELS, script=script))
    assert summary["finished"] and summary["calls"] == 23 + 12 + 12
    entry = manifest_of(run_dir)["invocations"][-1]
    assert (entry["n"], entry["outcome"]) == (3, "finished")
    assert entry["counts"]["left"] == {"encode": 0, "decode": 0, "evaluate": 0}
    for stage, wanted in (("encode", 24), ("decode", 12), ("evaluate", 12)):
        assert len(log(run_dir, stage)) == len(good(run_dir, stage)) == wanted
    # The rows of the two goes do not share a row id.
    row_ids = [row["row_id"] for stage in run.STAGES for row in log(run_dir, stage)]
    assert len(set(row_ids)) == 48 and {row_id.split("-")[1] for row_id in row_ids} == {"2", "3"}


def test_a_go_stopped_by_an_error_in_the_harness_is_recorded_as_error():
    def script(model, prompt, effort):
        if which_prompt(prompt) == "decoder":
            raise RuntimeError("the client broke")
        return None

    run_dir = make_run()
    with pytest.raises(RuntimeError, match="the client broke"):
        go(run_dir, FakeClient(MODELS, script=script), workers=1)
    entry = manifest_of(run_dir)["invocations"][-1]
    assert (entry["command"], entry["outcome"]) == ("go", "error") and entry["counts"]["calls"] == 1
    assert go(run_dir, FakeClient(MODELS))["finished"]
    assert [entry["outcome"] for entry in manifest_of(run_dir)["invocations"]] == ["finished", "error", "finished"]


def test_a_fault_while_reading_a_reply_still_writes_the_row_and_then_stops_the_go(monkeypatch):
    """A reply that was paid for gets its row and its body on disk, whatever the harness does with it next."""
    real_clean = run.clean

    def breaking_clean(text, allowed):
        if broken["on"]:
            raise ZeroDivisionError("a fault in the cleaning step")
        return real_clean(text, allowed)

    broken = {"on": True}
    monkeypatch.setattr(run, "clean", breaking_clean)
    script = Script()
    run_dir = make_run()
    with pytest.raises(ZeroDivisionError, match="a fault in the cleaning step"):
        go(run_dir, FakeClient(MODELS, script=script), workers=1)

    rows = log(run_dir, "encode")
    assert len(rows) == 1 and script.count("encoder") == 1            # no second call for the same reply
    row = rows[0]
    assert row["calls"] == 1 and row["first_try"] is None and row["explanation"] is None
    assert row["error"] == row["parse_error"]
    assert row["error"] == "the harness broke while reading the reply (ZeroDivisionError: a fault in the cleaning step)"
    assert json.loads(row["raw"])["explanation"]                      # the reply's text is in the row
    assert row["response_id"].startswith("fake-") and row["finish_reason"] == "stop"
    bodies = lines_of(run_dir / "responses.jsonl")
    assert [(line["row_id"], line["try"], line["response_id"]) for line in bodies] == [(row["row_id"], 1, row["response_id"])]
    entry = manifest_of(run_dir)["invocations"][-1]
    assert entry["outcome"] == "error" and entry["counts"] == {**entry["counts"], "calls": 1, "failed_rows": 1}

    # The row settled nothing: with the fault mended, the next go asks again and finishes.
    broken["on"] = False
    summary = go(run_dir, FakeClient(MODELS))
    assert summary["finished"] and len(good(run_dir, "encode")) == 24 and len(log(run_dir, "encode")) == 25


def test_a_fault_while_reading_the_second_reply_keeps_both_calls_in_the_row(monkeypatch):
    real_cut_words = run.cut_words

    def breaking_cut_words(text, limit):
        raise KeyError("a fault in the word cut")

    monkeypatch.setattr(run, "cut_words", breaking_cut_words)
    # The first reply cannot be read, so it is asked for again; reading the second one breaks.
    script = Script(decoder=lambda model, n: {"text": "I would rather not say."} if n == 1 else None)
    run_dir = make_run()
    with pytest.raises(KeyError):
        go(run_dir, FakeClient(MODELS, script=script), workers=1)
    rows = log(run_dir, "decode")
    assert len(rows) == 1 and script.count("decoder") == 2
    row = rows[0]
    assert row["calls"] == 2 and row["first_try"]["raw"] == "I would rather not say."
    assert row["error"].startswith("the harness broke while reading the reply (KeyError: ")
    assert row["guess"] is None and json.loads(row["raw"])["guess"]
    assert [line["try"] for line in lines_of(run_dir / "responses.jsonl") if line["row_id"] == row["row_id"]] == [1, 2]
    monkeypatch.setattr(run, "cut_words", real_cut_words)
    assert go(run_dir, FakeClient(MODELS))["finished"]


# ---------------------------------------------------------------- verify and export

def test_verify_and_export_are_handed_to_their_modules(monkeypatch, capsys):
    seen = []
    verdict = {"passes": True}

    def verify_run(run_dir, echo=print):
        seen.append(("verify", run_dir))
        return verdict["passes"]

    def export_games(run_dir, echo=print):
        seen.append(("export", run_dir))
        return run_dir / "games.csv"

    stand_in = types.ModuleType("pst.verify")
    stand_in.verify_run = verify_run
    monkeypatch.setitem(sys.modules, "pst.verify", stand_in)
    stand_in = types.ModuleType("pst.export")
    stand_in.export_games = export_games
    monkeypatch.setitem(sys.modules, "pst.export", stand_in)

    run_dir = make_run("dry-checked")
    assert run.main(["verify", "--run", "dry-checked"]) == 0
    verdict["passes"] = False
    assert run.main(["verify", "--run", "dry-checked"]) == 1          # a failed verify is exit code 1
    assert run.main(["export", "--run", "dry-checked"]) == 0
    assert seen == [("verify", run_dir), ("verify", run_dir), ("export", run_dir)]

    # A run that is not there is refused before either module is asked.
    assert run.main(["verify", "--run", "dry-no-such-run"]) == 2
    assert run.main(["export", "--run", "dry-no-such-run"]) == 2
    assert "no plan" in capsys.readouterr().err and len(seen) == 3
