import shutil
from unittest.mock import patch

import numpy as np
import pytest
from matplotlib.colors import LogNorm

from tests._plot_data import axes, close_figures, make_scan, mesh_values
from zacrostools.custom_exceptions import PlotError
from zacrostools.heatmaps.coverage import plot_coverage
from zacrostools.heatmaps.cputime import plot_cputime
from zacrostools.heatmaps.energyslope import plot_energyslope
from zacrostools.heatmaps.finaltime import plot_finaltime
from zacrostools.heatmaps.issues import plot_issues
from zacrostools.heatmaps.phasediagram import plot_phasediagram
from zacrostools.heatmaps.selectivity import plot_selectivity
from zacrostools.heatmaps.tof import plot_tof

GRID = np.array([[1., 2., 3.], [4., 5., 6.]])
PRODUCTS = dict(main_product='CO2', side_products=['CH4'])


@pytest.fixture
def scan(tmp_path):
    return make_scan(tmp_path / 'scan')


def draw(fn, scan, **kwargs):
    ax = axes()
    # ContourSet exposes contour levels, not the original grid. Capture it while
    # still running the real contouring and colourbar code.
    with patch.object(ax, 'contourf', wraps=ax.contourf) as contour:
        artist = fn(ax, 'temperature', 'total_pressure', str(scan),
                    show_points=True, auto_title=True, **kwargs)
    assert artist.axes is ax
    assert ax.get_xscale() == 'linear' and ax.get_yscale() == 'log'
    assert ax.get_xlim() == pytest.approx((400, 600))
    assert ax.get_ylim() == pytest.approx((1, 10))
    assert len(ax.figure.axes) == 2
    assert ax.get_title()
    assert any(len(line.get_xdata()) == 6 for line in ax.lines)
    if contour.called:
        x, y, z = contour.call_args.args[:3]
        np.testing.assert_allclose(x, [[400, 500, 600]] * 2)
        np.testing.assert_allclose(y, [[1, 1, 1], [10, 10, 10]])
        values = np.ma.asarray(z, dtype=float).filled(np.nan)
    else:
        values = mesh_values(artist)
    return artist, values


@pytest.mark.parametrize('fn, options, expected', [
    (plot_cputime, {}, GRID * 10),
    (plot_cputime, {'levels': [1, 10, 100]}, GRID * 10),
    (plot_finaltime, {}, GRID),
    (plot_finaltime, {'levels': [.1, 1, 10]}, GRID),
    (plot_coverage, {'surf_spec': 'A*'}, GRID * 10),
    (plot_coverage, {'surf_spec': ['A*', 'B*']}, GRID * 10 + 30),
    (plot_coverage, {'surf_spec': 'all', 'weights': 'time'}, GRID * 10 + 30),
    (plot_selectivity, PRODUCTS, GRID * 10),
    (plot_selectivity, dict(PRODUCTS, levels=[20, 30, 40, 50]), np.clip(GRID * 10, 20, 50)),
    (plot_issues, {'analysis_range': [0, 100]}, [[.5, .5, .5], [.5, .5, -.5]]),
    (plot_phasediagram, {'min_coverage': 65}, [[np.nan]*3, [.5]*3]),
    (plot_phasediagram, {'tick_labels': {'both': ['A*', 'B*']}, 'min_coverage': 0},
     np.full((2, 3), .5)),
])
def test_scan_values(scan, fn, options, expected):
    _, values = draw(fn, scan, **options)
    np.testing.assert_allclose(values, expected)


@pytest.mark.parametrize('levels', [None, [1.e-12, 1.e-10, 1.e-8]])
def test_energy_slope(scan, levels):
    artist, values = draw(plot_energyslope, scan, levels=levels)
    assert isinstance(artist.norm, LogNorm)
    expected = GRID * 1.e-11
    expected[1, 2] = 1.e-8
    np.testing.assert_allclose(values, expected, rtol=1.e-6, atol=0)


def test_tof_maximum_and_clipping(scan):
    artist, values = draw(plot_tof, scan, gas_spec='CO2', show_max=True)
    np.testing.assert_allclose(values, GRID)
    assert isinstance(artist.norm, LogNorm)
    star, = [line for line in artist.axes.lines if line.get_marker() == '*']
    np.testing.assert_allclose(star.get_xydata(), [[600, 10]])
    _, clipped = draw(plot_tof, scan, gas_spec='CO2', levels=[2, 3, 4, 5])
    np.testing.assert_allclose(clipped, np.clip(GRID, 2, 5))


def test_missing_job_and_low_production(scan):
    shutil.rmtree(scan / 'case_3')  # k=4
    _, values = draw(plot_tof, scan, gas_spec='CO2', min_molec=40)
    np.testing.assert_allclose(values, [[np.nan, 2, 3], [np.nan, 5, 6]])
    with pytest.raises(PlotError, match='No valid rates'):
        plot_tof(axes(), 'temperature', 'total_pressure', str(scan), 'CO2', min_molec=1000)


@pytest.mark.parametrize('fn, options', [
    (plot_tof, {'gas_spec': 'CO2'}), (plot_coverage, {'surf_spec': 'all'}),
    (plot_selectivity, PRODUCTS), (plot_cputime, {}), (plot_finaltime, {}),
    (plot_issues, {'analysis_range': [0, 100]}), (plot_phasediagram, {}),
    (plot_energyslope, {}),
])
def test_empty_missing_and_duplicate_scans(tmp_path, fn, options):
    path = tmp_path / 'scan'

    def render():
        fn(axes(), 'temperature', 'total_pressure', str(path), **options)

    with pytest.raises(ValueError, match='does not exist'):
        render()
    path.mkdir()
    with pytest.raises(ValueError, match='empty'):
        render()
    path.rmdir()
    make_scan(path)
    shutil.copytree(path / 'case_1', path / 'duplicate')
    with pytest.raises(PlotError, match='same values'):
        render()


@pytest.mark.parametrize('name', ['A', 'unknown*'])
def test_invalid_phase_group(scan, name):
    with pytest.raises(ValueError, match='not found'):
        plot_phasediagram(axes(), 'temperature', 'total_pressure', str(scan),
                          tick_labels={'invalid': [name]})
