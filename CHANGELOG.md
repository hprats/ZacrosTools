# Changelog

All notable changes to this project are documented in this file.

### Unreleased

#### Breaking change

- Gas-phase species are now added and removed with `GasModel.add_gas_species()` and `GasModel.remove_gas_species()`.

#### Added

- Optional `sticking_coefficient` for gas steps with calculated prefactors. Both directions scale together, preserving `pe_ratio`. Missing values leave rates unchanged.

#### Fixed

- Rejected additions leave the original model unchanged. The three addition methods copy their inputs and reject unknown fields, blank names and invalid numeric values.
- Gas additions preserve the caller’s dictionary or Series and reject fractional degeneracies. Cluster additions reject empty lattice states and fractional graph multiplicities.
- Step additions validate site counts, gas areas and vibrational data before committing a row.

- `ReactionModel.add_step()` now accepts `area_site` for gas steps.

### Version 2.13 — 2026-12-24

#### Added

- **Zacros compatibility.** Target Zacros 2.0 through 5.0 with `create_job_dir(version=...)`. The default remains 5.0. Integers and floats still work. Use strings to preserve multi-digit minor versions such as `"5.10"`. Newer releases trigger a compatibility warning.
- **Gas-free and vacuum simulations.** Generate jobs without gas species or with zero total pressure. Partial pressures are matched to the declared species, and omitted species receive zero partial pressure.
- **Output parsing.** Recognise older lattice summaries and legacy stiffness-scaling messages. When the version is missing or unreadable, the parser warns and uses the output labels to identify the format.

#### Changed

- **Stiffness scaling.** Legacy scaling is available from Zacros 2.0. Prats2024 requires Zacros 5.0 or later. For symmetric steps, explicitly set `stiffness_scaling_algorithm='prats2024'`. Incompatible requests now raise an error instead of silently changing the simulation. Replace the preliminary `upscaling_factor` input tag with `upscaling_limit`. Historical output remains readable.
- **Time-weighted averages.** With `weights='time'`, coverages and lattice energies use the state at the start of each recorded interval. Reanalysing existing runs can change results, especially with uneven sampling. Sparse output still gives an estimate. Event-weighted and unweighted averages are unchanged.
- **Analysis windows.** Species numbers and process statistics now include both boundaries, using each file's final recorded time or event count as 100%. Empty windows raise an informative error.

#### Fixed

- **Site occupancy.** Validate populations and occupied sites at every observation. Overall coverage uses adsorbate denticity. When binding modes cannot be distinguished, affected site-specific coverages return `NaN` for positive populations and the dominant species can be `None`. See `KMCOutput.ambiguous_site_types`.
- **Turnover frequencies.** Fewer than two distinct sampling times now produce a warning and `NaN` for TOFs and total production. Constant counts over a nonzero time interval still give zero TOF.
- **Normalisation and plotting.** Reject missing or invalid surface areas before normalising energies and rates. Recognised 3D lattice volumes are unsupported. Signed ΔTOF heatmaps now use symmetric logarithmic normalisation when logarithmic scaling is requested.
- **Installation and testing.** Corrected Python 3.11 compatibility issues, declared missing dependencies and expanded regression tests for input generation and output analysis.

### Version 2.12 — 2026-08-27

#### Added
- **Multiple gas-phase species per reaction side**: `ReactionModel` now accepts one or more whitespace-separated species in `molecule_is` and `molecule_fs`, e.g. `molecule_is='CO2 H2'`.
  - `gas_reacs_prods` is written with the corresponding stoichiometric coefficient for every species.
  - Repeated species are combined, and species appearing on both sides are assigned their net coefficient.
  - For steps with multiple gas reactants or products in one direction, `fixed_pre_expon` and `fixed_pe_ratio` must be supplied because automatic pre-exponential calculation remains limited to one gas species per direction.

#### Changed
- **Simplified fixed-rate reaction models**: Steps defining both `fixed_pre_expon` and `fixed_pe_ratio` no longer need to provide `vib_energies_is` or `vib_energies_fs`.
- **Stricter validation for calculated prefactors**: Non-fixed steps must provide non-empty `vib_energies_is` and `vib_energies_fs` lists.
- **Fixed-step scaling validation**: `ReactionModel` now raises an error if `manual_scaling` is applied to a step using fixed pre-exponential values.

