"""Original vector illustrations for two kernel-method papers.

The third, Multi-layer random features, now has its own figure plate in multilayer_rf.py.

These are explanatory mathematical examples and schematics, not reproduced
experimental results. Each source URL identifies the paper motivating the image.
"""
import math

from .common import Canvas, figure, INK, TEAL, GOLD, BLUE, MUTED, LINE, PAPER, WHITE, fmt


def _axes(c, x, y, w, h):
    c.line(x, y-h, x, y, LINE, 1.5)
    c.line(x, y, x+w, y, LINE, 1.5)


def _mercer():
    c = Canvas('Successive Mercer approximations to the Brownian kernel', 'Spectral approximation')
    c.text(500, 86, 'A kernel, reconstructed one mode at a time', 27, INK, 'middle', family='Georgia, serif')
    cut = .62
    for j, n in enumerate([1, 4, 16]):
        x0, y0, w, h = 67+j*317, 320, 232, 170
        _axes(c, x0, y0, w, h)
        exact = [(x0+w*i/160, y0-h*min(i/160, cut)) for i in range(161)]
        approx = []
        for i in range(161):
            x = i/160
            value = sum(2*math.sin((k-.5)*math.pi*x)*math.sin((k-.5)*math.pi*cut)/((k-.5)*math.pi)**2 for k in range(1, n+1))
            approx.append((x0+w*x, y0-h*value))
        c.polyline(exact, MUTED, 3, dash='7 7', opacity=.65)
        c.polyline(approx, [GOLD, BLUE, TEAL][j], 4)
        c.circle(x0+w*cut, y0-h*cut, 4, MUTED)
        c.text(x0+w/2, 364, f'{n} '+('mode' if n == 1 else 'modes'), 24, [GOLD, BLUE, TEAL][j], 'middle', 600)
    c.rect(172, 400, 656, 46, WHITE, radius=6)
    c.text(500, 431, 'K(x, y) = min(x, y)     ·     fixed y = 0.62', 22, INK, 'middle')
    return figure(c,
        'Three plots compare one, four, and sixteen Mercer modes with a dashed exact slice of the Brownian kernel min(x,y).',
        'An exact toy example: successive Mercer truncations approach a slice of the Brownian kernel K(x, y) = min(x, y). Dashed curves show the exact slice. The paper studies how smoothness and spectral decay control uniform approximation error.',
        'https://arxiv.org/abs/2205.00487', 'Original mathematical illustration')


def _entropy():
    c = Canvas('A spectral ellipsoid covered by epsilon balls', 'Complexity of a kernel class')
    c.text(500, 85, 'How many ε-balls cover the function class?', 27, INK, 'middle', family='Georgia, serif')
    cx, cy, a, b, radius = 315, 266, 213, 97, 37
    centers = [(cx+50*i, cy+50*j) for i in range(-5, 6) for j in range(-3, 4)
               if (50*i/(a+radius))**2+(50*j/(b+radius))**2 <= 1]
    for x,y in centers:
        c.circle(x,y,radius,TEAL,TEAL,1.1,.075)
        c.circle(x,y,2.5,TEAL,opacity=.34)
    pts=[(cx+a*math.cos(i*math.tau/200),cy+b*math.sin(i*math.tau/200)) for i in range(201)]
    c.polyline(pts,TEAL,3.2)
    c.arrow(cx,cy,cx+a,cy,GOLD,2.5)
    c.arrow(cx,cy,cx,cy-b,BLUE,2.5)
    c.text(cx+106,cy-13,'√λ₁',23,GOLD,'middle')
    c.text(cx-13,cy-45,'√λ₂',23,BLUE,'end')
    c.circle(cx-150,cy+50,radius,'none',TEAL,2.2)
    c.line(cx-150,cy+50,cx-150+radius,cy+50,TEAL,2.2)
    c.text(cx-150+radius/2,cy+42,'ε',23,TEAL,'middle')
    c.text(315,422,'Covering number Nε',24,TEAL,'middle')
    c.arrow(571,266,634,266,MUTED,2.5)
    c.text(806,170,'Kernel spectrum',24,INK,'middle')
    _axes(c,674,361,267,155)
    for i,h in enumerate([136,81,48,29,17,10]):
        c.rect(692+i*39,361-h,24,h,TEAL if i<2 else BLUE,radius=3,opacity=1-.08*i)
    c.text(806,422,'Hε = log Nε',26,GOLD,'middle',family='Georgia, serif')
    # The disk grid covers the ellipse: spacing/sqrt(2) < radius, and the
    # retained grid extends beyond the boundary. Check the boundary explicitly.
    assert max(min(math.hypot(x-u,y-v) for u,v in centers) for x,y in pts) < radius
    return figure(c,
        'Overlapping epsilon balls cover an ellipse whose principal semiaxes are square roots of kernel eigenvalues; a descending spectrum appears alongside.',
        'In a finite-dimensional L² projection, an RKHS unit ball becomes a spectral ellipsoid. This schematic connects its covering by ε-balls with kernel eigenvalues—the quantities governing the entropy bounds studied in the paper.',
        'https://arxiv.org/abs/2204.04512')


def build_figures():
    return {
        'mercer-uniform-convergence':_mercer(),
        'kernel-entropy':_entropy(),
    }
