"""Tests for pst/provenance.py. Nothing touches the network, and every file and repository is temporary.

The git tests make their own repository under pytest's temporary folder, with a
name and email set in that repository only; they are skipped when the git
command is not installed. The key used here is made up, and is put together at
run time so that no key-shaped text sits in the file.
"""
import errno
import hashlib
import json
import logging
import os
import platform
import re
import shutil
import socket
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pytest

from pst import provenance
from pst.provenance import (
    begin_invocation, changed_files, dependency_files, end_invocation, environment,
    fetch_models_snapshot, file_hashes, find_leaks, git_diff, git_info, harness_version,
    new_manifest, sha256_file, sha256_text, utc_now, write_json_atomic,
)

FAKE_KEY = "sk-or-v1-" + "FAKE" * 3          # obviously not a key
UTC_SHAPE = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ")
COMMIT_SHAPE = re.compile(r"[0-9a-f]{40}")
MODELS_URL = "https://openrouter.ai/api/v1/models"

ABC_SHA256 = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"

# The variables with which git is pointed at a repository other than the one it is run in.
GIT_LOCATION_VARIABLES = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")


def seal_git(monkeypatch, top: Path) -> None:
    """Let the git commands of a test see nothing but what the test puts under `top`.

    Every GIT_ variable goes first. Inside a git hook, or under `git --git-dir=...`,
    GIT_DIR and GIT_INDEX_FILE name the repository being worked on, and a
    `git init` or `git add` here would write into it. (A name with KEY in it is
    left alone; the only such variables git knows do nothing by themselves.)
    Then git gets no user or system settings, and looks no higher than `top`
    for a repository.
    """
    for name in [name for name in os.environ if name.startswith("GIT_") and "KEY" not in name]:
        monkeypatch.delenv(name)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(top))


@pytest.fixture(autouse=True)
def sealed_off(monkeypatch, tmp_path):
    """No test reaches the network, and git sees neither the user's settings nor any repository but the test's own."""
    def no_network(*args, **kwargs):
        raise AssertionError("a test tried to use the network")

    monkeypatch.setattr(socket.socket, "connect", no_network)
    monkeypatch.setattr(socket, "getaddrinfo", no_network)
    seal_git(monkeypatch, tmp_path.parent)        # git looks no higher than tmp_path


# ---------------------------------------------------------------- helpers

def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def need_git():
    if shutil.which("git") is None:
        pytest.skip("the git command is not installed")


def git(repo, *args) -> str:
    """Run git in a temporary repository and return what it printed."""
    done = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True)
    assert done.returncode == 0, f"git {' '.join(args)} failed: {done.stderr}"
    return done.stdout.strip()


def commit_all(repo, message="a commit") -> str:
    """Commit everything that is not ignored, and return the commit hash."""
    git(repo, "add", "--all")
    git(repo, "commit", "--quiet", "--message", message)
    return git(repo, "rev-parse", "HEAD")


def make_repo(root: Path) -> Path:
    """A new repository at root on the branch main, without a commit. Name and email are set in it alone."""
    need_git()
    root.mkdir(parents=True)
    git(root, "init", "--quiet")
    git(root, "symbolic-ref", "HEAD", "refs/heads/main")
    git(root, "config", "--local", "user.name", "Test Person")
    git(root, "config", "--local", "user.email", "test@example.invalid")
    git(root, "config", "--local", "commit.gpgsign", "false")
    return root


@pytest.fixture
def repo(tmp_path):
    """A temporary repository on the branch main, without a commit."""
    return make_repo(tmp_path / "project")


@pytest.fixture
def committed(repo):
    """The repository with one commit: a code file, a run folder, and an ignored secret.txt. Returns (root, commit)."""
    write(repo / "pst" / "code.py", "x = 1\n")
    write(repo / "runs" / "pilot" / "rows.jsonl", '{"row": 1}\n')
    write(repo / ".gitignore", "secret.txt\n")
    write(repo / "secret.txt", "DO-NOT-SHOW-THIS\n")
    return repo, commit_all(repo)


def clean_at(commit: str) -> dict:
    """What git_info says of a repository on main with that commit and nothing changed."""
    return {"is_repo": True, "commit": commit, "branch": "main", "dirty": False, "untracked": [], "error": None}


def watch_git(monkeypatch, limit=None) -> list:
    """Record every command provenance runs, as a list of words. Returns the list, which grows.

    With `limit`, a command whose words take more bytes than that fails the way
    a real one does when the command line is full.
    """
    real_run = subprocess.run
    commands = []

    def run(command, **options):
        words = [os.fsdecode(word) for word in command]
        commands.append(words)
        if limit is not None and sum(len(os.fsencode(word)) + 1 for word in words) > limit:
            raise OSError(errno.E2BIG, "Argument list too long")
        return real_run(command, **options)

    monkeypatch.setattr(provenance.subprocess, "run", run)
    return commands


def small_tree(root: Path) -> list[str]:
    """A little project folder with every kind of dependency file, and files that must not count. Returns the dependencies."""
    wanted = [
        "configs/models_v0.json",
        "evals/decoder_prompt_v0.txt",
        "evals/encoder_prompt_v0.txt",
        "evals/prompt_parts_v0.json",
        "games/bear.json",
        "games/person.json",
        "pst/__init__.py",
        "pst/run.py",
        "pyproject.toml",
        "questions/proposed_v0.md",
        "questions/rubric_v0.jsonl",
    ]
    others = [
        "configs/pilot_v0.json",
        "evals/encoder_prompt_v1.txt",
        "evals/format_v0.md",
        "games/versions_v0.md",
        "games/old/bear.json",
        "pst/notes.txt",
        "pst/__pycache__/run.cpython-311.pyc",
        "pst/deeper/more.py",
        "questions/other.md",
        "runs/pilot/manifest.json",
        "tests/test_run.py",
        "README.md",
    ]
    for name in wanted + others:
        write(root / name, f"content of {name}\n")
    (root / "games" / "folder.json").mkdir()      # a folder with a matching name is not a file
    return wanted


# ---------------------------------------------------------------- hashes

def test_sha256_text_of_known_content():
    assert sha256_text("abc") == ABC_SHA256
    assert sha256_text("") == EMPTY_SHA256
    assert sha256_text("héllo") == hashlib.sha256("héllo".encode("utf-8")).hexdigest()
    assert sha256_text("héllo") != hashlib.sha256("héllo".encode("latin-1")).hexdigest()


def test_sha256_file_of_known_content(tmp_path):
    assert sha256_file(write(tmp_path / "abc.txt", "abc")) == ABC_SHA256
    assert sha256_file(write(tmp_path / "empty.txt", "")) == EMPTY_SHA256
    assert sha256_file(str(tmp_path / "abc.txt")) == ABC_SHA256       # a string path works too


def test_sha256_file_reads_bytes_in_chunks(tmp_path, monkeypatch):
    monkeypatch.setattr(provenance, "_CHUNK", 7)
    data = bytes(range(256)) * 5 + b"\r\n\xff"
    path = tmp_path / "data.bin"
    path.write_bytes(data)
    assert sha256_file(path) == hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------- the files a run depends on

def test_dependency_files_lists_exactly_the_dependencies_sorted(tmp_path):
    wanted = small_tree(tmp_path)
    assert dependency_files(tmp_path) == sorted(wanted)
    assert dependency_files(str(tmp_path)) == sorted(wanted)


def test_dependency_files_of_an_empty_folder_is_empty(tmp_path):
    assert dependency_files(tmp_path) == []
    assert file_hashes(tmp_path) == {}


def test_without_a_root_the_project_folder_is_used(tmp_path, monkeypatch):
    assert provenance.PROJECT_ROOT == Path(__file__).resolve().parent.parent
    wanted = small_tree(tmp_path)
    monkeypatch.setattr(provenance, "PROJECT_ROOT", tmp_path)      # a temporary folder stands in for the project
    assert dependency_files() == sorted(wanted)
    assert file_hashes() == file_hashes(tmp_path)
    assert changed_files(file_hashes()) == []


