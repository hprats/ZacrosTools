import numpy as np
import pytest

from zacrostools._analysis import get_analysis_indices
from zacrostools.custom_exceptions import KMCOutputError
from zacrostools.kmc_output import KMCOutput
from zacrostools.procstat_output import parse_procstat_output_file
from zacrostools.specnum_output import parse_specnum_output_file


@pytest.fixture
def job(tmp_path, monkeypatch):
    (tmp_path / 'simulation_input.dat').write_text(
        'random_seed 123456\ntemperature 500\npressure 1\nn_gas_species 1\n'
        'gas_specs_names A\ngas_molar_fracs 1\nn_surf_species 1\n'
        'surf_specs_names X*\nsurf_specs_dent 1\nfinish\n')
    (tmp_path / 'lattice_input.dat').write_text('lattice default_choice\n')
    for module in ('kmc_output', 'procstat_output'):
        monkeypatch.setattr(f'zacrostools.{module}.parse_general_output_file', lambda *args, **kw: {
            'n_sites': 100, 'area': 100., 'site_types': {'StTp1': 100}, 'cpu_time': 1.})
    (tmp_path / 'specnum_output.txt').write_text(
        'Entry Nevents Time Temperature Energy X* A\n' +
        ''.join(f'{i} {t*t} {t} 500 -5 5 {t}\n'
                for i, t in enumerate(range(0, 101, 10), 1)))
    (tmp_path / 'procstat_output.txt').write_text(
        'Overall hop_fwd hop_rev\n' +
        ''.join(f'configuration {i} {t*t} {t}\n0 0 0\n{t*t} {t*t} 0\n'
                for i, t in enumerate(range(0, 101, 20), 1)))
    return tmp_path


@pytest.mark.parametrize('axis, bounds', [('time', [25, 95]), ('nevents', [9, 81])])
def test_different_sampling_intervals(job, axis, bounds):
    result = KMCOutput(str(job), analysis_range=bounds, range_type=axis)
    assert (result.initial_time, result.final_time, result.delta_time) == (30, 90, 60)
    assert (result.initial_nevents, result.final_nevents, result.delta_nevents) == (900, 8100, 7200)
    assert result.n_observations == 7
    df, dt, dn, area = parse_procstat_output_file(job, bounds, axis)
    assert (dt, dn, area) == (40, 4800, 100)
    assert df.loc['hop', 'noccur_net'] == 4800


@pytest.mark.parametrize('axis', ['time', 'nevents'])
def test_empty_window(job, axis):
    with pytest.raises(KMCOutputError, match='specnum_output.txt.*analysis_range'):
        KMCOutput(str(job), analysis_range=[45, 46], range_type=axis)
    with pytest.raises(KMCOutputError, match='procstat_output.txt.*analysis_range'):
        parse_procstat_output_file(job, [45, 46], axis)


def test_one_observation(job):
    with pytest.warns(RuntimeWarning, match='two distinct'):
        result = KMCOutput(str(job), analysis_range=[40, 40])
    assert result.n_observations == 1
    assert result.delta_time == result.delta_nevents == 0
    assert np.isnan(result.tof['A'])
    with pytest.raises(KMCOutputError, match='two observations'):
        parse_procstat_output_file(job, [40, 40], 'time')


def test_file_specific_endpoint(job):
    path = job / 'procstat_output.txt'
    path.write_text('\n'.join(path.read_text().splitlines()[:-3]))
    assert parse_procstat_output_file(job, [50, 100], 'time')[1] == 40
    assert KMCOutput(str(job), analysis_range=[50, 100]).delta_time == 50


def test_repeated_inclusive_boundaries():
    values = np.array([0, 29, 29, 58, 58, 100])
    assert get_analysis_indices(values, [29, 58], 'time', 'test') == (1, 5)


@pytest.mark.parametrize('bounds, axis', [
    ([80, 20], 'time'), ([0, 101], 'nevents'), ([0], 'time'), ([0, 100], 'bad')])
def test_invalid_arguments(job, bounds, axis):
    with pytest.raises(ValueError):
        parse_specnum_output_file(job / 'specnum_output.txt', bounds, axis)
    with pytest.raises(ValueError):
        parse_procstat_output_file(job, bounds, axis)
