#!/usr/bin/env python3
"""The site's tab icon: the judge of the launch kit, without its gavel and table, as large as the icon allows.

    python3 -B site/tools/make_favicon.py site      # writes site/favicon.ico and site/apple-touch-icon.png

The grid, inks and eyes are those of `judge` in kit/assets/js/avatars.js, columns 0 to 11: the judge alone, at rest,
without glasses. With an empty row above and below it is 12 cells square, and each size is drawn in whole pixels:
16 and 32 px give their extra pixels to the same columns and rows on both sides, so the judge stays symmetric; 48 px
is 4 px a cell. favicon.ico holds the three sizes; apple-touch-icon.png is 180 px on white. Needs Pillow.
"""
import os
import sys

from PIL import Image, ImageDraw

GRID = ['..wvwwvwwv..',
        '.w########w.',
        '.v########v.',
        '.w########w.',
        'aARRRWWRRRBb',
        'aARRRWWRRRBb',
        '..RRRRRRRR..',
        '..RRRRRRRR..',
        '..L.L..L.L..',
        '..L.L..L.L..']
GRID = ['.' * 12] + GRID + ['.' * 12]          # 12 by 12
CLAWD, ROBE = '#d97757', '#1d1d24'
INK = {'#': CLAWD, 'L': CLAWD, 'a': CLAWD, 'b': CLAWD, 'R': ROBE, 'A': ROBE, 'B': ROBE, 'W': '#ffffff', 'w': '#d9d5cb',
       'v': '#b5b0a4'}
EYES, EYE = {(3, 3), (8, 3)}, '#0d0d0d'
N = 12
# pixels per column (and per row) at each size; each list is the same read from either end
WIDTHS = {16: [1, 1, 2, 1, 1, 2, 2, 1, 1, 2, 1, 1],
          32: [2, 3, 3, 3, 3, 2, 2, 3, 3, 3, 3, 2],
          48: [4] * 12}


def ink(x, y):
    c = GRID[y][x]
    return None if c == '.' else EYE if (x, y) in EYES else INK[c]


def raster(widths, size=None, background=(0, 0, 0, 0)):
    side = sum(widths)
    size = size or side
    im = Image.new('RGBA', (size, size), background)
    draw = ImageDraw.Draw(im)
    o = (size - side) // 2
    edges = [o + sum(widths[:i]) for i in range(N + 1)]
    for y in range(N):
        for x in range(N):
            col = ink(x, y)
            if col:
                draw.rectangle([edges[x], edges[y], edges[x + 1] - 1, edges[y + 1] - 1], fill=col)
    return im


def main(out):
    assert all(sum(w) == s and w == w[::-1] for s, w in WIDTHS.items())
    sizes = [raster(WIDTHS[s]) for s in (16, 32, 48)]
    sizes[2].save(os.path.join(out, 'favicon.ico'), sizes=[(16, 16), (32, 32), (48, 48)], append_images=sizes[:2])
    raster([13] * N, 180, (255, 255, 255, 255)).convert('RGB').save(os.path.join(out, 'apple-touch-icon.png'), optimize=True)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'site')
