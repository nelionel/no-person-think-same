/* UST launch kit: who says what, and when each word falls.
 *
 * The words live in data/narration.js (window.UST_NARRATION: voices and lines).
 * The sound is made once, ahead of time, by `node tools/narrate.mjs make` (ElevenLabs, with word timings), which
 * writes assets/audio/<id>.mp3 and assets/audio/manifest.js (window.UST_AUDIO). No key ever reaches a page.
 *
 *   UST.narrator.line(id)       { id, speaker, text, say }
 *   UST.narrator.timing(id)     { duration, words: [{ w, s, e }], src, real }
 *                               real = recorded audio exists for exactly these words; otherwise the timing is an
 *                               estimate (15 characters a second, a pause after punctuation), so that a scene can be
 *                               built, watched and rendered before any audio exists.
 *                               paced = the sound is a paced file (assets/audio/paced.js, window.UST_PACED, made by
 *                               tools/pace_audio.mjs from the recordings): it is taken before the recording itself.
 *   UST.narrator.align(id, n, mode)   start and end of each of n shown words ('tokens': split at spaces;
 *                               'words': runs of letters, as caveman talk is shown)
 *   UST.narrator.sync(t, cues, playing, rate)   keep the audio of [{ id, at }] in step with a clock that runs `rate`
 *                               times as fast (recorded voices keep their pitch); the timeline calls it
 *   UST.narrator.effects(from, to, list, rate)   play the sound effects [{ name, at, gain }] whose moment lies in
 *                               (from, to]: knock, send, open, type_a/b/c (assets/audio/sfx, made by tools/make_sfx.mjs)
 *   UST.narrator.status()       counts for a page to show: how many lines have recorded audio
 *
 * A stand-in until the recordings exist: where a line has no recorded audio, the browser's own speech voice
 * (speechSynthesis) says it, so a scene can be heard today. It is a preview only: the voices are the computer's,
 * the timing is the estimate, and the clock waits at the end of a line until the voice has finished it.
 * Nothing of this is used for rendering video.
 */
