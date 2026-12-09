"""Plan a run, make its calls, and report on it.

    python -m pst.run plan   --config FILE --run NAME [--force]
    python -m pst.run go     --run NAME --max-usd X [--workers N] [--per-model N]
                             [--evaluator-parallel N] [--blocks N]
                             [--stage encode|decode|evaluate|all] [--dry-run]
    python -m pst.run status --run NAME
    python -m pst.run verify --run NAME
    python -m pst.run export --run NAME

A run is the folder runs/NAME:

    config.json            the config the plan was sampled from
    plan.jsonl             one row per game, in the order the games are played
    plan_encodings.jsonl   one row per encoding of the plan, whether or not a game reads it
    manifest.json          the code, the files and the settings the run was made with,
                           and one entry per plan or go command
    code_diff_<n>.patch    `git diff HEAD` at command n, when the code differed from its commit
    openrouter_models.json OpenRouter's public entry for every model of the run
    encodings.jsonl        one row per encoding asked for
    decodings.jsonl        one row per decoding asked for, or skipped
    evaluations.jsonl      one row per score
    responses.jsonl        the whole reply body of every call that got one
    prompts/<sha256>.txt   every distinct prompt that was sent, once

The three logs are only ever added to. A row whose "error" is null settles
its encoding or its game, and is never redone; if a key has several such
rows the newest wins. A row with an error is a try that settled nothing: its
dollars still count, and the next `go` tries again.

One row may stand for two calls: when a reply that ended normally cannot be
read, the same prompt is sent once more. The row's "usage" is then the sum
over both calls, and "first_try" keeps the reply that could not be read. A
reply cut short by a filter (finish_reason "content_filter") or by max_tokens
("length") is not asked for again: the paid sample showed it comes back the same.

What a row holds, besides the fields that say which encoding or game it is
(decodings and evaluations also carry the game's "block" and "order" in the plan):

    row_id             names the row within the run: "<stage>-<n of the go>-<counter>"
    ts                 when the row was written, UTC
    invocation         the n of the go that wrote the row, as in manifest.json
    harness_version    the commit of the code that wrote it, with "+dirty" when the code differed
    prompt_sha256      names the prompt's file in prompts/
    raw                the reply text as it came (of the last call, if there were two)
    parse_error        why the reply could not be read, or null
    usage              prompt_tokens, completion_tokens (reasoning included),
                       reasoning_tokens, cost in dollars, cost_estimated
    latency_s, attempts, downgrades, finish_reason, model_returned,
    response_id, http_status, max_tokens     as the client reported them
    request            the body sent, with the prompt replaced by its sha256
    tries              one entry per HTTP request of the call
    provider, native_finish_reason, created, system_fingerprint, refusal
                       from the reply, when it gave them
    calls              calls made for the row: 0, 1 or 2
    first_try          the first call's fields (the same ones) when calls is 2, else null
    fail_reason        null when the row has what its stage is for (an explanation,
                       a guess, a score); otherwise
                         "content_filter"  the provider blocked the reply
                         "length"          max_tokens ran out before an answer came
                         "unreadable"      the reply could not be read
                         "call_error"      the call failed; "error" says how
    dry_run            true when the fake client answered
    error              null when the row settles its key

    encodings:    explanation (as written), clean (text, words, struck, dropped, cut)
    decodings:    skipped, skip_reason, guess, reasoning (cut at 1000 words),
                  reasoning_words_cut, misquotes (quotes, missing)
    evaluations:  guess, score, method, score_raw, why, evaluator, cause
                  method is "evaluator", "exact", "exact_loose" (a program scored
                  it), "no_explanation" (the decoding was skipped) or "no_guess"
                  (the decoder gave no guess that could be read); for the last
                  two, cause is the fail_reason of the encoding or decoding row
                  that left nothing to score

An encoding or a decoding with a fail_reason other than "call_error" still
settles its key: it has failed, and that is the result (the game scores 0).
An evaluation with a fail_reason settles nothing, and the next go asks again.

A line of responses.jsonl is {"row_id", "stage", "try" (1 or 2), "response_id",
"body"}; it is written as soon as the call returns, before the row it belongs to.
When the client needed several HTTP requests for a call, the replies before the
last one (errors it tried again after) are lines too, written first; such a
line also has "http_try", the n of that request in the row's "tries".
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import math
import os
import random
import re
import sys
import threading
import time
from collections import deque
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from pst import openrouter, provenance
from pst.clean import clean_for_game
from pst.games import BEAR_V0, BEAR_V1, GAME_IDS, RECORDED_GAME_IDS, PROJECT_ROOT, current_game_id, load_game
from pst.parse import parse_reply
from pst.prompts import decoder_prompt, encoder_prompt, evaluator_prompt
from pst.questions import load_questions
from pst.sample import pilot_plan
from pst.score import cut_words, misquotes, shortcut

RUNS_DIR = PROJECT_ROOT / "runs"
MODELS_FILE = PROJECT_ROOT / "configs" / "models_v0.json"

CONFIG_FILE = "config.json"
PLAN_FILE = "plan.jsonl"
PLAN_ENCODINGS_FILE = "plan_encodings.jsonl"
MANIFEST_FILE = "manifest.json"
MODELS_SNAPSHOT_FILE = "openrouter_models.json"
RESPONSES_FILE = "responses.jsonl"
PROMPTS_DIR = "prompts"
LOCK_FILE = "go.lock"

STAGES = ("encode", "decode", "evaluate")
LOG_FILES = {"encode": "encodings.jsonl", "decode": "decodings.jsonl", "evaluate": "evaluations.jsonl"}
# The field that says what a row of each log is about.
KEY = {"encode": "encoding_id", "decode": "game_id", "evaluate": "game_id"}
# The field that holds the model called at each stage.
ROLE = {"encode": "encoder", "decode": "decoder", "evaluate": "evaluator"}
# When several things are ready, the one nearest to finishing a game goes first.
LAUNCH_ORDER = ("evaluate", "decode", "encode")

REQUIRED_KEYS = ("seed", "versions", "questions", "players", "n_encodings", "max_tokens", "evaluator_max_tokens")
# How the decoders are chosen: a config gives exactly one of the three. "games_from" names a file
# that lists the games outright (tools/make_matched_plan.py writes one), with its sha256.
DECODER_KEYS = ("decoders_per_encoding", "decodings_per_player", "games_from")
# A key a config may leave out: {"high": 32000, ...} gives the players at a reasoning level their
# own max_tokens, as encoders and as decoders. A level it does not name uses "max_tokens".
BY_EFFORT_KEY = "max_tokens_by_effort"
CONFIG_KEYS = REQUIRED_KEYS + DECODER_KEYS + (BY_EFFORT_KEY,)

GAME_FIELDS = ("game_id", "encoding_id", "version", "question_id", "encoder", "decoder", "self_play")
PLAN_FIELDS = GAME_FIELDS + ("block", "order")
ENCODING_FIELDS = ("encoding_id", "version", "question_id", "encoder")

DEFAULT_WORKERS = 32
DEFAULT_PER_MODEL = 6
DEFAULT_EVALUATOR_PARALLEL = 12
PAUSE_AFTER_429_S = 60       # how long a model is left alone after an HTTP 429
REASONING_MAX_WORDS = 1000
CHARS_PER_TOKEN = 4          # for the worst-case price of a prompt
PROGRESS_EVERY_S = 15
DRY_PREFIX = "dry-"
RUN_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")

# A reply that ended in one of these ways is not asked for again.
NO_RETRY_FINISH = ("content_filter", "length")
FAIL_REASONS = ("content_filter", "length", "unreadable", "call_error")
# What the client's result holds besides the fields a v0 row kept ("raw", the whole body, goes to responses.jsonl).
CLIENT_EXTRAS = ("request", "tries", "provider", "native_finish_reason", "created", "system_fingerprint", "refusal")
# How a go ended, in the manifest's words, by why it stopped launching.
OUTCOMES = {None: "finished", "money": "money_cap", "interrupted": "interrupted", "error": "error"}

# What a row holds in place of a reply when no call was made for it.
NO_CALL = {
    "prompt_sha256": None, "max_tokens": None, "raw": None,
    "usage": {"prompt_tokens": 0, "completion_tokens": 0, "reasoning_tokens": 0,
              "cost": 0.0, "cost_estimated": False},
    "latency_s": 0.0, "attempts": 0, "downgrades": [],
    "finish_reason": None, "model_returned": None, "response_id": None, "http_status": None,
    "request": None, "tries": [], "provider": None, "native_finish_reason": None,
    "created": None, "system_fingerprint": None, "refusal": None,
    "calls": 0, "first_try": None, "fail_reason": None,
}

NO_EXPLANATION = {"explanation": None, "clean": None}
NO_DECODING = {"guess": None, "reasoning": None, "reasoning_words_cut": 0, "misquotes": None}


class RunError(Exception):
    """Something the person at the command line has to put right. The message says what."""


# ---------------------------------------------------------------- small helpers

def now() -> str:
    """The time now: UTC, ISO 8601."""
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def read_json(path) -> object:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_atomic(path: Path, data: bytes) -> None:
    """Write the whole file or nothing: a reader never sees half of it."""
    tmp = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def write_jsonl(path: Path, rows: list[dict]) -> None:
    write_atomic(path, "".join(json.dumps(row) + "\n" for row in rows).encode("utf-8"))


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def load_models() -> dict:
    return read_json(MODELS_FILE)


def player_name(player: dict) -> str:
    """A player is a model at one reasoning level: "anthropic/claude-opus-5@low"."""
    return f"{player['model']}@{player['effort'] or 'default'}"


def usd(amount: float) -> str:
    return f"${amount:.4f}"


def run_dir_for(name: str) -> Path:
    if not RUN_NAME.fullmatch(name):
        raise RunError(f"a run name is letters, digits, dots, hyphens and underscores; got {name!r}")
    return RUNS_DIR / name


# ---------------------------------------------------------------- the config and the plan

def check_config(config, models_config: dict, known_question_ids: list[str]) -> tuple[list[dict], list[str]]:
    """The players and the question ids a config asks for. Raises RunError when it cannot be planned."""
    if not isinstance(config, dict):
        raise RunError("the config must be a JSON object")
    unknown = sorted(set(config) - set(CONFIG_KEYS))
    if unknown:
        raise RunError(f"the config has keys this harness does not know: {', '.join(unknown)}")
    missing = [key for key in REQUIRED_KEYS if key not in config]
    if missing:
        raise RunError(f"the config lacks: {', '.join(missing)}")
    if sum(1 for key in DECODER_KEYS if key in config) != 1:
        raise RunError("the config must give decoders_per_encoding, decodings_per_player or games_from: "
                       "exactly one of the three")

    if isinstance(config["seed"], bool) or not isinstance(config["seed"], int):
        raise RunError(f"seed must be a whole number, got {config['seed']!r}")

    versions = config["versions"]
    if not isinstance(versions, list) or not versions:
        raise RunError("versions must be a list with at least one game version")
    for version in versions:
        if version not in RECORDED_GAME_IDS:
            raise RunError(f"unknown game version {version!r}; the versions are {', '.join(GAME_IDS)}")
    _no_repeats("versions", versions)

    if config["questions"] == "all":
        question_ids = list(known_question_ids)
    else:
        question_ids = config["questions"]
        if not isinstance(question_ids, list) or not question_ids:
            raise RunError('questions must be "all" or a list of question ids')
        for qid in question_ids:
            if qid not in known_question_ids:
                raise RunError(f"unknown question {qid!r}")
        _no_repeats("questions", question_ids)

    players = players_of(config["players"], models_config)

    cells = len(versions) * len(question_ids)
    if config["n_encodings"] != "all":
        n_encodings = _whole(config, "n_encodings", 1, 'n_encodings must be "all" or a whole number of 1 or more')
        if n_encodings > len(players) * cells:
            raise RunError(
                f"n_encodings is {n_encodings}, but {len(players)} players, {len(versions)} versions and "
                f"{len(question_ids)} questions allow only {len(players) * cells} different encodings"
            )

    if "games_from" in config:
        source = config["games_from"]
        if (not isinstance(source, dict) or set(source) != {"path", "sha256"}
                or not all(isinstance(source[key], str) and source[key] for key in source)):
            raise RunError('games_from must be {"path": a file under the project folder, "sha256": its sha256}')
    elif "decodings_per_player" in config:
        per_player = _whole(config, "decodings_per_player", 1)
        if config["n_encodings"] != "all":
            raise RunError('decodings_per_player needs "n_encodings": "all": every player encodes every question')
        if len(players) < 2:
            raise RunError("decodings_per_player needs at least 2 players: nobody decodes their own encoding")
        if per_player > cells:
            raise RunError(
                f"decodings_per_player is {per_player}, but {len(versions)} versions and {len(question_ids)} "
                f"questions give only {cells} to decode, and a decoder never gets the same one twice"
            )
        if config["seed"] < 0:
            raise RunError(f"seed must be 0 or more with decodings_per_player, got {config['seed']}")
    else:
        per_encoding = _whole(config, "decoders_per_encoding", 1)
        if per_encoding > len(players):
            raise RunError(f"decoders_per_encoding is {per_encoding}, but there are only {len(players)} players")
    _whole(config, "max_tokens", 1)
    _whole(config, "evaluator_max_tokens", 1)
    if BY_EFFORT_KEY in config:
        by_effort = config[BY_EFFORT_KEY]
        if not isinstance(by_effort, dict) or not by_effort:
            raise RunError(f'{BY_EFFORT_KEY} must be an object from a reasoning level to its max_tokens, '
                           f'such as {{"high": 32000}}; got {by_effort!r}')
        for effort in by_effort:
            if effort not in openrouter.EFFORTS:
                raise RunError(f"{BY_EFFORT_KEY} names the effort {effort!r}; "
                               f"the levels are {', '.join(openrouter.EFFORTS)}")
            _whole(by_effort, effort, 1, f"{BY_EFFORT_KEY} must give {effort} a whole number of 1 or more")
    return players, question_ids


def max_tokens_of(config: dict, player: dict) -> int:
    """The max_tokens of a player's calls, as encoder and as decoder.

    That of its reasoning level when the config's max_tokens_by_effort names
    the level, else the config's max_tokens. So a level can keep one ceiling in
    every run, whatever the other levels of the run need.
    """
    return config.get(BY_EFFORT_KEY, {}).get(player["effort"], config["max_tokens"])


def players_of(wanted, models_config: dict) -> list[dict]:
    """The players a config's "players" names, in the order of the models file.

    "all" is every model at each of its levels. {"efforts": ["low", ...]} is
    every model at those of its levels; a model that lacks a level is left out
    for that level. A list names the players one by one.
    """
    models = {entry["id"]: entry for entry in models_config["models"]}
    if wanted == "all":
        return [{"model": entry["id"], "effort": effort}
                for entry in models_config["models"] for effort in entry["efforts"]]

    if isinstance(wanted, dict):
        efforts = wanted.get("efforts")
        if set(wanted) != {"efforts"} or not isinstance(efforts, list) or not efforts:
            raise RunError('players given as an object must be {"efforts": [level, ...]}')
        for effort in efforts:
            if effort not in openrouter.EFFORTS:
                raise RunError(f"players asks for the effort {effort!r}; "
                               f"the levels are {', '.join(openrouter.EFFORTS)}")
        _no_repeats("players.efforts", efforts)
        players = [{"model": entry["id"], "effort": effort}
                   for entry in models_config["models"] for effort in efforts if effort in entry["efforts"]]
        if not players:
            raise RunError(f"no model in {MODELS_FILE.name} has the effort {' or '.join(efforts)}")
        return players

    if not isinstance(wanted, list) or not wanted:
        raise RunError('players must be "all", {"efforts": [level, ...]}, or a list of {"model": id, "effort": level}')
    for player in wanted:
        if not isinstance(player, dict) or set(player) != {"model", "effort"}:
            raise RunError(f'each player must be {{"model": id, "effort": level}}, got {player!r}')
        check_player("the config", player, models)
    players = [{"model": player["model"], "effort": player["effort"]} for player in wanted]
    _no_repeats("players", [player_name(player) for player in players])
    return players


def check_player(where: str, player: dict, models: dict[str, dict]) -> None:
    if player["model"] not in models:
        raise RunError(f"{where} names the model {player['model']!r}, which is not in {MODELS_FILE.name}")
    if player["effort"] is not None and player["effort"] not in openrouter.EFFORTS:
        raise RunError(
            f"{where} gives {player['model']} the effort {player['effort']!r}; "
            f"the levels are {', '.join(openrouter.EFFORTS)}, or null"
        )


def _whole(config: dict, key: str, minimum: int, said: str | None = None) -> int:
    value = config[key]
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise RunError(f"{said or f'{key} must be a whole number of {minimum} or more'}, got {value!r}")
    return value


def _no_repeats(what: str, values: list) -> None:
    repeated = sorted({str(value) for value in values if values.count(value) > 1})
    if repeated:
        raise RunError(f"{what} lists {', '.join(repeated)} more than once")


def sampler_name(config: dict) -> str:
    """Which sampler gives a config's games: "pilot_plan", "sample_plan", or "games_file" for a listed plan."""
    if "games_from" in config:
        return "games_file"
    return "pilot_plan" if "decodings_per_player" in config else "sample_plan"


