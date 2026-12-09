#!/usr/bin/env python3
"""Build data/studies/multimedia-exploratory/ from local Codex reconstruction sessions.

Archives metadata and scrubbed text transcripts of exploratory video, audio, and portrait reconstruction Codex
sessions in ~/Documents/ChatGPT/Sound&Video, explicitly labelled `exploratory_uncontrolled` (see audit/08-multimedia).
Excludes unrelated personal/housekeeping chats (storage cleanup, Chipotle bot, local thread editor) and excludes all
copyrighted source/derivative media binaries (A8-F07) and base64 image blobs.

Writes to data/studies/multimedia-exploratory/:
  codex_sessions.csv          one row per exploratory Codex reconstruction session (model, sandbox, leak flags, rights)
  codex_transcripts.jsonl.gz  scrubbed user/assistant text turns and sanitized tool-call summaries (deterministic gzip)
  README.md                   explicit evidence-grade & rights caveats

Reads ~/.codex/sessions only; never writes there. Standard library + zstd CLI only.
"""
from __future__ import annotations

import argparse
import csv
import getpass
import gzip
import hashlib
import io
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "studies" / "multimedia-exploratory"
HOME = Path.home()
USER = getpass.getuser()

AUDITED_IDS = {
    "01a1f591", "01a1f594", "01a1f5ac", "01a1f5ae", "01a1f618", "01a1f89b", "01a1f8e4", "01a1fb94",
}
# Unrelated non-reconstruction chats whose cwd happened to be Sound&Video:
EXCLUDE_IDS = {
    "01a1fcc7",  # personal disk-storage cleanup
    "01a224c0",  # unrelated Chipotle bot question
    "01a2343f",  # local localhost:8794 / X-thread review session
    "01a23704",  # launch-kit and X-thread drafting chat (two rollouts); no reconstruction in it
}

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
KEY_RE = re.compile(r"(?:sk-or-v1-[A-Za-z0-9]{24,}|sk-ant-[A-Za-z0-9_\-]{24,}|sk-proj-[A-Za-z0-9_\-]{24,}|AIza[0-9A-Za-z_\-]{30,}|gh[pousr]_[A-Za-z0-9]{30,})")
# Every path on chatgpt.com, chat.openai.com and claude.ai is treated as private (conversations, shares, spaces,
# pages, projects, artifacts): only the bare home pages pass. Documentation lives on other hosts.
PRIV_LINK_RE = re.compile(r"https?://(?:www\.)?(?:claude\.ai|chatgpt\.com|chat\.openai\.com)/[A-Za-z0-9_\-/.~%?=&#+:@]+")
USER_PATH_RE = re.compile(r"/Users/[^/\s\"'`,)\]]+")
DATA_URI_RE = re.compile(r"data:image/[a-zA-Z0-9+.-]+;base64,[A-Za-z0-9+/=]{40,}")


def scrub(text: str) -> str:
    if not text:
        return ""
    s = text.replace(str(HOME), "~")
    s = USER_PATH_RE.sub("~", s)
    s = s.replace(USER, "<user>")
    if len(USER) > 8:
        s = s.replace(USER[:10], "<user>")
    s = PRIV_LINK_RE.sub("<private-link>", s)
    s = EMAIL_RE.sub("<redacted-email>", s)
    s = DATA_URI_RE.sub("<image-data-uri-omitted>", s)
    return s


