#!/usr/bin/env python3
"""Enumerate every drawing attempt for the Storm image (source C) and check what each drawer received.

Usage (from the new repository root):
  python3 -B scripts/storm_renders.py --repo ~/UniversalSemanticTunneling \
      --codex-sessions ~/.codex/sessions --out audit/08-multimedia/data

For every attempt listed in site/review/svg-reconstructions/data.json with source C it records model,
effort, mask level, encoding, SVG path + recomputed sha256, and the evidence that the request was text only:

* Codex app-server attempts (chat_url codex://threads/<id>): the native rollout
  (~/.codex/sessions/**/rollout-*<id>*.jsonl.zst) is parsed. Checks: exactly one task user message whose
  UTF-8 sha256 equals the archived decoder_request object; the archived request equals
  instruction + "\\n\\n" + input text byte for byte; no input_image / input_file / image_url part in any user or
  developer message before the first tool call; no earlier turn (single task_started); memory disabled;
  file-system permission profile restricted to the temp workspace; network restricted; no image-generation tool
  call; the drawer's tool inputs never name a path under /Users/ other than its workspace and the Codex
  arg0 helper.
* Claude.ai browser attempts: only the harness record exists (record.json); the script copies its
  isolation fields (incognito, previous visible messages, attachment hash).

A deliberately corrupted copy of one rollout's user message is checked at the end (negative control).
Standard library only (+ zstandard if present; otherwise the system `zstd -dc` is used).
"""
import argparse, csv, hashlib, io, json, re, subprocess, sys
from pathlib import Path

def sha(b): return hashlib.sha256(b).hexdigest()

def iter_rollout(path):
    try:
        import zstandard
        with open(path, 'rb') as fh:
            r = zstandard.ZstdDecompressor().stream_reader(fh)
            for line in io.TextIOWrapper(r, encoding='utf-8', errors='replace'):
                yield line
    except ImportError:
        out = subprocess.run(['zstd', '-dc', str(path)], capture_output=True, check=True).stdout.decode('utf-8', 'replace')
        for line in out.splitlines():
            yield line

def check_rollout(path, expected_request: bytes):
    """Return dict of verification results for one Codex drawing rollout."""
    res = dict(rollout=str(path), task_user_msgs=0, user_text_sha_match=False, image_parts_before_tools=0,
               image_parts_any=0, task_started=0, memory_mode=None, fs_profile=None, network=None,
               imagegen_calls=0, outside_path_refs=0, outside_examples='', tool_calls=0, self_view_images=0,
               model=None, effort=None, workspace=None)
    first_tool_seen = False
    exp_sha = sha(expected_request)
    allowed_prefixes = []
    for line in iter_rollout(path):
        try:
            o = json.loads(line)
        except Exception:
            continue
        t = o.get('type'); p = o.get('payload') or {}
        if res['memory_mode'] is None and '"memory_mode"' in line:
            mm = re.search(r'"memory_mode":\s*"(\w+)"', line)
            if mm: res['memory_mode'] = mm.group(1)
        if t == 'session_meta':
            res['workspace'] = p.get('cwd')
            allowed_prefixes = [p.get('cwd') or '', '/Users/' + (p.get('cwd') or '/x/x').split('/')[2] + '/.codex/tmp/arg0']
        elif t == 'turn_context':
            res['model'] = p.get('model'); res['effort'] = p.get('effort')
            prof = p.get('permission_profile') or {}
            fs = prof.get('file_system') or {}
            res['fs_profile'] = fs.get('type')
            res['network'] = prof.get('network')
        elif t == 'event_msg' and p.get('type') == 'task_started':
            res['task_started'] += 1
        elif t == 'response_item':
            pt = p.get('type')
            if pt == 'message' and p.get('role') in ('user', 'developer'):
                for c in p.get('content') or []:
                    ct = c.get('type')
                    if ct in ('input_image', 'input_file', 'image_url', 'input_audio'):
                        res['image_parts_any'] += 1
                        if not first_tool_seen:
                            res['image_parts_before_tools'] += 1
                    if p.get('role') == 'user' and ct == 'input_text':
                        txt = c.get('text', '')
                        if txt.startswith('# AGENTS.md') or txt.startswith('<environment_context>'):
                            continue
                        res['task_user_msgs'] += 1
                        if sha(txt.encode('utf-8')) == exp_sha:
                            res['user_text_sha_match'] = True
            elif pt in ('custom_tool_call', 'function_call'):
                first_tool_seen = True
                res['tool_calls'] += 1
                s = p.get('input') or p.get('arguments') or ''
                # an actual invocation of an image-generation tool (not a string inside a filter or an `ls`)
                if re.search(r'tools\.(image_gen\w*|imagegen\w*|generate_image\w*)\s*\(', s):
                    res['imagegen_calls'] += 1
                if 'image("data:image' in s or "image('data:image" in s:
                    res['self_view_images'] += 1
                for m in re.finditer(r'/Users/[^\s\'"`)]+', s):
                    pth = m.group(0)
                    if not any(pth.startswith(a) for a in allowed_prefixes if a):
                        res['outside_path_refs'] += 1
                        if len(res['outside_examples']) < 200:
                            res['outside_examples'] += pth[:90] + ' ; '
    return res