def games_from_file(config: dict, players: list[dict], question_ids: list[str]) -> tuple[list[dict], list[tuple]]:
    """The games a file lists outright, as plan rows, and the cells to encode.

    The file is JSON with "games": a list of {"version", "question_id", "encoder",
    "decoder", "block"}, players written as "model@effort". It must be the file
    whose sha256 the config names, so the same config always gives the same plan.
    Every game must use a version, a question and two different players of the
    config. With "n_encodings": "all" every (version, question, player) is
    encoded; otherwise only what the games read.
    """
    source = config["games_from"]
    path = PROJECT_ROOT / source["path"]
    try:
        data = path.read_bytes()
    except OSError as problem:
        raise RunError(f"cannot read the games file {source['path']}: {problem.strerror}") from None
    if hashlib.sha256(data).hexdigest() != source["sha256"]:
        raise RunError(f"the games file {source['path']} is not the one this config names: its sha256 differs")
    try:
        listed = json.loads(data)["games"]
    except (ValueError, KeyError, TypeError):
        raise RunError(f"the games file {source['path']} is not JSON with a list under \"games\"") from None
    by_name = {player_name(player): player for player in players}
    games, seen = [], set()
    for order, game in enumerate(listed):
        where = f"game {order + 1} of {source['path']}"
        if not isinstance(game, dict):
            raise RunError(f"{where} is not an object")
        version = game.get("version")
        if version not in config["versions"]:
            version = current_game_id(version)
        if version not in config["versions"] or game.get("question_id") not in question_ids:
            raise RunError(f"{where} uses a version or a question that the config does not list")
        encoder, decoder = by_name.get(game.get("encoder")), by_name.get(game.get("decoder"))
        if encoder is None or decoder is None:
            raise RunError(f"{where} names a player that is not among the config's players")
        if encoder == decoder:
            raise RunError(f"{where} has a player decoding its own explanation")
        block = game.get("block")
        if block is not None and (isinstance(block, bool) or not isinstance(block, int) or block < 0):
            raise RunError(f"{where} has a block that is not a whole number of 0 or more")
        row = game_row(version, game["question_id"], encoder, decoder, block, order)
        if row["game_id"] in seen:
            raise RunError(f"{where} repeats an earlier game")
        seen.add(row["game_id"])
        games.append(row)
    if not games:
        raise RunError(f"the games file {source['path']} lists no game")
    if config["n_encodings"] == "all":
        cells = [(version, qid, player) for version in config["versions"] for qid in question_ids for player in players]
    else:
        cells = [(game["version"], game["question_id"], game["encoder"]) for game in games]
    return games, cells


def game_row(version: str, qid: str, encoder: dict, decoder: dict, block: int | None, order: int) -> dict:
    """One row of plan.jsonl. The ids are built from the parts, so the same game always gets the same id."""
    encoding_id = f"{version}|{qid}|{player_name(encoder)}"
    return {
        "game_id": f"{encoding_id}|{player_name(decoder)}",
        "encoding_id": encoding_id,
        "version": version,
        "question_id": qid,
        "encoder": dict(encoder),
        "decoder": dict(decoder),
        "self_play": decoder == encoder,
        "block": block,
        "order": order,
    }


def sample_plan(config: dict, players: list[dict], question_ids: list[str]) -> list[dict]:
    """The games of a run with decoders_per_encoding, one row each. The same config gives the same plan.

    Encoders: the players are shuffled once and take turns; at each turn the
    player draws a (version, question) it has not drawn before.
    Decoders: every pass through the players is shuffled afresh, and each
    encoding takes the next players of the pass, so no player has decoded two
    more encodings than another at any point in the plan.
    This sampler has no blocks: every row's "block" is None.
    """
    rng = random.Random(config["seed"])
    cells = [(version, qid) for version in config["versions"] for qid in question_ids]
    n_encodings = config["n_encodings"]
    if n_encodings == "all":
        n_encodings = len(players) * len(cells)

    encoder_order = list(players)
    rng.shuffle(encoder_order)
    drawn: dict[str, set] = {player_name(player): set() for player in players}
    encodings = []
    for turn in range(n_encodings):
        encoder = encoder_order[turn % len(encoder_order)]
        seen = drawn[player_name(encoder)]
        cell = rng.choice([cell for cell in cells if cell not in seen])
        seen.add(cell)
        encodings.append((cell, encoder))

    games = []
    waiting: list[dict] = []      # the players still to come in the current pass
    for (version, qid), encoder in encodings:
        decoders: list[dict] = []
        while len(decoders) < config["decoders_per_encoding"]:
            if not waiting:
                waiting = list(players)
                rng.shuffle(waiting)
            # The next player of the pass who is not already reading this encoding.
            index = next(i for i, player in enumerate(waiting) if player not in decoders)
            decoders.append(waiting.pop(index))
        for decoder in decoders:
            games.append(game_row(version, qid, encoder, decoder, None, len(games)))
    return games


