"""Figure plate for "Latin cubes of order 4 and 4320-point quaternionic constructions in R^16".

Development tool, not part of the site build (see tools/constraints_figures.py for how to run it):

    KISSING_FONT_DIR=/path/to/fonts python3 tools/latin_cubes_figures.py

The script builds one arrangement of the family from the definitions of the paper (arXiv:2611.00927)
and checks its size, its largest inner product, its symmetry and its frame operator before drawing.
The SVG files go to illustrations/latin_cubes_svg/.
"""
from __future__ import annotations

import itertools
import math

import numpy as np

import platekit as pk
from platekit import (BG, FG, GOLD, MAGENTA, MUTED, ORANGE, PANEL, RULE, TEAL, VIOLET, WHITE, cd, pm)

FOLDER = 'latin_cubes_svg'
NAMES = ['1', 'i', 'j', 'k']
KFILL = [pk.tint(TEAL, 0.3, WHITE), pk.tint(GOLD, 0.5, WHITE), pk.tint(ORANGE, 0.55, WHITE), pk.tint(VIOLET, 0.45, WHITE)]


def qmul(a, b):
    a0, a1, a2, a3 = a
    b0, b1, b2, b3 = b
    return np.array([a0 * b0 - a1 * b1 - a2 * b2 - a3 * b3, a0 * b1 + a1 * b0 + a2 * b3 - a3 * b2,
                     a0 * b2 - a1 * b3 + a2 * b0 + a3 * b1, a0 * b3 + a1 * b2 - a2 * b1 + a3 * b0])


UNITS = [np.eye(4)[i] for i in range(4)]                     # 1, i, j, k
Q8 = [s * u for u in UNITS for s in (1, -1)]
OMEGA = np.array([0.5, 0.5, 0.5, 0.5])
TAU = np.array([1, 1, 0, 0]) / math.sqrt(2)


def power(q, r):
    out = np.array([1.0, 0, 0, 0])
    for _ in range(r):
        out = qmul(q, out)
    return out


C_LEVEL = [[qmul(power(OMEGA, r), q) for q in Q8] for r in range(3)]
D_LEVEL = [[qmul(TAU, c) for c in C_LEVEL[r]] for r in range(3)]


def latin_cube():
    """The words (a, b, c, a + b + c) over the Klein four-group, written with indices 0..3 and XOR."""
    return [(a, b, c, a ^ b ^ c) for a in range(4) for b in range(4) for c in range(4)]


def embed(u, q):
    x = np.zeros(16)
    x[4 * u:4 * u + 4] = q
    return x


def arrangement():
    A = latin_cube()
    assert len(A) == 64 and all(sum(x != y for x, y in zip(w, v)) >= 2 for w in A for v in A if w != v)
    E = [embed(u, c) for u in range(4) for r in range(3) for c in C_LEVEL[r]]
    Y = [(embed(u, d) + embed(v, d2)) / math.sqrt(2)
         for u in range(4) for v in range(u + 1, 4) for r in range(3) for d in D_LEVEL[r] for d2 in D_LEVEL[r]]
    M = []
    for r in range(3):
        basis = [qmul(power(OMEGA, r), UNITS[a]) for a in range(4)]
        for word in A:
            for signs in itertools.product((1, -1), repeat=4):
                M.append(np.concatenate([0.5 * s * basis[a] for s, a in zip(signs, word)]))
    return np.array(E), np.array(Y), np.array(M)


def verify():
    E, Y, M = arrangement()
    X = np.concatenate([E, Y, M])
    assert (len(E), len(Y), len(M), len(X)) == (96, 1152, 3072, 4320)
    assert np.abs((X ** 2).sum(axis=1) - 1).max() < 1e-12
    G = (X @ X.T).astype(np.float32)
    np.fill_diagonal(G, -2)
    top = float(G.max())
    assert top <= 0.5 + 1e-6
    keys = {tuple(np.round(x, 6)) for x in X}
    assert len(keys) == 4320 and all(tuple(np.round(-x, 6) + 0.0) in keys for x in X)
    F = X.T @ X
    assert np.abs(F - 270 * np.eye(16)).max() < 1e-9
    for r in range(3):                                       # the classes give an orthonormal basis at every level
        B = np.array([qmul(power(OMEGA, r), UNITS[a]) for a in range(4)])
        assert np.abs(B @ B.T - np.eye(4)).max() < 1e-12
    vals, counts = np.unique(np.round(G[G > -1.5], 4), return_counts=True)
    half = int(counts[np.argmin(np.abs(vals - 0.5))])
    return dict(sizes=(96, 1152, 3072), top=top, hist=list(zip(vals.tolist(), counts.tolist())), contacts=half // 4320,
                contacts_exact=half % 4320 == 0)


