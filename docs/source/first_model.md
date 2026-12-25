# Prepare your first simulation

What happens to CO coverage if we raise the gas pressure? To explore this question, we only need two events. A CO molecule can bind to an empty site (adsorption) or leave the surface (desorption).

We will prepare the input files for `CO(g) + * ⇌ CO*`, where the final asterisk means that CO is bound to the surface. The numbers below are for practice. They do not describe a particular catalyst.

Copy the Python blocks in order into a file called `prepare.py`. You can complete the input files with ZacrosTools alone. You will need Zacros to run the simulation.

## Choose the surface

Start with a square grid of 20 by 20 sites. The edges wrap around, so a molecule near one edge sees neighbours across the opposite edge. All 400 sites are equivalent.

```python
from zacrostools.lattice_model import LatticeModel
from zacrostools.gas_model import GasModel
from zacrostools.energetics_model import EnergeticsModel
from zacrostools.reaction_model import ReactionModel
from zacrostools.kmc_model import KMCModel

lattice = LatticeModel(
    lattice_type="default_choice",
    default_lattice_type="rectangular_periodic",
    lattice_constant=2.5,
    copies=[20, 20],
)
```

## Describe the gas

CO is a linear molecule. ZacrosTools uses its mass, symmetry and moment of inertia to calculate how often it adsorbs and desorbs. We choose gas-phase CO as our energy reference.

```python
gas = GasModel.from_dict({
    "CO": {
        "type": "linear",
        "gas_energy": 0.0,
        "gas_molec_weight": 28.01,
        "sym_number": 1,
        "inertia_moments": [8.7],
    }
})
```

## Assign an energy to adsorbed CO

Each bound CO lowers the energy by 0.8 eV. In this example, the energy does not depend on what the neighbours are doing.

```python
energetics = EnergeticsModel.from_dict({
    "CO_point": {
        "lattice_state": ["1 CO* 1"],
        "cluster_eng": -0.8,
    }
})
```

In `1 CO* 1`, the first number identifies the molecule within the pattern. The last number identifies which of its binding sites this is. CO binds through a single site here, so both numbers are 1.

## Tell Zacros what can happen

The initial state has one empty site. The final state has one adsorbed CO molecule. The same step describes the reverse process, so we only enter it once.

```python
reactions = ReactionModel.from_dict({
    "CO_adsorption": {
        "molecule_is": "CO",
        "initial": ["1 * 1"],
        "final": ["1 CO* 1"],
        "area_site": 6.25,
        "activ_eng": 0.0,
        "vib_energies_is": [266.0],
        "vib_energies_fs": [25.0, 25.0, 40.0, 40.0, 60.0, 245.0],
        "vib_energies_ts": [],
    }
})
```

Each site covers 2.5 × 2.5 = 6.25 Å². We assume CO can adsorb without crossing an energy barrier. The empty transition-state list selects the non-activated adsorption model. The vibration energies are in **meV**, while the barrier and cluster energy are in **eV**. See [energies and rates](energies_and_rates.md) for the calculation.

## Write the input files

Set the temperature to 500 K and the CO pressure to 0.1 bar. Ask Zacros to record the species counts every 100 events and stop after 10,000 events.

```python
model = KMCModel(
    lattice_model=lattice,
    gas_model=gas,
    energetics_model=energetics,
    reaction_model=reactions,
)
model.create_job_dir(
    job_path="co_low",
    temperature=500.0,
    pressure={"CO": 0.1},
    reporting_scheme={"species_numbers": "on event 100"},
    stopping_criteria={"max_steps": 10000},
    version="5.0",
)
```

Run `python prepare.py` from the folder containing the script. Use a new folder name for each calculation. ZacrosTools skips a job folder that already exists.

| File in `co_low` | What to look for |
|---|---|
| `lattice_input.dat` | The grid size and spacing |
| `energetics_input.dat` | The energy of one bound CO |
| `mechanism_input.dat` | The reversible step and its calculated rate parameters |
| `simulation_input.dat` | The gas, temperature, pressure and stopping conditions |

## Run and compare

This example targets Zacros 5.0. If you have another version, set `version` to match it before creating the folder. Run Zacros from inside `co_low` using the command supplied with your installation. For example, if the executable is called `zacros` and is on your path, run the following in a terminal.

```bash
cd co_low
zacros
cd ..
```

Check `general_output.txt` to see how the simulation ended. Once Zacros has written `specnum_output.txt`, run this code from the parent folder.

```python
from zacrostools.kmc_output import KMCOutput

result = KMCOutput(path="co_low", weights="time")
print(f"Mean CO coverage = {result.av_coverage['CO*']:.2f}%")
```

Now change the pressure to 1.0 bar and the job folder to `co_high`. Repeat the calculation and plot both coverage curves using the [first exercise](getting_started.md). More CO molecules strike the surface at higher pressure. Does the fraction of occupied sites rise by the same factor? Remember that each site can hold at most one CO.

Before comparing averages, check whether the coverage has settled and whether you have enough data. A short teaching run may need more events. To try several pressures, see [writing input files](writing_input_files.md).