def test_file_hashes_gives_each_file_its_sha256_in_sorted_order(tmp_path):
    wanted = small_tree(tmp_path)
    hashes = file_hashes(tmp_path)
    assert list(hashes) == sorted(wanted)
    assert hashes["pyproject.toml"] == sha256_text("content of pyproject.toml\n")
    assert all(hashes[name] == sha256_file(tmp_path / name) for name in wanted)


def test_changed_files_is_empty_when_nothing_changed(tmp_path):
    small_tree(tmp_path)
    assert changed_files(file_hashes(tmp_path), tmp_path) == []


def test_changed_files_reports_changed_missing_and_new_files(tmp_path):
    small_tree(tmp_path)
    stored = file_hashes(tmp_path)

    write(tmp_path / "pst" / "run.py", "edited\n")              # changed
    (tmp_path / "games" / "bear.json").unlink()                 # missing
    write(tmp_path / "pst" / "added.py", "new\n")               # new
    write(tmp_path / "docs" / "notes.md", "not a dependency\n")  # does not count

    assert changed_files(stored, tmp_path) == [
        {"path": "games/bear.json", "was": stored["games/bear.json"], "now": None},
        {"path": "pst/added.py", "was": None, "now": sha256_text("new\n")},
        {"path": "pst/run.py", "was": stored["pst/run.py"], "now": sha256_text("edited\n")},
    ]


# ---------------------------------------------------------------- git

NO_REPO = {"is_repo": False, "commit": None, "branch": None, "dirty": None, "untracked": []}


def without_error(info: dict) -> dict:
    return {name: value for name, value in info.items() if name != "error"}


def test_the_tests_own_git_commands_stay_in_the_temporary_folder(tmp_path, monkeypatch):
    need_git()
    decoy = tmp_path / "decoy"
    (decoy / "work").mkdir(parents=True)
    # As inside a git hook: when the tests start, git's own variables name another repository.
    monkeypatch.setenv("GIT_DIR", str(decoy / "repo.git"))
    monkeypatch.setenv("GIT_WORK_TREE", str(decoy / "work"))
    monkeypatch.setenv("GIT_INDEX_FILE", str(decoy / "index"))
    seal_git(monkeypatch, tmp_path.parent)
    assert not any(name in os.environ for name in GIT_LOCATION_VARIABLES)

    root = make_repo(tmp_path / "a project")
    write(root / "file.txt", "x\n")
    commit_all(root)
    assert (root / ".git" / "index").is_file()
    assert git(root, "config", "--local", "user.name") == "Test Person"
    assert git(root, "ls-files") == "file.txt"
    assert [item.name for item in decoy.iterdir()] == ["work"]      # no repository and no index were made there
    assert list((decoy / "work").iterdir()) == []


def test_git_info_outside_a_repository(tmp_path):
    need_git()
    write(tmp_path / "file.txt", "x\n")
    info = git_info(tmp_path)
    assert without_error(info) == NO_REPO
    assert info["error"] == "not a git repository"
    assert harness_version(tmp_path) == "no-git"
    assert git_diff(tmp_path) == ""


def test_git_info_when_git_is_not_installed(tmp_path, monkeypatch):
    monkeypatch.setattr(provenance, "GIT", "no-such-git-command-anywhere")
    info = git_info(tmp_path)
    assert without_error(info) == NO_REPO
    assert "not found" in info["error"]
    assert harness_version(tmp_path) == "no-git"
    assert git_diff(tmp_path) == ""


def test_git_info_when_git_does_not_answer_in_time(tmp_path, monkeypatch):
    seen = []

    def too_slow(command, **options):
        seen.append(options.get("timeout"))
        raise subprocess.TimeoutExpired(command, options.get("timeout"))

    monkeypatch.setattr(provenance.subprocess, "run", too_slow)
    info = git_info(tmp_path)
    assert without_error(info) == NO_REPO
    assert "10 seconds" in info["error"]
    assert seen == [10]
    assert harness_version(tmp_path) == "no-git"
    assert git_diff(tmp_path) == ""


def test_git_info_for_a_folder_that_does_not_exist(tmp_path):
    info = git_info(tmp_path / "nowhere")
    assert without_error(info) == NO_REPO
    assert info["error"]
    assert harness_version(tmp_path / "nowhere") == "no-git"
    assert git_diff(tmp_path / "nowhere") == ""


def test_git_is_not_handed_variables_named_like_a_key(monkeypatch):
    monkeypatch.setenv("PST_MADE_UP_TEST_KEY", FAKE_KEY)
    monkeypatch.setenv("PST_MADE_UP_PLAIN_SETTING", "kept")
    env = provenance._git_env()
    assert "PST_MADE_UP_TEST_KEY" not in env
    assert FAKE_KEY not in env.values()
    assert env["PST_MADE_UP_PLAIN_SETTING"] == "kept"
    assert env["GIT_OPTIONAL_LOCKS"] == "0"
    assert env["GIT_CONFIG_GLOBAL"] == os.devnull          # where the settings are read from is the user's to say


@pytest.mark.parametrize("variable", GIT_LOCATION_VARIABLES)
def test_git_answers_for_the_folder_it_is_given_not_the_one_in_the_environment(committed, tmp_path, monkeypatch, variable):
    repo, commit = committed
    write(repo / "pst" / "code.py", "x = 1\ny = 2\n")
    other = make_repo(tmp_path / "another repository")
    write(other / "other.txt", "o\n")
    other_commit = commit_all(other)
    plain = tmp_path / "a plain folder"
    write(plain / "a.txt", "a\n")
    expected = git_info(repo), git_diff(repo)
    assert expected[0]["commit"] == commit != other_commit and "+y = 2" in expected[1]

    # Git sets these for the commands it starts itself, such as hooks, and they win over the folder.
    elsewhere = {"GIT_DIR": other / ".git", "GIT_WORK_TREE": other, "GIT_INDEX_FILE": other / ".git" / "index"}
    with monkeypatch.context() as patch:
        patch.setenv(variable, str(elsewhere[variable]))
        assert not any(name in provenance._git_env() for name in GIT_LOCATION_VARIABLES)
        assert (git_info(repo), git_diff(repo)) == expected
        assert harness_version(repo) == commit + "+dirty"
        info = git_info(plain)
        assert without_error(info) == NO_REPO and info["error"] == "not a git repository"
        assert harness_version(plain) == "no-git"
        assert git_diff(plain) == ""


def test_git_reads_its_path_arguments_as_written_whatever_the_environment_says(committed, monkeypatch):
    repo, commit = committed
    write(repo / "runs" / "pilot" / "rows.jsonl", '{"row": 1}\n{"row": 2}\n')
    with monkeypatch.context() as patch:
        patch.setenv("GIT_LITERAL_PATHSPECS", "1")       # with this, ":(exclude)runs/" would be a file name
        assert git_info(repo) == clean_at(commit)
        write(repo / "pst" / "code.py", "x = 1\ny = 2\n")
        assert git_info(repo)["dirty"] is True
        diff = git_diff(repo)
        assert "+y = 2" in diff and "runs/" not in diff


def test_git_still_runs_when_settings_are_handed_over_in_the_environment(committed, monkeypatch):
    repo, commit = committed
    # The KEY_0 variable is left out of git's environment for its name, and git
    # refuses to run with a count of settings but without their names.
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "color.ui")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "always")
    assert git_info(repo) == clean_at(commit)
    assert harness_version(repo) == commit


def test_git_info_in_a_fresh_repository_without_a_commit(repo):
    info = git_info(repo)
    assert info == {
        "is_repo": True, "commit": None, "branch": "main", "dirty": False, "untracked": [],
        "error": "no commit yet",
    }
    assert harness_version(repo) == "no-git"
    assert git_diff(repo) == ""

    write(repo / "pst" / "code.py", "x = 1\n")
    info = git_info(repo)
    assert info["commit"] is None and info["error"] == "no commit yet"
    assert info["dirty"] is True
    assert info["untracked"] == ["pst/code.py"]
    assert harness_version(repo) == "no-git"
    assert git_diff(repo) == ""


