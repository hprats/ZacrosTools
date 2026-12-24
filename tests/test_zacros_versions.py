"""Compatibility checks, including synthetic historical general_output excerpts."""
from packaging.version import Version
import pytest

from zacrostools.custom_exceptions import KMCModelError, KMCOutputError
from zacrostools.general_output import parse_general_output_file
from zacrostools.zacros_versions import parse_zacros_version
from tests.test_gas_conditions import diffusion


@pytest.mark.parametrize('value', [True, None, 'invalid', '1.9', -1])
def test_bad_version(value):
    with pytest.raises(ValueError):
        parse_zacros_version(value)


@pytest.mark.parametrize('value', ['5.0.1', '5.10', '6.0'])
def test_newer_version(value):
    with pytest.warns(UserWarning, match='newer'):
        parsed = parse_zacros_version(value)
    assert parsed == Version(value)
    if value == '5.10':
        assert parsed > Version('5.9')


@pytest.fixture
def model():
    # Allow scalable diffusion by replacing the fixed prefactors with vibrations.
    from zacrostools.reaction_model import ReactionModel
    result = diffusion()
    result.reaction_model = ReactionModel.from_dict({'hop': {
        'initial': ['1 A* 1', '2 * 1'], 'final': ['1 * 1', '2 A* 1'],
        'neighboring': '1-2', 'activ_eng': 0.2,
        'vib_energies_is': [10.], 'vib_energies_fs': [10.], 'vib_energies_ts': [20.]}})
    return result


@pytest.mark.parametrize('version', [2, 3.0, '4.0', Version('5.0')])
@pytest.mark.parametrize('algorithm', ['legacy', None])
def test_legacy_job(model, job_dir, version, algorithm):
    model.create_job_dir(str(job_dir), 500, version=version,
                         stiffness_scaling_algorithm=algorithm,
                         stiffness_scalable_steps='all',
                         stiffness_scaling_tags={'check_every': 100, 'scaling_factor': 2.})
    lines = [line.split() for line in (job_dir / 'simulation_input.dat').read_text().splitlines()]
    expected = ['enable_stiffness_scaling']
    if version == Version('5.0'):
        expected.append('legacy')
    assert expected in lines
    assert ['check_every', '100'] in lines
    assert ['scaling_factor', '2.0'] in lines
    assert 'stiffness_scalable' in (job_dir / 'mechanism_input.dat').read_text().split()


@pytest.mark.parametrize('version', ['2.0', '3.0', '4.0', '5.0'])
def test_no_scaling(model, job_dir, version):
    model.create_job_dir(str(job_dir), 500, version=version)
    assert 'enable_stiffness_scaling' not in (job_dir / 'simulation_input.dat').read_text()


@pytest.mark.parametrize('version', [2, 3, 4])
def test_no_downgrade(model, job_dir, version):
    with pytest.raises(KMCModelError, match='prats2024'):
        model.create_job_dir(str(job_dir), 500, version=version,
                             stiffness_scaling_algorithm='prats2024',
                             stiffness_scalable_steps=['hop'])
    assert not job_dir.exists()


@pytest.mark.parametrize('options, message', [
    ({'version': '1.0'}, 'Minimum'),
    ({'version': 'bad'}, 'Invalid Zacros'),
    ({'stiffness_scaling_algorithm': 'other'}, 'other'),
    ({'stiffness_scalable_symmetric_steps': ['hop']}, 'prats2024'),
    ({'stiffness_scalable_symmetric_steps': ['hop'],
      'stiffness_scaling_algorithm': 'legacy'}, 'prats2024'),
    ({'stiffness_scaling_tags': {'check_every': 10}}, 'no steps'),
    ({'stiffness_scalable_steps': ['hop'],
      'stiffness_scaling_tags': {'min_noccur': 10}}, 'min_noccur'),
])
def test_invalid_options(model, job_dir, options, message):
    with pytest.raises(KMCModelError, match=message):
        model.create_job_dir(str(job_dir), 500, **options)
    assert not job_dir.exists()


