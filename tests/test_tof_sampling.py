import warnings

import numpy as np
import pytest

from zacrostools.custom_exceptions import PlotError
from zacrostools.detect_issues import detect_issues
from zacrostools.heatmaps.tof import plot_tof
from zacrostools.kmc_output import KMCOutput
from zacrostools.read_scan import read_scan


@pytest.fixture
def job(tmp_path, monkeypatch):
    folder = tmp_path / 'case'
    folder.mkdir()
    (folder / 'simulation_input.dat').write_text(
        'random_seed 123456\ntemperature 500\npressure 1\nn_gas_species 2\n'
        'gas_specs_names A B\ngas_molar_fracs 1 0\nn_surf_species 1\n'
        'surf_specs_names X*\nsurf_specs_dent 1\nfinish\n')
    (folder / 'lattice_input.dat').write_text('lattice default_choice\n')
    (folder / 'general_output.txt').touch()
    monkeypatch.setattr('zacrostools.kmc_output.parse_general_output_file', lambda **kw: {
        'n_sites': 100, 'area': 100., 'site_types': {'StTp1': 100}, 'cpu_time': 1.})
    return folder


def write_counts(job, samples):
    rows = [f'{i+1} {i} {t} 500 -5 5 {a} {b}\n' for i, (t, a, b) in enumerate(samples)]
    (job / 'specnum_output.txt').write_text(
        'Entry Nevents Time Temperature Energy X* A B\n' + ''.join(rows))


@pytest.mark.parametrize('samples', [[(1, 2, 0)], [(1, 2, 0), (1, 3, 0)]])
def test_insufficient_time(job, samples):
    write_counts(job, samples)
    with pytest.warns(RuntimeWarning, match='two distinct') as caught:
        result = KMCOutput(str(job), weights='time')
    assert len(caught) == 1
    for gas in ('A', 'B'):
        assert np.isnan(result.tof[gas])
        assert np.isnan(result.total_production[gas])
    assert np.isnan(result.get_selectivity('A', ['B']))
    np.testing.assert_array_equal(result.production['A'], [row[1] for row in samples])
    assert result.coverage['X*'][-1] == 5
    if len(samples) == 1:
        assert result.av_energy == -.05
    else:
        assert np.isnan(result.av_energy)
        with pytest.warns(RuntimeWarning, match='two distinct'):
            assert detect_issues(str(job), [0, 100])


@pytest.mark.parametrize('duration', [1., 1e20])
def test_resolved_rates(job, duration):
    write_counts(job, [(0, 4, 3), (duration, 3, 4)])
    result = KMCOutput(str(job))
    assert result.total_production == {'A': -1, 'B': 1}
    for gas, sign in [('A', -1), ('B', 1)]:
        assert result.tof[gas] == pytest.approx(sign / (100 * duration), abs=0, rel=1e-10)


def test_constant_counts_and_narrow_window(job):
    write_counts(job, [(0, 7, 0), (1, 7, 0)])
    result = KMCOutput(str(job))
    assert result.tof == result.total_production == {'A': 0., 'B': 0.}
    with pytest.warns(RuntimeWarning, match='two distinct'):
        scan = read_scan(str(job.parent), analysis_range=[90, 100])
    assert np.isnan(scan.loc['case', 'tof_A'])
    assert scan.loc['case', 'avcov_StTp1_X*'] == 5
    with pytest.warns(RuntimeWarning, match='two distinct'), pytest.raises(PlotError, match='No valid rates'):
        plot_tof(None, 'temperature', 'total_pressure', str(job.parent), 'A',
                 analysis_range=[90, 100], show_max=True, min_molec=0)


def test_no_warning_without_gases(job):
    path = job / 'simulation_input.dat'
    path.write_text(path.read_text().replace(
        'n_gas_species 2\ngas_specs_names A B\ngas_molar_fracs 1 0', 'n_gas_species 0'))
    (job / 'specnum_output.txt').write_text(
        'Entry Nevents Time Temperature Energy X*\n1 0 0 500 -5 5\n')
    with warnings.catch_warnings():
        warnings.simplefilter('error', RuntimeWarning)
        result = KMCOutput(str(job))
    assert result.tof == result.total_production == result.production == {}


@pytest.mark.parametrize('weights, expected', [
    ('time', 90.), ('nevents', 50.), (None, 40.)])
def test_residence_time_weighting(job, weights, expected):
    # Occupied during [1, 10) and [11, 20), i.e. 18 of 20 seconds.
    (job / 'specnum_output.txt').write_text(
        'Entry Nevents Time Temperature Energy X* A B\n'
        '1 0 0 500 0 0 0 0\n'
        '2 1 1 500 -100 100 0 0\n'
        '3 2 10 500 0 0 0 0\n'
        '4 3 11 500 -100 100 0 0\n'
        '5 4 20 500 0 0 0 0\n')
    result = KMCOutput(str(job), weights=weights)
    assert result.av_coverage['X*'] == pytest.approx(expected)
    assert result.av_coverage_per_site_type['StTp1']['X*'] == pytest.approx(expected)
    assert result.av_energy == pytest.approx(-expected / 100)


def test_event_weights_use_interval_end(job):
    (job / 'specnum_output.txt').write_text(
        'Entry Nevents Time Temperature Energy X* A B\n'
        '1 0 0 500 0 0 0 0\n'
        '2 1 1 500 -1 1 0 0\n'
        '3 4 2 500 -2 2 0 0\n')
    assert KMCOutput(str(job), weights='nevents').av_coverage['X*'] == pytest.approx(1.75)
