#!/usr/bin/env python3
"""Recompute every number in the preprint's audiovisual appendix from the media files' text and headers.

Usage (from the new repository root):
  python3 -B scripts/media_numbers.py --repo ~/UniversalSemanticTunneling \
      --media "~/Documents/ChatGPT/Sound&Video/Person Say Thing" \
      --pdt ~/Desktop/PDT-reconstructions --out audit/08-multimedia/data

Reads only text files and container headers (WAV/FLAC/MP4 box tables); no audio or video is decoded.
The one exception is a streamed base64 decode of the generated-film HTML page, hashed in memory and never
written, to confirm that media/go-see.mp4 is the film embedded in that page.
Writes data/media_numbers.json (raw results) used to fill data/media_claims.csv.
"""
import argparse, base64, hashlib, json, re, struct, wave
from collections import Counter
from pathlib import Path

def sha_file(p, chunk=1 << 22):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        while b := f.read(chunk): h.update(b)
    return h.hexdigest()

# ---------- MP4 box parsing (headers only) ----------
def boxes(f, start, end):
    pos = start
    while pos + 8 <= end:
        f.seek(pos); hdr = f.read(16)
        size, typ = struct.unpack('>I4s', hdr[:8]); off = 8
        if size == 1: size = struct.unpack('>Q', hdr[8:16])[0]; off = 16
        elif size == 0: size = end - pos
        if size < off or pos + size > end: break
        yield typ.decode('latin1'), pos + off, pos + size
        pos += size

def child(f, s, e, name):
    for t, a, b in boxes(f, s, e):
        if t == name: return a, b
    return None

def read_full(f, a, n):
    f.seek(a); return f.read(n)

def mp4_info(path):
    out = {'path': str(path), 'bytes': path.stat().st_size, 'tracks': []}
    with open(path, 'rb') as f:
        size = path.stat().st_size
        moov = child(f, 0, size, 'moov')
        if not moov: return out
        mv = child(f, *moov, 'mvhd')
        d = read_full(f, mv[0], 32); v = d[0]
        if v == 1: ts, dur = struct.unpack('>IQ', read_full(f, mv[0] + 20, 12))
        else: ts, dur = struct.unpack('>II', read_full(f, mv[0] + 12, 8))
        out['mvhd_duration_s'] = dur / ts
        for t, a, b in boxes(f, *moov):
            if t != 'trak': continue
            tr = {}
            mdia = child(f, a, b, 'mdia')
            mdhd = child(f, *mdia, 'mdhd'); v = read_full(f, mdhd[0], 1)[0]
            if v == 1: mts, mdur = struct.unpack('>IQ', read_full(f, mdhd[0] + 20, 12))
            else: mts, mdur = struct.unpack('>II', read_full(f, mdhd[0] + 12, 8))
            hdlr = child(f, *mdia, 'hdlr'); tr['handler'] = read_full(f, hdlr[0] + 8, 4).decode('latin1')
            tr['mdhd_timescale'] = mts; tr['mdhd_duration_s'] = mdur / mts if mts else None
            tkhd = child(f, a, b, 'tkhd')
            if tkhd:
                v = read_full(f, tkhd[0], 1)[0]; wpos = tkhd[0] + (88 if v == 1 else 76)
                w_, h_ = struct.unpack('>II', read_full(f, wpos, 8)); tr['width'] = w_ / 65536; tr['height'] = h_ / 65536
            stbl = child(f, *child(f, *mdia, 'minf'), 'stbl')
            stsd = child(f, *stbl, 'stsd'); tr['codec'] = read_full(f, stsd[0] + 12, 4).decode('latin1')
            stsz = child(f, *stbl, 'stsz')
            ss, cnt = struct.unpack('>II', read_full(f, stsz[0] + 4, 8))
            tr['sample_count'] = cnt
            if ss == 0:
                raw = read_full(f, stsz[0] + 12, 4 * cnt); tr['stsz_sha256'] = hashlib.sha256(raw).hexdigest()
            else:
                tr['stsz_sha256'] = f'constant:{ss}'
            stts = child(f, *stbl, 'stts'); n = struct.unpack('>I', read_full(f, stts[0] + 4, 4))[0]
            ent = struct.unpack('>' + 'I' * (2 * n), read_full(f, stts[0] + 8, 8 * n))
            total = sum(ent[i] * ent[i + 1] for i in range(0, len(ent), 2))
            tr['stts_total_s'] = total / mts if mts else None
            if tr['handler'] == 'vide' and tr['stts_total_s']:
                tr['fps'] = cnt / tr['stts_total_s']
            out['tracks'].append(tr)
    return out

def flac_seconds(p):
    raw = open(p, 'rb').read(64)
    assert raw[:4] == b'fLaC'
    field = int.from_bytes(raw[18:26], 'big')
    rate = field >> 44; total = field & ((1 << 36) - 1)
    return total / rate, rate

