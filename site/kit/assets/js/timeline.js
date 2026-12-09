/* UST launch kit: a clock for scenes.
 *
 * A scene is a .ust-stage (1920 by 1080) plus a list of what is true from which second on. Everything on the stage
 * is a function of one number, the time t, so a scene can be played, scrubbed, opened at a moment (?t=12.5) and
 * rendered to video frame by frame with the same result every time (tools/render_video.mjs).
 *
 *   var tl = UST.timeline(stage);
 *   tl.cue(el, 2.0, { on: true });                  from 2.0 s the element has the attribute `on` (CSS brings it in)
 *   tl.cue(avatar, 3.0, { pose: 'read' });          from 3.0 s the character reads
 *   var end = tl.say('plato.ask', { at: 4, text: el, who: avatar });   a line of data/narration.js: the words of `el`
 *                                                   (spans .w) light up as they are said, the character talks, and
 *                                                   the recorded audio, if there is any, plays. Returns the end time.
 *   tl.sfx('knock', 12.4);                          a sound effect at that second (the judge's gavel)
 *   tl.busy(20.1, 23.4);                            the keys of a soft keyboard, in bursts, while a model reads or thinks
 *                                                   (never while anyone speaks: the owner, "the typing sound should happen
 *                                                   only when an AI is reading on thinking, never when they are speaking")
 *   tl.track(function (t) { ... });                 anything else that depends on the time
 *   tl.ready({ duration: end + 1 });                draws the controls and starts
 *
 * How CSS follows the clock: the stage carries --t (seconds) and --t-run: paused; an element whose attribute X was
 * set at second T carries --X-t0: T. An animation then uses
 *     animation-delay: calc((var(--t) - var(--X-t0)) * -1s);
 * and shows exactly the frame of that moment (assets/css/stage.css, assets/css/avatar.css).
 */
