"""Optional per-step sticking factors and reversible prefactors."""
import pandas as pd
import pytest

from zacrostools.custom_exceptions import ReactionModelError
from zacrostools.gas_model import GasModel
from zacrostools.reaction_model import ReactionModel


ADS = dict(initial=['1 * 1'], final=['1 CO* 1'], molecule_is='CO',
           area_site=5.34, activ_eng=0., vib_energies_is=[250.],
           vib_energies_fs=[40., 200.], vib_energies_ts=[])
SURFACE = dict(initial=['1 A* 1'], final=['1 B* 1'], activ_eng=.3,
               vib_energies_is=[20.], vib_energies_fs=[30.], vib_energies_ts=[25.])


@pytest.fixture
def gas():
    return GasModel.from_dict({'CO': dict(type='linear', gas_energy=-1.,
                                         gas_molec_weight=28., sym_number=1,
                                         inertia_moments=[8.7])})


@pytest.mark.parametrize('reverse', [False, True])
@pytest.mark.parametrize('ts', [[], [80., 180.]])
def test_reversible_pair(gas, reverse, ts):
    step = dict(ADS, vib_energies_ts=ts)
    if reverse:
        step['molecule_fs'] = step.pop('molecule_is')
        for a, b in [('initial', 'final'), ('vib_energies_is', 'vib_energies_fs')]:
            step[a], step[b] = step[b], step[a]

    def rates(scaling=None, **options):
        model = ReactionModel.from_dict({'r': dict(step, **options)})
        return model.get_pre_expon('r', 500., gas, scaling or {})

    forward, ratio = rates()
    assert rates(sticking_coefficient=1.) == (forward, ratio)
    assert rates(sticking_coefficient=.2) == pytest.approx((.2 * forward, ratio))
    assert rates({'r': .3}, sticking_coefficient=.2, graph_multiplicity=2) == pytest.approx(
        (.03 * forward, ratio))


@pytest.mark.parametrize('value', [0, -1, 1.01, 'bad', float('inf'), True])
def test_invalid_value(value):
    with pytest.raises(ReactionModelError, match='sticking_coefficient'):
        ReactionModel.from_dict({'r': dict(ADS, sticking_coefficient=value)})


@pytest.mark.parametrize('step', [SURFACE, dict(ADS, fixed_pre_expon=1., fixed_pe_ratio=2.)])
def test_incompatible_steps(step):
    ReactionModel.from_dict({'r': step})
    for value in (1., .2):
        with pytest.raises(ReactionModelError, match='sticking_coefficient'):
            ReactionModel.from_dict({'r': dict(step, sticking_coefficient=value)})


def test_add_step(gas):
    model = ReactionModel.from_dict({'surface': SURFACE})
    model.add_step(dict(ADS, step_name='a', sticking_coefficient=.4))
    model.add_step(dict(ADS, step_name='b'))
    a, ratio = model.get_pre_expon('a', 500., gas, {})
    b, baseline = model.get_pre_expon('b', 500., gas, {})
    assert (a, ratio) == pytest.approx((.4 * b, baseline))


def test_csv_and_written_prefactors(tmp_path, gas):
    path = tmp_path / 'steps.csv'
    steps = {'a': dict(ADS, sticking_coefficient=.25), 'b': ADS,
             'surface': dict(SURFACE, sticking_coefficient='  ')}
    pd.DataFrame.from_dict(steps, orient='index').to_csv(path)
    model = ReactionModel.from_csv(path)
    model.write_mechanism_input(tmp_path, 500., gas)
    lines = (tmp_path / 'mechanism_input.dat').read_text().splitlines()
    for key, factor in [('pre_expon', .25), ('pe_ratio', 1.)]:
        values = [float(line.split()[1]) for line in lines if line.split()[:1] == [key]]
        assert values[0] == pytest.approx(factor * values[1])
    steps['a']['sticking_coefficient'] = 'typo'
    pd.DataFrame.from_dict(steps, orient='index').to_csv(path)
    with pytest.raises(ReactionModelError, match='sticking_coefficient'):
        ReactionModel.from_csv(path)
