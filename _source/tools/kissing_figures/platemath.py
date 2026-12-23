"""A small formula typesetter for capdraw.Doc (figure-plate SVGs).

Development tool, not part of the site build. It parses a LaTeX-like subset and
writes one <text> element whose <tspan> runs use the fonts that capdraw embeds:

- PlateSerif italic (STIX Two Text) for Latin variables and Greek letters,
- PlateSerif upright for digits, delimiters and \\mathrm{...},
- PlateMath (STIXGeneral) for operators, arrows and blackboard letters,
- PlateSans (IBM Plex Sans) for \\text{...} and \\mathsf{...}.

Widths are measured from the font files, so callers can centre formulas and
size boxes around them. Every emitted <text> uses text-anchor="start";
sub- and superscripts are placed with relative dy so the line stays one
text chunk.

Supported: letters, digits, _ and ^ (nested), {groups}, \\text{}, \\mathrm{},
\\mathsf{}, \\mathbb{F}, Greek letters, the operators in SYMBOLS, spacing
commands (\\, \\; \\quad \\enspace), \\sample (a left arrow with a small $),
\\frac{a}{b}, \\bmod, \\pmod{p}, the accents \\tilde{}, \\hat{} and \\bar{}, \\sqrt{},
\\mathcal{}, operator names such as \\cos and \\log, and \\col{#rrggbb}{...} for coloured parts.
\\big and \\left/\\right are accepted and ignored (delimiters keep their size).
"""
from __future__ import annotations

from html import escape

import capdraw as cd

GREEK = {
    'alpha': 'α', 'beta': 'β', 'gamma': 'γ', 'delta': 'δ', 'epsilon': 'ε',
    'kappa': 'κ', 'nu': 'ν', 'pi': 'π', 'sigma': 'σ', 'tau': 'τ', 'omega': 'ω',
    'phi': 'ϕ', 'varphi': 'φ', 'ell': 'ℓ', 'theta': 'θ', 'mu': 'μ', 'lambda': 'λ', 'rho': 'ρ',
    'xi': 'ξ', 'eta': 'η', 'zeta': 'ζ', 'chi': 'χ', 'psi': 'ψ', 'varepsilon': 'ε',
}
SYMBOLS = {
    'in': '∈', 'le': '≤', 'leq': '≤', 'ge': '≥', 'geq': '≥', 'approx': '≈',
    'equiv': '≡', 'leftarrow': '←', 'to': '→', 'mapsto': '↦', 'sim': '∼',
    'times': '×', 'otimes': '⊗', 'ldots': '…', 'dots': '…', 'cdot': '·',
    'sum': '∑', 'prod': '∏', 'lfloor': '⌊', 'rfloor': '⌋', 'iff': '⟺',
    'pm': '±', 'neq': '≠', 'mid': '|', '{': '{', '}': '}', 'minus': '−',
    'cap': '∩', 'oplus': '⊕', 'odot': '⊙', 'asymp': '≍', '|': '‖', 'lVert': '‖', 'rVert': '‖', 'infty': '∞',
    'top': '⊤', 'perp': '⊥', 'parallel': '∥', 'langle': '⟨', 'rangle': '⟩', 'propto': '∝',
    'wedge': '∧', 'vee': '∨', 'neg': '¬', 'subseteq': '⊆', 'subset': '⊂', 'supseteq': '⊇', 'cup': '∪',
    'emptyset': '∅', 'forall': '∀', 'exists': '∃', 'Rightarrow': '⇒', 'downarrow': '↓', 'uparrow': '↑',
    'rightarrow': '→', 'leftrightarrow': '↔', 'circ': '∘', 'ast': '∗', 'star': '⋆', 'setminus': '∖',
    'll': '≪', 'gg': '≫', 'lesssim': '≲', 'nabla': '∇', 'partial': '∂', 'int': '∫', 'cdots': '⋯', 'ne': '≠',
    'notin': '∉', 'ni': '∋', 'succ': '≻', 'prec': '≺', 'succeq': '⪰', 'preceq': '⪯', 'sqcup': '⊔', 'sqcap': '⊓',
    'bot': '⊥', 'bullet': '•', 'prime': '′', 'ngeq': '≱', 'nrightarrow': '↛', 'hookrightarrow': '↪',
}
UPGREEK = {'Sigma': 'Σ', 'Lambda': 'Λ', 'Theta': 'Θ', 'Omega': 'Ω', 'Gamma': 'Γ', 'Delta': 'Δ',
           'Pi': 'Π', 'Phi': 'Φ', 'Psi': 'Ψ'}
