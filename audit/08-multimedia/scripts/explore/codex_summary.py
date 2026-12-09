"""Exploration helper: summarise Codex rollouts (cwd, model, effort, tools, attachments, first user messages).
Usage: python3 -B -I scripts/explore/codex_summary.py <rollout.jsonl.zst> [...]  (needs zstandard)."""
import sys, json, io, re, zstandard
def iter_lines(path):
    with open(path,'rb') as fh:
        r=zstandard.ZstdDecompressor().stream_reader(fh)
        for line in io.TextIOWrapper(r,encoding='utf-8',errors='replace'):
            yield line
for path in sys.argv[1:]:
    meta={}; users=[]; models=set(); efforts=set(); attach=[]; tools={}
    for line in iter_lines(path):
        try:o=json.loads(line)
        except Exception: continue
        t=o.get('type'); p=o.get('payload') or {}
        if t=='session_meta':
            meta={'cwd':p.get('cwd'),'originator':p.get('originator'),'ts':p.get('timestamp'),'source':p.get('source')}
        elif t=='turn_context':
            models.add(p.get('model')); efforts.add(p.get('effort') or (p.get('collaboration_mode') or {}).get('settings',{}).get('reasoning_effort'))
        elif t=='response_item' and p.get('type')=='message' and p.get('role')=='user':
            for c in p.get('content') or []:
                ct=c.get('type')
                if ct=='input_text':
                    tx=c.get('text','')
                    if tx.startswith('# AGENTS.md') or tx.startswith('<environment_context>') or tx.startswith('<skills') or tx.startswith('<user_instructions'): continue
                    users.append(tx)
                else:
                    attach.append(ct + ':' + json.dumps({k:v for k,v in c.items() if k!='image_url'})[:200])
        elif t=='response_item' and p.get('type') in ('function_call','custom_tool_call','local_shell_call','web_search_call'):
            nm=p.get('name') or p.get('type'); tools[nm]=tools.get(nm,0)+1
    print('=====',path.split('/')[-1])
    print('meta',meta,'models',models,'efforts',efforts)
    print('tools',tools)
    print('attachments',attach[:6])
    print('n_user_msgs',len(users))
    for i,u in enumerate(users[:3]):
        print(f'  USER[{i}] len={len(u)}: '+u[:900].replace('\n',' / '))
