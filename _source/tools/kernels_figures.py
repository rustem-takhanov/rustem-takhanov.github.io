"""Figure plates for the two papers on Mercer kernels.

Development tool, not part of the site build (see tools/constraints_figures.py for how to run it;
this script also needs SciPy):

    KISSING_FONT_DIR=/path/to/fonts python3 tools/kernels_figures.py [slug ...]

Everything drawn is computed here. Eigenpairs of the Matérn and Gaussian kernels on [0, 1] come from
a Nyström discretisation at two resolutions, and only quantities on which the two agree are drawn.
The Legendre-series kernels have exact formulas. The SVG files go to illustrations/kernels_svg/.

Papers: mercer-uniform-convergence (arXiv:2205.00487), kernel-entropy (arXiv:2204.04512).
"""
from __future__ import annotations

import math

import numpy as np
from scipy.sparse.linalg import eigsh
from scipy.special import zeta

import platekit as pk
from platekit import (BG, FG, GOLD, MAGENTA, MUTED, ORANGE, PANEL, RULE, TEAL, VIOLET, WHITE, cd, pm)

FOLDER = 'kernels_svg'
ELL = 0.2
KERNELS = {
    'matern32': lambda r: (1 + math.sqrt(3) * r / ELL) * np.exp(-math.sqrt(3) * r / ELL),
    'matern52': lambda r: (1 + math.sqrt(5) * r / ELL + 5 * r * r / (3 * ELL * ELL)) * np.exp(-math.sqrt(5) * r / ELL),
    'gauss': lambda r: np.exp(-r * r / (2 * 0.1 ** 2)),
}
TOP = {'matern32': 60, 'matern52': 40, 'gauss': 30}
_CACHE = {}


def nystrom(name, M):
    """Leading eigenpairs of the integral operator on [0, 1] (Lebesgue measure), trapezoid rule with M nodes."""
    key = (name, M)
    if key not in _CACHE:
        k = TOP[name]
        x = np.linspace(0, 1, M)
        w = np.full(M, 1 / (M - 1))
        w[[0, -1]] /= 2
        K = KERNELS[name](np.abs(x[:, None] - x[None, :]))
        A = np.sqrt(w)[:, None] * K * np.sqrt(w)[None, :]
        lam, U = eigsh(A, k=k, which='LA', v0=np.ones(M) / math.sqrt(M))
        order = np.argsort(-lam)
        lam, U = lam[order], U[:, order]
        phi = U / np.sqrt(w)[:, None]
        phi *= np.sign(phi[0])[None, :]
        rem = np.concatenate([np.diag(K)[:, None], np.diag(K)[:, None] - np.cumsum(lam[None, :] * phi ** 2, axis=1)], axis=1)
        _CACHE[key] = dict(x=x, w=w, lam=lam, phi=phi, rem=rem, sup=rem.max(axis=0), tail=(w[:, None] * rem).sum(axis=0),
                           supphi=np.abs(phi).max(axis=0))
    return _CACHE[key]


def reliable(name, tol=0.01):
    """The fine solution and the largest N up to which sup and tail agree with the coarse one within tol."""
    a, b = nystrom(name, 1501), nystrom(name, 3001)
    ok = (np.abs(a['sup'] / b['sup'] - 1) < tol) & (np.abs(a['tail'] / b['tail'] - 1) < tol)
    n = len(ok) if ok.all() else int(np.argmin(ok))
    return b, n - 1                                        # index N runs 0..n-1


def legendre(s, N):
    """Kernel sum_i (i+1)^(-s) p_i(x) p_i(y) on [-1, 1], p_i the orthonormal Legendre polynomials.

    Tail sum of eigenvalues and supremum of the remainder (attained at the end points, where p_i^2 = i + 1/2).
    """
    N = np.asarray(N, float)
    return zeta(s, N + 2), zeta(s - 1, N + 2) - 0.5 * zeta(s, N + 2)


def exponent(T, C):
    """Least-squares slope of ln C against ln T."""
    return float(np.polyfit(np.log(T), np.log(C), 1)[0])


