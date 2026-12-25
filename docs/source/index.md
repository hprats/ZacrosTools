<header style="text-align: center; padding: 20px;">
    <img src="https://github.com/hprats/ZacrosTools/blob/main/docs/images/logo_without_background.png?raw=true" alt="ZacrosTools Logo" width="200"/>
</header>

# Welcome to the ZacrosTools documentation

[![PyPI](https://img.shields.io/pypi/v/zacrostools)](https://pypi.org/project/zacrostools/)
[![License](https://img.shields.io/github/license/hprats/ZacrosTools)](https://github.com/hprats/ZacrosTools/blob/main/LICENSE)
[![DOI](https://zenodo.org/badge/DOI/10.1021/acs.jpca.5c02802.svg)](https://doi.org/10.1021/acs.jpca.5c02802)
[![CI](https://github.com/hprats/ZacrosTools/actions/workflows/ci.yml/badge.svg)](https://github.com/hprats/ZacrosTools/actions/workflows/ci.yml)

ZacrosTools is a versatile toolkit designed to simplify the preparation and analysis of Kinetic Monte Carlo (KMC) simulations with **[Zacros](https://zacros.org/)**.

## Key features 

- **Automatize the creation of Zacros input files**
- **Perform scans over different pressures and temperatures**
- **Quickly read, analyze, and process Zacros output files**
- **Easily plot heatmaps from the simulation results**
- **Extensive documentation with detailed examples to help users get started**

<div style="text-align: center;"> <img src="https://github.com/hprats/ZacrosTools/blob/main/examples/DRM_on_PtHfC/multiple_heatmaps.png?raw=true" alt="Multiple heatmaps" width="700"/> </div>

## How to cite

If you use **ZacrosTools** in your research, please cite:

> Prats, H. ZacrosTools: A Python Library for Automated Preparation, Analysis, and Visualization of Kinetic Monte Carlo Simulations with Zacros. *J. Phys. Chem. A* **2025**, *129*, 6608–6614. DOI: [10.1021/acs.jpca.5c02802](https://doi.org/10.1021/acs.jpca.5c02802)


## Installation 

ZacrosTools is available on PyPI and can be installed using `pip`:

```bash
pip install zacrostools
```

Prerequisites:
- **Python 3.8 or higher**
- NumPy, pandas, SciPy, Matplotlib and packaging (installed automatically by pip)

Alternatively, the latest development version can be installed from GitHub as follows:

```bash
git clone https://github.com/hprats/ZacrosTools.git
cd ZacrosTools
pip install .
```

## Recent changes

### Version 2.13 — 2026-12-24

- Generate gas-free and vacuum simulations, including feeds with zero partial pressures.
- Select a target Zacros version with `create_job_dir(version="4.0", ...)`. The default is 5.0. Legacy stiffness scaling is available from 2.0. Symmetric steps require explicit `stiffness_scaling_algorithm='prats2024'` and Zacros 5.0 or later. Use `upscaling_limit` in place of the obsolete `upscaling_factor`.
- Use the same inclusive analysis window rules for species numbers and process statistics. Percentages refer to the last recorded time or event count in each file.
- Inspect `KMCOutput.ambiguous_site_types` when multiple binding modes prevent a unique assignment of site-specific coverages. Overall coverages remain available.

**Reanalysing existing simulations.** Time-weighted coverages and energies now use the state at the start of each recorded interval. Results may change, especially for uneven sampling. TOFs and total production are reported as `NaN` when fewer than two distinct times are available. Widen the analysis window or increase the reporting frequency in future simulations.

Full details are available in the [ZacrosTools CHANGELOG](https://github.com/hprats/ZacrosTools/blob/main/CHANGELOG.md).

## What's next

We plan to continue improving ZacrosTools with additional features, optimizations, and support for more advanced Zacros functionalities. Contributions are welcome!

## License

This project is licensed under the MIT License - see the [LICENSE](https://github.com/hprats/ZacrosTools/blob/main/LICENSE) file for details.

## Contributors

- **Hector Prats** - [hpratsga@ub.edu](mailto:hpratsga@ub.edu)

## Acknowledgements

- **Zeyu Wu**: for testing the library and reporting bugs

```{eval-rst}
.. toctree::
   :maxdepth: 2
   :caption: Contents

   citation.md
   gas_model.md
   energetics_model.md
   reaction_model.md
   energies_and_rates.md
   lattice_model.md
   writing_input_files.md
   reading_output_files.md
   plotting_single_simulation.md
   plotting_heatmaps.md
```
