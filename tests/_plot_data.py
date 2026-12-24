"""Small file-backed scans for the plotting tests. No Zacros executable required."""
import numpy as np
import matplotlib
import pytest

matplotlib.use('Agg')
import matplotlib.pyplot as plt


@pytest.fixture(autouse=True)
def close_figures():
    before = set(plt.get_fignums())
    yield
    for number in set(plt.get_fignums()) - before:
        plt.close(number)


def axes():
    return plt.subplots(figsize=(4, 3))[1]


def make_scan(root, rates=(1, 2, 3, 4, 5, 6), times=(1, 2, 3, 4, 5, 6), drift=6):
    """Rows are pressures 1 and 10 bar, columns are temperatures 400, 500 and 600 K."""
    root.mkdir()
    # Folder names and creation order deliberately differ from coordinate order.
    for k in (4, 2, 6, 3, 1, 5):
        path = root / f'case_{7-k}'
        path.mkdir()
        temperature = 400 + 100 * ((k - 1) % 3)
        pressure = 1 if k <= 3 else 10
        (path / 'simulation_input.dat').write_text(
            f'random_seed 123456\ntemperature {temperature}\npressure {pressure}\n'
            'n_gas_species 3\ngas_specs_names CO CO2 CH4\ngas_molar_fracs 1 0 0\n'
            'n_surf_species 2\nsurf_specs_names A* B*\nsurf_specs_dent 1 1\nfinish\n')
        (path / 'lattice_input.dat').write_text(
            'lattice default_choice\nrectangular_periodic 1.0 5 2\nend_lattice\n')
        (path / 'general_output.txt').write_text(
            'ZACROS 5.0\nLattice setup:\nLattice surface area: 10\n'
            'Total number of lattice sites: 10\nNumber of site types: 1\n'
            'Site type names and total number of sites of that type:\nStTp1 (10)\n'
            f'Performance facts:\nElapsed CPU time: {10*k} seconds\n')
        duration, rate = times[k-1], rates[k-1]
        slope = 1.e-8 if k == drift else k * 1.e-11
        rows = ['Entry Nevents Time Temperature Energy A* B* CO CO2 CH4']
        for n in range(3):
            t = duration * n / 2
            events = 1000000 * n
            energy = -10 + 10 * slope * events
            rows.append(f'{n+1} {events} {t} {temperature} {energy} {k} 3 '
                        f'{-100*t:g} {rate*10*t:g} {(10-rate)*10*t:g}')
        (path / 'specnum_output.txt').write_text('\n'.join(rows) + '\n')
    return root


def mesh_values(mesh):
    # Matplotlib versions differ in whether QuadMesh returns a flat array.
    return np.ma.asarray(mesh.get_array(), dtype=float).filled(np.nan).reshape(2, 3)
