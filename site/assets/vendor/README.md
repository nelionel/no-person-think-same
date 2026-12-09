# Third-party files the page serves itself

Copied on 9 December 2026 so that opening the page never waits for another server
(with Google Fonts or jsDelivr 4 s late, the page took 4.2 s to appear instead of 0.23 s).

| Folder | What | From | License |
|---|---|---|---|
| `katex/` | KaTeX 0.16.11: `katex.min.js`, `katex.min.css`, its 20 woff2 fonts | the npm package `katex@0.16.11`, checked against the registry's sha512 | MIT (`katex/LICENSE`) |
| `fonts/` | IBM Plex Mono 400–600, Inter 400–800, Newsreader 400–600 and italic 400, every subset | Google Fonts, the same rules and files it serves a current browser (`fonts/fonts.css`) | SIL Open Font License 1.1, carried in each font file |