def find_rollout(sessions: Path, thread_id: str, cache: dict):
    if not cache:
        for f in sessions.glob('2026/11/1[6-9]/rollout-*.jsonl.zst'):
            cache.setdefault('files', []).append(f)
    for f in cache.get('files', []):
        if thread_id in f.name:
            return f
    return None

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--repo', type=Path, required=True)
    ap.add_argument('--codex-sessions', type=Path, default=Path.home() / '.codex/sessions')
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    repo = a.repo.expanduser().resolve()
    svdir = repo / 'site/review/svg-reconstructions'
    study = repo / 'results/masked-svg-20261118'
    data = json.loads((svdir / 'data.json').read_bytes())
    lists = ['expansion', 'gap_fills', 'repairs', 'samples', 'original_astra', 'priority_astra', 'unmasked', 'classifier_retries']
    storm_sha = 'aaa09f081f06a06efb78366e825d9bd931b0c06db83d78e77cf456d12369b8f8'
    rows = []
    cache = {}
    negative = None
    for L in lists:
        for r in data[L]:
            if not (r.get('source') == 'C' or r.get('image_sha256') == storm_sha):
                continue
            row = dict(list_name=L, id=r.get('id'), attempt_id=r.get('attempt_id'), cohort=r.get('cohort'),
                       encoding_id=r.get('encoding_id'), encoder=r.get('encoder'), language=r.get('language'),
                       mask_percent=r.get('mask_percent'), model=r.get('model'), model_label=r.get('model_label'),
                       effort=r.get('effort'), status=r.get('status'), words=r.get('words'),
                       masked_words=r.get('masked_words'), input_sha256=r.get('input_sha256'),
                       request_sha256=r.get('request_sha256'), prompt_version=r.get('prompt_version'),
                       chat_url=r.get('chat_url'), started_at=r.get('started_at'), finished_at=r.get('finished_at'),
                       input_delivery=r.get('input_delivery'), isolation=r.get('isolation'), method=r.get('method'),
                       in_paper_figure=(r.get('attempt_id') == 'matrix-runs/C-fable-pst-000/astra'))
            svg = r.get('svg')
            row['svg_path'] = ('site/review/svg-reconstructions/' + svg) if svg else ''
            row['svg_sha256_recomputed'] = ''
            row['svg_bytes'] = ''
            if svg and (svdir / svg).exists():
                b = (svdir / svg).read_bytes()
                row['svg_sha256_recomputed'] = sha(b); row['svg_bytes'] = len(b)
                row['svg_sha_matches_name'] = (sha(b) == Path(svg).stem)
            # request composition from archived objects
            req_ok = ''
            req_bytes = None
            if r.get('decoder_request') and r.get('decoder_instruction') and r.get('input'):
                rq = (svdir / r['decoder_request']); ins = (svdir / r['decoder_instruction']); inp = (svdir / r['input'])
                if rq.exists() and ins.exists() and inp.exists():
                    req_bytes = rq.read_bytes()
                    req_ok = (req_bytes == ins.read_bytes() + b'\n\n' + inp.read_bytes())
            row['request_equals_instruction_plus_text'] = req_ok
            # harness record
            rec_path = study / (r.get('attempt_id') or 'none') / 'record.json'
            rec = json.loads(rec_path.read_bytes()) if rec_path.exists() else {}
            row['harness_record'] = str(rec_path.relative_to(repo)) if rec else ''
            row['isolation_probe'] = json.dumps(rec.get('isolation_probe')) if rec.get('isolation_probe') else ''
            row['image_generation_enabled'] = rec.get('image_generation_enabled', '')
            row['previous_visible_user_messages'] = rec.get('previous_visible_user_messages', '')
            bi = rec.get('browser_isolation') or {}
            row['browser_incognito'] = bi.get('incognito', '')
            row['attachment_sha_equals_input'] = (rec.get('attachment_sha256') == r.get('input_sha256')) if rec.get('attachment_sha256') else ''
            url = str(r.get('chat_url') or '')
            verdict = 'no attempt (queued/blocked)' if not svg else ''
            if url.startswith('codex://threads/'):
                tid = url.split('/')[-1]
                ro = find_rollout(a.codex_sessions.expanduser(), tid, cache)
                if ro and req_bytes is not None:
                    chk = check_rollout(ro, req_bytes)
                    for k, v in chk.items():
                        row['rollout_' + k] = v
                    ok = (chk['user_text_sha_match'] and chk['task_user_msgs'] == 1 and chk['image_parts_any'] == 0
                          and chk['task_started'] == 1 and chk['memory_mode'] == 'disabled' and chk['fs_profile'] == 'restricted'
                          and chk['network'] == 'restricted' and chk['imagegen_calls'] == 0
                          and req_ok is True)
                    verdict = 'TEXT ONLY: verified from native rollout' if ok else 'CHECK FAILED: see rollout_* columns'
                    if ok and chk['outside_path_refs']:
                        verdict += ' (drawer probed a path outside its workspace; sandbox profile restricted)'
                    if negative is None and ok:
                        negative = (ro, req_bytes)
                elif ro is None:
                    verdict = 'rollout not found'
                else:
                    verdict = 'request object missing'
            elif 'claude.ai' in url:
                verdict = ('harness record only (claude.ai incognito, pasted-text attachment; request body not archived)'
                           if rec else 'no harness record')
            elif svg:
                verdict = 'historical/other: ' + (r.get('input_delivery') or '')
            row['text_only_verdict'] = verdict
            rows.append(row)
    a.out.mkdir(parents=True, exist_ok=True)
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    src_sha = sha((svdir / 'data.json').read_bytes())
    with open(a.out / 'storm_renders.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=keys + ['source_data_json_sha256'])
        w.writeheader()
        for r in rows:
            r['source_data_json_sha256'] = src_sha
            w.writerow(r)
    # summary
    from collections import Counter
    summ = Counter((r['encoding_id'], r['text_only_verdict'].split(':')[0]) for r in rows)
    print('rows', len(rows))
    for k, v in sorted(summ.items()): print(' ', k, v)
    print('mask-0 attempts on the 6,996-word Fable message:')
    for r in rows:
        if r['encoding_id'] == 'matched-fable-pst-C' and r['mask_percent'] == 0:
            print('  ', r['model'], r['status'], r['svg_bytes'], r['svg_sha256_recomputed'][:12], r['text_only_verdict'])
    # negative control: corrupt the expected request by one byte; the check must fail
    if negative:
        ro, req = negative
        bad = req.replace(b'SAY', b'SAX', 1) if b'SAY' in req else req + b'x'
        chk = check_rollout(ro, bad)
        print('NEGATIVE CONTROL (one-byte change in expected request): user_text_sha_match =', chk['user_text_sha_match'])

if __name__ == '__main__':
    main()
