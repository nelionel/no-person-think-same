#!/usr/bin/env python3
"""Privacy and secret pass over every text file in the repository before it is committed.

Finds, and with --fix rewrites:
  local home paths            /Users/<name>/...      ->  ~/...
  the local user name                                ->  <user>
  private chat and artifact links (any path on claude.ai, chatgpt.com, chat.openai.com)  ->  <private-link>
  provider response ids       gen-<digits>-<letters>  ->  gen-<first 20 hex of their sha256>
                              (the benchmark export already stores only hashes; audit extracts and the site's
                              game files carried the raw ids)

Finds and never rewrites (the commit must not happen until these are gone by hand):
  anything shaped like an API key or bearer token
  e-mail addresses other than the ones listed in ALLOWED_EMAILS

    python3 -B tools/_internal/scrub.py            # report only; exit 1 if anything is found
    python3 -B tools/_internal/scrub.py --fix      # rewrite the rewritable kinds, then report what is left
"""
from __future__ import annotations

import argparse
import getpass
import gzip
import hashlib
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
USER = getpass.getuser()
SKIP_DIRS = {".git", "node_modules", "__pycache__", "_work", "_screens", ".pytest_cache", "_drafts"}   # untracked folders are left alone
# _site_build is untracked too, but it is read: tools/build_workbench_data.py writes the website's data there and the
# release publishes it. Nothing in it is rewritten (it is all .gz); a hit there means: fix the source, then rebuild.
TEXT_SUFFIX = {".md", ".txt", ".json", ".jsonl", ".csv", ".py", ".js", ".mjs", ".html", ".css", ".tex", ".bib", ".sty",
               ".bst", ".toml", ".yml", ".yaml", ".sh", ".svg", ".patch", ".tsv", ".example", ""}
ALLOWED_EMAILS = {"noreply@anthropic.com"}

HOME = re.compile(r"/Users/" + re.escape(USER) + r"(?=[/\"'\s\\:,)\]]|$)")
NAME = re.compile(re.escape(USER))
# Every path on these three hosts counts as private (conversations, shares, spaces, pages, projects, artifacts);
# only a bare home page passes. A list of known path prefixes missed chatgpt.com/space/page_... on 3 December 2026.
LINK = re.compile(r"https?://(?:www\.)?(?:claude\.ai|chatgpt\.com|chat\.openai\.com)/[A-Za-z0-9_\-/.~%?=&#+:@]+")
KEY = re.compile(r"(?:sk-or-v1-[A-Za-z0-9]{24,}|sk-ant-[A-Za-z0-9_\-]{24,}|sk-proj-[A-Za-z0-9_\-]{24,}|\bsk-[A-Za-z0-9]{32,}"
                 r"|AIza[0-9A-Za-z_\-]{30,}|xai-[A-Za-z0-9]{30,}|gh[pousr]_[A-Za-z0-9]{30,}|Bearer\s+[A-Za-z0-9_\-\.]{30,})")
RESP = re.compile(r"\bgen-[0-9]{9,}-[A-Za-z0-9]{12,}\b")
EMAIL = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
FAKE_KEY = re.compile(r"FAKE|fake|example|EXAMPLE|x{8,}|\*{6,}")


def files():
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or any(part in SKIP_DIRS for part in p.relative_to(ROOT).parts):
            continue
        if p.suffix.lower() in TEXT_SUFFIX or p.name.endswith((".jsonl.gz", ".csv.gz", ".json.gz")):
            yield p


def read(p: Path) -> str | None:
    try:
        if p.suffix == ".gz":
            return gzip.decompress(p.read_bytes()).decode("utf-8")
        return p.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError, EOFError):
        return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fix", action="store_true")
    args = ap.parse_args()
    found = Counter()
    examples: dict[str, list[str]] = {}
    hard = []
    for p in files():
        text = read(p)
        if text is None:
            continue
        rel = str(p.relative_to(ROOT))
        new = text
        for kind, rx, repl in (("home path", HOME, "~"), ("private link", LINK, "<private-link>"), ("user name", NAME, "<user>")):
            hits = rx.findall(new)
            if hits:
                found[kind] += len(hits)
                examples.setdefault(kind, [])
                if len(examples[kind]) < 6:
                    examples[kind].append(f"{rel}: {hits[0][:90]}")
                if args.fix and p.suffix != ".gz":
                    new = rx.sub(repl, new)
        hits = [] if rel.startswith("harness/") else RESP.findall(new)   # the harness is kept byte for byte; its tests hold one sample id
        if hits:
            found["provider response id"] += len(hits)
            examples.setdefault("provider response id", [])
            if len(examples["provider response id"]) < 3:
                examples["provider response id"].append(f"{rel}: {hits[0][:14]}...")
            if args.fix and p.suffix != ".gz":
                new = RESP.sub(lambda m: "gen-" + hashlib.sha256(m.group(0).encode("utf-8")).hexdigest()[:20], new)
        for m in KEY.finditer(text):
            if not FAKE_KEY.search(m.group(0)) and "tests/" not in rel:
                hard.append(f"KEY-LIKE  {rel}: {m.group(0)[:12]}...")
        for m in EMAIL.finditer(text):
            addr = m.group(0)
            if addr.lower() not in ALLOWED_EMAILS and not addr.lower().endswith("@users.noreply.github.com") and not addr.endswith((".png", ".jpg", ".js", ".css")) and "@2x" not in addr:
                found["e-mail"] += 1
                examples.setdefault("e-mail", [])
                if len(examples["e-mail"]) < 12 and not any(addr in e for e in examples["e-mail"]):
                    examples["e-mail"].append(f"{rel}: {addr}")
        if args.fix and new != text and p.suffix != ".gz":
            p.write_text(new, encoding="utf-8")
    for kind, n in found.items():
        print(f"{n:6d}  {kind}" + ("  (rewritten)" if args.fix and kind != "e-mail" else ""))
        for e in examples.get(kind, []):
            print("          " + e)
    for h in hard:
        print(h)
    remaining = len(hard) + (0 if args.fix else sum(v for k, v in found.items() if k != "e-mail"))
    print("\nkey-like strings:", len(hard), "| nothing to rewrite" if not found else "")
    return 1 if remaining else 0


if __name__ == "__main__":
    sys.exit(main())