def wav_seconds(p):
    with wave.open(str(p), 'rb') as w:
        return w.getnframes() / w.getframerate(), w.getframerate(), w.getnchannels()

def html_embedded_mp4_sha(path):
    """Stream the base64 'data:video/mp4;base64,' payload of a page and hash the decoded bytes in memory."""
    mark = b'data:video/mp4;base64,'
    h = hashlib.sha256(); n = 0
    with open(path, 'rb') as f:
        buf = f.read(1 << 22); i = buf.find(mark)
        while i < 0:
            nxt = f.read(1 << 22)
            if not nxt: return None
            buf = buf[-64:] + nxt; i = buf.find(mark)
        buf = buf[i + len(mark):]; carry = b''; done = False
        while True:
            stop = re.search(rb'[^A-Za-z0-9+/=]', buf)
            if stop: buf = buf[:stop.start()]; done = True
            data = carry + buf; keep = len(data) - len(data) % 4
            dec = base64.b64decode(data[:keep]); h.update(dec); n += len(dec); carry = data[keep:]
            if done: break
            buf = f.read(1 << 22)
            if not buf: break
        if carry: dec = base64.b64decode(carry + b'=' * (-len(carry) % 4)); h.update(dec); n += len(dec)
    return h.hexdigest(), n

# ---------- scores ----------
def score_counts(text, vocab):
    words = re.findall(r'[^\W\d_]+', text.casefold())
    c = Counter(words)
    return dict(words=len(words), distinct=len(c), off_list=sum(v for k, v in c.items() if k not in vocab),
                distinct_in_vocab=sorted(k for k in c if k in vocab), vocab_missing=sorted(vocab - set(c)),
                equals=text.count('='), digits=len(re.findall(r'\d', text)))

