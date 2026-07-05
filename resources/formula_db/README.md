# formula_db/

`formula_composition.json` — a correct 28-formula seed DB (君臣佐使/剂量/炮制), including the safety-correct
龙胆泻肝汤 (川木通, not the nephrotoxic 关木通). Drives 方证对应, formula similarity, and heuristic prescribing.

Extend with the institutional **8万方剂库** in the same schema
(`{formula: {source, herbs: [{name, role, dose_g, prep}]}}`); `clinicraft_tcm/assets.py` loads it and
`terminology/mappings.FORMULA_PATTERN_SEED` supplies the 证 signature for 方证对应.