CALLIGRAPHIC = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ',
                        '𝒜ℬ𝒞𝒟ℰℱ𝒢ℋℐ𝒥𝒦ℒℳ𝒩𝒪𝒫𝒬ℛ𝒮𝒯𝒰𝒱𝒲𝒳𝒴𝒵'))
BLACKBOARD = {'F': '𝔽', 'Z': 'ℤ', 'R': 'ℝ', 'N': 'ℕ', 'P': 'ℙ', 'E': '𝔼', 'Q': 'ℚ'}
REL = set('=<>') | set('∈≤≥≈≡←→↦∼⟺≠∝⊆⊂⊇⇒↔≪≫≲∉∋≻≺⪰⪯↓↑≱↛↪≍')
BIN = set('+−×⊗·±∩⊕∧∨∪∘∗⋆∖⊔⊓⊙')
OPEN = set('([{⌊⟨')
CLOSE = set(')]}⌋⟩')
PUNCT = set(',;')
BIGOP = set('∑∏∫')
FUNCS = {'cos', 'sin', 'exp', 'log', 'min', 'max', 'arg', 'dim', 'span', 'tr', 'sup', 'inf', 'Pr', 'ln', 'gcd',
         'det', 'lim', 'tanh', 'rank'}   # upright operator names

SCRIPT = 0.72          # script size relative to its parent
SUB_SHIFT = 0.24       # em of the parent, downwards
SUP_SHIFT = 0.40       # em of the parent, upwards
SUP_WITH_SUB = 0.44
SUB_WITH_SUP = 0.27
THIN, MED, THICK = 3 / 18, 4 / 18, 5 / 18

# --------------------------------------------------------------------------
# Font metrics
# --------------------------------------------------------------------------
_METRICS = {}


def _metrics(role):
    if role not in _METRICS:
        from fontTools.ttLib import TTFont
        font = TTFont(str(cd._font_path(role)))
        _METRICS[role] = (font.getBestCmap(), font['hmtx'].metrics, font['head'].unitsPerEm)
    return _METRICS[role]


def glyph_bounds(role, ch):
    """(yMin, yMax) of the glyph for ch, in em ((0, 0) for a glyph without outline)."""
    from fontTools.ttLib import TTFont
    r = role if covers(role, ch) else 'math'
    key = ('glyf', r)
    if key not in _METRICS:
        _METRICS[key] = TTFont(str(cd._font_path(r)))
    font = _METRICS[key]
    g = font['glyf'][font.getBestCmap()[ord(ch)]]
    upm = font['head'].unitsPerEm
    return (getattr(g, 'yMin', 0) or 0) / upm, (getattr(g, 'yMax', 0) or 0) / upm


def glyph_top(role, ch):
    return glyph_bounds(role, ch)[1]


def _first_chars(nodes):
    """The first ('chars', ...) node inside nodes, looking through groups and scripts."""
    for node in nodes:
        if node[0] == 'chars' and node[2]:
            return node
        if node[0] in ('group', 'tilde', 'sqrt', 'overline'):
            found = _first_chars(node[1])
            if found:
                return found
        if node[0] == 'accent':
            found = _first_chars(node[2])
            if found:
                return found
        if node[0] == 'script':
            found = _first_chars([node[1]])
            if found:
                return found
    return None


def covers(role, ch):
    return ord(ch) in _metrics(role)[0]


def advance(role, s, size):
    """Advance width in px of s set in `role` at `size` (no kerning)."""
    total = 0.0
    for ch in s:
        r = role if covers(role, ch) else 'math'
        cmap, hmtx, upm = _metrics(r)
        g = cmap.get(ord(ch))
        if g is None:
            raise ValueError(f'No glyph for {ch!r} (U+{ord(ch):04X}) in {role} or math')
        total += hmtx[g][0] / upm
    return total * size


