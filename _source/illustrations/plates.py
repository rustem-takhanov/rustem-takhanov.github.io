"""Shared helpers for the modules that describe several figure plates at once.

A plate module keeps a ``PLATES`` dictionary (paper slug -> plate) and pre-generated SVG files in a
folder next to it. Nothing here draws anything: the files are made by the scripts in ``_source/tools``.
"""
import re

ORANGE = '#d45d27'
MAGENTA = '#bd3479'
GOLD = '#b0840b'
VIOLET = '#6b4bc0'
TEAL = '#1d7f86'
INK = '#15202b'
SLATE = '#536171'
STEEL = '#a3b5c7'

_SIZE = re.compile(r'<svg\b[^>]*?\swidth="([0-9.]+)"[^>]*?\sheight="([0-9.]+)"')


def svg_size(path):
    with open(path, encoding='utf-8') as handle:
        match = _SIZE.search(handle.read(600))
    if not match:
        raise ValueError(f'No width and height in {path}')
    return int(float(match.group(1))), int(float(match.group(2)))


def fig(folder, file, **fields):
    """A figure entry of a plate; the pixel size is read from the SVG file itself."""
    path = folder / file
    if not path.is_file():
        raise FileNotFoundError(f'Missing plate figure {file} in {folder.name}; run the figure script in _source/tools')
    width, height = svg_size(path)
    return {'file': file, 'w': width, 'h': height, **fields}


def plate_files(plate):
    return [plate['hero']['file']] + [f['file'] for f in plate['figs']]


def entries(plates, folder):
    """The dictionary a module's build_figures() returns."""
    return {slug: {'plate': plate, 'files': [folder / name for name in plate_files(plate)],
                   'source_url': plate['source_url']}
            for slug, plate in plates.items()}
