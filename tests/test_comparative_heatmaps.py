"""Numerical differences between two matching scans, including signed log maps."""
import shutil

import numpy as np
import pytest
from matplotlib.colors import BoundaryNorm, LogNorm, Normalize, SymLogNorm

from tests._plot_data import axes, close_figures, make_scan, mesh_values
from zacrostools.custom_exceptions import PlotError
from zacrostools.heatmaps.dtime import plot_dtime
from zacrostools.heatmaps.dtof import plot_dtof


@pytest.fixture
def scans(tmp_path):
    main = make_scan(tmp_path / 'main')
    ref = make_scan(tmp_path / 'ref', rates=[2]*6, times=[2]*6, drift=1)
    return main, ref


def compare(fn, scans, **options):
    main, ref = scans
    if fn is plot_dtof:
        options['gas_spec'] = 'CO2'
    return fn(axes(), 'temperature', 'total_pressure', str(main),
              scan_path_ref=str(ref), **options)


@pytest.mark.parametrize('fn', [plot_dtof, plot_dtime])
@pytest.mark.parametrize('mode, scale, norm', [
    ('absolute', 'lin', Normalize), ('absolute', 'log', SymLogNorm),
    ('relative', 'lin', Normalize), ('ratio', 'log', LogNorm)])
@pytest.mark.parametrize('nlevels', [0, 5])
def test_comparison_modes(scans, fn, mode, scale, norm, nlevels):
    # Both production rate and elapsed time vary from 1 to 6 against a reference of 2.
    expected = {
        'absolute': [[-1, 0, 1], [2, 3, 4]],
        'relative': [[-30, 0, 30], [30, 30, 30]],
        'ratio': [[.5, 1, 1.5], [2, 2.5, 3]],
    }[mode]
    limits = {}
    if mode == 'ratio':
        limits['max_dtof' if fn is plot_dtof else 'max_dtime'] = 10.
    mesh = compare(fn, scans, difference_type=mode, scale=scale, nlevels=nlevels,
                   auto_title=True, show_points=True, **limits)
    np.testing.assert_allclose(mesh_values(mesh), expected, atol=1e-12)
    assert type(mesh.norm) is (BoundaryNorm if nlevels else norm)
    if nlevels:
        assert len(mesh.norm.boundaries) == nlevels
        assert np.all(np.diff(mesh.norm.boundaries) > 0)
    elif mode == 'absolute':
        assert mesh.norm(0) == pytest.approx(.5)
    assert mesh.axes.get_title()
    assert mesh.axes.get_yscale() == 'log'
    assert mesh.colorbar is not None
    mesh.figure.canvas.draw()


@pytest.mark.parametrize('nlevels', [0, 4])
def test_speedup_clips_slowdowns(scans, nlevels):
    mesh = compare(plot_dtime, scans, difference_type='speedup', max_dtime=10., nlevels=nlevels)
    np.testing.assert_allclose(mesh_values(mesh), [[1, 1, 1.5], [2, 2.5, 3]])
    assert mesh.get_clim() == pytest.approx((1., 10.))
    mesh.figure.canvas.draw()


@pytest.mark.parametrize('fn', [plot_dtof, plot_dtime])
def test_symmetric_limits(scans, fn):
    options = {'max_dtof' if fn is plot_dtof else 'max_dtime': .75}
    mesh = compare(fn, scans, show_colorbar=False, **options)
    assert mesh.colorbar is None
    np.testing.assert_allclose(mesh_values(mesh), [[-.75, 0, .75], [.75]*3], atol=1.e-12)


def test_all_negative_tof_changes(tmp_path):
    scans = make_scan(tmp_path / 'main'), make_scan(tmp_path / 'ref', rates=[8]*6)
    mesh = compare(plot_dtof, scans, scale='log')
    assert isinstance(mesh.norm, SymLogNorm)
    np.testing.assert_allclose(mesh_values(mesh), [[-7, -6, -5], [-4, -3, -2]])
    assert mesh.norm(-7) < mesh.norm(-2) < mesh.norm(0)
    mesh.figure.canvas.draw()


@pytest.mark.parametrize('check, masked', [
    ('main', [5]), ('ref', [0]), ('both', [0, 5]), ('none', [])])
def test_issue_masks(scans, check, masked):
    mesh = compare(plot_dtof, scans, check_issues=check, show_colorbar=False)
    assert np.flatnonzero(np.isnan(mesh_values(mesh))).tolist() == masked


def test_production_filter_and_no_valid_reference(scans):
    mesh = compare(plot_dtof, scans, min_molec=30, show_colorbar=False)
    np.testing.assert_allclose(mesh_values(mesh), [[np.nan, 0, 1], [2, 3, 4]], atol=1.e-12)
    with pytest.raises(PlotError, match='No valid rates'):
        compare(plot_dtof, scans, min_tof_ref=3)
    with pytest.raises(ValueError, match='check_issues'):
        compare(plot_dtof, scans, check_issues='sometimes')


@pytest.mark.parametrize('fn', [plot_dtime, plot_dtof])
@pytest.mark.parametrize('mode, levels', [('absolute', 4), ('relative', 2), ('ratio', 1)])
def test_bad_level_counts(scans, fn, mode, levels):
    with pytest.raises(ValueError, match='nlevels'):
        compare(fn, scans, difference_type=mode, nlevels=levels)


@pytest.mark.parametrize('fn', [plot_dtime, plot_dtof])
def test_missing_and_duplicate_coordinates(scans, fn):
    main, ref = scans
    shutil.rmtree(main / 'case_5')
    mesh = compare(fn, scans, show_colorbar=False)
    np.testing.assert_allclose(mesh_values(mesh), [[-1, np.nan, 1], [2, 3, 4]])
    shutil.copytree(main / 'case_6', main / 'duplicate')
    shutil.copytree(ref / 'case_6', ref / 'duplicate')
    with pytest.raises(PlotError, match='Several folders'):
        compare(fn, scans)


@pytest.mark.parametrize('fn', [plot_dtime, plot_dtof])
def test_missing_reference_job(scans, fn):
    shutil.rmtree(scans[1] / 'case_4')
    mesh = compare(fn, scans, show_colorbar=False)
    np.testing.assert_allclose(mesh_values(mesh), [[-1, 0, np.nan], [2, 3, 4]], atol=1.e-12)


@pytest.mark.parametrize('fn', [plot_dtime, plot_dtof])
def test_bad_scan_directories(tmp_path, fn):
    main, ref = tmp_path / 'main', tmp_path / 'ref'
    with pytest.raises(ValueError, match='does not exist'):
        compare(fn, (main, ref))
    main.mkdir()
    with pytest.raises(ValueError, match='does not exist'):
        compare(fn, (main, ref))
    ref.mkdir()
    with pytest.raises(ValueError, match='empty'):
        compare(fn, (main, ref))
    (main / 'job').mkdir()
    with pytest.raises(ValueError, match='empty'):
        compare(fn, (main, ref))


@pytest.mark.parametrize('fn', [plot_dtime, plot_dtof])
@pytest.mark.parametrize('nlevels', [0, 5])
def test_bad_absolute_scale(scans, fn, nlevels):
    with pytest.raises(ValueError, match='scale'):
        compare(fn, scans, scale='unknown', nlevels=nlevels)
