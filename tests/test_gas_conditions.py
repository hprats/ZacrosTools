import pytest

from zacrostools.custom_exceptions import KMCModelError, KMCOutputError
from zacrostools.energetics_model import EnergeticsModel
from zacrostools.gas_model import GasModel
from zacrostools.kmc_model import KMCModel
from zacrostools.kmc_output import KMCOutput
from zacrostools.lattice_model import LatticeModel
from zacrostools.reaction_model import ReactionModel
from zacrostools.simulation_input import parse_simulation_input_file


def diffusion(gas_model=None):
    return KMCModel(
        gas_model=gas_model,
        reaction_model=ReactionModel.from_dict({'hop': {
            'initial': ['1 A* 1', '2 * 1'], 'final': ['1 * 1', '2 A* 1'],
            'neighboring': '1-2', 'activ_eng': 0.2,
            'fixed_pre_expon': 1e12, 'fixed_pe_ratio': 1.0}}),
        energetics_model=EnergeticsModel.from_dict({'point': {
            'cluster_eng': -1.0, 'lattice_state': ['1 A* 1']}}),
        lattice_model=LatticeModel(lattice_type='default_choice',
                                   default_lattice_type='triangular_periodic',
                                   lattice_constant=2.5, copies=[10, 10]))


@pytest.fixture
def model():
    return diffusion(GasModel.from_dict({
        name: {'type': 'monoatomic', 'gas_molec_weight': mass, 'gas_energy': 0.0}
        for name, mass in [('He', 4.), ('Ne', 20.), ('Ar', 40.)]}))


def test_partial_feed(model, tmp_path):
    job = tmp_path / 'job'
    model.create_job_dir(str(job), 500, pressure={'Ar': 3., 'He': 1.})
    data = parse_simulation_input_file(job / 'simulation_input.dat')
    assert data['pressure'] == 4.
    assert data['gas_specs_names'] == ['He', 'Ne', 'Ar']
    assert data['gas_molar_fracs'] == [0.25, 0., 0.75]


@pytest.mark.parametrize('pressure', [
    {'X': 1}, {'He': -1}, {'He': float('nan')}, {'He': float('inf')},
    {'He': True}, {'He': '1'}, {}, None])
def test_bad_feed(model, tmp_path, pressure):
    job = tmp_path / 'job'
    with pytest.raises(KMCModelError):
        model.create_job_dir(str(job), 500, pressure=pressure)
    assert not job.exists()


@pytest.mark.parametrize('field', ['molecule_is', 'molecule_fs'])
def test_undeclared_gas(tmp_path, field):
    model = diffusion()
    model.reaction_model.df.loc['hop', field] = 'CO'
    with pytest.raises(KMCModelError, match='CO'):
        model.create_job_dir(str(tmp_path / 'job'), 500)


def test_gas_free(tmp_path, monkeypatch):
    job = tmp_path / 'job'
    diffusion().create_job_dir(str(job), 500)
    path = job / 'simulation_input.dat'
    text = path.read_text()
    assert not any(line.startswith('gas_') for line in text.splitlines())
    data = parse_simulation_input_file(path)
    assert data['n_gas_species'] == 0
    assert data['pressure'] == 0.
    assert 'gas_reacs_prods' not in (job / 'mechanism_input.dat').read_text()
    monkeypatch.setattr('zacrostools.kmc_output.parse_general_output_file', lambda **kw: {
        'n_sites': 100, 'area': 540., 'site_types': {'StTp1': 100}, 'cpu_time': 1.})
    spec = job / 'specnum_output.txt'
    spec.write_text('Entry Nevents Time Temperature Energy A*\n'
                    '1 0 0 500 -5 5\n2 10 1 500 -5 5\n')
    output = KMCOutput(job_path=str(job))
    assert output.tof == output.production == output.total_production == {}
    assert output.gas_specs_names == output.gas_molar_fracs == []
    assert output.av_coverage == {'A*': 5.}
    spec.write_text('Entry Nevents Time Temperature Energy A* CO\n1 0 0 500 -5 5 0\n')
    with pytest.raises(KMCOutputError, match='specnum'):
        KMCOutput(job_path=str(job))


def test_empty_arrays(tmp_path):
    path = tmp_path / 'simulation_input.dat'
    path.write_text('n_gas_species 0\ngas_specs_names\ngas_molar_fracs\nfinish\n')
    data = parse_simulation_input_file(path)
    assert data['pressure'] == 0.
    assert data['gas_specs_names'] == data['gas_molar_fracs'] == []


@pytest.mark.parametrize('names, pressure', [
    (['A'], {'A': 0.0}),
    (['A', 'B'], {'A': 0, 'B': 0}),
    (['A', 'B', 'C'], {'A': 0.0}),
])
def test_vacuum_desorption(tmp_path, names, pressure):
    gas = GasModel.from_dict({
        name: {'type': 'monoatomic', 'gas_molec_weight': 4., 'gas_energy': 0.}
        for name in names})
    model = diffusion(gas)
    model.reaction_model = ReactionModel.from_dict({'desorb': {
        'initial': ['1 A* 1'], 'final': ['1 * 1'], 'molecule_fs': 'A',
        'activ_eng': 0.5, 'fixed_pre_expon': 1e12, 'fixed_pe_ratio': 1.0}})
    job = tmp_path / 'vacuum'
    model.create_job_dir(str(job), 500, pressure=pressure)
    data = parse_simulation_input_file(job / 'simulation_input.dat')
    assert data['n_gas_species'] == len(names)
    assert data['gas_specs_names'] == names
    assert data['pressure'] == 0.
    fractions = data['gas_molar_fracs']
    assert fractions == pytest.approx([1. / len(names)] * len(names))
    assert sum(fractions) == pytest.approx(1.)
    assert all(data['pressure'] * y == 0. for y in fractions)
    assert 'gas_reacs_prods A 1' in (job / 'mechanism_input.dat').read_text()