def iter_rollout_lines(path: Path):
    if path.suffix == ".zst":
        p = subprocess.Popen(["zstd", "-dc", str(path)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        try:
            for raw in p.stdout:
                yield raw.decode("utf-8", errors="replace")
        finally:
            p.stdout.close()
            p.terminate()
            try:
                p.wait(timeout=2)
            except subprocess.TimeoutExpired:
                p.kill()
    else:
        with path.open("rb") as fh:
            for raw in fh:
                yield raw.decode("utf-8", errors="replace")


def classify_session(prompts: list[str], files_mentioned: list[str], source_touch: list[str]) -> tuple[str, str, str]:
    blob = (" ".join(prompts) + " " + " ".join(files_mentioned) + " " + " ".join(source_touch)).lower()
    if "good fast hot" in blob or "reconstruct_sound.py" in blob:
        return "sound", "Good Fast Hot (unconfirmed source)", "unconfirmed_source"
    if "天使裂縫" in blob or "person say thing.wav" in blob or "9e097b40" in blob or "tianshi" in blob:
        return "sound", "Tianshi Liefeng (commercial song)", "third_party_copyright_A8_F07"
    if "person_do_thing_encoding.txt" in blob or "no-up - bass" in blob or "build_motion.py" in blob:
        return "sound", "No Person Say / Thing Say (unrecorded source)", "unconfirmed_source"
    if "squishy" in blob or "a028eb3b" in blob or "am_onyx.wav" in blob or "e723b4e8" in blob:
        return "sound", "Speech/dialogue & effects audio score", "third_party_copyright_A8_F07"
    if "portrait" in blob or "lakeshore" in blob or "lakeside" in blob or "codex-clipboard" in blob or "d6623ff3" in blob or "f2f9ac70" in blob or "8c2fc1a3" in blob or "a4b1e5de" in blob:
        return "image", "Portrait / masked-image SVG reconstruction", "unrecorded_image_provenance"
    if "do you have access to all codex chats" in blob or "dashboard" in blob:
        return "dashboard", "Sound&Video review dashboard assembly", "references_A8_F07_media"
    if any(k in blob for k in ("psycho god", "speaking in tongues", "bruce", "go-see", "2aa5cc43", "25c82af0", "f47a579d", "📌🎥", "--- --- - ---", "compact", "叙事金属mv", "heavy metal video")):
        return "film", "Speaking in Tongues / Go-See music video variants", "third_party_copyright_A8_F07"
    return "mixed", "Exploratory Sound&Video reconstruction", "unverified_provenance"


def write_gz_jsonl(path: Path, rows: list[dict]) -> int:
    n = 0
    with path.open("wb") as raw:
        with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0, compresslevel=9) as gz:
            with io.TextIOWrapper(gz, encoding="utf-8", newline="\n") as out:
                for row in rows:
                    out.write(json.dumps(row, ensure_ascii=False, sort_keys=True))
                    out.write("\n")
                    n += 1
    return n


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--codex-sessions", type=Path, default=HOME / ".codex" / "sessions")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()

    sessions_root = args.codex_sessions.expanduser()
    sv_files = []
    for sub in ("2026/11", "2026/12"):
        base = sessions_root / sub
        if not base.exists():
            continue
        for f in sorted(base.rglob("rollout-*")):
            for i, line in enumerate(iter_rollout_lines(f)):
                if i >= 4:
                    break
                if '"session_meta"' in line and "Sound&Video" in line:
                    sv_files.append(f)
                    break

    csv_rows = []
    transcripts = []
    skipped_stubs = 0
    skipped_unrelated = 0

    for f in sv_files:
        if any(ex in f.name for ex in EXCLUDE_IDS):
            skipped_unrelated += 1
            continue
        model = ""
        effort = ""
        sandbox = ""
        ts = ""
        user_turns = []
        assistant_turns = []
        tool_calls = 0
        tool_names = set()
        web_calls = 0
        img_calls = 0
        source_touch = set()
        files_mentioned = set()
        title_in_listing = False

        for line in iter_rollout_lines(f):
            if not line.startswith("{"):
                continue
            try:
                o = json.loads(line)
            except ValueError:
                continue
            t = o.get("type")
            pl = o.get("payload") or {}
            if t == "session_meta" and not ts:
                ts = pl.get("timestamp") or ""
            elif t == "turn_context":
                if not model and pl.get("model"):
                    model = pl.get("model", "")
                    effort = pl.get("effort", "")
                if not sandbox:
                    sp = pl.get("sandbox_policy") or {}
                    sandbox = sp.get("type") if isinstance(sp, dict) else str(sp)
            elif t == "response_item":
                pt = pl.get("type")
                if pt == "message" and pl.get("role") == "user":
                    for c in pl.get("content") or []:
                        if c.get("type") == "input_text":
                            txt = c.get("text", "")
                            if txt.startswith("# AGENTS.md") or txt.startswith("<environment_context>") or txt.startswith("<permissions"):
                                continue
                            clean_txt = scrub(" ".join(txt.split()))
                            if clean_txt and len(user_turns) < 12:
                                user_turns.append(clean_txt[:1000])
                elif pt == "message" and pl.get("role") == "assistant":
                    for c in pl.get("content") or []:
                        if c.get("type") in ("output_text", "text"):
                            txt = scrub(" ".join((c.get("text") or "").split()))
                            if txt and len(assistant_turns) < 12:
                                assistant_turns.append(txt[:1000])
                elif pt in ("custom_tool_call", "function_call"):
                    tool_calls += 1
                    name = pl.get("name") or ""
                    if name:
                        tool_names.add(name)
                    arg = str(pl.get("input") or pl.get("arguments") or "")
                    if "web_search" in name or "web_search" in arg:
                        web_calls += 1
                    if "image_gen" in name or "imagegen" in arg:
                        img_calls += 1
                    for pat, tag in (
                        ("Downloads/", "Downloads"),
                        ("Bruce-Dickinson", "Bruce-Dickinson.mp4"),
                        ("天使裂縫", "Tianshi.m4a"),
                        ("speaking-in-tongues.mp4", "speaking-in-tongues.mp4"),
                        ("tianshi-liefeng", "tianshi-source"),
                        ("squishy-physics", "squishy-physics"),
                        ("Frame reference", "Frame-reference"),
                        ("whisper", "whisper"),
                        ("Whisper", "whisper"),
                    ):
                        if pat in arg:
                            source_touch.add(tag)
                    for m in re.findall(r"([A-Za-z0-9 _\-\u2014()]+?\.(?:html|wav|mp4|txt|mp3|py|svg))", arg):
                        if len(files_mentioned) < 12:
                            files_mentioned.add(scrub(m.strip())[:60])
                elif pt in ("custom_tool_call_output", "function_call_output"):
                    out_txt = str(pl.get("output") or "")
                    if "Speaking in Tongues" in out_txt or "天使裂縫" in out_txt:
                        title_in_listing = True

        # Skip tiny empty/aborted fork stubs
        if tool_calls == 0 and not user_turns and f.stat().st_size < 16000:
            skipped_stubs += 1
            continue

        # Derive stable short session ID
        stem = f.name.replace(".jsonl.zst", "").replace(".jsonl", "")
        parts = stem.split("-")
        # Capture UUID prefix(es)
        uuids = re.findall(r"01a[0-9a-f]{5}", stem)
        session_id = "_".join(uuids) if uuids else hashlib.sha256(stem.encode()).hexdigest()[:12]
        is_fork = "_" in stem.split("rollout-")[-1]
        in_audit8 = any(a in stem for a in AUDITED_IDS)
        medium, subject, rights_status = classify_session(user_turns, sorted(files_mentioned), sorted(source_touch))

        evidence_flags = []
        if sandbox == "danger-full-access":
            evidence_flags.append("unsandboxed_danger_full_access")
        elif sandbox:
            evidence_flags.append(f"sandbox_{sandbox}")
        if title_in_listing:
            evidence_flags.append("title_in_dir_listing")
        if source_touch:
            evidence_flags.append("source_or_downloads_referenced:" + "+".join(sorted(source_touch)))
        if img_calls > 0:
            evidence_flags.append(f"imagegen_calls:{img_calls}")

        csv_rows.append({
            "session_id": session_id,
            "rollout_date": f.relative_to(sessions_root).parts[0] + "-" + f.relative_to(sessions_root).parts[1] + "-" + f.relative_to(sessions_root).parts[2],
            "timestamp": ts,
            "is_fork": int(is_fork),
            "in_audit_08": int(in_audit8),
            "medium": medium,
            "subject": subject,
            "model": model,
            "effort": effort,
            "sandbox_policy": sandbox,
            "evidence_grade": "exploratory_uncontrolled",
            "tool_calls": tool_calls,
            "web_search_calls": web_calls,
            "imagegen_calls": img_calls,
            "title_in_dir_listing": int(title_in_listing),
            "source_refs": "; ".join(sorted(source_touch)),
            "evidence_flags": "; ".join(evidence_flags),
            "rights_status": rights_status,
            "prompt_preview": (user_turns[0][:180] if user_turns else ""),
        })

        transcripts.append({
            "session_id": session_id,
            "rollout_date": csv_rows[-1]["rollout_date"],
            "timestamp": ts,
            "is_fork": is_fork,
            "in_audit_08": in_audit8,
            "medium": medium,
            "subject": subject,
            "model": model,
            "effort": effort,
            "sandbox_policy": sandbox,
            "evidence_grade": "exploratory_uncontrolled",
            "rights_status": rights_status,
            "tool_calls": tool_calls,
            "tool_names": sorted(tool_names),
            "web_search_calls": web_calls,
            "imagegen_calls": img_calls,
            "title_in_dir_listing": title_in_listing,
            "source_refs": sorted(source_touch),
            "files_mentioned": sorted(files_mentioned),
            "user_turns": user_turns,
            "assistant_turns": assistant_turns,
        })

    # Strict privacy/secret check before writing anything
    blob = json.dumps(csv_rows + transcripts, ensure_ascii=False)
    if "/Users/" in blob or USER in blob or KEY_RE.search(blob) or EMAIL_RE.search(blob):
        raise SystemExit("ERROR: privacy/secret leak detected in multimedia exploratory export; nothing written")

    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    with (out / "codex_sessions.csv").open("w", encoding="utf-8", newline="") as fh:
        cols = list(csv_rows[0].keys())
        w = csv.DictWriter(fh, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(csv_rows)
    write_gz_jsonl(out / "codex_transcripts.jsonl.gz", transcripts)

    by_med = {}
    for r in csv_rows:
        by_med[r["medium"]] = by_med.get(r["medium"], 0) + 1
    unsandboxed = sum(1 for r in csv_rows if r["sandbox_policy"] == "danger-full-access")
    with_title = sum(1 for r in csv_rows if r["title_in_dir_listing"])
    md = [
        "# Exploratory Multimedia Reconstructions (Codex Session Archive)",
        "",
        "> **Evidence grade: `exploratory_uncontrolled`.** No benchmark rating or headline claim rests on these sessions.",
        "> They are included for transparency because the author ran exploratory video, audio, and portrait reconstruction",
        "> experiments in Codex Desktop alongside the main study, and several have material provenance or isolation limits.",
        "",
        "## Why this evidence is weaker",
        "",
        f"- **Unsandboxed runs:** {unsandboxed} of {len(csv_rows)} archived sessions ran with `sandbox_policy: danger-full-access`",
        "  inside the working directory (`~/Documents/ChatGPT/Sound&Video`) where source files, earlier comparisons, and",
        f"  title-bearing filenames lived ({with_title} sessions printed title-bearing filenames in directory listings).",
        "- **Third-party copyright (`A8-F07`):** No source or derivative audio/video binaries (`mp4`, `wav`, `m4a`, `mp3`,",
        "  `flac`, or video frames) are included here. Only session metadata and scrubbed text turns are archived.",
        "- **Unconfirmed sources & unblinded scoring:** Several audio/portrait scores have unrecorded writer or source",
        "  provenance (`No Person Say`, `Good Fast Hot`, portrait prompts), and none were blindly scored against decoys.",
        "- **Contrast with Storm SVG (`audit/08-multimedia`):** Only the 176 Codex SVG attempts on the author-generated",
        "  ChatGPT Storm image were verified text-only under restricted filesystem and network sandboxes (`A8-C01`).",
        "",
        "## Contents",
        "",
        f"- `codex_sessions.csv` — {len(csv_rows)} non-trivial Codex reconstruction sessions "
        + "(" + ", ".join(f"{k}: {v}" for k, v in sorted(by_med.items())) + f"; {skipped_stubs} empty fork stubs and {skipped_unrelated} unrelated chats omitted).",
        "- `codex_transcripts.jsonl.gz` — scrubbed user/assistant text excerpts (capped at 1,000 chars per turn, up to 12 turns",
        "  per role), tool-call counts, source-reference flags, and file names; all local paths, emails, and base64 images scrubbed.",
        "",
        "See [`audit/08-multimedia/REPORT.md`](../../../audit/08-multimedia/REPORT.md) for the full provenance and rights audit.",
        "Built by `tools/build_multimedia_exploratory.py`.",
        "",
    ]
    (out / "README.md").write_text("\n".join(md), encoding="utf-8")
    print(f"wrote {out}: {len(csv_rows)} sessions ({unsandboxed} unsandboxed, {with_title} title-in-listing); skipped {skipped_stubs} stubs, {skipped_unrelated} unrelated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