def split_coverage(role, s):
    """Split s into runs that the role's font covers, falling back to PlateMath."""
    out = []
    for ch in s:
        r = role if covers(role, ch) else 'math'
        if out and out[-1][0] == r:
            out[-1][1] += ch
        else:
            out.append([r, ch])
    return [(r, t) for r, t in out]


# --------------------------------------------------------------------------
# Parsing
# --------------------------------------------------------------------------
def _tokens(src):
    i, n = 0, len(src)
    while i < n:
        ch = src[i]
        if ch == '\\':
            j = i + 1
            if j < n and not src[j].isalpha():
                yield ('cmd', src[j])
                i = j + 1
                continue
            while j < n and src[j].isalpha():
                j += 1
            yield ('cmd', src[i + 1:j])
            i = j
        elif ch in '{}_^':
            yield (ch, ch)
            i += 1
        else:
            yield ('char', ch)
            i += 1


class _Parser:
    def __init__(self, src):
        self.toks = list(_tokens(src))
        self.i = 0

    def peek(self):
        return self.toks[self.i] if self.i < len(self.toks) else (None, None)

    def take(self):
        t = self.peek()
        self.i += 1
        return t

    def raw_group(self):
        """The literal text of the next {...} group (used by \\text and friends)."""
        kind, _ = self.take()
        if kind != '{':
            raise ValueError('expected {')
        depth, out = 1, []
        while True:
            kind, val = self.take()
            if kind is None:
                raise ValueError('unclosed {')
            if kind == '{':
                depth += 1
            elif kind == '}':
                depth -= 1
                if depth == 0:
                    return ''.join(out)
            if kind == 'cmd':
                out.append(SYMBOLS.get(val, GREEK.get(val, val if len(val) == 1 else '')))
            else:
                out.append(val)

    def parse(self, stop=None):
        nodes = []
        while True:
            kind, val = self.peek()
            if kind is None or kind == stop:
                if kind == stop and stop is not None:
                    self.take()
                return nodes
            if kind in ('_', '^'):
                self.take()
                arg = self.atom()
                base = nodes.pop() if nodes else ('chars', 'serif', '', 'ord', None)
                if base[0] != 'script':
                    base = ('script', base, None, None)
                _, b, sub, sup = base
                base = ('script', b, arg if kind == '_' else sub, arg if kind == '^' else sup)
                nodes.append(base)
                continue
            node = self.atom()
            if node is not None:
                nodes.append(node)

    def atom(self):
        kind, val = self.take()
        if kind == '{':
            return ('group', self.parse('}'))
        if kind == 'char':
            if val == ' ':
                return None
            return _char_node(val)
        if kind == 'cmd':
            return self.command(val)
        raise ValueError(f'unexpected {kind}')

    def command(self, name):
        if name in GREEK:
            return ('chars', 'serif-i', GREEK[name], 'ord', None)
        if name in FUNCS:
            return ('chars', 'serif', name, 'fn', None)
        if name in UPGREEK:
            return ('chars', 'serif', UPGREEK[name], 'ord', None)
        if name == 'mathcal':
            return ('chars', 'math', CALLIGRAPHIC[self.raw_group()], 'ord', None)
        if name in ('nolimits', 'limits', 'displaystyle'):
            return None
        if name == 'tilde':
            return ('tilde', [self.atom()])
        if name == 'hat':
            return ('accent', 'ˆ', [self.atom()])
        if name == 'sqrt':
            return ('sqrt', [self.atom()])
        if name in ('bar', 'overline'):
            return ('overline', [self.atom()])
        if name in SYMBOLS:
            ch = SYMBOLS[name]
            return ('chars', 'math' if ch not in '{}' else 'serif', ch, _cls(ch), None)
        if name == 'text':
            return ('chars', 'sans', self.raw_group(), 'ord', None)
        if name == 'mathsf':
            return ('chars', 'sans', self.raw_group(), 'ord', None)
        if name == 'mathrm':
            return ('chars', 'serif', self.raw_group(), 'ord', None)
        if name == 'mathit':
            return ('chars', 'serif-i', self.raw_group(), 'ord', None)
        if name == 'mathbb':
            letter = self.raw_group()
            return ('chars', 'math', BLACKBOARD[letter], 'ord', None)
        if name == 'bmod':
            return ('group', [('space', THICK), ('chars', 'serif', 'mod', 'ord', None), ('space', THICK)])
        if name == 'sample':
            return ('sample',)
        if name in ('frac', 'tfrac'):
            num = self.atom()
            den = self.atom()
            return ('frac', [num], [den])
        if name == 'pmod':
            arg = self.atom()
            return ('group', [('space', 0.6), ('chars', 'serif', '(', 'open', None),
                              ('chars', 'serif', 'mod', 'ord', None), ('space', THIN * 2), arg,
                              ('chars', 'serif', ')', 'close', None)])
        if name == 'col':
            colour = self.raw_group()
            inner = self.atom()
            return ('color', colour, [inner] if inner else [])
        if name in (',',):
            return ('space', THIN)
        if name in (';',):
            return ('space', THICK)
        if name == ' ':
            return ('space', 0.25)
        if name == '!':
            return ('space', -THIN)
        if name == 'quad':
            return ('space', 1.0)
        if name == 'qquad':
            return ('space', 2.0)
        if name == 'enspace':
            return ('space', 0.5)
        if name in ('left', 'right', 'big', 'Big', 'bigl', 'bigr', 'Bigl', 'Bigr'):
            return None
        raise ValueError(f'unknown command \\{name}')


