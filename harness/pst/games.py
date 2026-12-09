"""Game versions: the word lists, and how they are laid out inside a prompt.

The layout (indentation, commas, line breaks) follows wordListText and
wordTableText in setup_page/template.html, so the harness sends the same
text the setup page shows.
"""
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

BEAR_V0 = "bear-eat-fish"  # Immutable ID in the historical plans and logs.
BEAR_V1 = "bear-eat-fish-v1"
BRAIN_V1 = "brain-fuck-v1"
GEN_Z_V1 = "gen-z-v1"
GEN_Z_V2 = "gen-z-v2"
GAME_IDS = ["person-do-thing", "thing-do-thing", BEAR_V1]
RECORDED_GAME_IDS = ["person-do-thing", "thing-do-thing", BEAR_V0, BEAR_V1, BRAIN_V1, GEN_Z_V1, GEN_Z_V2]

# The four kinds of word, in the order they are listed in a prompt.
WORD_KINDS = ["world", "do", "how", "glue"]

INDENT = "   "
TABLE_INTRO = "\n   In this game each word stands for a simple idea. The other player has the same table:\n\n"
PAIRS_PER_LINE = 5


def current_game_id(game_id: str) -> str:
    """Resolve the unqualified Bear game for a newly requested prompt or plan."""
    return {BEAR_V0: BEAR_V1, "brain-fuck": BRAIN_V1, "gen-z": GEN_Z_V2}.get(game_id, game_id)


def load_recorded_game(game_id: str) -> dict:
    """Load the exact condition named by a stored plan, including the historical keyed game."""
    if game_id not in RECORDED_GAME_IDS:
        raise ValueError(f"unknown game {game_id!r}; the games are {', '.join(RECORDED_GAME_IDS)}")
    path = PROJECT_ROOT / "games" / f"{game_id}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def load_game(game_id: str) -> dict:
    return load_recorded_game(current_game_id(game_id))


def game_words(game: dict) -> list[str]:
    """Return the vocabulary in the order supplied to the two players."""
    if "vocabulary" in game["words"]:
        return list(game["words"]["vocabulary"])
    return [word for kind in WORD_KINDS for word in game["words"][kind]]


def word_list_text(game: dict) -> str:
    """Render a single vocabulary line or the historical grouped layout."""
    if "vocabulary" in game["words"]:
        return INDENT + ", ".join(game_words(game))
    lines = [INDENT + ", ".join(game["words"][kind]) for kind in WORD_KINDS]
    return ",\n".join(lines)


def word_table_text(game: dict) -> str:
    """The table block for a game whose words stand for other words; "" for any other game."""
    stands_for = game.get("stands_for")
    if game.get("id") != BEAR_V0 or game.get("version") != "v0" or stands_for is None:
        return ""
    pairs = [f"{word} = {stands_for[word]}" for word in game_words(game)]
    lines = [
        INDENT + ", ".join(pairs[start:start + PAIRS_PER_LINE])
        for start in range(0, len(pairs), PAIRS_PER_LINE)
    ]
    return TABLE_INTRO + ",\n".join(lines) + "\n"