#### Improved
- **Documentation and examples**: Updated the project overview and expanded the input-generation example to demonstrate scans over temperature and multiple gas pressures.

### Version 2.11 — 2025-11-04

#### Changed
- **Mode rename and new definition in `dtof.py`:**  
  - The former `difference_type='relative'` mode (which computed the ratio `|TOF(main)/TOF(ref)|`) has been **renamed to** `difference_type='ratio'`.  
  - A new `difference_type='relative'` is introduced to compute the **percent difference**:  
    ΔTOF_rel = (TOF(main) − TOF(ref)) / TOF(ref) × 100

#### Added
- **New `difference_type` options in `plot_dtime`:**  
  - Added support for `difference_type='ratio'`:  
    Δt = t(main) / t(ref)  
    - The colorbar is **logarithmic**, spanning **[10⁻ᴺ, 10⁺ᴺ]**, and centered at **10⁰**.  
  - Added support for `difference_type='speedup'`:  
    - Uses the **same ratio definition** as above, but the colorbar spans **[10⁰, 10⁺ᴺ]**, showing only values ≥ 1.

### Version 2.10 — 2025-11-03

#### Changed
- **Redefined relative ∆TOF calculation in `dtof.py`**:  
  - The `difference_type='relative'` mode now computes |TOF(main) / TOF(ref)| instead of the previous fractional form (TOF(main) - TOF(ref)) / |TOF(ref)|
  - The colorbar for relative ∆TOF is now **logarithmic by default**, centered at **10⁰ (ratio = 1)**.  
  - The range automatically adapts to the nearest order of magnitude of the data (e.g., from 10⁻² to 10²).  
    - Users may still specify `max_dtof` to manually set the range; the colorbar will then span `[10^{-N}, 10^{+N}]`, where `10^N` is the closest power of ten to the given value.  
  - When using `difference_type='relative'`, the `scale` parameter is automatically forced to `'log'`.  
- **Improved automatic titles in heatmaps:**:  
  - In `heatmaps.time`, `auto_title=True` now omits units from the title.
  - In `heatmaps.coverage` and `heatmaps.phasediagram`, `auto_title=True` now omits the site type name if a default lattice is used. 
  
#### Removed
- **Deprecated `percent` parameter**:  
  - The `percent` keyword is **no longer supported** in `plot_dtof()`.

### Version 2.9 — 2025-10-07

#### Fixed
- **Missing heatmaps subpackage in PyPI builds**: The `zacrostools.heatmaps` folder is now correctly included in the package distribution.  
  - Added an `__init__.py` file to ensure it is recognized as a subpackage.  
  - Users can now successfully import plotting functions such as:
    ```python
    from zacrostools.heatmaps.tof import plot_tof
    from zacrostools.heatmaps.coverage import plot_coverage
    from zacrostools.heatmaps.phasediagram import plot_phasediagram
    ```
  - This fix ensures compatibility when installing ZacrosTools via `pip` or from PyPI.

### Version 2.8 — 2025-10-01

#### Added
- **Monoatomic gas species support**: `GasModel` now accepts a third `type` value: `"monoatomic"`.  
  - For monoatomics, rotational partition is treated as 1, so `sym_number` and `inertia_moments` may be **omitted or set to `None`**.  
  - CSVs that contain **only** monoatomic species no longer need `sym_number` or `inertia_moments` columns.  
  - Works seamlessly with `ReactionModel` and the updated partition/pre-exponential functions.

#### Changed
- **Fixed pre-exponential factors are now step-level fields**: Instead of passing `fixed_pre_expon` / `fixed_pe_ratio` to `ReactionModel.write_mechanism_input()`, define them **per step** (like other optional columns).  
  - New optional columns on each step:  
    - `fixed_pre_expon` (float): forward pre-exponential written as-is  
    - `fixed_pe_ratio` (float): ratio `pe_fwd/pe_rev` written as-is  
  - When provided together for a step, ZacrosTools **does not** apply manual scaling or graph multiplicity to that step’s pre-exponential.
  - Incompatibilities are enforced:
    - `stiffness_scalable_steps='all'` is not allowed if any step is fixed  
    - A fixed step cannot appear in `stiffness_scalable_steps`  
    - A fixed step cannot appear in `stiffness_scalable_symmetric_steps`

### Version 2.7 — 2025-09-25