def _cls(ch):
    if ch in REL:
        return 'rel'
    if ch in BIN:
        return 'bin'
    if ch in OPEN:
        return 'open'
    if ch in CLOSE:
        return 'close'
    if ch in PUNCT:
        return 'punct'
    if ch in BIGOP:
        return 'op'
    return 'ord'


def _char_node(ch):
    if ch == '-':
        ch = '−'
    if ch == "'":
        ch = '′'
    if ch.isalpha() and ch.isascii():
        return ('chars', 'serif-i', ch, 'ord', None)
    if ch.isdigit() or ch in '()[]|/.!?:,;′':
        return ('chars', 'serif', ch, _cls(ch), None)
    if ch in '+=<>':
        return ('chars', 'serif', ch, _cls(ch), None)
    if ch == '−':
        return ('chars', 'serif', ch, 'bin', None)
    return ('chars', 'math', ch, _cls(ch), None)


# --------------------------------------------------------------------------
# Layout
# --------------------------------------------------------------------------
class Run:
    __slots__ = ('role', 'text', 'size', 'shift', 'dx', 'fill')

    def __init__(self, role, text, size, shift, dx=0.0, fill=None):
        self.role, self.text, self.size, self.shift, self.dx, self.fill = role, text, size, shift, dx, fill


def _space_between(prev, cur, script):
    if prev is None or script:
        return 0.0
    if cur == 'rel' or prev == 'rel':
        return 0.0 if prev == cur == 'rel' else THICK
    if cur == 'bin' or prev == 'bin':
        return MED
    if prev == 'punct':
        return THIN
    if prev == 'op' and cur in ('ord', 'open'):
        return THIN
    if cur == 'fn' and prev in ('ord', 'close', 'fn'):
        return THIN          # as TeX: thin space before an operator name
    if prev == 'fn' and cur == 'ord':
        return THIN          # and after it, unless a delimiter follows
    return 0.0


def _first_cls(node):
    if node[0] == 'chars':
        return node[3]
    if node[0] == 'script':
        return _first_cls(node[1])
    if node[0] == 'color':
        return _first_cls(node[2][0]) if node[2] else 'ord'
    if node[0] == 'sample':
        return 'rel'
    return 'ord'          # a {group} counts as an ordinary atom, as in TeX


def _last_cls(node):
    if node[0] == 'chars':
        return node[3]
    if node[0] == 'script':
        return _last_cls(node[1])
    if node[0] == 'color':
        return _last_cls(node[2][-1]) if node[2] else 'ord'
    if node[0] == 'sample':
        return 'rel'
    return 'ord'


