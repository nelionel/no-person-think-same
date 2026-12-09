/* UST launch kit: the two launch pictures, assembled from the parts in chat.js and the games in data/games.js.
 *
 *   UST.figures.explainer(main, 'plato')              the leading picture: three numbered steps
 *   UST.figures.pair(main, 'cleopatra', 'irony')      two other examples, side by side
 *
 * The captions are the owner's (make_figures.py: SEND, ENCODE, DECODE). When a picture is laid out the page sets
 * <html data-ready="1">, which is what docs/launch/figures/render_png.mjs waits for.
 */
(function (root) {
  'use strict';
  var UST = (root.UST = root.UST || {}), C = UST.chat;
  var SEND = 'The user provides the “Person-Do-Thing” rules and the target concept.';
  var ENCODE = 'The model describes the concept using only a restricted vocabulary of {words} words.';
  var DECODE = 'Unrelated LLMs, without any hints, decode the concept.';
  var ABOUT = { 'thing-do-thing': 'only 20 encoding words', 'bear-eat-fish': 'only 20 encoding words related to bears 🐻', 'person-do-thing': 'only 33 encoding words' };

  function game(key) { var g = root.UST_DATA.games[key]; if (!g) throw new Error('UST.figures: no game ' + key); return g; }
  function count(g) { return root.UST_DATA.wordlists[g.wordlist].count; }
  function step(n, caption, turns) {
    return '<section class="step"><div class="num">' + n + '</div><div class="turns"><div class="caption">' + C.esc(caption) + '</div>' + turns.join('') + '</div></section>';
  }
  /* every caption of the page in one size: the largest, up to 32px, at which the longest fits on one line. zoom: how
     much the page around the picture is scaled on the screen (a video stage fitted to its window), since a caption's
     words are measured as they appear */
  function captions(main, zoom) {
    var list = Array.prototype.slice.call(main.querySelectorAll('.caption')); if (!list.length) return;
    var wide = function (el) { var g = document.createRange(); g.selectNodeContents(el); return g.getBoundingClientRect().width / (zoom || 1); };
    var size = Math.min.apply(null, [32].concat(list.map(function (el) { return Math.floor(32 * (el.clientWidth - 2) / wide(el) * 2) / 2; })));
    list.forEach(function (el) { el.style.fontSize = size + 'px'; });
  }
  /* the margin under the last ink equals the one above the first (zoom as for captions) */
  function trim(main, zoom) {
    if (main.classList.contains('pair')) return;
    var turns = main.querySelectorAll('.turn'), last = turns[turns.length - 1];
    var ink = Math.max(last.querySelector('.box').getBoundingClientRect().bottom + 4, last.querySelector('.av-name').getBoundingClientRect().bottom);
    main.style.paddingBottom = Math.max(0, 36 - (last.getBoundingClientRect().bottom - ink) / (zoom || 1)) + 'px';
  }
  function finish(main) {
    return C.fit(main).then(function () {
      captions(main);
      trim(main);
      document.documentElement.dataset.ready = '1';
    });
  }

  /* the leading picture's three steps as HTML, for a page (explainer) or a video (scenes/rules.html shows it after
     the people's game). opts.request: other words for the user's request (a video says "restricted vocabulary"). */
  function html(key, opts) {
    opts = opts || {};
    var g = game(key), n = count(g);
    return step(1, SEND, [C.request(g, opts.request ? { request: opts.request } : undefined)]) +
      step(2, ENCODE.replace('{words}', n), [C.answer(g, { full: !!opts.full })]) +
      step(3, DECODE, g.pictured.map(function (id) { return C.guess(g, id); }));
  }
  function explainer(main, key, opts) {
    main.className = 'figure';
    main.innerHTML = html(key, opts);
    return finish(main);
  }

  function panel(g) {
    var bear = g.wordlist === 'bear-eat-fish', name = root.UST_DATA.wordlists[g.wordlist].name;
    var guesses = g.pictured.map(function (id) { return C.guess(g, id); });
    var parts = [C.request(g, { lines: bear ? 1 : 2 }), C.answer(g), bear ? C.bricks(guesses) : guesses.join('')];
    return '<section class="panel"><div class="caption"><b>' + C.esc(name) + '</b>: ' + C.esc(ABOUT[g.wordlist]) + '</div>' +
      parts.map(function (p) { return '<div class="part">' + p + '</div>'; }).join('<div class="sep"></div>') + '</section>';
  }
  function pair(main, left, right) {
    main.className = 'figure pair';
    main.innerHTML = panel(game(left)) + '<div class="vr"></div>' + panel(game(right));
    return finish(main);
  }

  UST.figures = { explainer: explainer, pair: pair, html: html, fitCaptions: captions, trim: trim, captions: { send: SEND, encode: ENCODE, decode: DECODE } };
})(window);
