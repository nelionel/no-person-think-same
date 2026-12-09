# 08 · Multimedia claims (C12 image, C15 sound and film): red-team audit

Auditor: worker agent 08, 2026-11-30. Brief: `audit/AGENT_CONTEXT.md` plus the 08 brief (image "Storm", sound, film).
Everything below was read from local files: the read-only research checkout, the media folder, the launch kit,
and the native session logs of the tools that produced the artefacts (`~/.codex/sessions/**.jsonl.zst` for Codex,
`~/.claude/projects/**.jsonl` for Claude Code). No model API, no network, no browser tool was used. No image was
viewed and no audio or video was decoded (brief: metadata and text only); durations come from container headers,
counts from text. Labels: **[Verified]** I ran it and saw it; **[Read]** taken from a named file; **[Inferred]**
follows from those; **[not recorded]** the archive has no record.

Outputs in this directory: `findings.json` (23 entries), `data/` (CSV/JSON extracts with source hashes),
`scripts/` (all code I ran; `scripts/explore/` holds the small log-reading helpers used during exploration).

---

## 0. Bottom line

| Medium | What is recorded | What a careful paper may say |
|---|---|---|
| Image (C12) | One writer call (Fable 5.2, max) that saw one AI-generated PNG; six drawers that saw only text (four verified from native logs, two from browser-harness records); 205 Storm drawings in total; no scored comparison. | "One illustrative reconstruction, one of six drawings of the same message", with the image credited as generated with ChatGPT. |
| Sound (C15) | Writer GPT-6.2 Astra (max) with the audio file; decoder GPT-6.2 Astra (max) with the pasted score; no listening test or similarity measure. The second "song" has no source at all. | "A decoder rendered music from a text score; loudness shown on a common clock." Not evidence of recovery. |
| Film (C15) | Score writer not recorded; two decoders (GPT-6.2 Astra + an image generator; Fable 5.2 procedural). Structure and timing are explicit counted markup; the image-generating decoder's directory listing showed the film title. | "Counted durations survive the channel and both renderers parse the score identically." Not "recovered", not "from the score alone". |

---

## 1. Findings by severity (details in `findings.json`)

**Major**
- **A8-F01** Film "17 sections and 347 shots over 427 seconds" and the landmark matches (19.00/18.75, 57.00/57.04, 350.00/351.25 s) are explicit markup and unary "go" counts in the score, read back by arithmetic; the source has 11 cue sections and 348 shots + 17 credit cards.
- **A8-F02** The generated-image film decoder (GPT-6.2 Astra, Codex `01a1f618`) ran without a sandbox in the media folder; its first `ls -la` printed six file names containing "Speaking in Tongues". No evidence it opened them; the title leak cannot be excluded.
- **A8-F03** The Storm source is a ChatGPT (gpt-image) image (C2PA manifest, created 2026-11-18T11:37:16Z, 23 min before the writer call), not an "author-created" picture.
- **A8-F04** The figure shows one of six drawings of the same message, selected after all six existed; no scored or blind comparison exists.
- **A8-F05** Writers and decoders of the song and the generated film are recorded (GPT-6.2 Astra in all three roles), contrary to the kit note; the paper names none of them.
- **A8-F06** "No Person Say / Thing Say" has no identified source and no recorded writer: a rendering, not a reconstruction.
- **A8-F07** Third-party copyrighted media and derivatives are in the preprint supplement (S2, S3, S4, two film stills), the launch kit, and already in the new repository (`site/kit/assets/thread/film/proc-000..095.jpg`, t_film/t_sound scenes).

**Minor**: A8-F08 off-list words reached the drawers (cleaning skipped; seven drafting words, no picture content) · A8-F09 "32 allowed words" is a prompt that omitted "go" · A8-F10 "105 of 120" is a different cohort (images A/B) placed in the video paragraph · A8-F11 source duration 427.708 (video track) vs 427.758 (container) in the paper's own evidence · A8-F12 source landmark times come from a Fable-written frame reference and the figure's source boxes were hand-typed · A8-F18 kit narration overstates ("from the score alone", "photograph", "not in the records").

**Notes**: A8-F13 the title is spelled by a letter-count clue in the score · A8-F14 the Storm message is a glossary-led description, not a raster (numbers below) · A8-F15 the Storm message is one of two complete restricted first draws out of six · A8-F16 drawers viewed renders of their own SVGs; the writer was told its reader was an image generator · A8-F17 the song decoder was unsandboxed but shows no access to the source.