def strip(d, x, y, cells, w=58, h=30, gap=6, scale=None):
    for k, (text, fill) in enumerate(cells):
        d.rect(x + k * (w + gap), y, w, h, fill=fill, stroke=FG if text else RULE, width=1.0, rx=5)
        if text:
            pk.label(d, x + k * (w + gap) + w / 2, y + h / 2 + 4, text, 11, FG, 'middle')
        else:
            pk.mono(d, x + k * (w + gap) + w / 2, y + h / 2 + 4, '0', 10.5, MUTED, 'middle')
    if scale:
        pk.label(d, x - 10, y + h / 2 + 4, scale, 12, FG, 'end')


def fig_hero(info):
    A = latin_cube()
    F = {(a, b, c): f for a, b, c, f in A}
    d = pk.new(900, 560, 'A Latin cube of order four and the three kinds of points of the 4320-point arrangement',
               'Left: four four-by-four layers of a Latin cube over the symbols 1, i, j, k; every symbol occurs once in '
               'every row, column and file. Right: three rows of four blocks showing how a point of each kind fills '
               'the four quaternionic blocks of a vector with sixteen coordinates: one block, two blocks, or all four.')
    pk.panel(d, 18, 16, 372, 528)
    pk.eyebrow(d, 36, 40, 'A Latin cube of order 4')
    pk.label(d, 36, 64, 'Sixty-four words (a, b, c, d): fixing any three', 11.5, MUTED)
    pk.label(d, 36, 80, 'letters determines the fourth.', 11.5, MUTED)
    cs = 30
    for c in range(4):
        x0 = 62 + (c % 2) * 166
        y0 = 128 + (c // 2) * 176
        pk.label(d, x0, y0 - 26, f'layer c = {NAMES[c]}', 11.5, FG, role='sans-m')
        for a in range(4):
            pk.mono(d, x0 - 8, y0 + a * cs + cs / 2 + 3, NAMES[a], 10, MUTED, 'end')
            pk.mono(d, x0 + a * cs + cs / 2 - 1, y0 - 7, NAMES[a], 10, MUTED, 'middle')
            for b in range(4):
                f = F[a, b, c]
                d.rect(x0 + b * cs, y0 + a * cs, cs - 2, cs - 2, fill=KFILL[f], stroke=FG, width=0.8, rx=3)
                pk.mono(d, x0 + b * cs + cs / 2 - 1, y0 + a * cs + cs / 2 + 3.5, NAMES[f], 11, FG, 'middle')
    for a in range(4):                                       # Latin in all three directions
        for b in range(4):
            assert len({F[a, b, c] for c in range(4)}) == len({F[a, c, b] for c in range(4)}) == len({F[c, a, b] for c in range(4)}) == 4
    pk.label(d, 36, 482, 'rows: a, columns: b, entry: d. The symbols stand for the', 11, MUTED)
    pk.label(d, 36, 498, 'four classes ±1, ±i, ±j, ±k of the quaternion group.', 11, MUTED)
    pk.label(d, 36, 522, 'There are 55,296 Latin cubes of order 4.', 11, FG, role='sans-m')
    # ---- right
    pk.panel(d, 404, 16, 478, 528)
    pk.eyebrow(d, 422, 40, 'Three kinds of points in sixteen dimensions')
    pk.label(d, 422, 64, 'A vector is four blocks of four coordinates, each block a quaternion.', 11.5, MUTED)
    x0 = 562
    rows = [
        ('E', '96', [('24-cell C', pk.tint(TEAL, 0.3, WHITE)), ('', BG), ('', BG), ('', BG)], None,
         ['one block holds a vertex of the', '24-cell C, the others are zero']),
        ('Y', '1152', [('24-cell D', pk.tint(GOLD, 0.5, WHITE)), ('24-cell D', pk.tint(GOLD, 0.5, WHITE)), ('', BG), ('', BG)],
         '1/√2 ×',
         ['two blocks hold vertices of the second', '24-cell D, from levels matched by a permutation']),
        ('M', '3072', [(f'±{NAMES[a]}', KFILL[a]) for a in (1, 3, 0, 2)], '½ ×',
         ['all four blocks: the classes spell a word of a', 'Latin cube, with any signs, at one of three levels']),
    ]
    assert (1, 3, 0, 2) in A
    for k, (name, count, cells, scale, text) in enumerate(rows):
        y = 104 + k * 124
        pk.label(d, 422, y + 16, name, 20, FG, role='sans-m')
        pk.mono(d, 422, y + 38, count, 12, ORANGE)
        pk.label(d, 422 + pk.text_width('mono', count, 12) + 7, y + 38, 'points', 11, MUTED)
        strip(d, x0, y, cells, scale=scale)
        for j, t in enumerate(text):
            pk.label(d, x0, y + 52 + 15 * j, t, 11, MUTED)
    d.line(422, 468, 864, 468, RULE, 1)
    pk.label(d, 422, 492, f'Checked for this page: 4320 unit vectors, closed under x → −x, no inner product', 11, FG)
    pk.label(d, 422, 508, 'above ½, and the sum of the projections onto the points equals 270 times the identity.', 11, FG)
    return d


def fig_hist(info):
    hist = [(v, c) for v, c in info['hist']]
    d = pk.new(460, 330, 'Inner products between distinct points of the arrangement',
               'A dot for every value of the inner product between two distinct points, from minus one to one half, '
               'at the number of ordered pairs on a logarithmic axis, each labelled with its count: 4320 pairs at '
               'minus one, 1.21 million at plus and minus one half, 4.42 million at plus and minus one quarter and '
               '7.39 million at zero. No value lies to the right of one half.')
    pk.panel(d, 14, 14, 432, 302)
    pk.label(d, 30, 40, 'All 18.66 million ordered pairs of distinct points: how often', 11.5, FG)
    pk.label(d, 30, 56, 'each inner product occurs. None exceeds ½.', 11.5, FG)
    total = sum(c for _, c in hist)
    assert total == 4320 * 4319 and abs(total / 1e6 - 18.66) < 0.005
    ax = pk.Axes(d, 70, 84, 350, 164, (-1.1, 0.64), (1e3, 3e7), ylog=True)
    tv, tl = pk.log_ticks(1e3, 1e7, 1)
    ax.yticks(tv, tl, math=True)
    ax.xticks([-1, -0.5, -0.25, 0, 0.25, 0.5], ['−1', '−½', '−¼', '0', '¼', '½'], size=11.5)
    ax.vline(0.5, FG, 1.0, dash='4 3')

    def short(c):
        return f'{c:,}' if c < 1e5 else f'{c / 1e6:.2f}M'
    for v, c in hist:
        touching = abs(v - 0.5) < 1e-6
        colour = ORANGE if touching else TEAL
        d.line(ax.X(v), ax.Y(1e3), ax.X(v), ax.Y(c), pk.tint(colour, 0.55), 1.6)
        ax.dots([v], [c], r=4.2, fill=colour, stroke=BG, width=1.2)
        if touching:                                          # beside the dot: the dashed line runs above it
            ax.text(v, c, short(c), 10.5, colour, 'end', dx=-9, dy=-5, role='sans-m')
        elif c < 1e4:                                         # beside the dot: a grid line runs above it
            ax.text(v, c, short(c), 10.5, FG, 'start', dx=9, dy=4)
        else:
            ax.text(v, c, short(c), 10.5, FG, 'middle', dy=-10)
    pk.label(d, 245, 284, 'inner product', 11, MUTED, 'middle')
    half = dict((round(v, 4), c) for v, c in hist)[0.5]
    pk.label(d, 30, 304, f'{half:,} ordered pairs at exactly ½: the touching spheres', 11, MUTED)
    return d, half


def make_latin():
    info = verify()
    pk.save(fig_hero(info), FOLDER, 'latin-cubes-4320')
    f, half = fig_hist(info)
    pk.save(f, FOLDER, 'latin-cubes-4320-inner-products')
    print('  sizes', info['sizes'], '| largest inner product %.6f' % info['top'], '| pairs at 1/2:', half, 'per point',
          half / 4320)
    print('  inner products:', [(round(v, 4), c) for v, c in info['hist']])


MAKERS = {'latin-cubes-4320': make_latin}

if __name__ == '__main__':
    pk.run(MAKERS)