(function (root) {
  'use strict';
  var UST = (root.UST = root.UST || {});
  var LONG_AGO = -1e5;

  UST.timeline = function (stage, opts) {
    opts = opts || {};
    var N = UST.narrator, cues = [], tracks = [], sounds = [], effects = [], subs = [], duration = 0, t = 0, playing = false, last = 0, raf = 0, ui = null, sub = null;
    var SPEEDS = [1, 1.1, 1.15, 1.25, 1.5, 1.75, 2], speechOnly = true, motionTime = 0;
    var savedRates = (root.UST_EDIT && root.UST_EDIT.rates) || {};
    var rate = opts.embed && !Object.keys(savedRates).some(function (key) { return savedRates[key] !== 1; }) ? 1.15 : 1;
    var preferenceKey = opts.embed ? 'ust-site-preview-speed' : 'ust-scene-preview-speed';
    try {
      var saved = root.localStorage.getItem(preferenceKey), kept = saved ? saved.split(':') : ['scene', root.localStorage.getItem('ust-speed')];
      if (SPEEDS.indexOf(Number(kept[1])) >= 0) { rate = Number(kept[1]); speechOnly = kept[0] === 'speech'; }
    } catch (e) {}
    var q = new URLSearchParams(root.location ? root.location.search : '');
    stage.classList.add('ust-stage');
    stage.style.setProperty('--t-run', 'paused');

    function entry(el, attr) {
      var e = cues.filter(function (c) { return c.el === el && c.attr === attr; })[0];
      if (!e) { e = { el: el, attr: attr, first: el.getAttribute(attr), list: [] }; cues.push(e); }
      return e;
    }
    /* from second `at`, each attribute has this value: true sets an empty attribute, false or null removes it */
    function cue(el, at, attrs) {
      if (!el) throw new Error('UST.timeline: cue on a missing element');
      Object.keys(attrs).forEach(function (attr) {
        var e = entry(el, attr); e.list.push({ at: at, value: attrs[attr] }); e.list.sort(function (a, b) { return a.at - b.at; });
      });
      duration = Math.max(duration, at);
      return at;
    }
    function track(fn) { tracks.push(fn); }
    /* a sound effect at second `at`: a name from narrator.js (knock). o.gain: how loud, 1 by default */
    function sfx(name, at, o) { effects.push({ name: name, at: at, gain: o && o.gain != null ? o.gain : 1, src: o && o.src || null }); duration = Math.max(duration, at); return at; }     /* o.src: any sound file of the kit instead of a named effect (a music excerpt in the thread videos) */

    /* Where a reading stands `local` seconds into the word times [{ s, e }]: k is the word that is being said (or
       the last one said, -1 before the first), p how far through it the voice is, 0 to 1. */
    function place(times, local) {
      var k = -1;
      for (var i = 0; i < times.length; i++) { if (times[i].s <= local) k = i; else break; }
      return { k: k, p: k < 0 ? 0 : Math.max(0, Math.min(1, (local - times[k].s) / Math.max(0.08, times[k].e - times[k].s))) };
    }
    /* The words before word k are said (black); word k is p of the way through, and CSS sweeps it from gray to black
       from its left edge (--p, assets/css/chat.css), so a reading runs along the line instead of jumping from word to word. */
    function paint(words, k, p) {
      for (var i = 0; i < words.length; i++) {
        var cl = words[i].classList, said = i < k || (i === k && p >= 1), now = i === k && p < 1;
        if (cl.contains('said') !== said) cl.toggle('said', said);
        if (cl.contains('now') !== now) cl.toggle('now', now);
      }
      if (k >= 0 && k < words.length) words[k].style.setProperty('--p', p.toFixed(3));
    }
    /* A typed text. Its letters (.ch, made by UST.chat.letters before the stage is laid out) appear one after the
       other while their word is said, each fading in over a few frames. A caret runs ahead of them: it slides behind
       each new letter, stands still while letters come, and blinks when nothing is typed (before the first letter,
       in a pause of the voice, and for a moment after the last letter; then it goes). Returns the function that
       draws second `local` of it, or null when there are no letters. */
    function typing(el, words, times) {
      var FADE = 0.09, SLIDE = 0.085, LEAD = 0.45, LINGER = 2.1, BLINK = 1.06, chars = [], when = [];
      words.forEach(function (w, i) {
        var cs = w.querySelectorAll('.ch'), span = Math.max(0.01, times[i].e - times[i].s);
        for (var k = 0; k < cs.length; k++) { chars.push(cs[k]); when.push(times[i].s + span * k / cs.length); }
      });
      if (!chars.length) return null;
      var caret = document.createElement('i'); caret.className = 'caret'; el.appendChild(caret);
      var box = null, shown = null, last = when[when.length - 1];
      var blink = function (since) { return since < 0.5 ? 1 : Math.max(0, Math.min(1, 0.5 + 4 * Math.cos(2 * Math.PI * (since - 0.5) / BLINK))); };
      var draw = function (local) {
        if (!box) box = chars.map(function (c) { return { x: c.offsetLeft, y: c.offsetTop, w: c.offsetWidth, h: c.offsetHeight }; });
        var m = 0; while (m < when.length && when[m] <= local) m++;
        var j = m - 1, x, y, h, alpha;
        if (j < 0) { x = box[0].x; y = box[0].y; h = box[0].h; alpha = local < -LEAD ? 0 : Math.min(1, (local + LEAD) / 0.12); }
        else {
          var to = box[j], from = j > 0 ? box[j - 1] : { x: to.x, y: to.y, w: 0 }, f = Math.min(1, (local - when[j]) / SLIDE);
          x = from.y === to.y ? from.x + from.w + (to.x + to.w - from.x - from.w) * f * (2 - f) : to.x + to.w; y = to.y; h = to.h;
          var since = local - when[j];
          alpha = j < chars.length - 1 ? blink(since) : since < LINGER ? blink(since) : Math.max(0, 1 - (since - LINGER) / 0.25);
        }
        var state = m + '|' + x.toFixed(1) + '|' + y + '|' + alpha.toFixed(2) + '|' + (j >= 0 && local - when[j] < FADE ? (local - when[j]).toFixed(3) : '');
        if (state === shown) return; shown = state;
        for (var c = 0; c < chars.length; c++) {
          var age = local - when[c], o = c >= m ? '' : age < FADE ? (age / FADE).toFixed(2) : '1';
          if (chars[c]._o !== o) { chars[c]._o = o; chars[c].style.opacity = o; }
        }
        caret.style.transform = 'translate(' + x.toFixed(1) + 'px,' + (y + h * 0.08).toFixed(1) + 'px)';
        caret.style.height = (h * 0.84).toFixed(1) + 'px';
        caret.style.opacity = alpha.toFixed(2);
      };
      return draw;
    }
    /* The keys of a soft keyboard, the sound of a messaging app while the other side types (the owner, 25 November 2026:
       "add some simple sounds for a model sending mail and reading, like some sort of "messaging app typing sound"", then
       "the typing sound should happen only when an AI is reading on thinking, never when they are speaking"): from `at`
       to `until`, bursts of three to seven keys, 75 to 145 ms apart, with a short stop between bursts; three keys in
       turn, a little apart in pitch and loudness, so that it does not tick like a clock. The same moments every time
       for the same `at`. Returns `until`. */
    var KEYS = ['type_a', 'type_c', 'type_b', 'type_a', 'type_b', 'type_c', 'type_b'], LOUD = [0.34, 0.27, 0.31, 0.24, 0.33, 0.28, 0.3];
    function busy(at, until) {
      var seed = Math.round(at * 1000) >>> 0, rnd = function () { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };
      var now = at, k = 0;
      while (now < until - 0.06) {
        for (var n = 3 + Math.floor(rnd() * 5), i = 0; i < n && now < until - 0.06; i++, k++) { sfx(KEYS[k % KEYS.length], now, { gain: LOUD[k % LOUD.length] }); now += 0.075 + rnd() * 0.07; }
        now += 0.18 + rnd() * 0.3;
      }
      return until;
    }
    /* the words of `el` (its .w spans, in order) light up as line `id` is said; a .typed text is typed instead */
    function karaoke(el, id, at, mode) {
      var words = Array.prototype.slice.call(el.querySelectorAll('.w')), times = N.align(id, words.length, mode), shown = null;
      el.classList.add('karaoke');
      var type = el.classList.contains('typed') ? typing(el, words, times) : null;
      track(function (now) {
        var local = now - at, w = place(times, local), state = w.k + '|' + w.p.toFixed(2);
        if (state !== shown) { shown = state; paint(words, w.k, w.p); }
        if (type) type(local);
      });
      return { words: words, times: times, at: at };
    }
    /* a text typed without a voice, as a model writes it: its letters come one after the other from `at`, over `secs`,
       each word given time for its letters, with the caret of `typing`. Returns when the last letter is typed. */
    function type(el, at, secs) {
      var words = Array.prototype.slice.call(el.querySelectorAll('.w')), size = function (w) { return Math.max(1, w.querySelectorAll('.ch').length); };
      var all = words.reduce(function (n, w) { return n + size(w); }, 0), s = 0, times = words.map(function (w) { var d = secs * size(w) / all, tm = { s: s, e: s + d }; s += d; return tm; });
      var draw = typing(el, words, times);
      if (draw) track(function (now) { draw(now - at); });
      return at + secs;
    }
    /* say a line. o.at: when. o.text: the element whose words light up. o.mode: 'tokens' (plain English, default)
       or 'words' (caveman talk). o.who: the character that speaks; o.pose while speaking (default talk), o.after. */
    function say(id, o) {
      o = o || {};
      var tm = N.timing(id), at = o.at == null ? duration : o.at, end = at + tm.duration, l = N.line(id);
      sounds.push({ id: id, at: at });
      if (o.who) { cue(o.who, at, { pose: o.pose || 'talk' }); cue(o.who, end, { pose: o.after || 'idle' }); }
      var k = o.text ? karaoke(o.text, id, at, o.mode || 'tokens') : null;
      if (!o.text && o.subtitle !== false) subs.push({ id: id, at: at, end: end, text: l.text });
      duration = Math.max(duration, end);
      return o.detail ? { end: end, at: at, karaoke: k } : end;
    }

    /* A line under the picture is shown in pieces of at most two lines, since its box holds two (the owner, of a third
       line cut off at the bottom of the picture: "note that the 3rd line is not visible"): whole sentences while they
       fit in about 150 letters, else a long sentence up to a comma, else word by word; each piece stands while its
       words are said. Returns, for each word, the number of its piece. */
    function pieces(words) {
      var LIMIT = 150, of = [], n = 0, len = 0, sentence = [];
      var size = function (i) { return words[i].textContent.length + 1; }, sum = function (a, i) { return a + size(i); };
      /* a sentence too long for one piece: in parts of about equal length, each broken after a comma or before a
         joining word ("and", "which") where one is near the middle, else at the word nearest to it */
      var split = function (ids) {
        var out = [], rest = ids.slice();
        while (rest.reduce(sum, 0) > LIMIT) {
          var total = rest.reduce(sum, 0), target = total / Math.ceil(total / LIMIT), cum = 0, best = -1, bestScore = 1e9;
          for (var j = 0; j < rest.length - 1; j++) {
            cum += size(rest[j]);
            if (cum > LIMIT) break;
            var nice = /,["\u201d\u2019)]*$/.test(words[rest[j]].textContent) || /^(and|but|which|who|so|or|because|while|then)$/i.test(words[rest[j + 1]].textContent);
            var score = Math.abs(cum - target) - (nice ? 40 : 0);
            if (cum >= target * 0.5 && score < bestScore) { bestScore = score; best = j; }
          }
          if (best < 0) best = Math.max(0, j - 1);
          out.push(rest.slice(0, best + 1)); rest = rest.slice(best + 1);
        }
        out.push(rest);
        return out;
      };
      var put = function (ids) {
        var whole = ids.reduce(sum, 0);
        if (whole <= LIMIT) {                                      /* whole sentences together while they fit */
          if (len && len + whole > LIMIT) { n++; len = 0; }
          ids.forEach(function (i) { of[i] = n; }); len += whole; return;
        }
        if (len) { n++; len = 0; }
        split(ids).forEach(function (part) { part.forEach(function (i) { of[i] = n; }); n++; });
      };
      words.forEach(function (w, i) { sentence.push(i); if (/[.!?:;]["\u201d\u2019)]*$/.test(w.textContent)) { put(sentence); sentence = []; } });
      if (sentence.length) put(sentence);
      return of;
    }
    function apply(time, motion) {
      t = Number.isFinite(time) ? Math.max(0, Math.min(duration, time)) : 0;
      var resetMotion = motion == null && motionTime !== t;
      motionTime = motion == null ? t : motion;
      stage.style.setProperty('--t', t.toFixed(4));
      stage.style.setProperty('--motion-t', motionTime.toFixed(4));
      cues.forEach(function (e) {
        var cur = null, prev = null;                           /* cur: the first cue of the run of equal values that holds now */
        for (var i = 0; i < e.list.length; i++) {
          if (e.list[i].at > t) break;
          if (!cur || e.list[i].value !== cur.value) { prev = cur; cur = e.list[i]; }
        }
        if (e.applied === cur && !(resetMotion && e.attr === 'pose')) return;
        e.applied = cur;
        var value = cur ? cur.value : e.first, name = e.attr.replace(/^data-/, '');
        if (value === false || value == null) { if (e.el.hasAttribute(e.attr)) e.el.removeAttribute(e.attr); }
        else { var v = value === true ? '' : String(value); if (e.el.getAttribute(e.attr) !== v) e.el.setAttribute(e.attr, v); }
        e.el.style.setProperty('--' + name + '-t0', cur ? cur.at : LONG_AGO);
        if (e.attr === 'pose') {
          e.el.dataset.prev = (prev ? prev.value : e.first) || 'idle';
          e.el.style.setProperty('--motion-pose-t0', cur ? cur.at + (motionTime - t) : LONG_AGO);
        }
      });
      /* the narrator's line under the picture */
      if (sub) {
        var now = subs.filter(function (s) { return s.at - 0.05 <= t && t < s.end + 0.6; }).pop();
        if ((now ? now.id : '') !== sub.dataset.id) {
          sub.dataset.id = now ? now.id : '';
          sub.innerHTML = now ? UST.chat.spans(now.text) : '';
          sub._times = now ? N.align(now.id, sub.querySelectorAll('.w').length, 'tokens') : [];
          sub._words = Array.prototype.slice.call(sub.querySelectorAll('.w'));
          sub._pieceOf = pieces(sub._words); sub._piece = -1;
          sub.toggleAttribute('on', !!now);
        }
        if (now) {
          var at = place(sub._times, t - now.at), piece = sub._pieceOf[Math.max(0, at.k)] || 0;
          if (piece !== sub._piece) { sub._piece = piece; sub._words.forEach(function (w, i) { w.hidden = sub._pieceOf[i] !== piece; }); }
          paint(sub._words, at.k, at.p);
        }
      }
      tracks.forEach(function (fn) { fn(t); });
      if (ui) ui.update();
    }

    function tick(stamp) {
      if (!playing) return;
      var dt = Math.max(0, Math.min((stamp - last) / 1000, 1)), before = t; last = stamp;
      var next = N.sync(t, sounds, true, rate, t + dt * (speechOnly ? 1 : rate), dt * rate);
      if (next !== t) apply(next, motionTime + (speechOnly ? Math.min(dt, next - t) : next - t)); else if (ui) ui.update();
      if (N.needsGesture()) { pause(); return; }
      N.effects(before, t, effects, rate);
      if (t >= duration) { pause(); return; }
      raf = root.requestAnimationFrame(tick);
    }
    function play() {
      if (playing) return;
      if (t >= duration) apply(0);
      playing = true; N.allowPlay(); N.sync(t, sounds, true, rate);
      last = root.performance.now(); raf = root.requestAnimationFrame(tick);
      if (ui) ui.update();
    }
    function pause() { playing = false; root.cancelAnimationFrame(raf); N.stop(); if (ui) ui.update(); }
    function seek(time) { N.stop(); apply(time); if (playing) N.sync(t, sounds, true, rate); }
    function speed(v, mode) {
      rate = SPEEDS.indexOf(v) >= 0 ? v : SPEEDS[(SPEEDS.indexOf(rate) + 1) % SPEEDS.length];
      speechOnly = mode === 'speech';
      try { root.localStorage.setItem(preferenceKey, (speechOnly ? 'speech:' : 'scene:') + rate); } catch (e) {}
      if (playing) N.sync(t, sounds, true, rate);
      if (ui) ui.update();
      return rate;
    }

    /* scale the stage to the room it has, keeping its shape: the whole window on a scene's own page, the width of
       its container when it is part of another page (opts.embed) */
    function fitStage() {
      var W = stage.offsetWidth, H = stage.offsetHeight, frame = stage.parentElement, bare = q.has('bare') && !opts.embed;
      var k = bare ? 1 : opts.embed ? Math.min(1, frame.parentElement.clientWidth / W) : Math.min(root.innerWidth / W, (root.innerHeight - 64) / H);
      stage.style.transform = 'scale(' + k + ')';
      frame.style.width = W * k + 'px'; frame.style.height = H * k + 'px';
    }
    function onKey(ev) {
      if (ev.target && /INPUT|TEXTAREA|BUTTON|SELECT/.test(ev.target.tagName)) return;
      if (ev.code === 'Space') { ev.preventDefault(); playing ? pause() : play(); }
      if (ev.code === 'ArrowRight') seek(t + 2); if (ev.code === 'ArrowLeft') seek(t - 2);
    }

    function controls() {
      var bar = document.createElement('div'); bar.className = 'ust-controls';
      var options = ['speech','scene'].map(function (mode) {
        var suffix = mode === 'speech' ? ' voices' : ' scene';
        return '<optgroup label="'+(mode === 'speech' ? 'Speech only' : 'Whole scene')+'">'+SPEEDS.slice(1).map(function (v) {
          return '<option value="'+mode+':'+v+'">'+v+'×'+suffix+'</option>';
        }).join('')+'</optgroup>';
      }).join('');
      bar.innerHTML = '<button type="button" class="tl-play" aria-label="Play">▶</button><input class="tl-seek" type="range" min="0" max="'+duration+'" step="any" value="0" aria-label="Playback position">' +
        '<span class="tl-time"></span><select class="tl-speed" aria-label="Preview speed"><option value="scene:1">1× as saved</option>'+options+'</select><button type="button" class="tl-mute" aria-label="Mute">🔊</button>' +
        '<span class="tl-voice"></span>';
      stage.parentElement.insertAdjacentElement('afterend', bar);
      var b = bar.querySelector('.tl-play'), r = bar.querySelector('.tl-seek'), tm = bar.querySelector('.tl-time'), m = bar.querySelector('.tl-mute'), v = bar.querySelector('.tl-voice');
      function clock(s) { return Math.floor(s / 60) + ':' + String(Math.floor(s % 60)).padStart(2, '0'); }
      var sp = bar.querySelector('.tl-speed');
      var dragging = false, resume = false;
      b.onclick = function () { playing ? pause() : play(); };
      sp.onchange = function () { var parts=sp.value.split(':'); speed(Number(parts[1]),parts[0]); };
      m.onclick = function () { N.mute(); if (playing) N.sync(t,sounds,true,rate); ui.update(); };
      r.onpointerdown = function (ev) {
        if (dragging) return;
        dragging = true; resume = playing; if (playing) pause();
        r.setPointerCapture(ev.pointerId);
      };
      r.oninput = function () { seek(Number(r.value)); };
      r.onpointerup = r.onpointercancel = r.onlostpointercapture = function () {
        if (!dragging) return;
        dragging = false; if (resume) play(); else ui.update(); resume = false;
      };
      r.onkeydown = function (ev) {
        if (ev.key === 'ArrowLeft' || ev.key === 'ArrowRight') { ev.preventDefault(); seek(t + (ev.key === 'ArrowLeft' ? -2 : 2)); }
        if (ev.code === 'Space') { ev.preventDefault(); playing ? pause() : play(); }
      };
      if (!opts.embed) root.addEventListener('keydown', onKey);       /* a page that embeds a scene keeps its own keys */
      return { bar: bar, update: function () {
        var words=N.label(sounds), icon=playing?'❚❚':'▶', name=playing?'Pause':'Play', muted=N.isMuted();
        if (v.textContent !== words) v.textContent = words;
        if (b.textContent !== icon) b.textContent = icon;
        if (b.getAttribute('aria-label') !== name) b.setAttribute('aria-label',name);
        var volumeIcon=muted?'🔇':'🔊', action=muted?'Unmute':'Mute';
        if (m.textContent !== volumeIcon) m.textContent=volumeIcon;
        if (m.getAttribute('aria-label') !== action) m.setAttribute('aria-label',action);
        var choice=(rate === 1 || !speechOnly ? 'scene:' : 'speech:')+rate;
        if (sp.value !== choice) sp.value=choice;
        if (!dragging && Math.abs(Number(r.value)-t)>.001) r.value=String(t);
        var elapsed=clock(t)+' / '+clock(duration);
        if (tm.textContent !== elapsed) { tm.textContent=elapsed; r.setAttribute('aria-valuetext',elapsed); }
      } };
    }

    function ready(o) {
      o = o || {};
      if (o.duration) duration = o.duration;
      sub = stage.querySelector('.ust-sub');
      if (!q.has('bare') || opts.embed) ui = controls(); else document.documentElement.classList.add('ust-bare');
      fitStage(); root.addEventListener('resize', fitStage); root.addEventListener('pagehide', pause);
      apply(q.has('t') && !opts.embed ? parseFloat(q.get('t')) : 0);
      /* for tools/render_video.mjs and for checks: the scene as numbers */
      root.__ust = {
        duration: duration, fps: opts.fps || 30,
        seek: function (time) { seek(time); return new Promise(function (res) { root.requestAnimationFrame(function () { root.requestAnimationFrame(function () { res(t); }); }); }); },
        sounds: sounds.map(function (s) { var tm = N.timing(s.id); return { id: s.id, at: s.at, duration: tm.duration, src: tm.src, real: tm.real, gain: tm.gain == null ? 1 : tm.gain }; }),
        effects: effects.map(function (e) { return { name: e.name, at: e.at, gain: e.gain, src: e.src || N.effectSrc(e.name) }; }),
        state: function () { return { t: t, playing: playing, duration: duration }; }
      };
      N.prepare(effects);
      document.documentElement.dataset.ready = '1';
      if (q.has('autoplay') && !opts.embed) play();
      return api;
    }
    /* stop and take the controls away, before another scene is put on the same stage */
    function destroy() {
      pause();
      root.removeEventListener('resize', fitStage); root.removeEventListener('keydown', onKey); root.removeEventListener('pagehide',pause);
      if (ui && ui.bar) ui.bar.remove();
      cues = []; tracks = []; sounds = []; effects = []; subs = []; ui = null;
    }

    var api = { cue: cue, track: track, sfx: sfx, busy: busy, say: say, type: type, karaoke: karaoke, place: place, paint: paint, play: play, pause: pause, seek: seek, speed: speed, ready: ready, destroy: destroy, fit: fitStage,
      get duration() { return duration; }, get time() { return t; } };
    return api;
  };
})(window);
