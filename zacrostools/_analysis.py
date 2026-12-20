"""Common selection rules for sampled Zacros output."""
from decimal import Decimal
from numbers import Real

import numpy as np

from zacrostools.custom_exceptions import KMCOutputError


def get_analysis_indices(values, analysis_range, range_type, output_file):
    """Return a Python slice's start and exclusive stop for inclusive bounds.

    Each file's last recorded time or event count represents 100%.
    Include repeated boundary observations without extrapolating or interpolating.
    """
    if range_type not in ('time', 'nevents'):
        raise ValueError("range_type must be 'time' or 'nevents'.")
    if not isinstance(analysis_range, list) or len(analysis_range) != 2:
        raise ValueError("analysis_range must be a list of two percentages.")
    if not all(isinstance(x, Real) and not isinstance(x, bool) for x in analysis_range):
        raise ValueError("Both analysis_range limits must be numeric.")
    lower, upper = analysis_range
    if not 0 <= lower <= upper <= 100:
        raise ValueError("analysis_range must satisfy 0 <= start <= end <= 100.")

    if len(values) == 0:
        raise KMCOutputError(f"No complete observations in '{output_file}'.")
    if not np.isfinite(values).all() or np.any(values[1:] < values[:-1]):
        raise KMCOutputError(f"Expected finite, nondecreasing {range_type} in '{output_file}'.")

    # Avoid rounding 29% of 100 to 28.999... and excluding the last sample.
    endpoint = Decimal(str(values[-1]))
    bounds = [float(endpoint * Decimal(str(float(p))) / 100) for p in analysis_range]
    start = np.searchsorted(values, bounds[0], side='left')
    stop = np.searchsorted(values, bounds[1], side='right')
    if start >= stop:
        raise KMCOutputError(
            f"No observations in '{output_file}' for analysis_range={analysis_range}, "
            f"range_type='{range_type}'. Widen the range or report more frequently."
        )
    return start, stop
