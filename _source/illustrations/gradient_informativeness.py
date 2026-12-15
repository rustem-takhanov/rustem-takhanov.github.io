"""A visual reading of The informativeness of the gradient revisited."""
from html import escape
from pathlib import Path

ASSETS = Path(__file__).with_name("gradient_informativeness_assets")
PAPER = "https://arxiv.org/pdf/2505.22158v1"
NIST = "https://csrc.nist.gov/pubs/fips/203/final"
VIEWS = {
    "overview": ("Same frequency range", ("gradient-informativeness.svg", "gradient-informativeness-w40.svg")),
    "detail": ("First harmonic up close", ("gradient-informativeness-zoom-w10.svg", "gradient-informativeness-zoom-w40.svg")),
}
ORIGINAL = "gradient-informativeness-original.png"


def source_link(label, url):
    return f'<a class="gradient-source" href="{url}" target="_blank" rel="noopener noreferrer">{label}</a>'


def plot_card(base, view, w, filename):
    harmonic = f"{2*w}π ≈ {2*3.141592653589793*w:.1f}"
    full = view == "overview"
    alt = (f"Objective for w = {w} on angular frequencies −300 to 300. The central peak reaches 0.5. "
           f"Positive and negative features flank multiples of {2*w}π."
           if full else f"Detail for w = {w}. The objective has opposite signs on either side of {2*w}π "
           "and passes through zero at the harmonic guide.")
    return f'''<figure class="gradient-plot">
      <figcaption><span>Target frequency <i>w</i> = {w}</span>
        <small>{'Harmonic spacing' if full else 'Guide at'} {harmonic}</small></figcaption>
      <a href="{base}{filename}" target="_blank" rel="noopener" aria-label="Open full-size plot for w = {w}, {VIEWS[view][0].lower()}">
        <img src="{base}{filename}" alt="{escape(alt, quote=True)}" width="540" height="305" decoding="async"></a>
    </figure>'''


def plot_views(base):
    buttons, views = [], []
    for key, (label, files) in VIEWS.items():
        selected = ' checked' if key == 'overview' else ''
        buttons.append(f'<input type="radio" name="gradient-view" id="gradient-{key}" '
                       f'aria-controls="gradient-panel-{key}"{selected}><label for="gradient-{key}">{label}</label>')
        cards = ''.join(plot_card(base, key, w, file) for w, file in zip((10, 40), files))
        note = ("At ω = 0 both curves equal the mean of the sawtooth, ½. The smaller features on either side "
                "betray the hidden frequency. They lie near multiples of 2π<i>w</i>, marked by dashed guides."
                if key == "overview" else
                "Each panel is centered on its first positive harmonic. At the guide the objective crosses zero. "
                "The neighboring peak and dip reveal the harmonic’s location.")
        views.append(f'<div class="gradient-panel" id="gradient-panel-{key}"><div class="gradient-plots">{cards}</div>'
                     f'<p class="gradient-reading">{note}</p></div>')
    return ('<fieldset class="gradient-picker"><legend>Compare the two targets</legend>'
            + ''.join(buttons) + '<div class="gradient-views">' + ''.join(views) + '</div></fieldset>')


def probability_grid(collision):
    """Rows and columns give two draws. The diagonal event is also marked with dots."""
    n, size = (4, 20) if collision else (2, 37)
    color = "#99532f" if collision else "#226a65"
    pale = "#f0e8dc" if collision else "#d9eae3"
    origin_x, origin_y = 45, 16
    width = n*size
    pieces = [f'<svg class="gradient-grid" viewBox="0 0 {width+94} 110" aria-hidden="true" focusable="false">']
    for i in range(n):
        pieces.append(f'<text x="{origin_x+(i+.5)*size:g}" y="10">{i+1 if collision else i}</text>')
        pieces.append(f'<text x="{origin_x-13}" y="{origin_y+(i+.5)*size+3:g}">{i+1 if collision else i}</text>')
        for j in range(n):
            x, y = origin_x+j*size, origin_y+i*size
            match = collision and i == j
            pieces.append(f'<rect x="{x}" y="{y}" width="{size-2}" height="{size-2}" rx="2" fill="{color if match else pale}"/>')
            if match:
                pieces.append(f'<circle cx="{x+(size-2)/2:g}" cy="{y+(size-2)/2:g}" r="2.5" fill="white"/>')
            elif not collision:
                pieces.append(f'<text class="gradient-quarter" x="{x+(size-2)/2:g}" y="{y+size/2+5:g}">¼</text>')
    pieces.append('</svg>')
    return ''.join(pieces)


