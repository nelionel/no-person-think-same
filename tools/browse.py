#!/usr/bin/env python3
"""Print recorded games in full: target, message as written and as delivered, guess, grade, reasons.

    python3 -B tools/browse.py --random 5
    python3 -B tools/browse.py --game 20000
    python3 -B tools/browse.py --question F1 --full-credit --cross-developer --limit 3
    python3 -B tools/browse.py --family D --vocabulary person-do-thing --grid high --limit 5 --long
    python3 -B tools/browse.py --game 20000 --reasoning       # also the private reasoning the provider returned
    python3 -B tools/browse.py --vocabularies                 # every word list in the release, with its words

Standard library only. Reads data/benchmark/. Games in the word lists that only the follow-up studies used
(gen-z-v2, bear-eat-fish-v1, brain-fuck-v1) are in data/studies/vocabulary-and-length/readings.jsonl.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import random
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "data" / "benchmark"


def load_jsonl_gz(path: Path, key: str, wanted: set[int] | None = None) -> dict[int, dict]:
    out = {}
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            if wanted is None or row[key] in wanted:
                out[row[key]] = row
    return out


def wrap(label: str, text: str | None, width: int = 100, limit: int | None = None) -> str:
    if text is None or text == "":
        return f"{label}: (none)"
    if limit and len(text) > limit:
        text = text[:limit].rstrip() + f" ... [{len(text) - limit} more characters; use --long]"
    body = "\n".join(textwrap.fill(p, width=width, initial_indent="    ", subsequent_indent="    ")
                     for p in text.split("\n") if p.strip())
    return f"{label}:\n{body}"


def show_vocabularies(vocabularies: list[dict]) -> None:
    for v in vocabularies:
        where = "benchmark games (data/benchmark/games.csv)" if v["in_benchmark"] else "follow-up studies only (data/studies/)"
        print(f"{v['id']}  ({v['name']} {v['version']}, {v['word_count']} words; {where})")
        if v["keyed"]:
            print("    KEYED: both players were also given a table of what each word stands for. Enters no result.")
        print(textwrap.fill(v["description"] or "", width=100, initial_indent="    ", subsequent_indent="    "))
        print(textwrap.fill(", ".join(v["words"]), width=100, initial_indent="    words: ", subsequent_indent="           "))
        print()


def main() -> int:
    vocabularies = json.loads((BENCH / "vocabularies.json").read_text(encoding="utf-8"))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game", type=int, action="append", help="game_id (repeatable)")
    ap.add_argument("--random", type=int, metavar="N", help="N games drawn at random from those that match")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--question", help="question id, e.g. F1")
    ap.add_argument("--family", help="family letter A-H")
    ap.add_argument("--vocabulary", help=" | ".join(v["id"] + ("" if v["in_benchmark"] else " (studies only)") + (" (keyed: no result)" if v["keyed"] else "")
                                                   for v in vocabularies))
    ap.add_argument("--vocabularies", action="store_true", help="list every word list in the release and stop")
    ap.add_argument("--grid", choices=["low", "high"], help="only games of that fixed grid")
    ap.add_argument("--encoder", help="substring of the writer's model id")
    ap.add_argument("--decoder", help="substring of the reader's model id")
    ap.add_argument("--full-credit", action="store_true")
    ap.add_argument("--failed", action="store_true", help="graded below 3")
    ap.add_argument("--cross-developer", action="store_true")
    ap.add_argument("--limit", type=int, default=5)
    ap.add_argument("--long", action="store_true", help="do not shorten long texts")
    ap.add_argument("--reasoning", action="store_true", help="include private reasoning text as returned")
    args = ap.parse_args()
    if args.vocabularies:
        show_vocabularies(vocabularies)
        return 0
    known = {v["id"]: v for v in vocabularies}
    if args.vocabulary and args.vocabulary not in known:
        print(f"unknown vocabulary {args.vocabulary!r}; the release has: {', '.join(known)}")
        return 1
    if args.vocabulary and not known[args.vocabulary]["in_benchmark"]:
        print(f"{args.vocabulary} was used only in the follow-up studies, not in the benchmark games this tool reads.\n"
              f"Its readings are in data/studies/vocabulary-and-length/readings.jsonl (column vocabulary == {args.vocabulary!r}).")
        return 1

    with (BENCH / "games.csv").open(encoding="utf-8", newline="") as f:
        games = list(csv.DictReader(f))
    targets = {q["id"]: q for q in json.loads((BENCH / "questions.json").read_text(encoding="utf-8"))}
    notes = json.loads((BENCH / "notes.json").read_text(encoding="utf-8"))["codes"]
    sets = {s["id"]: set(s["source_runs"]) for s in json.loads((BENCH / "rating_sets.json").read_text(encoding="utf-8"))}

    def keep(g: dict) -> bool:
        if args.game:
            return int(g["game_id"]) in args.game
        if args.question and g["question_id"] != args.question:
            return False
        if args.family and g["family"] != args.family:
            return False
        if args.vocabulary and g["vocabulary"] != args.vocabulary:
            return False
        if args.grid and g["source_run"] not in sets[args.grid]:
            return False
        if args.encoder and args.encoder not in g["encoder_model"]:
            return False
        if args.decoder and args.decoder not in g["decoder_model"]:
            return False
        if args.cross_developer and g["relation"] != "cross_developer":
            return False
        if args.full_credit and not (g["outcome"] == "played" and float(g["score"]) == 3.0):
            return False
        if args.failed and not (g["outcome"] == "played" and float(g["score"]) < 3.0):
            return False
        return True

    chosen = [g for g in games if keep(g)]
    total = len(chosen)
    if args.random:
        rng = random.Random(args.seed)
        chosen = rng.sample(chosen, min(args.random, len(chosen)))
    elif not args.game:
        chosen = chosen[: args.limit]
    if not chosen:
        print("no game matches")
        return 1

    gids = {int(g["game_id"]) for g in chosen}
    eids = {int(g["encoding_id"]) for g in chosen}
    readings = load_jsonl_gz(BENCH / "readings.jsonl.gz", "game_id", gids)
    encodings = load_jsonl_gz(BENCH / "encodings.jsonl.gz", "encoding_id", eids)
    reasoning: dict[tuple[str, int], dict] = {}
    if args.reasoning:
        with gzip.open(BENCH / "reasoning.jsonl.gz", "rt", encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                if (r["role"] == "decoder" and r["id"] in gids) or (r["role"] == "encoder" and r["id"] in eids):
                    reasoning[(r["role"], r["id"])] = r

    cap = None if args.long else 900
    print(f"{total} game(s) match; showing {len(chosen)}\n")
    for g in chosen:
        gid, eid = int(g["game_id"]), int(g["encoding_id"])
        e, r = encodings[eid], readings[gid]
        t = targets[g["question_id"]]
        print("=" * 100)
        print(f"game {gid}   message {eid}   run {g['source_run']}   {g['relation'].replace('_', ' ')}")
        print(f"target [{g['question_id']}, {t['family_name']}, kind: {t['kind']}]: {t['target']}")
        print(f"vocabulary: {g['vocabulary']}")
        print(f"writer: {g['encoder_model']} at {g['encoder_effort']} effort "
              f"(reasoning: {e['encoder_reasoning_kind']}, {e['encoder_reasoning_tokens']} tokens reported)")
        print(f"reader: {g['decoder_model']} at {g['decoder_effort']} effort "
              f"(reasoning: {g['decoder_reasoning_kind'] or 'n/a'}, {g['decoder_reasoning_tokens'] or 'n/a'} tokens reported)")
        print(wrap(f"message as delivered ({e['clue_words']} words, {e['clue_words_struck']} struck)", e["clue_delivered"], limit=cap))
        if e["clue_raw"] and e["clue_delivered"] and e["clue_raw"].lower() != e["clue_delivered"]:
            print(wrap("message as written (before cleaning)", e["clue_raw"], limit=cap))
        print(f"outcome: {g['outcome']}")
        if e.get("note") is not None:
            print(wrap("writer's call: refusal notice returned by the provider", notes["encodings.jsonl.gz"][str(e["note"])]["text"]))
        if g["note"] != "":
            print(wrap("reader's call: refusal notice returned by the provider", notes["games.csv"][g["note"]]["text"]))
        if g["outcome"] == "played":
            print(f"guess: {r['guess']}")
            print(f"grade: {r['score']} of 3   graded by: {'exact/alias matcher' if r['grading'] == 'exact' else 'LLM judge'}")
            if r["judge_reason"]:
                print(wrap("judge's reason", r["judge_reason"], limit=cap))
            print(wrap("reader's own explanation (written after its guess)", r["explanation"], limit=cap))
        if args.reasoning:
            for role, rid in (("encoder", eid), ("decoder", gid)):
                x = reasoning.get((role, rid))
                label = f"{'writer' if role == 'encoder' else 'reader'}'s private reasoning as returned"
                print(wrap(label + (f" [{x['kind']}]" if x else ""), x["text"] if x else None, limit=None if args.long else 2500))
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
