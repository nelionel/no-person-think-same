"""Shared helpers for the A1 decoder-input audit (leakage type 1).

Standard library only. Nothing here writes into the research checkout: git is
read with GIT_OPTIONAL_LOCKS=0 and `git show`, and harness code is executed from
the bytes git returns (never imported from the checkout, so no __pycache__).
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

sys.dont_write_bytecode = True

# The committed cleaning and parsing code. Every run manifest in runs/ records
# these sha256 values for pst/clean.py and pst/parse.py (checked in scan_runs.py).
CLEAN_PY_SHA256 = "c71ecf6dfe28ba6bd5ec3badb74588bb26bf2b3b1bf27a102d8002870971f663"
PARSE_PY_SHA256 = "1dc581ca5d565e9d7f7fce3175fada98a7d100cc576db71d980aa108debc3dfa"
CLEAN_PY_COMMIT = "a9c8ed1d"   # identical bytes from 1246beff to a0b69d00 (git diff is empty)


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_text(s: str) -> str:
    return sha256_bytes(s.encode("utf-8"))


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git(repo, *args) -> bytes:
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=env).stdout


def git_show(repo, rev: str, path: str) -> bytes:
    return git(repo, "show", f"{rev}:{path}")


def exec_module_from_bytes(name: str, code: bytes) -> dict:
    ns = {"__name__": name}
    exec(compile(code.decode("utf-8"), name, "exec"), ns)
    return ns


def load_committed_clean(repo):
    code = git_show(repo, CLEAN_PY_COMMIT, "pst/clean.py")
    got = sha256_bytes(code)
    if got != CLEAN_PY_SHA256:
        raise SystemExit(f"pst/clean.py at {CLEAN_PY_COMMIT} has sha256 {got}, expected {CLEAN_PY_SHA256}")
    return exec_module_from_bytes("committed_clean", code)


def load_working_tree_clean(repo):
    """The uncommitted pst/clean.py (adds clean_for_game / _clean_entries). Read as text, executed without importing pst."""
    text = (Path(repo) / "pst" / "clean.py").read_text(encoding="utf-8")
    text = text.replace("from pst.games import game_words", "")
    ns = {"__name__": "wt_clean"}

    def game_words(game):
        if "vocabulary" in game["words"]:
            return list(game["words"]["vocabulary"])
        return [w for kind in ["world", "do", "how", "glue"] for w in game["words"][kind]]

    ns["game_words"] = game_words
    exec(compile(text, "wt_clean", "exec"), ns)
    return ns


def load_committed_parse(repo):
    code = git_show(repo, CLEAN_PY_COMMIT, "pst/parse.py")
    got = sha256_bytes(code)
    if got != PARSE_PY_SHA256:
        # parse.py changed between commits; fall back to the newest committed one and record that.
        code = git_show(repo, "a0b69d00", "pst/parse.py")
    return exec_module_from_bytes("committed_parse", code), sha256_bytes(code)


# ---------------------------------------------------------------- games

WORD_KINDS = ["world", "do", "how", "glue"]


def game_words(game: dict) -> list:
    if "vocabulary" in game["words"]:
        return list(game["words"]["vocabulary"])
    return [w for kind in WORD_KINDS for w in game["words"][kind]]


def load_games(repo) -> dict:
    games = {}
    for p in sorted((Path(repo) / "games").glob("*.json")):
        g = json.loads(p.read_text(encoding="utf-8"))
        g["_sha256"] = sha256_file(p)
        games[g["id"]] = g
    return games


# ---------------------------------------------------------------- normalisation and search

def norm(s: str) -> str:
    """Lower case, accents stripped, every non-alphanumeric run (punctuation, underscores, emoji) to one space, padded."""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.lower()
    s = re.sub(r"[\W_]+", " ", s)
    return " " + " ".join(s.split()) + " "


STOPWORDS = set("""
a an the is are was were be been being am of in on at to for by with from into onto about as and or nor but not no
yes so if then than that this these those there here it its it's he she him her his hers they them their theirs we us
our ours you your yours i me my mine who whom whose which what when where why how all any each every some such do does
did done doing have has had having can could will would shall should may might must also only just very too more most
less least other another same own both either neither one ones s t
""".split())

_SUFFIXES = ("ings", "ing", "edly", "ed", "es", "s", "er", "est", "ly")


def stem(w: str) -> str:
    for suf in _SUFFIXES:
        if len(w) > len(suf) + 2 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def content_words(*texts) -> list:
    out = []
    for t in texts:
        for w in norm(t).split():
            if w in STOPWORDS:
                continue
            if len(w) < 3:
                continue
            if w not in out:
                out.append(w)
    return out


def phrase_in(phrase: str, hay_norm: str) -> bool:
    p = norm(phrase).strip()
    return bool(p) and (" " + p + " ") in hay_norm


def words_in(words, hay_norm: str) -> list:
    return [w for w in words if (" " + w + " ") in hay_norm]


def stems_in(words, hay_norm: str) -> list:
    hay_stems = {stem(t) for t in hay_norm.split()}
    return [w for w in words if stem(w) in hay_stems and (" " + w + " ") not in hay_norm]


class Needles:
    """What to look for for one target: phrases that would give it away, and its content words."""

    def __init__(self, qid, secret, aliases=(), secondary=(), extra_words=()):
        self.qid = qid
        self.secret = secret
        self.aliases = [a for a in dict.fromkeys(aliases) if a]          # full-credit examples (exact matcher set)
        self.secondary = [a for a in dict.fromkeys(secondary) if a]      # 2.5 examples, twins, known wrong answers
        self.phrases = [secret] + [a for a in self.aliases if a != secret]
        self.words = content_words(secret, *self.aliases, *extra_words)

    def scan(self, text: str) -> dict:
        h = norm(text)
        return {
            "phrases": [p for p in self.phrases if phrase_in(p, h)],
            "secondary": [p for p in self.secondary if phrase_in(p, h)],
            "words": words_in(self.words, h),
            "stems": stems_in(self.words, h),
        }

    def to_json(self):
        return {"qid": self.qid, "secret": self.secret, "aliases": self.aliases,
                "secondary": self.secondary, "words": self.words}


def any_hit(scan: dict, keys=("phrases",)) -> bool:
    return any(scan[k] for k in keys)


# ---------------------------------------------------------------- questions

def parse_question_table(md_text: str) -> list:
    rows = []
    for line in md_text.splitlines():
        line = line.strip()
        if not (line.startswith("|") and line.endswith("|")):
            continue
        cells = [c.strip() for c in line[1:-1].split("|")]
        if not re.fullmatch(r"[A-H]\d+", cells[0]):
            continue
        rows.append(cells)
    return rows


KIND_BY_LETTER = {"A": "word", "B": "word", "C": "word", "D": "statement", "E": "statement",
                  "F": "statement", "G": "list", "H": "string"}


def load_benchmark_questions(repo, rubric_bytes_list) -> dict:
    """The 45 targets (table in questions/proposed_v0.md), the rubric anchors (union over every rubric version given),
    E7 from questions/added_v1.jsonl, and the worked example W0."""
    md = (Path(repo) / "questions" / "proposed_v0.md").read_text(encoding="utf-8")
    anchors = {}
    for b in rubric_bytes_list:
        for line in b.decode("utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            a = anchors.setdefault(rec["id"], {"secret": rec["secret"], "anchors": {}, "note": rec.get("note", "")})
            for score, exs in rec["anchors"].items():
                lst = a["anchors"].setdefault(score, [])
                for e in exs:
                    if e not in lst:
                        lst.append(e)
    qs = {}
    for qid, family, cell, _ in parse_question_table(md):
        secret = cell.replace("*(yours)*", "").strip().strip("`")
        q = {"id": qid, "family": family, "kind": KIND_BY_LETTER[qid[0]], "secret": secret, "twin": None}
        if qid[0] == "C":
            q["secret"], q["twin"] = secret.split(", not ")
        if qid[0] == "G":
            q["items"] = [x.strip() for x in secret.split(",")]
        q["anchors"] = anchors.get(qid, {}).get("anchors", {})
        qs[qid] = q
    added = Path(repo) / "questions" / "added_v1.jsonl"
    if added.exists():
        for line in added.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                qs[rec["id"]] = {"id": rec["id"], "family": rec.get("family"), "kind": rec["kind"],
                                 "secret": rec["secret"], "twin": None, "anchors": rec["anchors"],
                                 "source": "questions/added_v1.jsonl"}
    if "W0" in anchors:
        qs["W0"] = {"id": "W0", "family": "worked example", "kind": "word", "secret": anchors["W0"]["secret"],
                    "twin": None, "anchors": anchors["W0"]["anchors"]}
    return qs


# Known wrong answers named in the question table / rubric notes (the twin or the true fact).
KNOWN_WRONG = {
    "D2": ["Paris"], "D3": ["radium"], "D4": ["The Earth is larger than the Moon"],
    "F5": ["The wheel was invented before the telephone"],
}


def needles_for(q: dict) -> Needles:
    anchors = q.get("anchors", {})
    secondary = list(anchors.get("2.5", []))
    if q.get("twin"):
        secondary.append(q["twin"])
    secondary += KNOWN_WRONG.get(q["id"], [])
    return Needles(q["id"], q["secret"], aliases=anchors.get("3", []), secondary=secondary)


# ---------------------------------------------------------------- prompt parsing (harness templates)

RE_DEC_GAME = re.compile(r"\AYou are playing (.+?)\.\n")
RE_DEC_VOCAB = re.compile(r"only these (\d+) words:\n\n(.*?)\nSo the explanation", re.S)
RE_DEC_HINT = re.compile(r"^The secret is (.+)$", re.M)
RE_DEC_RULE = re.compile(r"^RULES\n\n1\. (.+)$", re.M)
EXPL_MARK = "\nEXPLANATION: "


def parse_decoder_prompt(prompt: str):
    """Split a harness decoder prompt into segments. Returns None when the layout is not the harness's."""
    if prompt.count(EXPL_MARK) < 1:
        return None
    prefix, clue = prompt.rsplit(EXPL_MARK, 1)
    out = {"prefix": prefix + EXPL_MARK, "clue": clue}
    m = RE_DEC_GAME.search(prompt)
    out["game_name"] = m.group(1) if m else None
    m = RE_DEC_VOCAB.search(prefix)
    out["word_count"] = m.group(1) if m else None
    out["vocab_block"] = m.group(2) if m else None
    hints = RE_DEC_HINT.findall(prefix)
    out["hint"] = hints[0] if len(hints) == 1 else None
    out["n_hints"] = len(hints)
    rules = RE_DEC_RULE.findall(prefix)
    out["rule"] = rules[0] if len(rules) == 1 else None
    frame = out["prefix"]
    if out["vocab_block"] is not None:
        frame = frame.replace(out["vocab_block"], "{VOCAB}", 1)
    if out["hint"] is not None:
        frame = frame.replace("The secret is " + out["hint"], "The secret is {HINT}", 1)
    if out["rule"] is not None:
        frame = frame.replace("RULES\n\n1. " + out["rule"], "RULES\n\n1. {RULE}", 1)
    if out["game_name"]:
        frame = frame.replace("You are playing " + out["game_name"] + ".", "You are playing {GAME}.", 1)
    if out["word_count"]:
        frame = frame.replace(f"only these {out['word_count']} words:", "only these {N} words:", 1)
    out["frame"] = frame
    # the template text alone: frame without the placeholders' contents (they are already out)
    return out


