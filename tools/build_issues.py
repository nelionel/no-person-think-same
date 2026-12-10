#!/usr/bin/env python3
"""Build the list of known issues from the red-team findings.

Inputs
  audit/<nn>-<name>/findings.json   one list per audit: {id, severity, title, what, evidence, affects, label, recommended_action}
  audit/dispositions.json           what was done about each finding: {id: {"status", "action", "where": [{"file", "quote"}]}}
  audit/limits.json                 the short list at the top of KNOWN_ISSUES.md: what the data cannot show,
                                    each line naming the findings behind it; numbers are written {{MacroName}}

Outputs
  KNOWN_ISSUES.md                   one page: what the data cannot show, what is open, the critical and major findings
  audit/ISSUES.md                   every finding with what was done, and the checks that came back clean

Statuses
  fixed       the data, a check, the site or a document in this repository changed because of it
  stated      the limit is stated in this repository where the result is reported
  withdrawn   the first draft's claim is not made anywhere in this repository
  listed      recorded; it bears on no claim made here
  open        needs new data or a decision by the author

A disposition may say where the fix or the statement is: a file and a phrase quoted from it. This script
fails if the file is missing or the phrase is no longer in it, so "stated" cannot quietly stop being true.

    python3 -B tools/build_issues.py
    python3 -B tools/build_issues.py --check     # fail if an output is stale or a quoted phrase is gone
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_post import macros  # noqa: E402  (the generated numbers, by macro name)

ORDER = {"critical": 0, "major": 1, "minor": 2, "note": 3, "clean": 4}
STATUSES = {
    "fixed": "the data, a check, the site or a document in this repository changed because of it",
    "stated": "the limit is stated in this repository where the result is reported",
    "withdrawn": "the first draft's claim is not made anywhere in this repository",
    "listed": "recorded; it bears on no claim made here",
    "open": "needs new data or a decision by the author",
}
AUDITS = {
    "01-decoder-inputs": "What reached the reader besides the message",
    "02-encoding-schemes": "Cipher or meaning",
    "03-erasure": "The erasure experiment",
    "04-scoring": "Grades and the judge",
    "05-claims-reproduction": "Reproducing the first draft's numbers",
    "06-short-encodings": "Short messages and unusual vocabularies",
    "07-reasoning": "Reasoning traces and decoding without reasoning",
    "08-multimedia": "Image, sound and film",
    "09-other-masking": "Other masking studies",
    "10-references": "Citations and prior work",
    "11-gpt62-ratings": "The GPT-6.2 ratings",
    "12-global-ratings": "One rating scale and the effort analysis",
    "13-prompts-and-requests": "Prompts and requests",
    "14-robust-ratings": "The robust rating and the games of 2 December",
}


def squash(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def load() -> tuple[list[dict], list[str]]:
    disp = json.loads((ROOT / "audit" / "dispositions.json").read_text(encoding="utf-8"))
    out, problems, texts = [], [], {}
    for path in sorted((ROOT / "audit").glob("*/findings.json")):
        audit = path.parent.name
        for f in json.loads(path.read_text(encoding="utf-8")):
            d = disp.get(f["id"], {})
            sev = f.get("severity", "note").lower()
            sev = sev if sev in ORDER else "note"
            status = d.get("status", "clean" if sev == "clean" else "listed")
            if sev != "clean" and status not in STATUSES:
                problems.append(f"{f['id']}: unknown status {status!r}")
            where = d.get("where", []) or []
            for w in where:
                file = ROOT / w["file"]
                if not file.exists():
                    problems.append(f"{f['id']}: {w['file']} does not exist")
                    continue
                if w.get("quote"):
                    if w["file"] not in texts:
                        texts[w["file"]] = squash(file.read_text(encoding="utf-8", errors="replace")) if file.is_file() else ""
                    if squash(w["quote"]) not in texts[w["file"]]:
                        problems.append(f"{f['id']}: {w['file']} no longer contains \"{w['quote']}\"")
            out.append({
                "id": f["id"], "audit": audit, "severity": sev,
                "title": f.get("title", "").strip(), "what": f.get("what", "").strip(),
                "affects": f.get("affects", []) or [], "label": f.get("label", ""),
                "recommended_action": f.get("recommended_action", ""),
                "status": status, "action": d.get("action", ""), "where": where,
            })
    ids = Counter(x["id"] for x in out)
    dup = [k for k, v in ids.items() if v > 1]
    if dup:
        raise SystemExit(f"duplicate finding ids: {dup}")
    unknown = sorted(set(disp) - set(ids))
    if unknown:
        raise SystemExit(f"dispositions.json names findings that do not exist: {unknown}")
    out.sort(key=lambda x: (ORDER[x["severity"]], x["audit"], x["id"]))
    return out, problems


def anchor(fid: str) -> str:
    return fid.lower()


def one_line(s: str) -> str:
    return re.sub(r"\s+", " ", s).replace("|", "/").strip()


def limits(items: list[dict], problems: list[str]) -> list[str]:
    path = ROOT / "audit" / "limits.json"
    if not path.exists():
        return []
    table = macros()
    known = {x["id"] for x in items}
    L = ["## What the data cannot show", ""]
    for n, lim in enumerate(json.loads(path.read_text(encoding="utf-8")), 1):
        def fill(m):
            if m.group(1) not in table:
                problems.append(f"limits.json: unknown number {m.group(1)}")
                return m.group(0)
            return table[m.group(1)]
        text = re.sub(r"\{\{([A-Za-z]+)\}\}", fill, lim["text"])
        for fid in lim.get("findings", []):
            if fid not in known:
                problems.append(f"limits.json: unknown finding {fid}")
        refs = ", ".join(f"[{fid}](audit/ISSUES.md#{anchor(fid)})" for fid in lim.get("findings", []))
        see = f" See [`{lim['see']}`]({lim['see']})." if lim.get("see") else ""
        L += [f"{n}. **{lim['title']}** {text}{see}" + (f" ({refs})" if refs else "")]
    return L + [""]


def front_page(items: list[dict], problems: list[str]) -> str:
    c = Counter(x["severity"] for x in items)
    s = Counter(x["status"] for x in items if x["severity"] != "clean")
    audits = len({x["audit"] for x in items})
    L = ["# Known issues", "",
         f"Before publishing anything we had AI systems attack the first draft of this work, the data behind it and, on 2 December,",
         f"the new rating: {audits} audits from 30 November to 2 December 2026, each with its findings, scripts and data in",
         "[`audit/`](audit/). They found",
         f"**{c['critical']} critical and {c['major']} major problems**, {c['minor']} minor ones and {c['note']} points worth a note;"
         f" {c['clean']} checks came back clean.",
         "This page says what that leaves standing. Every finding, with what was done about it, is in",
         "[`audit/ISSUES.md`](audit/ISSUES.md). Both are generated by `tools/build_issues.py`; nothing is listed by hand.", ""]
    L += limits(items, problems)
    still = [x for x in items if x["status"] == "open"]
    if still:
        L += ["## Still open", ""]
        for x in still:
            L.append(f"- [{x['id']}](audit/ISSUES.md#{anchor(x['id'])}) {one_line(x['title'])}. {one_line(x['action'])}")
        L.append("")
    L += ["## What happened to each finding", "", "| Status | Meaning | Findings |", "|---|---|---|"]
    for k, meaning in STATUSES.items():
        L.append(f"| {k} | {meaning} | {s[k]} |")
    L += ["", "## The critical and major findings", "", "| | Finding | Status |", "|---|---|---|"]
    for x in items:
        if x["severity"] in ("critical", "major"):
            mark = "**critical** " if x["severity"] == "critical" else ""
            L.append(f"| [{x['id']}](audit/ISSUES.md#{anchor(x['id'])}) | {mark}{one_line(x['title'])} | {x['status']} |")
    return "\n".join(L).rstrip() + "\n"


def full_list(items: list[dict]) -> str:
    c = Counter(x["severity"] for x in items)
    L = ["# Every finding of the audit", "",
         f"{c['critical']} critical, {c['major']} major, {c['minor']} minor, {c['note']} notes, and {c['clean']} checks that came back clean.",
         "The one-page summary is [`KNOWN_ISSUES.md`](../KNOWN_ISSUES.md). This file is generated by `tools/build_issues.py`.", "",
         "Severity: **critical** would reverse a headline claim of the first draft; **major** changes a reported number or",
         "how it should be read; **minor** is a slip of wording, precision or denominator; a **note** is a caveat.",
         "Codes such as C2 are the first draft's claims, listed in [`AGENT_CONTEXT.md`](AGENT_CONTEXT.md).",
         "PST-Elo, in these findings, is the first draft's combined rating, sqrt(writer × reader); since A12-F12 the",
         "combined rating is PELO, the mean (writer + reader) / 2.", "",
         "| Status | Meaning |", "|---|---|"]
    L += [f"| {k} | {v} |" for k, v in STATUSES.items()] + [""]
    for audit in sorted({x["audit"] for x in items}):
        group = [x for x in items if x["audit"] == audit]
        report = f"{audit}/REPORT.md" if (ROOT / "audit" / audit / "REPORT.md").exists() else f"{audit}/findings.json"
        L += [f"## {AUDITS.get(audit, audit)}", "", f"Report: [`{report}`]({report})", ""]
        for x in [g for g in group if g["severity"] != "clean"]:
            L += [f"### {x['id']}", "", f"**{x['title']}**", "",
                  f"*{x['severity']}* · status: **{x['status']}** · affects {', '.join(x['affects']) or 'no listed claim'}", "",
                  x["what"], ""]
            if x["action"]:
                L += [f"What was done: {x['action']}", ""]
            if x["where"]:
                files = list(dict.fromkeys(w["file"] for w in x["where"]))
                L += ["Where: " + "; ".join(f"[`{f}`](../{f})" for f in files), ""]
        clean = [g for g in group if g["severity"] == "clean"]
        if clean:
            L += ["Checks that came back clean:", ""]
            L += [f"- **{x['id']}** {x['title']}. {x['what']}" for x in clean]
            L.append("")
    return "\n".join(L).rstrip() + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    items, problems = load()
    targets = {ROOT / "KNOWN_ISSUES.md": front_page(items, problems), ROOT / "audit" / "ISSUES.md": full_list(items)}
    stale = []
    for path, text in targets.items():
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(str(path.relative_to(ROOT)))
        else:
            path.write_text(text, encoding="utf-8")
    c = Counter(x["severity"] for x in items)
    print(f"{len(items)} findings: " + ", ".join(f"{c[k]} {k}" for k in ORDER))
    for p in problems:
        print("ERROR " + p)
    if stale:
        print("STALE: " + ", ".join(stale))
    return 1 if stale or problems else 0


if __name__ == "__main__":
    sys.exit(main())
