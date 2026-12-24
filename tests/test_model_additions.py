"""Regression cases for adding valid clusters and fixed-rate steps."""
import pandas as pd
import pytest

from zacrostools.energetics_model import EnergeticsModel
from zacrostools.reaction_model import ReactionModel
from zacrostools.custom_exceptions import ReactionModelError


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
