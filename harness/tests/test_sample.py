"""pilot_plan: the rules a to h at several sizes, determinism, and the argument checks.

Nothing here touches the network. One test starts two short Python processes
to show that the plan does not depend on how strings are hashed.
"""
import hashlib
import json
import os
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

import pytest

from pst import sample
from pst.sample import pilot_plan

PROJECT_ROOT = Path(__file__).resolve().parents[1]

QUESTION_IDS = [f"{letter}{n}" for letter in "ABCDEFG" for n in range(1, 7)] + ["H1", "H2", "H3"]

# 23 players, 1 version, 45 questions, 25 decodings each.
PILOT = {
    "versions": ["person-do-thing"],
    "question_ids": QUESTION_IDS,
    "n_players": 23,
    "decodings_per_player": 25,
}

# 45 players, 3 versions, 45 questions, 25 decodings each.
LARGE = {
    "versions": ["person-do-thing", "thing-do-thing", "bear-eat-fish"],
    "question_ids": QUESTION_IDS,
    "n_players": 45,
    "decodings_per_player": 25,
}

# The loose bound of the soft goal: after every whole block, no two cells
# are more than this many games apart.
SPREAD_BOUND = 3

# Small and awkward sizes: (players, questions, versions, decodings per player).
AWKWARD_SIZES = [
    (2, 1, 1, 1),
    (3, 2, 1, 2),
    (5, 7, 2, 14),
    (23, 45, 1, 45),
    (4, 3, 1, 3),
]


def sizes(n_players, n_questions, n_versions, decodings_per_player):
    """Arguments for pilot_plan with made-up version and question ids."""
    return {
        "versions": [f"v{i}" for i in range(n_versions)],
        "question_ids": [f"q{i}" for i in range(n_questions)],
        "n_players": n_players,
        "decodings_per_player": decodings_per_player,
    }


def check_plan(plan, versions, question_ids, n_players, decodings_per_player):
    """Assert that a plan lists the right encodings and that its games keep rules a to h."""
    P, D = n_players, decodings_per_player
    players = list(range(P))
    cells = [(version, question_id) for version in versions for question_id in question_ids]

    assert sorted(plan) == ["encodings", "games"]
    # Every encoding, in the fixed order, whether or not anyone decodes it.
    assert plan["encodings"] == [(v, q, encoder) for v, q in cells for encoder in players]
    assert len(plan["encodings"]) == len(versions) * len(question_ids) * P

    games = plan["games"]
    assert isinstance(games, list)
    assert len(games) == P * D
    for game in games:
        assert isinstance(game, tuple) and len(game) == 4
        version, question_id, encoder, decoder = game
        assert (version, question_id) in cells
        assert type(encoder) is int and 0 <= encoder < P
        assert type(decoder) is int and 0 <= decoder < P

    # a. every player decodes exactly D games
    decoded_by = Counter(decoder for _, _, _, decoder in games)
    assert [decoded_by[p] for p in players] == [D] * P
    # b. every player's encodings are decoded exactly D times in total
    encoded_by = Counter(encoder for _, _, encoder, _ in games)
    assert [encoded_by[p] for p in players] == [D] * P
    # c. no self-play
    assert all(encoder != decoder for _, _, encoder, decoder in games)
    # d. ordered pairs (decoder, encoder) are used equally often, to within one
    per_pair = Counter((decoder, encoder) for _, _, encoder, decoder in games)
    pair_counts = [per_pair[(d, e)] for d in players for e in players if d != e]
    assert len(pair_counts) == P * (P - 1)
    assert max(pair_counts) - min(pair_counts) <= 1
    # e. no encoding is decoded more than once
    assert len({(v, q, encoder) for v, q, encoder, _ in games}) == len(games)
    # f. no decoder gets the same cell twice
    assert len({(decoder, v, q) for v, q, _, decoder in games}) == len(games)
    # g. cells are used equally often, to within one
    per_cell = Counter((v, q) for v, q, _, _ in games)
    cell_counts = [per_cell[cell] for cell in cells]
    assert max(cell_counts) - min(cell_counts) <= 1
    # h. D consecutive blocks of P games; in each, every player decodes once and encodes once
    for k in range(D):
        block = games[k * P:(k + 1) * P]
        assert sorted(decoder for _, _, _, decoder in block) == players
        assert sorted(encoder for _, _, encoder, _ in block) == players


def worst_cell_spread(plan, versions, question_ids, n_players):
    """The largest gap between two cells' counts after any whole block."""
    counts = {(version, question_id): 0 for version in versions for question_id in question_ids}
    games = plan["games"]
    worst = 0
    for start in range(0, len(games), n_players):
        for version, question_id, _, _ in games[start:start + n_players]:
            counts[(version, question_id)] += 1
        worst = max(worst, max(counts.values()) - min(counts.values()))
    return worst


def digest(plan):
    """A sha256 of the whole plan."""
    return hashlib.sha256(json.dumps(plan, sort_keys=True).encode("utf-8")).hexdigest()


