# Plot one simulation

Start with coverage over time. If the surface is still filling up, averaging over the whole run can give a misleading picture. Then check which products form and which events occur most often. The examples below use folders from the [methane reforming example](https://github.com/hprats/ZacrosTools/tree/main/examples/DRM_on_PtHfC).

## Surface coverage vs simulated time

```python
import matplotlib.pyplot as plt
from zacrostools.kmc_output import KMCOutput

kmc_output = KMCOutput(
    path='simulation_results/CH4_3.728e-01#CO2_4.394e-01',
    analysis_range=[0, 100],
    range_type='time',
    weights='time')

plt.figure(figsize=(5, 4))
for surf_spec_name in kmc_output.surf_specs_names:
    av_coverage = kmc_output.av_coverage[surf_spec_name]
    if av_coverage >= 1.0:
        plt.plot(kmc_output.time, kmc_output.coverage[surf_spec_name],
                 label=surf_spec_name)

plt.xlabel('Simulated time (s)')
plt.ylabel('Surface coverage (%)')
plt.legend()

plt.tight_layout()
plt.savefig('coverage_per_totalsites.png', dpi=300, bbox_inches='tight', transparent=False)
plt.show()
```

<div style="text-align: center;"> <img src="https://github.com/hprats/ZacrosTools/blob/main/examples/DRM_on_PtHfC/coverage_per_totalsites.png?raw=true" alt="Coverage per total sites" width="500"/> </div>

In the previous example, coverage is calculated by dividing the number of molecules of a given adsorbate by the total number of sites. However, it is often more meaningful to calculate coverage as the number of molecules of a specific adsorbate on a particular site type, divided by the total number of sites of that type. The following example demonstrates how to do this:

```python
import matplotlib.pyplot as plt
from zacrostools.kmc_output import KMCOutput

kmc_output = KMCOutput(
    path='simulation_results/CH4_3.728e-01#CO2_4.394e-01',
    analysis_range=[0, 100],
    range_type='time',
    weights='time')

fig, axs = plt.subplots(1, len(kmc_output.site_types),
                        figsize=(2.7 * len(kmc_output.site_types), 3), sharey='all')

for i, site_type in enumerate(kmc_output.site_types):
    for surf_spec_name in kmc_output.coverage_per_site_type[site_type]:
        av_coverage = kmc_output.av_coverage_per_site_type[site_type][surf_spec_name]
        if av_coverage >= 1.0:
            axs[i].plot(kmc_output.time, kmc_output.coverage_per_site_type[site_type][surf_spec_name],
                        label=surf_spec_name)
    axs[i].set_title(site_type)
    axs[i].legend()

axs[0].set_xlabel('Simulated time (s)')
axs[1].set_xlabel('Simulated time (s)')
axs[0].set_ylabel('Surface coverage (%)')

plt.tight_layout()
plt.savefig('coverage_per_sitetype.png', dpi=300, bbox_inches='tight', transparent=False)
plt.show()
```

<div style="text-align: center;"> <img src="https://github.com/hprats/ZacrosTools/blob/main/examples/DRM_on_PtHfC/coverage_per_sitetype.png?raw=true" alt="Coverage per site type" width="700"/> </div>

## Number of molecules produced

This example demonstrates how to plot the number of molecules produced over time for different gas-phase species in a single KMC simulation.

```python
import matplotlib.pyplot as plt
from zacrostools.kmc_output import KMCOutput

kmc_output = KMCOutput(
    path='simulation_results/CH4_3.728e-01#CO2_4.394e-01',
    analysis_range=[0, 100],
    range_type='time',
    weights='time')

plt.figure(figsize=(5, 4))
for gas_spec_name in kmc_output.gas_specs_names:
    if kmc_output.tof[gas_spec_name] > 0.0 and kmc_output.production[gas_spec_name][-1] > 0:
        plt.plot(kmc_output.time, kmc_output.production[gas_spec_name], linewidth=2, label=gas_spec_name + '$_{(g)}$')

plt.xlabel('Simulated time (s)')
plt.ylabel('Molecules produced')
plt.legend()

plt.tight_layout()
plt.savefig('molecules_produced.png', dpi=300, bbox_inches='tight', transparent=False)
plt.show()
```

<div style="text-align: center;"> <img src="https://github.com/hprats/ZacrosTools/blob/main/examples/DRM_on_PtHfC/molecules_produced.png?raw=true" alt="Molecules produced" width="500"/> </div>

## Event frequencies

The `procstat_output.txt` file records statistics on all elementary events during the simulation. Analyzing it reveals the frequency of each event type within a chosen time range. The example below shows how to plot these event frequencies:

```python
import matplotlib.pyplot as plt
from zacrostools.procstat_output import plot_event_frequency, parse_procstat_output_file

df_procstat, delta_time, delta_events, area = parse_procstat_output_file(
    procstat_output_path='simulation_results/CH4_5.179e-04#CO2_6.105e-04',
    analysis_range=[50, 100],
    range_type='time'
)

num_steps = len(df_procstat.index)
fig_height = max(4.0, num_steps * 0.18)

fig1, axs = plt.subplots(1, figsize=(9, fig_height))

plot_event_frequency(
    ax=axs,
    simulation_path='simulation_results/CH4_5.179e-04#CO2_6.105e-04',
    analysis_range=[50, 100],
    range_type='time')

plt.tight_layout(pad=3.0)  # Increased padding for better spacing
plt.savefig('event_frequencies.png', dpi=300, bbox_inches='tight', transparent=False)
plt.show()
```

<div style="text-align: center;"> <img src="https://github.com/hprats/ZacrosTools/blob/main/examples/DRM_on_PtHfC/event_frequencies.png?raw=true" alt="Stiffness coefficients" width="700"/> </div>

Sometimes, there may be too many elementary steps to analyze individually. Grouping related events together simplifies the visualization. Additionally, one may want to hide certain types of events, such as diffusion steps, to focus on reaction events only. The following example demonstrates how to group similar events and optionally hide diffusion steps:

```python
import matplotlib.pyplot as plt
from zacrostools.procstat_output import plot_event_frequency, parse_procstat_output_file

# Plot parameters
hide_diffusion_steps = False

df_procstat, delta_time, delta_events, area = parse_procstat_output_file(
    procstat_output_path='simulation_results/CH4_5.179e-04#CO2_6.105e-04',
    analysis_range=[50, 100],
    range_type='time'
)

if hide_diffusion_steps:
    elementary_steps = df_procstat[
        (df_procstat['noccur_net'] != 0) & (~df_procstat.index.str.startswith('d'))
        ].index.tolist()
else:
    elementary_steps = df_procstat[
        (df_procstat['noccur_net'] != 0)
    ].index.tolist()

grouping = {
    'aCH4_Pt': ['aCH4_Pt-1', 'aCH4_Pt-2'],
    'aCH4_in': ['aCH4_in-1', 'aCH4_in-2'],
    'aO2_Pt': ['aO2_Pt-1', 'aO2_Pt-2'],
    'aH2_in': ['aH2_in_CH-1', 'aH2_in_CH-2', 'aH2_in_CH-3', 'aH2_in_CH-4',
               'aH2_in_C-1', 'aH2_in_C-2', 'aH2_in_C-3', 'aH2_in_C-4'],
    'bCH3_Pt': ['bCH3_Pt-1', 'bCH3_Pt-2'],
    'bCH3_in': ['bCH3_in-1', 'bCH3_in-2'],
    'bCH2_in': ['bCH2_in-1', 'bCH2_in-2'],
    'bCH_in': ['bCH_in-1', 'bCH_in-2', 'bCH_in-3', 'bCH_in-4'],
    'fCO_in': ['fCO_in-1', 'fCO_in-2', 'fCO_in-3', 'fCO_in-4'],
    'CHtoCHO_in': ['CHtoCHO_in-1', 'CHtoCHO_in-2', 'CHtoCHO_in-3', 'CHtoCHO_in-4'],
    'CHOtoCO_Pt': ['CHOtoCO_Pt-1', 'CHOtoCO_Pt-2'],
    'CHOtoCO_in': ['CHOtoCO_in-1', 'CHOtoCO_in-2'],
    'CtoCOH_in': ['CtoCOH_in-1', 'CtoCOH_in-2'],
    'fOH_Pt': ['fOH_Pt-1', 'fOH_Pt-2'],
    'fOH_in': ['fOH_in_a-1', 'fOH_in_a-2', 'fOH_in_b-1'],
    'fH2O_Pt': ['fH2O_Pt-1', 'fH2O_Pt-2'],
    'fH2O_in': ['fH2O_in-1', 'fH2O_in-2'],
    'CO2toCOOH_in': ['CO2toCOOH_in-1', 'CO2toCOOH_in-2'],
    'COOHtoCO_Pt': ['COOHtoCO_Pt-1', 'COOHtoCO_Pt-2'],
    'COOHtoCO_in': ['COOHtoCO_in-1', 'COOHtoCO_in-2'],
    'dO_in': ['dO_in-1', 'dO_in-2'],
    'dCH3_in': ['dCH3_in-1', 'dCH3_in-2'],
    'dCH2_in': ['dCH2_in-1', 'dCH2_in-2'],
    'dCH_in': ['dCH_in-1', 'dCH_in-2', 'dCH_in-3', 'dCH_in-4'],
    'dCHO_in': ['dCHO_in-1', 'dCHO_in-2'],
    'dCOH_in': ['dCOH_in-1', 'dCOH_in-2'],
}

num_unique_groups = len(grouping)
grouped_steps = set()
for steps in grouping.values():
    grouped_steps.update(steps)
steps_not_grouped = set(elementary_steps) - grouped_steps
num_steps_not_grouped = len(steps_not_grouped)
total_steps = num_unique_groups + num_steps_not_grouped
fig_height = max(4.0, total_steps * 0.18)

fig1, axs = plt.subplots(
    1,
    figsize=(9, fig_height),
    sharey='row',
    sharex='col'
)

plot_event_frequency(
    ax=axs,
    simulation_path='simulation_results/CH4_5.179e-04#CO2_6.105e-04',
    analysis_range=[50, 100],
    range_type='time',
    elementary_steps=None,
    hide_zero_events=True,
    grouping=grouping
)

plt.tight_layout(pad=3.0)  # Increased padding for better spacing
plt.savefig('event_frequencies_grouping.png', dpi=300, bbox_inches='tight', transparent=False)
plt.show()
```

Group related events to compare reaction pathways. Set `hide_diffusion_steps=True` to leave diffusion out of the plot.

<div style="text-align: center;"> <img src="https://github.com/hprats/ZacrosTools/blob/main/examples/DRM_on_PtHfC/event_frequencies_grouping.png?raw=true" alt="Stiffness coefficients" width="700"/> </div>

## Stiffness scaling coefficients

Use this plot if you enabled stiffness scaling. A coefficient below one means that Zacros slowed down a fast step to help the simulation reach longer times. 

```python
import numpy as np
import matplotlib.pyplot as plt
from zacrostools.general_output import parse_general_output_file

data = parse_general_output_file(
    output_file="simulation_results/CH4_5.179e-04#CO2_6.105e-04/general_output.txt",
    parse_stiffness_coefficients=True)

stiffness_df = data['stiffness_scaling_coefficients']

# Exclude from the plot steps where all stiffness coefficients are 1.0
step_columns = [col for col in stiffness_df.columns if col not in ['time', 'nevents']]
filtered_steps = [col for col in step_columns if not np.all(np.isclose(stiffness_df[col], 1.0))]

plt.figure(figsize=(8, 6))
for step in filtered_steps:
    plt.step(
        stiffness_df['time'],
        stiffness_df[step],
        where='post',
        label=step,
        linewidth=1.5
    )

plt.yscale('log')
plt.xlabel('Simulated time (s)', fontsize=14)
plt.ylabel('Stiffness coefficient', fontsize=14)
plt.legend(fontsize=12, title_fontsize=12)
plt.grid(True, which="both", ls="--", linewidth=0.5)

plt.tight_layout()
plt.savefig('stiffness_coefficients.png', dpi=300, bbox_inches='tight', transparent=False)
plt.show()
```

Note: The `parse_general_output_file` function extracts stiffness scaling coefficients from the general output file of a simulation. After filtering out steps that do not change (remain at a factor of 1.0), the code creates a step plot showing how the coefficients evolve over time. 

<div style="text-align: center;"> <img src="https://github.com/hprats/ZacrosTools/blob/main/examples/DRM_on_PtHfC/stiffness_coefficients.png?raw=true" alt="Stiffness coefficients" width="600"/> </div>
