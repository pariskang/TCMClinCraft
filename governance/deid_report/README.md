# De-identification Report (GB/T 42460-2023) — template

For each ingested cohort, record and retain:

1. **Direct identifiers removed**: name, ID number, phone, address, MRN, dates→ shifted, faces→ masked.
2. **Quasi-identifiers generalized**: exact age→ age band; rare disease + locale combos→ generalized.
3. **Re-identification risk assessment**: k-anonymity / l-diversity on quasi-identifier set; residual-risk
   score and acceptance threshold.
4. **Method & tooling**: NLP de-id pipeline version, manual audit sample (κ), sign-off.
5. **Effect evaluation** per GB/T 42460-2023: utility retained vs risk reduced.

> The harness enforces `source.deid = "GB/T42460"` on every packaged case; this report is the evidence.
