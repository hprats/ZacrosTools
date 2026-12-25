"""Regression cases for adding valid clusters and fixed-rate steps."""
import pandas as pd
import pytest

from zacrostools.energetics_model import EnergeticsModel
from zacrostools.reaction_model import ReactionModel
from zacrostools.custom_exceptions import EnergeticsModelError, ReactionModelError


@pytest.mark.parametrize('as_series', [False, True])
def test_add_pair(as_series):
    model = EnergeticsModel.from_dict({'point': dict(cluster_eng=-1., lattice_state=['1 A* 1'])})
    states = ['1 A* 1', '2 A* 1']
    pair = dict(cluster_name='pair', cluster_eng=.1, neighboring='1-2',
                lattice_state=states, graph_multiplicity=2)
    if as_series:
        model.add_cluster(cluster_series=pd.Series(dict(pair, lattice_state=str(states))))
    else:
        model.add_cluster(cluster_info=pair)
    assert model.df.loc['pair', 'lattice_state'] == states
    assert model.df.loc['pair', 'cluster_eng'] == .1
    assert model.df.loc['pair', 'graph_multiplicity'] == 2


def test_add_fixed_without_vibrations():
    states = dict(initial=['1 A* 1'], final=['1 B* 1'], activ_eng=.3)
    fixed = dict(states, fixed_pre_expon=1e12, fixed_pe_ratio=2.)
    model = ReactionModel.from_dict({'first': fixed})
    model.add_step(dict(fixed, step_name='second'))
    assert model.df.loc['second', 'fixed_pre_expon'] == 1e12
    assert model.df.loc['second', 'fixed_pe_ratio'] == 2.
    with pytest.raises(ReactionModelError, match='vib_energies'):
        model.add_step(dict(states, step_name='third'))
    assert 'third' not in model.df.index


POINT = dict(cluster_eng=-1., lattice_state=['1 A* 1'])
STEP = dict(initial=['1 A* 1'], final=['1 B* 1'], activ_eng=.3,
            vib_energies_is=[10.], vib_energies_fs=[20.], vib_energies_ts=[30.])


@pytest.mark.parametrize('changes', [
    {'graph_multiplicity': 1.5}, {'graph_multiplicity': 0}, {'graph_multiplicity': -1},
    {'lattice_state': []}, {'lattice_state': 3}, {'cluster_eng': float('nan')},
    {'cluster_name': ' '}, {'neighbouring': '1-2'}
])
def test_bad_cluster_is_atomic(changes):
    model = EnergeticsModel.from_dict({'point': POINT})
    before = model.df.copy()
    row = dict(POINT, cluster_name='new')
    row.update(changes)
    with pytest.raises(EnergeticsModelError):
        model.add_cluster(row)
    pd.testing.assert_frame_equal(model.df, before)


def test_cluster_owns_lattice_state():
    model = EnergeticsModel.from_dict({'point': POINT})
    states = ['1 B* 1']
    model.add_cluster(dict(cluster_name='second', lattice_state=states, cluster_eng='-1.5'))
    states.clear()
    assert model.df.at['second', 'lattice_state'] == ['1 B* 1']
    assert model.df.at['second', 'cluster_eng'] == -1.5


@pytest.mark.parametrize('changes', [
    {'activ_eng': 'bad'}, {'activ_eng': float('inf')}, {'molecule_fs': 'CO'},
    {'graph_multiplicity': 0}, {'graph_multiplicity': 'typo'}, {'fixed_pe_ratio': 1.},
    {'vib_energies_ts': []}, {'vib_energies_is': [-1.]}, {'final': []},
    {'initial': ['1 A* 1', '2 B* 1']}, {'sticking_coefficient': .5},
    {'step_name': '  '}, {'fixed_pre_expon': -1., 'fixed_pe_ratio': 1.}
])
def test_bad_step_is_atomic(changes):
    model = ReactionModel.from_dict({'first': STEP})
    before = model.df.copy()
    row = dict(STEP, step_name='second')
    row.update(changes)
    with pytest.raises(ReactionModelError):
        model.add_step(row)
    pd.testing.assert_frame_equal(model.df, before)
    model.add_step(dict(STEP, step_name='second'))
    assert len(model.df) == 2


def test_add_calculated_step_to_fixed_model():
    fixed = dict(initial=['1 A* 1'], final=['1 B* 1'], activ_eng=.1,
                 fixed_pre_expon=1e12, fixed_pe_ratio=2.)
    model = ReactionModel.from_dict({'fixed': fixed})
    row = dict(STEP, step_name='calculated', vib_energies_is=[12.])
    model.add_step(row)
    row['vib_energies_is'].clear()
    assert model.df.at['calculated', 'vib_energies_is'] == [12.]
    assert model.df.at['fixed', 'vib_energies_is'] == []
    model.add_step(dict(fixed, step_name='another'))
    assert model.df.at['another', 'fixed_pe_ratio'] == 2.
