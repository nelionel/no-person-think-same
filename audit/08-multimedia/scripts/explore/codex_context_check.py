"""Exploration helper: for Codex rollouts, report sandbox settings, web-search calls, memory items, and title words present before the first tool call.
Usage: python3 -B -I scripts/explore/codex_context_check.py <rollout.jsonl.zst> [...]  (needs the zstandard module)."""
import sys, json, io, re, zstandard
pat=re.compile(r'(psycho|dickinson|bruce|tongues|tianshi|天使|snapyt|go-see|squishy|frame reference|memor)',re.I)
for path in sys.argv[1:]:
    types={}; pre_hits=[]; first_tool=False; ws=0; settings=None
    with open(path,'rb') as fh:
        r=zstandard.ZstdDecompressor().stream_reader(fh)
        for line in io.TextIOWrapper(r,encoding='utf-8',errors='replace'):
            try:o=json.loads(line)
            except Exception: continue
            t=o.get('type'); p=o.get('payload') or {}
            k=(t,p.get('type')); types[k]=types.get(k,0)+1
            if t=='response_item' and p.get('type') in ('web_search_call',): ws+=1
            if t=='turn_context' and settings is None:
                settings={'sandbox':(p.get('sandbox_policy') or {}).get('type'),'perm':(p.get('permission_profile') or {}).get('type'),'model':p.get('model'),'effort':p.get('effort')}
            if t=='response_item' and p.get('type') in ('custom_tool_call','function_call','local_shell_call'): first_tool=True
            if not first_tool and t in ('response_item','world_state','session_meta','turn_context'):
                s=json.dumps(p,ensure_ascii=False)
                for m in pat.finditer(s):
                    a=max(0,m.start()-80); b=min(len(s),m.end()+80)
                    pre_hits.append((t,p.get('type') or p.get('role'),s[a:b].replace('\\n',' ')))
    print('=====',path.split('/')[-1]); print(' settings',settings,'web_search_calls',ws)
    mm=[k for k in types if 'memory' in str(k).lower()]
    print(' memory-related item types',mm)
    for h in pre_hits[:12]: print('  PRE-TOOL CONTEXT HIT',h[0],h[1],'|',h[2][:220])
    print('  total pre-tool hits',len(pre_hits))
