"""Figure plates for the constraint-satisfaction papers.

Development tool, not part of the site build. It needs NumPy, fontTools, Matplotlib (for its
STIXGeneral font) and the font checkouts described in tools/kissing_figures/README.md.
From the source root:

    KISSING_FONT_DIR=/path/to/fonts python3 tools/constraints_figures.py [slug ...]

Everything drawn is computed here by exhaustive search on small examples and checked by the
assertions next to each computation; the SVG files go to illustrations/constraints_svg/.
Captions, ledgers and notes live in illustrations/constraints.py.

Papers: minimum-cost-homomorphism (arXiv:0708.3226), extensions-minimum-cost-homomorphism
(arXiv:1210.2260), hybrid-csp-structural-restrictions (arXiv:1504.07067), hybrid-vcsps
(arXiv:1506.06540), induced-fixed-template-csps (arXiv:1708.08292),
csp-densification-sparsification (arXiv:2104.05065), generalized-pattern-partition
(arXiv:2305.17526).
"""
from __future__ import annotations

import itertools
import math
import sys

import numpy as np

import platekit as pk
from platekit import (BG, FG, GOLD, MAGENTA, MUTED, ORANGE, PANEL, RULE, TEAL, VIOLET, WHITE, cd, pm)

FOLDER = 'constraints_svg'


# ==========================================================================
# Conservative polymorphisms of small templates
# ==========================================================================
def binary_conservative_ops(D):
    pairs = [(x, y) for x in D for y in D if x != y]
    for bits in itertools.product((0, 1), repeat=len(pairs)):
        f = {(x, x): x for x in D}
        for (x, y), b in zip(pairs, bits):
            f[(x, y)] = y if b else x
        yield f


def preserves2(f, rel):
    return all(tuple(f[(s[i], t[i])] for i in range(len(s))) in rel for s in rel for t in rel)


def find_ternary(D, rels, forced):
    """A conservative ternary polymorphism of all ``rels`` extending ``forced``, or None (backtracking)."""
    triples = list(itertools.product(D, repeat=3))
    dom = {t: ({forced[t]} if t in forced else set(t)) for t in triples}
    cons = []
    for rel in rels:
        k = len(next(iter(rel)))
        cons += [(tuple((r[i], s[i], t[i]) for i in range(k)), rel) for r in rel for s in rel for t in rel]
    assign = {}

    def consistent():
        for pts, rel in cons:
            vals = [assign.get(p) for p in pts]
            if not any(all((v == tup[i]) if v is not None else (tup[i] in dom[pts[i]]) for i, v in enumerate(vals))
                       for tup in rel):
                return False
        return True

    order = sorted(triples, key=lambda t: len(dom[t]))

    def rec(i):
        if i == len(order):
            return True
        for v in sorted(dom[order[i]]):
            assign[order[i]] = v
            if consistent() and rec(i + 1):
                return True
            del assign[order[i]]
        return False

    return dict(assign) if rec(0) else None


def arithmetical_on(D, rels, a, b):
    """A conservative polymorphism with f(x,x,y) = f(y,x,x) = f(y,x,y) = y on {a, b}, or None."""
    forced = {}
    for x, y in ((a, b), (b, a)):
        forced[(x, x, y)] = forced[(y, x, x)] = forced[(y, x, y)] = y
    return find_ternary(D, rels, forced)


def classify(D, rels):
    """The criterion of the dichotomy theorem (Theorems 3.6 and 3.7 of arXiv:0708.3226)."""
    D = list(D)
    F2 = [f for f in binary_conservative_ops(D) if all(preserves2(f, r) for r in rels)]
    down = {(a, b): {i for i, f in enumerate(F2) if f[(a, b)] == b and f[(b, a)] == b}
            for a in D for b in D if a != b}
    types = {}
    for i, a in enumerate(D):
        for b in D[i + 1:]:
            if down[(a, b)] and down[(b, a)]:
                types[(a, b)] = 'a'                     # two different commutative operations
            elif arithmetical_on(D, rels, a, b) is not None:
                types[(a, b)] = 'b'                     # an arithmetical operation
            else:
                types[(a, b)] = 'none'
    Mo = [(a, b) for a in D for b in D if a != b and types[(a, b) if D.index(a) < D.index(b) else (b, a)] == 'a']
    E = [(p, q) for i, p in enumerate(Mo) for q in Mo[i + 1:] if not (down[p] & down[q])]
    adj = {p: [] for p in Mo}
    for p, q in E:
        adj[p].append(q)
        adj[q].append(p)
    colour, bipartite = {}, True
    for s in Mo:
        if s in colour:
            continue
        colour[s] = 0
        stack = [s]
        while stack:
            u = stack.pop()
            for v in adj[u]:
                if v not in colour:
                    colour[v] = 1 - colour[u]
                    stack.append(v)
                elif colour[v] == colour[u]:
                    bipartite = False
    local = all(t != 'none' for t in types.values())
    verdict = 'polynomial' if local and bipartite else 'NP-hard'
    return dict(F2=F2, types=types, Mo=Mo, E=E, adj=adj, colour=colour, bipartite=bipartite, local=local,
                verdict=verdict, down=down)


