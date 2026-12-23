"""Figure plates for the papers on neural language models and word embeddings.

Development tool, not part of the site build (see tools/constraints_figures.py for how to run it):

    KISSING_FONT_DIR=/path/to/fonts python3 tools/language_figures.py [slug ...]

The charts show numbers published in the papers (the tables are copied below with their table
numbers); the small examples are computed here. The SVG files go to illustrations/language_svg/.

Papers: patterns-versus-characters (arXiv:1709.00541), syllable-aware-language-models (EMNLP 2017,
arXiv:1707.06480), reusing-subword-weights (NAACL 2018, arXiv:1802.08375), regularizing-scrn
(COLING 2018), context-and-word-vectors (JAIR 2019, arXiv:1902.09859).
"""
from __future__ import annotations

import math

import numpy as np

import platekit as pk
from platekit import (BG, FG, GOLD, MAGENTA, MUTED, ORANGE, PANEL, RULE, TEAL, VIOLET, WHITE, cd, pm)

FOLDER = 'language_svg'
GREY = pk.tint(MUTED, 0.75)


def box(d, x, y, w, h, lines, fill=WHITE, stroke=FG, size=11, tfill=FG, rx=6, role='sans'):
    d.rect(x, y, w, h, fill=fill, stroke=stroke, width=1.1, rx=rx)
    y0 = y + h / 2 - (len(lines) - 1) * (size + 2) / 2 + size * 0.36
    for k, t in enumerate(lines):
        pk.label(d, x + w / 2, y0 + k * (size + 2), t, size, tfill, 'middle', role=role)


def cells(d, x, y, items, cw=None, h=22, fill=WHITE, size=11, gap=3, stroke=FG, role='mono'):
    """A row of labelled cells; returns the list of (centre x, left, right)."""
    out = []
    for it in items:
        w = cw or max(18, pk.text_width(role, it, size) + 10)
        d.rect(x, y, w, h, fill=fill, stroke=stroke, width=1.0, rx=4)
        pk.label(d, x + w / 2, y + h / 2 + size * 0.36, it, size, FG, 'middle', role=role)
        out.append((x + w / 2, x, x + w))
        x += w + gap
    return out


# ==========================================================================
# patterns-versus-characters
# ==========================================================================
PATTERNS = ['re', 'un', 'th', 'in', 'ing', 'tion', 'er', 'ed']
WORD = 'rethinking'
PVC = {   # Tables 1 and 2: test perplexity (characters, patterns)
    'PTB, small models': {'Concat': (119.2, 99.6), 'Sum': (108.2, 87.4), 'CNN': (87.3, 84.8)},
    'PTB, medium models': {'Concat': (91.5, 83.6), 'Sum': (91.5, 82.1), 'CNN': (79.6, 77.2)},
    'WikiText-2, small models': {'Concat': (138.2, 114.2), 'Sum': (124.0, 101.9), 'CNN': (105.2, 102.8)},
    'WikiText-2, medium models': {'Concat': (115.9, 99.0), 'Sum': (106.7, 94.9), 'CNN': (97.38, 94.2)},
}


def fsm_states(patterns):
    return sorted({p[:k] for p in patterns for k in range(len(p) + 1)}, key=lambda s: (len(s), s))


def fsm_run(word, patterns):
    """After every character the machine is in the longest state that the text read so far ends with."""
    S = set(fsm_states(patterns))
    state, out = '', []
    for ch in word:
        text = state + ch
        state = next(text[k:] for k in range(len(text) + 1) if text[k:] in S)
        out.append(state)
    return out


