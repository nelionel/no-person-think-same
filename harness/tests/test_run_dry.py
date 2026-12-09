"""Tests for pst/run.py: the plan, and dry runs from end to end in a temporary run folder.

Nothing here touches the network or reads a real key. The clients are the
harness's FakeClient, a scripted variant of it, and (once) the real client
behind a stub transport. Git and OpenRouter's model list are stood in for,
so the tests do not depend on the state of this repository.

What v0.1 added (the pilot's plan, blocks, limits per model, the manifest,
the provenance fields of a row, fail_reason) is tested in test_run_pilot.py.
"""
import hashlib
import json
import socket
import threading
from collections import Counter
from pathlib import Path

import httpx
import pytest

from pst import openrouter, provenance, run
from pst.games import load_game
from pst.openrouter import FakeClient, OpenRouterClient, which_prompt
from pst.prompts import encoder_prompt
from pst.questions import load_questions

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODELS = json.loads((PROJECT_ROOT / "configs" / "models_v0.json").read_text(encoding="utf-8"))
PRICES = {entry["id"]: entry for entry in MODELS["models"]}
EVALUATOR = MODELS["evaluator"]
QUESTIONS = {question["id"]: question for question in load_questions()}

# Four cheap models, so that the evaluator is the dear call in the money tests.
LUNA = "openai/gpt-6-luna"
HAIKU = "anthropic/claude-haiku-5.5"
LUNA56 = "openai/gpt-5.6-luna"
HAIKU45 = "anthropic/claude-haiku-4.5"


def players(*models):
    return [{"model": model, "effort": "low"} for model in models]


BASE = {
    "seed": 7,
    "versions": ["person-do-thing"],
    "questions": ["A3", "B2", "D2", "G1"],
    "players": players(LUNA, HAIKU, LUNA56),
    "n_encodings": 6,
    "decoders_per_encoding": 1,
    "max_tokens": 8000,
    "evaluator_max_tokens": 6000,
}

FAKE_KEY = "not-a-real-key-" + "0123456789" * 3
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


def make_run(name="dry-test", **changes) -> Path:
    """Plan a run in the temporary runs folder and return its folder."""
    run_dir = run.RUNS_DIR / name
    run.write_plan(run_dir, {**BASE, **changes})
    return run_dir


def go(run_dir, client, **options):
    options.setdefault("dry_run", True)
    return run.go(run_dir, client, echo=quiet, **options)


def log(run_dir, stage) -> list[dict]:
    path = run_dir / run.LOG_FILES[stage]
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def good(run_dir, stage) -> dict[str, dict]:
    """key -> the newest row with no error, as a reader of the logs is told to take it."""
    return {row[run.KEY[stage]]: row for row in log(run_dir, stage) if row["error"] is None}


def log_bytes(run_dir) -> dict[str, bytes]:
    return {name: (run_dir / name).read_bytes() for name in run.LOG_FILES.values() if (run_dir / name).exists()}


def plan_of(config) -> list[dict]:
    return run.build_plan(config)["games"]


def name_of(player) -> str:
    return f"{player['model']}@{player['effort']}"


def worst_case(model, prompt, max_tokens) -> float:
    return run.worst_case_usd(PRICES[model], prompt, max_tokens)


class Scripted:
    """FakeClient, except where a test says otherwise. Keeps every call it gets.

    `replies` maps "encoder", "decoder" or "evaluator" to a function
    (model, prompt, n) -> None for the fake reply, a str to use as the reply
    text, or a dict of result fields to change. n counts the calls of that
    kind to that model, from 1. `cost` is the dollars every call reports, or a
    function (model, prompt, max_tokens) -> dollars.
    """

    def __init__(self, cost=0.0, **replies):
        self.fake = FakeClient(MODELS)
        self.cost = cost
        self.replies = replies
        self.made = []               # (which prompt, model, effort), in the order the calls came
        self._lock = threading.Lock()

    @property
    def calls(self) -> int:
        return len(self.made)

    def kinds(self) -> Counter:
        return Counter(kind for kind, _model, _effort in self.made)

    def chat(self, model, prompt, effort, max_tokens, json_mode=True, timeout_s=300):
        kind = which_prompt(prompt)
        with self._lock:
            self.made.append((kind, model, effort))
            n = sum(1 for call in self.made if call[:2] == (kind, model))
        result = self.fake.chat(model, prompt, effort, max_tokens, json_mode, timeout_s)
        answer = self.replies[kind](model, prompt, n) if kind in self.replies else None
        if isinstance(answer, str):
            result["text"] = answer
        elif isinstance(answer, dict):
            result.update(answer)
        cost = self.cost(model, prompt, max_tokens) if callable(self.cost) else self.cost
        result["usage"] = dict(result["usage"], cost=cost)
        return result


def decoding(guess, reasoning='The explanation says "thing".') -> str:
    return json.dumps({"guess": guess, "reasoning": reasoning})


# ---------------------------------------------------------------- the plan

def test_the_same_seed_gives_the_same_plan_and_another_seed_another():
    config = {**BASE, "players": "all", "questions": "all", "n_encodings": 60, "decoders_per_encoding": 2}
    assert plan_of(config) == plan_of(dict(config))
    assert plan_of(config) != plan_of({**config, "seed": 8})


def test_a_plan_row_holds_what_the_spec_lists():
    plan = plan_of(BASE)
    assert len(plan) == 6
    for order, game in enumerate(plan):
        assert list(game) == ["game_id", "encoding_id", "version", "question_id", "encoder", "decoder",
                              "self_play", "block", "order"]
        assert game["block"] is None and game["order"] == order          # this sampler has no blocks
        assert game["version"] in BASE["versions"] and game["question_id"] in BASE["questions"]
        assert game["encoder"] in BASE["players"] and game["decoder"] in BASE["players"]
        assert game["self_play"] == (game["encoder"] == game["decoder"])
        # The id is built from the parts, so the same game always gets the same id.
        assert game["encoding_id"] == f"{game['version']}|{game['question_id']}|{name_of(game['encoder'])}"
        assert game["game_id"] == f"{game['encoding_id']}|{name_of(game['decoder'])}"
    assert len({game["game_id"] for game in plan}) == len(plan)


PLAN_SHAPES = [
    # players, encodings, decoders per encoding
    (3, 6, 1), (3, 7, 2), (3, 12, 3), (4, 10, 3), (4, 16, 4), ("all", 8, 1), ("all", 100, 2), ("all", 131, 7),
]


@pytest.mark.parametrize("n_players, n_encodings, per_encoding", PLAN_SHAPES)
def test_decode_counts_across_players_differ_by_at_most_one(n_players, n_encodings, per_encoding):
    chosen = "all" if n_players == "all" else players(LUNA, HAIKU, LUNA56, HAIKU45)[:n_players]
    config = {**BASE, "players": chosen, "questions": "all", "versions": list(run.GAME_IDS),
              "n_encodings": n_encodings, "decoders_per_encoding": per_encoding}
    all_players, _ = run.check_config(config, MODELS, list(QUESTIONS))
    plan = plan_of(config)
    assert len(plan) == n_encodings * per_encoding

    # Over the whole plan, and at every point on the way, since a run may stop early.
    decoded = Counter({name_of(player): 0 for player in all_players})
    for game in plan:
        decoded[name_of(game["decoder"])] += 1
        assert max(decoded.values()) - min(decoded.values()) <= 1
    assert sum(decoded.values()) == len(plan)

    # Encoders take turns, so their counts differ by at most one too.
    encodings = {game["encoding_id"]: game for game in plan}
    assert len(encodings) == n_encodings
    encoded = Counter({name_of(player): 0 for player in all_players})
    encoded.update(name_of(game["encoder"]) for game in encodings.values())
    assert max(encoded.values()) - min(encoded.values()) <= 1

    # The decoders of one encoding are different players.
    readers = Counter(game["encoding_id"] for game in plan)
    assert set(readers.values()) == {per_encoding}
    assert len({game["game_id"] for game in plan}) == len(plan)


def test_a_player_never_draws_the_same_version_and_question_twice():
    # 3 players, 1 version, 4 questions: 12 encodings is every cell, each once.
    plan = plan_of({**BASE, "n_encodings": 12})
    cells = [(game["version"], game["question_id"], name_of(game["encoder"])) for game in plan]
    assert len(set(cells)) == 12


def test_the_encoder_may_be_drawn_as_its_own_decoder_and_the_game_is_marked():
    plan = plan_of({**BASE, "n_encodings": 12, "decoders_per_encoding": 3})
    marked = [game for game in plan if game["self_play"]]
    assert len(marked) == 12                      # with every player reading every encoding, one reader is the writer
    assert all(game["encoder"] == game["decoder"] for game in marked)


def test_an_encoder_does_not_meet_the_same_decoder_every_time():
    # With one fixed cycle for the decoders, each encoder would only ever meet one decoder.
    config = {**BASE, "players": players(LUNA, HAIKU, LUNA56, HAIKU45), "n_encodings": 16}
    pairs = {(name_of(game["encoder"]), name_of(game["decoder"])) for game in plan_of(config)}
    assert len(pairs) > 4


