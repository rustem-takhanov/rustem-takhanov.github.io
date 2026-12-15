"""Illustrations for On the Intrinsic Dimensions of Data in Kernel Learning."""
from html import escape
from pathlib import Path
from xml.etree import ElementTree

ASSETS = Path(__file__).with_name("intrinsic_dimensions_assets")
PAPER = "https://arxiv.org/pdf/2601.16139"
PROCEEDINGS = "https://proceedings.mlr.press/v300/takhanov26a.html"
LANDMARKS = (1, 4, 16, 64)

# Table 2, in the order used for the five panels in Figure 1.
FRACTALS = (
    ("cantor", "Cantor set", "1.2618", "1.2415",
     "The Cantor estimates occur in groups at similar heights. The blue line is the fitted trend."),
    ("weierstrass", "Weierstrass graph", "3.0", "2.7052",
     "The fitted line rises as more sections are added. The vertical intervals widen at the upper end."),
    ("carpet", "Sierpiński carpet", "3.7855", "3.2896",
     "The fitted line follows the upward trend. The black intervals are most visible at larger n."),
    ("menger", "Menger sponge", "5.4536", "4.2506",
     "The fitted line rises more slowly than for the carpet. The black intervals extend well below it at large n."),
    ("lorenz", "Lorenz attractor", "4.12", "3.2839",
     "The points closely follow the fitted line. The sampling correction could not be reliably estimated for this attractor."),
)
# Fitted slopes printed in Figure 2, then the leading theoretical exponent
# for the Laplace and ReLU NTK kernels from Theorem 5.
SPHERES = {
    2: (("−1.00", "−0.68", "−0.68"), "−2/3"),
    3: (("−1.07", "−0.62", "−0.65"), "−3/5"),
    4: (("−0.96", "−0.53", "−0.58"), "−4/7"),
}
KERNELS = ("Gaussian (RBF)", "Laplace", "ReLU NTK")


def map_name(count):
    return "intrinsic-dimensions.svg" if count == 16 else f"intrinsic-dimensions-n{count}.svg"


def panel_name(key):
    return f"intrinsic-dimensions-{key}.svg"


def paper_link(label, page):
    return f'<a class="dimensions-link" href="{PAPER}#page={page}" target="_blank" rel="noopener noreferrer">{label}</a>'


def image_link(url, alt, label, width, height, lazy=True):
    loading = ' loading="lazy"' if lazy else ""
    return f'''<a class="dimensions-image" href="{url}" target="_blank" rel="noopener">
      <img src="{url}" alt="{escape(alt, quote=True)}" width="{width}" height="{height}"{loading} decoding="async">
      <span>{escape(label)}</span>
    </a>'''


def controls(group, values, default, prefix=""):
    return " ".join(
        f'<input type="radio" id="{group}-{v}" name="{group}" value="{v}" '
        f'aria-controls="{group}-view-{v}"{" checked" if v == default else ""}>'
        f'<label for="{group}-{v}">{prefix}{v}</label>'
        for v in values
    )


def landmark_view(base, count):
    name = map_name(count)
    maximum = float(ElementTree.parse(ASSETS / name).getroot().attrib["data-max-error"])
    label = f"{count} selected landmark" + ("s" if count != 1 else "")
    alt = (f"Laplace kernel projection errors on a three-stage Sierpiński carpet with {label}. "
           f"The largest residual, marked by a star, is {maximum:.3f}.")
    # The page and the full-size map share the same computed residual.
    return f'''<figure class="dimensions-map-view" id="landmarks-view-{count}" aria-label="{label}">
      {image_link(base + name, alt, "Open full-size map", 418, 368, lazy=False)}
      <figcaption>
        <span class="dimensions-metric-label">Largest projection error</span>
        <strong class="dimensions-metric">{maximum:.3f}</strong>
        <p>Cell color gives the distance in the kernel Hilbert space from each section to the span of the selected sections. Darker cells have a larger error.</p>
        <ul class="dimensions-map-key">
          <li><span class="dimensions-dot" aria-hidden="true"></span>Selected landmark</li>
          <li><span class="dimensions-star" aria-hidden="true">★</span>Next landmark</li>
        </ul>
      </figcaption>
    </figure>'''


