"""Regenerate the landmark maps and optionally extract Figures 1 and 2 of the paper.

Run python tools/intrinsic_dimensions_figures.py [--paper /path/to/takhanov26a.pdf].
The website builds from the checked-in SVGs without these scientific dependencies.
"""
import argparse
from io import StringIO
from pathlib import Path
import re
from xml.sax.saxutils import escape

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.collections import PolyCollection

ASSETS = Path(__file__).resolve().parents[1] / "illustrations" / "intrinsic_dimensions_assets"
STEPS = (1, 4, 16, 64)
CARPET_SIDE = 27
INK = "#203a3a"
COPPER = "#b84e23"
PALETTE = LinearSegmentedColormap.from_list("residual", ["#edf4ed", "#98c7b8", "#39877d", "#104d54"])


def scalable_svg(svg):
    """Let the standalone plot fill the browser while retaining its original viewBox."""
    begin = svg.index("<svg")
    end = svg.index(">", begin)
    outer = re.sub(r' (width|height)="[^"]+"', r' \1="100%"', svg[begin:end])
    return svg[:begin] + outer + ' style="background:white"' + svg[end:]


def carpet_cells():
    """Integer cell coordinates in the third stage of the Sierpiński carpet."""
    cells = [(0, 0)]
    for _ in range(3):
        cells = [(3*x+i, 3*y+j) for x, y in cells
                 for i in range(3) for j in range(3) if (i, j) != (1, 1)]
    return np.array(sorted(cells))


def landmark_states(points):
    """Pivoted Cholesky evaluates the Gram-matrix Schur complement in Algorithm 1."""
    n = len(points)
    factors = np.zeros((n, max(STEPS)))
    diagonal = np.ones(n)
    chosen = []
    for count in range(max(STEPS) + 1):
        # Resolve exact symmetry ties in coordinate order, up to roundoff.
        pivot = int(np.flatnonzero(diagonal >= diagonal.max() - 1e-13)[0])
        if count in STEPS:
            yield count, chosen.copy(), pivot, np.sqrt(np.maximum(diagonal, 0))
        if count == max(STEPS):
            break
        column = np.exp(-np.linalg.norm(points - points[pivot], axis=1))
        projection = np.einsum("ij,j->i", factors[:, :count], factors[pivot, :count])
        factors[:, count] = (column - projection) / np.sqrt(diagonal[pivot])
        diagonal = np.maximum(diagonal - factors[:, count]**2, 0)
        chosen.append(pivot)
        diagonal[chosen] = 0


def landmark_map(cells, points, count, chosen, pivot, errors):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "svg.fonttype": "none", "svg.hashsalt": "intrinsic-dimensions-carpet"})
    fig = plt.figure(figsize=(4.18, 3.68), facecolor="white")
    ax = fig.add_axes((.025, .06, .76, .88), aspect="equal")
    corners = np.array([(0, 0), (1, 0), (1, 1), (0, 1)])
    squares = (cells[:, None, :] + corners[None, :, :]) / CARPET_SIDE
    heat = PolyCollection(squares, cmap=PALETTE, norm=Normalize(0, 1),
                          edgecolors="face", linewidths=.16)
    heat.set_array(errors)
    ax.add_collection(heat)
    ax.scatter(*points[chosen].T, s=19, marker="o", facecolors=INK,
               edgecolors="white", linewidths=.7, zorder=3)
    ax.scatter(*points[pivot], s=122, marker="*", c=COPPER, edgecolors="white",
               linewidths=.65, zorder=4, clip_on=False)
    ax.set(xlim=(-.03, 1.03), ylim=(-.03, 1.03), xticks=[], yticks=[])
    for spine in ax.spines.values():
        spine.set_visible(False)
    scale = fig.add_axes((.845, .18, .035, .63))
    bar = fig.colorbar(heat, cax=scale, ticks=[0, .5, 1])
    bar.outline.set_visible(False)
    bar.ax.set_yticklabels(["0", "0.5", "1"])
    bar.ax.tick_params(length=3, colors=INK, labelsize=10)
    fig.text(.85, .855, "Error", ha="center", color=INK, fontsize=10)
    out = StringIO()
    fig.savefig(out, format="svg", metadata={"Date": None, "Title": f"Laplace kernel, {count} selected landmarks"})
    plt.close(fig)
    # The HTML reads its numerical result from the same SVG as the heat map.
    svg = scalable_svg(out.getvalue()).replace("<svg ", f'<svg data-max-error="{errors.max():.9f}" ', 1)
    name = "intrinsic-dimensions" if count == 16 else f"intrinsic-dimensions-n{count}"
    (ASSETS / (name + ".svg")).write_text("\n".join(l.rstrip() for l in svg.splitlines()) + "\n",
                                         encoding="utf-8")


def extract_panels(pdf):
    """Isolate the eight vector forms on the published figures page at native scale."""
    import fitz

    titles = {
        "Laplace kernel on Cantor set": "cantor",
        "Laplace kernel on Weierstrass function graph": "weierstrass",
        "Laplace kernel on Sierpinski carpet": "carpet",
        "Laplace kernel on Menger sponge": "menger",
        "Laplace kernel on Lorenz attractor": "lorenz",
    }
    found = {}
    with fitz.open(pdf) as doc:
        papers = [p.number for p in doc if "Figure 1:" in p.get_text() and "Figure 2:" in p.get_text()]
        if len(papers) != 1:
            raise ValueError("Expected the AISTATS figures page containing both Figure 1 and Figure 2.")
        forms = [x for x in doc[papers[0]].get_xobjects() if x[2] == 0]
        for ref, _, _, box in forms:
            bounds = fitz.Rect(box)
            page = doc.new_page(width=bounds.width, height=bounds.height)
            doc.xref_set_key(page.xref, "Resources", f"<< /XObject << /Plot {ref} 0 R >> >>")
            stream = doc.get_new_xref()
            doc.update_object(stream, "<< >>")
            doc.update_stream(stream, b"q /Plot Do Q\n")
            page.set_contents(stream)
            page = doc.reload_page(page)
            labels = page.get_text()
            names = [(title, slug) for title, slug in titles.items() if title in labels]
            for d in (2, 3, 4):
                if f"for d = {d}," in labels and "RBF Kernel" in labels:
                    names.append((f"Excess risk on the unit sphere in dimension {d}", f"risk-d{d}"))
            if len(names) != 1:
                raise ValueError("Unrecognized vector panel in the AISTATS figures.")
            title, slug = names[0]
            if slug in found:
                raise ValueError(f"Duplicate panel: {slug}")
            svg = scalable_svg(page.get_svg_image(text_as_path=True))
            tag_end = svg.index(">", svg.index("<svg"))
            found[slug] = svg[:tag_end + 1] + f"\n<title>{escape(title)}</title>" + svg[tag_end + 1:]
    if set(found) != set(titles.values()) | {"risk-d2", "risk-d3", "risk-d4"}:
        raise ValueError("Incomplete set of paper figures.")
    for slug, svg in found.items():
        (ASSETS / f"intrinsic-dimensions-{slug}.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paper", type=Path)
    args = parser.parse_args()
    ASSETS.mkdir(exist_ok=True)
    cells = carpet_cells()
    points = (cells + .5) / CARPET_SIDE
    for count, selected, pivot, errors in landmark_states(points):
        landmark_map(cells, points, count, selected, pivot, errors)
        print(f"{count:2d} landmarks, maximum residual {errors.max():.6f}")
    if args.paper:
        extract_panels(args.paper)
