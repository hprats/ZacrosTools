# From DFT energies to rate constants

- **Zero-point energy (ZPE)** — Leave it out of `gas_energy`, `cluster_eng` and `activ_eng` (all in **eV**). The calculated prefactors already include ZPE through the vibrational partition functions.
- **Lateral interactions** — Include interactions between the reacting adsorbates in `activ_eng`. Zacros accounts for additional interactions with spectators during the simulation.

## Obtaining cluster energies

We recommend the formation energy approach. Use the same reference molecules for gases and adsorbates. For example, set `gas_energy` to zero for CO(g) and O₂(g) and use the energy of CO₂(g) relative to CO(g) + ½O₂(g). For `CO*` and `O*` on the same slab, calculate

```{math}
F_{\rm CO,O}=E_{\rm slab+CO+O}-E_{\rm clean}
             -E_{\rm CO(g)}-\tfrac12 E_{\rm O_2(g)}.
```

Use isolated adsorbate formation energies for single-body terms. For a pair, subtract both single-body terms. The example assumes negligible interactions with periodic images.

| Configuration | Formation energy (eV) | `cluster_eng` (eV) |
|---|---:|---:|
| Isolated CO* | −1.00 | −1.00 |
| Isolated O* | −2.00 | −2.00 |
| Neighbouring CO* and O* | −2.80 | **+0.20** |

The pair adds −2.80 − (−1.00) − (−2.00) = **+0.20 eV** of repulsion. If several interactions occur per cell, fit the coefficients to the formation energies using each cluster’s occurrence count.

## Choosing the forward barrier

For `CO* + O* → CO₂(g) + 2*`, “zero coverage” means the neighbouring reactants occupy an otherwise empty surface. If the transition state (TS) lies at −2.10 eV on the same scale, the barrier from this initial state (IS) is

```{math}
E_{\rm f,0}^{\ddagger}=E_{\rm TS}-E_{\rm IS}
                     =-2.10-(-2.80)=0.70\ \mathrm{eV}.
```

Enter `activ_eng=0.70`. Using separated reactants would give 0.90 eV. If your DFT path starts from the pair, its barrier already includes the interaction.

ZacrosTools writes `activ_eng` to `mechanism_input.dat`. For each reversible event, **Zacros** calculates the local reaction energy {math}`\Delta E=E_{\rm FS}-E_{\rm IS}`, including gas species (FS denotes the final state). With the spectator-free value {math}`\Delta E_0`, the barriers are

```{math}
\begin{aligned}
E_{\rm f}^{\ddagger}
 &= \max\!\left[0,\ \Delta E,\ E_{\rm f,0}^{\ddagger}
                   +\omega(\Delta E-\Delta E_0)\right],\\
E_{\rm r}^{\ddagger} &= E_{\rm f}^{\ddagger}-\Delta E .
\end{aligned}
```

With the default `prox_factor` ({math}`\omega=0.5`), a spectator-induced increase of 0.10 eV in the reaction energy raises this barrier to 0.75 eV, provided the lower bounds are inactive.

## How ZacrosTools calculates prefactors

For each direction, {math}`k=A(T)\exp[-E^\ddagger/(k_{\rm B}T)]`. ZacrosTools evaluates {math}`A(T)` at the simulation temperature. Supply positive mode energies {math}`h\nu_i` in **meV** for all species in each state (`vib_energies_is`, `vib_energies_fs`, `vib_energies_ts`). Exclude the imaginary TS mode. For example, the IS list for CO oxidation includes modes of both adsorbed reactants. ZacrosTools treats adsorbates and bound TS modes as harmonic oscillators. The numerator below accounts for ZPE.

```{math}
Q_{\rm vib}=\prod_i
\frac{\exp[-h\nu_i/(2k_{\rm B}T)]}{1-\exp[-h\nu_i/(k_{\rm B}T)]}.
```

For a surface reaction, the forward prefactor is {math}`(k_{\rm B}T/h)Q_{\rm TS}/Q_{\rm IS}`. For the reverse direction, replace {math}`Q_{\rm IS}` with {math}`Q_{\rm FS}`. Here each {math}`Q` contains only vibrations.

For adsorption of an ideal-gas molecule of mass {math}`m` on a vacant site of area {math}`S` (`area_site` in Å²), ZacrosTools uses the following quantities in SI units.

```{math}
J=\frac{S}{\sqrt{2\pi m k_{\rm B}T}},\qquad
Q_g=\frac{2\pi m k_{\rm B}T S}{h^2}\,Q_{\rm rot} Q_{\rm vib,gas}\,g_{\rm elec}.
```

The collision flux accounts for motion normal to the surface. {math}`Q_g` includes parallel translation, rigid rotation, molecular vibrations and electronic degeneracy (`degeneracy`, default 1). Let {math}`Q_*` denote the adsorbed state's vibrational partition function.

| Model | Adsorption prefactor (bar⁻¹ s⁻¹) | Desorption prefactor (s⁻¹) |
|---|---|---|
| Activated, with TS modes | {math}`10^5 J Q_{\rm TS}/Q_g` | {math}`(k_{\rm B}T/h)Q_{\rm TS}/Q_*` |
| Non-activated, `vib_energies_ts=[]` | {math}`10^5 J` | {math}`(k_{\rm B}T/h)Q_g/Q_*` |

The factor {math}`10^5` converts from Pa⁻¹ to bar⁻¹. Zacros multiplies the adsorption rate coefficient by the partial pressure in bar. A gas reactant also contributes its vibrational modes to the IS list. The TS list selects the prefactor model independently of `activ_eng`.

ZacrosTools writes the forward prefactor as `pre_expon` and the forward-to-reverse ratio as `pe_ratio`. Manual scaling and division by `graph_multiplicity` leave the ratio unchanged. Supplying `fixed_pre_expon` and `fixed_pe_ratio` bypasses this calculation.

**Further reading.** [Stamatakis and Vlachos (2011)](https://doi.org/10.1063/1.3596751), Supplementary Material, Section 1, Eqs. (1)–(15). For the barrier convention and cluster fitting, see the Zacros 5.0 User Guide, Eqs. (10)–(13) and (17)–(20).
