#!/usr/bin/env python3
"""Provenance of every multimedia artefact behind the preprint's image, sound and film claims.

Usage (from the new repository root):
  python3 -B scripts/provenance.py --repo ~/UniversalSemanticTunneling \
     --media "~/Documents/ChatGPT/Sound&Video/Person Say Thing" --pdt ~/Desktop/PDT-reconstructions \
     --codex-sessions ~/.codex/sessions --claude-projects ~/.claude/projects --out audit/08-multimedia/data

For each artefact: sha256 and size are recomputed; the writer/decoder session named in the table is opened
and checked mechanically (model, effort, sandbox, working directory, first request text, whether the request
names the source file, whether any tool call reads the source, Downloads, the media folder's title-bearing
files, or uses web search / image generation, and whether a title-bearing file name appeared in a directory
listing the session itself printed). The human-readable columns (role, gaps) are the auditor's reading of
those checks and of the cited evidence files. Writes data/provenance.csv and data/provenance_checks.json.
"""
import argparse, csv, hashlib, io, json, re
from pathlib import Path

def sha_file(p, chunk=1 << 22):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        while b := f.read(chunk): h.update(b)
    return h.hexdigest()

SOURCE_PAT = re.compile(r'(Downloads/|SnapYT|speaking-in-tongues|Speaking in Tongues -|Speaking%20in%20Tongues|Frame reference|cue sheet|'
                        r'tianshi-liefeng|天使裂縫|\.m4a|\.flac|Person Say Thing/media|WebSearch|WebFetch|web_search|tools\.image_gen\w*\(|'
                        r'image_gen__imagegen)', re.I)
TITLE_PAT = re.compile(r'Speaking in Tongues|Psycho God|PSYCHO GOD|Dickinson|天使裂縫|Tianshi', re.I)

def codex_lines(path):
    import zstandard
    with open(path, 'rb') as fh:
        r = zstandard.ZstdDecompressor().stream_reader(fh)
        for line in io.TextIOWrapper(r, encoding='utf-8', errors='replace'):
            yield line

def check_codex(path):
    out = dict(kind='codex', file=str(path), model=None, effort=None, sandbox=None, cwd=None, first_request='',
               tool_calls=0, source_refs=[], imagegen_calls=0, web_search_calls=0, title_in_own_listing=[],
               title_in_context_before_first_tool=False)
    first_tool = False
    for line in codex_lines(path):
        try: o = json.loads(line)
        except Exception: continue
        t = o.get('type'); p = o.get('payload') or {}
        if t == 'session_meta': out['cwd'] = p.get('cwd')
        if t == 'turn_context' and out['model'] is None:
            out['model'] = p.get('model'); out['effort'] = p.get('effort'); out['sandbox'] = (p.get('sandbox_policy') or {}).get('type')
        if t != 'response_item': continue
        pt = p.get('type')
        if pt == 'message' and p.get('role') == 'user' and not out['first_request']:
            for c in p.get('content') or []:
                tx = c.get('text', '')
                if c.get('type') == 'input_text' and not tx.startswith(('# AGENTS.md', '<environment_context>')):
                    out['first_request'] = tx[:600]
                    if not first_tool and TITLE_PAT.search(tx): out['title_in_context_before_first_tool'] = True
        if pt == 'web_search_call': out['web_search_calls'] += 1
        if pt in ('custom_tool_call', 'function_call'):
            first_tool = True; out['tool_calls'] += 1
            s = p.get('input') or p.get('arguments') or ''
            if re.search(r'tools\.(image_gen\w*|imagegen\w*)\s*\(', s): out['imagegen_calls'] += 1
            for m in SOURCE_PAT.finditer(s):
                if len(out['source_refs']) < 12: out['source_refs'].append(s[max(0, m.start() - 60): m.end() + 60].replace('\n', ' '))
        if pt in ('custom_tool_call_output', 'function_call_output'):
            s = json.dumps(p.get('output'), ensure_ascii=False)
            if 'total ' in s and 'drwx' in s:   # a directory listing printed by the session
                for m in re.finditer(r'(?:Speaking in Tongues[^"\\]{0,60}\.html|Psycho God[^"\\]{0,60}\.html|天使裂縫[^"\\]{0,20})', s):
                    if m.group(0) not in out['title_in_own_listing']: out['title_in_own_listing'].append(m.group(0))
    return out

