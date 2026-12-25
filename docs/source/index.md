```{image} ../images/logo_without_background.png
:alt: ZacrosTools
:width: 200px
:align: center
```

# Welcome to the ZacrosTools documentation

[![PyPI version](https://img.shields.io/pypi/v/zacrostools)](https://pypi.org/project/zacrostools/)
[![Licence](https://img.shields.io/github/license/hprats/ZacrosTools)](https://github.com/hprats/ZacrosTools/blob/main/LICENSE)
[![DOI](https://img.shields.io/badge/DOI-10.1021%2Facs.jpca.5c02802-blue)](https://doi.org/10.1021/acs.jpca.5c02802)
[![CI](https://github.com/hprats/ZacrosTools/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/hprats/ZacrosTools/actions/workflows/ci.yml)

ZacrosTools is a Python library for preparing [Zacros](https://zacros.org/) simulations, analysing the results and plotting how a catalyst behaves under different conditions.

[Get started](getting_started.md) · [View the project on GitHub](https://github.com/hprats/ZacrosTools) · [Recent changes](#recent-changes)

## What is kinetic Monte Carlo?

Why does a catalyst sometimes become less active when you increase the pressure of a reactant? One possibility is that the reactant covers so much of the surface that there is little room left for anything else. A kinetic Monte Carlo simulation lets you follow how this happens, one event at a time.

Imagine carbon monoxide (CO) and oxygen reacting on a metal surface. We can describe the surface as a set of places called **sites**. A molecule that binds to the surface is called an **adsorbate**. We write `*` for an empty site and `CO*` for an adsorbed CO molecule.

In a simple model, CO can land on one empty site. An oxygen molecule needs two neighbouring empty sites to split into two oxygen atoms. When an adsorbed CO molecule and an oxygen atom are neighbours, they can react to form CO₂ and leave two sites free.

**Kinetic Monte Carlo (KMC)** tracks which events are possible in the current arrangement. Each possible event has a rate. The simulation uses these rates to choose the next event at random and determine how much simulated time passes. It then updates the surface and repeats the process.

This is why the arrangement matters. Two surfaces can have the same number of empty sites, yet only one may have an adjacent pair where oxygen can adsorb. By following many events, you can measure how much of the surface is occupied (**coverage**) and how quickly products form.

## Learn more about KMC

- **Watch a lecture.** Michail Stamatakis explains the physical ideas behind KMC and how the algorithm works in [Fundamentals of Statistical Mechanics and KMC](https://zacros.org/resources/tutorials/18-stat-mech-kmc-fundamentals).
- **Explore the field.** [Pineda and Stamatakis](https://pubs.aip.org/aip/jcp/article/156/12/120902/2840948/Kinetic-Monte-Carlo-simulations-for-heterogeneous) review applications of KMC to heterogeneous catalysis and the challenges that remain.
- **Build a model.** [A practical guide by Andersen, Panosetti and Reuter](https://www.frontiersin.org/journals/chemistry/articles/10.3389/fchem.2019.00202/full) walks through the choices involved in a surface KMC simulation.
- **Compare methods.** [Prats and co-workers](https://onlinelibrary.wiley.com/doi/full/10.1002/qua.25518) discuss the assumptions behind mean-field microkinetic modelling and KMC, and where each can lead you astray.

## What does Zacros do?

[Zacros](https://zacros.org/) runs the simulation. It uses the [graph-theoretical KMC framework developed by Stamatakis and Vlachos](https://pubs.aip.org/aip/jcp/article-abstract/134/21/214115/189436/A-graph-theoretical-kinetic-Monte-Carlo-framework?redirectedFrom=fulltext).

Think of the surface as a drawing made of dots and lines. Each dot represents a site and each line connects two neighbours. This graph is the **lattice**. Zacros also uses graphs to describe how adsorbates occupy sites and the local patterns required for reactions. For example, it can find every pair of connected sites occupied by CO and O where CO₂ could form.

To run your own simulations, [obtain Zacros from Oxford University Innovation](https://process.innovation.ox.ac.uk/software/p/24166/zacros---commercial-use/1).

## What can I do with ZacrosTools?

You can use ZacrosTools to explore existing simulation results even if you do not have Zacros installed.

| I want to… | Start here |
|---|---|
| Try ZacrosTools for the first time | [Install it and plot a sample result](getting_started.md) |
| Prepare a simulation | [Create four input files for CO adsorption](first_model.md) |
| Use energies from electronic structure calculations | [Choose energies and calculate rates](energies_and_rates.md) |
| Run a series of calculations at different pressures or temperatures | [Write input files](writing_input_files.md) |
| Find out what formed and how fast | [Read the output](reading_output_files.md) and [plot one simulation](plotting_single_simulation.md) |
| Compare many simulations | [Plot heatmaps](plotting_heatmaps.md) |

The sidebar groups the detailed guides by task. If you are new to KMC, start with the first two examples and use the model pages as a reference.

(recent-changes)=
## Recent changes

### In development

- Set an optional `sticking_coefficient` for individual gas-phase steps. Leave it blank to keep the default value of 1.
- Use `add_gas_species()` and `remove_gas_species()` to update the gas model. ZacrosTools now checks new species, clusters and steps before changing the model.

### Version 2.13 · 24 December 2026

- Prepare simulations for Zacros 2.0 through 5.0, including systems without gas species and runs at zero pressure.
- Compare species counts and event statistics over the same part of a simulation.
- Time-weighted averages now use the state at the start of each recorded interval. This can change the average coverage or energy when records are unevenly spaced.

[Read the full changelog on GitHub](https://github.com/hprats/ZacrosTools/blob/main/CHANGELOG.md)

```{eval-rst}
.. toctree::
   :caption: Getting started
   :maxdepth: 1
   :hidden:

   getting_started
   first_model

.. toctree::
   :caption: Prepare a simulation
   :maxdepth: 1
   :hidden:

   lattice_model
   gas_model
   energetics_model
   reaction_model
   energies_and_rates
   writing_input_files

.. toctree::
   :caption: Analyse results
   :maxdepth: 1
   :hidden:

   reading_output_files
   plotting_single_simulation
   plotting_heatmaps

.. toctree::
   :caption: About
   :maxdepth: 1
   :hidden:

   citation
```
