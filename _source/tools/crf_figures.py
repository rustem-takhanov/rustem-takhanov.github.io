"""Figure plates for the two papers on pattern-based conditional random fields.

Development tool, not part of the site build (see tools/constraints_figures.py for how to run it):

    KISSING_FONT_DIR=/path/to/fonts python3 tools/crf_figures.py [slug ...]

Everything drawn is computed here on small examples; the dynamic programmes are checked against
exhaustive enumeration. The SVG files go to illustrations/language_svg/.

Papers: pattern-based-crfs (arXiv:1210.0508), crfs-and-grammars (arXiv:1404.5475).
"""
from __future__ import annotations

import itertools
import math

import numpy as np

import platekit as pk
from platekit import (BG, FG, GOLD, MAGENTA, MUTED, ORANGE, PANEL, RULE, TEAL, VIOLET, WHITE, cd, pm)

FOLDER = 'language_svg'

# ==========================================================================
# pattern-based-crfs
# ==========================================================================
ALPHABET = 'ACGT'
WEIGHTS = {'TATA': -2.2, 'GGC': -1.0, 'GC': -0.6, 'AAA': 1.0, 'CG': 1.6}      # cost of every occurrence
N = 10


def prefixes(patterns):
    return sorted({p[:k] for p in patterns for k in range(len(p) + 1)}, key=lambda s: (len(s), s))


def automaton(patterns):
    S = prefixes(patterns)
    index = {s: i for i, s in enumerate(S)}
    delta = np.zeros((len(S), len(ALPHABET)), dtype=int)
    for s in S:
        for a, ch in enumerate(ALPHABET):
            text = s + ch
            delta[index[s], a] = index[next(text[k:] for k in range(len(text) + 1) if text[k:] in index)]
    # patterns that end when a state is entered: the patterns that are suffixes of the state
    ends = [[p for p in patterns if s.endswith(p)] for s in S]
    return S, delta, ends


def crf_example():
    rng = np.random.default_rng(1210)
    U = np.round(rng.gamma(1.2, 0.5, size=(N, 4)), 1)            # cost of letter a at position i (the evidence)
    U[[1, 4, 7]] = [[0.2, 1.6, 1.4, 0.3], [1.5, 0.3, 0.2, 1.4], [0.4, 1.5, 1.6, 0.2]]
    pats = list(WEIGHTS)
    S, delta, ends = automaton(pats)
    cost = np.array([sum(WEIGHTS[p] for p in ends[s]) for s in range(len(S))])
    ns = len(S)
    # forward and backward sums over the automaton
    F = np.zeros((N + 1, ns)); F[0, 0] = 1.0
    for i in range(N):
        for s in range(ns):
            if F[i, s]:
                for a in range(4):
                    t = delta[s, a]
                    F[i + 1, t] += F[i, s] * math.exp(-U[i, a] - cost[t])
    Z = F[N].sum()
    B = np.zeros((N + 1, ns)); B[N] = 1.0
    for i in range(N - 1, -1, -1):
        for s in range(ns):
            B[i, s] = sum(math.exp(-U[i, a] - cost[delta[s, a]]) * B[i + 1, delta[s, a]] for a in range(4))
    marg = np.zeros((N, 4))
    pmarg = {p: np.zeros(N) for p in pats}                       # probability that p ends at position i
    for i in range(N):
        for s in range(ns):
            for a in range(4):
                t = delta[s, a]
                w = F[i, s] * math.exp(-U[i, a] - cost[t]) * B[i + 1, t] / Z
                marg[i, a] += w
                for p in ends[t]:
                    pmarg[p][i] += w
    # minimum energy
    V = np.full((N + 1, ns), np.inf); V[0, 0] = 0.0
    back = np.zeros((N + 1, ns, 2), dtype=int)
    for i in range(N):
        for s in range(ns):
            if np.isfinite(V[i, s]):
                for a in range(4):
                    t = delta[s, a]
                    v = V[i, s] + U[i, a] + cost[t]
                    if v < V[i + 1, t] - 1e-12:
                        V[i + 1, t], back[i + 1, t] = v, (s, a)
    t = int(V[N].argmin())
    best, seq = float(V[N, t]), []
    for i in range(N, 0, -1):
        t, a = back[i, t]
        seq.append(int(a))
    seq = seq[::-1]
    # exact samples by walking forward with the backward sums
    samples = []
    for _ in range(4):
        s, word = 0, []
        for i in range(N):
            w = np.array([math.exp(-U[i, a] - cost[delta[s, a]]) * B[i + 1, delta[s, a]] for a in range(4)])
            a = int(rng.choice(4, p=w / w.sum()))
            word.append(a)
            s = delta[s, a]
        samples.append(word)
    # exhaustive check over all 4^N sequences
    X = np.array(list(itertools.product(range(4), repeat=N)), dtype=np.int8)
    E = U[np.arange(N), X].sum(axis=1)
    occ = {}
    for p in pats:
        code = [ALPHABET.index(ch) for ch in p]
        cnt = np.zeros((len(X), N))
        for i in range(N - len(p) + 1):
            hit = np.ones(len(X), dtype=bool)
            for j, c in enumerate(code):
                hit &= X[:, i + j] == c
            cnt[:, i + len(p) - 1] = hit
        occ[p] = cnt
        E = E + WEIGHTS[p] * cnt.sum(axis=1)
    P = np.exp(-E)
    assert abs(P.sum() / Z - 1) < 1e-10
    P /= P.sum()
    for a in range(4):
        assert np.abs((P[:, None] * (X == a)).sum(axis=0) - marg[:, a]).max() < 1e-10
    for p in pats:
        assert np.abs((P[:, None] * occ[p]).sum(axis=0) - pmarg[p]).max() < 1e-10
    assert abs(E.min() - best) < 1e-9 and list(X[E.argmin()]) == seq and (np.abs(E - E.min()) < 1e-9).sum() == 1
    word = ''.join(ALPHABET[a] for a in seq)
    found = [(p, i) for p in pats for i in range(N - len(p) + 1) if word.startswith(p, i)]
    return dict(U=U, S=S, Z=Z, marg=marg, pmarg=pmarg, best=best, seq=word, found=found,
                samples=[''.join(ALPHABET[a] for a in w) for w in samples], n_all=len(X), pmap=float(P.max()))


