/* UST launch kit: the thread video of erasure (scenes/t_erase.html).
 *
 * Is the meaning in the words, or in the shape of the message? One message: Fable 5.2's 50 words for the false
 * sentence "Marie Curie discovered penicillin.", read by Gemini 4 Carbon (high) intact and with 10% to 100% of its
 * words blanked, five fresh masks at each level (site/review/short-followup/noise-D3-w0050.json). On screen, each
 * level shows the mask of the read whose guess is said, the other reads as dots (filled: the sentence came back word
 * for word, the paper's faithful recovery). Then the 18 messages of the study that carry a statement.
 * SITE COPY: the kit's second shot pooled all 36 messages (half of them exact strings, which came back through codes),
 * and a third shot showed unscored drawings; the website shows the statements and no drawings.
 *
 *   shots: title / 1 one message, erased step by step / 2 the 18 statement messages
 */
(function (root) {
  'use strict';
  var UST = root.UST;
  var SHOWN = ['0', '10', '30', '50', '70', '100'];             /* the levels the video stops at (the narration says them) */
  var SAY = { '10': 'n3', '30': 'n4', '50': 'n5', '70': 'n6', '100': 'n7' };

  /* a text as pieces: words (and blanks) and what lies between them, so that a message and its masked copy line up */
  function pieces(text) { return text.split(/([A-Za-z]+|___)/).filter(function (p) { return p !== ''; }); }

  function build(k) {
    var E = k.T.erase, esc = k.esc, clean = pieces(E.clean), masks = {};
    /* the mask of each level: which words are blanks in the read that is said */
    SHOWN.forEach(function (lvl) {
      if (lvl === '0') { masks[lvl] = clean.map(function () { return false; }); return; }
      var draw = k.script.lines.filter(function (l) { return l.id === 't_erase.guess.' + lvl; })[0], read = E.levels[lvl].filter(function (x) { return x.draw === (draw ? draw.draw : 1); })[0];
      var got = pieces(read.input);
      if (got.length !== clean.length) throw new Error('t_erase: the mask of ' + lvl + '% does not line up with the message');
      masks[lvl] = got.map(function (p) { return p === '___'; });
    });
    var message = clean.map(function (p, i) {
      return /^[A-Za-z]+$/.test(p) ? '<span class="tok" data-i="' + i + '"><span class="word">' + esc(p) + '</span><span class="blank">___</span></span>' : esc(p);
    }).join('');
    var reads = function (lvl) { var r = E.faithful_by_level[lvl]; return r; };
    var levels = '<div class="meter" tl data-in="fade"><span class="lab">words erased</span>' + SHOWN.map(function (lvl) {
      return '<span class="stop" data-l="' + lvl + '"><b>' + lvl + '%</b></span>'; }).join('') + '</div>';
    var guessBox = SHOWN.map(function (lvl) {
      var r = reads(lvl), dots = '';
      for (var i = 0; i < r[1]; i++) dots += '<i class="' + (i < r[0] ? 'got' : '') + '"></i>';
      var line = k.script.lines.filter(function (l) { return l.id === 't_erase.guess.' + lvl; })[0];
      var ok = lvl === '0' ? E.intact[0].faithful : (E.levels[lvl].filter(function (x) { return x.draw === (line ? line.draw : 1); })[0] || {}).faithful;
      return '<div class="answer" data-l="' + lvl + '" tl data-in="pop"><div class="box guess-box"><span class="gmail">' + k.mail('guess.txt', 'guess') + '</span><div class="say">' + k.spans(line ? line.text : '') + '</div></div>' +
        '<div class="mark ' + (ok ? 'yes' : 'no') + '" tl data-in="pop">' + (ok ? '✓ the sentence came back' : '✗ not the sentence') + '</div>' +
        '<div class="tally" tl data-in="fade"><span class="dots">' + dots + '</span><span>' + r[0] + ' of ' + r[1] + ' reads ' + (r[1] === 2 ? 'intact' : 'at ' + lvl + '%') + '</span></div></div>';
    }).join('');
    /* the study: recovery by level, all 36 messages */
    var P = E.panel, xs = Object.keys(P).map(Number).sort(function (a, b) { return a - b; });
    var X = function (l) { return 120 + l * 9.6; }, Y = function (f) { return 470 - f * 420; };            /* 0..100% across 960 px; 0..100% up 420 px (SITE COPY: the kit's scale stopped at 60%) */
    var pts = xs.map(function (l) { return [X(l), Y(P[l][0] / P[l][1])]; });
    var chart = '<svg class="chart" viewBox="0 0 1180 560" aria-hidden="true">' +
      [0, 0.25, 0.5, 0.75, 1].map(function (f) { return '<line class="grid" x1="120" x2="1080" y1="' + Y(f) + '" y2="' + Y(f) + '"/><text class="ytick" x="104" y="' + (Y(f) + 9) + '">' + Math.round(f * 100) + '%</text>'; }).join('') +
      xs.map(function (l) { return '<text class="xtick" x="' + X(l) + '" y="512">' + l + '%</text>'; }).join('') +
      '<text class="xlab" x="600" y="556">words erased</text>' +
      '<polyline class="line" pathLength="1" points="' + pts.map(function (p) { return p[0] + ',' + p[1].toFixed(1); }).join(' ') + '"/>' +
      pts.map(function (p, i) { return '<circle class="pt" data-i="' + i + '" cx="' + p[0] + '" cy="' + p[1].toFixed(1) + '" r="9"/>'; }).join('') +
      '<text class="note first" x="' + (X(0) + 22) + '" y="' + (Y(P[0][0] / P[0][1]) - 22) + '">' + P[0][0] + ' of ' + P[0][1] + ' intact reads</text>' +
      '<text class="note last" x="' + (X(100) - 10) + '" y="' + (Y(0) - 26) + '">' + P[100][0] + ' of ' + P[100][1] + '</text></svg>';

    var html =
      k.title(['claude', 'gemini', 'gpt']) +
      '<div class="shot t-one" tl data-in="fade">' + k.head(1, 'One message, erased step by step.') +
        '<div class="sec" tl data-in="pop">' + k.mail('secret.txt', 'secret') + '<span class="fname">secret.txt</span><b>' + esc(E.secret) + '</b></div>' +
        '<div class="writer" tl data-in="pop">' + k.av('claude', k.name(E.writer)) + '</div>' +
        k.file('message.txt', 'message', 'from ' + esc(E.writer_name) + ', ' + E.words + ' words', '<div class="caveman msg" data-nofit>' + message + '</div>', 'msg') +
        levels +
        '<div class="reader" tl data-in="pop">' + k.av('gemini', k.name(E.reader)) + '</div>' +
        '<div class="answers">' + guessBox + '</div>' +
      '</div>' +
      '<div class="shot t-all" tl data-in="fade">' + k.head(2, 'All 18 statement messages.') + '<div class="plot" tl data-in="fade"><div class="ylab">got the secret back</div>' + chart + '</div></div>';
    return { html: html, play: play, masks: masks };
  }

  function play(k) {
    var E = k.T.erase, $ = k.$, $$ = k.$$, on = k.on, off = k.off, t, a;
    var sT = $('.shot.title'), s1 = $('.shot.t-one'), s2 = $('.shot.t-all');
    var masks = k.built.masks;

    on(sT, -2); $$('ust-avatar', sT).forEach(function (el, i) { on(el, -1.5 + i * 0.01); });
    t = 2.4; off(sT, t);

    /* 1: the message, and Carbon reading it intact, then erased step by step */
    a = t + k.wait(0.35); on(s1, a);
    var file = $('.tfile.msg', s1), msg = $('.msg', s1), toks = $$('.tok', s1), writer = $('.writer', s1), reader = $('.reader ust-avatar', s1), meter = $('.meter', s1);
    on($('.sec', s1), a + 0.25); on(writer, a + 0.3); on($('.reader', s1), a + 0.45);
    t = k.say('n1', { at: a + 0.5 });
    on(file, t + 0.2); on(meter, t + 0.3);
    t = k.say('n2', { at: t + 0.4 });
    var last = null;
    SHOWN.forEach(function (lvl, n) {
      var stop = $('.stop[data-l="' + lvl + '"]', s1), box = $('.answer[data-l="' + lvl + '"]', s1);
      if (lvl !== '0') t = k.say(SAY[lvl], { at: t + 0.35 });
      /* the meter moves, and the words of this level's mask turn into blanks (or come back) */
      var at = lvl === '0' ? t + 0.2 : t - 0.5;
      k.tl.cue(stop, at, { now: true }); if (n) k.tl.cue($('.stop[data-l="' + SHOWN[n - 1] + '"]', s1), at, { now: false, past: true });
      var m = masks[lvl], prev = n ? masks[SHOWN[n - 1]] : null;
      toks.forEach(function (el) { var i = +el.dataset.i, g = !!m[i]; if (!prev || g !== !!prev[i]) k.tl.cue(el, at + (g ? Math.random() * 0 : 0) + 0.02 * (i % 7), { gone: g }); });
      if (last) off(last, at);
      /* Carbon reads it: glasses, a moment's thought, then says its guess */
      var r0 = at + 0.45; k.pose(reader, r0, 'read'); k.tl.busy(r0 + 0.2, r0 + 1.15); k.pose(reader, r0 + 1.15, 'think'); k.tl.busy(r0 + 1.15, r0 + 1.6);
      var g0 = r0 + 1.6; on(box, g0);
      t = k.say('guess.' + lvl, { at: g0 + 0.2, text: $('.say', box), who: reader });
      on($('.mark', box), t + 0.1); on($('.tally', box), t + 0.25);
      t += 0.55; last = box;
    });
    off(s1, t + k.wait(0.4));

    /* 2: all 36 messages, the line drawn level by level */
    a = t + k.wait(0.8); on(s2, a); on($('.plot', s2), a + 0.2);
    var pts = $$('.pt', s2), line = $('.line', s2);
    t = k.say('n8', { at: a + 0.5 });
    var from = a + 0.7, secs = Math.max(2.5, t - from - 0.8);
    k.tl.track(function (now) { var p = Math.max(0, Math.min(1, (now - from) / secs)); line.style.strokeDashoffset = (1 - p).toFixed(4); });
    pts.forEach(function (pt, i) { k.tl.cue(pt, from + secs * i / (pts.length - 1), { on: true }); });
    k.tl.cue($('.note.first', s2), from + 0.2, { on: true }); k.tl.cue($('.note.last', s2), from + secs, { on: true });
    t = k.say('outro', { at: t + 0.6 });
    return t + 1.6;
  }

  UST.scenes = UST.scenes || {};
  UST.scenes.t_erase = function (stage, opts) {
    return UST.thread.scene(stage, 't_erase', opts, function (k) { var b = build(k); k.built = b; return b; });
  };
})(window);
