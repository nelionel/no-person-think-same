/* UST launch kit: the short video of the rules (scenes/rules.html).
 *
 *   UST.scenes.rules(stage)
 *
 * Five shots, each built from the kit's own parts:
 *   title    the name of the video
 *   rules    the six rules, one after the other. Each is its narrator's sentence, turning black as it is said, and
 *            each brings a picture of its own on the right: three secrets of recorded games, the 33 words, a recorded
 *            message with its struck words, what a guesser is given and gives back, the judge's scale. (Rule 4, the
 *            exhaustive encoding schemes the prompt forbids, went: the owner, "it is distracting".)
 *   people   how two people play the party game: one explains with the 33 words, the others guess, out loud (an
 *            ILLUSTRATION written for this video); then what one shot means, said over it as it ends. The game between
 *            models follows, animated, at the start of the next part of the long video (the empathy game's picture of
 *            the setup); the two slides that stood here (a recorded game, "Models get one shot") went: the owner, "the
 *            previous one was too high level", "you don't want a static slide, you want animation again".
 *
 * The words are the lines `rules.*` of data/narration.js (the editor's settings may change them: scenes.rules.copy).
 * Everything quoted on the pictures is from the record or the prompts: the message with its blanks from data/examples.js
 * or data/games.js, the scale from evals/evaluator_prompt_v0.txt. No panel carries a small gray note under it (the
 * owner, 25 November 2026: "remove this tiny gray text").
 */