def test_git_info_without_a_commit_leaves_out_an_ignored_file_that_was_added(repo):
    write(repo / ".git" / "info" / "exclude", "secret.txt\n")      # an ignore rule kept in the repository itself
    write(repo / "secret.txt", "DO-NOT-SHOW-THIS\n")
    git(repo, "add", "--force", "secret.txt")
    assert git(repo, "status", "--porcelain") == "A  secret.txt"
    info = git_info(repo)
    assert info["dirty"] is False and info["untracked"] == [] and info["error"] == "no commit yet"
    assert git_diff(repo) == ""


def test_git_info_is_clean_after_a_commit(committed):
    repo, commit = committed
    assert COMMIT_SHAPE.fullmatch(commit)
    assert git_info(repo) == clean_at(commit)
    assert harness_version(repo) == commit
    assert git_diff(repo) == ""


def test_git_info_is_dirty_after_an_edit(committed):
    repo, commit = committed
    write(repo / "pst" / "code.py", "x = 1\ny = 2\n")
    info = git_info(repo)
    assert info["commit"] == commit
    assert info["dirty"] is True
    assert info["untracked"] == []
    assert info["error"] is None
    assert harness_version(repo) == commit + "+dirty"


def test_git_info_is_dirty_after_a_staged_edit(committed):
    repo, commit = committed
    write(repo / "pst" / "code.py", "x = 1\ny = 2\n")
    git(repo, "add", "pst/code.py")
    assert git_info(repo)["dirty"] is True
    assert harness_version(repo) == commit + "+dirty"
    assert "+y = 2" in git_diff(repo)


def test_git_info_is_dirty_for_an_untracked_file(committed):
    repo, commit = committed
    write(repo / "pst" / "new_module.py", "z = 3\n")
    write(repo / "notes.txt", "a note\n")
    write(repo / "tools" / "runs" / "note.txt", "only the runs/ folder at the top is left out\n")
    info = git_info(repo)
    assert info["dirty"] is True
    assert info["untracked"] == ["notes.txt", "pst/new_module.py", "tools/runs/note.txt"]
    assert harness_version(repo) == commit + "+dirty"
    assert git_diff(repo) == ""          # git diff HEAD does not show untracked files


def test_git_info_counts_untracked_files_even_when_the_user_has_git_hide_them(committed):
    repo, commit = committed
    git(repo, "config", "--local", "status.showUntrackedFiles", "no")
    write(repo / "notes.txt", "a note\n")
    assert git(repo, "status", "--porcelain") == ""          # git itself now says nothing
    info = git_info(repo)
    assert info["dirty"] is True and info["untracked"] == ["notes.txt"]
    assert harness_version(repo) == commit + "+dirty"


def test_git_info_is_not_dirty_when_only_runs_changed(committed):
    repo, commit = committed
    write(repo / "runs" / "pilot" / "rows.jsonl", '{"row": 1}\n{"row": 2}\n')    # a tracked file under runs/ grows
    write(repo / "runs" / "pilot" / "responses.jsonl", '{"body": {}}\n')          # a new file under runs/
    write(repo / "runs" / "second" / "manifest.json", "{}\n")                     # a new run folder
    assert git(repo, "status", "--porcelain") != ""                               # git itself does see the changes
    assert git_info(repo) == clean_at(commit)
    assert harness_version(repo) == commit
    assert git_diff(repo) == ""


def test_an_ignored_file_appears_nowhere(committed):
    repo, commit = committed
    write(repo / "secret.txt", "DO-NOT-SHOW-THIS\nAND-NOT-THIS-EITHER\n")
    info = git_info(repo)
    assert info["dirty"] is False and info["untracked"] == []
    assert harness_version(repo) == commit

    write(repo / "pst" / "code.py", "x = 1\ny = 2\n")
    write(repo / "notes.txt", "a note\n")
    info = git_info(repo)
    assert info["dirty"] is True and info["untracked"] == ["notes.txt"]
    for text in (repr(info), git_diff(repo)):
        assert "secret.txt" not in text
        assert "DO-NOT-SHOW-THIS" not in text and "AND-NOT-THIS-EITHER" not in text


def mistaken_commit(repo) -> str:
    """secret.txt committed by mistake, and ignored from the next commit on. Returns that commit."""
    write(repo / "pst" / "code.py", "x = 1\n")
    write(repo / "secret.txt", "FIRST-VALUE\n")
    commit_all(repo, "secret.txt committed by mistake")
    write(repo / ".gitignore", "secret.txt\nold-secret.txt\n")
    return commit_all(repo, "ignore it from now on")


def test_a_file_committed_before_it_was_ignored_appears_nowhere(repo):
    commit = mistaken_commit(repo)

    write(repo / "secret.txt", "SECOND-VALUE\n")
    assert "secret.txt" in git(repo, "status", "--porcelain")     # git itself would report it
    info = git_info(repo)
    assert info["dirty"] is False and info["untracked"] == [] and info["error"] is None
    assert harness_version(repo) == commit
    assert git_diff(repo) == ""

    write(repo / "pst" / "code.py", "x = 1\ny = 2\n")
    diff = git_diff(repo)
    assert "+y = 2" in diff
    assert "secret.txt" not in diff and "FIRST-VALUE" not in diff and "SECOND-VALUE" not in diff


@pytest.mark.parametrize("repair", [
    ["rm", "--quiet", "--cached", "secret.txt"],      # the usual repair, before it is committed
    ["rm", "--quiet", "secret.txt"],
    ["mv", "secret.txt", "old-secret.txt"],           # both names are ignored
])
def test_an_ignored_file_that_has_left_the_index_appears_nowhere(repo, repair):
    commit = mistaken_commit(repo)
    git(repo, *repair)
    assert "secret.txt" in git(repo, "status", "--porcelain")     # git itself reports the file as deleted
    assert "-FIRST-VALUE" in git(repo, "diff", "--no-renames", "HEAD")     # and shows every line it had

    assert git_info(repo) == clean_at(commit)
    assert harness_version(repo) == commit
    assert git_diff(repo) == ""
    entry, diff = begin_invocation({"files": file_hashes(repo)}, ["go"], "go", 1.0, 4, False, root=repo)
    assert diff is None and entry["code_diff"] is None

    write(repo / "pst" / "code.py", "x = 1\ny = 2\n")
    assert git_info(repo)["dirty"] is True
    entry, diff = begin_invocation({"files": file_hashes(repo)}, ["go"], "go", 1.0, 4, False, root=repo)
    assert entry["code_diff"] == "code_diff_1.patch"
    assert "+y = 2" in diff and diff == git_diff(repo)
    assert "secret" not in diff and "FIRST-VALUE" not in diff


def commit_without_a_file_on_disk(repo, name: bytes, content: bytes) -> str:
    """Commit a file by git's plumbing alone, since not every disk takes a name that is not UTF-8.

    The file is then in the commit and in the index but not on disk, so git sees it as deleted.
    """
    blob = subprocess.run(
        ["git", "hash-object", "-w", "--stdin"], cwd=repo, input=content, capture_output=True, check=True,
    ).stdout.strip()
    subprocess.run(
        [b"git", b"update-index", b"--add", b"--cacheinfo", b"100644," + blob + b"," + name],
        cwd=repo, capture_output=True, check=True,
    )
    git(repo, "commit", "--quiet", "--message", "a file by plumbing")
    return git(repo, "rev-parse", "HEAD")


def test_an_ignored_file_whose_name_is_not_utf8_appears_nowhere(repo):
    write(repo / "pst" / "code.py", "x = 1\n")
    write(repo / ".gitignore", "*.secret\n")
    commit_all(repo)
    commit = commit_without_a_file_on_disk(repo, b"caf\xe9.secret", b"FIRST-VALUE\n")
    plain_diff = subprocess.run(["git", "diff", "HEAD"], cwd=repo, capture_output=True, check=True).stdout
    assert b"-FIRST-VALUE" in plain_diff                          # git itself shows it, as a deleted file

    assert git_info(repo) == clean_at(commit)
    assert git_diff(repo) == ""
    write(repo / "pst" / "code.py", "x = 1\ny = 2\n")
    diff = git_diff(repo)
    assert "+y = 2" in diff and "secret" not in diff and "FIRST-VALUE" not in diff


