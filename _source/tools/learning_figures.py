"""Figure plates for five papers on learning theory and manifold learning.

Development tool, not part of the site build (see tools/constraints_figures.py for how to run it):

    KISSING_FONT_DIR=/path/to/fonts python3 tools/learning_figures.py [slug ...]

Everything drawn is computed here and checked by the assertions next to each computation; all
random seeds are fixed. The SVG files go to illustrations/learning_svg/.

Papers: sample-monotonization (arXiv:0705.2765), dimension-reduction-distributions (arXiv:1903.05083),
autoencoders-jacobian-rank (arXiv:2306.14194), gradient-descent-high-frequency (arXiv:2310.12660),
pairwise-independence (IACR CiC 1(3):32).
"""
from __future__ import annotations

import base64
import io
import itertools
import math

import numpy as np

import platekit as pk
from platekit import (BG, FG, GOLD, MAGENTA, MUTED, ORANGE, PANEL, RULE, TEAL, VIOLET, WHITE, cd, pm)

FOLDER = 'learning_svg'
LABEL_FILL = (pk.tint(TEAL, 0.25, WHITE), pk.tint(GOLD, 0.6, WHITE), ORANGE)


def heat_image(d, x, y, w, h, values, colour=TEAL, vmax=None):
    """A matrix as an embedded PNG (row 0 on top), shaded from the background to ``colour``."""
    from PIL import Image
    v = np.asarray(values, float)
    v = np.clip(v / (vmax or v.max()), 0, 1)
    a = np.array([int(BG[i:i + 2], 16) for i in (1, 3, 5)], float)
    b = np.array([int(colour[i:i + 2], 16) for i in (1, 3, 5)], float)
    rgb = (a[None, None, :] + (b - a)[None, None, :] * v[:, :, None]).round().astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(rgb, 'RGB').save(buf, format='PNG')
    data = base64.b64encode(buf.getvalue()).decode('ascii')
    d.add(f'<image x="{cd.fmt(x)}" y="{cd.fmt(y)}" width="{cd.fmt(w)}" height="{cd.fmt(h)}" preserveAspectRatio="none" '
          f'image-rendering="pixelated" href="data:image/png;base64,{data}"/>')


# ==========================================================================
# sample-monotonization
# ==========================================================================
def make_sample(rng, n, noise):
    X = rng.uniform(0.04, 0.96, size=(n, 2))
    s = X.sum(axis=1)
    y = (s > 0.78).astype(int) + (s > 1.22).astype(int)
    flip = rng.random(n) < noise
    y[flip] = (y[flip] + rng.integers(1, 3, size=flip.sum())) % 3
    return X, y


def defects(X, y):
    """Pairs (i, j): object i is at least object j in both features but has a strictly smaller label."""
    n = len(y)
    return [(i, j) for i in range(n) for j in range(n)
            if i != j and (X[i] >= X[j]).all() and y[i] < y[j]]


def largest_monotone(n, pairs):
    """Size of a largest defect-free subset: the defect relation is a strict partial order, so this is its
    largest antichain, n minus a maximum matching of the bipartite graph of the relation (Dilworth)."""
    P = set(pairs)
    assert all((a, c) in P for a, b in pairs for b2, c in pairs if b == b2), 'the defect relation is transitive'
    adj = [[j for i2, j in pairs if i2 == i] for i in range(n)]
    match_r = [-1] * n

    def augment(u, seen):
        for v in adj[u]:
            if v not in seen:
                seen.add(v)
                if match_r[v] < 0 or augment(match_r[v], seen):
                    match_r[v] = u
                    return True
        return False

    size = sum(augment(u, set()) for u in range(n))
    return n - size


def largest_independent(n, pairs):
    """Exact maximum independent set of the defect graph by branching (independent check, also returns a set)."""
    nb = [set() for _ in range(n)]
    for a, b in pairs:
        nb[a].add(b)
        nb[b].add(a)
    best = [set()]

    def go(cand, chosen):
        if len(chosen) + len(cand) <= len(best[0]):
            return
        if not cand:
            best[0] = set(chosen)
            return
        v = max(cand, key=lambda u: len(nb[u] & cand))
        if not nb[v] & cand:                                # no edges left: take everything
            best[0] = set(chosen) | cand
            return
        go(cand - {v} - nb[v], chosen | {v})
        go(cand - {v}, chosen)

    go(set(range(n)), set())
    return best[0]


def mono_example():
    rng = np.random.default_rng(705)
    X, y = make_sample(rng, 34, 0.2)
    pairs = defects(X, y)
    keep = largest_independent(len(y), pairs)
    assert len(keep) == largest_monotone(len(y), pairs)
    assert not any(i in keep and j in keep for i, j in pairs)
    return dict(X=X, y=y, pairs=pairs, keep=keep)


def staircase(points):
    """Outline of the union of the upper-right quadrants of the points inside the unit square."""
    pts = sorted(points, key=lambda p: (p[0], -p[1]))
    front, low = [], 2.0
    for x, yv in pts:                                        # minimal points, left to right, decreasing height
        if yv < low:
            front.append((x, yv))
            low = yv
    if not front:
        return []
    out = [(front[0][0], 1.0)]
    for k, (x, yv) in enumerate(front):
        out.append((x, yv))
        nx = front[k + 1][0] if k + 1 < len(front) else 1.0
        out.append((nx, yv))
    out += [(1.0, 1.0)]
    return out


