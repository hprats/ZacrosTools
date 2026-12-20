"""Infer site multiplicities from Zacros patterns without loading history files."""
from collections import defaultdict
from pathlib import Path

from zacrostools.custom_exceptions import EnergeticsModelError


def _blocks(path):
    block = None
    with path.open() as stream:
        for line in stream:
            fields = line.partition('#')[0].split()
            if not fields:
                continue
            key = fields[0].lower()
            if key in ('cluster', 'step', 'reversible_step', 'irreversible_step'):
                block = []
                end = 'end_' + key
            elif block is not None:
                if key == end:
                    yield block
                    block = None
                else:
                    block.append(fields)


def binding_patterns(folder, denticity):
    """Keep dentate order within each molecule. None denotes unrestricted sites."""
    patterns = {s: [] for s in denticity}
    for filename in ('energetics_input.dat', 'mechanism_input.dat'):
        path = Path(folder) / filename
        if not path.exists():
            continue
        for block in _blocks(path):
            fields = {row[0].lower(): row[1:] for row in block}
            if 'sites' not in fields:
                raise EnergeticsModelError(f"Missing sites in {path}")
            size = int(fields['sites'][0])
            types = fields.get('site_types', [None] * size)
            if len(types) != size:
                raise EnergeticsModelError(f"Expected {size} site types in {path}")
            for i, row in enumerate(block):
                if row[0].lower() not in ('initial', 'final', 'lattice_state'):
                    continue
                molecules = defaultdict(dict)
                states = block[i + 1:i + 1 + size]
                if len(states) != size:
                    raise EnergeticsModelError(f"Incomplete {row[0]} in {path}")
                for site, state in zip(types, states):
                    if state[0] == '&':
                        continue
                    if len(state) < 3 or not state[2].isdigit():
                        raise EnergeticsModelError(f"Invalid state {state} in {path}")
                    entity, spec, dent = state[:3]
                    if spec == '*':
                        continue
                    if spec not in denticity:
                        raise EnergeticsModelError(f"Undeclared species {spec} in {path}")
                    molecule = molecules[entity, spec]
                    index = int(dent)
                    if index in molecule or not 1 <= index <= denticity[spec]:
                        raise EnergeticsModelError(f"Invalid dentate {index} for {spec} in {path}")
                    molecule[index] = site
                for (_, spec), molecule in molecules.items():
                    if len(molecule) != denticity[spec]:
                        raise EnergeticsModelError(f"Incomplete dentates for {spec} in {path}")
                    pattern = tuple(molecule[j + 1] for j in range(len(molecule)))
                    # An untyped energy term does not itself enable new binding modes.
                    if 'site_types' not in fields and filename == 'energetics_input.dat':
                        continue
                    if pattern not in patterns[spec]:
                        patterns[spec].append(pattern)
    for spec, choices in patterns.items():
        if not choices:
            choices.append((None,) * denticity[spec])
    return patterns
