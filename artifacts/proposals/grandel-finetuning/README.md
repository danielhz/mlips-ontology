# Grandel fine-tuning contribution: discussion draft

This directory prepares a focused upstream modelling discussion, following
[CONTRIBUTING.md](../../../CONTRIBUTING.md) and
[GOVERNANCE.md](../../../GOVERNANCE.md). Nothing here is an accepted MLIPs term or
a new ontology release. The authoritative XHTML, generated ontology, existing
paper encoding and shared vocabulary are unchanged.

The first proposal covers model initialization, training continuation, independent
regularization references and contextual dataset roles. All fitting activities
can use the existing `mlips:MLIPRun`; a fine-tuning subclass is optional.
Evaluation protocols, benchmark-only
DFT, richer physical observations and adaptation specifications need separate
discussions; this prototype does not implement that entire roadmap.

## Contents

| File | Purpose |
| --- | --- |
| [issue-fine-tuning.md](issue-fine-tuning.md) | Ready-to-edit issue body for the first schema discussion |
| [draft.ttl](draft.ttl) | Four provenance relations, an optional subclass and four PROV role individuals |
| [grandel-example.ttl](grandel-example.ttl) | Two source-backed, per-material historical reconstructions |
| [continuation-example.ttl](continuation-example.ttl) | Separate synthetic continuation case; not Grandel execution history |
| [evidence.json](evidence.json) | SHA-256 of four primary archive members and two nested checkpoint paths |
| [shapes.ttl](shapes.ttl) | Proposed structural validation, with explicit scope |
| [queries/lineage.rq](queries/lineage.rq) | Initialization, regularization and continuation per model, preserving unknowns |
| [queries/dataset-roles.rq](queries/dataset-roles.rq) | Dataset roles, including an unresolved replay selection |
| [queries/extract-extension.rq](queries/extract-extension.rq) | Candidate additions to Q9 coverage |
| [check.py](check.py) | Offline positive/negative, inference and round-trip checks |
| [issue-grandel-encoding.md](issue-grandel-encoding.md) | Separate proposal to update the existing preprint-based study entry |
| [issue-datatype-metadata.md](issue-datatype-metadata.md) | Independent property-kind bug report |

## Proposed design

All draft terms use `urn:mlips-proposal:finetuning:`. If accepted, the maintainers
can choose MLIPs names and modules and implement them in
`artifacts/ontology/mlips.source.xhtml`, regenerate the outputs, and move role
individuals into `artifacts/kg/mlips-vocab.ttl`.

- `mlips:MLIPRun` is the common class for fitting from scratch, adaptation and
  continuation. The provenance relations and competency queries work without
  an additional run classification.
- `initializedFrom` links any `MLIPRun` to the `mlips:TrainedModel` supplying
  its starting learned weights, and specializes `prov:used`. It does not infer
  fine-tuning. This is weight lineage, independent of method-family derivation
  through `mlips:derivedFromMethod`.
- `resumesRun` records the earlier fitting activity whose interrupted work is
  continued, as a subproperty of `prov:wasInformedBy`. `resumedFromCheckpoint`
  records the checkpoint used for continuation, as a subproperty of `prov:used`.
  A checkpoint can include optimizer, scheduler or RNG state and is therefore
  a `prov:Entity`, not necessarily a `TrainedModel`. These references can be
  recorded independently when only part of the provenance is known.
  The prototype uses distinct `MLIPRun` activities; whether execution-level
  continuation belongs on the linked `mls:Run` instead is a maintainer decision
  recorded in the issue draft.
- `FineTuningRun` remains an optional specialization for evidence-backed
  adaptation to a target task, dataset or fitting conditions. A checkpoint
  input alone is insufficient to classify a run this way. A resumed fine-tuning
  activity can also carry this type: these are not disjoint alternatives.
  The OWL existence restriction allows an unidentified source; the structural
  profile does not invent or require a named source model for every record.
- `regularizationReferenceModel` also specializes `prov:used`, but has the
  broader domain `mlips:MLIPRun`. It must not infer initialization or fine-tuning
  merely because a model supplies a regularization target. The two references
  may be equal or different.
- Training, validation, test and replay are `prov:Role` individuals used through
  `prov:qualifiedUsage`, `prov:entity` and `prov:hadRole`. They are not disjoint
  dataset classes. Other PROV roles remain possible.
- A multihead run keeps the existing single `mlips:runsOn` dataset by using a
  logical collection of dataset components. No new dataset-count properties or
  relaxation of the current run cardinality is proposed here.

An absent initialization link means unknown provenance. Training from scratch
needs affirmative evidence of its initialization procedure and, where known, seed
(using application configuration/plan and hyperparameter patterns); it is never
inferred from a missing link. This proposal does not add a scratch-run taxonomy
or a complete vocabulary of initialization algorithms.