def letter_row(d, x, y, word, cw=26, h=24, mark=(), fill=WHITE, size=12):
    for i, ch in enumerate(word):
        d.rect(x + i * cw, y, cw - 3, h, fill=pk.tint(TEAL, 0.3, WHITE) if i in mark else fill, stroke=FG, width=0.9, rx=3)
        pk.mono(d, x + i * cw + (cw - 3) / 2, y + h / 2 + size * 0.36, ch, size, FG, 'middle')


def brackets(d, x, y, found, cw=26, colour=ORANGE):
    """Brackets under a row of letters for (pattern, start) pairs; returns the y below them."""
    for k, (p, i) in enumerate(sorted(found, key=lambda t: t[1])):
        yy = y + 8 + 13 * (k % 2)
        d.path(f'M{cd.fmt(x + i * cw + 1)} {cd.fmt(yy - 4)} V{cd.fmt(yy)} H{cd.fmt(x + (i + len(p)) * cw - 4)} V{cd.fmt(yy - 4)}',
               stroke=colour, width=1.5)
    return y + 8 + 13 * (1 if len(found) > 1 else 0)


def fig_crf_hero():
    ex = crf_example()
    d = pk.new(900, 524, 'A pattern-based random field on a short sequence and what can be computed from it',
               'Left: five patterns over the letters A, C, G, T with their costs, and the tree of their beginnings, '
               'which are the states of the dynamic programme. Right: for a sequence of ten letters, the probability '
               'of every letter at every position, the single most probable sequence with the patterns it contains, '
               'and four random samples.')
    pk.panel(d, 18, 16, 380, 492)
    pk.eyebrow(d, 36, 40, 'The model')
    pk.label(d, 36, 64, 'Every occurrence of a pattern adds its cost to the energy.', 11.5, MUTED)
    y = 84
    for p, w in WEIGHTS.items():
        letter_row(d, 36, y, p, cw=22, h=20, size=11, fill=pk.tint(ORANGE, 0.22, WHITE) if w < 0 else pk.tint(MUTED, 0.22, WHITE))
        pk.mono(d, 150, y + 14, pk.minus(w, '{:+.1f}'), 11.5, ORANGE if w < 0 else FG)
        pk.label(d, 200, y + 14, 'favoured' if w < 0 else 'penalised', 11, MUTED)
        y += 26
    w_ = pm.draw(d, 36, y + 22, r'p(x) = \frac{1}{Z} \exp(-E(x))', 13.5, FG)
    pk.label(d, 36, y + 50, 'plus a cost for every letter at every position: the evidence', 11, MUTED)
    # trie of prefixes
    ty = y + 78
    pk.label(d, 36, ty, 'States: the beginnings of the patterns', 11.5, FG, role='sans-m')
    S = ex['S']
    cols = {0: 60, 1: 132, 2: 204, 3: 276, 4: 348}
    rows, pos = {}, {}
    order = [s for s in S if len(s) == 1]
    yy = ty + 30
    leafrow = {}
    r = 0
    for s in sorted([s for s in S if s and not any(t != s and t.startswith(s) for t in S)]):
        leafrow[s] = r
        r += 1
    for s in S:
        if not s:
            continue
        ls = [leafrow[t] for t in leafrow if t.startswith(s)]
        pos[s] = (cols[len(s)], yy + 26 * (sum(ls) / len(ls)))
    pos[''] = (cols[0], yy + 26 * (r - 1) / 2)
    for s in S:
        if s:
            a, b = pos[s[:-1]], pos[s]
            d.line(a[0] + 15, a[1], b[0] - 20, b[1], MUTED, 1.1)
    for s in S:
        x, yv = pos[s]
        full = s in WEIGHTS
        w2 = 16 + 7 * max(len(s), 1)
        d.rect(x - w2 / 2, yv - 10, w2, 20, fill=pk.tint(ORANGE, 0.28, WHITE) if full else WHITE, stroke=FG, width=1.0, rx=10)
        pk.mono(d, x, yv + 4, s or 'ε', 10.5, FG, 'middle')
    by = yy + 26 * r + 6
    pk.label(d, 36, by, f'{len(S)} states instead of the 4³ = 64 contexts of a third-order chain;', 11, MUTED)
    pk.label(d, 36, by + 15, 'tinted states end a pattern', 11, MUTED)
    # ---- right
    pk.panel(d, 412, 16, 470, 492)
    pk.eyebrow(d, 430, 40, 'Computed exactly on ten positions')
    pk.label(d, 430, 64, 'probability of each letter at each position', 11.5, FG, role='sans-m')
    x0, y0, cw, ch = 470, 76, 38, 26
    for a, ch_ in enumerate(ALPHABET):
        pk.mono(d, x0 - 12, y0 + a * ch + 17, ch_, 12, FG, 'end')
        for i in range(N):
            v = float(ex['marg'][i, a])
            best = ex['seq'][i] == ch_
            d.rect(x0 + i * cw, y0 + a * ch, cw - 2, ch - 2, fill=pk.tint(TEAL, 0.05 + 0.8 * v, WHITE),
                   stroke=FG if best else 'none', width=1.6, rx=3)
            pk.mono(d, x0 + i * cw + (cw - 2) / 2, y0 + a * ch + 16, f'{v:.2f}'[1:] if v < 0.995 else '1.0', 9.5,
                    WHITE if v > 0.6 else FG, 'middle')
    for i in range(N):
        pk.mono(d, x0 + i * cw + (cw - 2) / 2, y0 + 4 * ch + 10, str(i + 1), 9.5, MUTED, 'middle')
    ym = y0 + 4 * ch + 36
    pk.label(d, 430, ym + 16, 'most probable sequence (outlined above)', 11.5, FG, role='sans-m')
    mark = {i + j for p, i in ex['found'] for j in range(len(p))}
    letter_row(d, x0, ym + 26, ex['seq'], cw=cw, h=24, mark=mark)
    yb = brackets(d, x0, ym + 52, ex['found'], cw=cw)
    names = ', '.join(p for p, _ in sorted(ex['found'], key=lambda t: t[1]))
    pk.label(d, 430, yb + 20, f'contains {names}; energy {pk.minus(round(ex["best"], 1))}; probability {ex["pmap"]:.3f}', 11, MUTED)
    ys = yb + 46
    pk.label(d, 430, ys, 'four samples from the distribution', 11.5, FG, role='sans-m')
    for k, wd in enumerate(ex['samples']):
        letter_row(d, x0, ys + 10 + 27 * k, wd, cw=cw, h=22, size=11.5)
    pk.label(d, 430, 490, f'Sums over all 4¹⁰ = {ex["n_all"]:,} sequences' + ' agree with the dynamic programme.', 11, MUTED)
    return d, ex