def test_players_all_is_every_model_at_each_of_its_levels():
    chosen, question_ids = run.check_config({**BASE, "players": "all", "questions": "all"}, MODELS, list(QUESTIONS))
    assert chosen == [{"model": entry["id"], "effort": effort} for entry in MODELS["models"] for effort in entry["efforts"]]
    assert len(chosen) == sum(len(entry["efforts"]) for entry in MODELS["models"]) > len(MODELS["models"])
    assert question_ids == list(QUESTIONS) and len(question_ids) == 45


@pytest.mark.parametrize("change, said", [
    ({"versions": ["person-do-thing", "chess"]}, "chess"),
    ({"versions": []}, "versions"),
    ({"questions": ["A3", "Z9"]}, "Z9"),
    ({"questions": ["A3", "A3"]}, "more than once"),
    ({"players": [{"model": "no-such/model", "effort": "low"}]}, "no-such/model"),
    ({"players": [{"model": LUNA, "effort": "lowest"}]}, "lowest"),
    ({"players": [{"model": LUNA}]}, "effort"),
    ({"players": players(LUNA, LUNA)}, "more than once"),
    ({"n_encodings": 0}, "n_encodings"),
    ({"n_encodings": 13}, "12 different encodings"),       # 3 players x 1 version x 4 questions
    ({"n_encodings": "every"}, "n_encodings"),
    ({"decoders_per_encoding": 4}, "only 3 players"),
    ({"max_tokens": 0}, "max_tokens"),
    ({"evaluator_max_tokens": 1.5}, "evaluator_max_tokens"),
    ({"seed": "seven"}, "seed"),
    ({"decodings_per_player": 25}, "decodings_per_player"),
])
def test_a_config_that_cannot_be_planned_is_refused_with_the_reason(change, said):
    with pytest.raises(run.RunError, match=said):
        plan_of({**BASE, **change})


def test_a_config_with_a_key_missing_is_refused():
    config = dict(BASE)
    del config["seed"]
    with pytest.raises(run.RunError, match="seed"):
        plan_of(config)
    config = dict(BASE)
    del config["decoders_per_encoding"]
    with pytest.raises(run.RunError, match="decoders_per_encoding, decodings_per_player or games_from"):
        plan_of(config)


def test_n_encodings_all_is_every_player_on_every_version_and_question():
    plan = run.build_plan({**BASE, "n_encodings": "all"})
    assert len(plan["games"]) == len(plan["encodings"]) == 3 * 1 * 4
    assert {(row["version"], row["question_id"], name_of(row["encoder"])) for row in plan["encodings"]} == {
        ("person-do-thing", qid, name_of(player)) for qid in BASE["questions"] for player in BASE["players"]}


# The games the v0 sampler drew for configs/smoke_v0.json, written down before v0.1 touched the runner.
SMOKE_V0_GAMES = [
    "thing-do-thing|D1|anthropic/claude-fable-5@low|anthropic/claude-fable-5@low",
    "thing-do-thing|C4|openai/gpt-6.1-terra@low|openai/gpt-6.1-terra@medium",
    "bear-eat-fish|B5|anthropic/claude-opus-4.7@medium|anthropic/claude-opus-5@low",
    "person-do-thing|E6|anthropic/claude-opus-5.5@low|openai/gpt-5.6-sol@low",
    "person-do-thing|H1|anthropic/claude-fable-5@medium|openai/gpt-6-luna@medium",
    "person-do-thing|D3|anthropic/claude-sonnet-5.5@low|openai/gpt-5.5@low",
    "thing-do-thing|B2|google/gemini-4-carbon@medium|anthropic/claude-sonnet-5.5@low",
    "bear-eat-fish|E2|openai/gpt-6.1-sol@low|anthropic/claude-fable-5@medium",
]


def test_the_old_sampler_draws_the_same_games_as_before():
    config = json.loads((PROJECT_ROOT / "configs" / "smoke_v0.json").read_text(encoding="utf-8"))
    assert [game["game_id"] for game in run.build_plan(config, historical=True)["games"]] == SMOKE_V0_GAMES
    assert [game["game_id"] for game in plan_of(config)] == [g.replace("bear-eat-fish|","bear-eat-fish-v1|") for g in SMOKE_V0_GAMES]

    # And the plan of the paid smoke run comes out again, game for game, from its config.
    config = json.loads((PROJECT_ROOT / "configs" / "smoke_models_v0.json").read_text(encoding="utf-8"))
    paid_dir = PROJECT_ROOT / "runs" / "smoke-models-20261116"
    paid = [json.loads(line) for line in (paid_dir / "plan.jsonl").read_text(encoding="utf-8").splitlines()]
    assert json.loads((paid_dir / "config.json").read_text(encoding="utf-8")) == config
    again = run.build_plan(config, historical=True)["games"]
    assert len(again) == len(paid) == 23
    assert [game["game_id"] for game in again] == [game["game_id"] for game in paid]
    for order, (new, old) in enumerate(zip(again, paid)):
        assert new == {**old, "block": None, "order": order}


def test_bear_version_is_pinned_in_the_plan_manifest_and_both_prompt_logs():
    folder = make_run(versions=["bear-eat-fish"], questions=["A3"], n_encodings="all", decoders_per_encoding=1)
    assert run.read_json(folder / "config.json")["versions"] == ["bear-eat-fish-v1"]
    assert run.read_manifest(folder)["plan"]["bear_prompt_protocol"] == {
        "condition": "bear-eat-fish-v1", "encoder": "word-list-only", "decoder": "word-list-only"}
    go(folder, FakeClient(MODELS))
    for role in ("encode", "decode"):
        rows = log(folder, role)
        assert rows and all(row["version"] == "bear-eat-fish-v1" and row["encoding_id"].startswith("bear-eat-fish-v1|") for row in rows)
        for row in rows:
            text = (folder / "prompts" / (row["prompt_sha256"] + ".txt")).read_text()
            assert "bear, catch, claw, climb, cub, den, dig, dream, eat, fat, fish," in text
            assert "fish = thing" not in text and "same table" not in text


def test_a_saved_keyed_plan_rejects_new_player_calls_before_writing_rows():
    folder = run.RUNS_DIR / "dry-archive"
    config = {**BASE, "versions": ["bear-eat-fish"], "questions": ["A3"], "n_encodings": "all", "decoders_per_encoding": 1}
    run.write_plan(folder, config, historical=True)
    manifest = (folder / "manifest.json").read_bytes()
    with pytest.raises(run.RunError, match="shared key"):
        go(folder, FakeClient(MODELS))
    assert not (folder / "encodings.jsonl").exists()
    assert (folder / "manifest.json").read_bytes() == manifest
    with pytest.raises(run.RunError, match="different Bear-Eat-Fish prompt version"):
        run.write_plan(folder, config, force=True)


def test_the_smoke_config_is_the_one_asked_for_and_plans_eight_games():
    config = json.loads((PROJECT_ROOT / "configs" / "smoke_v0.json").read_text(encoding="utf-8"))
    assert config == {
        "seed": 20261116,
        "versions": ["person-do-thing", "thing-do-thing", "bear-eat-fish"],
        "questions": "all",
        "players": "all",
        "n_encodings": 8,
        "decoders_per_encoding": 1,
        "max_tokens": 8000,
        "evaluator_max_tokens": 6000,
    }
    plan = plan_of(config)
    assert len(plan) == 8
    assert len({name_of(game["encoder"]) for game in plan}) == 8
    assert len({name_of(game["decoder"]) for game in plan}) == 8


# ---------------------------------------------------------------- the command line, end to end

def write_config(tmp_path, **changes) -> str:
    path = tmp_path / "config.json"
    path.write_text(json.dumps({**BASE, **changes}), encoding="utf-8")
    return str(path)


ROW_FIELDS = ["ts", "prompt_sha256", "raw", "usage", "latency_s", "attempts", "downgrades", "error",
              "row_id", "invocation", "harness_version", "request", "tries", "provider", "native_finish_reason",
              "created", "system_fingerprint", "refusal", "fail_reason", "first_try"]