(function (root) {
  'use strict';
  var UST = (root.UST = root.UST || {}), C = UST.chat;
  function clamp(v, lo, hi, fallback) { v = Number(v); return isFinite(v) && v > 0 ? Math.max(lo, Math.min(hi, v)) : fallback; }

  /* the judge's scale, word for word (evals/evaluator_prompt_v0.txt of the research repository) */
  var SCALE = [[3, 'basically a perfect match'], [2, 'a moderately good match'], [1, 'related; on a good track'], [0, 'completely unrelated']];
  /* what the explainer's prompt rules out, in its own words (rule 5: "Meaning only") */
  var TRICKS = ['first letters', 'counting letters', 'rhymes', 'Morse code'];
  /* the second person is the same figure in other clothes: its hair, shirt, sleeves and trousers (the skin stays) */
  var OTHER = { '#5e3a68': '#6b4226', '#62367c': '#1f4f49', '#9d61b5': '#2f8f83', '#b575cb': '#4daea1' };
  function second(el) { el.querySelectorAll('svg [fill]').forEach(function (r) { var to = OTHER[r.getAttribute('fill')]; if (to) r.setAttribute('fill', to); }); }

  function rules(stage, opts) {
    opts = opts || {};
    var D = root.UST_DATA, script = root.UST_NARRATION, N = UST.narrator, copy = script.scenes.rules, mail = UST.scenes.mail;
    var wl = D.wordlists['person-do-thing'], judgeName = script.judge || C.model(D.evaluator.model).name;
    var text = function (id) { return N.line('rules.' + id).text; };
    var E = root.UST_EDIT || {}, gaps = clamp((E.pace || {}).gaps, 0.25, 4, 1), wait = function (s) { return s * gaps; };
    var av = function (who, name, more) { return '<ust-avatar who="' + who + '"' + (name ? ' name="' + C.esc(name).replace(/"/g, '&quot;') + '"' : '') + (more || '') + '></ust-avatar>'; };
    var games = D.games, theseus = games.theseus;

    /* A word outside the restricted vocabulary is not taken out but replaced with a blank, as the decoder sees it (the
       owner, 25 November 2026: "We don't remove then, we replace them with ___", then "show what the replacement could
       look like"): rule 3 shows the message twice, as it was written, its words outside the list struck out, and under
       it as the guesser gets it, each of those words a blank. `blanks` turns the struck words of a message into blanks. */
    var blanks = function (html) { return html.replace(/<s>([\s\S]*?)<\/s>/g, '<span class="swap"><s>$1</s><span class="blank">___</span></span>'); };     /* each struck word, and the blank that takes its place */
    /* The files a rule names, as files (the owner, 25 November 2026: "add the secret.txt icons here just to make it more
       clear", then "write secret.txt next to the mail, not secret, with a different font. Then, when you introduce the
       vocabulary, say restricted vocabulary vocab.txt, with the emoji"): the word "secret" is shown as secret.txt in the
       files' mono letters, its purple mail in front; where rule 2 brings in the vocabulary, "restricted vocabulary" is
       followed by the brown mail and vocab.txt. Each stays one word of the line, so it darkens as the narrator says it
       (the narrator still says "secret" and "vocabulary": nothing is recorded again). */
    var fileWord = function (name, rest) { return '<span class="fw">' + C.fileMail(name, 'inline') + '<span class="fname">' + name + '</span>' + rest + '</span>'; };     /* the mail never on another line than its name */
    var withFiles = function (html, id) {
      html = html.replace(/<span class="w" (data-i="\d+")>secret([^<\w]*)<\/span>/g, function (all, i, rest) { return '<span class="w pic" ' + i + '>' + fileWord('secret.txt', rest) + '</span>'; });
      if (id === 'r1') html = html.replace(/<span class="w" (data-i="\d+")>vocabulary([^<\w]*)<\/span>/, function (all, i, rest) { return '<span class="w pic" ' + i + '>vocabulary ' + fileWord('vocab.txt', rest) + '</span>'; });
      /* the guess and the message where rules 5 and 6 hand them over, as their files (the owner: "make sure you say
         guess.txt, so you make it clear what we are referring to") */
      if (id === 'r5' || id === 'r6') html = html.replace(/<span class="w" (data-i="\d+")>guess([^<\w]*)<\/span>/g, function (all, i, rest) { return '<span class="w pic" ' + i + '>' + fileWord('guess.txt', rest) + '</span>'; });
      if (id === 'r5') html = html.replace(/<span class="w" (data-i="\d+")>message([^<\w]*)<\/span>/g, function (all, i, rest) { return '<span class="w pic" ' + i + '>' + fileWord('message.txt', rest) + '</span>'; });
      if (id === 'r5') html = html.replace(/<span class="w" (data-i="\d+")>explanation([^<\w]*)<\/span>/g, function (all, i, rest) { return '<span class="w pic" ' + i + '>' + fileWord('explanation.txt', rest) + '</span>'; });
      return html;
    };
    /* ---- the pictures of the six rules ---- */
    var secrets = [['a word', games.irony.secret], ['a name', theseus ? theseus.secret : games.cogito.secret], ['a sentence, here a false one', games.marie_curie.secret]];
    var cleo = games.cleopatra, struck = cleo.encoding.struck != null ? cleo.encoding.struck : (cleo.encoding.deleted.match(/1/g) || []).length;
    var noisy = root.UST_EXAMPLES && root.UST_EXAMPLES.examples && root.UST_EXAMPLES.examples.noisy;   /* data/examples.js: rule 3's message */
    var demos = [
      /* the restricted vocabulary across the whole right rail: three columns, read top to bottom (the owner: "center it better", then
         "this should probably span the full right rail, stack vertically, 3 columns of 11") */
      '<div class="demo d-list"><div class="chips-label" tl data-in="fade">' + C.fileMail('vocab.txt') + '<span class="file">vocab.txt</span><span class="count">' + wl.count + ' words</span></div><div class="chips vertical" style="--rows:' + Math.ceil(wl.words.length / 3) + '">' + wl.words.map(function (w) { return '<span class="chip" tl data-in="pop">' + C.esc(w) + '</span>'; }).join('') + '</div>' +
        '</div>',
      /* a recorded message with many words outside the restricted vocabulary, struck out, and who wrote it (the owner, on the review doc:
         "find an encoding with a lot more noise, add the model who is writing it"); data/examples.js, else the Cleopatra game */
      /* one message.txt: its words outside the list struck out, and as the narrator says "replace" each turns into its
         blank in place, and the file says it is now as the guesser gets it (the owner, of two files one over the other:
         "you had a much better example for blank insertions earlier") */
      (function () {
        var written = noisy ? C.talk(noisy.excerpt.text, noisy.deleted, {}).html + ' <span class="rest">[' + noisy.excerpt.rest + ' more words]</span>' : C.message(cleo, {});
        var by = noisy ? 'from Claude ' + C.esc(noisy.model_name) : 'as written';
        return '<div class="demo d-struck"><div class="box file plain" tl data-in="pop"><div class="file-bar">' + C.fileMail('message.txt') + '<b>message.txt</b>' +
          '<span class="len by">' + by + '</span><span class="len got">as the guesser gets it</span></div><div class="file-body"><div class="caveman">' + blanks(written) + '</div></div></div></div>';
      })(),
      /* what the guesser gets, as mails of their colours: brown vocab.txt and beige message.txt (no hint: the owner, "you
         can forget about the special message"); then what it gives back, a green guess.txt and a beige explanation.txt (its
         reasoning: the decoder prompt asks for both; the owner, "add message.txt and explanation.txt to the relevant
         files"). Before: what
         it gives back, a green guess.txt (the owner, on the review doc: "use guess.txt throughout. let's use these
         conventions") */
      /* secret.txt over it: what the guesser has to find (the owner: "why don't we have the secret.txt at the top of this
         image?", then, of a black bar over its words, "the mask in the secret.txt is redundant") */
      '<div class="demo d-given"><div class="hidden-secret"><span class="item" tl data-in="pop">' + C.fileMail('secret.txt') + 'secret.txt</span></div>' +
        '<div class="given"><span class="item" tl data-in="pop">' + C.fileMail('vocab.txt') + 'vocab.txt</span>' +
        '<span class="item" tl data-in="pop">' + C.fileMail('message.txt') + 'message.txt</span></div>' +
        '<div class="then"><span class="item" tl data-in="pop">' + C.fileMail('guess.txt') + 'guess.txt</span><span class="item" tl data-in="pop">' + C.fileMail('explanation.txt') + 'explanation.txt</span></div></div>',
      '<div class="demo d-scale"><div class="given"><span class="item" tl data-in="pop">' + C.fileMail('secret.txt') + 'secret.txt</span><span class="item" tl data-in="pop">' + C.fileMail('guess.txt') + 'guess.txt</span></div>' +
        '<div class="bench" tl data-in="pop">' + av('judge', judgeName) + '</div><div class="scale">' + SCALE.map(function (x) {
        return '<div class="grade" tl data-in="left">' + C.score(x[0]) + '<span>' + C.esc(x[1]) + '</span></div>'; }).join('') + '</div></div>'
    ];
    var ids = ['r1', 'r3', 'r5', 'r6'];      /* shown as rules 1 to 4: rule 1 is the old rules 1 and 2 in one, rule 4 on exhaustive schemes went */
    /* ---- two people ---- */
    var talkOf = function (id) { return '<div class="caveman">' + C.talk(text(id), null, { words: true }).html + '</div>'; };
    var sayOf = function (id) { return '<div class="say">' + C.spans(text(id)) + '</div>'; };
    var bubble = function (side, inside, id) { return '<div class="box bubble ' + side + '"' + (id ? ' data-line="' + id + '"' : '') + ' tl data-in="pop">' + inside + '</div>'; };
    /* The people's game: the lines rules.h1, rules.h2 ... in order, as many as the narration has (the owner: "add a bit
       more back and forth"). Who says a line decides where it stands: user, the explainer on the left; friend and
       friend2, the two guessers on the right. */
    /* every line rules.h1, h2, ... there is, in the order of its number, gaps allowed (the owner: "minimize the dialog": h3 to h6 went) */
    var exchange = script.lines.filter(function (l) { return /^rules\.h[1-9]\d*$/.test(l.id); }).sort(function (x, y) { return +x.id.slice(7) - +y.id.slice(7); }).map(function (l) { return { id: l.id.slice(6), who: l.speaker }; });
    var said = function (who, side, make) { return exchange.filter(function (x) { return x.who === who; }).map(function (x) { return bubble(side, make(x.id), x.id); }).join(''); };

    stage.innerHTML =
      '<div class="shot title" tl data-in="fade"><h1>' + C.esc(copy.title) + '</h1><p>' + C.esc(copy.subtitle) + '</p><div class="cast">' +
        ['human', 'claude', 'gpt', 'gemini', 'grok', 'kimi'].map(function (a) { return '<ust-avatar who="' + a + '" tl data-in="pop"></ust-avatar>'; }).join('') + '</div></div>' +
      '<div class="shot rulebook" tl data-in="fade"><header><div class="caption">The rules</div></header><div class="cols"><ol class="rules">' +
        ids.map(function (id, i) { return '<li class="rule" tl data-in="left"><span class="n">' + (i + 1) + '</span><span class="words">' + withFiles(C.spans(text(id)), id) + '</span></li>'; }).join('') +
        '</ol><div class="demos">' + demos.join('') + '</div></div></div>' +
      '<div class="shot people three" tl data-in="fade"><header><div class="caption">A normal round of Person-Do-Thing</div></header>' +      /* no tag and no line at its foot (the owner: "remove these") */
        '<div class="duo"><div class="side-a"><div class="fig" tl data-in="pop">' + av('human', 'explains') + '<span class="secret-tag" tl data-in="pop"><span class="mail secret">' + UST.scenes.mail('x').replace(/^<span class="mail x">|<\/span>$/g, '') + '</span><b>' + C.esc(copy.secret) + '</b></span></div>' +   /* the secret over the explainer's head: a purple envelope and the word, as over the judge */
          '<div class="said">' + said('user', 'a', talkOf) + '</div></div>' +
        /* one explains, two guess, as in the game between models: one writer, several readers (the owner: "I want to make
           the "simulated game" as faithful as possible. One encoder, two decoders.") */
        '<div class="side-b two"><div class="guesser"><div class="said">' + said('friend', 'b', sayOf) + '</div><div class="fig" tl data-in="pop">' + av('friend', 'guesses', ' flip') + '</div></div>' +
          '<div class="guesser"><div class="said">' + said('friend2', 'b', sayOf) + '</div><div class="fig" tl data-in="pop">' + av('friend2', 'guesses', ' flip') + '</div></div></div></div>' +
        '</div>' +
      /* People and models side by side (the owner, 25 November 2026: "then, we need to get into the figure where we have
         humans, arrows back and forth, feedback, multimodality, and for bots, one shot"); the recorded game that stood
         before it went ("you don't want a static slide"): the game between models is shown, animated, at the start of
         the next part, the setup picture of the empathy game */
      '<div class="shot oneshot" tl data-in="fade"><header><div class="caption">Models get one shot</div></header><div class="lanes">' +
        '<div class="lane people" tl data-in="fade"><span class="who">People</span><div class="fig">' + av('human') + '</div><div class="loop"><span class="lab">multimodality: words, gestures, tone</span><i class="line there"></i><i class="line back"></i><span class="lab">feedback: guesses, questions, reactions</span></div>' +
          '<div class="fig pair">' + av('friend', null, ' flip') + av('friend2', null, ' flip') + '</div></div>' +
        '<div class="lane models" tl data-in="fade"><span class="who">Models</span><div class="fig sender">' + av('claude') + '<span class="outbox">' + [0, 1, 2].map(function (i) { return mail('held message', ' tl data-in="none" data-out="none" style="--k:' + i + '"'); }).join('') + '</span></div>' +
          '<div class="loop one"><span class="lab">one shot: one ' + C.fileMail('message.txt') + 'message.txt</span><i class="line there"></i></div>' +
          '<div class="stack">' + ['gpt', 'gemini', 'grok'].map(function (a) { return '<div class="fig reader" tl data-in="pop">' + av(a) + mail('got message', ' tl data-in="none" data-out="none"') + '<span class="outs" tl data-in="pop"><span class="guess-chip file">' + C.fileMail('guess.txt') + 'guess.txt</span><span class="guess-chip file">' + C.fileMail('explanation.txt') + 'explanation.txt</span></span></div>'; }).join('') + '</div></div></div></div>' +
      '<div class="ust-sub"></div>';

    var sT = stage.querySelector('.shot.title'), sB = stage.querySelector('.shot.rulebook'), sC = stage.querySelector('.shot.people'), sD = stage.querySelector('.shot.oneshot');
    sC.querySelectorAll('.bubble .say, .bubble .caveman').forEach(function (el) { C.letters(el); });        /* said and typed, letter by letter */
    stage.querySelectorAll('ust-avatar.second').forEach(second);

    return C.fit(stage).then(function () {
      var tl = UST.timeline(stage, { embed: !!opts.embed }), t, a;
      var on = function (el, at) { return tl.cue(el, at, { on: true }); };
      var off = function (el, at) { return tl.cue(el, at, { off: true }); };
      var zoom = stage.getBoundingClientRect().width / stage.offsetWidth || 1;
      function fly(el, from, at, secs, lift) {
        var f = from.getBoundingClientRect(), m = el.getBoundingClientRect(), shown = null;
        var dx = (f.left + f.width / 2 - m.left - m.width / 2) / zoom, dy = (f.top + f.height / 2 - m.top - m.height / 2) / zoom;
        tl.track(function (now) {
          var p = Math.max(0, Math.min(1, (now - at) / secs)), k = p * p * (3 - 2 * p), state = k.toFixed(3);
          if (state === shown) return; shown = state;
          el.style.transform = p >= 1 ? '' : 'translate(' + (dx * (1 - k)).toFixed(1) + 'px,' + (dy * (1 - k) - lift * 4 * k * (1 - k)).toFixed(1) + 'px) rotate(' + (-12 * Math.sin(Math.PI * k)).toFixed(1) + 'deg)';
        });
      }

      /* title */
      on(sT, -2);
      sT.querySelectorAll('ust-avatar').forEach(function (el, i) { on(el, -1.5 + i * 0.01); });
      t = Math.max(tl.say('rules.intro', { at: 0.8 }), 2.6);
      off(sT, t + 0.35);

      /* the six rules: each is said (its words turn black), and brings its picture */
      a = t + wait(0.7); on(sB, a); t = a + 0.5;
      var rows = sB.querySelectorAll('.rule'), pics = sB.querySelectorAll('.demo');
      ids.forEach(function (id, i) {
        var parts = pics[i].querySelectorAll('[tl]:not([data-late])'), late = Array.prototype.slice.call(pics[i].querySelectorAll('[tl][data-late]'));
        on(rows[i], t); tl.cue(rows[i], t, { now: true });
        var step = Math.min(0.14, 1.6 / parts.length);
        parts.forEach(function (el, k) { on(el, t + 0.35 + k * step); });
        var said = tl.say('rules.' + id, { at: t + 0.3, text: rows[i].querySelector('.words'), detail: true }), end = said.end;
        if (pics[i].classList.contains('d-struck')) {               /* the words outside the list become blanks, in place, as "replace" is said */
          var k = said.karaoke, w = k ? k.words.map(function (x) { return x.textContent.toLowerCase(); }).findIndex(function (x) { return /^replace/.test(x); }) : -1;
          var swapAt = w >= 0 ? said.at + k.times[w].s : said.at + 0.6 * (end - said.at);
          tl.cue(pics[i], swapAt, { open: true });
          end = Math.max(end, swapAt + 3.0);                         /* time to look at the blanks before the next rule */
        }
        late.forEach(function (el, n) { on(el, end - 1 + n * 0.25); });
        t = Math.max(end, t + 0.35 + parts.length * step + 1.1) + wait(0.6);
        tl.cue(rows[i], t, { now: false }); tl.cue(rows[i], t, { done: true });      /* its number stays solid from here on (the owner: "make the numbers you discussed earlier be solid") */
        if (i < ids.length - 1) Array.prototype.slice.call(parts).concat(late).forEach(function (el) { off(el, t - 0.05); });
      });
      off(sB, t + wait(0.3));
      t += wait(0.3);

      /* two people: one explains with the 33 words, the other guesses out loud */
      a = t + wait(0.6); on(sC, a);
      var figs = sC.querySelectorAll('.fig'), a1 = figs[0].querySelector('ust-avatar'), a2 = figs[1].querySelector('ust-avatar'), a3 = figs[2].querySelector('ust-avatar');
      on(figs[0], a + 0.3); on(figs[1], a + 0.45); on(figs[2], a + 0.55); on(sC.querySelector('.fig .secret-tag'), a + 0.9);
      /* where to play it and how hard it is, then "Here's what a quick game may look like", then the game (the owner's order) */
      t = script.lines.some(function (l) { return l.id === 'rules.p1'; }) ? tl.say('rules.p1', { at: a + 0.6 }) : a + 0.6;
      t = tl.say('rules.h0', { at: t + 0.3 });
      var shownBy = {}, figOf = { user: a1, friend: a2, friend2: a3 };
      exchange.forEach(function (x) {
        var el = sC.querySelector('.bubble[data-line="' + x.id + '"]'), who = figOf[x.who] || a1;
        if (shownBy[x.who]) off(shownBy[x.who], t + 0.1);         /* a speaker's last words make room for its next */
        on(el, t + 0.3);
        t = tl.say('rules.' + x.id, { at: t + 0.55, text: el.querySelector('.say, .caveman'), who: who, mode: who === a1 ? 'words' : 'tokens' }) + wait(0.3);
        shownBy[x.who] = el;
      });
      [a1, a2, a3].forEach(function (who) { tl.cue(who, t, { pose: 'cheer' }); tl.cue(who, t + 1.3, { pose: 'idle' }); });
      t += 1.5;
      off(sC, t + wait(0.3));
      t += wait(0.3);

      /* people and models side by side: back and forth for people, one shot for models, its mails flying out */
      a = t + wait(0.6); on(sD, a);
      var people = sD.querySelector('.lane.people'), models = sD.querySelector('.lane.models'), held = models.querySelectorAll('.mail.held');
      on(people, a + 0.3); on(models, a + 0.9);
      held.forEach(function (m) { on(m, a + 0.9); });
      var end1 = tl.say('rules.w1', { at: a + 0.7 }), sent = a;
      models.querySelectorAll('.reader').forEach(function (rd, i) {
        var got = rd.querySelector('.mail.got'), who = rd.querySelector('ust-avatar'), leaves = a + 2.1 + i * 0.15;
        on(rd, a + 1.2 + i * 0.12);
        fly(got, held[i], leaves, 0.425, 50); on(got, leaves); off(held[i], leaves);
        tl.sfx('send', leaves, { gain: 0.275 });
        off(got, leaves + 0.5); tl.cue(who, leaves + 0.5, { pose: 'read' }); tl.sfx('open', leaves + 0.5, { gain: 0.35 });
        tl.cue(who, leaves + 2.2, { pose: 'idle' }); on(rd.querySelector('.outs'), leaves + 2.2); sent = leaves + 2.2;
      });
      t = Math.max(end1, sent + 0.3);
      t = tl.say('rules.outro', { at: t + wait(0.7) });
      return tl.ready({ duration: t + 1.6 });
    });
  }

  UST.scenes = UST.scenes || {};
  UST.scenes.rules = rules;
})(window);