def fig_crf_patterns(ex):
    d = pk.new(460, 300, 'Where each pattern is likely to occur',
               'For each of the five patterns, a row of ten cells giving the probability that an occurrence of the '
               'pattern ends at that position.')
    pk.panel(d, 14, 14, 432, 272)
    pk.label(d, 30, 40, 'Pattern marginals, needed to train the model: the probability', 11.5, FG)
    pk.label(d, 30, 56, 'that an occurrence of a pattern ends at a position.', 11.5, FG)
    x0, y0, cw, ch = 96, 78, 33, 28
    top = max(float(v.max()) for v in ex['pmarg'].values())
    for r, (p, vals) in enumerate(ex['pmarg'].items()):
        pk.mono(d, x0 - 12, y0 + r * ch + 18, p, 11.5, FG, 'end')
        for i in range(N):
            v = float(vals[i])
            possible = i >= len(p) - 1
            d.rect(x0 + i * cw, y0 + r * ch, cw - 2, ch - 2, fill=pk.tint(ORANGE, 0.04 + 0.85 * v / top, WHITE) if possible else BG,
                   stroke='none' if possible else RULE, width=0.8, rx=3)
            if possible:
                pk.mono(d, x0 + i * cw + (cw - 2) / 2, y0 + r * ch + 17, f'{v:.2f}'[1:], 9.5, WHITE if v / top > 0.7 else FG, 'middle')
    for i in range(N):
        pk.mono(d, x0 + i * cw + (cw - 2) / 2, y0 + 5 * ch + 10, str(i + 1), 9.5, MUTED, 'middle')
    pk.label(d, 30, 262, 'position where the occurrence ends; empty cells: the pattern does not fit yet', 11, MUTED)
    return d


