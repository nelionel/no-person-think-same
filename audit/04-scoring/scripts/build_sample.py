"""Check 5, step 1: draw the blind re-grading sample and write the blinded file.

Usage:  python3 -B scripts/build_sample.py --repo ~/UniversalSemanticTunneling

Population: judged games (method "evaluator", outcome "played") of the main archive (15,939).
Strata: target class (word/statement/list/string) x recorded grade band (0 / 0.5-1 / 1.5-2 / 2.5 / 3)
x vocabulary (person-do-thing / thing-do-thing / bear-eat-fish). Seed 20261130.
Allocation: 20 per (class, band) cell, capped by availability; the 32 unfilled places go 4 each to the
eight largest cells. Within a cell, places go to vocabularies in proportion to population, with at
least min(2, available) for each vocabulary present.

Plus every judged read of the examples the preprint prints (main.tex and anc/): the precision and
survivorship five-reader cases, the three-body figure, the ten-word sweeps (Carbon, 4 vocabularies),
the studio scenes in anc/evidence.json, the Plato clues (50/25 words and the 614-word trial), the
Cleopatra calibration cohort (F2, ordinary-subset, calibration run) and the 45 Kimi no-CoT reads.
"Judged" = the guess does not match the target or a full-credit example under the harness normaliser.

Writes:
  data/regrade/blinded/items.md  the blinded file (target table + shuffled items: id, target id, guess)
  data/regrade/blinded/rules.md  section 2 of evals/scoring_v0.md, verbatim
  data/regrade/key.json          item id -> source, recorded grade, stratum, weights (never shown to graders)
"""
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from common import DATA, WORK, args_with_repo, grade_band, load_games, load_questions, normalise, sha256_file

SEED = 20261130
KINDS = ["word", "statement", "list", "string"]
BANDS = ["0", "0.5-1", "1.5-2", "2.5", "3"]
VERS = ["person-do-thing", "thing-do-thing", "bear-eat-fish"]
ANSWER_TYPE = {"word": "a single word or a name", "statement": "a statement (it may be false or odd)",
               "list": "a list of things, in order", "string": "a string of characters",
               "question": "a question or request"}


def allocate(pop):
    cells = {(k, b): sum(pop.get((k, b, v), 0) for v in VERS) for k in KINDS for b in BANDS}
    n = {c: min(20, cells[c]) for c in cells}
    spare = 400 - sum(n.values())
    big = sorted(cells, key=lambda c: -cells[c])[:8]
    i = 0
    while spare > 0:
        c = big[i % len(big)]
        if n[c] < cells[c]:
            n[c] += 1
            spare -= 1
        i += 1
    alloc = {}
    for (k, b), m in n.items():
        avail = {v: pop.get((k, b, v), 0) for v in VERS if pop.get((k, b, v), 0) > 0}
        if not avail:
            continue
        a = {v: min(2, avail[v]) for v in avail}
        rest = m - sum(a.values())
        tot = sum(avail.values())
        # proportional remainder (largest remainder), capped by availability
        while rest > 0:
            best = max((v for v in avail if a[v] < avail[v]),
                       key=lambda v: avail[v] / tot * m - a[v])
            a[best] += 1
            rest -= 1
        for v, x in a.items():
            alloc[(k, b, v)] = x
    return alloc