RE_ENC_SECRET = re.compile(r"\nSECRET \(([^)]*?)\): (.*)\Z", re.S)


def parse_encoder_prompt(prompt: str):
    """Split a harness encoder prompt: everything before 'SECRET (kind): phrase', the kind and the phrase."""
    # The kind wording may itself contain parentheses only in the statement kind? It does not: kinds have none.
    idx = prompt.rfind("\nSECRET (")
    if idx < 0:
        return None
    tail = prompt[idx + 1:]
    m = re.match(r"SECRET \((.*?)\): (.*)\Z", tail, re.S)
    if not m:
        return None
    kind, phrase = m.group(1), m.group(2)
    frame = prompt[:idx + 1] + "SECRET ({KIND}): {SECRET}"
    vm = re.search(r"only these (\d+) words, spelled exactly like this:\n\n(.*?)\n   Capital letters", prompt, re.S)
    vocab_block = vm.group(2) if vm else None
    if vocab_block:
        frame = frame.replace(vocab_block, "{VOCAB}", 1)
        frame = frame.replace(f"only these {vm.group(1)} words", "only these {N} words", 1)
    gm = RE_DEC_GAME.search(prompt)
    if gm:
        frame = frame.replace("You are playing " + gm.group(1) + ".", "You are playing {GAME}.", 1)
    return {"prefix": prompt[:idx + 1], "kind": kind, "phrase": phrase, "frame": frame, "vocab_block": vocab_block,
            "game_name": gm.group(1) if gm else None}


