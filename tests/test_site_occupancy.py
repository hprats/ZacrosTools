import numpy as np
import pytest

from zacrostools.custom_exceptions import EnergeticsModelError, KMCOutputError
from zacrostools.kmc_output import KMCOutput


@pytest.fixture
def surface(tmp_path, monkeypatch):
    (tmp_path / 'simulation_input.dat').write_text(
        'random_seed 123456\ntemperature 500\npressure 0\nn_gas_species 0\n'
        'n_surf_species 1\nsurf_specs_names X*\nsurf_specs_dent 2\nfinish\n')
    (tmp_path / 'general_output.txt').touch()
    (tmp_path / 'lattice_input.dat').write_text('lattice periodic_cell\n')
    monkeypatch.setattr('zacrostools.kmc_output.parse_general_output_file', lambda **kw: {
        'n_sites': 10, 'area': 20., 'site_types': {'top': 4, 'bridge': 6}, 'cpu_time': 1.})

    def read(population=2, modes=('top bridge',), state='1 X* 2\n1 X* 1'):
        (tmp_path / 'energetics_input.dat').write_text(''.join(
            f'cluster mode{i}\nsites 2\nsite_types {mode}\nlattice_state\n{state}\n'
            'cluster_eng -1\nend_cluster\n' for i, mode in enumerate(modes)))
        (tmp_path / 'specnum_output.txt').write_text(
            'Entry Nevents Time Temperature Energy X*\n'
            f'1 0 0 500 0 0\n2 10 1 500 -1 {population}\n')
        return KMCOutput(str(tmp_path))

    return read


def test_reversed_dentates_have_same_site_counts(surface):
    result = surface(modes=('top bridge', 'bridge top'))
    assert result.ambiguous_site_types == {}
    np.testing.assert_allclose(result.total_coverage, [0, 40])
    np.testing.assert_allclose(result.total_coverage_per_site_type['top'], [0, 50])
    np.testing.assert_allclose(result.total_coverage_per_site_type['bridge'], [0, 100 / 3])


def test_ambiguous_binding_preserves_overall_coverage(surface):
    with pytest.warns(UserWarning, match='ambiguous site occupancy'):
        result = surface(modes=('top bridge', 'top top'))
    assert set(result.ambiguous_site_types['X*']) == {'top', 'bridge'}
    np.testing.assert_allclose(result.total_coverage, [0, 40])
    for site in ('top', 'bridge'):
        np.testing.assert_allclose(result.total_coverage_per_site_type[site], [0, np.nan])
        assert result.dominant_ads_per_site_type[site] is None


@pytest.mark.parametrize('count, message', [
    (-1, 'invalid population'), (1.5, 'invalid population'),
    (5, 'site type top'), (6, 'the lattice')])
def test_impossible_populations(surface, count, message):
    with pytest.raises(KMCOutputError, match=message):
        surface(population=count)


@pytest.mark.parametrize('state, message', [
    ('1 X* 1\n1 X* 1', 'Invalid dentate'),
    ('1 X* 1\n2 * 1', 'Incomplete dentates'),
    ('1 Y* 1\n1 Y* 2', 'Undeclared species')])
def test_invalid_binding_patterns(surface, state, message):
    with pytest.raises(EnergeticsModelError, match=message):
        surface(state=state)
