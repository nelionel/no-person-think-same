"""Exploration helper: list tool inputs in a Claude Code transcript that mention the source media, Downloads, web tools or titles.
Usage: python3 -B -I scripts/explore/scan_cc.py <session.jsonl>"""
import json,sys,re
pat=re.compile(r'(Sound&Video|Documents/ChatGPT|speaking-in-tongues|Frame reference|cue sheet|youtube|dickinson|psycho|bruce|tongues|snapyt|\.mp4|webfetch|websearch|https?://[a-z0-9.-]+|tianshi|天使|go-see\.mp4|compact-chinese)',re.I)
path=sys.argv[1]
hits=[]
for ln,line in enumerate(open(path,encoding='utf-8',errors='replace')):
    try: o=json.loads(line)
    except Exception: continue
    if o.get('type')!='assistant': continue
    for c in (o.get('message',{}).get('content') or []):
        if isinstance(c,dict) and c.get('type')=='tool_use':
            s=json.dumps(c.get('input'),ensure_ascii=False)
            for m in pat.finditer(s):
                a=max(0,m.start()-90); b=min(len(s),m.end()+90)
                ctx=s[a:b].replace('\\n',' ')
                if re.search(r'localhost|127\.0\.0\.1|w3\.org',ctx): continue
                hits.append((ln,c.get('name'),m.group(0),ctx))
for h in hits[:80]: print(h[0],h[1],'|',h[2],'|',h[3])
print('TOTAL',len(hits))
