import os
import warnings
import numpy as np
from typing import Union
from zacrostools._occupancy import binding_patterns
from zacrostools.simulation_input import parse_simulation_input_file
from zacrostools.general_output import parse_general_output_file
from zacrostools.specnum_output import parse_specnum_output_file
from zacrostools.custom_exceptions import enforce_types, KMCOutputError, EnergeticsModelError


class KMCOutput:

    """
    A class that represents a KMC (Kinetic Monte Carlo) simulation output.

    Attributes
    ----------
    area : float
        Lattice surface area (in Å²).
    av_coverage : Dict[str, float]
        Average coverage of surface species (in %). Example: `KMCOutput.av_coverage['CO']`.
    av_coverage_per_site_type : Dict[str, Dict[str, float]]
        Average coverage of surface species per site type (in %).
    ambiguous_site_types : dict
        Site types with unresolved multiplicity for each ambiguous species.
        Positive populations give NaN for these site-specific coverages.
    av_energy : float
        Average lattice energy (in eV·Å⁻²).
    av_total_coverage : float
        Average total coverage of surface species (in %).
    av_total_coverage_per_site_type : Dict[str, float]
        Average total coverage of surface species per site type (in %).
    coverage : Dict[str, np.ndarray]
        Coverage of surface species over time (in %). Example: `KMCOutput.coverage['CO']`.
    coverage_per_site_type : Dict[str, Dict[str, np.ndarray]]
        Coverage of surface species per site type over time (in %).
    cpu_time : float
        Final elapsed cpu time (in seconds).
    dominant_ads : str
        Most dominant surface species, used for plotting kinetic phase diagrams.
    dominant_ads_per_site_type : Dict[str, str or None]
        Most dominant surface species per site type, used for plotting kinetic phase diagrams.
    energy : np.ndarray
        Lattice energy (in eV·Å⁻²).
    final_energy : float
        Final lattice energy (in eV·Å⁻²).
    initial_time, final_time, delta_time : float
        First time, last time and elapsed seconds in the selected species data.
    initial_nevents, final_nevents, delta_nevents : int
        First and last cumulative event counts and their difference.
    n_observations : int
        Number of selected rows from specnum_output.txt.
    gas_specs_names : List[str]
        Gas species names.
    n_gas_species : int
        Number of gas species.
    n_sites : int
        Total number of lattice sites.
    n_surf_species : int
        Number of surface species.
    nevents : np.ndarray
        Number of events occurred.
    production : Dict[str, np.ndarray]
        Gas species produced over time. Example: `KMCOutput.production['CO']`.
    surf_specs_names : List[str]
        Surface species names.
    time : np.ndarray
        Simulated time (in seconds).
    tof : Dict[str, float]
        TOF (Turnover Frequency) of gas species (in molecules·s⁻¹·Å⁻²). Example: `KMCOutput.tof['CO2']`.
        NaN when fewer than two distinct simulation times are available.
    total_coverage : np.ndarray
        Total coverage of surface species over time (in %).
    total_coverage_per_site_type : Dict[str, np.ndarray]
        Total coverage of surface species per site type over time (in %). Example: `KMCOutput.total_coverage_per_site_type['top']`.
    total_production : Dict[str, float]
        Net change in molecule count, or NaN without a nonzero time interval. Example: `KMCOutput.total_production['CO']`.
    """

    def __init__(self, job_path: str = None, analysis_range: Union[list, None] = None, range_type: str = 'time',
                 weights: Union[str, None] = None, **kwargs):
        """
        Initialize the KMCOutput object by parsing simulation output files.

        Parameters
        ----------
        job_path : str, optional
            The path where the output files are located. (Previously named 'path'.)
            For backward compatibility, you can still pass this value using the keyword 'path'.
        analysis_range : List[float], optional
            Inclusive percentage bounds relative to the final time or event count
            in specnum_output.txt. Defaults to [0, 100]. Empty windows raise KMCOutputError.
        range_type : str, optional
            Determines the dimension used when applying `analysis_range`:
            - `'time'`: The percentages in `analysis_range` refer to segments of the total simulated time.
            - `'nevents'`: The percentages in `analysis_range` refer to segments of the total number of simulated events.
            Default is `'time'`.
        weights : str, optional
            Use 'time' for interval-start values, 'nevents' for interval-end values,
            or None for the arithmetic mean of recorded observations.
            If `None`, all weights are set to 1. Default value is `None`.
        """
        # Support backward compatibility: if job_path is not provided, check for 'path'
        if job_path is None:
            job_path = kwargs.pop('path', None)
        if job_path is None:
            raise TypeError("Missing required argument: job_path (or 'path' for backwards compatibility)")
        self.job_path = job_path

        if analysis_range is None:
            analysis_range = [0.0, 100.0]

        # Parse relevant data from the simulation_input.dat file
        data_simulation = parse_simulation_input_file(
            input_file=f'{self.job_path}/simulation_input.dat')

        self.random_seed = data_simulation['random_seed']
        self.temperature = data_simulation['temperature']
        self.pressure = data_simulation['pressure']
        self.n_gas_species = data_simulation['n_gas_species']
        self.gas_specs_names = data_simulation['gas_specs_names']
        self.gas_molar_fracs = data_simulation['gas_molar_fracs']
        self.n_surf_species = data_simulation['n_surf_species']
        self.surf_specs_names = data_simulation['surf_specs_names']
        self.surf_specs_dent = data_simulation['surf_specs_dent']

        # Parse relevant data from the general_output.txt file
        data_general = parse_general_output_file(
            output_file=f'{self.job_path}/general_output.txt')

        self.n_sites = data_general['n_sites']
        self.area = data_general['area']
        if self.area is None or not np.isfinite(self.area) or self.area <= 0:
            raise KMCOutputError(f"{self.job_path}: expected a positive 2D lattice surface "
                                 "area in general_output.txt before normalising energy and TOFs.")
        self.site_types = data_general['site_types']
        self.cpu_time = data_general['cpu_time']

        # Parse relevant data from the specnum_output.txt file
        data_specnum, header = parse_specnum_output_file(
            output_file=f'{self.job_path}/specnum_output.txt',
            analysis_range=analysis_range,
            range_type=range_type)

        self.nevents = data_specnum[:, 1]
        self.time = data_specnum[:, 2]
        self.n_observations = len(self.time)
        self.initial_time = self.time[0]
        self.final_time = self.time[-1]
        self.delta_time = self.final_time - self.initial_time
        self.initial_nevents = int(self.nevents[0])
        self.final_nevents = int(self.nevents[-1])
        self.delta_nevents = self.final_nevents - self.initial_nevents
        self.energy = data_specnum[:, 4] / self.area  # in eV/Å2

        # If the energy is constant, avoid numerical noise in polyfit by setting slope to zero.
        if len(self.nevents) > 1 and np.ptp(self.nevents) == 0:
            self.energyslope = np.nan
        elif np.ptp(self.energy) > 1e-12:
            self.energyslope = abs(np.polyfit(self.nevents, self.energy, 1)[0])  # in eV/Å²/step
        else:
            self.energyslope = 0.0

        self.final_energy = data_specnum[-1, 4] / self.area
        self.av_energy = self.get_average(array=self.energy, weights=weights)

        # Compute production and TOF
        self.production = {}  # in molecules
        self.total_production = {}  # useful when calculating selectivity (i.e., set min_total_production)
        self.tof = {}  # in molecules·s⁻¹·Å⁻²
        gas_start = 5 + self.n_surf_species
        expected_columns = gas_start + self.n_gas_species
        if len(header) != expected_columns or data_specnum.shape[1] != expected_columns:
            raise KMCOutputError(
                f"Expected {expected_columns} specnum columns for "
                f"{self.n_surf_species} surface and {self.n_gas_species} gas species, "
                f"found {len(header)} header and {data_specnum.shape[1]} data columns."
            )
        insufficient_time = len(self.time) < 2 or np.ptp(self.time) == 0
        if insufficient_time and self.n_gas_species:
            warnings.warn(
                f"{self.job_path}: at least two distinct simulation times are required. "
                "Setting TOFs and total production to NaN. Consider a wider analysis range.",
                RuntimeWarning, stacklevel=2
            )

        for i in range(gas_start, expected_columns):
            gas_spec = header[i]
            gas_data = data_specnum[:, i]
            self.production[gas_spec] = gas_data
            if insufficient_time:
                self.total_production[gas_spec] = np.nan
                self.tof[gas_spec] = np.nan
                continue

            self.total_production[gas_spec] = gas_data[-1] - gas_data[0]
            if np.ptp(gas_data) == 0:
                self.tof[gas_spec] = 0.0
            else:
                slope = np.polyfit(self.time, gas_data, 1)[0]
                self.tof[gas_spec] = slope / self.area

        self._calculate_coverages(data_specnum[:, 5:gas_start], header[5:gas_start], weights)

    def _check_capacity(self, occupied, capacity, label):
        invalid = np.flatnonzero(occupied > capacity)
        if invalid.size:
            i = invalid[0]
            raise KMCOutputError(
                f"{self.job_path}: at t={self.time[i]:.9g} s, {label} requires at least "
                f"{occupied[i]:.0f} occupied sites but only {capacity} are available."
            )

    def _average_coverage(self, values, weights):
        average = self.get_average(values, weights)
        # Counts were validated before averaging. A weighted sum can still
        # overshoot the upper bound by a few floating-point units.
        if 100 < average <= 100 + 1e-10:
            return 100.0
        return average

    def _calculate_coverages(self, counts, names, weights):
        denticity = dict(zip(self.surf_specs_names, self.surf_specs_dent))
        if any(d < 1 or d != int(d) for d in denticity.values()):
            raise KMCOutputError(f"{self.job_path}: expected positive integer denticities.")
        if self.n_sites <= 0 or any(n <= 0 for n in self.site_types.values()):
            raise KMCOutputError(f"{self.job_path}: expected positive site capacities.")
        if set(names) != set(denticity) or len(names) != len(denticity):
            raise KMCOutputError(f"{self.job_path}: surface species do not match simulation_input.dat.")
        patterns = binding_patterns(self.job_path, denticity) if len(self.site_types) > 1 else {}
        self.ambiguous_site_types = {}
        self.coverage, self.av_coverage = {}, {}
        self.coverage_per_site_type = {st: {} for st in self.site_types}
        self.av_coverage_per_site_type = {st: {} for st in self.site_types}
        self.total_coverage_per_site_type = {}
        self.av_total_coverage_per_site_type = {}
        self.dominant_ads_per_site_type = {}
        occupied = np.zeros_like(self.time)
        minimum = {st: np.zeros_like(self.time) for st in self.site_types}
        unknown = {st: np.zeros(self.time.size, dtype=bool) for st in self.site_types}

        for spec, population in zip(names, counts.T):
            bad = np.flatnonzero(~np.isfinite(population) | (population < 0)
                                 | (population != np.floor(population)))
            if bad.size:
                i = bad[0]
                raise KMCOutputError(f"{self.job_path}: invalid population {population[i]} "
                                     f"for {spec} at t={self.time[i]:.9g} s.")
            n = population * denticity[spec]
            occupied += n
            self.coverage[spec] = 100 * n / self.n_sites
            self.av_coverage[spec] = self._average_coverage(self.coverage[spec], weights)
            choices = patterns.get(spec, [])
            unresolved = any(site not in self.site_types for mode in choices for site in mode)
            ambiguous = []
            for st, capacity in self.site_types.items():
                if len(self.site_types) == 1:
                    multiplicities = {denticity[spec]}
                elif unresolved:
                    # An unrestricted or unresolved pattern may use any type.
                    multiplicities = {0, denticity[spec]}
                else:
                    multiplicities = {mode.count(st) for mode in choices}
                required = population * min(multiplicities)
                minimum[st] += required
                values = 100 * required / capacity
                if len(multiplicities) > 1:
                    ambiguous.append(st)
                    values[population > 0] = np.nan
                    unknown[st] |= population > 0
                self.coverage_per_site_type[st][spec] = values
                self.av_coverage_per_site_type[st][spec] = self._average_coverage(values, weights)
            if ambiguous:
                self.ambiguous_site_types[spec] = ambiguous
                warnings.warn(
                    f"{self.job_path}: ambiguous site occupancy for {spec} on {ambiguous}. "
                    "Positive populations give NaN for unresolved site coverages. "
                    "Overall coverage is available. Consider separate species per binding mode.",
                    UserWarning, stacklevel=3)

        self._check_capacity(occupied, self.n_sites, 'the lattice')
        self.total_coverage = 100 * occupied / self.n_sites
        self.av_total_coverage = self._average_coverage(self.total_coverage, weights)
        self.dominant_ads = max(self.av_coverage, key=self.av_coverage.get, default=None)
        for st, capacity in self.site_types.items():
            self._check_capacity(minimum[st], capacity, f"site type {st}")
            total = 100 * minimum[st] / capacity
            total[unknown[st]] = np.nan
            self.total_coverage_per_site_type[st] = total
            average = self._average_coverage(total, weights)
            self.av_total_coverage_per_site_type[st] = average
            averages = self.av_coverage_per_site_type[st]
            self.dominant_ads_per_site_type[st] = (
                max(averages, key=averages.get, default=None) if np.isfinite(average) else None
            )

    def get_average(self, array, weights):
        """
        Calculate the average of an array with optional weighting.

        Time weighting holds each recorded state until the next observation.
        This gives the residence-time average when every event is recorded
        and approximates it when intermediate states are unavailable.

        Parameters
        ----------
        array : np.ndarray
            The array of values to average.
        weights : str or None
            The weights to apply when calculating the average. Possible values are:
            - `None`: No weighting; all weights are set to 1.
            - `'time'`: Weight each interval-start value by elapsed simulation time.
            - `'nevents'`: Weight each interval-end value by the number of events.

        Returns
        -------
        float
            The calculated average value.
        """
        if weights not in [None, 'time', 'nevents']:
            raise KMCOutputError(f"'weights' must be one of the following: 'none' (default), 'time', or 'nevents'.")

        if len(array) == 1:
            # If the catalyst is poisoned, it could be that the last ∆t is very high and the time window only
            # contains one row. In that case, do not compute the average
            return float(array[0])
        if weights is None:
            return np.average(array)
        if weights == 'time':
            intervals = np.diff(self.time)
            values = array[:-1]
        else:
            intervals = np.diff(self.nevents)
            values = array[1:]
        if intervals.sum() == 0:
            return np.nan
        # A missing value at a zero-weight observation contributes nothing.
        if np.isnan(values).any():
            keep = intervals != 0
            return np.average(np.asarray(values)[keep], weights=intervals[keep])
        return np.average(values, weights=intervals)

    @enforce_types
    def get_selectivity(self, main_product: str, side_products: list):
        """
        Calculate the selectivity of the main product over side products.

        Parameters
        ----------
        main_product : str
            Name of the main product.
        side_products : List[str]
            Names of the side products.

        Returns
        -------
        float
            The selectivity of the main product (in %) over the side products.

        Notes
        -----
        The selectivity is calculated as:
            selectivity = (TOF_main_product / (TOF_main_product + sum(TOF_side_products))) * 100

        If the total TOF is zero, the selectivity is returned as NaN.
        """
        selectivity = float('NaN')
        tof_side_products = 0.0
        for side_product in side_products:
            tof_side_products += self.tof[side_product]
        if self.tof[main_product] + tof_side_products != 0:
            selectivity = self.tof[main_product] / (self.tof[main_product] + tof_side_products) * 100
        return selectivity


