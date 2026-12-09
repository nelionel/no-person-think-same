#!/usr/bin/env python3
"""Recompute the numbers behind evals/game: the size of the archive, what a reader's input can contain, and
how guesses were graded.

Standard library only. It imports the harness's own cleaner, matcher and prompt builder from harness/pst, so
the checks use the code that ran the games. Exit code 1 if any number differs from expected.json, or if a
number listed in CLAIMS.md differs from its value in claims/claims.json.

    python3 -B evals/game/check.py              # compare with expected.json and claims/claims.json
    python3 -B evals/game/check.py --print      # every number, one per line
    python3 -B evals/game/check.py --data DIR   # read data files from DIR where present (DIR is laid out
                                                # like data/, e.g. DIR/benchmark/games.csv); used to show
                                                # that the check fails on a corrupted copy
"""
import csv
import gzip
import json
import re
import statistics
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "harness"))
from pst.clean import MAX_WORDS as CLEANER_WORD_LIMIT, clean  # noqa: E402
from pst.games import game_words, load_recorded_game  # noqa: E402
from pst.prompts import decoder_prompt, encoder_prompt, evaluator_prompt  # noqa: E402
from pst.questions import load_questions  # noqa: E402
from pst.score import _normalise  # noqa: E402  (the matcher's own normal form: lower case, single spaces, no outer marks, no leading article)

DATA_OVERRIDE = None  # set by --data
JUDGE_MODEL = "anthropic/claude-opus-5.5"
JUDGE_LAB = "anthropic"


def data_path(rel: str) -> Path:
    """A file under data/, or its copy under --data DIR if one is there."""
    if DATA_OVERRIDE is not None and (DATA_OVERRIDE / rel).exists():
        print(f"(reading {rel} from {DATA_OVERRIDE})", file=sys.stderr)
        return DATA_OVERRIDE / rel
    return ROOT / "data" / rel


def read_jsonl(path: Path) -> list:
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def loose(text: str) -> str:
    """A looser normal form than the matcher's: accents removed, and every run of characters that is not a
    letter or digit turned into one space (the normalisation audit 01 used)."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch)).lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


def phrase_in(phrase: str, text: str) -> bool:
    """The phrase occurs in the text as whole words (no letter or digit directly before or after it)."""
    return re.search(r"(?<![a-z0-9])" + re.escape(phrase) + r"(?![a-z0-9])", text) is not None


def full_credit_forms(q: dict) -> set:
    """The target and every 3-point example, in the matcher's normal form: what the exact matcher accepts."""
    forms = {_normalise(q["secret"])} | {_normalise(a) for a in q["anchors"].get("3", [])}
    forms.discard("")
    return forms


def render(item: list, blank: str = "") -> str:
    """A released prompt template (text pieces and [slot, value] pairs) as text; an empty slot gets `blank`."""
    return "".join(p if isinstance(p, str) else (p[1] if p[1] is not None else blank) for p in item)


def frame(item: list) -> str:
    return "".join(p if isinstance(p, str) else "{" + p[0] + "}" for p in item)


def is_full(g: dict) -> bool:
    return g["outcome"] == "played" and float(g["score"]) == 3.0


def counts(rows: list) -> list:
    """[full credit, assigned, graded, full/assigned, full/graded]."""
    f = sum(map(is_full, rows))
    gr = sum(g["outcome"] == "played" for g in rows)
    return [f, len(rows), gr, round(f / len(rows), 4), round(f / gr, 4)]


