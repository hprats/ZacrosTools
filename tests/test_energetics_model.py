import pandas as pd
import pytest

from zacrostools.custom_exceptions import EnergeticsModelError
from zacrostools.energetics_model import EnergeticsModel


POINT = dict(lattice_state=['1 A* 1'], cluster_eng=-1.)
PAIR = dict(lattice_state=['1 A* 1', '2 A* 1'], cluster_eng=.15,
            neighboring='1-2', graph_multiplicity=2, site_types='top top')


def test_csv_to_energetics_input(tmp_path):
    path = tmp_path / 'clusters.csv'
    bridge = dict(lattice_state=['1 B* 1', '1 B* 2'], cluster_eng=-2.,
                  neighboring='1-2', site_types='top hollow')
    trio = dict(lattice_state=['1 A* 1', '2 A* 1', '3 A* 1'], cluster_eng=.03,
                neighboring='1-2 2-3', angles='1-2-3:120')
    pd.DataFrame([PAIR, bridge, trio], index=['pair', 'bridge', 'trio']).to_csv(path)
    model = EnergeticsModel.from_csv(path)
    model.write_energetics_input(tmp_path)
    text = (tmp_path / 'energetics_input.dat').read_text()

    def block(name):
        body = text.split('cluster ' + name + '\n', 1)[1].split('end_cluster', 1)[0]
        return ' '.join(body.split())

    assert 'sites 2 neighboring 1-2 lattice_state 1 A* 1 2 A* 1' in block('pair')
    assert 'graph_multiplicity 2' in block('pair')
    assert 'cluster_eng 0.15000000' in block('pair')
    assert '1 B* 1 1 B* 2 site_types top hollow' in block('bridge')
    assert 'graph_multiplicity' not in block('bridge')
    assert 'angles 1-2-3:120' in block('trio')


def test_remove_clusters():
    model = EnergeticsModel.from_dict({'point': POINT, 'pair': PAIR})
    with pytest.raises(EnergeticsModelError, match='missing'):
        model.remove_clusters(['point', 'missing'])
    assert set(model.df.index) == {'point', 'pair'}
    model.remove_clusters(['pair'])
    assert model.df.index.tolist() == ['point']


@pytest.mark.parametrize('field, value', [
    ('lattice_state', 'bad'), ('lattice_state', [1]), ('cluster_eng', 'bad'),
    ('site_types', 4), ('neighboring', 4), ('angles', 4), ('graph_multiplicity', 'bad'),
])
def test_bad_cluster_fields(field, value):
    with pytest.raises(EnergeticsModelError, match=field):
        EnergeticsModel.from_dict({'point': {**POINT, field: value}})


@pytest.mark.parametrize('data, message', [
    ({}, 'cluster_name'), ({'cluster_name': 'point'}, 'already exists'),
    ({'cluster_name': 'pair'}, 'lattice_state'),
    ({'cluster_name': 'pair', 'lattice_state': 'not a list'}, 'parse'),
    ({'cluster_name': 'pair', 'lattice_state': "['1 A* 1']"}, 'cluster_eng'),
    ({'cluster_name': 'pair', 'lattice_state': "['1 A* 1']", 'graph_multiplicity': 'bad'},
     'graph_multiplicity'),
])
def test_invalid_addition(data, message):
    model = EnergeticsModel.from_dict({'point': POINT})
    with pytest.raises(EnergeticsModelError, match=message):
        model.add_cluster(dict(data))
    assert model.df.index.tolist() == ['point']


def test_duplicate_clusters():
    with pytest.raises(EnergeticsModelError, match='Duplicate'):
        EnergeticsModel.from_df(pd.DataFrame([POINT, POINT], index=['point', 'point']))