def get_dentate_types(job_path: str = None, **kwargs):
    """
    Retrieve surface species data including the number of dentates and the associated site types for each surface species.

    Parameters
    ----------
    job_path : str, optional
        The path to the directory containing the simulation input files (simulation_input.dat and energetics_input.dat).
        (Previously named 'path'.) For backward compatibility, you can pass 'path' instead.

    Returns
    -------
    dict
        A dictionary mapping each surface species name to a list of site types indexed by dentate number (1-based).
    """
    # backward compatibility for 'path'
    if job_path is None:
        job_path = kwargs.pop('path', None)
    if job_path is None:
        raise TypeError("Missing required argument: job_path (or 'path' for backwards compatibility)")

    # parse simulation input for species and dentates
    sim_data = parse_simulation_input_file(input_file=f"{job_path}/simulation_input.dat")
    surf_specs = sim_data.get('surf_specs_names', [])
    dent_counts = sim_data.get('surf_specs_dent', [])
    species_dentates = dict(zip(surf_specs, dent_counts))

    # default lattice: every dentate on default site
    if check_default_lattice(job_path=job_path):
        return {spec: ['StTp1'] * species_dentates[spec] for spec in surf_specs}

    # Preserve the original list format for callers requiring a unique mapping.
    result = {}
    for spec, modes in binding_patterns(job_path, species_dentates).items():
        if any(None in mode for mode in modes) or len({tuple(sorted(m)) for m in modes}) > 1:
            raise EnergeticsModelError(
                f"No unique site mapping for {spec}. Use KMCOutput.ambiguous_site_types.")
        result[spec] = list(modes[0])
    return result


def check_default_lattice(job_path: str = None, **kwargs):
    """
    Check whether the simulation uses a default lattice configuration.

    Parameters
    ----------
    job_path : str, optional
        The path to the directory containing the `lattice_input.dat` file.
        (Previously named 'path'.) For backward compatibility, you can pass 'path' instead.

    Returns
    -------
    bool
        True if the `lattice_input.dat` file indicates a default lattice configuration, False otherwise.
    """

    if job_path is None:
        job_path = kwargs.pop('path', None)
    if job_path is None:
        raise TypeError("Missing required argument: job_path (or 'path' for backwards compatibility)")

    with open(os.path.join(job_path, 'lattice_input.dat'), 'r') as file:
        for line in file:
            if 'lattice' in line and 'default_choice' in line:
                return True
    return False