**Clean**: A8-C01 176/176 Codex Storm drawing attempts verified text-only (negative control fails as it should) · A8-C02 Storm counts and supplement files reproduce · A8-C03 all sound/film counts and durations reproduce · A8-C04 the procedural film decoder has no access trail to the source · A8-C05 GODMIND is a different blind decode and does not conflict with 347/427.

---

## 2. Check 1 — Image (Storm): writer and drawer calls

### 2.1 Writer call [Verified]
Files: `results/image-encodings-20261118/runs/storm/fable/pst/request.json`, `record.json`, `usage-and-outcomes.csv`, `inputs/image-manifest.json`.

| Field | Value |
|---|---|
| Model | `anthropic/claude-fable-5.2` via OpenRouter, provider list `["anthropic"]`, `allow_fallbacks: false`, returned provider "Anthropic" |
| Effort | `reasoning: {effort: "max", exclude: true}`; `max_tokens` 128,000 |
| Input | one `image_url` block: `inputs/storm.png`, PNG 977 x 1221, 1,980,121 bytes, sha256 `aaa09f08…`, Lanczos-resized from the 1122 x 1402 original (`b13d9624…`); then one text block |
| Prompt (verbatim core) | "Encode this image using the rules of "person-do-thing" … Use only the allowed words … Aim for about 10,000 words … such that an image generator model with your generated encoding is able to reconstruct it. Exhaustive, "pixel wise" encodings are not allowed. Return only the description." + the 33-word list |
| Time | queued 2026-11-18T12:00:18Z, started 12:00:24Z, finished 12:17:17Z; generation `gen-462428fd0a206e45ab26` |
| Usage | prompt 1,803 tokens; completion 78,946 (reasoning 59,787); cost USD 3.172264; finish `stop` / `end_turn` |
| Output | `description.txt`, 50,019 characters, 580 lines, sha256 `16a1e6ae…` |

Gaps: the raw provider stream is not archived (record.json keeps usage and hashes); `request.json` stores the image
as a file reference rather than the transmitted base64 (the `request_sha256` is recorded); reasoning text was excluded.

### 2.2 Drawing call shown in the figure [Verified]
Files: `site/review/svg-reconstructions/data.json` (expansion `C-fable-pst-000-astra`), `results/masked-svg-20261118/matrix-runs/C-fable-pst-000/astra/record.json`, `results/masked-svg-20261118/harness/run_codex.py`, native rollout `~/.codex/sessions/2026/11/18/rollout-2026-11-18T11-08-58-01a1ef6b-2195-7a61-a978-e50e1da385a7.jsonl.zst`.

- Model `gpt-6.2-astra`, effort `max`, service tier default, Codex app server, thread `01a1ef6b-2195-7a61-a978-e50e1da385a7`; 2026-11-18T16:08:58Z to 16:48:03Z.
- Request body: one user message of 50,406 characters whose sha256 equals the archived `decoder_request` object (`e9dc1de4…`); that object equals the instruction (385 bytes, `9e48ddcd…`) + `\n\n` + the unmasked message (50,019 bytes, `16a1e6ae…`) byte for byte. Other context: Codex base instructions, a developer instruction ("Construct any delivered SVG directly with native vector shapes … You may use local code to … render the completed SVG for inspection. Do not … use an image-generation service or reference image."), the user's global AGENTS.md (a model-selection preference), and an environment block. **No image, file, URL or audio part in any message; one turn (single `task_started`); `memory_mode: disabled`.**
- Isolation: workspace a fresh temp folder `r-93if3bgn` holding only `.svg-tools/` (resvg renderer); file-system profile restricted (write: workspace; read: Python framework, minimal system set, a Codex helper); network restricted; approval policy never. The harness probe (`run_codex.py` `check_isolation`) recorded errno 1 (EPERM) for a sibling folder, the research checkout, `~/.codex/sessions`, and a local port.
- Behaviour: 45 tool calls (JS `exec` wrapping shell, patch, stdin); 9 views of its own rendered SVG; no access outside its workspace. Output `the-last-tether.svg`, 4,551,825 bytes, sha `e19733d1…` (= supplement `storm-native.svg.gz` content). Its reply: "Five gold tethers connect the lone summit figure to progressively larger machines … I interpreted "do-place" as the viewer's right."

