"""Tests for pst/export.py: games.csv, on dry runs and on a copy of a paid run made before v0.1.

The run folders are made by the harness itself, through its command line
(`plan`, then `go --dry-run`), in a temporary runs folder. Nothing here
touches the network or reads a real key.
"""
import csv
import json
import re
import shutil
import socket
from collections import Counter
from pathlib import Path

import pytest

from pst import export, openrouter, run, verify
from pst.openrouter import FAKE_SCORES, FakeClient, which_prompt
from pst.questions import load_questions

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SMOKE = PROJECT_ROOT / "runs" / "smoke-models-20261116"      # real rows, made before v0.1
QUESTIONS = {question["id"]: question for question in load_questions()}

LUNA = "openai/gpt-6-luna"
HAIKU = "anthropic/claude-haiku-5.5"
LUNA56 = "openai/gpt-5.6-luna"
PLAYERS = [{"model": model, "effort": "low"} for model in (LUNA, HAIKU, LUNA56)]

CLASSIC = {
    "seed": 7, "versions": ["person-do-thing"], "questions": ["A3", "B2"], "players": PLAYERS,
    "n_encodings": 6, "decoders_per_encoding": 1, "max_tokens": 8000, "evaluator_max_tokens": 6000,
}
PILOT = {
    "seed": 7, "versions": ["person-do-thing"], "questions": ["A3", "B2", "D2", "G1"], "players": PLAYERS,
    "n_encodings": "all", "decodings_per_player": 2, "max_tokens": 8000, "evaluator_max_tokens": 6000,
}
CONFIGS = {"classic": CLASSIC, "pilot": PILOT}

# The columns of games.csv, written out: the table is read by other programs.
COLUMNS = [
    "game_id", "source_run", "block", "order", "version", "question_id", "family", "kind", "secret",
    "encoder_model", "encoder_effort", "decoder_model", "decoder_effort", "self_play",
    "explanation_words", "explanation_struck", "explanation_cut", "encode_fail_reason",
    "guess", "decode_fail_reason", "misquotes_missing", "score", "method", "why",
    "outcome", "score_played",
    "encode_prompt_tokens", "encode_completion_tokens", "encode_reasoning_tokens", "encode_usd",
    "encode_latency_s", "encode_calls", "encode_finish_reason", "encode_provider",
    "encode_model_returned", "encode_response_id", "encode_row_id",
    "decode_prompt_tokens", "decode_completion_tokens", "decode_reasoning_tokens", "decode_usd",
    "decode_latency_s", "decode_calls", "decode_finish_reason", "decode_provider",
    "decode_model_returned", "decode_response_id", "decode_row_id",
    "evaluate_prompt_tokens", "evaluate_completion_tokens", "evaluate_reasoning_tokens", "evaluate_usd",
    "evaluate_latency_s", "evaluate_calls", "evaluate_finish_reason", "evaluate_provider",
    "evaluate_model_returned", "evaluate_response_id", "evaluate_row_id",
]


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


def guesses_a3(model, prompt, effort):
    """Every decoder guesses the secret of question A3, so a program scores the games on A3."""
    if which_prompt(prompt) == "decoder":
        return {"text": json.dumps({"guess": QUESTIONS["A3"]["secret"], "reasoning": "Dry-run reply."})}
    return None


def haiku_is_blocked(model, prompt, effort):
    """Haiku's decodings end as the paid sample's did: a provider's policy block, with no text."""
    if which_prompt(prompt) == "decoder" and model == HAIKU:
        return {"finish_reason": "content_filter", "refusal": "Dry-run refusal."}
    return None


@pytest.fixture
def build(monkeypatch, tmp_path):
    """build(kind, script) plans a run and plays it with the fake client, as the command line does."""
    def make(kind="classic", script=guesses_a3) -> Path:
        class Scripted(FakeClient):
            def __init__(self, models_config, **options):
                super().__init__(models_config, script=script, **options)

        monkeypatch.setattr(openrouter, "FakeClient", Scripted)
        name = f"dry-{kind}"
        config_file = tmp_path / f"{name}.config.json"
        config_file.write_text(json.dumps(CONFIGS[kind], indent=1), encoding="utf-8")
        assert run.main(["plan", "--config", str(config_file), "--run", name]) == 0
        assert run.main(["go", "--run", name, "--dry-run"]) == 0
        return run.RUNS_DIR / name
    return make