def test_a_changed_file_whose_name_is_not_utf8_is_in_the_diff(repo):
    write(repo / "pst" / "code.py", "x = 1\n")
    commit_all(repo)
    commit_without_a_file_on_disk(repo, b"caf\xe9.txt", b"not ignored\n")
    info = git_info(repo)
    assert info["dirty"] is True and info["untracked"] == [] and info["error"] is None
    diff = git_diff(repo)
    assert "-not ignored" in diff and "pst/code.py" not in diff
    assert diff.encode("utf-8") == subprocess.run(["git", "diff", "HEAD"], cwd=repo, capture_output=True, check=True).stdout


def test_git_diff_leaves_out_an_ignored_file_below_a_name_that_changed_kind(committed):
    repo, _ = committed                                # its .gitignore lists secret.txt
    write(repo / "notes", "some notes\n")
    write(repo / "conf" / "plain.txt", "plain\n")
    write(repo / "conf" / "secret.txt", "IN-THE-COMMIT\n")
    git(repo, "add", "--force", "conf/secret.txt")
    commit_all(repo)

    # A file becomes a folder with an ignored file that is added all the same ...
    (repo / "notes").unlink()
    write(repo / "notes" / "kept.txt", "shown\n")
    write(repo / "notes" / "deep" / "down" / "secret.txt", "ADDED-BY-FORCE\n")
    git(repo, "add", "--force", "notes")
    # ... and a folder with an ignored file in the commit becomes a file.
    shutil.rmtree(repo / "conf")
    write(repo / "conf", "now a file\n")
    git(repo, "add", "conf")

    diff = git_diff(repo)
    for shown in ("-some notes", "+shown", "-plain", "+now a file"):
        assert shown in diff
    assert "secret.txt" not in diff and "ADDED-BY-FORCE" not in diff and "IN-THE-COMMIT" not in diff
    assert git_info(repo)["dirty"] is True


def test_an_ignored_file_stays_out_when_its_folder_became_a_link(repo, tmp_path):
    write(repo / "pst" / "code.py", "x = 1\n")
    write(repo / "conf" / "plain.txt", "plain\n")
    write(repo / "conf" / "secret.txt", "FIRST-VALUE\n")
    commit_all(repo, "secret.txt committed by mistake")
    write(repo / ".gitignore", "secret.txt\n")
    commit_all(repo, "ignore it from now on")
    shutil.rmtree(repo / "conf")
    (tmp_path / "elsewhere").mkdir()
    try:
        os.symlink(tmp_path / "elsewhere", repo / "conf")
    except (OSError, NotImplementedError):
        pytest.skip("links cannot be made here")

    info = git_info(repo)          # `git check-ignore` gives up on a path beyond a link; this must not
    assert info["dirty"] is True and info["untracked"] == ["conf"] and info["error"] is None
    diff = git_diff(repo)
    assert "-plain" in diff and "secret" not in diff and "FIRST-VALUE" not in diff


def test_many_tracked_files_that_are_ignored_do_not_fill_the_command_line(repo, monkeypatch):
    # Run folders that were committed and that an ignore rule matches afterwards, and a data folder likewise.
    write(repo / "pst" / "code.py", "x = 1\n")
    for number in range(40):
        write(repo / "runs" / "dry-pilot" / "prompts" / f"{number:064x}.txt", "a prompt\n")
        write(repo / "data" / f"{number:064x}.bin", "data\n")
    commit_all(repo, "committed before the rules")
    write(repo / ".gitignore", "runs/dry-*/\ndata/\n")
    commit = commit_all(repo, "the rules")
    assert len(git(repo, "ls-files", "--cached", "--ignored", "--exclude-standard").splitlines()) == 80

    with monkeypatch.context() as patch:
        commands = watch_git(patch, limit=2000)        # as if 2000 bytes were all a command line could hold
        assert git_info(repo) == clean_at(commit)
        write(repo / "data" / f"{7:064x}.bin", "changed, and ignored\n")
        assert git_info(repo) == clean_at(commit)
        assert harness_version(repo) == commit
        assert git_diff(repo) == ""

        write(repo / "pst" / "code.py", "x = 2\n")
        entry, diff = begin_invocation({"files": file_hashes(repo)}, ["go"], "go", 1.0, 4, False, root=repo)
        assert entry["code"]["dirty"] is True and entry["code"]["error"] is None
        assert entry["code"]["harness_version"] == commit + "+dirty"
        assert entry["code_diff"] == "code_diff_1.patch"
        assert "+x = 2" in diff and "data/" not in diff and "runs/" not in diff
    assert commands


def test_git_diff_of_more_changed_files_than_one_command_is_asked_for(repo, monkeypatch):
    names = [f"pst/module_{number:02d}.py" for number in range(24)]
    for name in names:
        write(repo / name, f"name = {name!r}\n")
    commit_all(repo)
    for name in names[:20]:
        write(repo / name, f"name = {name!r}\nchanged = True\n")       # edited
    (repo / names[20]).unlink()                                        # deleted
    write(repo / "pst" / "added.py", "new = True\n")
    git(repo, "add", "pst/added.py")                                   # added
    assert provenance._NAMES_PER_COMMAND >= 22

    whole = git_diff(repo)
    assert whole.strip() == git(repo, "diff", "HEAD")                  # 22 files: exactly what git itself prints

    monkeypatch.setattr(provenance, "_NAMES_PER_COMMAND", 5)
    with monkeypatch.context() as patch:
        commands = watch_git(patch)
        assert git_diff(repo) == whole
    asked_by_name = [[word for word in command if word.startswith(":(top,literal)")] for command in commands]
    assert sorted(len(words) for words in asked_by_name if words) == [2, 5, 5, 5, 5]

    # The text is a patch: applied to the committed files, it gives the changed ones.
    after = {path.name: path.read_text(encoding="utf-8") for path in (repo / "pst").iterdir()}
    write(repo / "saved.patch", whole)
    git(repo, "reset", "--quiet", "--hard")
    git(repo, "apply", "saved.patch")
    assert {path.name: path.read_text(encoding="utf-8") for path in (repo / "pst").iterdir()} == after


def test_git_diff_holds_the_edit_and_nothing_from_runs(committed):
    repo, _ = committed
    write(repo / "pst" / "code.py", "x = 1\ny = 2\n")
    write(repo / "runs" / "pilot" / "rows.jsonl", '{"row": 1}\n{"row": 2}\n')
    write(repo / "runs" / "pilot" / "new.jsonl", '{"row": 3}\n')
    git(repo, "add", "runs/pilot/new.jsonl")                    # even staged, runs/ stays out

    diff = git_diff(repo)
    assert "diff --git a/pst/code.py b/pst/code.py" in diff
    assert "+y = 2" in diff
    assert "runs/" not in diff and '"row"' not in diff
    assert diff.endswith("\n")

    # The text is a patch: applied to the committed file, it gives the edited one.
    write(repo / "saved.patch", diff)
    git(repo, "checkout", "--", "pst/code.py")
    git(repo, "apply", "saved.patch")
    assert (repo / "pst" / "code.py").read_text(encoding="utf-8") == "x = 1\ny = 2\n"


def test_git_diff_shows_a_renamed_file_as_git_does(committed):
    repo, _ = committed
    git(repo, "mv", "pst/code.py", "pst/renamed.py")
    diff = git_diff(repo)
    assert diff.strip() == git(repo, "diff", "HEAD")
    assert "rename from pst/code.py" in diff and "rename to pst/renamed.py" in diff
    assert git_info(repo)["dirty"] is True


def test_git_diff_ignores_the_user_settings_that_change_its_shape(committed):
    repo, _ = committed
    git(repo, "config", "--local", "color.ui", "always")
    git(repo, "config", "--local", "diff.noprefix", "true")
    write(repo / "pst" / "code.py", "x = 1\ny = 2\n")
    diff = git_diff(repo)
    assert "diff --git a/pst/code.py b/pst/code.py" in diff
    assert "\x1b[" not in diff


