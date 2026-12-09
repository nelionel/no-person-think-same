"""Write a run's games as one table: runs/NAME/games.csv.

    python -m pst.run export --run NAME

One row per game of the plan, in plan order. A game's cells come from its
settled rows (the newest row whose error is null) in encodings.jsonl,
decodings.jsonl and evaluations.jsonl. A cell is empty when there is nothing
to put in it: the game is not played yet, or the row was made before the
field existed. Tries that ended with an error are not in the table; `status`
counts their dollars.

Several games may read the same encoding. Each of them then repeats that
encoding's encode_* cells, so add up encode_usd over distinct encode_row_id
(or encodings), not over games.

The column source_run names the run a game came from: the run folder's own
name, or, in a folder derived from several runs (tools/combine_runs.py), the
source_run of the game's plan row. A games.csv written before this column
existed does not have it; there the folder's name is the source.
"""
from __future__ import annotations

import csv
import os
from pathlib import Path

from pst.verify import STAGES, fail_reason_of, load_run

GAMES_FILE = "games.csv"

GAME_COLUMNS = (
    "game_id", "source_run", "block", "order", "version", "question_id", "family", "kind", "secret",
    "encoder_model", "encoder_effort", "decoder_model", "decoder_effort", "self_play",
    "explanation_words", "explanation_struck", "explanation_cut", "encode_fail_reason",
    "guess", "decode_fail_reason", "misquotes_missing",
    "score", "method", "why",
    # What became of the game, and its score only when it was played to the end.
    # A refusal is marked as a refusal here; "score" keeps the 0 the run recorded for it.
    "outcome", "score_played",
)

REASON_WORDS = {"content_filter": "refused", "length": "out_of_tokens", "unreadable": "unreadable", "call_error": "call_error"}


def outcome_of(encoding: dict | None, decoding: dict | None, evaluation: dict | None) -> str:
    """One word for what became of a game.

    "played": an explanation was read and a guess was scored. Otherwise who
    stopped it and why: "encoder_refused", "decoder_refused" (a provider's
    content filter), "..._out_of_tokens", "..._unreadable", "..._call_error",
    "encoder_empty" (nothing left after cleaning), or "not_played" (no score yet).
    """
    if evaluation is None or evaluation.get("score") is None:
        return "not_played"
    reason = fail_reason_of(encoding) if encoding else None
    if reason:
        return "encoder_" + REASON_WORDS.get(reason, reason)
    if (decoding or {}).get("skipped"):
        return "encoder_empty"
    reason = fail_reason_of(decoding) if decoding else None
    if reason:
        return "decoder_" + REASON_WORDS.get(reason, reason)
    if (decoding or {}).get("guess") is None:
        return "decoder_unreadable"
    return "played"
# For each stage, <stage>_<name>: what its call used and returned.
CALL_COLUMNS = (
    "prompt_tokens", "completion_tokens", "reasoning_tokens", "usd", "latency_s", "calls",
    "finish_reason", "provider", "model_returned", "response_id", "row_id",
)
COLUMNS = GAME_COLUMNS + tuple(f"{stage}_{name}" for stage in STAGES for name in CALL_COLUMNS)


def call_cells(stage: str, row: dict | None) -> dict:
    """The <stage>_ cells of one settled row; all empty when there is no row."""
    row = row or {}
    usage = row.get("usage") or {}
    cells = {
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": usage.get("completion_tokens"),
        "reasoning_tokens": usage.get("reasoning_tokens"),
        "usd": usage.get("cost"),
        "latency_s": row.get("latency_s"),
        "calls": row.get("calls"),
        "finish_reason": row.get("finish_reason"),
        "provider": row.get("provider"),
        "model_returned": row.get("model_returned"),
        "response_id": row.get("response_id"),
        "row_id": row.get("row_id"),
    }
    return {f"{stage}_{name}": cells[name] for name in CALL_COLUMNS}


def game_cells(run: dict, game: dict, position: int) -> dict:
    """One game's row of the table, as {column: value}; None where there is nothing.

    `position` is the game's place in the plan, from 0: its "order" when the
    plan was written before v0.1 and has none, as the runner reads such a plan.
    """
    question = run["questions"].get(game.get("question_id")) or {}
    encoding = run["settled"]["encode"].get(game.get("encoding_id"))
    decoding = run["settled"]["decode"].get(game.get("game_id"))
    evaluation = run["settled"]["evaluate"].get(game.get("game_id"))
    cleaned = (encoding or {}).get("clean") or {}
    quoted = (decoding or {}).get("misquotes") or {}

    cells = {
        "game_id": game.get("game_id"),
        # The run the game came from: a derived folder's plan rows name it, any other folder is its own source.
        "source_run": game.get("source_run") or run["dir"].resolve().name,
        "block": game.get("block"),
        "order": game.get("order", position),
        "version": game.get("version"),
        "question_id": game.get("question_id"),
        "family": question.get("family"),
        "kind": question.get("kind"),
        "secret": question.get("secret"),
        "encoder_model": (game.get("encoder") or {}).get("model"),
        "encoder_effort": (game.get("encoder") or {}).get("effort"),
        "decoder_model": (game.get("decoder") or {}).get("model"),
        "decoder_effort": (game.get("decoder") or {}).get("effort"),
        "self_play": game.get("self_play"),
        "explanation_words": cleaned.get("words"),
        "explanation_struck": cleaned.get("struck"),
        "explanation_cut": cleaned.get("cut"),
        "encode_fail_reason": fail_reason_of(encoding) if encoding else None,
        "guess": (decoding or {}).get("guess"),
        "decode_fail_reason": fail_reason_of(decoding) if decoding else None,
        "misquotes_missing": len(quoted["missing"]) if isinstance(quoted.get("missing"), list) else None,
        "score": (evaluation or {}).get("score"),
        "method": (evaluation or {}).get("method"),
        "why": (evaluation or {}).get("why"),
    }
    cells["outcome"] = outcome_of(encoding, decoding, evaluation)
    cells["score_played"] = cells["score"] if cells["outcome"] == "played" else None
    for stage, row in (("encode", encoding), ("decode", decoding), ("evaluate", evaluation)):
        cells.update(call_cells(stage, row))
    return cells


def as_cell(value):
    """A value as the table shows it: nothing for None, true or false for a yes or no."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return value


def export_games(run_dir, echo=print) -> Path:
    """Write runs/NAME/games.csv (UTF-8, one header line) and return its path."""
    run = load_run(run_dir)
    path = run["dir"] / GAMES_FILE
    table = [game_cells(run, game, position) for position, game in enumerate(run["games"])]

    # Written whole or not at all: a reader never sees half a table.
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        with open(temporary, "w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(COLUMNS)
            for cells in table:
                writer.writerow([as_cell(cells[column]) for column in COLUMNS])
        os.replace(temporary, path)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise

    scored = sum(1 for cells in table if cells["score"] is not None)
    echo(f"Wrote {path}: {len(table)} games, {scored} of them scored, {len(table) - scored} not played to the end.")
    return path