def fig_mono_hero():
    ex = mono_example()
    X, y, pairs, keep = ex['X'], ex['y'], ex['pairs'], ex['keep']
    n = len(y)
    d = pk.new(900, 520, 'A sample with order violations and its largest monotone part',
               'Left: 34 objects in the plane with three ordered labels; lines join pairs in which an object that is '
               'larger in both features has a smaller label. Right: the largest subset without such pairs; the '
               'removed objects are crossed out, and the background shows a monotone rule that agrees with all '
               'remaining objects.')
    panels = [(18, 'A sample that violates the order'), (456, 'Its largest monotone part')]
    S = 330
    for k, (px, title) in enumerate(panels):
        pk.panel(d, px, 16, 426, 488)
        pk.eyebrow(d, px + 18, 40, title)
        x0, y0 = px + 62, 68
        P = lambda p: (x0 + S * p[0], y0 + S * (1 - p[1]))
        d.rect(x0, y0, S, S, fill=WHITE, stroke=RULE, width=1.0, rx=2)
        if k == 1:
            for level in (1, 2):
                poly = staircase([X[i] for i in keep if y[i] >= level])
                if poly:
                    d.path('M' + ' L'.join(f'{cd.fmt(P(p)[0])} {cd.fmt(P(p)[1])}' for p in poly) + 'Z',
                           fill=pk.tint(GOLD, 0.22, WHITE) if level == 1 else pk.tint(ORANGE, 0.3, WHITE))
            d.rect(x0, y0, S, S, fill='none', stroke=RULE, width=1.0, rx=2)
        else:
            for i, j in pairs:
                (ax, ay), (bx, by) = P(X[i]), P(X[j])
                d.line(ax, ay, bx, by, MAGENTA, 0.9, opacity=0.55)
        for i in range(n):
            cx, cy = P(X[i])
            if k == 1 and i not in keep:
                d.circle(cx, cy, 5.2, fill=WHITE, stroke=MUTED, width=1.0)
                pk.cross_mark(d, cx, cy, 3.2, MAGENTA, 1.4)
            else:
                d.circle(cx, cy, 5.2, fill=LABEL_FILL[y[i]], stroke=FG, width=1.0)
        pk.label(d, x0 + S / 2, y0 + S + 18, 'first feature', 11, MUTED, 'middle')
        pk.vlabel(d, x0 - 10, y0 + S / 2 + 34, 'second feature', 11, MUTED)
        yk = y0 + S + 44
        x = px + 18
        if k == 0:
            for lab, name in enumerate(('label 1', 'label 2', 'label 3')):
                d.circle(x + 5, yk - 4, 5, fill=LABEL_FILL[lab], stroke=FG, width=1.0)
                pk.label(d, x + 15, yk, name, 11, MUTED)
                x += 70
            x += 8
            x += pk.swatch_line(d, x, yk, MAGENTA, 0.9)
            pk.label(d, x, yk, 'order violated', 11, MUTED)
            pk.label(d, px + 18, yk + 22, f'{n} objects, {len(pairs)} violating pairs', 11.5, FG, role='sans-m')
        else:
            d.circle(x + 5, yk - 4, 5, fill=WHITE, stroke=MUTED, width=1.0)
            pk.cross_mark(d, x + 5, yk - 4, 3.2, MAGENTA, 1.4)
            pk.label(d, x + 15, yk, 'removed', 11, MUTED)
            x += 78
            for col, name in ((pk.tint(GOLD, 0.22, WHITE), 'rule says at least 2'), (pk.tint(ORANGE, 0.3, WHITE), 'rule says 3')):
                d.rect(x, yk - 10, 14, 12, fill=col, stroke=RULE, width=0.8, rx=2)
                pk.label(d, x + 20, yk, name, 11, MUTED)
                x += 138
            pk.label(d, px + 18, yk + 22, f'{len(keep)} objects kept, {n - len(keep)} removed: no smaller removal works', 11.5, FG, role='sans-m')
    return d, ex


def fig_mono_noise():
    rng = np.random.default_rng(2010)
    levels = [0.0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4]
    n, reps = 60, 30
    mean, lo, hi = [], [], []
    for p in levels:
        frac = []
        for _ in range(reps):
            X, y = make_sample(rng, n, p)
            frac.append(largest_monotone(n, defects(X, y)) / n)
        frac = np.array(frac)
        mean.append(frac.mean()); lo.append(np.quantile(frac, 0.1)); hi.append(np.quantile(frac, 0.9))
    assert mean[0] == 1.0 and all(a >= b for a, b in zip(mean, mean[1:]))
    d = pk.new(460, 330, 'How much of a sample stays as labels get noisier',
               'The share of objects in the largest monotone part, between 100 and about 60 per cent, falling as the '
               'share of randomly changed labels grows from 0 to 40 per cent; a band shows the spread over thirty '
               'random samples.')
    pk.panel(d, 14, 14, 432, 302)
    pk.label(d, 30, 40, 'Monotone labels with a share of them changed at random:', 11.5, FG)
    pk.label(d, 30, 56, 'the share of the sample that the largest monotone part keeps.', 11.5, FG)
    ax = pk.Axes(d, 78, 76, 340, 180, (0, 0.4), (0.5, 1.02))
    ax.yticks([0.5, 0.6, 0.7, 0.8, 0.9, 1.0], ['50 %', '60 %', '70 %', '80 %', '90 %', '100 %'], size=10.5)
    ax.xticks(levels[::2], [f'{int(100 * p)} %' for p in levels[::2]], size=10.5)
    ax.band(levels, lo, hi, pk.tint(TEAL, 0.25))
    ax.line(levels, mean, TEAL, 2.0)
    ax.dots(levels, mean, 3.2, TEAL)
    ax.line([0, 0.4], [1, 0.6], MUTED, 1.0, dash='4 3')
    ax.text(0.4, 0.6, 'removing every changed label', 10.5, MUTED, 'end', dx=-6, dy=18)
    pk.label(d, 248, 292, 'share of labels changed', 11, MUTED, 'middle')
    pk.label(d, 30, 308, f'{n} objects, {reps} samples per point; band: middle 80 %', 10.5, MUTED)
    return d, dict(levels=levels, mean=mean)


def make_mono():
    d, ex = fig_mono_hero()
    pk.save(d, FOLDER, 'sample-monotonization')
    f, info = fig_mono_noise()
    pk.save(f, FOLDER, 'sample-monotonization-noise')
    print('  objects', len(ex['y']), 'defect pairs', len(ex['pairs']), 'kept', len(ex['keep']))
    print('  kept share by noise:', [round(float(m), 3) for m in info['mean']])