(function (root) {
  'use strict';
  var UST = (root.UST = root.UST || {});
  var CPS = 15, cache = {}, muted = false, base = '';
  var voiceAudio = null, sourceId = '', active = null, blocked = false;
  var standIn = { speaking: null, last: null, failed: false };
  /* the sound effects, all made by tools/make_sfx.mjs: the gavel, and the sounds of a messaging app (a mail sent, a mail
     opened to be read, the keys of a soft keyboard while text is typed) */
  var SFX = { knock: 'assets/audio/sfx/knock.wav', send: 'assets/audio/sfx/send.wav', open: 'assets/audio/sfx/open.wav',
    type_a: 'assets/audio/sfx/type_a.wav', type_b: 'assets/audio/sfx/type_b.wav', type_c: 'assets/audio/sfx/type_c.wav' }, fx = {}, broken = {};
  var PITCH = { narrator: 1, user: 1.15, claude: 0.9, gpt: 1, gemini: 1.25, grok: 0.75, kimi: 1.35, judge: 0.6 };

  function script() { return root.UST_NARRATION || { voices: {}, lines: [] }; }
  function manifest() { return (root.UST_AUDIO && root.UST_AUDIO.lines) || {}; }
  function paced() { return (root.UST_PACED && root.UST_PACED.lines) || {}; }      /* assets/audio/paced.js, when tools/pace_audio.mjs has made any */
  function line(id) {
    var l = script().lines.filter(function (x) { return x.id === id; })[0];
    if (!l) throw new Error('UST.narrator: no line "' + id + '" in data/narration.js');
    return l;
  }
  function spoken(l) { return l.say || l.text; }
  function tokens(text) { return text.split(/\s+/).filter(Boolean); }
  function savedVoiceRate(speaker) {
    var rates = (root.UST_EDIT && root.UST_EDIT.rates) || {};
    return Number(rates[speaker]) || 1;
  }

  /* an estimate when there is no recording: time by length, a breath after punctuation */
  function estimate(text) {
    var t = 0.12, words = tokens(text).map(function (w) {
      var s = t, e = s + Math.max(0.16, w.length / CPS);
      t = e + (/[.!?…]["”’)]*$/.test(w) ? 0.38 : /[,;:—]["”’)]*$/.test(w) ? 0.2 : 0.05);
      return { w: w, s: s, e: e };
    });
    return { duration: t + 0.1, words: words };
  }
  function timing(id) {
    if (cache[id]) return cache[id];
    var l = line(id), text = spoken(l), rec = manifest()[id], pac = paced()[id], out;
    var same = rec && rec.words && rec.words.map(function (x) { return x.w; }).join(' ') === tokens(text).join(' ');
    /* a paced file for exactly these words comes first: the line at its speaker's speed, with its pauses, or cut out of a whole explanation (tools/pace_audio.mjs) */
    var pacedMatch = pac && pac.words && pac.words.map(function (x) { return x.w; }).join(' ') === tokens(text).join(' ');
    if (pacedMatch && (!same || previewCanPlay(pac.src))) out = { duration: pac.duration, words: pac.words, src: pac.src, real: true, mock: false, gain: pac.gain == null ? 1 : pac.gain, paced: true };
    else if (same) out = { duration: rec.duration, words: rec.words, src: rec.src, real: !rec.mock, mock: !!rec.mock, gain: rec.gain == null ? 1 : rec.gain };   /* gain: tools/level_audio.mjs */
    else {
      out = estimate(text); out.src = null; out.real = false; out.stale = !!rec;
      var speechRate = savedVoiceRate(l.speaker);
      out.duration /= speechRate;
      out.words.forEach(function (w) { w.s /= speechRate; w.e /= speechRate; });
    }
    if (pacedMatch && same && !out.paced && pac.from && pac.from.rate > 0 && pac.from.rate !== 1) {
      /* Browsers without AAC can play the original MP3 at its saved voice speed and use its own word positions. */
      out.sourceRate = pac.from.rate;
      out.duration /= out.sourceRate;
      out.words = rec.words.map(function (w) { return { w:w.w, s:w.s/out.sourceRate, e:w.e/out.sourceRate }; });
    }
    return (cache[id] = out);
  }
  var aacPreview;
  function previewCanPlay(src) {
    if (!/\.m4a$/i.test(src) || !root.document || !root.Audio) return true;
    if (aacPreview == null) {
      /* Offline video rendering mixes the original file separately from the browser that draws its frames. */
      aacPreview = new URLSearchParams(root.location.search).has('bare') || !!root.document.createElement('audio').canPlayType('audio/mp4; codecs="mp4a.40.2"');
    }
    return aacPreview;
  }

  /* When each SHOWN word is said. Plain English is shown token by token, so it matches the spoken tokens one to
     one. Caveman talk is shown word by word ([A-Za-z]+), so a token like "no-good," covers two shown words and
     shares its time between them. If the counts do not match, the words are spread evenly. */
  function align(id, n, mode) {
    var tm = timing(id), out = [];
    tm.words.forEach(function (tok) {
      var parts = mode === 'words' ? (tok.w.match(/[A-Za-z]+/g) || []).length : 1;
      for (var k = 0; k < parts; k++) out.push({ s: tok.s + (tok.e - tok.s) * k / parts, e: tok.s + (tok.e - tok.s) * (k + 1) / parts });
    });
    if (out.length !== n) { out = []; for (var i = 0; i < n; i++) out.push({ s: tm.duration * i / n, e: tm.duration * (i + 1) / n }); }
    return out;
  }

  /* ---- sound ---- */
  function player(id) {
    var tm = timing(id);
    if (!tm.src || tm.mock || broken[id] || !root.Audio) return null;
    if (!voiceAudio) {
      voiceAudio = new root.Audio();
      voiceAudio.preload = 'auto';
      voiceAudio.preservesPitch = true;
      voiceAudio.addEventListener('error', function () {
        if (voiceAudio.error && sourceId) broken[sourceId] = true;
      });
    }
    if (sourceId !== id) { sourceId = id; voiceAudio.src = base + tm.src; voiceAudio.load(); }
    return voiceAudio;
  }
  /* ---- the stand-in voice ---- */
  function canSpeak() { return !!(root.speechSynthesis && root.SpeechSynthesisUtterance) && !standIn.failed; }
  function speak(c, rate, local) {
    var l = line(c.id), tm = timing(c.id), start = tm.words.findIndex(function (word) { return word.e > local; });
    if (start < 0) return;
    var u = new root.SpeechSynthesisUtterance(tokens(spoken(l)).slice(start).join(' '));
    var voices = root.speechSynthesis.getVoices().filter(function (v) { return /^en/i.test(v.lang); });
    var order = Object.keys(PITCH), k = Math.max(0, order.indexOf(l.speaker));
    if (voices.length) u.voice = voices[k % voices.length];          /* a different voice for each speaker, where the computer has several */
    u.pitch = PITCH[l.speaker] || 1; u.rate = Math.min(3, 1.02 * rate * savedVoiceRate(l.speaker)); u.lang = 'en-US';
    var mine = { id: c.id, end: c.at + tm.duration, rate: rate, since: Date.now(), timeout: Math.max(8000, (tm.duration - local) * 2500 / rate) };
    u.onend = function () { if (standIn.speaking === mine) standIn.speaking = null; };
    u.onerror = function (ev) {
      if (standIn.speaking !== mine) return;
      standIn.speaking = null;
      if (ev && ev.error === 'not-allowed') blocked = true;
      else if (ev && ['synthesis-unavailable','synthesis-failed','audio-hardware'].indexOf(ev.error) !== -1) standIn.failed = true;
    };
    standIn.speaking = mine;
    try { root.speechSynthesis.cancel(); root.speechSynthesis.speak(u); } catch (e) { standIn.failed = true; standIn.speaking = null; }
  }
  function hush() { standIn.speaking = null; standIn.last = null; if (root.speechSynthesis) { try { root.speechSynthesis.cancel(); } catch (e) {} } }
  /* true while the clock should wait: the stand-in voice has not finished the line whose time is up */
  function hold(t) {
    var sp = standIn.speaking; if (!sp) return false;
    if (Date.now() - sp.since > sp.timeout || (Date.now() - sp.since > 1500 && !root.speechSynthesis.speaking)) { standIn.speaking = null; return false; }
    return t >= sp.end - 0.05;
  }

  function stopVoice() {
    if (active) { active = null; voiceAudio.pause(); }
  }
  /* During a recording the media clock drives the picture. Only entering a cue or explicitly
     seeking sets currentTime. Buffering and rate changes therefore cannot skip or repeat words. */
  function sync(t, cues, playing, rate, next, speechStep) {
    if (next == null) next = t;
    rate = rate || 1;
    if (!playing) { stop(); return next; }
    var c = cues.find(function (s) { return s.at <= next && t < s.at + timing(s.id).duration; });
    if (!c) {
      stopVoice();
      var upcoming = cues.find(function (s) { return s.at > next && s.at <= next + 2; });
      if (upcoming && !muted) player(upcoming.id);
      return next;
    }
    var tm = timing(c.id), end = c.at + tm.duration, local = Math.max(0, t - c.at);
    var elapsed = speechStep == null ? next - t : speechStep;
    if (t < c.at && next > t) elapsed *= (next - c.at) / (next - t);
    if (muted) return Math.min(end, Math.max(t, c.at) + elapsed);
    if (active && active.cue !== c) stopVoice();
    var audio = player(c.id);
    if (!audio) {
      stopVoice();
      if (standIn.last !== c && canSpeak()) { standIn.last = c; speak(c, rate, local); }
      if (hold(t)) return t;
      if (standIn.speaking) elapsed *= standIn.speaking.rate / rate;
      return Math.max(t, Math.min(standIn.speaking ? end - 0.001 : end, Math.max(t, c.at) + elapsed));
    }
    if (!active) {
      active = { cue: c, offset: local * (tm.sourceRate || 1), requested: false, pending: true, started: Date.now() };
      audio.volume = Math.max(0, Math.min(1, tm.gain == null ? 1 : tm.gain));
    }
    var mediaRate = rate * (tm.sourceRate || 1);
    if (audio.playbackRate !== mediaRate) audio.playbackRate = mediaRate;
    if (!active.requested) {
      var entry = active;
      /* A browser can discard currentTime set against the previous file's metadata.
         Wait for the new clip to be seekable before starting a mid-sentence preview. */
      if (entry.offset > .005 && (audio.readyState < 1 || !audio.seekable.length)) return Math.max(t, c.at);
      var target = Number.isFinite(audio.duration) ? Math.min(entry.offset, audio.duration) : entry.offset;
      if (target > .005 && audio.seekable.end(audio.seekable.length-1) + .005 < target) return Math.max(t,c.at);
      entry.requested = true;
      if (Math.abs(audio.currentTime - target) > .005) audio.currentTime = target;
      var go = audio.play();
      if (go && go.then) go.then(function () { entry.pending = false; }, function (err) {
        if (active !== entry) return;
        if (err && err.name === 'NotAllowedError') blocked = true;
        else broken[c.id] = true;
      });
      else entry.pending = false;
    }
    if (!active.pending && audio.ended) { stopVoice(); return end; }
    if (active.pending || audio.seeking || audio.readyState < 2) return Math.max(t, c.at);
    return Math.min(end, Math.max(t, c.at + audio.currentTime / (tm.sourceRate || 1)));
  }
  function stop() {
    stopVoice();
    if (standIn.last || standIn.speaking) hush();
    Object.keys(fx).forEach(function (key) { if (!fx[key].paused) fx[key].pause(); });
  }

  /* ---- sound effects ---- */
  function effectSrc(name) { return SFX[name] || null; }
  /* a few players for each effect, used in turn: a typed line has hundreds of key sounds, never more than a few at once */
  function effect(e, i) { var src = e.src || SFX[e.name], key = e.src ? e.src : e.name + '#' + (i % 6); if (!fx[key] && src) { fx[key] = new root.Audio(base + src); fx[key].preload = 'auto'; } return fx[key] || null; }     /* e.src: a sound file of its own (a music excerpt), one player for it */
  function prepare(list) { if (root.Audio) list.forEach(effect); }
  /* the effects whose moment the clock has just passed; a jump of the clock is not playing through */
  function effects(from, to, list, rate) {
    if (muted || !root.Audio || to <= from || to - from > 2.5) return;
    list.forEach(function (e, i) {
      if (!(e.at > from && e.at <= to)) return;
      var a = effect(e, i); if (!a) return;
      try { a.pause(); a.currentTime = 0; a.volume = Math.max(0, Math.min(1, 0.6 * (e.gain == null ? 1 : e.gain)));   /* under the voices, as in tools/render_video.mjs */ a.playbackRate = rate || 1; var go = a.play(); if (go && go.catch) go.catch(function () {}); } catch (err) {}
    });
  }
  /* one sentence for a page to show under a scene: what the viewer is hearing, or why there is nothing to hear */
  function label(cues) {
    if (blocked && !muted) return 'Press Play to enable audio.';
    if (muted) return 'Muted';
    if (active && (active.pending || voiceAudio.readyState < 2) && Date.now() - active.started > 250) return 'Buffering audio…';
    var st = status(cues);
    if (st.recorded === st.lines && st.lines) return 'Recorded voices.';
    if (st.recorded) return st.recorded + ' of ' + st.lines + ' lines recorded. ' + (canSpeak() ? 'Browser voice for the rest.' : 'Other lines have captions only.');
    if (standIn.failed) return 'Browser speech unavailable. Captions only.';
    return canSpeak() ? 'No recorded voices yet: you hear your browser\u2019s stand-in voice. The real voices come from ElevenLabs.' : 'No recorded voices yet: the scene is silent.';
  }

  function status(cues) {
    var lines = cues || script().lines.filter(function (l) { return !l.long && !l.variant; }), real = 0, mock = 0, stale = 0;
    lines.forEach(function (l) { var tm = timing(l.id); if (tm.real && !broken[l.id]) real++; else if (tm.mock) mock++; if (tm.stale) stale++; });
    return { lines: lines.length, recorded: real, mock: mock, stale: stale, estimated: lines.length - real - mock };
  }

  UST.narrator = {
    line: line, spoken: spoken, timing: timing, align: align, sync: sync, stop: stop, status: status, estimate: estimate, hold: hold, label: label,
    needsGesture: function () { return blocked && !muted; }, allowPlay: function () { blocked = false; },
    effects: effects, effectSrc: effectSrc, prepare: prepare,
    setBase: function (b) { base = b; },                       /* a page in a subfolder says where the kit's root is: '../' */
    mute: function (on) { muted = on == null ? !muted : !!on; if (muted) stop(); return muted; },
    isMuted: function () { return muted; },
    voice: function (speaker) { return script().voices[speaker] || null; }
  };
})(typeof window !== 'undefined' ? window : globalThis);