def current_plan_config(config):
    if isinstance(config, dict) and isinstance(config.get("versions"), list) and BEAR_V0 in config["versions"]:
        return {**config, "versions": [current_game_id(v) for v in config["versions"]]}
    return config


def build_plan(config: dict, *, historical=False) -> dict:
    """The plan a config asks for: {"games": [...], "encodings": [...]}. Writes nothing.

    "games" are the rows of plan.jsonl, in the order they are played. "encodings"
    are the rows of plan_encodings.jsonl: every encoding of the plan, with how
    many games read it. The same config, models file and questions give the same plan.

    With decodings_per_player the games come from pst.sample.pilot_plan: every
    player encodes every (version, question), and the games come in blocks in
    which every player decodes once and is decoded once. A game's "block" is
    its block's number, from 0.
    """
    if not historical:
        config = current_plan_config(config)
    known_ids = [question["id"] for question in load_questions()]
    players, question_ids = check_config(config, load_models(), known_ids)

    if sampler_name(config) == "games_file":
        games, cells = games_from_file(config, players, question_ids)
    elif sampler_name(config) == "pilot_plan":
        try:
            drawn = pilot_plan(config["seed"], config["versions"], question_ids,
                               len(players), config["decodings_per_player"])
        except ValueError as problem:
            raise RunError(f"this config cannot be planned: {problem}") from None
        games = [game_row(version, qid, players[encoder], players[decoder], order // len(players), order)
                 for order, (version, qid, encoder, decoder) in enumerate(drawn["games"])]
        cells = [(version, qid, players[encoder]) for version, qid, encoder in drawn["encodings"]]
    else:
        games = sample_plan(config, players, question_ids)
        cells = [(game["version"], game["question_id"], game["encoder"]) for game in games]

    readers: dict[str, int] = {}
    for game in games:
        readers[game["encoding_id"]] = readers.get(game["encoding_id"], 0) + 1
    encodings: dict[str, dict] = {}
    for version, qid, encoder in cells:
        encoding_id = f"{version}|{qid}|{player_name(encoder)}"
        encodings.setdefault(encoding_id, {
            "encoding_id": encoding_id, "version": version, "question_id": qid,
            "encoder": dict(encoder), "games": readers.get(encoding_id, 0),
        })
    return {"games": games, "encodings": list(encodings.values())}


def write_plan(run_dir: Path, config: dict, force: bool = False, config_path=None, argv=None, *, historical=False) -> dict:
    """Sample the plan and write config.json, plan.jsonl, plan_encodings.jsonl and manifest.json. Returns the plan.

    `config_path` is the file the config was read from (the run's own
    config.json when none is given); `argv` is the command line, for the manifest.
    A new plan over an old one keeps the manifest's entries for the commands
    already run, so that their numbers, and the row ids built from them, stay unique.
    """
    run_dir = Path(run_dir)
    plan_file = run_dir / PLAN_FILE
    if plan_file.exists() and not force:
        raise RunError(f"{plan_file} is already there; add --force to write a new plan over it")
    if not historical:
        config = current_plan_config(config)
    plan = build_plan(config, historical=historical)
    if plan_file.exists():
        previous_games = read_plan(run_dir)
        previous_versions = {g["version"] for g in previous_games}
        previous_versions.update(e["version"] for e in read_plan_encodings(run_dir, previous_games).values())
        if ((BEAR_V0 in previous_versions and BEAR_V1 in config["versions"]) or
                (BEAR_V1 in previous_versions and BEAR_V0 in config["versions"])):
            raise RunError("This folder holds a different Bear-Eat-Fish prompt version. Use a new run folder for the other condition.")

    run_dir.mkdir(parents=True, exist_ok=True)
    write_atomic(run_dir / CONFIG_FILE, (json.dumps(config, indent=1) + "\n").encode("utf-8"))
    write_jsonl(plan_file, plan["games"])
    write_jsonl(run_dir / PLAN_ENCODINGS_FILE, plan["encodings"])

    earlier = {}
    if (run_dir / MANIFEST_FILE).exists():
        try:
            earlier = read_json(run_dir / MANIFEST_FILE)
        except ValueError:
            earlier = {}
    manifest = provenance.new_manifest(run_dir.name, config["seed"], config, config_path or run_dir / CONFIG_FILE)
    if isinstance(earlier, dict):
        manifest["invocations"] = list(earlier.get("invocations") or [])
        manifest["code_diffs"] = list(earlier.get("code_diffs") or [])
    manifest["plan"] = {
        "sampler": sampler_name(config),
        "games": len(plan["games"]),
        "encodings": len(plan["encodings"]),
        "plan_sha256": provenance.sha256_file(plan_file),
        "plan_encodings_sha256": provenance.sha256_file(run_dir / PLAN_ENCODINGS_FILE),
    }
    if BEAR_V1 in config["versions"]:
        manifest["plan"]["bear_prompt_protocol"] = {"condition": BEAR_V1, "encoder": "word-list-only", "decoder": "word-list-only"}
    entry, diff = provenance.begin_invocation(manifest, sys.argv if argv is None else argv, "plan", None, None, None)
    save_manifest(run_dir, manifest, entry, diff)
    provenance.end_invocation(entry, "finished", {"games": len(plan["games"]), "encodings": len(plan["encodings"])}, 0.0)
    save_manifest(run_dir, manifest)
    return plan


def read_plan(run_dir: Path) -> list[dict]:
    """The games of plan.jsonl. A plan written before blocks existed gets "block" None and "order" by position."""
    plan_file = Path(run_dir) / PLAN_FILE
    if not plan_file.exists():
        raise RunError(f"there is no plan at {plan_file}; run `plan` first")
    games = read_jsonl(plan_file)
    for order, game in enumerate(games):
        game.setdefault("block", None)
        game.setdefault("order", order)
    return games


def encodings_of(plan: list[dict]) -> dict[str, dict]:
    """encoding_id -> what is to be encoded, for the encodings the games read, in plan order."""
    encodings: dict[str, dict] = {}
    for game in plan:
        encodings.setdefault(game["encoding_id"], {field: game[field] for field in ENCODING_FIELDS})
    return encodings


def read_plan_encodings(run_dir: Path, plan: list[dict]) -> dict[str, dict]:
    """encoding_id -> the encoding, for every encoding of the plan, in the order of plan_encodings.jsonl.

    A run planned before that file existed has only the encodings its games read.
    """
    path = Path(run_dir) / PLAN_ENCODINGS_FILE
    if not path.exists():
        return encodings_of(plan)
    return {row["encoding_id"]: row for row in read_jsonl(path)}


# ---------------------------------------------------------------- the manifest

def read_manifest(run_dir: Path) -> dict:
    path = Path(run_dir) / MANIFEST_FILE
    again = "run `plan --force` with the run's config again (the rows already there are kept)"
    if not path.exists():
        raise RunError(f"{path} is missing: the run was planned by an older harness; {again}")
    try:
        manifest = read_json(path)
    except ValueError:
        manifest = None
    if not isinstance(manifest, dict) or not isinstance(manifest.get("files"), dict):
        raise RunError(f"{path} cannot be read as a manifest; {again}")
    return manifest


def save_manifest(run_dir: Path, manifest: dict, entry: dict | None = None, diff: str | None = None) -> None:
    """Write manifest.json whole. With the entry of a command that has just begun, save its code diff first."""
    if entry is not None and diff and entry.get("code_diff"):
        write_atomic(Path(run_dir) / entry["code_diff"], diff.encode("utf-8", errors="replace"))
    provenance.write_json_atomic(Path(run_dir) / MANIFEST_FILE, manifest)


def check_plan_files(run_dir: Path, manifest: dict) -> None:
    """Refuse to go on when a plan file is not the one the manifest describes."""
    described = manifest.get("plan") if isinstance(manifest.get("plan"), dict) else {}
    for name, key in ((PLAN_FILE, "plan_sha256"), (PLAN_ENCODINGS_FILE, "plan_encodings_sha256")):
        path = Path(run_dir) / name
        if not path.exists() or provenance.sha256_file(path) != described.get(key):
            raise RunError(f"{path} is not the file {MANIFEST_FILE} describes; "
                           "run `plan --force` with the run's config again (the rows already there are kept)")


def code_notes(entry: dict) -> list[str]:
    """What to tell the person about the state of the code a command runs on."""
    code = entry["code"]
    if not code["is_repo"] or not code["commit"]:
        return [f"Warning: no git commit to name the code by ({code['error']}); "
                f"the manifest says so, and rows carry harness_version {code['harness_version']!r}."]
    if entry["code_diff"]:
        return [f"Note: the code differs from commit {code['commit'][:12]}; the difference is kept as {entry['code_diff']}."]
    if code["dirty"] is not False:
        return [f"Note: the folder is not clean at commit {code['commit'][:12]} (untracked files, or git could not say)."]
    return []


def keep_models_snapshot(run_dir: Path, model_ids: list[str], echo) -> None:
    """Write openrouter_models.json, once: OpenRouter's public entry for every model of the run.

    The list is fetched without a key. A fetch that fails is recorded as such
    and the run goes on; the next go that is not a dry run then tries again.
    """
    path = Path(run_dir) / MODELS_SNAPSHOT_FILE
    if path.exists():
        try:
            if read_json(path)["ok"]:
                return
        except (ValueError, KeyError, TypeError):
            pass
    snapshot = provenance.fetch_models_snapshot(model_ids)
    provenance.write_json_atomic(path, snapshot)
    if not snapshot["ok"]:
        echo(f"Warning: OpenRouter's model list could not be fetched ({snapshot['error']}); "
             f"{path.name} records that, and the run goes on.")
    elif snapshot["missing"]:
        echo(f"Warning: OpenRouter's model list has no entry for {', '.join(snapshot['missing'])}.")


# ---------------------------------------------------------------- the logs

def read_log(path: Path) -> tuple[list[dict], int]:
    """(the rows of a log, oldest first; the number of lines that could not be read).

    A line can only be unreadable when a crash cut it short; it is passed over.
    """
    rows, damaged = [], 0
    if not Path(path).exists():
        return rows, damaged
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except ValueError:
                damaged += 1
                continue
            if isinstance(row, dict):
                rows.append(row)
            else:
                damaged += 1
    return rows, damaged


def settled(rows: list[dict], key: str) -> dict[str, dict]:
    """key -> its good row. A good row has no error; the newest good row wins."""
    return {row[key]: row for row in rows if key in row and row.get("error") is None}


def cost_of(row: dict) -> float:
    cost = (row.get("usage") or {}).get("cost")
    return float(cost) if isinstance(cost, (int, float)) and not isinstance(cost, bool) else 0.0


def read_run(run_dir: Path) -> dict:
    """Everything on disk about a run: the plan, and the rows of each log."""
    run_dir = Path(run_dir)
    plan = read_plan(run_dir)
    rows, damaged = {}, {}
    for stage in STAGES:
        rows[stage], damaged[stage] = read_log(run_dir / LOG_FILES[stage])
    return {
        "plan": plan,
        "encodings": read_plan_encodings(run_dir, plan),
        "rows": rows,
        "damaged": damaged,
        "settled": {stage: settled(rows[stage], KEY[stage]) for stage in STAGES},
        "spent": sum(cost_of(row) for stage in STAGES for row in rows[stage]),
    }


def left_to_do(run: dict, games: list[dict] | None = None, encoding_ids=None) -> dict[str, int]:
    """How many encodings, decodings and evaluations have no good row yet.

    Of the whole plan, or of the games and the encodings given.
    """
    games = run["plan"] if games is None else games
    encoding_ids = run["encodings"] if encoding_ids is None else encoding_ids
    done = run["settled"]
    return {
        "encode": sum(1 for encoding_id in encoding_ids if encoding_id not in done["encode"]),
        "decode": sum(1 for game in games if game["game_id"] not in done["decode"]),
        "evaluate": sum(1 for game in games if game["game_id"] not in done["evaluate"]),
    }


class Logs:
    """The logs of a run, open for adding lines, and its folder of prompts."""

    def __init__(self, run_dir: Path):
        self._dir = Path(run_dir)
        self._lock = threading.Lock()
        self._handles: dict[str, object] = {}
        (self._dir / PROMPTS_DIR).mkdir(parents=True, exist_ok=True)

    def append(self, stage: str, row: dict) -> None:
        """Add one row to a stage's log."""
        self._add(LOG_FILES[stage], row)

    def append_response(self, record: dict) -> None:
        """Add one reply body to responses.jsonl."""
        self._add(RESPONSES_FILE, record)

    def _add(self, file_name: str, record: dict) -> None:
        """One line, written under the lock and flushed at once."""
        line = json.dumps(record) + "\n"
        with self._lock:
            handle = self._handles.get(file_name)
            if handle is None:
                handle = self._handles[file_name] = self._open(self._dir / file_name)
            handle.write(line)
            handle.flush()

    @staticmethod
    def _open(path: Path):
        # A crash may have left a last line without its line break. Start on a new line.
        unfinished = False
        if path.exists() and path.stat().st_size > 0:
            with open(path, "rb") as existing:
                existing.seek(-1, os.SEEK_END)
                unfinished = existing.read(1) != b"\n"
        handle = open(path, "a", encoding="utf-8")
        if unfinished:
            handle.write("\n")
        return handle

    def store_prompt(self, prompt: str) -> str:
        """Keep the prompt as prompts/<sha256>.txt, once, and return its sha256."""
        data = prompt.encode("utf-8", errors="surrogatepass")
        sha = hashlib.sha256(data).hexdigest()
        path = self._dir / PROMPTS_DIR / f"{sha}.txt"
        if not path.exists():
            write_atomic(path, data)
        return sha

    def close(self) -> None:
        with self._lock:
            for handle in self._handles.values():
                handle.close()
            self._handles.clear()


@contextmanager
def only_one_go(run_dir: Path):
    """Hold the run's lock file for the length of a go, so that two cannot pay for the same calls."""
    try:
        import fcntl
    except ImportError:          # no such lock on this system; go on without the guard
        yield
        return
    with open(Path(run_dir) / LOCK_FILE, "w") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise RunError("another `go` is working on this run; wait for it to finish") from None
        yield


# ---------------------------------------------------------------- money, and calls in flight

def worst_case_usd(entry: dict, prompt: str, max_tokens: int) -> float:
    """What one call costs at most by the book: all of max_tokens as output, and the prompt at four characters a token.

    A provider can go past it. In the paid pilot x-ai/grok-4.7 did not count
    its reasoning against max_tokens, and a call cost up to 3.2 times this.
    Session.set_aside() therefore asks for more once a model has shown that.
    """
    return _worst_usd(entry, len(prompt), max_tokens)


def _worst_usd(entry: dict, prompt_chars: int, max_tokens: int) -> float:
    prompt_tokens = math.ceil(prompt_chars / CHARS_PER_TOKEN)
    return (max_tokens * entry["usd_per_m_out"] + prompt_tokens * entry["usd_per_m_in"]) / 1_000_000


def overran_so_far(run_dir: Path, rows: dict[str, list[dict]], models: dict[str, dict]) -> dict[str, float]:
    """model -> the most one of its calls on disk cost, in worst cases, for the models where that is over 1.

    What Session.note_cost() gathers during a go, read back from the rows, so
    that a later go sets aside for a model what the earlier ones learned.
    """
    overran: dict[str, float] = {}
    lengths: dict[str, int | None] = {}       # prompt sha256 -> its length in characters, None without its file
    for stage in STAGES:
        for row in rows[stage]:
            sha, max_tokens = row.get("prompt_sha256"), row.get("max_tokens")
            model = (row.get(ROLE[stage]) or {}).get("model")
            if not row.get("calls") or not sha or not max_tokens or model not in models:
                continue
            if sha not in lengths:
                path = Path(run_dir) / PROMPTS_DIR / f"{sha}.txt"
                lengths[sha] = len(path.read_bytes().decode("utf-8", errors="surrogatepass")) if path.exists() else None
            if lengths[sha] is None:
                continue
            worst = _worst_usd(models[model], lengths[sha], max_tokens)
            first = row.get("first_try")
            first_cost = cost_of(first) if isinstance(first, dict) else 0.0
            dearest = max(first_cost, cost_of(row) - first_cost)
            if worst > 0 and dearest > worst:
                overran[model] = max(overran.get(model, 1.0), dearest / worst)
    return overran


class Budget:
    """Keeps a run within --max-usd.

    A call is launched only if the dollars of every row so far, plus the
    worst case of every call in flight, plus its own worst case, stay within
    the cap. A call that does not fit waits for calls in flight to land (they
    nearly always cost far less than their worst case, so many calls at once
    do not trip the cap by their worst cases alone). When nothing is in flight
    and it still does not fit, the launching stops for good. With no cap (a
    dry run) every call is allowed.

    The cap holds as far as the worst cases do. Once a call of a model has
    cost more than its worst case, every call of that model still in flight,
    and every call of it weighed after (a waiting one included), is held at
    that many worst cases (Session.set_aside, learn()). What can still take
    the run past the cap: the calls of a model launched before the first of
    them lands, by what each costs over what was set aside for it.
    """

    def __init__(self, max_usd: float | None, spent: float):
        self.max_usd = max_usd
        self.spent = spent                      # the dollars of every row, failed calls included
        self.stopped: str | None = None         # why nothing more is launched: "money", "interrupted", "error"
        self._in_flight: dict[int, float] = {}  # ticket -> what is set aside for a call in flight
        self._of: dict[int, tuple[str | None, float]] = {}  # ticket -> the call's model and its worst case by the book
        self._tickets = 0
        self._lock = threading.Condition()

    def reserve(self, worst_usd, model: str | None = None, base_usd: float | None = None) -> int | None:
        """A ticket for one call, or None when the call must not be launched.

        `worst_usd` is what to set aside for the call: dollars, or a function
        that gives them, asked again each time the call is weighed, so that a
        call kept waiting is weighed with what was learned meanwhile. `model`
        and `base_usd` (its worst case by the book) let learn() raise what is
        held for the call while it is in flight.

        May wait: a call that does not fit under the cap now is held until
        calls in flight have landed and freed their worst cases.
        """
        with self._lock:
            while True:
                if self.stopped:
                    return None
                need = worst_usd() if callable(worst_usd) else worst_usd
                if self.max_usd is None:
                    break
                if self.spent + sum(self._in_flight.values()) + need <= self.max_usd:
                    break
                if not self._in_flight:
                    self.stopped = "money"
                    self._lock.notify_all()
                    return None
                self._lock.wait(timeout=1.0)
            self._tickets += 1
            self._in_flight[self._tickets] = need
            self._of[self._tickets] = (model, need if base_usd is None else base_usd)
            return self._tickets

    def learn(self, model: str, factor: float) -> None:
        """A call of `model` cost `factor` times its worst case: each of its calls in flight is held at that many too."""
        with self._lock:
            for ticket, (of_model, base) in self._of.items():
                if of_model == model:
                    self._in_flight[ticket] = max(self._in_flight[ticket], base * factor)

    def settle(self, ticket: int, cost_usd: float) -> None:
        """The call is over: its worst case goes, what it did cost comes in."""
        with self._lock:
            del self._in_flight[ticket]
            self._of.pop(ticket, None)
            self.spent += cost_usd
            self._lock.notify_all()

    def stop(self, why: str) -> None:
        with self._lock:
            self.stopped = self.stopped or why
            self._lock.notify_all()

    def in_flight(self) -> int:
        with self._lock:
            return len(self._in_flight)


class Lanes:
    """Keeps each model's calls in flight within a limit, and leaves a model alone after an HTTP 429.

    A lane is ("player", model id) or ("evaluator", model id): a model's calls
    as the evaluator are counted apart from its calls as a player. The main
    thread takes a place before it launches a row and gives it back when the
    row has landed (a row makes its calls one after the other, so a place is
    at most one call in flight). The worker threads call rest().
    """

    def __init__(self, per_model: int, evaluator_parallel: int):
        self._limits = {"player": per_model, "evaluator": evaluator_parallel}
        self._taken: dict[tuple, int] = {}
        self._resting: dict[str, float] = {}    # model -> the time.monotonic() at which its rest ends
        self._news: list[str] = []              # models told to rest since news() was last read
        self._lock = threading.Lock()

    def take(self, lane: tuple) -> bool:
        """Take a place in the lane. False when the lane is full or its model is resting."""
        role, model = lane
        with self._lock:
            if self._resting.get(model, 0.0) > time.monotonic():
                return False
            if self._taken.get(lane, 0) >= self._limits[role]:
                return False
            self._taken[lane] = self._taken.get(lane, 0) + 1
            return True

    def give_back(self, lane: tuple) -> None:
        with self._lock:
            self._taken[lane] -= 1

    def rest(self, model: str, seconds: float) -> None:
        """Launch nothing more for this model, in either lane, for so many seconds."""
        with self._lock:
            self._resting[model] = time.monotonic() + seconds
            self._news.append(model)

    def rest_left_s(self) -> float | None:
        """Seconds until the first resting model may be called again; None when no model is resting."""
        with self._lock:
            clock = time.monotonic()
            self._resting = {model: until for model, until in self._resting.items() if until > clock}
            return min(self._resting.values()) - clock if self._resting else None

    def news(self) -> list[str]:
        """The models told to rest since the last time this was asked."""
        with self._lock:
            news, self._news = self._news, []
            return news


# ---------------------------------------------------------------- the calls

def call_fields(result: dict) -> dict:
    """What a row keeps of one call's result. The whole reply body is not here: it goes to responses.jsonl."""
    fields = {
        "raw": result["text"],
        "usage": result["usage"],
        "latency_s": result["latency_s"],
        "attempts": result["attempts"],
        "downgrades": result["downgrades"],
        "finish_reason": result["finish_reason"],
        "model_returned": result["model_returned"],
        "response_id": result["id"],
        "http_status": result["http_status"],
    }
    for name in CLIENT_EXTRAS:
        fields[name] = result.get(name)
    return fields


def add_usage(first: dict, second: dict) -> dict:
    total = {name: first[name] + second[name]
             for name in ("prompt_tokens", "completion_tokens", "reasoning_tokens", "cost")}
    total["cost_estimated"] = bool(first["cost_estimated"] or second["cost_estimated"])
    return total


def ended_normally(result: dict) -> bool:
    """True for a reply worth asking for again when it cannot be read.

    That is one that ended with finish_reason "stop", or gave no finish reason
    but some text. A reply stopped by a filter or by max_tokens is not.
    """
    finish = result["finish_reason"]
    return finish == "stop" or (finish is None and bool((result["text"] or "").strip()))


def fail_reason_of(result: dict, problem: str | None) -> str | None:
    """Why a row lacks what its stage is for, given its last call and what was wrong with the reply."""
    if result["error"] is not None:
        return "call_error"
    if problem is None:
        return None
    if result["finish_reason"] in NO_RETRY_FINISH:
        return result["finish_reason"]
    return "unreadable"


def rate_limited(result: dict) -> bool:
    """True when the call ended on an HTTP 429, the client's own tries included."""
    if result["error"] is None:
        return False
    return result["http_status"] == 429 or str(result["error"]).startswith("error 429 ")


def to_scale(score: float) -> float:
    """The score clamped to 0..3 and rounded to the nearest half (a tie goes up)."""
    score = min(3.0, max(0.0, score))
    return math.floor(score * 2 + 0.5) / 2


class Session:
    """What the worker threads share during one go."""

    def __init__(self, client, budget: Budget, lanes: Lanes, logs: Logs, config: dict, models_config: dict,
                 versions: set[str], dry_run: bool, invocation: int, harness_version: str):
        self.client = client
        self.budget = budget
        self.lanes = lanes
        self.logs = logs
        self.config = config
        self.models = {entry["id"]: entry for entry in models_config["models"]}
        self.evaluator = dict(models_config["evaluator"])
        self.games = {version: load_game(version) for version in sorted(versions)}
        self.questions = {question["id"]: question for question in load_questions()}
        self.dry_run = dry_run
        self.invocation = invocation            # the n of this go in the manifest
        self.harness_version = harness_version
        self.calls = 0            # calls made in this go
        self.failed_rows = 0      # rows written in this go that settled nothing
        self.overran: dict[str, float] = {}     # model -> the most a call of it has cost, in worst cases, when over 1
        self._row_ids = 0
        self._lock = threading.Lock()

    def new_row_id(self, stage: str) -> str:
        """A name no other row of the run has: the stage, the n of this go, a counter."""
        with self._lock:
            self._row_ids += 1
            return f"{stage}-{self.invocation}-{self._row_ids:06d}"

    def set_aside(self, model: str, worst: float) -> float:
        """The dollars to hold back for one call: its worst case, or more for a model that has cost more.

        A model whose call cost, say, three times its worst case, in this go or
        in an earlier one, has three worst cases set aside for each call from then on.
        """
        with self._lock:
            return worst * self.overran.get(model, 1.0)

    def note_cost(self, model: str, cost: float, worst: float) -> None:
        """Remember a call that cost more than its worst case, for set_aside(); hold that model's calls in flight at as much."""
        if worst > 0 and cost > worst:
            with self._lock:
                self.overran[model] = factor = max(self.overran.get(model, 1.0), cost / worst)
            self.budget.learn(model, factor)     # outside this lock: the budget's lock is taken first in reserve()

    def stamp(self, stage: str, row_id: str, keys: dict) -> dict:
        """The fields every row starts with."""
        return {"stage": stage, "row_id": row_id, **keys, "ts": now(),
                "invocation": self.invocation, "harness_version": self.harness_version}

    def write(self, stage: str, row: dict) -> dict:
        self.logs.append(stage, row)
        if row["error"] is not None:
            with self._lock:
                self.failed_rows += 1
        return row

    def no_call_row(self, stage: str, keys: dict, fields: dict) -> dict:
        """Write a row that needed no call: a skipped decoding, or a score a program can give."""
        row = {**self.stamp(stage, self.new_row_id(stage), keys), **fields, "parse_error": None,
               **NO_CALL, "dry_run": self.dry_run, "error": None}
        return self.write(stage, row)

    def ask(self, stage: str, keys: dict, player: dict, max_tokens: int, prompt: str,
            read, blank: dict, unreadable_settles: bool) -> dict | None:
        """Send the prompt and write the row. If a normal reply cannot be read, send it once more first.

        `read(text)` returns (fields, None), or (None, why the reply cannot be read).
        `blank` is what the row holds for those fields when there is nothing to read.
        Returns the row, or None when the money cap forbade even the first call.
        The row settles its key when its "error" is None. A reply that cannot be
        read (twice, or once when it was cut short by a filter or by max_tokens)
        settles an encoding or a decoding: it has failed, and that is the result.
        For the evaluator it is an error, and the next go asks again.

        A reply that has been paid for always gets its row. Should `read` itself
        break on a reply (a fault in the harness, not in the reply), the row is
        written with that as its error, settling nothing, no second call is
        made, and the fault is raised afterwards, which stops the go.
        """
        sha = self.logs.store_prompt(prompt)
        worst = worst_case_usd(self.models[player["model"]], prompt, max_tokens)
        row_id = self.new_row_id(stage)

        last = self._call(stage, row_id, 1, player, prompt, max_tokens, worst)
        if last is None:
            return None
        faults: list[Exception] = []
        fields, problem = self._read(last, read, faults)

        first_try = None
        second_call_refused = False
        if last["error"] is None and problem is not None and ended_normally(last) and not faults:
            # The one content retry: the same prompt, once more.
            second = self._call(stage, row_id, 2, player, prompt, max_tokens, worst)
            if second is None:
                second_call_refused = True
            else:
                first_try = {**call_fields(last), "parse_error": problem}
                last = second
                fields, problem = self._read(last, read, faults)

        error = last["error"]
        if error is None and problem is not None:
            if faults:
                error = problem
            elif second_call_refused:
                error = f"unreadable reply ({problem}); the second call was not made: {self.budget.stopped}"
            elif not unreadable_settles:
                if first_try is not None:
                    error = f"unreadable reply, twice: {problem}"
                else:
                    error = f"unreadable reply (finish_reason {last['finish_reason']}): {problem}"

        row = {**self.stamp(stage, row_id, keys), **blank, **(fields or {}), "parse_error": problem,
               "prompt_sha256": sha, "max_tokens": max_tokens, **call_fields(last),
               "calls": 1, "first_try": first_try, "fail_reason": fail_reason_of(last, problem),
               "dry_run": self.dry_run, "error": error}
        if first_try is not None:
            row["calls"] = 2
            row["usage"] = add_usage(first_try["usage"], last["usage"])
            row["latency_s"] = round(first_try["latency_s"] + last["latency_s"], 3)
            row["attempts"] = first_try["attempts"] + last["attempts"]
        self.write(stage, row)
        if faults:
            raise faults[0]
        return row

    def _call(self, stage: str, row_id: str, n_try: int, player: dict, prompt: str,
              max_tokens: int, worst: float) -> dict | None:
        """One call to the client, if the budget allows it; None when it does not.

        The reply's whole body is written to responses.jsonl at once, so a paid
        reply is on disk before anything is done with it.
        """
        model = player["model"]
        ticket = self.budget.reserve(lambda: self.set_aside(model, worst), model=model, base_usd=worst)
        if ticket is None:
            return None
        cost = 0.0
        try:
            result = self.client.chat(model, prompt, player["effort"], max_tokens)
            cost = cost_of(result)
            self.note_cost(model, cost, worst)   # before the ticket is settled: no call is let in on what this one was thought to cost
        finally:
            self.budget.settle(ticket, cost)
        with self._lock:
            self.calls += 1
        for reply in result.get("earlier_replies") or ():
            # A reply the client asked for again after (an error): kept too, marked with its HTTP try.
            self.logs.append_response({"row_id": row_id, "stage": stage, "try": n_try, "http_try": reply["n"],
                                       "response_id": reply["response_id"], "body": reply["body"]})
        if result.get("raw") is not None:
            self.logs.append_response({"row_id": row_id, "stage": stage, "try": n_try,
                                       "response_id": result["id"], "body": result["raw"]})
        if rate_limited(result):
            self.lanes.rest(player["model"], PAUSE_AFTER_429_S)
        return result

    @staticmethod
    def _read(result: dict, read, faults: list) -> tuple[dict | None, str | None]:
        """(fields, None) or (None, why the reply cannot be read); (None, None) for a call that failed.

        `read` is the harness's own code. If it breaks, the fault is added to
        `faults` and given as the reason, so that the caller can still write the row.
        """
        if result["error"] is not None:
            return None, None
        try:
            return read(result["text"])
        except Exception as fault:
            faults.append(fault)
            return None, f"the harness broke while reading the reply ({type(fault).__name__}: {fault})"


def game_keys(game_row: dict) -> dict:
    """The fields of a decoding or evaluation row that say which game it is."""
    return {field: game_row[field] for field in PLAN_FIELDS}


def do_encoding(session: Session, encoding: dict) -> dict | None:
    """Ask the encoder for its explanation, then clean it."""
    game = session.games[encoding["version"]]
    question = session.questions[encoding["question_id"]]
    def read(text):
        reply, problem = parse_reply(text, {"explanation": str})
        if problem:
            return None, problem
        return {"explanation": reply["explanation"], "clean": clean_for_game(reply["explanation"], game)}, None

    return session.ask(
        "encode", {field: encoding[field] for field in ENCODING_FIELDS}, encoding["encoder"],
        max_tokens_of(session.config, encoding["encoder"]), encoder_prompt(game, question),
        read, NO_EXPLANATION, unreadable_settles=True,
    )


def do_decoding(session: Session, game_row: dict, encoding_row: dict) -> dict | None:
    """Ask the decoder for its guess, unless the encoding left it nothing to read."""
    keys = game_keys(game_row)
    cleaned = encoding_row["clean"]
    if cleaned is None or cleaned["words"] < 1:
        reason = "encoding_unreadable" if cleaned is None else "encoding_empty"
        return session.no_call_row("decode", keys, {"skipped": True, "skip_reason": reason, **NO_DECODING})

    explanation = cleaned["text"]
    game = session.games[game_row["version"]]
    question = session.questions[game_row["question_id"]]

    def read(text):
        reply, problem = parse_reply(text, {"guess": str, "reasoning": str})
        if problem:
            return None, problem
        if not reply["guess"].strip():
            return None, "the guess is empty"
        reasoning, words_cut = cut_words(reply["reasoning"], REASONING_MAX_WORDS)
        return {"guess": reply["guess"], "reasoning": reasoning, "reasoning_words_cut": words_cut,
                "misquotes": misquotes(reasoning, explanation)}, None

    return session.ask(
        "decode", keys, game_row["decoder"],
        max_tokens_of(session.config, game_row["decoder"]), decoder_prompt(game, question, explanation),
        read, {"skipped": False, "skip_reason": None, **NO_DECODING}, unreadable_settles=True,
    )


def do_evaluation(session: Session, game_row: dict, decoding_row: dict, encoding_row: dict | None = None) -> dict | None:
    """Score the guess: by rule when a program can, otherwise by asking the evaluator.

    A game with nothing to score gets 0, and "cause" says why: the fail_reason
    of the encoding row (the decoding was skipped) or of the decoding row.
    """
    keys = game_keys(game_row)
    question = session.questions[game_row["question_id"]]
    guess = decoding_row["guess"]

    cause = None
    if decoding_row["skipped"]:
        score, method = 0.0, "no_explanation"
        cause = (encoding_row or {}).get("fail_reason")
    elif guess is None:
        score, method = 0.0, "no_guess"       # the decoder gave nothing that could be read
        cause = decoding_row.get("fail_reason")
    else:
        score, method = shortcut(question, guess)
    if score is not None:
        return session.no_call_row("evaluate", keys, {
            "guess": guess, "score": float(score), "method": method,
            "score_raw": None, "why": None, "evaluator": None, "cause": cause,
        })

    def read(text):
        reply, problem = parse_reply(text, {"score": float, "why": str})
        if problem:
            return None, problem
        return {"score": to_scale(reply["score"]), "score_raw": reply["score"], "why": reply["why"]}, None

    blank = {"guess": guess, "score": None, "method": "evaluator",
             "score_raw": None, "why": None, "evaluator": session.evaluator, "cause": None}
    return session.ask(
        "evaluate", keys, session.evaluator,
        session.config["evaluator_max_tokens"], evaluator_prompt(question, guess),
        read, blank, unreadable_settles=False,
    )


# ---------------------------------------------------------------- go

def check_go_allowed(run_name: str, dry_run: bool, max_usd: float | None) -> None:
    """The rules that keep fake rows and paid rows apart, and every paid go under a cap."""
    is_dry_name = run_name.startswith(DRY_PREFIX)
    if dry_run and not is_dry_name:
        raise RunError(f"--dry-run is only for runs whose name starts with {DRY_PREFIX}, "
                       "so that fake rows never mix with paid rows")
    if is_dry_name and not dry_run:
        raise RunError(f"a run named {DRY_PREFIX}... holds fake rows; it can only be run with --dry-run")
    if max_usd is None and not dry_run:
        raise RunError("--max-usd is required (only a --dry-run may go without it)")
    if max_usd is not None and not (math.isfinite(max_usd) and max_usd >= 0):
        raise RunError("--max-usd must be a number of dollars, 0 or more")


def encodings_to_launch(games: list[dict], wanted: list[str], done: dict) -> list[str]:
    """The encodings still to make, in the order to launch them.

    First those that a game still to be played needs, in the order of the
    games; then the rest of `wanted` (encodings that no game reads).
    """
    order = dict.fromkeys(game["encoding_id"] for game in games if game["game_id"] not in done["decode"])
    order.update(dict.fromkeys(wanted))
    return [encoding_id for encoding_id in order if encoding_id not in done["encode"]]


def go(run_dir: Path, client, max_usd: float | None = None, workers: int = DEFAULT_WORKERS,
       stage: str = "all", dry_run: bool = False, echo=print,
       per_model: int = DEFAULT_PER_MODEL, evaluator_parallel: int = DEFAULT_EVALUATOR_PARALLEL,
       blocks: int | None = None, argv: list[str] | None = None) -> dict:
    """Do the calls of a run that are still to do, and return a summary.

    One pool of threads serves all three stages: a decoding is queued when its
    encoding lands, an evaluation when its decoding lands. `client` is an
    OpenRouterClient or anything with the same `chat`. `dry_run` says that the
    client is a fake one: its rows are marked, and it needs no cap.

    At most `per_model` rows are in flight for one model as a player, and at
    most `evaluator_parallel` for the evaluator. `blocks` limits the go to the
    games of the plan's first so many blocks and the encodings they read.
    The go is entered in manifest.json when it starts and again when it ends;
    `argv` is the command line to record there.
    """
    run_dir = Path(run_dir)
    check_go_allowed(run_dir.name, dry_run, max_usd)
    if stage != "all" and stage not in STAGES:
        raise RunError(f"--stage is one of {', '.join(STAGES)} or all, got {stage!r}")
    for option, value in (("--workers", workers), ("--per-model", per_model),
                          ("--evaluator-parallel", evaluator_parallel)):
        if value < 1:
            raise RunError(f"{option} must be 1 or more")
    if blocks is not None and blocks < 1:
        raise RunError("--blocks must be 1 or more")
    stages = STAGES if stage == "all" else (stage,)

    run = read_run(run_dir)
    plan, encodings, done = run["plan"], run["encodings"], run["settled"]
    if not (run_dir / CONFIG_FILE).exists():
        raise RunError(f"{run_dir / CONFIG_FILE} is missing; run `plan` again")
    config = read_json(run_dir / CONFIG_FILE)
    models_config = load_models()
    models = {entry["id"]: entry for entry in models_config["models"]}
    for encoding in encodings.values():
        check_player("the plan", encoding["encoder"], models)
    for game in plan:
        check_player("the plan", game["encoder"], models)
        check_player("the plan", game["decoder"], models)
    check_player(f"{MODELS_FILE.name} (as evaluator)", models_config["evaluator"], models)

    # What this go is asked to do: the games, and the encodings it may make.
    if blocks is None:
        games, wanted = plan, list(encodings)
    else:
        if any(game["block"] is None for game in plan):
            raise RunError("--blocks needs a plan made in blocks (a config with decodings_per_player); "
                           "this plan has none")
        games = [game for game in plan if game["block"] < blocks]
        wanted = list(dict.fromkeys(game["encoding_id"] for game in games))
    games_of: dict[str, list[dict]] = {}
    for game in games:
        games_of.setdefault(game["encoding_id"], []).append(game)
    planned = {"encode": len(wanted), "decode": len(games), "evaluate": len(games)}

    # What can be launched now, each stage in the order of the plan.
    ready = {name: deque() for name in STAGES}
    if "encode" in stages:
        ready["encode"].extend(encodings_to_launch(games, wanted, done))
    if "decode" in stages:
        ready["decode"].extend(game for game in games if game["game_id"] not in done["decode"]
                               and game["encoding_id"] in done["encode"])
    if (any(encodings[ei]["version"] == BEAR_V0 for ei in ready["encode"]) or
            any(g["version"] == BEAR_V0 and (done["encode"][g["encoding_id"]].get("clean") or {}).get("words", 0) > 0
                for g in ready["decode"])):
        raise RunError("This plan pins Bear-Eat-Fish v0 with a shared key. Start a new bear-eat-fish-v1 run for unhinted calls. The v0 records remain available for replay.")
    if "evaluate" in stages:
        ready["evaluate"].extend(game for game in games if game["game_id"] not in done["evaluate"]
                                 and game["game_id"] in done["decode"])

    def lane_of(name, item) -> tuple:
        if name == "evaluate":
            return ("evaluator", session.evaluator["model"])
        player = encodings[item]["encoder"] if name == "encode" else item["decoder"]
        return ("player", player["model"])

    def launch(pool):
        """Hand the next ready thing whose model has a place free to the pool; None when there is none."""
        for name in LAUNCH_ORDER:
            full = set()
            for index, item in enumerate(ready[name]):
                lane = lane_of(name, item)
                if lane in full:
                    continue
                if not lanes.take(lane):
                    full.add(lane)
                    continue
                del ready[name][index]
                if name == "encode":
                    future = pool.submit(do_encoding, session, encodings[item])
                elif name == "decode":
                    future = pool.submit(do_decoding, session, item, done["encode"][item["encoding_id"]])
                else:
                    future = pool.submit(do_evaluation, session, item, done["decode"][item["game_id"]],
                                         done["encode"].get(item["encoding_id"]))
                return future, (name, item, lane)
        return None

    def landed(name, item, row):
        """A row came back. If it settles its key, queue what was waiting for it."""
        if row is None or row["error"] is not None:
            return
        if name == "encode":
            done["encode"][item] = row
            if "decode" in stages:
                ready["decode"].extend(game for game in games_of.get(item, ())
                                       if game["game_id"] not in done["decode"])
        elif name == "decode":
            done["decode"][item["game_id"]] = row
            if "evaluate" in stages and item["game_id"] not in done["evaluate"]:
                ready["evaluate"].append(item)
        else:
            done["evaluate"][item["game_id"]] = row

    def progress_line() -> str:
        left = left_to_do(run, games, wanted)       # `run` sees every row that lands: `done` is its "settled"
        counts = ", ".join(f"{name} {planned[name] - left[name]}/{planned[name]}" for name in STAGES)
        return f"{counts}; {usd(budget.spent)} spent; {budget.in_flight()} calls in flight"

    with only_one_go(run_dir):
        manifest = read_manifest(run_dir)
        check_plan_files(run_dir, manifest)
        entry, diff = provenance.begin_invocation(manifest, sys.argv if argv is None else argv,
                                                  "go", max_usd, workers, dry_run)
        entry["options"] = {"stage": stage, "per_model": per_model,
                            "evaluator_parallel": evaluator_parallel, "blocks": blocks}
        save_manifest(run_dir, manifest, entry, diff)
        for line in code_notes(entry):
            echo(line)

        failure: BaseException | None = None
        try:
            if not dry_run:
                used = {encoding["encoder"]["model"] for encoding in encodings.values()}
                used |= {game["decoder"]["model"] for game in plan} | {models_config["evaluator"]["model"]}
                keep_models_snapshot(run_dir, sorted(used), echo)

            logs = Logs(run_dir)
            budget = Budget(max_usd, run["spent"])
            lanes = Lanes(per_model, evaluator_parallel)
            session = Session(client, budget, lanes, logs, config, models_config,
                              {encoding["version"] for encoding in encodings.values()}, dry_run,
                              entry["n"], entry["code"]["harness_version"])
            session.overran.update(overran_so_far(run_dir, run["rows"], models))
            spent_before = budget.spent
            in_flight: dict = {}
            last_progress = time.monotonic()
            try:
                with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="pst") as pool:
                    # Leaving this block waits for the calls in flight; each writes its own row.
                    try:
                        while True:
                            # Looked at before launching: a rest that ends in between is seen on the next turn.
                            rest_s = lanes.rest_left_s()
                            while len(in_flight) < workers and not budget.stopped:
                                launched = launch(pool)
                                if launched is None:
                                    break
                                in_flight[launched[0]] = launched[1]
                            if in_flight:
                                timeout = PROGRESS_EVERY_S if rest_s is None else max(0.05, min(PROGRESS_EVERY_S, rest_s))
                                finished, _ = wait(in_flight, timeout=timeout, return_when=FIRST_COMPLETED)
                                for future in finished:
                                    name, item, lane = in_flight.pop(future)
                                    lanes.give_back(lane)
                                    try:
                                        landed(name, item, future.result())
                                    except Exception as exc:      # a bug or a bad config: stop, but let the others finish
                                        failure = failure or exc
                                        budget.stop("error")
                            elif budget.stopped or rest_s is None or not any(ready.values()):
                                break
                            else:
                                # All that is ready is for a model that is resting after a 429.
                                time.sleep(max(0.05, min(rest_s, PROGRESS_EVERY_S)))
                            for model in lanes.news():
                                echo(f"HTTP 429 from {model} after the client's own tries: nothing more is "
                                     f"launched for it for {PAUSE_AFTER_429_S:g} seconds. Other models go on.")
                            if time.monotonic() - last_progress >= PROGRESS_EVERY_S:
                                last_progress = time.monotonic()
                                echo(progress_line())
                    except KeyboardInterrupt:
                        budget.stop("interrupted")
                        echo("Interrupted. No new calls; waiting for the calls in flight to finish and be written.")
            finally:
                logs.close()

            after = read_run(run_dir)
            summary = {
                "stage": stage,
                "blocks": blocks,
                "calls": session.calls,
                "failed_rows": session.failed_rows,
                "spent_this_go": budget.spent - spent_before,
                "spent_total": after["spent"],
                "max_usd": max_usd,
                "stopped": budget.stopped,
                "left": left_to_do(after),
                "left_asked": left_to_do(after, games, wanted),
            }
            summary["finished"] = budget.stopped is None and all(summary["left_asked"][name] == 0 for name in stages)
        except BaseException as problem:
            # Whatever went wrong, the manifest says that this go did not end well.
            provenance.end_invocation(entry, "interrupted" if isinstance(problem, KeyboardInterrupt) else "error", None, None)
            save_manifest(run_dir, manifest)
            raise

        counts = {"calls": summary["calls"], "failed_rows": summary["failed_rows"],
                  "left": summary["left"], "left_asked": summary["left_asked"], "all_done": summary["finished"]}
        provenance.end_invocation(entry, OUTCOMES[summary["stopped"]], counts, summary["spent_this_go"])
        entry["usd_run_total"] = summary["spent_total"]
        save_manifest(run_dir, manifest)

    for line in summary_lines(summary):
        echo(line)
    if failure is not None:
        raise failure
    return summary


