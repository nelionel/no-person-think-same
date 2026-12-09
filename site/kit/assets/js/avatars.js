/* UST launch kit: the pixel characters, drawn in HTML.
 *
 *   In a page:     <ust-avatar who="claude" pose="read" unit="8" name="Fable 5.2"></ust-avatar>
 *   As a string:   UST.avatar.svg('kimi', { unit: 10, standalone: true })
 *
 *   who    claude | gpt | gemini | grok | kimi | human, and judge (Clawd in a wig and robe, behind a table, with a gavel)
 *   pose   idle (default) | talk | think | read | cheer | oops, and bang (the judge brings its gavel down twice) and strike (once)
 *   unit   screen pixels per unit (default 8). One unit is one cell of Clawd, so Clawd is 12 by 8 units.
 *   name   the words under the character (a model's name)
 *   flip   mirror the character, for one that stands on the right and looks left
 *
 * Where each character comes from:
 *   claude   Clawd, cell for cell from the reference picture: 12 by 8 cells.
 *   gemini, gpt, grok, human   the owner's own pixel characters, turned into rectangles by tools/trace_avatars.py
 *            (assets/js/sprites.traced.js, which must be loaded before this file). Nothing is redrawn.
 *   kimi     new: the Kimi app icon (a black tile with a white K) as a head with eyes, on a small body.
 *
 * Each character has its own glasses and its own paper (GLASSES and PAPER below): the glasses are placed by hand
 * on measured faces, and no two papers are the same.
 *
 * Every part is a plain SVG <path> or <rect>: a character scales to any size without blur, takes the CSS poses in
 * assets/css/avatar.css, and can be saved as a standalone .svg (tools/export_svg.mjs).
 * The characters stand for the models. This project is not affiliated with the labs.
 */