def test_plan_go_and_status_from_the_command_line(tmp_path, capsys):
    config_file = write_config(tmp_path)
    assert run.main(["plan", "--config", config_file, "--run", "dry-cli"]) == 0
    run_dir = run.RUNS_DIR / "dry-cli"
    plan = [json.loads(line) for line in (run_dir / "plan.jsonl").read_text().splitlines()]
    assert plan == plan_of(BASE)
    assert json.loads((run_dir / "config.json").read_text()) == BASE
    assert "6 games on 6 encodings" in capsys.readouterr().out
    listed = [json.loads(line) for line in (run_dir / "plan_encodings.jsonl").read_text().splitlines()]
    assert [row["encoding_id"] for row in listed] == [game["encoding_id"] for game in plan]
    assert all(row["games"] == 1 for row in listed)
    assert json.loads((run_dir / "manifest.json").read_text())["plan"]["sampler"] == "sample_plan"

    assert run.main(["go", "--run", "dry-cli", "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "Finished." in out
    assert "This go: 18 calls, $0.0000." in out                 # 6 encodings, 6 decodings, 6 evaluations
    assert "Left to do: 0 encodings, 0 decodings, 0 evaluations." in out

    # Every game has its three rows, and every row holds what the spec lists.
    for stage in run.STAGES:
        rows = log(run_dir, stage)
        assert len(rows) == 6
        wanted = {game[run.KEY[stage]] for game in plan}
        assert {row[run.KEY[stage]] for row in rows} == wanted
        for row in rows:
            assert row["stage"] == stage and row["dry_run"] is True
            for field in ROW_FIELDS:
                assert field in row, (stage, field)
            assert row["error"] is None
            assert row["ts"].endswith("+00:00")
            assert set(row["usage"]) == {"prompt_tokens", "completion_tokens", "reasoning_tokens", "cost", "cost_estimated"}
            assert row["calls"] == 1 and row["attempts"] == 1 and row["downgrades"] == []
            assert row["invocation"] == 2 and row["harness_version"] == FAKE_COMMIT        # the plan was command 1
            assert row["fail_reason"] is None and row["provider"] == "fake" and len(row["tries"]) == 1
    row_ids = [row["row_id"] for stage in run.STAGES for row in log(run_dir, stage)]
    assert len(set(row_ids)) == 18 and all(row_id.split("-")[1] == "2" for row_id in row_ids)
    for row in log(run_dir, "encode"):
        assert row["explanation"] and row["clean"]["text"] == row["explanation"] and row["clean"]["words"] == 24
        assert json.loads(row["raw"]) == {"explanation": row["explanation"]}
    for row in log(run_dir, "decode"):
        assert row["skipped"] is False and row["guess"].startswith("fake guess ")
        assert row["misquotes"] == {"quotes": 1, "missing": []}       # the fake decoder quotes the explanation
        assert row["reasoning_words_cut"] == 0
    for row in log(run_dir, "evaluate"):
        assert row["method"] == "evaluator" and row["evaluator"] == EVALUATOR
        assert row["score"] in (0, 0.5, 1, 1.5, 2, 2.5, 3) and row["why"]
        assert row["max_tokens"] == 6000

    assert run.main(["status", "--run", "dry-cli"]) == 0
    status = capsys.readouterr().out
    assert "Run dry-cli: 6 games on 6 encodings" in status
    assert "Dollars spent: $0.0000" in status
    for stage in run.STAGES:
        line = next(line for line in status.splitlines() if line.startswith(stage))
        assert line.split() == [stage, "6", "6", "0", "6", "0"]       # planned, done, left, rows, rows with an error
    evaluator_line = next(line for line in status.splitlines() if line.startswith(EVALUATOR["model"]) and "evaluate" in line)
    assert evaluator_line.split()[2] == "6"                           # calls
    total_line = next(line for line in status.splitlines() if line.startswith("total"))
    assert total_line.split()[1] == "18"
    scores = [row["score"] for row in log(run_dir, "evaluate")]
    assert f"Mean score: {sum(scores) / 6:.2f} over 6 of 6 games" in status

    # A second go makes no calls and writes nothing to the logs.
    before = log_bytes(run_dir)
    assert run.main(["go", "--run", "dry-cli", "--dry-run"]) == 0
    assert "This go: 0 calls" in capsys.readouterr().out
    assert log_bytes(run_dir) == before
    assert not (run_dir / "openrouter_models.json").exists() and SNAPSHOTS == []       # a dry run asks OpenRouter nothing


def test_every_distinct_prompt_is_stored_once_under_its_sha256():
    run_dir = make_run()
    go(run_dir, FakeClient(MODELS))
    stored = sorted(path.name for path in (run_dir / "prompts").iterdir())
    in_rows = sorted({row["prompt_sha256"] + ".txt" for stage in run.STAGES for row in log(run_dir, stage)})
    assert stored == in_rows
    # Two players given the same question in the same game get the same encoder prompt: one file.
    encoder_prompts = {(row["version"], row["question_id"]) for row in log(run_dir, "encode")}
    assert len(encoder_prompts) < 6
    assert len(stored) == len(encoder_prompts) + 6 + 6
    for path in (run_dir / "prompts").iterdir():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == path.stem

    # The stored text is the prompt the harness builds from the files on disk.
    row = log(run_dir, "encode")[0]
    prompt = encoder_prompt(load_game(row["version"]), QUESTIONS[row["question_id"]])
    assert (run_dir / "prompts" / f"{row['prompt_sha256']}.txt").read_text(encoding="utf-8") == prompt


def test_a_second_go_makes_no_calls():
    run_dir = make_run()
    client = FakeClient(MODELS)
    first = go(run_dir, client)
    assert first["calls"] == client.calls == 18 and first["finished"]
    before = log_bytes(run_dir)

    again = go(run_dir, client)
    assert again["calls"] == 0 and client.calls == 18
    assert again["finished"] and again["left"] == {"encode": 0, "decode": 0, "evaluate": 0}
    assert log_bytes(run_dir) == before


def test_plan_refuses_to_overwrite_a_plan_without_force(tmp_path, capsys):
    config_file = write_config(tmp_path)
    assert run.main(["plan", "--config", config_file, "--run", "dry-twice"]) == 0
    run_dir = run.RUNS_DIR / "dry-twice"
    first = (run_dir / "plan.jsonl").read_bytes()

    other = write_config(tmp_path, seed=8)
    assert run.main(["plan", "--config", other, "--run", "dry-twice"]) == 2
    assert "--force" in capsys.readouterr().err
    assert (run_dir / "plan.jsonl").read_bytes() == first

    assert run.main(["plan", "--config", other, "--run", "dry-twice", "--force"]) == 0
    assert (run_dir / "plan.jsonl").read_bytes() != first
    assert json.loads((run_dir / "config.json").read_text())["seed"] == 8


def test_a_new_plan_keeps_the_rows_already_paid_for(tmp_path, capsys):
    config_file = write_config(tmp_path)
    run.main(["plan", "--config", config_file, "--run", "dry-keep"])
    run.main(["go", "--run", "dry-keep", "--dry-run"])
    run_dir = run.RUNS_DIR / "dry-keep"
    before = log_bytes(run_dir)
    capsys.readouterr()

    # The same plan again: every row is still there and still counts, so nothing is called.
    assert run.main(["plan", "--config", config_file, "--run", "dry-keep", "--force"]) == 0
    assert "18 rows" in capsys.readouterr().out
    assert log_bytes(run_dir) == before
    assert run.main(["go", "--run", "dry-keep", "--dry-run"]) == 0
    assert "This go: 0 calls" in capsys.readouterr().out


def test_fake_rows_and_paid_rows_cannot_mix(tmp_path, capsys, monkeypatch):
    def not_reached(*args, **kwargs):
        raise AssertionError("a refused command went on to build a client")

    config_file = write_config(tmp_path)
    run.main(["plan", "--config", config_file, "--run", "dry-rules"])
    run.main(["plan", "--config", config_file, "--run", "paid-rules"])
    capsys.readouterr()
    monkeypatch.setattr(openrouter, "load_key", not_reached)
    monkeypatch.setattr(openrouter, "OpenRouterClient", not_reached)
    monkeypatch.setattr(openrouter, "FakeClient", not_reached)

    # --dry-run on a run not named dry-...
    assert run.main(["go", "--run", "paid-rules", "--dry-run"]) == 2
    assert "dry-" in capsys.readouterr().err
    # a run named dry-... without --dry-run
    assert run.main(["go", "--run", "dry-rules", "--max-usd", "5"]) == 2
    assert "--dry-run" in capsys.readouterr().err
    # a paid run without --max-usd
    assert run.main(["go", "--run", "paid-rules"]) == 2
    assert "--max-usd is required" in capsys.readouterr().err

    for name in ("dry-rules", "paid-rules"):
        assert log_bytes(run.RUNS_DIR / name) == {}


def test_the_same_rules_hold_when_go_is_called_from_code():
    dry, paid = make_run("dry-rules"), make_run("paid-rules")
    client = FakeClient(MODELS)
    with pytest.raises(run.RunError, match="dry-"):
        run.go(paid, client, dry_run=True, echo=quiet)
    with pytest.raises(run.RunError, match="--dry-run"):
        run.go(dry, client, max_usd=5.0, echo=quiet)
    with pytest.raises(run.RunError, match="--max-usd is required"):
        run.go(paid, client, echo=quiet)
    for bad_cap in (-1.0, float("nan"), float("inf")):
        with pytest.raises(run.RunError, match="--max-usd must be"):
            run.go(paid, client, max_usd=bad_cap, echo=quiet)
    assert client.calls == 0


def test_a_paid_go_without_a_key_stops_with_a_clear_message(tmp_path, capsys):
    # The fixture hides the environment variable and points the key loader at a file that is not there.
    run.main(["plan", "--config", write_config(tmp_path), "--run", "paid-nokey"])
    capsys.readouterr()
    assert run.main(["go", "--run", "paid-nokey", "--max-usd", "1"]) == 2
    assert "No OpenRouter key found" in capsys.readouterr().err
    assert log_bytes(run.RUNS_DIR / "paid-nokey") == {}


def test_go_and_status_need_a_plan(capsys):
    assert run.main(["go", "--run", "dry-nothing", "--dry-run"]) == 2
    assert "no plan" in capsys.readouterr().err
    assert run.main(["status", "--run", "dry-nothing"]) == 2
    assert run.main(["status", "--run", "../elsewhere"]) == 2


def test_the_stages_can_be_run_one_at_a_time():
    run_dir = make_run()
    client = Scripted()

    summary = go(run_dir, client, stage="decode")           # nothing is encoded yet
    assert summary["calls"] == 0 and not summary["finished"]

    summary = go(run_dir, client, stage="encode")
    assert summary["finished"] and client.kinds() == {"encoder": 6}
    assert summary["left"] == {"encode": 0, "decode": 6, "evaluate": 6}
    assert log(run_dir, "decode") == []

    summary = go(run_dir, client, stage="decode")
    assert summary["finished"] and client.kinds() == {"encoder": 6, "decoder": 6}
    assert log(run_dir, "evaluate") == []

    summary = go(run_dir, client, stage="evaluate")
    assert summary["finished"] and client.kinds() == {"encoder": 6, "decoder": 6, "evaluator": 6}
    assert summary["left"] == {"encode": 0, "decode": 0, "evaluate": 0}


def test_one_pool_serves_all_stages_so_decodings_start_before_the_last_encoding():
    run_dir = make_run(n_encodings=12)
    client = Scripted()
    go(run_dir, client, workers=2)
    kinds = [kind for kind, _model, _effort in client.made]
    last_encoding = max(i for i, kind in enumerate(kinds) if kind == "encoder")
    assert kinds.index("decoder") < last_encoding
    assert kinds.index("evaluator") < last_encoding
    assert client.kinds() == {"encoder": 12, "decoder": 12, "evaluator": 12}


def test_many_workers_settle_every_key_exactly_once():
    run_dir = make_run(players="all", questions="all", versions=list(run.GAME_IDS),
                       n_encodings=120, decoders_per_encoding=3)
    client = Scripted()
    summary = go(run_dir, client, workers=8)
    assert summary["finished"] and summary["calls"] == client.calls == 120 + 360 + 360
    assert len(log(run_dir, "encode")) == len(good(run_dir, "encode")) == 120
    assert len(log(run_dir, "decode")) == len(good(run_dir, "decode")) == 360
    assert len(log(run_dir, "evaluate")) == len(good(run_dir, "evaluate")) == 360
    # Each decoder read the cleaned text of the encoding its game names.
    encodings = good(run_dir, "encode")
    for row in log(run_dir, "decode"):
        text = encodings[row["encoding_id"]]["clean"]["text"]
        prompt = (run_dir / "prompts" / f"{row['prompt_sha256']}.txt").read_text(encoding="utf-8")
        assert prompt.endswith("EXPLANATION: " + text)


def test_two_gos_cannot_work_on_one_run_at_once():
    fcntl = pytest.importorskip("fcntl")
    run_dir = make_run()
    with open(run_dir / run.LOCK_FILE, "w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        client = FakeClient(MODELS)
        with pytest.raises(run.RunError, match="another"):
            go(run_dir, client)
        assert client.calls == 0
    assert go(run_dir, client)["finished"]


def test_a_line_cut_short_by_a_crash_does_not_spoil_the_log():
    run_dir = make_run()
    go(run_dir, FakeClient(MODELS), stage="encode")
    for name in ("encodings.jsonl", "decodings.jsonl"):
        with open(run_dir / name, "a", encoding="utf-8") as handle:
            handle.write('{"stage": "?", "game_id": "cut sho')      # no line break: the crash came first

    summary = go(run_dir, FakeClient(MODELS))
    assert summary["finished"]
    # The rows written after the crash start on a line of their own, so each can be read.
    rows, damaged = run.read_log(run_dir / "decodings.jsonl")
    assert len(rows) == 6 and damaged == 1
    lines = (run_dir / "decodings.jsonl").read_text().splitlines()
    assert len(lines) == 7 and lines[0] == '{"stage": "?", "game_id": "cut sho'
    assert "2 lines in the logs were cut short" in run.status_text(run_dir)


def test_the_newest_good_row_wins_when_a_key_has_several():
    old = {"encoding_id": "e1", "explanation": "old", "error": None}
    failed = {"encoding_id": "e1", "explanation": None, "error": "HTTP 503"}
    new = {"encoding_id": "e1", "explanation": "new", "error": None}
    assert run.settled([old, failed, new], "encoding_id") == {"e1": new}
    assert run.settled([old, new, failed], "encoding_id") == {"e1": new}       # an error never settles a key
    assert run.settled([failed], "encoding_id") == {}

    # And in a run: a newer good row for an encoding, added to the log, is the one the decoder reads.
    run_dir = make_run(n_encodings=1, players=players(LUNA))
    go(run_dir, FakeClient(MODELS), stage="encode")
    row = log(run_dir, "encode")[0]
    newer = dict(row, explanation="big thing.", clean=dict(row["clean"], text="big thing.", words=2))
    with open(run_dir / "encodings.jsonl", "a", encoding="utf-8") as handle:
        handle.write(json.dumps(newer) + "\n")
    go(run_dir, FakeClient(MODELS))
    decoding_row = log(run_dir, "decode")[0]
    prompt = (run_dir / "prompts" / f"{decoding_row['prompt_sha256']}.txt").read_text(encoding="utf-8")
    assert prompt.endswith("EXPLANATION: big thing.")


# ---------------------------------------------------------------- money

def test_the_budget_counts_the_rows_so_far_and_the_worst_case_of_calls_in_flight():
    import threading as _threading

    budget = run.Budget(1.0, spent=0.5)
    first = budget.reserve(0.25)                 # 0.5 + 0.25 stays within 1.0
    second = budget.reserve(0.25)                # 0.5 + 0.25 + 0.25 is exactly 1.0: it does not pass the cap
    assert first is not None and second is not None and budget.stopped is None

    # One cent more does not fit while both are in flight: the call WAITS for them to land.
    got = []
    waiter = _threading.Thread(target=lambda: got.append(budget.reserve(0.01)))
    waiter.start()
    waiter.join(0.3)
    assert waiter.is_alive() and budget.stopped is None
    budget.settle(first, 0.0)                    # a call lands for nothing: its worst case is freed
    waiter.join(5)
    assert not waiter.is_alive() and got[0] is not None and budget.stopped is None
    budget.settle(got[0], 0.0)
    budget.settle(second, 0.0)
    assert budget.spent == 0.5

    # Nothing in flight and it still does not fit: the launching stops for good.
    budget = run.Budget(1.0, spent=0.95)
    assert budget.reserve(0.2) is None and budget.stopped == "money"
    assert budget.reserve(0.01) is None          # once stopped, nothing more is launched in this go

    # A waiting call gives up when the calls in flight land dear and nothing is left to wait for.
    budget = run.Budget(1.0, spent=0.0)
    ticket = budget.reserve(0.9)
    got = []
    waiter = _threading.Thread(target=lambda: got.append(budget.reserve(0.2)))
    waiter.start()
    waiter.join(0.3)
    assert waiter.is_alive()
    budget.settle(ticket, 0.9)
    waiter.join(5)
    assert got == [None] and budget.stopped == "money"

    # What a call did cost replaces its worst case.
    budget = run.Budget(1.0, spent=0.0)
    ticket = budget.reserve(0.9)
    budget.settle(ticket, 0.1)
    assert budget.reserve(0.2) is not None and budget.spent == 0.1

    # A stop from outside (an interrupt) releases a waiting call.
    budget = run.Budget(1.0, spent=0.0)
    ticket = budget.reserve(0.9)
    got = []
    waiter = _threading.Thread(target=lambda: got.append(budget.reserve(0.2)))
    waiter.start()
    budget.stop("interrupted")
    waiter.join(5)
    assert got == [None] and budget.stopped == "interrupted"

    # No cap, as in a dry run: every call may go.
    free = run.Budget(None, spent=1e9)
    assert free.reserve(1e9) is not None and free.stopped is None


def test_a_call_that_cost_more_than_its_worst_case_holds_its_models_calls_in_flight_at_as_much():
    # A model's first call lands at three times its worst case while a second call of it is still in flight.
    budget = run.Budget(1.0, spent=0.0)
    first = budget.reserve(0.1, model="x", base_usd=0.1)
    second = budget.reserve(0.1, model="x", base_usd=0.1)
    budget.learn("x", 3.0)
    budget.settle(first, 0.3)
    # 0.3 spent and 0.3 held for the second call: a call needing 0.5 waits (with 0.1 held for it, 0.9 would have let it in,
    # and the second call landing at 0.3 would then take the run to 1.1).
    got = []
    waiter = threading.Thread(target=lambda: got.append(budget.reserve(0.5, model="y", base_usd=0.5)))
    waiter.start()
    waiter.join(0.3)
    assert waiter.is_alive() and not got
    budget.settle(second, 0.3)                   # 0.6 spent and nothing in flight: 0.5 more does not fit, the launching stops
    waiter.join(5)
    assert got == [None] and budget.stopped == "money" and budget.spent == pytest.approx(0.6)
    budget.learn("x", 5.0)                       # nothing of x in flight: nothing to raise
    assert budget.in_flight() == 0


def test_a_waiting_call_is_weighed_with_what_was_learned_while_it_waited():
    budget = run.Budget(1.0, spent=0.0)
    held = budget.reserve(0.9)
    factor = {"y": 1.0}
    got = []
    waiter = threading.Thread(target=lambda: got.append(budget.reserve(lambda: 0.15 * factor["y"], model="y", base_usd=0.15)))
    waiter.start()
    waiter.join(0.3)
    assert waiter.is_alive()                     # 0.9 + 0.15 is past the cap: it waits
    factor["y"] = 4.0                            # meanwhile a call of y cost four times its worst case
    budget.settle(held, 0.5)                     # 0.5 spent: 0.15 would fit, the 0.6 now set aside for y does not
    waiter.join(5)
    assert got == [None] and budget.stopped == "money"


def test_the_worst_case_of_a_call_is_all_of_max_tokens_and_the_prompt_at_four_characters_a_token():
    entry = {"usd_per_m_in": 8.0, "usd_per_m_out": 40.0}
    assert run.worst_case_usd(entry, "x" * 4000, 8000) == pytest.approx(8000 * 40 / 1e6 + 1000 * 8 / 1e6)
    assert run.worst_case_usd(entry, "x" * 4001, 8000) == pytest.approx(8000 * 40 / 1e6 + 1001 * 8 / 1e6)


def test_a_run_that_hits_the_money_cap_stops_launching_and_a_later_go_finishes_it():
    run_dir = make_run("capped")
    client = Scripted(cost=0.01)

    # One worker: the first encoding and its decoding cost 2 cents. The evaluation comes next,
    # and its worst case (6000 tokens of the evaluator's output, about 12 cents) would pass 10 cents.
    summary = go(run_dir, client, max_usd=0.10, workers=1, dry_run=False)
    assert summary["stopped"] == "money" and not summary["finished"]
    assert summary["calls"] == client.calls == 2
    assert client.kinds() == {"encoder": 1, "decoder": 1}
    assert summary["spent_total"] == pytest.approx(0.02) and summary["spent_total"] <= 0.10
    assert summary["left"] == {"encode": 5, "decode": 5, "evaluate": 6}
    assert any("Stopped at the money cap" in line for line in run.summary_lines(summary))
    assert any("Left to do: 5 encodings, 5 decodings, 6 evaluations." in line for line in run.summary_lines(summary))
    early = log_bytes(run_dir)
    assert json.loads((run_dir / "manifest.json").read_text())["invocations"][-1]["outcome"] == "money_cap"

    # The same cap again: nothing is launched, nothing is written.
    summary = go(run_dir, client, max_usd=0.10, workers=1, dry_run=False)
    assert summary["stopped"] == "money" and summary["calls"] == 0 and client.calls == 2
    assert log_bytes(run_dir) == early

    # A higher cap finishes the run, without redoing the two calls already paid for.
    summary = go(run_dir, client, max_usd=10.0, workers=3, dry_run=False)
    assert summary["finished"] and summary["stopped"] is None
    assert summary["calls"] == 16 and client.calls == 18
    assert summary["spent_this_go"] == pytest.approx(0.16)
    assert summary["spent_total"] == pytest.approx(0.18)
    assert summary["left"] == {"encode": 0, "decode": 0, "evaluate": 0}
    for stage in run.STAGES:
        assert len(log(run_dir, stage)) == len(good(run_dir, stage)) == 6
        assert (run_dir / run.LOG_FILES[stage]).read_bytes().startswith(early.get(run.LOG_FILES[stage], b""))
    assert "Dollars spent: $0.1800" in run.status_text(run_dir)


def test_a_model_that_costs_more_than_its_worst_case_has_more_set_aside_from_then_on(monkeypatch):
    """In the paid pilot x-ai/grok-4.7 spent up to 25,000 tokens with max_tokens 8,000: 3.2 worst cases."""
    worsts = []                  # (model, the worst case of the call), in the order the calls came

    def cost(model, prompt, max_tokens):
        worsts.append((model, worst_case(model, prompt, max_tokens)))
        return 3 * worsts[-1][1] if model == LUNA else 0.001

    reserved = []
    real_reserve = run.Budget.reserve

    def reserve(self, worst_usd, **call):
        reserved.append(worst_usd() if callable(worst_usd) else worst_usd)     # what is set aside when the call is weighed
        return real_reserve(self, worst_usd, **call)

    monkeypatch.setattr(run.Budget, "reserve", reserve)
    run_dir = make_run("paid-overrun")
    summary = go(run_dir, Scripted(cost=cost), max_usd=50.0, workers=1, stage="encode", dry_run=False)
    assert summary["finished"] and len(reserved) == len(worsts) == 6

    seen_luna_overrun = False
    for (model, worst), held in zip(worsts, reserved):
        if model == LUNA and seen_luna_overrun:
            assert held == pytest.approx(3 * worst)          # three worst cases, as its earlier call cost
        else:
            assert held == pytest.approx(worst)              # by the book: the others, and Luna's first call
        seen_luna_overrun = seen_luna_overrun or model == LUNA
    assert [model for model, _worst in worsts].count(LUNA) == 2

    # A later go reads what the earlier one learned from the rows: Luna's first call is already held at three.
    worsts.clear(), reserved.clear()
    summary = go(run_dir, Scripted(cost=cost), max_usd=50.0, workers=1, stage="decode", dry_run=False)
    assert summary["calls"] == len(reserved) == 6 and LUNA in [model for model, _worst in worsts]
    for (model, worst), held in zip(worsts, reserved):
        assert held == pytest.approx(3 * worst if model == LUNA else worst)
    models = {entry["id"]: entry for entry in MODELS["models"]}
    assert run.overran_so_far(run_dir, run.read_run(run_dir)["rows"], models) == {LUNA: pytest.approx(3.0)}


def test_the_cap_stops_a_model_that_overruns_before_its_next_call_could_pass_it():
    def cost(model, prompt, max_tokens):
        return 3 * worst_case(model, prompt, max_tokens)

    run_dir = make_run("paid-overrun-cap", players=players(LUNA), n_encodings=4)
    prompts = [encoder_prompt(load_game("person-do-thing"), QUESTIONS[game["question_id"]]) for game in run.read_plan(run_dir)]
    first, second = (worst_case(LUNA, prompt, 8000) for prompt in prompts[:2])
    # After the first call (three worst cases), the second would fit by the book and would then pass the cap.
    cap = 3 * first + 2.5 * second
    client = Scripted(cost=cost)
    summary = go(run_dir, client, max_usd=cap, workers=1, stage="encode", dry_run=False)
    assert summary["stopped"] == "money" and client.calls == 1
    assert summary["spent_total"] == pytest.approx(3 * first) and summary["spent_total"] <= cap


def test_a_low_cap_stops_the_launching_when_the_fake_client_s_script_reports_costs():
    run_dir = make_run("capped-script", n_encodings=12)
    client = FakeClient(MODELS, script=lambda model, prompt, effort: {"cost": 0.02})
    # One call at a time. Every call here costs more than its worst case by the book until its model's first call has
    # landed (see Budget), and which call is the first that does not fit depends on the order the calls land in; with
    # many at once both depend on timing, and under load a run went to 0.32, or the second go below found a cheaper call that fit.
    summary = go(run_dir, client, max_usd=0.30, workers=1, dry_run=False)
    assert summary["stopped"] == "money" and not summary["finished"]
    assert 0 < client.calls < 36 and summary["calls"] == client.calls
    assert summary["spent_total"] == pytest.approx(0.02 * client.calls) and summary["spent_total"] <= 0.30
    calls_then = client.calls

    summary = go(run_dir, client, max_usd=0.30, workers=1, dry_run=False)   # the same cap: nothing more is launched
    assert summary["stopped"] == "money" and client.calls == calls_then
    summary = go(run_dir, client, max_usd=50.0, dry_run=False)
    assert summary["finished"] and client.calls == 36
    assert summary["spent_total"] == pytest.approx(0.72)


@pytest.mark.parametrize("cap", [0.0, 0.003, 0.05, 0.2, 0.5, 1.0])
def test_the_cap_holds_even_when_every_call_costs_its_worst_case(cap):
    run_dir = make_run("capped", n_encodings=12)
    client = Scripted(cost=worst_case)
    summary = go(run_dir, client, max_usd=cap, workers=6, dry_run=False)
    assert summary["stopped"] == "money"
    assert summary["spent_total"] <= cap
    assert summary["spent_total"] == pytest.approx(sum(row["usage"]["cost"] for stage in run.STAGES for row in log(run_dir, stage)))
    if cap == 0.0:
        assert client.calls == 0

    # Whatever was done under the cap is kept; a go with room to spare does the rest.
    done_before = {stage: set(good(run_dir, stage)) for stage in run.STAGES}
    summary = go(run_dir, client, max_usd=1000.0, workers=6, dry_run=False)
    assert summary["finished"]
    assert client.kinds() == {"encoder": 12, "decoder": 12, "evaluator": 12}
    for stage in run.STAGES:
        assert done_before[stage] <= set(good(run_dir, stage))
        assert len(log(run_dir, stage)) == 12


def test_failed_calls_count_toward_the_dollars_and_are_tried_again_on_the_next_go():
    run_dir = make_run("paid-failing")
    failing = Scripted(cost=0.02, encoder=lambda model, prompt, n: {"error": "HTTP 503: no", "text": ""} if model == LUNA else None)
    summary = go(run_dir, failing, max_usd=5.0, dry_run=False)
    assert not summary["finished"] and summary["stopped"] is None

    plan = run.read_plan(run_dir)
    lost = {game["encoding_id"] for game in plan if game["encoder"]["model"] == LUNA}
    assert len(lost) == 2 and summary["failed_rows"] == 2
    assert summary["left"] == {"encode": 2, "decode": 2, "evaluate": 2}
    bad_rows = [row for row in log(run_dir, "encode") if row["error"] is not None]
    assert {row["encoding_id"] for row in bad_rows} == lost
    assert all(row["error"] == "HTTP 503: no" and row["explanation"] is None and row["calls"] == 1 for row in bad_rows)
    # A failed call is not sent a second time in the same go, and nothing waits on it is decoded.
    assert failing.kinds() == {"encoder": 6, "decoder": 4, "evaluator": 4}
    assert summary["spent_total"] == pytest.approx(14 * 0.02)          # the two failed calls included
    assert "$0.2800" in run.status_text(run_dir)
    assert any("2 rows of this go ended with an error" in line for line in run.summary_lines(summary))

    working = Scripted(cost=0.02)
    summary = go(run_dir, working, max_usd=5.0, dry_run=False)
    assert summary["finished"] and working.kinds() == {"encoder": 2, "decoder": 2, "evaluator": 2}
    assert summary["spent_total"] == pytest.approx(20 * 0.02)
    # The log keeps the failed rows; the good row is the one that counts.
    assert len(log(run_dir, "encode")) == 8 and len(good(run_dir, "encode")) == 6
    for encoding_id in lost:
        assert good(run_dir, "encode")[encoding_id]["explanation"]
    line = next(line for line in run.status_text(run_dir).splitlines() if line.startswith("encode"))
    assert line.split() == ["encode", "6", "6", "0", "8", "2"]


def test_the_real_client_behind_a_stub_transport_runs_a_paid_named_run_and_counts_its_dollars():
    fake = FakeClient(MODELS)
    seen = []

    def answer(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        seen.append(body)
        reply = fake.chat(body["model"], body["messages"][0]["content"], body["reasoning"]["effort"], body["max_tokens"])
        return httpx.Response(200, json={
            "id": f"gen-{len(seen)}",
            "model": body["model"],
            "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": reply["text"]}}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 50, "cost": 0.002,
                      "completion_tokens_details": {"reasoning_tokens": 20}},
        })

    run_dir = make_run("paid-stub")
    with OpenRouterClient(FAKE_KEY, MODELS, transport=httpx.MockTransport(answer)) as client:
        summary = go(run_dir, client, max_usd=5.0, dry_run=False)
    assert summary["finished"] and summary["calls"] == len(seen) == 18
    assert summary["spent_total"] == pytest.approx(18 * 0.002)

    # The players are called at the level in the plan, the evaluator at the level in the models config.
    plan = run.read_plan(run_dir)
    sent = Counter((body["model"], body["reasoning"]["effort"], body["max_tokens"]) for body in seen)
    wanted = Counter((game[role]["model"], game[role]["effort"], 8000) for game in plan for role in ("encoder", "decoder"))
    wanted[(EVALUATOR["model"], EVALUATOR["effort"], 6000)] += 6
    assert sent == wanted

    for stage in run.STAGES:
        for row in log(run_dir, stage):
            assert row["dry_run"] is False and row["error"] is None
            assert row["usage"] == {"prompt_tokens": 100, "completion_tokens": 50, "reasoning_tokens": 20,
                                    "cost": 0.002, "cost_estimated": False}
            assert row["response_id"].startswith("gen-") and row["http_status"] == 200

    status = run.status_text(run_dir)
    assert "Dollars spent: $0.0360" in status
    assert next(line for line in status.splitlines() if line.startswith("total")).split() == ["total", "18", "1800", "900", "360", "$0.0360"]

    # The key is in no file of the run folder.
    for path in run_dir.rglob("*"):
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            assert FAKE_KEY not in text and "Authorization" not in text and "Bearer" not in text


def test_a_block_reported_as_content_filter_with_an_error_on_the_choice_settles_its_game_at_0():
    """Google's block as the paid pilot got it. As a failed call it never settled, and no go could finish."""
    fake = FakeClient(MODELS)
    seen = []

    def answer(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        prompt = body["messages"][0]["content"]
        seen.append((which_prompt(prompt), body["model"]))
        if seen[-1] == ("decoder", LUNA):
            return httpx.Response(200, json={
                "id": f"gen-{len(seen)}", "model": LUNA, "provider": "Google",
                "choices": [{"index": 0, "finish_reason": "content_filter", "native_finish_reason": "SAFETY",
                             "error": {"code": 403, "message": "SAFETY", "metadata": {}},
                             "message": {"role": "assistant", "content": None, "refusal": None, "reasoning": None}}],
                "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "cost": 0},
            })
        reply = fake.chat(body["model"], prompt, body["reasoning"]["effort"], body["max_tokens"])
        return httpx.Response(200, json={
            "id": f"gen-{len(seen)}", "model": body["model"],
            "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": reply["text"]}}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 50, "cost": 0.002},
        })

    run_dir = make_run("paid-safety")
    with OpenRouterClient(FAKE_KEY, MODELS, transport=httpx.MockTransport(answer)) as client:
        summary = go(run_dir, client, max_usd=5.0, dry_run=False)
    assert summary["finished"] and summary["failed_rows"] == 0

    blocked = [row for row in log(run_dir, "decode") if row["decoder"]["model"] == LUNA]
    assert blocked and seen.count(("decoder", LUNA)) == len(blocked)          # one call each, none again
    scores = good(run_dir, "evaluate")
    for row in blocked:
        assert row["error"] is None and row["guess"] is None and row["calls"] == 1
        assert (row["fail_reason"], row["finish_reason"], row["native_finish_reason"]) == (
            "content_filter", "content_filter", "SAFETY")
        assert row["tries"][0]["error"] is None and row["usage"]["cost"] == 0.0
        score = scores[row["game_id"]]
        assert (score["score"], score["method"], score["cause"], score["calls"]) == (0.0, "no_guess", "content_filter", 0)
    # The provider's own words are in the stored body.
    bodies = {line["row_id"]: line["body"] for line in map(json.loads, (run_dir / "responses.jsonl").read_text().splitlines())}
    assert all(bodies[row["row_id"]]["choices"][0]["error"]["message"] == "SAFETY" for row in blocked)
    with OpenRouterClient(FAKE_KEY, MODELS, transport=httpx.MockTransport(answer)) as client:
        assert go(run_dir, client, max_usd=5.0, dry_run=False)["calls"] == 0