def _layout(nodes, size, shift, fill, script, runs, rules=None, x_at=0.0):
    """Append runs for nodes; return the advance in px.

    Horizontal adjustments are carried in `pending` (px) and attached as dx to
    the next run; whatever is left at the end is stored on an empty run, which
    draw() carries into the following text."""
    width = 0.0
    prev = None
    pending = 0.0

    def push(role, text, sz, sh, col):
        nonlocal pending
        runs.append(Run(role, text, sz, sh, pending, col))
        pending = 0.0

    for node in nodes:
        kind = node[0]
        if kind == 'space':
            pending += node[1] * size
            width += node[1] * size
            continue
        cls = _first_cls(node)
        if cls == 'bin' and prev in (None, 'rel', 'bin', 'open', 'punct', 'op'):
            cls = 'ord'                      # unary minus or plus
        gap = _space_between(prev, cls, script) * size
        pending += gap
        width += gap
        if kind == 'chars':
            _, role, text, _, _ = node
            for r, t in split_coverage(role, text):
                push(r, t, size, shift, fill)
                width += advance(r, t, size)
        elif kind in ('group', 'color'):
            items = node[1] if kind == 'group' else node[2]
            col = fill if kind == 'group' else node[1]
            runs.append(Run('serif', '', size, shift, pending, col))
            pending = 0.0
            width += _layout(items, size, shift, col, script, runs, rules, x_at + width)
        elif kind == 'sample':
            wa = advance('math', '←', size)
            wd = advance('serif', '$', size * 0.62)
            push('math', '←', size, shift, fill)
            runs.append(Run('serif', '$', size * 0.62, shift - 0.6 * size, -(wa + wd) / 2, fill))
            pending += (wa - wd) / 2
            width += wa
        elif kind in ('tilde', 'accent'):
            mark, base = ('˜', node[1]) if kind == 'tilde' else (node[1], node[2])
            wb = _layout(base, size, 0.0, fill, True, [])
            runs.append(Run('serif', '', size, shift, pending, fill))
            pending = 0.0
            _layout(base, size, shift, fill, script, runs, rules, x_at + width)
            first = _first_chars(base) or ('chars', 'serif-i', 'x', 'ord', None)
            role0, ch = first[1], first[2][0]
            top = glyph_top(role0, ch)
            low = glyph_bounds('serif', mark)[0]
            wa = advance('serif', mark, size)
            raise_ = max(0.0, top + 0.06 - low) * size     # clear the base letter by 0.06 em
            skew = 0.2 * (top + 0.06) * size * 0.5 if role0 == 'serif-i' else 0.0   # italic slant
            runs.append(Run('serif', mark, size, shift - raise_, -(wb + wa) / 2 + skew, fill))
            runs.append(Run('serif', '', size, shift, (wb - wa) / 2 - skew, fill))
            width += wb
        elif kind == 'sqrt':
            wr = advance('math', '√', size)
            start = x_at + width + pending
            push('math', '√', size, shift, fill)
            wi = _layout(node[1], size, shift, fill, script, runs, rules, start + wr)
            top = glyph_top('math', '√')
            if rules is not None:
                rules.append((start + wr - 0.04 * size, start + wr + wi + 0.06 * size,
                              shift - (top - 0.03) * size, 0.055 * size, fill))
            width += wr + wi + 0.06 * size
            pending += 0.06 * size
        elif kind == 'overline':
            start = x_at + width + pending
            runs.append(Run('serif', '', size, shift, pending, fill))
            pending = 0.0
            wi = _layout(node[1], size, shift, fill, script, runs, rules, start)
            first = _first_chars(node[1]) or ('chars', 'serif-i', 'x', 'ord', None)
            top = glyph_top(first[1], first[2][0])
            slant = 0.07 * size if first[1] == 'serif-i' else 0.0
            if rules is not None:
                rules.append((start + slant + 0.02 * size, start + wi + slant, shift - (top + 0.1) * size, 0.05 * size, fill))
            width += wi
        elif kind == 'frac':
            fs = size * 0.8
            tmp_n, tmp_d = [], []
            wn = _layout(node[1], fs, 0.0, fill, True, tmp_n)
            wd = _layout(node[2], fs, 0.0, fill, True, tmp_d)
            wf = max(wn, wd) + 0.2 * size
            start = x_at + width
            runs.append(Run('serif', '', size, shift, pending + (wf - wn) / 2, fill))
            pending = 0.0
            _layout(node[1], fs, shift - 0.44 * size, fill, True, runs, rules, start + (wf - wn) / 2)
            runs.append(Run('serif', '', fs, shift, -((wf - wn) / 2 + wn) + (wf - wd) / 2, fill))
            _layout(node[2], fs, shift + 0.46 * size, fill, True, runs, rules, start + (wf - wd) / 2)
            runs.append(Run('serif', '', size, shift, (wf - wd) / 2, fill))
            if rules is not None:
                rules.append((start, start + wf, shift - 0.27 * size, 0.06 * size, fill))
            width += wf
        elif kind == 'script':
            _, base, sub, sup = node
            runs.append(Run('serif', '', size, shift, pending, fill))
            pending = 0.0
            width += _layout([base], size, shift, fill, script, runs, rules, x_at + width)
            ss = size * SCRIPT
            wsub = wsup = 0.0
            if sub is not None:
                down = (SUB_WITH_SUP if sup is not None else SUB_SHIFT) * size
                wsub = _layout([sub], ss, shift + down, fill, True, runs, rules, x_at + width)
            if sup is not None:
                up = (SUP_WITH_SUB if sub is not None else SUP_SHIFT) * size
                if sub is not None:
                    runs.append(Run('serif', '', ss, shift - up, -wsub, fill))
                wsup = _layout([sup], ss, shift - up, fill, True, runs, rules, x_at + width)
            if sub is not None and sup is not None and wsup < wsub:
                runs.append(Run('serif', '', size, shift, wsub - wsup, fill))
            width += max(wsub, wsup)
        prev = 'ord' if (kind == 'chars' and cls == 'ord') else _last_cls(node)
    if pending:
        runs.append(Run('serif', '', size, shift, pending, fill))
    return width