# The same digest, worked out by a fresh Python process; it also prints the
# hash of a string, to show that the process really hashes strings its own way.
DIGEST_SCRIPT = """
import hashlib, json, sys
from pst.sample import pilot_plan
plan = pilot_plan(**json.loads(sys.argv[1]))
print(hashlib.sha256(json.dumps(plan, sort_keys=True).encode("utf-8")).hexdigest())
print(hash("person-say-thing"))
"""


def digest_in_new_process(arguments, hash_seed):
    """(digest of the plan, hash of a string) from a process run under PYTHONHASHSEED."""
    env = {name: os.environ[name] for name in ("PATH", "SYSTEMROOT") if name in os.environ}
    env["PYTHONHASHSEED"] = hash_seed
    env["PYTHONPATH"] = str(PROJECT_ROOT)
    done = subprocess.run(
        [sys.executable, "-c", DIGEST_SCRIPT, json.dumps(arguments)],
        cwd=PROJECT_ROOT, env=env, capture_output=True, text=True, timeout=120,
    )
    assert done.returncode == 0, done.stderr
    plan_digest, string_hash = done.stdout.split()
    return plan_digest, string_hash


# --- the rules, at several sizes

@pytest.mark.parametrize("seed", range(20))
def test_pilot_sizes(seed):
    plan = pilot_plan(seed, **PILOT)
    assert len(plan["encodings"]) == 1035
    assert len(plan["games"]) == 575
    check_plan(plan, **PILOT)


@pytest.mark.parametrize("seed", [0, 1])
def test_large_sizes(seed):
    plan = pilot_plan(seed, **LARGE)
    assert len(plan["encodings"]) == 6075
    assert len(plan["games"]) == 1125
    check_plan(plan, **LARGE)


@pytest.mark.parametrize("seed", [0, 1, 2])
@pytest.mark.parametrize("n_players, n_questions, n_versions, decodings_per_player", AWKWARD_SIZES)
def test_small_and_awkward_sizes(n_players, n_questions, n_versions, decodings_per_player, seed):
    arguments = sizes(n_players, n_questions, n_versions, decodings_per_player)
    check_plan(pilot_plan(seed, **arguments), **arguments)


def test_checker_catches_broken_plans():
    plan = pilot_plan(0, **PILOT)
    games = plan["games"]
    P = PILOT["n_players"]

    def assert_caught(broken_games):
        with pytest.raises(AssertionError):
            check_plan({"encodings": plan["encodings"], "games": broken_games}, **PILOT)

    version, question_id, encoder, decoder = games[0]
    # A game is missing.
    assert_caught(games[:-1])
    # A player decodes their own encoding.
    assert_caught([(version, question_id, encoder, encoder)] + games[1:])
    # A decoder gets the same cell twice.
    later = next(i for i in range(P, len(games)) if games[i][3] == decoder)
    repeated = list(games)
    repeated[later] = (version, question_id, games[later][2], decoder)
    assert_caught(repeated)
    # The same games, but two of them have changed blocks.
    other = next(i for i in range(P, 2 * P) if games[i][3] != decoder)
    moved = list(games)
    moved[0], moved[other] = moved[other], moved[0]
    assert_caught(moved)
    # An encoding is missing from the list of encodings.
    with pytest.raises(AssertionError):
        check_plan({"encodings": plan["encodings"][:-1], "games": games}, **PILOT)


# --- beyond the brief's rules: what stopping after whole blocks leaves behind

@pytest.mark.parametrize("seed", range(10))
def test_cells_are_spread_along_the_list(seed):
    """The soft goal: after every whole block, cells are within SPREAD_BOUND games."""
    plan = pilot_plan(seed, **PILOT)
    spread = worst_cell_spread(plan, PILOT["versions"], PILOT["question_ids"], PILOT["n_players"])
    assert spread <= SPREAD_BOUND


@pytest.mark.parametrize("arguments", [PILOT, sizes(5, 7, 2, 14), sizes(23, 45, 1, 45)])
def test_pairs_are_even_after_every_whole_block(arguments):
    P = arguments["n_players"]
    games = pilot_plan(4, **arguments)["games"]
    per_pair = Counter()
    for start in range(0, len(games), P):
        for _, _, encoder, decoder in games[start:start + P]:
            per_pair[(decoder, encoder)] += 1
        counts = [per_pair[(d, e)] for d in range(P) for e in range(P) if d != e]
        assert max(counts) - min(counts) <= 1


# --- determinism

def test_two_calls_agree():
    assert pilot_plan(7, **PILOT) == pilot_plan(7, **PILOT)
    assert pilot_plan(7, **LARGE) == pilot_plan(7, **LARGE)


@pytest.mark.parametrize("seed", [5, -5])
def test_plan_does_not_depend_on_string_hashing(seed):
    arguments = {"seed": seed, **PILOT}
    here = digest(pilot_plan(**arguments))
    digest_1, string_hash_1 = digest_in_new_process(arguments, "1")
    digest_2, string_hash_2 = digest_in_new_process(arguments, "2")
    assert string_hash_1 != string_hash_2      # the two processes do hash strings differently
    assert digest_1 == here
    assert digest_2 == here