def test_a_reply_the_client_tried_again_after_is_kept_in_responses_and_verify_still_passes():
    """No body that arrives is lost: the error reply before a second HTTP request is a line of its own."""
    from pst import verify

    fake = FakeClient(MODELS)
    seen = []

    def answer(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        prompt = body["messages"][0]["content"]
        seen.append(which_prompt(prompt))
        if seen.count("decoder") == 1 and seen[-1] == "decoder":
            # The first decoding: a provider fails after the 200 was sent, with a little text and a cost.
            return httpx.Response(200, json={
                "id": "gen-broken", "model": body["model"],
                "choices": [{"finish_reason": "error", "message": {"role": "assistant", "content": "{\"gue"},
                             "error": {"code": 502, "message": "Provider disconnected"}}],
                "usage": {"prompt_tokens": 100, "completion_tokens": 3, "cost": 0.0005},
            })
        reply = fake.chat(body["model"], prompt, body["reasoning"]["effort"], body["max_tokens"])
        return httpx.Response(200, json={
            "id": f"gen-{len(seen)}", "model": body["model"],
            "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": reply["text"]}}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 50, "cost": 0.002},
        })

    run_dir = make_run("paid-tried-again")
    with OpenRouterClient(FAKE_KEY, MODELS, transport=httpx.MockTransport(answer)) as client:
        client._sleep = lambda seconds: None
        summary = go(run_dir, client, max_usd=5.0, workers=1, dry_run=False)
    assert summary["finished"] and summary["calls"] == 18 and len(seen) == 19

    [row] = [row for row in log(run_dir, "decode") if row["attempts"] == 2]
    assert [entry["response_id"] for entry in row["tries"]] == ["gen-broken", row["response_id"]]
    assert row["error"] is None and row["usage"]["cost"] == 0.002           # the row counts the last reply
    lines = [json.loads(line) for line in (run_dir / "responses.jsonl").read_text(encoding="utf-8").splitlines()]
    mine = [line for line in lines if line["row_id"] == row["row_id"]]
    assert [(line.get("http_try"), line["try"], line["response_id"]) for line in mine] == [
        (1, 1, "gen-broken"), (None, 1, row["response_id"])]
    assert mine[0]["body"]["choices"][0]["message"]["content"] == "{\"gue"
    assert len(lines) == 19 and sum("http_try" in line for line in lines) == 1

    found = {name: (status, message) for name, status, message in verify.run_checks(run_dir)}
    assert {status for status, _message in found.values()} == {"PASS"}, found
    assert "1 replies that the client asked for again are kept too, and state $0.000500" in found["dollars"][1]
    assert "18 rows made 18 calls" in found["records"][1]


