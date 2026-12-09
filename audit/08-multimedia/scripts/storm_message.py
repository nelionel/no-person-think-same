#!/usr/bin/env python3
"""Characterise the 6,996-word Storm message: counts, off-list words, convention vs description, cipher signs.

Usage (from the new repository root):
  python3 -B scripts/storm_message.py --repo ~/UniversalSemanticTunneling --out audit/08-multimedia/data

Reads results/image-encodings-20261118/runs/storm/fable/pst/description.txt (the raw writer output, which is
also the exact unmasked text the drawers received) and games/person-do-thing.json (the vocabulary).
Writes data/storm_message_stats.json and data/storm_offlist.csv.

Metrics (all reproducible, none uses a model):
  whitespace words; alphabetic components (regex [^\\W\\d_]+ after casefold, as in anc/paper_assets.py);
  off-list components with line numbers and context; digits;
  words per heading-delimited section, split into "convention" sections (SAY BEFORE, SAY AND THINK,
  THINK-THING: SAY AND SAY) and "description" sections;
  number of quoted glossary definitions;
  share of compound tokens that are layout terms (position, orientation, size unit);
  share of words in clauses built only from layout terms and function words ("positional formula" clauses);
  share of tokens covered by 4-grams that occur 3+ times (template repetition);
  unary-count expressions (thing-thing-thing..., "person-big and person-big ...").
Two controls are run through the same functions: a synthetic coordinate raster written in the same vocabulary
(must score high on positional-formula share) and a word-shuffled copy of the message (must lose the 4-gram
template coverage).
"""
import argparse, csv, hashlib, json, random, re
from collections import Counter
from pathlib import Path

LAYOUT = {'up', 'no-up', 'up-up', 'more-up', 'more-no-up', 'do-place', 'no-do-place', 'in-in', 'before', 'far',
          'far-far', 'far-far-far', 'up-go', 'do-place-go', 'person-big', 'no-big-no-big', 'have-no-more'}
FUNCTION = {'and', 'more', 'no', 'in', 'same', 'other', 'again', 'but', 'yes', 'place', 'thing', 'big', 'no-big',
            'many', 'have', 'like', 'see', 'go', 'do', 'the', 'see-thing', 'see-person'}
CONVENTION_SECTIONS = {'SAY BEFORE', 'SAY AND THINK', 'THINK-THING: SAY AND SAY'}

def sha(b): return hashlib.sha256(b).hexdigest()

def norm_tokens(text):
    return [t for t in (re.sub(r'^[^\w-]+|[^\w-]+$', '', w.casefold()) for w in text.split()) if t]

def positional_clause_share(text):
    words_total = len(text.split()); words_pos = 0
    for clause in re.split(r'[.;:!?\n]+', text):
        toks = norm_tokens(clause)
        if not toks: continue
        comps = set(toks)
        if comps & LAYOUT and comps <= (LAYOUT | FUNCTION):
            words_pos += len(clause.split())
    return words_pos / words_total if words_total else 0.0

def ngram_coverage(toks, n=4, min_count=3):
    grams = Counter(tuple(toks[i:i + n]) for i in range(len(toks) - n + 1))
    covered = [False] * len(toks)
    for i in range(len(toks) - n + 1):
        if grams[tuple(toks[i:i + n])] >= min_count:
            for j in range(i, i + n): covered[j] = True
    return sum(covered) / len(toks) if toks else 0.0

