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
q_{\rm vib}=\prod_i
\frac{\exp[-h\nu_i/(2k_{\rm B}T)]}{1-\exp[-h\nu_i/(k_{\rm B}T)]}.
```

For a surface reaction, the forward prefactor is {math}`(k_{\rm B}T/h)q_{\rm vib}^{\ddagger}/q_{\rm IS,vib}`. For the reverse direction, replace {math}`q_{\rm IS,vib}` with {math}`q_{\rm FS,vib}`. The superscript {math}`\ddagger` denotes the transition state.

### Adsorption and desorption

For {math}`X_{\rm (gas)} + * \rightleftharpoons X^*`, the number of collisions per second with a vacant site is given by the collision term in Eqs. (12) and (14) of the Supplementary Material cited below,

```{math}
\frac{p_X A_{\rm st}}{\sqrt{2\pi m_X k_{\rm B}T}}.
```

Here {math}`p_X` is the partial pressure in Pa, {math}`m_X` is the mass of one molecule in kg and {math}`A_{\rm st}` is the effective site area in m² (enter `area_site` in Å²). Translation parallel to the surface contributes the two-dimensional partition function (Eq. 6),

```{math}
q_{X,\rm trans2D}=A_{\rm st}\frac{2\pi m_X k_{\rm B}T}{h^2}.
```

Zacros applies the partial pressure separately in bar. The adsorption prefactors below therefore omit {math}`p_X` and include a factor of {math}`10^5` to convert Pa⁻¹ to bar⁻¹. ZacrosTools also includes the gas molecule's electronic degeneracy {math}`g_X` (`degeneracy`, default 1) alongside its vibrational and rotational partition functions. With {math}`g_X=s_0=1`, the expressions correspond to Eqs. (12)–(15) with the pressure and activation factors separated out.

**Optional sticking coefficient**

Omit `sticking_coefficient` or leave the CSV cell blank to use {math}`s_0=1`. For non-activated adsorption, {math}`s_0` is the probability that a molecule sticks when it strikes an available site. Zacros already accounts for site availability. For example, enter `0.2` if one in five collisions with an available site leads to adsorption.

For activated adsorption, {math}`s_0` is an additional transmission factor. Using a measured sticking probability that already includes the barrier can count the activation penalty twice.

ZacrosTools multiplies both prefactors by {math}`s_0` to preserve detailed balance. This changes the timescale of the reversible step while leaving `pe_ratio` and the equilibrium constant unchanged. The factor is an extension to the cited equations.

**Activated adsorption** (TS modes supplied)

```{math}
\begin{aligned}
A_{\rm ads} &= 10^5 s_0\,
\frac{q_{\rm vib}^{\ddagger}}{q_{X,\rm vib}\,q_{X,\rm rot}\,q_{X,\rm trans2D}\,g_X}
\frac{A_{\rm st}}{\sqrt{2\pi m_X k_{\rm B}T}},\\
A_{\rm des} &= s_0\,\frac{q_{\rm vib}^{\ddagger}}{q_{X^*,\rm vib}}\frac{k_{\rm B}T}{h}.
\end{aligned}
```

**Non-activated adsorption** (`vib_energies_ts=[]`)

```{math}
\begin{aligned}
A_{\rm ads} &= 10^5 s_0\,\frac{A_{\rm st}}{\sqrt{2\pi m_X k_{\rm B}T}},\\
A_{\rm des} &= s_0\,\frac{q_{X,\rm vib}\,q_{X,\rm rot}\,q_{X,\rm trans2D}\,g_X}{q_{X^*,\rm vib}}\frac{k_{\rm B}T}{h}.
\end{aligned}
```

In both cases, {math}`A_{\rm ads}` is in bar⁻¹ s⁻¹ and {math}`A_{\rm des}` is in s⁻¹. Include the gas molecule's vibrational modes in `vib_energies_is`. The TS list selects the prefactor model independently of `activ_eng`.

ZacrosTools writes the forward prefactor as `pre_expon` and the forward-to-reverse ratio as `pe_ratio`. Manual scaling and division by `graph_multiplicity` leave the ratio unchanged. Supplying `fixed_pre_expon` and `fixed_pe_ratio` bypasses this calculation.

**Further reading.** [Stamatakis and Vlachos (2011)](https://doi.org/10.1063/1.3596751), Supplementary Material, Section 1, Eqs. (1)–(15). For the barrier convention and cluster fitting, see the Zacros 5.0 User Guide, Eqs. (10)–(13) and (17)–(20).