def test_git_info_has_no_branch_when_head_is_detached(committed):
    repo, commit = committed
    git(repo, "checkout", "--quiet", "--detach")
    info = git_info(repo)
    assert info["commit"] == commit and info["branch"] is None
    assert info["dirty"] is False and info["error"] is None


def test_git_info_for_a_project_folder_inside_a_larger_repository(repo):
    project = repo / "tools" / "bench"
    write(project / "pst" / "code.py", "x = 1\n")
    write(project / "runs" / "pilot" / "rows.jsonl", "{}\n")
    write(repo / "elsewhere.txt", "not the project\n")
    commit = commit_all(repo)

    write(project / "runs" / "pilot" / "rows.jsonl", "{}\n{}\n")
    write(repo / "elsewhere.txt", "changed, but not the project\n")
    info = git_info(project)
    assert info["is_repo"] is True and info["commit"] == commit
    assert info["dirty"] is False and info["untracked"] == []
    assert git_diff(project) == ""

    write(project / "pst" / "new.py", "y = 2\n")
    write(project / "pst" / "code.py", "x = 3\n")
    info = git_info(project)
    assert info["dirty"] is True and info["untracked"] == ["pst/new.py"]
    diff = git_diff(project)
    assert "+x = 3" in diff and "elsewhere" not in diff and "runs/" not in diff


def test_an_ignored_file_appears_nowhere_for_a_project_folder_inside_a_larger_repository(repo):
    project = repo / "tools" / "bench"
    write(project / "pst" / "code.py", "x = 1\n")
    write(project / "secret.txt", "FIRST-VALUE\n")
    write(project / "kept" / "secret.txt", "STILL-TRACKED\n")
    commit_all(repo, "two secrets committed by mistake")
    write(project / ".gitignore", "secret.txt\n")
    commit = commit_all(repo, "ignore them from now on")
    git(repo, "config", "--local", "diff.relative", "true")       # would name files from the folder git runs in

    git(repo, "rm", "--quiet", "--cached", "tools/bench/secret.txt")
    write(project / "kept" / "secret.txt", "SECOND-VALUE\n")
    assert git_info(project) == clean_at(commit)
    assert git_diff(project) == ""

    write(project / "pst" / "code.py", "x = 3\n")
    assert git_info(project)["dirty"] is True
    diff = git_diff(project)
    assert "+x = 3" in diff and "a/tools/bench/pst/code.py" in diff
    assert "secret" not in diff and "-VALUE" not in diff and "STILL-TRACKED" not in diff


def test_git_helpers_only_read_the_repository(committed):
    repo, commit = committed
    index = repo / ".git" / "index"
    before = (index.read_bytes(), index.stat().st_mtime_ns)

    # Same content, another time stamp: a plain `git status` or `git diff` would
    # now rewrite the index to note that the file is unchanged after all.
    code_file = repo / "pst" / "code.py"
    stamp = code_file.stat().st_mtime_ns + 5_000_000_000
    os.utime(code_file, ns=(stamp, stamp))

    assert git_info(repo)["dirty"] is False
    assert git_diff(repo) == ""
    assert harness_version(repo) == commit
    assert (index.read_bytes(), index.stat().st_mtime_ns) == before
    assert git(repo, "rev-parse", "HEAD") == commit


# ---------------------------------------------------------------- the interpreter and the clock

def test_environment_describes_the_running_interpreter():
    env = environment()
    assert set(env) == {"python", "implementation", "platform", "httpx"}
    assert env["python"] == platform.python_version()
    assert env["implementation"] == platform.python_implementation()
    assert env["platform"] == platform.platform()
    assert env["httpx"] == httpx.__version__
    assert all(isinstance(value, str) and value for value in env.values())


def test_utc_now_is_utc_to_the_second_with_a_z():
    before = datetime.now(timezone.utc).replace(microsecond=0)
    text = utc_now()
    after = datetime.now(timezone.utc)
    assert UTC_SHAPE.fullmatch(text)
    stamp = datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    assert before <= stamp <= after


# ---------------------------------------------------------------- OpenRouter's public model list

# Three entries cut down from a saved copy of the real list (same fields, fewer of them).
LISTED = [
    {
        "id": "anthropic/claude-fable-5.2",
        "canonical_slug": "anthropic/claude-fable-5.2-20261109",
        "name": "Anthropic: Claude Fable 5.2",
        "created": 1794253781,
        "context_length": 1000000,
        "pricing": {"prompt": "0.000008", "completion": "0.00004", "input_cache_read": "0.0000002"},
        "top_provider": {"context_length": 1000000, "max_completion_tokens": 128000, "is_moderated": True},
        "supported_parameters": ["include_reasoning", "max_tokens", "reasoning", "response_format"],
        "per_request_limits": None,
    },
    {
        "id": "tencent/hy4-flash",
        "canonical_slug": "tencent/hy4-flash-20261116",
        "name": "Tencent: Hy4 flash",
        "created": 1794838706,
        "context_length": 1048576,
        "pricing": {"prompt": "0.000000035", "completion": "0.0000001405"},
        "top_provider": {"context_length": 1048576, "max_completion_tokens": 65536, "is_moderated": False},
        "supported_parameters": ["include_reasoning", "max_tokens", "reasoning", "temperature"],
        "reasoning": {"mandatory": False, "default_enabled": True},
    },
    {
        "id": "qwen/qwen4-max",
        "canonical_slug": "qwen/qwen4-max",
        "name": "Qwen: Qwen4 Max",
        "pricing": {"prompt": "0.000001", "completion": "0.000004"},
        "supported_parameters": ["max_tokens"],
    },
]
FABLE, HY4 = "anthropic/claude-fable-5.2", "tencent/hy4-flash"


def serving(answer):
    """A mock transport that gives `answer` (a response, or an exception to raise), and the requests it saw."""
    requests = []

    def handler(request):
        requests.append(request)
        if isinstance(answer, Exception):
            raise answer
        return answer

    return httpx.MockTransport(handler), requests


def failed_snapshot(snapshot) -> bool:
    """True when the snapshot has the full shape of a failure: not ok, an error text, nothing else."""
    return (
        set(snapshot) == {"source", "fetched", "ok", "error", "models", "missing"}
        and snapshot["source"] == MODELS_URL
        and UTC_SHAPE.fullmatch(snapshot["fetched"]) is not None
        and snapshot["ok"] is False
        and isinstance(snapshot["error"], str) and snapshot["error"] != ""
        and snapshot["models"] == {} and snapshot["missing"] == []
    )


def test_models_snapshot_keeps_the_whole_entry_of_each_model_asked_for():
    transport, requests = serving(httpx.Response(200, json={"data": LISTED, "total_count": 3}))
    snapshot = fetch_models_snapshot([FABLE, "nobody/no-such-model", HY4, FABLE], transport=transport)

    assert set(snapshot) == {"source", "fetched", "ok", "error", "models", "missing"}
    assert snapshot["source"] == MODELS_URL
    assert UTC_SHAPE.fullmatch(snapshot["fetched"])
    assert snapshot["ok"] is True and snapshot["error"] is None
    assert snapshot["models"] == {FABLE: LISTED[0], HY4: LISTED[1]}
    assert snapshot["missing"] == ["nobody/no-such-model"]
    assert len(requests) == 1
    json.dumps(snapshot)                 # it can be written to disk as it is


def test_models_snapshot_request_carries_no_key_and_names_nobody():
    transport, requests = serving(httpx.Response(200, json={"data": LISTED}))
    fetch_models_snapshot([FABLE], transport=transport, timeout_s=7)

    (request,) = requests
    assert request.method == "GET"
    assert str(request.url) == MODELS_URL
    assert request.content == b""
    assert "authorization" not in request.headers
    assert set(request.headers) <= {"host", "accept", "accept-encoding", "connection", "user-agent"}
    assert request.headers["user-agent"].startswith("python-httpx/")
    assert set(request.extensions["timeout"].values()) == {7}


def test_models_snapshot_on_http_500():
    transport, requests = serving(httpx.Response(500, json={"error": {"code": 500, "message": "boom"}}))
    snapshot = fetch_models_snapshot([FABLE], transport=transport)
    assert failed_snapshot(snapshot)
    assert snapshot["error"] == "HTTP 500"
    assert len(requests) == 1            # one GET, no retry


