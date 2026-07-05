# tongue_lib/

`manifest.json` maps label-sets (CliniCraft 舌象 taxonomy) → image refs so the grounding engine can select
a pattern-consistent real tongue image for `inspect_tongue`.

**Recommended source — TCM-Tongue (CC0, shippable):**
- Paper: arXiv:2507.18288 · Data (Dryad): https://datadryad.org/dataset/doi:10.5061/dryad.1c59zw48r
- 6,719 images, 20 physician-verified pathology classes (COCO/YOLO/VOC).
- Steps: download → drop images under `tongue_lib/images/` → point each manifest record's `ref` at the
  matching image id (the `_meta.class_map_TCM_Tongue` documents the 20-class → label mapping).

**Alternative — TonguExpert (Phenomics 2025):** license UNKNOWN → reference the phenotype schema only,
do not redistribute images.

Absent images, `inspect_tongue` returns rule-generated labels (`source=rule_generated`) and the pipeline
still runs.