def shortest_odd_cycle(nodes, adj):
    best = None
    for s in nodes:
        # BFS layers; an edge inside a layer closes an odd cycle through s's tree
        dist, parent = {s: 0}, {s: None}
        queue = [s]
        for u in queue:
            for v in adj[u]:
                if v not in dist:
                    dist[v] = dist[u] + 1
                    parent[v] = u
                    queue.append(v)
                elif dist[v] == dist[u]:
                    pu, pv = [u], [v]
                    while pu[-1] != pv[-1]:
                        pu.append(parent[pu[-1]])
                        pv.append(parent[pv[-1]])
                    cyc = pu + pv[-2::-1]
                    if len(cyc) % 2 == 1 and (best is None or len(cyc) < len(best)):
                        best = cyc
    return best


def graph_rel(edges, reflexive, n):
    rel = {(a, b) for a, b in edges} | {(b, a) for a, b in edges}
    if reflexive:
        rel |= {(a, a) for a in range(n)}
    return frozenset(rel)


TEMPLATES = {
    'path': dict(D=[0, 1, 2], rel=graph_rel([(0, 1), (1, 2)], True, 3), name='reflexive path',
                 pos=[(-1, 0), (0, 0), (1, 0)], loops=True),
    'bipath': dict(D=[0, 1, 2], rel=graph_rel([(0, 1), (1, 2)], False, 3), name='path without loops',
                   pos=[(-1, 0), (0, 0), (1, 0)], loops=False),
    'claw': dict(D=[0, 1, 2, 3], rel=graph_rel([(0, 1), (0, 2), (0, 3)], True, 4), name='reflexive claw',
                 pos=[(0, 0.1), (-0.95, 0.65), (0.95, 0.65), (0, -0.9)], loops=True),
    'k3': dict(D=[0, 1, 2], rel=graph_rel([(0, 1), (1, 2), (0, 2)], False, 3), name='triangle (x ≠ y)',
               pos=[(-0.9, 0.6), (0.9, 0.6), (0, -0.85)], loops=False),
}
BOOLEAN = [
    (r'x \le y', frozenset({(0, 0), (0, 1), (1, 1)}), 'minimum cut'),
    (r'x \neq y', frozenset({(0, 1), (1, 0)}), 'two solutions per component'),
    (r'x \vee y', frozenset({(0, 1), (1, 0), (1, 1)}), 'maximum independent set'),
    (r'x \oplus y \oplus z = 1', frozenset(t for t in itertools.product((0, 1), repeat=3) if sum(t) % 2 == 1), 'maximum cut'),
]


def boolean_table():
    AND = {(x, y): x & y for x in (0, 1) for y in (0, 1)}
    OR = {(x, y): x | y for x in (0, 1) for y in (0, 1)}
    rows = []
    for src, rel, note in BOOLEAN:
        c = classify([0, 1], [rel])
        has_and, has_or = preserves2(AND, rel), preserves2(OR, rel)
        arith = arithmetical_on([0, 1], [rel], 0, 1) is not None
        # the Boolean theorem: tractable iff {AND, OR} or the arithmetical operation
        assert (c['verdict'] == 'polynomial') == ((has_and and has_or) or arith)
        rows.append((src, has_and, has_or, arith, c['verdict'], note))
    return rows


# ---- a small MinHom instance on the reflexive path -----------------------------------
GRID_EDGES = [(0, 1), (1, 2), (3, 4), (4, 5), (0, 3), (1, 4), (2, 5)]      # a 2 x 3 grid of variables
COSTS = np.array([[6, 4, 2], [2, 0, 3], [9, 8, 0], [0, 4, 6], [4, 0, 6], [0, 9, 3]])


def minhom_instance():
    rel = TEMPLATES['path']['rel']
    best, feasible = None, 0
    for f in itertools.product(range(3), repeat=6):
        if all((f[u], f[v]) in rel for u, v in GRID_EDGES):
            feasible += 1
            c = int(sum(COSTS[i, f[i]] for i in range(6)))
            if best is None or c < best[0]:
                best = (c, [f])
            elif c == best[0]:
                best[1].append(f)
    greedy = tuple(int(np.argmin(COSTS[i])) for i in range(6))
    assert len(best[1]) == 1, 'the drawn optimum is unique'
    assert not all((greedy[u], greedy[v]) in rel for u, v in GRID_EDGES), 'cheapest values alone violate a constraint'
    return dict(opt=best[1][0], cost=best[0], feasible=feasible, greedy=greedy,
                greedy_cost=int(sum(COSTS[i, greedy[i]] for i in range(6))))


# ==========================================================================
# minimum-cost-homomorphism
# ==========================================================================
LEVEL = [pk.tint(TEAL, 0.18), pk.tint(TEAL, 0.5), TEAL]


