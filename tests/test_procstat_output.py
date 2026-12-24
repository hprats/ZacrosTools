"""Process counts and event frequencies from a short cumulative trajectory."""
import pytest
from matplotlib.figure import Figure

from zacrostools.custom_exceptions import KMCOutputError
from zacrostools.procstat_output import parse_procstat_output_file, plot_event_frequency


@pytest.fixture
def job(tmp_path):
    (tmp_path / 'general_output.txt').write_text(
        'ZACROS 5.0\nLattice setup:\nLattice surface area: 5\n')
    # Nonzero initial counts ensure only events within the window contribute.
    (tmp_path / 'procstat_output.txt').write_text(
        'Overall ads_fwd ads_rev des hop_fwd hop_rev idle_fwd\n'
        'configuration 1 10 1\n0 0 0 0 0 0 0\n10 3 2 1 2 2 0\n'
        'configuration 2 34 3\n0 0 0 0 0 0 0\n34 11 4 5 5 9 0\n')
    return tmp_path


def plot(job, **options):
    ax = Figure().subplots()
    result = plot_event_frequency(ax, str(job), [0, 100], 'time', **options)
    assert result is ax
    return ax


@pytest.mark.parametrize('tail', ['', 'configuration 3 40 4\n', 'configuration 3 40 4\n0 0 0 0 0 0 0\n'])
def test_counts_ignore_unfinished_records(job, tail):
    with (job / 'procstat_output.txt').open('a') as stream:
        stream.write(tail)
    counts, elapsed, events, area = parse_procstat_output_file(job, [0, 100], 'nevents')
    assert (elapsed, events, area) == (2., 24, 5.)
    assert counts.index.tolist() == ['ads', 'des', 'hop', 'idle']
    assert counts.noccur_fwd.tolist() == [8, 4, 3, 0]
    assert counts.noccur_rev.tolist() == [2, 0, 7, 0]
    assert counts.noccur_net.tolist() == [6, 4, -4, 0]
    assert (counts.noccur_fwd + counts.noccur_rev).sum() == events


def test_signed_frequencies_and_partial_equilibrium(job, capsys):
    ax = plot(job, hide_zero_events=True, print_freq=True, print_pe_ratio=True)
    assert [t.get_text() for t in ax.get_yticklabels()] == ['ads', 'des', 'hop']
    assert ax.get_xscale() == 'log'
    assert ax.yaxis_inverted()
    # Bar lengths are magnitudes. The net sign is represented by colour.
    assert [p.get_width() for p in ax.patches] == pytest.approx(
        [.8, .2, .6, .4, .4, .3, .7, .4])
    assert ax.patches[2].get_facecolor() != ax.patches[-1].get_facecolor()
    assert ax.lines[0].get_xdata() == pytest.approx([.1, .1])
    output = capsys.readouterr().out
    assert 'Step hop: P/E ratio = 0.300' in output
    assert 'freq_net=-4.000e-01' in output
    assert 'idle' not in output


def test_group_counts_before_computing_ratio(job, capsys):
    ax = plot(job, grouping={'combined': ['ads', 'hop']}, print_pe_ratio=True,
              show_minimum=False)
    assert [t.get_text() for t in ax.get_yticklabels()] == ['combined', 'des', 'idle']
    assert [p.get_width() for p in ax.patches] == pytest.approx([1.1, .9, .2, .4, .4])
    assert not ax.lines
    output = capsys.readouterr().out
    assert 'Step combined: P/E ratio = 0.550' in output
    assert 'Step idle: P/E ratio = nan' in output


def test_missing_step_filter(job):
    with pytest.warns(UserWarning, match='missing'):
        ax = plot(job, elementary_steps=['missing', 'hop'])
    assert [t.get_text() for t in ax.get_yticklabels()] == ['hop']
    assert [p.get_width() for p in ax.patches] == pytest.approx([.3, .7, .4])


def test_group_after_filtering(job):
    with pytest.warns(UserWarning) as caught:
        ax = plot(job, elementary_steps=['ads'], grouping={'pair': ['ads', 'des']})
    assert any('des' in str(w.message) for w in caught)
    assert [p.get_width() for p in ax.patches] == pytest.approx([.8, .2, .6])


@pytest.mark.parametrize('groups, error', [
    ({'bad': 'ads'}, TypeError), ({'one': ['ads'], 'two': ['ads']}, ValueError)])
def test_bad_groups(job, groups, error):
    with pytest.raises(error, match='list|multiple groups'):
        plot(job, grouping=groups)


@pytest.mark.parametrize('header, config, counts, message', [
    ('Total a', 'configuration 1 1 1', '1 1', 'Overall'),
    ('Overall a_rev', 'configuration 1 1 1', '1 1', 'matching forward'),
    ('Overall a', 'other 1 1 1', '1 1', 'Expected'),
    ('Overall a', 'configuration 1', '1 1', 'enough elements'),
    ('Overall a', 'configuration 1 x 1', '1 1', 'parsing configuration'),
    ('Overall a', 'configuration 1 1 1', '1', 'header columns'),
    ('Overall a', 'configuration 1 1 1', '1 x', 'parsing counts'),
])
def test_bad_records(tmp_path, header, config, counts, message):
    (tmp_path / 'procstat_output.txt').write_text(f'{header}\n{config}\n0 0\n{counts}\n')
    with pytest.raises(ValueError, match=message):
        parse_procstat_output_file(tmp_path, [0, 100], 'time')


def test_missing_and_empty_files(tmp_path):
    with pytest.raises(FileNotFoundError, match='procstat_output'):
        parse_procstat_output_file(tmp_path, [0, 100], 'time')
    (tmp_path / 'procstat_output.txt').touch()
    with pytest.raises(KMCOutputError, match='No observations'):
        parse_procstat_output_file(tmp_path, [0, 100], 'time')


def test_missing_area_file(job):
    (job / 'general_output.txt').unlink()
    with pytest.raises(ValueError, match='general_output'):
        parse_procstat_output_file(job, [0, 100], 'time')
