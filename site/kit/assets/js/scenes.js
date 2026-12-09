/* UST launch kit: a video scene for any recorded game.
 *
 *   UST.scenes.game(stage, 'plato')        the launch picture as a film: the title, how the game works, then the
 *                                          three steps of the picture: 1 the request, 2 the message, 3 the guesses
 *   UST.scenes.game(stage, 'plato', { explain: 'full', quiz: true })
 *
 * It works for every game that has lines in data/narration.js. Messages, guesses and explanations are quoted from
 * the record through chat.js; the user's request is the launch picture's paraphrase of the prompt; the narrator's
 * lines and the title cards are in data/narration.js.
 *
 * Everything a model produces is a file, a message travels as a tiny mail, and whoever reads wears glasses:
 *   0  How the game works, as one picture that builds up while the narrator says it (lines setup.1 to setup.4): a
 *      person gives one model a secret; that model writes a message; its mails go to the other models, which read
 *      and guess; a judge scores the guesses.
 *   1  The user's request is typed as it is said, with a caret.
 *   2  The explainer thinks, then hands out message.txt (a small file beside it). The file opens into the whole
 *      text, in gray; the explainer puts its glasses on and reads it aloud, and each word turns black as it is
 *      said. Then the file closes into envelopes: one copy for each guesser.
 *   3  Whoever knows the secret stands in a column at one side: the judge, with the secret over its head (a purple
 *      envelope and the words beside it), and under it the explainer with its envelopes. message.txt opens at the
 *      far side and stays open for the whole step. The envelopes fly to the guessers. Each guesser in turn opens
 *      its mail (it unfolds into message.txt beside it), reads it with its glasses on, folds it away and thinks.
 *      Then it types its decoding and hands out explanation.txt, which opens as a page under the open message and
 *      is read aloud. The page says how long it is, and a bar at its foot shows which part is read. Then the judge
 *      brings its gavel down (two knocks), the score is stamped under the guess and the judge says it; on a full
 *      score the guesser and the explainer jump together.
 *
 * What can be chosen, here in opts, in the address (?quiz, ?noscores, ?nodiagram, ?explain=full, ?flow=rtl,
 * ?nomark_edits) or in the editor's settings (data/edit.js: for one scene, or for all); the first of those that
 * says something wins:
 *   explain   'short' (default) reads one passage of each explanation, 'full' all of it, 'off' none
 *   scores    false leaves out the judge, the scores, the knocks and its voice (the launch pictures show none)
 *   diagram   false leaves out step 0
 *   flow      'ltr' (default): the column of step 3 is on the left and the mail goes to the right; 'rtl': mirrored
 *   quiz      true hides the secret: the request is shown without it, after the message the viewer is asked "Do you
 *             get it?" and given a few seconds, and in step 3 a black marker lies over the secret until every score
 *             is given; then the judge knocks and it comes off
 *   timer     how many seconds the viewer of a quiz gets, with a countdown, before the video goes on (default 3)
 *   mark_edits  true (default): where the editor's settings gave a guesser's explanation other words than the
 *             record's, its page says so beside its length, "abridged" or "edited" (data/narration.js decides
 *             which); false leaves the word out
 * data/edit.js also sets the pace of the silent steps (reading a mail, thinking, the waits between steps) and of
 * placing things (pace.place: a mail's flight, a file opening, the figures of the setup picture coming on).
 */