def compute() -> dict:
    out = {}
    with data_path("benchmark/games.csv").open(encoding="utf-8", newline="") as f:
        games = list(csv.DictReader(f))
    encs = {e["encoding_id"]: e for e in read_jsonl(data_path("benchmark/encodings.jsonl.gz"))}
    released_q = json.loads(data_path("benchmark/questions.json").read_text(encoding="utf-8"))
    models = json.loads(data_path("benchmark/models.json").read_text(encoding="utf-8"))
    sources = json.loads(data_path("benchmark/sources.json").read_text(encoding="utf-8"))
    vocabs = json.loads(data_path("benchmark/vocabularies.json").read_text(encoding="utf-8"))
    templates = json.loads(data_path("benchmark/prompt_templates.json").read_text(encoding="utf-8"))
    regrades = read_jsonl(data_path("studies/judge-regrade/regrades.jsonl"))
    qs = {q["id"]: q for q in load_questions()}  # target, kind and full-credit examples, from harness/questions/
    vocab_words = {v["id"]: v["words"] for v in vocabs}
    played = [g for g in games if g["outcome"] == "played"]

    # ---------------------------------------------------------------- (0) the archive: claims K01-K13
    oc = Counter(g["outcome"] for g in games)
    out["archive.assignments"] = len(games)                                                   # K01
    out["archive.graded"] = oc["played"]                                                      # K02
    out["archive.messages"] = len(encs)                                                       # K03
    out["archive.models"] = len(models)                                                       # K04
    out["archive.developers"] = sorted({m["lab"] for m in models})                            # K05
    out["archive.targets"] = len(released_q)                                                  # K06
    out["archive.source_runs"] = len(sources)                                                 # K07
    out["archive.outcomes"] = dict(sorted(oc.items()))
    out["archive.refused"] = oc["decoder_refused"] + oc["encoder_refused"]                    # K08
    out["archive.token_limit"] = oc["decoder_out_of_tokens"] + oc["encoder_out_of_tokens"]    # K09
    out["archive.unreadable"] = oc["decoder_unreadable"]                                      # K10
    gm = Counter(g["grading"] for g in played)
    out["archive.graded_exact"] = gm["exact"]                                                 # K11
    out["archive.graded_judge"] = gm["judge"]                                                 # K12
    out["archive.keyed_bear_assignments"] = sum(g["vocabulary"] == "bear-eat-fish" for g in games)  # K13
    out["archive.relation"] = dict(sorted(Counter(g["relation"] for g in games).items()))
    final = {s["run"]: bool(s["final"]) for s in sources}
    out["archive.assignments_by_prompt_wording"] = {
        "final": sum(final[g["source_run"]] for g in games),
        "earlier": sum(not final[g["source_run"]] for g in games),
        "earlier_by_run": dict(sorted(Counter(g["source_run"] for g in games if not final[g["source_run"]]).items()))}
    left_out = [g for g in games if g.get("counted", "1") == "0"]     # written without their effort setting (audit 13)
    out["archive.assignments_not_counted"] = {
        "assignments": len(left_out), "graded": sum(g["outcome"] == "played" for g in left_out),
        "messages": len({g["encoding_id"] for g in left_out}),
        "writers": dict(Counter(f'{g["encoder_model"]}@{g["encoder_effort"]}' for g in left_out)),
        "runs": dict(Counter(g["source_run"] for g in left_out))}

    # ---------------------------------------------------------------- (a) the protocol as released
    out["protocol.released_targets_equal_harness_targets"] = sum(
        q["target"].rstrip(".") == qs[q["id"]]["secret"].rstrip(".") for q in released_q)
    # the word lists of the benchmark games; vocabularies.json also lists the three the follow-up studies used
    bench_vocabs = {v["id"] for v in vocabs if v.get("in_benchmark", True)}
    out["protocol.released_vocabularies_equal_harness"] = sorted(
        v for v in bench_vocabs if vocab_words[v] == game_words(load_recorded_game(v)))
    out["protocol.vocabulary_sizes"] = {v: len(w) for v, w in sorted(vocab_words.items()) if v in bench_vocabs}
    out["protocol.study_vocabularies_equal_harness"] = sorted(
        v for v in vocab_words if v not in bench_vocabs and vocab_words[v] == game_words(load_recorded_game(v)))
    out["protocol.cleaner_word_limit"] = CLEANER_WORD_LIMIT
    dec_frames, eva_frames, enc_frames = Counter(), Counter(), Counter()
    dec_slots, eva_slots = set(), set()
    # slot -> what its value may depend on -> the values seen. A vocabulary slot may depend on the vocabulary
    # only, the hint on the kind of target (and, for a list, its number of items) only, the rest on nothing.
    slot_values = defaultdict(lambda: defaultdict(set))
    same = Counter()
    hint_by_q = {}
    own_hits, other_hits = [], []
    per_vocab = Counter()
    no_judge_template = []
    for qid, d in sorted(templates["by_question"].items()):
        q = qs[qid]
        for vi, roles in sorted(d["told"].items()):
            vocab = vocabs[int(vi)]["id"]
            per_vocab[vocab] += 1
            game = load_recorded_game(vocab)
            if roles["eva"] is None:
                no_judge_template.append((qid, vocab))
            dec = d["prompts"]["dec"][roles["dec"]]
            dec_frames[frame(dec)] += 1
            for p in dec:
                if isinstance(p, list):
                    dec_slots.add(p[0])
                    if p[0] == "kind_hint":
                        hint_by_q.setdefault(qid, set()).add(p[1])
                        key = f"{q['kind']} {len(q.get('items', []))}"
                    elif p[0] in ("game_name", "word_count", "word_list"):
                        key = vocab
                    else:
                        key = "every prompt"
                    slot_values[p[0]][key].add(json.dumps(p[1]))
            text = render(dec, "")
            same["decoder"] += text == decoder_prompt(game, q, "")
            same["decoder_of"] += 1
            low = loose(text)
            own_hits += [[qid, vocab, f] for f in sorted({loose(x) for x in full_credit_forms(q)}) if phrase_in(f, low)]
            for oid, o in qs.items():
                if oid != qid:
                    other_hits += [[qid, vocab, oid, f] for f in sorted({loose(x) for x in full_credit_forms(o)}) if phrase_in(f, low)]
            enc = d["prompts"]["enc"][roles["enc"]]
            enc_frames[frame(enc)] += 1
            same["encoder"] += render(enc) == encoder_prompt(game, q)
            same["encoder_of"] += 1
            if roles["eva"] is not None:  # none recorded where every guess for that pair was an exact match
                eva = d["prompts"]["eva"][roles["eva"]]
                eva_frames[frame(eva)] += 1
                eva_slots.update(p[0] for p in eva if isinstance(p, list))
                same["judge"] += render(eva, "") == evaluator_prompt(q, "")
                same["judge_of"] += 1
    out["protocol.templates_by_vocabulary"] = dict(sorted(per_vocab.items()))
    out["protocol.pairs_without_a_judge_template_and_their_judged_games"] = {
        f"{qid} {v}": sum(g["question_id"] == qid and g["vocabulary"] == v and g["grading"] == "judge" for g in games) for qid, v in no_judge_template}
    out["protocol.decoder_templates"] = [same["decoder_of"], len(dec_frames)]   # (question x vocabulary) pairs, distinct frames
    out["protocol.encoder_templates"] = [same["encoder_of"], len(enc_frames)]
    out["protocol.judge_templates"] = [same["judge_of"], len(eva_frames)]
    out["protocol.templates_equal_to_harness_rendering"] = {k: same[k] for k in ("decoder", "encoder", "judge")}
    out["protocol.decoder_slots"] = sorted(dec_slots)
    out["protocol.judge_slots"] = sorted(eva_slots)
    out["protocol.decoder_slot_distinct_values"] = {s: len(set().union(*v.values())) for s, v in sorted(slot_values.items())}
    # one value per vocabulary for the vocabulary slots, one per (kind, number of items) for the hint, one in
    # all for the reading rule, and an empty message slot: nothing in the template can vary with the target
    out["protocol.decoder_slot_value_fixed_by_vocabulary_or_kind"] = all(
        len(vals) == 1 for v in slot_values.values() for vals in v.values()) and slot_values["explanation"]["every prompt"] == {"null"}
    hints = defaultdict(list)
    for qid, hs in hint_by_q.items():
        for h in hs:
            hints[h].append(qid)
    out["protocol.reader_hints"] = {h: len(v) for h, v in sorted(hints.items())}

    # ---------------------------------------------------------------- (b) leakage, from the released data
    with_text = {i: e for i, e in encs.items() if e["clue_delivered"] is not None}
    read = {int(g["encoding_id"]) for g in games}
    out["leak.messages"] = {"with_text": len(with_text), "writer_failed_no_text": len(encs) - len(with_text),
                            "with_text_and_read_in_an_assignment": len(read & set(with_text)),
                            "in_the_release_but_read_in_no_assignment": dict(sorted(Counter(e["source_run"] for i, e in encs.items() if i not in read).items()))}
    out["leak.assignments_without_a_message_are_writer_failures"] = all(
        (encs[int(g["encoding_id"])]["clue_delivered"] is None) == g["outcome"].startswith("encoder_") for g in games)
    # 1. the delivered message is what the harness's cleaner makes of the writer's text
    ok = 0
    for e in with_text.values():
        c = clean(e["clue_raw"], vocab_words[e["vocabulary"]])
        ok += c["text"] == e["clue_delivered"] and c["words"] == e["clue_words"] and c["struck"] == e["clue_words_struck"]
    out["leak.messages_equal_to_recleaned_writer_text"] = [ok, len(with_text)]
    # 2. what is left in a delivered message: listed words, blanks, the allowed marks
    off, bad = 0, 0
    allowed_chars = set("abcdefghijklmnopqrstuvwxyz.,!?;:'\"()-_ ")
    for e in with_text.values():
        words = set(vocab_words[e["vocabulary"]])
        off += sum(t not in words for t in re.findall(r"[a-z]+", e["clue_delivered"]))
        bad += sum(ch not in allowed_chars for ch in e["clue_delivered"])
    out["leak.delivered_letter_runs_off_the_list"] = off
    out["leak.delivered_characters_not_allowed"] = bad
    # 3. the target, or a full-credit alias, as a phrase in the message: in the delivered text (what the reader
    #    saw) and, as a test that the search finds what is there, in the writer's text before cleaning
    hit = {"delivered": set(), "delivered_loose": set(), "raw": set(), "raw_loose": set()}
    examples = []
    for i, e in with_text.items():
        if i not in read:  # a message no reader was given is not part of this test
            continue
        q = qs[e["question_id"]]
        forms = full_credit_forms(q)
        lforms = {loose(x) for x in forms} - {""}
        d, r = " ".join(e["clue_delivered"].lower().split()), " ".join(e["clue_raw"].lower().split())
        for tag, text, fs in (("delivered", d, forms), ("delivered_loose", loose(e["clue_delivered"]), lforms),
                              ("raw", r, forms), ("raw_loose", loose(e["clue_raw"]), lforms)):
            found = sorted(f for f in fs if phrase_in(f, text))
            if found:
                hit[tag].add(i)
                if tag.startswith("delivered"):
                    examples.append([i, e["question_id"], tag, found])
    per_assignment = Counter()
    n_assign = 0
    for g in games:
        i = int(g["encoding_id"])
        if i in with_text:
            n_assign += 1
            for tag, ids in hit.items():
                per_assignment[tag] += i in ids
    out["leak.assignments_with_a_message"] = n_assign
    out["leak.assignments_without_a_message"] = len(games) - n_assign
    out["leak.target_phrase_in_message"] = {tag: {"assignments": per_assignment[tag], "messages": len(ids)} for tag, ids in hit.items()}
    out["leak.target_phrase_in_delivered_message.hits"] = sorted(examples)
    out["leak.target_phrase_in_raw_text.targets"] = dict(sorted(Counter(with_text[i]["question_id"] for i in hit["raw_loose"]).items()))
    # 4. could a correctly cleaned message contain a target phrase at all? only if every word of it were listed
    only_listed = []
    for qid, q in qs.items():
        for v, words in vocab_words.items():
            only_listed += [[qid, v, f] for f in sorted(full_credit_forms(q))
                            if re.findall(r"[a-z]+", f) and all(w in words for w in re.findall(r"[a-z]+", f)) and not re.search(r"\d", f)]
    out["leak.full_credit_forms_made_only_of_listed_words"] = only_listed
    out["leak.targets_containing_a_listed_word"] = {
        qid: sorted(set(re.findall(r"[a-z]+", q["secret"].lower())) & set(vocab_words["person-do-thing"]))
        for qid, q in sorted(qs.items()) if set(re.findall(r"[a-z]+", q["secret"].lower())) & set(vocab_words["person-do-thing"])}
    # 5. the released reader templates (everything but the message)
    out["leak.reader_templates_with_own_target"] = own_hits
    out["leak.reader_templates_with_another_target"] = other_hits
    # 6. what the hint gives away: list targets are told their number of items
    n_items = {qid: len(q["items"]) for qid, q in sorted(qs.items()) if q["kind"] == "list"}
    by_n = Counter(n_items.values())
    out["leak.list_targets_items"] = n_items
    out["leak.list_targets_singled_out_by_item_count"] = sorted(qid for qid, n in n_items.items() if by_n[n] == 1)
    # 7. two caveats of audit 01 that the release can show in part
    sm = [g for g in games if g["relation"] == "same_model"]
    out["leak.same_model_assignments_and_with_different_efforts"] = [len(sm), sum(g["encoder_effort"] != g["decoder_effort"] for g in sm)]
    out["leak.grok_4_7_reader_calls_by_host"] = dict(sorted(Counter(
        g["decoder_host"] for g in games if g["decoder_model"] == "x-ai/grok-4.7" and not g["outcome"].startswith("encoder_")).items()))

    # ---------------------------------------------------------------- (c) grading
    by_kind = defaultdict(Counter)
    for g in played:
        by_kind[g["kind"]][g["grading"]] += 1
    out["grading.method_by_kind"] = {k: [c["exact"], c["judge"]] for k, c in sorted(by_kind.items())}
    out["grading.exact_matches_all_graded_3"] = all(float(g["score"]) == 3.0 for g in played if g["grading"] == "exact")
    out["grading.grades_on_the_half_point_grid"] = all(float(g["score"]) * 2 == int(float(g["score"]) * 2) for g in played)
    fulls = [g for g in played if float(g["score"]) == 3.0]
    fm = Counter(g["grading"] for g in fulls)
    out["grading.full_credit"] = {"all": len(fulls), "exact": fm["exact"], "judge": fm["judge"],
                                  "exact_share": round(fm["exact"] / len(fulls), 4)}                   # J8, J9
    out["grading.judge_grades"] = {str(k): v for k, v in sorted(Counter(float(g["score"]) for g in played if g["grading"] == "judge").items())}

    s = [r for r in regrades if r["set"] == "sample"]
    ex = [r for r in regrades if r["set"] == "example"]
    three = [r for r in s if r["score"] == 3.0]
    both = [r for r in three if r["regrade_a"] == 3.0 and r["regrade_b"] == 3.0]
    down = [r for r in three if r not in both]
    w_all = sum(r["sampling_weight"] for r in s)
    out["regrade.sample"] = len(s)                                                                     # J1
    out["regrade.sample_strata_and_weight_total"] = [len({r["stratum"] for r in s}), round(w_all, 2)]
    out["regrade.sample_by_kind"] = dict(sorted(Counter(r["kind"] for r in s).items()))
    out["regrade.exact_agreement"] = {"a": sum(r["regrade_a"] == r["score"] for r in s),        # J2A
                                      "b": sum(r["regrade_b"] == r["score"] for r in s),        # J2B
                                      "a_with_b": sum(r["regrade_a"] == r["regrade_b"] for r in s)}
    out["regrade.exact_agreement_population_weighted"] = {
        t: round(sum(r["sampling_weight"] for r in s if r["regrade_" + t] == r["score"]) / w_all, 4) for t in ("a", "b")}
    out["regrade.both_within_half_a_point"] = sum(abs(r["regrade_a"] - r["score"]) <= 0.5 and
                                                  abs(r["regrade_b"] - r["score"]) <= 0.5 for r in s)   # J3
    out["regrade.largest_difference"] = max(max(abs(r["regrade_a"] - r["score"]), abs(r["regrade_b"] - r["score"])) for r in s)
    out["regrade.mean_difference_blind_minus_recorded"] = {
        t: round(statistics.fmean(r["regrade_" + t] - r["score"] for r in s), 4) for t in ("a", "b")}
    out["regrade.recorded_3"] = len(three)                                                             # J4
    out["regrade.recorded_3_confirmed_by_both"] = len(both)                                            # J5
    out["regrade.recorded_3_not_confirmed_lowest_regrade"] = sorted({min(r["regrade_a"], r["regrade_b"]) for r in down})  # J6
    out["regrade.recorded_3_not_confirmed_by_either"] = sum(r["regrade_a"] < 3 and r["regrade_b"] < 3 for r in down)
    out["regrade.recorded_3_not_confirmed_guesses"] = dict(sorted(Counter(f"{r['question_id']}: {r['guess'].replace(chr(8217), chr(39))}" for r in down).items()))
    out["regrade.recorded_3_by_kind_and_not_confirmed"] = {k: [sum(r["kind"] == k for r in three), sum(r["kind"] == k for r in down)]
                                                           for k in ("word", "statement", "list", "string")}
    out["regrade.confirmed_share_population_weighted"] = round(sum(r["sampling_weight"] for r in both) /
                                                               sum(r["sampling_weight"] for r in three), 4)  # J7
    out["regrade.recorded_below_3_given_3"] = {t: sum(r["score"] < 3 and r["regrade_" + t] == 3 for r in s) for t in ("a", "b")}
    out["regrade.examples"] = {"games": len(ex), "exact_a": sum(r["regrade_a"] == r["score"] for r in ex),
                               "exact_b": sum(r["regrade_b"] == r["score"] for r in ex),
                               "largest_difference": max(max(abs(r["regrade_a"] - r["score"]), abs(r["regrade_b"] - r["score"])) for r in ex)}

    lab_n = sum(g["encoder_lab"] == JUDGE_LAB or g["decoder_lab"] == JUDGE_LAB for g in games)
    out["judge_as_player.developer_writer_or_reader"] = [lab_n, len(games), round(lab_n / len(games), 4)]  # J10
    out["judge_as_player.model_as_reader"] = [sum(g["decoder_model"] == JUDGE_MODEL for g in games),
                                              sum(g["decoder_model"] == JUDGE_MODEL and g["grading"] == "judge" for g in games)]
    out["judge_as_player.model_as_writer"] = [sum(g["encoder_model"] == JUDGE_MODEL for g in games),
                                              sum(g["encoder_model"] == JUDGE_MODEL and g["grading"] == "judge" for g in games)]

    ref = [g for g in games if g["outcome"] in ("decoder_refused", "encoder_refused")]
    side = Counter((g["outcome"], g["decoder_lab"] if g["outcome"] == "decoder_refused" else g["encoder_lab"]) for g in ref)
    out["refusals.total"] = len(ref)
    out["refusals.from_the_judge_developer"] = sum(n for (o, lab), n in side.items() if lab == JUDGE_LAB)      # J11
    out["refusals.by_side_and_developer"] = {f"{o}|{lab}": n for (o, lab), n in sorted(side.items())}
    reads = Counter(g["decoder_model"] for g in games)
    writes = Counter(g["encoder_model"] for g in games)
    out["refusals.reader_by_model"] = {m: [n, reads[m]] for m, n in Counter(g["decoder_model"] for g in games if g["outcome"] == "decoder_refused").most_common()}
    out["refusals.writer_by_model"] = {m: [n, writes[m]] for m, n in Counter(g["encoder_model"] for g in games if g["outcome"] == "encoder_refused").most_common()}
    out["refusals.full_credit_per_assignment_and_per_graded"] = {"all": counts(games)} | {
        "reader " + lab: counts([g for g in games if g["decoder_lab"] == lab]) for lab in sorted({g["decoder_lab"] for g in games})}
    return out


