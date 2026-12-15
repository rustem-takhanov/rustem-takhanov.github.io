"""Figure plate for "Learning from Modular Bits with an Application to Post-Quantum Encryption".

Development tool, not part of the site build. It needs fontTools, Matplotlib (for its
STIXGeneral font) and the font checkouts described in tools/kissing_figures/README.md.
From the source root (the folder containing build.py):

    KISSING_FONT_DIR=/path/to/fonts python3 tools/modular_bits_figures.py

The script checks every toy instance it draws, then writes four SVG files to
illustrations/modular_bits_svg/ (the plate's three figures and a text-free thumbnail for the home page). The site build only copies those files; the captions,
ledger and notes live in illustrations/modular_bits.py.

Definitions follow arXiv:2612.17488. Bits are numbered from the right, [r]_1 being the
least significant bit of r in {0, ..., p-1}, and an example (x, b) is consistent with a
multiplier c when b = (-1)^[cx mod p]_i. The public-key scheme (Section 4) uses i = 1,
m = 8n examples for an n-bit prime p and hidden residues r_j in {1, ..., B},
B = floor((p - 1)/m).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'kissing_figures'))

import capdraw as cd  # noqa: E402
import platemath as pm  # noqa: E402

OUT = HERE.parent / 'illustrations' / 'modular_bits_svg'

RECV = cd.NET_E      # the receiver, who keeps c
SEND = cd.NET_A      # the sender
PUB = cd.NET_B       # a retained LWE sample
CAND = cd.NET_D      # candidate multipliers in the opening figure
WHITE = '#ffffff'


def tint(colour, amount, base=cd.BG):
    """`amount` of colour over the plate background (TikZ's colour!amount)."""
    return cd.mix(base, colour, amount)


# ==========================================================================
# Exact toy instances and their checks
# ==========================================================================
def is_prime(n):
    return n > 1 and all(n % q for q in range(2, int(n ** 0.5) + 1))


def bit(r, i):
    """[r]_i, the i-th binary digit of r counted from the right (i = 1 is the last)."""
    return (r >> (i - 1)) & 1


def phi(c, x, p, i=1):
    """The label (-1)^[cx mod p]_i."""
    return -1 if bit(c * x % p, i) else 1


# ---- opening figure: one prime, one multiplier, two lists of six inputs ----
P_HERO = 61
C_HERO = 16
X_RANDOM = (21, 39, 30, 23, 26, 28)
A_HALF = (1, 2, 3, 5, 7, 9)
X_HALF = tuple(2 * a % P_HERO for a in A_HALF)


def wheel_states(p, c, xs, i=1):
    """Per example j and candidate d = 1..p-1: 2 if d fits examples 1..j,
    1 if d fits example j but an earlier one ruled it out, 0 if example j rules it out."""
    alive = set(range(1, p))
    rows, counts = [], []
    for x in xs:
        b = phi(c, x, p, i)
        agree = {d for d in range(1, p) if phi(d, x, p, i) == b}
        assert len(agree) == (p - 1) // 2          # every label keeps exactly half
        alive &= agree
        rows.append([2 if d in alive else (1 if d in agree else 0) for d in range(1, p)])
        counts.append(len(alive))
    return rows, counts, alive


def runs_of(row, value_set):
    """Number of maximal runs of candidates 1..p-1 (in order) whose state is in value_set."""
    runs, inside = 0, False
    for s in row:
        if (s in value_set) and not inside:
            runs += 1
        inside = s in value_set
    return runs


def check_hero():
    p, c = P_HERO, C_HERO
    assert is_prime(p) and p.bit_length() == 6
    half = (p - 1) // 2
    inv2 = pow(2, -1, p)
    # the last bit of r is 0 exactly when r/2 mod p lies in the lower half {1, ..., (p-1)/2}
    assert all((bit(r, 1) == 0) == (1 <= r * inv2 % p <= half) for r in range(1, p))
    rows_a, counts_a, alive_a = wheel_states(p, c, X_RANDOM)
    rows_b, counts_b, alive_b = wheel_states(p, c, X_HALF)
    assert counts_a == [30, 15, 8, 4, 2, 1] and alive_a == {c}
    assert counts_b == [30, 15, 5, 3, 2, 1] and alive_b == {c}
    for a, x, row in zip(A_HALF, X_HALF, rows_b):
        b = phi(c, x, p)
        for d in range(1, p):
            fits = row[d - 1] > 0
            assert fits == ((d * a % p <= half) == (b == 1))
        assert runs_of(row, {1, 2}) == a              # the example keeps a arcs
    # the surviving set of the structured list is an interval at every step
    for row in rows_b:
        assert runs_of(row, {2}) == 1
    return dict(rows_a=rows_a, counts_a=counts_a, rows_b=rows_b, counts_b=counts_b,
                bits_a=[bit(c * x % p, 1) for x in X_RANDOM],
                bits_b=[bit(c * x % p, 1) for x in X_HALF])


# ---- scheme figure: a toy key and one ciphertext, drawn to scale ----
P_PKE = 1021
N_PKE = 10                     # bit length n = ceil(log2 p)
M_PKE = 8 * N_PKE              # m = 8n public examples
B_PKE = (P_PKE - 1) // M_PKE   # B = floor((p - 1)/m)
C_PKE = 308                    # private multiplier
R_HEX = '32a66419c68466a44bab884b4c8833c3382a8b55298351351c344a9a78173a123b264173a3182865'
Z_BITS = '11100101111010011010011010001000010010101111000100010101011101101111001100001111'
T_MSG = 1


def check_scheme():
    p, n, m, B, c = P_PKE, N_PKE, M_PKE, B_PKE, C_PKE
    assert is_prime(p) and p.bit_length() == n == math.ceil(math.log2(p))
    assert B == 12 and m * B <= p - 1
    r = [int(h, 16) for h in R_HEX]
    z = [int(ch) for ch in Z_BITS]
    assert len(r) == len(z) == m and all(1 <= v <= B for v in r) and any(v & 1 for v in r)
    cinv = pow(c, -1, p)
    x = [cinv * v % p for v in r]                   # x_j = c^{-1} r_j in F_p
    b = [phi(c, xj, p) for xj in x]                 # b_j = (-1)^[r_j]_1 = phi_{c,1}(x_j)
    assert b == [-1 if v & 1 else 1 for v in r]
    u = sum(zj * xj for zj, xj in zip(z, x)) % p    # the sender's sum
    kappa = 1
    for zj, bj in zip(z, b):
        kappa *= bj if zj else 1
    v = T_MSG * kappa
    R = c * u % p
    chosen = [rj for zj, rj in zip(z, r) if zj]
    assert R == sum(chosen) <= m * B <= p - 1       # no wrap-around
    assert phi(c, u, p) == kappa and v * phi(c, u, p) == T_MSG
    # decryption is exact for every subset, so also for many random ones
    import random
    rng = random.Random(1)
    for _ in range(4000):
        zz = [rng.randint(0, 1) for _ in range(m)]
        uu = sum(zj * xj for zj, xj in zip(zz, x)) % p
        kk = 1
        for zj, bj in zip(zz, b):
            kk *= bj if zj else 1
        for t in (-1, 1):
            assert (t * kk) * phi(c, uu, p) == t
    return dict(r=r, z=z, x=x, b=b, u=u, kappa=kappa, v=v, R=R, chosen=chosen)


# ---- the filter figure: the schematic of Figure 2 in the paper ----
B_DRAWN = 10        # cells drawn for I_B
H2_DRAWN = 2        # 2H cells of error margin on each side
E_DRAWN = 1         # the error e that moves r to tau = r + 2e
R_DRAWN = 3


def check_filter():
    tau = R_DRAWN + 2 * E_DRAWN
    assert 2 * abs(E_DRAWN) <= H2_DRAWN and tau % 2 == R_DRAWN % 2
    assert 1 - H2_DRAWN <= tau <= B_DRAWN + H2_DRAWN and 1 <= R_DRAWN <= B_DRAWN
    return tau


# ==========================================================================
# Drawing helpers
# ==========================================================================
def sans_w(text, size, role='sans'):
    return pm.advance(role, text, size)


def runs_w(runs, size):
    """Width of a list of (role, text) runs, or of a plain sans string."""
    if isinstance(runs, str):
        return pm.advance('sans', runs, size)
    return sum(pm.advance(r, t, size) for r, t in runs)


def pill(d, x, y, text, colour, size=12.5):
    """A filled tab label whose left edge is x and whose centre line is y."""
    w = sans_w(text, size, 'sans-m') + 16
    d.rect(x, y - 10.5, w, 21, fill=colour, rx=10.5)
    d.text(x + 8, y + 4.4, [('sans-m', text)], size, WHITE)
    return w


def pill_math(d, x, y, src, colour, size=13.5):
    w = pm.width(src, size) + 18
    d.rect(x, y - 11, w, 22, fill=colour, rx=11)
    pm.draw(d, x + 9, y + 4.6, src, size, WHITE)
    return w


def arrow_head(d, x, y, ang, colour, size=7.5, width=1.4):
    """Open arrow head with its tip at (x, y), pointing along ang (radians, screen coords)."""
    pts = [(x - size * math.cos(ang - 0.45), y - size * math.sin(ang - 0.45)), (x, y),
           (x - size * math.cos(ang + 0.45), y - size * math.sin(ang + 0.45))]
    d.polyline(pts, stroke=colour, width=width)


def sector_arc(cx, cy, rm, a0, a1):
    """SVG arc (clockwise on screen) from a0 to a1, angles in degrees clockwise from 12 o'clock."""
    def pt(a):
        t = math.radians(a)
        return cx + rm * math.sin(t), cy - rm * math.cos(t)
    x0, y0 = pt(a0)
    x1, y1 = pt(a1)
    large = 1 if (a1 - a0) > 180 else 0
    return f'M{cd.fmt(x0)} {cd.fmt(y0)}A{cd.fmt(rm)} {cd.fmt(rm)} 0 {large} 1 {cd.fmt(x1)} {cd.fmt(y1)}'


def math_arc(cx, cy, rm, t0, t1):
    """SVG arc for math-convention angles (degrees, counter-clockwise from +x), drawn from t0 to t1 < t0."""
    x0, y0 = cx + rm * math.cos(math.radians(t0)), cy - rm * math.sin(math.radians(t0))
    x1, y1 = cx + rm * math.cos(math.radians(t1)), cy - rm * math.sin(math.radians(t1))
    return f'M{cd.fmt(x0)} {cd.fmt(y0)}A{cd.fmt(rm)} {cd.fmt(rm)} 0 0 1 {cd.fmt(x1)} {cd.fmt(y1)}'


def polar(cx, cy, r, t):
    """Point at math angle t (degrees) and radius r around (cx, cy), screen coordinates."""
    return cx + r * math.cos(math.radians(t)), cy - r * math.sin(math.radians(t))


# ==========================================================================
# Figure 1: the opening figure, two wheels of candidate multipliers
# ==========================================================================
DARK, LIGHT, EMPTY = CAND, tint(CAND, 0.30), tint(cd.CORE, 0.42)
HUB, RING_W, RING_GAP = 56, 16, 2.6
GAP_DEG = 26.0


def wheel(d, cx, cy, rows, bits, c, labels=True):
    """One wheel of candidate multipliers; labels=False draws the text-free thumbnail version."""
    p = len(rows[0]) + 1
    step = (360.0 - GAP_DEG) / (p - 1)
    pad = 0.6

    def ang(k):                       # centre angle of candidate k = 1..p-1
        return GAP_DEG / 2 + (k - 0.5) * step

    n = len(rows)
    r_out = HUB + n * RING_W + (n - 1) * RING_GAP
    # rings: one stroked path per state and ring (each arc is an annular cell)
    for j, row in enumerate(rows):
        ri = HUB + j * (RING_W + RING_GAP)
        rm = ri + RING_W / 2
        for state, colour in ((0, EMPTY), (1, LIGHT), (2, DARK)):
            segs = [sector_arc(cx, cy, rm, ang(k) - step / 2 + pad / 2, ang(k) + step / 2 - pad / 2)
                    for k in range(1, p) if row[k - 1] == state]
            if segs:
                d.add(f'<path d="{"".join(segs)}" fill="none" stroke="{colour}" '
                      f'stroke-width="{RING_W}" stroke-linecap="butt"/>')
        # the observed bit, in the gap at the top
        if labels:
            d.text(cx, cy - rm + 4.2, [('mono-m', str(bits[j]))], 11.5, cd.FG, 'middle')
    if labels:
        d.text(cx, cy - r_out - 8, 'bit', 11, cd.MUTED, 'middle')
        # hub
        d.circle(cx, cy, HUB - 7, fill=cd.BG)
        pm.draw(d, cx, cy + 2, r'\mathbb{F}_{%d}^{\times}' % p, 21, cd.FG, 'middle')
        d.text(cx, cy + 22, f'{p - 1} multipliers', 10.5, cd.MUTED, 'middle')
    # the multiplier behind the labels: a white dot in every ring
    a = ang(c)
    for j in range(n):
        rm = HUB + j * (RING_W + RING_GAP) + RING_W / 2
        x, y = cx + rm * math.sin(math.radians(a)), cy - rm * math.cos(math.radians(a))
        d.circle(x, y, 2.7, fill=WHITE)
    if not labels:
        return r_out
    x1, y1 = cx + (r_out + 3) * math.sin(math.radians(a)), cy - (r_out + 3) * math.cos(math.radians(a))
    x2, y2 = cx + (r_out + 13) * math.sin(math.radians(a)), cy - (r_out + 13) * math.cos(math.radians(a))
    d.line(x1, y1, x2, y2, cd.FG, 1.1)
    pm.draw(d, x2 + 4, y2 + 5, r'c = %d' % c, 15, cd.FG)
    # a few candidate numbers outside the wheel
    for k in (1, (p - 1) // 2, p - 1):
        t = math.radians(ang(k))
        x, y = cx + (r_out + 12) * math.sin(t), cy - (r_out + 12) * math.cos(t)
        d.text(x, y + 4, [('mono', str(k))], 11, cd.MUTED, 'middle')
    return r_out


def fig_hero():
    data = check_hero()
    W, H = 900, 548
    d = cd.Doc(W, H, 'Two lists of six examples modulo 61 and the multipliers that fit them',
               'Two wheels of the 60 nonzero multipliers modulo 61. Each ring is one example and '
               'shows which multipliers agree with its observed last bit; only c = 16 agrees with '
               'all six examples in both lists.')
    cy = 270
    centres = (214, 652)
    r_out = wheel(d, centres[0], cy, data['rows_a'], data['bits_a'], C_HERO)
    wheel(d, centres[1], cy, data['rows_b'], data['bits_b'], C_HERO)

    # titles
    d.text(centres[0], 40, [('sans-sb', 'Six examples with random inputs')], 15.5, cd.FG, 'middle')
    d.text(centres[0], 61, 'every label keeps 30 of the 60 multipliers', 13, cd.MUTED, 'middle')
    w = sans_w('Six examples with inputs ', 15.5, 'sans-sb') + pm.width('x = 2a', 16.5)
    x0 = centres[1] - w / 2
    d.text(x0, 40, [('sans-sb', 'Six examples with inputs ')], 15.5, cd.FG)
    pm.draw(d, x0 + sans_w('Six examples with inputs ', 15.5, 'sans-sb'), 40, 'x = 2a', 16.5)
    pm.draw(d, centres[1], 61,
            r'\text{bit 1 of } c\cdot 2a \bmod 61 \text{ is 0 exactly when } c\cdot a \bmod 61 \le 30',
            13, cd.MUTED, 'middle')

    # inputs and survivors under each wheel
    y1 = cy + r_out + 37
    pm.draw(d, centres[0], y1, 'x = ' + ', '.join(map(str, X_RANDOM)), 14.5, cd.FG, 'middle')
    pm.draw(d, centres[1], y1, 'x = 2a,\\quad a = ' + ', '.join(map(str, A_HALF)), 14.5, cd.FG, 'middle')
    for cx, counts in ((centres[0], data['counts_a']), (centres[1], data['counts_b'])):
        chain = ' → '.join(str(v) for v in [P_HERO - 1] + counts)
        label = 'still possible: '
        wl = sans_w(label, 12.5)
        wc = pm.advance('mono', chain, 12.5)
        xs = cx - (wl + wc) / 2
        d.text(xs, y1 + 22, [('sans', label), ('mono', chain)], 12.5, cd.MUTED)

    # legend
    items = [(DARK, 'fits every example so far'), (LIGHT, 'fits this example only'),
             (EMPTY, 'ruled out by this example'),
             (None, [('sans', 'the multiplier '), ('serif-i', 'c'), ('sans', ' = %d' % C_HERO)])]
    size = 12.5
    widths = [22 + runs_w(t, size) for _, t in items]
    gap = 30
    x = (W - (sum(widths) + gap * (len(items) - 1))) / 2
    y = H - 22
    for (colour, text), wdt in zip(items, widths):
        if colour:
            d.rect(x, y - 10, 14, 14, fill=colour, rx=2.5)
        else:
            d.rect(x, y - 10, 14, 14, fill=DARK, rx=2.5)
            d.circle(x + 7, y - 3, 2.7, fill=WHITE)
        d.text(x + 22, y + 1.5, text, size, cd.MUTED)
        x += wdt + gap
    return d


def fig_thumb():
    """The right-hand wheel of the opening figure without text, for the home page."""
    data = check_hero()
    r_out = HUB + 6 * RING_W + 5 * RING_GAP
    W = H = int(2 * (r_out + 5))
    d = cd.Doc(W, H, 'Six observed bits leave one multiplier modulo 61',
               'A wheel of the 60 nonzero multipliers modulo 61 with six rings, one for each observed '
               'last bit. The multipliers that fit every bit so far shrink ring by ring to c = 16.',
               background=None)
    wheel(d, W / 2, H / 2, data['rows_b'], data['bits_b'], C_HERO, labels=False)
    return d


# ==========================================================================
# Figure 2: the scheme, and why decryption is exact (drawn to scale)
# ==========================================================================
def box(d, x, y, w, h, colour):
    d.rect(x, y, w, h, fill=tint(colour, 0.07), stroke=colour, width=1.3, rx=8)


def fig_scheme():
    s = check_scheme()
    W, H = 900, 760
    d = cd.Doc(W, H, 'Key generation, encryption and decryption, and why decryption is exact',
               'The receiver publishes m examples with small hidden residues; the sender adds a '
               'random subset of them. Below, a toy key with p = 1021 is drawn to scale: the '
               'chosen residues add up to R = 249, far below p, so the last bit of R is the '
               'product of the chosen labels.')
    FS = 15.5
    LH = 27

    # ---------------- (a) ----------------
    d.text(24, 34, [('sans-sb', '(a)  Key generation, encryption and decryption')], 15.5, cd.FG)

    kx, ky, kw = 24, 96, 404
    ex, ew = 580, 296
    d.text(kx + kw / 2, 72, [('sans-sb', 'Receiver'), ('sans', '  (keeps '), ('serif-i', 'c'), ('sans', ')')], 14, RECV, 'middle')
    d.text(ex + ew / 2, 72, [('sans-sb', 'Sender'), ('sans', '  (message '), ('serif-i', 't'), ('sans', ')')], 14, SEND, 'middle')

    # KeyGen box
    kh = 198
    box(d, kx, ky, kw, kh, RECV)
    pill_math(d, kx + 14, ky, r'\mathsf{KeyGen}(p)', RECV)
    tx = kx + 20
    y = ky + 38
    pm.draw(d, tx, y, r'c \sample \mathbb{F}_p^{\times}', FS)
    y += LH
    pm.draw(d, tx, y, r'r_1, \ldots, r_m \sample I_B = \{1, \ldots, B\}', FS)
    y += 19
    pm.draw(d, tx + 12, y, r'\text{resampled until some } r_j \text{ is odd}', 12.5, cd.MUTED)
    y += LH
    pm.draw(d, tx, y, r'x_j = c^{-1} r_j \text{ in } \mathbb{F}_p', FS)
    y += LH
    pm.draw(d, tx, y, r'b_j = (-1)^{[r_j]_1} = \phi_{c,1}(x_j)', FS)
    y += 15
    d.line(tx, y, kx + kw - 20, y, tint(RECV, 0.45), 0.9)
    y += 26
    pm.draw(d, tx, y, r'\mathsf{pk} = (p, S),\enspace S = ((x_j, b_j))_{j=1}^{m}', FS)

    # Enc box
    eh = 176
    box(d, ex, ky, ew, eh, SEND)
    pill_math(d, ex + 14, ky, r'\mathsf{Enc}_{\mathsf{pk}}(t)', SEND)
    tx = ex + 20
    y = ky + 38
    for src in (r't \in \{-1, +1\}', r'z \sample \{0, 1\}^m',
                r'u = (\sum_{j=1}^{m} z_j x_j) \bmod p', r'\kappa = \prod_{j=1}^{m} b_j^{z_j}',
                r'v = t\kappa'):
        pm.draw(d, tx, y, src, FS)
        y += LH + 3

    # pk message
    ay = ky + 96
    d.line(kx + kw, ay, ex - 2, ay, cd.FG, 1.4)
    arrow_head(d, ex - 1, ay, 0.0, cd.FG)
    pm.draw(d, (kx + kw + ex) / 2, ay - 10, r'\mathsf{pk} = (p, S)', 14, cd.FG, 'middle')

    # Dec box
    dy0 = ky + kh + 46
    dh = 64
    box(d, kx, dy0, kw, dh, RECV)
    pill_math(d, kx + 14, dy0, r'\mathsf{Dec}_c(u, v)', RECV)
    pm.draw(d, kx + 20, dy0 + 35, r'v\,\phi_{c,1}(u) = v\kappa = t', FS)
    pm.draw(d, kx + 20, dy0 + 55, r'\text{since } \phi_{c,1}(u) = \kappa \text{, see (b)}', 12.5, cd.MUTED)

    # secret c: dashed, receiver to receiver
    sx = kx + kw - 70
    d.line(sx, ky + kh + 2, sx, dy0 - 12, RECV, 1.3, dash='4 3')
    arrow_head(d, sx, dy0 - 11, math.pi / 2, RECV)
    d.text(sx + 9, ky + kh + 27, [('sans', 'secret '), ('serif-i', 'c')], 13, RECV)

    # (u, v) message
    mx = ex + ew / 2
    my = dy0 + dh / 2
    d.path(f'M{mx} {ky + eh} L{mx} {my} L{kx + kw + 2} {my}', stroke=cd.FG, width=1.4)
    arrow_head(d, kx + kw + 1, my, math.pi, cd.FG)
    pm.draw(d, (kx + kw + mx) / 2, my - 10, '(u, v)', 14, cd.FG, 'middle')

    # ---------------- (b) ----------------
    top = dy0 + dh + 38
    d.line(24, top - 14, W - 24, top - 14, cd.RULE, 1)
    head = '(b)  Why decryption is exact: the hidden residues add without wrapping around'
    d.text(24, top + 14, [('sans-sb', head)], 15.5, cd.FG)
    pm.draw(d, 24 + sans_w(head, 15.5, 'sans-sb') + 5, top + 14, 'p', 16.5)
    p, m, B = P_PKE, M_PKE, B_PKE
    pm.draw(d, 24, top + 38,
            r'\text{drawn to scale for a toy key: } p = 1021,\; n = 10,\; m = 8n = 80,\; '
            r'B = \lfloor (p-1)/m \rfloor = 12,\; t = +1', 13.5, cd.MUTED)

    x0, x1 = 48, 812
    sc = (x1 - x0) / p

    def X(v):
        return x0 + v * sc

    chosen = s['chosen']
    R = s['R']
    # magnified view of the first six summands
    k = 6
    first = chosen[:k]
    mag = 7.0
    ix0, iy = x0, top + 88
    ih = 18
    acc = 0
    for v in first:
        col = tint(RECV, 0.85) if v & 1 else tint(RECV, 0.30)
        xa = ix0 + acc * sc * mag
        d.rect(xa, iy, v * sc * mag - 1.2, ih, fill=col, rx=1.5)
        d.text(xa + (v * sc * mag - 1.2) / 2, iy - 6, [('mono', str(v))], 11.5, cd.FG, 'middle')
        acc += v
    iw = acc * sc * mag
    lab_x = ix0 + iw + 16
    pm.draw(d, lab_x, iy + 5,
            r'\text{the first six of the %d chosen residues } r_j\text{, enlarged 7×;}' % len(chosen),
            13, cd.MUTED)
    pm.draw(d, lab_x, iy + 24,
            r'\text{below, all %d to scale: they add up to } R = \sum_j z_j r_j' % len(chosen),
            13, cd.MUTED)

    axis_y = top + 166
    bar_h = 18
    bar_y = axis_y - 8 - bar_h
    # funnel from the enlarged strip to its place in the bar
    d.path(f'M{cd.fmt(ix0)} {cd.fmt(iy + ih + 3)} L{cd.fmt(X(0))} {cd.fmt(bar_y - 3)} '
           f'M{cd.fmt(ix0 + iw - 1.2)} {cd.fmt(iy + ih + 3)} L{cd.fmt(X(sum(first)))} {cd.fmt(bar_y - 3)}',
           stroke=cd.MUTED, width=0.8, dash='2 2')
    # chosen residues, to scale (odd: label -1, dark; even: label +1, light)
    acc = 0
    for v in chosen:
        col = tint(RECV, 0.85) if v & 1 else tint(RECV, 0.30)
        d.rect(X(acc), bar_y, v * sc, bar_h, fill=col)
        acc += v
    for kk in range(1, len(chosen)):
        xx = X(sum(chosen[:kk]))
        d.line(xx, bar_y, xx, bar_y + bar_h, cd.BG, 0.45, cap='butt')
    # room for the other summands
    d.rect(X(R), bar_y, X(m * B) - X(R), bar_h, fill='none', stroke=tint(RECV, 0.75), width=1, dash='2 2.5')
    d.text((X(R) + X(m * B)) / 2, bar_y + 13, [('sans', 'room for all '), ('serif-i', 'm'), ('sans', ' = 80 summands, each at most '), ('serif-i', 'B')], 12.5, tint(RECV, 0.95), 'middle')

    # axis
    d.line(x0, axis_y, X(p) + 22, axis_y, cd.FG, 1.2)
    arrow_head(d, X(p) + 23, axis_y, 0.0, cd.FG, 6)
    for v in (0, B, m * B, p):
        d.line(X(v), axis_y - 4, X(v), axis_y + 4, cd.FG, 1.1)
    ty = axis_y + 21
    d.text(X(0) - 2, ty, [('serif', '0')], 14, cd.FG, 'end')
    pm.draw(d, X(B) + 3, ty, 'B', 14.5)
    pm.draw(d, X(m * B), ty, 'mB', 14.5, cd.FG, 'middle')
    pm.draw(d, X(p), ty, 'p', 14.5, cd.FG, 'middle')
    # R = cu mod p
    d.circle(X(R), axis_y, 3.6, fill=RECV)
    d.line(X(R), axis_y, X(R), bar_y + bar_h, RECV, 1.1)
    pm.draw(d, X(R), ty, r'R = cu \bmod p = %d' % R, 14.5, RECV, 'middle')
    # the bound below the axis
    by = axis_y + 36
    d.path(f'M{cd.fmt(X(0))} {by} L{cd.fmt(X(0))} {by + 6} L{cd.fmt(X(m * B))} {by + 6} L{cd.fmt(X(m * B))} {by}',
           stroke=cd.MUTED, width=1)
    pm.draw(d, (X(0) + X(m * B)) / 2, by + 27,
            r'0 \le R \le mB = %d \le p - 1 = %d' % (m * B, p - 1), 14.5, cd.FG, 'middle')

    # the conclusion
    ny = by + 64
    pm.draw(d, W / 2, ny,
            r'\text{so } cu \bmod p = R \text{ exactly, and } \phi_{c,1}(u) = (-1)^{[R]_1} = '
            r'\prod_j (-1)^{z_j [r_j]_1} = \prod_j b_j^{z_j} = \kappa', 15, cd.FG, 'middle')
    odd = sum(v & 1 for v in chosen)
    pm.draw(d, W / 2, ny + 25,
            r'\text{here } R = %d \text{ is odd (%d of the %d chosen residues are odd), so } \kappa = -1,\; v = -1 '
            r'\text{ and } \mathsf{Dec} \text{ returns } (-1)(-1) = +1 = t'
            % (R, odd, len(chosen)), 13, cd.MUTED, 'middle')
    assert ny + 25 + 14 <= H
    return d


# ==========================================================================
# Figure 3: a public example versus a retained LWE sample
# ==========================================================================
def fig_filter():
    tau = check_filter()
    W, H = 900, 500
    d = cd.Doc(W, H, 'A public example of the scheme next to a retained scalar LWE sample',
               'Two rings of residues modulo p. Left: draw x, keep it if r = cx mod p falls in '
               '{1, ..., B}, output the parity of r. Right: draw a, compute y = sa + e, keep it '
               'if 2y falls in the window widened by 2H on each side, output the parity. '
               'The two outputs are within total variation 1/(2m) per example.')
    RO, RI = 88, 66
    RC = (RO + RI) / 2
    step = 11.5
    start = 147.5

    def cell_angles(i):
        t0 = start - step * (i - 1)
        return t0, t0 - step

    def ring(cx, cy, cells):
        d.circle(cx, cy, RC, fill='none', stroke=tint(cd.CORE, 0.55), width=RO - RI)
        d.circle(cx, cy, RO, fill='none', stroke=tint(cd.CORE, 0.9), width=0.8)
        d.circle(cx, cy, RI, fill='none', stroke=tint(cd.CORE, 0.9), width=0.8)
        for i, colour in cells:
            t0, t1 = cell_angles(i)
            d.add(f'<path d="{math_arc(cx, cy, RC, t0 - 0.6, t1 + 0.6)}" fill="none" stroke="{colour}" '
                  f'stroke-width="{RO - RI}" stroke-linecap="butt"/>')
        d.text(cx, cy + 0.82 * RC + 4, 'discard', 12, cd.MUTED, 'middle')
        pm.draw(d, cx, cy + 6, r'\mathbb{Z}/p\mathbb{Z}', 17, cd.MUTED, 'middle')

    def mid(i):
        t0, t1 = cell_angles(i)
        return (t0 + t1) / 2

    base_cells = [(i, tint(RECV, 0.85) if i % 2 else tint(RECV, 0.22)) for i in range(1, B_DRAWN + 1)]

    # frames
    fy, fh = 34, 418
    lx, lw = 16, 356
    rx, rw = 528, 356
    d.rect(lx, fy, lw, fh, fill=tint(RECV, 0.04), stroke=RECV, width=1.3, rx=8)
    d.rect(rx, fy, rw, fh, fill=tint(PUB, 0.04), stroke=PUB, width=1.3, rx=8)
    pill(d, lx + 14, fy, "Our protocol’s example", RECV)
    pill(d, rx + 14, fy, 'Retained LWE sample', PUB)

    cy = 246
    # ---- left
    lc = lx + lw / 2
    ring(lc, cy, base_cells)
    pm.draw(d, lc - 52, 76, r'x \sample \mathbb{F}_p', 16)
    rxp, ryp = polar(lc, cy, RC, mid(R_DRAWN))
    d.line(rxp, 88, rxp, cy - RO - 6, cd.FG, 1.3)
    arrow_head(d, rxp, cy - RO - 5, math.pi / 2, cd.FG)
    pm.draw(d, rxp + 8, 126, r'r = cx \bmod p', 15)
    d.circle(rxp, ryp, 4.2, fill=WHITE, stroke=cd.FG, width=0.9)
    for i, label, anchor in ((1, '1', 'end'), (B_DRAWN, 'B', 'start')):
        t = cell_angles(i)[0] if i == 1 else cell_angles(i)[1]
        x, y = polar(lc, cy, RO + 9, t)
        pm.draw(d, x, y + 4, label, 14, cd.FG, anchor)
    pm.draw(d, lc, 368, r'\text{keep } (x, r) \text{ if}', 15, cd.FG, 'middle')
    pm.draw(d, lc, 390, r'r \in I_B = \{1, \ldots, B\}', 15, cd.FG, 'middle')
    d.line(lx + 28, 404, lx + lw - 28, 404, tint(RECV, 0.45), 0.9)
    pm.draw(d, lc, 431, r'\text{output } (x, (-1)^{r}) \sim \nu_c', 15.5, cd.FG, 'middle')

    # ---- right
    rc = rx + rw / 2
    cells = list(base_cells)
    for i in range(1 - H2_DRAWN, 1):
        cells.append((i, tint(SEND, 0.75) if i % 2 else tint(SEND, 0.25)))
    for i in range(B_DRAWN + 1, B_DRAWN + H2_DRAWN + 1):
        cells.append((i, tint(SEND, 0.75) if i % 2 else tint(SEND, 0.25)))
    ring(rc, cy, cells)
    pm.draw(d, rc - 150, 76, r'a \sample \mathbb{F}_p,\quad y = (sa + e) \bmod p', 16)
    txp, typ = polar(rc, cy, RC, mid(tau))
    d.line(txp, 88, txp, cy - RO - 6, cd.FG, 1.3)
    arrow_head(d, txp, cy - RO - 5, math.pi / 2, cd.FG)
    pm.draw(d, txp + 8, 108, r'2y \equiv ca + 2e', 15)
    pm.draw(d, txp + 8 + pm.width('2y', 15), 129, r'\equiv r + 2e', 15)
    # r, which the filter does not see, and its shift by 2e
    rxr, ryr = polar(rc, cy, RC, mid(R_DRAWN))
    d.circle(rxr, ryr, 4.2, fill='none', stroke=WHITE, width=1.6)
    lx2, ly2 = polar(rc, cy, RO + 11, mid(R_DRAWN))
    pm.draw(d, lx2, ly2 + 4, 'r', 14, cd.FG, 'middle')
    a0, a1 = mid(R_DRAWN) + 1.5, mid(tau) + 2.5
    d.path(math_arc(rc, cy, RI - 9, a0, a1), stroke=SEND, width=1.5)
    ex_, ey_ = polar(rc, cy, RI - 9, a1)
    arrow_head(d, ex_, ey_, math.atan2(math.cos(math.radians(a1)), math.sin(math.radians(a1))), SEND, 6, 1.5)
    gx, gy = polar(rc, cy, RI - 26, (a0 + a1) / 2)
    pm.draw(d, gx, gy + 5, '+2e', 13.5, SEND, 'middle')
    d.circle(txp, typ, 4.2, fill=WHITE, stroke=cd.FG, width=0.9)
    tlx, tly = polar(rc, cy, RO + 10, mid(tau) - 7.5)
    pm.draw(d, tlx, tly + 4, r'\tau', 15, cd.FG, 'middle')
    x, y = polar(rc, cy, RO + 6, cell_angles(1 - H2_DRAWN)[0])
    pm.draw(d, x, y + 4, '1 - 2H', 13.5, cd.FG, 'end')
    x, y = polar(rc, cy, RO + 6, cell_angles(B_DRAWN + H2_DRAWN)[1])
    pm.draw(d, x, y + 4, 'B + 2H', 13.5, cd.FG, 'start')
    pm.draw(d, rc, 368, r'\text{keep } (a, \tau) \text{ if } 2y \equiv \tau \pmod{p} \text{ with}', 15, cd.FG, 'middle')
    pm.draw(d, rc, 390, r'\tau \in J_H = \{1 - 2H, \ldots, B + 2H\}', 15, cd.FG, 'middle')
    d.line(rx + 28, 404, rx + rw - 28, 404, tint(PUB, 0.45), 0.9)
    pm.draw(d, rc, 431, r'\text{output } (a, (-1)^{\tau}) \sim \omega_s', 15.5, cd.FG, 'middle')

    # ---- comparison
    mxc = (lx + lw + rx) / 2
    pm.draw(d, mxc, 262, r'\approx', 64, cd.FG, 'middle')
    pm.draw(d, mxc, 310, r'd_{\mathrm{TV}} \le \frac{1}{2m}', 15, cd.FG, 'middle')
    d.text(mxc, 332, 'per example', 12.5, cd.MUTED, 'middle')

    # ---- key
    y = H - 20
    items = [([tint(RECV, 0.85)], 'odd residue, label −1'), ([tint(RECV, 0.22)], 'even residue, label +1'),
             ([tint(SEND, 0.75), tint(SEND, 0.25)],
              [('sans', 'error margin, '), ('serif', '2'), ('serif-i', 'H'), ('sans', ' on each side')])]
    size = 12.5
    widths = [len(c) * 16 + 6 + runs_w(t, size) for c, t in items]
    gap = 34
    x = (W - (sum(widths) + gap * (len(items) - 1))) / 2
    for (cols, text), wdt in zip(items, widths):
        for k, col in enumerate(cols):
            d.rect(x + 16 * k, y - 10, 14, 14, fill=col, rx=2.5)
        d.text(x + 16 * len(cols) + 6, y + 1.5, text, size, cd.MUTED)
        x += wdt + gap
    return d


FIGURES = {
    'learning-from-modular-bits': fig_hero,
    'learning-from-modular-bits-scheme': fig_scheme,
    'learning-from-modular-bits-filter': fig_filter,
    'learning-from-modular-bits-thumb': fig_thumb,
}


def main(names=None):
    OUT.mkdir(parents=True, exist_ok=True)
    for name, make in FIGURES.items():
        if names and name not in names:
            continue
        doc = make()
        svg = doc.svg()
        (OUT / f'{name}.svg').write_text(svg, encoding='utf-8')
        print(f'{name}.svg  {doc.w}x{doc.h}  {len(svg.encode()) // 1024} KB')


if __name__ == '__main__':
    main(sys.argv[1:])
