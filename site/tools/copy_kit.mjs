#!/usr/bin/env node
/* Copy the parts of the UST launch kit that the site needs into site/kit/, and write site/kit/MANIFEST.json.
 *
 *   node site/tools/copy_kit.mjs --kit <path to the launch kit> [--dry]
 *
 * The launch kit is read only: this script only reads from --kit and only writes inside site/kit/.
 * Relative structure is kept (kit/scenes, kit/assets, kit/data), so the scene pages run as they do in the kit.
 *
 * What is copied: an explicit allowlist (SCENE_PAGES, JS, CSS, DATA, SFX, THREAD below) and the recorded narration that
 * the copied scenes actually play, computed the way assets/js/narrator.js chooses a file: a recording is used only when
 * its word list equals the line's current text (after the text changes below); the paced .m4a first when it matches,
 * with the .mp3 kept as the fallback for browsers without AAC.
 *
 * Never copied, whatever the allowlist says (DENY): .env*, data/voices.js, data/runs/, data/new_games.js (extracted
 * from the unpublished data/runs/), assets/audio/audition/, renders/, dist/, tools/, .git, the editor, voices.html,
 * auditions.html, sheet.html, the rough cut, the film and song scenes and their media (t_film, t_sound,
 * assets/thread/film/, assets/thread/sound/: audit/08-multimedia/data/rights.csv marks them exclude; the sources are
 * commercial works).
 *
 * Changes made to copied files (listed per file in MANIFEST.json under "changes"; the run stops if a text to change
 * is not found, so a changed kit cannot be copied half-patched):
 *   - every text file: local home-directory paths removed; the research checkout's path made repository-relative.
 *   - data/narration.js: ElevenLabs voice ids blanked; the song and film thread scenes removed; "about bear lifestyles"
 *     dropped from the bear games' request lines (the real prompts are titled "a word game"); two t_image captions
 *     corrected (the writer saw the picture; the six drawings are not a scored comparison).
 *   - data/thread.js: song and film parts reduced to numbers; the Storm image credit corrected (generated with
 *     ChatGPT by the author); references to files that are not shipped set to null.
 *   - assets/audio/manifest.js, assets/audio/paced.js: only entries whose audio file is shipped are kept.
 *   - assets/js/t_image.js: a comment's "the author's own image" corrected.
 *   - assets/js/avatars.js: the bridge of Grok's glasses clamped at width 0 (it was -0.27: a console error; same drawing).
 *   - assets/css/stage.css: rules appended so the player and its controls fit a phone or a narrow frame.
 *   - data/new_games.js: a stub (the real file is withheld) so scenes/game.html does not log a 404.
 */
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync, mkdirSync, existsSync, rmSync } from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SITE = path.resolve(HERE, '..');
const OUT = path.join(SITE, 'kit');
const args = process.argv.slice(2);
const opt = (name) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : null; };
if (!opt('--kit')) { console.error('usage: node site/tools/copy_kit.mjs --kit <path to the launch kit> [--dry]'); process.exit(2); }
const KIT = path.resolve(opt('--kit').replace(/^~(?=\/)/, os.homedir()));
const DRY = args.includes('--dry');
if (!existsSync(path.join(KIT, 'scenes')) || !existsSync(path.join(KIT, 'assets/js/scenes.js'))) { console.error('not a launch kit: ' + KIT); process.exit(2); }

/* ---- the allowlist ---- */
const SCENE_PAGES = ['rules', 'empathy', 'q_precision', 'q_survivorship', 'q_plato', 'q_threebody', 'q_curie', 'q_humans', 'q_envy5',
  'shame_bear', 'shame_brainrot', 'dilemma', 'game', 'q_evaluation', 't_erase', 't_kimi', 't_eci', 't_image'];
/* narration prefixes whose recordings are needed: the game scenes above (game.html is used for theseus), and the lines every scene shares */
const AUDIO_SCENES = ['rules', 'empathy', 'q_precision', 'q_survivorship', 'q_plato', 'q_threebody', 'q_curie', 'q_humans', 'q_envy5',
  'shame_bear', 'shame_brainrot', 'dilemma', 'theseus', 'q_evaluation', 't_erase', 't_kimi', 't_eci', 't_image', 'setup', 'quiz', 'judge'];
const JS = ['sprites.traced.js', 'avatars.js', 'chat.js', 'figures.js', 'narrator.js', 'timeline.js', 'scenes.js', 'rules.js', 'thread.js',
  't_image.js', 't_erase.js', 't_kimi.js', 't_eci.js'].map((f) => 'assets/js/' + f);
