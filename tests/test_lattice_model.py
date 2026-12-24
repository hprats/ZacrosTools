"""Geometry and connectivity checks for the lattice reader and writer."""
import pytest

from zacrostools.custom_exceptions import LatticeModelError
from zacrostools.lattice_model import LatticeModel


def cell(**changes):
    options = dict(cell_vectors=((2., 0.), (0., 3.)), copies=[3, 5],
                   sites={'A': (0., 0.), 'B': (0.5, 0.)},
                   neighboring_structure='from_distances', max_distances={'B-A': 1.01})
    return LatticeModel('periodic_cell', **{**options, **changes})


@pytest.mark.parametrize('kind', ['triangular_periodic', 'rectangular_periodic', 'hexagonal_periodic'])
def test_default_round_trip(tmp_path, kind):
    lattice = LatticeModel('default_choice', kind, 2.51, [8, 12])
    lattice.write_lattice_input(tmp_path)
    restored = LatticeModel.from_file(tmp_path / 'lattice_input.dat')
    assert restored.lattice_type == 'default_choice'
    assert restored.default_lattice_type == kind
    assert restored.lattice_constant == pytest.approx(2.51)
    assert restored.copies == [8, 12]


def test_periodic_round_trip(tmp_path):
    links = {'1-2': ['self', 'east'], '2-1': ['north']}
    lattice = cell(neighboring_structure=links, max_distances=None,
                   cell_vectors=((2., 0.), (1., 3.)))
    lattice.write_lattice_input(tmp_path)
    restored = LatticeModel.from_file(tmp_path / 'lattice_input.dat')
    assert restored.cell_vectors == ((2., 0.), (1., 3.))
    assert restored.copies == [3, 5]
    assert restored.coordinate_type == 'direct'
    assert restored.sites == {'A': [(0., 0.)], 'B': [(0.5, 0.)]}
    assert restored.neighboring_structure == links


def test_repetition_preserves_periodic_bonds():
    lattice = cell()
    # Along each row the A and B sites alternate at unit spacing.
    assert lattice.neighboring_structure == {'1-2': ['self'], '2-1': ['east']}
    lattice.repeat_lattice_model(2, 1)
    assert lattice.cell_vectors == ((4., 0.), (0., 3.))
    assert lattice.sites == {'A': [(0., 0.), (.5, 0.)], 'B': [(.25, 0.), (.75, 0.)]}
    assert lattice.neighboring_structure == {
        '1-3': ['self'], '2-3': ['self'], '2-4': ['self'], '4-1': ['east']}


def test_site_edits_recompute_bonds():
    lattice = cell()
    lattice.change_site_type((.5, 0.), 'C')
    assert lattice.sites['C'] == [(.5, 0.)]
    assert not lattice.neighboring_structure  # No A-C cutoff.
    lattice.change_site_type((.5, 0.), 'B')
    assert len(lattice.neighboring_structure) == 2
    lattice.remove_site((.5, 0.))
    assert lattice.sites == {'A': [(0., 0.)]}
    assert not lattice.neighboring_structure
    with pytest.raises(LatticeModelError, match='No site'):
        lattice.remove_site((.5, 0.))


@pytest.mark.parametrize('changes', [
    {'copies': [1]}, {'cell_vectors': None}, {'sites': None},
    {'sites': {'A': (1.1, 0.)}}, {'coordinate_type': 'unknown'},
    {'max_distances': None}, {'max_distances': {'A-B': -1.}},
    {'neighboring_structure': {'1-2': 'invalid'}},
    {'neighboring_structure': {'bad': 'self'}}, {'neighboring_structure': None},
])
def test_bad_unit_cell(changes):
    with pytest.raises(LatticeModelError):
        cell(**changes)


@pytest.mark.parametrize('a, b', [(0, 1), (2, -1), (1.5, 2)])
def test_bad_repeat(a, b):
    with pytest.raises(LatticeModelError, match='positive integers'):
        cell().repeat_lattice_model(a, b)


@pytest.mark.parametrize('body, message', [
    ('# empty', 'No lattice block'), ('lattice', 'missing lattice type'),
    ('lattice explicit', 'explicit'), ('lattice unknown', 'Unsupported'),
    ('lattice default_choice\ntriangular_periodic 2.5 10', 'parameters'),
    ('lattice periodic_cell\ncell_vectors\n1 2 3', 'cell vector'),
    ('lattice periodic_cell\nsite_coordinates\n0', 'site coordinate'),
    ('lattice periodic_cell\nneighboring_structure\n1-2', 'neighboring structure'),
    ('lattice periodic_cell\nrepeat_cell 2 2', 'Missing site'),
])
def test_malformed_lattice(tmp_path, body, message):
    path = tmp_path / 'lattice_input.dat'
    path.write_text(body + ('\nend_lattice\n' if body.startswith('lattice') else ''))
    with pytest.raises(LatticeModelError, match=message):
        LatticeModel.from_file(path)
