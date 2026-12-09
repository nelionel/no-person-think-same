"""Rewrite non-ASCII characters in hand-written JS modules as \\uXXXX escapes (BMP only).

Literal U+2028/U+2029 end a regular-expression literal, so the harness modules keep
every non-ASCII character escaped. Generated data (protocol-data.js) is left alone.
"""
import sys
from pathlib import Path

for name in sys.argv[1:]:
    p = Path(name)
    s = p.read_text(encoding="utf-8")
    out = []
    for ch in s:
        o = ord(ch)
        if o < 128:
            out.append(ch)
        elif o <= 0xFFFF:
            out.append("\\u%04x" % o)
        else:
            raise SystemExit(f"{name}: astral character U+{o:X}; write it as an escape by hand")
    t = "".join(out)
    if t != s:
        p.write_text(t, encoding="utf-8")
        print(f"escaped {sum(1 for c in s if ord(c) > 127)} characters in {name}")
