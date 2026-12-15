"""Regenerate the sawtooth objective in section 8 of arXiv:2505.22158v1."""
import argparse
from pathlib import Path
import re
from xml.sax.saxutils import escape

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ASSETS = Path(__file__).resolve().parents[1] / "illustrations" / "gradient_informativeness_assets"
TEAL = "#17665f"
COPPER = "#a55c32"
INK = "#263c42"


def objective(omega, w):
    """Integrate {w x} cos(omega x) exactly on each of the w sawtooth periods."""
    t = np.asarray(omega, dtype=float).reshape(-1) / w
    small = np.abs(t) < 1e-3
    moment = np.empty(t.shape, dtype=complex)
    # Integral of u exp(i t u) from 0 to 1, with its analytic limit at t=0.
    near = t[small]
    moment[small] = .5 + 1j * near / 3 - near**2 / 8 - 1j * near**3 / 30 + near**4 / 144
    far = t[~small]
    moment[~small] = (np.expm1(1j * far) - 1j * far * np.exp(1j * far)) / far**2
    phases = np.exp(1j * np.outer(t, np.arange(w))).mean(axis=1)
    return (moment * phases).real


def chart_name(w, zoom):
    if zoom:
        return f"gradient-informativeness-zoom-w{w}.svg"
    return "gradient-informativeness.svg" if w == 10 else f"gradient-informativeness-w{w}.svg"


def plot(w, zoom):
    mpl.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "gradient-figure-2",
                         "font.family": "DejaVu Sans", "font.size": 12,
                         "axes.unicode_minus": True, "path.simplify": False})
    fig, ax = plt.subplots(figsize=(5.4, 3.05))
    fig.subplots_adjust(left=.158, right=.968, top=.887, bottom=.235)
    if zoom:
        x = np.linspace(-12, 12, 1001)
        omega = x + 2 * np.pi * w
        marks = [0]
        ax.set(xlim=(-12, 12), ylim=(-.16, .16), xticks=[-12, -6, 0, 6, 12],
               yticks=[-.1, 0, .1], xlabel="Offset from first harmonic,  ω − 2πw")
    else:
        x = omega = np.linspace(-300, 300, 6001)
        k_max = int(300 / (2 * np.pi * w))
        marks = [k * 2 * np.pi * w for k in range(-k_max, k_max + 1) if k]
        ax.set(xlim=(-300, 300), ylim=(-.15, .54), xticks=[-300, -150, 0, 150, 300],
               yticks=[-.1, 0, .25, .5], xlabel="Model angular frequency,  ω")
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#d8e2de", linewidth=.8)
    ax.axhline(0, color="#8fa59f", linewidth=.95)
    for pos in marks:
        ax.axvline(pos, color=COPPER, linestyle=(0, (3, 3)), linewidth=1.15)
    ax.plot(x, objective(omega, w), color=TEAL, linewidth=1.6, solid_capstyle="round")
    ax.set_yticklabels(["−0.1", "0", "0.1"] if zoom else ["−0.1", "0", "0.25", "0.5"])
    ax.text(0, 1.075, "Objective", transform=ax.transAxes, color=INK, fontsize=13)
    ax.xaxis.label.set(color=INK, fontsize=13)
    ax.xaxis.labelpad = 8
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#a5b6af")
    ax.tick_params(colors=INK, pad=4, length=3, width=.8)
    dest = ASSETS / chart_name(w, zoom)
    fig.savefig(dest, format="svg", metadata={"Date": None, "Creator": "Rustem Takhanov academic website"})
    plt.close(fig)
    svg = dest.read_text(encoding="utf-8")
    subtitle = (f"Detail around the first positive harmonic at {2*w}π. The curve crosses zero at the guide."
                if zoom else f"Angular frequencies from −300 to 300. Harmonic guides are spaced {2*w}π apart.")
    svg = re.sub(r'width="[\d.]+pt" height="[\d.]+pt"', 'width="100%" height="100%"', svg, count=1)
    svg = svg.replace('<metadata>', f'<title>Sawtooth objective for w = {w}</title>\n <desc>{escape(subtitle)}</desc>\n <metadata>', 1)
    dest.write_text("\n".join(line.rstrip() for line in svg.splitlines()) + "\n", encoding="utf-8")


def extract_original(pdf):
    """Render the two complete vector forms in Figure 2, preserving their printed axes."""
    import fitz
    with fitz.open(pdf) as doc:
        page = doc[18]
        if "Figure 2" not in page.get_text() or {n[1] for n in page.get_xobjects() if n[2] == 0} != {"Im7", "Im8"}:
            raise ValueError("Use the 44-page arXiv version 1 PDF for Figure 2.")
        # Coordinates in PDF points, in the page's top-left coordinate system.
        crop = fitz.Rect(109, 125, 503, 256)
        page.get_pixmap(matrix=fitz.Matrix(4, 4), clip=crop, alpha=False).save(ASSETS / "gradient-informativeness-original.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paper", type=Path, help="Also extract the original two panels from arXiv:2505.22158v1")
    args = parser.parse_args()
    ASSETS.mkdir(exist_ok=True)
    for frequency in (10, 40):
        for close_up in (False, True):
            plot(frequency, close_up)
    if args.paper:
        extract_original(args.paper)
