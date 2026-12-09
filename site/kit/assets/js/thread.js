/* UST launch kit: the parts the six thread videos share (scenes/t_*.html, assets/js/t_*.js).
 *
 *   UST.thread.scene(stage, 't_image', opts, function (k) { return { html: ..., play: function (k) { ...; return endTime; } }; })
 *
 * One finding each, for the thread after the first video (the owner, 25 November 2026: "The others can be separate,
 * in the thread effectively"). Each video is built like the video of the rules (assets/js/rules.js): shots that come
 * and go on one clock, the narrator's lines (data/narration.js, ids <key>.<id>) under the picture, the models' own
 * words said in their voices, files as mails of their colours (secret purple, vocabulary brown, message and
 * explanation beige, guess green), glasses on whoever reads, keys only while a model reads, thinks or draws.
 * The records are data/thread.js (tools/extract_thread.py): nothing on screen is typed in by hand.
 *
 * The kit `k` a scene gets:
 *   k.T          data/thread.js (window.UST_THREAD)        k.copy   the scene's title card (data/narration.js)
 *   k.av(who, name, more)   a character                     k.name(id)  a model's label under its character
 *   k.mail(file, kind)      a mail (kind: secret, vocab, message, explanation, guess)
 *   k.file(name, kind, meta, body, cls)   an open file      k.head(num, caption)   a shot's header
 *   k.title(cast)           the title shot                  k.spans(text)  words as .w spans, for karaoke
 *  and, once the stage is laid out (in play):
 *   k.tl, k.on(el, at), k.off(el, at), k.say(id, o), k.fly(el, from, at, secs, lift), k.count(el, at, secs, to, fmt),
 *   k.draw(el, at, secs)  an SVG drawn in the order its maker wrote it, k.wait(s)  a pause, scaled by the editor's pace
 */
