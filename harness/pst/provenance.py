"""What a run needs on disk to be reconstructed later: which code, which files, which settings.

The runner calls these helpers to build and extend runs/NAME/manifest.json (see
docs/harness_spec_v0_1_addendum.md, section C). Nothing here commits, changes
the repository, or sends a key anywhere.

Every function that looks at the project takes `root`; None means PROJECT_ROOT.
Paths in results are relative to that root and use forward slashes.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import threading
from datetime import datetime, timezone
from pathlib import Path

import httpx

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Every file a run depends on, as patterns relative to the project folder.
DEPENDENCY_PATTERNS = (
    "games/*.json",
    "evals/*_prompt_v0.txt",
    "evals/prompt_parts_v0.json",
    "questions/proposed_v0.md",
    "questions/rubric_v0.jsonl",
    "configs/models_v0.json",
    "pyproject.toml",
    "pst/*.py",
)

# The run folders change during a run, so they never count as a change to the code.
RUNS_DIR = "runs"

GIT = "git"
GIT_TIMEOUT_S = 10

MODELS_URL = "https://openrouter.ai/api/v1/models"

MANIFEST_VERSION = 1
OUTCOMES = ("finished", "money_cap", "interrupted", "error")

_CHUNK = 1 << 20                 # bytes read at a time when hashing or searching a file
_WORD = b"authorization"         # searched in any letter case by find_leaks
_MAX_ERROR_CHARS = 300


def _root(root) -> Path:
    return PROJECT_ROOT if root is None else Path(root)


def _one_line(text) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= _MAX_ERROR_CHARS else text[:_MAX_ERROR_CHARS] + "..."


# ---------------------------------------------------------------- hashes

def sha256_file(path) -> str:
    """The sha256 of a file's bytes, as hex."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while chunk := handle.read(_CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_text(text: str) -> str:
    """The sha256 of a text's UTF-8 bytes, as hex."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------- the files a run depends on

def dependency_files(root=None) -> list[str]:
    """Every file a run depends on, as sorted paths relative to root (strings with forward slashes)."""
    root = _root(root)
    found = set()
    for pattern in DEPENDENCY_PATTERNS:
        for path in root.glob(pattern):
            if path.is_file():
                found.add(path.relative_to(root).as_posix())
    return sorted(found)


def file_hashes(root=None) -> dict[str, str]:
    """{relative path: sha256} for every dependency file, in sorted order."""
    root = _root(root)
    return {name: sha256_file(root / name) for name in dependency_files(root)}


def changed_files(stored_hashes, root=None) -> list[dict]:
    """The dependency files that differ from the stored hashes, sorted by path.

    Each entry is {"path", "was", "now"}. "now" is None for a file that has
    gone, and "was" is None for a file the stored hashes do not know.
    """
    now = file_hashes(root)
    changes = []
    for name in sorted(set(stored_hashes) | set(now)):
        was, current = stored_hashes.get(name), now.get(name)
        if was != current:
            changes.append({"path": name, "was": was, "now": current})
    return changes


# ---------------------------------------------------------------- git

# Variables that are not handed on to git, so that it answers for the folder it is run in
# and reads the arguments as written here. The first lines are what git itself clears
# before it works in another repository (`git rev-parse --local-env-vars`): inside a hook,
# or under `git --git-dir=...`, GIT_DIR and GIT_INDEX_FILE are set and would win over the
# folder. GIT_CONFIG_COUNT goes because its GIT_CONFIG_KEY_<n> are left out for their name,
# and git refuses to run with one but not the other. The last line is the switches that
# change how path arguments are read.
_GIT_VARIABLES_LEFT_OUT = frozenset({
    "GIT_DIR", "GIT_WORK_TREE", "GIT_IMPLICIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_PREFIX",
    "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_GRAFT_FILE", "GIT_SHALLOW_FILE",
    "GIT_NO_REPLACE_OBJECTS", "GIT_REPLACE_REF_BASE", "GIT_CONFIG", "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT",
    "GIT_LITERAL_PATHSPECS", "GIT_GLOB_PATHSPECS", "GIT_NOGLOB_PATHSPECS", "GIT_ICASE_PATHSPECS",
})

# Path arguments that limit a git command to root, without the run folders.
_OUTSIDE_RUNS = (".", f":(exclude){RUNS_DIR}/")

# `git diff` giving the same output whatever the user's git settings are: no rewriting of
# the index, names from the top of the repository, no outside diff program, no colour.
_DIFF = (
    "-c", "diff.autoRefreshIndex=false", "-c", "diff.relative=false",
    "diff", "--no-ext-diff", "--no-textconv", "--no-color",
)

# How many changed files one `git diff` is asked for by name. A command line has room for
# far more names of ordinary length; this many fit even when each is as long as a path can be.
_NAMES_PER_COMMAND = 100


def _git_env() -> dict:
    """The environment git runs in: ours, with English messages, without anything named
    like a key and without _GIT_VARIABLES_LEFT_OUT.

    GIT_OPTIONAL_LOCKS=0 keeps `git status` from rewriting the index, so these
    helpers only ever read the repository.
    """
    env = {
        name: os.environ[name] for name in os.environ
        if "KEY" not in name.upper() and name not in _GIT_VARIABLES_LEFT_OUT
    }
    env.update(LC_ALL="C", GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")
    return env


def _text(data: bytes) -> str:
    """What git wrote, as text; a byte that is not UTF-8 becomes the replacement character."""
    return data.decode("utf-8", "replace")


def _git(args, root) -> tuple[int | None, bytes, str]:
    """Run one git command in root and return (exit code, stdout as bytes, stderr as text). Never raises.

    The exit code is None when git gave no answer at all (not installed, the
    folder is missing, or the 10 seconds ran out); stderr then says which.
    """
    try:
        done = subprocess.run(
            [GIT, *args], cwd=root, env=_git_env(), stdin=subprocess.DEVNULL,
            capture_output=True, timeout=GIT_TIMEOUT_S,
        )
    except subprocess.TimeoutExpired:
        return None, b"", f"git did not answer within {GIT_TIMEOUT_S} seconds"
    except OSError as error:
        if shutil.which(GIT) is None:
            return None, b"", "the git command was not found"
        return None, b"", f"git could not be run: {error.strerror or type(error).__name__}"
    return done.returncode, done.stdout, _text(done.stderr)


def _git_complaint(stderr: str) -> str:
    """The first line of what git wrote to stderr, without its "fatal: "."""
    lines = stderr.strip().splitlines()
    return _one_line(lines[0].removeprefix("fatal: ")) if lines else "git failed without a message"


def _entries(out: bytes) -> list[bytes]:
    """The entries of a git listing made with -z, as the bytes git wrote (a file name need not be UTF-8)."""
    return [entry for entry in out.split(b"\0") if entry]


def _ignored_but_tracked(root: Path, with_last_commit: bool) -> set[bytes] | None:
    """The files outside runs/ that an ignore rule matches although git tracks them.

    Git leaves an ignored file out of a status or a diff only while it is
    untracked. One that was committed (a .env added by mistake, say) shows as
    changed, and after `git rm --cached` as deleted with every line it had. So
    this lists the ignored files of the index and, with --with-tree, those of
    the last commit that have left the index. The names are bytes, relative to
    the top of the repository. None when git cannot list them.
    """
    tree = ["--with-tree=HEAD"] if with_last_commit else []
    code, out, _ = _git(
        ["ls-files", "--cached", "--ignored", "--exclude-standard", *tree, "--full-name", "-z", "--", *_OUTSIDE_RUNS],
        root,
    )
    return set(_entries(out)) if code == 0 else None


def git_info(root=None) -> dict:
    """The state of the code in git. Never raises.

    {"is_repo", "commit", "branch", "dirty", "untracked", "error"}:
    - not a repository, or no git command: is_repo False and an error text;
    - a repository without a commit: commit None and the error "no commit yet";
    - "branch" is None when HEAD is not on a branch;
    - "dirty" is True when anything outside runs/ is changed or untracked, and
      None when it could not be found out;
    - "untracked" lists the untracked files outside runs/, relative to root.
    Ignored files count nowhere, tracked or not.
    """
    root = _root(root)
    info = {"is_repo": False, "commit": None, "branch": None, "dirty": None, "untracked": [], "error": None}

    code, out, err = _git(["rev-parse", "--is-inside-work-tree"], root)
    if code is None:
        info["error"] = err
        return info
    if code != 0 or _text(out).strip() != "true":
        plain = code == 0 or "not a git repository" in err
        info["error"] = "not a git repository" if plain else _git_complaint(err)
        return info
    info["is_repo"] = True
    errors = []

    code, out, err = _git(["rev-parse", "--verify", "--quiet", "HEAD^{commit}"], root)
    if code == 0 and out.strip():
        info["commit"] = _text(out).strip()
    else:
        errors.append(err if code is None else "no commit yet")

    code, out, _ = _git(["symbolic-ref", "--quiet", "--short", "HEAD"], root)
    if code == 0 and out.strip():
        info["branch"] = _text(out).strip()

    # The ignored files are taken out of the status here, not by naming each one to git:
    # a command line cannot hold thousands of names.
    ignored = _ignored_but_tracked(root, with_last_commit=info["commit"] is not None)
    code, out, err = _git(
        ["status", "--porcelain", "-z", "--no-renames", "--untracked-files=all", "--", *_OUTSIDE_RUNS], root,
    )
    if code != 0:
        errors.append(err if code is None else _git_complaint(err))
    elif ignored is None:
        errors.append("git could not list the ignored files")
    else:
        # Each entry is two letters for what changed, a space, and the name from the top of the repository.
        info["dirty"] = any(entry[3:] not in ignored for entry in _entries(out))

    code, out, err = _git(["ls-files", "--others", "--exclude-standard", "-z", "--", *_OUTSIDE_RUNS], root)
    if code == 0:
        info["untracked"] = sorted(_text(name) for name in _entries(out))
    else:
        errors.append(err if code is None else _git_complaint(err))

    info["error"] = "; ".join(dict.fromkeys(errors)) or None
    return info


def _below(name: bytes, folders: set[bytes]) -> bool:
    """True when the name lies inside one of the folders, at any depth."""
    cut = name.rfind(b"/")
    while cut > 0:
        if name[:cut] in folders:
            return True
        cut = name.rfind(b"/", 0, cut)
    return False


def git_diff(root=None) -> str:
    """`git diff HEAD` for everything outside runs/, as text. Never raises.

    Empty when there is no repository, no commit, or nothing changed in a
    tracked file. Untracked files are not in it (git_info lists them), and
    ignored files never are, tracked or not. A binary file shows only as
    "Binary files differ".

    Git is first asked which files changed, and then for the patch of those
    that are not ignored, each by name, _NAMES_PER_COMMAND at a time. (With
    more changed files than that, a file renamed from one group into another
    shows as one file deleted and one added.)
    """
    root = _root(root)
    code, out, _ = _git([*_DIFF, "--name-only", "--no-renames", "-z", "HEAD", "--", *_OUTSIDE_RUNS], root)
    changed = _entries(out) if code == 0 else []
    if not changed:
        return ""
    ignored = _ignored_but_tracked(root, with_last_commit=True)
    if ignored is None:
        return ""
    wanted = [name for name in changed if name not in ignored]
    hidden = [name for name in changed if name in ignored]

    patches = []
    for start in range(0, len(wanted), _NAMES_PER_COMMAND):
        group = wanted[start:start + _NAMES_PER_COMMAND]
        # Where a file and a folder have changed places, the name also stands for everything
        # below it, so each ignored file below one of these names is excluded by its own name.
        folders = set(group)
        below = [name for name in hidden if _below(name, folders)]
        specs = [b":(top,literal)" + name for name in group] + [b":(top,exclude,literal)" + name for name in below]
        code, out, _ = _git([*_DIFF, "--src-prefix=a/", "--dst-prefix=b/", "HEAD", "--", *specs], root)
        if code != 0:
            return ""
        patches.append(_text(out))
    return "".join(patches)


def _version(info: dict) -> str:
    """The harness version for a git_info() result.

    When there is a commit but git could not say whether the tree is clean,
    the version is marked dirty: a bare commit hash promises exactly that code.
    """
    if not info["is_repo"] or not info["commit"]:
        return "no-git"
    return info["commit"] if info["dirty"] is False else info["commit"] + "+dirty"


def harness_version(root=None) -> str:
    """The full commit hash, with "+dirty" when the tree is dirty; "no-git" without a repository or a commit."""
    return _version(git_info(root))


def _code(root) -> dict:
    """git_info() plus "harness_version", as stored in the manifest and in each invocation."""
    info = git_info(root)
    info["harness_version"] = _version(info)
    return info


# ---------------------------------------------------------------- the interpreter and the clock

def environment() -> dict:
    """The Python and httpx versions and the platform of the running interpreter."""
    return {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "httpx": httpx.__version__,
    }


def utc_now() -> str:
    """The time now in UTC, to the second, like 2026-11-16T09:30:00Z."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- OpenRouter's public model list

