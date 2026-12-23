"""Figure plates for the papers on densification/sparsification and on generalized patterns.

Development tool, not part of the site build (see tools/constraints_figures.py for how to run it):

    KISSING_FONT_DIR=/path/to/fonts python3 tools/closure_figures.py [slug ...]

Everything drawn is computed here on small examples and checked by the assertions next to each
computation; the SVG files go to illustrations/constraints_svg/.

Papers: csp-densification-sparsification (arXiv:2104.05065), generalized-pattern-partition
(arXiv:2305.17526).
"""
from __future__ import annotations

import itertools
import math

import numpy as np

import platekit as pk
from platekit import (BG, FG, GOLD, MAGENTA, MUTED, ORANGE, PANEL, RULE, TEAL, VIOLET, WHITE, cd, pm)

FOLDER = 'constraints_svg'


# ==========================================================================
# csp-densification-sparsification: an instance over {x -> y, not both}
# ==========================================================================
VARS = 'abcde'
IMP, NAND = 'imp', 'nand'
INSTANCE = [(IMP, 0, 1), (IMP, 1, 2), (IMP, 0, 2), (IMP, 2, 3), (IMP, 3, 2), (IMP, 1, 3), (NAND, 2, 4), (NAND, 3, 4)]


def holds(con, f):
    t, u, v = con
    return (not f[u]) or f[v] if t == IMP else not (f[u] and f[v])


def solutions(cons, n=5):
    return frozenset(f for f in itertools.product((0, 1), repeat=n) if all(holds(c, f) for c in cons))


def all_constraints(n=5):
    out = [(IMP, u, v) for u in range(n) for v in range(n) if u != v]
    return out + [(NAND, u, v) for u in range(n) for v in range(u + 1, n)]


def densify(cons):
    S = solutions(cons)
    return [c for c in all_constraints() if all(holds(c, f) for f in S)]


def minimal_equivalents(pool, S):
    """All inclusion-minimal subsets of pool with solution set S."""
    pool = list(pool)
    out = []
    for mask in range(1 << len(pool)):
        sub = [c for i, c in enumerate(pool) if mask >> i & 1]
        if solutions(sub) == S and all(solutions(sub[:i] + sub[i + 1:]) != S for i in range(len(sub))):
            out.append(sub)
    return out


def rule_closure(cons):
    """Closure under  x->y, y->z |- x->z  and  x->y, y|z |- x|z  (the second relation is symmetric)."""
    C = set(cons)
    while True:
        new = set()
        imps = [(u, v) for t, u, v in C if t == IMP]
        nands = [(u, v) for t, u, v in C if t == NAND] + [(v, u) for t, u, v in C if t == NAND]
        for u, v in imps:
            for v2, w in imps:
                if v == v2 and u != w:
                    new.add((IMP, u, w))
            for v2, w in nands:
                if v == v2 and u != w:
                    new.add((NAND, min(u, w), max(u, w)))
        if new <= C:
            return C
        C |= new


def dense_example():
    S = solutions(INSTANCE)
    dense = densify(INSTANCE)
    assert set(INSTANCE) <= set(dense)
    added = [c for c in dense if c not in INSTANCE]
    assert solutions(dense) == S
    assert rule_closure(INSTANCE) == set(dense), 'the two rules generate the densification of this instance'
    sparse = minimal_equivalents(INSTANCE, S)
    every = minimal_equivalents(dense, S)
    assert all(solutions(s) == S for s in sparse)
    assert {frozenset(x) for x in every} == {frozenset(x) for x in sparse}, 'no further minimal equivalent instance'
    assert not any(f[u] == 0 for u in range(5) for f in [tuple(max(g[u] for g in S) for u in range(5))]), \
        'no variable is forced to 0'
    return dict(S=sorted(S), dense=dense, added=added, sparse=sparse, n_every=len(every),
                sizes=sorted(len(s) for s in every))


POS = {0: (0.0, 0.5), 1: (1.0, 0.5), 2: (2.0, 0.0), 3: (2.0, 1.0), 4: (3.0, 0.5)}