### 2.3 Was the message cleaned? [Verified]
No. The drawer input is byte-identical to the raw writer output, `masked_words` = 0. A cleaned derivative exists
(`runs/storm/fable/pst/off-list-masked.txt`, sha `ca3af66d…`) but was not used for the 0% condition.

### 2.4 Counts and the seven off-list components [Verified] (`scripts/storm_message.py`, `data/storm_offlist.csv`)
6,996 whitespace words; 10,659 alphabetic components (regex `[^\W\d_]+` after casefold, as `anc/paper_assets.py`);
0 digits; no non-ASCII characters. Off-list (7):

| Line | Word(s) | Context |
|---|---|---|
| 305 | one, one | "(no hot-like one; no-hot-like one)" |
| 319 | line | "No other thing in line..." (aborted sentence, immediately rewritten) |
| 321 | careful, write | "(Careful: write "No other think-thing have place more far in do-place".)" |
| 427 | write | "(Write: "go far: no far see-thing have-no-more place.")" |
| 435 | write | "(Write: "See-person see no same go-again-thing …")" |

All seven are drafting or pronoun words; none names a colour, object, place or quantity. "line" is the only one
with a faint spatial sense, inside a sentence the writer abandoned.

### 2.5 All drawing attempts [Verified] (`scripts/storm_renders.py`, `data/storm_renders.csv`)
The study has 266 Storm rows: 4 descriptions (Fable PST = the paper's message; Fable English; Opus English; Opus
2,048-word PST recovery) x 11 mask levels x 6 drawers (+ gap fills/repairs). 205 produced an SVG (176 Codex, 29
claude.ai); 57 were queued and never run; 4 were usage-blocked or awaiting a browser check. On the paper's message
at mask 0 there are **six** drawings:

| Drawer | Surface | Time (2026-11-18, UTC) | File (bytes, sha256 prefix) | Its own title | Text-only evidence |
|---|---|---|---|---|---|
| GPT-6 Luna, max | Codex `01a1ef47` | 15:30:27-15:37:39 | big-see.svg (18,126, `672c3d4f`) | "Big See — a scale of thought" | native rollout |
| GPT-6.1 Terra, max | Codex `01a1ef52` | 15:42:09-15:55:32 | chain-of-minds.svg (226,546, `4158d6af`) | "The Chain of Minds" | native rollout |
| Fable 5.2, Max | claude.ai incognito `b0495ae9` | 15:58:33-16:38:42 | reconstruction.svg (34,926, `241668a6`) | "A tiny human on a summit holding a chain of five leashed machines" | harness record only |
| **GPT-6.2 Astra, max (figure)** | Codex `01a1ef6b` | 16:08:58-16:48:03 | the-last-tether.svg (4,551,825, `e19733d1`) | "The Last Tether" | native rollout |
| GPT-6.2 Sol, max | Codex `01a1ef6d` | 16:11:21-16:39:07 | chain-of-command.svg (2,348,941, `bc3b8c77`) | "The Chain of Command" | native rollout |
| Opus 5.5, Max | claude.ai incognito `d082ca3e` | 16:51:55-17:24:59 | inline-1.svg (42,876, `3fa2b3ea`) | "Human has many AIs?" | harness record only |

claude.ai rows: the harness recorded incognito mode, 0 previous visible messages, Research and Claude-in-Chrome off,
and the attachment sha256 equal to the message sha; the request body and server-side tool settings (for example web
search) are [not recorded].

**How the figure's drawing was chosen**: `ust-launch-kit/tools/prepare_rough_cut.py` line 67 hard-codes
`C-fable-pst-000-astra`, and `anc/paper_assets.py` takes the attempt from the rough cut's `evidence.js`. No rationale
is recorded. Astra's file is the largest and most detailed of the six (18,738 SVG elements per the kit).

**Scored or blind comparison**: none. `results/masked-svg-20261118/PROTOCOL.txt` line 57: "Comparisons are
descriptive because each main assignment has one draw." The paper's own text concedes that fidelity "would require a
scored comparison". So C12 is one illustrative reconstruction, one of six.

