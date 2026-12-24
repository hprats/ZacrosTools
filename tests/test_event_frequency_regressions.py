"""Regression tests for event-frequency plotting across multiple simulations."""
import pytest
from matplotlib.figure import Figure

from zacrostools.custom_exceptions import KMCOutputError
from zacrostools.procstat_output import plot_event_frequency


@pytest.fixture
def job(tmp_path):
    (tmp_path / 'general_output.txt').write_text(
        'ZACROS 5.0\nLattice setup:\nLattice surface area: 10\n')
    (tmp_path / 'procstat_output.txt').write_text(
        'Overall A B\nconfiguration 1 0 0\n0 0 0\n0 0 0\n'
        'configuration 2 10 1\n0 0 0\n10 3 7\n')
    return tmp_path


def plot(job, **options):
    return plot_event_frequency(Figure().subplots(), job, [0, 100], 'time', **options)


def test_hidden_minimum_is_absent_from_legend(job):
    ax = plot(job, show_minimum=False)
    assert not ax.lines
    assert 'Min. event frequency' not in [t.get_text() for t in ax.get_legend().get_texts()]


def test_reuse_grouping_after_filter(job):
    groups = {'both': ['A', 'B']}
    with pytest.warns(UserWarning):
        plot(job, grouping=groups, elementary_steps=['A'])
    assert groups == {'both': ['A', 'B']}
    ax = plot(job, grouping=groups)
    assert [t.get_text() for t in ax.get_yticklabels()] == ['both']
    assert [p.get_width() for p in ax.patches] == pytest.approx([1., 1.])


@pytest.mark.parametrize('area', [None, '0', '-1', 'nan', 'inf'])
def test_invalid_area_cannot_produce_frequencies(job, area):
    label = '' if area is None else f'Lattice surface area: {area}\n'
    (job / 'general_output.txt').write_text('ZACROS 5.0\nLattice setup:\n' + label)
    with pytest.raises(KMCOutputError, match='area'):
        plot(job)
