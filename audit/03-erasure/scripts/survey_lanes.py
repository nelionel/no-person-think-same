import json,sys,collections
from pathlib import Path
import argparse
ap=argparse.ArgumentParser(description="Exploratory survey of collection lanes for the 1,872 panel reads (superseded by extract_erasure.py).")
ap.add_argument("--repo",type=Path,required=True)
S=ap.parse_args().repo.expanduser()/"results/short-encodings-followup-20261118"
folders={"top":S,"native":S/"native","parallel":S/"native/parallel"}
recs=collections.defaultdict(list)
for name,f in folders.items():
    for p in sorted((f/"requests").glob("pdt-*.json")):
        d=json.loads(p.read_bytes())
        recs[p.stem].append((name,d))
print("distinct ids",len(recs))
print("copies dist",collections.Counter(len(v) for v in recs.values()))
c=collections.Counter()
for k,v in recs.items():
    for name,d in v:
        c[(name, d.get("state"), bool(d.get("administrative_hold")))]+=1
for x,n in sorted(c.items(),key=str):print(x,n)
pat=collections.Counter(tuple((n,d.get("state"),bool(d.get("administrative_hold"))) for n,d in v) for v in recs.values())
for x,n in pat.most_common():print(n,x)
# endpoint subset
pat=collections.Counter(tuple((n,d.get("state"),bool(d.get("administrative_hold"))) for n,d in v) for k,v in recs.items() if "-p000-" in k or "-p100-" in k)
print("ENDPOINT patterns");[print(n,x) for x,n in pat.most_common()]
keys=collections.Counter()
for k,v in recs.items():
    for name,d in v: keys.update(d.keys())
print(keys)