def fetch_models_snapshot(model_ids, transport=None, timeout_s=30) -> dict:
    """OpenRouter's public entry for each model id, from one GET sent without a key. Never raises.

    {"source", "fetched", "ok", "error", "models": {id: entry}, "missing": [ids
    not in the list]}. When the fetch fails, ok is False, error says why, and
    models and missing are empty. `transport` is an httpx transport; tests pass
    httpx.MockTransport.
    """
    wanted = list(dict.fromkeys(model_ids))
    snapshot = {"source": MODELS_URL, "fetched": utc_now(), "ok": False, "error": None, "models": {}, "missing": []}
    try:
        # No Authorization header and nothing that names a user or a project:
        # only what httpx sends by itself, plus Accept.
        with httpx.Client(transport=transport, timeout=timeout_s) as http:
            response = http.get(MODELS_URL, headers={"Accept": "application/json"})
    except Exception as error:  # whatever went wrong, the run carries on without the snapshot
        snapshot["error"] = _one_line(f"{type(error).__name__}: {error}")
        return snapshot
    if response.status_code != 200:
        snapshot["error"] = f"HTTP {response.status_code}"
        return snapshot
    try:
        data = response.json()
    except ValueError:
        snapshot["error"] = "the reply was not JSON"
        return snapshot
    except Exception as error:  # RecursionError, for JSON nested too deeply to read
        snapshot["error"] = f"the reply could not be read as JSON ({type(error).__name__})"
        return snapshot
    try:
        listed = {}
        for entry in data["data"]:
            listed.setdefault(entry["id"], entry)
        models = {model_id: listed[model_id] for model_id in wanted if model_id in listed}
        _json_text(models)      # the caller saves the snapshot next, so what is kept must be writable
    except (KeyError, TypeError):
        snapshot["error"] = "the reply was JSON, but not a list of models under \"data\""
        return snapshot
    except Exception as error:
        snapshot["error"] = f"the listed models could not be kept ({type(error).__name__})"
        return snapshot
    snapshot["ok"] = True
    snapshot["models"] = models
    snapshot["missing"] = [model_id for model_id in wanted if model_id not in listed]
    return snapshot


