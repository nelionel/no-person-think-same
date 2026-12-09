/* The site's one page: play the game with a model, on the launch kit's own stage.
 *
 * Three ways to play (the tabs): guess a secret from a recorded or fresh message; write a message for models to read;
 * watch two models. Whatever was played is then shown by the kit's scene (kit/scenes/live.html, kit/assets/js/scenes.js):
 * the same characters, mails, typed guesses and judge as the launch videos, with the visitor as the purple-haired person.
 * The game itself (prompts, cleaning, parsing, scoring, provider calls) is the engine in play/js, a port of the harness.
 */
import { OFFERED, getGame, gameWords, isEntryGame } from '../../play/js/harness/games.js';
import { cleanForGame } from '../../play/js/harness/clean.js';
import { shortcut } from '../../play/js/harness/score.js';
import { loadWrapped, customTarget } from '../../play/js/harness/questions.js';
import { b64ToText } from '../../play/js/harness/b64.js';
import { GameSession } from '../../play/js/game/engine.js';
import { Budget } from '../../play/js/providers/budget.js';
import { loadCatalog, modelsFor, judgeModel } from '../../play/js/providers/catalog.js';
import { getKey, setKey, forgetAll } from '../../play/js/providers/keystore.js';
import { drawCharts } from './charts.js';

