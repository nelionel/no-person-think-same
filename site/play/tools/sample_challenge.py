"""Draw the fixed sample of the human test from the shipped recorded messages.

    python3 -B site/play/tools/sample_challenge.py            (reads site/data/recorded and site/data/charts.json, writes site/play/data)

SELECTION RULE (also written into each output file)
Population: every recorded message shipped in site/data/recorded/ that
  (1) is in one of the five offered vocabularies,
  (2) has 1 to 100 words after cleaning (the cleaner's own count, struck words included),
  (3) was written through a provider API (the one browser-written, tool-assisted message is excluded),
  (4) has at least one model reading made under the standard reader prompt for exactly that message
      (true of every shipped message: build_recorded.py ships no other),
  (5) is not for an exact string (the page does not ask a person to type random characters), and
  (6) is not for a secret that the page prints as an example in its first plot (example_id in site/data/charts.json).
No model outcome (guess, grade, refusal) is used anywhere in the population or the draw.
One message per secret: the page tells a visitor the secret after each guess, so a second message for the same
  secret would no longer test reading.
Strata: vocabulary (5) x message length band (1-15, 16-40, 41-100 words) = 15 strata.
Draw: the 15 strata are put in a random order. The draw goes round them in that order, again and again. At each
  stratum it takes one message, uniformly at random, among the stratum's messages whose secret has not been taken
  yet; a stratum with none left is passed over. The draw ends when every secret in the population has a message.
Sets: the first 8 messages drawn are the quick set, the others the standard set. The page serves them in that order.
Randomness: one random.Random seeded with the string SEED below, used in that fixed order, so the sample is reproducible.
Each item records its stratum, the stratum's size, its place in the draw, and every recorded model reading with its grade.
"""
import argparse
import base64
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

PLAY = Path(__file__).resolve().parent.parent
SEED = "ust-human-challenge-v2"
VOCABS = ["person-do-thing", "thing-do-thing", "bear-eat-fish-v1", "gen-z-v2", "brain-fuck-v1"]
BANDS = [(1, 15), (16, 40), (41, 100)]
QUICK = 8


def band_of(words: int):
    for i, (lo, hi) in enumerate(BANDS):
        if lo <= words <= hi:
            return i
    return None


def secret_id(c: dict) -> str:
    return json.loads(base64.b64decode(c["answer"]))["question_id"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--recorded", default=str(PLAY.parent / "data" / "recorded"))
    ap.add_argument("--charts", default=str(PLAY.parent / "data" / "charts.json"))
    ap.add_argument("--out", default=str(PLAY / "data"))
    args = ap.parse_args()
    rec = Path(args.recorded)
    index = json.loads((rec / "index.json").read_text(encoding="utf-8"))
    printed = sorted(r["example_id"] for r in json.loads(Path(args.charts).read_text(encoding="utf-8"))["families"]["rows"])
    population = []
    file_sha = {}
    for v in VOCABS:
        path = rec / f"{v}.json"
        raw = path.read_bytes()
        file_sha[path.name] = hashlib.sha256(raw).hexdigest()
        for c in json.loads(raw)["clues"]:
            w = c["counts"]["words"]
            if band_of(w) is None or c.get("writer_tool_assisted") or not c["readings"]:
                continue
            if c["kind"] == "string" or secret_id(c) in printed:
                continue
            population.append(c)
    strata = defaultdict(list)
    for c in population:
        strata[(c["vocabulary"], band_of(c["counts"]["words"]))].append(c)
    keys = [(v, b) for v in VOCABS for b in range(len(BANDS))]
    for k in keys:
        if not strata[k]:
            raise SystemExit(f"empty stratum {k}: the rule cannot be applied")
        strata[k].sort(key=lambda c: c["id"])
    rng = random.Random(SEED)
    order = keys[:]
    rng.shuffle(order)
    used, drawn = set(), []
    moved = True
    while moved:
        moved = False
        for k in order:
            pool = [c for c in strata[k] if secret_id(c) not in used]
            if pool:
                c = rng.choice(pool)
                used.add(secret_id(c))
                drawn.append((k, c))
                moved = True
    if used != {secret_id(c) for c in population}:
        raise SystemExit("the draw ended before every secret had a message")
    items = []
    for n, (k, c) in enumerate(drawn, 1):
        items.append({
            "clue_id": c["id"], "vocabulary": c["vocabulary"], "kind": c["kind"], "kind_hint": c["kind_hint"],
            "clue": c["clue"], "words": c["counts"]["words"], "study": c["study"], "writer": c["writer"],
            "word_cap": c["word_cap"], "draw_order": n,
            "stratum": {"vocabulary": k[0], "length_band": f"{BANDS[k[1]][0]}-{BANDS[k[1]][1]}", "population": len(strata[k])},
            "answer": c["answer"],
            "readings": [{"reader": r["reader"], "effort": r["effort"], "state": r["state"], "guess": r["guess"],
                          "grade": r["grade"], "method": r["method"]} for r in c["readings"]],
            "models_full_credit": sum(1 for r in c["readings"] if r["grade"] == 3), "models_n": len(c["readings"]),
        })
    sets = {"quick": items[:QUICK], "standard": items[QUICK:]}
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    rule = __doc__.split("SELECTION RULE (also written into each output file)\n", 1)[1].strip()
    for name, part in sets.items():
        body = {"format": "ust-human-challenge-v2", "set": name, "seed": SEED, "selection_rule": rule,
                "population_size": len(population), "secrets_in_population": len(used), "secrets_left_out_as_plot_examples": printed,
                "strata": {f"{v}|{BANDS[b][0]}-{BANDS[b][1]}": len(strata[(v, b)]) for v, b in keys},
                "stratum_order": [f"{v}|{BANDS[b][0]}-{BANDS[b][1]}" for v, b in order],
                "source_files_sha256": file_sha, "recorded_index_built_by": index.get("built_by"),
                "items": part}
        text = json.dumps(body, ensure_ascii=False, indent=1) + "\n"
        (out / f"challenge-{name}.json").write_text(text, encoding="utf-8")
        print(f"{name}: {len(part)} items, sha256 {hashlib.sha256(text.encode()).hexdigest()[:16]}, "
              f"by vocabulary {dict(Counter(i['vocabulary'] for i in part))}, "
              f"by band {dict(Counter(i['stratum']['length_band'] for i in part))}")
    print("population", len(population), "messages for", len(used), "secrets;", "left out as plot examples:", printed)


if __name__ == "__main__":
    main()
