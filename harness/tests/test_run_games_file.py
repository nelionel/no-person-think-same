"""A plan whose games are listed in a file named, with its sha256, by the config ("games_from")."""
import hashlib
import json

import pytest

from pst import run

A, B, C = "anthropic/claude-haiku-5.5@low", "openai/gpt-6-luna@low", "google/gemini-4-argon@low"


def write(tmp_path, games, **changes):
    path = tmp_path / "configs" / "listed_games.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"games": games}))
    config = {"seed": 1, "versions": ["person-do-thing", "bear-eat-fish"], "questions": ["A3", "B1"],
              "players": [{"model": name.split("@")[0], "effort": "low"} for name in (A, B, C)], "n_encodings": "all",
              "games_from": {"path": "configs/listed_games.json", "sha256": hashlib.sha256(path.read_bytes()).hexdigest()},
              "max_tokens": 100, "evaluator_max_tokens": 100}
    config.update(changes)
    return config


GAMES = [{"version": "person-do-thing", "question_id": "A3", "encoder": A, "decoder": B, "block": 0},
         {"version": "bear-eat-fish", "question_id": "B1", "encoder": B, "decoder": C, "block": 0},
         {"version": "bear-eat-fish", "question_id": "A3", "encoder": C, "decoder": A, "block": 1}]


def test_the_listed_games_become_the_plan_in_their_order(tmp_path, monkeypatch):
    monkeypatch.setattr(run, "PROJECT_ROOT", tmp_path)
    plan = run.build_plan(write(tmp_path, GAMES))
    assert [(g["version"], g["question_id"], g["encoder"]["model"], g["decoder"]["model"], g["block"], g["order"]) for g in plan["games"]] == [
        ("person-do-thing", "A3", "anthropic/claude-haiku-5.5", "openai/gpt-6-luna", 0, 0),
        ("bear-eat-fish-v1", "B1", "openai/gpt-6-luna", "google/gemini-4-argon", 0, 1),
        ("bear-eat-fish-v1", "A3", "google/gemini-4-argon", "anthropic/claude-haiku-5.5", 1, 2)]
    assert not any(g["self_play"] for g in plan["games"])
    # "n_encodings": "all" encodes every (version, question, player): 2 x 2 x 3, of which three are read
    assert len(plan["encodings"]) == 12 and sum(e["games"] for e in plan["encodings"]) == 3
    assert run.sampler_name(write(tmp_path, GAMES)) == "games_file"
    assert run.build_plan(write(tmp_path, GAMES)) == plan
    pinned = {**write(tmp_path, GAMES), "versions": ["person-do-thing", "bear-eat-fish-v1"]}
    assert run.build_plan(pinned, historical=True) == plan


def test_only_what_the_games_read_is_encoded_when_a_number_is_given(tmp_path, monkeypatch):
    monkeypatch.setattr(run, "PROJECT_ROOT", tmp_path)
    plan = run.build_plan(write(tmp_path, GAMES, n_encodings=3))
    assert len(plan["encodings"]) == 3 and all(e["games"] == 1 for e in plan["encodings"])


@pytest.mark.parametrize("change, said", [
    (lambda g: g[0].update(decoder=A), "decoding its own explanation"),
    (lambda g: g[0].update(decoder="nobody@low"), "not among the config's players"),
    (lambda g: g[0].update(version="thing-do-thing"), "does not list"),
    (lambda g: g[0].update(question_id="C1"), "does not list"),
    (lambda g: g.append(dict(g[0])), "repeats an earlier game"),
    (lambda g: g[0].update(block=-1), "block"),
    (lambda g: g.clear(), "lists no game"),
])
def test_a_game_the_config_does_not_allow_is_refused(tmp_path, monkeypatch, change, said):
    monkeypatch.setattr(run, "PROJECT_ROOT", tmp_path)
    games = [dict(g) for g in GAMES]
    change(games)
    with pytest.raises(run.RunError, match=said):
        run.build_plan(write(tmp_path, games))


def test_a_changed_or_missing_file_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(run, "PROJECT_ROOT", tmp_path)
    config = write(tmp_path, GAMES)
    (tmp_path / "configs" / "listed_games.json").write_text(json.dumps({"games": GAMES[:2]}))
    with pytest.raises(run.RunError, match="sha256 differs"):
        run.build_plan(config)
    (tmp_path / "configs" / "listed_games.json").unlink()
    with pytest.raises(run.RunError, match="cannot read the games file"):
        run.build_plan(config)


def test_games_from_excludes_the_other_ways_of_choosing_decoders(tmp_path, monkeypatch):
    monkeypatch.setattr(run, "PROJECT_ROOT", tmp_path)
    with pytest.raises(run.RunError, match="exactly one of the three"):
        run.build_plan(write(tmp_path, GAMES, decoders_per_encoding=1))
    with pytest.raises(run.RunError, match="games_from must be"):
        run.build_plan(write(tmp_path, GAMES, games_from="configs/listed_games.json"))