def make_crf():
    d, ex = fig_crf_hero()
    pk.save(d, FOLDER, 'pattern-based-crfs')
    pk.save(fig_crf_patterns(ex), FOLDER, 'pattern-based-crfs-marginals')
    print('  states', len(ex['S']), '| ln Z %.4f' % math.log(ex['Z']), '| MAP', ex['seq'], 'energy %.2f' % ex['best'], 'p %.4f' % ex['pmap'],
          '| found', ex['found'])
    print('  samples', ex['samples'], '| largest pattern marginal %.3f' % max(float(v.max()) for v in ex['pmarg'].values()))


# ==========================================================================
# crfs-and-grammars: nested complementary pairs in an RNA sequence
# ==========================================================================
RNA = 'UGCUCCUAGUACGUAAGGACCGGAGUG'
PAIRS = {('G', 'C'), ('C', 'G'), ('A', 'U'), ('U', 'A')}


def nussinov(seq):
    """Largest number of nested complementary pairs, the number of structures attaining it, and one of them."""
    n = len(seq)
    best = [[0] * (n + 1) for _ in range(n + 1)]             # best[i][j] for the segment i..j-1
    count = [[1] * (n + 1) for _ in range(n + 1)]
    for length in range(1, n + 1):
        for i in range(0, n - length + 1):
            j = i + length
            # position i unpaired, or paired with k
            options = [(best[i + 1][j], count[i + 1][j])]
            for k in range(i + 2, j):                    # S -> G S C needs a letter inside: no empty rule
                if (seq[i], seq[k]) in PAIRS:
                    options.append((1 + best[i + 1][k] + best[k + 1][j], count[i + 1][k] * count[k + 1][j]))
            top = max(o[0] for o in options)
            best[i][j], count[i][j] = top, sum(c for b, c in options if b == top)

    def trace(i, j):
        if j - i < 3:
            return []
        for k in range(j - 1, i + 1, -1):                    # the widest pair that keeps the optimum
            if (seq[i], seq[k]) in PAIRS and 1 + best[i + 1][k] + best[k + 1][j] == best[i][j]:
                return [(i, k)] + trace(i + 1, k) + trace(k + 1, j)
        return trace(i + 1, j)

    pairs = trace(0, n)
    assert len(pairs) == best[0][n]
    assert all(not (a < c < b < e) for a, b in pairs for c, e in pairs), 'nested'
    assert len({x for p in pairs for x in p}) == 2 * len(pairs) and all(b - a >= 2 for a, b in pairs)
    return best, count[0][n], sorted(pairs)


