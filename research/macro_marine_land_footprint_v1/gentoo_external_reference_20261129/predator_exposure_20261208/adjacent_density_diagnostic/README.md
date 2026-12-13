# Adjacent hydrographic structure — v0.16 supplement

Read `RESULT.md` for the numerical findings and `DESIGN.md` for the frozen post-result specification. The design was committed at `4c92ab1036c89f465c2d5666ef0544461222157b` before these outcomes; v0.15 matching outcomes were already known. This extends the same 13-model comparison, not independent validation.

## Contents and units

- `TableS10_primary.csv`: compact SSP585 readout, three domains.
- `background_*`: all-candidate profile summaries, with candidate-cell weights.
- `selected_*`: existing lower-only references, with historical-query weights. Columns ending `_mass` are numerators per all historical-reference mass; `_conditional` divides only after aggregation by `lower_mass`. A zero denominator produces NaN.
- `background_change_*`: paired differences on identical support. Support/depth metadata are retained, not differenced.
- `checkpoints/`: model-specific background, selected and support tables, per-input density/funnel QA, and receipts.
- `qa.json`, `SCORING_QA.json`, `figure_qa.json`: numeric and rendering receipts.
- `FigureS4_adjacent_structure.*`: the new four-panel supplementary figure.

Fractions have not been multiplied by 100 unless the column name explicitly ends in `_pct`. T/S offsets are lower-minus-reference within the same period; temperature is degrees C and salinity uses archived `so` units (0.001). Density differences use a common standard-composition EOS, not native-model density. `_delta` is kg m^-3, `_per_m` divides by actual level spacing, and `_per10m` multiplies that gradient by 10. The decomposition terms add exactly to the density contrast. The strict haline-dominance rank is a separate quantity and is not universal or a causal fraction.

## Reproduction

The original climate archive bundle is `mina_v011_climate_replay_inputs.zip` (SHA256 b3ad34be87450cafa8d925af7d8833441c9f7ca06748992cfcec5c54200f2876). Exact individual input pins are recorded in the scoring QA. The original `mina_v015_vertical_structure.zip` (SHA256 e7c13a7eac64011976393458d2fd8824cb348f8db1fa16700ba99501b889aa19) supplies `vertical_structure/` with its prior scorer, manifest and checkpoints. In the unified v0.16 package this exact directory is retained under `replay/vertical_structure/` with frozen design and result receipts added; its original manifest still applies to the original 34 files only.

Install the versions in `requirements-density.txt` in an isolated environment. From this directory:

```bash
python score_adjacent_density.py --inputs /path/to/extracted/climate_archives --prior /path/to/vertical_structure
python aggregate_adjacent_density.py
python render_adjacent_density.py
```

The scorer supports `--models MODEL [MODEL ...]` for checkpointed execution. It verifies the design and prior scorer, all archived inputs, original endpoint agreement, density accounting, GSW examples and exact-Gibbs comparisons. To reproduce aggregates and the new figure without raw climate extraction, use the supplied checkpoints with the final two commands. No raw individual animal locations are needed or supplied.

The unified package retains the original eight figures and their historical rendering QA. This supplement does not claim a new replay of those unchanged figures. The new figure was generated from the current derived tables and visually checked. A common EOS on monthly climatological T/S is a diagnostic description, not model mixed-layer depth, turbulence, circulation attribution, biological accessibility or population response.