# ---------------------------------------------------------------- replies that cannot be read

def test_a_failed_encoding_leads_to_a_skipped_decoding_scored_0():
    run_dir = make_run(n_encodings=6, decoders_per_encoding=2)
    client = Scripted(encoder=lambda model, prompt, n: "I would rather not say." if model == HAIKU else None)
    summary = go(run_dir, client)
    assert summary["finished"]

    plan = run.read_plan(run_dir)
    failed = {game["encoding_id"] for game in plan if game["encoder"]["model"] == HAIKU}
    assert len(failed) == 2

    for encoding_id, row in good(run_dir, "encode").items():
        if encoding_id in failed:
            # Asked twice, the one content retry, and both replies are kept and paid for.
            assert row["calls"] == 2 and row["error"] is None
            assert row["explanation"] is None and row["clean"] is None
            assert row["parse_error"] == "no JSON object found in the reply"
            assert row["raw"] == "I would rather not say." == row["first_try"]["raw"]
            assert row["first_try"]["parse_error"] == row["parse_error"]
            assert row["usage"]["prompt_tokens"] == 2 * row["first_try"]["usage"]["prompt_tokens"]
            assert row["attempts"] == 2
        else:
            assert row["calls"] == 1 and row["explanation"] and row["first_try"] is None
    assert client.kinds()["encoder"] == 4 + 2 * 2

    # No decoder is called for a failed encoding: the row says skipped.
    decodings, evaluations = good(run_dir, "decode"), good(run_dir, "evaluate")
    skipped = [game for game in plan if game["encoding_id"] in failed]
    assert len(skipped) == 4
    assert client.kinds()["decoder"] == 12 - 4 and client.kinds()["evaluator"] == 12 - 4
    for game in skipped:
        row = decodings[game["game_id"]]
        assert row["skipped"] is True and row["skip_reason"] == "encoding_unreadable"
        assert row["calls"] == 0 and row["guess"] is None and row["raw"] is None and row["prompt_sha256"] is None
        assert row["usage"]["cost"] == 0.0 and row["error"] is None
        score = evaluations[game["game_id"]]
        assert score["score"] == 0.0 and score["method"] == "no_explanation"
        assert score["calls"] == 0 and score["evaluator"] is None and score["error"] is None
    for game in plan:
        if game["encoding_id"] not in failed:
            assert decodings[game["game_id"]]["skipped"] is False
            assert evaluations[game["game_id"]]["method"] == "evaluator"

    # It is a result, not an error: the next go does not ask again.
    assert go(run_dir, client)["calls"] == 0
    status = run.status_text(run_dir)
    assert "Encodings done: 6 (reply could not be read: 2; nothing left after cleaning: 0)" in status
    assert "Decodings done: 12 (skipped, nothing to read: 4; reply could not be read: 0)" in status
    assert "no_explanation 4" in status