# ==========================================================================
# dimension-reduction-distributions
# ==========================================================================
def mixture(rng, n=630):
    k = n // 9
    a = np.stack([rng.normal(0, 1.0, 4 * k), rng.normal(0, 0.03, 4 * k)], axis=1)
    b = np.stack([rng.normal(0, 0.03, 4 * k), rng.normal(0, 1.0, 4 * k)], axis=1)
    t, s = rng.normal(0, 2.0, k), rng.normal(0, 0.03, k)
    u, v = np.array([1, 1]) / math.sqrt(2), np.array([-1, 1]) / math.sqrt(2)
    c = t[:, None] * u[None, :] + s[:, None] * v[None, :]
    return np.concatenate([a, b, c])


def explained(X, eta, angles):
    """Share of the squared norm of the smoothed empirical distribution that a distribution supported on the
    line of direction theta can explain (Gaussian smoothing of width eta), for every theta."""
    n = len(X)
    g = lambda z, s: np.exp(-z * z / (2 * s * s)) / (s * math.sqrt(2 * math.pi))
    s2 = math.sqrt(2) * eta
    D2 = ((X[:, None, :] - X[None, :, :]) ** 2).sum(axis=2)
    total = (np.exp(-D2 / (2 * s2 * s2)) / (2 * math.pi * s2 * s2)).sum() / n ** 2
    out = []
    for th in angles:
        u = np.array([math.cos(th), math.sin(th)])
        v = np.array([-math.sin(th), math.cos(th)])
        t, s = X @ u, X @ v
        w = g(s, s2)
        out.append((g(t[:, None] - t[None, :], s2) * w[:, None] * w[None, :]).sum() / n ** 2 / g(0.0, s2))
    return np.array(out) / total


def dr_example():
    rng = np.random.default_rng(1903)
    X = mixture(rng)
    C = np.cov(X.T)
    w, V = np.linalg.eigh(C)
    pca = V[:, -1] * np.sign(V[0, -1])
    pca_angle = math.degrees(math.atan2(pca[1], pca[0])) % 180
    angles = np.radians(np.arange(0, 180.5, 1.0))
    E = explained(X, 0.04, angles)
    deg = np.degrees(angles)
    best = float(deg[E.argmax()])
    assert abs(pca_angle - 45) < 6
    assert min(best, 180 - best, abs(best - 90)) < 2.5
    at = lambda a: float(E[int(round(a))])
    assert at(45) < 0.35 * min(at(0), at(90)) and at(int(round(pca_angle))) < 0.35 * min(at(0), at(90))
    return dict(X=X, pca_angle=pca_angle, deg=deg, E=E, best=best, at0=at(0), at90=at(90), at45=at(45), atp=at(int(round(pca_angle))))


def fig_dr_hero():
    ex = dr_example()
    d = pk.new(900, 500, 'A mixture where principal components point the wrong way',
               'Left: a sample from a mixture of three thin clouds, two along the coordinate axes with most of the '
               'points and one along the diagonal with one ninth of them; the first principal component is the '
               'diagonal. Right: the share of the smoothed sample that a distribution on a line can explain, as a '
               'function of the direction of the line; it peaks at the two axes and is small along the diagonal.')
    pk.panel(d, 18, 16, 424, 468)
    pk.eyebrow(d, 36, 40, 'A sample from three thin clouds')
    pk.label(d, 36, 64, 'Shares 4/9 and 4/9 along the axes, 1/9 along the diagonal.', 11.5, MUTED)
    cx, cy, sc = 230, 262, 62
    X = ex['X']
    lim = 2.9
    for x, y in X:
        if abs(x) < lim and abs(y) < lim:
            d.circle(cx + sc * x, cy - sc * y, 1.7, fill=FG, opacity=0.5)
    th = math.radians(ex['pca_angle'])
    d.line(cx - 190 * math.cos(th), cy + 190 * math.sin(th), cx + 190 * math.cos(th), cy - 190 * math.sin(th), MAGENTA, 1.6, dash='6 4')
    pk.label(d, cx + 150 * math.cos(th) - 16, cy - 150 * math.sin(th) - 22, 'first principal', 11, MAGENTA, 'end', role='sans-m')
    pk.label(d, cx + 150 * math.cos(th) - 16, cy - 150 * math.sin(th) - 8, 'component', 11, MAGENTA, 'end', role='sans-m')
    for a in (0, 90):
        t = math.radians(a)
        d.line(cx - 186 * math.cos(t), cy + 186 * math.sin(t), cx + 186 * math.cos(t), cy - 186 * math.sin(t), TEAL, 1.6)
    pk.label(d, cx + 186, cy + 18, 'best lines for', 11, TEAL, 'end', role='sans-m')
    pk.label(d, cx + 186, cy + 32, 'the new objective', 11, TEAL, 'end', role='sans-m')
    pk.label(d, 36, 466, f'{len(X)} points; the diagonal cloud is the longest, so it has the largest variance.', 11, MUTED)
    # ---- right
    pk.panel(d, 456, 16, 426, 468)
    pk.eyebrow(d, 474, 40, 'What a line can explain')
    pk.label(d, 474, 64, 'Approximate the smoothed sample by a distribution that lives on a line', 11.5, MUTED)
    pk.label(d, 474, 80, 'through the origin: the explained share, for every direction of the line.', 11.5, MUTED)
    ax = pk.Axes(d, 530, 108, 320, 260, (0, 180), (0, 0.6))
    ax.yticks([0, 0.2, 0.4, 0.6], ['0', '20 %', '40 %', '60 %'], size=10.5)
    ax.xticks([0, 45, 90, 135, 180], ['0°', '45°', '90°', '135°', '180°'], size=10.5)
    ax.vline(ex['pca_angle'], MAGENTA, 1.3, dash='6 4')
    ax.area(ex['deg'], ex['E'], 0, pk.tint(TEAL, 0.2))
    ax.line(ex['deg'], ex['E'], TEAL, 1.8)
    ax.text(ex['pca_angle'], 0.42, 'principal', 10.5, MAGENTA, 'end', dx=-7, dy=0, role='sans-m')
    ax.text(ex['pca_angle'], 0.42, 'component', 10.5, MAGENTA, 'end', dx=-7, dy=13, role='sans-m')
    ax.text(90, ex['at90'], f'{100 * ex["at90"]:.0f} %', 11, TEAL, 'middle', dy=-8, role='sans-m')
    ax.text(0, ex['at0'], f'{100 * ex["at0"]:.0f} %', 11, TEAL, 'start', dx=8, dy=4, role='sans-m')
    ax.text(ex['pca_angle'], ex['atp'], f'{100 * ex["atp"]:.0f} %', 11, MAGENTA, 'start', dx=8, dy=-8, role='sans-m')
    pk.label(d, 690, 406, 'direction of the line', 11, MUTED, 'middle')
    pk.label(d, 474, 440, 'The objective is largest along either axis, where most points lie. Along the', 11, MUTED)
    pk.label(d, 474, 456, 'diagonal a line explains little more than the dense centre it shares with all lines.', 11, MUTED)
    return d, ex


