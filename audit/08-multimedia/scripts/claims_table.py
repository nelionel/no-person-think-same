#!/usr/bin/env python3
"""Assemble data/media_claims.csv: every multimedia number printed in the preprint, recomputed value, source, status.

Usage (from the new repository root), after storm_message.py, storm_renders.py and media_numbers.py:
  python3 -B scripts/claims_table.py --repo ~/UniversalSemanticTunneling --data audit/08-multimedia/data

Recomputed values are read from the three upstream outputs (which recompute from source files) or computed here
from the preprint supplement (gzip members hashed in memory). Status is one of: reproduced, reproduced-with-caveat,
mismatch, unsupported, not-checked.
"""
import argparse, csv, gzip, hashlib, json
from pathlib import Path

def sha(b): return hashlib.sha256(b).hexdigest()

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--repo', type=Path, required=True); ap.add_argument('--data', type=Path, required=True)
    a = ap.parse_args(); repo = a.repo.expanduser(); D = a.data
    M = json.loads((D / 'media_numbers.json').read_text()); S = json.loads((D / 'storm_message_stats.json').read_text())
    R = list(csv.DictReader(open(D / 'storm_renders.csv', encoding='utf-8')))
    anc = repo / 'docs/preprint/anc'
    msg_gz = gzip.decompress((anc / 'art/storm-message.txt.gz').read_bytes()); svg_gz = gzip.decompress((anc / 'art/storm-native.svg.gz').read_bytes())
    fig = json.loads((anc / 'figure-evidence.json').read_text())
    sc = M['scores']; g = M['gosee']; du = M['durations']
    st = du['speaking-in-tongues.mp4']; vtrack = [t for t in st['tracks'] if t['handler'] == 'vide'][0]
    m4a = [t for t in du['tianshi-liefeng-source.m4a']['tracks'] if t['handler'] == 'soun'][0]
    starts = M['astra_renderer']['starts']; cues = {lab: t for t, lab in M['source_cues']}
    mask0 = [r for r in R if r['encoding_id'] == 'matched-fable-pst-C' and r['mask_percent'] == '0' and r['svg_path']]
    codex_all = [r for r in R if r.get('rollout_rollout')]
    codex_ok = [r for r in codex_all if r['text_only_verdict'].startswith('TEXT ONLY')]
    desc = 'results/image-encodings-20261118/runs/storm/fable/pst/description.txt'
    lines = (repo / desc).read_text().split('\n')
    rows = []
    def add(cid, claim, printed, recomputed, source, status, note=''):
        rows.append(dict(claim_id=cid, location_in_preprint=claim, printed=printed, recomputed=recomputed, source_file=source, status=status, note=note))
    m = S['message']
    add('C12-a', 'Sec. Exploratory image reconstruction', '6,996-word message', m['whitespace_words'], desc + f" (sha {S['source_sha256'][:12]})", 'reproduced', 'whitespace-delimited; a hyphenated compound counts as one word')
    add('C12-b', 'same', '10,659 alphabetic components after splitting compounds', m['letter_components'], desc, 'reproduced', 'regex [^\\W\\d_]+ after casefold, as anc/paper_assets.py')
    add('C12-c', 'same', 'seven off-list alphabetic components', f"{m['offlist_components']} ({', '.join(f'{k} x{v}' for k, v in S['offlist'].items())})", desc + ' lines 305, 319, 321, 427, 435', 'reproduced',
        'all seven are drafting/meta words ("(Careful: write ...)", "(Write: ...)", "no hot-like one", an aborted "in line..."); none names picture content; the drawer received them because the text was not cleaned')
    add('C12-d', 'same', 'Fable 5.2 described an image', 'anthropic/claude-fable-5.2, reasoning effort max, max_tokens 128000, via OpenRouter (provider Anthropic), 2026-11-18T12:00:24Z-12:17:17Z', 'results/image-encodings-20261118/runs/storm/fable/pst/record.json, request.json', 'reproduced',
        'writer saw one 977x1221 PNG (resized from 1122x1402) plus the prompt; prompt said the reader would be "an image generator model"')
    ast = [r for r in mask0 if r['model'] == 'astra'][0]
    add('C12-e', 'same', 'GPT-6.2 Astra received the message and generated an SVG without seeing the source image', ast['text_only_verdict'] + f"; model {ast.get('rollout_model')} effort {ast.get('rollout_effort')}; {ast['started_at']} to {ast['finished_at']}",
        'Codex rollout ' + ast.get('rollout_rollout', ''), 'reproduced', 'one user message = instruction + 2 LF + unmasked text (sha match); no image/file parts; one turn; memory disabled; FS restricted to temp workspace; network restricted; drawer viewed renders of its own SVG')
    add('C12-f', 'same', 'definitions of "before" and "far" came from the transmitted description', f'line 27: {lines[26][:60]}... ; line 29: {lines[28][:50]}', desc, 'reproduced', 'verbatim in the 54-entry glossary (lines 7-105)')
    add('C12-g', 'same', '"unmasked description" (cleaning step)', 'drawer input sha == raw writer output sha (16a1e6ae...); masked_words 0', 'site/review/svg-reconstructions/data.json; objects/16a1e6ae...txt', 'reproduced-with-caveat',
        'unlike the benchmark channel, off-list words were not replaced with ___ before the drawer saw them; the paper should say so')
    add('C12-h', 'Figure storm caption', 'GPT-6.2 Astra\'s rendered SVG (the reconstruction shown)', f"1 of {len(mask0)} completed drawings of the same message (astra, sol, terra, luna, fable, opus); selection rationale [not recorded]", 'data/storm_renders.csv', 'mismatch',
        'all six drew from the same text; the figure shows one, chosen after all six existed (launch-kit rough cut picked it first)')
    add('C12-i', 'Figure storm caption', 'Both images place a luminous sphere in the foreground and a sequence of diminishing forms above it', 'no scored or blind comparison exists (PROTOCOL.txt: "Comparisons are descriptive because each main assignment has one draw")', 'results/masked-svg-20261118/PROTOCOL.txt line 57', 'unsupported',
        'a visual judgment by the authors; this audit did not view the images (brief: metadata and text only)')
    add('C12-j', 'Sec. Exploratory / Data availability', 'complete message and native SVG in the supplement', f"storm-message.txt.gz -> sha {sha(msg_gz)[:12]} ({'=' if sha(msg_gz) == S['source_sha256'] else '!='} writer output); storm-native.svg.gz -> sha {sha(svg_gz)[:12]} ({'=' if sha(svg_gz) == ast['svg_sha256_recomputed'] else '!='} Astra SVG)",
        'docs/preprint/anc/art/', 'reproduced')
    add('C12-k', 'anc/figure-evidence.json reference_credit / README', 'Storm reference "Author-created study input, authorized for reproduction"', 'C2PA manifest in the original PNG: created 2026-11-18T11:37:16Z by ChatGPT (gpt-image), digitalSourceType trainedAlgorithmicMedia, signed OpenAI OpCo LLC',
        'results/image-encodings-20261118/evidence/storm-original.png (caBX chunk)', 'mismatch', 'AI-generated by the author with ChatGPT about 23 minutes before the writer call; the credit should say so')
    add('C12-l', 'masked-SVG study (context)', 'drawers of this image', f"{len(codex_ok)}/{len(codex_all)} Codex drawing attempts on Storm verified text-only from native rollouts; browser attempts have harness records only", 'data/storm_renders.csv', 'reproduced')
    t = sc['Tianshi Liefeng score.txt']
    add('C15-a', 'App. Audiovisual, Music', '13,110 alphabetic word occurrences', t['words'], 'Person Say Thing/scores/Tianshi Liefeng score.txt (sha 63816b28...)', 'reproduced')
    add('C15-b', 'same', 'drawn from 32 allowed words', f"{t['distinct']} distinct; missing: {t['vocab_missing']}", 'same; writer prompt in Codex rollout 01a1f594', 'reproduced-with-caveat',
        'the writer was given a 32-word list ("go" omitted from the prompt), so 32 is the size of the list it was allowed, not a choice; the wording "32 allowed words" should say so')
    add('C15-c', 'same', 'source audio lasts 131.89 s', f"FLAC {du['tianshi-liefeng.flac']['seconds']:.4f} s; original Opus m4a track {m4a['mdhd_duration_s']:.4f} s", 'media/tianshi-liefeng.flac (STREAMINFO); media/tianshi-liefeng-source.m4a (mdhd)', 'reproduced')
    add('C15-d', 'same', 'synthesized audio lasts 160.00 s', f"{du['person-say-thing.wav']['seconds']:.3f} s", 'media/person-say-thing.wav (WAV header)', 'reproduced')
    add('C15-e', 'Figure media caption', "reconstruction's extra 28.11 seconds", f"{du['person-say-thing.wav']['seconds'] - du['tianshi-liefeng.flac']['seconds']:.4f}", 'the two headers above', 'reproduced')
    add('C15-f', 'Figure media', 'one-second stereo RMS levels on the same time axis', f"{len(fig['audio'][0]['rms_dbfs'])} and {len(fig['audio'][1]['rms_dbfs'])} bins stored", 'docs/preprint/anc/figure-evidence.json audio', 'not-checked', 'recomputation needs decoding the audio, outside this brief')
    add('C15-g', 'App. Music', 'The decoder selected E minor and 144 BPM', 'decoder message "I chose E minor at 144 BPM"; its score.py has BPM = 144', 'Codex rollout 01a1f5ac (GPT-6.2 Astra, max)', 'reproduced', 'decoder is GPT-6.2 Astra, the same model family as the writer; not Fable 5.2')
    n = sc['No Person Say score.txt']
    add('C15-h', 'App. Music', 'No Person Say: 84-bar arrangement', f"{n['bar_blocks']} bar blocks in the score", 'Person Say Thing/scores/No Person Say score.txt (sha 81d92a17...)', 'reproduced', 'source recording and writer [not recorded]: nothing to reconstruct against')
    add('C15-i', 'same', '72,615 occurrences drawn from the 33-word vocabulary', f"{n['words']} words, {n['distinct']} distinct, off-list {n['off_list']}; {n['equals']} '=' characters, all in rule lines", 'same', 'reproduced')
    add('C15-j', 'same', 'renderer selected F minor and 150 BPM', 'decoder message "I\'m using F minor at 150 BPM"', 'Codex rollout 01a1f89b (GPT-6.2 Astra, max)', 'reproduced')
    stems = [du[k]['seconds'] for k in ('no-person-bass.wav', 'no-person-drums.wav', 'no-person-melody.wav', 'no-person-vocal-synth.wav')]
    add('C15-k', 'same', 'four synchronized 133.80-second stems', f"stems {stems}; mix {du['no-person-say.wav']['seconds']}", 'media/no-person-*.wav (WAV headers)', 'reproduced')
    gs = sc['Go-See full score.txt']
    add('C15-l', 'App. Video', 'Go-See score: 88,660 alphabetic occurrences of all 33 words', f"{gs['words']} words, {gs['distinct']} distinct, off-list {gs['off_list']}", 'Person Say Thing/scores/Go-See full score.txt (sha dfcc31ec...)', 'reproduced', 'writer [not recorded]')
    add('C15-m', 'same', 'Two implementations recover 17 sections', f"score has {g['sections']} explicit 'PLACE IN GO-SEE:' headings; Fable renderer {M['fable_renderer']['sections']}, Astra renderer {M['astra_renderer']['sections']}; the source cue sheet lists {len(M['source_cues'])} sections",
        'score + music-video/src/skeleton.json + Psycho God - Speaking in Tongues.html', 'mismatch', 'counts of explicit markup that both parsers split on; not recovered from the source')
    add('C15-n', 'same', '347 shots', f"{g['shots']} 'SEE (...)' markers (last section = {g['last_section_shots']} credit cards); frame reference counts {M['frame_reference_shots']} picture shots + 17 credit cards", 'same + scores/Frame reference.txt', 'mismatch',
        'the score\'s own shot count, parsed identically by both programs; the source partition differs')
    add('C15-o', 'same', 'over 427 seconds', f"sum of counted 'go' units in section headers = {g['stated_total_go']}; go defined as the time to say 'person do thing'", 'score', 'reproduced-with-caveat', 'timing is transmitted by unary counting, decoded by arithmetic')
    add('C15-p', 'same', 'source film lasts 427.708 s', f"video track {vtrack['mdhd_duration_s']:.4f} s = {vtrack['sample_count']} frames / {vtrack['fps']:.0f} fps; container (mvhd) {st['mvhd_duration_s']:.3f} s", 'media/speaking-in-tongues.mp4 (mdhd, stsz, mvhd)', 'reproduced-with-caveat',
        'evidence.json and the launch kit use 427.758 (container/audio); state which duration is meant')
    add('C15-q', 'same', 'pickup begins at 18.75 s in the source', cues.get('Drifter and pickup mirror'), 'score-data.js cues <- scores/Video cue sheet.md <- Claude frame reference SHOT 017 00:18.750', 'reproduced-with-caveat', 'source time measured by a model-written frame reference, not independently')
    add('C15-r', 'same', '19.00 in the generated-image reconstruction', starts.get('The traveler and the truck'), 'shot plan in Psycho God - Speaking in Tongues.html (= cumulative go count 12+2+5)', 'reproduced')
    add('C15-s', 'same', 'band enters at 57.04 and 57.00 s', f"{cues.get('Full band and prison crosscuts')} vs {starts.get('The band enters')}", 'same two sources', 'reproduced-with-caveat', '57 = 12+2+5+21+17 counted go units written by the score\'s author')
    add('C15-t', 'same', 'credits begin at 351.25 and 350.00 s', f"{cues.get('End credits')} vs {starts.get('End credits')}", 'same two sources', 'reproduced-with-caveat')
    add('C15-u', 'same', 'Bruce Dickinson and Leo Liberti co-directed the source film', 'credited on screen per figure-evidence.json; English treatment says "created and directed by BD and Leo Liberti"', 'anc/figure-evidence.json film.credit', 'not-checked')
    sv = M['svg_cohort']
    add('C15-v', 'same', 'In the broader masked-image cohort, 105 of 120 assignments returned an SVG', f"{sv['recount_with_svg']}/{sv['recount_samples']} (data.json svg_count {sv['svg_count']}); sources {sv['sources']}; prompts {sv['prompt_versions']}", 'site/review/svg-reconstructions/data.json samples', 'reproduced-with-caveat',
        'the cohort is images A and B (rainforest, collage), not Storm, with two prompt versions; it has no bearing on the video paragraph it sits in')
    add('C15-w', 'Figure media caption', 'actual images from two renderings at 24.0 seconds', f"selected_pts {fig['film']['selected_pts']}", 'anc/figure-evidence.json', 'not-checked', 'needs video decoding; generated still from go-see.mp4 (GPT-6.2 Astra + OpenAI image generation), procedural still from the Fable 5.2 browser renderer')
    add('C15-x', 'Figure media caption', 'approximate source-frame object positions', f"hand-typed boxes {fig['film']['source_annotation']['objects']}", 'anc/paper_assets.py lines 151-153', 'reproduced-with-caveat', 'annotation typed by the assistant after viewing one source frame; unblinded')
    add('C15-y', 'App. Video', 'generated-image reconstruction (decoder unnamed)', f"go-see.mp4 sha {M['inputs'][[k for k in M['inputs'] if k.endswith('go-see.mp4')][0]][:12]} == video embedded in the Codex output page: {M['astra_page_embedded_mp4'][0][:12]}", 'Codex rollout 01a1f618', 'reproduced',
        'made by GPT-6.2 Astra (max) with the OpenAI image-generation tool and macOS speech voices; its first directory listing showed six file names containing the film title')
    with open(D / 'media_claims.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); [w.writerow(r) for r in rows]
    from collections import Counter
    print(len(rows), 'claims', Counter(r['status'] for r in rows))

if __name__ == '__main__':
    main()