(function (root) {
  'use strict';
  var UST = (root.UST = root.UST || {}), C = UST.chat;

  function clamp(v, lo, hi, fallback) { v = Number(v); return isFinite(v) && v > 0 ? Math.max(lo, Math.min(hi, v)) : fallback; }
  /* the parts of an SVG that paint something, in the order they were written: a drawing is shown growing in this order */
  var PAINTS = 'path,circle,rect,ellipse,polygon,polyline,line,text,use,image';

  function scene(stage, key, opts, build) {
    opts = opts || {};
    var script = root.UST_NARRATION, N = UST.narrator, T = root.UST_THREAD, E = root.UST_EDIT || {};
    if (!T) throw new Error('scenes/' + key + '.html needs data/thread.js (python3 -I tools/extract_thread.py)');
    var gaps = clamp((E.pace || {}).gaps, 0.25, 4, 1), place = clamp((E.pace || {}).place, 0.25, 4, 1);
    var esc = C.esc, names = script.names || {};
    var k = {
      key: key, T: T, D: root.UST_DATA, script: script, N: N, C: C, esc: esc, copy: script.scenes[key] || { title: key, subtitle: '' },
      line: function (id) { return N.line(id.indexOf('.') > 0 && id.indexOf(key + '.') === 0 ? id : key + '.' + id).text; },
      name: function (id) { return names[id] || C.model(id).short; },
      av: function (who, name, more) { return '<ust-avatar who="' + who + '"' + (name ? ' name="' + esc(name).replace(/"/g, '&quot;') + '"' : '') + (more || '') + '></ust-avatar>'; },
      mail: function (file, kind, attrs) { return C.fileMail(file, kind || '', attrs); },
      spans: function (text) { return C.spans(text); },
      head: function (num, caption) { return '<header>' + (num ? '<span class="num">' + num + '</span>' : '') + '<div class="caption">' + esc(caption) + '</div></header>'; },
      file: function (name, kind, meta, body, cls) {
        return '<div class="box file plain tfile' + (cls ? ' ' + cls : '') + '" tl data-in="pop"><div class="file-bar">' + C.fileMail(name, kind || '') + '<b>' + esc(name) + '</b>' +
          (meta != null ? '<span class="len">' + meta + '</span>' : '') + '</div><div class="file-body">' + body + '</div></div>';
      },
      title: function (cast) {
        return '<div class="shot title" tl data-in="fade"><h1>' + esc(k.copy.title) + '</h1><p>' + esc(k.copy.subtitle) + '</p><div class="cast">' +
          (cast || []).map(function (a) { return '<ust-avatar who="' + a + '" tl data-in="pop"></ust-avatar>'; }).join('') + '</div></div>';
      },
      wait: function (s) { return s * gaps; },
      mv: function (s) { return s * place; }
    };
    var built = build(k);
    stage.classList.add('thread', key);
    stage.innerHTML = built.html + '<div class="ust-sub"></div>';
    if (built.prepare) built.prepare(k);

    return C.fit(stage).then(function () {
      var tl = UST.timeline(stage, { embed: !!opts.embed });
      var zoom = stage.getBoundingClientRect().width / stage.offsetWidth || 1;
      k.tl = tl; k.stage = stage;
      k.$ = function (sel, from) { return (from || stage).querySelector(sel); };
      k.$$ = function (sel, from) { return Array.prototype.slice.call((from || stage).querySelectorAll(sel)); };
      k.on = function (el, at) { if (el) tl.cue(el, at, { on: true }); return at; };
      k.off = function (el, at) { if (el) tl.cue(el, at, { off: true }); return at; };
      k.pose = function (el, at, pose) { if (el) tl.cue(el, at, { pose: pose }); return at; };
      k.say = function (id, o) { return tl.say(id.indexOf(key + '.') === 0 ? id : key + '.' + id, o || {}); };
      k.has = function (id) { id = id.indexOf(key + '.') === 0 ? id : key + '.' + id; return script.lines.some(function (l) { return l.id === id; }); };
      /* a mail (or anything) flies from where `from` is to where it stands, along an arc, turning a little; whoosh */
      k.fly = function (el, from, at, secs, lift, quiet) {
        var f = from.getBoundingClientRect(), m = el.getBoundingClientRect(), shown = null;
        var dx = (f.left + f.width / 2 - m.left - m.width / 2) / zoom, dy = (f.top + f.height / 2 - m.top - m.height / 2) / zoom;
        tl.track(function (now) {
          var p = Math.max(0, Math.min(1, (now - at) / secs)), e = p * p * (3 - 2 * p), state = e.toFixed(3);
          if (state === shown) return; shown = state;
          el.style.transform = p >= 1 ? '' : 'translate(' + (dx * (1 - e)).toFixed(1) + 'px,' + (dy * (1 - e) - (lift || 0) * 4 * e * (1 - e)).toFixed(1) + 'px) rotate(' + (-12 * Math.sin(Math.PI * e)).toFixed(1) + 'deg)';
        });
        if (!quiet) tl.sfx('send', at, { gain: 0.275 });
        return at + secs;
      };
      /* a number that runs up to `to` over `secs`, written by fmt (default: with thousands commas) */
      k.count = function (el, at, secs, to, fmt, from) {
        var shown = null; fmt = fmt || function (v) { return Math.round(v).toLocaleString('en-US'); }; from = from || 0;
        tl.track(function (now) { var p = Math.max(0, Math.min(1, (now - at) / secs)), e = 1 - Math.pow(1 - p, 3), s = fmt(from + (to - from) * e); if (s !== shown) { shown = s; el.textContent = s; } });
        return at + secs;
      };
      /* an SVG drawn as its maker wrote it: its painting parts appear one after the other, over `secs` from `at` */
      k.draw = function (el, at, secs) {
        var parts = Array.prototype.slice.call(el.querySelectorAll(PAINTS)).filter(function (p) { return !p.closest('defs,clipPath,mask,pattern,symbol,marker'); });
        parts.forEach(function (p) { p.style.visibility = 'hidden'; });
        var shown = 0;
        tl.track(function (now) {
          var p = Math.max(0, Math.min(1, (now - at) / secs)), n = Math.round(parts.length * p), i;
          if (n > shown) for (i = shown; i < n; i++) parts[i].style.visibility = '';
          else if (n < shown) for (i = n; i < shown; i++) parts[i].style.visibility = 'hidden';
          shown = n;
        });
        return at + secs;
      };
      var end = built.play(k);
      return tl.ready({ duration: end });
    });
  }

  UST.thread = { scene: scene };
})(window);