def brute_pairs(seq):
    """Largest number of nested pairs by exhaustive recursion (for short sequences only)."""
    n = len(seq)
    from functools import lru_cache

    @lru_cache(None)
    def go(i, j):
        if j - i < 3:
            return 0
        m = go(i + 1, j)
        for k in range(i + 2, j):
            if (seq[i], seq[k]) in PAIRS:
                m = max(m, 1 + go(i + 1, k) + go(k + 1, j))
        return m
    return go(0, n)


def fig_grammar_hero():
    best, n_opt, pairs = nussinov(RNA)
    n = len(RNA)
    assert best[0][n] == brute_pairs(RNA)
    d = pk.new(900, 500, 'Nested pairs found by a grammar in an RNA sequence',
               'An RNA sequence of 27 letters with arcs joining complementary letters, G with C and A with U; the '
               'arcs are nested and never cross. Below: the rules of the grammar and the two parts of the energy, '
               'patterns for neighbouring letters and the grammar for nested pairs.')
    pk.panel(d, 18, 16, 864, 468)
    pk.eyebrow(d, 36, 40, 'What a grammar sees and patterns cannot')
    pk.label(d, 36, 64, 'Complementary letters far apart pair up like brackets; a context-free grammar scores such nested pairs.', 11.5, MUTED)
    x0, cw, ys = 52, 29.5, 270
    centre = lambda i: x0 + i * cw + (cw - 3) / 2
    for i, k in pairs:
        r = (centre(k) - centre(i)) / 2
        col = TEAL if RNA[i] in 'GC' else ORANGE
        d.path(f'M{cd.fmt(centre(i))} {cd.fmt(ys - 2)} A{cd.fmt(r)} {cd.fmt(12 + 0.58 * r)} 0 0 1 {cd.fmt(centre(k))} {cd.fmt(ys - 2)}',
               stroke=col, width=1.6)
    paired = {x for p in pairs for x in p}
    for i, ch in enumerate(RNA):
        col = pk.tint(TEAL, 0.28, WHITE) if (i in paired and ch in 'GC') else pk.tint(ORANGE, 0.28, WHITE) if i in paired else WHITE
        d.rect(x0 + i * cw, ys, cw - 3, 26, fill=col, stroke=FG, width=0.9, rx=3)
        pk.mono(d, centre(i), ys + 17.5, ch, 12.5, FG, 'middle')
    x = 52
    x += pk.swatch_line(d, x, ys + 50, TEAL, 1.6)
    pk.label(d, x, ys + 50, 'G pairs with C', 11, MUTED)
    x += 108
    x += pk.swatch_line(d, x, ys + 50, ORANGE, 1.6)
    pk.label(d, x, ys + 50, 'A pairs with U', 11, MUTED)
    pk.label(d, 848, ys + 50, f'{len(pairs)} pairs, the largest possible number; {n_opt} nested pairings reach it', 11, FG, 'end', role='sans-m')
    d.line(36, 346, 864, 346, RULE, 1)
    pk.label(d, 36, 374, 'the grammar', 11.5, FG, role='sans-m')
    pm.draw(d, 36, 398, r'S \rightarrow S S \;|\; G \;|\; A \;|\; U \;|\; C', 13, FG)
    pm.draw(d, 36, 422, r'S \rightarrow G S C \;|\; C S G \;|\; U S A \;|\; A S U', 13, FG)
    pk.label(d, 36, 448, 'the rules of the second line carry the weights', 11, MUTED)
    pk.label(d, 420, 374, 'the generalised model', 11.5, FG, role='sans-m')
    w = pm.draw(d, 420, 400, r'E(x, \lambda) = ', 13.5, FG)
    box_x = 420 + w + 6
    d.rect(box_x, 382, 150, 28, fill=pk.tint(VIOLET, 0.18, WHITE), stroke=VIOLET, width=1.1, rx=6)
    pk.label(d, box_x + 75, 400, 'costs of patterns in x', 11, FG, 'middle')
    pm.draw(d, box_x + 160, 400, '+', 13.5, FG)
    d.rect(box_x + 180, 382, 196, 28, fill=pk.tint(TEAL, 0.18, WHITE), stroke=TEAL, width=1.1, rx=6)
    pk.label(d, box_x + 278, 400, 'cost of the derivation λ of x', 11, FG, 'middle')
    pk.label(d, box_x, 428, 'neighbouring letters', 10.5, VIOLET)
    pk.label(d, box_x + 180, 428, 'nested, long-range pairs', 10.5, TEAL)
    pk.label(d, 420, 452, 'Inference minimises over the sequence x and its derivation λ together.', 11, MUTED)
    return d, dict(best=best, n_opt=n_opt, pairs=pairs)