def gosee_parse(text):
    """Independent parse of the Go-See score's explicit structure."""
    lines = text.split('\n'); secs = []; cur = None
    for ln in lines:
        if ln.startswith('PLACE IN GO-SEE:'):
            cur = dict(title=ln[len('PLACE IN GO-SEE:'):].strip(), stated=None, shots=[]); secs.append(cur); continue
        if cur is None: continue
        if ln.startswith('Place go far like:') and cur['stated'] is None:
            cur['stated'] = len(re.findall(r'\bgo\b', ln.split(':', 1)[1]))
        m = re.match(r'^SEE \(([^)]*)\):', ln)
        if m: cur['shots'].append(m.group(1).split())
    t = 0; starts = []
    for s in secs:
        starts.append(t); t += s['stated'] or 0
    letter_clue = re.search(r"say before have \((thing ?)+\) see-say thing; say more have \((thing ?)+\)", text)
    return dict(sections=len(secs), shots=sum(len(s['shots']) for s in secs), stated_total_go=t,
                section_starts_go=starts, shots_per_section=[len(s['shots']) for s in secs],
                last_section_shots=len(secs[-1]['shots']) if secs else None,
                title_letter_count_clue=letter_clue.group(0) if letter_clue else None,
                go_unit_definition=next((l for l in lines if l.startswith('(go):')), None))

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--repo', type=Path, required=True)
    ap.add_argument('--media', type=Path, required=True, help='Person Say Thing media folder (score-data.js, scores/, media/)')
    ap.add_argument('--pdt', type=Path, required=True, help='PDT-reconstructions folder (music-video/)')
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    repo = a.repo.expanduser(); media = a.media.expanduser(); pdt = a.pdt.expanduser(); sv = media.parent
    vocab = set(json.loads((media / 'score-data.js').read_text().split('=', 1)[1].strip().rstrip(';'))['vocabulary'])
    R = {'inputs': {}}
    def track(p):
        p = Path(p); R['inputs'][str(p)] = sha_file(p); return p
    # scores
    R['scores'] = {}
    for name in ['Tianshi Liefeng score.txt', 'No Person Say score.txt', 'Go-See full score.txt', 'Claude 33-word video score.txt', 'Before Person Say.txt']:
        p = track(media / 'scores' / name); R['scores'][name] = score_counts(p.read_text(encoding='utf-8'), vocab)
    t = (media / 'scores/No Person Say score.txt').read_text()
    R['scores']['No Person Say score.txt']['bar_blocks'] = len(re.findall(r'^-{50}\n(?=PLACE\. )', t, flags=re.M))
    R['scores']['No Person Say score.txt']['equals_only_in_rule_lines'] = all(set(l) <= {'='} for l in t.split('\n') if '=' in l)
    R['gosee'] = gosee_parse((media / 'scores/Go-See full score.txt').read_text())
    # the two renderers' own parses
    sk = json.loads(track(pdt / 'music-video/src/skeleton.json').read_text())
    R['fable_renderer'] = dict(sections=len(sk['sections']), shots=len(sk['shots']), total=sk['total'],
                               starts=[s.get('start') for s in sk['sections']])
    page = track(sv / 'Psycho God - Speaking in Tongues.html')
    raw = page.read_bytes()
    tag = b'<script type="application/json" id="score">'; i = raw.index(tag) + len(tag)
    plan = json.loads(raw[i:raw.index(b'</script>', i)])
    R['astra_renderer'] = dict(sections=len(plan['sections']), shots=len(plan['shots']),
                               starts={s['title']: s['start'] for s in plan['sections']})
    R['astra_page_embedded_mp4'] = html_embedded_mp4_sha(page)
    del raw
    # source landmarks (cue sheet, from the Claude frame reference)
    cues = json.loads((media / 'score-data.js').read_text().split('=', 1)[1].strip().rstrip(';'))['video']['cues']
    R['source_cues'] = cues
    fr = track(media / 'scores/Frame reference.txt').read_text()
    R['frame_reference_shots'] = len(re.findall(r'^SHOT \d{3} ', fr, flags=re.M))
    R['frame_reference_credit_cards'] = 'seventeen cards' in fr
    # durations from headers
    R['durations'] = {}
    for n in ['person-say-thing.wav', 'no-person-say.wav', 'no-person-bass.wav', 'no-person-drums.wav', 'no-person-melody.wav', 'no-person-vocal-synth.wav']:
        p = media / 'media' / n; s, rate, ch = wav_seconds(p); R['durations'][n] = dict(seconds=s, rate=rate, channels=ch, bytes=p.stat().st_size)
    s, rate = flac_seconds(media / 'media/tianshi-liefeng.flac'); R['durations']['tianshi-liefeng.flac'] = dict(seconds=s, rate=rate)
    for n in ['tianshi-liefeng-source.m4a', 'speaking-in-tongues.mp4', 'go-see.mp4', 'compact-chinese.mp4']:
        R['durations'][n] = mp4_info(media / 'media' / n)
    for n in ['go-see.mp4', 'speaking-in-tongues.mp4', 'compact-chinese.mp4', 'person-say-thing.wav', 'tianshi-liefeng.flac',
              'tianshi-liefeng-source.m4a', 'no-person-say.wav', 'no-person-vocal-synth.wav']:
        track(media / 'media' / n)
    # svg cohort
    d = json.loads(track(repo / 'site/review/svg-reconstructions/data.json').read_text())
    smp = d['samples']
    R['svg_cohort'] = dict(assigned=d['assigned'], finished=d['finished'], svg_count=d['svg_count'],
                           recount_samples=len(smp), recount_with_svg=sum(bool(s.get('svg')) for s in smp),
                           sources=sorted(Counter(s.get('source') for s in smp).items()),
                           models=sorted(Counter(s.get('model') for s in smp).items()),
                           prompt_versions=sorted(Counter(s.get('prompt_version') for s in smp).items()))
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / 'media_numbers.json').write_text(json.dumps(R, indent=2, ensure_ascii=False, default=str) + '\n')
    # print summary
    for k, v in R['scores'].items(): print(k, {x: v[x] for x in ('words', 'distinct', 'off_list', 'equals', 'digits')}, 'missing', v['vocab_missing'])
    print('No Person Say bar blocks', R['scores']['No Person Say score.txt']['bar_blocks'], '| equals only in rule lines', R['scores']['No Person Say score.txt']['equals_only_in_rule_lines'])
    g = R['gosee']; print('Go-See parse: sections', g['sections'], 'shots', g['shots'], 'stated go total', g['stated_total_go'], 'starts', g['section_starts_go'], 'last-section shots', g['last_section_shots'])
    print('  go unit:', g['go_unit_definition']); print('  title clue:', g['title_letter_count_clue'])
    print('Fable renderer', R['fable_renderer']); print('Astra renderer', {k: R['astra_renderer'][k] for k in ('sections', 'shots')}, R['astra_renderer']['starts'])
    print('embedded mp4 in Astra page', R['astra_page_embedded_mp4'], '| go-see.mp4 sha', R['inputs'][str(media / 'media/go-see.mp4')])
    print('frame reference shots', R['frame_reference_shots'])
    for k, v in R['durations'].items():
        if isinstance(v, dict) and 'tracks' in v:
            print(k, 'mvhd', round(v.get('mvhd_duration_s', 0), 4), [(t['handler'], t['codec'], round(t['mdhd_duration_s'] or 0, 4), t['sample_count'], round(t.get('fps', 0), 3), t.get('width'), t.get('height'), t['stsz_sha256'][:16]) for t in v['tracks']])
        else:
            print(k, v)
    print('svg cohort', R['svg_cohort'])

if __name__ == '__main__':
    main()
