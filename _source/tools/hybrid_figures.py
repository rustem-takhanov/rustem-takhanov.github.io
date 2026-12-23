"""Figure plates for the papers on hybrid restrictions and on the induced problem.

Development tool, not part of the site build (see tools/constraints_figures.py for how to run it):

    KISSING_FONT_DIR=/path/to/fonts python3 tools/hybrid_figures.py [slug ...]

Everything drawn is computed here by exhaustive search on small examples and checked by the
assertions next to each computation; the SVG files go to illustrations/constraints_svg/.

Papers: hybrid-csp-structural-restrictions (arXiv:1504.07067), hybrid-vcsps (arXiv:1506.06540),
induced-fixed-template-csps (arXiv:1708.08292).
"""
from __future__ import annotations

import itertools
import math

import platekit as pk
from platekit import (BG, FG, GOLD, MAGENTA, MUTED, ORANGE, PANEL, RULE, TEAL, VIOLET, WHITE, cd, pm)

FOLDER = 'constraints_svg'
PALETTE = (TEAL, GOLD, ORANGE, VIOLET, MAGENTA)


# ==========================================================================
# Graphs, colourings
# ==========================================================================
def colouring(n, edges, k):
    """A proper k-colouring of the graph on 0..n-1 found by backtracking, or None."""
    adj = [set() for _ in range(n)]
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)
    order = sorted(range(n), key=lambda v: -len(adj[v]))
    col = [None] * n

    def go(i, used):
        if i == n:
            return True
        v = order[i]
        for c in range(min(used + 1, k)):
            if all(col[u] != c for u in adj[v]):
                col[v] = c
                if go(i + 1, max(used, c + 1)):
                    return True
        col[v] = None
        return False

    return col if go(0, 0) else None


def chromatic_number(n, edges):
    k = 1
    while True:
        c = colouring(n, edges, k)
        if c is not None:
            return k, c
        k += 1


def triangle_free(n, edges):
    E = {frozenset(e) for e in edges}
    return not any(frozenset((a, b)) in E and frozenset((b, c)) in E and frozenset((a, c)) in E
                   for a, b, c in itertools.combinations(range(n), 3))


def mycielskian(n, edges):
    """Vertices 0..n-1 (originals), n..2n-1 (shadows), 2n (apex)."""
    out = list(edges)
    for u, v in edges:
        out += [(u + n, v), (u, v + n)]
    out += [(u + n, 2 * n) for u in range(n)]
    return 2 * n + 1, out


def polar(r, deg):
    return (r * math.cos(math.radians(deg)), -r * math.sin(math.radians(deg)))


def mycielski_family():
    c5 = (5, [(i, (i + 1) % 5) for i in range(5)])
    g = mycielskian(*c5)
    m5 = mycielskian(*g)
    ang = [90 + 72 * i for i in range(5)]
    pos_c5 = [polar(1.0, a) for a in ang]
    pos_g = pos_c5 + [polar(0.5, a) for a in ang] + [(0.0, 0.0)]
    pos_m5 = ([polar(1.0, a) for a in ang] + [polar(0.66, a) for a in ang] + [polar(0.2, 90)]
              + [polar(0.84, a + 36) for a in ang] + [polar(0.42, a + 36) for a in ang] + [polar(0.2, 270)]
              + [(0.0, 0.0)])
    fam = []
    for (n, edges), pos, want in ((c5, pos_c5, 3), (g, pos_g, 4), (m5, pos_m5, 5)):
        chi, col = chromatic_number(n, edges)
        assert chi == want and triangle_free(n, edges)
        assert all(col[u] != col[v] for u, v in edges)
        fam.append(dict(n=n, edges=edges, pos=pos, chi=chi, col=col))
    return fam


def draw_graph(d, cx, cy, scale, pos, edges, fills, r=6, ewidth=1.0, ecol=MUTED, eop=None, stroke=FG, labels=None):
    P = [(cx + scale * x, cy + scale * y) for x, y in pos]
    for u, v in edges:
        d.line(P[u][0], P[u][1], P[v][0], P[v][1], ecol, ewidth, opacity=eop)
    for i, (x, y) in enumerate(P):
        d.circle(x, y, r, fill=fills[i], stroke=stroke, width=1.0)
        if labels:
            pk.mono(d, x, y + 3.6, labels[i], 9.5, FG, 'middle')
    return P


# ==========================================================================
# hybrid-csp-structural-restrictions
# ==========================================================================
def wheel6():
    n = 7
    edges = [(i, (i + 1) % 6) for i in range(6)] + [(i, 6) for i in range(6)]
    pos = [polar(1.0, 90 + 60 * i) for i in range(6)] + [(0.0, 0.0)]
    chi, col = chromatic_number(n, edges)
    assert chi == 3
    return dict(n=n, edges=edges, pos=pos, col=col)


