# The website

One page with five sections (Start, Findings, Ratings, Games, Method) and Play. Findings holds the side studies as its parts.

```bash
python3 -B tools/build_workbench_data.py --out site/inspect/data   # what Games, Studies and Limits read (not in the repository)
python3 -m http.server 8850 --bind 127.0.0.1 --directory site      # then open http://127.0.0.1:8850/
```

## Put it online

The site is a folder of static files with relative links, so any static host serves it as it is, once
`inspect/data/` has been built as above.

## What a visitor can do

- **Guess a secret.** Read a recorded message, type a guess, then watch yourself and two models answer on the same
  stage. Needs no key.
- **Write for a model.** Get a secret, write it with the allowed words, and see which models understand you. Needs
  an API key.
- **Watch two models.** Play a recorded game, or run a fresh one with your key.
- **What we found.** Five plots drawn from the repository's data.

A key stays in the browser and goes only to the provider it belongs to (OpenRouter, Anthropic, OpenAI or Google).

## How it is built

| Part | What it is |
|---|---|
| `index.html`, `assets/css/ust.css`, `assets/js/app.js` and the modules it imports | the page: the top bar, the sections and Play |
| `assets/css/home.css`, `assets/js/home.js` | an earlier one-page version, which `index.html` no longer loads |
| `assets/js/charts.js`, `data/charts.json` | the plots; the numbers are written by `tools/build_site_charts.py` from `data/` |
| `kit/` | the launch kit's stage: the characters, the mails, the judge, the recorded games. `kit/scenes/live.html` shows a game that was just played with the same scene the launch videos use |
| `play/js/` | the game engine: the harness's prompts, cleaning, parsing and scoring in JavaScript, and the provider calls |
| `data/recorded/` | recorded messages and what models answered, for "Guess a secret" |
| `play/data/challenge-*.json` | a fixed sample of messages, one per secret, drawn by seed without looking at any model's answer; "Guess a secret" serves these first, so that visitors' saved answers can be compared with the models'. The page passes over a message once it has shown the visitor its secret, and the first plot's examples are never test messages |

## The two pictures in the repository's README

The first is a frame of a recorded scene, cut to the stage:

```bash
node site/tools/snap.mjs /site/kit/scenes/empathy.html --wait 2500 --seek 33 --wait 700 --out /tmp/how-the-game-works.png
```

The second, `assets/img/a-surprising-decoding.png`, is the frame at 24.0 s of `media/launch.330s.4k.hevc.mp4`, the end of the
video's first game (Marie Curie), scaled to 1920 by 1080 pixels.

The tab icon (`favicon.ico`, `apple-touch-icon.png`) is the judge of `kit/assets/js/avatars.js` without its gavel, drawn
by `python3 -B site/tools/make_favicon.py site`.

## Check it

```bash
(cd site/play && node --experimental-vm-modules --no-warnings --test tests/*.test.mjs)   # the engine against the harness: 23 tests
node site/tools/snap.mjs /site/index.html --out /tmp/home.png --full                     # a picture of the page, with any console error
node site/play/tests/mock/server.mjs --port 8861 --root site                             # mock providers: open http://127.0.0.1:8861/index.html?mock
```

The engine rebuilds 193 recorded prompts byte for byte and cleans 361 recorded messages exactly as the harness did.
The calls to real providers have been exercised only against the mock: nobody has yet played with a real key.