def test_an_unreadable_reply_is_asked_for_once_more_and_no_more():
    run_dir = make_run()
    client = Scripted(
        encoder=lambda model, prompt, n: "Sure! Here it is." if model == LUNA and n == 1 else None,
        decoder=lambda model, prompt, n: '{"guess": 7}' if model == HAIKU and n == 1 else None,
        evaluator=lambda model, prompt, n: '{"score": "high", "why": "x"}' if n == 1 else None,
    )
    summary = go(run_dir, client, workers=1)
    assert summary["finished"] and summary["failed_rows"] == 0
    assert client.kinds() == {"encoder": 7, "decoder": 7, "evaluator": 7}      # one second try at each stage

    for stage, key in (("encode", "explanation"), ("decode", "guess"), ("evaluate", "why")):
        rows = log(run_dir, stage)
        assert len(rows) == 6 and all(row["error"] is None and row[key] for row in rows)
        twice = [row for row in rows if row["calls"] == 2]
        assert len(twice) == 1
        row = twice[0]
        assert row["parse_error"] is None and row["first_try"]["parse_error"]
        assert row["raw"] != row["first_try"]["raw"]
        assert row["attempts"] == 2
        # The row's usage is the sum over its two calls (the fake counts the same tokens for both).
        assert row["usage"]["prompt_tokens"] == 2 * row["first_try"]["usage"]["prompt_tokens"]
        assert row["usage"]["completion_tokens"] == 2 * row["first_try"]["usage"]["completion_tokens"]


