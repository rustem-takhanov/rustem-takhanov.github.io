"""Shared drawing helpers for the figure plates: charts, graphs, grids and arrows.

Development tool, not part of the site build. It sits on top of
``kissing_figures/capdraw.py`` (SVG document with embedded fonts, the Cap Atlas
palette) and ``kissing_figures/platemath.py`` (formula typesetter). The figure
scripts next to this file import it:

    constraints_figures.py, hybrid_figures.py, closure_figures.py,
    kernels_figures.py, crf_figures.py, language_figures.py,
    learning_figures.py, latin_cubes_figures.py

Each of them is run from the source root (the folder containing the site
build script) with ``KISSING_FONT_DIR`` set as described in
``tools/kissing_figures/README.md`` and writes pre-generated SVG files to
``illustrations/<group>_svg/``.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'kissing_figures'))

import capdraw as cd  # noqa: E402
import platemath as pm  # noqa: E402

ORANGE, MAGENTA, GOLD, VIOLET, TEAL = cd.NET_A, cd.NET_B, cd.NET_C, cd.NET_D, cd.NET_E
FG, MUTED, RULE, BG, PANEL, CORE = cd.FG, cd.MUTED, cd.RULE, cd.BG, cd.PANEL, cd.CORE
WHITE = '#ffffff'
ACCENTS = (ORANGE, TEAL, MAGENTA, VIOLET, GOLD)
ILLUSTRATIONS = HERE.parent / 'illustrations'


def tint(colour, amount, base=BG):
    """Blend ``base`` towards ``colour`` (0 = base, 1 = colour)."""
    return cd.mix(base, colour, amount)


class Doc(cd.Doc):
    """capdraw.Doc whose text falls back to the math font for glyphs the requested font lacks."""

    def text(self, x, y, runs, size=14, fill=FG, anchor='start', role='sans', **kw):
        if isinstance(runs, str):
            runs = [(role, runs)]
        out = []
        for run in runs:
            for r, t in pm.split_coverage(run[0], run[1]):
                missing = [ch for ch in t if not pm.covers(r, ch)]
                if missing:
                    raise ValueError(f'No embedded font has {missing!r} (from {run[1]!r})')
                out.append((r, t) + tuple(run[2:]))
        super().text(x, y, out, size, fill, anchor, **kw)


def new(width, height, title, desc):
    return Doc(width, height, title, desc)


def save(doc, folder, name):
    out = ILLUSTRATIONS / folder
    out.mkdir(parents=True, exist_ok=True)
    svg = doc.svg()
    (out / f'{name}.svg').write_text(svg, encoding='utf-8')
    print(f'{name}.svg  {doc.w}x{doc.h}  {len(svg.encode()) // 1024} KB')


# --------------------------------------------------------------------------
# Text
# --------------------------------------------------------------------------
def label(d, x, y, s, size=12.5, fill=FG, anchor='start', role='sans', **kw):
    d.text(x, y, [(role, s)], size, fill, anchor, **kw)


def vlabel(d, x, y, s, size=11, fill=MUTED, anchor='start', role='sans'):
    """Text rotated a quarter turn anticlockwise about its anchor point (reads bottom to top)."""
    d.text(x, y, s, size=size, fill=fill, anchor=anchor, role=role,
           extra=f'transform="rotate(-90 {cd.fmt(x)} {cd.fmt(y)})"')


def head(d, x, y, s, size=13, fill=FG, anchor='start'):
    d.text(x, y, [('sans-sb', s)], size, fill, anchor)


def mono(d, x, y, s, size=11, fill=MUTED, anchor='start', role='mono'):
    d.text(x, y, [(role, s)], size, fill, anchor)


def math_(d, x, y, src, size=13.5, fill=FG, anchor='start', opacity=None):
    return pm.draw(d, x, y, src, size, fill, anchor, opacity)


def eyebrow(d, x, y, s, fill=MUTED, size=10.5):
    d.text(x, y, [('mono', s.upper())], size, fill, 'start', spacing='0.08em')


def text_width(role, s, size):
    return pm.advance(role, s, size)


def minus(v, fmt='{:g}'):
    """Number with a typographic minus."""
    return fmt.format(v).replace('-', '−')


# --------------------------------------------------------------------------
# Shapes
# --------------------------------------------------------------------------
def panel(d, x, y, w, h, fill=BG, rx=8, stroke='none'):
    d.rect(x, y, w, h, fill=fill, rx=rx, stroke=stroke)


def box(d, x, y, w, h, fill=WHITE, stroke=RULE, rx=6, width=1.0, dash=None):
    d.rect(x, y, w, h, fill=fill, stroke=stroke, width=width, rx=rx, dash=dash)


def _head(d, x2, y2, ang, colour, width, head):
    tip = [(x2 - head * math.cos(ang - 0.42), y2 - head * math.sin(ang - 0.42)), (x2, y2),
           (x2 - head * math.cos(ang + 0.42), y2 - head * math.sin(ang + 0.42))]
    d.polyline(tip, stroke=colour, width=width)


def arrow(d, pts, colour=FG, width=1.3, head=6.5, dash=None, opacity=None):
    """Polyline with an arrow head at its last point."""
    d.polyline(pts, stroke=colour, width=width, dash=dash, opacity=opacity)
    (x1, y1), (x2, y2) = pts[-2], pts[-1]
    _head(d, x2, y2, math.atan2(y2 - y1, x2 - x1), colour, width, head)


def arc(d, p, q, bend=0.25, colour=FG, width=1.3, head=0.0, dash=None, opacity=None):
    """Quadratic curve from p to q bulging to the left of p->q by ``bend`` times the length."""
    (x1, y1), (x2, y2) = p, q
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    dx, dy = x2 - x1, y2 - y1
    cx, cy = mx + bend * dy, my - bend * dx
    d.path(f'M{cd.fmt(x1)} {cd.fmt(y1)} Q{cd.fmt(cx)} {cd.fmt(cy)} {cd.fmt(x2)} {cd.fmt(y2)}',
           stroke=colour, width=width, dash=dash, opacity=opacity)
    if head:
        _head(d, x2, y2, math.atan2(y2 - cy, x2 - cx), colour, width, head)
    return cx, cy


def trim(p, q, r1, r2):
    """Segment p-q shortened by r1 at p and r2 at q."""
    (x1, y1), (x2, y2) = p, q
    L = math.hypot(x2 - x1, y2 - y1) or 1.0
    ux, uy = (x2 - x1) / L, (y2 - y1) / L
    return (x1 + ux * r1, y1 + uy * r1), (x2 - ux * r2, y2 - uy * r2)


def edge(d, p, q, r1=11, r2=11, colour=FG, width=1.3, head=0.0, dash=None, bend=0.0, opacity=None):
    """Edge between two round nodes of radii r1, r2 (optionally bent, optionally directed)."""
    a, b = trim(p, q, r1, r2)
    if bend:
        arc(d, a, b, bend, colour, width, head, dash, opacity)
    elif head:
        arrow(d, [a, b], colour, width, head, dash, opacity)
    else:
        d.line(a[0], a[1], b[0], b[1], colour, width, dash=dash, opacity=opacity)


def node(d, x, y, r=11, text=None, fill=WHITE, stroke=FG, width=1.3, size=12, tfill=FG, role='sans-m', dash=None):
    d.circle(x, y, r, fill=fill, stroke=stroke, width=width, dash=dash)
    if text is not None:
        d.text(x, y + size * 0.35, [(role, str(text))], size, tfill, 'middle')


def tick_mark(d, x, y, s=5, colour=TEAL, width=1.8):
    d.polyline([(x - s, y), (x - s * 0.3, y + s * 0.7), (x + s, y - s * 0.8)], stroke=colour, width=width)


def cross_mark(d, x, y, s=4.5, colour=MAGENTA, width=1.8):
    d.line(x - s, y - s, x + s, y + s, colour, width)
    d.line(x - s, y + s, x + s, y - s, colour, width)


def swatch_line(d, x, y, colour, width=2.0, dash=None, length=20):
    d.line(x, y - 4, x + length, y - 4, colour, width, dash=dash)
    return length + 6


def swatch_dot(d, x, y, colour, r=3.6, stroke=None):
    if stroke:
        d.circle(x + r, y - 4, r, fill=colour, stroke=stroke, width=1)
    else:
        d.circle(x + r, y - 4, r, fill=colour)
    return 2 * r + 6


def swatch_box(d, x, y, colour, s=10, stroke='none'):
    d.rect(x, y - s + 1, s, s, fill=colour, rx=2, stroke=stroke)
    return s + 6


def cells(d, x, y, cw, ch, rows, cols, fill, gap=1.5, rx=2.5, text=None, size=10.5, tfill=None, role='mono'):
    """Grid of rounded cells. ``fill(i, j)`` gives a colour (None = skip); ``text(i, j)`` an optional label."""
    for i in range(rows):
        for j in range(cols):
            c = fill(i, j)
            if c is None:
                continue
            cx, cy = x + j * cw, y + i * ch
            d.rect(cx + gap / 2, cy + gap / 2, cw - gap, ch - gap, fill=c, rx=rx)
            if text is not None:
                t = text(i, j)
                if t:
                    col = tfill(i, j) if callable(tfill) else (tfill or FG)
                    d.text(cx + cw / 2, cy + ch / 2 + size * 0.36, [(role, t)], size, col, 'middle')


# --------------------------------------------------------------------------
# Axes
# --------------------------------------------------------------------------
class Axes:
    """A rectangular plot area with linear or logarithmic scales."""

    def __init__(self, d, x, y, w, h, xlim, ylim, xlog=False, ylog=False, fill=BG, rx=4, pad=0):
        self.d, self.x, self.y, self.w, self.h = d, x, y, w, h
        self.xlim, self.ylim, self.xlog, self.ylog, self.pad = xlim, ylim, xlog, ylog, pad
        if fill:
            d.rect(x, y, w, h, fill=fill, rx=rx)
        self._clip = d.uid('clip')
        d.defs.append(f'<clipPath id="{self._clip}"><rect x="{cd.fmt(x)}" y="{cd.fmt(y)}" width="{cd.fmt(w)}" height="{cd.fmt(h)}"/></clipPath>')

    @staticmethod
    def _t(v, lim, log):
        v = np.asarray(v, float)
        if log:
            return (np.log10(v) - math.log10(lim[0])) / (math.log10(lim[1]) - math.log10(lim[0]))
        return (v - lim[0]) / (lim[1] - lim[0])

    def X(self, v):
        return self.x + self.pad + (self.w - 2 * self.pad) * self._t(v, self.xlim, self.xlog)

    def Y(self, v):
        return self.y + self.h - self.pad - (self.h - 2 * self.pad) * self._t(v, self.ylim, self.ylog)

    def _clipped(self, fn):
        self.d.add(f'<g clip-path="url(#{self._clip})">')
        fn()
        self.d.add('</g>')

    # ---- guides ----
    def xticks(self, vals, labels=None, size=11, grid=False, fill=MUTED, math=False, tick=4, dy=15):
        for i, v in enumerate(vals):
            px = float(self.X(v))
            if grid:
                self.d.line(px, self.y, px, self.y + self.h, RULE, 0.7)
            if tick:
                self.d.line(px, self.y + self.h, px, self.y + self.h + tick, MUTED, 1)
            s = labels[i] if labels is not None else minus(v)
            if math:
                pm.draw(self.d, px, self.y + self.h + dy + 1, s, size + 1, fill, 'middle')
            else:
                self.d.text(px, self.y + self.h + dy, [('mono', s)], size, fill, 'middle')

    def yticks(self, vals, labels=None, size=11, grid=True, fill=MUTED, math=False, dx=7):
        for i, v in enumerate(vals):
            py = float(self.Y(v))
            if grid:
                self.d.line(self.x, py, self.x + self.w, py, RULE, 0.7)
            s = labels[i] if labels is not None else minus(v)
            if math:
                pm.draw(self.d, self.x - dx, py + 4, s, size + 1, fill, 'end')
            else:
                self.d.text(self.x - dx, py + 4, [('mono', s)], size, fill, 'end')

    def xlabel(self, src, size=12.5, fill=MUTED, dy=36):
        pm.draw(self.d, self.x + self.w / 2, self.y + self.h + dy, src, size, fill, 'middle')

    def title(self, src, size=12.5, fill=MUTED, dy=-9, anchor='start'):
        x = self.x if anchor == 'start' else self.x + self.w / 2
        pm.draw(self.d, x, self.y + dy, src, size, fill, anchor)

    def hline(self, v, colour=RULE, width=1.0, dash=None):
        py = float(self.Y(v))
        self.d.line(self.x, py, self.x + self.w, py, colour, width, dash=dash)

    def vline(self, v, colour=RULE, width=1.0, dash=None):
        px = float(self.X(v))
        self.d.line(px, self.y, px, self.y + self.h, colour, width, dash=dash)

    # ---- marks ----
    def line(self, xs, ys, colour=FG, width=1.6, dash=None, opacity=None):
        pts = list(zip(self.X(xs), self.Y(ys)))
        self._clipped(lambda: self.d.polyline(pts, stroke=colour, width=width, dash=dash, opacity=opacity))

    def dots(self, xs, ys, r=3.0, fill=FG, stroke=None, opacity=None, width=1.0):
        for a, b in zip(np.atleast_1d(self.X(xs)), np.atleast_1d(self.Y(ys))):
            if stroke:
                self.d.circle(a, b, r, fill=fill, stroke=stroke, width=width, opacity=opacity)
            else:
                self.d.circle(a, b, r, fill=fill, opacity=opacity)

    def band(self, xs, lo, hi, fill, opacity=None):
        up = list(zip(self.X(xs), self.Y(hi)))
        down = list(zip(self.X(xs), self.Y(lo)))[::-1]
        dpath = 'M' + ' L'.join(f'{cd.fmt(a)} {cd.fmt(b)}' for a, b in up + down) + 'Z'
        self._clipped(lambda: self.d.path(dpath, fill=fill, opacity=opacity))

    def area(self, xs, ys, base, fill, opacity=None):
        self.band(xs, np.full(len(np.atleast_1d(xs)), base, float), ys, fill, opacity)

    def bar(self, x0, x1, y0, y1, fill, rx=1.5, opacity=None):
        ax, bx = float(self.X(x0)), float(self.X(x1))
        ay, by = float(self.Y(y0)), float(self.Y(y1))
        self.d.rect(min(ax, bx), min(ay, by), abs(bx - ax), abs(by - ay), fill=fill, rx=rx, opacity=opacity)

    def text(self, xv, yv, s, size=11.5, fill=FG, anchor='start', dx=0, dy=0, role='sans'):
        self.d.text(float(self.X(xv)) + dx, float(self.Y(yv)) + dy, [(role, s)], size, fill, anchor)

    def math(self, xv, yv, src, size=12.5, fill=FG, anchor='start', dx=0, dy=0):
        return pm.draw(self.d, float(self.X(xv)) + dx, float(self.Y(yv)) + dy, src, size, fill, anchor)


def log_ticks(lo, hi, step=1):
    """Powers of ten between lo and hi with platemath labels."""
    a, b = math.ceil(math.log10(lo) - 1e-9), math.floor(math.log10(hi) + 1e-9)
    es = list(range(a, b + 1, step))
    return [10.0 ** e for e in es], ['1' if e == 0 else ('10' if e == 1 else r'10^{%d}' % e) for e in es]


def circle_layout(n, cx, cy, r, start=-90.0):
    return [(cx + r * math.cos(math.radians(start + 360.0 * i / n)),
             cy + r * math.sin(math.radians(start + 360.0 * i / n))) for i in range(n)]


def run(makers, argv=None):
    """Command line of a figure script: no argument draws every plate, otherwise the named ones."""
    import sys
    names = (argv if argv is not None else sys.argv[1:]) or list(makers)
    for name in names:
        makers[name]()
