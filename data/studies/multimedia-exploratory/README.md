# Exploratory Multimedia Reconstructions (Codex Session Archive)

> **Evidence grade: `exploratory_uncontrolled`.** No benchmark rating or headline claim rests on these sessions.
> They are included for transparency because the author ran exploratory video, audio, and portrait reconstruction
> experiments in Codex Desktop alongside the main study, and several have material provenance or isolation limits.

## Why this evidence is weaker

- **Unsandboxed runs:** 50 of 52 archived sessions ran with `sandbox_policy: danger-full-access`
  inside the working directory (`~/Documents/ChatGPT/Sound&Video`) where source files, earlier comparisons, and
  title-bearing filenames lived (26 sessions printed title-bearing filenames in directory listings).
- **Third-party copyright (`A8-F07`):** No source or derivative audio/video binaries (`mp4`, `wav`, `m4a`, `mp3`,
  `flac`, or video frames) are included here. Only session metadata and text turns are archived.
- **Unconfirmed sources & unblinded scoring:** Several audio/portrait scores have unrecorded writer or source
  provenance (`No Person Say`, `Good Fast Hot`, portrait prompts), and none were blindly scored against decoys.
- **Contrast with Storm SVG (`audit/08-multimedia`):** Only the 176 Codex SVG attempts on the author-generated
  ChatGPT Storm image were verified text-only under restricted filesystem and network sandboxes (`A8-C01`).

## Contents

- `codex_sessions.csv` — 52 non-trivial Codex reconstruction sessions (film: 20, image: 17, mixed: 3, sound: 12; 18 empty fork stubs and 5 unrelated chats omitted).
- `codex_transcripts.jsonl.gz` — scrubbed user/assistant text excerpts (capped at 1,000 chars per turn, up to 12 turns
  per role), tool-call counts, source-reference flags, and file names. Home-folder paths are shortened to `~`; e-mail addresses,
  private links and base64 images are removed. Folder paths and the names of downloaded media files remain.

See [`audit/08-multimedia/REPORT.md`](../../../audit/08-multimedia/REPORT.md) for the full provenance and rights audit.
Built by `tools/build_multimedia_exploratory.py`.