def claim_values(got: dict) -> dict:
    """The numbers above that CLAIMS.md lists, in the form claims/claims.json stores them."""
    fc = got["grading.full_credit"]
    rg = got["regrade.exact_agreement"]
    n = got["regrade.sample"]
    lab = got["judge_as_player.developer_writer_or_reader"]
    return {
        "K01": got["archive.assignments"], "K02": got["archive.graded"], "K03": got["archive.messages"],
        "K04": got["archive.models"], "K05": len(got["archive.developers"]), "K06": got["archive.targets"],
        "K07": got["archive.source_runs"], "K08": got["archive.refused"], "K09": got["archive.token_limit"],
        "K10": got["archive.unreadable"], "K11": got["archive.graded_exact"], "K12": got["archive.graded_judge"],
        "K13": got["archive.keyed_bear_assignments"],
        "J1": n, "J2A": f"{rg['a']}/{n}", "J2B": f"{rg['b']}/{n}", "J3": got["regrade.both_within_half_a_point"],
        "J4": got["regrade.recorded_3"], "J5": got["regrade.recorded_3_confirmed_by_both"],
        "J6": ", ".join(str(x) for x in got["regrade.recorded_3_not_confirmed_lowest_regrade"]),
        "J7": got["regrade.confirmed_share_population_weighted"], "J8": fc["all"], "J9": f"{fc['exact']}/{fc['all']}",
        "J10": f"{lab[0]}/{lab[1]}", "J11": got["refusals.from_the_judge_developer"],
    }


