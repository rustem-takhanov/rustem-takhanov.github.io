# Figure scripts

The site build does not run anything in this folder. It copies finished SVG files from
`illustrations/*_svg/`, and the words of each plate (title, captions, ledger, tables, notes)
live in the matching module of `illustrations/`. The scripts here produce those SVG files.
Each one computes what it draws, checks it, and stops with an error if a check fails.

## Running

From the source root (the folder that contains the site's build script):

```bash
KISSING_FONT_DIR=/path/to/fonts python3 tools/constraints_figures.py            # every plate of the script
KISSING_FONT_DIR=/path/to/fonts python3 tools/learning_figures.py pairwise-independence   # one plate
```

`KISSING_FONT_DIR` points at a folder with checkouts of the IBM Plex and STIX fonts, as
described in `kissing_figures/README.md`. Requirements: Python 3.9+, NumPy, fontTools and
Matplotlib (for its bundled STIX font only); `kernels_figures.py` also needs SciPy and
`learning_figures.py` Pillow. With the same font checkouts and library versions the files are
reproduced byte for byte.

## Scripts and what they write

| Script | Plates (publication slugs) | Folder in `illustrations/` |
| --- | --- | --- |
| `constraints_figures.py` | minimum-cost-homomorphism, extensions-minimum-cost-homomorphism | `constraints_svg/` |
| `hybrid_figures.py` | hybrid-csp-structural-restrictions, hybrid-vcsps, induced-fixed-template-csps | `constraints_svg/` |
| `closure_figures.py` | csp-densification-sparsification, generalized-pattern-partition | `constraints_svg/` |
| `kernels_figures.py` | mercer-uniform-convergence, kernel-entropy | `kernels_svg/` |
| `crf_figures.py` | pattern-based-crfs, crfs-and-grammars | `language_svg/` |
| `language_figures.py` | patterns-versus-characters, syllable-aware-language-models, reusing-subword-weights, regularizing-scrn, context-and-word-vectors | `language_svg/` |
| `learning_figures.py` | sample-monotonization, dimension-reduction-distributions, autoencoders-jacobian-rank, gradient-descent-high-frequency, pairwise-independence | `learning_svg/` |
| `latin_cubes_figures.py` | latin-cubes-4320 | `latin_cubes_svg/` |
| `kissing_figures/generate.py` | the four kissing-number plates | `kissing_svg/` |
| `modular_bits_figures.py` | learning-from-modular-bits and the home-page thumbnail | `modular_bits_svg/` |
| `multilayer_rf_figures.py` | multi-layer-random-features | `multilayer_rf_svg/` |
| `conditional_krr_figures.py` | conditional-krr | `conditional_krr_svg/` |
| `intrinsic_dimensions_figures.py`, `gradient_informativeness_figures.py` | the two interactive study pages | `*_assets/` |

The hero figure of a plate is `<slug>.svg`; companion figures are `<slug>-<name>.svg`.

## Shared helpers

- `kissing_figures/capdraw.py`: the SVG document with embedded font subsets and the palette.
- `kissing_figures/platemath.py`: a small formula typesetter for the labels inside figures.
- `platekit.py`: charts (`Axes`), graphs, grids, arrows, legends and the command-line runner
  used by the eight scripts in the upper part of the table.

## What the scripts check

Worked examples are verified before anything is drawn, by exhaustive enumeration or by a second
method: for example all 3⁶ assignments of the minimum cost homomorphism instance, every
homomorphism and pair of solutions of the induced-template example, all subsets of constraints
of the densification example, all 3¹² sequences of the pattern example, all 4¹⁰ sequences of
the random field, and unit length, largest inner product ½, antipodality and the frame
identity for the 4320 points of the Latin-cube arrangement. Numbers taken from published
tables are written in the scripts next to the table they come from.