def mercer_data():
    out = {}
    for name in KERNELS:
        sol, nmax = reliable(name)
        out[name] = dict(sol=sol, nmax=nmax)
    assert out['matern32']['nmax'] >= 50 and out['matern52']['nmax'] >= 35 and out['gauss']['nmax'] >= 24
    rows = []
    for name, label, smooth, m in (('matern32', 'Matérn 3/2 on [0, 1]', 'C²', 1), ('matern52', 'Matérn 5/2 on [0, 1]', 'C⁴', 2)):
        d = out[name]
        N = np.arange(d['nmax'] // 2, d['nmax'] + 1)
        rows.append((label, smooth, m / (m + 1), exponent(d['sol']['tail'][N], d['sol']['sup'][N]),
                     float(d['sol']['sup'][d['nmax']] / d['sol']['tail'][d['nmax']])))
    for s, smooth, m in ((7, 'C²', 1), (11, 'C⁴', 2)):
        N = np.arange(50, 201)
        T, C = legendre(s, N)
        rows.append((f'Legendre series, λᵢ = (i + 1)⁻{"⁷" if s == 7 else "¹¹"}', smooth, m / (m + 1), exponent(T, C), float(C[-1] / T[-1])))
    d = out['gauss']
    N = np.arange(d['nmax'] // 2, d['nmax'] + 1)
    rows.append(('Gaussian on [0, 1]', 'C^∞', None, exponent(d['sol']['tail'][N], d['sol']['sup'][N]),
                 float(d['sol']['sup'][d['nmax']] / d['sol']['tail'][d['nmax']])))
    out['rows'] = rows
    return out


def fig_mercer_hero():
    data = mercer_data()
    d = pk.new(900, 520, 'The remainder of a truncated Mercer series: its average and its maximum',
               'Left: the remainder of the Mercer series on the diagonal, along the interval from 0 to 1, for a Matérn '
               'kernel truncated after 4, 8, 16 and 30 terms; it is nearly flat inside and rises at both ends. '
               'Right: the maximum of the remainder against the sum of the remaining eigenvalues on logarithmic '
               'axes for three kernels, between a line of slope one and a guide line of slope one half.')
    # ---- left: the remainder on the diagonal
    pk.panel(d, 18, 16, 424, 488)
    pk.eyebrow(d, 36, 40, 'The remainder on the diagonal')
    w = pm.draw(d, 36, 64, r'K_N(x, x) = K(x, x) - \sum_{i \le N} \lambda_i \phi_i(x)^2', 13, FG)
    pk.label(d, 36, 84, 'Matérn 5/2 kernel on [0, 1], length scale 0.2', 11.5, MUTED)
    sol = data['matern52']['sol']
    ax = pk.Axes(d, 84, 108, 300, 300, (0, 1), (1e-6, 1), ylog=True)
    tv, tl = pk.log_ticks(1e-6, 1, 2)
    ax.yticks(tv, tl, math=True)
    ax.xticks([0, 0.5, 1], ['0', '0.5', '1'])
    ax.xlabel('x', dy=34)
    cols = [ORANGE, TEAL, VIOLET, MAGENTA]
    idx = np.unique(np.concatenate([np.arange(0, 3001, 6), np.arange(0, 60), np.arange(2941, 3001)]))
    for N, col in zip((4, 8, 16, 30), cols):
        ax.line(sol['x'][[0, -1]], [sol['tail'][N]] * 2, col, 1.0, dash='4 3')
        ax.line(sol['x'][idx], sol['rem'][idx, N], col, 1.7)
        ax.dots([0, 1], [sol['sup'][N]] * 2, 3.2, col)
        ax.text(1, sol['sup'][N], f'N = {N}', 11, col, 'start', dx=8, dy=4, role='sans-m')
    x = 36
    x += pk.swatch_dot(d, x, 462, FG)
    pk.label(d, x, 462, 'maximum, at the ends', 11, MUTED)
    x += 142
    x += pk.swatch_line(d, x, 462, FG, 1.0, dash='4 3')
    pk.label(d, x, 462, 'average = sum of the eigenvalues left out', 11, MUTED)
    pk.label(d, 36, 484, f'at N = 30 the maximum is {sol["sup"][30] / sol["tail"][30]:.1f} times the average', 11, MUTED)
    # ---- right: maximum against tail
    pk.panel(d, 456, 16, 426, 488)
    pk.eyebrow(d, 474, 40, 'Maximum against average')
    pk.label(d, 474, 64, 'Each dot is one truncation level N; N grows towards the lower left.', 11.5, MUTED)
    bx = pk.Axes(d, 542, 84, 316, 330, (1e-12, 1), (1e-12, 10), xlog=True, ylog=True)
    tv, tl = pk.log_ticks(1e-12, 1, 3)
    bx.yticks(tv, tl, math=True)
    bx.xticks(tv, tl, math=True)
    bx.xlabel(r'\text{sum of the eigenvalues left out, }\sum_{i > N} \lambda_i', size=11.5, dy=38)
    pk.vlabel(d, 478, 84 + 250, 'maximum of the remainder', 11.5, MUTED)
    t = np.array([1e-12, 1.0])
    bx.band(t, t, t ** 0.5, pk.tint(TEAL, 0.10))
    bx.line(t, t, FG, 1.2)
    bx.line(t, t ** 0.5, TEAL, 1.3, dash='5 3')
    N = np.arange(1, 201)
    T, C = legendre(7, N)
    keep = T > 1e-12
    bx.line(T[keep], C[keep], ORANGE, 1.6)
    bx.dots(T[keep][::3], C[keep][::3], 2.3, ORANGE)
    for name, col in (('matern32', VIOLET), ('gauss', GOLD)):
        dd = data[name]
        n = np.arange(1, dd['nmax'] + 1)
        Tn, Cn = dd['sol']['tail'][n], dd['sol']['sup'][n]
        keep = Tn > 1e-12
        bx.line(Tn[keep], Cn[keep], col, 1.6)
        bx.dots(Tn[keep], Cn[keep], 2.3, col)
    bx.text(1e-6, 1e-3, 'guaranteed for kernels with two', 10.5, TEAL, 'end', dx=-6, dy=-18)
    bx.text(1e-6, 1e-3, 'continuous derivatives: slope ½', 10.5, TEAL, 'end', dx=-6, dy=-5)
    bx.text(1, 1e-9, 'never below the', 10.5, FG, 'end', dx=-8, dy=0)
    bx.text(1, 1e-9, 'average: slope 1', 10.5, FG, 'end', dx=-8, dy=13)
    bx.text(1e-9, legendre(7, 30)[1], 'Legendre series', 10.5, ORANGE, 'start', dx=-74, dy=-34, role='sans-m')
    x = 474
    for label, col in (('Matérn 3/2', VIOLET), ('Gaussian', GOLD), ('Legendre series, exact', ORANGE)):
        x += pk.swatch_dot(d, x, 484, col)
        pk.label(d, x, 484, label, 11, MUTED)
        x += pk.text_width('sans', label, 11) + 18
    return d, data


def fig_mercer_eigen(data):
    d = pk.new(460, 356, 'A bound on the size of eigenfunctions',
               'Largest absolute value of each eigenfunction against its index for the Matérn 5/2 and Gaussian '
               'kernels, as dots, with the bound that follows from the remainder as lines above them.')
    pk.panel(d, 14, 14, 432, 328)
    pk.label(d, 30, 40, 'One more term of the series cannot exceed the remainder:', 11.5, FG)
    pm.draw(d, 30, 62, r'\lambda_{N+1} \, \phi_{N+1}(x)^2 \le K_N(x, x)', 13, FG)
    ax = pk.Axes(d, 70, 86, 350, 172, (0.5, 30.5), (1, 10), ylog=True)
    ax.yticks([1, 2, 5, 10], ['1', '2', '5', '10'])
    ax.xticks([1, 10, 20, 30])
    ax.xlabel(r'\text{index of the eigenfunction}', size=11.5, dy=32)
    worst = 0.0
    for name, col in (('matern52', VIOLET), ('gauss', GOLD)):
        dd = data[name]
        n = min(dd['nmax'], 30)
        i = np.arange(1, n + 1)
        sup = dd['sol']['supphi'][:n]
        bound = np.sqrt(dd['sol']['sup'][:n] / dd['sol']['lam'][:n])
        assert (sup <= bound * (1 + 1e-6)).all()
        worst = max(worst, float((sup / bound).max()))
        ax.line(i, bound, col, 1.5)
        ax.dots(i, sup, 2.6, col)
    x = 30
    x += pk.swatch_dot(d, x, 316, FG)
    pk.label(d, x, 316, 'largest value of the eigenfunction', 11, MUTED)
    x += 196
    x += pk.swatch_line(d, x, 316, FG, 1.5)
    pk.label(d, x, 316, 'the bound', 11, MUTED)
    x = 30
    for label, col in (('Matérn 5/2', VIOLET), ('Gaussian', GOLD)):
        x += pk.swatch_box(d, x, 334, col)
        pk.label(d, x, 334, label, 11, MUTED)
        x += pk.text_width('sans', label, 11) + 18
    return d, worst


def make_mercer():
    d, data = fig_mercer_hero()
    pk.save(d, FOLDER, 'mercer-uniform-convergence')
    f, worst = fig_mercer_eigen(data)
    pk.save(f, FOLDER, 'mercer-uniform-convergence-eigenfunctions')
    for name in KERNELS:
        dd = data[name]
        print(f'  {name}: reliable up to N = {dd["nmax"]}; sup/tail there {dd["sol"]["sup"][dd["nmax"]] / dd["sol"]["tail"][dd["nmax"]]:.2f}')
    for row in data['rows']:
        print('  ', row[0], '|', row[1], '| guaranteed', None if row[2] is None else round(row[2], 3), '| observed', round(row[3], 3),
              '| ratio', round(row[4], 1))
    print('   eigenfunction sup / bound, largest:', round(worst, 3))


# ==========================================================================
# kernel-entropy
# ==========================================================================
def spectral_entropy(lam, delta):
    lam = np.asarray(lam, float)
    above = lam[lam > delta]
    return float(np.log(above / delta).sum()), int(len(above))


def gauss_spectrum():
    sol, nmax = reliable('gauss')
    a = nystrom('gauss', 1501)
    lam = sol['lam']
    n = int(np.argmax(np.abs(a['lam'] / lam - 1) > 0.01)) if (np.abs(a['lam'] / lam - 1) > 0.01).any() else len(lam)
    assert n >= 24 and lam[n - 1] < 1e-9
    return lam[:n], sol


def fig_entropy_hero():
    lam, sol = gauss_spectrum()
    delta = 1e-5
    E, m = spectral_entropy(lam, delta)
    d = pk.new(900, 500, 'The spectral quantity behind the entropy bounds',
               'Left: eigenvalues of a Gaussian kernel as bars on a logarithmic axis with a threshold; the parts of '
               'the bars above the threshold are filled. Right: the same quantity as a function of the threshold for '
               'three eigenvalue sequences, two with polynomial decay and the Gaussian one.')
    pk.panel(d, 18, 16, 430, 468)
    pk.eyebrow(d, 36, 40, 'Eigenvalues above a threshold')
    pm.draw(d, 36, 66, r'\mathcal{E}(\delta) = \sum_{\lambda_i > \delta} \ln \frac{\lambda_i}{\delta} \qquad m_\delta = |\{ i : \lambda_i > \delta \}|', 13, FG)
    pk.label(d, 36, 92, 'Gaussian kernel on [0, 1], length scale 0.1', 11.5, MUTED)
    nb = min(len(lam), 24)
    ax = pk.Axes(d, 84, 112, 336, 290, (0.3, nb + 0.7), (1e-10, 1), ylog=True)
    tv, tl = pk.log_ticks(1e-10, 1, 2)
    ax.yticks(tv, tl, math=True)
    ax.xticks([1, 5, 10, 15, 20])
    ax.xlabel(r'\text{index } i', size=11.5, dy=34)
    for i in range(nb):
        v = max(lam[i], 1e-10)
        ax.bar(i + 0.62, i + 1.38, 1e-10, min(v, delta), pk.tint(MUTED, 0.45))
        if v > delta:
            ax.bar(i + 0.62, i + 1.38, delta, v, ORANGE)
    ax.hline(delta, FG, 1.2, dash='5 3')
    ax.math(nb + 0.7, delta, r'\delta = 10^{-5}', 12, FG, 'end', dx=-6, dy=-7)
    pk.label(d, 36, 452, 'On a logarithmic axis the filled area is the sum:', 11.5, MUTED)
    w = pm.draw(d, 36, 472, r'\mathcal{E}(\delta) = %.1f, \quad m_\delta = %d' % (E, m), 12.5, ORANGE)
    # ---- right
    pk.panel(d, 462, 16, 420, 468)
    pk.eyebrow(d, 480, 40, 'How it grows as the threshold falls')
    pk.label(d, 480, 64, 'The faster the eigenvalues decay, the slower the growth.', 11.5, MUTED)
    bx = pk.Axes(d, 530, 84, 322, 318, (10, 1e10), (1, 1e6), xlog=True, ylog=True)
    tv, tl = pk.log_ticks(10, 1e10, 3)
    bx.xticks(tv, tl, math=True)
    tv, tl = pk.log_ticks(1, 1e6, 1)
    bx.yticks(tv, tl, math=True)
    bx.xlabel(r'1 / \delta', dy=36)
    inv = np.logspace(1, 10, 55)
    i = np.arange(1, 200001, dtype=float)
    series = [(r'\lambda_i = i^{-2}', i ** -2.0, TEAL, 0.5), (r'\lambda_i = i^{-4}', i ** -4.0, VIOLET, 0.25),
              ('Gaussian', lam, GOLD, None)]
    info = {}
    for label, spec, col, slope in series:
        vals = np.array([spectral_entropy(spec, 1 / v)[0] for v in inv])
        ok = vals > 0
        if label == 'Gaussian':
            ok &= inv <= 1 / lam[-1]
        bx.line(inv[ok], vals[ok], col, 2.0)
        if slope:
            fit = exponent(inv[-15:], vals[-15:])
            info[label] = fit
            assert abs(fit - slope) < 0.03
        if label == 'Gaussian':
            bx.text(inv[ok][-1], vals[ok][-1], 'Gaussian kernel', 11, col, 'end', dx=-4, dy=18, role='sans-m')
        else:
            bx.math(inv[-1], vals[-1], label, 12, col, 'end', dx=-8, dy=-10)
    assert len(i) ** -2.0 < 1 / inv[-1]
    x = 480
    pk.label(d, x, 456, 'Polynomial decay with exponent γ: growth like', 11.5, MUTED)
    x += pk.text_width('sans', 'Polynomial decay with exponent γ: growth like', 11.5) + 5
    x += pm.draw(d, x, 456, r'\delta^{-1/\gamma}', 12.5, FG) + 5
    pk.label(d, x, 456, f'(fitted {info[series[0][0]]:.2f}, {info[series[1][0]]:.2f}).', 11.5, MUTED)
    pk.label(d, 480, 473, 'Gaussian kernel: slower than any power of 1/δ.', 11.5, MUTED)
    return d, dict(E=E, m=m, lam=lam, slopes=info)


def cover_ellipse(a, b, eps):
    """Discs of radius eps on a triangular lattice that meet the ellipse x²/a² + y²/b² ≤ 1 (best of several shifts)."""
    s = math.sqrt(3) * eps
    t = np.linspace(0, 2 * math.pi, 1441)
    boundary = np.stack([a * np.cos(t), b * np.sin(t)], axis=1)
    best = None
    for sx in np.linspace(0, 1, 6, endpoint=False):
        for sy in np.linspace(0, 1, 6, endpoint=False):
            pts = []
            for j in range(-30, 31):
                y = (j + sy) * s * math.sqrt(3) / 2
                for i in range(-30, 31):
                    x = (i + sx + 0.5 * (j % 2)) * s
                    if abs(x) > a + eps or abs(y) > b + eps:
                        continue
                    inside = (x / a) ** 2 + (y / b) ** 2 <= 1
                    if inside or np.hypot(boundary[:, 0] - x, boundary[:, 1] - y).min() < eps:
                        pts.append((x, y))
            if best is None or len(pts) < len(best):
                best = pts
    # check that the chosen discs really cover the ellipse
    g = np.linspace(-1, 1, 161)
    X, Y = np.meshgrid(a * g, b * g)
    inside = (X / a) ** 2 + (Y / b) ** 2 <= 1
    P = np.array(best)
    dist = np.min(np.hypot(X[inside][:, None] - P[None, :, 0], Y[inside][:, None] - P[None, :, 1]), axis=1)
    assert dist.max() <= eps * (1 + 1e-9)
    return best


def fig_entropy_ellipse():
    a, b, eps = 1.0, 0.5, 0.17
    pts = cover_ellipse(a, b, eps)
    d = pk.new(460, 330, 'Covering an ellipse with discs',
               'An ellipse with semi-axes one and one half covered by discs of radius 0.17 placed on a triangular '
               'lattice.')
    pk.panel(d, 14, 14, 432, 302)
    pk.label(d, 30, 40, 'In L₂ the unit ball of the kernel space is an ellipsoid with semi-axes', 11.5, FG)
    w = pm.draw(d, 30, 60, r'\sqrt{\lambda_1} \ge \sqrt{\lambda_2} \ge \dots', 12.5, FG)
    pk.label(d, 30 + w + 6, 60, 'Its ε-entropy is the logarithm of the number', 11.5, FG)
    pk.label(d, 30, 76, 'of balls of radius ε needed to cover it. Two axes of it:', 11.5, FG)
    cx, cy, sc = 172, 190, 118
    for x, y in pts:
        d.circle(cx + sc * x, cy - sc * y, sc * eps, fill=pk.tint(TEAL, 0.16), stroke=TEAL, width=0.8)
    d.add(f'<ellipse cx="{cd.fmt(cx)}" cy="{cd.fmt(cy)}" rx="{cd.fmt(sc * a)}" ry="{cd.fmt(sc * b)}" fill="none" stroke="{FG}" stroke-width="1.8"/>')
    d.line(cx, cy, cx + sc * a, cy, FG, 1.1)
    d.line(cx, cy, cx, cy - sc * b, FG, 1.1)
    pm.draw(d, cx + sc * a / 2, cy + 15, r'\sqrt{\lambda_1}', 11.5, FG, 'middle')
    pm.draw(d, cx - 6, cy - sc * b / 2 + 4, r'\sqrt{\lambda_2}', 11.5, FG, 'end')
    n = len(pts)
    ratio = a * b / eps ** 2
    assert n >= ratio
    tx = 330
    pk.label(d, tx, 140, str(n), 20, TEAL, role='sans-m')
    pk.label(d, tx, 158, 'discs suffice', 11, MUTED)
    pk.label(d, tx, 196, f'{ratio:.1f}', 20, FG, role='sans-m')
    pk.label(d, tx, 214, 'ratio of areas:', 11, MUTED)
    pk.label(d, tx, 229, 'no fewer can do', 11, MUTED)
    w = pm.draw(d, tx, 262, r'\ln %d = %.2f' % (n, math.log(n)), 12, MUTED)
    pk.label(d, 30, 298, f'semi-axes 1 and 0.5, ε = {eps}', 11, MUTED)
    return d, dict(n=n, ratio=ratio)


def fig_entropy_field(spec):
    lam, sol = spec
    rng = np.random.default_rng(20261223)
    k = len(lam)
    m = 8
    g = rng.standard_normal((3, k))
    phi = sol['phi'][:, :k]
    full = (g * np.sqrt(lam)[None, :]) @ phi.T
    part = (g[:, :m] * np.sqrt(lam[:m])[None, :]) @ phi[:, :m].T
    w = sol['w']
    mse = float(((full - part) ** 2 @ w).mean())
    tail = float(lam[m:].sum())
    d = pk.new(460, 330, 'Sample paths of the Gaussian field with the kernel as covariance',
               'Three random functions on the interval from 0 to 1, each drawn with all computed terms of its '
               'Karhunen–Loève expansion and with only the first eight.')
    pk.panel(d, 14, 14, 432, 302)
    pk.label(d, 30, 40, 'The lower bounds describe a random function instead: the Gaussian', 11.5, FG)
    pk.label(d, 30, 56, 'field whose covariance is the kernel, cut after its first terms.', 11.5, FG)
    lim = float(np.abs(full).max()) * 1.08
    ax = pk.Axes(d, 62, 78, 366, 176, (0, 1), (-lim, lim))
    ax.yticks([-2, -1, 0, 1, 2])
    ax.xticks([0, 0.5, 1], ['0', '0.5', '1'])
    step = 6
    for r, col in zip(range(3), (ORANGE, TEAL, VIOLET)):
        ax.line(sol['x'][::step], full[r, ::step], col, 1.0, opacity=0.55)
        ax.line(sol['x'][::step], part[r, ::step], col, 1.9)
    x = 30
    x += pk.swatch_line(d, x, 290, FG, 1.9)
    pk.label(d, x, 290, f'first {m} terms', 11, MUTED)
    x += 96
    x += pk.swatch_line(d, x, 290, MUTED, 1.0)
    pk.label(d, x, 290, f'all {k} computed terms', 11, MUTED)
    pk.label(d, 30, 308, f'expected squared error of the cut: the sum of the other eigenvalues, {tail:.4f}', 11, MUTED)
    return d, dict(m=m, k=k, tail=tail, mse=mse)


def make_entropy():
    d, info = fig_entropy_hero()
    pk.save(d, FOLDER, 'kernel-entropy')
    e, cov = fig_entropy_ellipse()
    pk.save(e, FOLDER, 'kernel-entropy-ellipse')
    f, fld = fig_entropy_field(gauss_spectrum())
    pk.save(f, FOLDER, 'kernel-entropy-field')
    print('  Gaussian spectrum:', len(info['lam']), 'reliable eigenvalues, first', np.round(info['lam'][:4], 4), 'last %.1e' % info['lam'][-1])
    print('  E(1e-5) = %.2f, m = %d' % (info['E'], info['m']), '| slopes', {k: round(v, 3) for k, v in info['slopes'].items()})
    print('  ellipse cover:', cov, '| field:', fld)


MAKERS = {'mercer-uniform-convergence': make_mercer, 'kernel-entropy': make_entropy}

if __name__ == '__main__':
    pk.run(MAKERS)
