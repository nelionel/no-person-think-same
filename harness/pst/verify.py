"""Prove that a run can be reconstructed from what is on disk.

    python -m pst.run verify --run NAME

verify_run() only reads. It makes eight checks, prints one line for each,
starting PASS, FAIL or SKIP, then a last line, and returns True when no check
failed:

    1 coverage   every encoding and game of the plan has one settled row per stage, or is still to do
    2 prompts    every prompt file hashes to its name, and every row's prompt renders again to its sha256
    3 cleaning   cleaning each stored explanation again gives the stored cleaned text and counts
    4 scoring    the program-given scores, the evaluator's rounding and the misquote counts come out the same
                 (a misquote count may be that of today's rule or of the first runs' rule; a string's
                 score may be that of today's rule or of the rule before 2026-11-17)
    5 plan       sampling the plan again from config.json gives the stored plan
    6 dollars    the rows, `status` and responses.jsonl agree on the dollars spent
    7 secrets    no file in the run folder holds the key or a stored Authorization header
    8 records    every call has its request, its tries and its reply; the manifest matches the files

Checks 2 to 5 use the code and the files of today. When the manifest says
that a file one of them uses (see USES) has changed since the plan, that check
is skipped and the changed files are named: only the run's own commit can make
it. A change to a file a check does not use (this module, the client, the
export) does not stop it. A run made before v0.1 lacks some records;
what cannot be checked there is reported as "not recorded (made before v0.1)"
and does not fail.

Each check is a function check_<name>(run) -> (status, message), where `run`
is what load_run() returns.
"""
from __future__ import annotations

import functools
import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path

from pst import openrouter, provenance
from pst import run as runner
from pst.clean import clean_for_game
from pst.games import BEAR_V0, load_recorded_game
from pst.prompts import decoder_prompt, encoder_prompt, evaluator_prompt
from pst.questions import load_questions
from pst.score import misquotes, misquotes_v0, shortcut, shortcut_v0

PASS, FAIL, SKIP = "PASS", "FAIL", "SKIP"
NOT_RECORDED = "not recorded (made before v0.1)"

STAGES = ("encode", "decode", "evaluate")
LOG_FILES = {"encode": "encodings.jsonl", "decode": "decodings.jsonl", "evaluate": "evaluations.jsonl"}
# The field that says what a row of each log is about.
KEY = {"encode": "encoding_id", "decode": "game_id", "evaluate": "game_id"}
NOUN = {"encode": "encodings", "decode": "decodings", "evaluate": "evaluations"}

PLAN_FILE = "plan.jsonl"
PLAN_ENCODINGS_FILE = "plan_encodings.jsonl"
CONFIG_FILE = "config.json"
MANIFEST_FILE = "manifest.json"
RESPONSES_FILE = "responses.jsonl"
PROMPTS_DIR = "prompts"

ENCODING_FIELDS = ("encoding_id", "version", "question_id", "encoder")

# Two sums of dollars are the same when they differ by less than a hundredth of a cent.
SAME_USD = 0.0001
# A stored header: the word as a JSON key. In a JSON file a quotation mark inside
# a text is written \" and so a model that writes the word can never match this.
HEADER_AS_JSON_KEY = re.compile(rb'"authorization"\s*:', re.IGNORECASE)
JSON_SUFFIXES = (".json", ".jsonl")
EXAMPLES = 3


# ---------------------------------------------------------------- reading a run folder

def read_jsonl(path) -> tuple[list[dict], int]:
    """(the rows of a JSON-lines file, how many lines could not be read). No file: no rows."""
    rows, damaged = [], 0
    path = Path(path)
    if not path.exists():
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


