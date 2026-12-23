# Rustem Takhanov — academic website

A custom, dependency-free static site inspired by the AcademicPages layout. The top navigation is Publications, Talks, Teaching, Miscellaneous, and Links, in that order. The name returns to the home page.

## Editing

- `content/publications.json`: all 31 publications, short descriptions, authors, topics, resource links, and optional media.
- `content/talks.json`: additional talks, conference links, and video recordings.
- `content/teaching.json`: the lecture archive from the original website.
- `content/lecture_videos.json`: COVID-era lecture recordings, grouped by topic, with Russian-language recordings identified.
- `content/press.json`: the In Press list, with original headlines, publishers, dates, and article links.
- `content/site.json`: the intended GitHub Pages URL used in the downloadable package's canonical links and sitemap.
- `build.py`: page templates, profile information, and general page content.
- `illustrations/`: research diagrams, plots, captions, and source links for all 31 paper pages. The build writes the figures to `dist/assets/papers/` using only the Python standard library.
- `illustrations/kissing.py` and `illustrations/kissing_svg/`: the figure plates of the four kissing-number papers (captions, ledgers, notes and pre-generated SVG files). The SVG files are produced by `tools/kissing_figures/` (NumPy and fontTools needed there only); see its README.
- `illustrations/conditional_krr.py` and `illustrations/conditional_krr_svg/`: the figure plate for Conditional KRR (captions, ledger, notes and three pre-generated SVG files). The SVG files are produced by `tools/conditional_krr_figures.py`, which computes the paper’s Fourier example, checks Theorem 3.2 and the cost-of-conditioning statistics it draws and takes about two minutes (NumPy, fontTools and Matplotlib, with the fonts described in `tools/kissing_figures/README.md`).
- `illustrations/intrinsic_dimensions.py` and `illustrations/intrinsic_dimensions_assets/` contain the finite Sierpiński carpet example, the five fractal comparisons, and the sphere experiments. Run `python tools/intrinsic_dimensions_figures.py` with NumPy and Matplotlib to regenerate the landmark maps. Add `--paper takhanov26a.pdf` to extract the eight original vector plots from the AISTATS PDF with PyMuPDF.
- `illustrations/gradient_informativeness.py` and its assets contain the Figure 2 comparison, the two-factor diagram, and both applications. Run `python tools/gradient_informativeness_figures.py` with NumPy and Matplotlib to regenerate the common-scale and close-up curves. Pass `--paper` the arXiv v1 PDF to extract the original Figure 2 panels with PyMuPDF.
- `illustrations/modular_bits.py` and `illustrations/modular_bits_svg/`: the figure plate for Learning from Modular Bits (captions, ledger, notes and three pre-generated SVG files) and the wheel thumbnail shown on the home page (a fourth SVG file). The SVG files are produced by `tools/modular_bits_figures.py`, which checks every toy instance it draws and reuses the drawing helpers in `tools/kissing_figures/` (fontTools and Matplotlib needed there only; set `KISSING_FONT_DIR` as described in that folder's README).
- `illustrations/multilayer_rf.py` and `illustrations/multilayer_rf_svg/`: the figure plate for Multi-layer random features (captions, ledger, notes and three pre-generated SVG files). The SVG files are produced by `tools/multilayer_rf_figures.py`, which samples about three million random networks with fixed seeds, checks the numbers it draws and takes about two minutes (NumPy, fontTools and Matplotlib needed there only; set `KISSING_FONT_DIR` as for the other plates).
- `illustrations/plates.py`: the shared helper for the figure plates added on 2026-12-23 (palette names, the size of each SVG read from the file, the list of files of a plate).
- `illustrations/constraints.py`, `kernels.py`, `language.py`, `learning.py` and `latin_cubes.py`, with the folders `constraints_svg/`, `kernels_svg/`, `language_svg/`, `learning_svg/` and `latin_cubes_svg/`: the figure plates of the other 22 paper pages (titles, captions, ledgers, tables, notes and 49 pre-generated SVG files). The SVG files are produced by the scripts in `tools/` listed in `tools/README.md`; each script computes what it draws, checks it and stops if a check fails (NumPy, fontTools and Matplotlib needed there only, SciPy for the kernel figures and Pillow for the learning figures; set `KISSING_FONT_DIR` as for the other plates).
- `assets/style.css`: typography, color, spacing, and responsive layout.
- `assets/site.js`: publication filters, citation copying, opt-in media previews, and the interactive 24-cell.

Each build replaces the generated `dist/` directory to exclude obsolete pages,
figures, and temporary preview files. Make edits in the source directories above.
All text reads and writes use UTF-8 explicitly. The package contains 86 research SVGs and one PNG figure.

Run `python3 build.py`. The output is in `dist/`. It includes a portable GitHub Pages download in `dist/downloads/`.

Publication pages are real static HTML and work without JavaScript. JavaScript progressively adds search and filters, citation copying, and multimedia. All internal paths are relative, supporting both GitHub user sites and project sites. There are no analytics, cookies, external fonts, frameworks, or runtime dependencies. YouTube and Google Drive embeds load only when the visitor opens them.

## GitHub Pages

Extract `dist/downloads/rustem-takhanov-github-pages.zip` and upload its contents to the root of the intended repository. Set Settings → Pages → Deploy from a branch → main → /(root). Preserve `.nojekyll`. The package is configured for `https://rustem-takhanov.github.io/`; change `content/site.json` before exporting for a different public URL. The archive includes canonical URLs, a sitemap, and robots.txt; the private Sites preview remains unchanged. No GitHub repository was created or modified. See `GITHUB_PAGES.md` for the publishing and indexing steps.

The download includes editable source in `_source/`. Running its build script creates `_source/dist/downloads/rustem-takhanov-github-pages.zip`; extract and upload that new package to publish an update with refreshed sitemap and canonical URLs.

## Preview and hosting

The private Sites preview uses `dist/`. The tracked `.openai/hosting.json` preserves the preview project identity. Source is maintained in this project's Git repository.

## Extending multimedia

For a talk hosted on SlidesLive, set `video_provider: "slideslive"`, `video` to its presentation ID, and `video_url` to the full recording URL in `content/talks.json`. The recording panel opens SlidesLive in a new tab; the ICML recording restricts embedded playback to ICML’s domain.

Add a `video` field with a YouTube video ID, a `poster` field with a Google Drive file ID, or resources labeled Slides, Poster, or Code. The quaternionic paper uses `interactive: "24cell"`. Add custom figures to `assets/` and extend the relevant page template as needed.
