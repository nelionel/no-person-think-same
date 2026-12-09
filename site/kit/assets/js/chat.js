/* UST launch kit: build a conversation from the recorded games (data/games.js).
 *
 *   UST.chat.request(game)                the user's turn: the picture's paraphrase of the request, then the secret
 *   UST.chat.answer(game, { full, file }) the explainer's turn: the excerpt of the launch picture, or the whole text.
 *                                         file: { name, note } shows it as a file with a title bar instead of a speech box
 *   UST.chat.guess(game, reading)         a guesser's turn: its guess, as recorded
 *   UST.chat.talk(text, deleted, opts)    caveman or bear talk as HTML; a deleted word is crossed out
 *   UST.chat.page(text, part)             a longer text as a page to read from, with the passage that is read aloud marked
 *   UST.chat.fit(root)                    make every box as wide as its longest line (after the fonts have loaded)
 *
 * Every word shown comes from data/games.js, which tools/extract_games.py copies from the run folders.
 * Each function returns an HTML string, so a page can assemble a picture with one innerHTML.
 */
(function (root) {
  'use strict';
  var UST = (root.UST = root.UST || {});
  var HUMAN = 'human';

  function esc(v) { return String(v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }
  /* Every file is a mail, drawn in cells like the characters (17 by 12), and its colour says which file it is (the
     owner, on the review doc: "make the guess.txt folders be represented by a green mail. the others (message and
     explanation) are white mails. represent the vocab as "brown mail"", then "for messages, use a baige envelope, not a
     pure white one", and "explanation.txt should also be beige"): secret.txt purple, vocabulary.txt brown,
     message.txt and explanation.txt beige, guess.txt green. The colours are the CSS of .mail.secret, .mail.vocab, .mail.message and .mail.guess (assets/css/stage.css). */
  var MAIL = (function () {
    var flap = [[1, 1], [2, 2], [3, 3], [4, 4], [5, 5], [6, 5], [7, 6], [8, 6], [9, 6], [10, 5], [11, 5], [12, 4], [13, 3], [14, 2], [15, 1]];
    return '<svg class="mail-svg" viewBox="0 0 17 12" shape-rendering="crispEdges" aria-hidden="true"><rect width="17" height="12" fill="var(--ink, #1c1c1c)"/>' +
      '<rect x="1" y="1" width="15" height="10" fill="var(--paper, #ffffff)"/>' +
      flap.map(function (c) { return '<rect x="' + c[0] + '" y="' + c[1] + '" width="1" height="1" fill="var(--ink, #1c1c1c)"/>'; }).join('') + '</svg>';
  })();
  var KINDS = { 'secret.txt': 'secret', 'vocab.txt': 'vocab', 'vocabulary.txt': 'vocab', 'guess.txt': 'guess', 'message.txt': 'message', 'explanation.txt': 'explanation' };
  function envelope(cls, attrs) { return '<span class="mail' + (cls ? ' ' + cls : '') + '"' + (attrs || '') + '>' + MAIL + '</span>'; }
  /* the mail of a file, by its name: a name not listed (message.txt, explanation.txt) is a white mail */
  function fileMail(name, cls, attrs) { return envelope([KINDS[name] || '', cls || ''].filter(Boolean).join(' '), attrs); }
  function data() { if (!root.UST_DATA) throw new Error('UST.chat: load data/games.js first'); return root.UST_DATA; }
  function model(id) { var m = data().models[String(id).split('@')[0]]; if (!m) throw new Error('UST.chat: no model ' + id); return m; }

  /* the character of whoever speaks, with its name under it: a model's name is the one on the bench's list,
     except Astra and Argon, which the owner shortened */
  function speaker(who, opts) {
    opts = opts || {};
    var avatar = who === HUMAN ? 'human' : model(who).avatar, name = opts.name != null ? opts.name : (who === HUMAN ? 'User' : model(who).short);
    return '<div class="speaker"' + (opts.tl ? ' tl data-in="pop"' : '') + '><ust-avatar who="' + avatar + '"' + (opts.pose ? ' pose="' + opts.pose + '"' : '') + (opts.flip ? ' flip' : '') +
      (opts.id ? ' id="' + opts.id + '"' : '') + (name ? ' name="' + esc(name).replace(/"/g, '&quot;') + '"' : '') + '></ust-avatar></div>';
  }
  function turn(side, who, inside, opts) {
    opts = opts || {};
    var sp = Object.assign({ tl: opts.tl }, opts.speaker || {});
    return '<div class="turn ' + side + (opts.cls ? ' ' + opts.cls : '') + '"' + (opts.id ? ' id="' + opts.id + '"' : '') + '>' + speaker(who, sp) +
      '<div class="box' + (opts.box ? ' ' + opts.box : '') + '"' + (opts.tl ? ' tl data-in="' + (side === 'right' ? 'right' : 'left') + '"' : '') + '>' + inside + '</div></div>';
  }

  /* Talk as it was written. `deleted` is a string of 0 and 1, one for each word ([A-Za-z]+) of the WHOLE text, and
     `from` is the index of the passage's first word in it. With opts.words every word is a <span class="w">, so a
     scene can light the words up one by one. Returns { html, words }. */
  function talk(passage, deleted, opts) {
    opts = opts || {};
    var k = opts.from || 0, n = 0, out = '', parts = passage.split(/([A-Za-z]+)/), open = false;
    parts.forEach(function (part, at) {
      if (/^[A-Za-z]+$/.test(part)) {
        var gone = deleted && deleted.charAt(k) === '1', word = gone ? '<s>' + part + '</s>' : part;
        if (opts.words) { out += (open ? '' : '<span class="w" data-i="' + n + '" data-word="' + part.toLowerCase() + '">') + word; open = true; }
        else out += word;
        k++; n++;
      } else if (opts.words) {
        /* punctuation lights up with its word: what touches the word before goes into its span, what touches the
           word after opens the next span */
        var m = /^(\S*)([\s\S]*?)(\S*)$/.exec(part), lead = m[1], mid = m[2], tail = m[3];
        if (!mid && at < parts.length - 1 && open) { out += esc(lead + tail) + '</span>'; open = false; return; }   /* "no-good": one mark, no space */
        if (open) { out += esc(lead) + '</span>'; open = false; } else out += esc(lead);
        out += esc(mid);
        if (tail && at < parts.length - 1) { out += '<span class="w" data-i="' + n + '" data-word="' + parts[at + 1].toLowerCase() + '">' + esc(tail); open = true; }
        else out += esc(tail);
      } else out += esc(part);
    });
    if (open) out += '</span>';
    return { html: out, words: n };
  }
  /* plain English with every word in a span, for the same purpose */
  function spans(text) {
    var n = 0;
    return text.split(/(\s+)/).map(function (part) { return /^\s*$/.test(part) ? part : '<span class="w" data-i="' + (n++) + '">' + esc(part) + '</span>'; }).join('');
  }
  /* A longer text as the page somebody reads from: every word a span, line breaks kept. The words of `part`
     ({ from, count }, counted in words) sit in .passage, so that a scene lights up only those; without `part`
     the passage is the whole text. */
  function page(text, part) {
    var n = 0, a = part ? part.from : 0, b = part ? part.from + part.count : Infinity, open = false, out = '';
    text.split(/(\s+)/).forEach(function (bit) {
      if (/^\s*$/.test(bit)) { out += bit; return; }
      if (n === a) { out += '<span class="passage">'; open = true; }
      out += '<span class="w" data-i="' + n + '">' + esc(bit) + '</span>';
      n++;
      if (n === b) { out += '</span>'; open = false; }
    });
    return out + (open ? '</span>' : '');
  }
  /* A message whose words are list entries (a hyphenated form, a number or an emoji is one word): every entry a
     span, with the entry itself, in lower case and without the marks around it, in data-word. */
  var MARKS = /^[.,!?;:'"()\u201c\u201d\u2018\u2019]+|[.,!?;:'"()\u201c\u201d\u2018\u2019]+$/g;
  var PICTURE = /\p{Extended_Pictographic}/u;
  function entries(text) {
    var n = 0;
    return text.split(/(\s+)/).map(function (bit) {
      /* a word that holds an emoji is a picture (.pic): a reading sweeps ink, and an emoji is not ink */
      return /^\s*$/.test(bit) ? bit : '<span class="w' + (PICTURE.test(bit) ? ' pic' : '') + '" data-i="' + (n++) + '" data-word="' + esc(bit.replace(MARKS, '').toLowerCase()).replace(/"/g, '&quot;') + '">' + esc(bit) + '</span>';
    }).join('');
  }
  /* For a text that is typed (assets/js/timeline.js): every character of every word of `el` in a span .ch. Call it
     before fit(), so that the box is measured with the letters as they will stand. */
  function letters(el) {
    var cut = root.Intl && root.Intl.Segmenter ? new root.Intl.Segmenter(undefined, { granularity: 'grapheme' }) : null;
    el.querySelectorAll('.w').forEach(function (w) {
      var text = w.textContent, bits = cut ? Array.from(cut.segment(text), function (x) { return x.segment; }) : Array.from(text), pic = w.querySelector('.mail');
      w.innerHTML = (pic ? '<span class="ch pic">' + pic.outerHTML + '</span>' : '') + bits.map(function (c) { return '<span class="ch">' + esc(c) + '</span>'; }).join('');
    });
    el.classList.add('typed');
    return el;
  }
  /* what is left out of a long message, in orange (the owner: "here, say "566 more words"") */
  function leftOut(count, kind) { return '<span class="rest">[' + count + ' more words]</span>'; }

  function request(game, opts) {
    opts = opts || {};
    var kind = { 2: ' lines', 1: ' lines one' }[opts.lines] || '';
    var ask = opts.request || game.request, put = opts.words ? spans : esc;          /* opts.words: every word a span, for the clock */
    /* with opts.words the quotation marks belong to the first and the last word, so that they are typed with them */
    var secret = opts.words ? spans('“' + game.secret + '”') : '“' + esc(game.secret) + '”';
    /* the secret is secret.txt: its purple mail stands in front of it, typed with its first word, as the hidden secret of
       a quiz has it in front of its bars (the owner, 25 November 2026: "maybe it should still contain the purple envelop
       in front of it") */
    secret = opts.words ? secret.replace(/^(<span class="w)(" data-i="\d+">)/, function (all, open, rest) { return open + ' pic' + rest + fileMail('secret.txt', 'inline'); })
      : fileMail('secret.txt', 'inline') + secret;
    /* vocabulary.txt is written with its brown mail in front of it (the owner: "say something like "restricted" then
       write in line brown mail, vocab.txt"); as a word of its own, the mail is typed with its first letter */
    var asked = put(ask).replace(/(<span class="w)(" data-i="\d+">)?(vocab\.txt)/g, function (all, open, rest, name) {
      return open ? open + ' pic file' + rest + fileMail(name, 'inline') + name : fileMail(name, 'inline') + '<span class="file">' + name + '</span>';
    });
    /* more room on each side of it (the owner: "add one more space on each side of vocab, just to make it clear"): the
       spaces beside it are wider, and like any space they are not drawn where a line breaks, so no line starts indented */
    asked = asked.replace(/(\s+)((?:<span class="w pic file"[^>]*>|<span class="mail[^"]*inline))/g, '<span class="gap">$1</span>$2')
      .replace(/(vocab\.txt(?:<\/span>)?)(\s+)/g, '$1<span class="gap">$2</span>');
    return turn('left', HUMAN, '<div class="say' + kind + '">' + asked + (opts.lines === 1 ? ' ' : '') + (opts.secret === false ? '' : '<b>' + secret + '</b>') + '</div>', opts);
  }
  /* the explainer's text as it is shown: the excerpt of the launch picture with the note of what is left out, or
     the whole text; with opts.words every word is a span */
  function message(game, opts) {
    opts = opts || {};
    var e = game.encoding, kind = game.wordlist === 'bear-eat-fish' ? 'bear' : 'caveman';
    if (game.units === 'entries') return opts.words ? entries(e.text) : esc(e.text);               /* a short game: the words are list entries */
    if (e.excerpt && !opts.full) return talk(e.excerpt.text, e.deleted, opts).html + ' ' + leftOut(e.excerpt.rest, kind);
    return talk(e.text, e.deleted, opts).html;
  }
  function answer(game, opts) {
    opts = opts || {};
    var e = game.encoding, inside = message(game, opts);
    if (!opts.file) return turn(opts.side || 'right', e.model, '<div class="caveman">' + inside + '</div>', opts);
    /* as the file that is sent to the guessers: a title bar with its name, then the text */
    return turn(opts.side || 'right', e.model, '<div class="file-bar">' + fileMail(opts.file.name) + '<b>' + esc(opts.file.name) + '</b><span class="len">' + esc(opts.file.note || '') + '</span></div>' +
      '<div class="file-body"><div class="caveman">' + inside + '</div></div>', Object.assign({}, opts, { box: 'file' }));
  }
  function reading(game, id) {
    var r = game.readings.filter(function (x) { return x.id === id; })[0];
    if (!r) throw new Error('UST.chat: ' + game.key + ' has no reading ' + id);
    return r;
  }
  function guess(game, r, opts) {
    if (typeof r === 'string') r = reading(game, r);
    return turn('left', r.model, '<div class="say">' + (opts && opts.words ? spans('“' + r.guess + '”') : '“' + esc(r.guess) + '”') + '</div>', opts);
  }
  function bricks(turns) {
    var rows = [];
    for (var k = 0; k < turns.length; k += 2) rows.push('<div class="row">' + turns.slice(k, k + 2).join('') + '</div>');
    return '<div class="bricks">' + rows.join('') + '</div>';
  }
  /* a score of 3 as three small squares (half squares for 1.5 and 2.5) */
  function score(value) {
    var out = '';
    for (var k = 1; k <= 3; k++) out += '<i class="' + (value >= k ? 'on' : value >= k - 0.5 ? 'half' : '') + '"></i>';
    return '<span class="score" title="' + value + ' of 3">' + out + ' ' + value + '/3</span>';
  }

  /* Once the fonts are in, make every box exactly as wide as its longest line (plain English is set in balanced
     lines, so its box would otherwise keep the full width; caveman talk would keep a ragged right edge). */
  function fit(scope) {
    scope = scope || document;
    var fonts = ['400 22px Newsreader', '600 22px Newsreader', '400 52px Newsreader', '400 19px "IBM Plex Mono"', '400 32px Inter', '600 32px Inter', '600 16px Inter'];
    /* And every face the text in `scope` needs, asked for by name with its own letters. A face is otherwise only
       fetched when its text is first laid out, and if the fonts above are in before that has happened, the boxes
       are measured in a stand-in font and the real one shifts them afterwards. (Seen on 24 November 2026: about one
       opening of a scene in forty came out a hair different in every picture; the weights 500 were not in the list.) */
    var needed = function () {
      var by = {}, root = scope === document ? document.body : scope, walker = root ? document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null) : null, node;
      while (walker && (node = walker.nextNode())) {
        var el = node.parentElement, text = node.nodeValue;
        if (!el || !text || !text.trim() || /^(SCRIPT|STYLE|TEMPLATE)$/.test(el.tagName)) continue;
        var cs = getComputedStyle(el), key = cs.fontStyle + ' ' + cs.fontWeight + ' 20px ' + cs.fontFamily;
        by[key] = (by[key] || '') + text;
      }
      return Object.keys(by).map(function (key) { return document.fonts.load(key, Array.from(new Set(by[key])).join('')).catch(function () {}); });
    };
    var ready = document.fonts ? Promise.all(fonts.map(function (f) { return document.fonts.load(f).catch(function () {}); }).concat(needed())).then(function () { return document.fonts.ready; }) : Promise.resolve();
    return ready.then(function () {
      scope.querySelectorAll('.say, .caveman').forEach(function (el) {
        if (el.closest('[data-nofit]')) return;
        el.style.width = '';
        /* the extent of the words and the pictures themselves: a block inside (the secret, on a line of its own) is as
           wide as the box may be, and measured with the rest it held a request that wraps at its widest (the owner,
           of a bubble half empty: "be careful, don't fuck up spacing") */
        var rects = [], walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null), node;
        while ((node = walker.nextNode())) {
          if (!node.nodeValue.trim()) continue;
          var range = document.createRange(); range.selectNodeContents(node);
          rects.push.apply(rects, Array.prototype.slice.call(range.getClientRects()));
        }
        el.querySelectorAll('svg, img').forEach(function (pic) { rects.push(pic.getBoundingClientRect()); });
        if (!rects.length) return;
        var zoom = el.getBoundingClientRect().width / el.offsetWidth || 1;                 /* a stage may be scaled */
        /* A width counts the box's own padding and border where boxes are sized so (the stage: border-box). Without
           them the words of message.txt, which has padding of its own, lost 36 pixels and broke a line early: "vibe:
           manifest opp bag," and then "aura" alone, beside an empty half (the owner: "why do we have these spacing
           issues here?") */
        var cs = getComputedStyle(el), edges = cs.boxSizing === 'border-box' ? ['paddingLeft', 'paddingRight', 'borderLeftWidth', 'borderRightWidth'].reduce(function (s, k) { return s + (parseFloat(cs[k]) || 0); }, 0) : 0;
        el.style.width = Math.ceil((Math.max.apply(null, rects.map(function (r) { return r.right; })) - Math.min.apply(null, rects.map(function (r) { return r.left; }))) / zoom + edges) + 1 + 'px';
      });
    });
  }

  function lexicon(wl, options) {
    options = options || {};
    var labels = {world:'Nouns', do:'Verbs', how:'Adjectives', glue:'Helpers'};
    var groups = Object.entries(wl.groups || {}).filter(function (g) { return Array.isArray(g[1]) && g[1].length; });
    var entries = function (words) {
      return words.map(function (w) {
        var meaning = options.meanings && wl.stands_for && wl.stands_for[w];
        return '<span class="lex-word" data-word="'+esc(w).replace(/"/g,'&quot;')+'">'+esc(w)+
          (meaning ? ' <small>'+esc(meaning)+'</small>' : '')+'</span>';
      }).join(' ');
    };
    if (!groups.length) return '<div class="lex-terms">'+entries(wl.words)+'</div>';
    return '<dl class="lex-groups">'+groups.map(function (g) {
      return '<div><dt>'+esc(labels[g[0]] || g[0])+'</dt><dd class="lex-terms">'+entries(g[1])+'</dd></div>';
    }).join('')+'</dl>';
  }
  UST.chat = { esc: esc, lexicon: lexicon, model: model, speaker: speaker, turn: turn, talk: talk, spans: spans, entries: entries, message: message, page: page, letters: letters, leftOut: leftOut, request: request, answer: answer,
    reading: reading, guess: guess, bricks: bricks, score: score, fit: fit, HUMAN: HUMAN, MAIL: MAIL, envelope: envelope, fileMail: fileMail };
})(typeof window !== 'undefined' ? window : globalThis);