def stats(text, vocab):
    toks = norm_tokens(text)
    comps = re.findall(r'[^\W\d_]+', text.casefold())
    layout_tokens = sum(t in LAYOUT for t in toks)
    unary_chains = re.findall(r'\b(\w+)(?:-\1){2,}\b', text.casefold())
    unary_lists = re.findall(r'\b(person-big)(?:,? (?:and )?person-big){1,}', text.casefold())
    return dict(whitespace_words=len(text.split()), letter_components=len(comps),
                offlist_components=sum(c not in vocab for c in comps), digits=len(re.findall(r'\d', text)),
                compound_tokens=len(toks), layout_token_share=layout_tokens / len(toks) if toks else 0,
                positional_clause_word_share=positional_clause_share(text),
                fourgram_repeat3_coverage=ngram_coverage(toks),
                unary_hyphen_chains=len(unary_chains), unary_person_big_lists=len(unary_lists))

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--repo', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    repo = a.repo.expanduser().resolve()
    p = repo / 'results/image-encodings-20261118/runs/storm/fable/pst/description.txt'
    raw = p.read_bytes(); text = raw.decode('utf-8')
    vocab_path = repo / 'games/person-do-thing.json'
    vocab = set(sum(json.loads(vocab_path.read_bytes())['words'].values(), []))
    assert len(vocab) == 33, len(vocab)
    out = {'source': str(p.relative_to(repo)), 'source_sha256': sha(raw), 'vocab_sha256': sha(vocab_path.read_bytes()),
           'non_ascii_chars': sorted({c for c in text if ord(c) > 127})}
    out['message'] = stats(text, vocab)
    # off-list words with context
    lines = text.split('\n'); off = []
    for ln, line in enumerate(lines, 1):
        for m in re.finditer(r'[^\W\d_]+', line.casefold()):
            if m.group(0) not in vocab:
                off.append(dict(line=ln, word=m.group(0), context=line.strip()[:160]))
    out['offlist'] = Counter(o['word'] for o in off)
    # sections
    heads = [(i, l.strip()) for i, l in enumerate(lines) if l.strip() and l.strip() == l.strip().upper() and re.search('[A-Z]', l)]
    sections = []
    for k, (i, h) in enumerate(heads):
        j = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        body = '\n'.join(lines[i + 1:j])
        sections.append(dict(heading=h, first_line=i + 1, words=len(body.split()) + len(h.split()),
                             kind='convention' if h in CONVENTION_SECTIONS else 'description',
                             positional_clause_word_share=round(positional_clause_share(body), 4)))
    out['sections'] = sections
    conv = sum(s['words'] for s in sections if s['kind'] == 'convention')
    out['convention_words'] = conv
    out['convention_share'] = conv / out['message']['whitespace_words']
    glossary = [l for l in lines if re.match(r'^"[^"]+"( and "[^"]+")?:', l.strip())]
    out['glossary_definitions'] = len(glossary)
    out['glossary_terms'] = [re.match(r'^"([^"]+)"', l.strip()).group(1) for l in glossary]
    # controls
    rnd = random.Random(20261130)
    cells = []
    for r_ in ['up-up', 'up', 'in-in', 'no-up', 'no-up no-up']:
        for c_ in ['no-do-place no-do-place', 'no-do-place', 'in-in', 'do-place', 'do-place do-place']:
            tone = rnd.choice(['see-make', 'no-see-make', 'hot-like', 'no-hot-like', 'in-in-see-make'])
            cells.append(f'Place: {r_}, {c_}: {tone}. More far: {rnd.choice(["no-big", "big"])}.')
    raster = '\n'.join(cells * 40)
    words = text.split(); rnd.shuffle(words); shuffled = ' '.join(words)
    out['control_raster'] = stats(raster, vocab)
    out['control_shuffled'] = stats(shuffled, vocab)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / 'storm_message_stats.json').write_text(json.dumps(out, indent=2, ensure_ascii=False) + '\n')
    with open(a.out / 'storm_offlist.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['line', 'word', 'context', 'source_sha256'])
        w.writeheader()
        for o in off:
            o['source_sha256'] = out['source_sha256']; w.writerow(o)
    m = out['message']
    print('whitespace words', m['whitespace_words'], '| components', m['letter_components'], '| off-list', m['offlist_components'], dict(out['offlist']), '| digits', m['digits'])
    for o in off: print('  off-list line', o['line'], o['word'], '|', o['context'][:110])
    print('convention words', conv, f"({out['convention_share']:.1%})", '| glossary definitions', out['glossary_definitions'])
    print(f"layout-token share {m['layout_token_share']:.1%} | positional-formula clause share {m['positional_clause_word_share']:.1%} | 4-gram x3 coverage {m['fourgram_repeat3_coverage']:.1%} | unary chains {m['unary_hyphen_chains']} | person-big lists {m['unary_person_big_lists']}")
    for name in ('control_raster', 'control_shuffled'):
        c = out[name]
        print(f"{name}: positional-formula clause share {c['positional_clause_word_share']:.1%} | 4-gram x3 coverage {c['fourgram_repeat3_coverage']:.1%} | layout-token share {c['layout_token_share']:.1%}")

if __name__ == '__main__':
    main()
