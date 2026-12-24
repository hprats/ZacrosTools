from pathlib import Path

import pytest

from tests.test_gas_conditions import diffusion
from zacrostools.custom_exceptions import KMCModelError
from zacrostools.general_output import parse_general_output_file


@pytest.mark.parametrize('tags, message', [
    ({'upscaling_factor': 2.}, 'upscaling_factor'),
    ({'scaling_factor': 2.}, 'scaling_factor'),
    ({'check_every': 100.5}, 'check_every'),
    ({'min_noccur': '10'}, 'min_noccur')])
def test_invalid_prats2024_tags(tmp_path, tags, message):
    job = tmp_path / 'job'
    with pytest.raises(KMCModelError, match=message):
        diffusion().create_job_dir(
            str(job), 500, stiffness_scaling_algorithm='prats2024',
            stiffness_scalable_steps=['hop'], stiffness_scaling_tags=tags)
    assert not job.exists()


def test_scaling_requires_steps(tmp_path):
    with pytest.raises(KMCModelError, match='no steps'):
        diffusion().create_job_dir(str(tmp_path / 'job'), 500,
                                   stiffness_scaling_algorithm='prats2024')


def test_prats2024_output():
    example = (Path(__file__).resolve().parents[1] / 'examples' / 'DRM_on_PtHfC'
               / 'simulation_results' / 'CH4_1.000e+01#CO2_1.931e-01' / 'general_output.txt')
    data = parse_general_output_file(example, parse_stiffness_coefficients=True)
    assert data['stiffness_scaling_algorithm'] == 'prats2024'
    tags = data['stiffness_scaling_tags']
    assert tags['check_every'] == 500000
    assert (tags['min_separation'], tags['max_separation']) == (50., 100.)
    assert data['site_types'] == {'tC': 108, 'tM': 135, 'Pt': 36}
    assert data['n_sites'] == 279
    assert 'dCH_HfC' in data['symmetric_stiffness_scalable_steps']
    assert 'aCH4_HfC' in data['non_symmetric_stiffness_scalable_steps']

    # Two successive halvings of CH diffusion, with methane adsorption unchanged.
    history = data['stiffness_scaling_coefficients'].set_index('nevents')
    events = [0, 1000000, 1500000]
    assert history.loc[events, 'dCH_HfC'].tolist() == [1., 0.5, 0.25]
    assert history.loc[events, 'aCH4_HfC'].tolist() == [1., 1., 1.]
