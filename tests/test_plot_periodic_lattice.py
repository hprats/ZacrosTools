"""Direct coordinates and image bonds in a non-orthogonal unit cell."""
import numpy as np
import pytest
from matplotlib.colors import to_rgba

from tests._plot_data import axes, close_figures
from zacrostools.plot_periodic_lattice import plot_periodic_lattice


@pytest.mark.parametrize('split', [True, False])
@pytest.mark.parametrize('direction, offset', [
    ('east', [2, 0]), ('north', [1, 3]), ('southeast', [1, -3]), ('northeast', [3, 3])])
def test_periodic_images(tmp_path, split, direction, offset):
    path = tmp_path / 'lattice_input.dat'
    names = 'A\nB' if split else 'A B'
    path.write_text(
        '# skew cell\nlattice periodic_cell\ncell_vectors\n2 0\n1 3\nrepeat_cell 3 3\n'
        'coordinate_type direct\nn_cell_sites 2\nn_site_types 2\n'
        f'site_type_names {names}\nsite_types {names}\n'
        'site_coordinates\n0 0\n0.25 0.5\nneighboring_structure\n'
        f'1-2 self\n1-2 {direction}\n2-2 {direction}\nend_neighboring_structure\nend_lattice\n')
    supplied = axes() if split else None
    ax = plot_periodic_lattice(path, {'A': {'color': 'red', 'size': 42}},
                               ax=supplied, line_width=2.)
    if supplied is not None:
        assert ax is supplied
    origin = np.zeros(2)
    b = np.array([1., 1.5])
    image = b + offset
    # Both periodic bonds end at the same image, which should be drawn once.
    assert len(ax.collections) == 3
    np.testing.assert_allclose([c.get_offsets()[0] for c in ax.collections], [origin, b, image])
    np.testing.assert_allclose(ax.collections[0].get_facecolors()[0], to_rgba('red'))
    assert ax.collections[0].get_sizes()[0] == 42
    assert len(ax.lines) == 4
    for line, endpoints in zip(ax.lines[:3], [(origin, b), (origin, image), (b, image)]):
        np.testing.assert_allclose(line.get_xydata(), endpoints)
        assert line.get_linewidth() == 2.
    np.testing.assert_allclose(ax.lines[-1].get_xydata(), [[0, 0], [2, 0], [3, 3], [1, 3], [0, 0]])
    assert ax.get_aspect() == 1