# ---------------------------------------------------------------- writing files

_LONE_SURROGATE = re.compile("[\ud800-\udfff]")


def _json_text(obj) -> str:
    """obj as the JSON text write_json_atomic writes: indented, keys sorted, a final newline.

    Characters outside ASCII are written as they are. Half of a surrogate pair
    has no UTF-8 form, though, and a string can hold one: sys.argv does for a
    byte that is not UTF-8, and json.loads returns one for a reply cut off
    after "\\ud83d". Each is written as its \\uXXXX escape, as json.dumps does
    by default, and reads back as the same string.
    """
    text = json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return _LONE_SURROGATE.sub(lambda found: f"\\u{ord(found.group()):04x}", text)


def write_json_atomic(path, obj) -> None:
    """Write obj as JSON so that a crash leaves either the old file or the new one, never half of one.

    The text goes to a temporary file in the same folder, is flushed and
    synced to disk, and then replaces `path`. Indented, keys sorted, with a
    final newline. The folder must exist.
    """
    path = Path(path)
    text = _json_text(obj)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    try:
        with open(temporary, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise


# ---------------------------------------------------------------- the manifest

def _path_in_root(path, root: Path) -> str:
    """The path relative to root with forward slashes when it lies inside root, else as given."""
    try:
        return Path(path).resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(path)


def new_manifest(run, seed, config, config_path, root=None) -> dict:
    """The manifest of a new run, as `plan` writes it: settings, code, file hashes, environment."""
    root = _root(root)
    return {
        "manifest_version": MANIFEST_VERSION,
        "run": run,
        "created": utc_now(),
        "seed": seed,
        "config": copy.deepcopy(config),
        "config_file": {"path": _path_in_root(config_path, root), "sha256": sha256_file(config_path)},
        "code": _code(root),
        "files": file_hashes(root),
        "environment": environment(),
        "invocations": [],
        "code_diffs": [],
    }


def begin_invocation(manifest, argv, command, max_usd, workers, dry_run, root=None) -> tuple[dict, str | None]:
    """Add an entry for a command that is starting to manifest["invocations"].

    Returns (entry, diff). When tracked code differs from the commit, `diff` is
    the text of `git diff HEAD`; entry["code_diff"] and manifest["code_diffs"]
    then name the file "code_diff_<n>.patch", which the caller writes into the
    run folder. Otherwise `diff` and entry["code_diff"] are None. The caller
    saves the manifest, and calls end_invocation when the command is over.
    """
    root = _root(root)
    invocations = manifest.setdefault("invocations", [])
    number = len(invocations) + 1
    code = _code(root)
    entry = {
        "n": number,
        "started": utc_now(),
        "argv": [str(word) for word in argv],
        "command": command,
        "max_usd": max_usd,
        "workers": workers,
        "dry_run": dry_run,
        "code": code,
        "code_diff": None,
        "files_changed_since_plan": changed_files(manifest["files"], root),
        "ended": None,
        "outcome": None,
        "counts": None,
        "usd": None,
    }
    # The diff is asked for whenever the version is marked dirty, which includes a tree
    # git could not say is clean.
    diff = git_diff(root) if code["harness_version"].endswith("+dirty") else ""
    if diff:
        entry["code_diff"] = f"code_diff_{number}.patch"
        manifest.setdefault("code_diffs", []).append(entry["code_diff"])
    invocations.append(entry)
    return entry, (diff or None)


def end_invocation(entry, outcome, counts, usd) -> None:
    """Record how a command ended: one of OUTCOMES, with its counts and dollars."""
    if outcome not in OUTCOMES:
        raise ValueError(f"outcome must be one of {', '.join(OUTCOMES)}, not {outcome!r}")
    entry["ended"] = utc_now()
    entry["outcome"] = outcome
    entry["counts"] = counts
    entry["usd"] = usd


# ---------------------------------------------------------------- looking for a leaked key

def _leaks_in_file(path: Path, key: bytes) -> list[str]:
    """Which of "authorization" and "key" the file holds.

    Read a chunk at a time; the end of each chunk is kept and put in front of
    the next, so a match that lies across two chunks is still seen.
    """
    overlap = max(len(key), len(_WORD)) - 1
    found = set()
    kept = b""
    with open(path, "rb") as handle:
        while chunk := handle.read(_CHUNK):
            window = kept + chunk
            if key and key in window:
                found.add("key")
            if _WORD in window.lower():
                found.add("authorization")
            kept = window[-overlap:]
    return sorted(found)


def find_leaks(run_dir, key) -> list[dict]:
    """Every file under run_dir that holds the key, or the word Authorization in any letter case.

    Returns a sorted list of {"path", "what"}, the path relative to run_dir and
    "what" either "key" or "authorization"; a file with both is listed twice.
    `key` may be None or empty, and then only the word is searched. The key is
    only ever compared: it is not returned, printed, logged or put in an error.
    A run_dir that is not a folder raises NotADirectoryError, so that a
    mistyped name is never reported as free of leaks.
    """
    run_dir = Path(run_dir)
    if not run_dir.is_dir():
        raise NotADirectoryError(f"not a folder: {run_dir}")
    key_bytes = key.strip().encode("utf-8") if isinstance(key, str) else b""
    leaks = []
    for path in sorted(run_dir.rglob("*")):
        if not path.is_file():
            continue
        name = path.relative_to(run_dir).as_posix()
        leaks.extend({"path": name, "what": what} for what in _leaks_in_file(path, key_bytes))
    return sorted(leaks, key=lambda leak: (leak["path"], leak["what"]))