const CSS = ['tokens.css', 'avatar.css', 'chat.css', 'stage.css', 'figure.css', 'thread.css'].map((f) => 'assets/css/' + f);
const DATA = ['games.js', 'short_games.js', 'launch_games.js', 'thread.js', 'edit.js', 'narration.js', 'examples.js'].map((f) => 'data/' + f);
const SFX = ['knock.wav', 'open.wav', 'send.wav', 'type_a.wav', 'type_b.wav', 'type_c.wav'].map((f) => 'assets/audio/sfx/' + f);
const THREAD = [
  ...['fable', 'opus', 'astra', 'sol', 'terra', 'luna'].map((k) => `assets/thread/image/${k}.svg.js`),   // the six readers' drawings (rights.csv: include)
  'assets/thread/image/source.png',                                                                       // the Storm image, generated with ChatGPT by the author (rights.csv: include with corrected credit)
  ...[0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100].map((n) => `assets/thread/erase/astra-${String(n).padStart(3, '0')}.jpg`)   // GPT-6.2 Astra's drawings (rights.csv: include)
];

/* ---- never copied ---- */
const DENY = [/(^|\/)\.env/, /^data\/voices\.js$/, /^data\/runs\//, /^data\/new_games\.js$/, /^assets\/audio\/audition\//, /^renders\//, /^dist\//, /^tools\//,
  /(^|\/)\.git(\/|$)/, /^editor\.html$/, /^assets\/js\/editor\.js$/, /^assets\/css\/editor\.css$/, /^voices\.html$/, /^auditions\.html$/, /^sheet\.html$/,
  /rough-cut/, /^assets\/thread\/film\//, /^assets\/thread\/sound\//, /(^|\/)t_(film|sound)\.(html|js)$/, /^site\//];
const WITHHELD = [
  { files: 'scenes/t_film.html, scenes/t_sound.html, assets/js/t_film.js, assets/js/t_sound.js, assets/thread/film/ (all reconstruction frames and their index), assets/thread/sound/ (all excerpts)', why: 'The song and film material is not shown because the sources are commercial works: audit/08-multimedia/data/rights.csv marks these files exclude. data/thread.js keeps only numbers for the song and the film.' },
  { files: 'assets/thread/image/*.svg (non-script duplicates of the *.svg.js drawings)', why: 'Not loaded by the scene (it uses the .svg.js copies); 7.2 MB.' },
  { files: 'assets/rough-cut/**', why: 'The rough cut needs renders/ (never copied); rights.csv marks parts of it exclude; no scene uses it.' },
  { files: 'data/new_games.js and scenes/climate_all.html', why: 'new_games.js is extracted from the unpublished run folders in the kit\'s data/runs/.' },
  { files: 'scenes plato, cleopatra, irony, cogito, marie_curie, survivorship, rough-cut and their recordings', why: 'Not used by any evaluation page; their games are readable in evals/explorer.html. Dropped to keep the site small.' },
  { files: 'figures/*.html, assets/svg/, index.html, assets/js/site.js, assets/css/site.css', why: 'The kit\'s own website draft and fixed-width launch pictures; the site has its own pages.' },
  { files: 'recordings of the request line of shame_bear and q_threebody (and their quiz variants)', why: 'They say "about bear lifestyles", which is not in the real prompt; the line\'s text was corrected, so the browser voice reads it.' }
];

/* ---- helpers ---- */
const sha = (buf) => createHash('sha256').update(buf).digest('hex');
const HOME = os.homedir().replace(/\/+$/, '') + '/';
const TEXT = /\.(js|json|css|html|md|txt)$/;
function replaceOnce(text, from, to, what) {
  if (!text.includes(from)) throw new Error(what + ': text not found; the kit changed, update copy_kit.mjs');
  return text.split(from).join(to);
}
function splitAssign(text, name) {
  const at = text.indexOf('window.' + name + ' = ');
  if (at < 0) throw new Error('no window.' + name + ' assignment');
  const head = text.slice(0, at), body = text.slice(at + ('window.' + name + ' = ').length).replace(/;\s*$/, '');
  return { head, obj: JSON.parse(body) };
}
const joinAssign = (head, name, obj) => head + 'window.' + name + ' = ' + JSON.stringify(obj, null, 1) + ';\n';

/* text changes common to every copied text file */
function scrub(text, changes) {
  const original = text;
  if (text.includes(HOME)) text = text.split(HOME).join('~/');
  /* the research checkout: keep paths inside it as repository-relative, and never name the local folder */
  text = text.replace(/~\/UniversalSemanticTunneling\//g, '').replace(/~\/UniversalSemanticTunneling\b/g, '(research repository)');
  text = text.replace(/~\/(Desktop|Documents|Downloads)\/[^"'\s)]*/g, '(local folder)');
  if (text !== original) changes.push('local paths removed');
  return text;
}

/* ---- per-file changes ---- */
const PATCH = {
  'data/narration.js': (text, changes) => {
    text = text.replace(/voice_id: '[^']*'/g, "voice_id: ''").replace(/public_owner_id: '[^']*'/g, "public_owner_id: ''");
    changes.push('ElevenLabs voice ids blanked');
    const n = (text.match(/ about bear lifestyles:/g) || []).length;
    if (n < 2) throw new Error('narration.js: "about bear lifestyles" request lines not found');
    text = text.split(' about bear lifestyles:').join(':');
    changes.push(`"about bear lifestyles" removed from ${n} request lines (the prompts are titled "a word game")`);
    text = replaceOnce(text, "n7: ['narrator', 'Five of the six drew the same scene: a figure on a summit, a golden tether running down to a glowing sphere, and a gate of light below.'],",
      "n7: ['narrator', 'Here are all six drawings of the same message. No comparison with the original was scored.'],", 't_image.n7');
    text = replaceOnce(text, "outro: ['narrator', 'Not one pixel was sent. Only words.']",
      "outro: ['narrator', 'The writer saw the picture. The six readers saw only its words.']", 't_image.outro');
    changes.push('t_image captions n7 and outro corrected');
    const a = text.indexOf("    t_sound: { title: 'A song in 33 words'"), b = text.indexOf('\n  };\n  /* Every title card and every line');
    if (a < 0 || b < 0 || b < a) throw new Error('narration.js: the t_sound/t_film blocks were not found');
    text = text.slice(0, a).replace(/\s*$/, '\n') + '    /* SITE COPY: the song and film thread scenes are not on the website (commercial sources; audit/08-multimedia/data/rights.csv) */' + text.slice(b);
    changes.push('song and film thread scenes removed');
    return text;
  },
  'data/thread.js': (text, changes) => {
    const { head, obj } = splitAssign(text, 'UST_THREAD');
    const pick = (o, keys) => Object.fromEntries(keys.filter((k) => o && o[k] != null && typeof o[k] === 'number').map((k) => [k, o[k]]));
    const note = 'Numbers only: the source is a commercial work, and the song and film material is not on the website (audit/08-multimedia/data/rights.csv).';
    obj.sound = Object.assign(pick(obj.sound, ['score_words', 'distinct', 'source_seconds', 'reconstruction_seconds', 'bpm']), { site_note: note });
    obj.film = Object.assign(pick(obj.film, ['score_words', 'shots', 'sections', 'duration', 'source_seconds']), { site_note: note });
    if (obj.sources) { delete obj.sources.sound; delete obj.sources.film; }
    const removed = ['sound: everything but numbers', 'film: everything but numbers'];
    if (obj.image) {
      obj.image.drawings.forEach((d) => { if (d.svg) { removed.push('image.drawings[' + d.key + '].svg (not shipped)'); d.svg = null; } });
      obj.image.credit = 'Generated with ChatGPT by the author (OpenAI gpt-image), 18 November 2026; see audit/08-multimedia/data/rights.csv.';
      removed.push('image.credit corrected');
    }
    obj.site_withheld = removed;
    changes.push('song and film reduced to numbers; Storm credit corrected; ' + removed.length + ' entries changed');
    return joinAssign(head, 'UST_THREAD', obj);
  },
  'assets/js/t_image.js': (text, changes) => {
    text = replaceOnce(text, '(the author\'s own image of the masked-SVG study)', '(generated with ChatGPT by the author for the masked-SVG study)', 't_image.js comment');
    changes.push('comment: image credit corrected');
    return text;
  },
  'assets/js/avatars.js': (text, changes) => {
    /* Grok's two lenses share their middle bar, so the bridge between them came out 0.27 wide below zero: the browser logged
       "<rect> attribute width: A negative value is not valid" on every scene with Grok. Drawn the same either way. */
    text = replaceOnce(text, 'rect([l0[0] + l0[2], by, l1[0] - l0[0] - l0[2], t], fr)', 'rect([l0[0] + l0[2], by, Math.max(0, l1[0] - l0[0] - l0[2]), t], fr)', 'avatars.js glasses bridge');
    changes.push('glasses bridge width clamped at 0 (removes a console error for Grok; same drawing)');
    return text;
  },
  'assets/css/stage.css': (text, changes) => {
    text += '\n/* SITE COPY (site/tools/copy_kit.mjs): the player on a narrow screen or in a narrow frame. Without this the bar\n' +
      '   (button, slider, clock, speed menu, mute, a status sentence that never wraps) is wider than a phone, and a phone\n' +
      '   then lays the whole page out wider than itself, so the stage is drawn for that width and cut off. */\n' +
      '.ust-controls { box-sizing: border-box; max-width: 100vw; }\n' +
      '.ust-controls .tl-seek { min-width: 0; }\n' +
      '/* the frame holds a 1920-wide stage that the timeline scales down; until it does, the frame was 1920 wide and a phone\n' +
      '   zoomed the whole page out to fit it (the stage then measured itself against that wider window) */\n' +
      'html.ust-page:not(.ust-bare) .ust-frame { max-width: 100vw; }\n' +
      '@media (max-width: 900px) { .ust-controls .tl-voice { display: none; } }\n' +
      '@media (max-width: 640px) { .ust-controls { width: 100vw; gap: 8px; padding: 8px 10px; } .ust-controls .tl-speed { display: none; } .ust-controls .tl-time { min-width: 0; font-size: 12px; } .ust-controls button { width: 32px; height: 30px; } }\n';
    changes.push('appended rules for the player on narrow screens');
    return text;
  }
};

/* ---- 1. what to copy ---- */
const files = new Map();
function want(rel, why) {
  if (DENY.some((re) => re.test(rel))) throw new Error('refusing to copy a denied file: ' + rel);
  if (!existsSync(path.join(KIT, rel))) throw new Error('missing in the kit: ' + rel);
  if (!files.has(rel)) files.set(rel, { why });
}
SCENE_PAGES.forEach((k) => want('scenes/' + k + '.html', 'scene page'));
JS.forEach((f) => want(f, 'scene code'));
CSS.forEach((f) => want(f, 'scene styles'));
DATA.forEach((f) => want(f, 'scene data'));
SFX.forEach((f) => want(f, 'sound effect (made from numbers by the kit\'s tools/make_sfx.mjs)'));
THREAD.forEach((f) => want(f, 'thread scene asset (model-made, or generated with ChatGPT by the author)'));
want('assets/audio/manifest.js', 'which recordings exist, with word timings (trimmed to the shipped files)');
want('assets/audio/paced.js', 'which paced recordings exist (trimmed to the shipped files)');

/* ---- 2. the text of every copied text file, with its changes ---- */
const texts = new Map(), changesOf = new Map();
for (const rel of files.keys()) {
  if (!TEXT.test(rel)) continue;
  const changes = [];
  let text = scrub(readFileSync(path.join(KIT, rel), 'utf8'), changes);
  if (PATCH[rel]) text = PATCH[rel](text, changes);
  texts.set(rel, text); changesOf.set(rel, changes);
}

/* ---- 3. the recordings the copied scenes play, judged against the CHANGED narration ---- */
const sandbox = { location: { search: '' } };
sandbox.window = sandbox; sandbox.globalThis = sandbox;
for (const f of ['data/games.js', 'data/short_games.js', 'data/launch_games.js', 'data/thread.js', 'data/edit.js', 'data/examples.js', 'data/narration.js', 'assets/audio/manifest.js', 'assets/audio/paced.js']) {
  vm.runInNewContext(texts.get(f), sandbox, { filename: f });
}
const N = sandbox.UST_NARRATION, M = sandbox.UST_AUDIO.lines, P = sandbox.UST_PACED.lines;
const tokens = (t) => String(t).split(/\s+/).filter(Boolean).join(' ');
const audio = new Set(), audioWhy = {};
const staleLines = []; let unrecorded = 0;
for (const l of N.lines) {
  if (!AUDIO_SCENES.includes(l.id.split('.')[0])) continue;
  const text = tokens(l.say || l.text), rec = M[l.id], pac = P[l.id];
  const recOK = rec && rec.words && tokens(rec.words.map((w) => w.w).join(' ')) === text && !rec.mock;
  const pacOK = pac && pac.words && tokens(pac.words.map((w) => w.w).join(' ')) === text;
  if (recOK) { audio.add(rec.src); audioWhy[rec.src] = l.id; }
  if (pacOK) { audio.add(pac.src); audioWhy[pac.src] = l.id + ' (paced)'; }
  if (rec && !recOK) staleLines.push(l.id);
  if (!rec && !pacOK) unrecorded++;
}
for (const src of audio) want(src, 'recorded narration: ' + audioWhy[src]);
for (const rel of ['assets/audio/manifest.js', 'assets/audio/paced.js']) {
  const name = rel.endsWith('manifest.js') ? 'UST_AUDIO' : 'UST_PACED';
  const { head, obj } = splitAssign(texts.get(rel), name);
  const keep = {}; let dropped = 0;
  for (const [id, e] of Object.entries(obj.lines)) { if (audio.has(e.src)) keep[id] = e; else dropped++; }
  obj.lines = keep;
  obj.site_note = 'Trimmed for the website by site/tools/copy_kit.mjs: only lines whose audio file is shipped in site/kit are listed (' + Object.keys(keep).length + ' kept, ' + dropped + ' dropped).';
  texts.set(rel, joinAssign(head, name, obj));
  changesOf.get(rel).push(`trimmed to shipped audio: ${Object.keys(keep).length} entries kept, ${dropped} dropped`);
}

/* ---- 4. write ---- */
if (!DRY) { rmSync(OUT, { recursive: true, force: true }); mkdirSync(OUT, { recursive: true }); }
const manifest = [];
let total = 0;
for (const [rel, info] of [...files.entries()].sort((a, b) => a[0].localeCompare(b[0]))) {
  const raw = readFileSync(path.join(KIT, rel));
  const out = texts.has(rel) ? Buffer.from(texts.get(rel), 'utf8') : raw;
  if (!DRY) { mkdirSync(path.dirname(path.join(OUT, rel)), { recursive: true }); writeFileSync(path.join(OUT, rel), out); }
  total += out.length;
  manifest.push({ path: rel, bytes: out.length, source_sha256: sha(raw), copy_sha256: sha(out), why: info.why, changes: changesOf.get(rel) || [] });
}
/* scenes/game.html loads data/new_games.js (tolerating its absence) and it is withheld: a stub keeps the console clean */
{
  const rel = 'data/new_games.js', text = '/* SITE STUB (site/tools/copy_kit.mjs): the launch kit\'s data/new_games.js is extracted from unpublished run\n   folders, so it is not on the website. scenes/game.html loads this file only if it exists; this stub adds no games. */\n';
  if (!DRY) writeFileSync(path.join(OUT, rel), text);
  total += Buffer.byteLength(text);
  manifest.push({ path: rel, bytes: Buffer.byteLength(text), source_sha256: null, copy_sha256: sha(Buffer.from(text)), why: 'stub written by the site, not copied', changes: ['stub: the kit file is withheld'] });
}
const head = (() => { try { const h = readFileSync(path.join(KIT, '.git/HEAD'), 'utf8').trim(); if (h.startsWith('ref: ')) { const f = path.join(KIT, '.git', h.slice(5)); return existsSync(f) ? readFileSync(f, 'utf8').trim() : null; } return h; } catch { return null; } })();
const doc = {
  written_by: 'site/tools/copy_kit.mjs',
  written_at: new Date().toISOString(),
  source: 'the UST launch kit (the project owner\'s working folder; not published)',
  source_git_commit: head,
  files: manifest.length,
  bytes: total,
  narration: { lines_without_a_shipped_recording: unrecorded, recordings_not_shipped_because_the_text_differs: staleLines, audio_files: audio.size },
  withheld: WITHHELD,
  never_copied: DENY.map(String),
  list: manifest
};
if (!DRY) writeFileSync(path.join(OUT, 'MANIFEST.json'), JSON.stringify(doc, null, 1) + '\n');
console.log(`${DRY ? '[dry] ' : ''}${manifest.length} files, ${(total / 1048576).toFixed(2)} MB -> site/kit`);
console.log(`audio files: ${audio.size}; recordings not shipped because the text differs: ${staleLines.join(', ') || 'none'}; lines without any recording: ${unrecorded}`);
console.log('changed files:'); manifest.filter((m) => m.changes.length).forEach((m) => console.log('  ' + m.path + ': ' + m.changes.join('; ')));