def _read_json(path):
    path = Path(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def load_run(run_dir) -> dict:
    """Everything verify and export read from a run folder.

    "games" is plan.jsonl. "encodings" is every encoding to collect:
    plan_encodings.jsonl, or without that file the encodings the games need.
    "settled" maps each stage to {key: its newest row whose error is null}.
    "manifest", "config", "responses" and "plan_encodings" are None when
    their file is not there.
    """
    run_dir = Path(run_dir)
    if not (run_dir / PLAN_FILE).exists():
        raise runner.RunError(f"there is no plan at {run_dir / PLAN_FILE}")
    games, damaged = read_jsonl(run_dir / PLAN_FILE)

    plan_encodings = None
    if (run_dir / PLAN_ENCODINGS_FILE).exists():
        plan_encodings, more = read_jsonl(run_dir / PLAN_ENCODINGS_FILE)
        damaged += more
    if plan_encodings is not None:
        encodings = plan_encodings
    else:
        needed: dict[str, dict] = {}
        for game in games:
            needed.setdefault(game["encoding_id"], {field: game.get(field) for field in ENCODING_FIELDS})
        encodings = list(needed.values())

    rows, settled = {}, {}
    for stage in STAGES:
        rows[stage], more = read_jsonl(run_dir / LOG_FILES[stage])
        damaged += more
        settled[stage] = {row[KEY[stage]]: row for row in rows[stage]
                          if KEY[stage] in row and row.get("error") is None}

    responses = None
    if (run_dir / RESPONSES_FILE).exists():
        responses, more = read_jsonl(run_dir / RESPONSES_FILE)
        damaged += more

    return {
        "dir": run_dir,
        "games": games,
        "encodings": encodings,
        "plan_encodings": plan_encodings,
        "rows": rows,
        "settled": settled,
        "damaged": damaged,
        "config": _read_json(run_dir / CONFIG_FILE),
        "manifest": _read_json(run_dir / MANIFEST_FILE),
        "responses": responses,
        "questions": {question["id"]: question for question in load_questions()},
    }


def fail_reason_of(row: dict) -> str | None:
    """Why the row lacks what its stage is for, or None when it has it.

    A row made before v0.1 has no "fail_reason"; it is then worked out from
    the row's finish_reason and errors, by the rule v0.1 writes down.
    """
    if "fail_reason" in row:
        return row["fail_reason"]
    wanted = {"encode": "explanation", "decode": "guess", "evaluate": "score"}.get(row.get("stage"))
    if wanted is None or row.get(wanted) is not None:
        return None
    if row.get("error") is not None and row.get("parse_error") is None:
        return "call_error"
    if not row.get("calls"):
        return None          # no call was made: a skipped decoding
    if row.get("finish_reason") in ("content_filter", "length"):
        return row["finish_reason"]
    return "unreadable"


def cost_of(row: dict) -> float:
    """The dollars of a row, or of one call's fields: usage.cost, 0 when there is none."""
    cost = (row.get("usage") or {}).get("cost")
    return float(cost) if _is_number(cost) else 0.0


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _some(items) -> str:
    """The first few items of a list, and how many more there are."""
    items = [str(item) for item in items]
    more = len(items) - EXAMPLES
    return ", ".join(items[:EXAMPLES]) + (f" and {more} more" if more > 0 else "")


def _usd(amount: float) -> str:
    return f"${amount:.6f}"


@functools.lru_cache(maxsize=None)
def _game(version: str) -> dict | None:
    try:
        return load_recorded_game(version)
    except (ValueError, OSError):
        return None


def prompt_sha256(prompt: str) -> str:
    """The name the runner gives a prompt's file."""
    return hashlib.sha256(prompt.encode("utf-8", errors="surrogatepass")).hexdigest()


# ---------------------------------------------------------------- 1 coverage

def check_coverage(run: dict) -> tuple[str, str]:
    """Every encoding and game of the plan has one settled row per stage, or is still to do."""
    games, settled = run["games"], run["settled"]
    wanted = {
        "encode": [encoding["encoding_id"] for encoding in run["encodings"]],
        "decode": [game["game_id"] for game in games],
        "evaluate": [game["game_id"] for game in games],
    }
    parts, problems, worked_out = [], [], False
    for stage in STAGES:
        keys = wanted[stage]
        if len(set(keys)) != len(keys):
            problems.append(f"the plan lists {len(keys) - len(set(keys))} {NOUN[stage]} more than once")
        good = Counter(row[KEY[stage]] for row in run["rows"][stage]
                       if KEY[stage] in row and row.get("error") is None)
        done = [key for key in dict.fromkeys(keys) if key in good]
        reasons = Counter(fail_reason_of(settled[stage][key]) for key in done)
        worked_out = worked_out or any("fail_reason" not in settled[stage][key] for key in done)
        del reasons[None]
        part = f"{NOUN[stage]} {len(done)}/{len(keys)} done, {len(keys) - len(done)} to do"
        details = [f"{reason} {count}" for reason, count in sorted(reasons.items())]
        skipped = sum(1 for key in done if settled[stage][key].get("skipped"))
        if skipped:
            details.append(f"skipped {skipped}")
        parts.append(part + (f" ({', '.join(details)})" if details else ""))

        twice = [key for key in done if good[key] > 1]
        if twice:
            problems.append(f"{len(twice)} {NOUN[stage]} have more than one settled row: {_some(twice)}")
        extra = len(set(good) - set(keys))
        if extra:
            parts.append(f"{extra} settled {NOUN[stage]} are not in the plan")

    no_decoding = [game["game_id"] for game in games
                   if game["game_id"] in settled["evaluate"] and game["game_id"] not in settled["decode"]]
    if no_decoding:
        problems.append(f"{len(no_decoding)} games have a settled evaluation but no settled decoding: "
                        f"{_some(no_decoding)}")
    no_encoding = [game["game_id"] for game in games
                   if game["game_id"] in settled["decode"] and game["encoding_id"] not in settled["encode"]]
    if no_encoding:
        problems.append(f"{len(no_encoding)} games have a settled decoding but no settled encoding: "
                        f"{_some(no_encoding)}")

    if worked_out:
        parts.append(f"fail_reason {NOT_RECORDED}: worked out from finish_reason")
    if run["damaged"]:
        parts.append(f"{run['damaged']} lines were cut short and could not be read")
    return (FAIL if problems else PASS), "; ".join(problems + parts)


# ---------------------------------------------------------------- 2 prompts

def expected_prompt(run: dict, stage: str, row: dict) -> str | None:
    """The prompt of a row's call, rendered again from the files on disk; None when it cannot be."""
    question = run["questions"].get(row.get("question_id"))
    if question is None:
        return None
    if stage == "evaluate":
        return evaluator_prompt(question, row["guess"]) if isinstance(row.get("guess"), str) else None
    game = _game(row.get("version"))
    if game is None:
        return None
    if stage == "encode":
        return encoder_prompt(game, question)
    encoding = run["settled"]["encode"].get(row.get("encoding_id"))
    cleaned = (encoding or {}).get("clean")
    return decoder_prompt(game, question, cleaned["text"]) if cleaned else None


def check_prompts(run: dict) -> tuple[str, str]:
    """Every prompt file hashes to its name, and every row's prompt renders again to its prompt_sha256."""
    prompts_dir = run["dir"] / PROMPTS_DIR
    files = sorted(path for path in prompts_dir.iterdir() if path.is_file()) if prompts_dir.is_dir() else []
    wrong_name = [path.name for path in files if path.name != provenance.sha256_file(path) + ".txt"]
    on_disk = {path.stem for path in files}

    checked, differs, no_file = Counter(), [], []
    rendered: dict[tuple, str] = {}       # an encoder prompt is the same for every encoder
    for stage in STAGES:
        for row in run["rows"][stage]:
            stored = row.get("prompt_sha256")
            if stored is None or (stage == "evaluate" and row.get("method") != "evaluator"):
                continue
            checked[stage] += 1
            if stored not in on_disk:
                no_file.append(row.get(KEY[stage]))
            if stage == "encode":
                cell = (row.get("version"), row.get("question_id"))
                if cell not in rendered:
                    rendered[cell] = expected_prompt(run, stage, row)
                prompt = rendered[cell]
            else:
                prompt = expected_prompt(run, stage, row)
            if prompt is None or prompt_sha256(prompt) != stored:
                differs.append(f"{stage} {row.get(KEY[stage])}")

    problems = []
    if wrong_name:
        problems.append(f"{len(wrong_name)} of {len(files)} prompt files do not hash to their names: {_some(wrong_name)}")
    if differs:
        problems.append(f"{len(differs)} of {sum(checked.values())} rows have a prompt that renders "
                        f"differently today: {_some(differs)}")
    if no_file:
        problems.append(f"{len(no_file)} rows name a prompt that has no file: {_some(no_file)}")
    if differs and not wrong_name and not no_file and not run["manifest"]:
        # A run without a manifest cannot say which wording made it. Its prompt files are whole
        # (each hashes to its name, every row has its file), so a prompt that renders differently
        # today means the wording has changed since, or cannot be told from that.
        return SKIP, (f"not checked: {len(files)} prompt files hash to their names and every row has its file, but "
                      f"{len(differs)} of {sum(checked.values())} prompts render differently today and this run has "
                      "no manifest to say whether the wording changed since; check it with the code of the commit "
                      "that made it (see the run's NOTE.md)")
    message = (f"{len(files)} prompt files hash to their names; rendered again to the stored sha256: "
               f"{checked['encode']} encoder, {checked['decode']} decoder and {checked['evaluate']} evaluator prompts")
    if run["manifest"] is None:
        message += f"; whether the files changed since the plan is {NOT_RECORDED}"
    return (FAIL, "; ".join(problems)) if problems else (PASS, message)


# ---------------------------------------------------------------- 3 cleaning

def check_cleaning(run: dict) -> tuple[str, str]:
    """Cleaning each stored explanation again gives the stored cleaned text and counts."""
    checked, differs = 0, []
    for row in run["rows"]["encode"]:
        if row.get("explanation") is None:
            continue
        checked += 1
        game = _game(row.get("version"))
        if game is None or clean_for_game(row["explanation"], game) != row.get("clean"):
            differs.append(row.get("encoding_id"))
    if differs:
        return FAIL, f"{len(differs)} of {checked} explanations clean differently today: {_some(differs)}"
    return PASS, f"{checked} explanations cleaned again: the same text and counts"


# ---------------------------------------------------------------- 4 scoring

def check_scoring(run: dict) -> tuple[str, str]:
    """The scores a program gave, the evaluator's rounding and the misquote counts come out the same."""
    # A score a program gave is right when today's rule gives it, or the rule of before
    # 2026-11-17 does (a string needed its capitals and signs for a 3, and scored 2.5
    # "exact_loose" without them; see pst.score.shortcut_v0): the rows made before that
    # day hold that rule's scores.
    by_method, by_old_rule, wrong_score = Counter(), 0, []
    for row in run["rows"]["evaluate"]:
        method, score = row.get("method"), row.get("score")
        if method == "evaluator" and score is None:
            continue                 # a try that settled nothing: there is no score to check
        by_method[method] += 1
        question = run["questions"].get(row.get("question_id"))
        if method in ("exact", "exact_loose"):
            right = question is not None and shortcut(question, row.get("guess")) == (score, method)
            if not right and question is not None and shortcut_v0(question, row.get("guess")) == (score, method):
                right = True
                by_old_rule += 1
        elif method == "evaluator":
            right = _is_number(row.get("score_raw")) and score == runner.to_scale(row["score_raw"])
        elif method in ("no_explanation", "no_guess"):
            right = _is_number(score) and score == 0
        else:
            right = False
        if not right:
            wrong_score.append(f"{row.get('game_id')} ({method})")

    # A count is right when today's rule gives it, or the rule of the first runs does
    # (double marks only; see pst.score.misquotes_v0): their rows hold that rule's counts.
    quoted, by_first_rule, wrong_quotes = 0, 0, []
    for row in run["rows"]["decode"]:
        if row.get("guess") is None:
            continue
        quoted += 1
        encoding = run["settled"]["encode"].get(row.get("encoding_id"))
        cleaned = (encoding or {}).get("clean")
        if not cleaned or not isinstance(row.get("reasoning"), str):
            wrong_quotes.append(row.get("game_id"))
        elif misquotes(row["reasoning"], cleaned["text"]) == row.get("misquotes"):
            continue
        elif misquotes_v0(row["reasoning"], cleaned["text"]) == row.get("misquotes"):
            by_first_rule += 1
        else:
            wrong_quotes.append(row.get("game_id"))

    problems = []
    if wrong_score:
        problems.append(f"{len(wrong_score)} of {sum(by_method.values())} scores do not come out the same: "
                        f"{_some(wrong_score)}")
    if wrong_quotes:
        problems.append(f"{len(wrong_quotes)} of {quoted} misquote counts do not come out the same: "
                        f"{_some(wrong_quotes)}")
    if problems:
        return FAIL, "; ".join(problems)
    program = by_method["exact"] + by_method["exact_loose"]
    zero = by_method["no_explanation"] + by_method["no_guess"]
    message = f"{program} scores given by the program scored again"
    if by_old_rule:
        message += (f" ({by_old_rule} of them are the scores of the rule for strings before 2026-11-17, "
                    "capitals and signs counted, and differ from today's)")
    message += (f", {by_method['evaluator']} evaluator scores "
                f"are to_scale(score_raw), {zero} games without an explanation or a guess score 0; "
                f"{quoted} misquote counts counted again")
    if by_first_rule:
        message += (f" ({by_first_rule} of them are the counts of the first runs' rule, double marks only, "
                    "and differ from today's)")
    return PASS, message


# ---------------------------------------------------------------- 5 plan

def check_plan(run: dict) -> tuple[str, str]:
    """Sampling the plan again from config.json gives plan.jsonl and plan_encodings.jsonl."""
    build_plan = getattr(runner, "build_plan", None)
    if build_plan is None:
        return SKIP, "pst.run has no build_plan yet: the plan cannot be sampled again"
    if run["plan_encodings"] is None:
        return SKIP, f"{PLAN_ENCODINGS_FILE}: {NOT_RECORDED}; the plan was not sampled again"
    if run["config"] is None:
        return FAIL, f"{CONFIG_FILE} is missing: there is nothing to sample the plan from"

    options = {"historical": True} if BEAR_V0 in run["config"].get("versions", []) else {}
    built = json.loads(json.dumps(build_plan(run["config"], **options)))
    problems = []
    for what, stored, again in (("games", run["games"], built.get("games")),
                                ("encodings", run["plan_encodings"], built.get("encodings"))):
        if again != stored:
            again = again if isinstance(again, list) else []
            differing = sum(1 for a, b in zip(stored, again) if a != b) + abs(len(stored) - len(again))
            problems.append(f"{differing} of {len(stored)} {what} of the stored plan differ from the plan sampled again")
    if problems:
        return FAIL, "; ".join(problems)
    return PASS, (f"{len(run['games'])} games and {len(run['plan_encodings'])} encodings sampled again from "
                  f"{CONFIG_FILE}: the same plan")


# ---------------------------------------------------------------- 6 dollars

def stated_cost(body) -> float | None:
    """The cost a reply body states in usage.cost; None when it states none (the client then estimated it)."""
    usage = body.get("usage") if isinstance(body, dict) else None
    cost = usage.get("cost") if isinstance(usage, dict) else None
    return float(cost) if _is_number(cost) else None


def calls_of(row: dict) -> list[tuple[int, dict]]:
    """(which try, the fields of that call) for each call a row made: the row itself holds the last one."""
    if not row.get("calls"):
        return []
    first = row.get("first_try")
    return [(1, first), (2, row)] if isinstance(first, dict) else [(1, row)]


def _not_estimated_usd(row: dict, has_stated_cost) -> float:
    """The dollars of the row's calls whose cost the reply stated.

    A row with two calls holds the sum, and one "cost_estimated" for both; the
    first call's own numbers are in first_try. Where the row cannot say which
    call was estimated, has_stated_cost(row_id, try) does.
    """
    usage = row.get("usage") or {}
    first = row.get("first_try")
    if not row.get("calls"):
        return 0.0
    if not isinstance(first, dict):
        return 0.0 if usage.get("cost_estimated") else cost_of(row)
    first_estimated = bool((first.get("usage") or {}).get("cost_estimated"))
    if first_estimated:
        last_estimated = not has_stated_cost(row.get("row_id"), 2)
    else:
        last_estimated = bool(usage.get("cost_estimated"))
    first_usd = cost_of(first)
    return (0.0 if first_estimated else first_usd) + (0.0 if last_estimated else cost_of(row) - first_usd)


def check_dollars(run: dict) -> tuple[str, str]:
    """The dollars of all rows equal what `status` reports, and what the stored replies state."""
    rows = [row for stage in STAGES for row in run["rows"][stage]]
    in_rows = sum(cost_of(row) for row in rows)
    in_status = runner.read_run(run["dir"])["spent"]
    same = abs(in_rows - in_status) < SAME_USD
    message = f"{len(rows)} rows add up to {_usd(in_rows)}; status says {_usd(in_status)}"

    if run["responses"] is None:
        return (PASS if same else FAIL), f"{message}; {RESPONSES_FILE}: {NOT_RECORDED}"

    stated = {}
    in_responses = 0.0
    tried_again, tried_again_usd = 0, 0.0
    for line in run["responses"]:
        cost = stated_cost(line.get("body"))
        if "http_try" in line:
            # A reply the client asked for again after. No row counts it; say so if it states a cost.
            tried_again += 1
            tried_again_usd += cost or 0.0
        elif cost is not None:
            stated[(line.get("row_id"), line.get("try"))] = cost
            in_responses += cost
    recorded = [row for row in rows if "row_id" in row]
    in_rows_stated = sum(_not_estimated_usd(row, lambda row_id, n: (row_id, n) in stated) for row in recorded)
    same = same and abs(in_responses - in_rows_stated) < SAME_USD
    message += (f"; the replies in {RESPONSES_FILE} that state a cost add up to {_usd(in_responses)}, "
                f"the rows of the same calls to {_usd(in_rows_stated)}")
    if len(recorded) < len(rows):
        message += f"; the replies of {len(rows) - len(recorded)} rows: {NOT_RECORDED}"
    if tried_again:
        message += (f"; note: {tried_again} replies that the client asked for again are kept too, and state "
                    f"{_usd(tried_again_usd)} between them, which no row counts")
    return (PASS if same else FAIL), message


# ---------------------------------------------------------------- 7 secrets

def _loaded_key() -> str | None:
    """The key as the harness would load it, or None when there is none. It is only ever compared."""
    try:
        return openrouter.load_key()
    except openrouter.MissingKeyError:
        return None


def _holds_header_key(path: Path) -> bool:
    """Whether a JSON file has "authorization" as a key, in any letter case."""
    with open(path, "rb") as handle:
        return any(HEADER_AS_JSON_KEY.search(line) for line in handle)


def check_secrets(run: dict) -> tuple[str, str]:
    """No file under the run folder holds the key, or the word Authorization as a JSON key."""
    key = _loaded_key()
    leaks = provenance.find_leaks(run["dir"], key)
    files = sum(1 for path in run["dir"].rglob("*") if path.is_file())

    with_key = [leak["path"] for leak in leaks if leak["what"] == "key"]
    stored_header, only_written = [], []
    for leak in leaks:
        if leak["what"] != "authorization":
            continue
        path = run["dir"] / leak["path"]
        if path.suffix in JSON_SUFFIXES and _holds_header_key(path):
            stored_header.append(leak["path"])
        else:
            only_written.append(leak["path"])

    problems = []
    if with_key:
        problems.append(f"THE KEY IS IN {len(with_key)} files: {', '.join(with_key)}")
    if stored_header:
        problems.append(f"a stored Authorization header (the word as a JSON key) is in {len(stored_header)} files: "
                        f"{', '.join(stored_header)}")
    notes = []
    if key is None:
        notes.append("no key could be loaded, so only the header was searched for")
    if only_written:
        notes.append(f"note: the word authorization is written, not as a stored header, in {len(only_written)} "
                     f"files: {', '.join(only_written)}")
    searched = "the key and a stored Authorization header" if key is not None else "a stored Authorization header"
    if problems:
        return FAIL, "; ".join(problems + notes)
    return PASS, "; ".join([f"{files} files searched for {searched}: none found"] + notes)


# ---------------------------------------------------------------- 8 records

def check_records(run: dict) -> tuple[str, str]:
    """Every call has its request, its tries and its stored reply; the manifest matches the files."""
    manifest, responses = run["manifest"], run["responses"]
    rows = [(stage, row) for stage in STAGES for row in run["rows"][stage]]
    recorded = [(stage, row) for stage, row in rows if "row_id" in row]
    if manifest is None and responses is None and not recorded:
        return SKIP, (f"{NOT_RECORDED}: no {MANIFEST_FILE}, no {RESPONSES_FILE}, "
                      f"and none of the {len(rows)} rows has a row_id, a request or its tries")

    problems, notes = [], []
    # A line with "http_try" is a reply the client asked for again after: the call's own reply is the line without.
    lines = {(line.get("row_id"), line.get("try")): line for line in responses or [] if "http_try" not in line}
    ids = Counter(row["row_id"] for _stage, row in recorded)
    repeated = [row_id for row_id, count in ids.items() if count > 1]
    if repeated:
        problems.append(f"{len(repeated)} row ids are used more than once: {_some(repeated)}")

    with_call, calls, no_request, no_tries, no_line, other_id = 0, 0, [], [], [], []
    for _stage, row in recorded:
        made = calls_of(row)
        with_call += bool(made)
        for n, call in made:
            calls += 1
            if not call.get("request"):
                no_request.append(f"{row['row_id']} try {n}")
            if not call.get("tries"):
                no_tries.append(f"{row['row_id']} try {n}")
            if call.get("http_status") is None:
                continue             # no reply arrived, so there is no body to keep
            line = lines.get((row["row_id"], n))
            if line is None:
                no_line.append(f"{row['row_id']} try {n}")
            elif line.get("response_id") != call.get("response_id"):
                other_id.append(f"{row['row_id']} try {n}")
    for what, found in (("have no request", no_request), ("have no tries", no_tries),
                        (f"have no line in {RESPONSES_FILE}", no_line),
                        (f"have a line in {RESPONSES_FILE} with another response_id", other_id)):
        if found:
            problems.append(f"{len(found)} of {calls} calls {what}: {_some(found)}")
    without_row = sum(1 for row_id, _n in lines if row_id not in ids)
    if without_row:
        notes.append(f"note: {without_row} lines of {RESPONSES_FILE} belong to no row (a reply was stored and "
                     "its row was never written)")
    if len(recorded) < len(rows):
        notes.append(f"the records of {len(rows) - len(recorded)} rows: {NOT_RECORDED}")
    versions = Counter(str(row.get("harness_version")) for _stage, row in recorded)
    if versions:
        # A full commit hash is cut to 12 characters; "+dirty" after it stays.
        notes.append("code that wrote the rows: " + ", ".join(
            f"{version[:12] + version[40:]} ({count} rows)" for version, count in sorted(versions.items())))

    if manifest is None:
        if recorded:
            problems.append(f"{MANIFEST_FILE} is missing, so no row's invocation and no file's sha256 can be checked")
        else:
            notes.append(f"{MANIFEST_FILE}: {NOT_RECORDED}")
        known = set()
    else:
        known = {entry.get("n") for entry in manifest.get("invocations") or []}
        unknown = [row["row_id"] for _stage, row in recorded if row.get("invocation") not in known]
        if unknown:
            problems.append(f"{len(unknown)} rows name an invocation that is not in {MANIFEST_FILE}: {_some(unknown)}")
        problems.extend(_manifest_problems(run))

    if problems:
        return FAIL, "; ".join(problems + notes)
    message = (f"{with_call} rows made {calls} calls: each has its request, its tries and, where a reply came, "
               f"its line in {RESPONSES_FILE} with the same response_id")
    if manifest is not None:
        message += (f"; every row's invocation is one of the {len(known)} in {MANIFEST_FILE}; "
                    f"{CONFIG_FILE} and the plan files match the manifest")
    return PASS, "; ".join([message] + notes)


def _manifest_problems(run: dict) -> list[str]:
    """Where config.json, the plan files and the code diffs differ from what the manifest says of them."""
    manifest, run_dir = run["manifest"], run["dir"]
    problems = []

    config_file = run_dir / CONFIG_FILE
    stored = (manifest.get("config_file") or {}).get("sha256")
    same_bytes = config_file.exists() and provenance.sha256_file(config_file) == stored
    # The manifest may hold the sha256 of the file given to `plan`, which need not
    # have the same bytes as the run's copy; the config itself must be the same.
    if not same_bytes and (run["config"] is None or run["config"] != manifest.get("config")):
        problems.append(f"{CONFIG_FILE} is not the config in {MANIFEST_FILE}")

    plan = manifest.get("plan")
    if not isinstance(plan, dict):
        return problems + [f"{MANIFEST_FILE} has no \"plan\" entry with the sha256 of the plan files"]
    for name, key in ((PLAN_FILE, "plan_sha256"), (PLAN_ENCODINGS_FILE, "plan_encodings_sha256")):
        path = run_dir / name
        if not path.exists():
            problems.append(f"{name} is missing")
        elif provenance.sha256_file(path) != plan.get(key):
            problems.append(f"{name} does not have the sha256 in {MANIFEST_FILE}")

    gone = [name for name in manifest.get("code_diffs") or [] if not (run_dir / name).exists()]
    if gone:
        problems.append(f"{len(gone)} code diffs named in {MANIFEST_FILE} are missing: {_some(gone)}")
    return problems


# ---------------------------------------------------------------- all eight

CHECKS = (
    ("coverage", check_coverage),
    ("prompts", check_prompts),
    ("cleaning", check_cleaning),
    ("scoring", check_scoring),
    ("plan", check_plan),
    ("dollars", check_dollars),
    ("secrets", check_secrets),
    ("records", check_records),
)
# The checks that run today's code on today's files, and what each of them uses there:
# a file, or a folder (a name ending in "/"). A check means nothing once one of its
# files has changed, and is skipped; a change anywhere else leaves it standing.
USES = {
    "prompts": ("evals/", "games/", "questions/",
                "pst/__init__.py", "pst/games.py", "pst/prompts.py", "pst/questions.py"),
    "cleaning": ("games/", "pst/__init__.py", "pst/clean.py", "pst/games.py"),
    "scoring": ("questions/", "pst/__init__.py", "pst/games.py", "pst/questions.py", "pst/run.py", "pst/score.py"),
    "plan": ("configs/", "games/", "questions/", "pst/__init__.py", "pst/games.py", "pst/openrouter.py",
             "pst/questions.py", "pst/run.py", "pst/sample.py"),
}


def changed_since_plan(run: dict) -> list[str]:
    """The files the run depends on that no longer have the manifest's sha256; [] without a manifest."""
    manifest = run["manifest"]
    if not manifest or not isinstance(manifest.get("files"), dict):
        return []
    return [change["path"] for change in provenance.changed_files(manifest["files"])]


def used_and_changed(name: str, changed: list[str]) -> list[str]:
    """Those of the changed files that the check of this name uses; [] for a check that uses no file of today."""
    return [path for path in changed
            if any(path == used or (used.endswith("/") and path.startswith(used)) for used in USES.get(name, ()))]


def run_checks(run_dir) -> list[tuple[str, str, str]]:
    """(name, status, message) for each of the eight checks, in order. A check that breaks has failed."""
    run = load_run(run_dir)
    changed = changed_since_plan(run)
    commit = ((run["manifest"] or {}).get("code") or {}).get("commit")
    results = []
    for name, check in CHECKS:
        own = used_and_changed(name, changed)
        if own:
            message = (f"not checked: {len(own)} of the files this check uses changed since the plan: "
                       f"{', '.join(own)}; today's code cannot speak for the run")
            if isinstance(commit, str) and commit:
                message += f", its own commit {commit[:12]} can"
            results.append((name, SKIP, message))
            continue
        try:
            status, message = check(run)
        except Exception as problem:      # whatever a damaged folder does to a check, verify goes on
            status, message = FAIL, f"the check could not be made: {type(problem).__name__}: {problem}"
        results.append((name, status, " ".join(str(message).split())))
    return results


def verify_run(run_dir, echo=print) -> bool:
    """Print one line per check and a last line; True only when no check failed."""
    run_dir = Path(run_dir)
    results = run_checks(run_dir)
    key = _loaded_key()
    for number, (name, status, message) in enumerate(results, start=1):
        line = f"{status} {number} {name}: {message}"
        echo(line.replace(key, openrouter.HIDDEN) if key else line)
    count = Counter(status for _name, status, _message in results)
    verdict = "VERIFIED" if not count[FAIL] else "NOT VERIFIED"
    skipped = f", {count[SKIP]} not checked (SKIP)" if count[SKIP] else ""
    echo(f"{verdict}: run {run_dir.name}: {count[PASS]} checks passed, {count[FAIL]} failed{skipped}.")
    return not count[FAIL]