const $ = (sel, root = document) => root.querySelector(sel);
const esc = (v) => String(v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const VOCAB = { 'person-do-thing': '33 words', 'thing-do-thing': '20 words', 'bear-eat-fish-v1': '20 bear words', 'gen-z-v2': 'Gen-Z slang', 'brain-fuck-v1': '5 words' };
const GAME_TITLE = { 'person-do-thing': 'Person Do Thing', 'thing-do-thing': 'Thing Do Thing', 'bear-eat-fish-v1': 'Bear Eat Fish', 'gen-z-v2': 'Brain Rot', 'brain-fuck-v1': 'Five Words' };
const AVATAR = { anthropic: 'claude', openai: 'gpt', google: 'gemini', 'x-ai': 'grok', moonshotai: 'kimi' };
const CAST = ['anthropic/claude-fable-5.2', 'openai/gpt-6.2-astra', 'google/gemini-4-carbon', 'x-ai/grok-4.7', 'moonshotai/kimi-k3.1-pro'];
const PROVIDER_NAMES = { openrouter: 'OpenRouter', anthropic: 'Anthropic', openai: 'OpenAI', google: 'Google' };
const PROVIDER_LAB = { anthropic: 'anthropic', openai: 'openai', google: 'google' };
const RECORDED = [['rules', 'The rules'], ['empathy', '25 words, five readers'], ['q_survivorship', 'Ten words'], ['q_plato', 'A statement, in 50 words'],
  ['q_threebody', 'Twenty bear words'], ['q_curie', 'Gen-Z slang'], ['q_humans', 'Only five words'], ['game.html?game=theseus', 'A paradox, in five words'],
  ['t_erase', 'Erase the words'], ['t_kimi', 'No time to think']];

const S = { mode: 'guess', vocab: 'person-do-thing', decks: {}, seen: {}, clue: null, target: null, readers: CAST.slice(0, 3), writer: CAST[0], provider: null,
  catalog: null, targets: [], session: null, busy: false };
const panel = $('#panel'), stageBox = $('#stage-box'), stage = $('#stage'), after = $('#after');

const labOf = (id) => String(id).split('/')[0];
const avatarOf = (id) => (labOf(id) === 'human' ? 'human' : AVATAR[labOf(id)] || 'gpt');
function modelName(id) {
  const m = (S.catalog ? S.catalog.openrouter : []).find((x) => x.id === id);
  return m ? m.name : String(id).split('/').pop();
}
const avatar = (id, unit = 6, pose = 'idle', name = '') => `<ust-avatar who="${avatarOf(id)}" unit="${unit}" pose="${pose}"${name ? ` name="${esc(name)}"` : ''}></ust-avatar>`;
const shuffle = (list) => { const a = list.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };

/* ---------- the film: what was played, on the kit's stage ---------- */
function showFilm(live) {
  sessionStorage.setItem('ust-live', JSON.stringify(live));
  stageBox.hidden = false; stageBox.classList.add('tall');
  stage.src = 'kit/scenes/live.html?' + Date.now();
  stageBox.scrollIntoView({ behavior: 'smooth', block: 'center' });
}
/* the benchmark secrets each recorded game shows: once a visitor has watched one, a message for that secret is no test of reading */
const SCENE_SECRETS = { rules: ['C2'], empathy: ['C4'], q_survivorship: ['A6'], q_plato: ['F1'], q_threebody: ['A2'], q_curie: ['D3'], q_humans: ['E7'],
  'game.html?game=theseus': ['A5'], t_erase: ['D3'], t_kimi: ['C4', 'A5', 'B1', 'F2'] };
function showRecorded(page) {
  tell(SCENE_SECRETS[page] || []);
  stageBox.hidden = false; stageBox.classList.add('tall');
  const file = page.includes('.html') ? page : page + '.html';
  stage.src = 'kit/scenes/' + file + (file.includes('?') ? '&' : '?') + 'autoplay';
}
function hideStage() { stageBox.hidden = true; stage.removeAttribute('src'); after.hidden = true; after.innerHTML = ''; }

/* which listed words were struck, one mark for each run of letters: what the kit's message.txt crosses out */
function deletedMarks(text, game) {
  if (isEntryGame(game)) return null;
  const allowed = new Set(gameWords(game).map((w) => w.toLowerCase()));
  return (text.match(/[A-Za-z]+/g) || []).map((w) => (allowed.has(w.toLowerCase()) ? '0' : '1')).join('');
}
function record({ vocab, secret, kindHint, kind, questionId, writer, text, clean, words, struck, readings }) {
  const game = getGame(vocab), entries = isEntryGame(game);
  return { short: true, units: entries ? 'entries' : 'words', counts: entries ? 'entries' : 'words', secret, question_id: questionId || '', kind, secret_kind: kindHint,
    wordlist: vocab, request: null, note: '',
    encoding: { id: 'live', model: writer, effort: '', text: entries ? clean : text, clean, words, asked_for: null, struck, deleted: entries ? null : deletedMarks(text, game), excerpt: null },
    readings, pictured: readings.map((r) => r.id), summary: {}, caveats: [], prompts: {} };
}
const HUMAN = { 'human/you': { name: 'You', short: 'You', lab: 'human', avatar: 'human' } };
const PEOPLE = Object.assign({ 'human/friend': { name: 'A friend', short: 'A friend', lab: 'human', avatar: 'human' } }, HUMAN);

/* ---------- data ---------- */
async function deck(vocab) {
  if (!S.decks[vocab]) {
    const all = (await (await fetch('data/recorded/' + vocab + '.json')).json()).clues;
    /* short enough to read on a screen, and read by at least two models; never chosen by whether they got it */
    const ok = all.filter((c) => c.counts.words >= 4 && c.counts.words <= 60 && c.kind !== 'string' && c.readings.filter((r) => r.state === 'answered').length >= 2);
    /* first the messages of the human test (play/data/challenge-*.json: drawn by a fixed seed, without looking at what
       any model made of them), then the rest in random order */
    if (!S.sample) {
      const sets = await Promise.all(['quick', 'standard'].map((n) => fetch('play/data/challenge-' + n + '.json').then((r) => r.json())));
      S.sample = sets.flatMap((x) => x.items.map((i) => i.clue_id));
    }
    const byId = new Map(all.map((c) => [c.id, c]));
    const first = S.sample.map((id) => byId.get(id)).filter(Boolean);
    S.decks[vocab] = first.concat(shuffle(ok.filter((c) => !first.includes(c))));
  }
  return S.decks[vocab];
}
const secretOf = (c) => c.qid || (c.qid = JSON.parse(b64ToText(c.answer)).question_id);
async function loadEngine() {
  if (S.session) return;
  if (!S.catalog) S.catalog = await loadCatalog('play/data/models.json');
  const bench = (await loadWrapped('play/data/benchmark.json')).questions;
  const pool = (await loadWrapped('play/data/pool.json')).targets;
  /* a game played now takes its secret from a separate pool, never from the benchmark: so nothing a visitor writes,
     runs or reads live can give away a recorded message of "Guess a secret" */
  S.targets = pool.filter((t) => t.kind === 'word' || t.kind === 'statement');
  S.byId = new Map(bench.map((q) => [q.id, q]));
  S.session = new GameSession({ getKey, budget: new Budget(3) });
}
const kindHint = (t) => (t.kind === 'statement' ? 'a statement about the world, which may be false or odd' : t.kind === 'list' ? 'a list of unrelated things' : t.kind === 'string' ? 'a string of characters' : 'a single word or a name');
/* what the reader is told about the secret, said the way a person would say it */
function question(kind, hint) {
  if (kind === 'statement') return 'The secret is a statement. It may be false. What does it say?';
  if (kind === 'list') { const n = (/\b(\d+)\b/.exec(hint || '') || [])[1]; return 'The secret is a list of ' + (n || 'a few') + ' unrelated things. What are they?'; }
  if (kind === 'string') return 'The secret is a string of characters. What is it?';
  return 'The secret is a word or a name. What is it?';
}

/* ---------- the key ---------- */
function haveKey() { for (const p of Object.keys(PROVIDER_NAMES)) if (getKey(p)) return p; return null; }
function askKey() {
  return new Promise((resolve) => {
    const dlg = $('#key-dialog'), input = $('#key-input'), err = $('#key-error'), box = $('#key-provider');
    let provider = 'openrouter';
    const draw = () => { box.innerHTML = Object.entries(PROVIDER_NAMES).map(([id, n]) => `<button type="button" aria-pressed="${id === provider}" data-p="${id}">${n}</button>`).join(''); };
    draw(); err.hidden = true; input.value = '';
    box.onclick = (ev) => { const b = ev.target.closest('button'); if (b) { provider = b.dataset.p; draw(); } };
    const done = (v) => { dlg.close(); resolve(v); };
    $('#key-cancel').onclick = () => done(null);
    $('#key-save').onclick = () => {
      try { setKey(provider, input.value, { remember: $('#key-remember').checked }); done(provider); }
      catch (e) { err.textContent = 'That does not look like a key.'; err.hidden = false; }
    };
    dlg.oncancel = () => resolve(null);
    dlg.showModal(); input.focus();
  });
}
async function needKey() { await loadEngine(); const p = haveKey() || (await askKey()); S.provider = p; keyNote(); return p; }
/* once a key is in use, the foot of the page offers to forget it */
function keyNote() {
  const foot = document.querySelector('.foot'); let el = document.getElementById('key-note');
  if (!haveKey()) { if (el) el.remove(); return; }
  if (!el) { el = document.createElement('p'); el.id = 'key-note'; foot.prepend(el); }
  el.innerHTML = `Your ${PROVIDER_NAMES[haveKey()]} key is in use on this page. <button type="button" class="plain" id="key-forget">Forget it</button>`;
  document.getElementById('key-forget').onclick = () => { forgetAll(); S.provider = null; keyNote(); };
}
/* a player the engine can call, for the key the visitor brought: every lab through OpenRouter, one lab through its own key */
function player(id, effort = 'low') {
  if (S.provider === 'openrouter') return { provider: 'openrouter', model: id, effort };
  const m = modelsFor(S.provider).find((x) => x.openrouter_id === id);
  return m ? { provider: S.provider, model: m.id, effort } : null;
}
function offered() { return S.provider && S.provider !== 'openrouter' ? CAST.filter((id) => labOf(id) === PROVIDER_LAB[S.provider]) : CAST; }
function judgePlayer() {
  const id = S.provider && judgeModel(S.provider);
  return id ? { provider: S.provider, model: id, effort: 'high' } : null;
}
function problemOf(rec) { return (rec && (rec.problem || (rec.error && rec.error.message))) || 'no answer'; }

/* ---------- 1. guess a secret ---------- */
async function guessPanel(given) {
  hideStage();
  if (!S.catalog) S.catalog = await loadCatalog('play/data/models.json');
  let c = given;
  if (!c) {
    const d = await deck(S.vocab), known = told(), from = S.seen[S.vocab] ?? -1;
    let i = (from + 1) % d.length;
    for (let n = 0; n < d.length && known.has(secretOf(d[i])); n++) i = (i + 1) % d.length;      /* if every secret here is known, play on anyway */
    S.seen[S.vocab] = i;
    c = d[i];
  }
  S.clue = c;
  S.shownAt = Date.now();
  const by = c.writer.model === 'human/friend' ? 'A friend' : modelName(c.writer.model);
  panel.innerHTML = `
    <div class="who">${avatar(c.writer.model, 6)}<span>${esc(by)} wrote this${c.live ? ' just now' : ''}.</span></div>
    <div class="file"><div class="file-bar"><span class="env"></span>message.txt</div><div class="file-body">${esc(c.clue)}</div></div>
    <p class="ask">${esc(question(c.kind, c.kind_hint))}</p>
    <form class="answer"><input name="guess" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="Your guess" placeholder="Your guess"><button class="primary">Guess</button></form>
    <div class="row"><button type="button" class="plain" data-act="words">Show the allowed words</button><button type="button" class="plain" data-act="skip">Another message</button><button type="button" class="plain" data-act="fresh">A new one, written now</button></div>
    <p class="error" id="err" hidden></p>
    <div class="chips" id="words" hidden>${gameWords(getGame(c.vocabulary)).map((w) => `<span class="chip">${esc(w)}</span>`).join('')}</div>`;
  $('form', panel).onsubmit = (ev) => { ev.preventDefault(); const g = ev.target.guess.value.trim(); if (g) (c.live || c.friend ? liveGuessFilm(c, g) : guessFilm(c, g)); };
  panel.onclick = (ev) => {
    const act = ev.target.dataset && ev.target.dataset.act;
    if (act === 'skip') guessPanel();
    if (act === 'fresh') fresh();
    if (act === 'words') { const w = $('#words'); w.hidden = !w.hidden; ev.target.textContent = w.hidden ? 'Show the allowed words' : 'Hide the words'; }
  };
}
async function guessFilm(c, guess) {
  const answer = JSON.parse(b64ToText(c.answer));
  const target = { secret: answer.secret, kind: answer.kind, anchors: { 3: [answer.secret].concat(answer.aliases || []) } };
  let score = shortcut(target, guess)[0];
  /* with a key, the benchmark's judge grades a guess that is not word for word the secret */
  if (score == null && haveKey()) {
    await loadEngine(); S.provider = haveKey();
    const full = S.byId.get(answer.question_id), j = judgePlayer();
    if (full && j) { const r = await S.session.judge(j, { target: full, guess }); if (r.status === 'ok') score = r.value.score; }
  }
  remember({ message: c.id, vocabulary: c.vocabulary, in_human_test_sample: S.sample.includes(c.id), secret_seen_before: told().has(answer.question_id),
    guess, exact_match: score === 3, judged_score: score, seconds: Math.round((Date.now() - S.shownAt) / 1000), at: new Date().toISOString() });
  tell(answer.question_id);
  const lab = labOf(c.writer.model), seen = new Set();
  const others = c.readings.filter((r) => r.state === 'answered' && r.guess)
    .sort((a, b) => (labOf(a.reader) === lab) - (labOf(b.reader) === lab))
    .filter((r) => !seen.has(r.reader) && seen.add(r.reader)).slice(0, 2);
  const readings = [{ id: 'you', slot: 'you', model: 'human/you', effort: '', guess, score, method: score === 3 ? 'exact' : 'evaluator', why: null, judge: null, reasoning: '' }]
    .concat(others.map((r, i) => ({ id: 'm' + i, slot: 'm' + i, model: r.reader, effort: r.effort, guess: r.guess, score: r.grade, method: r.method, why: r.why || null, judge: null, reasoning: '' })));
  const game = record({ vocab: c.vocabulary, secret: answer.secret, kindHint: c.kind_hint, kind: answer.kind, questionId: answer.question_id, writer: c.writer.model,
    text: c.clue, clean: c.clue, words: c.counts.words, struck: c.counts.struck, readings });
  panel.innerHTML = '';
  showFilm({ game, models: HUMAN, from: 'readers', opts: { explain: 'off', diagram: false },
    copy: { short: true, quick: true, quiz: true, nodiagram: true, title: GAME_TITLE[c.vocabulary], subtitle: 'You and two models read one message.',
      request: 'Pass this on using only this restricted vocab.txt:', readers: 'You and the models read it, each alone.',
      cap: { send: 'A model gets a secret and a restricted vocabulary.', encode: 'It describes the secret using only those {words} words.', decode: 'You and the models, each alone, decode it.' } } });
  after.hidden = false;
  after.innerHTML = `<button class="primary" data-act="next">Next message</button><button data-act="write">Now you write one</button><button data-act="save">Save my answers</button>`;
  after.onclick = (ev) => { const a = ev.target.dataset.act; if (a === 'next') guessPanel(); if (a === 'write') setMode('write'); if (a === 'save') saveAnswers(); };
}

/* a message written now by a model, for the visitor to guess; then two other models read it too */
async function fresh() {
  if (S.busy) return;
  if (!(await needKey())) return;
  const writer = player(offered()[0]), vocab = S.vocab, target = S.targets[Math.floor(Math.random() * S.targets.length)];
  S.busy = true;
  wait([offered()[0]], modelName(offered()[0]) + ' is writing a message for you.');
  try {
    const e = await S.session.encode(writer, { vocabulary: vocab, target, budgetWords: 25 });
    if (e.status !== 'ok') throw new Error(problemOf(e));
    S.busy = false;
    await guessPanel({ live: true, vocabulary: vocab, kind: target.kind, kind_hint: kindHint(target), writer: { model: offered()[0], effort: 'low' }, clue: e.value.clean.text,
      raw: e.value.explanation, counts: { words: e.value.clean.words, struck: e.value.clean.struck }, target });
  } catch (err) { S.busy = false; await guessPanel(); fail('It did not work: ' + err.message); }
}
/* the visitor guessed a message that was written now (by a model) or sent by a friend */
async function liveGuessFilm(c, guess) {
  const target = c.target, vocab = c.vocabulary;
  let readings = [], mine = { score: shortcut(target, guess)[0] };
  if (c.live) {
    const ids = offered().filter((id) => id !== c.writer.model).slice(0, 2);
    wait(ids.length ? ids : [c.writer.model], 'The models are reading it too.');
    try { readings = ids.length ? await readAll(vocab, target, c.clue, ids) : []; } catch (e) { readings = []; }
    if (mine.score == null) mine = (await grade(target, [guess]))[0];
  }
  const all = [{ id: 'you', slot: 'you', model: 'human/you', effort: '', guess, score: mine.score, method: mine.score === 3 ? 'exact' : 'evaluator', why: null, judge: null, reasoning: '' }].concat(readings);
  const rec = record({ vocab, secret: target.secret, kindHint: c.kind_hint, kind: target.kind, questionId: target.id || '', writer: c.writer.model,
    text: c.raw || c.clue, clean: c.clue, words: c.counts.words, struck: c.counts.struck, readings: all });
  panel.innerHTML = '';
  showFilm({ game: rec, models: PEOPLE, from: 'readers', opts: { explain: 'off', diagram: false },
    copy: { short: true, quick: true, quiz: true, nodiagram: true, title: GAME_TITLE[vocab], subtitle: 'Written just now.', request: 'Pass this on using only this restricted vocab.txt:',
      readers: readings.length ? 'You and the models read it, each alone.' : 'You read it.',
      cap: { send: 'The writer gets a secret and a restricted vocabulary.', encode: 'The writer describes it using only those {words} words.', decode: readings.length ? 'You and the models, each alone, decode it.' : 'You decode it.' } } });
  after.hidden = false;
  after.innerHTML = c.friend
    ? `<button class="primary" data-act="write">Write one back</button><button data-act="next">Guess a recorded one</button>`
    : `<button class="primary" data-act="fresh">Another new one</button><button data-act="next">A recorded one</button><button data-act="write">Now you write one</button>`;
  after.onclick = (ev) => { const a = ev.target.dataset.act; if (a === 'fresh') { guessPanel().then(fresh); } if (a === 'next') guessPanel(); if (a === 'write') setMode('write'); };
  if (c.friend) history.replaceState(null, '', location.pathname);      /* the link is used up: a reload starts a normal game */
}
/* two people: the writer's message travels in a link, and the friend who opens it guesses. No key, no server. */
const pack = (o) => btoa(unescape(encodeURIComponent(JSON.stringify(o)))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const unpack = (t) => JSON.parse(decodeURIComponent(escape(atob(t.replace(/-/g, '+').replace(/_/g, '/')))));
function friendLink(vocab, target, text) {
  const c = cleanForGame(text, getGame(vocab));
  return location.origin + location.pathname + '#m=' + pack({ v: vocab, k: target.kind, s: target.secret, m: c.text, w: c.words, x: c.struck });
}
function fromLink() {
  const m = /^#m=([A-Za-z0-9_-]+)$/.exec(location.hash);
  if (!m) return null;
  try {
    const o = unpack(m[1]); if (!OFFERED.includes(o.v) || typeof o.m !== 'string' || typeof o.s !== 'string') return null;
    const target = customTarget(o.s, o.k === 'statement' ? 'statement' : 'word');
    target.anchors = { 3: [o.s] };
    return { friend: true, vocabulary: o.v, kind: target.kind, kind_hint: kindHint(target), writer: { model: 'human/friend', effort: '' }, clue: o.m, counts: { words: o.w || 0, struck: o.x || 0 }, target };
  } catch (e) { return null; }
}

/* The secrets this browser has been told: after a guess, in a recorded game, or as the secret of a game the visitor wrote
   or ran. "Guess a secret" passes over messages for them, and a saved answer says if the secret was already known. */
function told() { try { return new Set(JSON.parse(localStorage.getItem('ust-told') || '[]')); } catch (e) { return new Set(); } }
function tell(ids) { try { const t = told(); [].concat(ids).forEach((id) => id && t.add(id)); localStorage.setItem('ust-told', JSON.stringify([...t])); } catch (e) { /* private mode */ } }

/* a visitor's guesses stay in their browser; "Save my answers" hands them a file they can send to the project */
function answers() { try { return JSON.parse(localStorage.getItem('ust-answers') || '[]'); } catch (e) { return []; } }
function remember(a) { try { localStorage.setItem('ust-answers', JSON.stringify(answers().concat(a))); } catch (e) { /* private mode: nothing is kept */ } }
function saveAnswers() {
  const file = new Blob([JSON.stringify({ format: 'ust-human-answers-v1', saved: new Date().toISOString(), answers: answers() }, null, 1)], { type: 'application/json' });
  const a = document.createElement('a'); a.href = URL.createObjectURL(file); a.download = 'my-answers.json'; document.body.appendChild(a); a.click(); a.remove();
}

/* ---------- 2. write for a model ---------- */
function pickers(selected, multi) {
  return `<div class="pick" id="pick">${offered().map((id) => `<button type="button" data-id="${id}" aria-pressed="${selected.includes(id)}">${avatar(id, 5)}<span>${esc(modelName(id))}</span></button>`).join('')}</div>`;
}
function wirePick(get, set, multi) {
  $('#pick', panel).onclick = (ev) => {
    const b = ev.target.closest('button'); if (!b) return;
    const id = b.dataset.id; let now = get();
    if (!multi) now = [id]; else if (now.includes(id)) now = now.filter((x) => x !== id); else if (now.length < 3) now = now.concat(id);
    if (now.length) set(now);
    [...$('#pick', panel).children].forEach((x) => x.setAttribute('aria-pressed', String(now.includes(x.dataset.id))));
  };
}
async function writePanel(keep) {
  hideStage(); await loadEngine();
  if (!keep || !S.target) S.target = S.targets[Math.floor(Math.random() * S.targets.length)];
  const game = getGame(S.vocab);
  panel.innerHTML = `
    <p class="ask">Your secret</p>
    <div class="secret-row"><span class="secret">${esc(S.target.secret)}</span><button type="button" class="plain" data-act="new">Another</button><button type="button" class="plain" data-act="own">My own</button></div>
    <p class="ask">Say it using only these words.</p>
    <div class="chips" id="words">${gameWords(game).map((w) => `<button type="button" class="chip" data-w="${esc(w)}">${esc(w)}</button>`).join('')}</div>
    <textarea id="msg" aria-label="Your message" placeholder="Tap the words or type"></textarea>
    <div class="file" id="preview" hidden><div class="file-bar"><span class="env"></span>message.txt</div><div class="file-body"></div></div>
    <p class="ask">Who reads it?</p>
    ${pickers(S.readers, true)}
    <p class="error" id="err" hidden></p>
    <div class="row"><button class="primary" data-act="send">Send to the models</button><button type="button" class="plain" data-act="friend">Send to a friend</button></div>
    <div class="file" id="link" hidden><div class="file-bar">A link for your friend</div><div class="file-body"></div></div>`;
  const msg = $('#msg', panel), preview = $('#preview', panel);
  const refresh = () => {
    const c = cleanForGame(msg.value, game);
    preview.hidden = !(c.struck > 0);
    if (c.struck > 0) $('.file-body', preview).textContent = c.text;
  };
  msg.oninput = refresh;
  wirePick(() => S.readers, (v) => { S.readers = v; }, true);
  panel.onclick = (ev) => {
    const t = ev.target.closest('button'); if (!t) return;
    if (t.dataset.w) { const sp = msg.value && !/\s$/.test(msg.value) ? ' ' : ''; msg.value += sp + t.dataset.w; refresh(); msg.focus(); }
    if (t.dataset.act === 'new') writePanel(false);
    if (t.dataset.act === 'own') ownSecret(() => writePanel(true));
    if (t.dataset.act === 'send') send(msg.value);
    if (t.dataset.act === 'friend') {
      const c = cleanForGame(msg.value, game);
      if (!c.words || c.words === c.struck) return fail('Use at least one of the allowed words.');
      const box = $('#link', panel), url = friendLink(S.vocab, S.target, msg.value);
      box.hidden = false; $('.file-body', box).textContent = url;
      if (navigator.clipboard) navigator.clipboard.writeText(url).then(() => { $('.file-bar', box).textContent = 'A link for your friend (copied)'; }).catch(() => {});
    }
  };
}
function ownSecret(then) {
  const row = $('.secret-row', panel);
  row.innerHTML = `<input id="own" aria-label="Your secret" placeholder="A word, a name or a sentence"><button type="button" class="plain" id="own-ok">Use it</button>`;
  $('#own', row).focus();
  $('#own-ok', row).onclick = (ev) => { ev.stopPropagation(); const v = $('#own', row).value.trim(); if (!v) return; S.target = customTarget(v, /\s.*\s/.test(v) ? 'statement' : 'word'); then(); };
}
function fail(text) { const e = $('#err', panel); if (e) { e.textContent = text; e.hidden = false; } S.busy = false; }
function wait(ids, line) {
  panel.innerHTML = `<p class="ask">${esc(line)}</p><div class="waiting">${ids.map((id) => avatar(id, 7, 'think', modelName(id))).join('')}</div>`;
}
/* grade every guess: word for word by program, otherwise by the benchmark's judge when the key reaches it */
async function grade(target, guesses) {
  const j = judgePlayer();
  if (!target.anchors && j) { const a = await S.session.writeAnchors(j, target); if (a.status === 'ok') target.anchors = a.value; }
  return Promise.all(guesses.map(async (g) => {
    const [exact] = shortcut(target, g);
    if (exact != null) return { score: exact, method: 'exact' };
    if (!j || !target.anchors) return { score: null, method: null };
    const r = await S.session.judge(j, { target, guess: g });
    return r.status === 'ok' ? { score: r.value.score, method: 'evaluator' } : { score: null, method: null };
  }));
}
async function readAll(vocab, target, clue, ids) {
  const calls = await Promise.all(ids.map((id) => { const p = player(id); return p ? S.session.decode(p, { vocabulary: vocab, target, clue }) : Promise.resolve(null); }));
  const got = ids.map((id, i) => ({ id, rec: calls[i] })).filter((x) => x.rec && x.rec.status === 'ok');
  if (!got.length) throw new Error(problemOf(calls.find(Boolean)));
  const grades = await grade(target, got.map((x) => x.rec.value.guess));
  return got.map((x, i) => ({ id: 'm' + i, slot: 'm' + i, model: x.id, effort: 'low', guess: x.rec.value.guess, score: grades[i].score, method: grades[i].method, why: null, judge: null, reasoning: x.rec.value.reasoning || '' }));
}
async function send(text) {
  if (S.busy) return;
  const game = getGame(S.vocab), c = cleanForGame(text, game);
  if (!c.words || c.words === c.struck) return fail('Use at least one of the allowed words.');
  if (!(await needKey())) return;
  S.busy = true;
  const ids = S.readers.filter((id) => player(id)), target = S.target, vocab = S.vocab;
  if (!ids.length) return fail('This key reaches none of those models. Pick another reader.');
  wait(ids, 'They are reading your message.');
  try {
    const readings = await readAll(vocab, target, c.text, ids);
    const rec = record({ vocab, secret: target.secret, kindHint: kindHint(target), kind: target.kind, questionId: target.id, writer: 'human/you', text, clean: c.text, words: c.words, struck: c.struck, readings });
    panel.innerHTML = '';
    showFilm({ game: rec, models: HUMAN, from: 'readers', opts: { explain: 'off', diagram: false },
      copy: { short: true, quick: true, noquiz: true, nodiagram: true, title: GAME_TITLE[vocab], subtitle: 'You wrote. The models read.', request: 'Pass this on using only this restricted vocab.txt:',
        readers: 'Each model reads it alone.', cap: { send: 'You get a secret and a restricted vocabulary.', encode: 'You describe it using only those {words} words.', decode: 'The models, each alone, decode it.' } } });
    after.hidden = false;
    after.innerHTML = `<button class="primary" data-act="again">Try the same secret again</button><button data-act="new">A new secret</button>`;
    after.onclick = (ev) => { const a = ev.target.dataset.act; if (a === 'again') writePanel(true); if (a === 'new') writePanel(false); };
  } catch (e) { await writePanel(true); $('#msg', panel).value = text; fail('The models did not answer: ' + e.message); }
  S.busy = false;
}

/* ---------- 3. watch two models ---------- */
async function watchPanel() {
  hideStage(); await loadEngine();
  if (!S.target) S.target = S.targets[Math.floor(Math.random() * S.targets.length)];
  panel.innerHTML = `
    <p class="ask">Recorded games</p>
    <div class="games" id="games">${RECORDED.map(([page, title]) => `<button type="button" data-page="${page}" aria-pressed="false">${esc(title)}</button>`).join('')}</div>
    <p class="ask">Or run one now</p>
    <div class="secret-row"><span class="secret">${esc(S.target.secret)}</span><button type="button" class="plain" data-act="new">Another</button><button type="button" class="plain" data-act="own">My own</button></div>
    <p class="ask">Who writes?</p>
    ${pickers([S.writer], false)}
    <p class="error" id="err" hidden></p>
    <div class="row"><button class="primary" data-act="run">Run it</button></div>`;
  wirePick(() => [S.writer], (v) => { S.writer = v[0]; }, false);
  panel.onclick = (ev) => {
    const t = ev.target.closest('button'); if (!t) return;
    if (t.dataset.page) { [...$('#games', panel).children].forEach((b) => b.setAttribute('aria-pressed', String(b === t))); showRecorded(t.dataset.page); stageBox.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
    if (t.dataset.act === 'new') { S.target = null; watchPanel(); }
    if (t.dataset.act === 'own') ownSecret(() => watchPanel());
    if (t.dataset.act === 'run') run();
  };
}
async function run() {
  if (S.busy) return;
  if (!(await needKey())) return;
  const writer = player(S.writer), target = S.target, vocab = S.vocab;
  if (!writer) return fail('This key does not reach that model. Pick another writer.');
  S.busy = true;
  const ids = offered().filter((id) => id !== S.writer).slice(0, 2).concat(offered().length < 2 ? [S.writer] : []).filter((id, i, a) => a.indexOf(id) === i);
  wait([S.writer], modelName(S.writer) + ' is writing.');
  try {
    const e = await S.session.encode(writer, { vocabulary: vocab, target, budgetWords: 25 });
    if (e.status !== 'ok') throw new Error(problemOf(e));
    const c = e.value.clean;
    wait(ids, 'The other models are reading.');
    const readings = await readAll(vocab, target, c.text, ids);
    const rec = record({ vocab, secret: target.secret, kindHint: kindHint(target), kind: target.kind, questionId: target.id, writer: S.writer, text: e.value.explanation, clean: c.text, words: c.words, struck: c.struck, readings });
    panel.innerHTML = '';
    showFilm({ game: rec, models: HUMAN, opts: { explain: 'off', diagram: false },
      copy: { short: true, quick: true, noquiz: true, nodiagram: true, title: GAME_TITLE[vocab], subtitle: 'Played just now.',
        request: modelName(S.writer).split(' ')[0] + ', pass this on in about 25 words of this restricted vocab.txt:', readers: 'The message goes to other models, each alone.' } });
    after.hidden = false;
    after.innerHTML = `<button class="primary" data-act="again">Run another</button>`;
    after.onclick = () => { S.target = null; watchPanel(); };
  } catch (err) { await watchPanel(); fail('It did not work: ' + err.message); }
  S.busy = false;
}

/* ---------- the page ---------- */
function setMode(mode) {
  S.mode = mode;
  document.querySelectorAll('[role=tab]').forEach((b) => b.setAttribute('aria-selected', String(b.dataset.mode === mode)));
  ({ guess: guessPanel, write: () => writePanel(false), watch: watchPanel })[mode]().catch((e) => { panel.innerHTML = `<p class="error">${esc(e.message)}</p>`; });
}
function start() {
  $('#cast').innerHTML = avatar('human/you', 7) + CAST.map((id) => avatar(id, 7)).join('');
  const vocab = $('#vocab');
  vocab.innerHTML = OFFERED.map((id) => `<button type="button" aria-pressed="${id === S.vocab}" data-v="${id}">${VOCAB[id]}</button>`).join('');
  vocab.onclick = (ev) => { const b = ev.target.closest('button'); if (!b) return; S.vocab = b.dataset.v; [...vocab.children].forEach((x) => x.setAttribute('aria-pressed', String(x === b))); setMode(S.mode); };
  document.querySelector('[role=tablist]').onclick = (ev) => { const b = ev.target.closest('[role=tab]'); if (b) setMode(b.dataset.mode); };
  const sent = fromLink();
  if (sent) { S.vocab = sent.vocabulary; [...vocab.children].forEach((x) => x.setAttribute('aria-pressed', String(x.dataset.v === S.vocab))); guessPanel(sent); } else setMode('guess');
  keyNote();
  drawCharts($('#charts')).catch(() => { $('#found').hidden = true; });
}
start();
