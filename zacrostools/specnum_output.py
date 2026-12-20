from pathlib import Path
from typing import Union, List
import numpy as np
from zacrostools._analysis import get_analysis_indices
from zacrostools.custom_exceptions import KMCOutputError


def parse_specnum_output_file(output_file: Union[str, Path], analysis_range: List[float], range_type: str):
    """
    Parses the specnum_output.txt file.

    Parameters
    ----------
    output_file : Union[str, Path]
        Path to the specnum_output.txt file.
    analysis_range : List[float]
        Inclusive percentage bounds relative to this file's last observation.
        Only observations within the requested interval are used.
    range_type : str
        Either 'time' or 'nevents'.

    Returns
    -------
    Tuple[np.ndarray, List[str]]
        A tuple containing:
        - data_slice: The sliced data as a NumPy array.
        - header: List of header column names.
    """
    output_file = Path(output_file)
    if not output_file.is_file():
        raise FileNotFoundError(f"Output file '{output_file}' does not exist.")

    # Read the header
    with output_file.open('r') as infile:
        header_line = infile.readline()
        header = header_line.strip().split()

    # Read the data
    try:
        data = np.loadtxt(str(output_file), skiprows=1)
    except Exception as e:
        raise ValueError(f"Could not read data from '{output_file}': {e}")

    if data.size == 0:
        raise KMCOutputError(f"No data found in '{output_file}'.")

    # Ensure data is at least 2D (in case of single row)
    if data.ndim == 1:
        data = data[np.newaxis, :]

    column = data[:, 2 if range_type == 'time' else 1]
    start, stop = get_analysis_indices(column, analysis_range, range_type, output_file)
    return data[start:stop], header
