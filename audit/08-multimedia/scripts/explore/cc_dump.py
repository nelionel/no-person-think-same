"""Exploration helper: dump entries [start, end] of one Claude Code transcript (.jsonl) with tool calls and results.
Usage: python3 -B scripts/explore/cc_dump.py <session.jsonl> <start_line> <end_line> [max_chars]
Reads ~/.claude/projects transcripts (outside the research checkout)."""
import json,sys
path=sys.argv[1]; start=int(sys.argv[2]); end=int(sys.argv[3]); maxc=int(sys.argv[4]) if len(sys.argv)>4 else 3000
for ln,line in enumerate(open(path,encoding='utf-8',errors='replace')):
    if ln<start: continue
    if ln>end: break
    try: o=json.loads(line)
    except Exception: continue
    t=o.get('type'); ts=o.get('timestamp','')
    msg=o.get('message',{}) or {}
    cont=msg.get('content')
    if isinstance(cont,str):
        print(f'--- {ln} {t} {ts} TEXT: {cont[:maxc]}')
        continue
    for c in (cont or []):
        if not isinstance(c,dict): continue
        ct=c.get('type')
        if ct=='text': print(f'--- {ln} {t} {ts} text: {c["text"][:maxc]}')
        elif ct=='tool_use': print(f'--- {ln} {t} {ts} TOOL_USE {c.get("name")}: {json.dumps(c.get("input"),ensure_ascii=False)[:maxc]}')
        elif ct=='tool_result':
            r=c.get('content')
            if isinstance(r,list): r=' '.join(x.get('text','') for x in r if isinstance(x,dict))
            print(f'--- {ln} {t} {ts} RESULT: {str(r)[:maxc]}')
        elif ct=='thinking': print(f'--- {ln} {t} {ts} thinking: {c.get("thinking","")[:maxc]}')