def fig_pvc_hero():
    states = fsm_states(PATTERNS)
    run = fsm_run(WORD, PATTERNS)
    assert run == ['r', 're', 't', 'th', 'i', 'in', '', 'i', 'in', 'ing'] and len(states) == 16
    gains = [c - p for block in PVC.values() for c, p in block.values()]
    assert min(gains) > 2 and max(gains) < 25
    d = pk.new(900, 560, 'A word rewritten in an alphabet of patterns, and the perplexities of both alphabets',
               'Left: the word rethinking as ten characters and, under each character, the state of a finite-state '
               'machine built from eight patterns. Right: four panels comparing test perplexity with characters '
               'and with patterns for three ways of composing a word vector; patterns are lower in every case.')
    pk.panel(d, 18, 16, 400, 528)
    pk.eyebrow(d, 36, 40, 'A word in two alphabets')
    pk.label(d, 36, 66, 'characters', 11.5, MUTED)
    cw = 30
    x0 = 44
    cs = cells(d, x0, 76, list(WORD), cw=cw, h=26, size=13, gap=5)
    for (cx, a, b), st in zip(cs, run):
        pk.arrow(d, [(cx, 104), (cx, 128)], MUTED, 1.0, 5)
        d.rect(a - 1, 132, cw + 2, 26, fill=pk.tint(ORANGE, 0.28, WHITE) if st else WHITE, stroke=FG, width=1.0, rx=4)
        pk.label(d, cx, 149.5, st or 'ε', 11 if len(st) < 3 else 10, FG, 'middle', role='mono')
    pk.label(d, 36, 178, 'states of the machine: the symbols of the new alphabet', 11.5, MUTED)
    for k, t in enumerate(('After each character the machine moves to the longest',
                           'state that the text read so far ends with. A state is a',
                           'beginning of a pattern, so one symbol now says what',
                           'the last few characters were.')):
        pk.label(d, 36, 212 + 16 * k, t, 11.5, FG)
    pk.label(d, 36, 296, 'patterns of this example', 11.5, MUTED)
    cells(d, 36, 306, PATTERNS, h=22, size=11, fill=pk.tint(ORANGE, 0.28, WHITE))
    pk.label(d, 36, 352, f'{len(states)} states: their beginnings, with the empty one, ε', 11.5, MUTED)
    d.line(36, 378, 400, 378, RULE, 1)
    pk.eyebrow(d, 36, 404, 'In the paper')
    rows = [('Penn Treebank', 48, 883, 890), ('WikiText-2', 281, 1440, 1471)]
    pk.label(d, 196, 426, 'characters', 10.5, MUTED, 'end')
    pk.label(d, 290, 426, 'patterns', 10.5, MUTED, 'end')
    pk.label(d, 384, 426, 'states', 10.5, MUTED, 'end')
    for k, (name, a, b, c) in enumerate(rows):
        y = 448 + 22 * k
        pk.label(d, 36, y, name, 11.5, FG)
        pk.mono(d, 196, y, str(a), 12, FG, 'end')
        pk.mono(d, 290, y, str(b), 12, FG, 'end')
        pk.mono(d, 384, y, str(c), 12, ORANGE, 'end')
    pk.label(d, 36, 512, 'patterns chosen by a sparse pattern-based random field', 11, MUTED)
    pk.label(d, 36, 527, 'trained on the text itself', 11, MUTED)
    # ---- right: perplexities
    pk.panel(d, 432, 16, 450, 528)
    pk.eyebrow(d, 450, 40, 'Test perplexity: characters against patterns')
    x = 450
    x += pk.swatch_dot(d, x, 64, MUTED)
    pk.label(d, x, 64, 'characters', 11, MUTED)
    x += 78
    x += pk.swatch_dot(d, x, 64, ORANGE)
    pk.label(d, x, 64, 'patterns', 11, MUTED)
    pk.label(d, 864, 64, 'lower is better', 11, MUTED, 'end')
    for k, (title, block) in enumerate(PVC.items()):
        px = 450 + (k % 2) * 216
        py = 92 + (k // 2) * 226
        pk.label(d, px, py + 12, title, 11.5, FG, role='sans-m')
        lo = math.floor(min(min(v) for v in block.values()) / 10) * 10 - 5
        hi = math.ceil(max(max(v) for v in block.values()) / 10) * 10 + 5
        ax = pk.Axes(d, px + 52, py + 28, 148, 138, (lo, hi), (-0.6, 2.6), fill=BG)
        ticks = [t for t in range(int(lo) + 5, int(hi), 20 if hi - lo > 45 else 10)]
        ax.xticks(ticks, [str(t) for t in ticks], size=10)
        for t in ticks:
            ax.vline(t, RULE, 0.7)
        for r, (name, (c, p)) in enumerate(block.items()):
            yy = 2 - r
            d.line(float(ax.X(p)), float(ax.Y(yy)), float(ax.X(c)), float(ax.Y(yy)), MUTED, 1.4)
            ax.dots([c], [yy], 4, MUTED)
            ax.dots([p], [yy], 4.5, ORANGE)
            pk.label(d, px + 44, float(ax.Y(yy)) + 4, name, 11, FG, 'end')
            pk.mono(d, float(ax.X((c + p) / 2)), float(ax.Y(yy)) - 8, pk.minus(round(p - c, 1), '{:.1f}'), 9.5, ORANGE, 'middle')
    return d, dict(run=run, states=states, gains=(min(gains), max(gains)))


def fig_pvc_pipeline():
    d = pk.new(460, 330, 'How the patterns are chosen and used',
               'A pipeline of five boxes: frequent substrings of the corpus, removal of redundant ones, a sparse '
               'pattern-based random field that keeps the patterns with non-zero weight, the finite-state machine '
               'built from them, and the language model that reads its states.')
    pk.panel(d, 14, 14, 432, 302)
    pk.label(d, 30, 40, 'From a corpus to a new alphabet, as described in the paper.', 11.5, FG)
    steps = [(['frequent substrings', 'more than 300 occurrences', 'in Penn Treebank'], WHITE),
             (['drop a substring that only', 'occurs inside another one'], WHITE),
             (['pattern-based random field', 'over characters, with a sparsity', 'penalty: keep non-zero weights'], pk.tint(ORANGE, 0.22, WHITE)),
             (['finite-state machine on the', 'beginnings of the kept patterns'], pk.tint(ORANGE, 0.22, WHITE)),
             (['word vector from the vectors', 'of the states; highway layers;', 'word-level LSTM'], pk.tint(TEAL, 0.2, WHITE))]
    xs = [30, 238]
    pos = [(30, 58), (238, 58), (30, 142), (238, 142), (134, 226)]
    w, h = 192, 62
    for (x, y), (lines, fill) in zip(pos, steps):
        box(d, x, y, w, h, lines, fill=fill, size=10.5)
    pk.arrow(d, [(222, 89), (236, 89)], FG, 1.3, 6)
    pk.arrow(d, [(334, 120), (334, 130), (126, 130), (126, 140)], FG, 1.3, 6)
    pk.arrow(d, [(222, 173), (236, 173)], FG, 1.3, 6)
    pk.arrow(d, [(334, 204), (334, 214), (230, 214), (230, 224)], FG, 1.3, 6)
    pk.label(d, 30, 304, 'three ways to combine the vectors were compared: concatenate, sum, convolve', 10.5, MUTED)
    return d


def make_pvc():
    d, info = fig_pvc_hero()
    pk.save(d, FOLDER, 'patterns-versus-characters')
    pk.save(fig_pvc_pipeline(), FOLDER, 'patterns-versus-characters-pipeline')
    print('  run', info['run'], '| states', len(info['states']), '| gains from %.1f to %.1f' % info['gains'])


# ==========================================================================
# syllable-aware-language-models
# ==========================================================================
LANGS = ['EN', 'FR', 'ES', 'DE', 'CS', 'RU']
SYL_PPL = {   # Table 3: test perplexity
    'S': {'Char-CNN': [78.9, 184, 165, 239, 371, 261], 'Syl-Concat': [79.4, 188, 168, 244, 383, 265]},
    'L': {'Char-CNN': [160, 124, 118, 198, 392, 190], 'Syl-Concat': [176, 139, 129, 225, 449, 225]},
}
SYL_SPEED = {   # Table 6: thousand tokens per second
    'S': {'Char-CNN': [9, 8, 8, 7, 6, 6], 'Syl-Concat': [14, 12, 12, 11, 10, 9]},
    'L': {'Char-CNN': [10, 8, 7, 5, 7, 4], 'Syl-Concat': [22, 13, 13, 6, 10, 5]},
}
SYL_PTB = [('Syl-Concat', 83.7), ('Syl-Sum', 84.6), ('Syl-CNN-3', 84.6), ('Syl-CNN-2', 86.6), ('Syl-CNN-4', 86.8),
           ('LSTM-Word', 88.0), ('Syl-Avg', 88.5), ('Syl-Avg-B', 88.5), ('Syl-LSTM', 88.7), ('Syl-Avg-A', 91.4),
           ('Char-CNN', 92.3)]   # Table 1: Penn Treebank, about 5M parameters each


def fig_syl_hero():
    ppl = {k: [100 * (s / c - 1) for s, c in zip(v['Syl-Concat'], v['Char-CNN'])] for k, v in SYL_PPL.items()}
    spd = {k: [s / c for s, c in zip(v['Syl-Concat'], v['Char-CNN'])] for k, v in SYL_SPEED.items()}
    allspd = spd['S'] + spd['L']
    assert abs(min(allspd) - 1.2) < 0.01 and abs(max(allspd) - 2.2) < 0.01
    assert min(ppl['S'] + ppl['L']) > 0
    d = pk.new(900, 560, 'A word read as characters and as syllables, and how the two models compare',
               'Left: the Spanish word parlamento split into ten characters, fed to a convolutional network, and '
               'into four syllables whose vectors are concatenated; both feed highway layers and a word-level '
               'LSTM. Right: for six languages and two data sizes, the perplexity of the syllable model relative '
               'to the character model, always higher, and its training speed, always higher.')
    pk.panel(d, 18, 16, 416, 528)
    pk.eyebrow(d, 36, 40, 'Two ways to read a word')
    # characters
    pk.label(d, 36, 68, 'Char-CNN: characters', 12, FG, role='sans-m')
    cs = cells(d, 36, 78, list('parlamento'), cw=26, h=24, size=12, gap=4)
    box(d, 36, 126, 296, 34, ['convolutions of several widths, maximum over positions'], fill=pk.tint(VIOLET, 0.16, WHITE), size=10.5)
    for cx, _, _ in cs:
        d.line(cx, 102, cx, 126, MUTED, 0.9)
    # syllables
    pk.label(d, 36, 196, 'Syl-Concat: syllables', 12, FG, role='sans-m')
    ss = cells(d, 36, 206, ['par', 'la', 'men', 'to'], cw=62, h=24, size=12, gap=6, fill=pk.tint(ORANGE, 0.25, WHITE))
    box(d, 36, 254, 296, 34, ['syllable vectors written side by side, padded with zeros'], fill=pk.tint(ORANGE, 0.16, WHITE), size=10.5)
    for cx, _, _ in ss:
        d.line(cx, 230, cx, 254, MUTED, 0.9)
    # both lead to the same upper part
    d.polyline([(332, 143), (392, 143), (392, 329)], stroke=VIOLET, width=1.3)
    pk.arrow(d, [(392, 329), (334, 329)], VIOLET, 1.3, 6)
    d.polyline([(332, 271), (366, 271), (366, 341)], stroke=ORANGE, width=1.3)
    pk.arrow(d, [(366, 341), (334, 341)], ORANGE, 1.3, 6)
    box(d, 96, 320, 236, 30, ['two highway layers: the word vector'], size=10.5)
    pk.arrow(d, [(214, 350), (214, 366)], FG, 1.3, 6)
    box(d, 96, 368, 236, 30, ['word-level LSTM, two layers'], size=10.5)
    pk.arrow(d, [(214, 398), (214, 414)], FG, 1.3, 6)
    box(d, 96, 416, 236, 30, ['probabilities of the next word'], size=10.5)
    pk.label(d, 36, 476, 'Example word from the paper’s Spanish sentence,', 11, MUTED)
    pk.label(d, 36, 491, 'el par-la-men-to a-po-yó la en-mien-da; syllables come from', 11, MUTED)
    pk.label(d, 36, 506, 'a hyphenation algorithm. The paper tried seven ways to combine', 11, MUTED)
    pk.label(d, 36, 521, 'syllable vectors; concatenation was the best.', 11, MUTED)
    # ---- right
    pk.panel(d, 448, 16, 434, 528)
    pk.eyebrow(d, 466, 40, 'Syl-Concat measured against Char-CNN')
    x = 466
    x += pk.swatch_box(d, x, 64, pk.tint(TEAL, 0.5, WHITE))
    pk.label(d, x, 64, 'small data, 1M tokens', 11, MUTED)
    x += 132
    x += pk.swatch_box(d, x, 64, TEAL)
    pk.label(d, x, 64, 'large data, 17M–57M tokens', 11, MUTED)
    ax = pk.Axes(d, 520, 104, 340, 150, (-0.6, 5.6), (0, 20))
    ax.yticks([0, 5, 10, 15, 20], ['0', '+5 %', '+10 %', '+15 %', '+20 %'], size=10.5)
    pk.label(d, 466, 94, 'perplexity: higher by', 11.5, FG, role='sans-m')
    bx = pk.Axes(d, 520, 318, 340, 150, (-0.6, 5.6), (0, 2.4))
    bx.yticks([0, 1, 2], ['0', '1×', '2×'], size=10.5)
    bx.hline(1, FG, 1.0, dash='4 3')
    pk.label(d, 466, 308, 'training speed: faster by a factor of', 11.5, FG, role='sans-m')
    for i, lang in enumerate(LANGS):
        for j, key in enumerate(('S', 'L')):
            col = pk.tint(TEAL, 0.5, WHITE) if key == 'S' else TEAL
            x0, x1 = i - 0.36 + 0.38 * j, i - 0.36 + 0.38 * j + 0.34
            ax.bar(x0, x1, 0, ppl[key][i], col)
            bx.bar(x0, x1, 0, spd[key][i], col)
            pk.mono(d, float(ax.X((x0 + x1) / 2)), float(ax.Y(ppl[key][i])) - 4, f'{ppl[key][i]:.0f}' if ppl[key][i] >= 9.5 else f'{ppl[key][i]:.1f}', 8.5, FG, 'middle')
            pk.mono(d, float(bx.X((x0 + x1) / 2)), float(bx.Y(spd[key][i])) - 4, f'{spd[key][i]:.1f}', 8.5, FG, 'middle')
        pk.label(d, float(ax.X(i)), 104 + 150 + 16, lang, 11, MUTED, 'middle')
        pk.label(d, float(bx.X(i)), 318 + 150 + 16, lang, 11, MUTED, 'middle')
    pk.label(d, 466, 510, 'Slightly worse on small data, clearly worse on large data, but faster', 11, MUTED)
    pk.label(d, 466, 525, 'to train and with 18–33 % fewer parameters.', 11, MUTED)
    return d, dict(ppl=ppl, spd=spd)


def fig_syl_ptb():
    d = pk.new(460, 372, 'Eleven models of equal size on Penn Treebank',
               'A dot for the test perplexity of each of eleven models with about five million parameters, from '
               'Syl-Concat at 83.7 to Char-CNN at 92.3; the word-level LSTM is at 88.0.')
    pk.panel(d, 14, 14, 432, 344)
    pk.label(d, 30, 40, 'Pre-selection on Penn Treebank: test perplexity of every model', 11.5, FG)
    pk.label(d, 30, 56, 'at a budget of about five million parameters.', 11.5, FG)
    ax = pk.Axes(d, 118, 74, 290, 240, (82, 94), (-0.6, len(SYL_PTB) - 0.4))
    ax.xticks([82, 84, 86, 88, 90, 92, 94], size=10.5)
    for t in (82, 84, 86, 88, 90, 92, 94):
        ax.vline(t, RULE, 0.7)
    for r, (name, v) in enumerate(SYL_PTB):
        yy = len(SYL_PTB) - 1 - r
        col = ORANGE if name.startswith('Syl') else VIOLET if name == 'Char-CNN' else FG
        ax.dots([v], [yy], 4.2, col)
        pk.label(d, 110, float(ax.Y(yy)) + 4, name, 11, FG, 'end', role='sans-m' if name in ('Syl-Concat', 'Char-CNN', 'LSTM-Word') else 'sans')
        pk.mono(d, float(ax.X(v)) + 9, float(ax.Y(yy)) + 3.6, f'{v:.1f}', 10, col)
    x = 30
    for label, col in (('syllable models', ORANGE), ('character model', VIOLET), ('word model', FG)):
        x += pk.swatch_dot(d, x, 344, col)
        pk.label(d, x, 344, label, 11, MUTED)
        x += pk.text_width('sans', label, 11) + 16
    return d


def make_syl():
    d, info = fig_syl_hero()
    pk.save(d, FOLDER, 'syllable-aware-language-models')
    pk.save(fig_syl_ptb(), FOLDER, 'syllable-aware-language-models-ptb')
    print('  perplexity higher by %:', {k: [round(v, 1) for v in vals] for k, vals in info['ppl'].items()})
    print('  speed factor:', {k: [round(v, 2) for v in vals] for k, vals in info['spd'].items()})


# ==========================================================================
# reusing-subword-weights
# ==========================================================================
VARIANTS = ['no reuse', 'RE', 'RW', 'RE + RW']
REUSE = {   # Table 2: (size in millions, test perplexity) for PTB small and PTB medium
    'small': {'Word': (4.7, 88.1), 'Word, tied': (2.7, 86.6),
              'CharCNN': [(3.3, 97.5), (3.3, 99.1), (2.2, 93.5), (2.2, 91.0)],
              'SylConcat': [(1.7, 96.9), (1.4, 87.4), (1.6, 99.9), (1.2, 88.4)],
              'MorphSum': [(2.4, 89.0), (1.6, 85.5), (2.2, 89.6), (1.5, 85.1)]},
    'medium': {'Word': (19.8, 79.8), 'Word, tied': (13.3, 74.5),
               'CharCNN': [(18.5, 89.2), (18.5, 82.9), (13.6, 103.2), (13.6, 79.9)],
               'SylConcat': [(17.7, 90.5), (16.6, 75.7), (15.2, 96.2), (12.7, 76.2)],
               'MorphSum': [(14.5, 82.4), (12.3, 74.1), (12.8, 81.0), (10.7, 72.2)]},
}
NONENG = {'FR': (218, 188), 'ES': (205, 171), 'DE': (305, 246), 'CS': (514, 371), 'RU': (364, 237)}   # Table 6, small data
FAMILY = {'CharCNN': VIOLET, 'SylConcat': TEAL, 'MorphSum': ORANGE}


def fig_reuse_hero():
    for size in REUSE:
        ms = REUSE[size]['MorphSum']
        assert ms[3][1] == min(p for _, p in ms) and ms[3][1] < REUSE[size]['Word, tied'][1]
        assert all(REUSE[size][f][2][1] > REUSE[size][f][3][1] for f in FAMILY)       # tying the upper layer alone is worse
    d = pk.new(900, 560, 'Tying the output of a subword-aware language model to its input',
               'Left: a subword-aware language model. Subword vectors and an embedding model turn the previous word '
               'into a vector for an LSTM; at the output every candidate word gets a vector from its subwords in '
               'the same way. Dashed links mark the two possible ties: of the subword vectors and of the embedding '
               'model. Right: test perplexity on Penn Treebank for three models under the four tying variants.')
    pk.panel(d, 18, 16, 430, 528)
    pk.eyebrow(d, 36, 40, 'Where weights can be reused')
    pk.label(d, 36, 64, 'The same kind of model makes word vectors at the input and at the output.', 11.5, MUTED)
    # input stack (left), output stack (right)
    lx, rx, bw = 44, 268, 162
    box(d, lx, 404, bw, 40, ['subword vectors', 'at the input'], fill=pk.tint(ORANGE, 0.22, WHITE), size=10.5)
    box(d, rx, 404, bw, 40, ['subword vectors', 'at the output'], fill=pk.tint(ORANGE, 0.22, WHITE), size=10.5)
    box(d, lx, 324, bw, 44, ['embedding model:', 'combine, highway layers'], fill=pk.tint(TEAL, 0.2, WHITE), size=10.5)
    box(d, rx, 324, bw, 44, ['embedding model', 'for every candidate word'], fill=pk.tint(TEAL, 0.2, WHITE), size=10.5)
    box(d, lx, 252, bw, 36, ['vector of the previous word'], size=10.5)
    box(d, rx, 252, bw, 36, ['vectors of all words'], size=10.5)
    box(d, lx, 168, bw, 48, ['LSTM, two layers:', 'state after the context'], size=10.5)
    box(d, rx, 168, bw, 48, ['compare with the state:', 'softmax'], size=10.5)
    box(d, rx, 96, bw, 36, ['probability of the next word'], size=10.5)
    for x in (lx + bw / 2, rx + bw / 2):
        pk.arrow(d, [(x, 404), (x, 370)], FG, 1.3, 6)
        pk.arrow(d, [(x, 324), (x, 290)], FG, 1.3, 6)
        pk.arrow(d, [(x, 252), (x, 218)], FG, 1.3, 6)
    pk.arrow(d, [(lx + bw, 192), (rx - 2, 192)], FG, 1.3, 6)
    pk.arrow(d, [(rx + bw / 2, 168), (rx + bw / 2, 134)], FG, 1.3, 6)
    for y, name, col in ((424, 'RE', ORANGE), (346, 'RW', TEAL)):
        d.line(lx + bw + 3, y, rx - 3, y, col, 1.6, dash='5 3')
        d.rect((lx + bw + rx) / 2 - 17, y - 10, 34, 20, fill=BG, stroke=col, width=1.2, rx=10)
        pk.label(d, (lx + bw + rx) / 2, y + 4, name, 11, col, 'middle', role='sans-m')
    pk.label(d, 44, 110, 'a subword is a character,', 11, MUTED)
    pk.label(d, 44, 125, 'a syllable or a morpheme', 11, MUTED)
    for k, t in enumerate(('RE reuses the subword vectors, RW the weights of the',
                           'embedding model. The paper’s rule of thumb: tie layers',
                           'from the bottom up, never an upper layer alone.')):
        pk.label(d, 36, 482 + 16 * k, t, 11.5, FG)
    # ---- right
    pk.panel(d, 462, 16, 420, 528)
    pk.eyebrow(d, 480, 40, 'Test perplexity on Penn Treebank')
    x = 480
    for name, col in FAMILY.items():
        x += pk.swatch_line(d, x, 64, col, 2.0)
        pk.label(d, x, 64, name, 11, MUTED)
        x += pk.text_width('sans', name, 11) + 14
    pk.label(d, 864, 64, 'lower is better', 11, MUTED, 'end')
    for k, size in enumerate(('small', 'medium')):
        py = 96 + k * 222
        blk = REUSE[size]
        lo, hi = (82, 102) if size == 'small' else (70, 106)
        ax = pk.Axes(d, 524, py + 22, 250, 150, (-0.4, 3.4), (lo, hi))
        ticks = list(range(lo + 3 if size == 'small' else lo, hi + 1, 5 if size == 'small' else 10))
        ax.yticks(ticks, [str(t) for t in ticks], size=10.5)
        pk.label(d, 480, py + 12, f'{size} models', 11.5, FG, role='sans-m')
        for name, dash in (('Word', None), ('Word, tied', '4 3')):
            v = blk[name][1]
            ax.hline(v, FG, 1.0, dash=dash)
            pk.label(d, 780, float(ax.Y(v)) + (-4 if name == 'Word' else 12), f'{name}: {v}', 10, FG)
        for fam, col in FAMILY.items():
            vals = [p for _, p in blk[fam]]
            ax.line(range(4), vals, col, 1.8)
            ax.dots(range(4), vals, 3.6, col)
        for i, v in enumerate(VARIANTS):
            pk.label(d, float(ax.X(i)), py + 22 + 150 + 16, v, 10.5, MUTED, 'middle')
    return d


def fig_reuse_langs():
    d = pk.new(460, 330, 'Word-level model against the best morpheme-aware model on five languages',
               'For French, Spanish, German, Czech and Russian, the test perplexity of the word-level model with '
               'tied embeddings and of the morpheme-aware model with both ties; the latter is lower in every '
               'language, by 30 to 143 points.')
    pk.panel(d, 14, 14, 432, 302)
    pk.label(d, 30, 40, 'Beyond English: small data sets of one million tokens, small models.', 11.5, FG)
    ax = pk.Axes(d, 70, 62, 350, 190, (100, 550), (-0.6, 4.6))
    ax.xticks([200, 300, 400, 500], size=10.5)
    for t in (200, 300, 400, 500):
        ax.vline(t, RULE, 0.7)
    for r, (lang, (w, m)) in enumerate(NONENG.items()):
        yy = 4 - r
        d.line(float(ax.X(m)), float(ax.Y(yy)), float(ax.X(w)), float(ax.Y(yy)), MUTED, 1.4)
        ax.dots([w], [yy], 4.2, FG)
        ax.dots([m], [yy], 4.6, ORANGE)
        pk.label(d, 60, float(ax.Y(yy)) + 4, lang, 11.5, FG, 'end', role='sans-m')
        pk.mono(d, float(ax.X(m)) - 9, float(ax.Y(yy)) + 3.6, str(m), 10, ORANGE, 'end')
        pk.mono(d, float(ax.X(w)) + 9, float(ax.Y(yy)) + 3.6, str(w), 10, FG)
    pk.label(d, 245, 282, 'test perplexity', 11, MUTED, 'middle')
    x = 30
    x += pk.swatch_dot(d, x, 304, FG)
    pk.label(d, x, 304, 'Word, embeddings tied', 11, MUTED)
    x += 150
    x += pk.swatch_dot(d, x, 304, ORANGE)
    pk.label(d, x, 304, 'MorphSum with RE and RW', 11, MUTED)
    return d


def make_reuse():
    pk.save(fig_reuse_hero(), FOLDER, 'reusing-subword-weights')
    pk.save(fig_reuse_langs(), FOLDER, 'reusing-subword-weights-languages')
    print('  non-English gains:', {k: w - m for k, (w, m) in NONENG.items()})


# ==========================================================================
# regularizing-scrn
# ==========================================================================
SCRN_ROWS = [   # (label, LSTM with naive dropout, LSTM with variational dropout and tying, SCRN with naive dropout and tying)
    ('PTB, small', 97.6, 85.1, 94.1), ('PTB, medium', 85.4, 73.9, 86.1),
    ('WikiText-2, small', 116.8, 100.5, 112.0), ('WikiText-2, medium', 96.2, 87.7, 98.5),
    ('French', 222, 205, 199), ('Spanish', 200, 193, 179), ('German', 286, 277, 258), ('Czech', 493, 488, 420),
    ('Russian', 357, 351, 306)]   # Tables 4 and 6
ALPHAS = [0.85, 0.88, 0.90, 0.95, 0.97, 0.99]
SCRN_ALPHA = {   # Table 7
    'PTB': [88.0, 87.5, 86.1, 87.2, 86.0, 92.4], 'WikiText-2': [101.1, 99.5, 98.5, 97.8, 96.5, 100.0],
    'French': [205, 198, 199, 197, 199, 213], 'Spanish': [184, 183, 179, 179, 180, 190],
    'German': [264, 262, 258, 260, 261, 287], 'Czech': [439, 422, 420, 425, 437, 479], 'Russian': [313, 309, 306, 307, 313, 326]}


def fig_scrn_hero():
    rel = [(name, v / a, s / a) for name, a, v, s in SCRN_ROWS]
    assert all(s < v for name, v, s in rel[4:]) and all(v < s for name, v, s in rel[:4])
    d = pk.new(900, 560, 'The SCRN cell and its perplexity against the LSTM',
               'Left: the cell of the structurally constrained recurrent network, with a slowly changing context '
               'state and a fast hidden state, and a chart of how the context state weighs earlier words. Right: '
               'perplexities of a regularised SCRN and of a strongly regularised LSTM relative to an LSTM with '
               'plain dropout, on four English settings and five other languages.')
    pk.panel(d, 18, 16, 420, 528)
    pk.eyebrow(d, 36, 40, 'The cell: two states, no gates')
    pk.label(d, 36, 64, 'A slowly changing context state beside an ordinary recurrent layer.', 11.5, MUTED)
    cx = 228
    box(d, 168, 250, 120, 30, ['word at time t'], size=10.5)
    box(d, 60, 168, 150, 42, ['slow context state', 'keeps α of itself'], fill=pk.tint(TEAL, 0.22, WHITE), size=10.5)
    box(d, 246, 168, 150, 42, ['fast hidden state', 'sigmoid layer'], fill=pk.tint(ORANGE, 0.22, WHITE), size=10.5)
    box(d, 168, 84, 120, 30, ['next word'], size=10.5)
    pk.arrow(d, [(200, 250), (150, 212)], FG, 1.3, 6)
    pk.arrow(d, [(256, 250), (306, 212)], FG, 1.3, 6)
    pk.arrow(d, [(210, 189), (244, 189)], FG, 1.3, 6)
    pk.arrow(d, [(150, 168), (200, 116)], FG, 1.3, 6)
    pk.arrow(d, [(306, 168), (256, 116)], FG, 1.3, 6)
    for x0, col in ((60, TEAL), (396, ORANGE)):
        sgn = -1 if x0 == 60 else 1
        d.path(f'M{x0} {180} C{x0 + 26 * sgn} {172} {x0 + 26 * sgn} {206} {x0 + 2 * sgn} {198}', stroke=col, width=1.5)
        pk._head(d, x0 + 2 * sgn, 198, math.atan2(-8, -24 * sgn), col, 1.5, 5.5)
    w = pm.draw(d, 36, 312, r's_t = (1 - \alpha)\, x_t B + \alpha\, s_{t-1}', 12.5, TEAL)
    pm.draw(d, 232, 312, r'h_t = \sigma(x_t A + s_t P + h_{t-1} R)', 12.5, ORANGE)
    pk.label(d, 36, 346, 'Weight of the word seen k steps ago in the context state', 11.5, FG, role='sans-m')
    ax = pk.Axes(d, 76, 360, 330, 120, (0, 60), (0, 0.16))
    ax.yticks([0, 0.05, 0.10, 0.15], ['0', '0.05', '0.10', '0.15'], size=10)
    ax.xticks([0, 20, 40, 60], size=10)
    k = np.arange(0, 61)
    for a, col in ((0.85, VIOLET), (0.95, TEAL), (0.99, GOLD)):
        ax.line(k, (1 - a) * a ** k, col, 1.8)
    ax.math(6, 0.15 * 0.85 ** 6, r'\alpha = 0.85', 11.5, VIOLET, dx=6, dy=-4)
    ax.math(22, 0.05 * 0.95 ** 22, r'\alpha = 0.95', 11.5, TEAL, dx=6, dy=-8)
    ax.math(46, 0.01 * 0.99 ** 46, r'\alpha = 0.99', 11.5, GOLD, dx=0, dy=-8)
    pk.label(d, 241, 516, 'k, steps back', 11, MUTED, 'middle')
    # ---- right
    pk.panel(d, 452, 16, 430, 528)
    pk.eyebrow(d, 470, 40, 'Perplexity relative to an LSTM with plain dropout')
    x = 470
    x += pk.swatch_dot(d, x, 64, ORANGE)
    pk.label(d, x, 64, 'SCRN, dropout and tied weights', 11, MUTED)
    x += 196
    x += pk.swatch_dot(d, x, 64, TEAL)
    pk.label(d, x, 64, 'LSTM, variational dropout, tied', 11, MUTED)
    ax = pk.Axes(d, 606, 92, 250, 392, (0.82, 1.06), (-0.7, 9.7), fill=BG)
    ticks = [0.85, 0.90, 0.95, 1.00, 1.05]
    ax.xticks(ticks, ['−15 %', '−10 %', '−5 %', 'same', '+5 %'], size=10)
    for t in ticks:
        ax.vline(t, FG if t == 1 else RULE, 1.0 if t == 1 else 0.7)
    for r, (name, v, s) in enumerate(rel):
        yy = 9 - r - (0.7 if r >= 4 else 0)
        d.line(float(ax.X(min(v, s))), float(ax.Y(yy)), float(ax.X(max(v, s))), float(ax.Y(yy)), MUTED, 1.2)
        ax.dots([v], [yy], 4.2, TEAL)
        ax.dots([s], [yy], 4.6, ORANGE)
        pk.label(d, 596, float(ax.Y(yy)) + 4, name, 11, FG, 'end')
    pk.label(d, 470, float(ax.Y(9)) - 18, 'English', 10.5, MUTED, role='sans-m')
    pk.label(d, 470, float(ax.Y(4.3)) - 18, 'one million tokens each', 10.5, MUTED, role='sans-m')
    pk.label(d, 470, 524, 'Left of the line is better than the LSTM with plain dropout.', 11, MUTED)
    return d, rel


def fig_scrn_alpha():
    d = pk.new(460, 330, 'Perplexity of the regularised SCRN as a function of alpha',
               'Seven lines, one per data set, of perplexity relative to its best value against the context '
               'parameter alpha from 0.85 to 0.99. The lines are flat within a few per cent up to 0.97 and rise '
               'by four to fourteen per cent at 0.99.')
    pk.panel(d, 14, 14, 432, 302)
    pk.label(d, 30, 40, 'How much memory? Perplexity against α, relative to the best α', 11.5, FG)
    pk.label(d, 30, 56, 'for each data set.', 11.5, FG)
    ax = pk.Axes(d, 74, 76, 300, 180, (-0.3, 5.3), (0.99, 1.15))
    ax.yticks([1.0, 1.05, 1.10, 1.15], ['best', '+5 %', '+10 %', '+15 %'], size=10.5)
    for i, a in enumerate(ALPHAS):
        pk.mono(d, float(ax.X(i)), 76 + 180 + 16, f'{a:.2f}', 10.5, MUTED, 'middle')
    cols = [FG, MUTED, ORANGE, GOLD, TEAL, MAGENTA, VIOLET]
    worst = 0.0
    for (name, vals), col in zip(SCRN_ALPHA.items(), cols):
        v = np.array(vals) / min(vals)
        worst = max(worst, float(v[:5].max()))
        ax.line(range(6), v, col, 1.6)
        ax.dots(range(6), v, 2.6, col)
    labels = sorted(((np.array(v)[-1] / min(v), n, c) for (n, v), c in zip(SCRN_ALPHA.items(), cols)), reverse=True)
    y = None
    for val, name, col in labels:
        yy = float(ax.Y(val)) + 4
        y = yy if y is None or yy - y >= 12 else y + 12
        pk.label(d, 382, y, name, 10.5, col)
    pk.label(d, 224, 292, 'α', 12, MUTED, 'middle')
    assert worst < 1.05
    return d


def make_scrn():
    d, rel = fig_scrn_hero()
    pk.save(d, FOLDER, 'regularizing-scrn')
    pk.save(fig_scrn_alpha(), FOLDER, 'regularizing-scrn-alpha')
    print('  relative perplexities (LSTM VD+WT, SCRN):', [(n, round(v, 3), round(s, 3)) for n, v, s in rel])


# ==========================================================================
# context-and-word-vectors
# ==========================================================================
def fig_ctx_hero():
    rng = np.random.default_rng(20261223)
    d = pk.new(900, 500, 'Context vectors as reflections of word vectors',
               'Left: word vectors in the plane and their context vectors, each the mirror image of its word vector '
               'in the horizontal axis. Right: for random word vectors in 300 dimensions and a matrix that flips a '
               'fraction of the coordinates, the normalised trace of the resulting matrix of inner products '
               'against that fraction: a straight line that crosses zero when half the coordinates are flipped.')
    pk.panel(d, 18, 16, 424, 468)
    pk.eyebrow(d, 36, 40, 'In two dimensions')
    pk.label(d, 36, 64, 'Every context vector is its word vector with one coordinate flipped.', 11.5, MUTED)
    cx, cy, sc = 230, 258, 86
    d.line(cx - 180, cy, cx + 180, cy, FG, 1.2)
    d.line(cx, cy - 160, cx, cy + 160, RULE, 1.0)
    pts = rng.normal(0, 0.72, size=(60, 2))
    pts = pts[(np.abs(pts[:, 1]) > 0.25) & (np.abs(pts[:, 1]) < 1.45) & (np.abs(pts[:, 0]) < 1.8)][:16]
    pts = pts[np.argsort(-pts[:, 0])]                    # the right-most pair carries the labels
    for i, (x, y) in enumerate(pts):
        wx, wy = cx + sc * x, cy - sc * y
        c_y = cy + sc * y
        d.line(wx, wy, wx, c_y, RULE if i >= 4 else MUTED, 0.9, dash='2 3')
        d.circle(wx, wy, 4.2, fill=TEAL)
        d.circle(wx, c_y, 4.2, fill=WHITE, stroke=ORANGE, width=1.8)
    x, y = pts[0]
    pm.draw(d, cx + sc * x + 9, cy - sc * y + 4, r'w_i', 13, TEAL)
    pm.draw(d, cx + sc * x + 9, cy + sc * y + 4, r'c_i = Q w_i', 13, ORANGE)
    pk.label(d, cx - 176, cy - 8, 'mirror', 10.5, MUTED)
    xk = 36
    xk += pk.swatch_dot(d, xk, 452, TEAL)
    pk.label(d, xk, 452, 'word vectors', 11, MUTED)
    xk += 92
    d.circle(xk + 4, 448, 3.8, fill=WHITE, stroke=ORANGE, width=1.8)
    pk.label(d, xk + 14, 452, 'context vectors', 11, MUTED)
    w = pm.draw(d, 300, 452, r'Q = \mathrm{diag}(1, -1)', 12.5, FG)
    # ---- right: the trace argument on random vectors
    pk.panel(d, 456, 16, 426, 468)
    pk.eyebrow(d, 474, 40, 'Why half of the dimensions')
    pk.label(d, 474, 64, 'The word–word PMI matrix has entries close to the inner products of', 11.5, MUTED)
    pk.label(d, 474, 80, 'word and context vectors, and its trace is close to zero.', 11.5, MUTED)
    n, dim = 2000, 300
    W = rng.normal(0, 1 / math.sqrt(dim), size=(n, dim))
    sq = (W ** 2).sum(axis=0)
    fr = np.arange(0, dim + 1, 15)
    tr = np.array([(sq[l:].sum() - sq[:l].sum()) / sq.sum() for l in fr])       # first l coordinates flipped
    assert np.abs(tr - (1 - 2 * fr / dim)).max() < 0.02
    ax = pk.Axes(d, 536, 112, 316, 250, (0, 1), (-1.1, 1.1))
    ax.yticks([-1, -0.5, 0, 0.5, 1], ['−1', '−0.5', '0', '0.5', '1'], size=10.5)
    ax.xticks([0, 0.25, 0.5, 0.75, 1], ['0', '¼', '½', '¾', '1'], size=10.5)
    ax.hline(0, FG, 1.0)
    ax.vline(0.5, ORANGE, 1.2, dash='4 3')
    ax.line(fr / dim, tr, TEAL, 1.6)
    ax.dots(fr / dim, tr, 3.0, TEAL)
    ax.text(0.5, -1.1, 'trace zero: half flipped', 11, ORANGE, 'start', dx=8, dy=-10, role='sans-m')
    pk.label(d, 694, 400, 'fraction of coordinates that Q flips', 11, MUTED, 'middle')
    pk.vlabel(d, 488, 316, 'trace of the matrix, normalised', 11, MUTED)
    pk.label(d, 474, 436, f'Computed for {n} random vectors in {dim} dimensions: the trace of the matrix', 11, MUTED)
    pk.label(d, 474, 452, 'of inner products of word and context vectors vanishes only when', 11, MUTED)
    pk.label(d, 474, 468, 'Q flips half of the coordinates.', 11, MUTED)
    return d, dict(n=n, dim=dim)


def fig_ctx_tying():
    rng = np.random.default_rng(7)
    d = pk.new(460, 300, 'Weight tying for skip-gram with negative sampling',
               'A word vector of ten numbers, a fixed vector of ten signs, and their coordinate-wise product, the '
               'context vector, in which the numbers under a minus sign have changed sign.')
    pk.panel(d, 14, 14, 432, 272)
    pk.label(d, 30, 40, 'Weight tying that respects the reflection: one fixed random sign', 11.5, FG)
    pk.label(d, 30, 56, 'per coordinate, shared by all words. Only word vectors are trained.', 11.5, FG)
    w = np.round(rng.normal(0, 0.6, 10), 1)
    w[w == 0] = 0.3
    q = np.array([1, -1, -1, 1, -1, 1, 1, -1, 1, -1])
    c = w * q
    x0, cw = 118, 31
    rows = [('word vector', w, None, 96), ('signs', q, None, 148), ('context vector', c, None, 200)]
    for name, vals, _, y in rows:
        pk.label(d, 108, y + 16, name, 11, FG, 'end', role='sans-m')
        for i, v in enumerate(vals):
            if name == 'signs':
                fill = pk.tint(ORANGE, 0.3, WHITE) if v < 0 else WHITE
                text = '−' if v < 0 else '+'
            else:
                fill = pk.tint(TEAL, 0.22, WHITE) if (name == 'word vector' or q[i] > 0) else pk.tint(ORANGE, 0.3, WHITE)
                text = pk.minus(float(v), '{:.1f}')
            d.rect(x0 + i * cw, y, cw - 3, 24, fill=fill, stroke=FG, width=0.9, rx=3)
            pk.mono(d, x0 + i * cw + (cw - 3) / 2, y + 16, text, 10, FG, 'middle')
    pm.draw(d, 30, 250, r'c_i = q \odot w_i', 13, FG)
    pk.label(d, 130, 250, 'halves the number of parameters of the model', 11, MUTED)
    assert (q == -1).sum() == 5
    return d


def make_ctx():
    d, info = fig_ctx_hero()
    pk.save(d, FOLDER, 'context-and-word-vectors')
    pk.save(fig_ctx_tying(), FOLDER, 'context-and-word-vectors-tying')
    print('  synthetic check', info)


MAKERS = {'patterns-versus-characters': make_pvc, 'syllable-aware-language-models': make_syl,
          'reusing-subword-weights': make_reuse, 'regularizing-scrn': make_scrn, 'context-and-word-vectors': make_ctx}

if __name__ == '__main__':
    pk.run(MAKERS)
