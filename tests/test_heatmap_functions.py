import numpy as np
import pytest

from zacrostools.heatmaps.heatmap_functions import convert_to_subscript, extract_value, get_axis_label


def test_pressure_axes(tmp_path):
    (tmp_path / 'simulation_input.dat').write_text(
        'temperature 525\npressure 2\nn_gas_species 2\n'
        'gas_specs_names CO2 H2\ngas_molar_fracs 0.05 0.95\nfinish\n')
    assert extract_value('temperature', tmp_path) == 525
    assert extract_value('total_pressure', tmp_path) == pytest.approx(np.log10(2))
    assert extract_value('pressure_CO2', tmp_path) == pytest.approx(-1)
    assert extract_value('pressure_H2', tmp_path) == pytest.approx(np.log10(1.9))


def test_chemical_labels():
    assert convert_to_subscript('C2H4') == 'C_2H_4'
    assert get_axis_label('pressure_CO2') == '$p_{CO_2}$ (bar)'
    assert get_axis_label('temperature') == '$T$ (K)'
    assert get_axis_label('total_pressure') == r'$p_{\mathrm{total}}$ (bar)'
    assert get_axis_label('custom') == 'custom'


@pytest.mark.parametrize('axis, content, message', [
    ('temperature', 'pressure 1', 'Temperature not found'),
    ('total_pressure', 'temperature 500', 'Total pressure not found'),
    ('pressure_H2', 'temperature 500', 'Total pressure not found'),
    ('total_pressure', 'pressure 0', 'zero or negative'),
    ('pressure_CO', 'pressure -1', 'zero or negative'),
    ('pressure_CO', 'pressure 1', 'specifications'),
    ('pressure_Ar', 'pressure 1\ngas_specs_names CO H2\ngas_molar_fracs 1 0', 'Ar'),
    ('pressure_H2', 'pressure 1\ngas_specs_names CO H2\ngas_molar_fracs 1 0', 'Partial pressure'),
    ('unknown', 'pressure 1', 'Incorrect magnitude'),
])
def test_invalid_axes(tmp_path, axis, content, message):
    (tmp_path / 'simulation_input.dat').write_text(content + '\nfinish\n')
    with pytest.raises(ValueError, match=message):
        extract_value(axis, tmp_path)