#### Added
- **Fixed pre-exponential option**: Users can now fix the pre-exponential factor (`pre_expon`) and ratio (`pe_ratio`) of selected steps by providing `fixed_pre_expon` and `fixed_pe_ratio` dictionaries to `ReactionModel.write_mechanism_input()`. This bypasses automatic computation.  
  - Incompatible with `stiffness_scalable_steps='all'`.  
  - Incompatible with listing fixed steps in either `stiffness_scalable_steps` or `stiffness_scalable_symmetric_steps`.

### Version 2.6 — 2025-09-24

#### Changed
- **Gas-phase molecule parameter update**: the deprecated `molecule` parameter has been replaced by two explicit parameters, `molecule_is` and `molecule_fs`, which indicate the presence of gas-phase species in the initial or final state of a step, respectively. Using `molecule` will trigger a `DeprecationWarning`.  

#### Added
- **Bidirectional gas-phase step support**: ZacrosTools now accepts the definition of reaction steps involving gas-phase species in either direction (initial or final state). Previously, gas-phase species were only allowed in the initial state (adsorption).

### Version 2.5 — 2025-07-30

#### Added
- **Additional keywords support**: added an `additional_keywords` parameter to `KMCModel.create_job_dir` and `write_simulation_input` to append additional Zacros keywords to `simulation_input.dat`.  
- **`sign` parameter for ∆time heatmaps**: introduced a `sign` argument in `plot_dtime` (`'both'`, `'positive'`, or `'negative'`) to filter ∆time values by sign.  
- **Issue masking in ∆TOF heatmaps**: added a `check_issues` parameter to `plot_dtof` (`'none'`, `'both'`, `'main'`, or `'ref'`) to mask cells flagged by `detect_issues`.  
- **Unspecified state support**: `EnergeticsModel` now accepts the `& & &` placeholder in `lattice_state` definitions to represent unspecified site states.  
- **Multidentate species support**: `EnergeticsModel` handles adsorbates multidentate surface species occupying multiple site types.  

#### Changed 
- **Surface species name parsing**: removed the requirement that species names end with `*`. Surface species names now stay exactly as typed by the user (i.e. no removal of `*` at the end).

#### Fixed
- **`parse_general_output_file` crash**: fixed a bug that caused a crash when an initial state is provided.
- **∆TOF docstring & title logic**: corrected the relative ∆TOF formula in `plot_dtof`’s docstring.

### Version 2.4 — 2025-04-11

#### Added
- **Specialized functions for creating heatmaps**: New functions `plot_dtime` and `plot_cputime`.

#### Fixed
- **Stiffness scalable steps**: Resolved a bug where `stiffness_scalable_steps = 'all'` could be ignored.

### Version 2.3 — 2025-04-04

#### Added
- **Specialized functions for creating heatmaps**: Each heatmap type now has its own function (e.g., `plot_tof`, `plot_selectivity`).
- **∆TOF heatmaps**: New function `plot_dtof` computes and plots the difference in TOF (absolute or relative) between two simulations.
- **Periodic lattice plotting**: New function `plot_periodic_lattice` to visualize a periodic lattice model.
- **Stiffness scalable steps**: It is now possible to set `stiffness_scalable_steps = 'all'` in `create_job_dir`.
- **Zacros version parameter**: New `version` parameter in `create_job_dir` to specify the Zacros version.

#### Fixed
- **Non-zero TOF bug**: Resolved a numerical issue where a poisoned catalyst could yield a non-zero TOF.
- **Adsorption step bug**: Fixed a requirement for `vib_energies_ts` in non-activated steps when creating a reaction model from a dictionary.
- **Event frequencies**: Updated `plot_procstat` to ensure compatibility with models that include irreversible steps.

### Version 2.2 — 2024-12-20

#### Added
- **Plot event frequencies**: introduced the ability to parse the event frequencies from `procstat_output.txt` using `zacrostools.procstat_output` and visualize them.
- **Plot stiffness coefficients**: added functionality to parse stiffness coefficient information from `general_output.txt` using `zacrostools.parse_general_output_file` and generate corresponding plots.
- **Examples:**  
  - **`DRM_on_PtHfC`**: Demonstrates how to analyze hundreds of output files to generate heatmaps and plot the event frequencies and stiffness coefficients.
  - **`custom_lattice_models`**: Illustrates how to create custom lattice models for Zacros simulations.

#### Changed
- **Analysis of output files:**  
  - Renamed `window_percent` to `analysis_range` 
  - Renamed `window_type` to `range_type`

