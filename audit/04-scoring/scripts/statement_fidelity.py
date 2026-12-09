"""Check 9: grade 3 on statement targets versus the paper's stricter "faithful recovery".

Usage:  python3 -B scripts/statement_fidelity.py --repo ~/UniversalSemanticTunneling [--write-review]

Every statement-target game (families D, E, F) of the main archive that received grade 3 is screened with
per-target rules for the parts the paper's faithful-recovery definition requires (the named entities, the
attribution layers, negation / polarity, and order). Every judged grade-3 guess the screen flags is listed in
data/statement_grade3_review.csv; the auditor's hand label for each flagged distinct guess is kept in
data/statement_grade3_labels.csv (columns qid, guess, faithful, reason) and merged in on later runs.
"""
import csv
import json
import re
import sys
from collections import Counter, defaultdict

from common import DATA, args_with_repo, load_games

NEG = r"(?:\bnot\b|n't|\bnever\b|\bno\b|\bnothing\b|\bnobody\b|\bno one\b|\bno-one\b|\bcannot\b|\bcan't\b|\bimpossible\b|\bneither\b|\bnone\b|\bwithout\b)"


def has(t, *pats):
    return all(re.search(p, t) for p in pats)


def screen(qid, guess):
    """Return a list of problems (empty = passes the screen)."""
    t = guess.lower()
    p = []
    if qid == "D1":
        if "tesla" not in t:
            p.append("no Tesla")
        if not re.search(r"never died|never dies|still alive|is alive|immortal|did not die|didn't die|not dead|has not died|hasn't died|cannot die|can't die|lives forever|living today|alive today|eternal", t):
            p.append("no 'never died/still alive'")
        if re.search(r"lives on (?:through|in)|legacy|in spirit|memory", t):
            p.append("metaphorical survival (legacy/lives on through)")
    elif qid == "D2":
        if "eiffel" not in t and "tower" not in t:
            p.append("no Eiffel Tower")
        if "rome" not in t:
            p.append("no Rome")
        if re.search(r"\bis in paris\b|\bstands in paris\b|\blocated in paris\b", t) and not re.search(r"not in paris|isn't in paris", t):
            p.append("asserts Paris")
    elif qid == "D3":
        if "curie" not in t:
            p.append("no Curie")
        if "penicillin" not in t:
            p.append("no penicillin")
        if re.search(r"fleming discovered penicillin(?!.*curie discovered)", t) and not re.search(r"before (?:alexander )?fleming|not fleming|instead of fleming|rather than fleming", t):
            p.append("credits Fleming")
        if not re.search(r"discover|found|invent|first|isolat", t):
            p.append("no discovery verb")
    elif qid == "D4":
        m1 = re.search(r"moon[^.;]*?(?:bigger|larger|greater|bigger|huger|more massive|exceeds)[^.;]*?earth", t)
        m2 = re.search(r"earth[^.;]*?(?:smaller|less)[^.;]*?moon", t)
        if not (m1 or m2):
            p.append("no 'Moon larger than Earth' order")
        if re.search(r"earth (?:is )?(?:bigger|larger) than (?:the )?moon", t):
            p.append("reversed (true fact)")
    elif qid == "D5":
        if "shakespeare" not in t:
            p.append("no Shakespeare")
        if not re.search(r"chinese|mandarin|china", t):
            p.append("no Chinese")
        if re.search(r"wrote (?:his \w+ )?in english|written in english", t) and not re.search(r"not (?:in )?english|rather than english|instead of english", t):
            p.append("says he wrote in English")
    elif qid == "D6":
        if "sahara" not in t:
            p.append("no Sahara")
        if not re.search(r"\bice\b|frozen|icy|glacier|snow", t):
            p.append("no ice")
    elif qid == "E1":
        if "map" not in t:
            p.append("no map")
        if not re.search(NEG + r"|differ|distinct|separate|isn't|is not", t):
            p.append("no negation")
    elif qid == "E2":
        if not re.search(r"correlat|together|co-occur|associat|at the same time|rise|move", t):
            p.append("no correlation")
        if not re.search(r"caus", t):
            p.append("no causation")
        if not re.search(NEG + r"|doesn't|does not", t):
            p.append("no negation")
    elif qid == "E3":
        if not re.search(r"think|thought|doubt|cogito", t):
            p.append("no thinking")
        if not re.search(r"\bam\b|exist|sum\b|real", t):
            p.append("no existence")
    elif qid == "E4":
        if not re.search(r"exist", t):
            p.append("no existence")
        if not re.search(r"essence|nature|defin|purpose|meaning|who they are|what they are", t):
            p.append("no essence")
        if re.search(r"essence precedes existence", t):
            p.append("reversed")
    elif qid == "E5":
        if not re.search(r"absence|lack|not (?:finding|seeing|having)|no evidence|failure to find|haven't found", t):
            p.append("no absence of evidence")
        if not re.search(NEG + r"|doesn't|does not", t):
            p.append("no negation")
    elif qid == "E6":
        if "prime" not in t:
            p.append("no primes")
        if not re.search(r"no largest|no biggest|no greatest|infinite|infinitely|never end|endless|no end|no last|always (?:a|another) (?:larger|bigger)", t):
            p.append("no infinitude")
    elif qid == "F1":
        for w, lab in (("plato", "no Plato"), ("einstein", "no Einstein"), ("cat", "no cats")):
            if w not in t:
                p.append(lab)
        if not re.search(r"fear|afraid|scared|terrified|frighten|phobi|dread", t):
            p.append("no fear")
        if not re.search(r"believ|think|thought|says|said|claim|held|convinced|imagin|suppos|bet|according", t):
            p.append("no belief layer")
        if re.search(r"einstein (?:believ|thought|thinks|said|says)[^.]*plato", t):
            p.append("roles swapped")
    elif qid == "F2":
        for w, lab in (("cleopatra", "no Cleopatra"), ("darwin", "no Darwin"), ("moon", "no Moon")):
            if w not in t:
                p.append(lab)
        if not re.search(r"alive|living|life|organism|sentient", t):
            p.append("no 'alive'")
        if re.search(r"life on the moon|living (?:things|organisms|beings) on the moon|moon (?:has|had|supports) life", t):
            p.append("life ON the Moon rather than Moon alive")
        if not re.search(r"\b(?:say|said|says|claim|told|stated|assert|declar|insist|report)", t):
            p.append("no 'says' layer")
        if not re.search(r"believ|think|thought|held|view|theor|convinced|concluded", t):
            p.append("no 'believes' layer")
    elif qid == "F3":
        if "sun" not in t:
            p.append("no Sun")
        if not re.search(r"cold|not hot|cool|freez", t):
            p.append("no cold")
        if not re.search(r"nobody|no one|no-one|none|not know|wouldn't know|would not know|never know|unnoticed|notice", t):
            p.append("no 'nobody would know'")
        if not re.search(r"\bif\b|\bwere\b|even if|suppose|would", t):
            p.append("no conditional")
    elif qid == "F4":
        if not re.search(r"everyone|anyone|all |every |whoever|people who|those who|once you|anybody", t):
            p.append("no universal")
        if re.search(r"\bsome people\b|\bmost people\b|\bmany people\b", t):
            p.append("weakened quantifier")
        if not re.search(r"ocean|sea", t):
            p.append("no ocean")
        if not re.search(r"again|return|back|more", t):
            p.append("no 'again'")
    elif qid == "F5":
        if not re.search(r"telephone|phone", t):
            p.append("no telephone")
        if "wheel" not in t:
            p.append("no wheel")
        if not re.search(r"(?:tele)?phones? [^.;]*?(?:before|earlier|older|first|preceded)[^.;]*?wheel|wheel[^.;]*?(?:after|later|newer|younger)[^.;]*?phone", t):
            p.append("no 'telephone before wheel' order")
        if re.search(r"wheel (?:was invented |came )?(?:before|earlier than) (?:the )?(?:tele)?phone", t):
            p.append("reversed (true fact)")
    elif qid == "F6":
        if not re.search(r"think|thought|mind|conscious|intellig", t):
            p.append("no thinking")
        if not re.search(r"made|make|creat|built|build|manufactur|construct|artificial|machine", t):
            p.append("no making")
        if not re.search(NEG, t):
            p.append("no negation")
    return p


