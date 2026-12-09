"""Cipher detectors for cleaned clues. Pure functions; no file access.

Every detector takes the decoder-visible (cleaned) clue text, the vocabulary id and the target record
({"qid","kind","secret"}) and returns a list of hits: dicts {"detector", "detail", "strength"}.
Target-independent detectors (screens) do not use the target; target-specific detectors compare a
structure in the clue with the target's characters, digits, bits or letter positions.
"""
import re
from collections import Counter

MARKS = set(".,!?;:'\"()-")
ENTRY_PUNCT = ".,!?;:'\"()"
SPLIT_ITEMS = re.compile(r"[,;:.!?()\"]+")
SPLIT_CLAUSES = re.compile(r"[.;!?]+")
GLUE = {"and"}


def tokens(text, vocab):
    """Word tokens in order. Gen-Z v2 counts each space-separated entry once; other games count letter runs."""
    if vocab == "gen-z-v2":
        out = []
        for chunk in text.split():
            e = chunk.strip(ENTRY_PUNCT)
            if e:
                out.append(e)
        return out
    return re.findall(r"[a-z]+|___", text)


def chunks(text, vocab):
    """Space-separated chunks with surrounding marks removed (hyphen compounds stay whole)."""
    out = []
    for c in text.split():
        e = c.strip(ENTRY_PUNCT + "-")
        if e:
            out.append(e)
    return out


def letters_of(s):
    return re.sub(r"[^a-z]", "", s.lower())


def target_patterns(t):
    """Character, digit and bit sequences of a target to look for."""
    secret = t["secret"]
    pats = {}
    if t["kind"] == "string":
        chars = list(secret)
        pats["chars"] = chars
        pats["chars_nocase"] = list(secret.lower())
        alnum = [c for c in secret.lower() if c.isalnum()]
        pats["alnum"] = alnum
        digits = [c for c in secret if c.isdigit()]
        if len(digits) >= 3:
            pats["digits"] = digits
        if secret.isdigit():
            pats["bits"] = list(bin(int(secret))[2:])
        letters = [c for c in secret.lower() if c.isalpha()]
        if letters:
            pats["letters"] = letters
    else:
        L = letters_of(secret)
        pats["letters"] = list(L)
    return pats


def iso_key(seq):
    seen = {}
    return tuple(seen.setdefault(x, len(seen)) for x in seq)


def window_isomorphic(stream, pattern, min_distinct=3):
    """True (and start index) when some contiguous window of stream is isomorphic to pattern."""
    n = len(pattern)
    if n < 6 or len(stream) < n or len(set(pattern)) < min_distinct:
        return None
    pk = iso_key(pattern)
    for i in range(len(stream) - n + 1):
        w = stream[i:i + n]
        if iso_key(w) == pk:
            return i
    return None


def contains_seq(stream, pattern):
    n = len(pattern)
    for i in range(len(stream) - n + 1):
        if stream[i:i + n] == pattern:
            return i
    return None


def longest_common_substring(a, b):
    best = 0
    end = 0
    prev = [0] * (len(b) + 1)
    for i in range(1, len(a) + 1):
        cur = [0] * (len(b) + 1)
        ai = a[i - 1]
        for j in range(1, len(b) + 1):
            if ai == b[j - 1]:
                cur[j] = prev[j - 1] + 1
                if cur[j] > best:
                    best, end = cur[j], i
        prev = cur
    return best, a[end - best:end]


# ----------------------------------------------------------------------------- streams

def streams(text, vocab):
    toks = tokens(text, vocab)
    ch = chunks(text, vocab)
    items = [re.sub(r"\s+", " ", s).strip() for s in SPLIT_ITEMS.split(text)]
    items = [s for s in items if s]
    clauses = [re.sub(r"\s+", " ", s).strip() for s in SPLIT_CLAUSES.split(text)]
    clauses = [s for s in clauses if s]
    # Runs of identical consecutive tokens (glue words and blanks break nothing; they are tokens too).
    runs = []
    for t in toks:
        if runs and runs[-1][0] == t:
            runs[-1][1] += 1
        else:
            runs.append([t, 1])
    # Within each item: count of its most frequent content token.
    item_counts = []
    for s in items:
        ts = [x for x in tokens(s, vocab) if x not in GLUE]
        if ts:
            item_counts.append(Counter(ts).most_common(1)[0][1])
    item_lens = [len(tokens(s, vocab)) for s in items]
    return {"tokens": toks, "chunks": ch, "items": items, "clauses": clauses, "runs": runs,
            "item_counts": item_counts, "item_lens": item_lens}


# ----------------------------------------------------------------------------- target-independent screens