(function (root) {
  'use strict';
  var UST = (root.UST = root.UST || {}), C = UST.chat;

  function count(n, what) { return n.toLocaleString('en-US') + ' ' + what + (n === 1 ? '' : 's'); }
  function clock(s) { s = Math.round(s); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); }
  function clamp(v, lo, hi, fallback) { v = Number(v); return isFinite(v) && v > 0 ? Math.max(lo, Math.min(hi, v)) : fallback; }
  function attr(v) { return C.esc(v).replace(/"/g, '&quot;'); }
  function isObj(v) { return !!v && typeof v === 'object' && !Array.isArray(v); }

  /* a tiny mail, an envelope of 17 by 12 cells drawn like the characters: assets/js/chat.js draws it, and colours it by
     the file it is (secret.txt purple, vocabulary.txt brown, message.txt and explanation.txt white, guess.txt green) */
  var MAIL = C.MAIL;
  function mail(cls, attrs) { return C.envelope(cls, attrs); }

  function game(stage, key, opts) {
    opts = opts || {};
    var D = root.UST_DATA, g = D.games[key], wl = D.wordlists[g.wordlist], N = UST.narrator, script = root.UST_NARRATION;
    var copy = script.scenes[key], q = new URLSearchParams(root.location.search);
    /* the steps' captions: shorter than the launch picture's (UST.figures.captions), so that they stand larger on one line
       (the owner: "The headers have text that is too small ... make the descriptions shorter", then "the font still seems small") */
    var cap = { send: 'The user gives a concept and a restricted vocabulary.', encode: 'The model describes it using only those {words} words.', decode: 'Other models, each alone, decode the concept.' };
    if (copy && copy.cap) Object.keys(copy.cap).forEach(function (k) { cap[k] = copy.cap[k]; });      /* SITE: a live game may be played by a person */
    var hasLine = function (id) { return script.lines.some(function (l) { return l.id === id; }); };
    /* what was chosen: opts, then the address, then the editor's settings for this scene, then for every scene */
    var E = root.UST_EDIT || {}, own = (E.scenes || {})[key] || {}, all = E.defaults || {};
    var quick = !!(copy && copy.quick);                                   /* data/narration.js: every reader at once, guesses only */
    /* a quick scene keeps its own way for the picture of the setup and the explanations: the settings for every scene do not turn them on */
    /* ... and a game of the launch video keeps its secret hidden whatever the settings for every scene say */
    var set = function (name, fallback) { return own[name] != null ? own[name] : all[name] != null && !(quick && (name === 'diagram' || name === 'explain')) && !(name === 'quiz' && copy && copy.quiz) && !(name === 'diagram' && copy && copy.nodiagram) ? all[name] : fallback; };
    var flag = function (name, fallback) { return opts[name] != null ? !!opts[name] : q.has('no' + name) ? false : q.has(name) ? q.get(name) !== '0' : !!set(name, fallback); };
    var scores = flag('scores', true), diagram = flag('diagram', !quick && !(copy && copy.nodiagram)) && hasLine('setup.1'), quiz = flag('quiz', !!(copy && copy.quiz)) && hasLine(key + '.ask.quiz');      /* a game of the launch video hides its secret unless told otherwise (data/narration.js) */
    /* the readers stand in rows and read at the same time only when there are more than three of them (the owner: "I
       want the long format only when I have >3 LLMs"); three or fewer stand one under the other, message.txt open beside them */
    var parallel = flag('parallel', quick && g.pictured.length > 3);
    /* a game of the launch video after the first quiz moves faster, with fewer words from the narrator (the owner: "the
       game should move faster with less narration after the precision game"): shorter waits, no line the narration
       leaves out, and its readers read, think and write at the same time, as in rows, while standing one under the other */
    var brisk = !!(copy && copy.brisk), together = parallel || brisk || (quick && quiz), revealed = false;
    var hush = brisk || !!(copy && copy.hush);      /* a quiz after the first: the banner says it, the narrator does not again */
    var marks = flag('mark_edits', true);                                  /* say on its page when an explanation has other words than the record's */
    var flow = opts.flow || q.get('flow') || set('flow', 'ltr'); if (flow !== 'rtl') flow = 'ltr';
    var explain = opts.explain || q.get('explain') || set('explain', quick ? 'off' : 'short');
    if (['short', 'full', 'off'].indexOf(explain) < 0) explain = 'short';
    var P = E.pace || {}, pace = { read: clamp(P.read, 0.25, 4, 1), think: clamp(P.think, 0.25, 4, 1), gaps: clamp(P.gaps, 0.25, 4, 1), place: clamp(P.place, 0.25, 4, 1) };
    var wait = function (s) { return s * pace.gaps * (brisk ? 0.6 : 1); };      /* a wait between two steps */
    var mv = function (s) { return s * pace.place; };
    /* a mail in flight, and the gaps between mails sent one after another: twice as fast as a thing being placed (the
       owner, 25 November 2026: "the mail moving around animations should be twice as fast") */
    var fl = function (s) { return mv(s) / 2; };                      /* the time a thing takes to be placed: a mail flying, a file opening, the next figure coming on */
    /* how long the viewer of a quiz gets to think, in seconds, while a countdown runs */
    var timer = Number(opts.timer != null ? opts.timer : q.has('timer') ? q.get('timer') : set('timer', 3));
    timer = isFinite(timer) ? Math.max(0, Math.min(15, timer)) : 3;

    var judgeName = script.judge || C.model(D.evaluator.model).name;
    /* the name under a character: the picture's short name, or the fuller one the script gives (Astra 6, Astra 6.2) */
    var nameOf = function (id) { var base = String(id).split('@')[0]; return (script.names && script.names[base]) || C.model(id).short; };
    var entries = g.units === 'entries', MESSAGE = 'message.txt', WHY = 'explanation.txt', GUESS = 'guess.txt', VOCAB = 'vocab.txt';      /* the owner: "can you please write vocab.txt instead of vocabulary.txt?" */
    var readers = g.pictured.map(function (id) { return C.reading(g, id); });
    var whyId = function (i) { return key + (explain === 'full' ? '.whole.' : '.why.') + (i + 1); };
    var explains = explain !== 'off' && readers.some(function (r, i) { return hasLine(whyId(i)) && hasLine(key + '.whole.' + (i + 1)); });
    /* when their explanations are read, three readers at most (the owner: "if we read explanations, we do only 3 bots
       only"); when they are not, as many as were pictured, in a grid three to a row */
    if (explains && readers.length > 3) readers = readers.slice(0, 3);
    /* How long a text takes aloud. Where it is not recorded but a part of it is (`partId`), the part's pace is
       used, because the chosen voices differ a great deal in speed; otherwise 15 characters a second. */
    var aloud = function (text, id, partId) {
      var tm = id && hasLine(id) ? N.timing(id) : null, part = partId && hasLine(partId) ? N.timing(partId) : null;
      if (tm && tm.real) return clock(tm.duration) + ' aloud';
      var secs = part && part.real ? part.duration * text.length / N.spoken(N.line(partId)).length : N.estimate(text).duration;
      return 'about ' + clock(secs) + ' aloud';
    };
    var e = g.encoding, enc = C.model(e.model).avatar, encName = nameOf(e.model);
    var cast = ['human', enc].concat(readers.map(function (r) { return C.model(r.model).avatar; })).filter(function (a, i, list) { return list.indexOf(a) === i; });
    /* the allowed words as a table: cells of one width (the longest word's), as many to a row as fit the picture, and
       the rows as even as they go (the owner: "maybe have them in a table or a continous brick-wall") */
    var chips = function () {
      /* one block: the brown mail and its name above the table, the table across the whole width and larger (the owner:
         "maybe keep the "brown mail + vocab" above it, and maybe think about how to arrange this better in page (maybe
         large, span the full width") */
      var longest = Math.max.apply(null, wl.words.map(function (w) { return Array.from(w).length; })), cell = Math.max(130, Math.ceil(longest * 18 + 40));
      var cols = Math.max(1, Math.min(wl.words.length, Math.floor(1740 / cell))), rows = Math.ceil(wl.words.length / cols);
      cols = Math.ceil(wl.words.length / rows);
      return '<div class="vocab-block" style="--cols:' + cols + '"><div class="chips-label" tl data-in="fade">' + C.fileMail(VOCAB) + '<span class="file">' + VOCAB + '</span><span class="count">' + wl.count + ' words</span></div>' +
        '<div class="chips" style="--cols:' + cols + ';--cell:' + cell + 'px">' + wl.words.map(function (w) { return '<span class="chip" tl data-in="pop" data-word="' + C.esc(w) + '">' + C.esc(w) + '</span>'; }).join('') + '</div></div>';
    };
    var head = function (n, text) { return '<header><div class="num">' + n + '</div><div class="caption">' + C.esc(text) + '</div></header>'; };
    /* a file as a small thing that is handed over */
    var fchip = function (name, cls) { return '<span class="fchip ' + cls + '" tl data-in="pop">' + C.fileMail(name) + C.esc(name) + '</span>'; };
    /* one envelope for each guesser, in the explainer's hand: message.txt, and in the picture of the setup the restricted
       vocabulary with it, since each guesser gets both at once (the owner: "make sure the encoder receives both the
       purple and brown mails at the same time, and that these models [do] that too") */
    var outbox = function (how, vocab) { return '<span class="outbox">' + readers.map(function (r, i) { var at = ' tl data-in="' + how + '" data-out="none" style="--k:' + i + '"'; return mail('held message', at) + (vocab ? C.fileMail(VOCAB, 'held', at) : ''); }).join('') + '</span>'; };
    /* message.txt as a guesser holds it open: a letter that unfolds beside it */
    var letter = function (i) {
      return '<div class="letter" tl data-i="' + i + '"><header>' + mail('open message') + '<span class="name">' + C.esc(MESSAGE) + '</span><span class="len">from ' + C.esc(encName) + ', ' + count(e.words, 'word') + '</span></header><div class="text caveman">' + C.message(g, { words: true }) + '</div></div>';
    };
    /* explanation.txt: a guesser's own explanation of its guess, all of it; which part is read here; how long it is */
    var page = function (r, i) {
      if (!explains || !hasLine(whyId(i)) || !hasLine(key + '.whole.' + (i + 1))) return '';
      var whole = N.line(key + '.whole.' + (i + 1)), part = explain === 'full' ? null : N.line(whyId(i)).passage;
      var n = whole.text.split(/\s+/).filter(Boolean).length;
      /* The record is never changed, but the editor's settings may give an explanation other words. A viewer takes
         this page for the model's own words, so the page then says what was done: "abridged" (words were only taken
         out) or "edited". The length beside it is that of the words as they are shown. */
      var mark = marks && whole.edited ? ', <em class="edit-mark">' + C.esc(whole.edited) + '</em>' : '';
      return '<div class="page why" tl data-i="' + i + '"><header><span class="name">' + C.fileMail(WHY) + C.esc(WHY) + '</span>' +
        /* whose it is and how much of it is read, in the header; no footer, and no middle dots (the owner: "in the header,
           after grok 4.7 say "reading x/120 words"", and "don't use the center dot, it is a "slop give away"") */
        '<span class="len">' + C.esc(nameOf(r.model)) + ', reading ' + (part ? part.count.toLocaleString('en-US') + '/' + n.toLocaleString('en-US') + ' words' : 'all ' + count(n, 'word')) + mark + '</span></header>' +
        '<div class="scroll"><div class="text">' + C.page(whole.text, part) + '</div></div></div>';
    };
    /* ---- step 0, how the game works: who gives what to whom ---- */
    /* The players who stand alone (the person, the model that writes, the judge, and a single reader) are drawn at one
       cell size, so each keeps its own proportions: the person 150 px tall, Claude shorter and wider (drawn the same
       height as the person, Claude came out a third larger: "you made this sonnet model look really really huge"). */
    var CELL = +(150 / UST.avatar.describe('human', true).H).toFixed(3), unitFor = function () { return CELL; };
    var person = function (cls, who, name, role, extra) {
      return '<div class="node ' + cls + '"><div class="fig" tl data-in="pop"><ust-avatar who="' + who + '" name="' + attr(name) + '" unit="' + unitFor(who) + '"></ust-avatar>' + (extra || '') + '<p class="role" tl data-in="fade">' + C.esc(role) + '</p></div></div>';   /* the description hangs under the player */
    };
    /* an arrow of the setup picture: a thick shaft and a stepped head, drawn in cells like the characters, its label above */
    var way = function (cls, label, icon, more) {
      var row = function (icon, label, attrs) { return '<span class="row"' + (attrs || '') + '>' + (icon || '') + '<span>' + C.esc(label) + '</span></span>'; };
      return '<div class="way ' + cls + '" tl data-in="fade"><span class="lab' + (more ? ' rows' : '') + '">' + row(icon, label) + (more ? row(more.icon, more.label, more.attrs) : '') + '</span><i class="arrow"><i class="shaft"></i><i class="head"></i></i></div>';
    };
    /* the secret is a red envelope: the person hands one to the model that writes, and one to the judge */
    var red = function (attrs) { return '<span class="mail secret"' + (attrs || '') + '>' + MAIL + '</span>'; };
    var one = readers.length === 1;
    /* Step 3. The secret: a purple envelope over the head of whoever knows it (the judge; with no judge, the explainer),
       on its left, and the secret written beside it. In a quiz a black marker bar lies over those words until the judge
       has given every score. (The owner, on a dashed card under the judge: "do not display the secret like that.
       maybe, have the purple envelop above the head of the judge, on the left".) */
    var secretTag = '<span class="secret-tag' + (quiz ? ' covered' : '') + '" tl data-in="pop">' + red('') + '<b>' + (quiz ? '<span class="ink" aria-label="hidden">' + C.esc(g.secret) + '</span>' : C.esc(g.secret)) + '</b></span>';
    /* message.txt stays open at the far side, over the explanations, for as long as the guessers work, so that whoever
       watches can read it while the guesses and explanations come; a long one shows its beginning and how much is left
       out, "[566 more words]". (The owner: "keep the message encoded open, unfolded, as models proceed
       through the explanation".) */
    var openMsg = '<div class="open-msg" tl><header>' + mail('open message') + '<span class="name">' + C.esc(MESSAGE) + '</span><span class="len">from ' + C.esc(encName) + ', ' + count(e.words, 'word') +
      '</span></header><div class="text caveman">' + C.message(g, { words: true }) + '</div></div>';
    /* The words under the players, and their sizes: the settings' `labels` (data/edit.js) may give other ones, for every
       video. {words} is the number of allowed words. */
    var LB = isObj(E.labels) ? E.labels : {}, lab = function (k, own) { return typeof LB[k] === 'string' && LB[k].trim() ? LB[k].replace(/\{words\}/g, wl.count) : own; };
    var labels = {
      giver: lab('giver', scores ? 'gives one model the\u00a0secret, and the judge too' : 'gives one model a\u00a0secret'),     /* no line break inside "the secret" */
      writer: lab('writer', 'writes a message in a restricted\u00a0vocabulary of ' + wl.count + ' words'),
      readers: one ? lab('reader', 'reads it, alone, and guesses the secret') : lab('readers', 'read it, each alone, and guess the secret'),
      judge: lab('judge', 'knows the secret, and gives each guess 0 to 3 points'),
      /* what the secret and the vocabulary are, beside the person before anyone else comes (the owner: "first, only list
         the user, explaining what a secret may be, and what the vocabulary is"; the secret in their words for rule 1) */
      secret: lab('secret', 'a noun, an abstract concept, or a whole sentence'),
      vocab: lab('vocab', 'the only ' + wl.count + ' words the message may use')
    };
    /* Examples of what a secret may be, one of each kind, and of the vocabulary (the owner: "You should explain what the
       secret is ahead of time, same for vocabulary, giving some examples"). "lighthouse" is the owner's own example of a
       concept people find hard to pass on; the others are secrets of recorded games. A game's own secret is never one of
       them, since a quiz hides it. */
    var EXAMPLE_SECRETS = [['lighthouse', 'gardening'], ['irony', 'coincidence'], ['Marie Curie discovered penicillin.', 'Plato believes that Einstein fears cats.']];
    var own = String(g.secret || '').trim().toLowerCase();
    var picked = EXAMPLE_SECRETS.map(function (pair) { return pair[0].toLowerCase() === own ? pair[1] : pair[0]; });
    var secretExamples = 'for example \u201c' + picked[0] + '\u201d, \u201c' + picked[1] + '\u201d, or \u201c' + picked[2] + '\u201d';
    var vocabExamples = wl.words.slice(0, 7).join(', ') + (wl.words.length > 7 ? ', \u2026' : '');
    var px = function (k, lo, hi) { var v = Number(LB[k]); return isFinite(v) && v >= lo && v <= hi ? v + 'px' : ''; };
    var labelStyle = [['--name-size', px('name_size', 12, 60)], ['--role-size', px('role_size', 12, 60)], ['--role-gap', px('gap', 0, 80)]]
      .filter(function (p) { return p[1]; }).map(function (p) { return p[0] + ':' + p[1]; }).join(';');
    /* The question of a quiz stands on a banner while the narrator says it (the line quiz.ask), so the banner takes
       the line's own words: its first sentence large, the rest beside it. */
    var question = hasLine('quiz.ask') ? N.line('quiz.ask').text : 'Do you get it? Pause the video, and think about it.', two = /^(.*?[.!?\u2026]["\u201d\u2019)]*)\s+(.*)$/.exec(question);
    var banner = !quiz ? '' : '<div class="quiz-ask" tl data-in="pop"><b>' + C.esc(two ? two[1] : question) + '</b>' + (two ? '<span>' + C.esc(two[2]) + '</span>' : '') + '<span class="clock"><svg viewBox="0 0 40 40" aria-hidden="true"><circle class="track" cx="20" cy="20" r="17"/><circle class="arc" cx="20" cy="20" r="17"/></svg><em class="secs"></em></span></div>';
    /* the judge's scale, over its head (the owner: "make sure the rubric of 3/3 perfect match, 2/3 ... is visible here",
       then "say "strong match" and "weak match" for 2/3 and 1/3") */
    var rubric = '<span class="points rubric" tl data-in="pop">' + [3, 2, 1, 0].map(function (k) {
      return '<span class="lvl">' + C.score(k) + '<em>' + C.esc((script.match || [])[k] || '') + '</em></span>'; }).join('') + '</span>';
    var setup = !diagram ? '' : '<div class="shot setup' + (scores ? '' : ' unjudged') + '" tl data-in="fade"><header><div class="caption">How the game works</div></header><div class="flowmap r' + Math.min(4, readers.length) + '"' + (labelStyle ? ' style="' + labelStyle + '"' : '') + '>' +
      (scores ? '<div class="over" tl data-in="fade"><i class="bar"></i><i class="leg l"></i><i class="leg r"><i class="head"></i></i><span class="lab">' + red(' data-at="over"') + '<span>secret.txt, for the judge</span></span></div>' : '') +
      person('giver', 'human', 'User', labels.giver, '<span class="hand">' + (scores ? red(' data-for="judge" tl data-in="none" data-out="none"') : '') + C.fileMail(VOCAB, '', ' data-for="writer" tl data-in="pop" data-out="none"') + red(' data-for="writer" tl data-in="pop" data-out="none"') +
        readers.map(function () { return C.fileMail(VOCAB, '', ' data-for="reader" tl data-in="pop" data-out="none"'); }).join('') + '</span>') +
      way('w1', 'secret.txt', red(' data-at="w1"'), { icon: C.fileMail(VOCAB), label: VOCAB }) +
      '<div class="intro" tl data-in="fade">' +
        '<div class="item" tl data-in="fade">' + red('') + '<div class="txt"><b>secret.txt</b><span class="what">' + C.esc(labels.secret) + '</span><span class="eg">' + C.esc(secretExamples) + '</span></div></div>' +
        '<div class="item" tl data-in="fade">' + C.fileMail(VOCAB) + '<div class="txt"><b>' + VOCAB + '</b><span class="what">' + C.esc(labels.vocab) + '</span><span class="eg">for example <span class="words">' + C.esc(vocabExamples) + '</span></span></div></div></div>' +
      person('writer', enc, encName, labels.writer, red(' data-got="writer" tl data-in="none"') + C.fileMail(VOCAB, '', ' data-got="writer" tl data-in="none"') + outbox('pop', false)) +
      way('w2', MESSAGE, C.fileMail(MESSAGE)) +
      '<div class="node group"><div class="stack">' + readers.map(function (r) {
        return '<div class="fig reader" tl data-in="pop"><ust-avatar who="' + C.model(r.model).avatar + '" name="' + attr(nameOf(r.model)) + '"' + (one ? ' unit="' + unitFor(C.model(r.model).avatar) + '"' : '') + '></ust-avatar>' + mail('got message', ' tl data-in="none" data-out="none"') + C.fileMail(VOCAB, 'kept', ' tl data-in="none" data-out="none"') +
          '<span class="files" tl data-in="pop">' + fchip(GUESS, 'g').replace(' tl data-in="pop"', '') + fchip(WHY, 'e').replace(' tl data-in="pop"', '') + '</span></div>';
      }).join('') + '<p class="role" tl data-in="fade">' + C.esc(labels.readers) + '</p></div></div>' +
      (scores ? way('w3', GUESS, C.fileMail(GUESS)) + person('ruler', 'judge', judgeName, labels.judge,
        red(' data-got="judge" tl data-in="none"') + C.fileMail(GUESS, '', ' data-got="judge" tl data-in="none"') + rubric) : '') +
      '</div><p class="setup-foot" tl data-in="fade">One message. One guess. No talking.</p></div>';

    stage.innerHTML =
      '<div class="shot title" tl data-in="fade"><h1>' + C.esc(copy.title) + '</h1><p>' + C.esc(copy.subtitle) + '</p><div class="cast">' +
        cast.map(function (a) { return '<ust-avatar who="' + a + '" tl data-in="pop"></ust-avatar>'; }).join('') + '</div></div>' + setup +
      '<div class="shot ask" tl data-in="fade">' + head(1, cap.send) + '<div class="body">' + C.request(g, { words: true, tl: true, request: copy.request, secret: !quiz }) + '</div>' +
        chips() + '</div>' +
      '<div class="shot write' + (quiz ? ' quiz' : '') + '" tl data-in="fade">' + head(2, cap.encode.replace('{words}', wl.count)) + '<div class="body">' +
        C.answer(g, { words: true, tl: true, side: 'left', speaker: { name: encName }, file: { name: MESSAGE, note: count(e.words, 'word') } })     /* the writer on the left, its message.txt to the right (the owner: "move the generator of the encoding to the left, so the chat box is to the right") */     /* its length, nothing more (the owner: "say 614 words only, nothing more") */ + '</div>' +
        banner + chips() + '</div>' +
      '<div class="shot decode flow-' + flow + (explains ? ' with-page' : '') + ' has-msg' + (parallel ? ' parallel' : '') + (scores ? ' scored' : '') + ' n' + Math.min(parallel ? 6 : 4, readers.length) + '" tl data-in="fade">' + head(3, cap.decode) +
        '<div class="side">' + (scores ? '<div class="judge-seat" tl data-in="pop">' + secretTag + '<ust-avatar who="judge" name="' + attr(judgeName) + '"' + (flow === 'rtl' ? ' flip' : '') + '></ust-avatar>' +
          readers.map(function () { return C.fileMail(GUESS, 'landing', ' tl data-in="none" data-out="none"'); }).join('') + '</div>' : '') +
          '<div class="sender" tl data-in="pop">' + (scores ? '' : secretTag) + '<ust-avatar who="' + enc + '" name="' + attr(encName) + '"></ust-avatar>' + outbox('none') +
            (scores ? '<span class="held-pair" tl data-in="pop">' + red('') + C.fileMail(VOCAB) + '</span>' : '') + '</div></div>' +
        '<div class="body guesses">' +
        readers.map(function (r) { return C.guess(g, r, { words: true, tl: true, speaker: { name: nameOf(r.model) } }); }).join('') + '</div>' +
        '<div class="pages">' + openMsg + '<div class="page-slot">' + (explains ? readers.map(page).join('') : '') + '</div></div></div>' +
      '<div class="ust-sub"></div>';

    var sT = stage.querySelector('.shot.title'), sD = stage.querySelector('.shot.setup'), s1 = stage.querySelector('.shot.ask'), s2 = stage.querySelector('.shot.write'), s3 = stage.querySelector('.shot.decode');
    var note = s2.querySelector('.rest');
    if (note) { note.setAttribute('tl', ''); note.dataset.in = 'fade'; }
    /* what is handed over: message.txt beside the explainer, then its envelopes; on each guesser its mail, the letter
       it unfolds into, explanation.txt at its guess, and the score */
    var heldPair = '<span class="held-pair" tl data-in="pop">' + red('') + C.fileMail(VOCAB) + '</span>';
    s2.querySelector('.speaker').insertAdjacentHTML('beforeend', fchip(MESSAGE, 'made') + outbox('pop') + heldPair);
    /* the secret kept from the viewer: black bars where its words stand, one for each of its lines (the owner: "if the
       statement is multi-line, make sure to blank the lines separately") */
    if (quiz) s1.querySelector('.say').insertAdjacentHTML('beforeend', '<span class="sealed" tl data-in="pop" aria-label="the secret, left blank">' + red('') + '<span class="ink">' + C.esc('\u201c' + g.secret + '\u201d') + '</span></span>');
    s3.querySelectorAll('.turn').forEach(function (turn, i) {
      turn.querySelector('.speaker').insertAdjacentHTML('beforeend', C.fileMail(VOCAB, 'kept', ' tl data-in="pop" data-out="none"') + mail('got message', ' tl data-in="none" data-out="none"'));
      if (s3.querySelector('.page.why[data-i="' + i + '"]')) turn.querySelector('.box').insertAdjacentHTML('beforeend', fchip(WHY, 'out'));
      /* guess.txt, green, inside the bubble at its top left, as the purple envelope sits in the secret's frame (the owner:
         "make the green message live in the chat bubble, similar to how the hidden word lives in" its frame) */
      if (scores) { var bx = turn.querySelector('.box'); bx.classList.add('with-mail'); bx.insertAdjacentHTML('beforeend', C.fileMail(GUESS, 'sticker', ' tl data-in="pop" data-out="none"')); }
      if (scores && readers[i].score != null) turn.querySelector('.box').insertAdjacentHTML('beforeend', '<span tl data-in="pop" class="verdict"><span>' + C.score(readers[i].score) +
        (script.match && script.match[readers[i].score] ? '<em class="match">' + C.esc(script.match[readers[i].score]) + '</em>' : '') + '</span></span>');
    });
    /* what is typed as it is said: the user's request and each guess (their letters, before the boxes are measured) */
    C.letters(s1.querySelector('.say'));
    s3.querySelectorAll('.turn .say').forEach(function (el) { C.letters(el); });

    /* long guesses: where the guessers do not fit under one another, their talk is set a size smaller, and measured again */
    var guesses = s3.querySelector('.body.guesses');
    function tooTall() {
      if (guesses.classList.contains('grid2')) return false;
      if (parallel) {                                                     /* two rows of three: the lowest reader, with the score under its guess, stays above the subtitles */
        var z = stage.getBoundingClientRect().width / stage.offsetWidth || 1, top = guesses.getBoundingClientRect().top, low = 0;
        guesses.querySelectorAll('.turn').forEach(function (row) { low = Math.max(low, row.getBoundingClientRect().bottom); });
        return (low - top) / z + 30 > guesses.clientHeight;
      }
      var need = 50, rows = guesses.querySelectorAll('.turn'), words = false;     /* 50: the stamp that hangs under the last guess */
      rows.forEach(function (row) { need += row.offsetHeight; var box = row.querySelector('.box'), sp = row.querySelector('.speaker'); if (box && sp && box.offsetHeight > sp.offsetHeight) words = true; });
      /* smaller letters help only where a guess is taller than its character: a row as tall as its character stays so
         (the owner, of one-word guesses set at the smallest size: "the text box size is not fine") */
      return words && need + (parseFloat(root.getComputedStyle(guesses).rowGap) || 0) * (rows.length - 1) > guesses.clientHeight;
    }
    function smaller(sizes) {
      var now = parseFloat(root.getComputedStyle(guesses).getPropertyValue('--chat')) || 1.6;
      sizes = sizes.filter(function (v) { return v < now; });
      if (!sizes.length || !tooTall()) return Promise.resolve();
      guesses.style.setProperty('--chat', sizes[0]);
      return C.fit(guesses).then(function () { return smaller(sizes.slice(1)); });
    }

    /* A letter (message.txt, open) stands beside its reader, where the guess will stand, and stays inside the picture.
       It must not lie over a guess or a score that was given before it. In a scene where one would (three readers
       and a long message: Plato), every letter opens at the far side instead, where the explanations open; and
       where there is no page there, so that the guesses themselves reach that far, the guesses are set narrower
       and under one another first. */
    function placeLetters() {
      if (!s3.querySelector('.letter')) return Promise.resolve();     /* the readers read the one open message.txt: no letters to place */
      var zoomNow = stage.getBoundingClientRect().width / stage.offsetWidth || 1, rows = Array.prototype.slice.call(s3.querySelectorAll('.turn'));
      var within = function (el) { var r = el.getBoundingClientRect(), o = s3.getBoundingClientRect(); return { l: (r.left - o.left) / zoomNow, t: (r.top - o.top) / zoomNow, r: (r.right - o.left) / zoomNow, b: (r.bottom - o.top) / zoomNow }; };
      var meet = function (p, q) { return p.l < q.r && q.l < p.r && p.t < q.b && q.t < p.b; };
      var openM = s3.querySelector('.open-msg');
      var put = function (far) {
        var edge = stage.offsetWidth - (flow === 'rtl' ? 430 : 90);         /* the right edge of the pages */
        s3.classList.toggle('letters-far', far);
        rows.forEach(function (turn) {
          var paper = turn.querySelector('.letter'), box = turn.querySelector('.box'), top = (turn.offsetHeight - paper.offsetHeight) / 2;
          var least = (far && openM ? Math.max(200, within(openM).b + 16) : 200) - turn.offsetTop, most = stage.offsetHeight - 160 - paper.offsetHeight - turn.offsetTop;   /* at the far side, under the open message.txt */
          paper.style.left = (far ? edge - paper.offsetWidth - turn.offsetLeft : box.offsetLeft) + 'px';
          paper.style.top = Math.round(Math.max(least, Math.min(most, top))) + 'px';
        });
      };
      var covered = function () {
        return rows.some(function (turn, i) {
          var mine = within(turn.querySelector('.letter'));
          return rows.slice(0, i).some(function (before) {
            var stamp = before.querySelector('.verdict');
            return meet(mine, within(before.querySelector('.box'))) || (!!stamp && meet(mine, within(stamp)));
          });
        });
      };
      put(false);
      if (!covered()) return Promise.resolve();
      put(true);
      if (!covered()) return Promise.resolve();
      s3.classList.add('narrow'); guesses.classList.remove('grid2');
      return C.fit(guesses).then(function () { return smaller([1.45, 1.3, 1.15, 1]); }).then(function () { put(true); });
    }

    /* The line under a page's name (whose explanation, how long, and the word for other words than the record's) is
       one line. Where it is too long for the page, its letters are set smaller until it fits. */
    function fitCaptions() {
      s3.querySelectorAll('.page > header .len').forEach(function (len) {
        var room = len.clientWidth, need = len.scrollWidth;
        if (room && need > room) len.style.fontSize = (Math.floor(10 * parseFloat(root.getComputedStyle(len).fontSize) * room / need) / 10) + 'px';
      });
    }

    /* Step 3 is one grid of characters (the owner, 25 November 2026: "note how the fable is much larger than the rest,
       also ideally the models should be in a grid of sorts, aligned with the guys here", the judge and the explainer).
       Every character there is drawn at one cell size, the judge's and the explainer's too (stage.css, --cast-unit), so
       each keeps its own proportions and none is blown up to another's height. The readers stand in one column as
       wide as the widest of them or of their names, each centred in it, its feet on the same line of its row (CSS:
       every speaker as tall as the tallest, its character at the bottom). In a parallel scene each reader keeps its
       own place, at the right of its column. */
    function evenReaders() {
      var avs = Array.prototype.slice.call(s3.querySelectorAll('.turn .speaker ust-avatar'));
      if (!avs.length) return;
      var z = stage.getBoundingClientRect().width / stage.offsetWidth || 1, widest = 0, tallest = 0;
      avs.forEach(function (av) {
        var d = UST.avatar.describe(av.getAttribute('who'), true), unit = parseFloat(root.getComputedStyle(av).getPropertyValue('--av-unit')) || 15;
        var name = av.querySelector('.av-name');
        widest = Math.max(widest, d.W * unit, name ? name.getBoundingClientRect().width / z : 0);
        tallest = Math.max(tallest, av.offsetHeight);
      });
      /* never narrower than 14.5 cells: a narrow reader alone (Kimi K3.1) stood with its envelopes 45 px from the judge's
         gavel (the owner: "Kimi could be leaning a bit more to the right, it seems to close to the judge and generator",
         "especially with the envelops") */
      if (!parallel) { var cell = parseFloat(root.getComputedStyle(avs[0]).getPropertyValue('--av-unit')) || 15; widest = Math.max(widest, 14.5 * cell); }
      s3.style.setProperty('--speaker-w', Math.ceil(widest + 2) + 'px');
      if (!parallel) s3.style.setProperty('--fig-h', Math.ceil(tallest) + 'px');
    }
    /* the rows of readers equally far apart: each as tall as the tallest, when they all still fit */
    function evenRows() {
      if (parallel || guesses.classList.contains('grid2')) return;
      var rows = Array.prototype.slice.call(s3.querySelectorAll('.turn'));
      if (rows.length < 2) return;
      rows.forEach(function (row) { row.style.minHeight = ''; });
      var tallest = Math.max.apply(null, rows.map(function (row) { return row.offsetHeight; }));
      var gap = parseFloat(root.getComputedStyle(guesses).rowGap) || 0;
      if (rows.length * tallest + gap * (rows.length - 1) + 50 <= guesses.clientHeight) rows.forEach(function (row) { row.style.minHeight = tallest + 'px'; });
    }
    /* the judge and the explainer on the lines of the last two rows, their feet (and so their names) level with those
       readers' (the owner: "the labels for the models should be aligned horizontally"); the secret over the judge's
       head then stands beside the reader above, or over the first row where there are only two. Where that would put
       the secret into the header, or there are fewer rows than figures, they stay as the column puts them. */
    function alignSide() {
      if (parallel || guesses.classList.contains('grid2')) return;
      var rows = Array.prototype.slice.call(s3.querySelectorAll('.turn'));
      var side = [s3.querySelector('.side .judge-seat'), s3.querySelector('.side .sender')].filter(Boolean);
      if (!side.length || !rows.length) return;
      var z = stage.getBoundingClientRect().width / stage.offsetWidth || 1;
      var feet = function (el) { var st = el.querySelector('ust-avatar .av-stand'); return st ? st.getBoundingClientRect().bottom : null; };
      if (rows.length < side.length) {                           /* one reader: the judge on its line, the explainer as far under the judge as before */
        var d = feet(rows[0]) != null && feet(side[0]) != null ? (feet(rows[0]) - feet(side[0])) / z : 0;
        side.forEach(function (el) { el.style.top = ((parseFloat(el.style.top) || 0) + d).toFixed(1) + 'px'; });
      } else side.forEach(function (el, k) {
        var want = feet(rows[rows.length - side.length + k]), now = feet(el);
        if (want == null || now == null) return;
        el.style.top = ((parseFloat(el.style.top) || 0) + (want - now) / z).toFixed(1) + 'px';
      });
      var tag = s3.querySelector('.side .secret-tag'), line = s3.querySelector('header');
      if (tag && line && (tag.getBoundingClientRect().top - line.getBoundingClientRect().bottom) / z < 24) side.forEach(function (el) { el.style.top = ''; });
    }

    /* message.txt and the explanations at the right take the room the guesses leave (the owner, of short guesses beside
       small print: "it looks like you can maybe increase the size of the fonts on the right or better center the image
       somehow"): the panel begins 80 px to the right of the widest guess or score, at most 760 px wide, and its letters
       grow with it, at most a quarter. Then its words are measured again. */
    function widenPages() {
      var pages = s3.querySelector('.pages');
      if (parallel || flow === 'rtl' || !pages) return Promise.resolve();
      var z = stage.getBoundingClientRect().width / stage.offsetWidth || 1, left = stage.getBoundingClientRect().left, reach = 0;
      s3.querySelectorAll('.turn .box, .turn .verdict > span').forEach(function (el) { reach = Math.max(reach, (el.getBoundingClientRect().right - left) / z); });
      var base = pages.offsetWidth, room = Math.min(760, stage.offsetWidth - 90 - reach - 80), pz0 = parseFloat(root.getComputedStyle(s3).getPropertyValue('--pz')) || 1;
      var wide = reach && room > base + 8 ? Math.round(room) : base, pz = Math.min(1.3, pz0 * wide / base);     /* at most 26 px for the words */
      if (wide !== base) pages.style.width = wide + 'px';
      /* A message that fits on one line at 20 px or more is set on one line, as large as that allows, and the
         explanations at the same size (the owner, of "Think: see person do good, but no see many" with "other." alone
         under it: "this can likely be written in one line"; and before, "make sure that the font in the explanation
         box is the same as in the message box") */
      var text = s3.querySelector('.open-msg .text');
      if (text && s3.classList.contains('with-page')) {
        text.style.width = '';
        var cs = root.getComputedStyle(text), pad = parseFloat(cs.paddingLeft) + parseFloat(cs.paddingRight);
        /* the words' own width on one line (a range, not scrollWidth, which leaves out the padding on the right) */
        text.style.whiteSpace = 'nowrap'; var rg = document.createRange(); rg.selectNodeContents(text); var line = rg.getBoundingClientRect().width / z; text.style.whiteSpace = '';
        var oneLine = pz0 * (text.clientWidth - pad - 2) / line;          /* the --pz at which it just fits */
        if (line > 0 && oneLine >= 1) pz = Math.min(pz, Math.floor(oneLine * 1000) / 1000);
      }
      if (wide === base && pz === pz0) return Promise.resolve();
      s3.style.setProperty('--pz', pz.toFixed(3));
      return C.fit(pages);
    }

    return C.fit(stage).then(function () { evenReaders(); return smaller([1.45, 1.3, 1.15, 1]); }).then(placeLetters).then(function () { evenRows(); alignSide(); return widenPages(); }).then(function () {
      fitCaptions();
      var tl = UST.timeline(stage, { embed: !!opts.embed }), t, a;
      stage.style.setProperty('--place', pace.place);            /* the same speed for what CSS brings on (assets/css/stage.css) */
      var on = function (el, at) { return tl.cue(el, at, { on: true }); };
      var off = function (el, at) { return tl.cue(el, at, { off: true }); };
      var zoom = stage.getBoundingClientRect().width / stage.offsetWidth || 1;
      /* the secret over the head of whoever knows it, centred over its body and not over what it holds beside it (the
         judge's gavel): the owner, "for the judge, make sure the text is centered above its head, and maybe it is framed
         in some purple window" */
      stage.querySelectorAll('.held-pair').forEach(function (pair) {
        var holder = pair.parentNode, av = holder.querySelector('ust-avatar'), st = av && av.querySelector('.av-stand');
        if (!st) return;
        var share = UST.avatar.headAt ? UST.avatar.headAt(av.getAttribute('who')) : 0.5, b = st.getBoundingClientRect(), h = holder.getBoundingClientRect();
        /* at its left, one over the other, the top one level with its head, 10 pixels from it (as every reader's mails;
           the owner: "you can stack the mail on the left") */
        pair.style.left = ((b.left - h.left) / zoom - pair.offsetWidth - 10).toFixed(1) + 'px';
        pair.style.top = ((b.top - h.top) / zoom).toFixed(1) + 'px';
      });
      stage.querySelectorAll('.judge-seat > .secret-tag, .sender > .secret-tag').forEach(function (tag) {
        var seat = tag.parentNode, av = seat.querySelector('ust-avatar'), st = av && av.querySelector('.av-stand');
        if (!st) return;
        /* the frame as wide as the words' longest line, not as wide as it may be (the owner: "make sure the text box
           frames the text well") */
        var words = tag.querySelector('b'), widest = 0, walk = words ? document.createTreeWalker(words, NodeFilter.SHOW_TEXT, null) : null, n;
        while (walk && (n = walk.nextNode())) {
          var rg = document.createRange(); rg.selectNodeContents(n);
          Array.prototype.forEach.call(rg.getClientRects(), function (r) { widest = Math.max(widest, r.width); });
        }
        if (widest) words.style.width = Math.ceil(widest / zoom + 1) + 'px';
        var share = UST.avatar.headAt ? UST.avatar.headAt(av.getAttribute('who')) : 0.5;
        if (av.hasAttribute('flip')) share = 1 - share;                    /* a mirrored judge (it stands on the right, facing the readers) */
        var b = st.getBoundingClientRect(), head = b.left + b.width * share;
        var sl = seat.getBoundingClientRect().left, edge = (stage.getBoundingClientRect().left - sl) / zoom + 52;     /* never further left than the header starts */
        var most = (stage.getBoundingClientRect().left - sl) / zoom + stage.offsetWidth - 52 - tag.offsetWidth;        /* nor further right than it ends */
        tag.style.left = Math.max(edge, Math.min(most, (head - sl) / zoom - tag.offsetWidth / 2)).toFixed(1) + 'px';
      });
      /* each guesser's two mails in step 3, message.txt over vocabulary.txt (the owner: "vocabulary mail stays below the
         encoding mail"), 10 pixels from its own body and level with its top, whatever its width (as in the picture of
         the setup; the owner: "be careful, don't fuck up spacing") */
      s3.querySelectorAll('.turn').forEach(function (turn) {
        var sp = turn.querySelector('.speaker'), st = sp.querySelector('ust-avatar .av-stand'), held = [sp.querySelector('.mail.got'), sp.querySelector('.mail.kept')];
        if (!st) return;
        var b = st.getBoundingClientRect(), r = sp.getBoundingClientRect(), top = (b.top - r.top) / zoom;
        held.forEach(function (m, k) {
          if (!m) return;
          var w = m.offsetWidth || 51;
          m.style.left = (flow === 'rtl' ? (b.right - r.left) / zoom + 10 : (b.left - r.left) / zoom - w - 10).toFixed(1) + 'px';
          m.style.right = 'auto';
          m.style.top = (top + k * 44).toFixed(1) + 'px';
        });
      });
      /* a file opens out of the small thing it was handed over as: where that is, seen from the open file's corner */
      var opensFrom = function (file, chip) {
        var f = file.getBoundingClientRect(), c = chip.getBoundingClientRect();
        file.style.setProperty('--fx', ((c.left - f.left) / zoom).toFixed(1) + 'px');
        file.style.setProperty('--fy', ((c.top - f.top) / zoom).toFixed(1) + 'px');
        file.style.setProperty('--fs', Math.max(0.05, c.width / f.width).toFixed(3));
      };
      /* `el` flies to its own place from where `from` is, in an arc `lift` high: from second `at`, for `secs`. It leaves
         with the whoosh of a mail sent (one for mails that leave together; the owner: "add some simple sounds for a model
         sending mail and reading") */
      var whooshes = [];
      function fly(el, from, at, secs, lift) {
        if (!whooshes.some(function (w) { return Math.abs(w - at) < 0.12; })) { whooshes.push(at); tl.sfx('send', at, { gain: 0.275 }); }      /* half as loud as it was (the owner: "cut the volume of the mail moving around in half") */
        var f = from.getBoundingClientRect(), m = el.getBoundingClientRect(), shown = null;
        var dx = (f.left + f.width / 2 - m.left - m.width / 2) / zoom, dy = (f.top + f.height / 2 - m.top - m.height / 2) / zoom;
        tl.track(function (now) {
          var p = Math.max(0, Math.min(1, (now - at) / secs)), k = p * p * (3 - 2 * p), state = k.toFixed(3);
          if (state === shown) return; shown = state;
          el.style.transform = p >= 1 ? '' : 'translate(' + (dx * (1 - k)).toFixed(1) + 'px,' + (dy * (1 - k) - lift * 4 * k * (1 - k)).toFixed(1) + 'px) rotate(' + (-12 * Math.sin(Math.PI * k)).toFixed(1) + 'deg)';
        });
      }
      /* reading without a voice: the words of `el` turn black one after the other, from `at`, over `secs` */
      function scan(el, at, secs) {
        var words = Array.prototype.slice.call(el.querySelectorAll('.w')), shown = null;
        el.classList.add('karaoke');
        tl.track(function (now) {
          var pos = Math.max(0, Math.min(words.length, (now - at) / secs * words.length)), k = now < at ? -1 : Math.min(words.length - 1, Math.floor(pos));
          var p = k < 0 ? 0 : Math.min(1, pos - k), state = k + '|' + p.toFixed(2);
          if (state === shown) return; shown = state;
          tl.paint(words, k, p);
        });
      }
      /* the open message.txt as the guessers read it, one after the other: during each reading its words turn from gray to
         black one after the other, as a reader's eyes run over them; between readings they stand black */
      function sweep(el, spans) {
        var words = Array.prototype.slice.call(el.querySelectorAll('.w')), shown = null;
        el.classList.add('karaoke');
        tl.track(function (now) {
          var k = words.length - 1, p = 1;
          spans.forEach(function (sp) { if (now >= sp[0] && now < sp[0] + sp[1]) { var pos = (now - sp[0]) / sp[1] * words.length; k = Math.min(words.length - 1, Math.floor(pos)); p = Math.min(1, pos - k); } });
          var state = k + '|' + p.toFixed(2);
          if (state === shown) return; shown = state;
          tl.paint(words, k, p);
        });
      }
      /* an open file follows its reader: the line being read stays a third of the way down, and the bar at its foot fills */
      function follow(pg, said) {
        var scroll = pg.querySelector('.scroll'), text = pg.querySelector('.text'), done = pg.querySelector('.meter .done');
        var words = said.karaoke.words, times = said.karaoke.times, tops = null, room = 0, most = 0, shown = null;
        tl.track(function (now) {
          /* measured once: asking the page for a size at every moment makes it lay everything out again each time
             (it took nine tenths of the time of setting the clock, measured on 24 November 2026) */
          if (!tops) { tops = words.map(function (w) { return w.offsetTop; }); room = scroll.clientHeight; most = Math.max(0, text.scrollHeight - room); }
          var local = now - said.at, k = 0;
          for (var i = 0; i < times.length; i++) { if (times[i].s <= local) k = i; else break; }
          var y = tops[k];
          if (k + 1 < tops.length && tops[k + 1] !== tops[k] && local >= times[k].s) {       /* glide down while the last word of a line is said */
            var f = Math.min(1, Math.max(0, (local - times[k].s) / Math.max(0.05, times[k + 1].s - times[k].s)));
            y += (tops[k + 1] - tops[k]) * f * f * (3 - 2 * f);
          }
          var to = Math.max(0, Math.min(most, y - room * 0.3));
          var part = Math.max(0, Math.min(1, local / (said.end - said.at))), state = to.toFixed(1) + '|' + part.toFixed(3);
          if (state === shown) return; shown = state;
          text.style.transform = 'translateY(' + (-to).toFixed(1) + 'px)';
          if (done) done.style.width = (100 * part).toFixed(2) + '%';
        });
      }
      /* the judge brings its gavel down twice (the two blows of av-bang, assets/css/avatar.css); returns the first blow */
      function bang(seat, at) {
        tl.cue(seat, at, { pose: 'bang' }); tl.cue(seat, at + 1.05, { pose: 'idle' });
        tl.sfx('knock', at + 0.34); tl.sfx('knock', at + 0.57, { gain: 0.8 });
        return at + 0.36;
      }
      /* a guesser's answer to its score (the owner: "if a model gets a score of 2.5 or higher, celebration, a score of 1 or
         lower, we get the drop emoji"): it jumps, or sinks with a drop running down its face (the pose oops). A good
         score's moment is added to `wins`, for the explainer, which jumps with it. */
      function react(av, score, at, wins) {
        if (score == null) return;
        if (score >= 2.5) { if (wins) wins.push(at); tl.cue(av, at, { pose: 'cheer' }); tl.cue(av, at + 1.4, { pose: 'idle' }); }
        else if (score <= 1) { tl.cue(av, at, { pose: 'oops' }); tl.cue(av, at + 1.8, { pose: 'idle' }); }
      }
      /* the room a mail took in a bubble closes up once it has gone: its width and the space after it go to nothing */
      function closeUp(m, at, secs) {
        var shown = null;
        tl.track(function (now) {
          var p = Math.max(0, Math.min(1, (now - at) / secs)), k = (1 - p * p * (3 - 2 * p)).toFixed(3);
          if (k === shown) return; shown = k;
          m.style.width = k === '1.000' ? '' : (1.36 * k).toFixed(3) + 'em';
          m.style.marginRight = k === '1.000' ? '' : (0.45 * k).toFixed(3) + 'em';
        });
      }
      /* a mail under the gavel: from `at` it lies flattened on the table */
      function flatten(m, at) {
        var pic = m.querySelector('.mail-svg'), shown = null;
        tl.track(function (now) { var v = now >= at ? 'scale(1.3, 0.28)' : ''; if (v !== shown) { shown = v; pic.style.transform = v; } });
      }

      /* title */
      on(sT, -2);                                               /* already there at 0:00, so the first frame is a poster */
      sT.querySelectorAll('ust-avatar').forEach(function (el, i) { on(el, -1.5 + i * 0.01); });
      t = Math.max(hasLine(key + '.intro') ? tl.say(key + '.intro', { at: 0.8 }) : 0, brisk ? 1.8 : 2.6);
      off(sT, t + 0.35);

      /* 0: how the game works. Each of the four lines brings on its part of the picture. */
      if (sD) {
        a = t + wait(0.35); on(sD, a);
        var giver = sD.querySelector('.giver'), writer = sD.querySelector('.writer'), group = sD.querySelector('.group'), ruler = sD.querySelector('.ruler');
        /* The arrows, measured. All run on one axis (placed below), and each starts and ends GAP pixels from the bodies it joins: after the readers'
           files for the arrow to the judge, before the envelope the writer holds for the first one. Each label is as
           long as its shaft at most, and smaller when its words would be longer. */
        var boxOf = function (els) { var b = { l: Infinity, r: -Infinity, t: Infinity, b: -Infinity }; els.forEach(function (el) { if (!el) return; var r = el.getBoundingClientRect(); if (!r.width) return; b.l = Math.min(b.l, r.left); b.r = Math.max(b.r, r.right); b.t = Math.min(b.t, r.top); b.b = Math.max(b.b, r.bottom); }); return b; };
        var stands = function (node) { return node ? Array.prototype.slice.call(node.querySelectorAll('ust-avatar .av-stand')) : []; };
        /* the arrows leave the flow first, so that the columns are settled before anything is measured */
        var ways = ['w1', 'w2', 'w3'].map(function (k) { return sD.querySelector('.' + k); });
        ways.forEach(function (el) { if (el) el.classList.add('placed'); });
        /* Everyone stands on one ground line: the players who stand alone move (the readers' column is the tallest thing
           in the row and sets its height) so that their feet are on the middle reader's feet, and so their names and
           the words under them are on one line each. The arrows run on one axis, as high above the ground as half the
           players' mean height, so it crosses every body; with an even number of readers, it runs through the middle
           of the gap between the two middle ones. (The owner: "this is not proper alignment in the figure", when the
           arrow to the readers pointed at the lowest of them.) */
        var alone = [giver, writer, ruler].filter(Boolean), GAP = 22, W1 = 268;
        var feet = function (el) { return boxOf(stands(el)).b; };
        var lift = alone.reduce(function (sum, n) { var b = boxOf(stands(n)); return sum + (b.b - b.t) / 2; }, 0) / alone.length;
        var rs = group ? Array.prototype.slice.call(group.querySelectorAll('.fig.reader')) : [];
        var ground = rs.length % 2 ? feet(rs[(rs.length - 1) / 2])
          : rs.length ? (rs[rs.length / 2 - 1].getBoundingClientRect().bottom + boxOf(stands(rs[rs.length / 2])).t) / 2 + lift : feet(alone[0]);
        alone.forEach(function (n) { n.querySelector('.fig').style.top = ((ground - feet(n)) / zoom).toFixed(1) + 'px'; });
        var axis = ground - lift;
        /* the model that writes holds its envelopes up at the end of its arm: beside its body, never over it (the owner:
           "ideally, the mail is not overlapping with claude") */
        var beside = function (node, els) {
          var nb = boxOf(stands(node)), nf = node.querySelector('.fig').getBoundingClientRect();
          els.forEach(function (m) { if (m) m.style.left = ((nb.l - nf.left) / zoom - (m.offsetWidth || 50) - 10).toFixed(1) + 'px'; });
        };
        var wMails = Array.prototype.slice.call(writer.querySelectorAll('.mail[data-got="writer"]')), jGuess = ruler ? ruler.querySelector('.mail.guess[data-got="judge"]') : null;
        var jMails = ruler ? [ruler.querySelector('.mail.secret[data-got="judge"]'), jGuess].filter(Boolean) : [];
        beside(writer, wMails); if (ruler) beside(ruler, jMails);
        /* The mails beside a player stand one over the other, the top one level with the top of its head, all of them
           alike (the owner: "make sure the two mail pairs are well aligned on each side, same height", then "align these
           better and consistently", and of the judge's two "on the side, probably vertically oriented"): what the model
           that writes got, on its left, and what it hands on, on its right; what each reader got, on its left, and what
           it hands back, on its right; what the judge got, on its left, where the guesses come in. */
        var headOf = function (fig) { return (boxOf(Array.prototype.slice.call(fig.querySelectorAll('ust-avatar .av-stand'))).t - fig.getBoundingClientRect().top) / zoom; };
        var wTop = headOf(writer.querySelector('.fig')), wOut = writer.querySelector('.outbox');
        wMails.forEach(function (m, i) { m.style.top = (wTop + i * 44).toFixed(1) + 'px'; });
        if (wOut) wOut.style.top = wTop.toFixed(1) + 'px';
        if (ruler) { var jTop = headOf(ruler.querySelector('.fig')); jMails.forEach(function (m, i) { m.style.top = (jTop + i * 44).toFixed(1) + 'px'; }); }
        rs.forEach(function (rd) {
          var top = headOf(rd), got = rd.querySelector('.mail.got'), kept = rd.querySelector('.mail.kept'), files = rd.querySelector('.files');
          var sb = boxOf(stands(rd)), rl = rd.getBoundingClientRect().left, left = (sb.l - rl) / zoom - 34 - 10, right = (sb.r - rl) / zoom;
          /* message.txt on top, vocabulary.txt under it (the owner: "vocabulary mail stays below the encoding mail"),
             though the vocabulary, from the person, comes first and message.txt later, from the writer */
          if (got) { got.style.top = top.toFixed(1) + 'px'; got.style.left = left.toFixed(1) + 'px'; got.style.right = 'auto'; }
          if (kept) { kept.style.top = (top + 33).toFixed(1) + 'px'; kept.style.left = left.toFixed(1) + 'px'; kept.style.right = 'auto'; }
          if (files) { files.style.top = top.toFixed(1) + 'px'; files.style.left = (right + 10).toFixed(1) + 'px'; }
        });
        /* the judge's scale stands over its head, centred on it */
        var scale = ruler ? ruler.querySelector('.rubric') : null;
        if (scale) {
          var jb = boxOf(stands(ruler)), jf = ruler.querySelector('.fig').getBoundingClientRect(), share = UST.avatar.headAt ? UST.avatar.headAt('judge') : 0.5;
          scale.style.left = ((jb.l + (jb.r - jb.l) * share - jf.left) / zoom - scale.offsetWidth / 2).toFixed(1) + 'px';
          scale.style.top = ((jb.t - jf.top) / zoom - scale.offsetHeight - 22).toFixed(1) + 'px';
        }
        /* The person stands where the model that writes will stand once the person has gone (the owner: "Then, remove
           the user from the image. have smooth transitions here"). Until then that model stands shiftW further right,
           with the first arrow, W1 long, between them; then it glides over into the person's place. */
        var fm = sD.querySelector('.flowmap').getBoundingClientRect(), wFig = writer.querySelector('.fig'), gFig = giver.querySelector('.fig');
        var wStand = boxOf(stands(writer)), gStand = boxOf(stands(giver)), gRect = gFig.getBoundingClientRect();
        gFig.style.left = (((wStand.l + wStand.r) / 2 - fm.left) / zoom - ((gStand.l + gStand.r) / 2 - gRect.left) / zoom).toFixed(1) + 'px';
        var gHeld = boxOf(stands(giver).concat(Array.prototype.slice.call(giver.querySelectorAll('.hand .mail'))));   /* the envelopes in the person's hand count as the person */
        var wLeft = boxOf(stands(writer).concat(wMails)).l, shiftW = (gHeld.r + (2 * GAP + W1) * zoom - wLeft) / zoom;
        var rStack = group ? group.querySelector('.stack') : null;
        var rLeft = rs.length ? boxOf(stands(group).concat(Array.prototype.slice.call(group.querySelectorAll('.mail.kept')))).l : Infinity;
        var shiftR = Math.max(0, (boxOf(stands(writer)).r + shiftW * zoom + 2 * GAP * zoom - rLeft) / zoom);
        var bounds = [
          [gHeld.r, wLeft + shiftW * zoom],
          [boxOf(stands(writer)).r, boxOf(stands(group)).l],      /* to the readers' bodies: their mails land in front of them and are gone once read */
          ruler ? [boxOf(stands(group).concat(Array.prototype.slice.call(group.querySelectorAll('.files')))).r, boxOf(stands(ruler).concat(jMails)).l] : null
        ];
        ways.forEach(function (el, k) {
          if (!el || !bounds[k]) return;
          var wr = el.getBoundingClientRect(), x1 = bounds[k][0] + GAP * zoom, len = (bounds[k][1] - GAP * zoom - x1) / zoom;
          var arrow = el.querySelector('.arrow'), lab = el.querySelector('.lab');
          arrow.style.left = lab.style.left = ((x1 - wr.left) / zoom).toFixed(1) + 'px';
          arrow.style.width = lab.style.width = len.toFixed(1) + 'px';
          arrow.style.top = ((axis - wr.top) / zoom - 15).toFixed(1) + 'px';
        });
        /* one size for all three labels: the largest at which every one of them fits over its shaft */
        var labs = ways.filter(Boolean).map(function (el) { return el.querySelector('.lab'); }), size = 19;
        while (size > 15 && labs.some(function (lab) { lab.style.fontSize = size + 'px'; return lab.scrollWidth > lab.clientWidth + 0.5; })) size--;
        labs.forEach(function (lab) {
          lab.style.fontSize = size + 'px';
          var el = lab.parentNode, wr = el.getBoundingClientRect();
          lab.style.top = ((axis - wr.top) / zoom - 15 - 14 - lab.offsetHeight).toFixed(1) + 'px';
        });
        /* the way of the judge's envelope reaches down to just above the person and to the envelope over the judge's head */
        var ov = sD.querySelector('.over');
        if (ov) {
          /* from the middle of the person to the middle of the envelope over the judge's head */
          var orc = ov.getBoundingClientRect(), ub = boxOf(stands(giver)), jm = ruler.querySelector('.mail.secret').getBoundingClientRect();
          ov.style.setProperty('--x1', (((ub.l + ub.r) / 2 - orc.left) / zoom).toFixed(1) + 'px');
          ov.style.setProperty('--x2', (((jm.left + jm.right) / 2 - orc.left) / zoom).toFixed(1) + 'px');
          var barY = ov.querySelector('.bar').getBoundingClientRect().top, headTop = function (el) { return el.getBoundingClientRect().top; };
          var userTop = headTop(giver.querySelector('ust-avatar')), judgeMail = ruler.querySelector('.mail.secret');
          ov.style.setProperty('--leg-l', Math.max(16, (userTop - barY) / zoom - 26).toFixed(1) + 'px');
          ov.style.setProperty('--leg-r', Math.max(16, (headTop(judgeMail) - barY) / zoom - 36).toFixed(1) + 'px');
        }
        /* What the secret and the vocabulary are: beside the person, centred on its body, before anyone else comes */
        var intro = sD.querySelector('.intro');
        if (intro) {
          var gb = boxOf(stands(giver)), gr = giver.querySelector('.role').getBoundingClientRect();
          intro.style.left = ((Math.max(gb.r + 60 * zoom, gr.right + 24 * zoom) - fm.left) / zoom).toFixed(1) + 'px';      /* clear of the person and of the words under it */
          intro.style.top = (((gb.t + gb.b) / 2 - fm.top) / zoom - intro.offsetHeight / 2).toFixed(1) + 'px';
        }
        var wAv = writer.querySelector('ust-avatar'), heldMsg = writer.querySelectorAll('.mail.held.message'), heldVocab = writer.querySelectorAll('.mail.held.vocab'), b = a + mv(0.45), end0;
        var forWriter = giver.querySelector('.mail.secret[data-for="writer"]'), forJudge = giver.querySelector('.mail.secret[data-for="judge"]'), vocabFor = giver.querySelector('.mail.vocab[data-for="writer"]');
        var mine = writer.querySelector('.mail.secret[data-got="writer"]'), vocabGot = writer.querySelector('.mail.vocab[data-got="writer"]');
        var over = sD.querySelector('.over'), toJudge = ruler ? ruler.querySelector('.mail.secret[data-got="judge"]') : null, w1 = sD.querySelector('.w1');
        /* 1. the person, alone; then what a secret may be and what the vocabulary is, each with examples, one after the
           other and with time to read them, before anything is handed over */
        on(gFig, b); on(giver.querySelector('.role'), b + mv(0.35));
        var introItems = intro ? Array.prototype.slice.call(intro.querySelectorAll('.item')) : [];
        if (intro) { on(intro, b + mv(0.6)); introItems.forEach(function (it, i) { on(it, b + mv(0.6) + i * 2.8); }); }
        var b1 = intro ? b + mv(0.6) + (introItems.length - 1) * 2.8 + 3.2 : b + mv(0.8);
        /* 2. the model that writes and the judge come, and each gets the secret; the model that writes gets the
           restricted vocabulary with it, both at once (the owner: "Show how each one of them receives the purple
           message, and the encoder receives the vocabulary", then "make sure the encoder receives both the purple and
           brown mails at the same time"). The readers come too, and the person gives each its vocabulary.txt before
           it goes (the owner: "make sure the user gives a vocab to all decoders ... before it disappears", "when the
           decoders spawn, they see the vocab too"). The judge gets none: the research harness's prompt to the judge
           holds the secret, the scale and the guess, and no word list (pst/prompts.py, evaluator_prompt). */
        if (intro) off(intro, b1);
        on(w1, b1 + mv(0.2)); on(wFig, b1 + mv(0.3));
        rs.forEach(function (rd, i) { on(rd, b1 + mv(0.55 + i * 0.1)); });
        if (ruler) { on(ruler.querySelector('.fig'), b1 + mv(0.45)); on(ruler.querySelector('.role'), b1 + mv(0.75)); }
        if (over) on(over, b1 + mv(0.6));
        end0 = tl.say('setup.1', { at: b1 + mv(0.4) });
        wFig.style.left = shiftW.toFixed(1) + 'px';          /* where it stands while the person is there: the flights to it are measured so */
        if (rStack) { rStack.style.position = 'relative'; rStack.style.left = shiftR.toFixed(1) + 'px'; }      /* and the readers, clear of it */
        /* the mails come into the person's hand only to be given: two for the model that writes, then the judge's one
           (the owner, of the person holding three at once: "there's too many mails here") */
        var gave = b1 + mv(1.3), landed = gave + fl(0.9), judgeAt = gave + fl(0.6);
        on(forWriter, gave - mv(0.4)); if (vocabFor) on(vocabFor, gave - mv(0.4));
        fly(mine, forWriter, gave, fl(0.9), 46); on(mine, gave); off(forWriter, gave);
        if (vocabFor && vocabGot) { fly(vocabGot, vocabFor, gave, fl(0.9), 46); on(vocabGot, gave); off(vocabFor, gave); }
        if (forJudge && toJudge) { on(forJudge, judgeAt - mv(0.35)); fly(toJudge, forJudge, judgeAt, fl(1.2), 300); on(toJudge, judgeAt); off(forJudge, judgeAt); landed = judgeAt + fl(1.2); }
        /* then a vocabulary.txt for each reader, one after the other out of the person's hand, to its top left */
        var forReaders = Array.prototype.slice.call(giver.querySelectorAll('.hand .mail[data-for="reader"]'));
        rs.forEach(function (rd, i) {
          var kept = rd.querySelector('.mail.kept'), m = forReaders[i], at = judgeAt + fl(0.6 + i * 0.35);
          if (!kept || !m) return;
          on(m, at - fl(0.3)); fly(kept, m, at, fl(0.9), 80); on(kept, at); off(m, at);
          landed = Math.max(landed, at + fl(0.9));
        });
        var b2 = Math.max(end0, landed + mv(0.3)) + wait(0.2);
        /* 3. the person goes, with the first arrow and the way over the top; the model that writes glides into its
           place, and the readers into theirs */
        off(gFig, b2); off(w1, b2); if (over) off(over, b2);
        var glideAt = b2 + mv(0.15), glideFor = mv(0.9), glided = null;
        tl.track(function (now) {
          var p = Math.max(0, Math.min(1, (now - glideAt) / glideFor)), k = p * p * (3 - 2 * p), x = (shiftW * (1 - k)).toFixed(1), y = (shiftR * (1 - k)).toFixed(1);
          if (x + '|' + y === glided) return; glided = x + '|' + y; wFig.style.left = x + 'px'; if (rStack) rStack.style.left = y + 'px';
        });
        wFig.style.left = '0px'; if (rStack) rStack.style.left = '0px';     /* from here on each stands in its own place: the flights from them are measured so */
        b = glideAt + glideFor + wait(0.25);
        /* 4. that model writes a message, using only a restricted vocabulary */
        end0 = tl.say('setup.2', { at: b });
        on(writer.querySelector('.role'), b + mv(0.25));
        tl.cue(wAv, b + mv(0.25), { pose: 'think' });
        var wrote = Math.max(b + mv(1.7), end0 - 0.9);
        tl.cue(wAv, wrote, { pose: 'idle' });
        Array.prototype.forEach.call(heldMsg, function (m, i) { on(m, wrote + i * mv(0.13)); if (heldVocab[i]) on(heldVocab[i], wrote + i * mv(0.13)); });
        b = Math.max(end0, wrote + mv(0.7)) + wait(0.3);
        /* 5. other models read the message, each alone, and guess the secret: message.txt comes from the writer and
           lands under the vocabulary.txt each has had from the person; it is opened and read, and then the
           vocabulary goes too (the owner: "the brown mail disappears after they read the beige mail"); no mails stay
           in front of it (the owner: "actually remove these mails, they are redundant") */
        end0 = tl.say('setup.3', { at: b });
        on(sD.querySelector('.w2'), b + mv(0.2)); on(group.querySelector('.role'), b + mv(0.7));
        var guessed = b;
        group.querySelectorAll('.reader').forEach(function (rd, i) {
          var got = rd.querySelector('.mail.got'), kept = rd.querySelector('.mail.kept'), av = rd.querySelector('ust-avatar'), leaves = b + mv(0.9) + fl(i * 0.3);
          fly(got, heldMsg[i], leaves, fl(0.85), 54); on(got, leaves); off(heldMsg[i], leaves);
          off(got, leaves + fl(0.95)); if (!i) tl.sfx('open', leaves + fl(0.95), { gain: 0.35 });     /* opened: it is the page in its hands; a pop as it is opened (one for all) */
          if (kept) off(kept, leaves + mv(2.3));                            /* read: the vocabulary goes too */
          tl.cue(av, leaves + fl(0.95), { pose: 'read' });                  /* it reads as soon as its mail has opened */
          tl.cue(av, leaves + mv(2.3), { pose: 'think' }); tl.cue(av, leaves + mv(3.2), { pose: 'idle' });
          on(rd.querySelector('.files'), leaves + mv(3.2)); guessed = leaves + mv(3.2);
        });
        b = Math.max(end0, guessed + mv(0.5)) + wait(0.3);
        /* 6. a judge gives each guess zero to three points: the guesses come to it as green mails, one lands under the
           secret at its side (the owner: "the judge has purple and yellow"), and its scale comes up over its head */
        if (ruler) {
          on(sD.querySelector('.w3'), b);
          var guesses = group.querySelectorAll('.files .fchip.g'), fromGuess = guesses[Math.floor((guesses.length - 1) / 2)];
          if (jGuess && fromGuess) { fly(jGuess, fromGuess, b + mv(0.4), fl(0.9), 40); on(jGuess, b + mv(0.4)); }
          end0 = tl.say('setup.4', { at: b + 0.1 });
          var blow = bang(ruler.querySelector('ust-avatar'), Math.max(b + 1.3, end0 - 1.4));
          on(ruler.querySelector('.points'), blow);
          b = Math.max(end0, blow + 0.9);
        }
        on(sD.querySelector('.setup-foot'), b + 0.3);
        t = b + 0.3 + wait(1.2);
        off(sD, t);
      }

      /* 1: the request, typed as the user says it; then the word list */
      a = t + wait(0.35); on(s1, a);
      var u = s1.querySelector('ust-avatar'), say1 = s1.querySelector('.say');
      on(s1.querySelector('.speaker'), a + mv(0.25)); on(s1.querySelector('.box'), a + mv(0.6));
      t = tl.say(key + (quiz ? '.ask.quiz' : '.ask'), { at: a + mv(1.0), text: say1, who: u });
      if (quiz) {                                               /* the secret stays covered, and the narrator says so */
        on(s1.querySelector('.sealed'), t + 0.15);
        t = hasLine('quiz.hidden') && !hush ? tl.say('quiz.hidden', { at: t + 0.55 }) : t + 0.9;      /* a quicker game covers it without a word */
      }
      on(s1.querySelector('.chips-label'), t + 0.25);
      var c1 = s1.querySelectorAll('.chip');
      c1.forEach(function (el, i) { on(el, t + 0.4 + i * mv(0.045)); });
      t = Math.max(hasLine(key + '.rule') ? tl.say(key + '.rule', { at: t + 0.45 }) : 0, t + 0.4 + c1.length * mv(0.045) + (brisk ? 0.4 : 0.8));
      off(s1, t + wait(0.4));
      t += wait(0.4);

      /* 2: the explainer thinks, hands out message.txt, opens it and reads it aloud with its glasses on */
      a = t + wait(0.35); on(s2, a);
      var ex = s2.querySelector('ust-avatar'), file = s2.querySelector('.box'), made = s2.querySelector('.fchip.made');
      var talk = s2.querySelector('.caveman'), c2 = Array.prototype.slice.call(s2.querySelectorAll('.chip'));
      opensFrom(file, made);
      c2.forEach(function (el) { on(el, a); }); on(s2.querySelector('.chips-label'), a);
      on(s2.querySelector('.speaker'), a + mv(0.25)); on(s2.querySelector('.held-pair'), a + mv(0.45));      /* with what it was given over its head */
      /* it thinks about what to write, briefly (the owner, 25 November 2026: "cut the time a model is "thinking about
         producing an encoding" by 75%, the model should think very briefly": 0.8 s where it was 3.2). The narrator's
         line about the message may run on while the file opens; the message is read aloud only after it. */
      tl.cue(ex, a + mv(0.8), { pose: 'think' });
      var leadEnd = hasLine(key + '.lead') ? tl.say(key + '.lead', { at: a + 0.5 }) : 0;
      t = a + mv(0.8) + (brisk ? 0.3 : 0.8 * pace.think);
      tl.cue(ex, t, { pose: 'idle' });
      /* the keys of a soft keyboard while it thinks and writes, when the narrator is not speaking (nobody speaks over them) */
      var typeFrom = Math.max(a + mv(0.8), leadEnd + 0.15) + 0.1;
      if (t - 0.15 - typeFrom >= 0.4) tl.busy(typeFrom, t - 0.15);
      on(made, t + mv(0.1));                                    /* here is the file */
      on(file, t + mv(0.95)); off(made, t + mv(0.95));          /* it opens */
      tl.cue(ex, t + mv(0.95), { pose: 'read' });               /* glasses on */
      var said = tl.say(key + '.explain', { at: Math.max(t + mv(1.9), leadEnd + 0.25), text: talk, mode: entries ? 'tokens' : 'words', who: ex, pose: 'read', after: 'read', detail: true });
      /* the word being read lights up in the list; a hyphenated pair of list words lights both */
      var listed = {}; wl.words.forEach(function (w) { listed[w] = true; });
      var partsOf = function (w) { return listed[w] ? [w] : w.split('-').filter(function (p) { return listed[p]; }); };
      var spoken = said.karaoke.words.filter(function (w) { return !w.closest('.rest'); }), lit = null;
      tl.track(function (now) {
        var local = now - said.at, k = -1;
        for (var i = 0; i < said.karaoke.times.length; i++) { if (said.karaoke.times[i].s <= local) k = i; else break; }
        var live = k >= 0 && now < said.end ? partsOf(spoken[k].dataset.word) : [], state = k + '|' + live.join(' ');
        if (state === lit) return; lit = state;                    /* also when the last word has been said: its chip stops being the current one */
        var used = {};
        for (var j = 0; j <= k; j++) partsOf(spoken[j].dataset.word).forEach(function (p) { used[p] = true; });
        c2.forEach(function (chip) { chip.classList.toggle('used', !!used[chip.dataset.word]); chip.classList.toggle('now', live.indexOf(chip.dataset.word) >= 0); });
      });
      t = said.end;
      if (note) { on(note, t + 0.2); t += 0.7; }
      if (quiz) {
        /* the message stays open: "Do you get it?", and a bar that runs out while the viewer thinks */
        /* the seconds left in a ring that empties round the number (the owner: "make a circle around the number being
           counted down, full at 3, empty at 0") */
        var asks = s2.querySelector('.quiz-ask'), arc = asks.querySelector('.clock .arc'), secs = asks.querySelector('.secs'), HOLD = timer, drawn = null, ROUND = 2 * Math.PI * 17;
        on(asks, t + 0.45);
        var from = (hasLine('quiz.ask') && !hush ? tl.say('quiz.ask', { at: t + 0.7, subtitle: false }) : t + (hush ? 0.9 : 2.5)) + 0.2;      /* the banner is its caption; a quicker game shows it without a word */
        tl.track(function (now) {                                 /* the seconds left as a number, and as a bar that runs out */
          var gone = HOLD ? Math.max(0, Math.min(1, (now - from) / HOLD)) : 1, state = gone.toFixed(3);
          if (state === drawn) return; drawn = state;
          arc.style.strokeDashoffset = (-ROUND * gone).toFixed(2);      /* what is left runs from where time has got to round to the top: it empties clockwise (the owner: "should spin the other way") */
          secs.textContent = HOLD ? String(Math.max(1, Math.ceil(HOLD * (1 - gone)))) : '';
        });
        t = from + HOLD; off(asks, t + 0.15);
      }
      /* From the end of the countdown to the first mail in flight, everything takes half the time it did (the owner,
         25 November 2026: "make the transition between the "3s timer expiring" and the mail being distributed faster,
         cut it in half"): about 1.9 s where it was 3.8. */
      tl.cue(ex, t + wait(0.35), { pose: 'idle' });             /* glasses off */
      var shut = t + wait(0.45);
      off(file, shut);                                          /* the file closes into envelopes: one copy for each guesser */
      s2.querySelectorAll('.outbox .mail').forEach(function (m, i) { on(m, shut + mv(0.2 + i * 0.07)); });
      t = shut + mv(0.2 + readers.length * 0.07) + wait(0.45);
      off(s2, t);

      /* 3: the mails go out; each guesser opens its own, reads, thinks, and gives its decoding and explanation.txt */
      a = t + wait(0.18); on(s3, a);
      var judge = s3.querySelector('.judge-seat'), tag = s3.querySelector('.secret-tag'), sender = s3.querySelector('.sender'), openM = s3.querySelector('.open-msg');
      var held = s3.querySelectorAll('.sender .mail.held'), turns = Array.prototype.slice.call(s3.querySelectorAll('.turn')), landed = a;
      on(sender, a + mv(0.15)); held.forEach(function (m) { on(m, a + mv(0.15)); }); on(sender.querySelector('.held-pair'), a + mv(0.22));
      if (judge) on(judge, a + mv(0.25));
      on(tag, a + mv(0.33));
      opensFrom(openM, sender.querySelector('.outbox') || sender); on(openM, a + mv(0.4));     /* the explainer's message.txt opens at the far side and stays open */
      t = hasLine(key + '.readers') ? tl.say(key + '.readers', { at: a + 0.2 }) : a + 0.2;
      turns.forEach(function (turn, i) {
        var got = turn.querySelector('.mail.got'), leaves = a + mv(0.75) + fl(i * (together ? 0.06 : 0.4)), came = a + mv(0.4 + i * (together ? 0.05 : 0.07));
        on(turn.querySelector('.speaker'), came);
        on(turn.querySelector('.mail.kept'), came + mv(0.15));          /* it comes with its vocabulary.txt (the owner: "when the decoders spawn, they see the vocab too") */
        fly(got, held[i], leaves, fl(0.95), 70); on(got, leaves); off(held[i], leaves);
        landed = leaves + fl(0.95);
      });
      t = Math.max(t, landed + 0.3);
      if (explains && hasLine(key + '.explains')) t = tl.say(key + '.explains', { at: t + 0.3 });
      var readings = [];
      /* the judge's table, where each guess.txt lands: columns 13 to 16 and row 7 of its grid of 17 by 10
         (assets/js/avatars.js), the head of the gavel over its middle */
      var jAv = judge && judge.querySelector('ust-avatar'), lands = judge ? Array.prototype.slice.call(judge.querySelectorAll('.mail.landing')) : [];
      if (jAv && lands.length) {
        var seat = judge.getBoundingClientRect(), pic = jAv.querySelector('.av-svg').getBoundingClientRect();
        var tx = (pic.left + pic.width * (jAv.hasAttribute('flip') ? 2 : 15) / 17 - seat.left) / zoom, ty = (pic.top + pic.height * 7 / 10 - seat.top) / zoom;
        lands.forEach(function (m) { m.style.left = (tx - 20).toFixed(1) + 'px'; m.style.top = (ty - 28).toFixed(1) + 'px'; });
      }
      /* the words of the judge's scale for a score: half points go with the lower word (2.5 strong, 1.5 and 0.5 weak) */
      var wordFor = function (score) { return score >= 3 ? 3 : score >= 2 ? 2 : score > 0 ? 1 : 0; };
      /* Every reader at once (the owner: "have all AIs, all 6 of them provide the answer, in parallel. All of them read,
         and all of them just say what the answer is. No explanations."): they open their mail together, read for two
         seconds and think for one, and write their guesses at the same time, each guess with its guess.txt, green, on
         its corner; then each says its guess in turn, quickly; then the guess.txt mails go to the judge one after the
         other, and each is struck by the gavel, a knock each, without a word, as its score is stamped under its guess
         (the owner: "allow for simultaneous generation. Then, all models present their proposals, and the green checks
         fly to the judge one by one, and get "hammered""). */
      if (together) {
        var p0 = t + wait(0.2), preads = 1.4 * pace.read, pthinks = 1.0 * pace.think;
        turns.forEach(function (turn) { off(turn.querySelector('.mail.got'), p0); tl.cue(turn.querySelector('ust-avatar'), p0, { pose: 'read' }); });
        tl.sfx('open', p0, { gain: 0.35 });                      /* the mails are opened: one tock for all */
        tl.busy(p0 + 0.15, p0 + mv(0.3) + preads + wait(0.1) + pthinks - 0.15);      /* and the keys of a soft keyboard while they read and think, silent all */
        readings.push([p0 + mv(0.3), preads]);
        var pr0 = p0 + mv(0.3) + preads + wait(0.1), gen0 = pr0 + pthinks, typed = gen0;
        turns.forEach(function (turn) { tl.cue(turn.querySelector('ust-avatar'), pr0, { pose: 'think' }); off(turn.querySelector('.mail.kept'), pr0); });   /* read: the vocabulary goes too */
        /* all write at once: every guess is typed into its box at the same time, without a voice */
        turns.forEach(function (turn, i) {
          var box = turn.querySelector('.box'), say = turn.querySelector('.say'), at = gen0 + i * 0.05;
          on(box, at); on(box.querySelector('.mail.sticker'), at + mv(0.2));
          var done = tl.type(say, at + 0.25, Math.max(0.5, Math.min(1.4, 0.06 * say.querySelectorAll('.ch').length)));
          tl.cue(turn.querySelector('ust-avatar'), done, { pose: 'idle' });
          typed = Math.max(typed, done);
        });
        /* then each says its guess, one after the other; it stands written in its box, so it has no subtitle */
        var pSaid = typed + wait(0.5);
        turns.forEach(function (turn, i) {
          pSaid = tl.say(key + '.guess.' + (i + 1), { at: pSaid, who: turn.querySelector('ust-avatar'), subtitle: false }) + wait(0.12);
        });
        /* one after the other, each guess.txt leaves its guess and flies to the table as the gavel goes up; the gavel
           comes down on it with a knock, it lies flat and is gone, and the score is stamped under its guess */
        /* in a quiz the judge first uncovers the secret and says it, then scores the guesses (the owner: "Before it
           starts reviewing, it says "The secret was: X", and then it starts smashing the envelops") */
        var flyAt = pSaid + wait(0.35);
        if (quiz && jAv && tag) {
          tl.cue(tag, flyAt + 0.25, { open: true });
          flyAt = (hasLine(key + '.reveal') ? tl.say(key + '.reveal', { at: flyAt, who: jAv }) : flyAt + 1.8) + wait(0.3);
          revealed = true;
        }
        /* and quickly (the owner: "when the judge is hitting the answers, it should do it faster"). For each guess in turn:
           its guess.txt lands and gets one blow, the score is stamped and its reader jumps (or sinks), the judge says the
           words of its scale, and the next one is already on its way (the owner: "the judge should say "perfect match",
           and the score shows, the model scored jumps, and then you move immediately to the next model") */
        var FLY = fl(0.42), wins = [], fails = [], sAv = sender.querySelector('ust-avatar'), last = flyAt;
        turns.forEach(function (turn, i) {
          var stamp = turn.querySelector('.verdict'), sticker = turn.querySelector('.mail.sticker'), m = lands[i], ruled = flyAt + FLY, next = flyAt + 0.5;
          if (jAv && stamp && sticker && m) {
            var hit = flyAt + FLY + 0.08, score = readers[i].score;
            fly(m, sticker, flyAt, FLY, 70); on(m, flyAt); off(sticker, flyAt); closeUp(sticker, flyAt + 0.05, mv(0.3));
            tl.cue(jAv, hit - 0.22, { pose: 'strike' }); tl.sfx('knock', hit);     /* strike: down 0.22 s after it begins */
            flatten(m, hit); off(m, hit + 0.2);
            on(stamp, hit); ruled = hit;
            /* the words of the scale: half points go with the lower word (2.5 strong, 1.5 and 0.5 weak) */
            var word = wordFor(score), said = hit + 0.4;
            if (hasLine('judge.match.' + word)) said = tl.say('judge.match.' + word, { at: hit + 0.18, who: jAv, subtitle: false });
            else tl.cue(jAv, hit + 0.18, { pose: 'idle' });
            next = Math.max(flyAt + 0.5, said - FLY - 0.05);      /* the next one lands as the words end */
            last = Math.max(last, said);
          } else if (stamp) on(stamp, ruled);
          react(turn.querySelector('ust-avatar'), readers[i].score, ruled, wins);
          if (readers[i].score != null && readers[i].score <= 1) fails.push(ruled);
          last = Math.max(last, ruled); flyAt = next;
        });
        /* the explainer jumps with each good score and sinks, the drop on its face, with each failed one (the owner: "the
           encoder should "cry" / "have the drop" when another model fails with it"), from the first to the last */
        var moods = wins.map(function (w) { return [w, 'cheer']; }).concat(fails.map(function (f) { return [f, 'oops']; })).sort(function (x, y) { return x[0] - y[0]; });
        if (moods.length) { moods.forEach(function (m) { tl.cue(sAv, m[0], { pose: m[1] }); }); tl.cue(sAv, moods[moods.length - 1][0] + 1.4, { pose: 'idle' }); }
        t = last + 0.7;
      }
      if (!together) turns.forEach(function (turn, i) {
        var av = turn.querySelector('ust-avatar'), got = turn.querySelector('.mail.got'), r = readers[i];
        /* each guesser reads the message in about two seconds, its eyes running quickly over it, and thinks for one: the
           owner, 25 November 2026, "not more than 2 seconds ... the thinking taking 1s. So, 3s of ~pause for each model" */
        var reads = 1.4 * pace.read, thinks = 1.0 * pace.think, t0 = t + wait(0.2);
        /* it opens its mail (its copy is the page in its hands) and reads with its glasses on, and its eyes run over
           the open message.txt: the message stays unfolded for everyone (the owner: "keep the message encoded open,
           unfolded, as models proceed through the explanation") */
        off(got, t0); tl.sfx('open', t0, { gain: 0.35 });          /* a soft tock as the mail is opened to be read */
        tl.cue(av, t0, { pose: 'read' });
        readings.push([t0 + mv(0.3), reads]);
        var r0 = t0 + mv(0.3) + reads + wait(0.1);
        tl.cue(av, r0, { pose: 'think' });                       /* and thinks while it works out its guess */
        tl.busy(t0 + 0.15, r0 + thinks - 0.15);                  /* the keys of a soft keyboard while it reads and thinks, and never while it speaks */
        off(turn.querySelector('.mail.kept'), r0);               /* read: the vocabulary goes too (the owner: "the brown mail disappears after they read the beige mail") */
        /* the answer is a guess.txt: its small green envelope stands at the top left of the answer from the moment the
           answer comes, before a word of the guess (the owner: "please add the "green envelop" animation, where we add
           the small green envelop symbol to an answer, and that gets sent to the judge to hit", then "the guess pops out
           before the actual envelop arrives, make sure the envelop is there from the start") */
        var sticker = turn.querySelector('.mail.sticker');
        on(turn.querySelector('.box'), r0 + thinks - 0.2);
        if (sticker) on(sticker, r0 + thinks - 0.2);
        var end = tl.say(key + '.guess.' + (i + 1), { at: r0 + thinks, text: turn.querySelector('.say'), who: av });
        /* with its decoding it hands out explanation.txt: the envelope stays a moment, then unfolds into the page, slowly
           enough to be seen (the owner: "the white envolop explanation.txt gets unfolded so we see it"), and it reads
           from it aloud with its glasses on */
        var pg = s3.querySelector('.page.why[data-i="' + i + '"]'), out = turn.querySelector('.fchip.out');
        if (pg) {
          opensFrom(pg, out);
          on(out, end + mv(0.3));
          on(pg, end + mv(1.5)); off(out, end + mv(1.5));
          tl.cue(av, end + mv(1.5), { pose: 'read' });
          var why = tl.say(whyId(i), { at: end + mv(2.6), text: pg.querySelector('.passage'), who: av, pose: 'read', after: 'idle', detail: true });
          follow(pg, why);
          end = why.end;
          off(pg, end + wait(0.3));
        }
        var stamp = turn.querySelector('.verdict'), ruled = end, heard = end, verdict = key + '.verdict.' + (i + 1);
        /* in a quiz the judge says the secret once, before its first score (the owner: "Before it starts reviewing, it
           says "The secret was: X""), and the marker comes off it */
        if (quiz && judge && tag && !revealed) {
          tl.cue(tag, end + 0.45, { open: true });
          end = (hasLine(key + '.reveal') ? tl.say(key + '.reveal', { at: end + 0.2, who: judge.querySelector('ust-avatar') }) : end + 1.8) + wait(0.2);
          ruled = heard = end; revealed = true;
        }
        /* its guess.txt flies to the judge's table, the gavel comes down on it with a knock, the score is stamped under
           the guess, and the judge says the words of its scale (the owner: "the judge should say "strong match" / "weak
           match" when reviewing outputs") */
        var m = lands[i];
        if (jAv && stamp && sticker && m) {
          var FLY1 = fl(0.8), flyAt = end + wait(0.15), hit = flyAt + FLY1 + 0.08;
          fly(m, sticker, flyAt, FLY1, 70); on(m, flyAt); off(sticker, flyAt); closeUp(sticker, flyAt + 0.05, mv(0.3));
          tl.cue(jAv, hit - 0.22, { pose: 'strike' }); tl.sfx('knock', hit);     /* strike: down 0.22 s after it begins */
          flatten(m, hit); off(m, hit + 0.2);
          on(stamp, hit); ruled = hit; heard = hit + 0.4;
          var w = wordFor(r.score);
          if (hasLine('judge.match.' + w)) heard = tl.say('judge.match.' + w, { at: hit + 0.18, who: jAv, subtitle: false });
          else if (hasLine(verdict)) heard = tl.say(verdict, { at: hit + 0.18, who: jAv, subtitle: false });
          else tl.cue(jAv, hit + 0.18, { pose: 'idle' });
        } else if (judge && stamp) {
          on(stamp, bang(judge.querySelector('ust-avatar'), end + 0.2)); ruled = end + 0.9;     /* no guess.txt to strike: two blows, the stamp with the first */
          if (hasLine(verdict)) heard = tl.say(verdict, { at: end + 1.0, subtitle: false });
        }
        /* a good score: the guesser and the explainer jump together (the owner: "When a decoder wins, both the encoder and
           the decoder jump up"); a poor one: the guesser sinks, with a drop (react, above) */
        var good = [], sAv1 = sender.querySelector('ust-avatar');
        react(av, r.score, ruled, good);
        if (good.length) { tl.cue(sAv1, ruled, { pose: 'cheer' }); tl.cue(sAv1, ruled + 1.4, { pose: 'idle' }); }
        /* and when the reader fails with its message, the explainer sinks with it, the drop on its face (the owner: "the
           encoder should "cry" / "have the drop" when another model fails with it") */
        else if (r.score != null && r.score <= 1) { tl.cue(sAv1, ruled, { pose: 'oops' }); tl.cue(sAv1, ruled + 1.8, { pose: 'idle' }); }
        t = Math.max(ruled + 0.4, heard + 0.15);
      });
      sweep(openM.querySelector('.text'), readings);
      /* a video that hid the secret uncovers it only now, with every score given: the judge knocks, and the marker comes
         off the secret over its head (the owner: "the secret is hidden, until all scores are provided. Then, at the end,
         the judge is revealing the secret") */
      if (quiz && !revealed) {
        var knock = t + wait(0.6), opened = knock + (judge ? 0.8 : 0);
        if (judge) bang(judge.querySelector('ust-avatar'), knock);
        tl.cue(tag, opened + 1.0, { open: true });                /* as the narrator gets to it: "The secret was: ..." */
        t = hasLine(key + '.reveal') ? tl.say(key + '.reveal', { at: opened }) : opened + 2.0;
      }
      t = hasLine(key + '.outro') ? tl.say(key + '.outro', { at: t + wait(0.9) }) : t + wait(0.5);
      return tl.ready({ duration: t + 1.6 });
    });
  }

  UST.scenes = { game: game, mail: mail };
})(window);
