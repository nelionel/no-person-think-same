"""Private copies of the game cleaner (working tree and committed HEAD) and the vocabularies.

The checkout is never imported from: pst/clean.py and pst/games.py are copied (working tree) or
extracted with `git show HEAD:...` into WORK/pstcopy_{working,head}/pst/ and imported from there with
bytecode writing disabled.
"""
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True

GAME_FILES = {
    "person-do-thing": "person-do-thing.json",
    "thing-do-thing": "thing-do-thing.json",
    "bear-eat-fish": "bear-eat-fish.json",
    "bear-eat-fish-v1": "bear-eat-fish-v1.json",
    "brain-fuck-v1": "brain-fuck-v1.json",
    "gen-z-v1": "gen-z-v1.json",
    "gen-z-v2": "gen-z-v2.json",
}
VOCAB = {}
GAMES = {}


def _words(game):
    if "vocabulary" in game["words"]:
        return list(game["words"]["vocabulary"])
    return [w for k in ["world", "do", "how", "glue"] for w in game["words"][k]]


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def load_cleaners(repo, work):
    repo = Path(os.path.expanduser(str(repo))).resolve()
    work = Path(work).resolve()
    for vid, fn in GAME_FILES.items():
        g = json.loads((repo / "games" / fn).read_text(encoding="utf-8"))
        GAMES[vid] = g
        VOCAB[vid] = set(_words(g))
    out = {}
    for label in ("working", "head"):
        pkg = work / f"pstcopy_{label}" / "pst"
        pkg.mkdir(parents=True, exist_ok=True)
        (pkg / "__init__.py").write_text("", encoding="utf-8")
        for fn in ("clean.py", "games.py"):
            if label == "working":
                text = (repo / "pst" / fn).read_text(encoding="utf-8")
            else:
                text = subprocess.check_output(["git", "-C", str(repo), "show", f"HEAD:pst/{fn}"],
                                               env=dict(os.environ, GIT_OPTIONAL_LOCKS="0")).decode("utf-8")
            (pkg / fn).write_text(text, encoding="utf-8")
        # Import as a private package name so the two copies do not collide.
        sys.path.insert(0, str(pkg.parent))
        for m in [k for k in list(sys.modules) if k == "pst" or k.startswith("pst.")]:
            del sys.modules[m]
        games_mod = _load_module("pst.games", pkg / "games.py")
        clean_mod = _load_module(f"pst.clean", pkg / "clean.py")
        sys.modules[f"clean_{label}"] = clean_mod
        sys.path.pop(0)
        out[label + "_module"] = clean_mod
    wmod, hmod = out["working_module"], out["head_module"]

    def working(text, vocab):
        g = GAMES[vocab]
        if hasattr(wmod, "clean_for_game"):
            return wmod.clean_for_game(text, g)
        return wmod.clean(text, VOCAB[vocab])

    def head(text, vocab):
        return hmod.clean(text, VOCAB[vocab])

    out["working"] = working
    out["head"] = head
    return out
