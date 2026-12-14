# Update Grandel encoding to the published study and source archive

The current `artifacts/kg/encoding/specs/grandel2026.yaml` explicitly records
that it was encoded from arXiv:2604.01017v2. Its generated Turtle preserves that
source/version qualification, which should not be lost during an update.

The final study is [10.1038/s41524-026-02338-w](https://doi.org/10.1038/s41524-026-02338-w)
and its primary code/data archive is [Zenodo 22180297](https://doi.org/10.5281/zenodo.22180297).
We have inspected that archive as authors/implementers of a separate detailed
metadata reconstruction. An update should use the final version and retain
source-specific discrepancies, rather than silently mixing versions.

## Items to review

| Current encoding | Evidence for the update |
| --- | --- |
| Equitrain is described as the full-rank LoRA case | The final archive README identifies the main L2-TSP implementation separately from supplementary LoRA/freezing analyses. The archived `l2_tsp_fine_tuning.py` uses fixed base parameters and trainable deltas; the separate LoRA script retains its own role. |
| One run and one concrete `TrainedModel` per strategy cover 53 materials | Archived checkpoint paths identify individual material-specific weights. A cohort/strategy summary should not substitute for each concrete artifact/activity. Two source-backed examples are supplied, not a fabricated full Cartesian product. |
| A single data description says 16 training and four validation configurations per material | Counts depend on material, cell regime and selected training size. The selected `large_supercells/mp-1000/10.xyz` has ten material configurations plus two isolated-atom references. Count source files individually and distinguish the nominal experiment label from total frames and distinct configurations. |
| Every strategy's template epoch limit is 200 | The archived primary L2-TSP script sets `epochs = 400`; the multihead script sets `max_num_epochs=200`. These are source-code limits, not verified completed epochs or effective settings for all historical invocations. |
| Model size is omitted because it was not given in the paper version read | Both selected archive templates reference `mace-mp-0b3-medium.model`. This supports a source-model identification discussion; it does not prove a historical SHA-256 or equality to newly downloaded weights. |
| One fine-tuning dataset is used for multihead | The archive provides the material-specific source data and a template configuring replay. Replay membership is unavailable. Represent the combined logical training input and its unresolved component without inventing a combined file or total unique count. |

The prototype records exact source members and their SHA-256 in `evidence.json`.
An optional verification command checks those bytes, two nested checkpoint paths
and the selected XYZ frame counts directly against local copies of the archives.
L2-TSP expects HDF5 preprocessing; the archived XYZ is an available representation
of the source dataset, not an assertion about exact historical invocation bytes.

## Proposed work

Review the version/evidence policy, then change the YAML input and regenerate its
paper Turtle through the encoder. Coordinate schema-dependent lineage and data
roles with the fine-tuning proposal. Do not copy the prototype into the canonical
paper directory before adapting its encoding and extraction coverage.

Phonon/phase evaluation results also need protocol-aware representation. The
importer's scalar differences are not substitutes for the paper's aggregated
phonon errors or phase-recovery statistics; those numerical results have not
been reproduced by this proposal.
