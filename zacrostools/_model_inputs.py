"""Shared validation for individual additions to tabular models."""
from copy import deepcopy
from math import isfinite

import pandas as pd


def read_entry(info, series, key, frame, allowed, error):
    """Return a detached row so normalization never mutates caller-owned data."""
    if (info is None) == (series is None):
        raise error(f"Provide exactly one dictionary or Series containing '{key}'.")
    if series is not None:
        if not isinstance(series, pd.Series) or not series.index.is_unique:
            raise error("Expected a pandas Series with unique field names.")
        info = series.to_dict()
    if not isinstance(info, dict):
        raise error(f"Expected a dictionary containing '{key}'.")
    row = deepcopy(info)
    name = row.pop(key, None)
    if not isinstance(name, str) or not name.strip():
        raise error(f"Missing or invalid '{key}'. Provide a non-empty string.")
    if name in frame.index:
        raise error(f"'{name}' already exists in the model.")
    unknown = row.keys() - allowed
    if unknown:
        raise error(f"Unknown fields for '{name}': {sorted(map(str, unknown))}")
    return name, row


def missing(value):
    return (isinstance(value, str) and not value.strip()) or (
        pd.api.types.is_scalar(value) and pd.isna(value)
    )


def number(value, field, error, *, positive=False, integer=False):
    """Accept numeric strings without silently rounding or discarding bad data."""
    try:
        if pd.api.types.is_bool(value) or not pd.api.types.is_scalar(value):
            raise TypeError
        result = float(value)
    except (ValueError, TypeError, OverflowError) as exc:
        raise error(f"'{field}' must be numeric.") from exc
    if not isfinite(result):
        raise error(f"'{field}' must be finite.")
    if positive and result <= 0:
        raise error(f"'{field}' must be positive.")
    if integer and not result.is_integer():
        raise error(f"'{field}' must be an integer.")
    return int(result) if integer else result


def append_row(frame, name, row):
    """Keep the original frame untouched until the candidate passes validation."""
    entry = pd.DataFrame([row], index=pd.Index([name], name=frame.index.name))
    return pd.concat([frame, entry])
