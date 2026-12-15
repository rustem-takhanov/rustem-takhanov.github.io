"""Publication diagrams and figure sets used by the static site builder."""
from . import kissing, latin_cubes, kernels, multilayer_rf, conditional_krr, intrinsic_dimensions, gradient_informativeness, constraints, language, learning, modular_bits


def build_illustrations():
    figures = {}
    for module in (kissing, latin_cubes, kernels, multilayer_rf, conditional_krr, intrinsic_dimensions, gradient_informativeness, constraints, language, learning, modular_bits):
        group = module.build_figures()
        overlap = figures.keys() & group.keys()
        if overlap:
            raise ValueError(f'Duplicate paper illustrations: {overlap}')
        figures.update(group)
    return figures