def summary_lines(summary: dict) -> list[str]:
    """How a go ended: why it stopped, what was spent, what is left to do."""
    left = summary["left"]
    blocks = summary.get("blocks")
    if summary["stopped"] == "money":
        first = f"Stopped at the money cap: one more call could take the run past --max-usd {summary['max_usd']:g}."
    elif summary["stopped"] == "interrupted":
        first = "Stopped: interrupted."
    elif summary["stopped"] == "error":
        first = "Stopped by an error in the harness (shown below)."
    elif summary["finished"] and not any(left.values()):
        first = "Finished."
    elif summary["finished"]:
        what = "everything" if summary["stage"] == "all" else f"the {summary['stage']} stage"
        first = f"Finished {what} of the first {blocks} blocks." if blocks else f"Finished the {summary['stage']} stage."
    else:
        first = "Not finished: some rows ended with an error, or are waiting for an earlier stage. Run `go` again."
    cap = "" if summary["max_usd"] is None else f" of {usd(summary['max_usd'])}"
    lines = [
        first,
        f"This go: {summary['calls']} calls, {usd(summary['spent_this_go'])}. "
        f"The run so far: {usd(summary['spent_total'])}{cap}.",
        f"Left to do: {left['encode']} encodings, {left['decode']} decodings, {left['evaluate']} evaluations.",
    ]
    if blocks:
        asked = summary["left_asked"]
        lines.append(f"Of the first {blocks} blocks: {asked['encode']} encodings, {asked['decode']} decodings, "
                     f"{asked['evaluate']} evaluations left.")
    if summary["failed_rows"]:
        lines.append(f"{summary['failed_rows']} rows of this go ended with an error; the next go tries them again.")
    return lines


