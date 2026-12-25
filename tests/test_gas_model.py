import pandas as pd
import pytest

from zacrostools.custom_exceptions import GasModelError
from zacrostools.gas_model import GasModel


HE = dict(type='monoatomic', gas_energy=0., gas_molec_weight=4.)
CO = dict(type='linear', gas_energy=-1., gas_molec_weight=28.,
          sym_number=1, inertia_moments=[8.7])
WATER = dict(type='non_linear', gas_energy=-2., gas_molec_weight=18.,
             sym_number=2, inertia_moments=[.6, 1.2, 1.8])


def test_add_remove_gas_species():
    model = GasModel.from_dict({'He': HE})
    model.add_gas_species(species_info=dict(CO, species_name='CO'))
    model.add_gas_species(species_series=pd.Series(dict(WATER, species_name='H2O')))
    assert model.df.loc['CO', 'inertia_moments'] == [8.7]
    assert model.df.loc['H2O', 'sym_number'] == 2
    assert model.df.loc['He', 'degeneracy'] == 1
    with pytest.raises(GasModelError, match='already exists'):
        model.add_gas_species(dict(CO, species_name='CO'))
    with pytest.raises(GasModelError, match='missing'):
        model.remove_gas_species(['CO', 'missing'])
    assert 'CO' in model.df.index
    model.remove_gas_species(['He', 'H2O'])
    assert model.df.index.tolist() == ['CO']


def test_csv_round_trip(tmp_path):
    path = tmp_path / 'gas.csv'
    model = GasModel.from_dict({'He': HE, 'CO': CO, 'H2O': WATER})
    model.df.to_csv(path)
    restored = GasModel.from_csv(path)
    assert restored.df.inertia_moments.to_dict() == {'He': [], 'CO': [8.7], 'H2O': [.6, 1.2, 1.8]}
    assert restored.df.gas_energy.to_dict() == {'He': 0., 'CO': -1., 'H2O': -2.}


@pytest.mark.parametrize('species, field, value', [
    (HE, 'type', 'unknown'), (HE, 'sym_number', 1), (HE, 'inertia_moments', [1.]),
    (HE, 'degeneracy', 0), (HE, 'degeneracy', 1.5), (HE, 'gas_energy', 'bad'),
    (CO, 'sym_number', 0), (CO, 'inertia_moments', []),
    (WATER, 'sym_number', 1.5), (WATER, 'inertia_moments', [1., 2.]),
])
def test_bad_species(species, field, value):
    with pytest.raises(GasModelError, match=field):
        GasModel.from_dict({'X': {**species, field: value}})


@pytest.mark.parametrize('data', [{}, {'species_name': 'X', 'degeneracy': 'bad'},
                                  {'species_name': 'X', 'degeneracy': -1},
                                  dict(CO, species_name='X', sym_number=0)])
def test_rejected_addition_keeps_existing_species(data):
    model = GasModel.from_dict({'He': HE})
    with pytest.raises(GasModelError):
        model.add_gas_species(dict(data))
    assert model.df.index.tolist() == ['He']


def test_duplicate_csv_names(tmp_path):
    path = tmp_path / 'gas.csv'
    pd.DataFrame([HE, HE], index=['He', 'He']).to_csv(path)
    with pytest.raises(GasModelError, match='Duplicate'):
        GasModel.from_csv(path)


def test_old_removal_name_preserves_model():
    model = GasModel.from_dict({'He': HE})
    before = model.df.copy()
    with pytest.raises(GasModelError, match=r'remove_gas_species\(\)'):
        model.remove_species(species_names=['He'])
    pd.testing.assert_frame_equal(model.df, before)
    model.remove_gas_species(species_names=['He'])
    assert model.df.empty


def test_removed_api_gives_migration_message():
    model = GasModel.from_dict({})
    with pytest.raises(GasModelError, match=r'add_gas_species\(\)'):
        model.add_species(species_info=dict(HE, species_name='He'))
    assert model.df.empty


@pytest.mark.parametrize('as_series', [False, True])
def test_gas_addition_owns_input(as_series):
    model = GasModel.from_dict({})
    data = dict(CO, species_name='CO', inertia_moments=[8.7])
    arg = pd.Series(data) if as_series else data.copy()
    kwargs = {'species_series' if as_series else 'species_info': arg}
    model.add_gas_species(**kwargs)
    assert arg['species_name'] == 'CO'
    assert 'degeneracy' not in arg
    arg['inertia_moments'][0] = 100.
    assert model.df.at['CO', 'inertia_moments'] == [8.7]
    assert model.df.at['CO', 'degeneracy'] == 1
    with pytest.raises(GasModelError, match='already exists'):
        model.add_gas_species(**kwargs)
    assert arg['species_name'] == 'CO'


@pytest.mark.parametrize('changes', [
    {'degeneracy': 1.5}, {'degeneracy': True}, {'gas_molec_weight': 0},
    {'gas_energy': float('nan')}, {'inertia_moments': [-1.]},
    {'species_name': '  '}, {'degenaracy': 2}, {'sym_number': 1.5}
])
def test_invalid_gas_row_is_atomic(changes):
    model = GasModel.from_dict({'He': HE})
    before = model.df.copy()
    data = dict(CO, species_name='CO')
    data.update(changes)
    with pytest.raises(GasModelError):
        model.add_gas_species(data)
    assert 'species_name' in data
    pd.testing.assert_frame_equal(model.df, before)
