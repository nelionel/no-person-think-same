/* UST launch kit: the thread video of decoding with reasoning switched off (scenes/t_kimi.html).
 *
 * Kimi K3.1 Pro read one clue for each of the 45 targets with API reasoning off (effort none; zero reasoning tokens
 * reported in all 45; the guess written before its explanation). The clues were picked because other readers had
 * decoded them well. Grades are the benchmark's (exact matches 3 automatically, the rest by the judge, Opus 5.5).
 * Records: docs/preprint/anc/kimi-depth.json and site/review/cot-free-decoding.json (data/thread.js kimi).
 *
 *   shots: title / 1 reasoning off / 2 four of the 45, answered at once / 3 all 45 / 4 by difficulty
 */
(function (root) {
  'use strict';
  var UST = root.UST;
  var SHOW = ['C4', 'A5', 'B1', 'F2'];                     /* the four the video plays; their guesses are lines t_kimi.guess.<id> */
  var wordFor = function (score) { return score >= 3 ? 3 : score >= 2 ? 2 : score > 0 ? 1 : 0; };

  function build(k) {
    var K = k.T.kimi, esc = k.esc, match = k.script.match || ['no match', 'weak match', 'strong match', 'perfect match'];
    var byId = {}; K.cases.forEach(function (c) { byId[c.id] = c; });
    var excerpt = function (c) {
      var words = c.clean.split(/\s+/), keep = 46, cut = words.slice(0, keep).join(' ');
      return esc(cut).replace(/___/g, '<span class="b">___</span>') + (words.length > keep ? ' <span class="rest">[' + (words.length - keep).toLocaleString('en-US') + ' more words]</span>' : '');
    };
    var stamp = function (score) { return '<span class="verdict" tl data-in="pop"><span>' + k.C.score(score) + '<em class="match">' + esc(match[wordFor(score)]) + '</em></span></span>'; };
    var rounds = SHOW.map(function (id, n) {
      var c = byId[id];
      return '<div class="round" data-id="' + id + '">' +
        '<div class="sec" tl data-in="pop">' + k.mail('secret.txt', 'secret') + '<span class="fname">secret.txt</span><b>' + esc(c.target) + '</b></div>' +
        k.file('message.txt', 'message', 'from ' + esc(c.writer_name) + ', ' + c.words + ' words', '<div class="caveman" data-nofit>' + excerpt(c) + '</div>', 'msg') +
        '<div class="answer" tl data-in="pop"><div class="box guess-box"><span class="gmail">' + k.mail('guess.txt', 'guess') + '</span><div class="say">' + k.spans(c.guess) + '</div>' + stamp(c.score) + '</div></div>' +
      '</div>';
    }).join('');
    /* the 45, as squares: first in a block, by target, then placed by difficulty */
    var order = K.cases.slice();
    var cells = order.map(function (c, i) { return '<span class="sq g' + Number(c.score).toFixed(1).replace('.', '_') + '" data-i="' + i + '" title="' + esc(c.id) + '"></span>'; }).join('');
    var g = K.grades, full = g['3.0'] || 0, none = g['0.0'] || 0, part = K.cases.length - full - none;
    var html =
      k.title(['kimi', 'judge']) +
      '<div class="shot t-off" tl data-in="fade">' + k.head(1, 'Reasoning, switched off.') +
        '<div class="kimi" tl data-in="pop">' + k.av('kimi', k.name(K.reader)) + '</div>' +
        '<div class="thinking" tl data-in="fade"><span class="lab">thinking</span><span class="bar"><i></i></span></div>' +
        '<div class="switch" tl data-in="pop"><span class="lab">reasoning</span><span class="pill"><i></i></span><span class="state on">on</span><span class="state off">off</span></div>' +
        '<div class="tokens" tl data-in="pop"><b>0</b> reasoning tokens, in all 45 answers</div>' +
      '</div>' +
      '<div class="shot t-four" tl data-in="fade">' + k.head(2, 'It answers at once.') +
        '<div class="judge" tl data-in="pop">' + k.av('judge', k.script.judge) + '</div>' +
        '<div class="kimi" tl data-in="pop">' + k.av('kimi', k.name(K.reader)) + '</div>' + rounds +
      '</div>' +
      '<div class="shot t-all" tl data-in="fade">' + k.head(3, 'All 45.') +
        '<div class="board">' + cells + '</div>' +
        '<div class="axis x" tl data-in="fade"><span>easier for models in general</span><span>harder</span></div>' +
        '<div class="axis y" tl data-in="fade"><span>3</span><span>0</span></div>' +
        '<div class="sums"><div class="s sum-full" tl data-in="pop"><i></i><b>' + full + '</b> full marks</div><div class="s sum-part" tl data-in="pop"><i></i><b>' + part + '</b> partial credit</div><div class="s sum-none" tl data-in="pop"><i></i><b>' + none + '</b> none</div></div>' +
        '<div class="rho" tl data-in="pop">ρ = ' + K.spearman.toFixed(2).replace('-', '−') + '</div>' +
      '</div>';
    return { html: html, play: play };
  }

  function play(k) {
    var K = k.T.kimi, $ = k.$, $$ = k.$$, on = k.on, off = k.off, t, a;
    var sT = $('.shot.title'), s1 = $('.shot.t-off'), s2 = $('.shot.t-four'), s3 = $('.shot.t-all');

    on(sT, -2); $$('ust-avatar', sT).forEach(function (el, i) { on(el, -1.5 + i * 0.01); });
    t = 2.4; off(sT, t);

    /* 1: most models think first; Kimi's thinking is switched off */
    a = t + k.wait(0.35); on(s1, a);
    var kimi = $('.kimi ust-avatar', s1), think = $('.thinking', s1), sw = $('.switch', s1);
    on($('.kimi', s1), a + 0.2); on(sw, a + 0.3);
    k.pose(kimi, a + 0.5, 'think'); on(think, a + 0.6); k.tl.busy(a + 0.7, a + 3.2);
    t = k.say('n1', { at: a + 0.5 });
    var flip = t + 0.4;
    k.tl.cue(sw, flip, { flipped: true }); k.tl.sfx('open', flip, { gain: 0.3 });
    off(think, flip + 0.1); k.pose(kimi, flip + 0.1, 'idle');
    t = k.say('n2', { at: flip + 0.3 });
    on($('.tokens', s1), flip + 1.4);
    off(s1, t + k.wait(0.4));

    /* 2: four of the 45, each answered at once: read, guess, the judge's blow */
    a = t + k.wait(0.7); on(s2, a);
    var judge = $('.judge ust-avatar', s2), k2 = $('.kimi ust-avatar', s2), rounds = $$('.round', s2);
    on($('.judge', s2), a + 0.2); on($('.kimi', s2), a + 0.3);
    var said = k.say('n3', { at: a + 0.5 });
    t = a + 0.4;
    var prev = null;
    rounds.forEach(function (r, n) {
      var id = r.dataset.id, c = K.cases.filter(function (x) { return x.id === id; })[0];
      var sec = $('.sec', r), file = $('.tfile', r), ans = $('.answer', r), stamp = $('.verdict', r);
      var at = n ? t + 0.3 : t;
      if (prev) $$('[tl]', prev).forEach(function (el) { off(el, at - 0.05); });
      on(sec, at); on(file, at + 0.15); k.tl.sfx('open', at + 0.15, { gain: 0.25 });
      if (!n) at = Math.max(at, said - 1.2);               /* the first message stands while the narrator says what Kimi read */
      k.pose(k2, at + 0.35, 'read'); k.tl.busy(at + 0.5, at + 1.45);
      var g0 = at + 1.45; k.pose(k2, g0, 'idle'); on(ans, g0);              /* no thinking: the guess comes straight after the reading */
      t = k.say('guess.' + id, { at: g0 + 0.15, text: $('.say', ans), who: k2 });
      var hit = t + 0.25; k.pose(judge, hit - 0.22, 'strike'); k.tl.sfx('knock', hit); on(stamp, hit + 0.02);
      var w = wordFor(c.score);
      t = k.has('judge.match.' + w) || k.script.lines.some(function (l) { return l.id === 'judge.match.' + w; }) ? k.tl.say('judge.match.' + w, { at: hit + 0.18, who: judge, subtitle: false }) : hit + 1;
      k.tl.cue(k2, hit + 0.1, { pose: c.score >= 2.5 ? 'cheer' : c.score <= 1 ? 'oops' : 'idle' }); k.tl.cue(k2, hit + 1.2, { pose: 'idle' });
      if (id === 'F2') t = k.say('n4', { at: t + 0.35 });
      prev = r;
    });
    off(s2, t + k.wait(0.5));

    /* 3: all 45, by target; then each moves to where its target's difficulty puts it */
    a = t + k.wait(0.8); on(s3, a);
    var sqs = $$('.board .sq', s3), board = $('.board', s3), W = 1500, H = 470;
    var lo = Math.min.apply(null, K.cases.map(function (c) { return c.difficulty; })), hi = Math.max.apply(null, K.cases.map(function (c) { return c.difficulty; }));
    var grid = function (i) { return [(i % 15) * 100, Math.floor(i / 15) * 100]; };
    /* x by the target's difficulty for models in general (low-grid question Elo), y by Kimi's grade; squares on one row
       that would overlap are pushed apart to the right, in order of difficulty */
    var to = [], rows = {};
    K.cases.forEach(function (c, i) { (rows[c.score] = rows[c.score] || []).push(i); });
    Object.keys(rows).forEach(function (g) {
      var edge = -1e9;
      rows[g].sort(function (p, q) { return K.cases[p].difficulty - K.cases[q].difficulty; }).forEach(function (i) {
        var c = K.cases[i], x = Math.max((c.difficulty - lo) / (hi - lo) * (W - 70), edge + 50);
        edge = x; to[i] = [x, (3 - c.score) / 3 * H];
      });
    });
    var from = sqs.map(function (el, i) { return grid(i); });
    sqs.forEach(function (el, i) { k.tl.cue(el, a + 0.3 + i * 0.035, { on: true }); });
    t = k.say('n5', { at: a + 0.6 });
    $$('.sums .s', s3).forEach(function (el, i) { on(el, a + 1.0 + i * 0.9); });
    var move = t + 0.4, secs = 1.4;
    k.tl.track(function (now) {
      var p = Math.max(0, Math.min(1, (now - move) / secs)), e = p * p * (3 - 2 * p);
      sqs.forEach(function (el, i) { var x = from[i][0] + (to[i][0] - from[i][0]) * e, y = from[i][1] + (to[i][1] - from[i][1]) * e; el.style.transform = 'translate(' + x.toFixed(1) + 'px,' + y.toFixed(1) + 'px) scale(' + (1 - 0.4 * e).toFixed(3) + ')'; });
    });
    k.tl.cue(board, move, { spread: true });
    on($('.axis.x', s3), move + secs); on($('.axis.y', s3), move + secs);
    t = k.say('n6', { at: move + 0.3 });
    on($('.rho', s3), t - 0.8);
    t = k.say('outro', { at: t + 0.6 });
    return t + 1.6;
  }

  UST.scenes = UST.scenes || {};
  UST.scenes.t_kimi = function (stage, opts) { return UST.thread.scene(stage, 't_kimi', opts, build); };
})(window);