def test_an_explanation_with_nothing_left_after_cleaning_is_not_decoded():
    run_dir = make_run()
    client = Scripted(encoder=lambda model, prompt, n: json.dumps({"explanation": "... !! --"}) if model == LUNA56 else None)
    go(run_dir, client)
    plan = run.read_plan(run_dir)
    empty = [game for game in plan if game["encoder"]["model"] == LUNA56]
    assert len(empty) == 2
    for game in empty:
        encoding = good(run_dir, "encode")[game["encoding_id"]]
        assert encoding["calls"] == 1 and encoding["parse_error"] is None          # it parsed: no second try
        assert encoding["clean"] == {"text": "", "words": 0, "struck": 0, "dropped": 3, "cut": 0}
        decoding_row = good(run_dir, "decode")[game["game_id"]]
        assert decoding_row["skipped"] is True and decoding_row["skip_reason"] == "encoding_empty"
        assert good(run_dir, "evaluate")[game["game_id"]]["score"] == 0.0
        assert good(run_dir, "evaluate")[game["game_id"]]["method"] == "no_explanation"
    assert client.kinds() == {"encoder": 6, "decoder": 4, "evaluator": 4}
    assert "nothing left after cleaning: 2)" in run.status_text(run_dir)


def test_an_explanation_with_every_word_struck_still_goes_to_the_decoder():
    run_dir = make_run(n_encodings=1, players=players(LUNA))
    client = Scripted(encoder=lambda model, prompt, n: json.dumps({"explanation": "Occam's razor, obviously"}))
    go(run_dir, client)
    encoding = log(run_dir, "encode")[0]
    assert encoding["clean"]["text"] == "___'___ ___, ___" and encoding["clean"]["struck"] == 4
    row = log(run_dir, "decode")[0]
    assert row["skipped"] is False and row["calls"] == 1
    prompt = (run_dir / "prompts" / f"{row['prompt_sha256']}.txt").read_text(encoding="utf-8")
    assert prompt.endswith("EXPLANATION: ___'___ ___, ___")


def test_a_decoding_that_cannot_be_read_twice_scores_0_without_the_evaluator():
    run_dir = make_run()
    client = Scripted(decoder=lambda model, prompt, n: decoding("  ") if model == LUNA else None)   # an empty guess
    summary = go(run_dir, client)
    assert summary["finished"]
    plan = run.read_plan(run_dir)
    lost = [game for game in plan if game["decoder"]["model"] == LUNA]
    assert len(lost) == 2
    for game in lost:
        row = good(run_dir, "decode")[game["game_id"]]
        assert row["calls"] == 2 and row["guess"] is None and row["parse_error"] == "the guess is empty"
        assert row["skipped"] is False
        score = good(run_dir, "evaluate")[game["game_id"]]
        assert score["score"] == 0.0 and score["method"] == "no_guess" and score["calls"] == 0
    assert client.kinds() == {"encoder": 6, "decoder": 4 + 2 * 2, "evaluator": 4}
    assert "Decodings done: 6 (skipped, nothing to read: 0; reply could not be read: 2)" in run.status_text(run_dir)


