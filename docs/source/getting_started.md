# Plot your first result

How much of a catalyst's surface is covered by CO₂ during a reaction? You can answer this question using a completed simulation. All you need for this example is Python and ZacrosTools.

## Install ZacrosTools

Open a terminal in a new working folder. We recommend Python 3.11 or 3.12. Run the following commands in the environment you use for Python.

```bash
python -m pip install zacrostools
python -c "from zacrostools.version import __version__; print(__version__)"
```

The second command prints the installed version. If you use an editor such as PyCharm, choose the same Python environment there.

## Download the example

{download}`Download the sample simulation (ZIP) <downloads/methane_reforming.zip>` and extract it into a folder called `methane_reforming`. Check that `methane_reforming/specnum_output.txt` exists. Keep the input and output files together.

The example comes from the [dry reforming of methane on Pt/HfC](https://github.com/hprats/ZacrosTools/tree/main/examples/DRM_on_PtHfC) at 1100 K. Methane and carbon dioxide react to produce carbon monoxide and hydrogen. We will follow one adsorbed species, `CO2*`.

## Read the results

Save this code as `analyse.py` next to the `methane_reforming` folder. Run `python analyse.py` from your working folder.

```python
from zacrostools.kmc_output import KMCOutput

result = KMCOutput(path="methane_reforming", weights="time")
print(f"Temperature = {result.temperature:.0f} K")
print(f"Mean CO2* coverage = {result.av_coverage['CO2*']:.2f}%")
```

You should see

```text
Temperature = 1100 K
Mean CO2* coverage = 15.61%
```

On average, the species labelled `CO2*` occupies about 16 out of every 100 sites. The model also distinguishes `CO2_Pt*`, which we have left out of this calculation. The asterisk matters. `CO2` refers to molecules in the gas phase.

Why use `weights="time"`? Zacros can record the surface after a fixed number of events. Those events may take very different amounts of simulated time. Time weighting gives more weight to states that persist longer.

## See how the coverage changes

Add these lines to the same script and run it again.

```python
import matplotlib.pyplot as plt

fig, ax = plt.subplots(figsize=(7, 3.5))
ax.plot(result.time, result.coverage["CO2*"], color="#007574", linewidth=1)
ax.set(xlabel="Simulated time (s)", ylabel="CO₂* coverage (%)")
fig.tight_layout()
fig.savefig("coverage.png", dpi=150)
```

Open `coverage.png` in your working folder. Each point gives the coverage at one recorded time.

![CO₂ coverage on the catalyst over the course of the example simulation](coverage.png)

The average above includes the start of the simulation. To see how much the starting surface affects it, add `analysis_range=[50, 100]` to the `KMCOutput` call and compare the two values. This selects the second half of the simulated time. A stable average alone does not establish that the system has reached a steady state.

Next, [prepare your own input files](first_model.md) or [explore other quantities in the output](reading_output_files.md).