def fig_hybrid_hero():
    fam = mycielski_family()
    w6 = wheel6()
    d = pk.new(900, 500, 'A restriction on inputs that helps and one that never does',
               'Left: a graph with a three-colouring, drawn as a map to the triangle; on inputs that all have such '
               'a map, three-colouring is trivial. Right: three triangle-free Mycielski graphs with chromatic '
               'numbers three, four and five; restricting inputs to triangle-free graphs never changes the '
               'complexity of a constraint language.')
    # ---- left: bounded chromatic number
    pk.panel(d, 18, 16, 396, 468)
    pk.eyebrow(d, 36, 40, 'A restriction that helps')
    pk.head(d, 36, 64, 'Inputs of bounded chromatic number', 14)
    cx, cy, sc = 128, 190, 74
    fills = [pk.tint(PALETTE[c], 0.75, WHITE) for c in w6['col']]
    draw_graph(d, cx, cy, sc, w6['pos'], w6['edges'], fills, r=9, ewidth=1.3, ecol=FG)
    pk.label(d, cx, cy + sc + 34, 'an input graph', 11.5, MUTED, 'middle')
    kx, ky, ks = 326, 190, 40
    kpos = [polar(1.0, 90 + 120 * i) for i in range(3)]
    kfill = [pk.tint(PALETTE[c], 0.75, WHITE) for c in range(3)]
    draw_graph(d, kx, ky + 8, ks, kpos, [(0, 1), (1, 2), (0, 2)], kfill, r=11, ewidth=1.4, ecol=FG)
    pm.draw(d, kx, cy + sc + 34, r'K_3', 13, MUTED, 'middle')
    pk.arrow(d, [(cx + sc + 22, cy), (kx - ks - 22, cy)], FG, 1.4, 7)
    pk.label(d, (cx + sc + kx - ks) / 2, cy - 9, 'colouring', 11, MUTED, 'middle')
    y = 330
    for k, t in enumerate(('Three-colouring is NP-hard on arbitrary graphs.',
                           'On a family whose members all map to the triangle',
                           'the answer is always yes: the restriction turned',
                           'a hard language into an easy one.')):
        pk.label(d, 36, y + 17 * k, t, 12, FG)
    d.line(36, 412, 396, 412, RULE, 1)
    pm.draw(d, 36, 440, r'\chi(\mathcal{H}) < \infty', 14.5, FG)
    pk.arrow(d, [(128, 435), (156, 435)], TEAL, 1.6, 7)
    pk.head(d, 166, 440, 'effective', 13.5, TEAL)
    pk.label(d, 36, 462, 'some NP-hard language becomes tractable on the family', 11.5, MUTED)
    # ---- right: unbounded chromatic number, up-closed
    pk.panel(d, 428, 16, 454, 468)
    pk.eyebrow(d, 446, 40, 'A restriction that never helps')
    pk.head(d, 446, 64, 'Triangle-free inputs', 14)
    xs = [506, 646, 800]
    scs = [40, 52, 66]
    for g, x, sc in zip(fam, xs, scs):
        fills = [pk.tint(PALETTE[c], 0.75, WHITE) for c in g['col']]
        big = g['n'] > 11
        draw_graph(d, x, 190, sc, g['pos'], g['edges'], fills, r=4.2 if big else 6, ewidth=0.7 if big else 1.1,
                   ecol=FG if not big else MUTED, eop=None if not big else 0.8)
        pm.draw(d, x, 284, r'\chi = %d' % g['chi'], 13.5, FG, 'middle')
        pk.label(d, x, 302, f'{g["n"]} vertices, {len(g["edges"])} edges', 11, MUTED, 'middle')
    y = 330
    for k, t in enumerate(('Mycielski graphs: no triangles, yet ever more colours.',
                           'The family is closed under inverse homomorphisms',
                           'and its chromatic number is unbounded: every',
                           'language is exactly as hard on it as in general.')):
        pk.label(d, 446, y + 17 * k, t, 12, FG)
    d.line(446, 412, 864, 412, RULE, 1)
    pm.draw(d, 446, 440, r'\chi(\mathcal{H}) = \infty', 14.5, FG)
    pk.label(d, 541, 440, 'and up-closed', 12.5, FG)
    pk.arrow(d, [(634, 435), (662, 435)], MAGENTA, 1.6, 7)
    pk.head(d, 672, 440, 'ineffective', 13.5, MAGENTA)
    pk.label(d, 446, 462, 'tractable languages stay tractable, NP-hard ones stay NP-hard', 11.5, MUTED)
    return d, fam


FANO = [(0, 3, 1), (0, 4, 2), (1, 5, 2), (0, 6, 5), (1, 6, 4), (2, 6, 3), (3, 4, 5)]


def fano_colouring():
    def proper(col):
        return not any(col[a] == col[b] == col[c] for a, b, c in FANO)
    two = [c for c in itertools.product(range(2), repeat=7) if proper(c)]
    assert not two, 'no proper two-colouring of the Fano plane'
    three = [c for c in itertools.product(range(3), repeat=7) if proper(c)]
    assert three
    # the most balanced one, first in lexicographic order
    best = min(three, key=lambda c: (max(c.count(k) for k in range(3)) - min(c.count(k) for k in range(3)), c))
    return dict(col=best, n_three=len(three))


def fig_hybrid_fano():
    fc = fano_colouring()
    d = pk.new(460, 372, 'The chromatic number of a relational structure',
               'The Fano plane as a structure with one ternary relation: seven points and seven lines. A colouring is '
               'proper when no line is in a single colour; two colours never suffice, three do.')
    pk.panel(d, 14, 14, 432, 344)
    pk.label(d, 30, 40, 'Seven points, one ternary relation: the seven lines.', 11.5, FG)
    pk.label(d, 30, 56, 'A colouring is proper if no line is in a single colour.', 11.5, FG)
    cx, cy, R = 150, 214, 112
    corners = [polar(R, 90), polar(R, 210), polar(R, 330)]
    mid = lambda p, q: ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    pts = corners + [mid(corners[0], corners[1]), mid(corners[0], corners[2]), mid(corners[1], corners[2]), (0.0, 0.0)]
    P = [(cx + x, cy + 22 + y) for x, y in pts]
    for a, b, c in FANO[:6]:
        d.line(P[a][0], P[a][1], P[c][0], P[c][1], MUTED, 1.3)
    d.circle(P[6][0], P[6][1], R / 2, fill='none', stroke=MUTED, width=1.3)
    for i, (x, y) in enumerate(P):
        d.circle(x, y, 10, fill=pk.tint(PALETTE[fc['col'][i]], 0.8, WHITE), stroke=FG, width=1.1)
    tx = 296
    pk.head(d, tx, 110, 'two colours', 12.5)
    pm.draw(d, tx, 132, r'2^7 = 128', 13, FG)
    pk.label(d, tx, 150, 'colourings, each leaves', 11, MUTED)
    pk.label(d, tx, 165, 'a line in one colour', 11, MUTED)
    pk.cross_mark(d, tx + 124, 127, 4.5, MAGENTA, 1.8)
    pk.head(d, tx, 208, 'three colours', 12.5)
    w = pm.draw(d, tx, 230, r'%d' % fc['n_three'], 13, FG)
    pk.label(d, tx + w + 5, 230, 'of', 11, MUTED)
    pm.draw(d, tx + w + 21, 230, r'3^7 = 2187', 12, MUTED)
    pk.label(d, tx, 248, 'colourings are proper;', 11, MUTED)
    pk.label(d, tx, 263, 'one is drawn', 11, MUTED)
    pk.tick_mark(d, tx + 124, 225, 5, TEAL, 1.8)
    pm.draw(d, tx, 312, r'\chi = 3', 15, FG)
    return d, fc