# ---------------------------------------------------------------- status

def table(header: list[str], rows: list[list], left_columns: int = 1) -> list[str]:
    """Plain columns: the first `left_columns` flush left, the others flush right."""
    cells = [header] + [[str(cell) for cell in row] for row in rows]
    widths = [max(len(row[i]) for row in cells) for i in range(len(header))]
    lines = []
    for row in cells:
        parts = [cell.ljust(width) if i < left_columns else cell.rjust(width)
                 for i, (cell, width) in enumerate(zip(row, widths))]
        lines.append("  ".join(parts).rstrip())
    return lines


def status_text(run_dir: Path) -> str:
    """Rows per stage, dollars spent, the mean score, and by model and stage: calls, tokens, dollars and failures."""
    run_dir = Path(run_dir)
    run = read_run(run_dir)
    plan, done = run["plan"], run["settled"]
    left = left_to_do(run)
    planned = {"encode": len(run["encodings"]), "decode": len(plan), "evaluate": len(plan)}

    lines = [
        f"Run {run_dir.name}: {len(plan)} games on {len(run['encodings'])} encodings"
        f" ({sum(1 for game in plan if game['self_play'])} self-play)",
        "",
    ]
    stage_rows = []
    for stage in STAGES:
        rows = run["rows"][stage]
        stage_rows.append([
            stage, planned[stage], planned[stage] - left[stage], left[stage],
            len(rows), sum(1 for row in rows if row.get("error") is not None),
        ])
    lines += table(["stage", "planned", "done", "left", "rows in the log", "rows with an error"], stage_rows)
    damaged = sum(run["damaged"].values())
    if damaged:
        lines.append(f"{damaged} lines in the logs were cut short and could not be read.")

    encoded = [done["encode"][eid] for eid in run["encodings"] if eid in done["encode"]]
    decoded = [done["decode"][game["game_id"]] for game in plan if game["game_id"] in done["decode"]]
    scored = [done["evaluate"][game["game_id"]] for game in plan if game["game_id"] in done["evaluate"]]
    lines += [
        "",
        f"Encodings done: {len(encoded)}"
        f" (reply could not be read: {sum(1 for row in encoded if row['clean'] is None)};"
        f" nothing left after cleaning: {sum(1 for row in encoded if row['clean'] is not None and row['clean']['words'] < 1)})",
        f"Decodings done: {len(decoded)}"
        f" (skipped, nothing to read: {sum(1 for row in decoded if row['skipped'])};"
        f" reply could not be read: {sum(1 for row in decoded if not row['skipped'] and row['guess'] is None)})",
        "",
        f"Dollars spent: {usd(run['spent'])} (every row of every stage, failed calls included)",
        "",
        "Calls, tokens and dollars by model and stage (tokens out include the reasoning tokens)",
    ]

    totals: dict[tuple[str, str], dict] = {}
    for stage in STAGES:
        for row in run["rows"][stage]:
            if not row.get("calls"):
                continue
            usage = row["usage"]
            total = totals.setdefault((row[ROLE[stage]]["model"], stage), {
                "rows": 0, "calls": 0, "in": 0, "out": 0, "reasoning": 0, "cost": 0.0,
                "words": 0, "struck": 0, **{reason: 0 for reason in FAIL_REASONS},
            })
            total["rows"] += 1
            total["calls"] += row["calls"]
            total["in"] += usage["prompt_tokens"]
            total["out"] += usage["completion_tokens"]
            total["reasoning"] += usage["reasoning_tokens"]
            total["cost"] += usage["cost"]
            if row.get("fail_reason") in FAIL_REASONS:
                total[row["fail_reason"]] += 1
            if stage == "encode" and row.get("clean"):
                total["words"] += row["clean"]["words"]
                total["struck"] += row["clean"]["struck"]
    in_order = sorted(totals.items(), key=lambda kv: (kv[0][0], STAGES.index(kv[0][1])))
    sums = {name: sum(total[name] for total in totals.values()) for name in ("calls", "in", "out", "reasoning", "cost")}
    model_rows = [[model, stage, total["calls"], total["in"], total["out"], total["reasoning"], usd(total["cost"])]
                  for (model, stage), total in in_order]
    model_rows.append(["total", "", sums["calls"], sums["in"], sums["out"], sums["reasoning"], usd(sums["cost"])])
    lines += table(["model", "stage", "calls", "tokens in", "tokens out", "of which reasoning", "dollars"],
                   model_rows, left_columns=2)

    # Rows that made a call and lack what their stage is for, by why; for encodings, how much was struck.
    lines += ["", "Rows without a result by reason, words struck, and dollars per call, by model and stage"]
    detail_rows = []
    for (model, stage), total in in_order:
        struck = f"{total['struck'] / total['words']:.1%}" if stage == "encode" and total["words"] else "-"
        detail_rows.append([model, stage, total["rows"], *(total[reason] for reason in FAIL_REASONS),
                            struck, usd(total["cost"] / total["calls"])])
    lines += table(["model", "stage", "rows", *FAIL_REASONS, "words struck", "dollars per call"],
                   detail_rows, left_columns=2)

    lines.append("")
    if scored:
        mean = sum(row["score"] for row in scored) / len(scored)
        by_method: dict[str, int] = {}
        for row in scored:
            by_method[row["method"]] = by_method.get(row["method"], 0) + 1
        how = ", ".join(f"{method} {count}" for method, count in sorted(by_method.items()))
        lines.append(f"Mean score: {mean:.2f} over {len(scored)} of {len(plan)} games (scored by: {how})")
    else:
        lines.append(f"Mean score: no game is scored yet (0 of {len(plan)})")
    return "\n".join(lines)