def examples(repo, qs):
    """Every read of the printed examples, as dicts with target id, guess, recorded grade, source."""
    anc = repo / "docs/preprint/anc"
    ev = json.loads((anc / "evidence.json").read_text())
    fig = json.loads((anc / "figure-evidence.json").read_text())
    rc = json.loads((anc / "reader-case.json").read_text())
    out = []
    srcfiles = {"anc/evidence.json": sha256_file(anc / "evidence.json"),
                "anc/figure-evidence.json": sha256_file(anc / "figure-evidence.json"),
                "anc/reader-case.json": sha256_file(anc / "reader-case.json")}
    for r in rc["readers"]:
        out.append(dict(qid="C3", guess=r["guess"], grade=r["score"], reader=r["model"], example="fig1-precision-10w",
                        src="anc/reader-case.json"))
    for rec in ev["short"]["five_families"]:
        if rec["question"] == "C3":
            continue   # same reads as reader-case.json
        for r in rec["reads"]:
            out.append(dict(qid=rec["question"], guess=r["guess"], grade=r["score"], reader=r["model"],
                            example=f"five-family-{rec['question']}-{rec['cap']}w", src="anc/evidence.json:short.five_families"))
    for key in ("bear", "five_word"):
        f = fig[key]
        for r in f["decodes"]:
            out.append(dict(qid="A2", guess=r["guess"], grade=r["score"], reader=r["model"], example=f"fig-threebody-{key}",
                            src="anc/figure-evidence.json:" + key))
    for vocab, rows in ev["short"]["sweeps"].items():
        for r in rows:
            out.append(dict(qid=r["id"], guess=r["guess"], grade=r["grade"], reader="google/gemini-4-carbon",
                            example=f"ten-word-sweep-{vocab}", src="anc/evidence.json:short.sweeps"))
    for key, sc in ev["studio"].items():
        if not isinstance(sc, dict) or "decodes" not in sc:
            continue
        if key == "q_threebody":
            continue   # same reads as figure-evidence bear
        for r in sc["decodes"]:
            out.append(dict(qid=sc["question"], guess=r["guess"], grade=r["score"], reader=r["model"],
                            example=f"studio-{key}", src="anc/evidence.json:studio"))
    # Plato: first-length study (Carbon) and the two extra readers, 50 and 25 words
    se = json.loads((repo / "site/review/short-encodings.json").read_text())
    srcfiles["site/review/short-encodings.json"] = sha256_file(repo / "site/review/short-encodings.json")
    for r in se["records"]:
        if r["question"] == "F1" and r["cap"] in (25, 50):
            out.append(dict(qid="F1", guess=r["guess"], grade=r["rating"]["score"], reader=r["reader"],
                            example=f"plato-{r['cap']}w", src="site/review/short-encodings.json"))
    pa = json.loads((repo / "site/review/short-followup/pdt-additional-readers.json").read_text())
    srcfiles["site/review/short-followup/pdt-additional-readers.json"] = sha256_file(repo / "site/review/short-followup/pdt-additional-readers.json")
    for rec in pa["records"]:
        if rec["question"] == "F1" and rec["id"] in ("F1-w0025", "F1-w0050"):
            for r in rec["decoder_rows"]:
                out.append(dict(qid="F1", guess=r["guess"], grade=r["rating"]["score"], reader=r["model"],
                                example=f"plato-{rec['cap']}w", src="site/review/short-followup/pdt-additional-readers.json"))
    for r in fig["plato"]["readings"]:
        out.append(dict(qid="F1", guess=r["guess"], grade=r["score"], reader=r["reader"], example="plato-614w-S6",
                        src="anc/figure-evidence.json:plato"))
    for r in ev["nocot"]["rows"]:
        out.append(dict(qid=r["id"], guess=r["guess"], grade=r["grade"], reader="moonshotai/kimi-k3.1-pro",
                        example="kimi-nocot", src="anc/evidence.json:nocot"))
    return out, srcfiles