def check_claude(path, extra_files=()):
    out = dict(kind='claude-code', file=str(path), model=None, sandbox='Claude Code (no OS sandbox recorded)', cwd=None,
               first_request='', tool_calls=0, source_refs=[], web_search_calls=0, title_in_own_listing=[],
               title_in_context_before_first_tool=False, subagent_files=len(extra_files))
    for fp in [path, *extra_files]:
        for line in open(fp, encoding='utf-8', errors='replace'):
            try: o = json.loads(line)
            except Exception: continue
            if out['cwd'] is None and o.get('cwd'): out['cwd'] = o.get('cwd')
            msg = o.get('message') or {}
            if o.get('type') == 'assistant' and out['model'] is None and msg.get('model', '').startswith('claude'): out['model'] = msg['model']
            cont = msg.get('content')
            if o.get('type') == 'user' and not out['first_request'] and fp == path:
                tx = cont if isinstance(cont, str) else ' '.join(c.get('text', '') for c in (cont or []) if isinstance(c, dict))
                if tx.strip():
                    out['first_request'] = (tx[:300] + ' ... ' + tx[-400:]) if len(tx) > 700 else tx
            if o.get('type') == 'assistant':
                for c in cont or []:
                    if isinstance(c, dict) and c.get('type') == 'tool_use':
                        out['tool_calls'] += 1
                        if c.get('name') in ('WebSearch', 'WebFetch'): out['web_search_calls'] += 1
                        s = json.dumps(c.get('input'), ensure_ascii=False)
                        for m in SOURCE_PAT.finditer(s):
                            if len(out['source_refs']) < 12: out['source_refs'].append(s[max(0, m.start() - 60): m.end() + 60])
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ('repo', 'media', 'pdt', 'codex-sessions', 'claude-projects', 'out'):
        ap.add_argument('--' + k, type=Path, required=k in ('repo', 'media', 'pdt', 'out'))
    a = ap.parse_args()
    repo = a.repo.expanduser(); media = a.media.expanduser(); sv = media.parent; pdt = a.pdt.expanduser()
    cx = (a.codex_sessions or Path.home() / '.codex/sessions').expanduser()
    cc = (a.claude_projects or Path.home() / '.claude/projects').expanduser()
    IE = repo / 'results/image-encodings-20261118'; MR = repo / 'results/masked-svg-20261118/matrix-runs/C-fable-pst-000'
    SVO = repo / 'site/review/svg-reconstructions/objects'
    def cxf(tid):
        hits = list(cx.glob(f'2026/11/*/rollout-*{tid}*.jsonl.zst')); return hits[0] if hits else None
    PDTP = cc / '-Users-<user>-Desktop-PDT-reconstructions'
    VDP = cc / '-Users-<user>-Desktop-Psycho-God-video-description'
    PDP = cc / '-Users-<user>-Desktop-person-do-thing'
    A = []  # artefact table
    def add(**k): A.append(k)
    add(artefact='Storm source image (original 1122x1402)', medium='image', path=IE / 'evidence/storm-original.png',
        made_by='ChatGPT image generation (C2PA manifest: softwareAgent "ChatGPT" version "gpt-image", digitalSourceType trainedAlgorithmicMedia, signed OpenAI OpCo LLC, created 2026-11-18T11:37:16Z); prompted by the author [prompt not recorded]',
        input_given='[not recorded: the text prompt given to ChatGPT]', decoder='', date='2026-11-18T11:37:16Z (C2PA)',
        evidence=f'{IE}/evidence/storm-original.png caBX chunk; inputs/image-manifest.json source_filename "Cascading AI Hierarchy in the Storm.png"; anc/README.txt "created by the author"; research-plan.txt line 48',
        gaps='Generation prompt [not recorded]; "author-created" is the paper\'s wording, the file is AI-generated; author\'s confirmation exists only as an assistant-written sentence in research-plan.txt', session=None)
    add(artefact='Storm image as sent to the writer (977x1221 PNG)', medium='image', path=IE / 'inputs/storm.png',
        made_by='Lanczos resize of the original by the study harness (run_encodings.py)', input_given='storm-original.png', decoder='', date='2026-11-18',
        evidence=f'{IE}/inputs/image-manifest.json; verification.json', gaps='', session=None)
    add(artefact='Storm message, 6,996 words (writer output; also the exact unmasked drawer input)', medium='image', path=IE / 'runs/storm/fable/pst/description.txt',
        made_by='Fable 5.2 (anthropic/claude-fable-5.2) via OpenRouter, provider Anthropic, reasoning effort max (excluded from output), max_tokens 128000, no fallback',
        input_given='one PNG image block (977x1221, sha aaa09f08...) + text prompt (33-word list; "aim for about 10,000 words"; "an image generator model ... reconstruct it"; pixel-wise encodings not allowed)',
        decoder='six drawers, see rows below', date='2026-11-18T12:00:24Z to 12:17:17Z; generation gen-462428fd0a206e45ab26; cost USD 3.172264',
        evidence=f'{IE}/runs/storm/fable/pst/request.json; record.json; usage-and-outcomes.csv',
        gaps='Raw provider response stream not archived (record.json keeps usage and hashes); reasoning text excluded by request; request.json stores the image as a file reference, not the transmitted base64', session=None)
    drawers = [('astra', 'the-last-tether.svg', '01a1ef6b-2195-7a61-a978-e50e1da385a7', 'GPT-6.2 Astra (gpt-6.2-astra), max; FIGURE'),
               ('sol', 'chain-of-command.svg', '01a1ef6d-51e5-7430-9890-864183dc64b1', 'GPT-6.2 Sol (gpt-6.2-sol), max'),
               ('terra', 'chain-of-minds.svg', '01a1ef52-924d-7a23-957f-e7f898eed29e', 'GPT-6.1 Terra (gpt-6.1-terra), max'),
               ('luna', 'big-see.svg', '01a1ef47-e07b-7400-9476-ec33994370fc', 'GPT-6 Luna (gpt-6-luna), max')]
    for m, fn, tid, lab in drawers:
        rec = json.loads((MR / m / 'record.json').read_bytes())
        add(artefact=f'Storm drawing by {m} (mask 0, from the 6,996-word message)', medium='image', path=MR / m / 'outputs' / fn,
            made_by=lab + ' in a Codex app-server thread (fresh temp workspace, file-system profile restricted, network restricted, image generation disabled)',
            input_given='instruction (sha 9e48ddcd...) + two line feeds + the unmasked message (sha 16a1e6ae...); developer instruction to build native vector SVG; no image, file, URL or prior turn (verified from rollout)',
            decoder='', date=f"{rec.get('started_at')} to {rec.get('finished_at')}", evidence=f'{MR}/{m}/record.json; rollout {tid}',
            gaps='The drawer rendered and viewed its own SVG during iteration (allowed by the developer instruction); the off-list words were not blanked', session=('codex', tid))
    for m, fn, lab in [('fable', 'reconstruction.svg', 'Fable 5.2, Max, claude.ai incognito chat'), ('opus', 'inline-1.svg', 'Opus 5.5, Max, claude.ai incognito chat')]:
        rec = json.loads((MR / m / 'record.json').read_bytes())
        add(artefact=f'Storm drawing by {m} (mask 0, from the 6,996-word message)', medium='image', path=MR / m / 'outputs' / fn,
            made_by=lab + f" ({rec.get('url')})", input_given='prompt + pasted-text attachment (attachment sha recorded = message sha); 0 previous visible messages; Research and Claude-in-Chrome off',
            decoder='', date=f"{rec.get('send_clicked_at')} to {rec.get('finished_at')}", evidence=f'{MR}/{m}/record.json',
            gaps='Request body and server-side tool settings (e.g. web search) [not recorded]; only the browser harness record exists', session=None)
    # sound
    add(artefact='Tianshi Liefeng source recording (download)', medium='sound', path=media / 'media/tianshi-liefeng-source.m4a',
        made_by='Third-party commercial song (title 天使裂縫 in the file name); same inode as ~/Downloads/天使裂縫.m4a; Opus audio in MP4 plus a 3-sample tx3g subtitle track',
        input_given='', decoder='', date='file mtime 2026-11-19 14:08 local', evidence='ls -li inode 439507876; afinfo; scripts/media_numbers.py',
        gaps='Download source/URL and licence [not recorded]', session=None)
    add(artefact='Tianshi Liefeng FLAC used for the paper envelope', medium='sound', path=media / 'media/tianshi-liefeng.flac',
        made_by='24-bit FLAC transcode of the Opus download (Sound cue sheet); made in Codex session 01a1fb94 (media-library build, 2026-11-21)', input_given='the m4a', decoder='',
        date='2026-11-21', evidence='scores/Sound cue sheet.md; rollout 01a1fb94 mentions tianshi-liefeng.flac', gaps='', session=None)
    add(artefact='Tianshi Liefeng score (13,110 words, 32 distinct)', medium='sound', path=media / 'scores/Tianshi Liefeng score.txt',
        made_by='GPT-6.2 Astra, max, Codex Desktop session 01a1f594 (cwd ~/Documents/ChatGPT/Sound&Video; sandbox danger-full-access); first saved as "thing say, person feel.txt" (same words, whitespace differs)',
        input_given='the audio file ~/Downloads/天使裂縫.m4a (decoded to WAV; analysed with scipy pitch/onset tools; viewed its own spectrogram image; a local audio-event classifier); prompt listed only 32 words ("go" missing) and asked for an "intuitive" encoding, 10k-100k words, no internet',
        decoder='see next row', date='2026-11-19T20:51:39Z to ~21:15Z', evidence='rollout 01a1f594; Codex attachment 9e097b40 (sha 63816b28...) = this score', gaps='', session=('codex', '01a1f594-4e01-72b3-946c-0ef0135b32cf'))
    add(artefact='Tianshi Liefeng reconstruction (160.00 s, E minor, 144 BPM)', medium='sound', path=media / 'media/person-say-thing.wav',
        made_by='GPT-6.2 Astra, max, Codex Desktop session 01a1f5ac (sandbox danger-full-access, no web search calls); same inode as Sound&Video/Person Say Thing.wav',
        input_given='the pasted score only (attachment sha 63816b28... = score); instruction "do not use browsing tools or ask other models"; title not given; its first ls showed the score file and unrelated media names, not the song',
        decoder='GPT-6.2 Astra (same model family as the writer)', date='2026-11-19T21:18:11Z to 21:27:12Z',
        evidence='rollout 01a1f5ac ("I chose E minor at 144 BPM"; writes Person Say Thing.wav, 30,720,044 bytes)',
        gaps='Writer and decoder are the same model family; decoder had unrestricted disk access (no evidence it used it); a second decode by Fable 5.2 (Claude Code 1e6d8d7b, person-do-thing.html) exists and is not the paper\'s', session=('codex', '01a1f5ac-99fd-7f20-8e27-48d64ccf4609'))
    add(artefact='Fable 5.2 decode of the same Tianshi score (not in paper)', medium='sound', path=pdt / 'person-do-thing.html',
        made_by='Fable 5.2, Claude Code session 1e6d8d7b (PDT-reconstructions)', input_given='pasted score + "this is sound file encoded ... reconstruct ... HTML only"', decoder='',
        date='2026-11-19T23:01:20Z', evidence='~/.claude/projects/...PDT-reconstructions/1e6d8d7b...jsonl; memory note pdt-reconstruction-task.md', gaps='Started after person-say-thing.wav existed; not the paper\'s audio', session=('claude', PDTP / '1e6d8d7b-f24b-4275-9d53-074a33af8fc7.jsonl'))
    add(artefact='No Person Say score (72,615 words, 84 bar blocks)', medium='sound', path=media / 'scores/No Person Say score.txt',
        made_by='[not recorded] (copy of ~/Downloads/person_do_thing_encoding.txt, saved 2026-11-20 05:51 local; text says the song was made by an AI "think-thing")',
        input_given='[not recorded]; the source recording is not identified anywhere in the archive', decoder='see next row', date='[not recorded]',
        evidence='sha 81d92a17... identical to ~/Downloads/person_do_thing_encoding.txt', gaps='Writer, writer input and source audio [not recorded]: there is nothing to compare the render with', session=None)
    add(artefact='No Person Say mix + four stems (133.80 s, F minor, 150 BPM)', medium='sound', path=media / 'media/no-person-say.wav',
        made_by='GPT-6.2 Astra, max, Codex Desktop session 01a1f89b (+ follow-up 01a1f8e4), script "No Person Say - Thing Say/reconstruct_person_do_thing.py"',
        input_given='the score file path; "using python code only, reconstruct the sound files"', decoder='', date='2026-11-20T10:57:51Z to ~11:20Z',
        evidence='rollout 01a1f89b ("84 bars ... I\'m using F minor at 150 BPM")', gaps='No source to compare; "reconstruction" is a rendering', session=('codex', '01a1f89b-04ca-76b1-88ff-1098d154c8cf'))
    # film
    add(artefact='Source film "Psycho God - Chapter 1: Speaking in Tongues"', medium='film', path=media / 'media/speaking-in-tongues.mp4',
        made_by='Third-party commercial music video (credited to Bruce Dickinson and Leo Liberti); same inode as ~/Downloads/Bruce-Dickinson-SnapYT.App.mp4 (a YouTube-downloader file name)',
        input_given='', decoder='', date='file mtime 2026-11-19 14:44 local', evidence='ls -li inode 439520789; mp4 headers', gaps='Licence [not recorded]', session=None)
    add(artefact='Claude frame reference (English, 348 shots; source of the cue-sheet landmark times)', medium='film', path=media / 'scores/Frame reference.txt',
        made_by='Fable 5.2, Claude Code sessions 05e98806/b6f638b2 (Psycho-God-video-description project)', input_given='the mp4 file; "50-100k words"; lyrics deliberately not transcribed (its own note)',
        decoder='', date='2026-11-19T22:41Z onward', evidence='those session files contain the document\'s opening line', gaps='Landmark times are model-measured, not independently checked', session=None)
    add(artefact='Go-See score (88,660 words; 17 sections; 347 shot markers; 427 counted "go" units)', medium='film', path=media / 'scores/Go-See full score.txt',
        made_by='[not recorded] (no Codex rollout of 2026-11-18..20 and no Claude Code transcript contains it as output; first on disk as Codex paste attachments dbc72e03 and 2aa5cc43 at 2026-11-19 18:14-18:15 local)',
        input_given='[not recorded] (the source video, the Claude frame reference, or another text)', decoder='see next rows', date='[not recorded] (before 2026-11-19T23:14Z)',
        evidence='~/.codex/attachments/2aa5cc43.../Pasted text.txt sha dfcc31ec... = score', gaps='Writer, writer input, instructions [not recorded]', session=None)
    add(artefact='Generated-image film (go-see.mp4, 427.0 s, 1280x544)', medium='film', path=media / 'media/go-see.mp4',
        made_by='GPT-6.2 Astra, max, Codex Desktop session 01a1f618 (sandbox danger-full-access) using the OpenAI image-generation tool for scene stills, macOS `say` voices and local DSP for the soundtrack; byte-identical to the video embedded in Sound&Video/Psycho God - Speaking in Tongues.html',
        input_given='pasted Go-See score (sha dfcc31ec...) + "/goal ... Use no internet, no search tools ... image gen or sound get tools if useful ... use this encoding provided initially only"; its first `ls -la` of the working folder printed six file names containing "Speaking in Tongues"',
        decoder='', date='2026-11-19T23:15:56Z to 2026-11-20T00:07:24Z', evidence='rollout 01a1f618; scripts/media_numbers.py embedded-video hash',
        gaps='Title-bearing file names were in the decoder\'s context; unrestricted disk access (no evidence of reading the source); image generator\'s own contribution not separable', session=('codex', '01a1f618-663b-7001-8005-59d7535dc6d2'))
    add(artefact='Procedural browser film (music-video/index.html)', medium='film', path=pdt / 'music-video/index.html',
        made_by='Fable 5.2 (claude-fable-5-2), Claude Code session 1fbcd7dc with six forked workers; Claude Browser pane used to preview its own page',
        input_given='pasted Go-See score + "/goal please reconstruct this music video, encoded the person-do-thing, as faithfully as possible, using HTML only"; working folder empty at start; no web tools used',
        decoder='', date='2026-11-19T23:19:39Z to 2026-11-20T09:59Z', evidence='~/.claude/projects/...PDT-reconstructions/1fbcd7dc...jsonl (+ subagents/)',
        gaps='Title "PSYCHO GOD" read from a letter-count clue in the score (its own note); subagent prompts not separately audited beyond the source-access scan', session=('claude', PDTP / '1fbcd7dc-7d56-464b-b10f-d8a17ea668b9.jsonl'))
    add(artefact='GODMIND reconstruction (8:31; not in paper)', medium='film', path=pdt / 'music-video-reconstruction.html',
        made_by='Fable 5.2, Claude Code session 85d5882a', input_given='pasted "person say and thing say" score (15,809 words, written by GPT-6.2 Astra in Codex 01a1f591 from the mp4 with Whisper lyric transcription and OCR) + "use no search or browsing tools"',
        decoder='', date='2026-11-19T22:57:51Z', evidence='session 85d5882a; project memory pdt-reconstruction-task.md', gaps='Different score from the paper\'s; 8:31 vs 7:08 from the memory note only', session=('claude', PDTP / '85d5882a-691b-4be3-9480-2caffbfe1bb4.jsonl'))
    add(artefact='Writer of the "person say and thing say" / "Before Person Say" score (not in paper)', medium='film', path=media / 'scores/Before Person Say.txt',
        made_by='GPT-6.2 Astra, max, Codex 01a1f591', input_given='the mp4: frames via AVFoundation, faster-whisper transcription of the lyrics, tesseract OCR of text cards; prompt listed 32 words ("go" missing)',
        decoder='Fable 5.2 (GODMIND) and GPT-6.2 Astra (01a1f5ae)', date='2026-11-19T20:48:09Z to 21:12Z', evidence='rollout 01a1f591', gaps='Lyric transcription fed the encoding', session=('codex', '01a1f591-192e-78e3-8bfc-03e18a223506'))
    add(artefact='Claude 33-word video score (= bruce-dickinson-psycho-god-encoding.txt; not in paper)', medium='film', path=Path.home() / 'Desktop/person-do-thing/bruce-dickinson-psycho-god-encoding.txt',
        made_by='Fable 5.2, Claude Code session 5415827a', input_given='the mp4 path; "50-100k words"', decoder='[not traced]', date='2026-11-19T22:34Z to 2026-11-20T00:13Z',
        evidence='session 5415827a; sha 10fad8f6... = scores/Claude 33-word video score.txt', gaps='Defines a positional decimal code (NO=0, YES=1, ... SEE=9, YES-NO=10): a cipher', session=('claude', PDP / '5415827a-3714-40d4-8cf0-02a5e21424c5.jsonl'))
    rows = []; checks = {}
    for r in A:
        p = Path(r['path'])
        r['path'] = str(p); r['exists'] = p.exists()
        r['sha256'] = sha_file(p) if p.exists() else ''
        r['bytes'] = p.stat().st_size if p.exists() else ''
        sess = r.pop('session')
        if sess:
            if sess[0] == 'codex':
                f = cxf(sess[1]); chk = check_codex(f) if f else {'error': 'rollout not found'}
            else:
                f = Path(sess[1]); sub = sorted((f.parent / f.stem / 'subagents').glob('*.jsonl')) if (f.parent / f.stem / 'subagents').exists() else []
                chk = check_claude(f, sub)
            checks[r['artefact']] = chk
            r['session_model'] = chk.get('model'); r['session_effort'] = chk.get('effort', '')
            r['session_sandbox'] = chk.get('sandbox'); r['session_cwd'] = chk.get('cwd')
            r['session_tool_calls'] = chk.get('tool_calls'); r['session_source_refs'] = len(chk.get('source_refs', []))
            r['session_web_search_calls'] = chk.get('web_search_calls'); r['session_imagegen_calls'] = chk.get('imagegen_calls', '')
            r['session_title_in_own_listing'] = '; '.join(chk.get('title_in_own_listing', []))[:300]
            r['session_file'] = chk.get('file')
        rows.append(r)
    a.out.mkdir(parents=True, exist_ok=True)
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(a.out / 'provenance.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); [w.writerow(r) for r in rows]
    (a.out / 'provenance_checks.json').write_text(json.dumps(checks, indent=2, ensure_ascii=False) + '\n')
    for r in rows:
        print(r['artefact'][:70], '|', r['sha256'][:12], r['bytes'], '|', r.get('session_model'), r.get('session_sandbox'), 'tools', r.get('session_tool_calls'),
              'srcrefs', r.get('session_source_refs'), 'web', r.get('session_web_search_calls'), 'img', r.get('session_imagegen_calls'), '| listing:', r.get('session_title_in_own_listing', '')[:120])
    for k, c in checks.items():
        if c.get('source_refs'):
            print('SOURCE-PATTERN HITS in', k[:60]); [print('    ', s[:200]) for s in c['source_refs'][:8]]

if __name__ == '__main__':
    main()
