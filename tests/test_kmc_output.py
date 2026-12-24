"""Small end-to-end KMCOutput examples with known rates and occupancies."""
import numpy as np
import pytest

from zacrostools.custom_exceptions import EnergeticsModelError, KMCOutputError
from zacrostools.kmc_output import KMCOutput, check_default_lattice, get_dentate_types


@pytest.fixture
def job(tmp_path):
    (tmp_path / 'simulation_input.dat').write_text(
        'random_seed 123456\ntemperature 500\npressure 1\nn_gas_species 4\n'
        'gas_specs_names A B C D\ngas_molar_fracs 1 0 0 0\nn_surf_species 2\n'
        'surf_specs_names X* Y*\nsurf_specs_dent 1 2\nfinish\n')
    (tmp_path / 'lattice_input.dat').write_text(
        'lattice default_choice\nrectangular_periodic 1.0 5 4\nend_lattice\n')
    (tmp_path / 'general_output.txt').write_text(
        'ZACROS 5.0\nLattice setup:\nLattice surface area: 20\n'
        'Total number of lattice sites: 20\nNumber of site types: 1\n'
        'Site type names and total number of sites of that type:\nStTp1 (20)\n'
        'Performance facts:\nElapsed CPU time: 12.5 seconds\n')
    # Irregular sample times, nonzero count offsets, and a bidentate adsorbate.
    (tmp_path / 'specnum_output.txt').write_text(
        'Entry Nevents Time Temperature Energy X* Y* A B C D\n'
        '1 100 0 500 -20 2 3 -8 6 2 1\n'
        '2 120 1 500 -24 4 2 -12 9 3 1\n'
        '3 180 4 500 -36 8 1 -24 18 6 1\n')
    return tmp_path


def replace(path, old, new):
    text = path.read_text()
    assert old in text
    path.write_text(text.replace(old, new))


def test_production_and_area_normalised_rates(job):
    result = KMCOutput(path=str(job))
    assert result.cpu_time == 12.5
    assert result.total_production == {'A': -16, 'B': 12, 'C': 4, 'D': 0}
    assert result.tof == pytest.approx({'A': -.20, 'B': .15, 'C': .05, 'D': 0.})
    assert result.get_selectivity('B', ['C', 'D']) == pytest.approx(75.)
    assert result.get_selectivity('C', ['B']) == pytest.approx(25.)
    assert np.isnan(result.get_selectivity('D', []))


def test_coverage_and_energy_use_different_denominators(job):
    replace(job / 'general_output.txt', 'area: 20', 'area: 40')
    result = KMCOutput(str(job), weights='time')
    np.testing.assert_allclose(result.coverage['Y*'], [30, 20, 10])
    np.testing.assert_allclose(result.total_coverage, [40, 40, 50])
    assert result.av_total_coverage == pytest.approx(40.)
    assert result.dominant_ads == 'Y*'
    assert result.final_energy == pytest.approx(-.9)
    assert result.av_energy == pytest.approx(-.575)
    assert result.energyslope == pytest.approx(.005)
    assert result.tof['B'] == pytest.approx(.075)


def test_constant_event_count(job):
    path = job / 'specnum_output.txt'
    replace(path, '2 120', '2 100')
    replace(path, '3 180', '3 100')
    result = KMCOutput(str(job), weights='nevents')
    assert np.isnan(result.energyslope)
    assert np.isnan(result.av_energy)


def test_zero_duration_nan_does_not_contaminate_time_average(job):
    replace(job / 'specnum_output.txt', '2 120 1', '2 120 0')
    result = KMCOutput(str(job))
    assert result.get_average(np.array([np.nan, 3., 9.]), 'time') == pytest.approx(3.)
    assert np.isnan(result.get_average(np.array([3., np.nan, 9.]), 'time'))


def test_bad_weight(job):
    with pytest.raises(KMCOutputError, match='weights'):
        KMCOutput(str(job), weights='temperature')


@pytest.mark.parametrize('filename, old, new, message', [
    ('simulation_input.dat', 'dent 1 2', 'dent 1 0', 'denticities'),
    ('general_output.txt', 'StTp1 (20)', 'StTp1 (0)', 'site capacities'),
    ('specnum_output.txt', 'X* Y*', 'X* X*', 'surface species'),
    ('specnum_output.txt', 'X* Y*', 'X* Z*', 'surface species'),
])
def test_inconsistent_surface_metadata(job, filename, old, new, message):
    replace(job / filename, old, new)
    with pytest.raises(KMCOutputError, match=message):
        KMCOutput(str(job))


@pytest.mark.parametrize('reader', [KMCOutput, check_default_lattice, get_dentate_types])
def test_missing_job_path(reader):
    with pytest.raises(TypeError, match='job_path'):
        reader()


def test_default_dentates(job):
    assert check_default_lattice(path=str(job))
    assert get_dentate_types(path=str(job)) == {'X*': ['StTp1'], 'Y*': ['StTp1', 'StTp1']}


def test_dentate_order_and_binding_ambiguity(job):
    (job / 'lattice_input.dat').write_text('lattice periodic_cell\n')
    (job / 'energetics_input.dat').write_text(
        'cluster point\nsites 1\nsite_types top\nlattice_state\n1 X* 1\nend_cluster\n'
        'cluster pair\nsites 2\nsite_types top hollow\nlattice_state\n1 Y* 2\n1 Y* 1\nend_cluster\n')
    assert not check_default_lattice(str(job))
    assert get_dentate_types(str(job)) == {'X*': ['top'], 'Y*': ['hollow', 'top']}
    (job / 'mechanism_input.dat').write_text(
        'reversible_step hop\nsites 2\nsite_types top hollow\n'
        'initial\n1 X* 1\n2 * 1\nfinal\n1 * 1\n2 X* 1\nend_reversible_step\n')
    with pytest.raises(EnergeticsModelError, match='No unique site mapping'):
        get_dentate_types(str(job))


def test_unresolved_site_types_preserve_overall_coverage(job):
    replace(job / 'general_output.txt', 'site types: 1', 'site types: 2')
    replace(job / 'general_output.txt', 'StTp1 (20)', 'top (10)\nhollow (10)')
    (job / 'lattice_input.dat').write_text('lattice periodic_cell\n')
    with pytest.warns(UserWarning, match='ambiguous site occupancy'):
        result = KMCOutput(str(job), weights='time')
    assert result.av_total_coverage == pytest.approx(40.)
    assert set(result.ambiguous_site_types) == {'X*', 'Y*'}
    for site in ('top', 'hollow'):
        assert np.isnan(result.av_total_coverage_per_site_type[site])
        assert result.dominant_ads_per_site_type[site] is None