def main():
    a = args_with_repo(__doc__).parse_args()
    repo = a.repo.expanduser().resolve()
    qs = load_questions(repo)
    G = load_games()
    J = [g for g in G if g["outcome"] == "played" and g["method"] == "evaluator"]
    pop = Counter((g["kind"], grade_band(g["score"]), g["version"]) for g in J)
    alloc = allocate(pop)
    rng = random.Random(SEED)
    by = defaultdict(list)
    for g in sorted(J, key=lambda g: (g["run"], g["game_id"])):
        by[(g["kind"], grade_band(g["score"]), g["version"])].append(g)
    items = []
    for s in sorted(alloc):
        pick = rng.sample(by[s], alloc[s])
        for g in pick:
            items.append({"set": "sample", "stratum": "|".join(s), "weight": pop[s] / alloc[s], "qid": g["qid"],
                          "guess": g["eval_guess"], "recorded": g["score"], "run": g["run"], "game_id": g["game_id"],
                          "version": g["version"], "kind": g["kind"], "enc_model": g["enc_model"], "dec_model": g["dec_model"],
                          "enc_effort": g["enc_effort"], "dec_effort": g["dec_effort"], "eval_prompt": g["eval_prompt"],
                          "eval_row": g["eval_row"], "why": g["why"]})
    # Cleopatra calibration cohort (F2, ordinary subset = thing-do-thing, calibration run): all judged reads
    for g in J:
        if g["run"] == "calibration-20261117" and g["qid"] == "F2" and g["version"] == "thing-do-thing":
            items.append({"set": "example", "example": "cleopatra-calibration-tdt", "qid": "F2", "guess": g["eval_guess"],
                          "recorded": g["score"], "run": g["run"], "game_id": g["game_id"], "version": g["version"],
                          "kind": g["kind"], "enc_model": g["enc_model"], "dec_model": g["dec_model"],
                          "enc_effort": g["enc_effort"], "dec_effort": g["dec_effort"], "eval_prompt": g["eval_prompt"],
                          "eval_row": g["eval_row"], "why": g["why"]})
    ex, srcfiles = examples(repo, qs)
    seen = set()
    n_exact_examples = 0
    for e in ex:
        q = qs[e["qid"]]
        wanted = {normalise(q["secret"])} | {normalise(x) for x in q["anchors"].get("3", [])}
        if normalise(e["guess"] or "") in wanted:
            n_exact_examples += 1
            continue          # automatic full credit: not a judged grade
        if not (e["guess"] or "").strip():
            continue
        k = (e["example"], e["qid"], e["guess"], e["reader"])
        if k in seen:
            continue
        seen.add(k)
        items.append({"set": "example", "example": e["example"], "qid": e["qid"], "guess": e["guess"],
                      "recorded": e["grade"], "reader": e["reader"], "src": e["src"],
                      "kind": q["kind"], "dec_model": e["reader"]})
    order = list(range(len(items)))
    random.Random(SEED + 1).shuffle(order)
    for pos, i in enumerate(order):
        items[i]["item_id"] = f"I{pos + 1:03d}"
    targets = sorted({it["qid"] for it in items}, key=lambda q: (q[0], int(q[1:])))
    inp = DATA / "regrade" / "blinded"
    key = DATA / "regrade"
    inp.mkdir(parents=True, exist_ok=True)
    key.mkdir(parents=True, exist_ok=True)
    lines = ["# Items to grade", "",
             "Part A lists each target: its id, the secret, what kind of answer was asked for, and example guesses at each score.",
             "Part B lists the guesses to grade, one per line, in random order: item id, target id, guess.", "",
             "## Part A: targets", ""]
    for qid in targets:
        q = qs[qid]
        lines.append(f"### Target {qid}")
        lines.append(f"- Secret: {q['secret']}")
        lines.append(f"- Answer type: {ANSWER_TYPE[q['kind']]}")
        lines.append("- Example guesses by score:")
        for s in ["3", "2.5", "2", "1.5", "1", "0.5", "0"]:
            if q["anchors"].get(s):
                lines.append(f"  - {s}: " + " | ".join(q["anchors"][s]))
        lines.append("")
    lines += ["## Part B: guesses (item_id <TAB> target_id <TAB> guess)", ""]
    for pos in range(len(items)):
        it = next(x for x in items if x["item_id"] == f"I{pos + 1:03d}")
        g = (it["guess"] or "").replace("\t", " ").replace("\n", " ")
        lines.append(f"{it['item_id']}\t{it['qid']}\t{g}")
    (inp / "items.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    sc = (repo / "evals/scoring_v0.md").read_text(encoding="utf-8")
    sec2 = sc.split("## 2. The score")[1].split("## 3. Ratings")[0]
    (inp / "rules.md").write_text("# Scoring rules (section 2 of evals/scoring_v0.md, verbatim)\n\n## 2. The score" + sec2,
                                  encoding="utf-8")
    meta = {"seed": SEED, "allocation": {"|".join(k): v for k, v in alloc.items()},
            "population": {"|".join(k): v for k, v in pop.items()}, "n_sample": sum(1 for i in items if i["set"] == "sample"),
            "n_examples": sum(1 for i in items if i["set"] == "example"), "example_reads_skipped_as_automatic": n_exact_examples,
            "example_sources_sha256": srcfiles, "items": items}
    (key / "key.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps({k: v for k, v in meta.items() if k not in ("items", "allocation", "population")}, indent=1))
    print("examples by set:", Counter(i.get("example") for i in items if i["set"] == "example"))


if __name__ == "__main__":
    main()