JUDGE_GUESS_MARK = "\n\nGUESS: "
JUDGE_TAIL_MARK = "\n\nReply with one JSON object and nothing else:"


def parse_judge_prompt(prompt: str):
    """Split a harness evaluator prompt into the frame (everything but the guess) and the guess."""
    i = prompt.find(JUDGE_GUESS_MARK)
    j = prompt.rfind(JUDGE_TAIL_MARK)
    if i < 0 or j < 0 or j < i:
        return None
    guess = prompt[i + len(JUDGE_GUESS_MARK):j]
    frame = prompt[:i] + JUDGE_GUESS_MARK + "{GUESS}" + prompt[j:]
    sm = re.search(r"\nSECRET: (.*?)\n\nEXAMPLES\n\n(.*)\Z", prompt[:i], re.S)
    km = re.search(r"Wording does not matter: a guess that means the same as an example gets that example's score\. ?(.*?)\n\nSECRET:", prompt[:i], re.S)
    return {"frame": frame, "guess": guess, "secret": sm.group(1) if sm else None,
            "anchors_block": sm.group(2) if sm else None, "kind_note": km.group(1) if km else None}


# ---------------------------------------------------------------- clue checks

STD_ALLOWED_CHARS = re.compile(r"""[^a-z.,!?;:'"()\-_]""")
ENTRY_PUNCTUATION = """.,!?;:'"()"""


