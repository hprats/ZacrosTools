"""Use independent energy and clock traces to isolate the two diagnostics."""
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pytest

from zacrostools.detect_issues import detect_issues


def flagged(times, energies, events=None, **options):
    if events is None:
        events = np.arange(len(times))
    trace = SimpleNamespace(time=np.asarray(times), energy=np.asarray(energies),
                            nevents=np.asarray(events))
    with patch('zacrostools.detect_issues.KMCOutput', return_value=trace) as reader:
        result = detect_issues('run', [20, 90], range_type='nevents', **options)
    reader.assert_called_once_with(job_path='run', analysis_range=[20, 90], range_type='nevents')
    return bool(result)


@pytest.mark.parametrize('slope, expected', [
    (0., False), (2e-10, False), (1e-9, True), (-1e-9, True)])
def test_absolute_energy_drift_per_event(slope, expected):
    events = np.arange(10) * 10000
    assert flagged(events / 5, -2 + slope * events, events) is expected
    assert not flagged(events / 5, -2 + slope * events, events, energy_slope_thr=2e-9)


def test_nonlinear_clock():
    # For these four samples the linear fit has R² between 0.6 and 0.95.
    times = [0, 1, 2, 12]
    energy = [-1.] * 4
    assert flagged(times, energy)
    assert not flagged(times, energy, time_r2_thr=.6)


@pytest.mark.parametrize('times, events', [
    ([1, 1, 1], [1, 2, 3]), ([1, 2, 3], [4, 4, 4])])
def test_no_span(times, events):
    assert flagged(times, [0., 0., 0.], events)


def test_single_observation():
    with pytest.warns(UserWarning, match='Not enough data'):
        assert flagged([2.], [-1.])


def test_uniform_subsampling_preserves_endpoints():
    events = np.arange(201)
    assert not flagged(events * .01, np.ones(201), max_points=5)
    energy = np.zeros(201)
    energy[-1] = 1.
    assert flagged(events * .01, energy, max_points=5)
