import pandas as pd
import pytest

from zacrostools.custom_exceptions import ReactionModelError
from zacrostools.gas_model import GasModel
from zacrostools.reaction_model import ReactionModel


STATES = dict(initial=['1 A* 1'], final=['1 B* 1'], activ_eng=.4)
FIXED = dict(STATES, fixed_pre_expon=1e12, fixed_pe_ratio=2.)
CALCULATED = dict(STATES, vib_energies_is=[10., 20.], vib_energies_fs=[15., 30.],
                  vib_energies_ts=[25.])


def test_add_remove_step():
    model = ReactionModel.from_dict({'first': CALCULATED})
    model.add_step(dict(CALCULATED, step_name='second', activ_eng=.6))
    assert model.df.loc['second', 'activ_eng'] == pytest.approx(.6)
    assert model.df.loc['second', 'graph_multiplicity'] == 1
    with pytest.raises(ReactionModelError, match='already exists'):
        model.add_step(dict(CALCULATED, step_name='second'))
    with pytest.raises(ReactionModelError, match='missing'):
        model.remove_steps(['first', 'missing'])
    assert 'first' in model.df.index
    model.remove_steps(['first'])
    assert model.df.index.tolist() == ['second']


@pytest.mark.parametrize('reactants, products, expected', [
    ('CO H2 H2', 'CH3OH', {'CO': -1, 'H2': -2, 'CH3OH': 1}),
    ('CO H2', 'CO H H', {'H2': -1, 'H': 2}),
    ('CO CO', 'CO', {'CO': -1}),
    ('CO H2', 'H2 CO', {}),
])
def test_net_stoichiometry(tmp_path, reactants, products, expected):
    step = dict(FIXED, molecule_is=reactants, molecule_fs=products, area_site=5.)
    model = ReactionModel.from_dict({'exchange': step})
    model.write_mechanism_input(tmp_path, 500., GasModel.from_dict({}))
    lines = [line.split() for line in (tmp_path / 'mechanism_input.dat').read_text().splitlines()]
    gas = [line[1:] for line in lines if line and line[0] == 'gas_reacs_prods']
    assert len(gas) == int(bool(expected))
    if expected:
        fields = gas[0]
        assert len(fields) == 2 * len(expected)
        assert dict(zip(fields[::2], map(int, fields[1::2]))) == expected
    for key, value in [('pre_expon', 1e12), ('pe_ratio', 2.), ('activ_eng', .4)]:
        assert float(next(row[1] for row in lines if row and row[0] == key)) == value


@pytest.mark.parametrize('options', [
    {'manual_scaling': {'first': .1}}, {'stiffness_scalable_steps': ['first']},
    {'stiffness_scalable_symmetric_steps': ['first']},
])
def test_fixed_steps_reject_scaling(tmp_path, options):
    model = ReactionModel.from_dict({'first': FIXED})
    with pytest.raises(ReactionModelError, match='fixed'):
        model.write_mechanism_input(tmp_path, 500., GasModel.from_dict({}), **options)
    assert not (tmp_path / 'mechanism_input.dat').exists()


def test_scaling_preserves_forward_reverse_ratio():
    model = ReactionModel.from_dict({'first': CALCULATED,
                                     'double': dict(CALCULATED, graph_multiplicity=2)})
    gas = GasModel.from_dict({})
    prefactor, ratio = model.get_pre_expon('first', 500., gas, {})
    assert prefactor > 0 and ratio > 0
    assert model.get_pre_expon('first', 500., gas, {'first': .1}) == pytest.approx(
        (prefactor * .1, ratio))
    assert model.get_pre_expon('double', 500., gas, {}) == pytest.approx((prefactor / 2, ratio))


@pytest.mark.parametrize('changes, message', [
    ({'fixed_pre_expon': 1.}, 'provided together'),
    ({'fixed_pre_expon': 0., 'fixed_pe_ratio': 1.}, 'positive'),
    ({'vib_energies_is': []}, 'vib_energies_is'), ({'vib_energies_fs': []}, 'vib_energies_fs'),
    ({'activ_eng': float('nan')}, 'activ_eng'), ({'site_types': 1}, 'site_types'),
    ({'molecule_is': 'CO', 'area_site': None}, 'area_site'),
])
def test_invalid_step(changes, message):
    with pytest.raises(ReactionModelError, match=message):
        ReactionModel.from_dict({'first': {**CALCULATED, **changes}})


def test_duplicate_step_csv(tmp_path):
    path = tmp_path / 'steps.csv'
    pd.DataFrame([FIXED, FIXED], index=['step', 'step']).to_csv(path)
    with pytest.raises(ReactionModelError, match='Duplicate'):
        ReactionModel.from_csv(path)


@pytest.mark.parametrize('ts', [[], [25.]])
def test_reversing_adsorption_inverts_prefactor_ratio(ts):
    gas = GasModel.from_dict({'He': dict(type='monoatomic', gas_energy=0., gas_molec_weight=4.)})
    ads = dict(CALCULATED, initial=['1 * 1'], final=['1 He* 1'], area_site=5.,
               molecule_is='He', vib_energies_ts=ts)
    des = dict(ads, initial=ads['final'], final=ads['initial'], molecule_is=None,
               molecule_fs='He', vib_energies_is=ads['vib_energies_fs'],
               vib_energies_fs=ads['vib_energies_is'])
    model = ReactionModel.from_dict({'ads': ads, 'des': des})
    ka, forward = model.get_pre_expon('ads', 500., gas, {})
    kd, reverse = model.get_pre_expon('des', 500., gas, {})
    assert ka > 0 and kd > 0
    assert forward * reverse == pytest.approx(1.)
    assert ka == pytest.approx(kd * forward)