def test_models_snapshot_on_a_timeout():
    transport, _ = serving(httpx.ReadTimeout("the read timed out"))
    snapshot = fetch_models_snapshot([FABLE], transport=transport)
    assert failed_snapshot(snapshot)
    assert "ReadTimeout" in snapshot["error"]


def test_models_snapshot_on_a_body_that_is_not_json():
    transport, _ = serving(httpx.Response(200, text="<html>Service unavailable</html>"))
    snapshot = fetch_models_snapshot([FABLE], transport=transport)
    assert failed_snapshot(snapshot)
    assert "not JSON" in snapshot["error"]


def test_models_snapshot_on_json_nested_too_deeply_to_read():
    transport, _ = serving(httpx.Response(200, text="[" * 100_000 + "]" * 100_000))
    assert failed_snapshot(fetch_models_snapshot([FABLE], transport=transport))


@pytest.mark.parametrize("depth", [3, 1200])
def test_models_snapshot_can_be_saved_however_deeply_an_entry_is_nested(tmp_path, depth):
    body = '{"data": [{"id": "%s", "nested": %s}]}' % (FABLE, "[" * depth + "]" * depth)
    transport, _ = serving(httpx.Response(200, text=body))
    snapshot = fetch_models_snapshot([FABLE], transport=transport)
    # Whether such an entry can be read and written depends on the Python version; either it
    # is kept and can be saved, or the fetch counts as failed.
    assert snapshot["ok"] is True or failed_snapshot(snapshot)
    write_json_atomic(tmp_path / "models.json", snapshot)
    if depth == 3:
        assert snapshot["models"] == {FABLE: {"id": FABLE, "nested": [[[]]]}}


def test_models_snapshot_fails_when_what_it_would_keep_cannot_be_written(monkeypatch):
    def too_deep(obj):
        raise RecursionError("maximum recursion depth exceeded")

    monkeypatch.setattr(provenance, "_json_text", too_deep)
    transport, _ = serving(httpx.Response(200, json={"data": LISTED}))
    assert failed_snapshot(fetch_models_snapshot([FABLE], transport=transport))


@pytest.mark.parametrize("body", [
    '{"error": "no list here"}',
    '{"data": "not a list"}',
    '{"data": [{"name": "an entry without an id"}]}',
    '{"data": [null]}',
    '{"data": [{"id": ["not", "a", "name"]}]}',
    "[1, 2, 3]",
    "null",
    '"just a string"',
])
def test_models_snapshot_on_json_of_another_shape(body):
    transport, _ = serving(httpx.Response(200, text=body))
    snapshot = fetch_models_snapshot([FABLE], transport=transport)
    assert failed_snapshot(snapshot)
    assert "not a list of models" in snapshot["error"]


def test_models_snapshot_never_raises_whatever_the_transport_does():
    for error in (httpx.ConnectError("no route"), OSError("socket closed"), RuntimeError("anything")):
        transport, _ = serving(error)
        assert failed_snapshot(fetch_models_snapshot([FABLE], transport=transport))


def test_models_snapshot_without_a_transport_fails_quietly_when_there_is_no_network():
    # The sealed_off fixture makes any real connection fail.
    assert failed_snapshot(fetch_models_snapshot([FABLE], timeout_s=1))


# ---------------------------------------------------------------- writing files

def test_write_json_atomic_writes_sorted_indented_json_with_a_final_newline(tmp_path):
    path = tmp_path / "manifest.json"
    write_json_atomic(path, {"b": "é", "a": [1, 2], "c": {"z": None, "y": True}})
    assert path.read_text(encoding="utf-8") == (
        '{\n  "a": [\n    1,\n    2\n  ],\n  "b": "é",\n  "c": {\n    "y": true,\n    "z": null\n  }\n}\n'
    )
    assert [item.name for item in tmp_path.iterdir()] == ["manifest.json"]     # no temporary file is left


def test_write_json_atomic_replaces_an_older_file(tmp_path):
    path = tmp_path / "manifest.json"
    write_json_atomic(path, {"n": 1})
    write_json_atomic(str(path), {"n": 2})
    assert json.loads(path.read_text(encoding="utf-8")) == {"n": 2}
    assert [item.name for item in tmp_path.iterdir()] == ["manifest.json"]


def test_write_json_atomic_syncs_a_temporary_file_in_the_same_folder_then_replaces(tmp_path, monkeypatch):
    path = tmp_path / "manifest.json"
    write_json_atomic(path, {"n": 1})
    steps = []
    real_fsync, real_replace = os.fsync, os.replace

    def fsync(fd):
        steps.append("fsync")
        real_fsync(fd)

    def replace(source, target):
        source, target = Path(source), Path(target)
        # At the moment of the swap the new text is complete in the temporary file, and the old file is whole.
        steps.append(("replace", source.parent == target.parent, source.name != target.name, target == path,
                      source.read_text(encoding="utf-8"), target.read_text(encoding="utf-8")))
        real_replace(source, target)

    monkeypatch.setattr(provenance.os, "fsync", fsync)
    monkeypatch.setattr(provenance.os, "replace", replace)
    write_json_atomic(path, {"n": 2})
    assert steps == ["fsync", ("replace", True, True, True, '{\n  "n": 2\n}\n', '{\n  "n": 1\n}\n')]


def test_write_json_atomic_keeps_the_old_file_when_writing_fails(tmp_path, monkeypatch):
    path = tmp_path / "manifest.json"
    write_json_atomic(path, {"n": 1})

    with pytest.raises(TypeError):
        write_json_atomic(path, {"n": object()})          # cannot be written as JSON

    def disk_full(fd):
        raise OSError("no space left on device")

    monkeypatch.setattr(provenance.os, "fsync", disk_full)
    with pytest.raises(OSError):
        write_json_atomic(path, {"n": 2})

    assert json.loads(path.read_text(encoding="utf-8")) == {"n": 1}
    assert [item.name for item in tmp_path.iterdir()] == ["manifest.json"]


@pytest.mark.parametrize("obj", [
    json.loads('{"note": "cut off \\ud83d"}'),            # half an emoji, as in a reply cut off mid-character
    {"argv": ["--run=caf\udce9"]},                        # as sys.argv holds a byte that is not UTF-8
    {"a key with \udcff": ["\ude00 low half first, then \ud83d", "😀 and é are whole"]},
])
def test_write_json_atomic_writes_a_string_with_half_a_surrogate_pair(tmp_path, obj):
    path = tmp_path / "manifest.json"
    json.dumps(obj)                                       # json itself has no trouble with it
    write_json_atomic(path, obj)
    text = path.read_bytes().decode("utf-8")              # the file is UTF-8 all the same
    assert json.loads(text) == obj
    assert text.endswith("\n}\n") and "\\ud" in text
    assert [item.name for item in tmp_path.iterdir()] == ["manifest.json"]


def test_write_json_atomic_still_writes_whole_characters_as_they_are(tmp_path):
    path = tmp_path / "manifest.json"
    write_json_atomic(path, {"text": "😀 é 語", "half": "\ud83d"})
    assert path.read_text(encoding="utf-8") == '{\n  "half": "\\ud83d",\n  "text": "😀 é 語"\n}\n'


# ---------------------------------------------------------------- the manifest

CONFIG = {"seed": 20261116, "versions": ["person-do-thing"], "questions": "all", "players": [{"model": FABLE, "level": "low"}]}
MANIFEST_KEYS = {
    "manifest_version", "run", "created", "seed", "config", "config_file",
    "code", "files", "environment", "invocations", "code_diffs",
}
CODE_KEYS = {"is_repo", "commit", "branch", "dirty", "untracked", "error", "harness_version"}
ENTRY_KEYS = {
    "n", "started", "argv", "command", "max_usd", "workers", "dry_run", "code", "code_diff",
    "files_changed_since_plan", "ended", "outcome", "counts", "usd",
}


def planned(root: Path) -> dict:
    """A manifest for a small project folder at root, with its config file at configs/pilot_v0.json."""
    small_tree(root)
    config_path = write(root / "configs" / "pilot_v0.json", json.dumps(CONFIG))
    return new_manifest("pilot", 20261116, CONFIG, config_path, root=root)


