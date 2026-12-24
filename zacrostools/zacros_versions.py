"""Compatibility rules for the Zacros executable, independent of ZacrosTools' version."""
from dataclasses import dataclass
from typing import FrozenSet, Union
import warnings

from packaging.version import InvalidVersion, Version

VersionInput = Union[str, int, float, Version]
MIN_ZACROS_VERSION = Version("2.0")
DEFAULT_ZACROS_VERSION = "5.0"
LATEST_ZACROS_VERSION = Version("5.0")


@dataclass(frozen=True)
class ZacrosCapabilities:
    stiffness_algorithms: FrozenSet[str]
    explicit_stiffness_algorithm: bool
    lattice_output_format: str


ZACROS_2 = ZacrosCapabilities(frozenset({"legacy"}), False, "legacy")
ZACROS_3_4 = ZacrosCapabilities(frozenset({"legacy"}), False, "standard")
ZACROS_5 = ZacrosCapabilities(frozenset({"legacy", "prats2024"}), True, "standard")

# Symmetric steps require Prats2024, even when the executable supports both algorithms.
SYMMETRIC_ALGORITHMS = frozenset({"prats2024"})
COMMON_STIFFNESS_TAGS = frozenset({
    "check_every", "min_separation", "max_separation", "tol_part_equil_ratio",
})
STIFFNESS_TAGS = {
    "legacy": COMMON_STIFFNESS_TAGS | {
        "max_qequil_separation", "stiffn_coeff_threshold", "scaling_factor",
    },
    "prats2024": COMMON_STIFFNESS_TAGS | {
        "min_noccur", "upscaling_limit", "downscaling_limit",
    },
}
INTEGER_STIFFNESS_TAGS = frozenset({"check_every", "min_noccur"})

LATTICE_OUTPUT_LABELS = {
    "legacy": {
        "area": "Surface area:",
        "n_sites": "Number of lattice sites:",
        "site_types": "Site type names and number of sites of that type:",
    },
    "standard": {
        "area": "Lattice surface area:",
        "n_sites": "Total number of lattice sites:",
        "site_types": "Site type names and total number of sites of that type:",
    },
}


def parse_zacros_version(version: VersionInput) -> Version:
    """Prefer strings for multi-digit minors, since Python evaluates 5.10 as 5.1."""
    try:
        parsed = Version(str(version).strip())
    except InvalidVersion as exc:
        raise ValueError(f"Invalid Zacros version: {version!r}") from exc
    if parsed < MIN_ZACROS_VERSION:
        raise ValueError(f"Zacros {parsed} is unsupported. Minimum version: {MIN_ZACROS_VERSION}.")
    if parsed > LATEST_ZACROS_VERSION:
        warnings.warn(f"Zacros {parsed} is newer than {LATEST_ZACROS_VERSION}. "
                      "Using the latest known compatibility rules.", UserWarning, stacklevel=2)
    return parsed


def get_zacros_capabilities(version: VersionInput) -> ZacrosCapabilities:
    """Return the input and output conventions for a target release."""
    parsed = parse_zacros_version(version)
    if parsed >= Version("5.0"):
        return ZACROS_5
    if parsed >= Version("3.0"):
        return ZACROS_3_4
    return ZACROS_2


def lattice_labels(capabilities):
    """Accept historical labels as fallbacks even if the banner is missing."""
    formats = list(LATTICE_OUTPUT_LABELS)
    if capabilities is not None:
        formats.sort(key=lambda name: name != capabilities.lattice_output_format)
    return {key: tuple(LATTICE_OUTPUT_LABELS[name][key] for name in formats)
            for key in ("area", "n_sites", "site_types")}