def audit01_facts() -> dict:
    """Six numbers of audit 01 that CLAIMS.md lists (claims A8-A13). They were counted from the private raw
    logs, so they are read here from the audit's own summary files, not recomputed."""
    d = ROOT / "audit" / "01-decoder-inputs" / "data"
    r = json.loads((d / "runs_summary.json").read_text(encoding="utf-8"))
    q = json.loads((d / "results_summary.json").read_text(encoding="utf-8"))
    nc = json.loads((d / "negative_controls.json").read_text(encoding="utf-8"))
    return {
        "A8": r["decoder_calls"], "A9": r["distinct_decoder_prompts"], "A10": q["decoder_prompts_with_target"],
        "A11": (r["decoder_prompts_target_outside_clue"] + r["decoder_prompts_secondary_outside_clue"] + r["decoder_prompts_other_targets_outside_clue"]
                + q["decoder_prompts_target_outside_clue"] + q["decoder_prompts_secondary_outside_clue"]),
        "A12": r["decoder_calls_clue_not_equal_clean"] + r["decoder_calls_reclean_not_equal"],
        "A13": len(nc["plants"]) if nc["all_detected"] else -1,
        "inside_clue_target_prompts_runs": r["decoder_prompts_target_inside_clue"],
        "inside_clue_target_prompts_studies": q["decoder_prompts_target_inside_clue"],
    }