def layout(src, size, fill=None):
    """Parse src and return (runs, width, rules); rules are fraction bars (x0, x1, dy, thickness, colour)."""
    nodes = _Parser(src).parse()
    runs, rules = [], []
    width = _layout(nodes, size, 0.0, fill, False, runs, rules, 0.0)
    return runs, width, rules


def width(src, size):
    return layout(src, size)[1]


# --------------------------------------------------------------------------
# Emission
# --------------------------------------------------------------------------
def draw(doc, x, y, src, size=15, fill=cd.FG, anchor='start', opacity=None):
    """Typeset src with its baseline at y; anchor start/middle/end. Returns the width."""
    runs, w, rules = layout(src, size)
    if anchor == 'middle':
        x -= w / 2
    elif anchor == 'end':
        x -= w
    attrs = f'x="{cd.fmt(x)}" y="{cd.fmt(y)}" font-size="{cd.fmt(size)}" fill="{fill}"'
    if opacity is not None:
        attrs += f' opacity="{opacity}"'
    out = []
    cur = 0.0
    carry = 0.0
    for run in runs:
        if not run.text:
            carry += run.dx
            continue
        doc._track(run.role, run.text)
        fam, wgt, sty = cd.FAMILY[run.role]
        a = f'font-family="{cd.STACK[fam]}" font-weight="{wgt}" font-style="{sty}"'
        if abs(run.size - size) > 1e-6:
            a += f' font-size="{cd.fmt(run.size)}"'
        dy = run.shift - cur
        if abs(dy) > 1e-6:
            a += f' dy="{cd.fmt(dy)}"'
            cur = run.shift
        dx = run.dx + carry
        carry = 0.0
        if abs(dx) > 1e-6:
            a += f' dx="{cd.fmt(dx)}"'
        if run.fill and run.fill != fill:
            a += f' fill="{run.fill}"'
        out.append(f'<tspan {a}>{escape(run.text)}</tspan>')
    doc.add(f'<text {attrs}>' + ''.join(out) + '</text>')
    for x0, x1, dy, thick, col in rules:
        doc.line(x + x0, y + dy, x + x1, y + dy, col or fill, thick, cap='butt', opacity=opacity)
    return w