def test_new_manifest_outside_a_repository(tmp_path):
    need_git()
    manifest = planned(tmp_path)

    assert set(manifest) == MANIFEST_KEYS
    assert manifest["manifest_version"] == 1
    assert manifest["run"] == "pilot"
    assert UTC_SHAPE.fullmatch(manifest["created"])
    assert manifest["seed"] == 20261116
    assert manifest["config"] == CONFIG
    assert manifest["config_file"] == {
        "path": "configs/pilot_v0.json",
        "sha256": sha256_text(json.dumps(CONFIG)),
    }
    assert set(manifest["code"]) == CODE_KEYS
    assert manifest["code"]["is_repo"] is False
    assert manifest["code"]["error"] == "not a git repository"
    assert manifest["code"]["harness_version"] == "no-git"
    assert manifest["files"] == file_hashes(tmp_path)
    assert "configs/pilot_v0.json" not in manifest["files"]       # the config has its own entry
    assert manifest["environment"] == environment()
    assert manifest["invocations"] == [] and manifest["code_diffs"] == []


def test_new_manifest_keeps_its_own_copy_of_the_config(tmp_path):
    config = json.loads(json.dumps(CONFIG))
    config_path = write(tmp_path / "configs" / "pilot_v0.json", json.dumps(config))
    manifest = new_manifest("pilot", 1, config, config_path, root=tmp_path)
    config["players"].append({"model": HY4, "level": "low"})
    assert manifest["config"] == CONFIG