# ---------------------------------------------------------------- verify: a ceiling per reasoning level

def wrong_max_tokens(config: dict, rows: dict[str, list[dict]]) -> tuple[int, list[str]]:
    """(how many encoding and decoding rows made a call, those of them made under the wrong max_tokens).

    The right one is what the config gives the reasoning level of the row's
    player (see max_tokens_of). A row can hold another when a go made it before
    the config was changed, or when the row was changed by hand; its reply does
    not belong with the others of its level.
    """
    made, wrong = 0, []
    for stage in ("encode", "decode"):
        for row in rows[stage]:
            if not row.get("calls"):
                continue
            made += 1
            player = row.get(ROLE[stage]) or {}
            right = max_tokens_of(config, {"effort": player.get("effort")})
            if row.get("max_tokens") != right:
                wrong.append(f"{stage} {row.get(KEY[stage])} has {row.get('max_tokens')}, "
                             f"not the {right} of {player.get('effort') or 'default'}")
    return made, wrong


def max_tokens_line(run_dir: Path) -> tuple[bool, str] | None:
    """For `verify`: (whether every player's call was made under its level's max_tokens, the line that says so).

    None for a run whose config has no max_tokens_by_effort: it has one
    max_tokens for every player, and no line is printed for it.
    """
    run_dir = Path(run_dir)
    config = read_json(run_dir / CONFIG_FILE) if (run_dir / CONFIG_FILE).exists() else None
    if not isinstance(config, dict) or BY_EFFORT_KEY not in config:
        return None
    try:
        made, wrong = wrong_max_tokens(config, {stage: read_log(run_dir / LOG_FILES[stage])[0]
                                                for stage in ("encode", "decode")})
        named = ", ".join(f"{effort} {max_tokens}" for effort, max_tokens in config[BY_EFFORT_KEY].items())
    except Exception as problem:      # a config changed by hand, most likely: the check has failed
        return False, f"FAIL max_tokens: the check could not be made: {type(problem).__name__}: {problem}"
    if wrong:
        more = f" and {len(wrong) - 3} more" if len(wrong) > 3 else ""
        return False, (f"FAIL max_tokens: {len(wrong)} of {made} encoding and decoding rows that made a call were "
                       f"made under another max_tokens than {CONFIG_FILE} gives their player's reasoning level: "
                       f"{', '.join(wrong[:3])}{more}")
    return True, (f"PASS max_tokens: {made} encoding and decoding rows made a call, each under the max_tokens "
                  f"{CONFIG_FILE} gives its player's reasoning level ({named}; any other level {config['max_tokens']})")