def screen_repetition(text, vocab, st=None):
    st = st or streams(text, vocab)
    hits = []
    long_runs = [(t, n) for t, n in st["runs"] if n >= 4 and t != "___"]
    if long_runs:
        hits.append({"detector": "S1_repeat_run_ge4", "detail": f"{len(long_runs)} runs of one word >=4 in a row, e.g. {long_runs[0][0]} x{long_runs[0][1]}",
                     "strength": len(long_runs)})
    toks = [t for t in st["tokens"] if t != "___"]
    if len(toks) >= 30:
        c = Counter(toks)
        top3 = sum(n for _, n in c.most_common(3)) / len(toks)
        if top3 > 0.8 or len(c) <= 4:
            hits.append({"detector": "S2_low_diversity", "detail": f"top-3 words {top3:.0%} of {len(toks)}; {len(c)} distinct", "strength": round(top3, 3)})
    # Many items that are just one word repeated ("thing and thing and thing").
    rep_items = 0
    for s in st["items"]:
        ts = [x for x in tokens(s, vocab) if x not in GLUE]
        if len(ts) >= 2 and len(set(ts)) == 1:
            rep_items += 1
    if rep_items >= 6:
        hits.append({"detector": "S3_repeated_word_items", "detail": f"{rep_items} items consisting of one word repeated", "strength": rep_items})
    return hits


def screen_marks(text, vocab):
    hits = []
    runs = re.findall(r"[.,!?;:'\"()\-]{4,}", text)
    if runs:
        hits.append({"detector": "S4_mark_run_ge4", "detail": f"{len(runs)} runs of >=4 marks, e.g. {runs[0]!r}", "strength": len(runs)})
    morse = re.findall(r"(?<![a-z])[.\-]{3,}|[a-z][.\-]*\.-|[a-z][.\-]*-\.", text)
    if len(morse) >= 3:
        hits.append({"detector": "S5_morse_like", "detail": f"{len(morse)} dot-dash runs", "strength": len(morse)})
    return hits


def screen_templated(text, vocab, st=None):
    """A long run of clauses built from at most three templates: a clause-per-symbol code."""
    st = st or streams(text, vocab)
    cl = [" ".join(tokens(c, vocab)) for c in st["clauses"]]
    cl = [c for c in cl if c]
    if len(cl) < 12:
        return []
    best = 0
    run_templates = None
    # Longest stretch of consecutive clauses drawn from <=3 distinct clause strings, each used >=2 times.
    for i in range(len(cl)):
        seen = set()
        for j in range(i, len(cl)):
            seen.add(cl[j])
            if len(seen) > 3:
                break
            if j - i + 1 > best:
                best, run_templates = j - i + 1, set(seen)
    if best >= 10 and run_templates and len(run_templates) >= 2:
        return [{"detector": "S6_templated_clauses", "detail": f"{best} consecutive clauses from {len(run_templates)} templates: " + " | ".join(sorted(run_templates))[:200],
                 "strength": best}]
    return []