def fractal_comparison(base):
    rows, figures = [], []
    for slug, name, metric, empirical, reading in FRACTALS:
        checked = " checked" if slug == "carpet" else ""
        rows.append(f'''<tr><th scope="row"><label><input type="radio" id="fractal-{slug}" name="width-fractal"
            value="{slug}" aria-controls="width-{slug}"{checked}>{name}</label></th>
            <td>{metric}</td><td>{empirical}</td></tr>''')
        alt = (f"Original Figure 1 panel for the {name}. It plots minus log estimated width against log n. "
               f"The reciprocal fitted slope gives an empirical dimension of {empirical}. {reading}")
        figures.append(f'''<figure id="width-{slug}" class="dimensions-fractal-panel" aria-label="Width decay for {name}">
          {image_link(base + panel_name(slug), alt, "Open full-size plot", 351, 366)}
          <figcaption>{escape(reading)}</figcaption></figure>''')
    return f'''<section class="dimensions-results" aria-labelledby="fractal-heading">
      <h3 id="fractal-heading">Two dimensions for five fractals</h3>
      <p>The metric dimension <i>d</i><sub>ρ</sub> measures how the number of covering balls grows as their
      radius shrinks in the kernel metric. The effective dimension <i>d</i><sub>K</sub> measures how quickly
      the best approximation error falls as the subspace grows.</p>
      <fieldset class="dimensions-fractals">
        <legend>Select a fractal to see its published width plot</legend>
        <div class="dimensions-fractal-layout">
          <div class="dimensions-fractal-data">
            <table class="dimensions-table"><caption>Laplace kernel dimensions from Table 2</caption>
              <thead><tr><th scope="col">Fractal</th><th scope="col">Metric<br><i>d</i><sub>ρ</sub></th>
              <th scope="col">Empirical<br><i>d</i><sub>K</sub><sup>emp</sup></th></tr></thead>
              <tbody>{"".join(rows)}</tbody></table>
            <p class="dimensions-note">Figure 1 plots −log(<i>w</i><sub>n</sub>) against log <i>n</i>.
            The reciprocal of the fitted slope gives the reported empirical dimension.
            Black intervals show the estimated effect of sampling the fractal.</p>
            <p class="dimensions-references">{paper_link("Table 2", 7)} · {paper_link("Figure 1", 8)}</p>
          </div>
          <div class="dimensions-fractal-plots">{"".join(figures)}</div>
        </div>
      </fieldset>
    </section>'''


def sphere_view(base, dimension, slopes, exponent):
    rows = "".join(f'<tr><th scope="row">{kernel}</th><td>{measured}</td><td>{theory}</td></tr>'
                   for kernel, measured, theory in zip(KERNELS, slopes, ("−1", exponent, exponent)))
    alt = (f"Figure 2 for the sphere in ambient dimension {dimension}. Log excess risk decreases with "
           f"log training size. The fitted Gaussian, Laplace and ReLU NTK slopes are {', '.join(slopes)}.")
    return f'''<figure class="dimensions-risk-view" id="sphere-view-{dimension}" aria-label="Ambient dimension {dimension}">
      {image_link(base + panel_name(f"risk-d{dimension}"), alt, "Open full-size plot", 565, 348)}
      <figcaption><table class="dimensions-table"><caption>Log–log slopes for <i>d</i> = {dimension}</caption>
        <thead><tr><th scope="col">Kernel</th><th scope="col">Fitted</th><th scope="col">Theory*</th></tr></thead>
        <tbody>{rows}</tbody></table></figcaption>
    </figure>'''


def render(base):
    maps = "".join(landmark_view(base, n) for n in LANDMARKS)
    risks = "".join(sphere_view(base, d, slopes, exponent) for d, (slopes, exponent) in SPHERES.items())
    return f'''<section class="dimension-study" id="intrinsic-figures" aria-labelledby="dimensions-heading">
      <section class="dimensions-explorer">
        <h2 id="dimensions-heading">How a kernel chooses its landmarks</h2>
        <p>Each point <i>x</i> contributes a function <i>K</i>(<i>x</i>, ·). Algorithm 1 adds the point
        whose function is hardest to approximate with the landmarks already selected.</p>
        <fieldset class="dimensions-picker">
          <legend>Number of selected landmarks</legend>
          {controls("landmarks", LANDMARKS, 16)}
          <div class="dimensions-views">{maps}</div>
        </fieldset>
        <p class="dimensions-note">This example uses the Laplace kernel
        <i>K</i>(<i>x</i>, <i>y</i>) = exp(−‖<i>x</i> − <i>y</i>‖₂)
        at the centers of the 512 squares in a third-stage Sierpiński carpet.
        The largest error bounds the Kolmogorov width of this finite set of kernel sections from above.
        The width itself is the smallest worst-case error over all subspaces of the chosen dimension.
        {paper_link("Algorithm 1", 6)}</p>
      </section>
      {fractal_comparison(base)}
      <details class="dimensions-risk"><summary>How does dimension affect the learning rate?</summary>
        <p>Figure 2 compares constrained kernel ridge regression on the unit sphere in
        ℝ<sup><i>d</i></sup>. The training labels are pure noise, so the optimal predictor is zero.
        Each point reports excess risk averaged over ten trials. {paper_link("Figure 2", 8)}</p>
        <fieldset class="dimensions-picker"><legend>Ambient dimension of the sphere</legend>
          {controls("sphere", SPHERES, 2, "d = ")}
          <div class="dimensions-views">{risks}</div>
        </fieldset>
        <p class="dimensions-note">*Theory gives the limiting exponent in Theorem 5’s asymptotic upper bound.
        The fitted slopes use the finite range of training sizes shown. {paper_link("Theorem 5", 5)}</p>
      </details>
      <p class="dimensions-credit">Published plots from Rustem Takhanov’s
      <a class="dimensions-link" href="{PROCEEDINGS}" target="_blank" rel="noopener noreferrer">AISTATS 2026 paper</a>.</p>
    </section>'''


def build_figures():
    names = [map_name(n) for n in LANDMARKS]
    names.extend(panel_name(row[0]) for row in FRACTALS)
    names.extend(panel_name(f"risk-d{d}") for d in SPHERES)
    return {"intrinsic-dimensions": {"files": [ASSETS / name for name in names], "render": render}}