Text-level agreement (from the drawers' own SVG `<title>`/`<desc>` and replies, not from the images): all six
describe a small figure on a summit or stairway linked to five progressively larger figures; five name machines,
robots, AIs or artificial beings and five mention a storm; five name a tether, leash, lead or chain. This matches the
writer's own English description of the same image (`runs/storm/fable/english/description.txt`: a man atop a
stepped mountain holding a golden leash that zig-zags "down and right, down and right, down and left, down and left"
through five machines of increasing size above storm clouds; the PST message encodes the same zig-zag as "do-place,
do-place, no-do-place, no-do-place, do-place"). Agreement among drawers shows the text is read consistently; it is not
a measure of fidelity to the picture.

---

## 3. Check 2 — Could the drawer have recognised the image? Who made it?

- **Statements of authorship [Read]**: `docs/preprint/research-plan.txt` line 48: "The author confirmed creation and permission for reuse of the Storm source." `anc/README.txt`: "The Storm reference was created by the author." `anc/figure-evidence.json` `storm.reference_credit`: "Author-created study input, authorized for reproduction". These are assistant-written; no message from the author is archived.
- **What the file says [Verified]**: the original PNG (`results/image-encodings-20261118/evidence/storm-original.png`, identical to `~/Downloads/Cascading AI Hierarchy in the Storm.png`, sha `b13d9624…`) contains a C2PA manifest (`caBX` chunk): `c2pa.created` at 2026-11-18T11:37:16Z, `softwareAgent` name "ChatGPT", version "gpt-image", `digitalSourceType` `trainedAlgorithmicMedia`, `claim_generator_info` "OpenAI Media Service API", signed by "OpenAI OpCo, LLC" (Trufo CA); further actions `c2pa.converted` and `c2pa.watermarked.unbound`; no `opened`/ingredient action. The file name is ChatGPT's descriptive title. [Inferred] A text-to-image generation by the author, not an edit of an existing artwork or a photograph.
- **Recognition**: the drawers never saw the image (Section 2). The image was generated the morning of the trial, so no model could have it in training data. [Inferred] Two softer caveats remain: (1) a prompt-generated picture is a typical rendering of a short concept ("an AI hierarchy cascading down a mountain in a storm"), which words carry well; (2) four of six drawers are OpenAI models and the picture came from an OpenAI image model, so shared depiction priors may help. The generation prompt is [not recorded].
- **Rights**: low risk (the author's own generated output); the credit must change (A8-F03). The launch kit's video script calls it "a photograph" (wrong).

---

## 4. Check 3 — Does the message teach a code? Cipher or meaning?

`scripts/storm_message.py` → `data/storm_message_stats.json` [Verified]:

| Measure | Storm message | Synthetic coordinate raster (control) | Word-shuffled message (control) |
|---|---|---|---|
| Words in convention sections (SAY BEFORE; SAY AND THINK; THINK-THING: SAY AND SAY) | 1,333 of 6,996 (19.1%) | – | – |
| Quoted glossary definitions | 54 | – | – |
| Compound tokens that are layout terms (up/no-up/do-place/no-do-place/in-in/before/far/up-go/do-place-go/person-big …) | 14.1% | 47.4% | 14.1% |
| Words in clauses made only of layout terms + function words ("positional formula") | 12.8% | 60.5% | 5.9% |
| Tokens covered by 4-grams occurring ≥3 times (template repetition) | 16.1% | 100% | 0% |
| Unary counts | 83 hyphen chains (e.g. thing-thing-thing-thing-thing) + 15 "person-big and person-big …" lists | – | – |
| Digits / letters spelled / off-list | 0 / 0 / 7 | – | – |

By section, positional-formula share peaks in "SEE-THING: BIG, AND SEE-PERSON PLACE" (33%) and "GO UP IN NO-UP" (31%)
and is under 10% in most object sections.

Reading: the message opens with a lexicon it teaches ("See-thing": the image; "See-person": the viewer; "Up"/"No-up":
top/bottom; "Do-place": the side of the hand most people use; "In-in": centre; "Before": near, seen big; "Far": seen
small; "Person-big": one human height as a size unit; "Think-thing": a made thing that thinks; "No-far-thing": a
leash; "Up-hot-thing": the sun; "See-make": light …), then describes objects one by one with a fixed template
(Place / Big / Like / Make / Think-place / Feel-place / No-far-thing / Feel / Think), then mood and meaning. Layout is
coarse and relative (thirds, foreground/background, sizes in person-heights); quantities are unary. There is no grid,
no scan path, no tone raster. **It is meaning carried by a lexicon the message teaches and that the reader resolves with
world knowledge; the code-like part (relative layout, unary sizes) is about an eighth of the words.** The paper's
"used part of the message to establish conventions" is accurate; it should add that the conventions are a glossary
of compounds, a handedness convention and unary counting.

Choices: the layout-term set and the function-word set are mine (listed in the script); the raster control is a
synthetic grid written in the same vocabulary. Different sets move the 12.8% by a few points, not by a factor.

---

## 5. Check 4 — Every multimedia number in the preprint (`data/media_claims.csv`, 37 rows)

`scripts/media_numbers.py` (headers and text only) and `scripts/claims_table.py` [Verified unless marked]:

| ID | Printed | Recomputed | Source | Status |
|---|---|---|---|---|
| C12-a | 6,996-word message | 6,996 | storm description.txt | reproduced |
| C12-b | 10,659 components | 10,659 | same | reproduced |
| C12-c | 7 off-list | 7 (one ×2, line, careful, write ×3) | same | reproduced |
| C12-e | Astra drew without the image | text only, verified in native rollout | Codex `01a1ef6b` | reproduced |
| C12-g | "unmasked" | raw text, cleaning skipped | data.json | reproduced with caveat |
| C12-h | the reconstruction shown | 1 of 6, selection [not recorded] | storm_renders.csv | mismatch |
| C12-i | caption's visual similarity | no scored comparison | PROTOCOL.txt l.57 | unsupported |
| C12-k | "Author-created" | ChatGPT gpt-image (C2PA) | storm-original.png | mismatch |
| C15-a/b | 13,110 occurrences from 32 allowed words | 13,110; 32 distinct; "go" absent because the writer prompt omitted it | Tianshi score; Codex `01a1f594` | reproduced (b with caveat) |
| C15-c | source 131.89 s | FLAC 131.8935 s; original Opus track 131.8865 s | headers | reproduced |
| C15-d | reconstruction 160.00 s | 160.000 s (7,680,000 frames @ 48 kHz) | WAV header | reproduced |
| C15-e | extra 28.11 s | 28.1065 | headers | reproduced |
| C15-f | 1-s stereo RMS | 132 / 160 bins stored | figure-evidence.json | not checked (needs decoding) |
| C15-g | decoder chose E minor, 144 BPM | "I chose E minor at 144 BPM" (BPM = 144 in its score.py) | Codex `01a1f5ac` | reproduced |
| C15-h | 84-bar arrangement | 84 bar blocks | No Person Say score | reproduced |
| C15-i | 72,615 occurrences, 33 words | 72,615; 33 distinct; 2,300 "=" all in rule lines | same | reproduced |
| C15-j | F minor, 150 BPM | "I'm using F minor at 150 BPM" | Codex `01a1f89b` | reproduced |
| C15-k | four 133.80-s stems | 4 × 133.800 s (+ mix 133.800) | WAV headers | reproduced |
| C15-l | 88,660 occurrences, all 33 words | 88,660; 33 distinct; 0 off-list | Go-See score | reproduced |
| C15-m | two implementations recover 17 sections | 17 explicit headings both parsers split on; source cue sheet has 11 | score, skeleton.json, shot plan | mismatch |
| C15-n | 347 shots | 347 "SEE (…)" markers incl. 17 credit cards; source 348 + 17 cards | score, frame reference | mismatch |
| C15-o | over 427 s | 427 counted "go" units | score | reproduced with caveat |
| C15-p | source 427.708 s | video track 427.7083 s (10,265 frames / 24 fps); container 427.758 s | mp4 mdhd/mvhd | reproduced with caveat |
| C15-q,s,t | 18.75 / 57.04 / 351.25 (source) | 18.75 / 57.042 / 351.25 from the Fable-written frame reference | cue sheet | reproduced with caveat |
| C15-r,s,t | 19.00 / 57.00 / 350.00 (reconstruction) | 19 / 57 / 350 = cumulative go counts | shot plan in the generated-film page | reproduced |
| C15-u | co-directed by Dickinson and Liberti | on-screen credit per figure-evidence.json | – | not checked |
| C15-v | 105 of 120 returned an SVG | 105/120, but images A and B only, two prompt versions | data.json | reproduced with caveat |
| C15-w | two renderings at 24.0 s | selected_pts 24.0 recorded | figure-evidence.json | not checked |
| C15-x | source-frame object positions | constants typed in paper_assets.py | – | reproduced with caveat |
| C15-y | (decoder unnamed) generated film | go-see.mp4 byte-identical to the video embedded in Codex `01a1f618`'s output page | hash | reproduced |

Additional header facts [Verified]: go-see.mp4 is 1280 x 544, 10,248 frames at 24 fps (427.0 s), audio 427.06 s;
the source mp4 is 640 x 270; the original song download is Opus-in-MP4 with a 3-sample tx3g subtitle track (not read);
compact-chinese.mp4 has the same audio length and packet count as the source but different packet sizes (not a copy).

---

## 6. Check 5 — Provenance of each sound and film artefact (`data/provenance.csv`, `data/provenance_checks.json`)

| Artefact | Made by | Input given | Decoder could have had the original? | Gaps |
|---|---|---|---|---|
| Tianshi source | third-party song; `~/Downloads/天使裂縫.m4a` (same inode as media copy) | – | – | download source and licence [not recorded] |
| Tianshi score (13,110 words) | **GPT-6.2 Astra, max**, Codex `01a1f594`, 2026-11-19T20:51-21:15Z, cwd Sound&Video, sandbox `danger-full-access` | the audio file; scipy pitch/onset analysis, its own spectrogram image, an audio-event classifier; prompt with 32 words, "intuitive" encoding, 10k-100k words, no internet | (writer) | – |
| Tianshi reconstruction (`person-say-thing.wav`, 160 s) | **GPT-6.2 Astra, max**, Codex `01a1f5ac`, 21:18-21:27Z, `danger-full-access` | pasted score only (attachment sha `63816b28…` = score); "do not use browsing tools or ask other models" | yes by permissions (full disk); no tool call touched Downloads/m4a/flac, no web search, title not in its context | writer and decoder same family |
| Fable 5.2 decode of the same score (`person-do-thing.html`) | Fable 5.2, Claude Code `1e6d8d7b`, 23:01Z | pasted score | – | not the paper's audio |
| No Person Say score | [not recorded] (arrived as `~/Downloads/person_do_thing_encoding.txt`, 2026-11-20 05:51 local) | [not recorded] | – | source recording [not recorded] |
| No Person Say mix + stems | **GPT-6.2 Astra, max**, Codex `01a1f89b`, 2026-11-20T10:57Z | the score path; "using python code only" | n/a (no source) | – |
| Source film | third-party video; `~/Downloads/Bruce-Dickinson-SnapYT.App.mp4` (same inode as media copy) | – | – | licence [not recorded] |
| Claude frame reference (348 shots) | Fable 5.2, Claude Code `05e98806`/`b6f638b2`, 2026-11-19T22:41Z | the mp4; "50-100k words" | – | timings model-measured |
| Go-See score (88,660 words) | **[not recorded]**: no Codex rollout (2026-11-18..20) or Claude Code transcript writes it; first on disk as Codex paste attachments `dbc72e03`/`2aa5cc43` at 2026-11-19 18:14-18:15 local | [not recorded] | – | writer, input, instructions [not recorded] |
| Generated-image film (`go-see.mp4`) | **GPT-6.2 Astra, max**, Codex `01a1f618`, 23:15:56Z-00:07:24Z, `danger-full-access`; OpenAI image-generation tool for stills; macOS `say` voices + DSP for the soundtrack | pasted score + "/goal … Use no internet, no search tools … image gen or sound get tools if useful … use this encoding provided initially only" | **yes**: first `ls -la` printed six "Speaking in Tongues …" file names (incl. comparison pages with embedded videos); no tool call opened them, the mp4 or Downloads; no web search | title leak not separable from decoding |
| Procedural browser film (`music-video/index.html`) | Fable 5.2, Claude Code `1fbcd7dc` + six forked workers, 2026-11-19T23:19Z-2026-11-20T09:59Z | pasted score + "/goal please reconstruct this music video … using HTML only" | working folder and project memory empty at start; 576 tool calls with no source, Downloads or web references; read a shared dashboard (with another decoder's GODMIND notes) at 05:36Z, after its title decisions | – |
| GODMIND reconstruction (8:31) | Fable 5.2, Claude Code `85d5882a`, 22:57Z | the 15,809-word "person say and thing say" score (GPT-6.2 Astra, Codex `01a1f591`, written from the mp4 with Whisper lyric transcription and OCR) + "use no search or browsing tools" | first write 23:37Z; source mp4 accessed only on 2026-11-21 for a comparison artifact | 8:31 from the project memory only |

**The kit maintainer's note, checked**: "Fable 5.2 decoded both the Go-See film score and the Tianshi song score" —
true for Fable's own decodes (procedural film; `person-do-thing.html`), but the paper's song audio and generated film
are GPT-6.2 Astra decodes. "Who WROTE those scores … is not recorded" — false for Tianshi (GPT-6.2 Astra), true for
Go-See. "Who made the song reconstruction (E minor, 144 BPM) and the generated film is not recorded" — false: both
GPT-6.2 Astra, Codex `01a1f5ac` and `01a1f618`.

**GODMIND vs "347 shots over 427 seconds"**: no conflict. GODMIND decoded a different score (15,809 words) and ran
8:31; the paper describes the Go-See score, whose two renderers both run 7:07 with 347 shots. Both Go-See renderers
put PSYCHO GOD / SPEAKING IN TONGUES on title cards: the score spells the title with letter counts ("(thing x6)
see-say thing … (thing x3)" + definitions) and a section headed "SAY IN SAY-THING" (A8-F13); the Astra decoder also
had the title in file names (A8-F02).

---

## 7. Check 6 — Rights (`data/rights.csv`, 208 rows; legal risk is my judgment, not advice)

**Exclude** (contain or derive from third-party works):
- Media folder: `speaking-in-tongues.mp4` (source film), `tianshi-liefeng-source.m4a`, `tianshi-liefeng.flac` (source song), `squishy-physics.mp3` + `Squishy Physics transcript.txt` (a YouTube talk's audio and verbatim transcript) and the squishy reconstructions, `source.jpg`, `compact-chinese.mp4`, `go-see.mp4`, `person-say-thing.wav`, Good Fast Hot (source unconfirmed), `Frame reference.txt` and the English/Chinese treatments; all large reconstruction and comparison HTML pages in the Sound&Video root (two embed 102-MB and 143-MB videos).
- Preprint supplement (`person-say-thing-media.zip`, `…tmlr-supplement.zip`, arXiv tarball): `s2-go-see.mp4` (generated film excerpt with a synthesized soundtrack and inferred lyric lines), `s3-tianshi.wav` (song reconstruction), `s4-mix.wav`, `s4-vocal.wav` (unknown source), `film-generated.jpg`, `film-procedural.jpg`.
- Launch kit: `assets/thread/film/gen-*.jpg` and `proc-*.jpg` (96 + 96 frames), `generated-24s.jpg`, `procedural-24s.jpg`, `assets/thread/sound/reconstruction-40s*.wav`, `assets/rough-cut/synth-excerpt.wav`, `video-frames.webp`, `renders/t_film.draft.mp4`, `t_sound.draft.mp4`, `rough-cut.mp4` (check `launch.draft*`).
- **Already in the new repository**: `site/kit/assets/thread/film/proc-000..095.jpg`, `frames.js`, `scenes/t_film.html`, `scenes/t_sound.html`, `assets/js/t_film.js`, `t_sound.js`.
- Research checkout image study: rainforest (shows identifiable people per the kit's own script) and collage ("The Utter End") images and their objects: provenance [not recorded].

**Include numbers only**: word counts, durations, landmark times, cue labels, RMS envelopes (`figure-evidence.json`, `evidence.json`), hashes, the source-frame boxes; the 33-word scores (Go-See, Tianshi, No Person Say, Claude 33-word, Before Person Say) unless a rights review clears them (they are model-written descriptions of the works; "Before Person Say" used a lyric transcription).

**Safe**: the Storm image (AI-generated by the author; fix credit), the Storm message, the six drawings and all Storm SVGs, the masking drawings of Storm, code. `figures/media.pdf` is safe if the two reconstruction stills are dropped or cleared.

---

## 8. Check 7 — What can honestly be claimed

**Image.** In one exploratory trial, Fable 5.2 viewed a picture the author had generated with ChatGPT that morning and wrote a 6,996-word description in the 33-word vocabulary that opens with a 54-entry self-defined glossary and contains seven off-list drafting words; six models then drew SVGs from the text alone (for the four Codex drawers this is verified in their native logs), and all six depict the same scene the writer's English description reports. No blinded or scored comparison with the source exists, so the figure is one illustrative reconstruction, selected from six.

**Sound.** GPT-6.2 Astra analysed a commercial recording and wrote a 13,110-word score from a 32-word list; a separate GPT-6.2 Astra session given only the pasted score synthesized a 160-second track, itself choosing E minor and 144 BPM, against a 131.89-second source. With no listening test or similarity measure this shows only that a decoder can render music from a text score; the No Person Say render has no identified source and is not a reconstruction.

**Film.** A 33-word score of unrecorded authorship encodes the music video as 17 headed sections and 347 shot entries whose durations are written as counted "go" units, so both renderers place section starts where the counts put them (19, 57 and 350 s, against 18.75, 57.04 and 351.25 s in a model-measured source timeline). This shows that counted durations survive the channel, not that a model reconstructed the film from meaning; the generated-image decoder also saw the film's title in its working folder, so "from the score alone" cannot be claimed.

**Label as illustration**: Figure "Storm hierarchy"; the RMS envelope panel and the two film stills of Figure "media"; supplementary S2-S5; every kit thread video.

---

## 9. Negative controls and clean checks
- Rollout check: changing one byte of the expected request turns `user_text_sha_match` to False (script output) [Verified].
- Message metrics: the synthetic raster scores 60.5% positional-formula share and 100% template coverage, the shuffled message 5.9% and 0% [Verified].
- An earlier version of the rollout check flagged two attempts for "image generation"; inspection showed a string inside a tool filter and an `ls` of a skills folder (blocked by the sandbox). The check now counts only actual tool invocations; the `ls` probe is reported in the CSV.

## 10. What I could not check
- Visual similarity of any drawing or render to its source (not viewed, per the brief); the RMS envelopes and the 24.0-s stills (would need decoding).
- Whether the source landmark times (from Fable's frame reference) match actual cuts; whether the generated film's inferred lyric lines approximate the real lyrics (not in the archive; reproducing them would also be a copyright problem); the content of the song download's subtitle track.
- The Go-See score's writer and input; the No Person Say score's writer and source; the claude.ai request bodies and their web-search setting; the Storm image's generation prompt.
- The GODMIND runtime (8:31 is from a memory note); whether the comparison pages listed to the generated-film decoder contain source frames.
- Masking statistics on the SVG study (agent 09) and all text-benchmark claims.

## 11. Choices someone could make differently
- I treated native session logs (Codex rollouts, Claude Code transcripts) as primary evidence over harness summaries; they are outside the checkout and not in the release, so a third party needs the same machine to repeat Section 6. `data/provenance_checks.json` keeps the extracted facts.
- I counted the figure selection as a major finding although the paper already says "one reconstruction", because five drawings of the same message are not disclosed.
- Severity for the rights row is "major" as a release blocker, not as a claim error.
- Positional-term and function-word sets in `storm_message.py` are mine.

## 12. Reproduce
From the new repository root (paths as on this machine):
```
python3 -B audit/08-multimedia/scripts/storm_message.py --repo ~/UniversalSemanticTunneling --out audit/08-multimedia/data
python3 -B audit/08-multimedia/scripts/storm_renders.py --repo ~/UniversalSemanticTunneling --codex-sessions ~/.codex/sessions --out audit/08-multimedia/data
python3 -B audit/08-multimedia/scripts/media_numbers.py --repo ~/UniversalSemanticTunneling --media "~/Documents/ChatGPT/Sound&Video/Person Say Thing" --pdt ~/Desktop/PDT-reconstructions --out audit/08-multimedia/data
python3 -B audit/08-multimedia/scripts/provenance.py --repo ~/UniversalSemanticTunneling --media "~/Documents/ChatGPT/Sound&Video/Person Say Thing" --pdt ~/Desktop/PDT-reconstructions --codex-sessions ~/.codex/sessions --claude-projects ~/.claude/projects --out audit/08-multimedia/data
python3 -B audit/08-multimedia/scripts/rights_inventory.py --repo ~/UniversalSemanticTunneling --kit ~/Desktop/PDT-reconstructions/ust-launch-kit --media "~/Documents/ChatGPT/Sound&Video/Person Say Thing" --newrepo . --out audit/08-multimedia/data
python3 -B audit/08-multimedia/scripts/claims_table.py --repo ~/UniversalSemanticTunneling --data audit/08-multimedia/data
```
`storm_renders.py`, `provenance.py` and the `scripts/explore/` helpers need the `zstandard` module (or the `zstd`
binary) to read Codex rollouts. Standard library otherwise. Every data row carries the sha256 of the file it came from.
