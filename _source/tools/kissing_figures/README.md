# Figure plates for the kissing-number papers

The four kissing-number pages (signed Johnson graphs, the 841st sphere, the quaternionic
construction, dimensions 25–31) show a figure plate instead of a single picture: one large
figure, a ledger of the parts, one or two exact companion figures and notes on how to read
them. The style follows the Cohn–Li Cap Atlas: caps for points, white dots for contacts,
dashed circles for empty sites, angle scales drawn to scale.

The site build does not run this code. It copies the finished SVG files from
`_source/illustrations/kissing_svg/`, and the captions, ledgers and notes live in
`_source/illustrations/kissing.py`, so `python build.py` still needs only the standard library.

## Regenerating the SVG files

Requirements: Python 3.9+, NumPy, fontTools and Matplotlib (only for its bundled STIXGeneral
font, used as a fallback for a few mathematical symbols).

Fonts: clone `https://github.com/IBM/plex` and `https://github.com/stipub/stixfonts` (both SIL
Open Font License) into one folder, named `plex` and `stix`, and point `KISSING_FONT_DIR` at
that folder. Each SVG embeds only the glyphs it uses, under the neutral names PlateSans,
PlateMono, PlateSerif and PlateMath.

From the source root (the folder containing `build.py`):

```bash
KISSING_FONT_DIR=/path/to/fonts python3 tools/kissing_figures/generate.py
```

The font directory must be supplied explicitly; the generator reports a missing
directory or font file rather than relying on a path from its original computer.
Font subsets keep the source fonts' timestamps, so the same font checkouts and fontTools
version reproduce the SVG files byte for byte.

Optional: set `KISSING_CERT_DIR` to the unpacked `kissing_final_certificates` folder of
`github.com/k-nic/kissing_d25-31`; the script then re-derives the angles of the slack figure
from the certificates and checks them against the stored values.
If this variable is set to a missing directory, generation stops with an error
instead of silently skipping the certificate check. With the variable unset,
the supplied angles are used and no certificate recomputation is performed.

## What is checked before anything is drawn (`data.py`)

- Construction 1 of the signed-Johnson-graph paper (n = 12) with classical free zones, and with
  a free zone glued from two codes by Lemma 3: 840 unit vectors, largest inner product ½.
- The starting configuration of the 841 paper (Example 1 in both blocks, 720 bridges): 840 unit
  vectors, largest inner product ½; the turning curve is computed point by point and matches
  the closed form (√2/3)(cos θ + |sin θ|) beyond ±3.59°.
- The quaternionic 840-point model: all 352,380 inner products match the table in the paper.
- The lifting slice: 12 caps, 24 contacts, each removed owner overlapping its three lifted
  points.

## Other plates that use these helpers

`../modular_bits_figures.py` draws the plate for Learning from Modular Bits, and a text-free
thumbnail of its wheel for the home page, with `capdraw.py` and `platemath.py`; it writes
`../../illustrations/modular_bits_svg/*.svg`. It needs the same
fonts and `KISSING_FONT_DIR`, but not NumPy:

```bash
KISSING_FONT_DIR=/path/to/fonts python3 tools/modular_bits_figures.py
```

Before drawing it checks its toy instances: the two lists of examples modulo 61 (each label
keeps 30 of the 60 multipliers and only c = 16 survives), the identity behind the arcs of the
second list, and the toy key with p = 1021, whose ciphertext must decrypt correctly.

`../multilayer_rf_figures.py` draws the plate for Multi-layer random features with the same helpers and writes `../../illustrations/multilayer_rf_svg/*.svg`. It also needs NumPy, samples about three million random networks (around two minutes) and accepts `--cache FILE` to reuse the sampled statistics while adjusting the drawings.

`../conditional_krr_figures.py` draws the plate for Conditional KRR and writes `../../illustrations/conditional_krr_svg/*.svg`. It needs NumPy, computes the paper's Fourier example (the kernel 1 + Σ i⁻⁴ cos i(x − y) in closed form), checks Theorem 3.2 on the drawn data and the exact cost-of-conditioning formula against Monte Carlo, and takes about two minutes for the statistics of its third figure; `--cache FILE` reuses them while adjusting the drawings.

## Files

- `capdraw.py`: SVG document, font subsetting and the orthographic cap-globe renderer.
- `platemath.py`: a small typesetter for formulas in plate SVGs (italic variables, sub- and
  superscripts, fractions, square roots, tilde and hat accents, norms, upright operator names such
  as cos and arg min), measured with the embedded fonts so formulas can be centred and boxed.
- `data.py`: the exact constructions and their checks.
- `figures.py`: the eleven figures.
- `generate.py`: entry point; writes `../../illustrations/kissing_svg/*.svg`.
