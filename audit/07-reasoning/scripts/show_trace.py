"""Print the private reasoning and public text of one reply (by response id) from the scan outputs.
Usage: python3 -B audit/07-reasoning/scripts/show_trace.py RESPONSE_ID [--private-only] [--around REGEX --width N]"""
import argparse, glob, gzip, json, re
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument("rid"); ap.add_argument("--around"); ap.add_argument("--width", type=int, default=600)
ap.add_argument("--max", type=int, default=6000); ap.add_argument("--public", action="store_true")
a = ap.parse_args()
work = Path(__file__).resolve().parents[1] / "_work"
files = glob.glob(str(work / "runs-scan" / "texts-*.jsonl.gz")) + [str(work / "results-scan" / "results-texts.jsonl.gz")]
for fn in files:
    with gzip.open(fn, "rt") as fh:
        for line in fh:
            if a.rid not in line:
                continue
            r = json.loads(line)
            if r.get("response_id") != a.rid:
                continue
            meta = {k: r.get(k) for k in ("source", "line", "json_path", "role", "role_from_content", "model", "model_returned", "effort", "question_id", "game_id", "private_kind", "guess", "score_played")}
            print(json.dumps(meta))
            t = r["public_text"] if a.public else r["private_text"]
            print("chars:", len(t))
            if a.around:
                for m in re.finditer(a.around, t, re.I):
                    print("...", t[max(0, m.start() - a.width): m.end() + a.width].replace("\n", " "), "...\n")
            else:
                print(t[: a.max])
            raise SystemExit
print("not found")