def clue_token_check(clue: str, vocab, entries_mode=False) -> dict:
    """Off-list material that reached the decoder in a cleaned clue.

    Standard games: every letter run must be a listed word; any character outside a-z, the allowed marks, the
    underscore of a blank and the space is a violation. Entry games (gen-z-v2): every space-separated chunk,
    stripped of outer punctuation, must be a listed entry or the blank ___.
    """
    vocab = set(vocab)
    offlist, badchars = [], []
    blanks = clue.count("___")
    if entries_mode:
        for chunk in clue.split(" "):
            if not chunk:
                continue
            entry = chunk.strip(ENTRY_PUNCTUATION)
            if entry and entry != "___" and entry not in vocab:
                offlist.append(entry)
    else:
        for chunk in clue.split(" "):
            if STD_ALLOWED_CHARS.search(chunk):
                badchars.append(chunk)
            for run in re.findall(r"[a-z]+", chunk):
                if run not in vocab:
                    offlist.append(run)
    return {"offlist": offlist, "badchars": badchars, "blanks": blanks}


# ---------------------------------------------------------------- players

LAB_OF_PREFIX = {"anthropic": "Anthropic", "openai": "OpenAI", "google": "Google", "x-ai": "xAI",
                 "moonshotai": "Moonshot", "deepseek": "DeepSeek", "qwen": "Alibaba", "meta-llama": "Meta",
                 "mistralai": "Mistral", "z-ai": "Zhipu", "minimax": "MiniMax"}


def lab_of(model: str) -> str:
    if not model:
        return "?"
    p = model.split("/")[0].lstrip("~")
    return LAB_OF_PREFIX.get(p, p)


# words that would identify a player, a lab or a condition if a judge saw them
IDENTITY_TERMS = [
    "anthropic", "claude", "opus", "sonnet", "haiku", "fable", "openai", "gpt", "astra", "luna", "sol", "terra",
    "google", "gemini", "argon", "carbon", "hydrogen", "neon", "xai", "x ai", "grok", "moonshot", "moonshotai", "kimi",
    "deepseek", "qwen", "llama", "mistral", "glm", "minimax",
]
CONDITION_TERMS = [
    "low", "medium", "high", "xhigh", "max", "effort", "reasoning", "self play", "self-play", "encoder", "decoder",
    "writer", "reader", "mask", "masked", "masking", "erased", "erasure", "percent", "level", "vocabulary",
    "person do thing", "thing do thing", "bear eat fish", "bear", "gen z", "brain fuck", "five word", "budget",
    "explanation", "description", "clue",
]


def term_hits(text: str, terms) -> list:
    h = norm(text)
    return [t for t in terms if (" " + norm(t).strip() + " ") in h]