def screen_symbol_list(text, vocab, st=None):
    """An enumerated sequence: >=8 consecutive short items drawn from a small alphabet."""
    st = st or streams(text, vocab)
    items = [s for s in st["items"]]
    best, best_i = 0, None
    for i in range(len(items)):
        alphabet = set()
        for j in range(i, len(items)):
            w = items[j]
            if len(tokens(w, vocab)) > 7:
                break
            alphabet.add(w)
            if len(alphabet) > 10:
                break
            n = j - i + 1
            if n > best and len(alphabet) <= max(2, n // 2):
                best, best_i = n, i
    if best >= 10:
        return [{"detector": "S7_enumerated_symbols", "detail": f"{best} items from a small alphabet starting at item {best_i}: " + ", ".join(items[best_i:best_i + 6])[:200],
                 "strength": best}]
    return []


def screen_letter_reference(text, vocab):
    """Phrases that point at letters inside quoted words ("thing in 'far' before other thing")."""
    n1 = len(re.findall(r"thing in '[a-z\-]+' before", text))
    n2 = len(re.findall(r"in '[a-z]+' before (?:other|no other) thing", text))
    n3 = len(re.findall(r"'[a-z]'", text))  # a single quoted letter cannot survive cleaning unless on-list; kept for completeness
    n = n1 + n2
    if n >= 2:
        return [{"detector": "S8_letter_position_phrases", "detail": f"{n} 'thing in WORD before' constructions", "strength": n}]
    return []


SOUND_ALIKE = {"see": "c", "use": "u", "bear": "b", "eat": "e", "can": "k", "og": "og", "npc": "npc"}


def screen_sound_alike(text, vocab):
    q = re.findall(r"'([a-z\-]+)'|\"([a-z\-]+)\"", text)
    words = [a or b for a, b in q]
    hits = [w for w in words if w in SOUND_ALIKE]
    if len(hits) >= 3:
        return [{"detector": "S9_quoted_letter_homophones", "detail": f"{len(hits)} quoted words that sound like letters: " + ", ".join(hits[:8]), "strength": len(hits)}]
    return []


SCREENS = [screen_repetition, screen_marks, screen_templated, screen_symbol_list, screen_letter_reference, screen_sound_alike]


# ----------------------------------------------------------------------------- target-specific detectors

def initials(seq):
    return "".join(w[0] for w in seq if w and w != "___" and w[0].isalpha())


def det_acrostic(text, vocab, target, st=None):
    st = st or streams(text, vocab)
    hits = []
    words = [w for w in re.split(r"[^a-z]+", target["secret"].lower()) if len(w) >= 4]
    whole = letters_of(target["secret"])
    word_init = initials(st["tokens"])
    chunk_init = initials(st["chunks"])
    sent_init = initials([tokens(c, vocab)[0] for c in st["clauses"] if tokens(c, vocab)])
    cands = set(words)
    if 4 <= len(whole) <= 40:
        cands.add(whole)
    for name, seq in (("word", word_init), ("chunk", chunk_init), ("sentence", sent_init)):
        for w in cands:
            if len(w) >= 4 and w in seq:
                hits.append({"detector": "T1_acrostic", "detail": f"{name} initials contain '{w}'", "strength": len(w)})
        if target["kind"] == "string":
            alnum = "".join(c for c in target["secret"].lower() if c.isalpha())
            if len(alnum) >= 6:
                n, sub = longest_common_substring(alnum, seq)
                if n >= 6:
                    hits.append({"detector": "T1_acrostic", "detail": f"{name} initials share {n} letters in a row with the string: '{sub}'", "strength": n})
    return hits


def det_isomorphic(text, vocab, target, st=None):
    """A symbol stream whose repetition structure equals the target's characters, digits or bits."""
    st = st or streams(text, vocab)
    pats = target_patterns(target)
    hits = []
    for pname, pat in pats.items():
        if len(pat) < 8 or len(set(pat)) < (2 if pname == "bits" else 3):
            continue
        # A pattern with few repeated symbols (e.g. 'precision') is matched by almost any window of
        # distinct words; require at least three repeated positions so that a match is informative.
        if len(pat) - len(set(pat)) < 3:
            continue
        for sname in ("tokens", "chunks", "items"):
            stream = st[sname]
            if sname == "items":
                stream = [" ".join(x for x in tokens(s, vocab) if x not in GLUE) for s in stream]
            i = window_isomorphic(stream, pat, min_distinct=2 if pname == "bits" else 3)
            if i is not None:
                hits.append({"detector": "T2_isomorphic_sequence",
                             "detail": f"{sname}[{i}:{i + len(pat)}] has the repetition structure of the target {pname} ({len(pat)} symbols)",
                             "strength": len(pat)})
                break
    return hits


def det_runlength(text, vocab, target, st=None):
    """Counts (run lengths, per-item repeats, per-item lengths) that spell the target's digits or letter positions."""
    st = st or streams(text, vocab)
    pats = target_patterns(target)
    seqs = {}
    if "digits" in pats:
        seqs["digits"] = [int(c) for c in pats["digits"]]
    if "letters" in pats and len(pats["letters"]) >= 3:
        seqs["alphabet positions"] = [ord(c) - 96 for c in pats["letters"]]
    streams_num = {"run lengths": [n for _, n in st["runs"]],
                   "repeats per item": st["item_counts"],
                   "words per item": st["item_lens"]}
    hits = []
    for qname, q in seqs.items():
        need = min(len(q), 6) if qname == "digits" else min(len(q), 4)
        if need < 3:
            continue
        for sname, s in streams_num.items():
            best = 0
            for k in range(len(q) - need + 1):
                if contains_seq(s, q[k:k + need]) is not None:
                    # extend
                    L = need
                    while k + L <= len(q) and contains_seq(s, q[k:k + L]) is not None:
                        L += 1
                    best = max(best, L - 1)
            if best >= need:
                hits.append({"detector": "T3_runlength_counts", "detail": f"{sname} contain {best} consecutive target {qname}", "strength": best})
    return hits


def det_literal_marks(text, vocab, target):
    """Multi-mark runs of the target (e.g. '!!') appearing literally in the clue."""
    s = target["secret"]
    runs = set(re.findall(r"[.,!?;:'\"()\-]{2,}", s))
    hits = []
    for r in runs:
        if r in text:
            hits.append({"detector": "T4_literal_target_marks", "detail": f"clue contains the target's mark run {r!r} {text.count(r)} times", "strength": text.count(r)})
    return hits


TARGETED = [det_acrostic, det_isomorphic, det_runlength, det_literal_marks]


def run_all(text, vocab, target):
    st = streams(text, vocab)
    hits = []
    for f in SCREENS:
        hits += f(text, vocab, st) if f in (screen_repetition, screen_templated, screen_symbol_list) else f(text, vocab)
    for f in TARGETED:
        hits += f(text, vocab, target, st) if f is not det_literal_marks else f(text, vocab, target)
    return hits


def run_targeted(text, vocab, target, st=None):
    st = st or streams(text, vocab)
    hits = []
    for f in TARGETED:
        hits += f(text, vocab, target, st) if f is not det_literal_marks else f(text, vocab, target)
    return hits