def make_hybrid_csp():
    d, fam = fig_hybrid_hero()
    pk.save(d, FOLDER, 'hybrid-csp-structural-restrictions')
    f, fc = fig_hybrid_fano()
    pk.save(f, FOLDER, 'hybrid-csp-structural-restrictions-fano')
    print('  Mycielski:', [(g['n'], len(g['edges']), g['chi']) for g in fam], '| Fano proper 3-colourings:', fc['n_three'])


# ==========================================================================
# hybrid-vcsps: maximum weight independent set
# ==========================================================================
GRID_EDGES = [(0, 1), (1, 2), (3, 4), (4, 5), (0, 3), (1, 4), (2, 5)]
GRID_WEIGHTS = [9, 4, 2, 2, 5, 8]
C5_EDGES = [(i, (i + 1) % 5) for i in range(5)]
NAND = {(0, 0), (0, 1), (1, 0)}


def lattice_ops(order):
    """order = 0: 0 below 1; order = 1: 1 below 0. Returns (meet, join) on {0, 1}."""
    lo, hi = (0, 1) if order == 0 else (1, 0)
    meet = lambda x, y: lo if lo in (x, y) else hi
    join = lambda x, y: hi if hi in (x, y) else lo
    return meet, join


def edge_closed(ou, ov):
    """Is NAND between the copies of u and v preserved by (meet_u, meet_v) and (join_u, join_v)?"""
    (mu, ju), (mv, jv) = lattice_ops(ou), lattice_ops(ov)
    return all((mu(a, c), mv(b, e)) in NAND and (ju(a, c), jv(b, e)) in NAND for (a, b) in NAND for (c, e) in NAND)


def order_assignments(n, edges):
    """Number of bad edges of the best assignment of orders, and the assignments attaining it."""
    best, arg = None, []
    for o in itertools.product((0, 1), repeat=n):
        bad = [e for e in edges if not edge_closed(o[e[0]], o[e[1]])]
        if best is None or len(bad) < best:
            best, arg = len(bad), [(o, bad)]
        elif len(bad) == best:
            arg.append((o, bad))
    return best, arg


def mwis(n, edges, w):
    sets = [S for S in itertools.product((0, 1), repeat=n) if all(not (S[u] and S[v]) for u, v in edges)]
    val = lambda S: sum(wi for wi, s in zip(w, S) if s)
    top = max(map(val, sets))
    arg = [S for S in sets if val(S) == top]
    return top, arg, len(sets)


def min_cut_bipartite(n, edges, w, side):
    """Minimum s-t cut of the network s -> A (weights), A -> B (infinite), B -> t (weights)."""
    best = None
    for S in itertools.product((0, 1), repeat=n):          # S[v] = 1: v on the source side
        if any((S[u] and not S[v] and side[u] == 0) or (S[v] and not S[u] and side[v] == 0) for u, v in edges):
            continue
        cut = sum(w[v] for v in range(n) if (side[v] == 0 and not S[v]) or (side[v] == 1 and S[v]))
        best = cut if best is None else min(best, cut)
    return best


def vcsp_example():
    assert edge_closed(0, 1) and edge_closed(1, 0) and not edge_closed(0, 0) and not edge_closed(1, 1)
    gb, garg = order_assignments(6, GRID_EDGES)
    cb, carg = order_assignments(5, C5_EDGES)
    assert gb == 0 and len(garg) == 2 and cb == 1
    top, arg, nsets = mwis(6, GRID_EDGES, GRID_WEIGHTS)
    assert len(arg) == 1
    side = garg[0][0]
    cut = min_cut_bipartite(6, GRID_EDGES, GRID_WEIGHTS, side)
    assert top == sum(GRID_WEIGHTS) - cut
    assert len({v for v in range(6) if arg[0][v] and side[v] == 0}) and len({v for v in range(6) if arg[0][v] and side[v] == 1})
    return dict(grid_orders=garg[0][0], c5=carg[0], n_c5=len(carg), top=top, best=arg[0], nsets=nsets, cut=cut,
                total=sum(GRID_WEIGHTS))


ORDER_FILL = (pk.tint(TEAL, 0.3, WHITE), pk.tint(GOLD, 0.38, WHITE))
ORDER_TEXT = ('0<1', '1<0')


def order_chip(d, x, y, o, w=38, h=20, stroke=FG, width=1.1):
    d.rect(x - w / 2, y - h / 2, w, h, fill=ORDER_FILL[o], stroke=stroke, width=width, rx=h / 2)
    pk.mono(d, x, y + 3.7, ORDER_TEXT[o], 10.5, FG, 'middle')