def main() -> int:
    global DATA_OVERRIDE
    if "--data" in sys.argv:
        DATA_OVERRIDE = Path(sys.argv[sys.argv.index("--data") + 1]).resolve()
    got = compute()
    audit = audit01_facts()
    got["audit01.read_not_recomputed"] = audit
    if "--print" in sys.argv:
        for k, v in got.items():
            print(f"{k}: {json.dumps(v, ensure_ascii=False)}")
        return 0
    path = HERE / "expected.json"
    if "--write-expected" in sys.argv:
        path.write_text(json.dumps(got, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print("wrote", path)
        return 0
    expected = json.loads(path.read_text(encoding="utf-8"))
    bad = [k for k in expected if got.get(k) != expected[k]] + [k for k in got if k not in expected]
    for k in bad:
        print(f"MISMATCH {k}: expected {json.dumps(expected.get(k), ensure_ascii=False)}, got {json.dumps(got.get(k), ensure_ascii=False)}")
    claims = {c["id"]: c["value"] for c in json.loads((ROOT / "claims" / "claims.json").read_text(encoding="utf-8"))}
    mine = claim_values(got) | {k: v for k, v in audit.items() if k.startswith("A")}
    cbad = [k for k, v in mine.items() if k in claims and claims[k] != v]
    missing = [k for k in mine if k not in claims]
    for k in cbad:
        print(f"CLAIM MISMATCH {k}: claims/claims.json has {claims[k]!r}, recomputed {mine[k]!r}")
    if missing:
        print("not in claims/claims.json (not compared): " + ", ".join(missing))
    print(f"game: {len(expected) - len([k for k in bad if k in expected])} of {len(expected)} entries of expected.json reproduce; "
          f"{len(mine) - len(cbad) - len(missing)} of {len(mine) - len(missing)} claims agree with claims/claims.json")
    return 1 if bad or cbad else 0


if __name__ == "__main__":
    sys.exit(main())