# ---------------------------------------------------------------- the command line

def cmd_plan(args) -> int:
    run_dir = run_dir_for(args.run)
    try:
        config = read_json(args.config)
    except OSError as exc:
        raise RunError(f"cannot read the config {args.config}: {exc.strerror}") from None
    except ValueError as exc:
        raise RunError(f"the config {args.config} is not JSON: {exc}") from None
    plan = write_plan(run_dir, config, force=args.force, config_path=args.config, argv=args.argv, historical=args.replay_versions)
    games, encodings = plan["games"], plan["encodings"]

    models_config = load_models()
    price_out = {entry["id"]: entry["usd_per_m_out"] for entry in models_config["models"]}
    ceiling = (
        sum(max_tokens_of(config, encoding["encoder"]) * price_out[encoding["encoder"]["model"]] for encoding in encodings)
        + sum(max_tokens_of(config, game["decoder"]) * price_out[game["decoder"]["model"]] for game in games)
        + len(games) * config["evaluator_max_tokens"] * price_out[models_config["evaluator"]["model"]]
    ) / 1_000_000
    players = {player_name(encoding["encoder"]) for encoding in encodings}
    players |= {player_name(game["decoder"]) for game in games}
    unread = sum(1 for encoding in encodings if not encoding["games"])
    print(f"Planned run {args.run}: {len(games)} games on {len(encodings)} encodings, "
          f"{len(players)} players taking part, {sum(1 for game in games if game['self_play'])} self-play.")
    if unread:
        print(f"{unread} of the encodings are read by no game; they are made last.")
    if games and games[-1]["block"] is not None:
        print(f"The games come in {games[-1]['block'] + 1} blocks; `go --blocks N` plays the first N.")
    print(f"Wrote {CONFIG_FILE}, {PLAN_FILE}, {PLAN_ENCODINGS_FILE} and {MANIFEST_FILE} in {run_dir}.")
    if BY_EFFORT_KEY in config:
        taking_part = [encoding["encoder"] for encoding in encodings] + [game["decoder"] for game in games]
        levels = {player["effort"] or "default": max_tokens_of(config, player) for player in taking_part}
        in_order = [level for level in ("default", *reversed(openrouter.EFFORTS)) if level in levels]
        print("The max_tokens of a player's calls, by its reasoning level: "
              + ", ".join(f"{level} {levels[level]}" for level in in_order) + ".")
    print(f"If every call used all of its max_tokens once, the output would cost {usd(ceiling)} "
          "(prompts and second tries come on top; a usual call uses far less).")
    kept = sum(len(read_log(run_dir / LOG_FILES[stage])[0]) for stage in STAGES)
    if kept:
        print(f"The logs already hold {kept} rows. They are kept: rows for games still in the plan are used, "
              "and every row still counts toward the dollars spent.")
    return 0