def fig_vcsp_hero():
    ex = vcsp_example()
    d = pk.new(900, 480, 'Maximum weight independent set: the inputs on which it becomes tractable',
               'Left: a bipartite input graph; every vertex gets one of the two orders of the values 0 and 1, '
               'opposite along every edge. Middle: the structure of certificates, two orders joined by an edge. '
               'Right: a five-cycle, where every assignment of orders leaves an edge with equal orders.')
    pk.panel(d, 18, 16, 864, 448)
    pk.label(d, 36, 44, 'Maximum weight independent set: the values 0 and 1 on every vertex, never 1 at both ends of an edge.',
             12.5, FG)
    pk.label(d, 36, 62, 'Give every vertex an order of its two values. An edge keeps its lattice structure only when the orders at its ends are opposite.',
             11.5, MUTED)
    # left: grid
    pk.eyebrow(d, 36, 100, 'A bipartite input')
    gx, gy, gs = 78, 172, 104
    pos = [(gx + gs * (i % 3), gy + gs * (i // 3)) for i in range(6)]
    for u, v in GRID_EDGES:
        d.line(pos[u][0], pos[u][1], pos[v][0], pos[v][1], FG, 1.4)
        mx, my = (pos[u][0] + pos[v][0]) / 2, (pos[u][1] + pos[v][1]) / 2
        d.circle(mx, my, 7.5, fill=BG, stroke='none')
        pk.tick_mark(d, mx, my, 4, TEAL, 1.6)
    for i, (x, y) in enumerate(pos):
        order_chip(d, x, y, ex['grid_orders'][i])
        pm.draw(d, x - 24, y - 15, r'v_{%d}' % (i + 1), 11.5, MUTED, 'end')
    pk.label(d, 36, 330, 'A consistent choice exists: the', 11.5, FG)
    pk.label(d, 36, 346, 'lifted language is a lattice language,', 11.5, FG)
    pk.label(d, 36, 362, 'so the problem is a minimum cut.', 11.5, FG)
    pk.head(d, 36, 392, 'tractable', 13.5, TEAL)
    # middle: Gamma'
    mx0 = 450
    d.line(336, 90, 336, 440, RULE, 1)
    d.line(566, 90, 566, 440, RULE, 1)
    pk.eyebrow(d, 356, 100, 'The certificates')
    order_chip(d, mx0, 160, 0, 46, 24)
    order_chip(d, mx0, 250, 1, 46, 24)
    d.line(mx0, 172, mx0, 238, FG, 1.4)
    pm.draw(d, mx0 + 40, 210, r"\Gamma'", 15, FG)
    for k, t in enumerate(('one structure built from the', 'language: here the two orders,', 'joined by an edge')):
        pk.label(d, 356, 300 + 16 * k, t, 11.5, FG)
    for k, t in enumerate(('an input is tractable exactly', 'when it maps into it')):
        pk.label(d, 356, 366 + 16 * k, t, 11.5, MUTED)
    pk.arrow(d, [(306, 205), (392, 205)], MUTED, 1.2, 6, dash='4 3')
    pk.arrow(d, [(594, 205), (508, 205)], MUTED, 1.2, 6, dash='4 3')
    pk.cross_mark(d, 551, 205, 5, MAGENTA, 1.8)
    # right: five-cycle
    pk.eyebrow(d, 586, 100, 'An odd cycle')
    cx, cy, R = 724, 218, 86
    cpos = [(cx + x, cy + y) for x, y in (polar(R, 90 + 72 * i) for i in range(5))]
    orders, bad = ex['c5']
    for u, v in C5_EDGES:
        isbad = (u, v) in bad
        d.line(cpos[u][0], cpos[u][1], cpos[v][0], cpos[v][1], MAGENTA if isbad else FG, 1.8 if isbad else 1.4)
        mx, my = (cpos[u][0] + cpos[v][0]) / 2, (cpos[u][1] + cpos[v][1]) / 2
        d.circle(mx, my, 7.5, fill=BG, stroke='none')
        if isbad:
            pk.cross_mark(d, mx, my, 4, MAGENTA, 1.8)
        else:
            pk.tick_mark(d, mx, my, 4, TEAL, 1.6)
    for i, (x, y) in enumerate(cpos):
        order_chip(d, x, y, orders[i])
    w = pm.draw(d, 586, 346, r'2^5 = 32', 12.5, FG)
    pk.label(d, 586 + w + 6, 346, 'assignments of orders, each', 11.5, FG)
    pk.label(d, 586, 362, 'leaves an edge with equal orders.', 11.5, FG)
    pk.head(d, 586, 392, 'not tractable', 13.5, MAGENTA)
    pk.label(d, 586, 410, 'on inputs that map to this cycle', 11.5, MUTED)
    return d, ex


def fig_vcsp_lifted():
    d = pk.new(460, 330, 'The lifted language of a three-vertex path',
               'A path on three variables and, below it, its lifted language: one copy of the two-element domain per '
               'variable and one copy of the relation, never both 1, per edge, drawn as the allowed pairs.')
    pk.panel(d, 14, 14, 432, 302)
    pk.label(d, 30, 40, 'The lifted language of an input: a private copy of the domain for', 11.5, FG)
    pk.label(d, 30, 56, 'every variable, a private copy of the relation for every constraint.', 11.5, FG)
    xs = [110, 230, 350]
    names = ['u', 'v', 'w']
    y0 = 104
    pk.label(d, 30, y0 + 4, 'input', 11, MUTED)
    for i in range(2):
        d.line(xs[i], y0, xs[i + 1], y0, FG, 1.4)
    for x, nm in zip(xs, names):
        d.circle(x, y0, 12, fill=WHITE, stroke=FG, width=1.3)
        pm.draw(d, x, y0 + 4.5, nm, 13, FG, 'middle')
    pk.label(d, 30, 206, 'lifted', 11, MUTED)
    pk.label(d, 30, 220, 'language', 11, MUTED)
    ys = {1: 178, 0: 238}
    for i in range(2):
        for a in (0, 1):
            for b in (0, 1):
                ok = (a, b) in NAND
                d.line(xs[i] + 15, ys[a], xs[i + 1] - 15, ys[b], TEAL if ok else MAGENTA, 1.5 if ok else 1.2,
                       dash=None if ok else '3 3')
    for x, nm in zip(xs, names):
        d.rect(x - 22, ys[1] - 22, 44, ys[0] - ys[1] + 44, fill='none', stroke=RULE, width=1.0, rx=10)
        for a in (0, 1):
            d.circle(x, ys[a], 13, fill=WHITE, stroke=FG, width=1.2)
            pm.draw(d, x, ys[a] + 4.5, r'%d_{%s}' % (a, nm), 12.5, FG, 'middle')
    x = 30
    x += pk.swatch_line(d, x, 292, TEAL, 1.5)
    pk.label(d, x, 292, 'allowed pair of values', 11, MUTED)
    x += 150
    x += pk.swatch_line(d, x, 292, MAGENTA, 1.2, dash='3 3')
    pk.label(d, x, 292, 'forbidden: 1 at both ends', 11, MUTED)
    return d


def fig_vcsp_cut():
    ex = vcsp_example()
    d = pk.new(460, 330, 'Maximum weight independent set on the bipartite input, solved as a minimum cut',
               'The grid of six weighted vertices with the heaviest independent set marked; its weight equals the '
               'total weight minus the value of a minimum cut.')
    pk.panel(d, 14, 14, 432, 302)
    pk.label(d, 30, 40, 'With the orders in hand the bipartite input is a minimum cut:', 11.5, FG)
    pk.label(d, 30, 56, 'the heaviest independent set is what the cut leaves untouched.', 11.5, FG)
    gx, gy, gs = 76, 116, 96
    pos = [(gx + gs * (i % 3), gy + gs * (i // 3)) for i in range(6)]
    for u, v in GRID_EDGES:
        d.line(pos[u][0], pos[u][1], pos[v][0], pos[v][1], FG, 1.3)
    for i, (x, y) in enumerate(pos):
        chosen = ex['best'][i]
        d.circle(x, y, 17, fill=ORANGE if chosen else ORDER_FILL[ex['grid_orders'][i]], stroke=FG, width=1.3)
        pk.label(d, x, y + 4.5, str(GRID_WEIGHTS[i]), 13, WHITE if chosen else FG, 'middle', role='sans-m')
        pm.draw(d, x - 22, y - 16, r'v_{%d}' % (i + 1), 11.5, MUTED, 'end')
    tx = 322
    rows = [(str(ex['total']), 'total weight', FG), (str(ex['cut']), 'minimum cut', FG),
            (str(ex['top']), 'heaviest independent set', ORANGE)]
    for k, (num, txt, col) in enumerate(rows):
        pk.label(d, tx + 22, 110 + 36 * k, num, 15, col, 'end', role='sans-m')
        for j, part in enumerate(txt.split(' ', 1) if len(txt) > 14 else [txt]):
            pk.label(d, tx + 32, 110 + 36 * k + 14 * j - (7 if len(txt) > 14 else 0), part, 11, MUTED)
    pm.draw(d, tx - 4, 232, r'%d - %d = %d' % (ex['total'], ex['cut'], ex['top']), 13, FG)
    x = 30
    d.circle(x + 7, 288, 7, fill=ORANGE, stroke=FG, width=1.1)
    pk.label(d, x + 21, 292, 'in the set', 11, MUTED)
    x += 96
    pk.label(d, x, 292, f'numbers: weights;  {ex["nsets"]} independent sets in all', 11, MUTED)
    return d, ex


def make_hybrid_vcsp():
    d, ex = fig_vcsp_hero()
    pk.save(d, FOLDER, 'hybrid-vcsps')
    pk.save(fig_vcsp_lifted(), FOLDER, 'hybrid-vcsps-lifted')
    f, _ = fig_vcsp_cut()
    pk.save(f, FOLDER, 'hybrid-vcsps-cut')
    print('  grid orders', ex['grid_orders'], '| C5 best', ex['c5'], 'of', ex['n_c5'], '| MWIS', ex['top'], ex['best'],
          'sets', ex['nsets'], 'cut', ex['cut'], 'total', ex['total'])


# ==========================================================================
# induced-fixed-template-csps: max-closed after reordering the values of every variable
# ==========================================================================
D3 = (0, 1, 2)
ORDERS = list(itertools.permutations(D3))            # an order is written from its bottom to its top


def max_of(order):
    rank = {a: i for i, a in enumerate(order)}
    return lambda x, y: x if rank[x] >= rank[y] else y


MAXES = [max_of(o) for o in ORDERS]


def induced(rho):
    """The induced relation: pairs of orders (i, j) with (max_i, max_j) a componentwise polymorphism of rho."""
    return {(i, j) for i in range(6) for j in range(6)
            if all((MAXES[i](a, c), MAXES[j](b, e)) in rho for (a, b) in rho for (c, e) in rho)}


RHO = {(x, y) for x in D3 for y in D3 if abs(x - y) == 1}            # homomorphisms to the path 0 - 1 - 2
GALLERY = [
    ('x \\le y', {(x, y) for x in D3 for y in D3 if x <= y}),
    ('y = x + 1 \\; (\\mathrm{mod}\\; 3)', {(x, (x + 1) % 3) for x in D3}),
    ('|x - y| \\le 1', {(x, y) for x in D3 for y in D3 if abs(x - y) <= 1}),
    ('x \\ne y', {(x, y) for x in D3 for y in D3 if x != y}),
]


def induced_example():
    L = induced(RHO)
    assert len(L) == 8 and not any(i == j for i, j in L)
    assert L == {(j, i) for i, j in L}
    sols = [f for f in itertools.product(D3, repeat=6) if all((f[u], f[v]) in RHO for u, v in GRID_EDGES)]
    homs = [h for h in itertools.product(range(6), repeat=6) if all((h[u], h[v]) in L for u, v in GRID_EDGES)]
    assert len(sols) == 16 and len(homs) == 128
    S = set(sols)
    nat = max_of((0, 1, 2))
    natural_fail = [(s, t) for s in sols for t in sols if tuple(map(nat, s, t)) not in S]
    assert natural_fail
    for h in homs:                                      # Theorem 1 on this instance, for every homomorphism
        assert all(tuple(MAXES[h[v]](s[v], t[v]) for v in range(6)) in S for s in sols for t in sols)
    # the homomorphism drawn: the lexicographically first one using two different orders on each side
    h = next(h for h in homs if len({h[v] for v in (0, 2, 4)}) == 2 and len({h[v] for v in (1, 3, 5)}) == 2)
    join = lambda s, t: tuple(MAXES[h[v]](s[v], t[v]) for v in range(6))
    top = sols[0]
    for s in sols:
        top = join(top, s)
    assert top in S and all(join(top, s) == top for s in sols)
    # the pair drawn: the one whose natural maximum breaks the most constraints (first such pair)
    n_broken = lambda st: sum((nat(st[0][u], st[1][u]), nat(st[0][v], st[1][v])) not in RHO for u, v in GRID_EDGES)
    s, t = max(natural_fail, key=n_broken)
    bad = tuple(map(nat, s, t))
    broken = [(u, v) for u, v in GRID_EDGES if (bad[u], bad[v]) not in RHO]
    assert join(s, t) in S
    return dict(L=L, sols=sols, homs=homs, h=h, top=top, s=s, t=t, nat=bad, broken=broken, join=join(s, t),
                n_fail=len(natural_fail))


VALUE_FILL = (pk.tint(TEAL, 0.22, WHITE), pk.tint(GOLD, 0.45, WHITE), pk.tint(VIOLET, 0.45, WHITE))


def order_ladder(d, x, y, order, cw=15, ch=12, stroke=FG):
    """The order as a small column of its three values, top of the order on top."""
    for k, a in enumerate(reversed(order)):
        d.rect(x - cw / 2, y - 1.5 * ch + k * ch, cw, ch, fill=VALUE_FILL[a], stroke=stroke, width=0.9, rx=2)
        pk.mono(d, x, y - 1.5 * ch + k * ch + ch - 3, str(a), 9, FG, 'middle')


def order_name(order):
    return '<'.join(map(str, order))


def matrix(d, x, y, cs, L, head=True, lab=9.5, dot=None):
    """6 x 6 matrix of the induced relation: rows = order of the first coordinate, columns = of the second."""
    for i in range(6):
        for j in range(6):
            on = (i, j) in L
            d.rect(x + j * cs, y + i * cs, cs - 1.5, cs - 1.5, fill=TEAL if on else WHITE, stroke=RULE if not on else TEAL,
                   width=0.8, rx=2)
    if head:
        for i, o in enumerate(ORDERS):
            pk.mono(d, x - 6, y + i * cs + cs / 2 + 3, order_name(o), lab, MUTED, 'end')
            pk.vlabel(d, x + i * cs + cs / 2 + 3, y - 6, order_name(o), lab, MUTED, role='mono')


def mini_solution(d, x, y, f, broken=(), cs=15, pitch=23):
    """A solution as a 2 x 3 block of value cells joined like the grid of variables; x, y: top left corner."""
    centre = lambda v: (x + (v % 3) * pitch + cs / 2, y + (v // 3) * pitch + cs / 2)
    for u, v in GRID_EDGES:
        bad = (u, v) in broken
        (ax, ay), (bx, by) = centre(u), centre(v)
        d.line(ax, ay, bx, by, MAGENTA if bad else MUTED, 2.6 if bad else 1.0)
    for v in range(6):
        cx, cy = centre(v)
        d.rect(cx - cs / 2, cy - cs / 2, cs, cs, fill=VALUE_FILL[f[v]], stroke=FG, width=0.9, rx=2.5)
        pk.mono(d, cx, cy + 3.5, str(f[v]), 10, FG, 'middle')
    return 2 * pitch + cs, pitch + cs


def fig_induced_hero():
    ex = induced_example()
    d = pk.new(900, 640, 'The induced problem on a small example',
               'A relation on three values that is not closed under the maximum, the induced relation on the six '
               'orders of the values, an instance with an order chosen for every variable, and the maximum of two '
               'solutions taken with the natural order and with the chosen orders.')
    # ---- top panel
    pk.panel(d, 18, 16, 864, 372)
    pk.eyebrow(d, 36, 40, 'From a template to the template of its hidden structure')
    # the relation
    x0, y0, cs = 66, 134, 30
    pk.head(d, 36, 76, 'the relation', 12.5)
    pm.draw(d, 36, 96, r'\rho = \{ (x, y) : |x - y| = 1 \}', 12.5, MUTED)
    for a in D3:
        pk.mono(d, x0 - 9, y0 + a * cs + cs / 2 + 3.5, str(a), 10.5, MUTED, 'end')
        pk.mono(d, x0 + a * cs + cs / 2 - 1, y0 - 7, str(a), 10.5, MUTED, 'middle')
        for b in D3:
            on = (a, b) in RHO
            d.rect(x0 + b * cs, y0 + a * cs, cs - 2, cs - 2, fill=FG if on else WHITE, stroke=FG if on else RULE,
                   width=0.9, rx=3)
    pm.draw(d, x0 - 26, y0 + 1.5 * cs + 4, 'x', 12.5, MUTED, 'middle')
    pm.draw(d, x0 + 3 * cs + 8, y0 - 7, 'y', 12.5, MUTED, 'middle')
    for k, t in enumerate(('homomorphisms to', 'the path 0 – 1 – 2;', 'not closed under', 'the usual maximum')):
        pk.label(d, 36, 254 + 15 * k, t, 11, MUTED)
    # the induced relation
    d.line(196, 62, 196, 368, RULE, 1)
    pk.head(d, 216, 76, 'the induced relation on orders', 12.5)
    w = pm.draw(d, 216, 96, r'(\pi, \sigma) \in \rho^{\mathcal{B}}', 12.5, MUTED)
    pk.label(d, 216 + w + 6, 96, 'when the pair of maxima', 11.5, MUTED)
    w = pm.draw(d, 216, 113, r'(\max\nolimits_\pi, \max\nolimits_\sigma)', 12.5, MUTED)
    pk.label(d, 216 + w + 6, 113, 'preserves', 11.5, MUTED)
    pm.draw(d, 216 + w + 64, 113, r'\rho', 12.5, MUTED)
    mx, my, ms = 292, 184, 25
    matrix(d, mx, my, ms, ex['L'])
    pk.label(d, 216, 356, f'{len(ex["L"])} of the 36 pairs of orders', 11.5, MUTED)
    pm.draw(d, mx - 62, my + 3 * ms + 4, r'\pi', 13, MUTED, 'middle')
    pm.draw(d, mx + 6 * ms + 12, my - 22, r'\sigma', 13, MUTED, 'middle')
    # the instance with a homomorphism to the induced template
    d.line(478, 62, 478, 368, RULE, 1)
    pk.head(d, 498, 76, 'an instance and an order for every variable', 12.5)
    pk.label(d, 498, 96, 'a homomorphism of the instance into the template of orders', 11.5, MUTED)
    gx, gy, gsx, gsy = 560, 166, 124, 110
    pos = [(gx + gsx * (i % 3), gy + gsy * (i // 3)) for i in range(6)]
    for u, v in GRID_EDGES:
        pk.edge(d, pos[u], pos[v], 22, 22, FG, 1.4)
    for i, (x, y) in enumerate(pos):
        d.circle(x, y, 22, fill=WHITE, stroke=FG, width=1.3)
        order_ladder(d, x, y, ORDERS[ex['h'][i]])
        pm.draw(d, x - 27, y - 18, r'v_{%d}' % (i + 1), 11.5, MUTED, 'end')
    pk.label(d, 498, 334, 'each ladder is the order of the three values at that variable, largest on top', 11, MUTED)
    pk.label(d, 498, 350, f'{len(ex["homs"])} such assignments exist for this grid; one is shown', 11, MUTED)
    # ---- bottom panel: joins
    pk.panel(d, 18, 402, 864, 222)
    pk.eyebrow(d, 36, 426, 'What the orders buy')
    pk.label(d, 36, 448, f'The instance has {len(ex["sols"])} solutions. Take two of them and combine them variable by variable.', 12, FG)
    rows = [('usual maximum', ex['nat'], ex['broken'], False), ('maximum in the order of each variable', ex['join'], (), True)]
    for k, (name, res, broken, ok) in enumerate(rows):
        y = 474 + 72 * k
        pk.label(d, 36, y + 24, name, 12, FG, role='sans-m')
        x = 316
        w, h = mini_solution(d, x, y, ex['s'])
        pk.label(d, x + w + 21, y + h / 2 + 4, 'and', 11, MUTED, 'middle')
        mini_solution(d, x + w + 42, y, ex['t'])
        pk.arrow(d, [(x + 2 * w + 56, y + h / 2), (x + 2 * w + 88, y + h / 2)], FG, 1.3, 6)
        mini_solution(d, x + 2 * w + 102, y, res, broken=broken)
        tx = x + 3 * w + 122
        if ok:
            pk.tick_mark(d, tx, y + h / 2, 5.5, TEAL, 2)
            pk.label(d, tx + 14, y + h / 2 + 4, 'again a solution', 11.5, TEAL, role='sans-m')
            pk.label(d, tx + 14, y + h / 2 + 20, f'as for all {len(ex["sols"]) ** 2} pairs of solutions', 11, MUTED)
        else:
            pk.cross_mark(d, tx, y + h / 2, 5, MAGENTA, 2)
            pk.label(d, tx + 14, y + h / 2 + 4, f'breaks {len(broken)} constraints' if len(broken) > 1 else 'breaks a constraint',
                     11.5, MAGENTA, role='sans-m')
            pk.label(d, tx + 14, y + h / 2 + 20, f'{ex["n_fail"]} of the {len(ex["sols"]) ** 2} pairs fail this way', 11, MUTED)
    return d, ex


def fig_induced_gallery():
    d = pk.new(460, 356, 'Induced relations of four other relations',
               'Four six-by-six matrices: the induced relation on orders for the relations x at most y, y equals x plus '
               'one modulo three, x and y differ by at most one, and x different from y; the last is empty.')
    pk.panel(d, 14, 14, 432, 328)
    pk.label(d, 30, 40, 'The induced relation depends on the relation. Rows and columns', 11.5, FG)
    pk.label(d, 30, 56, 'are the six orders, as in the large figure.', 11.5, FG)
    cs = 17
    info = []
    for k, (src, rho) in enumerate(GALLERY):
        L = induced(rho)
        info.append((src, len(L)))
        x = 54 + (k % 2) * 212
        y = 106 + (k // 2) * 138
        pm.draw(d, x + 3 * cs, y - 14, src, 12, FG, 'middle')
        matrix(d, x, y, cs, L, head=False)
        note = {0: 'no pair of orders', 6: 'a matching of the orders'}.get(len(L), f'{len(L)} pairs')
        pk.label(d, x + 6 * cs + 10, y + 3 * cs - 4, f'{len(L)} of 36', 11.5, FG, role='sans-m')
        if len(L) == 0:
            pk.label(d, x + 6 * cs + 10, y + 3 * cs + 12, 'no instance', 10.5, MAGENTA)
            pk.label(d, x + 6 * cs + 10, y + 3 * cs + 25, 'qualifies', 10.5, MAGENTA)
        elif len(L) == 6:
            pk.label(d, x + 6 * cs + 10, y + 3 * cs + 12, 'a matching', 10.5, MUTED)
        elif any(i == j for i, j in L) and len(L) > 8:
            pk.label(d, x + 6 * cs + 10, y + 3 * cs + 12, 'includes the', 10.5, MUTED)
            pk.label(d, x + 6 * cs + 10, y + 3 * cs + 25, 'usual order', 10.5, MUTED)
        else:
            pk.label(d, x + 6 * cs + 10, y + 3 * cs + 12, 'two blocks', 10.5, MUTED)
    assert [n for _, n in info] == [15, 6, 8, 0]
    return d, info


def arc_consistency(lists, edges, rho):
    dom = [set(L) for L in lists]
    changed = True
    while changed:
        changed = False
        for u, v in edges:
            for a in list(dom[u]):
                if not any((a, b) in rho for b in dom[v]):
                    dom[u].discard(a)
                    changed = True
            for b in list(dom[v]):
                if not any((a, b) in rho for a in dom[u]):
                    dom[v].discard(b)
                    changed = True
    return dom


SOLVE_LISTS = [{0, 1, 2}, {0, 1, 2}, {0, 2}, {0, 1}, {0, 1, 2}, {1, 2}]
SURVIVE = pk.tint(TEAL, 0.3, WHITE)


def solve_example(ex):
    h = ex['h']
    dom = arc_consistency(SOLVE_LISTS, GRID_EDGES, RHO)
    assert all(dom)
    rank = lambda v, a: ORDERS[h[v]].index(a)
    pick = tuple(max(dom[v], key=lambda a: rank(v, a)) for v in range(6))
    sols = [f for f in ex['sols'] if all(f[v] in SOLVE_LISTS[v] for v in range(6))]
    assert pick in sols, 'the tops of the arc-consistent lists form a solution'
    assert any(dom[v] != SOLVE_LISTS[v] for v in range(6))
    return dict(dom=dom, pick=pick, n=len(sols))


def fig_induced_solve(ex):
    so = solve_example(ex)
    d = pk.new(460, 356, 'Solving the instance once the orders are known',
               'The grid instance with a list of allowed values for every variable. Arc consistency removes some '
               'values; taking, for every variable, the top remaining value in its own order gives a solution.')
    pk.panel(d, 14, 14, 432, 328)
    pk.label(d, 30, 40, 'With the orders known, solving is easy: prune by arc consistency,', 11.5, FG)
    pk.label(d, 30, 56, 'then give every variable the top value that survived.', 11.5, FG)
    xs, ys = [104, 230, 356], [128, 236]
    cw, ch = 30, 19
    for u, v in GRID_EDGES:
        (x1, y1), (x2, y2) = (xs[u % 3], ys[u // 3]), (xs[v % 3], ys[v // 3])
        if u // 3 == v // 3:
            d.line(x1 + cw / 2 + 3, y1, x2 - cw / 2 - 3, y2, MUTED, 1.2)
        else:
            d.line(x1, y1 + 1.5 * ch + 4, x2, y2 - 1.5 * ch - 4, MUTED, 1.2)
    for v in range(6):
        order = ORDERS[ex['h'][v]]
        for k, a in enumerate(reversed(order)):
            x, y = xs[v % 3], ys[v // 3] + (k - 1) * (ch + 1.5)
            listed, alive, chosen = a in SOLVE_LISTS[v], a in so['dom'][v], so['pick'][v] == a
            fill = ORANGE if chosen else SURVIVE if alive else WHITE if listed else BG
            d.rect(x - cw / 2, y - ch / 2, cw, ch, fill=fill, stroke=FG if listed else RULE, width=1.0, rx=3)
            pk.mono(d, x, y + 3.8, str(a), 10.5, WHITE if chosen else FG if alive else MUTED, 'middle')
            if listed and not alive:
                d.line(x - cw / 2 + 4, y, x + cw / 2 - 4, y, MAGENTA, 1.4)
            if not listed:
                pk.cross_mark(d, x + cw / 2 - 6, y, 2.4, MUTED, 1.0)
        pm.draw(d, xs[v % 3] - cw / 2 - 8, ys[v // 3] - ch + 3, r'v_{%d}' % (v + 1), 12, FG, 'end')
    yk = 296
    items = [(ORANGE, FG, None, 'top surviving value'), (SURVIVE, FG, None, 'survives'),
             (WHITE, FG, 'strike', 'pruned'), (BG, RULE, None, 'not on the list')]
    x = 30
    for fill, stroke, mark, text in items:
        d.rect(x, yk - 9, 18, 12, fill=fill, stroke=stroke, width=1.0, rx=2.5)
        if mark:
            d.line(x + 3, yk - 3, x + 15, yk - 3, MAGENTA, 1.4)
        pk.label(d, x + 24, yk, text, 11, MUTED)
        x += 24 + pk.text_width('sans', text, 11) + 16
    pk.label(d, 30, 320, f'columns are in the order of the variable, top first; {so["n"]} solutions respect the lists', 11, MUTED)
    return d, so


def make_induced():
    d, ex = fig_induced_hero()
    pk.save(d, FOLDER, 'induced-fixed-template-csps')
    g, info = fig_induced_gallery()
    pk.save(g, FOLDER, 'induced-fixed-template-csps-gallery')
    s, so = fig_induced_solve(ex)
    pk.save(s, FOLDER, 'induced-fixed-template-csps-solve')
    print('  induced pairs', sorted((order_name(ORDERS[i]), order_name(ORDERS[j])) for i, j in ex['L']))
    print('  h', [order_name(ORDERS[i]) for i in ex['h']], 'top', ex['top'], 's', ex['s'], 't', ex['t'], 'natural', ex['nat'],
          'broken', ex['broken'], 'join', ex['join'], 'failing pairs', ex['n_fail'])
    print('  gallery', info, '| solve', so)


MAKERS = {'hybrid-csp-structural-restrictions': make_hybrid_csp, 'hybrid-vcsps': make_hybrid_vcsp,
          'induced-fixed-template-csps': make_induced}

if __name__ == '__main__':
    pk.run(MAKERS)
