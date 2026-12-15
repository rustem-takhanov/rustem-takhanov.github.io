"""Figure plate for "Multi-layer random features and the approximation power of neural networks".

Development tool, not part of the site build. It needs NumPy, fontTools, Matplotlib (for its
STIXGeneral font) and the font checkouts described in tools/kissing_figures/README.md.
From the source root (the folder containing build.py):

    KISSING_FONT_DIR=/path/to/fonts python3 tools/multilayer_rf_figures.py

It samples the networks it draws, checks the numbers below, and writes three SVG files to
illustrations/multilayer_rf_svg/. A full run samples about three million random networks and
takes a few minutes; ``--cache FILE`` stores the sampled statistics and reuses them on the next
run. The site build only copies the SVG files; captions, ledger and notes live in
illustrations/multilayer_rf.py.

Definitions follow Sections 3 and 4 of arXiv:2404.17461 (UAI 2024). A tower is the network of
Figure 1 without its readout: n_0 = 3 inputs, hidden widths n_1 = n_2 = 3 and one output neuron
(n_3 = 1), so L = 3 and alpha^(3)(x, theta) = sigma(W3 sigma(W2 sigma(W1 x))). Weights are drawn
as in Section 3: W1 entries ~ N(0, 1), W2 and W3 entries ~ N(0, 1/n_{h-1}) = N(0, 1/3).
sigma = tanh, so ||sigma||_inf = 1. The finite-width kernel of Section 3 is
Sigma~^(3)(x, x') = E_theta[alpha^(3)(x, theta) alpha^(3)(x', theta)].

The toy target is the kernel section f = Sigma~^(3)(., x0); it lies in the RKHS with
||f||^2 = Sigma~^(3)(x0, x0). With g(theta) = alpha^(3)(x0, theta) and w_i = g(theta_i)/T, as in
the proof of Theorem 1, f~ = sum_i w_i alpha^(3)(., theta_i) is an average of T independent
copies of g(theta) alpha^(3)(., theta), whose mean is f. Inputs run over a great circle of the
unit sphere in R^3 with the uniform measure mu, starting at x0.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'kissing_figures'))

import capdraw as cd  # noqa: E402
import platemath as pm  # noqa: E402

OUT = HERE.parent / 'illustrations' / 'multilayer_rf_svg'

# --------------------------------------------------------------------------
# The toy network of Figure 1 and the input circle
# --------------------------------------------------------------------------
N0, WIDTHS = 3, (3, 3, 1)          # n_0, (n_1, n_2, n_3)
T_HERO = 3                         # towers drawn in the opening figure, as in Figure 1
G = 240                            # points on the circle (uniform measure mu)
U = np.array([1.0, 1.0, 1.0]) / math.sqrt(3.0)
V = np.array([1.0, -1.0, 0.0]) / math.sqrt(2.0)
ANGLES = 2 * math.pi * np.arange(G) / G
X = np.cos(ANGLES)[:, None] * U + np.sin(ANGLES)[:, None] * V      # X[0] = x0 = U

M_TARGET = 2_000_000               # towers used to compute f = Sigma~(., x0)
T_CURVES = (3, 30, 300)            # approximations drawn in the second figure
T_RATE = (1, 2, 3, 5, 10, 20, 30, 50, 100, 200, 300, 500, 1000, 2000, 3000, 5000, 10000)


def draws_for(T):
    """Independent draws used for the error statistics at T towers."""
    return 400 if T <= 30 else 200 if T <= 300 else 100 if T <= 1000 else 50 if T <= 3000 else 25


SEED = 20240417                    # arXiv:2404.17461; every stream below is spawned from it


def streams():
    ss = np.random.SeedSequence(SEED)
    target, rate, pick = ss.spawn(3)
    return target, rate, pick


def sample(rng, B):
    """B independent towers: W1 (B,3,3) ~ N(0,1); W2 (B,3,3), W3 (B,3) ~ N(0,1/3)."""
    W1 = rng.standard_normal((B, WIDTHS[0], N0))
    W2 = rng.standard_normal((B, WIDTHS[1], WIDTHS[0])) / math.sqrt(WIDTHS[0])
    W3 = rng.standard_normal((B, WIDTHS[1])) / math.sqrt(WIDTHS[1])
    return W1, W2, W3


def evaluate(W, pts=X):
    """alpha^(3)(x, theta) for every tower in W and every point x in pts: shape (B, len(pts))."""
    W1, W2, W3 = W
    a1 = np.tanh(np.einsum('bij,gj->bgi', W1, pts))
    a2 = np.tanh(np.einsum('bij,bgj->bgi', W2, a1))
    return np.tanh(np.einsum('bj,bgj->bg', W3, a2))


def approximation(W):
    """f~ = sum_i w_i alpha^(3)(., theta_i) with w_i = alpha^(3)(x0, theta_i)/T, and the weights."""
    A = evaluate(W)
    w = A[:, 0] / A.shape[0]
    return w @ A, w


def l2(diff):
    """L2(mu) norm on the circle (uniform measure, equally spaced points)."""
    return float(np.sqrt(np.mean(diff ** 2)))


# --------------------------------------------------------------------------
# Statistics: the target, the error rate, typical draws
# --------------------------------------------------------------------------
def target_stats(seed, batch=5000):
    rng = np.random.default_rng(seed)
    s1 = np.zeros(G)
    s2 = np.zeros(G)
    for _ in range(M_TARGET // batch):
        A = evaluate(sample(rng, batch))
        ga = A[:, :1] * A
        s1 += ga.sum(0)
        s2 += (ga ** 2).sum(0)
    f = s1 / M_TARGET
    var = s2 / M_TARGET - f ** 2
    return f, float(np.mean(var))


def run_draw(rng, T, f, batch=5000):
    acc = np.zeros(G)
    left = T
    while left:
        b = min(batch, left)
        A = evaluate(sample(rng, b))
        acc += (A[:, :1] * A).sum(0)
        left -= b
    return l2(acc / T - f)


def rate_stats(seed, f):
    rng = np.random.default_rng(seed)
    out = {}
    for T in T_RATE:
        errs = np.array([run_draw(rng, T, f) for _ in range(draws_for(T))])
        out[T] = errs
    return out


def typical_seed(seed, T, f, median, tries=60):
    """The first-found draw of T towers whose error is closest to the median error at T."""
    ss = np.random.SeedSequence([SEED, T])
    best = None
    for k, child in enumerate(ss.spawn(tries)):
        W = sample(np.random.default_rng(child), T)
        err = l2(approximation(W)[0] - f)
        if best is None or abs(err - median) < best[0]:
            best = (abs(err - median), k, err)
    return best[1], best[2]


def nngp_slice(n_quad=80):
    """Sigma^(3)(x(t), x0) for infinitely wide hidden layers, by the recursion (1) of Section 3."""
    z, wq = np.polynomial.hermite_e.hermegauss(n_quad)
    wq = wq / wq.sum()
    Z1, Z2 = np.meshgrid(z, z, indexing='ij')
    W2d = np.outer(wq, wq)

    def expect(q, rho):
        rho = np.clip(np.atleast_1d(rho), -1.0, 1.0)
        u = math.sqrt(q) * Z1[None]
        v = math.sqrt(q) * (rho[:, None, None] * Z1[None] + np.sqrt(1 - rho ** 2)[:, None, None] * Z2[None])
        return (np.tanh(u) * np.tanh(v) * W2d[None]).sum((1, 2))

    q, c = 1.0, np.cos(ANGLES)                 # Sigma^(0) = x.x' on the unit circle
    for _ in range(3):
        c, q = expect(q, c / q), float(expect(q, 1.0)[0])
    return c, q


def compute(cache=None):
    if cache and Path(cache).is_file():
        data = dict(np.load(cache, allow_pickle=False))
        return {k: (v if v.shape else v.item()) for k, v in data.items()}
    s_target, s_rate, _ = streams()
    f, var = target_stats(s_target)
    rate = rate_stats(s_rate, f)
    nngp, nngp_diag = nngp_slice()
    data = {'f': f, 'var': var, 'nngp': nngp, 'nngp_diag': nngp_diag}
    for T, errs in rate.items():
        data[f'err_{T}'] = errs
    for T in T_CURVES:
        k, err = typical_seed(SEED, T, f, float(np.median(rate[T])))
        data[f'pick_{T}'] = k
    if cache:
        np.savez(cache, **data)
    return data


def towers_for(T, k):
    child = np.random.SeedSequence([SEED, T]).spawn(k + 1)[k]
    return sample(np.random.default_rng(child), T)


def check(data):
    f, var = data['f'], data['var']
    norm2 = float(f[0])                         # ||f||_H^2 = Sigma~(x0, x0)
    half = G // 2
    assert np.allclose(f[half:], -f[:half], atol=1e-12), 'tanh is odd, so f(-x) = -f(x)'
    assert 0 < var <= norm2, 'the mean squared error per tower stays below ||sigma||^2 ||f||^2'
    # each tower output is bounded by ||sigma||_inf = 1
    A = evaluate(sample(np.random.default_rng(1), 2000))
    assert np.abs(A).max() < 1.0
    rms = {T: float(np.sqrt(np.mean(data[f'err_{T}'] ** 2))) for T in T_RATE}
    bound = {T: math.sqrt(norm2) / math.sqrt(T) for T in T_RATE}
    for T in T_RATE:
        assert rms[T] <= bound[T], (T, rms[T], bound[T])
        expected = math.sqrt(var / T)
        assert abs(rms[T] / expected - 1) < 0.15, (T, rms[T], expected)
    slope = np.polyfit(np.log(T_RATE), np.log([rms[T] for T in T_RATE]), 1)[0]
    assert -0.55 < slope < -0.45, slope
    return dict(norm=math.sqrt(norm2), rms=rms, bound=bound, slope=float(slope))


# ==========================================================================
# Drawing helpers
# ==========================================================================
TOWER = (cd.NET_A, cd.NET_B, cd.NET_D)
READ = cd.NET_E
WHITE = '#ffffff'


def tint(colour, amount, base=cd.BG):
    return cd.mix(base, colour, amount)


def runs_w(runs, size):
    if isinstance(runs, str):
        return pm.advance('sans', runs, size)
    return sum(pm.advance(r, t, size) for r, t in runs)


def node(d, x, y, r, colour):
    """A neuron: a small shaded disc with a light rim."""
    d.circle(x, y, r, fill=cd.shade(colour, np.array([0.0, 0.0, 1.0]), 0.78, 0.3), stroke=WHITE, width=1.3)
    d.circle(x - r * 0.28, y - r * 0.3, r * 0.34, fill=WHITE, opacity=0.35)


def edge(d, x1, y1, x2, y2, colour, strength):
    """A random weight: width and opacity grow with |weight| / its standard deviation."""
    s = min(abs(strength), 2.5) / 2.5
    d.line(x1, y1, x2, y2, colour, 0.45 + 1.9 * s, opacity=round(0.22 + 0.6 * s, 2))


def sparkline(d, x, y, w, h, values, colour, lo, hi, width=1.6, dash=None, frame=True, zero=True):
    if frame:
        d.rect(x, y, w, h, fill=cd.BG, rx=4)
    if zero and lo < 0 < hi:
        yz = y + h * (hi - 0) / (hi - lo)
        d.line(x + 3, yz, x + w - 3, yz, cd.RULE, 0.8)
    vals = np.append(values, values[0])        # close the circle
    xs = x + 3 + (w - 6) * np.arange(len(vals)) / (len(vals) - 1)
    ys = y + 3 + (h - 6) * (hi - vals) / (hi - lo)
    d.polyline(list(zip(xs, ys)), stroke=colour, width=width, dash=dash)


# ==========================================================================
# Figure 1: the architecture of Figure 1 with the signals it computes
# ==========================================================================
def fig_hero(data, info):
    f = data['f']
    W = towers_for(T_HERO, int(data[f'pick_{T_HERO}']))
    A = evaluate(W)
    ft, w = approximation(W)
    err = l2(ft - f)
    W1, W2, W3 = W

    Wd, Hd = 900, 540
    d = cd.Doc(Wd, Hd, 'Three random towers and a readout, as in Figure 1 of the paper',
               'Three inputs feed three independent random networks, each with two hidden layers of three '
               'tanh neurons and one output neuron. Small plots show each tower output along a circle of '
               'inputs; a weighted sum of the three gives the network output, drawn against the target.')
    cy = (145, 285, 425)
    col_x = {'in': 58, 1: 190, 2: 280, 3: 370}
    offs = (-34, 0, 34)
    R = 8.5
    sx, sw, sh = 398, 108, 54                  # tower-output plots
    ox, oy, r_plus = 612, 285, 15              # readout node

    # column headers
    heads = [(col_x['in'], 'input', r'n_0 = 3'), (col_x[1], 'layer 1', r'n_1 = 3'),
             (col_x[2], 'layer 2', r'n_2 = 3'), (col_x[3], 'layer 3', r'n_3 = 1'),
             (sx + sw / 2, 'tower output', r'\alpha^{(3)}(x, \theta_i)'),
             (ox, 'readout', r'w_i'), (770, 'network output', r'\tilde{f}(x)')]
    for x, name, sub in heads:
        d.text(x, 30, [('sans-sb', name)], 13, cd.FG, 'middle')
        pm.draw(d, x, 50, sub, 13.5, cd.MUTED, 'middle')

    # tower bands
    for i, c in enumerate(cy):
        d.rect(150, c - 60, 372, 120, fill=tint(TOWER[i], 0.10), rx=12)

    # inputs
    in_y = (241, 285, 329)
    for k, y in enumerate(in_y):
        pm.draw(d, col_x['in'] - 16, y + 5, r'x_%d' % (k + 1), 15, cd.FG, 'end')

    # edges first, then nodes on top
    for i, c in enumerate(cy):
        l1 = [c + o for o in offs]
        for a, ya in enumerate(l1):
            for k, yk in enumerate(in_y):
                edge(d, col_x['in'] + R, yk, col_x[1] - R, ya, TOWER[i], W1[i, a, k] / 1.0)
        for b, yb in enumerate(l1):
            for a, ya in enumerate(l1):
                edge(d, col_x[1] + R, ya, col_x[2] - R, yb, TOWER[i], W2[i, b, a] * math.sqrt(3))
        for b, yb in enumerate(l1):
            edge(d, col_x[2] + R, yb, col_x[3] - R, c, TOWER[i], W3[i, b] * math.sqrt(3))
        d.line(col_x[3] + R, c, sx, c, TOWER[i], 1.4)
    for y in in_y:
        node(d, col_x['in'], y, R, cd.SEAM)
    for i, c in enumerate(cy):
        for h in (1, 2):
            for o in offs:
                node(d, col_x[h], c + o, R, TOWER[i])
        node(d, col_x[3], c, R, TOWER[i])

    for i, c in enumerate(cy):
        pm.draw(d, 296, c - 46, r'\text{tower } %d,\ \theta_%d' % (i + 1, i + 1), 12, TOWER[i])

    # what each tower computes along the circle
    for i, c in enumerate(cy):
        sparkline(d, sx, c - sh / 2, sw, sh, A[i], TOWER[i], -1.0, 1.0)

    # readout
    for i, c in enumerate(cy):
        x1, y1 = sx + sw + 2, c
        x2 = ox - r_plus * 0.94
        y2 = oy + (c - oy) * 0.16
        d.line(x1, y1, x2, y2, cd.FG, 1.5)
        label = r'w_%d = %s' % (i + 1, f'{w[i]:+.2f}'.replace('-', '−'))
        if i == 1:
            pm.draw(d, (x1 + x2) / 2 - 4, c - 9, label, 12.5, cd.FG, 'middle')
        else:
            # beside the line, on the side away from the middle tower
            t = 0.36
            mx, my = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
            pm.draw(d, mx + 12, my + (-6 if i == 0 else 16), label, 12.5, cd.FG)
    d.circle(ox, oy, r_plus, fill=cd.BG, stroke=cd.FG, width=1.5)
    d.line(ox - 8, oy, ox + 8, oy, cd.FG, 1.6)
    d.line(ox, oy - 8, ox, oy + 8, cd.FG, 1.6)

    # the network output against the target
    px, py, pw, ph = 660, 215, 220, 140
    d.line(ox + r_plus, oy, px - 4, oy, cd.FG, 1.5)
    d.polyline([(px - 11, oy - 5), (px - 4, oy), (px - 11, oy + 5)], stroke=cd.FG, width=1.5)
    hi = 1.15 * max(np.abs(f).max(), np.abs(ft).max())
    d.rect(px, py, pw, ph, fill=cd.BG, rx=5)
    sparkline(d, px, py, pw, ph, f, cd.FG, -hi, hi, width=2.0, frame=False)
    sparkline(d, px, py, pw, ph, ft, READ, -hi, hi, width=1.8, frame=False, zero=False)
    pm.draw(d, px + pw / 2, py + ph + 18, r'\tilde{f}\text{ for } T = 3', 13, READ, 'end')
    d.line(px + pw / 2 + 8, py + ph + 13.5, px + pw / 2 + 26, py + ph + 13.5, cd.FG, 2.0)
    pm.draw(d, px + pw / 2 + 32, py + ph + 18, r'\text{target } f', 13, cd.FG)
    d.line(px + pw / 2 - pm.width(r'\tilde{f}\text{ for } T = 3', 13) - 26, py + ph + 13.5,
           px + pw / 2 - pm.width(r'\tilde{f}\text{ for } T = 3', 13) - 8, py + ph + 13.5, READ, 1.8)
    pm.draw(d, px + pw / 2, py + ph + 50,
            r'\|f - \tilde{f}\|_{L_2(\mu)} = %.2f' % err, 14, cd.FG, 'middle')
    pm.draw(d, px + pw / 2, py + ph + 74,
            r'\le \|\sigma\|_{\infty}\|f\|_{\mathcal{H}} / \sqrt{T} = %.2f' % (info['norm'] / math.sqrt(T_HERO)),
            14, cd.FG, 'middle')

    # the input domain: a great circle of the unit sphere, starting at x0
    globe = cd.Globe(d, 66, 438, 34, cd.view_matrix(100, 2))
    globe.sphere(seam=cd.CORE)
    normal = np.cross(U, V)
    globe.great_circle(normal, cd.FG, width=1.6)
    globe.great_circle(normal, cd.FG, width=1.0, dash='2 2.5', opacity=0.5, back=True)
    (gx, gy), depth = globe.project(U)
    d.circle(gx, gy, 3.6, fill=WHITE, stroke=cd.FG, width=1.2)
    pm.draw(d, gx + 7, gy - 5, 'x_0', 12.5, cd.FG)
    d.text(66, 490, [('sans', 'inputs: a circle')], 11.5, cd.MUTED, 'middle')
    d.text(66, 504, [('sans', 'on the unit sphere')], 11.5, cd.MUTED, 'middle')

    # the weight distributions and the readout rule
    yb = Hd - 22
    pm.draw(d, (col_x['in'] + col_x[1]) / 2 + 52, yb, r'W^{(i,1)}_{kl} \sim \mathcal{N}(0, 1)', 13, cd.MUTED, 'middle')
    pm.draw(d, (col_x[1] + col_x[3]) / 2 + 44, yb, r'W^{(i,h)}_{kl} \sim \mathcal{N}(0, 1/3)', 13, cd.MUTED, 'middle')
    pm.draw(d, 742, yb, r'w_i = \alpha^{(3)}(x_0, \theta_i)/T', 13, cd.MUTED, 'middle')
    return d, err, w


# ==========================================================================
# Figure 2: averaging towers recovers the kernel section
# ==========================================================================
RAMP = {3: tint(READ, 0.45, cd.PANEL), 30: tint(READ, 0.72, cd.PANEL), 300: READ}


def axes_frame(d, x0, y0, x1, y1):
    d.line(x0, y1, x1, y1, cd.MUTED, 1)
    d.line(x0, y0, x0, y1, cd.MUTED, 1)


def fig_average(data, info):
    f = data['f']
    curves = {}
    for T in T_CURVES:
        W = towers_for(T, int(data[f'pick_{T}']))
        curves[T] = approximation(W)[0]
    nngp = data['nngp']
    Wd, Hd = 460, 360
    d = cd.Doc(Wd, Hd, 'Averages of T towers approach the kernel section',
               'Three panels for T = 3, 30 and 300 towers: the kernel section of the finite-width kernel along '
               'the circle, the average of T random towers, and the infinite-width kernel for comparison.')
    x0, x1 = 50, 446
    top, ph, gap = 58, 76, 10
    lo, hi = -0.26, 0.26

    def X_(k):
        return x0 + (x1 - x0) * k / G

    def curve(vals, Y_, colour, width, dash=None):
        v = np.append(vals, vals[0])
        d.polyline([(X_(k), Y_(val)) for k, val in enumerate(v)], stroke=colour, width=width, dash=dash)

    for row, T in enumerate(T_CURVES):
        y0 = top + row * (ph + gap)
        y1 = y0 + ph

        def Y_(v, y0=y0, y1=y1):
            return y1 - (y1 - y0) * (v - lo) / (hi - lo)

        d.rect(x0, y0, x1 - x0, ph, fill=cd.BG, rx=3)
        d.line(x0, Y_(0.0), x1, Y_(0.0), cd.RULE, 0.9)
        for v in (-0.2, 0.2):
            d.line(x0, Y_(v), x1, Y_(v), cd.RULE, 0.6, dash='1 3')
        curve(nngp, Y_, cd.MUTED, 1.3, dash='5 4')
        curve(curves[T], Y_, READ, 1.7)
        curve(f, Y_, cd.FG, 1.9)
        err = l2(curves[T] - f)
        label = [('serif-i', 'T'), ('sans', f' = {T} towers  ·  error '), ('mono', f'{err:.3f}')]
        d.text((x0 + x1) / 2, y0 + 17, label, 12, cd.FG, 'middle')
        if row == len(T_CURVES) - 1:
            for v in (-0.2, 0.0, 0.2):
                d.text(x0 - 6, Y_(v) + 4, [('mono', f'{v:.1f}'.replace('-', '−'))], 11, cd.MUTED, 'end')
    yb = top + 3 * ph + 2 * gap
    for deg in (0, 90, 180, 270, 360):
        xx = x0 + (x1 - x0) * deg / 360
        d.line(xx, yb, xx, yb + 4, cd.MUTED, 1)
        d.text(xx, yb + 17, [('mono', f'{deg}°')], 11, cd.MUTED, 'middle')
    d.text((x0 + x1) / 2, yb + 37, 'position on the circle', 12.5, cd.MUTED, 'middle')
    items = [(r'f = \tilde{\Sigma}^{(3)}(\cdot, x_0)', cd.FG, None, 1.9),
             (r'\text{average of } T \text{ towers}', READ, None, 1.7),
             (r'\text{infinite width: } \Sigma^{(3)}(\cdot, x_0)', cd.MUTED, '5 4', 1.3)]
    return d, items, curves


def legend_rows(d, rows, x, y, size=12.5):
    for row in rows:
        xx = x
        for src, colour, dash, width in row:
            d.line(xx, y - 4, xx + 22, y - 4, colour, width, dash=dash)
            xx += 28 + pm.draw(d, xx + 28, y, src, size, cd.FG) + 20
        y += 21


# ==========================================================================
# Figure 3: the error of the theorem's weights against T
# ==========================================================================
def fig_rate(data, info):
    Wd, Hd = 460, 350
    d = cd.Doc(Wd, Hd, 'L2 error of T random towers with the weights of Theorem 1',
               'Error against the number of towers on logarithmic axes, with the bound of Theorem 1 and the '
               'exact mean error; both fall like one over the square root of T.')
    x0, x1, y0, y1 = 62, 360, 44, 296
    lx0, lx1 = 0.0, 4.0
    ly0, ly1 = -3.0, 0.0

    def X_(T):
        return x0 + (x1 - x0) * (math.log10(T) - lx0) / (lx1 - lx0)

    def Y_(v):
        return y1 - (y1 - y0) * (math.log10(v) - ly0) / (ly1 - ly0)

    for e in range(-3, 1):
        d.line(x0, Y_(10 ** e), x1, Y_(10 ** e), cd.RULE, 0.8)
        d.text(x0 - 7, Y_(10 ** e) + 4, [('mono', {-3: '0.001', -2: '0.01', -1: '0.1', 0: '1'}[e])], 11, cd.MUTED, 'end')
    for e in range(0, 5):
        xx = X_(10 ** e)
        d.line(xx, y1, xx, y1 + 4, cd.MUTED, 1)
        d.text(xx, y1 + 17, [('mono', ['1', '10', '100', '1k', '10k'][e])], 11, cd.MUTED, 'middle')
    axes_frame(d, x0, y0, x1, y1)
    d.text((x0 + x1) / 2, y1 + 38, [('sans', 'number of towers '), ('serif-i', 'T')], 12.5, cd.MUTED, 'middle')

    # spread of the draws (10th to 90th percentile) and their root mean square
    q10 = [float(np.quantile(data[f'err_{T}'], 0.1)) for T in T_RATE]
    q90 = [float(np.quantile(data[f'err_{T}'], 0.9)) for T in T_RATE]
    poly = [(X_(T), Y_(v)) for T, v in zip(T_RATE, q90)] + [(X_(T), Y_(v)) for T, v in zip(T_RATE[::-1], q10[::-1])]
    d.path('M' + ' L'.join(f'{cd.fmt(a)} {cd.fmt(b)}' for a, b in poly) + 'Z', fill=tint(READ, 0.22, cd.PANEL))
    # the bound and the exact mean
    norm, var = info['norm'], data['var']
    d.line(X_(1), Y_(norm), X_(10 ** 4), Y_(norm / 100), cd.FG, 1.8)
    d.line(X_(1), Y_(math.sqrt(var)), X_(10 ** 4), Y_(math.sqrt(var) / 100), cd.FG, 1.2, dash='5 4')
    for T in T_RATE:
        d.circle(X_(T), Y_(info['rms'][T]), 3.0, fill=READ)
    for T in T_CURVES:
        d.circle(X_(T), Y_(info['rms'][T]), 5.8, fill='none', stroke=READ, width=1.6)
    # direct labels at the right end
    yb, ym = Y_(norm / 100), Y_(math.sqrt(var) / 100)
    d.text(x1 + 8, yb - 3, [('sans', 'Theorem 1')], 12, cd.FG)
    pm.draw(d, x1 + 8, yb + 12, r'\|\sigma\|_{\infty}\|f\|/\sqrt{T}', 12, cd.FG)
    d.text(x1 + 8, ym + 8, [('sans', 'expected')], 12, cd.FG)
    d.text(x1 + 8, ym + 22, [('sans', 'error')], 12, cd.FG)
    # axis title and key
    pm.draw(d, 8, 22, r'\|f - \tilde{f}\|_{L_2(\mu)}', 13, cd.FG)
    kx, ky = 236, 66
    d.circle(kx + 7, ky - 4, 3.0, fill=READ)
    d.text(kx + 18, ky, 'root mean square of draws', 12, cd.FG)
    d.rect(kx + 1, ky + 9, 12, 10, fill=tint(READ, 0.22, cd.PANEL))
    d.text(kx + 18, ky + 18, '10–90 % of draws', 12, cd.FG)
    d.circle(kx + 7, ky + 32, 5.8, fill='none', stroke=READ, width=1.6)
    d.text(kx + 18, ky + 36, [('serif-i', 'T'), ('sans', ' = 3, 30, 300 (curves)')], 12, cd.FG)
    return d


FIGURES = ('multi-layer-random-features', 'multi-layer-random-features-average',
           'multi-layer-random-features-rate')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--cache', help='store or reuse the sampled statistics in this .npz file')
    args = ap.parse_args(argv)
    data = compute(args.cache)
    info = check(data)
    print(f"||f||_H = {info['norm']:.4f}, mean squared error per tower V = {data['var']:.4f}, "
          f"fitted slope {info['slope']:.3f}, NNGP Sigma^(3)(x0,x0) = {data['nngp_diag']:.4f}")
    OUT.mkdir(parents=True, exist_ok=True)
    hero, err, w = fig_hero(data, info)
    print(f'opening figure: T = 3 error {err:.4f} (median {np.median(data["err_3"]):.4f}), weights {np.round(w, 4)}')
    avg, items, curves = fig_average(data, info)
    legend_rows(avg, [items[:2], items[2:]], 8, 20)
    for T in T_CURVES:
        print(f'T = {T}: error {l2(curves[T] - data["f"]):.4f} (median {np.median(data[f"err_{T}"]):.4f})')
    rate = fig_rate(data, info)
    for name, doc in zip(FIGURES, (hero, avg, rate)):
        svg = doc.svg()
        (OUT / f'{name}.svg').write_text(svg, encoding='utf-8')
        print(f'{name}.svg  {doc.w}x{doc.h}  {len(svg.encode()) // 1024} KB')


if __name__ == '__main__':
    main()