(function (root) {
  'use strict';
  var UST = (root.UST = root.UST || {});
  var TRACED = root.UST_TRACED || {};

  /* Inks: a name, the CSS variable that can re-colour it (assets/css/tokens.css), and the colour itself. */
  var INK = {
    clawd: ['--clawd', '#d97757'],
    kimi: ['--kimi', '#121419'], kimiMark: ['--kimi-mark', '#ffffff'], kimiBlue: ['--kimi-dot', '#1783ff'],
    robe: ['--judge-robe', '#1d1d24'], collar: ['--judge-collar', '#ffffff'], wig: ['--judge-wig', '#d9d5cb'], wigShade: ['--judge-wig-shade', '#b5b0a4'], wood: ['--judge-wood', '#9a6b3f'], woodTop: ['--judge-wood-top', '#c9935a'],
    woodDark: ['--judge-wood-dark', '#6d4726'], gavel: ['--judge-gavel', '#5c3b1e'], handle: ['--judge-handle', '#c08a55'],
    eye: ['--av-eye', '#0d0d0d'], eyeLight: ['--av-eye-light', '#ffffff'],
    frame: ['--av-glasses', '#1c1c1c'], frameLight: ['--av-glasses-light', '#f4f1ea'],
    think: ['--av-think', '#1c1c1c'],
    paper: ['--av-paper', '#fffdf7'], paperLine: ['--av-paper-line', '#a9a69c'], paperEdge: ['--av-paper-edge', '#c6c0b2'], paperFold: ['--av-paper-fold', '#e2ddd0'], paperHead: ['--av-paper-head', '#7d786c'],
    rule: ['--av-paper-rule', '#cfe0f5'], margin: ['--av-paper-margin', '#e79aa0']
  };

  /* A grid sprite: rows of letters. `parts` says what each letter is: [layer, ink].
     Layers: legs, body, arm-l, arm-r, face (moves with the eyes). `cell` is the size of one cell in units
     (1 for Clawd's own grid). Eyes are in cells. */
  var GRID = {
    claude: {
      title: 'Claude', lab: 'anthropic', cell: 1,
      grid: [
        '..########..',
        '..########..',
        'AA########BB',
        'AA########BB',
        '..########..',
        '..########..',
        '..L.L..L.L..',
        '..L.L..L.L..'
      ],
      parts: { '#': ['body', 'clawd'], A: ['arm-l', 'clawd'], B: ['arm-r', 'clawd'], L: ['legs', 'clawd'] },
      eyes: [[3, 1, 1, 1], [8, 1, 1, 1]]
    },
    /* The judge: Clawd in a grey wig and a black robe with a white collar, standing whole beside a small side
       table on which its gavel rests. It gives each guess its score. One row of face lies between the eyes and the
       robe, so the black eyes never run into the black cloth; the arms are a row below that. Nothing crosses the
       judge: the table (the layer `front`) stands to its right, centred under the gavel's head. */
    judge: {
      title: 'The judge', lab: 'anthropic', cell: 1,
      grid: [
        '..wvwwvwwv.......',
        '.w########w......',
        '.v########v......',
        '.w########w......',
        'aARRRWWRRRBb..GG.',
        'aARRRWWRRRBbHHGG.',
        '..RRRRRRRR....GG.',
        '..RRRRRRRR...tttt',
        '..L.L..L.L....TT.',
        '..L.L..L.L...kkkk'
      ],
      parts: { '#': ['body', 'clawd'], R: ['body', 'robe'], W: ['body', 'collar'], w: ['body', 'wig'], v: ['body', 'wigShade'], L: ['legs', 'clawd'],
        A: ['arm-l', 'robe'], a: ['arm-l', 'clawd'], B: ['arm-r', 'robe'], b: ['arm-r', 'clawd'], H: ['arm-r', 'handle'], G: ['arm-r', 'gavel'],
        t: ['front', 'woodTop'], T: ['front', 'wood'], k: ['front', 'woodDark'] },
      eyes: [[3, 2, 1, 1], [8, 2, 1, 1]],
      hit: [[13.0, 6.5, 0.8, 0.25], [13.3, 5.8, 0.3, 0.3], [16.2, 6.5, 0.8, 0.25], [16.4, 5.8, 0.3, 0.3]]
    },
    /* Kimi: the app icon is the head (a black tile, here with eyes), on a small body with the K on its chest.
       The proportions of the user and of GPT: a big head, a small body, short limbs. */
    kimi: {
      title: 'Kimi', lab: 'moonshotai', cell: 0.42,
      grid: [
        '...kkkkkkkkkkkk...',
        '..kkkkkkkkkkkkkk..',
        '.kkkkkkkkkkkkkkkk.',
        '.kkkkkkkkkkkkkkkk.',
        '.kkkkkkkkkkkkkkkk.',
        '.kkkkkkkkkkkkkkkk.',
        '.kkkkkkkkkkkkkkkk.',
        '.kkkkkkkkkkkkkkkk.',
        '.kkkkkkkkkkkkkkkk.',
        '.kkkkkkkkkkkkkkkk.',
        '..kkkkkkkkkkkkkk..',
        '...kkkkkkkkkkkk...',
        '...AAkkkkkkkkBB...',
        '...AAkkwkkwkkBB...',
        '...AAkkwkwkkkBB...',
        '...AAkkwwkkkkBB...',
        '...AAkkwkwkkkBB...',
        '.....kkwkkwkk.....',
        '.....kkkkkkkk.....',
        '.....LLL..LLL.....',
        '.....LLL..LLL.....',
        '.....LLL..LLL.....'
      ],
      parts: { k: ['body', 'kimi'], w: ['body', 'kimiMark'], A: ['arm-l', 'kimi'], B: ['arm-r', 'kimi'], L: ['legs', 'kimi'] },
      eyes: [[4, 6, 3, 3], [11, 6, 3, 3]], eyeInk: 'eyeLight'
    }
  };

  /* The owner's characters, traced. `h` is the height in units (the sizes of the launch pictures: 84, 70 and 62 px
     at 8 px a unit). Eyes come from the tracing. */
  var FROM_PNG = {
    gemini: { title: 'Gemini', lab: 'google', h: 8.75 },
    gpt: { title: 'GPT', lab: 'openai', h: 10.5 },
    human: { title: 'User', lab: 'human', h: 10.5 },
    /* a second person: the user's figure in other colours, for a game between two people (the owner, 25 November 2026:
       "a guy with green clothing, and maybe brown hair and darker skin tone") */
    friend: { title: 'Friend', lab: 'human', h: 10.5, from: 'human', recolor: { '#5e3a68': '#4a2f1d', 'legs:#5e3a68': '#22170f', '#fcc7ae': '#a8714a', '#9d61b5': '#3f8a4c', '#b575cb': '#5aa866', '#62367c': '#2c5234' } },
    /* a third person, the second guesser of the game between people (the owner, 25 November 2026: "a guy who is more
       white with orange hair and blue clothing ... One encoder, two decoders") */
    friend2: { title: 'Second friend', lab: 'human', h: 10.5, from: 'human', recolor: { '#5e3a68': '#cf5f1b', 'legs:#5e3a68': '#141f36', '#fcc7ae': '#f9d6c3', '#9d61b5': '#3a6fc9', '#b575cb': '#5f8fde', '#62367c': '#23406e' } },   /* 'legs:' a colour in one layer only: the user's soles share its hair colour */
    grok: { title: 'Grok', lab: 'x-ai', h: 7.75 }
  };

  /* The glasses, placed by hand on each face, in units. lens: two rectangles [x, y, w, h]. Each pair stays inside
     the face it sits on (the outlines were measured row by row), is centred on the eyes, and leaves the eyes room
     to move while reading.
       claude   big square frames around the one-cell eyes
       gpt      inside the visor: one lens around the > and one around the _
       gemini   square frames around the square eyes, inside the star
       grok     a pair of square glasses, thick black frames, the two lenses sharing their middle bar, drawn in the
                perspective of its turned face (`shear`, `pivot`): their tops and bottoms run along the line through
                the eyes, their sides along the slant of the eyes, so the squares become parallelograms. The owner,
                25 November 2026, after a pair merely turned: "the squares become paralelograms, think in perspective".
                The slant: 0.445 across per unit down (the eyes lean 24 degrees); the eye line rises 0.2 per unit. The owner, 25 November 2026: "square classes for grok would work better/ contrast
                better"; on tall upright frames "they cannot have verticle frames"; on rims turned with the eyes
                "the glasses still need to be horizontal". (`tilted`, with `square`, draws rims turned with the eyes.)
       kimi     blue frames, the icon's blue
       human    small frames, as a reader wears them                                                          */
  var GLASSES = {
    claude: { lens: [[2.25, 0.25, 2.5, 2.5], [7.25, 0.25, 2.5, 2.5]], frame: 'frame', t: 0.25, glint: true },
    judge: { lens: [[2.25, 1.25, 2.5, 2.5], [7.25, 1.25, 2.5, 2.5]], frame: 'frame', t: 0.25, glint: true },
    gpt: { lens: [[1.55, 2.7, 2.1, 2.3], [3.98, 2.7, 2.1, 2.3]], frame: 'frameLight', t: 0.22 },
    gemini: { lens: [[1.99, 3.4, 1.9, 1.9], [4.9, 3.4, 1.9, 1.9]], frame: 'frame', t: 0.22, glint: true },
    grok: { lens: [[3.17, 1.6, 1.885, 2.1], [4.785, 1.6, 1.885, 2.1]], frame: 'frame', t: 0.27, shear: [0.445, -0.2], pivot: [5.12, 2.65] },   /* two square lenses in the face's own frame, sharing the middle bar, drawn in its perspective */   /* two square lenses in the face's own frame, sharing the middle bar, drawn in its perspective */
    kimi: { lens: [[1.16, 2.0, 2.26, 2.26], [4.1, 2.0, 2.26, 2.26]], frame: 'kimiBlue', t: 0.25 },
    human: { lens: [[2.1, 3.87, 1.52, 1.5], [4.47, 3.87, 1.52, 1.5]], frame: 'frame', t: 0.2, glint: true },
    friend: { lens: [[2.1, 3.87, 1.52, 1.5], [4.47, 3.87, 1.52, 1.5]], frame: 'frame', t: 0.2, glint: true },
    friend2: { lens: [[2.1, 3.87, 1.52, 1.5], [4.47, 3.87, 1.52, 1.5]], frame: 'frame', t: 0.2, glint: true }
  };

  /* The paper each one reads, in units, and what kind of page it is. A character with hands holds its page by the
     side edges: the page is as wide as the gap between its hands, the arms stay where they hang, and each hand
     closes on an edge. Nobody's hands lie in the middle of the page. No two pages are the same:
       claude   a sheet with a folded corner, smaller than the body so that Clawd shows round it
       gpt      a listing: indented lines, as code is set
       gemini   a small card of centred lines (it has no hands: the card stands in front of it), its legs below
       grok     a sheet below its glasses, in the same perspective as they are (`shear`, `pivot`), so that page,
                glasses and eyes lie in one plane (the owner: "the glasss and the paper need to be aligned")
       kimi     a narrow report with a grey heading (a blue one read as a stray line, 25 November 2026), held at a slant
                in front of its arms (`front`: behind them, its turned corner was cut off by an arm) so that it stands out from the black body
       human    a ruled notebook page with a margin line
     Changed on 25 November 2026 at the owner's word: "for claude, make the paper smaller, so it does not cover the full
     body, body, same for gemini"; "maybe kimi should hold it at an agnle"; "grok's eyes are not pointed at the paper,
     maybe, move the paper in the direction grok is reading"
     hold: how far each arm moves to take hold (left x, left y, right x, right y); zero when it need not move. */
  var PAPER = {
    claude: { x: 3.3, y: 2.9, w: 5.4, h: 3.2, kind: 'sheet', hold: [0, 0, 0, 0] },
    gpt: { x: 2.2, y: 6.45, w: 3.27, h: 3.95, kind: 'code', hold: [0, 0, 0, 0] },
    gemini: { x: 2.3, y: 5.2, w: 4.2, h: 2.6, kind: 'card', hold: [0, 0, 0, 0] },
    grok: { x: 2.0, y: 3.95, w: 4.3, h: 2.85, kind: 'sheet', shear: [0.445, -0.2], pivot: [5.12, 2.65], hold: [0, 0, 0, 0] },   /* bigger, further right and up (the owner: "make the paper bigger for grok, and move it right and up to some extent") */
    kimi: { x: 2.05, y: 5.05, w: 3.5, h: 3.8, kind: 'report', tilt: -12, front: true, hold: [0, 0, 0, 0] },
    human: { x: 2.08, y: 6.7, w: 3.84, h: 3.7, kind: 'ruled', hold: [0, 0, 0, 0] },
    friend: { x: 2.08, y: 6.7, w: 3.84, h: 3.7, kind: 'ruled', hold: [0, 0, 0, 0] },
    friend2: { x: 2.08, y: 6.7, w: 3.84, h: 3.7, kind: 'ruled', hold: [0, 0, 0, 0] }
  };
  /* ---- colours ---- */
  function ink(name, alone) {
    var pair = INK[name];
    if (!pair) return name;                                    /* already a colour */
    return alone ? pair[1] : 'var(' + pair[0] + ', ' + pair[1] + ')';
  }

  /* ---- geometry ---- */
  function num(v) { return String(Math.round(v * 1000) / 1000); }
  /* cells [x, y] of one colour as one path: each row's runs become rectangles, so no seam shows inside a part.
     Each rectangle is a fiftieth of a cell larger on every side than its cells: at a size where cells do not fall
     on whole pixels this keeps a hairline of the page from showing between two parts (it sliced the judge). */
  var BLEED = 0.02;
  function cellPath(cells) {
    var rows = {}, d = '';
    cells.forEach(function (c) { (rows[c[1]] = rows[c[1]] || []).push(c[0]); });
    Object.keys(rows).map(Number).sort(function (a, b) { return a - b; }).forEach(function (y) {
      var xs = rows[y].sort(function (a, b) { return a - b; }).filter(function (x, i, all) { return x !== all[i - 1]; }), start = xs[0], prev = xs[0];
      for (var i = 1; i <= xs.length; i++) {
        if (xs[i] !== prev + 1) { d += 'M' + (start - BLEED) + ' ' + (y - BLEED) + 'h' + (prev - start + 1 + 2 * BLEED) + 'v' + (1 + 2 * BLEED) + 'h-' + (prev - start + 1 + 2 * BLEED) + 'z'; start = xs[i]; }
        prev = xs[i];
      }
    });
    return d;
  }
  function rect(r, fill, cls, extra) {
    return '<rect' + (cls ? ' class="' + cls + '"' : '') + ' x="' + num(r[0]) + '" y="' + num(r[1]) + '" width="' + num(r[2]) + '" height="' + num(r[3]) + '" fill="' + fill + '"' + (extra || '') + '/>';
  }
  function bounds(rects) {
    var x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    rects.forEach(function (r) { x0 = Math.min(x0, r[0]); y0 = Math.min(y0, r[1]); x1 = Math.max(x1, r[0] + r[2]); y1 = Math.max(y1, r[1] + r[3]); });
    return [x0, y0, x1 - x0, y1 - y0];
  }
  function times(r, k) { return r.map(function (v) { return v * k; }); }
  /* a square frame: the outer rectangle with the inner one cut out */
  function frame(r, t, fill) {
    var x = r[0], y = r[1], w = r[2], h = r[3];
    return '<path fill-rule="evenodd" fill="' + fill + '" d="M' + num(x) + ' ' + num(y) + 'h' + num(w) + 'v' + num(h) + 'h-' + num(w) + 'z' +
      'M' + num(x + t) + ' ' + num(y + t) + 'h' + num(w - 2 * t) + 'v' + num(h - 2 * t) + 'h-' + num(w - 2 * t) + 'z"/>';
  }

  /* ---- one description for both kinds of sprite: size in units, the markup of each layer, the eyes ---- */
  var serial = 0;
  /* where the head is across the picture, as a share of its width: the middle of its top row (the judge's head is left
     of the middle, since its table stands to its right) */
  function headAt(who) {
    var g = GRID[who]; if (!g) return 0.5;
    var row = g.grid[0], a = row.search(/[^.]/), b = row.length - 1 - row.split('').reverse().join('').search(/[^.]/);
    return a < 0 ? 0.5 : (a + b + 1) / 2 / row.length;
  }
  function describe(who, alone) {
    var g = GRID[who], p = FROM_PNG[who], out = { layers: {}, defs: '', who: who };
    if (g) {
      var W = g.grid[0].length, H = g.grid.length, k = g.cell, buckets = {}, solid = [];
      g.grid.forEach(function (row, y) {
        if (row.length !== W) throw new Error('UST.avatar: ' + who + ' row ' + y + ' is ' + row.length + ' wide, not ' + W);
        row.split('').forEach(function (ch, x) {
          if (ch === '.') return;
          var part = g.parts[ch], layer = part[0], colour = ink(part[1], alone), b = (buckets[layer] = buckets[layer] || {});
          (b[colour] = b[colour] || []).push([x, y]);
          if (layer === 'body') solid.push([x, y, 1, 1]);
        });
      });
      /* a limb reaches one cell into the body of the same colour, so no hairline can open where they join; the legs
         reach into the body above them whatever its colour (they are drawn under it), so that the body can rise as it
         breathes without lifting off them: the judge's robe did, 25 November 2026 */
      var into = { 'arm-l': [[1, 0], [0, -1]], 'arm-r': [[-1, 0], [0, -1]], legs: [[0, -1]] };
      Object.keys(into).forEach(function (layer) {
        var b = buckets[layer]; if (!b || g.join === false) return;
        Object.keys(b).forEach(function (colour) {
          b[colour].slice().forEach(function (c) {
            into[layer].forEach(function (d) {
              var x = c[0] + d[0], y = c[1] + d[1], ch = (g.grid[y] || '')[x], part = ch && ch !== '.' ? g.parts[ch] : null;
              if (part && part[0] === 'body' && (layer === 'legs' || ink(part[1], alone) === colour)) b[colour].push([x, y]);
            });
          });
        });
      });
      Object.keys(buckets).forEach(function (layer) {
        out.layers[layer] = '<g transform="scale(' + k + ')">' + Object.keys(buckets[layer]).map(function (c) {
          return '<path fill="' + c + '" d="' + cellPath(buckets[layer][c]) + '"/>';
        }).join('') + '</g>';
      });
      out.W = W * k; out.H = H * k; out.title = g.title; out.lab = g.lab;
      out.body = times(bounds(solid), k);
      out.eyes = g.eyes.map(function (e) { return [times(e, k)]; });
      out.eyeInk = g.eyeInk || 'eye';
      out.hit = g.hit || null;
      return out;
    }
    if (p) {
      var t = TRACED[p.from || who], tint = p.recolor || {};
      if (!t) throw new Error('UST.avatar: "' + who + '" needs assets/js/sprites.traced.js loaded before avatars.js');
      var s = p.h / t.src[1], id = 'av-blend-' + (++serial), byLayer = {};
      if (t.grad) {
        out.defs = '<linearGradient id="' + id + '" gradientUnits="userSpaceOnUse" x1="' + t.grad.x1 + '" y1="' + t.grad.y1 + '" x2="' + t.grad.x2 + '" y2="' + t.grad.y2 + '">' +
          t.grad.stops.map(function (st) { return '<stop offset="' + st[0] + '" stop-color="' + st[1] + '"/>'; }).join('') + '</linearGradient>';
      }
      /* The legs reach up under the body by a third of a unit (they were traced to start where the body ends), so that
         no gap opens when the body rises as it breathes. Only the rectangles at the very top of the legs are lengthened. */
      var legTop = Infinity, up = 0.34 / s;
      t.parts.forEach(function (part) { if (part.layer === 'legs') part.d.replace(/M[\d.]+ ([\d.]+)h/g, function (m, y) { legTop = Math.min(legTop, Number(y)); return m; }); });
      t.parts.forEach(function (part) {
        var d = part.layer !== 'legs' ? part.d : part.d.replace(/M([\d.]+) ([\d.]+)h([\d.]+)v([\d.]+)/g, function (m, x, y, w, h) {
          return Number(y) === legTop ? 'M' + x + ' ' + num(Number(y) - up) + 'h' + w + 'v' + num(Number(h) + up) : m;
        });
        (byLayer[part.layer] = byLayer[part.layer] || []).push('<path fill="' + (part.fill === 'grad' ? 'url(#' + id + ')' : tint[part.layer + ':' + part.fill] || tint[part.fill] || part.fill) + '" d="' + d + '"/>');
      });
      Object.keys(byLayer).forEach(function (layer) { out.layers[layer] = '<g transform="scale(' + Math.round(s * 1e6) / 1e6 + ')">' + byLayer[layer].join('') + '</g>'; });
      out.W = t.src[0] * s; out.H = p.h; out.title = p.title; out.lab = p.lab;
      out.body = [0, 0, out.W, out.H];
      out.eyes = (t.eye_rects || []).slice().sort(function (a, b) { return a[0] - b[0]; }).map(function (r) { return [times(r, s)]; });
      out.capsules = (t.eyes || []).map(function (e) { return { cx: e.cx * s, cy: e.cy * s, len: e.len * s, wid: e.wid * s, rot: e.rot }; });
      out.eyeInk = 'eye';
      return out;
    }
    throw new Error('UST.avatar: no character called "' + who + '"');
  }

  /* ---- the glasses ---- */
  function glasses(D, alone) {
    var G = GLASSES[D.who]; if (!G) return '';
    var fr = ink(G.frame, alone), t = G.t, out = '';
    if (G.tilted) {
      /* a rim around each slanted eye, turned as the eye is turned, and a short bridge where the rims are nearest */
      var c = D.capsules, rims = c.map(function (e) {
        var w = e.len + G.pad, h = e.wid + G.pad;
        return '<rect x="' + num(e.cx - w / 2) + '" y="' + num(e.cy - h / 2) + '" width="' + num(w) + '" height="' + num(h) + '" rx="' + num(G.square ? 0 : h / 2) + '" fill="none" stroke="' + fr +
          '" stroke-width="' + t + '" shape-rendering="geometricPrecision" transform="rotate(' + e.rot + ' ' + num(e.cx) + ' ' + num(e.cy) + ')"/>';
      }).join('');
      var a = c[0], b = c[1], r = Math.PI * a.rot / 180, nx = Math.sin(r), ny = -Math.cos(r), half = (a.wid + G.pad) / 2;
      var mx = (a.cx + b.cx) / 2, my = (a.cy + b.cy) / 2, gap = Math.max(0, Math.abs((b.cx - a.cx) * nx + (b.cy - a.cy) * ny) / 2 - half) + t / 2;
      out = rims + '<line x1="' + num(mx - nx * gap) + '" y1="' + num(my - ny * gap) + '" x2="' + num(mx + nx * gap) + '" y2="' + num(my + ny * gap) + '" stroke="' + fr + '" stroke-width="' + t +
        '" shape-rendering="geometricPrecision"/>';
    } else {
      var l0 = G.lens[0], l1 = G.lens[1], by = l0[1] + l0[3] * 0.32;
      out = frame(l0, t, fr) + frame(l1, t, fr) + rect([l0[0] + l0[2], by, Math.max(0, l1[0] - l0[0] - l0[2]), t], fr);
      if (G.glint) out += rect([l0[0] + 1.6 * t, l0[1] + 1.6 * t, t, 1.8 * t], '#ffffff', 'av-glint', ' opacity="0.9"') + rect([l1[0] + 1.6 * t, l1[1] + 1.6 * t, t, 1.8 * t], '#ffffff', 'av-glint', ' opacity="0.9"');
    }
    if (G.rot) out = '<g transform="rotate(' + G.rot + ' ' + num(G.pivot[0]) + ' ' + num(G.pivot[1]) + ')" shape-rendering="geometricPrecision">' + out + '</g>';   /* the pair turned as a whole */
    if (G.shear) out = '<g transform="' + shearAbout(G.shear, G.pivot) + '" shape-rendering="geometricPrecision">' + out + '</g>';   /* the pair in the face's perspective */
    return '<g class="av-glasses">' + out + '</g>';
  }

  /* ---- the paper ----
     Its edge is a soft warm grey, not black: a black outline round the page read as a box drawn on Claude, Grok and
     Kimi (the owner, 25 November 2026: "this dark contour around the paper when claude reads it does nto make
     sense. same issue for grok.", "similar issue for kimi"). Without any edge the page vanished into a white stage. */
  function paper(D, alone) {
    var P = PAPER[D.who]; if (!P) return '';
    var x = P.x, y = P.y, w = P.w, h = P.h, t = 0.2, edge = ink('paperEdge', alone), tone = ink('paperLine', alone), fold = P.kind === 'sheet' ? 0.9 : 0;
    function sheet(inset, fill) {                              /* the page, with its top right corner cut off on the diagonal when it is folded */
      var f = fold ? Math.max(0, fold - inset * 0.6) : 0, X = x + inset, Y = y + inset, Wd = w - 2 * inset, Ht = h - 2 * inset;
      return '<path fill="' + fill + '" d="M' + num(X) + ' ' + num(Y) + 'h' + num(Wd - f) + (f ? 'l' + num(f) + ' ' + num(f) + 'v' + num(Ht - f) : 'v' + num(Ht)) + 'h-' + num(Wd) + 'z"/>';
    }
    var out = sheet(0, edge) + sheet(t, ink('paper', alone)), lines = '', n = 0, pitch = 0.44, th = 0.18, left = x + 0.55, room = w - 1.1, top = y + 0.62;
    /* the corner turned down: a triangle under the cut, its long side on the diagonal (25 November 2026: the square
       block that stood here before read as a stray grey square, "what's up with this corner here?") */
    if (fold) out += '<path fill="' + ink('paperFold', alone) + '" stroke="' + edge + '" stroke-width="' + num(t * 0.8) + '" stroke-linejoin="round" shape-rendering="geometricPrecision" d="M' + num(x + w - fold) + ' ' + num(y) + 'v' + num(fold) + 'h' + num(fold) + 'z"/>';
    function line(lx, ly, lw, fill) { lines += rect([lx, ly, Math.max(0.3, lw), th], fill || tone, 'av-line', ' style="--i:' + (n++) + '"'); }
    var widths = { sheet: [0.72, 0.95, 0.88, 0.6, 0.97, 0.8, 0.9, 0.45, 0.85], report: [0.95, 0.85, 0.97, 0.7, 0.92, 0.5, 0.88], card: [0.6, 0.85, 0.7, 0.9, 0.5, 0.75], ruled: [0.8, 0.92, 0.6, 0.88, 0.75, 0.5, 0.9], code: [0.86, 1, 0.76, 0.62, 0.95, 0.55, 0.9, 0.78] }[P.kind];   /* code: long lines, the owner's wish of 25 November 2026 */
    var ly = top, i = 0;
    if (P.kind === 'code') { left = x + 0.38; room = w - 0.76; }  /* a narrow listing: thin margins, so that its lines can be long */
    if (P.kind === 'report') { out += rect([left, y + 0.5, room * 0.55, 0.34], ink(P.bar || 'paperHead', alone)); ly = y + 1.2; }   /* a heading, darker than the lines */
    if (P.kind === 'ruled') {                                    /* faint rules across the page, a margin line down it */
      for (var ry = top + th + 0.08; ry < y + h - 0.4; ry += pitch) out += rect([x + t, ry, w - 2 * t, 0.07], ink('rule', alone));
      out += rect([x + 1.0, y + t, 0.09, h - 2 * t], ink('margin', alone)); left = x + 1.3; room = w - 1.85;
    }
    var indent = [0, 0.5, 0.5, 1, 0.5, 0, 0.5, 1];
    for (; ly < y + h - 0.5; ly += pitch, i++) {
      var lw = room * widths[i % widths.length];
      if (P.kind === 'card') line(x + (w - lw) / 2, ly, lw);
      else if (P.kind === 'code') { var shift = indent[i % indent.length] * 0.6; line(left + shift, ly, Math.min(lw, room - shift)); }
      else line(left, ly, i === 0 && fold ? Math.min(lw, room - fold) : lw);
    }
    var turn = P.shear ? ' transform="' + shearAbout(P.shear, P.pivot) + '" shape-rendering="geometricPrecision"' :
      P.tilt ? ' transform="rotate(' + P.tilt + ' ' + num(x + w / 2) + ' ' + num(y + h / 2) + ')" shape-rendering="geometricPrecision"' : '';
    return '<g class="av-doc"><g class="av-sheet"' + turn + '>' + out + lines + '</g></g>';
  }

  /* ---- the thinking squares ----
     Three squares to the upper right of the head. DOT: their size, their pitch, where the box around the character
     alone would put the first one (so far to the right of the box, so far below its top), the gap they keep from the
     character's real outline, and the slant of the line they are moved along to get that gap.
     DOTS: the left edge and the top of the first square for each character, in units. The numbers are measured, not
     reasoned: `node tools/place_dots.mjs` draws every character, finds its outline, starts at the box's place and
     moves the squares along the slanted line (outwards when they are too near, inwards when too far) until they stand
     DOT.gap from the outline. Why: placed by the box alone they stood 0.3 units from the square heads of Claude, Kimi
     and the judge, 2.6 from Gemini (a diamond leaves its box's corner empty), and 1.06 from GPT, Grok and the user.
     The owner, 25 November 2026: "It is almost perfect for the human and astra, but ill placed for the otehrs. Too
     far from gemini, too close for claude and Kimi." So 1.06 is the gap for all. After a sprite changes:
     `node tools/place_dots.mjs` prints this table again, and `--check` says whether it still holds.
     A character that is not in the table gets the box's place. */
  var DOT = { size: 0.62, step: 1.05, box: [0.3, 0.35], gap: 1.06, slant: 34 };
  var DOTS = { claude: [11.08, -0.18], gpt: [7.88, 0.36], gemini: [7.75, 1.24], grok: [7.95, 0.36], kimi: [8.14, -0.12], human: [7.92, 0.34], friend: [7.92, 0.34], friend2: [7.92, 0.34], judge: [11.96, -0.09] };

  /* A face drawn turned (Grok's): its own level frame maps onto the page by a shear about `pivot`. shear = [sx, sy]:
     a line going down the face leans sx to the right for each unit down (the slant of the eyes), and a line going
     across rises sy for each unit to the right (the line through the eyes). Squares in the face become parallelograms. */
  function shearAbout(sh, pv) { return 'matrix(1 ' + num(sh[1]) + ' ' + num(sh[0]) + ' 1 ' + num(-sh[0] * pv[1]) + ' ' + num(-sh[1] * pv[0]) + ')'; }

  /* ---- the drawing ---- */
  function svg(who, opts) {
    opts = opts || {};
    var alone = !!opts.standalone, unit = opts.unit || 8, D = describe(who, alone), L = D.layers, P = PAPER[who] || { hold: [0, 0, 0, 0] };
    function group(cls, layer) { return L[layer] ? '<g class="' + cls + '">' + L[layer] + '</g>' : ''; }
    /* in a page CSS moves the arms onto the paper; a standalone picture that holds one has them moved here */
    function arm(cls, layer, k) {
      if (!L[layer]) return '';
      var move = alone && opts.doc ? ' transform="translate(' + num(P.hold[k]) + ' ' + num(P.hold[k + 1]) + ')"' : '';
      return '<g class="' + cls + '"' + move + '>' + L[layer] + '</g>';
    }
    var eyeFill = ink(D.eyeInk, alone);
    var eyes = D.eyes.map(function (e) { return '<g class="av-eye">' + e.map(function (r) { return rect(r, eyeFill); }).join('') + '</g>'; }).join('') +
      (D.capsules || []).map(function (c) {                     /* Grok's slanted eyes: rounded bars, turned; they blink along their own length */
        return '<g transform="rotate(' + c.rot + ' ' + num(c.cx) + ' ' + num(c.cy) + ')"><rect class="av-eye av-bar" x="' + num(c.cx - c.len / 2) + '" y="' + num(c.cy - c.wid / 2) + '" width="' + num(c.len) +
          '" height="' + num(c.wid) + '" rx="' + num(c.wid / 2) + '" fill="' + eyeFill + '" shape-rendering="geometricPrecision"/></g>';
      }).join('');

    /* small extras for poses: three squares that bounce while it thinks (to the right of the head and about level
       with its top, the owner's wish of 24 November 2026: "leaning right and lower, not centered at the top"), a drop
       for "oops", two sparks for "cheer". Where the squares stand is DOTS above: measured for each character. */
    var cx = D.body[0] + D.body[2] / 2, top = D.body[1], right = D.body[0] + D.body[2], sq = DOT.size, step = DOT.step;
    var at = DOTS[who] || [right + DOT.box[0], top + DOT.box[1]];
    var dots = '<g class="av-dots">' + [0, 1, 2].map(function (k) { return rect([at[0] + k * step, at[1], sq, sq], ink('think', alone), 'av-dot', ' style="--i:' + k + '"'); }).join('') + '</g>';
    var drop = '<g class="av-drop">' + rect([right - 0.25, top + 0.5, 0.75, 0.5], '#58b7f0') + rect([right - 0.5, top + 1, 1.25, 0.75], '#58b7f0') + '</g>';
    function spark(x, y, k) { return '<g class="av-spark" style="--i:' + k + '">' + rect([x + 0.5, y, 0.5, 1.5], '#f2b93b') + rect([x, y + 0.5, 1.5, 0.5], '#f2b93b') + '</g>'; }
    var sparks = '<g class="av-sparks">' + spark(D.body[0] - 2, top - 0.75, 0) + spark(right + 0.5, top - 1.5, 1) + '</g>';

    var size = alone || opts.sized !== false ? ' width="' + num(D.W * unit) + '" height="' + num(D.H * unit) + '"' : '';
    return '<svg class="av-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + num(D.W) + ' ' + num(D.H) + '"' + size +
      ' shape-rendering="crispEdges" role="img" aria-label="' + (opts.label || D.title) + '"' + (alone ? ' overflow="visible"' : '') + '>' +
      (D.defs ? '<defs>' + D.defs + '</defs>' : '') +
      '<g class="av-all">' + group('av-legs', 'legs') +
      '<g class="av-upper">' + group('av-body', 'body') +
      '<g class="av-face">' + group('av-facemark', 'face') + '<g class="av-eyes">' + eyes + '</g></g>' +
      (P.front ? '' : alone && !opts.doc ? '' : paper(D, alone)) +
      arm('av-arm av-arm-l', 'arm-l', 0) + arm('av-arm av-arm-r', 'arm-r', 2) +
      (P.front && !(alone && !opts.doc) ? paper(D, alone) : '') +   /* front: the page lies over the arms */
      /* the glasses over everything else, so that no page or arm cuts their corners off (the owner, of Claude reading:
         "the claude glasses should be full, the corners are missing, you put the hands in front, but that's a mistake") */
      (alone && !opts.glasses ? '' : glasses(D, alone)) + '</g>' +
      (alone ? '' : dots + drop + sparks) + '</g>' +
      /* furniture stands outside the group that hops and jumps: the judge's table stays on the ground */
      group('av-front', 'front') + (D.hit && !alone ? '<g class="av-hit">' + D.hit.map(function (r) { return rect(r, '#f2b93b'); }).join('') + '</g>' : '') + '</svg>';
  }

  var MAIN = ['claude', 'gpt', 'gemini', 'grok', 'kimi', 'human'];
  UST.avatar = {
    names: MAIN,
    extras: ['judge', 'friend', 'friend2'],                    /* the one that scores them, and the two guessers of the game between people */
    poses: ['idle', 'talk', 'think', 'read', 'cheer', 'oops', 'bang', 'strike'],
    inks: INK,
    dot: DOT, dots: DOTS,                                      /* for tools/place_dots.mjs */
    glassesTable: GLASSES, paperTable: PAPER,                  /* for trying other glasses and papers in a page */
    svg: svg,
    describe: describe, headAt: headAt,
    /* which character stands for a lab (data/games.js uses the same names) */
    forLab: { anthropic: 'claude', openai: 'gpt', google: 'gemini', 'x-ai': 'grok', moonshotai: 'kimi', human: 'human' },
    size: function (who, unit) { var D = describe(who, true); return { w: D.W * (unit || 8), h: D.H * (unit || 8), units: [D.W, D.H] }; }
  };

  /* ---- <ust-avatar> ---- */
  if (root.customElements && !root.customElements.get('ust-avatar')) {
    var count = 0;
    class UstAvatar extends root.HTMLElement {
      static get observedAttributes() { return ['who', 'unit', 'name', 'pose']; }
      connectedCallback() {
        if (this._seed == null) this._seed = (count++ * 0.381966) % 1;        /* a steady, different rhythm for each one */
        this.style.setProperty('--av-seed', this._seed.toFixed(3));
        this.draw();
      }
      attributeChangedCallback(key, was, now) {
        if (key === 'pose') { if (was !== now) this.dataset.prev = was || 'idle'; return; }
        if (this.isConnected && was !== now) this.draw();
      }
      draw() {
        var who = this.getAttribute('who') || 'claude', unit = parseFloat(this.getAttribute('unit')) || 0, name = this.getAttribute('name');
        var D = describe(who, false), hold = (PAPER[who] || { hold: [0, 0, 0, 0] }).hold;
        this.style.setProperty('--av-w', num(D.W));
        this.style.setProperty('--av-h', num(D.H));
        this.style.setProperty('--arm-lx', num(hold[0]) + 'px'); this.style.setProperty('--arm-ly', num(hold[1]) + 'px');
        this.style.setProperty('--arm-rx', num(hold[2]) + 'px'); this.style.setProperty('--arm-ry', num(hold[3]) + 'px');
        if (unit) this.style.setProperty('--av-unit', unit + 'px');
        this.innerHTML = '<span class="av-stand">' + svg(who, { sized: false, label: name || D.title }) + '</span>' + (name ? '<span class="av-name"></span>' : '');
        if (name) this.lastChild.textContent = name;
      }
    }
    root.customElements.define('ust-avatar', UstAvatar);
  }

  if (typeof module !== 'undefined' && module.exports) module.exports = UST.avatar;
})(typeof window !== 'undefined' ? window : globalThis);