SHACL validates the provenance references that are present and checks complete
qualified-usage records on fitting activities. Source completeness is not required:
even a known fine-tuning activity may have an unidentified initialization model.
Its conformance is a structural
check, not proof of correct weights, split independence, complete membership,
full OWL DL consistency or numerical reproduction.

## Evidence and unknowns

Primary sources are the [published study](https://doi.org/10.1038/s41524-026-02338-w)
and [its archive](https://doi.org/10.5281/zenodo.22180297). The example follows the
archive as the primary source for reconstruction, preserving the distinction
between source-code configuration and an observed invocation.

The two cases are `mp-1000`, nominal ten large-supercell configurations, with
checkpoint paths explicitly present for L2-TSP and multihead. They are partial
historical reconstructions, not new executions or a claim that execution logs
were archived. The selected XYZ contains ten material configurations and two
isolated-atom references. L2-TSP's template expects HDF5 preprocessing: the XYZ
identifies an available source representation of the logical dataset, not
verified bytes of the historical HDF5 input.

The foundation node identifies the medium checkpoint referenced by the archived
templates. No historical foundation checksum or equality to a file downloaded
today is asserted. L2-TSP's regularization reference is an explicit source-level
interpretation of its fixed-base/trainable-delta wrapper, not a logged value.

The replay node describes an unresolved logical selection, not an available
replay file. Its members and effective count are unknown. It is not a
`prov:EmptyCollection`; neither its count nor the combined input's count is
invented. The configured replay sample count of 100 is stored on the source
plan, just as the code's epoch limit of 400 is a plan value, not completed epochs
or a fully resolved historical `HyperparameterSetting`.

The continuation example is a synthetic software-test fixture, with learned
weights and an optimizer-state component. It demonstrates that initialization
and resumption do not imply fine-tuning, and that resuming fine-tuning remains
allowed. Neither archive-backed Grandel case gains a continuation assertion:
restart options in source templates are not evidence that an invocation resumed.

## Run the checks

From the repository root:

```sh
make venv
.venv/bin/python artifacts/proposals/grandel-finetuning/check.py
```

If the study archives are already downloaded, also verify the selected primary
members against the recorded hashes and inspect the nested archive headers:

```sh
.venv/bin/python artifacts/proposals/grandel-finetuning/check.py \
    --archive-root /path/to/the/downloaded/study/archives
```

No download, code execution, checkpoint deserialization, archive extraction or
server operation occurs. The optional source check reads only the needed archive
members/headers; it does not rehash the complete 21 GB archive collection. The
checks use local vendored PROV/ML-Schema, and do not resolve remote imports.

The existing Grandel canonical still round-trips through Q1-Q11. The draft's
additional facts deliberately demonstrate a coverage gap in that protocol; the
candidate extraction clauses restore exact RDF round-trip for the partial
examples, including the synthetic continuation. After design agreement, the
clauses should be integrated into the appropriate protocol query, not silently
published as an unreviewed new protocol.

## Local validation record

Checked on 2026-12-13 against fork base commit
`b3e6e49facb3d6ff7e6bf57676ac5b79b9a2b120`, using its pinned build environment:

- 27 proposal checks pass, covering the two CQs, SHACL rejection cases, initialization and
  resumption without automatic fine-tuning classification under RDFS/OWL RL,
  unidentified sources, contextual dataset roles, template/execution separation
  and RDF round-trip.
- Four primary archive-member hashes, template values, two nested checkpoint
  headers and 12 distinct ordered source geometries (including two isolated atoms)
  have been checked directly against the local archive copies.
- The unchanged corpus's existing RDFS-level consistency gate passes over
  175,590 data triples. This does not validate the proposed terms or provide a
  complete OWL 2 DL consistency proof.
- The independent datatype-property reproducer identifies 13 resource-valued
  `hyperparameterDatatype` assertions in the existing schema/vocabulary.

RDFS and OWL RL closure checks are scoped entailment tests, not full OWL 2 DL
profile or consistency checks. ROBOT is unavailable here; a full OWL 2 DL
profile/reasoner check has not been run.
The structural proposal checks do not resolve that upstream datatype issue or
establish numerical reproducibility. No phase/phonon scores are asserted.

## Submission sequence

1. Review and file the focused schema issue using `issue-fine-tuning.md` on
   [the upstream tracker](https://github.com/danielhz/mlips-ontology/issues).
2. Discuss the existing Grandel entry/version update and the independent datatype
   problem separately; do not combine them with a large schema rewrite.
3. After modelling agreement, prepare a source-XHTML PR with regenerated artifacts,
   vocabulary, agreed shapes, extraction coverage, and a reviewed study encoding.
   Check corpus CQs, round-trips, schema and instance validation, and an actual
   OWL 2 DL reasoner before making a release-consistency claim.

No issue, pull request or external message has been submitted by these local
changes. No uploaded study, openBIS record, or application ontology is migrated.