def draw_instance(d, x0, y0, sx, sy, cons, highlight=(), r=11, size=12, faded=()):
    P = {v: (x0 + sx * x, y0 + sy * y) for v, (x, y) in POS.items()}
    order = sorted(cons, key=lambda c: c in highlight)
    for con in order:
        t, u, v = con
        new = con in highlight
        col = ORANGE if new else FG
        w = 1.7 if new else 1.3
        if con in faded:
            col, w = RULE, 1.0
        bend = 0.0
        if (t, u, v) in ((IMP, 2, 3), (IMP, 3, 2)):
            bend = 0.28
        elif (u, v) == (0, 2):
            bend = 0.30
        elif (u, v) == (0, 3):
            bend = -0.30
        elif (u, v) == (0, 4):
            bend = 0.98
        if t == IMP:
            pk.edge(d, P[u], P[v], r, r, col, w, head=6 if r > 8 else 4.5, bend=bend)
        else:
            pk.edge(d, P[u], P[v], r, r, col, w, dash='4 3', bend=bend)
    for v, (x, y) in P.items():
        d.circle(x, y, r, fill=WHITE, stroke=FG, width=1.2)
        pm.draw(d, x, y + size * 0.33, VARS[v], size, FG, 'middle')
    return P


def fig_dense_hero():
    ex = dense_example()
    d = pk.new(900, 560, 'An instance, its densification and its sparsifications',
               'Left: five Boolean variables with six implications and two not-both constraints. Middle: the '
               'densification, which adds the three further constraints satisfied by every solution. Right: the four '
               'minimal sub-instances with the same solutions. Below: the five solutions shared by all of them.')
    pk.panel(d, 18, 16, 864, 528)
    cols = [(36, 'The instance', f'{len(INSTANCE)} constraints'),
            (318, 'Its densification', f'{len(ex["dense"])} constraints: all that every solution satisfies'),
            (600, 'Its sparsifications', f'{len(ex["sparse"])} minimal sub-instances, {len(ex["sparse"][0])} constraints each')]
    for x, t, sub in cols:
        pk.eyebrow(d, x, 42, t)
        pk.label(d, x, 62, sub, 11.5, MUTED)
    d.line(300, 34, 300, 372, RULE, 1)
    d.line(582, 34, 582, 372, RULE, 1)
    draw_instance(d, 58, 168, 70, 116, INSTANCE)
    draw_instance(d, 340, 168, 70, 116, ex['dense'], highlight=ex['added'])
    for k, sub in enumerate(ex['sparse']):
        x0 = 612 + (k % 2) * 136
        y0 = 110 + (k // 2) * 140
        draw_instance(d, x0, y0, 36, 66, INSTANCE, faded=[c for c in INSTANCE if c not in sub], r=8, size=9.5)
    # key
    yk = 352
    x = 36
    pk.arrow(d, [(x, yk - 4), (x + 22, yk - 4)], FG, 1.3, 6)
    pm.draw(d, x + 30, yk, r'x \rightarrow y', 12, MUTED)
    pk.label(d, x + 76, yk, 'implication', 11, MUTED)
    x += 152
    d.line(x, yk - 4, x + 22, yk - 4, FG, 1.3, dash='4 3')
    pk.label(d, x + 30, yk, 'not both true', 11, MUTED)
    x = 318
    x += pk.swatch_line(d, x, yk, ORANGE, 1.7)
    pk.label(d, x, yk, 'added: implied by the given constraints', 11, MUTED)
    x = 600
    x += pk.swatch_line(d, x, yk, RULE, 1.0)
    pk.label(d, x, yk, 'left out; still implied by the rest', 11, MUTED)
    # the common solution set
    d.line(36, 388, 864, 388, RULE, 1)
    pk.eyebrow(d, 36, 414, 'What does not change')
    pk.label(d, 36, 436, f'All six instances above have the same {len(ex["S"])} solutions.', 12, FG)
    for k, t in enumerate(('Densification is a closure operator on sets of constraints;',
                           'a sparsification is a minimal set with the same closure,',
                           'that is, a minimal key of the closure system.')):
        pk.label(d, 36, 468 + 17 * k, t, 11.5, MUTED)
    tx, ty, cw, ch = 520, 426, 30, 19
    for j, name in enumerate(VARS):
        pm.draw(d, tx + j * cw + cw / 2, ty - 8, name, 12.5, MUTED, 'middle')
    for i, f in enumerate(ex['S']):
        for j, a in enumerate(f):
            d.rect(tx + j * cw, ty + i * ch, cw - 2, ch - 2, fill=pk.tint(TEAL, 0.55, WHITE) if a else WHITE,
                   stroke=RULE if not a else TEAL, width=0.8, rx=2.5)
            pk.mono(d, tx + j * cw + cw / 2 - 1, ty + i * ch + ch / 2 + 3, str(a), 10.5, FG if a else MUTED, 'middle')
    pk.label(d, tx + 5 * cw + 16, ty + 2.5 * ch, f'{len(ex["S"])} of the 32 assignments', 11.5, MUTED)
    pk.label(d, tx + 5 * cw + 16, ty + 2.5 * ch + 17, 'satisfy every constraint', 11.5, MUTED)
    return d, ex


def fig_dense_rules(ex):
    d = pk.new(460, 330, 'Two inference rules that produce the densification of the example',
               'Two small diagrams: from x implies y and y implies z infer x implies z; from x implies y and not both '
               'y and z infer not both x and z. On the example they add exactly the three inferred constraints.')
    pk.panel(d, 14, 14, 432, 302)
    pk.label(d, 30, 40, 'An implicational system: rules that depend on the language and', 11.5, FG)
    pk.label(d, 30, 56, 'on the variables, never on the instance. Two rules suffice here.', 11.5, FG)
    rows = [(110, IMP), (200, NAND)]
    for y, second in rows:
        xs = [70, 150, 230]
        P = [(x, y) for x in xs]
        pk.edge(d, P[0], P[1], 12, 12, FG, 1.3, head=6)
        if second == IMP:
            pk.edge(d, P[1], P[2], 12, 12, FG, 1.3, head=6)
            pk.edge(d, P[0], P[2], 12, 12, ORANGE, 1.7, head=6, bend=-0.42)
        else:
            pk.edge(d, P[1], P[2], 12, 12, FG, 1.3, dash='4 3')
            pk.edge(d, P[0], P[2], 12, 12, ORANGE, 1.7, dash='4 3', bend=-0.42)
        for (x, yy), nm in zip(P, 'xyz'):
            d.circle(x, yy, 12, fill=WHITE, stroke=FG, width=1.2)
            pm.draw(d, x, yy + 4.5, nm, 13, FG, 'middle')
        if second == IMP:
            pm.draw(d, 280, y + 4, r'x \rightarrow y, \; y \rightarrow z', 12.5, FG)
            pm.draw(d, 280, y + 24, r'\Rightarrow \;\; x \rightarrow z', 12.5, ORANGE)
        else:
            pm.draw(d, 280, y + 4, r'x \rightarrow y, \; \neg(y \wedge z)', 12.5, FG)
            pm.draw(d, 280, y + 24, r'\Rightarrow \;\; \neg(x \wedge z)', 12.5, ORANGE)
    names = ', '.join((f'{VARS[u]} → {VARS[v]}' if t == IMP else f'not both {VARS[u]}, {VARS[v]}') for t, u, v in ex['added'])
    pk.label(d, 30, 262, f'Applied to the {len(INSTANCE)} given constraints until nothing changes, they add', 11.5, MUTED)
    pk.label(d, 30, 279, f'exactly the {len(ex["added"])} constraints of the densification:', 11.5, MUTED)
    pk.label(d, 30, 298, names, 11.5, ORANGE, role='sans-m')
    return d


def fig_dense_map():
    d = pk.new(460, 330, 'Boolean constraint languages and the two tasks',
               'Nested regions. All Boolean languages; inside, the Schaefer languages, where densification is '
               'polynomial; inside those, the languages of bounded width, where an implicational system of polynomial '
               'size exists. Affine languages are Schaefer but not of bounded width.')
    pk.panel(d, 14, 14, 432, 302)
    pk.label(d, 30, 40, 'The Boolean case, classified by polymorphisms.', 11.5, FG)
    d.rect(30, 56, 400, 244, fill=WHITE, stroke=MUTED, width=1.1, rx=10)
    pk.label(d, 44, 76, 'all Boolean languages', 11.5, FG, role='sans-m')
    pk.label(d, 416, 76, 'outside the inner regions: densification is NP-hard', 10.5, MAGENTA, 'end')
    d.rect(44, 90, 372, 196, fill=pk.tint(TEAL, 0.10, WHITE), stroke=TEAL, width=1.2, rx=10)
    pk.label(d, 58, 110, 'Schaefer languages', 11.5, TEAL, role='sans-m')
    pk.label(d, 402, 110, 'densification in polynomial time', 10.5, TEAL, 'end')
    d.rect(58, 124, 252, 148, fill=pk.tint(TEAL, 0.24, WHITE), stroke=TEAL, width=1.2, rx=10)
    pk.label(d, 72, 144, 'bounded width', 11.5, FG, role='sans-m')
    pk.label(d, 72, 160, 'implicational system of polynomial size,', 10.5, MUTED)
    pk.label(d, 72, 174, 'computable in logarithmic space', 10.5, MUTED)
    chips = [(72, 'Horn', r'\wedge'), (150, 'dual Horn', r'\vee'), (228, '2-SAT', r'\mathrm{mjy}')]
    for x, name, op in chips:
        d.rect(x, 192, 70, 62, fill=WHITE, stroke=FG, width=1.0, rx=7)
        pk.label(d, x + 35, 212, name, 11, FG, 'middle', role='sans-m')
        pm.draw(d, x + 35, 238, op, 14, TEAL, 'middle')
    d.rect(326, 192, 76, 62, fill=WHITE, stroke=FG, width=1.0, rx=7)
    pk.label(d, 364, 212, 'affine', 11, FG, 'middle', role='sans-m')
    pm.draw(d, 364, 238, r'x \oplus y \oplus z', 12.5, TEAL, 'middle')
    pk.label(d, 364, 150, 'no small', 10.5, MUTED, 'middle')
    pk.label(d, 364, 164, 'system', 10.5, MUTED, 'middle')
    return d


def make_dense():
    d, ex = fig_dense_hero()
    pk.save(d, FOLDER, 'csp-densification-sparsification')
    pk.save(fig_dense_rules(ex), FOLDER, 'csp-densification-sparsification-rules')
    pk.save(fig_dense_map(), FOLDER, 'csp-densification-sparsification-map')
    show = lambda c: ' '.join((f'{VARS[u]}>{VARS[v]}' if t == IMP else f'{VARS[u]}|{VARS[v]}') for t, u, v in c)
    print('  solutions', len(ex['S']), '| dense', len(ex['dense']), 'added', show(ex['added']))
    print('  sparsifications inside the instance:', [show(s) for s in ex['sparse']])
    print('  minimal equivalent instances among all constraints:', ex['n_every'], 'sizes', ex['sizes'])


# ==========================================================================
# generalized-pattern-partition: the closure of one generalized pattern
# ==========================================================================
def gp(word, D):
    """A product predicate from a word: a symbol is itself, '*' is the whole alphabet."""
    return tuple(frozenset(D) if ch == '*' else frozenset([int(ch)]) for ch in word)


def name_of(p, D):
    if not p:
        return 'ε'
    return ''.join('∗' if s == frozenset(D) else ''.join(map(str, sorted(s))) for s in p)


def meet(a, b):
    """Tuples of the longer predicate whose last coordinates lie in the shorter one (None if empty)."""
    if len(a) < len(b):
        a, b = b, a
    k = len(a) - len(b)
    out = a[:k] + tuple(a[k + i] & b[i] for i in range(len(b)))
    return out if all(out) else None


def closure(preds):
    C = set(preds)
    while True:
        new = {p[:-1] for p in C if p}
        new |= {m for a in C for b in C for m in [meet(a, b)] if m is not None}
        if new <= C:
            return C
        C |= new


def ends_in(b, a):
    """Every tuple of b ends with a tuple of a."""
    k = len(b) - len(a)
    return k >= 0 and all(b[k + i] <= a[i] for i in range(len(a)))


def hasse(C):
    C = list(C)
    below = {b: [a for a in C if a != b and ends_in(b, a)] for b in C}
    edges = []
    for b in C:
        for a in below[b]:
            if not any(a != c and ends_in(c, a) for c in below[b] if c != a):
                edges.append((b, a))
    return edges


def expand(pred):
    return {''.join(map(str, t)) for t in itertools.product(*[sorted(s) for s in pred])}


def pattern_example():
    sizes = []
    for q in range(3, 13):
        D = tuple(range(1, q + 1))
        C = closure([gp('1*2*3', D)])
        words = expand(gp('1*2*3', D))
        prefixes = {w[:k] for w in words for k in range(6)} if q < 10 else None
        n_pref = len(prefixes) if prefixes is not None else 2 + 2 * q + 2 * q * q
        if prefixes is not None:
            assert n_pref == 2 + 2 * q + 2 * q * q
        assert len(C) == 12 and len(words) == q * q
        sizes.append((q, len(C), len(words), n_pref))
    D = (1, 2, 3, 4)
    C = closure([gp('1*2*3', D)])
    names = sorted(name_of(p, D) for p in C)
    assert names == sorted(['ε', '1', '1∗', '11', '1∗2', '112', '1∗2∗', '1∗21', '1122', '1∗2∗3', '1∗213', '11223'])
    H = hasse(C)
    return dict(D=D, C=C, H=H, sizes=sizes)


SEQ = '3142132231142133'


def occurrences(seq, pred):
    k = len(pred)
    return [i for i in range(len(seq) - k + 1) if all(int(seq[i + j]) in pred[j] for j in range(k))]


def fig_pattern_hero():
    ex = pattern_example()
    D, C, H = ex['D'], ex['C'], ex['H']
    rho = gp('1*2*3', D)
    occ = occurrences(SEQ, rho)
    assert occ == [1, 4, 10]
    d = pk.new(900, 600, 'One generalized pattern and the closure a dynamic programme runs over',
               'Top: the pattern 1, any, 2, any, 3, the sixteen ordinary words it stands for over a four-letter '
               'alphabet, and its occurrences in a sequence. Bottom left: the twelve predicates of its closure, '
               'joined by extension arrows and suffix links. Bottom right: the size of the closure against the size '
               'of the prefix tree of the expanded word list as the alphabet grows.')
    # ---- top
    pk.panel(d, 18, 16, 864, 196)
    pk.eyebrow(d, 36, 40, 'One generalized pattern')
    cs = 30
    for j, s in enumerate(rho):
        star = len(s) > 1
        d.rect(36 + j * cs, 56, cs - 3, cs - 3, fill=pk.tint(GOLD, 0.35, WHITE) if star else pk.tint(TEAL, 0.3, WHITE),
               stroke=FG, width=1.1, rx=4)
        pk.mono(d, 36 + j * cs + (cs - 3) / 2, 56 + cs / 2 + 3, '∗' if star else str(min(s)), 13, FG, 'middle')
    pk.label(d, 36, 106, '∗ matches any symbol of the alphabet', 11, MUTED)
    pk.label(d, 36, 122, f'over {{1, 2, 3, 4}} it stands for {len(D) ** 2} ordinary words:', 11, MUTED)
    words = sorted(expand(rho))
    for k, w in enumerate(words):
        pk.mono(d, 36 + (k % 8) * 50, 144 + (k // 8) * 17, w, 10.5, FG)
    # sequence with occurrences
    sx, sy, sc = 474, 96, 24
    pk.label(d, sx, 62, 'its occurrences in a sequence', 12, FG, role='sans-m')
    in_occ = {i + j for i in occ for j in (0, 2, 4)}
    for i, ch in enumerate(SEQ):
        d.rect(sx + i * sc, sy, sc - 2.5, sc - 2.5, fill=pk.tint(TEAL, 0.3, WHITE) if i in in_occ else WHITE, stroke=RULE if i not in in_occ else FG,
               width=0.9, rx=3)
        pk.mono(d, sx + i * sc + (sc - 2.5) / 2, sy + sc / 2 + 2.5, ch, 11.5, FG, 'middle')
    for k, i in enumerate(occ):
        y = sy + sc + 9 + 11 * k
        d.path(f'M{cd.fmt(sx + i * sc + 1)} {cd.fmt(y - 4)} V{cd.fmt(y)} H{cd.fmt(sx + (i + 5) * sc - 3.5)} V{cd.fmt(y - 4)}',
               stroke=ORANGE, width=1.6)
    pk.label(d, sx, sy + sc + 28 + 11 * len(occ), f'{len(occ)} occurrences, two of them overlapping;', 11, MUTED)
    pk.label(d, sx, sy + sc + 44 + 11 * len(occ), 'each one adds the weight of the pattern to the energy', 11, MUTED)
    # ---- bottom left: the closure
    pk.panel(d, 18, 226, 566, 358)
    pk.eyebrow(d, 36, 250, 'Its closure: twelve predicates, whatever the alphabet')
    rows = [[None, None, None, None, '1∗21', '1∗213'], ['ε', '1', '1∗', '1∗2', '1∗2∗', '1∗2∗3'],
            [None, None, '11', '112', '1122', '11223']]
    colx = [62, 142, 226, 318, 414, 514]
    rowy = [312, 400, 488]
    at, row_of = {}, {}
    for r, row in enumerate(rows):
        for c, nm in enumerate(row):
            if nm:
                at[nm], row_of[nm] = (colx[c], rowy[r]), r
    nm_of = {p: name_of(p, D) for p in C}
    assert set(nm_of.values()) == set(at)
    half = lambda nm: 10 + 4.1 * len(nm)
    # extension arrows: p[:-1] -> p
    for p in C:
        if p:
            na, nb = nm_of[p[:-1]], nm_of[p]
            a, b = at[na], at[nb]
            if a[1] == b[1]:
                pk.arrow(d, [(a[0] + half(na), a[1]), (b[0] - half(nb) - 2, b[1])], FG, 1.3, 6)
            else:
                sgn = 1 if b[1] > a[1] else -1
                pk.arrow(d, [(a[0] + 8, a[1] + 12 * sgn), (b[0] - half(nb) + 4, b[1] - 13 * sgn)], FG, 1.3, 6)
    # the order: b lies below a when every tuple of b ends in a tuple of a
    n_special = n_suffix = 0
    for b, a in H:
        nb, na = nm_of[b], nm_of[a]
        pb, pa = at[nb], at[na]
        if na == 'ε':
            continue                                      # the middle row falls back to the empty predicate only
        if len(a) == len(b):                              # same length: a special case, drawn vertically
            n_special += 1
            sgn = 1 if pa[1] > pb[1] else -1
            pk.arrow(d, [(pb[0] + 10, pb[1] + 12 * sgn), (pa[0] + 10, pa[1] - 13 * sgn)], TEAL, 1.3, 5.5, dash='1.5 3')
        else:
            n_suffix += 1
            if row_of[nb] == 2:                           # bottom row: one column to the left, up
                pk.arc(d, (pb[0] - half(nb) + 6, pb[1] - 12), (pa[0] + 2, pa[1] + 13), bend=-0.2, colour=VIOLET,
                       width=1.2, head=5.5, dash='4 3')
            else:                                         # top row: a long way back over the empty corner
                ex_, ey_ = pa[0], pa[1] - 14
                if nb == '1∗21':
                    sx_, sy_ = pb[0] - half(nb), pb[1]
                    c1, c2 = (sx_ - 150, sy_), (ex_, sy_ + 6)
                else:
                    sx_, sy_ = pb[0] - 8, pb[1] - 12
                    c1, c2 = (sx_ - 50, sy_ - 46), (ex_, sy_ - 56)
                d.path(f'M{cd.fmt(sx_)} {cd.fmt(sy_)} C{cd.fmt(c1[0])} {cd.fmt(c1[1])} {cd.fmt(c2[0])} {cd.fmt(c2[1])} '
                       f'{cd.fmt(ex_)} {cd.fmt(ey_)}', stroke=VIOLET, width=1.2, dash='4 3')
                pk._head(d, ex_, ey_, math.atan2(ey_ - c2[1], ex_ - c2[0]), VIOLET, 1.2, 5.5)
    assert (n_special, n_suffix) == (6, 6)
    for nm, (x, y) in at.items():
        w = half(nm)
        final = nm in ('1∗2∗3', '1∗213', '11223')
        d.rect(x - w, y - 12, 2 * w, 24, fill=pk.tint(ORANGE, 0.3, WHITE) if final else WHITE, stroke=FG, width=1.1, rx=12)
        pk.mono(d, x, y + 4, nm, 11.5, FG, 'middle')
    yk = 540
    x = 36
    pk.arrow(d, [(x, yk - 4), (x + 22, yk - 4)], FG, 1.3, 6)
    pk.label(d, x + 30, yk, 'read one more symbol', 11, MUTED)
    x += 166
    pk.arrow(d, [(x, yk - 4), (x + 22, yk - 4)], TEAL, 1.3, 5.5, dash='1.5 3')
    pk.label(d, x + 30, yk, 'is a special case of', 11, MUTED)
    x += 152
    pk.arrow(d, [(x, yk - 4), (x + 22, yk - 4)], VIOLET, 1.2, 5.5, dash='4 3')
    pk.label(d, x + 30, yk, 'ends in', 11, MUTED)
    x += 92
    d.rect(x, yk - 11, 22, 14, fill=pk.tint(ORANGE, 0.3, WHITE), stroke=FG, width=1.0, rx=7)
    pk.label(d, x + 30, yk, 'occurrence', 11, MUTED)
    pk.label(d, 36, 564, 'The dotted and dashed arrows are the order of the closure; every predicate also ends in ε (not drawn).', 10.5, MUTED)
    # ---- bottom right: sizes
    pk.panel(d, 598, 226, 284, 358)
    pk.eyebrow(d, 616, 250, 'States of the dynamic programme')
    ax = pk.Axes(d, 656, 290, 196, 200, (2.5, 12.5), (0, 330))
    ax.yticks([0, 100, 200, 300])
    ax.xticks([3, 6, 9, 12])
    ax.xlabel(r'\text{alphabet size }|D|', size=11.5, dy=34)
    qs = [s[0] for s in ex['sizes']]
    ax.line(qs, [s[3] for s in ex['sizes']], MUTED, 1.6)
    ax.dots(qs, [s[3] for s in ex['sizes']], 2.8, MUTED)
    ax.line(qs, [s[1] for s in ex['sizes']], ORANGE, 2.2)
    ax.dots(qs, [s[1] for s in ex['sizes']], 2.8, ORANGE)
    ax.text(11.9, ex['sizes'][-1][3] - 2, 'prefixes of the', 11, MUTED, 'end', dx=-12, dy=-2)
    ax.text(11.9, ex['sizes'][-1][3] - 2, 'expanded words', 11, MUTED, 'end', dx=-12, dy=12)
    ax.text(12, 12, 'closure: 12', 11.5, ORANGE, 'end', dy=-9, role='sans-m')
    w = pm.draw(d, 616, 548, r'2 + 2|D| + 2|D|^2', 12, MUTED)
    pk.label(d, 616 + w + 6, 548, 'against a constant', 11, MUTED)
    return d, dict(ex=ex, occ=occ)


# ---- a worked minimisation -------------------------------------------------
def automaton(C, D):
    """State after reading a symbol: the most specific predicate of the closure the new suffix ends in."""
    C = list(C)
    delta = {}
    for a in C:
        for s in D:
            cand = [g for g in C if not g or (s in g[-1] and ends_in(a, g[:-1]))]
            best = [g for g in cand if all(ends_in(g, h) for h in cand)]
            assert len(best) == 1, 'the closure has a most specific matching predicate'
            delta[a, s] = best[0]
    return delta


def map_example():
    D = (1, 2, 3)
    n, reward = 12, 7
    rng = np.random.default_rng(20261223)
    U = rng.integers(0, 10, size=(n, len(D)))
    rho = gp('1*2*3', D)
    C = closure([rho])
    assert len(C) == 12
    delta = automaton(C, D)
    hit = {g: sum(1 for p in [rho] if ends_in(g, p)) for g in C}
    # dynamic programme over the twelve predicates
    INF = float('inf')
    W = {g: (0.0 if not g else INF) for g in C}
    back = []
    for i in range(n):
        new, arg = {g: INF for g in C}, {}
        for a, wa in W.items():
            if wa == INF:
                continue
            for k, s in enumerate(D):
                g = delta[a, s]
                val = wa + U[i, k] - reward * hit[g]
                if val < new[g]:
                    new[g], arg[g] = val, (a, s)
        W = new
        back.append(arg)
    end = min(W, key=W.get)
    best = W[end]
    seq, g = [], end
    for arg in reversed(back):
        g, s = arg[g]
        seq.append(s)
    seq = seq[::-1]
    # exhaustive check
    X = np.array(list(itertools.product(range(len(D)), repeat=n)), dtype=np.int8)
    E = U[np.arange(n), X].sum(axis=1).astype(np.int64)
    vals = np.array(D)[X]
    cnt = np.zeros(len(X), dtype=np.int64)
    for i in range(n - 4):
        cnt += (vals[:, i] == 1) & (vals[:, i + 2] == 2) & (vals[:, i + 4] == 3)
    E -= reward * cnt
    assert E.min() == best and (E == best).sum() == 1
    assert list(vals[E.argmin()]) == seq
    plain = [int(D[k]) for k in U.argmin(axis=1)]
    return dict(D=D, n=n, U=U, reward=reward, seq=seq, best=int(best), occ=occurrences(''.join(map(str, seq)), rho),
                plain=plain, plain_cost=int(U.min(axis=1).sum()), n_all=len(X))


def fig_pattern_map():
    m = map_example()
    d = pk.new(460, 356, 'A minimum-energy sequence found over the twelve predicates',
               'A table of costs for three symbols at twelve positions, with the cheapest sequence marked. '
               'It contains occurrences of the pattern, each of which lowers the energy.')
    pk.panel(d, 14, 14, 432, 328)
    pk.label(d, 30, 40, 'Each position prefers some symbols (cost table); every occurrence', 11.5, FG)
    pk.label(d, 30, 56, f'of the pattern 1∗2∗3 lowers the energy by {m["reward"]}.', 11.5, FG)
    x0, y0, cw, ch = 70, 92, 30, 26
    top = m['U'].max()
    for k, s in enumerate(m['D']):
        pk.mono(d, x0 - 12, y0 + k * ch + ch / 2 + 3, str(s), 11, MUTED, 'end')
    pk.label(d, 30, y0 - 10, 'symbol', 10.5, MUTED)
    for i in range(m['n']):
        for k, s in enumerate(m['D']):
            chosen = m['seq'][i] == s
            v = int(m['U'][i, k])
            d.rect(x0 + i * cw, y0 + k * ch, cw - 2, ch - 2, fill=pk.tint(MUTED, 0.06 + 0.3 * v / top, WHITE),
                   stroke=FG if chosen else 'none', width=1.8, rx=3)
            pk.mono(d, x0 + i * cw + (cw - 2) / 2, y0 + k * ch + ch / 2 + 3, str(v), 10.5, FG, 'middle')
        pk.mono(d, x0 + i * cw + (cw - 2) / 2, y0 + 3 * ch + 12, str(i + 1), 9.5, MUTED, 'middle')
    ys = y0 + 3 * ch + 34
    pk.label(d, 30, ys + 16, 'best', 10.5, MUTED)
    in_occ = {i + j for i in m['occ'] for j in (0, 2, 4)}
    for i, s in enumerate(m['seq']):
        d.rect(x0 + i * cw, ys, cw - 2, 24, fill=pk.tint(TEAL, 0.3, WHITE) if i in in_occ else WHITE, stroke=FG, width=1.0, rx=3)
        pk.mono(d, x0 + i * cw + (cw - 2) / 2, ys + 16, str(s), 11.5, FG, 'middle')
    for k, i in enumerate(m['occ']):
        y = ys + 33 + 10 * k
        d.path(f'M{cd.fmt(x0 + i * cw + 1)} {cd.fmt(y - 4)} V{cd.fmt(y)} H{cd.fmt(x0 + (i + 5) * cw - 3)} V{cd.fmt(y - 4)}',
               stroke=ORANGE, width=1.6)
    yt = ys + 48 + 10 * len(m['occ'])
    unary = sum(int(m['U'][i, m['D'].index(s)]) for i, s in enumerate(m['seq']))
    pk.label(d, 30, yt + 4, f'costs {unary}, minus {len(m["occ"])} × {m["reward"]} for the occurrences: energy {m["best"]}', 11.5, FG, role='sans-m')
    pk.label(d, 30, yt + 22, f'cheapest symbols taken one by one cost {m["plain_cost"]} and contain no occurrence;', 11, MUTED)
    pk.label(d, 30, yt + 38, f'the optimum is unique among all 3¹² = {m["n_all"]:,} sequences', 11, MUTED)
    assert unary - len(m['occ']) * m['reward'] == m['best']
    assert not occurrences(''.join(map(str, m['plain'])), gp('1*2*3', m['D']))
    return d, m


def make_patterns():
    d, info = fig_pattern_hero()
    pk.save(d, FOLDER, 'generalized-pattern-partition')
    f, m = fig_pattern_map()
    pk.save(f, FOLDER, 'generalized-pattern-partition-map')
    ex = info['ex']
    print('  closure', sorted(name_of(p, ex['D']) for p in ex['C']))
    print('  suffix links', sorted((name_of(b, ex['D']), name_of(a, ex['D'])) for b, a in ex['H']))
    print('  sizes', ex['sizes'][:3], '...', ex['sizes'][-1], '| occurrences in the sequence', info['occ'])
    print('  MAP', m['seq'], 'energy', m['best'], 'occurrences', m['occ'], 'plain', m['plain'], m['plain_cost'])


MAKERS = {'csp-densification-sparsification': make_dense, 'generalized-pattern-partition': make_patterns}

if __name__ == '__main__':
    pk.run(MAKERS)
