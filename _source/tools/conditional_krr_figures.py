"""Figure plate for "Conditional KRR: Injecting Unpenalized Features into Kernel Methods with
Applications to Kernel Thresholding" (Takhanov and Assylbekov, ICML 2026, arXiv:2605.26067).

Development tool, not part of the site build. It needs NumPy, fontTools, Matplotlib (for its
STIXGeneral font) and the font checkouts described in tools/kissing_figures/README.md.
From the source root (the folder containing build.py):

    KISSING_FONT_DIR=/path/to/fonts python3 tools/conditional_krr_figures.py

It computes everything it draws, checks the numbers below, and writes three SVG files to
illustrations/conditional_krr_svg/. The statistics of the third figure take a few minutes;
``--cache FILE`` stores them and reuses them on the next run. The site build only copies the
SVG files; captions, ledger and notes live in illustrations/conditional_krr.py.

The example is the paper's Fourier setting (Section 6): X = [0, 2pi) with the uniform measure P,
K(x, y) = 1 + sum_{i>=1} i^(-2s) cos(i(x - y)) with s = 2, which has the closed form
1 + pi^4/90 - pi^2 t^2/12 + pi t^3/12 - t^4/48 for t = (x - y) mod 2pi, and the unpenalized span
F = span{1, cos x, sin x, cos 2x, sin 2x}, so k = 5. Conditional KRR minimises
(1/N) sum (f(x_i) - y_i)^2 + lambda |f|^2 over the native space, the seminorm vanishing on F.

Theorem 3.2: with P_N the empirical measure of the data, it equals least squares on f_1..f_k
followed by KRR with the residual kernel K_{P_N} on the residuals r = (I - Pi_F) y, where
F = [f_a(x_i)] is k x N and Pi_F = F^T (F F^T)^{-1} F. For P_N the residual kernel is
K_P(x, y) = K(x, y) - a(x)^T K(X, y) - K(x, X) a(y) + a(x)^T K(X, X) a(y), with
a(x) = F^T (F F^T)^{-1} [f_1(x), ..., f_k(x)]^T, the least-squares weights at x.

Theorem 4.2 compares conditional KRR with the F-conditional learner f_par + h, where f_par is the
L2(P)-projection of the target onto F and h is KRR with the population residual kernel K_P on
Y_i - f_par(X_i). For the uniform P, K_P(x, y) = sum_{i>=3} i^(-4) cos(i(x - y)) (the kernel with
its first frequencies removed). The cost of conditioning is c_con = ||f^ - f_par - h||^2 in L2(P).
Both estimators are linear in Y, so with D = L1 - L2 (difference of their smoothing matrices)
E_eps[c_con] = ||D f_perp(X)||^2 + sigma^2 sum_i ||D_i||^2 exactly: a signal part that depends on
the target only through its residual part f_perp, and a noise part. Theorem 4.2 bounds the first
by c1 ||f||^2_{H_K^F} k log^{1/2}(2k/delta)/N^{1/2} and the second by c2 sigma^2/N.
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

OUT = HERE.parent / 'illustrations' / 'conditional_krr_svg'

TAU = 2 * math.pi
Q_FREQ = 2                         # F = constants and frequencies 1..Q_FREQ
K_FEAT = 2 * Q_FREQ + 1            # k = dim F = 5
LAM = 1e-3                         # ridge parameter lambda (loss (1/N) sum + lambda |f|^2)
GRID = 256                         # equally spaced points for L2(P) norms (P uniform)
T_GRID = TAU * np.arange(GRID) / GRID
J_WORST = 40                       # frequencies 3..J_WORST span the worst-case search
SEED = 260526067                   # arXiv:2605.26067; every stream below is spawned from it

N_HERO, SIGMA_HERO = 48, 0.15      # the opening figure
N_ORACLE, SIGMA_ORACLE = 200, 0.3  # the oracle comparison
N_RATE = (20, 32, 50, 80, 125, 200, 320, 500, 800, 1250, 2000, 3200)


def designs_for(N):
    """Independent designs X used for the statistics at sample size N."""
    return 200 if N <= 200 else 100 if N <= 800 else 40 if N <= 1250 else 20 if N <= 2000 else 12


# --------------------------------------------------------------------------
# The kernel, the features and the target
# --------------------------------------------------------------------------
def bernoulli4(t):
    """sum_{i>=1} cos(i t) / i^4 (closed form on [0, 2pi], extended periodically)."""
    t = np.mod(t, TAU)
    return math.pi ** 4 / 90 - math.pi ** 2 * t ** 2 / 12 + math.pi * t ** 3 / 12 - t ** 4 / 48


def kernel(x, y):
    return 1.0 + bernoulli4(np.subtract.outer(x, y))


def residual_kernel_population(x, y):
    """K_P for the uniform measure: K without its constant and frequencies 1..Q_FREQ."""
    d = np.subtract.outer(x, y)
    out = kernel(x, y) - 1.0
    for i in range(1, Q_FREQ + 1):
        out -= np.cos(i * d) / i ** 4
    return out


def features(x):
    """[f_1(x), ..., f_k(x)] as rows: (len(x), k)."""
    cols = [np.ones_like(x)]
    for i in range(1, Q_FREQ + 1):
        cols += [np.cos(i * x), np.sin(i * x)]
    return np.stack(cols, axis=1)


def target_parts(x):
    """The target f = f_par + f_perp: f_par in F, f_perp orthogonal to F in L2(P)."""
    f_par = 0.25 + 0.95 * np.sin(x) + 0.5 * np.cos(2 * x)
    f_perp = 0.45 * np.sin(3 * x) + 0.25 * np.cos(5 * x)
    return f_par, f_perp


def target(x):
    a, b = target_parts(x)
    return a + b


# --------------------------------------------------------------------------
# Conditional KRR, two ways, and the F-conditional learner
# --------------------------------------------------------------------------
class Design:
    """Everything that depends on the inputs X only."""

    def __init__(self, X):
        self.X = X
        N = len(X)
        self.N = N
        self.F = features(X).T                                   # k x N
        self.G = self.F @ self.F.T                               # F F^T
        self.U = np.linalg.solve(self.G, self.F).T               # N x k, Pi_F = U F
        self.KXX = kernel(X, X)
        B = self.KXX @ self.F.T                                  # K F^T, N x k
        # (I - Pi_F) K (I - Pi_F) by low-rank updates
        self.KP = (self.KXX - self.U @ B.T - B @ self.U.T + self.U @ (self.F @ B) @ self.U.T)
        self.KP = 0.5 * (self.KP + self.KP.T)

    def project_out(self, v):
        return v - self.U @ (self.F @ v)                         # (I - Pi_F) v

    def weights(self, t):
        """a(t)^T for each t: rows of length N, the least-squares weights."""
        return features(t) @ self.U.T

    def residual_kernel(self, t):
        """K_{P_N}(t, X) = (K(t, X) - a(t)^T K(X, X)) (I - Pi_F)."""
        A = kernel(t, self.X) - self.weights(t) @ self.KXX
        return A - (A @ self.U) @ self.F

    def two_stage(self, Y, t):
        """Least squares on F, then KRR with the residual kernel on the residuals."""
        r = self.project_out(Y)
        c = np.linalg.solve(self.KP + self.N * LAM * np.eye(self.N), r)
        f_lin = self.weights(t) @ Y
        g = self.residual_kernel(t) @ c
        return f_lin + g, f_lin, g, r

    def direct(self, Y, t):
        """Conditional KRR from the CPD system (K + N lambda I) alpha + F^T beta = y, F alpha = 0."""
        N, k = self.N, self.F.shape[0]
        M = np.zeros((N + k, N + k))
        M[:N, :N] = self.KXX + N * LAM * np.eye(N)
        M[:N, N:] = self.F.T
        M[N:, :N] = self.F
        sol = np.linalg.solve(M, np.concatenate([Y, np.zeros(k)]))
        return kernel(t, self.X) @ sol[:N] + features(t) @ sol[N:]

    def oracle_smoother(self, t):
        """L2: h(t) = L2 (Y - f_par(X)), KRR with the population residual kernel."""
        A = residual_kernel_population(self.X, self.X) + self.N * LAM * np.eye(self.N)
        return np.linalg.solve(A, residual_kernel_population(t, self.X).T).T

    def ckrr_smoother(self, t):
        """L1: f^(t) = L1 Y for conditional KRR."""
        Z = np.linalg.solve(self.KP + self.N * LAM * np.eye(self.N), self.residual_kernel(t).T)
        Zt = Z.T
        return self.weights(t) + Zt - (Zt @ self.U) @ self.F    # a(t)^T + K_P(t,X)(K_P+N lam I)^{-1}(I - Pi_F)


def unit_ball_basis(X):
    """Columns cos(jx)/j^2, sin(jx)/j^2, j = 3..J_WORST: unit coefficient vectors have unit seminorm."""
    js = np.arange(Q_FREQ + 1, J_WORST + 1)
    return np.concatenate([np.cos(np.outer(X, js)) / js ** 2, np.sin(np.outer(X, js)) / js ** 2], axis=1)


def cost_parts(X):
    """(noise part / sigma^2, worst-case signal part per unit seminorm^2) of E_eps[c_con]."""
    dsg = Design(X)
    D = dsg.ckrr_smoother(T_GRID) - dsg.oracle_smoother(T_GRID)
    noise = float(np.sum(D ** 2) / GRID)
    s = np.linalg.svd(D @ unit_ball_basis(X), compute_uv=False)
    return noise, float(s[0] ** 2 / GRID)


def l2sq(v):
    return float(np.mean(v ** 2))


# --------------------------------------------------------------------------
# Statistics
# --------------------------------------------------------------------------
def streams():
    return np.random.SeedSequence(SEED).spawn(3)        # hero, oracle, rate


def draw_data(seed, N, sigma):
    rng = np.random.default_rng(seed)
    X = rng.uniform(0.0, TAU, N)
    Y = target(X) + sigma * rng.standard_normal(N)
    return X, Y


def compute(cache=None):
    if cache and Path(cache).is_file():
        data = dict(np.load(cache, allow_pickle=False))
        return {k: (v if v.shape else v.item()) for k, v in data.items()}
    _, _, s_rate = streams()
    data = {}
    for N, child in zip(N_RATE, s_rate.spawn(len(N_RATE))):
        rng = np.random.default_rng(child)
        parts = np.array([cost_parts(rng.uniform(0.0, TAU, N)) for _ in range(designs_for(N))])
        data[f'noise_{N}'] = parts[:, 0]
        data[f'signal_{N}'] = parts[:, 1]
        print(f'  N = {N}: {designs_for(N)} designs, median N*noise {N * np.median(parts[:, 0]):.3f}, '
              f'median N*signal {N * np.median(parts[:, 1]):.2e}', flush=True)
    if cache:
        np.savez(cache, **data)
    return data


def hero_data():
    s_hero, _, _ = streams()
    X, Y = draw_data(s_hero, N_HERO, SIGMA_HERO)
    order = np.argsort(X)
    return X[order], Y[order]


def oracle_data():
    _, s_oracle, _ = streams()
    return draw_data(s_oracle, N_ORACLE, SIGMA_ORACLE)


def slope(Ns, vals):
    return float(np.polyfit(np.log(Ns), np.log(vals), 1)[0])


def check(data):
    info = {}
    # Theorem 3.2 on the drawn data: two routes, one function
    for name, (X, Y) in (('hero', hero_data()), ('oracle', oracle_data())):
        dsg = Design(X)
        two, f_lin, g, r = dsg.two_stage(Y, T_GRID)
        diff = float(np.abs(two - dsg.direct(Y, T_GRID)).max())
        assert diff < 1e-9, (name, diff)
        assert np.abs(dsg.F @ r).max() < 1e-9 * np.abs(Y).max() * len(Y), 'residuals are orthogonal to F'
        ev = np.linalg.eigvalsh(dsg.KP)
        assert ev.min() > -1e-9 * ev.max(), 'the residual Gram matrix is positive semidefinite'
        assert np.abs(dsg.KP @ dsg.F.T).max() < 1e-9 * np.abs(dsg.KXX).max() * len(Y), 'K_P annihilates F'
        info[f'diff_{name}'] = diff
    # the population residual kernel is orthogonal to F in L2(P), in each argument
    # (up to aliasing of frequencies near GRID on the equally spaced grid, below 1e-9)
    KPg = residual_kernel_population(T_GRID, T_GRID)
    assert np.abs(KPg @ features(T_GRID)).max() / GRID < 1e-8
    # the exact E_eps formula against Monte Carlo on one design
    rng = np.random.default_rng(7)
    X = rng.uniform(0, TAU, 60)
    dsg = Design(X)
    L1, L2 = dsg.ckrr_smoother(T_GRID), dsg.oracle_smoother(T_GRID)
    D = L1 - L2
    f_par_X, f_perp_X = target_parts(X)
    f_par_T, _ = target_parts(T_GRID)
    exact = l2sq(D @ f_perp_X) + 0.3 ** 2 * float(np.sum(D ** 2) / GRID)
    eps = 0.3 * rng.standard_normal((len(X), 4000))
    Y = (f_par_X + f_perp_X)[:, None] + eps
    hat = L1 @ Y
    h = L2 @ (Y - f_par_X[:, None])
    mc = float(np.mean((hat - f_par_T[:, None] - h) ** 2))
    assert abs(mc / exact - 1) < 0.05, (mc, exact)
    # the worst case is resolved by frequencies up to J_WORST
    B = D @ unit_ball_basis(X)
    js = np.arange(Q_FREQ + 1, 61)
    B60 = D @ np.concatenate([np.cos(np.outer(X, js)) / js ** 2, np.sin(np.outer(X, js)) / js ** 2], axis=1)
    s40, s60 = np.linalg.svd(B, compute_uv=False)[0], np.linalg.svd(B60, compute_uv=False)[0]
    assert abs(s60 / s40 - 1) < 1e-3, (s40, s60)
    # rates: the noise part tends to sigma^2 k / N, the least-squares price of k features
    med_noise = np.array([np.median(data[f'noise_{N}']) for N in N_RATE])
    med_signal = np.array([np.median(data[f'signal_{N}']) for N in N_RATE])
    big = np.array(N_RATE) >= 125
    info['noise_ratio_last'] = float(N_RATE[-1] * med_noise[-1] / K_FEAT)
    assert abs(info['noise_ratio_last'] - 1) < 0.03, info['noise_ratio_last']
    info['slope_noise'] = slope(np.array(N_RATE)[big], med_noise[big])
    info['slope_signal'] = slope(np.array(N_RATE)[big], med_signal[big])
    assert -1.1 < info['slope_noise'] < -0.9, info['slope_noise']
    assert info['slope_signal'] < -0.8, info['slope_signal']
    info['med_noise'], info['med_signal'] = med_noise, med_signal
    return info


# ==========================================================================
# Drawing helpers
# ==========================================================================
ORANGE, TEAL, MAGENTA, VIOLET = cd.NET_A, cd.NET_E, cd.NET_B, cd.NET_D
WHITE = '#ffffff'


def tint(colour, amount, base=cd.BG):
    return cd.mix(base, colour, amount)


class Box:
    """A plot panel over x in [0, 2pi) with a value range."""

    def __init__(self, d, x, y, w, h, lo, hi, pad=6):
        self.d, self.x, self.y, self.w, self.h, self.lo, self.hi, self.pad = d, x, y, w, h, lo, hi, pad

    def X(self, t):
        return self.x + self.pad + (self.w - 2 * self.pad) * np.asarray(t) / TAU

    def Y(self, v):
        return self.y + self.pad + (self.h - 2 * self.pad) * (self.hi - np.asarray(v)) / (self.hi - self.lo)

    def frame(self, fill=cd.BG, zero=True):
        self.d.rect(self.x, self.y, self.w, self.h, fill=fill, rx=5)
        if zero and self.lo < 0 < self.hi:
            y0 = float(self.Y(0.0))
            self.d.line(self.x + 4, y0, self.x + self.w - 4, y0, cd.RULE, 0.9)

    def curve(self, t, v, colour, width=1.8, dash=None, opacity=None):
        t = np.append(t, TAU)
        v = np.append(v, v[0])                   # periodic: close at 2pi
        self.d.polyline(list(zip(self.X(t), self.Y(v))), stroke=colour, width=width, dash=dash, opacity=opacity)

    def dots(self, t, v, r=2.3, fill=cd.FG, opacity=None, stroke=None):
        for a, b in zip(self.X(t), self.Y(v)):
            if stroke:
                self.d.circle(a, b, r, fill=fill, stroke=stroke, width=0.8, opacity=opacity)
            else:
                self.d.circle(a, b, r, fill=fill, opacity=opacity)


def arrow(d, pts, colour=cd.FG, width=1.4, head=6.5):
    d.polyline(pts, stroke=colour, width=width)
    (x1, y1), (x2, y2) = pts[-2], pts[-1]
    ang = math.atan2(y2 - y1, x2 - x1)
    tip = [(x2 - head * math.cos(ang - 0.42), y2 - head * math.sin(ang - 0.42)), (x2, y2),
           (x2 - head * math.cos(ang + 0.42), y2 - head * math.sin(ang + 0.42))]
    d.polyline(tip, stroke=colour, width=width)


def legend_line(d, x, y, colour, width, dash=None, length=22):
    d.line(x, y - 4, x + length, y - 4, colour, width, dash=dash)
    return length + 6


def sci(v, digits=0):
    """v as m·10^e for platemath."""
    e = int(math.floor(math.log10(abs(v))))
    m = v / 10 ** e
    ms = f'{m:.{digits}f}'
    return (ms + r' \cdot ' if ms != '1' else '') + r'10^{%d}' % e


# ==========================================================================
# Figure 1: the structure of conditional KRR, computed on one data set
# ==========================================================================
def fig_hero(info):
    X, Y = hero_data()
    dsg = Design(X)
    t = T_GRID
    fhat, f_lin, g, r = dsg.two_stage(Y, t)
    f_true = target(t)
    f_lin_X = dsg.weights(X) @ Y

    Wd, Hd = 900, 636
    d = cd.Doc(Wd, Hd, 'Conditional KRR as least squares plus kernel ridge regression on the residuals',
               'Noisy samples of a target on the interval from 0 to 2 pi are fitted in two steps: least '
               'squares on five unpenalized Fourier features, then kernel ridge regression with the residual '
               'kernel on the residuals. The sum is the conditional KRR estimate, which is also obtained '
               'directly by minimising the penalised loss. A formula box defines the residual kernel.')
    lo = min(Y.min(), f_true.min()) - 0.25
    hi = max(Y.max(), f_true.max()) + 0.25
    rr = 1.18 * max(np.abs(r).max(), np.abs(g).max())

    P1 = Box(d, 24, 88, 210, 132, lo, hi)
    P2 = Box(d, 300, 88, 210, 132, lo, hi)
    P3 = Box(d, 300, 300, 210, 132, -rr, rr)
    P4 = Box(d, 650, 192, 226, 140, lo, hi)
    ox, oy, ro = 590, 262, 14

    # --- the direct route along the top ---
    top = 40
    route = MAGENTA
    arrow(d, [(P1.x + P1.w / 2, P1.y - 4), (P1.x + P1.w / 2, top), (P4.x + P4.w / 2, top), (P4.x + P4.w / 2, P4.y - 5)],
          colour=route, width=1.4)
    pm.draw(d, (P1.x + P1.w / 2 + P4.x + P4.w / 2) / 2, top - 9,
            r'\text{conditional KRR in one step:}\quad \hat{f} = \arg\min_{f}'
            r'\ \frac{1}{N}\sum_i (f(x_i) - y_i)^2 + \lambda \|f\|^2_{\mathcal{H}_K^{\mathcal{F}}}',
            13.5, cd.FG, 'middle')

    # --- panel 1: data ---
    P1.frame()
    P1.curve(t, f_true, cd.MUTED, 1.2, dash='4 3')
    P1.dots(X, Y, 2.4, cd.FG)
    d.text(P1.x + 8, P1.y - 8, [('sans-sb', 'data')], 13, cd.FG)
    pm.draw(d, P1.x + P1.w / 2, P1.y + P1.h + 21, r'y_i = f(x_i) + \varepsilon_i,\ \ i = 1, \ldots, N', 12.5, cd.MUTED, 'middle')

    # --- panel 2: least squares on the features ---
    P2.frame()
    for a, b, c in zip(X, Y, f_lin_X):
        d.line(float(P2.X(a)), float(P2.Y(b)), float(P2.X(a)), float(P2.Y(c)), cd.MUTED, 0.7, opacity=0.6)
    P2.curve(t, f_lin, ORANGE, 2.0)
    P2.dots(X, Y, 2.1, cd.FG, opacity=0.55)
    d.text(P2.x + 8, P2.y - 8, [('sans-sb', 'least squares on '), ], 13, cd.FG)
    pm.draw(d, P2.x + 8 + pm.advance('sans-sb', 'least squares on ', 13), P2.y - 8, r'f_1, \ldots, f_k', 13.5, cd.FG)
    pm.draw(d, P2.x + P2.w / 2, P2.y + P2.h + 21, r'\hat{f}_{\mathcal{F}}(x) = a(x)^{\top} y', 13.5, ORANGE, 'middle')

    arrow(d, [(P1.x + P1.w + 6, P1.y + P1.h / 2), (P2.x - 7, P2.y + P2.h / 2)], colour=cd.FG)

    # --- arrow down: residuals ---
    ax_ = P2.x + P2.w / 2
    arrow(d, [(ax_, P2.y + P2.h + 32), (ax_, P3.y - 6)], colour=cd.FG)
    d.text(ax_ + 10, P2.y + P2.h + 49, [('sans', 'residuals')], 12.5, cd.MUTED)
    pm.draw(d, ax_ + 10, P2.y + P2.h + 66, r'r = (I - \Pi_F)\, y', 13.5, cd.FG)

    # --- panel 3: KRR with the residual kernel on the residuals ---
    P3.frame()
    P3.curve(t, g, TEAL, 2.0)
    P3.dots(X, r, 2.1, cd.FG, opacity=0.8)
    d.text(P3.x + 8, P3.y + P3.h + 20, [('sans-sb', 'KRR with the residual kernel')], 13, cd.FG)
    pm.draw(d, P3.x + 8, P3.y + P3.h + 42,
            r'\hat{g}(x) = K_P(x, X)\,(K_P(X, X) + N\lambda I)^{-1} r', 13.5, TEAL)

    # --- the sum ---
    p2 = (P2.x + P2.w + 6, P2.y + P2.h / 2)
    p3 = (P3.x + P3.w + 6, P3.y + P3.h / 2)
    arrow(d, [p2, (ox - ro * 0.75, oy - ro * 0.7)], colour=ORANGE, width=1.6)
    arrow(d, [p3, (ox - ro * 0.75, oy + ro * 0.7)], colour=TEAL, width=1.6)
    pm.draw(d, (p2[0] + ox) / 2 + 6, (p2[1] + oy) / 2 - 8, r'\hat{f}_{\mathcal{F}}', 14, ORANGE)
    pm.draw(d, (p3[0] + ox) / 2 + 8, (p3[1] + oy) / 2 + 18, r'\hat{g}', 14, TEAL)
    d.circle(ox, oy, ro, fill=cd.BG, stroke=cd.FG, width=1.5)
    d.line(ox - 7.5, oy, ox + 7.5, oy, cd.FG, 1.6)
    d.line(ox, oy - 7.5, ox, oy + 7.5, cd.FG, 1.6)
    arrow(d, [(ox + ro + 2, oy), (P4.x - 6, oy)], colour=cd.FG)

    # --- panel 4: the conditional KRR estimate ---
    P4.frame()
    P4.dots(X, Y, 2.0, cd.FG, opacity=0.35)
    P4.curve(t, f_true, cd.FG, 1.3, dash='4 3')
    P4.curve(t, fhat, MAGENTA, 2.2)
    d.text(P4.x + 8, P4.y - 8, [('sans-sb', 'conditional KRR')], 13, cd.FG)
    pm.draw(d, P4.x + P4.w / 2, P4.y + P4.h + 22, r'\hat{f} = \hat{f}_{\mathcal{F}} + \hat{g}', 14, MAGENTA, 'middle')
    kx, ky = P4.x + 6, P4.y + P4.h + 46
    kx += legend_line(d, kx, ky, MAGENTA, 2.2)
    kx += pm.draw(d, kx, ky, r'\hat{f}', 12.5, cd.FG) + 16
    kx += legend_line(d, kx, ky, cd.FG, 1.3, dash='4 3')
    pm.draw(d, kx, ky, r'\text{target } f', 12.5, cd.FG)
    # Theorem 3.2 at the meeting point of the two routes
    tx = P4.x + P4.w / 2 - 12
    d.text(tx, 82, [('sans-sb', 'Theorem 3.2')], 12.5, MAGENTA, 'end')
    d.text(tx, 99, [('sans', 'the two routes give')], 12, cd.FG, 'end')
    d.text(tx, 115, [('sans', 'the same function;')], 12, cd.FG, 'end')
    pm.draw(d, tx, 132, r'\text{here within } ' + sci(info['diff_hero']), 12, cd.FG, 'end')

    # --- the example ---
    ex, ey = 24, 300
    d.text(ex, ey + 4, [('sans-sb', 'example')], 12.5, cd.MUTED)
    lines = [r'K(x, y) = 1 + \sum_{i \geq 1} i^{-4} \cos i(x - y)',
             r'f_1, \ldots, f_5 = 1, \cos x, \sin x, \cos 2x, \sin 2x',
             r'x_i \sim \text{uniform on } [0, 2\pi),\ N = %d' % N_HERO,
             r'\sigma = %.2f,\ \lambda = 10^{-3}' % SIGMA_HERO]
    for i, src in enumerate(lines):
        pm.draw(d, ex, ey + 28 + 23 * i, src, 12.5, cd.FG)

    # --- the residual kernel ---
    by = 490
    d.rect(18, by, Wd - 36, Hd - by - 14, fill=cd.BG, rx=8)
    d.text(36, by + 26, [('sans-sb', 'residual kernel')], 13.5, TEAL)
    pm.draw(d, 36 + pm.advance('sans-sb', 'residual kernel', 13.5) + 18, by + 27,
            r'K_P(x, y) = K(x, y) - a(x)^{\top} K(X, y) - K(x, X)\, a(y) + a(x)^{\top} K(X, X)\, a(y)', 16, cd.FG)
    pm.draw(d, 36, by + 62,
            r'a(x) = F^{\top}(FF^{\top})^{-1} [f_1(x), \ldots, f_k(x)]^{\top}\text{ holds the least-squares weights at } x,'
            r'\text{ so } a(x)^{\top} y = \hat{f}_{\mathcal{F}}(x)\text{; } F = [f_a(x_i)] \in \mathbb{R}^{k \times N}', 13, cd.FG)
    pm.draw(d, 36, by + 92,
            r'\text{on the data the same projection makes both: }\ r = (I - \Pi_F)\, y,\quad '
            r'K_P(X, X) = (I - \Pi_F)\, K(X, X)\, (I - \Pi_F),\quad \Pi_F = F^{\top}(FF^{\top})^{-1}F', 13, cd.FG)
    pm.draw(d, 36, by + 118,
            r'\text{here } P \text{ is the empirical measure of the data; for the uniform } P\text{, } K_P(x, y) = '
            r'\sum_{i \geq 3} i^{-4} \cos i(x - y)\text{, the kernel with frequencies 0, 1, 2 cut off}', 13, cd.MUTED)
    return d, dict(err=l2sq(fhat - f_true))


# ==========================================================================
# Figure 2: conditional KRR against the F-conditional learner
# ==========================================================================
def fig_oracle(info):
    X, Y = oracle_data()
    dsg = Design(X)
    t = T_GRID
    fhat = dsg.ckrr_smoother(t) @ Y
    f_par_X, _ = target_parts(X)
    f_par_t, _ = target_parts(t)
    h = dsg.oracle_smoother(t) @ (Y - f_par_X)
    oracle = f_par_t + h
    f_true = target(t)
    c_con = l2sq(fhat - oracle)
    err_or = l2sq(oracle - f_true)
    err_ck = l2sq(fhat - f_true)

    Wd, Hd = 460, 412
    d = cd.Doc(Wd, Hd, 'Conditional KRR next to the F-conditional learner',
               'Top: the target, the F-conditional learner that is told the F-part of the target, and '
               'conditional KRR, on one sample of 200 noisy points. Bottom: the gap between the two learners '
               'and the error of the F-conditional learner, on a common scale.')
    lo = min(Y.min(), f_true.min()) - 0.1
    hi = max(Y.max(), f_true.max()) + 0.1
    A = Box(d, 40, 62, 406, 188, lo, hi, pad=4)
    span = 1.2 * max(np.abs(fhat - oracle).max(), np.abs(oracle - f_true).max())
    B = Box(d, 40, 272, 406, 84, -span, span, pad=4)
    A.frame()
    A.dots(X, Y, 1.5, cd.MUTED, opacity=0.45)
    A.curve(t, f_true, cd.FG, 1.6)
    A.curve(t, oracle, VIOLET, 2.0, dash='6 4')
    A.curve(t, fhat, MAGENTA, 1.6)
    B.frame()
    B.curve(t, oracle - f_true, VIOLET, 1.5, dash='6 4')
    B.curve(t, fhat - oracle, MAGENTA, 1.8)
    # axes
    for v in np.arange(math.ceil(lo), math.floor(hi) + 1):
        d.text(A.x - 6, float(A.Y(v)) + 4, [('mono', f'{v:.0f}'.replace('-', '−'))], 11, cd.MUTED, 'end')
    for v in (-0.1, 0.1):
        if abs(v) < span:
            d.text(B.x - 6, float(B.Y(v)) + 4, [('mono', f'{v:.1f}'.replace('-', '−'))], 11, cd.MUTED, 'end')
            d.line(B.x + 4, float(B.Y(v)), B.x + B.w - 4, float(B.Y(v)), cd.RULE, 0.6, dash='1 3')
    d.text(B.x + 8, B.y + 15, [('sans', 'differences')], 11.5, cd.MUTED)
    for frac, lab in ((0, '0'), (0.5, r'\pi'), (1, r'2\pi')):
        xx = B.x + B.pad + (B.w - 2 * B.pad) * frac
        d.line(xx, B.y + B.h, xx, B.y + B.h + 4, cd.MUTED, 1)
        pm.draw(d, xx, B.y + B.h + 19, lab, 12.5, cd.MUTED, 'middle')
    # legend
    lx, ly = 40, 22
    x = lx
    x += legend_line(d, x, ly, cd.FG, 1.6)
    x += pm.draw(d, x, ly, r'\text{target } f', 12.5, cd.FG) + 16
    x += legend_line(d, x, ly, VIOLET, 2.0, dash='6 4')
    x += pm.draw(d, x, ly, r'f_{\parallel} + h\text{, told } f_{\parallel}', 12.5, cd.FG) + 16
    x += legend_line(d, x, ly, MAGENTA, 1.6)
    pm.draw(d, x, ly, r'\hat{f}\text{, conditional KRR}', 12.5, cd.FG)
    pm.draw(d, lx, ly + 22, r'N = %d,\ \sigma = %.1f,\ \lambda = 10^{-3}' % (N_ORACLE, SIGMA_ORACLE), 12, cd.MUTED)
    # the two numbers under the lower panel
    yb = B.y + B.h + 44
    x = lx
    x += legend_line(d, x, yb, MAGENTA, 1.8)
    pm.draw(d, x, yb, r'\hat{f} - f_{\parallel} - h\text{: }\ c_{\mathrm{con}} = %.4f' % c_con, 12.5, cd.FG)
    x = 250
    x += legend_line(d, x, yb, VIOLET, 1.5, dash='6 4')
    pm.draw(d, x, yb, r'f_{\parallel} + h - f\text{: } %.4f' % err_or, 12.5, cd.FG)
    return d, dict(c_con=c_con, err_oracle=err_or, err_ckrr=err_ck)


# ==========================================================================
# Figure 3: the two parts of the expected cost against N
# ==========================================================================
def fig_cost(data, info):
    Wd, Hd = 460, 386
    d = cd.Doc(Wd, Hd, 'The two terms of Theorem 4.2 against the sample size',
               'Logarithmic axes. The noise part of the expected cost of conditioning, per unit noise variance, '
               'approaches k over N, the price of least squares with k features. The largest signal part over '
               'targets of unit seminorm is far smaller and also falls like one over N, faster than the '
               'one over square root of N of the first term of Theorem 4.2.')
    x0, x1, y0, y1 = 62, 360, 92, 318
    lx0, lx1 = math.log10(16), math.log10(4000)
    ly0, ly1 = -7.0, 0.0

    def X_(N):
        return x0 + (x1 - x0) * (math.log10(N) - lx0) / (lx1 - lx0)

    def Y_(v):
        return y1 - (y1 - y0) * (math.log10(v) - ly0) / (ly1 - ly0)

    d.rect(x0, y0, x1 - x0, y1 - y0, fill=cd.BG, rx=3)
    for e in range(-7, 1):
        if e > -7:
            d.line(x0, Y_(10 ** e), x1, Y_(10 ** e), cd.RULE, 0.7)
        pm.draw(d, x0 - 7, Y_(10 ** e) + 4, '1' if e == 0 else r'10^{%d}' % e, 11.5, cd.MUTED, 'end')
    for N, lab in ((20, '20'), (100, '100'), (1000, '1000')):
        xx = X_(N)
        d.line(xx, y1, xx, y1 + 4, cd.MUTED, 1)
        d.text(xx, y1 + 17, [('mono', lab)], 11, cd.MUTED, 'middle')
    d.text((x0 + x1) / 2, y1 + 38, [('sans', 'sample size '), ('serif-i', 'N')], 12.5, cd.MUTED, 'middle')

    Ns = np.array(N_RATE, dtype=float)
    for key, colour in (('noise', ORANGE), ('signal', TEAL)):
        q10 = [float(np.quantile(data[f'{key}_{N}'], 0.1)) for N in N_RATE]
        q90 = [float(np.quantile(data[f'{key}_{N}'], 0.9)) for N in N_RATE]
        med = [float(np.median(data[f'{key}_{N}'])) for N in N_RATE]
        poly = [(X_(N), Y_(v)) for N, v in zip(N_RATE, q90)] + [(X_(N), Y_(v)) for N, v in zip(N_RATE[::-1], q10[::-1])]
        d.path('M' + ' L'.join(f'{cd.fmt(a)} {cd.fmt(b)}' for a, b in poly) + 'Z', fill=tint(colour, 0.25))
        d.polyline([(X_(N), Y_(v)) for N, v in zip(N_RATE, med)], stroke=colour, width=1.4)
        for N, v in zip(N_RATE, med):
            d.circle(X_(N), Y_(v), 3.0, fill=colour)
    # k/N: least squares with k features
    d.line(X_(16), Y_(K_FEAT / 16), X_(4000), Y_(K_FEAT / 4000), cd.FG, 1.3, dash='5 4')
    # slope -1/2 guide through the first signal median
    s0 = float(np.median(data[f'signal_{N_RATE[0]}']))
    n_end = 4000
    d.line(X_(N_RATE[0]), Y_(s0), X_(n_end), Y_(s0 * math.sqrt(N_RATE[0] / n_end)), cd.FG, 1.1, dash='1.5 3')
    # direct labels at the right
    pm.draw(d, x1 + 8, Y_(K_FEAT / 4000) - 4, r'k/N', 12.5, cd.FG)
    pm.draw(d, x1 + 8, Y_(s0 * math.sqrt(N_RATE[0] / n_end)) + 4, r'\propto N^{-1/2}', 12.5, cd.FG)
    # axis title and key
    pm.draw(d, 8, 22, r'\mathbb{E}_{\varepsilon}[c_{\mathrm{con}}] = \col{%s}{\text{signal part}} + '
                      r'\sigma^2 \cdot \col{%s}{\text{noise part}}' % (TEAL, ORANGE), 13.5, cd.FG)
    ky = 46
    d.circle(16, ky - 4, 3.0, fill=ORANGE)
    pm.draw(d, 26, ky, r'\text{noise part per unit } \sigma^2 \text{ (second term of Theorem 4.2)}', 12, cd.FG)
    d.circle(16, ky + 16, 3.0, fill=TEAL)
    pm.draw(d, 26, ky + 20, r'\text{signal part, largest over } \|f\|_{\mathcal{H}_K^{\mathcal{F}}} = 1\text{ (first term)}', 12, cd.FG)
    return d


FIGURES = ('conditional-krr', 'conditional-krr-oracle', 'conditional-krr-cost')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--cache', help='store or reuse the statistics of the third figure in this .npz file')
    args = ap.parse_args(argv)
    data = compute(args.cache)
    info = check(data)
    print(f"two routes differ by {info['diff_hero']:.1e} (hero) and {info['diff_oracle']:.1e} (oracle data); "
          f"N*noise/k at N = {N_RATE[-1]}: {info['noise_ratio_last']:.4f}; slopes for N >= 125: "
          f"noise {info['slope_noise']:.3f}, signal {info['slope_signal']:.3f}")
    OUT.mkdir(parents=True, exist_ok=True)
    hero, hinfo = fig_hero(info)
    oracle, oinfo = fig_oracle(info)
    cost = fig_cost(data, info)
    print(f"opening figure: ||f^ - f||^2 = {hinfo['err']:.4f}; oracle figure: c_con = {oinfo['c_con']:.5f}, "
          f"oracle error {oinfo['err_oracle']:.5f}, conditional KRR error {oinfo['err_ckrr']:.5f}")
    for name, doc in zip(FIGURES, (hero, oracle, cost)):
        svg = doc.svg()
        (OUT / f'{name}.svg').write_text(svg, encoding='utf-8')
        print(f'{name}.svg  {doc.w}x{doc.h}  {len(svg.encode()) // 1024} KB')


if __name__ == '__main__':
    main()
