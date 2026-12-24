"""Regression cases for automatic colour limits and invalid comparisons."""
import numpy as np
import pytest
from matplotlib.colors import SymLogNorm

from tests._plot_data import axes, close_figures, make_scan, mesh_values
from zacrostools.custom_exceptions import PlotError
from zacrostools.heatmaps.dtime import plot_dtime
from zacrostools.heatmaps.dtof import plot_dtof


def render(tmp_path, fn, reference=2, **options):
    main = make_scan(tmp_path / 'main')
    ref = make_scan(tmp_path / 'ref', rates=[reference]*6, times=[reference]*6)
    if fn is plot_dtof:
        options['gas_spec'] = 'CO2'
    return fn(axes(), 'temperature', 'total_pressure', str(main),
              scan_path_ref=str(ref), **options)


@pytest.mark.parametrize('fn', [plot_dtof, plot_dtime])
@pytest.mark.parametrize('reference', [2, 8])
def test_auto_ratio_preserves_both_extremes(tmp_path, fn, reference):
    mesh = render(tmp_path, fn, reference, difference_type='ratio')
    expected = np.arange(1, 7).reshape(2, 3) / reference
    np.testing.assert_allclose(mesh_values(mesh), expected)
    assert mesh.norm(1.) == pytest.approx(.5)
    mesh.figure.canvas.draw()


def test_speedup_does_not_collapse_to_one(tmp_path):
    mesh = render(tmp_path, plot_dtime, difference_type='speedup')
    np.testing.assert_allclose(mesh_values(mesh), [[1, 1, 1.5], [2, 2.5, 3]])


def test_all_negative_time_differences(tmp_path):
    mesh = render(tmp_path, plot_dtime, 8, scale='log')
    assert isinstance(mesh.norm, SymLogNorm)
    assert mesh.norm(-7.) < mesh.norm(-2.) < mesh.norm(0.)
    mesh.figure.canvas.draw()


@pytest.mark.parametrize('fn', [plot_dtof, plot_dtime])
def test_invalid_mode_is_not_a_missing_result(tmp_path, fn):
    with pytest.raises(ValueError, match='difference_type'):
        render(tmp_path, fn, difference_type='typo')


def test_no_matching_reference_jobs(tmp_path):
    main = make_scan(tmp_path / 'main')
    ref = tmp_path / 'ref'
    ref.mkdir()
    (ref / 'unrelated').mkdir()
    with pytest.raises(PlotError, match='No valid'):
        plot_dtime(axes(), 'temperature', 'total_pressure', str(main), str(ref))