def fig_dr_fourier():
    n = 192
    g = np.linspace(-6, 6, n)
    Xg, Yg = np.meshgrid(g, g[::-1])
    w = np.array([math.cos(math.radians(30)), math.sin(math.radians(30))])
    t = w[0] * Xg + w[1] * Yg
    f = (np.cos(2.2 * t) + 0.8 * np.cos(5.2 * t + 1.0) + 0.6 * np.cos(8.1 * t + 2.0)) * np.exp(-(Xg ** 2 + Yg ** 2) / (2 * 2.6 ** 2))
    F = np.abs(np.fft.fftshift(np.fft.fft2(np.fft.ifftshift(f))))
    # energy of the transform near the line spanned by w (frequencies are (kx, ky) with ky pointing up)
    k = np.fft.fftshift(np.fft.fftfreq(n, d=g[1] - g[0])) * 2 * math.pi
    KX, KY = np.meshgrid(k, -k)                         # rows run downwards, so their frequency is minus ky
    perp = np.abs(-w[1] * KX + w[0] * KY)
    share = float((F ** 2)[perp < 0.9].sum() / (F ** 2).sum())
    assert share > 0.97
    d = pk.new(460, 330, 'A function of one projection and its Fourier transform',
               'Two square images. Left: a function that varies only along one direction, drawn as stripes inside a '
               'round window. Right: the magnitude of its Fourier transform, concentrated in six spots on the line '
               'through the origin in that direction.')
    pk.panel(d, 14, 14, 432, 302)
    pk.label(d, 30, 40, 'The duality behind the method: a function of one projection,', 11.5, FG)
    pk.label(d, 30, 56, 'and its Fourier transform, which lives on a line.', 11.5, FG)
    S = 170
    crop = slice(n // 2 - 24, n // 2 + 24)
    heat_image(d, 40, 78, S, S, (f - f.min()) / (f.max() - f.min()), TEAL, vmax=1.0)
    heat_image(d, 250, 78, S, S, F[crop, crop], ORANGE)
    for x in (40, 250):
        d.rect(x, 78, S, S, fill='none', stroke=RULE, width=1.0)
    cx, cy = 250 + S * 24.5 / 48, 78 + S * 24.5 / 48      # the zero frequency sits in cell 24 of the crop
    d.line(cx - 80 * w[0], cy + 80 * w[1], cx + 80 * w[0], cy - 80 * w[1], FG, 0.9, dash='3 4')
    pk.arrow(d, [(216, 163), (244, 163)], FG, 1.3, 6)
    pk.label(d, 40 + S / 2, 268, 'depends on one projection of x', 11, MUTED, 'middle')
    pk.label(d, 250 + S / 2, 268, 'Fourier transform, magnitude', 11, MUTED, 'middle')
    pk.label(d, 30, 298, f'{100 * share:.1f} % of the energy of the transform lies next to the dashed line', 11, MUTED)
    return d, share


def make_dr():
    d, ex = fig_dr_hero()
    pk.save(d, FOLDER, 'dimension-reduction-distributions')
    f, share = fig_dr_fourier()
    pk.save(f, FOLDER, 'dimension-reduction-distributions-fourier')
    print('  PCA angle %.1f | best direction %.1f | explained at 0, 90, 45: %.3f %.3f %.3f | Fourier share %.4f'
          % (ex['pca_angle'], ex['best'], ex['at0'], ex['at90'], ex['at45'], share))


# ==========================================================================
# autoencoders-jacobian-rank
# ==========================================================================
CURVE_T = np.linspace(-1.75, 1.75, 6001)
CURVE = np.stack([CURVE_T, 0.36 * np.sin(2.2 * CURVE_T)], axis=1)


def project(P):
    """Nearest point of the curve for every row of P."""
    P = np.atleast_2d(P)
    idx = ((P[:, None, :] - CURVE[None, ::4, :]) ** 2).sum(axis=2).argmin(axis=1) * 4
    out = []
    for p, i in zip(P, idx):
        seg = CURVE[max(i - 6, 0):i + 7]
        out.append(seg[((seg - p) ** 2).sum(axis=1).argmin()])
    return np.array(out)


def correct(P, lam):
    return P + lam * (project(P) - P)


def jacobian_singular(P, lam, h=2e-3):
    out = []
    for p in P:
        J = np.stack([(correct(p + e, lam) - correct(p - e, lam))[0] / (2 * h) for e in (np.array([h, 0]), np.array([0, h]))], axis=1)
        out.append(np.linalg.svd(J, compute_uv=False))
    return np.array(out)


def fig_ae_hero():
    gx, gy = np.meshgrid(np.linspace(-1.38, 1.38, 30), np.linspace(-0.62, 0.62, 13))
    grid = np.stack([gx.ravel(), gy.ravel()], axis=1)
    probe = grid[::7]
    d = pk.new(900, 416, 'A correcting map and the rank of its Jacobian',
               'Three panels showing where a grid of points in the plane is sent by maps that move every point a '
               'fraction of the way to the nearest point of a curve: not at all, sixty per cent of the way, and all '
               'the way. Under each panel the two singular values of the Jacobian; the second falls from one to zero '
               'as the image collapses onto the curve.')
    pk.panel(d, 18, 16, 864, 384)
    pk.eyebrow(d, 36, 40, 'From the identity to a correcting map')
    pk.label(d, 36, 64, 'Each map moves every point part of the way to the nearest point of the curve. The image of a grid of points:', 11.5, MUTED)
    info = []
    for k, lam in enumerate((0.0, 0.6, 1.0)):
        x0 = 36 + k * 284
        cx, cy, sc = x0 + 130, 159, 70                     # the whole curve, |x| ≤ 1.75, fits the 260-wide panel
        img = correct(grid, lam)
        sv = jacobian_singular(probe, lam)
        s1, s2 = float(np.median(sv[:, 0])), float(np.median(sv[:, 1]))
        pen = float(np.median(sv[:, 1] ** 2))              # the median ignores probes next to the jump of the projection
        info.append((lam, s1, s2, pen))
        d.rect(x0, 84, 260, 150, fill=WHITE, stroke=RULE, width=1.0, rx=4)
        d.polyline([(cx + sc * x, cy - sc * y) for x, y in CURVE[::40]], stroke=ORANGE, width=1.6 if lam < 1 else 2.6, opacity=0.9)
        assert np.abs(img[:, 0]).max() * sc < 124 and np.abs(img[:, 1]).max() * sc < 68      # inside the panel
        for x, y in img:
            d.circle(cx + sc * x, cy - sc * y, 1.9, fill=FG, opacity=0.75)
        title = ['the identity', 'sixty per cent of the way', 'all the way: onto the curve'][k]
        pk.label(d, x0, 256, title, 12, FG, role='sans-m')
        pk.label(d, x0, 280, 'singular values of the Jacobian', 11, MUTED)
        for j, (v, col) in enumerate(((s1, TEAL), (s2, MAGENTA))):
            yb = 294 + 22 * j
            d.rect(x0, yb, 150, 12, fill=BG, stroke=RULE, width=0.8, rx=3)
            d.rect(x0, yb, max(150 * min(v, 1.0), 1.5), 12, fill=col, rx=3)
            pk.mono(d, x0 + 160, yb + 10, f'{v:.2f}', 11, col)
        pk.label(d, x0, 356, f'penalty: second value squared = {pen:.2f}', 11, FG)
    assert info[0][2] > 0.99 and abs(info[1][2] - 0.4) < 0.02 and info[2][3] < 1e-3
    pk.label(d, 36, 382, 'Rank one everywhere means a one-dimensional range: the image has collapsed onto the curve.', 11, MUTED)
    return d, info


def fig_ae_rank():
    rng = np.random.default_rng(2306)
    A = rng.normal(size=(8, 8)) @ np.diag([3.0, 2.2, 1.6, 0.5, 0.35, 0.22, 0.12, 0.06]) @ rng.normal(size=(8, 8)) / 8
    U, s, Vt = np.linalg.svd(A)
    k = 3
    B = (U[:, :k] * s[:k]) @ Vt[:k]
    tail = float((s[k:] ** 2).sum())
    assert abs(np.linalg.norm(A - B) ** 2 - tail) < 1e-10
    for _ in range(200):                                   # no random matrix of rank k comes closer
        C = rng.normal(size=(8, k)) @ rng.normal(size=(k, 8))
        C *= (A * C).sum() / (C * C).sum()
        assert np.linalg.norm(A - C) ** 2 >= tail - 1e-10
    d = pk.new(460, 330, 'The penalty: the singular values beyond the first k',
               'Eight singular values of a matrix as bars in decreasing order; the first three are marked as kept '
               'and the last five as the tail whose squares add up to the penalty.')
    pk.panel(d, 14, 14, 432, 302)
    pk.label(d, 30, 40, 'The penalty on a Jacobian: the squares of its singular values', 11.5, FG)
    pk.label(d, 30, 56, 'beyond the first k. It is zero exactly when the rank is at most k.', 11.5, FG)
    ax = pk.Axes(d, 70, 78, 340, 160, (0.3, 8.7), (0, float(s[0]) * 1.1))
    ax.yticks([0, 1, 2, 3, 4], size=10.5)
    for i, v in enumerate(s):
        ax.bar(i + 0.68, i + 1.32, 0, v, TEAL if i < k else ORANGE)
        pk.mono(d, float(ax.X(i + 1)), 78 + 160 + 15, str(i + 1), 10.5, MUTED, 'middle')
    ax.vline(k + 0.5, FG, 1.0, dash='4 3')
    ax.text(k + 0.5, float(s[0]) * 1.1, f'k = {k}', 11, FG, 'start', dx=6, dy=14, role='sans-m')
    x = 30
    x += pk.swatch_box(d, x, 278, TEAL)
    pk.label(d, x, 278, 'kept: the tangent directions', 11, MUTED)
    x += 168
    x += pk.swatch_box(d, x, 278, ORANGE)
    pk.label(d, x, 278, f'tail: squares add up to {tail:.3f}', 11, MUTED)
    pk.label(d, 30, 300, 'This sum is also the squared distance to the nearest matrix of rank k.', 11, MUTED)
    return d, dict(s=s, tail=tail)


def make_ae():
    d, info = fig_ae_hero()
    pk.save(d, FOLDER, 'autoencoders-jacobian-rank')
    f, r = fig_ae_rank()
    pk.save(f, FOLDER, 'autoencoders-jacobian-rank-penalty')
    print('  (lambda, s1, s2, penalty):', [tuple(round(v, 3) for v in row) for row in info], '| tail %.4f' % r['tail'])


# ==========================================================================
# gradient-descent-high-frequency
# ==========================================================================
def gram(A):
    a = np.arange(1, A + 1)
    g = np.gcd.outer(a, a).astype(float)
    return g * g / (12.0 * np.outer(a, a))


def gd_data():
    # the closed form of the inner products of sawtooth waves, checked by numerical integration
    x = (np.arange(200000) + 0.5) / 200000
    saw = lambda a: (a * x) % 1.0 - 0.5
    G12 = gram(12)
    for a in range(1, 13):
        for b in range(a, 13):
            assert abs((saw(a) * saw(b)).mean() - G12[a - 1, b - 1]) < 2e-5
    As = [2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256, 384, 512, 768, 1024, 1536, 2048]
    lam, bb = [], []
    for A in As:
        G = gram(A)
        lam.append(float(np.linalg.eigvalsh(G)[-1]))
        off = G - np.diag(np.diag(G))
        bb.append(float(1 / 12 + math.sqrt((off ** 2).sum())))          # Boas–Bellman bound on the top eigenvalue
        assert lam[-1] <= bb[-1] + 1e-12
    return dict(As=np.array(As), lam=np.array(lam), bb=np.array(bb))


def fig_gd_hero():
    data = gd_data()
    As, lam, bb = data['As'], data['lam'], data['bb']
    slope = float(np.polyfit(np.log(As[-8:]), np.log(lam[-8:] / As[-8:]), 1)[0])
    bslope = float(np.polyfit(np.log(As[-8:]), np.log(bb[-8:] / As[-8:]), 1)[0])
    assert -1.0 < slope < -0.8 and -0.6 < bslope < -0.45
    d = pk.new(900, 520, 'High-frequency targets are nearly orthogonal, so the gradient hardly depends on which one is learned',
               'Left: three sawtooth targets of frequencies 1, 5 and 23 on the unit interval, and the matrix of inner '
               'products of the first 48 targets, bright on the diagonal and faint elsewhere. Right: on logarithmic '
               'axes, the largest share of a gradient direction that can depend on the choice of the target, falling '
               'like one over the number of targets, below a bound that falls like one over its square root.')
    pk.panel(d, 18, 16, 424, 488)
    pk.eyebrow(d, 36, 40, 'A family of targets')
    w = pm.draw(d, 36, 66, r'h_a(x) = \psi(a x), \qquad a = 1, \dots, A', 13, FG)
    pk.label(d, 36, 88, 'here ψ is the sawtooth wave; the learner does not know a', 11.5, MUTED)
    x = np.linspace(0, 1, 1501)
    for k, a in enumerate((1, 5, 23)):
        ax = pk.Axes(d, 70, 104 + 50 * k, 150, 36, (0, 1), (-0.62, 0.62))
        ax.line(x, (a * x) % 1.0 - 0.5, (TEAL, VIOLET, ORANGE)[k], 1.3)
        pk.label(d, 60, 104 + 50 * k + 22, f'a = {a}', 11, FG, 'end')
    n = 48
    G = gram(n) * 12
    heat_image(d, 262, 104, 150, 150, G, TEAL, vmax=1.0)
    d.rect(262, 104, 150, 150, fill='none', stroke=RULE, width=1.0)
    pk.label(d, 337, 272, 'inner products of the first 48 targets', 10.5, MUTED, 'middle')
    for k, t in enumerate(('The inner product of two targets is', 'gcd(a, b)² / (12ab): 1/12 when a = b, at',
                           'most 1/24 otherwise and usually far less.', 'The targets are almost orthogonal, so a',
                           'fixed function correlates with few of them.')):
        pk.label(d, 36, 308 + 16 * k, t, 11.5, FG)
    for k, t in enumerate(('The gradient of the loss depends on the target only through its inner',
                           'products with the derivatives of the model. If these are tiny for almost',
                           'every a, gradient descent cannot tell the targets apart.')):
        pk.label(d, 36, 410 + 16 * k, t, 11.5, MUTED)
    assert abs(G[1, 2] / 12 - 1 / 72) < 1e-12 and (gram(200) - np.diag(np.diag(gram(200)))).max() <= 1 / 24 + 1e-12
    # ---- right
    pk.panel(d, 456, 16, 426, 488)
    pk.eyebrow(d, 474, 40, 'How much of a gradient direction depends on the target')
    pk.label(d, 474, 64, 'Largest average squared inner product of a unit function with the targets.', 11.5, MUTED)
    ax = pk.Axes(d, 534, 88, 320, 310, (1.6, 2600), (1e-5, 0.3), xlog=True, ylog=True)
    tv, tl = pk.log_ticks(1e-5, 0.3, 1)
    ax.yticks(tv, tl, math=True)
    ax.xticks([2, 8, 32, 128, 512, 2048], ['2', '8', '32', '128', '512', '2048'], size=10.5)
    c = bb[0] / As[0] * math.sqrt(As[0])
    ax.line(As, bb / As, VIOLET, 1.5)
    ax.line(As, lam / As, TEAL, 1.8)
    ax.dots(As, lam / As, 3.0, TEAL)
    ax.line(As, c / np.sqrt(As), MUTED, 1.1, dash='5 3')
    for k, (text, col) in enumerate((('dashed: slope −½, the rate of the theorem', MUTED),
                                     ('bound from near-orthogonality', VIOLET), ('exact value', TEAL))):
        ax.text(2600, 0.3, text, 10.5, col, 'end', dx=-8, dy=16 + 15 * k, role='sans-m' if col == TEAL else 'sans')
    pk.label(d, 694, 430, 'number of targets A', 11, MUTED, 'middle')
    pk.label(d, 474, 456, f'For the sawtooth the exact value falls nearly like 1/A (fitted power {pk.minus(round(slope, 2))}).', 11, MUTED)
    pk.label(d, 474, 472, 'The theorem guarantees the power −½, up to logarithms, for every wave', 11, MUTED)
    pk.label(d, 474, 488, 'of bounded variation.', 11, MUTED)
    return d, dict(slope=slope, lam=lam, As=As)


def primes_upto(n):
    return [p for p in range(3, n + 1) if all(p % q for q in range(2, int(p ** 0.5) + 1))]


def fig_gd_modular():
    ps = [p for p in primes_upto(211) if p >= 11]
    vals = []
    for p in ps:
        x = np.arange(1, p)
        M = (np.outer(np.arange(1, p), x) % p).astype(float)           # row a: the values a·x mod p
        M -= M.mean(axis=1, keepdims=True)
        C = M @ M.T / (p - 1)                                           # covariances over x
        vals.append(float((C ** 2).mean()))
    ps, vals = np.array(ps), np.array(vals)
    slope = float(np.polyfit(np.log(ps), np.log(vals), 1)[0])
    assert 3.0 < slope < 3.4
    d = pk.new(460, 330, 'The modular case: covariances of multiples modulo a prime',
               'On logarithmic axes, the mean squared covariance between a x and b x modulo p for primes p from 11 to '
               '211, growing like the cube of p, below a line for the fourth power, the size it would have if the '
               'multiples were fully correlated.')
    pk.panel(d, 14, 14, 432, 302)
    pk.label(d, 30, 40, 'The same effect for x ↦ a·x mod p: the mean squared covariance', 11.5, FG)
    pk.label(d, 30, 56, 'of two such maps, over all pairs of multipliers a and b.', 11.5, FG)
    ax = pk.Axes(d, 78, 76, 330, 180, (9, 250), (1e1, 1e9), xlog=True, ylog=True)
    tv, tl = pk.log_ticks(1e1, 1e9, 2)
    ax.yticks(tv, tl, math=True)
    ax.xticks([11, 23, 47, 97, 211], ['11', '23', '47', '97', '211'], size=10.5)
    ax.line(ps, ps.astype(float) ** 4 / 144, MUTED, 1.1, dash='5 3')
    ax.line(ps, 0.015 * ps.astype(float) ** 3 * np.log(ps) ** 0.42, ORANGE, 1.4)
    ax.dots(ps, vals, 2.6, TEAL)
    ax.text(211, 211 ** 4 / 144, 'p⁴/144: fully correlated', 10.5, MUTED, 'end', dx=-8, dy=-8)
    pk.label(d, 243, 290, 'prime p', 11, MUTED, 'middle')
    x = 30
    x += pk.swatch_dot(d, x, 308, TEAL)
    pk.label(d, x, 308, f'computed, slope {slope:.2f}', 11, MUTED)
    x += 150
    x += pk.swatch_line(d, x, 308, ORANGE, 1.4)
    pk.label(d, x, 308, 'fit reported in the paper', 11, MUTED)
    ratio = vals / (0.015 * ps.astype(float) ** 3 * np.log(ps) ** 0.42)
    return d, dict(slope=slope, ratio=(float(ratio.min()), float(ratio.max())))


def make_gd():
    d, info = fig_gd_hero()
    pk.save(d, FOLDER, 'gradient-descent-high-frequency')
    f, m = fig_gd_modular()
    pk.save(f, FOLDER, 'gradient-descent-high-frequency-modular')
    print('  slope of exact value %.3f | top eigenvalue at A = 2048: %.4f | modular slope %.3f, ratio to the paper fit %.2f..%.2f'
          % (info['slope'], info['lam'][-1], m['slope'], *m['ratio']))


# ==========================================================================
# pairwise-independence
# ==========================================================================
def joint(q, x, x2):
    """Joint distribution of (<k, x>, <k, x'>) mod q over all keys k in Z_q^n."""
    n = len(x)
    J = np.zeros((q, q))
    for k in itertools.product(range(q), repeat=n):
        J[sum(a * b for a, b in zip(k, x)) % q, sum(a * b for a, b in zip(k, x2)) % q] += 1
    return J / q ** n


def eps(q, x, x2):
    return float(np.abs(joint(q, x, x2) - 1 / q ** 2).sum())


def pi_data():
    q = 5
    pts = list(itertools.product(range(q), repeat=2))
    E = np.array([[eps(q, a, b) if a != b else 0.0 for b in pts] for a in pts])
    top = 2 * (1 - 1 / q)
    assert set(np.round(np.unique(E), 9)) <= {0.0, round(top, 9)}
    # for a non-zero x: the mean of eps squared over x' equals (q - 1)(2(1 - 1/q))^2 / q^n, checked here for n = 2, 3
    for qq, n in ((3, 2), (3, 3), (5, 2)):
        x = tuple([1] + [2] * (n - 1))
        allx = list(itertools.product(range(qq), repeat=n))
        m = np.mean([eps(qq, x, b) ** 2 if b != x else 0.0 for b in allx])
        assert abs(m - (qq - 1) * (2 * (1 - 1 / qq)) ** 2 / qq ** n) < 1e-12
        assert m <= 4 * qq ** (-(n - 1))
    return dict(q=q, pts=pts, E=E, top=top)


def fig_pi_hero():
    q = 7
    Ja, Jb = joint(q, (1, 0), (0, 1)), joint(q, (1, 2), (3, 6))
    ea, eb = float(np.abs(Ja - 1 / q ** 2).sum()), float(np.abs(Jb - 1 / q ** 2).sum())
    assert ea < 1e-12 and abs(eb - 2 * (1 - 1 / q)) < 1e-12
    d = pk.new(900, 500, 'Almost pairwise independence of a family of linear maps modulo q',
               'Left: two seven by seven tables of the joint distribution of the values of a random linear map at two '
               'inputs. For independent inputs all 49 cells are equally likely; for proportional inputs the mass sits '
               'on seven cells of a line. Right: on a logarithmic axis, the mean squared deviation from independence '
               'over the second input, falling geometrically with the dimension for four moduli, under the bound of '
               'the paper.')
    pk.panel(d, 18, 16, 470, 468)
    pk.eyebrow(d, 36, 40, 'Two inputs, one random key')
    w = pm.draw(d, 36, 66, r'h_k(x) = \langle k, x \rangle \bmod q, \qquad k \in \mathbb{Z}_q^n', 13, FG)
    pk.label(d, 36, 88, 'the values at two inputs, over all 49 keys (q = 7, n = 2)', 11.5, MUTED)
    cs = 23
    for k, (J, title, sub, e) in enumerate(((Ja, 'independent inputs', "x = (1, 0),  x′ = (0, 1)", ea),
                                            (Jb, 'proportional inputs', "x = (1, 2),  x′ = 3x = (3, 6)", eb))):
        x0, y0 = 62 + k * 226, 150
        pk.label(d, x0, 116, title, 12, FG, role='sans-m')
        pk.label(d, x0, 132, sub, 10.5, MUTED)
        for i in range(q):
            for j in range(q):
                v = J[i, j]
                d.rect(x0 + j * cs, y0 + i * cs, cs - 1.5, cs - 1.5, fill=pk.tint(TEAL, min(1.0, 0.04 + 6.5 * v), WHITE),
                       stroke=RULE, width=0.5, rx=2)
        for i in range(q):
            pk.mono(d, x0 - 6, y0 + i * cs + 15, str(i), 9, MUTED, 'end')
            pk.mono(d, x0 + i * cs + cs / 2 - 1, y0 + q * cs + 11, str(i), 9, MUTED, 'middle')
        pk.label(d, x0 + q * cs / 2, y0 + q * cs + 28, "value at x′", 10.5, MUTED, 'middle')
        pk.vlabel(d, x0 - 22, y0 + q * cs / 2 + 28, 'value at x', 10.5, MUTED)
        pk.label(d, x0, y0 + q * cs + 54, 'every cell 1/49' if k == 0 else 'seven cells, 1/7 each', 11, FG)
        wv = pm.draw(d, x0, y0 + q * cs + 76, r'\varepsilon(x, x^\prime) = %s' % ('0' if k == 0 else '%.2f' % e), 13, TEAL if k == 0 else MAGENTA)
    pk.label(d, 36, 440, 'ε adds up the distances of all cells from 1/49. It is zero for independent inputs', 11, MUTED)
    pk.label(d, 36, 456, 'and 2(1 − 1/q) for proportional ones; no other values occur.', 11, MUTED)
    # ---- right
    pk.panel(d, 502, 16, 380, 468)
    pk.eyebrow(d, 520, 40, 'Proportional inputs are rare')
    pk.label(d, 520, 64, 'Mean of ε² over the second input, for a fixed non-zero first one.', 11.5, MUTED)
    ax = pk.Axes(d, 574, 88, 280, 290, (0.6, 8.4), (1e-9, 10), ylog=True)
    tv, tl = pk.log_ticks(1e-9, 10, 2)
    ax.yticks(tv, tl, math=True)
    ax.xticks(range(1, 9), size=10.5)
    ns = np.arange(1, 9)
    for qq, col in ((3, TEAL), (5, VIOLET), (7, ORANGE), (17, MAGENTA)):
        exact = (qq - 1) * (2 * (1 - 1 / qq)) ** 2 / float(qq) ** ns
        bound = 4.0 * float(qq) ** (-(ns - 1.0))
        ax.line(ns, bound, col, 1.0, dash='4 3')
        ax.line(ns, exact, col, 1.6)
        ax.dots(ns, exact, 2.8, col)
        keep = exact > 1e-9
        j = int(np.where(keep)[0][-1])
        ax.text(ns[j], exact[j], f'q = {qq}', 10.5, col, 'start' if qq < 17 else 'end', dx=7 if qq < 17 else -8,
                dy=-6 if qq < 17 else 14, role='sans-m')
    pk.label(d, 714, 414, 'dimension n', 11, MUTED, 'middle')
    x = 520
    x += pk.swatch_line(d, x, 444, FG, 1.6)
    pk.label(d, x, 444, 'exact', 11, MUTED)
    x += 50
    x += pk.swatch_line(d, x, 444, FG, 1.0, dash='4 3')
    w2 = pk.label(d, x, 444, 'bound of the paper,', 11, MUTED)
    pm.draw(d, x + 112, 444, r'4 q^{-(n-1)}', 12, MUTED)
    pk.label(d, 520, 464, 'The smaller this number, the less a gradient can depend on the key.', 11, MUTED)
    return d, dict(ea=ea, eb=eb)


def fig_pi_pairs(data):
    q, pts, E = data['q'], data['pts'], data['E']
    n = len(pts)
    nz = int((E > 0).sum())
    d = pk.new(460, 356, 'Which pairs of inputs are dependent',
               'A 25 by 25 table indexed by pairs of inputs in the plane over the integers modulo 5; a cell is filled '
               'when the two inputs are proportional, which happens for a small share of the cells arranged in a '
               'regular pattern.')
    pk.panel(d, 14, 14, 432, 328)
    pk.label(d, 30, 40, 'All pairs of inputs for q = 5, n = 2. A cell is filled when the two', 11.5, FG)
    pk.label(d, 30, 56, 'values are dependent: when one input is a multiple of the other.', 11.5, FG)
    x0, y0, cs = 64, 76, 9.4
    for i in range(n):
        for j in range(n):
            if E[i, j] > 0:
                d.rect(x0 + j * cs, y0 + i * cs, cs - 1, cs - 1, fill=MAGENTA, rx=1.5)
    d.rect(x0 - 1, y0 - 1, n * cs + 1, n * cs + 1, fill='none', stroke=RULE, width=1.0)
    pk.vlabel(d, x0 - 10, y0 + 150, 'first input', 10.5, MUTED)
    pk.label(d, x0 + n * cs / 2, y0 + n * cs + 16, 'second input', 10.5, MUTED, 'middle')
    tx = x0 + n * cs + 22
    pk.label(d, tx, 118, str(nz), 20, MAGENTA, role='sans-m')
    pk.label(d, tx, 136, f'of {n * n} pairs', 11, MUTED)
    pk.label(d, tx, 151, 'are dependent', 11, MUTED)
    pk.label(d, tx, 196, f'{100 * nz / (n * n):.1f} %', 20, FG, role='sans-m')
    pk.label(d, tx, 214, 'and the share', 11, MUTED)
    pk.label(d, tx, 229, 'shrinks as n', 11, MUTED)
    pk.label(d, tx, 244, 'and q grow', 11, MUTED)
    pk.label(d, tx, 284, 'first row and', 10.5, MUTED)
    pk.label(d, tx, 298, 'column: the', 10.5, MUTED)
    pk.label(d, tx, 312, 'zero input', 10.5, MUTED)
    return d, nz


def make_pi():
    d, info = fig_pi_hero()
    pk.save(d, FOLDER, 'pairwise-independence')
    data = pi_data()
    f, nz = fig_pi_pairs(data)
    pk.save(f, FOLDER, 'pairwise-independence-pairs')
    print('  eps independent %.3g, proportional %.4f | dependent pairs for q = 5, n = 2: %d of %d' % (info['ea'], info['eb'], nz, len(data['pts']) ** 2))


MAKERS = {'sample-monotonization': make_mono, 'dimension-reduction-distributions': make_dr,
          'autoencoders-jacobian-rank': make_ae, 'gradient-descent-high-frequency': make_gd,
          'pairwise-independence': make_pi}

if __name__ == '__main__':
    pk.run(MAKERS)