def fig_grammar_table(info):
    best = info['best']
    n = len(RNA)
    d = pk.new(460, 372, 'The table of the dynamic programme',
               'A triangular table indexed by the start and the end of a segment of the sequence; each cell is shaded '
               'by the largest number of nested pairs inside that segment, from zero near the diagonal to its largest '
               'value in the corner for the whole sequence.')
    pk.panel(d, 14, 14, 432, 344)
    pk.label(d, 30, 40, 'Segments instead of positions: the largest number of nested', 11.5, FG)
    pk.label(d, 30, 56, 'pairs inside each segment of the sequence, for all 378 segments.', 11.5, FG)
    x0, y0, cs = 64, 74, 9.6
    top = best[0][n]
    for i in range(n):
        for j in range(i + 1, n + 1):
            v = best[i][j]
            d.rect(x0 + (j - 1) * cs, y0 + i * cs, cs - 1, cs - 1, fill=pk.tint(TEAL, 0.06 + 0.9 * v / top, WHITE), rx=1.5)
    d.rect(x0 + (n - 1) * cs - 1.5, y0 - 1.5, cs + 2, cs + 2, fill='none', stroke=ORANGE, width=2, rx=2.5)
    pk.label(d, x0 + n * cs + 8, y0 + 8, f'whole sequence: {top}', 11, ORANGE, role='sans-m')
    for i in range(0, n, 2):
        pk.mono(d, x0 + i * cs - 4, y0 + i * cs + 8, RNA[i], 8.5, MUTED, 'end')
    pk.vlabel(d, 40, y0 + 112, 'segment starts here', 10.5, MUTED)
    pk.label(d, x0 + 150, y0 + n * cs + 18, 'segment ends here', 10.5, MUTED)
    lx, ly = 34, 246
    pk.label(d, lx, ly - 10, 'pairs inside', 10.5, MUTED)
    for k in range(0, top + 1):
        d.rect(lx + k * 9, ly, 8, 12, fill=pk.tint(TEAL, 0.06 + 0.9 * k / top, WHITE), rx=1.5)
    pk.mono(d, lx, ly + 26, '0', 10, MUTED)
    pk.mono(d, lx + top * 9 + 8, ly + 26, str(top), 10, MUTED, 'end')
    for k, t in enumerate(('A segment is solved', 'from shorter ones,', 'as in the CYK parser.')):
        pk.label(d, lx, ly + 54 + 15 * k, t, 11, MUTED)
    assert sum(1 for i in range(n) for j in range(i + 1, n + 1)) == 378
    return d


def make_grammar():
    d, info = fig_grammar_hero()
    pk.save(d, FOLDER, 'crfs-and-grammars')
    pk.save(fig_grammar_table(info), FOLDER, 'crfs-and-grammars-table')
    print('  pairs', len(info['pairs']), info['pairs'], '| optimal pairings', info['n_opt'])


MAKERS = {'pattern-based-crfs': make_crf, 'crfs-and-grammars': make_grammar}

if __name__ == '__main__':
    pk.run(MAKERS)