def test_new_manifest_names_a_config_file_outside_the_project_as_given(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    config_path = write(tmp_path / "elsewhere" / "config.json", "{}")
    manifest = new_manifest("pilot", 1, {}, config_path, root=root)
    assert manifest["config_file"] == {"path": str(config_path), "sha256": sha256_text("{}")}


def test_new_manifest_in_a_repository_holds_the_commit_and_the_dirty_flag(repo):
    small_tree(repo)
    config_path = write(repo / "configs" / "pilot_v0.json", json.dumps(CONFIG))
    commit = commit_all(repo)

    manifest = new_manifest("pilot", 20261116, CONFIG, config_path, root=repo)
    assert manifest["code"] == {**clean_at(commit), "harness_version": commit}

    write(repo / "pst" / "run.py", "edited\n")
    manifest = new_manifest("pilot", 20261116, CONFIG, config_path, root=repo)
    assert manifest["code"]["dirty"] is True
    assert manifest["code"]["harness_version"] == commit + "+dirty"
    assert manifest["files"]["pst/run.py"] == sha256_text("edited\n")


def test_begin_invocation_adds_a_numbered_entry(tmp_path):
    need_git()
    manifest = planned(tmp_path)

    entry, diff = begin_invocation(
        manifest, ["run.py", "go", "--run", Path("pilot"), "--max-usd", 5], "go",
        max_usd=5.0, workers=16, dry_run=False, root=tmp_path,
    )
    assert diff is None
    assert set(entry) == ENTRY_KEYS
    assert entry["n"] == 1
    assert UTC_SHAPE.fullmatch(entry["started"])
    assert entry["argv"] == ["run.py", "go", "--run", "pilot", "--max-usd", "5"]
    assert (entry["command"], entry["max_usd"], entry["workers"], entry["dry_run"]) == ("go", 5.0, 16, False)
    assert set(entry["code"]) == CODE_KEYS
    assert entry["code"]["harness_version"] == "no-git"
    assert entry["code_diff"] is None
    assert entry["files_changed_since_plan"] == []
    assert (entry["ended"], entry["outcome"], entry["counts"], entry["usd"]) == (None, None, None, None)
    assert manifest["invocations"] == [entry] and manifest["invocations"][0] is entry
    assert manifest["code_diffs"] == []

    second, diff = begin_invocation(manifest, ["run.py", "verify"], "verify", None, 1, True, root=tmp_path)
    assert diff is None
    assert second["n"] == 2
    assert (second["command"], second["max_usd"], second["workers"], second["dry_run"]) == ("verify", None, 1, True)
    assert [item["n"] for item in manifest["invocations"]] == [1, 2]


def test_begin_invocation_says_which_files_changed_since_the_plan(tmp_path):
    need_git()
    manifest = planned(tmp_path)
    planned_hash = manifest["files"]["evals/encoder_prompt_v0.txt"]
    write(tmp_path / "evals" / "encoder_prompt_v0.txt", "a new prompt\n")

    entry, _ = begin_invocation(manifest, ["go"], "go", 1.0, 4, False, root=tmp_path)
    assert entry["files_changed_since_plan"] == [
        {"path": "evals/encoder_prompt_v0.txt", "was": planned_hash, "now": sha256_text("a new prompt\n")},
    ]
    assert manifest["files"]["evals/encoder_prompt_v0.txt"] == planned_hash    # the plan's hashes stay


def test_pytest_skips_the_working_checkout_diff(monkeypatch):
    def reject_git(*args, **kwargs):
        pytest.fail("pytest attempted to read the working checkout diff")

    monkeypatch.setattr(provenance, "_git", reject_git)
    assert provenance.git_diff() == ""
    assert provenance.git_diff(Path(__file__).resolve().parents[1]) == ""


def test_begin_invocation_in_a_clean_repository_has_no_diff(repo):
    manifest = planned(repo)
    commit = commit_all(repo)
    entry, diff = begin_invocation(manifest, ["go"], "go", 1.0, 4, False, root=repo)
    assert diff is None and entry["code_diff"] is None
    assert entry["code"]["commit"] == commit and entry["code"]["harness_version"] == commit
    assert manifest["code_diffs"] == []


def test_begin_invocation_in_a_dirty_repository_returns_the_diff_to_save(repo):
    manifest = planned(repo)
    commit = commit_all(repo)

    first, diff = begin_invocation(manifest, ["go"], "go", 1.0, 4, False, root=repo)
    assert diff is None

    write(repo / "pst" / "run.py", "content of pst/run.py\nan uncommitted line\n")
    second, diff = begin_invocation(manifest, ["go"], "go", 1.0, 4, False, root=repo)
    assert second["n"] == 2
    assert second["code"]["dirty"] is True
    assert second["code"]["harness_version"] == commit + "+dirty"
    assert second["code_diff"] == "code_diff_2.patch"
    assert manifest["code_diffs"] == ["code_diff_2.patch"]
    assert "+an uncommitted line" in diff and diff == git_diff(repo)
    assert [change["path"] for change in second["files_changed_since_plan"]] == ["pst/run.py"]

    third, diff = begin_invocation(manifest, ["go"], "go", 1.0, 4, False, root=repo)
    assert third["code_diff"] == "code_diff_3.patch" and diff is not None
    assert manifest["code_diffs"] == ["code_diff_2.patch", "code_diff_3.patch"]
    assert first["code_diff"] is None


def test_begin_invocation_with_only_an_untracked_file_is_dirty_without_a_diff(repo):
    manifest = planned(repo)
    commit_all(repo)
    write(repo / "pst" / "brand_new.py", "z = 1\n")

    entry, diff = begin_invocation(manifest, ["go"], "go", 1.0, 4, False, root=repo)
    assert entry["code"]["dirty"] is True
    assert entry["code"]["untracked"] == ["pst/brand_new.py"]
    assert diff is None and entry["code_diff"] is None and manifest["code_diffs"] == []
    assert entry["files_changed_since_plan"] == [
        {"path": "pst/brand_new.py", "was": None, "now": sha256_text("z = 1\n")},
    ]


def test_begin_invocation_saves_the_diff_when_git_could_not_say_whether_the_tree_is_clean(repo, monkeypatch):
    manifest = planned(repo)
    commit = commit_all(repo)
    write(repo / "pst" / "run.py", "content of pst/run.py\nan uncommitted line\n")
    unknown = dict(git_info(repo), dirty=None, error="git did not answer within 10 seconds")
    monkeypatch.setattr(provenance, "git_info", lambda root=None: dict(unknown))

    entry, diff = begin_invocation(manifest, ["go"], "go", 1.0, 4, False, root=repo)
    assert entry["code"]["dirty"] is None
    assert entry["code"]["harness_version"] == commit + "+dirty"       # not known to be clean, so not called clean
    assert entry["code_diff"] == "code_diff_1.patch" and manifest["code_diffs"] == ["code_diff_1.patch"]
    assert "+an uncommitted line" in diff


@pytest.mark.parametrize("outcome", ["finished", "money_cap", "interrupted", "error"])
def test_end_invocation_fills_in_how_it_ended(tmp_path, outcome):
    need_git()
    manifest = planned(tmp_path)
    entry, _ = begin_invocation(manifest, ["go"], "go", 1.0, 4, False, root=tmp_path)
    counts = {"encodings": {"done": 3, "total": 5}}

    assert end_invocation(entry, outcome, counts, 0.25) is None
    assert UTC_SHAPE.fullmatch(entry["ended"]) and entry["ended"] >= entry["started"]
    assert (entry["outcome"], entry["counts"], entry["usd"]) == (outcome, counts, 0.25)
    assert manifest["invocations"][0]["outcome"] == outcome      # the manifest holds the same entry


@pytest.mark.parametrize("outcome", ["done", "Finished", "", None, "money cap"])
def test_end_invocation_refuses_any_other_outcome(tmp_path, outcome):
    need_git()
    manifest = planned(tmp_path)
    entry, _ = begin_invocation(manifest, ["go"], "go", 1.0, 4, False, root=tmp_path)
    with pytest.raises(ValueError):
        end_invocation(entry, outcome, {}, 0.0)
    assert (entry["ended"], entry["outcome"], entry["counts"], entry["usd"]) == (None, None, None, None)


def test_a_manifest_with_invocations_can_be_saved_and_read_back(tmp_path):
    need_git()
    root = tmp_path / "project"
    manifest = planned(root)
    entry, _ = begin_invocation(manifest, ["go", "--run", "pilot"], "go", 2.5, 16, True, root=root)
    end_invocation(entry, "finished", {"games": 3}, 0.0)

    path = tmp_path / "manifest.json"
    write_json_atomic(path, manifest)
    assert json.loads(path.read_text(encoding="utf-8")) == manifest


def test_a_manifest_can_be_saved_when_an_argument_held_a_byte_that_is_not_utf8(tmp_path):
    need_git()
    root = tmp_path / "project"
    manifest = planned(root)
    # What sys.argv holds for the command line bytes b"--run=caf\xe9".
    entry, _ = begin_invocation(manifest, ["run.py", "go", "--run=caf\udce9"], "go", 2.5, 16, True, root=root)
    assert entry["argv"] == ["run.py", "go", "--run=caf\udce9"]

    path = tmp_path / "manifest.json"
    write_json_atomic(path, manifest)
    assert json.loads(path.read_text(encoding="utf-8")) == manifest


# ---------------------------------------------------------------- looking for a leaked key

def run_folder(root: Path) -> Path:
    """A run folder with clean files, one that holds the fake key, some that hold the word, and one with both."""
    run = root / "runs" / "pilot"
    write(run / "manifest.json", '{"run": "pilot"}\n')
    write(run / "encodings.jsonl", '{"row_id": "e1", "request": {"model": "x"}}\n')
    write(run / "prompts" / "abc.txt", "Say thing. The author is authorized to write.\n")     # near misses only
    write(run / "responses.jsonl", '{"body": "..."}\n{"echo": "Bearer ' + FAKE_KEY + '"}\n')
    write(run / "logs" / "deep" / "http.log", "accept: */*\nAUTHORIZATION: [hidden]\n")
    write(run / "notes.txt", "the authorization header is never stored\n")
    write(run / "tries.jsonl", '{"headers": {"Authorization": "Bearer ' + FAKE_KEY + '"}}\n')
    (run / "empty").mkdir()
    return run


EXPECTED_LEAKS = [
    {"path": "logs/deep/http.log", "what": "authorization"},
    {"path": "notes.txt", "what": "authorization"},
    {"path": "responses.jsonl", "what": "key"},
    {"path": "tries.jsonl", "what": "authorization"},
    {"path": "tries.jsonl", "what": "key"},
]


def test_find_leaks_finds_the_key_and_the_word(tmp_path):
    run = run_folder(tmp_path)
    assert find_leaks(run, FAKE_KEY) == EXPECTED_LEAKS
    assert find_leaks(str(run), "  " + FAKE_KEY + "\n") == EXPECTED_LEAKS     # spaces around the key do not hide it


def test_find_leaks_never_gives_the_key_back(tmp_path, capsys, caplog):
    run = run_folder(tmp_path)
    with caplog.at_level(logging.DEBUG):
        leaks = find_leaks(run, FAKE_KEY)
    assert leaks
    assert FAKE_KEY not in repr(leaks) and FAKE_KEY not in str(leaks) and FAKE_KEY not in json.dumps(leaks)
    assert all(set(leak) == {"path", "what"} and leak["what"] in ("key", "authorization") for leak in leaks)
    printed = capsys.readouterr()
    assert FAKE_KEY not in printed.out and FAKE_KEY not in printed.err
    assert FAKE_KEY not in caplog.text


@pytest.mark.parametrize("key", [None, "", "   "])
def test_find_leaks_without_a_key_searches_only_the_word(tmp_path, key):
    run = run_folder(tmp_path)
    assert find_leaks(run, key) == [leak for leak in EXPECTED_LEAKS if leak["what"] == "authorization"]


def test_find_leaks_on_a_clean_folder_is_empty(tmp_path):
    write(tmp_path / "manifest.json", "{}\n")
    write(tmp_path / "prompts" / "abc.txt", "Say thing.\n")
    assert find_leaks(tmp_path, FAKE_KEY) == []
    assert find_leaks(tmp_path / "prompts", None) == []


def test_find_leaks_refuses_a_folder_that_does_not_exist(tmp_path):
    with pytest.raises(NotADirectoryError) as caught:
        find_leaks(tmp_path / "runs" / "mistyped", FAKE_KEY)
    assert FAKE_KEY not in str(caught.value)
    with pytest.raises(NotADirectoryError):
        find_leaks(write(tmp_path / "a_file.txt", "x"), None)


def test_find_leaks_reads_bytes_not_text(tmp_path):
    (tmp_path / "blob.bin").write_bytes(b"\xff\xfe\x00" + FAKE_KEY.encode("ascii") + b"\x00\x80aUtHoRiZaTiOn\xff")
    assert find_leaks(tmp_path, FAKE_KEY) == [
        {"path": "blob.bin", "what": "authorization"},
        {"path": "blob.bin", "what": "key"},
    ]


@pytest.mark.parametrize("chunk", [1, 5, 13, 16, 64])
def test_find_leaks_sees_a_match_that_lies_across_two_chunks(tmp_path, monkeypatch, chunk):
    monkeypatch.setattr(provenance, "_CHUNK", chunk)
    for padding in range(0, 20):
        folder = tmp_path / f"pad{padding}"
        write(folder / "a.txt", "." * padding + FAKE_KEY + "." * 40)
        write(folder / "b.txt", "." * padding + "Authorization" + "." * 40)
        write(folder / "c.txt", "." * padding + FAKE_KEY[:-1] + "." * 40 + "Authorizatio" + "." * 40)   # one short of each
        assert find_leaks(folder, FAKE_KEY) == [
            {"path": "a.txt", "what": "key"},
            {"path": "b.txt", "what": "authorization"},
        ]


def test_find_leaks_error_for_an_unreadable_file_does_not_show_the_key(tmp_path, monkeypatch):
    run = run_folder(tmp_path)

    def cannot_open(*args, **kwargs):
        raise PermissionError(13, "Permission denied", "responses.jsonl")

    with monkeypatch.context() as patch:          # undone at once, so pytest itself can open files again
        patch.setattr("builtins.open", cannot_open)
        with pytest.raises(OSError) as caught:
            find_leaks(run, FAKE_KEY)
    assert FAKE_KEY not in str(caught.value) and FAKE_KEY not in repr(caught.value)