def cmd_go(args) -> int:
    run_dir = run_dir_for(args.run)
    # Every refusal comes before the key is looked for.
    check_go_allowed(args.run, args.dry_run, args.max_usd)
    read_plan(run_dir)

    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    models = load_models()
    for model in models["models"]:
        # Scored players are identified by their assigned effort. Routing or
        # retrying without that setting would create a different treatment.
        model["provider"] = {**model.get("provider", {}), "require_parameters": True}
    if args.dry_run:
        client = openrouter.FakeClient(models)
    else:
        client = openrouter.OpenRouterClient(openrouter.load_key(), models)
    try:
        summary = go(run_dir, client, max_usd=args.max_usd, workers=args.workers,
                     stage=args.stage, dry_run=args.dry_run, per_model=args.per_model,
                     evaluator_parallel=args.evaluator_parallel, blocks=args.blocks, argv=args.argv)
    finally:
        if hasattr(client, "close"):
            client.close()
    return 0 if summary["finished"] else 1


def cmd_status(args) -> int:
    print(status_text(run_dir_for(args.run)))
    return 0


def cmd_verify(args) -> int:
    """Exit code 0 when every check of pst.verify passes, 1 when one fails.

    A run whose config gives max_tokens_by_effort has one line more, before
    the eight checks: PASS or FAIL max_tokens (see max_tokens_line). When that
    line fails the run is not verified, whatever the eight checks say.
    """
    run_dir = run_dir_for(args.run)
    read_plan(run_dir)
    from pst.verify import verify_run
    by_level = max_tokens_line(run_dir)
    if by_level is not None:
        print(by_level[1])
    verified = verify_run(run_dir)
    if verified and by_level is not None and not by_level[0]:
        print(f"NOT VERIFIED: run {run_dir.name}: the eight checks do not look at max_tokens; "
              "the line before them does, and it failed.")
        return 1
    return 0 if verified else 1


def cmd_export(args) -> int:
    run_dir = run_dir_for(args.run)
    read_plan(run_dir)
    from pst.export import export_games
    export_games(run_dir)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m pst.run", description="Plan a run, make its calls, report on it.")
    commands = parser.add_subparsers(dest="command", required=True)

    plan = commands.add_parser("plan", help="sample the games of a run and write its plan")
    plan.add_argument("--config", required=True, help="the config file, JSON")
    plan.add_argument("--run", required=True, help="the run's name; its folder is runs/NAME")
    plan.add_argument("--force", action="store_true", help="write over a plan that is already there")
    plan.add_argument("--replay-versions", action="store_true", help="reconstruct the plan with its recorded version IDs for offline verification")
    plan.set_defaults(handler=cmd_plan)

    go_parser = commands.add_parser("go", help="make the calls that are still to do")
    go_parser.add_argument("--run", required=True)
    go_parser.add_argument("--max-usd", type=float, default=None,
                           help="stop launching calls before the run's dollars could pass this, taking every call at "
                                "its worst case by the book; required unless --dry-run")
    go_parser.add_argument("--workers", type=int, default=DEFAULT_WORKERS, help=f"calls at once (default {DEFAULT_WORKERS})")
    go_parser.add_argument("--per-model", type=int, default=DEFAULT_PER_MODEL,
                           help=f"most calls at once for one model as a player (default {DEFAULT_PER_MODEL})")
    go_parser.add_argument("--evaluator-parallel", type=int, default=DEFAULT_EVALUATOR_PARALLEL,
                           help=f"most evaluator calls at once (default {DEFAULT_EVALUATOR_PARALLEL})")
    go_parser.add_argument("--blocks", type=int, default=None,
                           help="only the games of the plan's first N blocks, and the encodings they read")
    go_parser.add_argument("--stage", choices=[*STAGES, "all"], default="all")
    go_parser.add_argument("--dry-run", action="store_true",
                           help=f"use the fake client: no network, no cost; only for runs named {DRY_PREFIX}...")
    go_parser.set_defaults(handler=cmd_go)

    status = commands.add_parser("status", help="rows, dollars, tokens, failures and the mean score of a run")
    status.add_argument("--run", required=True)
    status.set_defaults(handler=cmd_status)

    verify = commands.add_parser("verify", help="check that the run can be reconstructed from what is on disk")
    verify.add_argument("--run", required=True)
    verify.set_defaults(handler=cmd_verify)

    export = commands.add_parser("export", help="write games.csv, one row per game")
    export.add_argument("--run", required=True)
    export.set_defaults(handler=cmd_export)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Exit code 0 when the command did all it was asked, 1 when a go is not finished or a verify fails, 2 when it was refused."""
    args = build_parser().parse_args(argv)
    # The command line as it was given, for the manifest.
    args.argv = list(sys.argv) if argv is None else ["pst.run", *argv]
    try:
        return args.handler(args)
    except RunError as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    except openrouter.MissingKeyError as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