#### Improved
- **Documentation**: Improved the [ZacrosTools Documentation](https://zacrostools.readthedocs.io/en/latest/).

### Version 2.1 — 2024-11-27

#### Added
- **New classes and methods**: introduced the following classes, which can be instantiated from a Python dictionary, a Pandas DataFrame, or a `.csv` file:
  - `GasModel`: information about gas-phase species. Methods available: `add_species` and `remove_species`. 
  - `EnergeticsModel`: information about each cluster in the cluster expansion. Methods available: `add_cluster`, `remove_cluster` and `write_energetics_input`.
  - `ReactionModel`: information about each elementary step. Methods available: `add_step`, `remove_steps` and `write_mechanism_input`.
- **Automatic neighboring structure generation**: use a distance criteria between site to automatically create the neighboring structure for a custom lattice model. 
- **Total pressure in heatmap axes**: the `total_pressure` parameter can now be selected for either the `x` or `y` axis in heatmap plots, enabling the creation of pressure vs temperature heatmaps.
- **Continuous integration tests**: added a new test for GitHub Actions that generates all input files and compares them against reference files to ensure consistency.
- **New parameters**: 
  - `sig_figs_lattice`: added to `KMCModel.create_job_dir` to control the number of significant figures used when writing coordinates in `lattice_input.dat`.
  - `show_max`: added to `plot_heatmap` to display a green 'x' marker at the point with the highest TOF. 

#### Changed
- **Building a `KMCModel`**: the `KMCModel` construction process now requires a `GasModel`, an `EnergeticsModel`, a `ReactionModel`, and a `LatticeModel`.

#### Improved
- **Output file parsing**: enhanced `parse_general_output` to support parsing `general_output.txt` files generated by Zacros version 2.x. 
- **Parameter validation**: improved the parsing and validation of selected parameters across all modules to prevent errors. 
- **Docstrings**: updated all docstrings to adhere to the NumPy format for better clarity and consistency.
- **Documentation**: Improved the [ZacrosTools Documentation](https://zacrostools.readthedocs.io/en/latest/).

### Version 1.3 — 2024-11-07

#### Added
- **Comprehensive test suite with Pytest**: Implemented a suite of tests using Pytest to ensure code reliability and facilitate future development.
- **Continuous integration with GitHub Actions**: Set up CI workflows to automatically run tests on every push and pull request, enhancing code quality and preventing regressions.
- **Documentation**:
  - Updated `README.md` with detailed installation instructions, usage examples, badges, and contributor guidelines.

### Version 1.2 — 2024-11-06

#### Added
- **New parameters in `KMCModel.create_job_dir`**: Introduced new parameters in anticipation of a future version of Zacros.

#### Changed
- **Parameter renaming in `KMCModel.create_job_dir`**:
  - Renamed `auto_scaling_steps` to `stiffness_scaling_steps`.
  - Renamed `auto_scaling_tags` to `stiffness_scaling_tags`.

#### Fixed
- **Surface species list bug**: Resolved an issue where, if only one surface species was declared, `surf_specs_dent` would be an integer instead of a list.
- **Total pressure format**: Fixed a bug where the total pressure could be written as an integer, causing simulation crashes.

#### Improved
- **Keyword validation**: Added checks to ensure that the keywords provided in `stiffness_scaling_tags` are allowed.
- **Documentation enhancements**: Improved the [ZacrosTools Documentation](https://zacrostools.readthedocs.io/en/latest/).

### Version 1.1 — 2024-10-13

#### Added
- **Data validation in `plot_result.py`**: Implemented data validation and error handling to improve robustness.
- **Support for multidentate species**: ZacrosTools now supports multidentate species.
- **Compatibility with default lattices**: Added support for default lattice configurations.

#### Changed
- **`detect_issues` function**:
  - Adjusted the function to consider only the specified analysis range.
  - Changed default `analysis_range` from `[50, 100]` to `[30, 100]`.

#### Fixed
- **Vibrational energies bug**: Fixed an issue where specifying vibrational energies of 0.0 could cause unexpected behavior.

#### Improved
- **Documentation**: Updated and expanded the [ZacrosTools Documentation](https://zacrostools.readthedocs.io/en/latest/).

### Version 1.0 — 2024-09-06

#### Initial Release
- Launched ZacrosTools with core functionalities for preparing Zacros input files and parsing output data.