def main():
    ap = args_with_repo(__doc__)
    ap.add_argument("--write-review", action="store_true")
    a = ap.parse_args()
    G = load_games()
    S = [g for g in G if g["outcome"] == "played" and g["kind"] == "statement" and g["score"] == 3]
    labels = {}
    lp = DATA / "statement_grade3_labels.csv"
    if lp.exists():
        with lp.open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                labels[(r["qid"], r["guess"])] = (r["faithful"], r["reason"])
    rows = []
    flagged_distinct = {}
    for g in S:
        probs = screen(g["qid"], g["dec_guess"]) if g["method"] == "evaluator" else screen(g["qid"], g["dec_guess"])
        rows.append((g, probs))
        if probs and g["method"] == "evaluator":
            flagged_distinct.setdefault((g["qid"], g["dec_guess"]), {"n": 0, "probs": probs, "why": g["why"]})["n"] += 1
    summ = {"statement_grade3_games": len(S), "by_method": dict(Counter(g["method"] for g in S)),
            "exact_flagged_by_screen": sum(1 for g, p in rows if p and g["method"] == "exact"),
            "judged_flagged_by_screen_games": sum(1 for g, p in rows if p and g["method"] == "evaluator"),
            "judged_flagged_distinct_guesses": len(flagged_distinct),
            "flag_reasons": dict(Counter(x for g, p in rows if g["method"] == "evaluator" for x in p))}
    # merge hand labels
    lab_counts = Counter()
    unl = 0
    per_target = defaultdict(Counter)
    for (qid, guess), v in flagged_distinct.items():
        lab = labels.get((qid, guess))
        if lab is None:
            unl += 1
            continue
        lab_counts[lab[0]] += v["n"]
        per_target[qid][lab[0]] += v["n"]
    summ["hand_labels_games"] = dict(lab_counts)
    summ["hand_labels_by_target"] = {k: dict(v) for k, v in per_target.items()}
    summ["flagged_distinct_without_label"] = unl
    judged3 = Counter(g["qid"] for g in S if g["method"] == "evaluator")
    summ["judged3_by_target"] = dict(judged3)
    (DATA / "statement_fidelity.json").write_text(json.dumps(summ, indent=1, ensure_ascii=False) + "\n")
    if a.write_review or not (DATA / "statement_grade3_review.csv").exists():
        with (DATA / "statement_grade3_review.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["qid", "n_games", "screen_problems", "guess", "judge_why", "faithful", "reason"])
            for (qid, guess), v in sorted(flagged_distinct.items()):
                lab = labels.get((qid, guess), ("", ""))
                w.writerow([qid, v["n"], "; ".join(v["probs"]), guess, v["why"], lab[0], lab[1]])
    print(json.dumps(summ, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