def test_symmetric_only(model, job_dir):
    model.create_job_dir(str(job_dir), 500, stiffness_scaling_algorithm='prats2024',
                         stiffness_scalable_symmetric_steps=['hop'])
    assert 'stiffness_scalable_symmetric' in (job_dir / 'mechanism_input.dat').read_text().split()


OLD = '''Lattice setup:
Surface area: 12.5
Number of lattice sites: 4
Number of site types: 1
Site type names and number of sites of that type:
top (4)
'''
NEW = '''Lattice setup:
Lattice surface area: 12.5
Total number of lattice sites: 4
Number of site types: 1
Site type names and total number of sites of that type:
top (4)
'''


@pytest.mark.parametrize('version, lattice', [
    ('2.0', OLD), ('3.0', NEW), ('4.0', NEW), ('5.0', NEW), ('4.0', OLD)])
def test_legacy_output(tmp_path, version, lattice):
    path = tmp_path / 'general_output.txt'
    qualifier = ' (legacy)' if version == '5.0' else ''
    path.write_text(f'''| ZACROS {version} |
Simulation setup:
Keyword enable_stiffness_scaling{qualifier} parsed.
{lattice}Mechanism setup:
Number of elementary steps: 2
Stiffness scaling enabled for the following elementary steps:
Fwd/Rev: 1/2 - hop_fwd/hop_rev
Commencing simulation:
Stiffness detected at time t = 0.1:
Elementary step 1 - hop_fwd (0.25). Occurred 100 times (too fast).
Simulation stopped:
''')
    data = parse_general_output_file(path, parse_stiffness_coefficients=True)
    assert data['version'] == version
    assert data['area'] == 12.5
    assert data['n_sites'] == 4
    assert data['site_types'] == {'top': 4}
    assert data['stiffness_scaling_algorithm'] == 'legacy'
    history = data['stiffness_scaling_coefficients']
    assert history['time'].tolist() == [0., 0.1]
    assert history['hop'].tolist() == [1., 0.25]


@pytest.mark.parametrize('banner', ['', 'ZACROS unknown'])
def test_missing_version(tmp_path, banner):
    path = tmp_path / 'general_output.txt'
    path.write_text(banner + '\n' + OLD)
    with pytest.warns(UserWarning, match='determine'):
        data = parse_general_output_file(path)
    assert data['area'] == 12.5


@pytest.mark.parametrize('content, message', [
    ('ZACROS 5.0\nLattice setup:\nLattice volume: 25', '3D'),
    ('ZACROS 4.0\nSimulation setup:\nKeyword enable_stiffness_scaling (prats2024) parsed.', 'prats2024')])
def test_unsupported_output(tmp_path, content, message):
    path = tmp_path / 'general_output.txt'
    path.write_text(content)
    with pytest.raises(KMCOutputError, match=message):
        parse_general_output_file(path)


def test_future_job_warns_once(model, job_dir):
    with pytest.warns(UserWarning, match='newer') as caught:
        model.create_job_dir(str(job_dir), 500, version='5.10',
                             stiffness_scaling_algorithm='prats2024',
                             stiffness_scalable_steps=['hop'])
    assert len(caught) == 1
    assert 'prats2024' in (job_dir / 'simulation_input.dat').read_text()


def test_direct_writer_rejects_prats_on_old_release(model, job_dir):
    model.job_dir = job_dir
    with pytest.raises(KMCModelError, match='prats2024'):
        model.write_simulation_input(500, None, {}, {}, 'prats2024', ['hop'], [], {}, version=4)
    assert not job_dir.exists()


def test_no_area_normalisation(model, job_dir):
    from zacrostools.kmc_output import KMCOutput
    model.create_job_dir(str(job_dir), 500)
    (job_dir / 'general_output.txt').write_text('ZACROS 2.0\n' + OLD.replace('12.5', '0'))
    with pytest.raises(KMCOutputError, match='positive 2D'):
        KMCOutput(str(job_dir))