def factors():
    return f'''<section class="gradient-section gradient-factors" id="gradient-factors" aria-labelledby="gradient-factor-title">
      <h2 id="gradient-factor-title">What makes a gradient informative?</h2>
      <p>Fix the model parameters and change the target that supplies the labels. How much does a component of the
      population gradient change? Two distributional factors enter the variance bound. The model’s sensitivity sets their overall scale.</p>
      <figure class="gradient-diagram">
        <div class="gradient-factor-pair">
          <div class="gradient-factor gradient-family">
            <h3>Pairwise independence</h3>
            <p>At two distinct inputs, do labels from the same random target behave like independent draws?</p>
            {probability_grid(False)}
            <p class="gradient-example">For independent fair bits, all four label pairs occur with probability ¼.</p>
            <span class="gradient-term">Closer to independence → smaller discrepancy</span>
          </div>
          <span class="gradient-mobile-plus" aria-hidden="true">+</span>
          <div class="gradient-factor gradient-input">
            <h3>Collision entropy of the inputs</h3>
            <p>How often do two independent draws from the input distribution land on the same value?</p>
            {probability_grid(True)}
            <p class="gradient-example">For four equally likely inputs, 4 of 16 pairs match. The collision probability is ¼.</p>
            <span class="gradient-term">Higher collision entropy → fewer matches</span>
          </div>
        </div>
        <div class="gradient-join" aria-hidden="true"><i></i></div>
        <figcaption class="gradient-result"><strong>Less variation across targets</strong>
          <span>When both contributions are small, gradients at the same model parameters look similar across targets.
          A gradient then reveals little about which target produced the labels.</span></figcaption>
      </figure>
      <details class="gradient-proof"><summary>See the variance bound</summary>
        <p>For a loss that is Lipschitz in its prediction, equation (4) gives the following bound up to a constant.</p>
        <p class="gradient-equation" aria-label="Variance over targets of the ith objective derivative is bounded up to a constant by B sub i times epsilon RMS plus the square root of the input collision probability.">
          Var<sub><i>h</i></sub>[∂<sub><i>θᵢ</i></sub> <i>C</i><sub><i>h</i></sub>(<i>θ</i>)] ≲
          <i>B</i><sub><i>i</i></sub> (ε<sub>rms</sub> + √Pr[<i>X</i> = <i>X′</i>])</p>
        <p>ε<sub>rms</sub> is the root-mean-square discrepancy from independence in the paper.
        For collision entropy <i>H</i><sub>2</sub> = −ln Pr[<i>X</i> = <i>X′</i>], the second term equals
        exp(−<i>H</i><sub>2</sub>/2). The model contributes a separate factor
        <i>B</i><sub><i>i</i></sub>, its mean squared sensitivity to parameter <i>θᵢ</i>.
        {source_link("Theorem 2 and equation (4)", PAPER+"#page=10")}</p>
      </details>
    </section>'''


def applications():
    return f'''<section class="gradient-section gradient-applications" id="gradient-applications" aria-labelledby="gradient-app-title">
      <h2 id="gradient-app-title">Two applications</h2>
      <ol class="gradient-app-list">
        <li><div><h3>Learning With Errors (LWE)</h3>
          <p>An LWE sample gives a noisy modular inner product with a hidden secret. The paper studies the underlying
          target <i>h</i><sub><i>s</i></sub>(<i>a</i>) = ⟨<i>a</i>, <i>s</i>⟩ mod <i>q</i>.
          For a uniform secret and uniformly sampled nonzero inputs, its gradient-variance bound falls exponentially
          with dimension at fixed prime modulus and with bounded model and loss factors.
          {source_link("Theorem 3", PAPER+"#page=11")}</p></div>
        </li>
        <li><div><h3>High-frequency periodic functions</h3>
          <p>A periodic target hides a frequency vector <i>a</i> in <i>h</i><sub><i>a</i></sub>(<i>x</i>) = ψ(⟨<i>a</i>, <i>x</i>⟩).
          In dimension two or higher, drawing <i>a</i> from a Gaussian with scale <i>R</i> gives a 1/<i>R</i><sup>2</sup>
          factor in the variance bound when the input-dependent term is finite.
          {source_link("Theorem 4", PAPER+"#page=16")}</p></div>
        </li>
      </ol>
      <aside class="gradient-crypto">
        <h3>LWE is a key ingredient of post-quantum cryptography.</h3>
        <p>NIST’s ML-KEM standard establishes a shared secret. Its security is tied to the hardness of
        Module-LWE, a structured variant of Learning With Errors. {source_link("NIST FIPS 203", NIST)}</p>
      </aside>
    </section>'''


def render(base):
    return f'''<section class="gradient-study" id="gradient-figures" aria-labelledby="gradient-figure-title">
      <section class="gradient-section gradient-intro">
        <h2 id="gradient-figure-title">Where the gradient loses the frequency</h2>
        <p>A sawtooth repeats <i>w</i> times on the unit interval. Figure 2 asks what a cosine model sees as its
        angular frequency <i>ω</i> changes. Quadrupling the target frequency spreads the revealing features
        four times farther apart. The widening gaps illustrate the <strong>barren plateau</strong>, where the objective oscillates
        near zero and its slope gives little guidance about the hidden frequency.</p>
        {plot_views(base)}
        <details class="gradient-original"><summary>View Figure 2 as printed</summary>
          <a href="{base}{ORIGINAL}" target="_blank" rel="noopener">
            <img src="{base}{ORIGINAL}" alt="The paper’s two original blue objective curves. The frequency axis spans roughly −300 to 300 for w = 10 and −1000 to 1000 for w = 40." width="1576" height="524" loading="lazy" decoding="async"></a>
          <p>The original panels use different horizontal scales. The comparison above uses the same scale for both curves and
          evaluates the objective <i>C</i><sub><i>w</i></sub>(<i>ω</i>) = ∫<sub>0</sub><sup>1</sup> {{<i>wx</i>}} cos(<i>ωx</i>) d<i>x</i>,
          where braces denote the fractional part. {source_link("Figure 2 and Section 8", PAPER+"#page=19")}</p>
        </details>
      </section>
      {factors()}
      {applications()}
    </section>'''


def build_figures():
    files = [ASSETS / name for _, names in VIEWS.values() for name in names]
    return {"gradient-informativeness": {"files": [*files, ASSETS / ORIGINAL], "render": render}}