def draw_template(d, cx, cy, s, t, r=10, types=None, size=11.5):
    P = [(cx + s * x, cy - s * y) for x, y in t['pos']]
    rel = t['rel']
    if types:
        style = {'a': (TEAL, None), 'b': (VIOLET, None), 'none': (MAGENTA, '3 3')}
        for (a, b), ty in types.items():
            if (a, b) not in rel:      # chords for pairs that are not edges of the template
                pk.edge(d, P[a], P[b], r, r, style[ty][0], 1.0, dash='1.5 3', bend=0.32 if len(P) == 3 else 0.0)
    for a in t['D']:
        for b in t['D']:
            if a < b and (a, b) in rel:
                pk.edge(d, P[a], P[b], r, r, FG, 1.4)
    for a in t['D']:
        if t['loops']:
            x, y = P[a]
            d.path(f'M{cd.fmt(x - 5)} {cd.fmt(y - r + 1)} C{cd.fmt(x - 13)} {cd.fmt(y - r - 16)} {cd.fmt(x + 13)} {cd.fmt(y - r - 16)} {cd.fmt(x + 5)} {cd.fmt(y - r + 1)}',
                   stroke=FG, width=1.1)
        pk.node(d, P[a][0], P[a][1], r, a, size=size)
    return P


def fig_minhom_hero():
    inst = minhom_instance()
    res = {k: classify(t['D'], [t['rel']]) for k, t in TEMPLATES.items()}
    assert [res[k]['verdict'] for k in ('path', 'bipath', 'claw', 'k3')] == ['polynomial', 'polynomial', 'NP-hard', 'NP-hard']
    d = pk.new(900, 652, 'Minimum cost homomorphism: a small instance and the dichotomy criterion on four templates',
               'Top: six variables on a grid take levels 0, 1 or 2 so that neighbours differ by at most one; a cost table '
               'and the cheapest allowed assignment. Bottom: four small templates with the type of each pair of values, '
               'the graph on ordered pairs used by the criterion, and the resulting verdict.')
    # ---------------- the problem ----------------
    pk.panel(d, 18, 16, 864, 250)
    pk.eyebrow(d, 36, 40, 'The problem')
    pk.label(d, 36, 62, 'Neighbouring variables must take levels that differ by at most one.', 12.5, FG)
    gx, gy, gs = 66, 112, 78
    pos = [(gx + gs * (i % 3), gy + gs * (i // 3)) for i in range(6)]
    for u, v in GRID_EDGES:
        pk.edge(d, pos[u], pos[v], 15, 15, FG, 1.4)
    for i, (x, y) in enumerate(pos):
        lv = inst['opt'][i]
        pk.node(d, x, y, 15, lv, fill=LEVEL[lv], stroke=FG, size=13, tfill=WHITE if lv == 2 else FG)
        pm.draw(d, x - 21, y - 14, r'v_{%d}' % (i + 1), 11.5, MUTED, 'end')
    pk.label(d, gx - 30, gy + gs + 44, 'six variables with their cheapest allowed levels', 11.5, MUTED)
    tx, ty, cw, ch = 330, 92, 46, 22
    pk.label(d, tx - 8, ty - 10, 'cost of giving a level to a variable', 11.5, MUTED)
    for j in range(3):
        pk.mono(d, tx + 34 + cw * j + cw / 2, ty + 12, str(j), 11, MUTED, 'middle')
    mx = COSTS.max()
    for i in range(6):
        pm.draw(d, tx + 22, ty + 34 + ch * i, r'v_{%d}' % (i + 1), 11.5, MUTED, 'end')
        for j in range(3):
            x0, y0 = tx + 34 + cw * j, ty + 19 + ch * i
            chosen = inst['opt'][i] == j
            d.rect(x0 + 1, y0 + 1, cw - 2, ch - 2, fill=pk.tint(ORANGE, 0.08 + 0.5 * COSTS[i, j] / mx, WHITE), rx=3,
                   stroke=FG if chosen else 'none', width=1.6)
            pk.mono(d, x0 + cw / 2, y0 + ch / 2 + 4, str(int(COSTS[i, j])), 11, FG, 'middle', role='mono-m' if chosen else 'mono')
            if inst['greedy'][i] == j and not chosen:
                d.circle(x0 + cw - 8, y0 + 7, 2.2, fill=MAGENTA)
    ky = ty + 19 + ch * 6 + 16
    d.rect(tx + 34, ky - 9, 12, 10, fill=WHITE, stroke=FG, width=1.4, rx=2)
    pk.label(d, tx + 52, ky, 'optimum', 11, MUTED)
    d.circle(tx + 116, ky - 4, 2.2, fill=MAGENTA)
    pk.label(d, tx + 124, ky, 'cheapest in its row', 11, MUTED)
    nx = 560
    pk.label(d, nx, 100, 'template: levels on a path, with loops', 11.5, MUTED)
    draw_template(d, nx + 92, 150, 62, TEMPLATES['path'], r=12, size=12.5)
    rows = [(r'3^6 = 729', 'assignments'), (str(inst['feasible']), 'respect every constraint'),
            (str(inst['greedy_cost']), 'cost of the cheapest levels, not allowed'), (str(inst['cost']), 'minimum cost of an allowed one')]
    for k, (a_, b_) in enumerate(rows):
        yy = 190 + 17 * k
        pm.draw(d, nx + 50, yy, a_, 12.5, ORANGE if k == 3 else FG, 'end')
        pk.label(d, nx + 60, yy, b_, 11.5, FG if k == 3 else MUTED)

    # ---------------- the criterion ----------------
    pk.panel(d, 18, 280, 864, 356)
    pk.eyebrow(d, 36, 304, 'The criterion, evaluated on four templates')
    lx = 36
    lx += pk.swatch_dot(d, lx, 326, TEAL)
    pk.label(d, lx, 326, 'two semilattice operations on the pair', 11.5, MUTED)
    lx += 226
    lx += pk.swatch_dot(d, lx, 326, VIOLET)
    pk.label(d, lx, 326, 'an arithmetical operation', 11.5, MUTED)
    lx += 152
    lx += pk.swatch_dot(d, lx, 326, MAGENTA)
    pk.label(d, lx, 326, 'neither', 11.5, MUTED)
    lx += 60
    pk.label(d, lx, 326, '(dotted: pairs that are not edges of the template)', 11.5, MUTED)
    colw = 216
    col = {'a': TEAL, 'b': VIOLET, 'none': MAGENTA}
    for c, key in enumerate(('path', 'bipath', 'claw', 'k3')):
        t, r = TEMPLATES[key], res[key]
        x0 = 18 + c * colw
        cx = x0 + colw / 2
        if c:
            d.line(x0, 340, x0, 610, RULE, 1)
        pk.head(d, cx, 358, t['name'], 12.5, FG, 'middle')
        P = draw_template(d, cx, {'path': 410, 'bipath': 410, 'claw': 412, 'k3': 414}[key], 50 if key != 'claw' else 40,
                          t, r=10, types=r['types'])
        for (a_, b_), ty in r['types'].items():
            if (a_, b_) in t['rel']:
                d.circle((P[a_][0] + P[b_][0]) / 2, (P[a_][1] + P[b_][1]) / 2, 3.4, fill=col[ty], stroke=BG, width=1.2)
        gy0 = 526 if key != 'claw' else 532
        Mo = r['Mo']
        note = ''
        if Mo:
            odd = None
            if r['bipartite']:
                pts = {}
                for side in (0, 1):
                    grp = sorted(p_ for p_ in Mo if r['colour'][p_] == side)
                    for k, p_ in enumerate(grp):
                        yy = gy0 if len(grp) == 1 else gy0 - 30 + 60 * k / (len(grp) - 1)
                        pts[p_] = (cx + (2 * side - 1) * 36, yy)
                note = 'two-colourable'
            else:
                odd = shortest_odd_cycle(Mo, r['adj'])
                rest = [p_ for p_ in Mo if p_ not in odd]
                ring, step = [None] * len(Mo), len(Mo) // len(odd)
                for k, p_ in enumerate(odd):
                    ring[k * step] = p_
                it = iter(rest)
                ring = [p_ if p_ is not None else next(it) for p_ in ring]
                pts = dict(zip(ring, pk.circle_layout(len(ring), cx, gy0, 50)))
                note = f'odd cycle of length {len(odd)}'
            oddset = {frozenset((odd[i], odd[(i + 1) % len(odd)])) for i in range(len(odd))} if odd else set()
            for p_, q_ in r['E']:
                if frozenset((p_, q_)) not in oddset:
                    d.line(pts[p_][0], pts[p_][1], pts[q_][0], pts[q_][1], MUTED, 0.8, opacity=0.7)
            for p_, q_ in r['E']:
                if frozenset((p_, q_)) in oddset:
                    d.line(pts[p_][0], pts[p_][1], pts[q_][0], pts[q_][1], MAGENTA, 1.8)
            for p_ in Mo:
                if r['bipartite']:
                    fill = pk.tint(TEAL, 0.25, WHITE) if r['colour'][p_] == 0 else pk.tint(GOLD, 0.3, WHITE)
                else:
                    fill = pk.tint(MAGENTA, 0.16, WHITE) if p_ in odd else WHITE
                d.rect(pts[p_][0] - 13, pts[p_][1] - 8, 26, 16, fill=fill, stroke=MAGENTA if (odd and p_ in odd) else FG,
                       width=1.0, rx=8)
                pk.mono(d, pts[p_][0], pts[p_][1] + 3.6, f'{p_[0]}↓{p_[1]}', 9.5, FG, 'middle')
        else:
            pk.label(d, cx, gy0 - 4, 'no pair has two semilattice', 11.5, MUTED, 'middle')
            pk.label(d, cx, gy0 + 12, 'operations or an arithmetical one', 11.5, MUTED, 'middle')
            note = 'local conditions fail'
        good = r['verdict'] == 'polynomial'
        pk.label(d, cx, 606, note, 11, MUTED, 'middle')
        pk.head(d, cx, 624, r['verdict'], 13, TEAL if good else MAGENTA, 'middle')
    return d, dict(inst=inst, res=res)


def fig_minhom_boolean():
    rows = boolean_table()
    d = pk.new(460, 300, 'The Boolean case of the dichotomy',
               'A table of four Boolean relations against three operations, AND, OR and the arithmetical operation, '
               'marking which operations preserve which relation, with the resulting complexity of the minimum cost '
               'homomorphism problem.')
    pk.panel(d, 14, 14, 432, 272)
    x0, y0, rh = 30, 78, 46
    cols = [170, 222, 274]
    pm.draw(d, cols[0], 52, r'x \wedge y', 13, FG, 'middle')
    pm.draw(d, cols[1], 52, r'x \vee y', 13, FG, 'middle')
    pk.label(d, cols[2], 40, 'arith-', 11, FG, 'middle')
    pk.label(d, cols[2], 53, 'metical', 11, FG, 'middle')
    pk.label(d, x0, 52, 'relation', 11.5, MUTED)
    pk.label(d, 318, 52, 'MinHom is', 11.5, MUTED)
    d.line(x0, 62, 432, 62, RULE, 1)
    for i, (src, a, o, p, verdict, note) in enumerate(rows):
        yy = y0 + rh * i
        pm.draw(d, x0, yy + 6, src, 14, FG)
        pk.label(d, x0, yy + 23, note, 10.5, MUTED)
        for cx, ok in zip(cols, (a, o, p)):
            if ok:
                pk.tick_mark(d, cx, yy + 2, 5.5, TEAL, 2.0)
            else:
                pk.cross_mark(d, cx, yy + 2, 4, pk.tint(MUTED, 0.55), 1.4)
        good = verdict == 'polynomial'
        pk.head(d, 318, yy + 6, verdict, 12.5, TEAL if good else MAGENTA)
        d.line(x0, yy + 33, 432, yy + 33, RULE, 0.8)
    pk.label(d, x0, 276, 'polynomial exactly when both ∧ and ∨, or the arithmetical operation, preserve it', 10.5, MUTED)
    return d, rows


def fig_minhom_conflicts(inst):
    """The instance as a graph on (variable, level) pairs."""
    rel = TEMPLATES['path']['rel']
    d = pk.new(460, 344, 'The instance as a clique problem',
               'Each of the six variables is drawn as three cells, one per level, holding the costs. Lines join '
               'incompatible cells of neighbouring variables. The optimal assignment picks one cell per variable '
               'with no line between picked cells.')
    pk.panel(d, 14, 14, 432, 316)
    xs, ys, dx = [92, 230, 368], [132, 226], 27
    centre = {v: (xs[v % 3], ys[v // 3]) for v in range(6)}
    cell = {(v, a): (centre[v][0] + dx * (a - 1), centre[v][1]) for v in range(6) for a in range(3)}
    conflicts = [((u, a), (v, b)) for u, v in GRID_EDGES for a in range(3) for b in range(3) if (a, b) not in rel]
    assert len(conflicts) == 2 * len(GRID_EDGES)
    for (u, a), (v, b) in conflicts:
        p, q = cell[(u, a)], cell[(v, b)]
        same_row = u // 3 == v // 3
        if same_row and a == 0:                       # bridge over the cells in between
            sgn = -1 if u // 3 == 0 else 1
            d.path(f'M{cd.fmt(p[0])} {cd.fmt(p[1] + 11 * sgn)} C{cd.fmt(p[0])} {cd.fmt(p[1] + 52 * sgn)} '
                   f'{cd.fmt(q[0])} {cd.fmt(q[1] + 52 * sgn)} {cd.fmt(q[0])} {cd.fmt(q[1] + 11 * sgn)}',
                   stroke=MAGENTA, width=1.1)
        else:
            pk.edge(d, p, q, 10, 10, MAGENTA, 1.1)
    for v in range(6):
        top = v // 3 == 0
        pm.draw(d, centre[v][0], centre[v][1] + (-50 if top else 58), r'v_{%d}' % (v + 1), 12, MUTED, 'middle')
        for a in range(3):
            chosen = inst['opt'][v] == a
            cx, cy = cell[(v, a)]
            d.circle(cx, cy, 10, fill=LEVEL[a], stroke=ORANGE if chosen else FG, width=3.0 if chosen else 1.0)
            pk.mono(d, cx, cy + 4, str(int(COSTS[v, a])), 10.5, WHITE if a == 2 else FG, 'middle', role='mono-m')
    assert all((inst['opt'][u], inst['opt'][v]) in rel for u, v in GRID_EDGES)
    x, yk = 30, 44
    for a in range(3):
        d.circle(x + 6, yk - 4, 6, fill=LEVEL[a], stroke=FG, width=1)
        pk.label(d, x + 17, yk, f'level {a}', 11, MUTED)
        x += 66
    x += 10
    x += pk.swatch_line(d, x, yk, MAGENTA, 1.2)
    pk.label(d, x, yk, 'levels that differ by two', 11, MUTED)
    d.circle(36, 308, 6, fill=BG, stroke=ORANGE, width=3)
    pk.label(d, 50, 312, 'optimum: one cell per variable, no line between them; costs add to %d' % inst['cost'], 11, MUTED)
    return d


def make_minhom():
    hero, info = fig_minhom_hero()
    pk.save(hero, FOLDER, 'minimum-cost-homomorphism')
    b, rows = fig_minhom_boolean()
    pk.save(b, FOLDER, 'minimum-cost-homomorphism-boolean')
    pk.save(fig_minhom_conflicts(info['inst']), FOLDER, 'minimum-cost-homomorphism-conflicts')
    r = info['res']
    print('  instance:', info['inst'])
    for k in r:
        print(f"  {k}: {len(r[k]['F2'])} binary conservative polymorphisms, types {r[k]['types']}, |M°| {len(r[k]['Mo'])}, "
              f"|E| {len(r[k]['E'])}, bipartite {r[k]['bipartite']}, verdict {r[k]['verdict']}")
    print('  boolean:', [(s, a, o, p, v) for s, a, o, p, v, _ in rows])


# ==========================================================================
# extensions-minimum-cost-homomorphism
# ==========================================================================
COST_SETS = [
    dict(key='minhom', name='minimum cost homomorphism', R=[(1, 0, 0), (0, 1, 0), (0, 0, 1)],
         status=('classified for', 'every language'), where='earlier paper'),
    dict(key='maxsol', name='maximum solution', R=[(3, 2, 1)],
         status=('classified for', 'conservative languages'), where='this paper'),
    dict(key='mixed', name='two cost functions', R=[(0, 1, 2), (2, 0, 1)],
         status=('classified for', 'conservative languages'), where='this paper'),
    dict(key='tie', name='a pair never told apart', R=[(1, 1, 0)],
         status=('outside the theorem', ''), where='open'),
]
DIRS = [(math.cos(math.radians(a)), -math.sin(math.radians(a))) for a in (90, 210, 330)]     # screen directions of e_0, e_1, e_2


def preference_graph(R, n=3):
    """E(R) = {(a, b) : some r has r(a) > r(b)} and the type of every pair."""
    E = {(a, b) for a in range(n) for b in range(n) if a != b and any(r[a] > r[b] for r in R)}
    kinds = {}
    for a in range(n):
        for b in range(a + 1, n):
            both = ((a, b) in E) + ((b, a) in E)
            kinds[(a, b)] = {2: 'minhom', 1: 'min', 0: 'tie'}[both]
    return E, kinds


def cone_of(R):
    """Angles (degrees, screen orientation y up) of the generators modulo constants, and the cone they span."""
    ang = []
    for r in R:
        x = sum(r[a] * math.cos(math.radians(t)) for a, t in enumerate((90, 210, 330)))
        y = sum(r[a] * math.sin(math.radians(t)) for a, t in enumerate((90, 210, 330)))
        ang.append(math.degrees(math.atan2(y, x)) % 360)
    srt = sorted(ang)
    gaps = [((srt[(i + 1) % len(srt)] - srt[i]) % 360 or 360, i) for i in range(len(srt))]
    big, i = max(gaps)
    if len(srt) == 1:
        return ang, ('ray', srt[0], srt[0])
    if big < 180 - 1e-9:
        return ang, ('plane', 0, 360)
    return ang, ('wedge', srt[(i + 1) % len(srt)], srt[(i + 1) % len(srt)] + 360 - big)


def fig_ext_hero():
    d = pk.new(900, 540, 'Sets of cost functions, the cost vectors they generate and their preference graphs',
               'Four columns for four sets of cost functions on a three-element domain: the functions as bars, the cone '
               'of cost vectors they generate drawn modulo constants, the preference graph on the three values, and '
               'what is known about the complexity classification.')
    pk.panel(d, 18, 16, 864, 508)
    for k, t in enumerate(('cost', 'functions')):
        pk.label(d, 36, 100 + 14 * k, t, 11, MUTED)
    for k, t in enumerate(('what one', 'variable can', 'be charged,', 'up to a', 'constant')):
        pk.label(d, 36, 206 + 14 * k, t, 11, MUTED)
    for k, t in enumerate(('preference', 'graph')):
        pk.label(d, 36, 382 + 14 * k, t, 11, MUTED)
    x_first, colw = 112, 190
    info = {}
    for c, cs in enumerate(COST_SETS):
        R = cs['R']
        x0 = x_first + c * colw
        cx = x0 + colw / 2
        if c:
            d.line(x0, 34, x0, 474, RULE, 1)
        pk.head(d, cx, 50, cs['name'], 12.5, FG, 'middle')
        # the functions as bars, the value printed over every bar
        bw, gap = 11, 22
        group = 3 * bw + 2 * 4
        total = len(R) * group + (len(R) - 1) * gap
        bx = cx - total / 2
        top = max(max(r) for r in R)
        for k, r in enumerate(R):
            gx = bx + k * (group + gap)
            for a in range(3):
                h = 40 * r[a] / top
                xb = gx + a * (bw + 4)
                d.rect(xb, 122 - h, bw, max(h, 1.2), fill=pk.ACCENTS[k], rx=1.5)
                pk.mono(d, xb + bw / 2, 122 - h - 4, str(r[a]), 9.5, FG, 'middle')
                pk.mono(d, xb + bw / 2, 135, str(a), 9.5, MUTED, 'middle')
            name = 'r_{%d}' % (k + 1) if len(R) > 1 else 'r'
            pm.draw(d, gx + group / 2, 152, name, 11.5, pk.ACCENTS[k], 'middle')
        # the fan: cost vectors modulo constants
        fy, Rr = 240, 56
        ang, (kind, a0, a1) = cone_of(R)
        if kind == 'plane':
            d.circle(cx, fy, Rr - 6, fill=pk.tint(ORANGE, 0.22))
        elif kind == 'wedge':
            pts = [(cx, fy)] + [(cx + (Rr - 6) * math.cos(math.radians(t)), fy - (Rr - 6) * math.sin(math.radians(t)))
                               for t in np.linspace(a0, a1, 40)]
            d.path('M' + ' L'.join(f'{cd.fmt(x)} {cd.fmt(y)}' for x, y in pts) + 'Z', fill=pk.tint(ORANGE, 0.22))
        for a in range(3):                          # mirror lines c(b) = c(c) run along the direction of a
            dx, dy = DIRS[a]
            d.line(cx - Rr * dx, fy - Rr * dy, cx + Rr * dx, fy + Rr * dy, RULE, 1.0, dash='3 3')
            d.circle(cx + (Rr + 10) * dx, fy + (Rr + 10) * dy, 7.5, fill=WHITE, stroke=MUTED, width=1)
            pk.mono(d, cx + (Rr + 10) * dx, fy + (Rr + 10) * dy + 3.6, str(a), 9.5, FG, 'middle')
        for k, t in enumerate(ang):
            ex, ey = cx + (Rr - 8) * math.cos(math.radians(t)), fy - (Rr - 8) * math.sin(math.radians(t))
            pk.arrow(d, [(cx, fy), (ex, ey)], pk.ACCENTS[k], 2.0, 6.5)
        d.circle(cx, fy, 2.2, fill=FG)
        label = {'plane': 'every direction', 'wedge': 'a wedge of directions', 'ray': 'a single direction'}[kind]
        pk.label(d, cx, fy + Rr + 36, label, 11, MUTED, 'middle')
        # preference graph
        E, kinds = preference_graph(R)
        P = pk.circle_layout(3, cx, 394, 32)
        for (a, b), kd in kinds.items():
            if kd == 'minhom':
                pk.edge(d, P[a], P[b], 11, 11, TEAL, 1.5, head=6, bend=0.12)
                pk.edge(d, P[b], P[a], 11, 11, TEAL, 1.5, head=6, bend=0.12)
            elif kd == 'min':
                src, dst = (a, b) if (a, b) in E else (b, a)
                pk.edge(d, P[src], P[dst], 11, 11, VIOLET, 1.5, head=6)
            else:
                pk.edge(d, P[a], P[b], 11, 11, MAGENTA, 1.2, dash='2 3')
        for a in range(3):
            pk.node(d, P[a][0], P[a][1], 11, a, size=11.5)
        n = {k: list(kinds.values()).count(k) for k in ('minhom', 'min', 'tie')}
        good = n['tie'] == 0
        for k, t in enumerate(t for t in cs['status'] if t):
            pk.label(d, cx, 444 + 14 * k, t, 11, TEAL if good else MAGENTA, 'middle', role='sans-m')
        pk.label(d, cx, 474, cs['where'], 10.5, MUTED, 'middle')
        info[cs['key']] = dict(kind=kind, kinds=kinds, E=sorted(E))
    # checks of the special cases named in the paper
    assert info['minhom']['kind'] == 'plane' and set(info['minhom']['kinds'].values()) == {'minhom'}
    assert info['maxsol']['kind'] == 'ray' and info['maxsol']['E'] == [(0, 1), (0, 2), (1, 2)]
    assert sorted(info['mixed']['kinds'].values()) == ['min', 'minhom', 'minhom']
    assert 'tie' in info['tie']['kinds'].values()
    # key
    ky = 506
    d.line(36, 486, 864, 486, RULE, 1)
    x = 36
    pk.edge(d, (x, ky - 4), (x + 24, ky - 4), 0, 0, TEAL, 1.5, head=5, bend=0.18)
    pk.edge(d, (x + 24, ky - 4), (x, ky - 4), 0, 0, TEAL, 1.5, head=5, bend=0.18)
    pk.label(d, x + 32, ky, 'either value can be the cheaper one', 11, MUTED)
    x += 262
    pk.arrow(d, [(x, ky - 4), (x + 24, ky - 4)], VIOLET, 1.5, 5)
    pk.label(d, x + 32, ky, 'the arrow always points to the cheaper value', 11, MUTED)
    x += 306
    d.line(x, ky - 4, x + 24, ky - 4, MAGENTA, 1.2, dash='2 3')
    pk.label(d, x + 32, ky, 'no cost function tells them apart', 11, MUTED)
    return d, info


# ---- a maximum solution instance: lists on the grid, levels on the reflexive path ----
LISTS = [{0, 1, 2}, {0, 1}, {0, 1, 2}, {0}, {0, 1, 2}, {1, 2}]
MS_WEIGHTS = [3, 1, 2, 2, 1, 3]


def maxsol_instance():
    rel = TEMPLATES['path']['rel']
    sols = [f for f in itertools.product(range(3), repeat=6)
            if all(f[i] in LISTS[i] for i in range(6)) and all((f[u], f[v]) in rel for u, v in GRID_EDGES)]
    top = tuple(max(f[i] for f in sols) for i in range(6))
    assert top in sols, 'the pointwise maximum of all solutions is a solution'
    assert all(tuple(map(max, f, g)) in sols for f in sols for g in sols), 'solutions are closed under max'
    val = lambda f: sum(w * a for w, a in zip(MS_WEIGHTS, f))
    best = max(sols, key=val)
    assert best == top and sum(val(f) == val(best) for f in sols) == 1
    unconstrained = tuple(max(L) for L in LISTS)
    assert unconstrained not in sols
    reach = [sorted({f[i] for f in sols}) for i in range(6)]
    return dict(sols=sols, top=top, value=val(top), unconstrained=unconstrained, reach=reach)


def fig_ext_maxsol():
    ms = maxsol_instance()
    d = pk.new(460, 372, 'A maximum solution instance solved by the pointwise greatest solution',
               'Six variables on a two by three grid, each a column of three levels. Levels outside the list of a '
               'variable are crossed out, levels used by some solution are tinted, and the greatest solution is '
               'filled in; it takes the highest reachable level of every variable at once.')
    pk.panel(d, 14, 14, 432, 344)
    pk.label(d, 30, 40, 'The grid again: neighbours differ by at most one level. Now every', 11.5, FG)
    pk.label(d, 30, 56, 'variable has a list of allowed levels and high levels are rewarded.', 11.5, FG)
    xs, ys = [116, 240, 364], [132, 236]
    cw, ch = 34, 20
    cell = lambda v, a: (xs[v % 3], ys[v // 3] + (1 - a) * (ch + 2))
    for u, v in GRID_EDGES:
        (x1, y1), (x2, y2) = cell(u, 1), cell(v, 1)
        if u // 3 == v // 3:
            d.line(x1 + cw / 2 + 3, y1, x2 - cw / 2 - 3, y2, MUTED, 1.2)
        else:
            d.line(x1, y1 + 1.5 * ch + 5, x2, y2 - 1.5 * ch - 5, MUTED, 1.2)
    for v in range(6):
        for a in range(3):
            x, y = cell(v, a)
            allowed, reach, chosen = a in LISTS[v], a in ms['reach'][v], ms['top'][v] == a
            fill = ORANGE if chosen else pk.tint(TEAL, 0.3) if reach else WHITE if allowed else BG
            d.rect(x - cw / 2, y - ch / 2, cw, ch, fill=fill, stroke=FG if allowed else RULE, width=1.0, rx=3)
            if allowed:
                pk.mono(d, x, y + 3.8, str(a), 10.5, WHITE if chosen else FG, 'middle')
            else:
                pk.cross_mark(d, x, y, 3.5, MUTED, 1.1)
        x, y = cell(v, 2)
        pm.draw(d, x - cw / 2 - 8, y + 4, r'v_{%d}' % (v + 1), 12, FG, 'end')
        x, y = cell(v, 0)
        pk.label(d, x - cw / 2 - 8, y + 4, f'×{MS_WEIGHTS[v]}', 10.5, MUTED, 'end')
    yk = 296
    items = [(ORANGE, FG, None, 'greatest solution'), (pk.tint(TEAL, 0.3), FG, None, 'level used by some solution'),
             (WHITE, FG, None, 'on the list, never used'), (BG, RULE, 'x', 'not on the list')]
    x = 30
    for k, (fill, stroke, mark, text) in enumerate(items):
        if k == 2:
            x, yk = 30, yk + 20
        d.rect(x, yk - 9, 18, 12, fill=fill, stroke=stroke, width=1.0, rx=2.5)
        if mark:
            pk.cross_mark(d, x + 9, yk - 3, 3, MUTED, 1.1)
        pk.label(d, x + 25, yk, text, 11, MUTED)
        x += 25 + pk.text_width('sans', text, 11) + 22
    pk.label(d, 30, 340, f'{len(ms["sols"])} solutions in all; the greatest one has the largest weighted sum, {ms["value"]}',
             11, FG, role='sans-m')
    pk.label(d, 430, 86, '×w: weight of the variable', 10.5, MUTED, 'end')
    return d, ms


def make_ext():
    hero, info = fig_ext_hero()
    pk.save(hero, FOLDER, 'extensions-minimum-cost-homomorphism')
    f, ms = fig_ext_maxsol()
    pk.save(f, FOLDER, 'extensions-minimum-cost-homomorphism-maxsol')
    print('  preference graphs:', {k: (v['kind'], v['kinds']) for k, v in info.items()})
    print('  maxsol:', len(ms['sols']), 'solutions, greatest', ms['top'], 'value', ms['value'], 'list maxima', ms['unconstrained'])


MAKERS = {'minimum-cost-homomorphism': make_minhom, 'extensions-minimum-cost-homomorphism': make_ext}


if __name__ == '__main__':
    pk.run(MAKERS)
