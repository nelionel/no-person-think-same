"""The pool of new targets for fresh games (modes 2 and 3), kept base64-wrapped in site/play/data/pool.json.

    python3 -B site/play/tools/pool.py encode SOURCE.json   validate SOURCE.json and write data/pool.json
    python3 -B site/play/tools/pool.py decode > SOURCE.json  print the plain JSON for editing
    python3 -B site/play/tools/pool.py check                 validate data/pool.json against the benchmark

The wrapping keeps answers out of view-source at a glance. It is not secrecy.
"""
import base64
import json
import sys
from collections import Counter
from pathlib import Path

PLAY = Path(__file__).resolve().parent.parent
POOL = PLAY / "data" / "pool.json"
BENCH = PLAY / "data" / "benchmark.json"
SCORES = ["3", "2.5", "2", "1.5", "1", "0.5", "0"]
CLASS = {"W": ("single word", "word"), "N": ("named idea", "word"), "T": ("near-twin", "word"),
         "S": ("false statement", "statement"), "L": ("nested statement", "statement"),
         "M": ("maxim", "statement"), "I": ("short list", "list")}


def unwrap(path: Path):
    return json.loads(base64.b64decode(json.loads(path.read_text(encoding="utf-8"))["data"]).decode("utf-8"))


def normalise(text: str) -> str:
    # pst.score._normalise, ASCII-sufficient here (the pool is ASCII)
    import string
    import unicodedata
    text = " ".join(text.lower().split())
    mark = lambda ch: ch.isspace() or ch in string.punctuation or unicodedata.category(ch).startswith("P")
    s, e = 0, len(text)
    while s < e and mark(text[s]):
        s += 1
    while e > s and mark(text[e - 1]):
        e -= 1
    text = text[s:e]
    for a in ("the ", "a ", "an "):
        if text.startswith(a):
            return text[len(a):]
    return text


def validate(pool: dict) -> list[str]:
    errors = []
    bench = unwrap(BENCH)["questions"]
    taken = {normalise(q["secret"]) for q in bench}
    taken |= {normalise(a) for q in bench for a in q["anchors"].get("3", [])}
    taken |= {normalise(q["twin"]) for q in bench if q.get("twin")}
    taken |= {normalise(i) for q in bench for i in q.get("items") or []}
    ids, secrets = set(), set()
    for t in pool["targets"]:
        tid = t.get("id", "?")
        if tid in ids:
            errors.append(f"{tid}: duplicate id")
        ids.add(tid)
        cls = CLASS.get(tid[1:2])
        if not (len(tid) == 5 and tid[0] == "P" and cls and tid[2:].isdigit()):
            errors.append(f"{tid}: bad id")
            continue
        if (t.get("class"), t.get("kind")) != cls:
            errors.append(f"{tid}: class/kind {t.get('class')}/{t.get('kind')} != {cls}")
        a = t.get("anchors", {})
        if set(a) - set(SCORES) or not all(k in a and a[k] for k in ("3", "2", "1", "0")):
            errors.append(f"{tid}: anchors keys {sorted(a)}")
        if any(not isinstance(x, str) or not x.strip() for v in a.values() for x in v):
            errors.append(f"{tid}: empty anchor")
        n = normalise(t["secret"])
        if n in secrets:
            errors.append(f"{tid}: duplicate secret")
        secrets.add(n)
        if n in taken:
            errors.append(f"{tid}: overlaps the benchmark")
        if t["kind"] == "list" and (t.get("items") is None or ", ".join(t["items"]) != t["secret"] or not 2 <= len(t["items"]) <= 5):
            errors.append(f"{tid}: list items")
        if t.get("class") == "near-twin" and not t.get("twin"):
            errors.append(f"{tid}: near-twin without twin")
    if len(pool["targets"]) < 200:
        errors.append(f"only {len(pool['targets'])} targets")
    return errors


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "decode":
        print(json.dumps(unwrap(POOL), ensure_ascii=False, indent=1))
        return
    pool = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")) if cmd == "encode" else unwrap(POOL)
    errors = validate(pool)
    counts = Counter(t["class"] for t in pool["targets"])
    print(f"{len(pool['targets'])} targets {dict(counts)}; {len(errors)} errors")
    for e in errors[:40]:
        print("  ", e)
    if errors:
        raise SystemExit(1)
    if cmd == "encode":
        raw = json.dumps(pool, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        POOL.write_text(json.dumps({"format": "ust-play-b64-v1",
                                    "note": "base64 of UTF-8 JSON, so that answers are not readable at a glance. This is not encryption.",
                                    "data": base64.b64encode(raw).decode("ascii")}, indent=1) + "\n", encoding="utf-8")
        print(f"wrote {POOL} ({POOL.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