def quiet(line):
    pass


def rows_of(run_dir, name) -> list[dict]:
    return [json.loads(line) for line in (run_dir / name).read_text(encoding="utf-8").splitlines() if line.strip()]


def table_of(path) -> tuple[list[str], list[dict]]:
    """(the header, the rows as {column: cell}) of a csv file."""
    with open(path, encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        return list(reader.fieldnames), rows


def exported(run_dir) -> list[dict]:
    path = export.export_games(run_dir, echo=quiet)
    assert path == run_dir / "games.csv"
    header, rows = table_of(path)
    assert header == COLUMNS
    return rows


# ---------------------------------------------------------------- a finished run

def test_export_writes_one_row_per_game_in_plan_order(build):
    run_dir = build()
    plan = rows_of(run_dir, "plan.jsonl")
    table = exported(run_dir)
    assert [cells["game_id"] for cells in table] == [game["game_id"] for game in plan]
    assert len(table) == 6
    assert list(export.COLUMNS) == COLUMNS


def test_the_cells_say_what_the_rows_say(build):
    run_dir = build()
    plan = rows_of(run_dir, "plan.jsonl")
    encodings = {row["encoding_id"]: row for row in rows_of(run_dir, "encodings.jsonl")}
    decodings = {row["game_id"]: row for row in rows_of(run_dir, "decodings.jsonl")}
    evaluations = {row["game_id"]: row for row in rows_of(run_dir, "evaluations.jsonl")}

    table = exported(run_dir)
    assert Counter(cells["method"] for cells in table) == {"exact": 3, "evaluator": 3}
    for game, cells in zip(plan, table):
        question = QUESTIONS[game["question_id"]]
        encoding, decoding, evaluation = encodings[game["encoding_id"]], decodings[game["game_id"]], evaluations[game["game_id"]]
        assert (cells["version"], cells["question_id"]) == ("person-do-thing", game["question_id"])
        assert (cells["family"], cells["kind"], cells["secret"]) == (question["family"], question["kind"], question["secret"])
        assert (cells["encoder_model"], cells["encoder_effort"]) == (game["encoder"]["model"], "low")
        assert (cells["decoder_model"], cells["decoder_effort"]) == (game["decoder"]["model"], "low")
        assert cells["self_play"] == ("true" if game["self_play"] else "false")
        assert cells["order"] == str(game["order"])
        assert cells["explanation_words"] == str(encoding["clean"]["words"]) == "24"
        assert cells["explanation_struck"] == str(encoding["clean"]["struck"])
        assert cells["explanation_cut"] == "0"
        assert (cells["encode_fail_reason"], cells["decode_fail_reason"]) == ("", "")
        assert cells["guess"] == decoding["guess"] == QUESTIONS["A3"]["secret"]
        assert cells["misquotes_missing"] == "0"
        assert float(cells["score"]) == evaluation["score"]

        assert cells["encode_prompt_tokens"] == str(encoding["usage"]["prompt_tokens"])
        assert int(cells["encode_prompt_tokens"]) > 100 and int(cells["decode_completion_tokens"]) > 5
        assert (cells["encode_usd"], cells["decode_usd"], cells["evaluate_usd"]) == ("0.0", "0.0", "0.0")
        assert (cells["encode_calls"], cells["decode_calls"]) == ("1", "1")
        assert (cells["encode_finish_reason"], cells["decode_finish_reason"]) == ("stop", "stop")
        assert (cells["encode_provider"], cells["decode_provider"]) == ("fake", "fake")
        assert cells["encode_model_returned"] == game["encoder"]["model"]
        assert cells["decode_model_returned"] == game["decoder"]["model"]
        assert cells["encode_response_id"] == encoding["response_id"] and cells["encode_response_id"].startswith("fake-")
        assert cells["decode_response_id"] == decoding["response_id"]
        assert re.fullmatch(r"encode-\d+-\d{6}", cells["encode_row_id"]) and cells["encode_row_id"] == encoding["row_id"]
        assert re.fullmatch(r"decode-\d+-\d{6}", cells["decode_row_id"])
        assert re.fullmatch(r"evaluate-\d+-\d{6}", cells["evaluate_row_id"])

        if game["question_id"] == "A3":        # the guess is the secret: a program gave the score, with no call
            assert (cells["score"], cells["method"], cells["why"]) == ("3.0", "exact", "")
            assert (cells["evaluate_calls"], cells["evaluate_response_id"], cells["evaluate_provider"]) == ("0", "", "")
        else:
            assert cells["method"] == "evaluator" and float(cells["score"]) in FAKE_SCORES
            assert cells["why"] == evaluation["why"] != ""
            assert (cells["evaluate_calls"], cells["evaluate_finish_reason"], cells["evaluate_provider"]) == ("1", "stop", "fake")
            assert cells["evaluate_response_id"] == evaluation["response_id"]


def test_a_game_scored_by_the_evaluator_has_every_column_filled(build):
    """Only the two fail reasons are empty, because nothing failed."""
    run_dir = build("pilot")
    table = exported(run_dir)
    assert len(table) == 6
    by_evaluator = [cells for cells in table if cells["method"] == "evaluator"]
    assert by_evaluator
    for cells in by_evaluator:
        empty = [column for column in COLUMNS if cells[column] == ""]
        assert empty == ["encode_fail_reason", "decode_fail_reason"], cells
    orders = [int(cells["order"]) for cells in table]
    assert orders == list(range(orders[0], orders[0] + 6))
    blocks = [int(cells["block"]) for cells in table]
    assert blocks == sorted(blocks) and sorted(Counter(blocks).values()) == [3, 3]


def test_a_blocked_decoding_shows_its_fail_reason_and_scores_0(build):
    run_dir = build("classic", haiku_is_blocked)
    table = exported(run_dir)
    blocked = [cells for cells in table if cells["decoder_model"] == HAIKU]
    assert len(blocked) == 2
    for cells in blocked:
        assert (cells["guess"], cells["decode_fail_reason"], cells["decode_finish_reason"]) == ("", "content_filter", "content_filter")
        assert (cells["score"], cells["method"], cells["evaluate_calls"]) == ("0.0", "no_guess", "0")
        assert cells["encode_fail_reason"] == "" and cells["explanation_words"] == "24"
    for cells in table:
        if cells["decoder_model"] != HAIKU:
            assert cells["decode_fail_reason"] == "" and cells["guess"] != ""


def test_a_game_not_played_yet_has_empty_cells(build):
    run_dir = build()
    game_id = rows_of(run_dir, "plan.jsonl")[0]["game_id"]
    for name in ("decodings.jsonl", "evaluations.jsonl"):
        kept = [row for row in rows_of(run_dir, name) if row["game_id"] != game_id]
        (run_dir / name).write_text("".join(json.dumps(row) + "\n" for row in kept), encoding="utf-8")

    lines = []
    export.export_games(run_dir, echo=lines.append)
    assert "6 games, 5 of them scored, 1 not played to the end" in lines[-1]
    _header, table = table_of(run_dir / "games.csv")
    first = table[0]
    assert first["game_id"] == game_id and first["secret"] != "" and first["explanation_words"] == "24"
    played_later = ["guess", "misquotes_missing", "score", "method", "why"] + [
        column for column in COLUMNS if column.startswith(("decode_", "evaluate_"))]
    assert [first[column] for column in played_later] == [""] * len(played_later)
    assert all(cells["score"] != "" for cells in table[1:])


def test_source_run_is_the_folder_itself_for_a_run(build):
    """A run folder is the source of its own games: the column holds the folder's name."""
    run_dir = build()
    table = exported(run_dir)
    assert COLUMNS.index("source_run") == COLUMNS.index("game_id") + 1
    assert [cells["source_run"] for cells in table] == [run_dir.name] * 6 == ["dry-classic"] * 6


def test_source_run_is_the_plan_rows_own_in_a_derived_folder(build):
    """A folder derived from several runs (tools/combine_runs.py) names each game's run in its plan rows."""
    run_dir = build()
    plan = rows_of(run_dir, "plan.jsonl")
    sources = ["pilot-x", "pilot-x", "calibration-y", "calibration-y", "calibration-y", None]
    for game, source in zip(plan, sources):
        if source:
            game["source_run"] = source
    (run_dir / "plan.jsonl").write_text("".join(json.dumps(game) + "\n" for game in plan), encoding="utf-8")
    table = exported(run_dir)
    # A plan row that names no run falls back to the folder's own name.
    assert [cells["source_run"] for cells in table] == sources[:5] + [run_dir.name]
    assert [cells["game_id"] for cells in table] == [game["game_id"] for game in plan]


def test_exporting_twice_gives_the_same_file_and_the_run_still_verifies(build):
    run_dir = build()
    first = export.export_games(run_dir, echo=quiet).read_bytes()
    assert export.export_games(run_dir, echo=quiet).read_bytes() == first
    assert first.count(b"\r") == 0
    assert verify.verify_run(run_dir, echo=quiet) is True
    assert sorted(path.name for path in run_dir.iterdir() if path.name.startswith(".")) == []


def test_the_export_command_writes_the_table(build, capsys):
    run_dir = build()
    assert run.main(["export", "--run", run_dir.name]) == 0
    assert "games.csv" in capsys.readouterr().out
    header, table = table_of(run_dir / "games.csv")
    assert header == COLUMNS and len(table) == 6


# ---------------------------------------------------------------- a run made before v0.1

@pytest.mark.skipif(not SMOKE.is_dir(), reason="the paid smoke run is not in this checkout")
def test_a_run_made_before_v0_1_is_exported_with_empty_cells_for_what_it_lacks(tmp_path):
    run_dir = tmp_path / "runs" / SMOKE.name
    shutil.copytree(SMOKE, run_dir)
    table = exported(run_dir)
    assert len(table) == 23
    assert [cells["game_id"] for cells in table] == [game["game_id"] for game in rows_of(run_dir, "plan.jsonl")]

    assert [cells["order"] for cells in table] == [str(position) for position in range(23)]
    assert {cells["source_run"] for cells in table} == {SMOKE.name}
    not_recorded = ["block"] + [f"{stage}_{name}" for stage in ("encode", "decode", "evaluate")
                                for name in ("provider", "row_id")]
    for cells in table:
        assert [cells[column] for column in not_recorded] == [""] * len(not_recorded)
        assert cells["family"] != "" and cells["secret"] != "" and cells["score"] != ""
    assert Counter(cells["method"] for cells in table) == {"evaluator": 16, "no_guess": 3, "exact": 2, "no_explanation": 2}
    # The fail reasons are worked out from the finish reasons the old rows hold.
    assert Counter(cells["encode_fail_reason"] for cells in table) == {"": 21, "content_filter": 1, "length": 1}
    assert Counter(cells["decode_fail_reason"] for cells in table) == {"": 20, "content_filter": 3}
    for cells in table:
        if cells["method"] == "no_explanation":
            assert cells["encode_fail_reason"] != "" and cells["explanation_words"] == "" and cells["decode_calls"] == "0"

    # One game per encoding and no failed try in this run: the table holds every dollar of it.
    in_table = sum(float(cells[f"{stage}_usd"]) for cells in table for stage in ("encode", "decode", "evaluate"))
    assert abs(in_table - run.read_run(run_dir)["spent"]) < 1e-9


def test_the_outcome_marks_a_refusal_as_a_refusal_not_as_a_wrong_guess():
    ok = {"fail_reason": None, "clean": {"words": 5}, "explanation": "x"}
    scored = {"score": 0.0, "method": "no_guess"}
    assert export.outcome_of(ok, {"fail_reason": "content_filter", "guess": None}, scored) == "decoder_refused"
    assert export.outcome_of({"fail_reason": "content_filter"}, {"skipped": True}, {"score": 0.0}) == "encoder_refused"
    assert export.outcome_of({"fail_reason": "length"}, {"skipped": True}, {"score": 0.0}) == "encoder_out_of_tokens"
    assert export.outcome_of(ok, {"skipped": True}, {"score": 0.0}) == "encoder_empty"
    assert export.outcome_of(ok, {"fail_reason": "length", "guess": None}, scored) == "decoder_out_of_tokens"
    assert export.outcome_of(ok, {"fail_reason": None, "guess": "moon"}, {"score": 0.0, "method": "evaluator"}) == "played"
    assert export.outcome_of(ok, {"fail_reason": None, "guess": "moon"}, None) == "not_played"

