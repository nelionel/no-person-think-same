"""Exploration helper: print tool calls, outputs and assistant messages of one Codex rollout, optionally filtered by a regex.
Usage: python3 -B -I scripts/explore/codex_tools.py <rollout.jsonl.zst> [max_chars] [regex]  (needs zstandard)."""
import sys, json, io, re, zstandard
path=sys.argv[1]; maxc=int(sys.argv[2]) if len(sys.argv)>2 else 600
filt=re.compile(sys.argv[3],re.I) if len(sys.argv)>3 else None
def iter_lines(path):
    with open(path,'rb') as fh:
        r=zstandard.ZstdDecompressor().stream_reader(fh)
        for line in io.TextIOWrapper(r,encoding='utf-8',errors='replace'):
            yield line
for line in iter_lines(path):
    try:o=json.loads(line)
    except Exception: continue
    t=o.get('type'); p=o.get('payload') or {}; ts=o.get('timestamp','')
    if t!='response_item': continue
    pt=p.get('type')
    if pt in ('custom_tool_call','function_call'):
        s=p.get('input') or p.get('arguments') or ''
        if filt and not filt.search(s): continue
        print(f'[{ts}] CALL {p.get("name")}: '+s[:maxc].replace('\n',' ⏎ '))
    elif pt in ('custom_tool_call_output','function_call_output'):
        out=p.get('output'); s=json.dumps(out,ensure_ascii=False) if not isinstance(out,str) else out
        if filt and not filt.search(s): continue
        print(f'[{ts}] OUT: '+s[:maxc].replace('\\n',' ⏎ '))
    elif pt=='message' and p.get('role')=='assistant':
        s=' '.join(c.get('text','') for c in p.get('content') or [])
        if filt and not filt.search(s): continue
        print(f'[{ts}] ASSISTANT: '+s[:maxc].replace('\n',' ⏎ '))
    elif pt in ('web_search_call','image_generation_call'):
        print(f'[{ts}] {pt}: '+json.dumps(p)[:maxc])