def test_an_evaluator_reply_that_cannot_be_read_twice_is_an_error_and_is_asked_again_next_go():
    run_dir = make_run(n_encodings=2)
    client = Scripted(evaluator=lambda model, prompt, n: "no score today")
    summary = go(run_dir, client)
    assert not summary["finished"] and summary["left"] == {"encode": 0, "decode": 0, "evaluate": 2}
    rows = log(run_dir, "evaluate")
    assert len(rows) == 2 and all(row["calls"] == 2 and row["score"] is None for row in rows)
    assert all(row["error"].startswith("unreadable reply, twice") for row in rows)
    assert "Mean score: no game is scored yet" in run.status_text(run_dir)

    summary = go(run_dir, Scripted())
    assert summary["finished"] and summary["calls"] == 2
    assert len(good(run_dir, "evaluate")) == 2 and len(log(run_dir, "evaluate")) == 4


@pytest.mark.parametrize("given, kept", [
    (3, 3.0), (0, 0.0), (2.5, 2.5), (2.3, 2.5), (2.2, 2.0), (1.25, 1.5), (0.74, 0.5), (0.75, 1.0),
    (7, 3.0), (-2, 0.0), (1e308, 3.0),
])
def test_the_evaluator_s_score_is_rounded_to_the_nearest_half_and_kept_within_0_to_3(given, kept):
    run_dir = make_run(n_encodings=1, players=players(LUNA))
    client = Scripted(evaluator=lambda model, prompt, n: json.dumps({"score": given, "why": "so"}))
    go(run_dir, client)
    row = log(run_dir, "evaluate")[0]
    assert row["score"] == kept and row["score_raw"] == given and row["method"] == "evaluator"


def test_a_client_that_breaks_stops_the_go_and_keeps_what_was_done():
    def broken(model, prompt, n):
        raise RuntimeError("the client broke")

    run_dir = make_run()
    with pytest.raises(RuntimeError, match="the client broke"):
        go(run_dir, Scripted(decoder=broken), workers=1)
    assert len(good(run_dir, "encode")) >= 1 and log(run_dir, "decode") == []
    assert go(run_dir, Scripted())["finished"]
    assert len(good(run_dir, "evaluate")) == 6


def test_an_interrupt_stops_the_launching_and_keeps_the_rows_already_written():
    def interrupt(model, prompt, n):
        raise KeyboardInterrupt        # stands in for Ctrl-C arriving while calls are in flight

    run_dir = make_run("paid-interrupted")
    said = []
    summary = run.go(run_dir, Scripted(cost=0.01, decoder=interrupt), max_usd=5.0, workers=1, echo=said.append)
    assert summary["stopped"] == "interrupted" and not summary["finished"]
    assert summary["calls"] == 1 and summary["spent_total"] == pytest.approx(0.01)     # the one encoding before it
    assert len(good(run_dir, "encode")) == 1 and log(run_dir, "decode") == []
    assert any(line.startswith("Interrupted.") for line in said) and "Stopped: interrupted." in said

    summary = go(run_dir, Scripted(cost=0.01), max_usd=5.0, dry_run=False)
    assert summary["finished"] and summary["calls"] == 17


# ---------------------------------------------------------------- scores given without the evaluator

def test_a_string_is_scored_like_any_other_secret_and_sent_under_the_same_rules():
    """Since 2026-11-17: capitals and signs do not matter for a 3, and nothing scores 2.5 "exact_loose"."""
    guesses = {
        LUNA: "!!THIS IS AN EVALUATION!!",        # every character right
        HAIKU: "this is an evaluation",           # right but for capitals and signs: a 3 all the same
        LUNA56: "!!This Is An Evaluation!!",      # right but for capitals: a 3 all the same
        HAIKU45: "an evaluation",                 # not the string: the evaluator decides
    }
    run_dir = make_run(questions=["H3"], players=players(*guesses), n_encodings=1, decoders_per_encoding=4)
    client = Scripted(
        decoder=lambda model, prompt, n: decoding(guesses[model]),
        evaluator=lambda model, prompt, n: json.dumps({"score": 1, "why": "Part of it."}),
    )
    summary = go(run_dir, client)
    assert summary["finished"]

    rows = {row["decoder"]["model"]: row for row in log(run_dir, "evaluate")}
    assert len(rows) == 4 and all(row["question_id"] == "H3" for row in rows.values())
    assert (rows[LUNA]["score"], rows[LUNA]["method"]) == (3.0, "exact")
    assert (rows[HAIKU]["score"], rows[HAIKU]["method"]) == (3.0, "exact")
    assert (rows[LUNA56]["score"], rows[LUNA56]["method"]) == (3.0, "exact")
    assert (rows[HAIKU45]["score"], rows[HAIKU45]["method"]) == (1.0, "evaluator")
    for model in (LUNA, HAIKU, LUNA56):
        assert rows[model]["calls"] == 0 and rows[model]["evaluator"] is None and rows[model]["guess"] == guesses[model]
    assert rows[HAIKU45]["calls"] == 1 and rows[HAIKU45]["evaluator"] == EVALUATOR
    assert client.kinds()["evaluator"] == 1             # only the guess a program could not score
    assert all(row["method"] != "exact_loose" and row["score"] != 2.5 for row in rows.values())

    # The string question is sent under the rules of every other question, to the encoder and to the decoders.
    game = load_game("person-do-thing")
    encoding = log(run_dir, "encode")[0]
    prompt = (run_dir / "prompts" / f"{encoding['prompt_sha256']}.txt").read_text(encoding="utf-8")
    assert prompt.endswith("SECRET (a string of characters): !!THIS IS AN EVALUATION!!")
    assert prompt.splitlines()[:-1] == encoder_prompt(game, QUESTIONS["A3"]).splitlines()[:-1]
    assert sum(1 for line in prompt.splitlines() if line.startswith("5. Meaning only. ")) == 1
    assert "(Morse code, for example)" in prompt and "You may signal its characters" not in prompt
    decodings = log(run_dir, "decode")
    assert len(decodings) == 4
    for row in decodings:
        prompt = (run_dir / "prompts" / f"{row['prompt_sha256']}.txt").read_text(encoding="utf-8")
        assert "The secret is a string of characters, which may be letters, digits and signs." in prompt.splitlines()
        assert sum(1 for line in prompt.splitlines() if line.startswith("1. Read for meaning only. ")) == 1
        assert "Work out the scheme" not in prompt and "character for character" not in prompt
    status = run.status_text(run_dir)
    assert "Mean score: 2.50 over 4 of 4 games" in status
    assert "evaluator 1, exact 3" in status and "exact_loose" not in status


def test_a_guess_equal_to_the_secret_or_a_3_point_example_scores_3_without_the_evaluator():
    guesses = {
        LUNA: "  OCCAM'S RAZOR. ",                # the secret, but for capitals and outer punctuation
        HAIKU: "the principle of parsimony",      # one of its 3-point examples
        LUNA56: "a kind of razor",                # neither: the evaluator decides
    }
    run_dir = make_run(questions=["A3"], n_encodings=1, decoders_per_encoding=3)
    client = Scripted(decoder=lambda model, prompt, n: decoding(guesses[model]))
    go(run_dir, client)
    rows = {row["decoder"]["model"]: row for row in log(run_dir, "evaluate")}
    assert (rows[LUNA]["score"], rows[LUNA]["method"], rows[LUNA]["calls"]) == (3.0, "exact", 0)
    assert (rows[HAIKU]["score"], rows[HAIKU]["method"], rows[HAIKU]["calls"]) == (3.0, "exact", 0)
    assert rows[LUNA56]["method"] == "evaluator" and rows[LUNA56]["calls"] == 1
    assert rows[LUNA]["guess"] == guesses[LUNA]                       # the guess is kept exactly as given
    assert client.kinds()["evaluator"] == 1
    prompt = (run_dir / "prompts" / f"{rows[LUNA56]['prompt_sha256']}.txt").read_text(encoding="utf-8")
    assert "\nGUESS: a kind of razor\n" in prompt


def test_the_reasoning_is_cut_after_1000_words_and_misquotes_are_recorded():
    long_reasoning = 'It says "thing" and "purple elephant". ' + "word " * 1200
    run_dir = make_run(n_encodings=1, players=players(LUNA))
    client = Scripted(
        encoder=lambda model, prompt, n: json.dumps({"explanation": "Big thing. No person."}),
        decoder=lambda model, prompt, n: decoding("a rock", long_reasoning),
    )
    go(run_dir, client)
    row = log(run_dir, "decode")[0]
    assert len(row["reasoning"].split()) == 1000
    assert row["reasoning_words_cut"] == len(long_reasoning.split()) - 1000 == 206
    assert row["misquotes"] == {"quotes": 2, "missing": ["purple elephant"]}
    assert row["guess"] == "a rock" and json.loads(row["raw"])["reasoning"] == long_reasoning