def test_different_seeds_differ():
    plans = [pilot_plan(seed, **PILOT) for seed in range(20)]
    assert len({digest(plan) for plan in plans}) == 20
    # The encodings are the same list whatever the seed; the games are what changes.
    assert all(plan["encodings"] == plans[0]["encodings"] for plan in plans)
    assert len({digest(plan["games"]) for plan in plans}) == 20


def test_arguments_are_left_alone():
    versions, question_ids = list(LARGE["versions"]), list(QUESTION_IDS)
    pilot_plan(0, versions, question_ids, 6, 4)
    assert versions == LARGE["versions"]
    assert question_ids == QUESTION_IDS


# --- negative seeds: any whole number is a seed (pst/run.py lets them all
# --- through), and -n is not the same seed as n

@pytest.mark.parametrize("seed", [-1, -2, -19, -(2 ** 70), 2 ** 70])
def test_any_whole_number_is_a_seed(seed):
    plan = pilot_plan(seed, **PILOT)
    assert len(plan["games"]) == 575
    check_plan(plan, **PILOT)


@pytest.mark.parametrize("seed", [-1, -2])
@pytest.mark.parametrize("n_players, n_questions, n_versions, decodings_per_player", AWKWARD_SIZES)
def test_negative_seeds_at_awkward_sizes(n_players, n_questions, n_versions, decodings_per_player,
                                         seed):
    arguments = sizes(n_players, n_questions, n_versions, decodings_per_player)
    check_plan(pilot_plan(seed, **arguments), **arguments)


def test_negative_seed_at_the_large_size():
    check_plan(pilot_plan(-1, **LARGE), **LARGE)


def test_a_negative_seed_is_not_its_positive_twin():
    """random.Random(-n) gives the numbers of random.Random(n); the plans must still differ."""
    for n in range(1, 11):
        assert pilot_plan(-n, **PILOT)["games"] != pilot_plan(n, **PILOT)["games"]


def test_seeds_on_both_sides_of_zero_all_differ():
    plans = [pilot_plan(seed, **PILOT) for seed in range(-20, 21)]
    assert len({digest(plan["games"]) for plan in plans}) == 41


def test_two_calls_agree_for_a_negative_seed():
    assert pilot_plan(-7, **PILOT) == pilot_plan(-7, **PILOT)


@pytest.mark.parametrize("seed", range(-5, 0))
def test_negative_seeds_spread_cells_along_the_list(seed):
    plan = pilot_plan(seed, **PILOT)
    spread = worst_cell_spread(plan, PILOT["versions"], PILOT["question_ids"], PILOT["n_players"])
    assert spread <= SPREAD_BOUND


# --- speed

def test_fast_enough():
    start = time.perf_counter()
    pilot_plan(11, **PILOT)
    assert time.perf_counter() - start < 2
    start = time.perf_counter()
    pilot_plan(11, **LARGE)
    assert time.perf_counter() - start < 15


# --- arguments that cannot be planned

@pytest.mark.parametrize("changed, message", [
    ({"n_players": 1}, "n_players must be at least 2"),
    ({"n_players": 0}, "n_players must be at least 2"),
    ({"decodings_per_player": 0}, "decodings_per_player must be at least 1"),
    ({"decodings_per_player": -3}, "decodings_per_player must be at least 1"),
    ({"decodings_per_player": 46}, "not supported"),
    ({"versions": []}, "versions is empty"),
    ({"question_ids": []}, "question_ids is empty"),
    ({"versions": ["a", "b", "a"]}, "versions contains duplicates"),
    ({"question_ids": QUESTION_IDS + ["C4"]}, "question_ids contains duplicates"),
    ({"seed": "7"}, "seed must be a whole number"),
    ({"seed": 1.5}, "seed must be a whole number"),
    ({"seed": None}, "seed must be a whole number"),
])
def test_value_errors(changed, message):
    arguments = {"seed": 0, **PILOT, **changed}
    with pytest.raises(ValueError, match=message):
        pilot_plan(**arguments)


def test_as_many_decodings_as_cells_is_allowed():
    arguments = sizes(4, 3, 2, 6)
    check_plan(pilot_plan(0, **arguments), **arguments)
    with pytest.raises(ValueError, match="not supported"):
        pilot_plan(0, **{**arguments, "decodings_per_player": 7})


def test_runtime_error_when_every_attempt_fails(monkeypatch):
    attempts = []

    def always_fails(*args):
        attempts.append(args)
        raise sample._Failed("made to fail")

    monkeypatch.setattr(sample, "_draw_blocks", always_fails)
    with pytest.raises(RuntimeError, match="no valid plan found"):
        pilot_plan(0, **PILOT)
    assert len(attempts) == sample.MAX_ATTEMPTS
