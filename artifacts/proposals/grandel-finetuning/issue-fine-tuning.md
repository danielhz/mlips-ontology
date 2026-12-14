# Proposal: fitting initialization, continuation and contextual dataset roles

## Use case

Grandel, Benner and George, *Targeted fine-tuning of machine-learning interatomic
potentials for phonons and phase transitions*,
DOI [10.1038/s41524-026-02338-w](https://doi.org/10.1038/s41524-026-02338-w),
with primary artifacts at [Zenodo 22180297](https://doi.org/10.5281/zenodo.22180297).

The existing method/run/model distinction is useful, but weight initialization
and replay/validation roles cannot currently be queried through dedicated links.
The existing `derivedFromMethod` concerns method families; MACE's relationship
to ACE is different from a material-specific checkpoint being initialized from
MACE-MP-0b3 weights. Fine-tuning is a form of training: the common `MLIPRun`
class is sufficient if provenance is recorded explicitly. Loading learned
weights does not establish fine-tuning; it can also mean resuming an interrupted
fit. Conversely, an interrupted fine-tuning activity can itself be resumed.

## Minimal proposal

Names are provisional; the runnable prototype uses a separate draft namespace.

| Candidate term/pattern | Proposed meaning and placement |
| --- | --- |
| `initializedFrom` | `MLIPRun` to `TrainedModel`, subproperty of `prov:used`; weight initialization alone must not infer adaptation |
| `resumesRun` | `MLIPRun` to the earlier `MLIPRun` whose interrupted fitting work is continued, subproperty of `prov:wasInformedBy` |
| `resumedFromCheckpoint` | `MLIPRun` to a continuation checkpoint (`prov:Entity`), subproperty of `prov:used`; may include optimizer/scheduler/RNG state |
| `regularizationReferenceModel` | `MLIPRun` to `TrainedModel`, subproperty of `prov:used`; separate from initialization and not sufficient to infer fine-tuning |
| Optional `FineTuningRun` | Specialization for evidence-backed adaptation to target data/task/conditions; not required for the relations or queries and not inferred from them |
| Training/validation/test/replay roles | Controlled `prov:Role` individuals in the vocabulary, used via standard PROV qualified usage |

No functional initialization property, new disjoint kind, global complete-split
requirement, or change to the single `runsOn` dataset restriction is proposed.
Composite data can remain one logical training dataset with identified component
datasets. Roles belong to an activity's usage, not permanently/disjointly to a file.
Missing initialization metadata means unknown, not training from scratch. Random
initialization/procedure and seed require affirmative evidence using existing
configuration/plan or hyperparameter patterns. A missing earlier-run identifier
also does not prohibit recording a known continuation checkpoint.

A schematic example of the proposed links (not an additional study execution):

```turtle
@prefix draft: <urn:mlips-proposal:finetuning:> .
@prefix mlips: <https://w3id.org/mlips#> .
@prefix prov: <http://www.w3.org/ns/prov#> .
@prefix ex: <urn:example:> .

ex:run a mlips:MLIPRun ;
    draft:initializedFrom ex:initial-model ;
    draft:regularizationReferenceModel ex:reference-model ;
    prov:qualifiedUsage [ a prov:Usage ; prov:entity ex:validation-data ;
                         prov:hadRole draft:ValidationDataRole ] .
ex:initial-model a mlips:TrainedModel .
ex:reference-model a mlips:TrainedModel .
ex:continuation a mlips:MLIPRun ;
    draft:resumesRun ex:run ;
    draft:resumedFromCheckpoint ex:state-checkpoint .
ex:state-checkpoint a prov:Entity .
```

## Questions enabled

1. Which trained models were initialized from a given source checkpoint?
2. Which model supplies the regularization reference, and is it the same as the
   initialization model?
3. Which earlier fitting activity and checkpoint were continued, where known?
4. Which known datasets have training, validation or replay roles for a model's
   fitting activity? What membership remains unresolved?

## Concrete prototype and counterexamples

`artifacts/proposals/grandel-finetuning/` contains the draft vocabulary, two
per-material Grandel examples, a separate synthetic continuation fixture, two
SELECT queries, proposed extraction coverage,
SHACL and an offline check script. Source-member hashes and nested checkpoint
paths are recorded in `evidence.json` and can be verified against downloaded
archives without executing the study code or deserializing weights.

The tests distinguish a validation dataset from a training dataset under RDFS
closure; allow a dataset to have different roles in different usages; allow
different initialization and regularization references; and reject malformed
references or qualified usages. Unknown source identities remain valid partial
provenance. Initialization, a regularization reference or a resume checkpoint
alone must not infer fine-tuning; resuming fine-tuning is also allowed. The
archival examples do not assert historical resume events from restart flags.
Replay membership is explicitly unresolved, not
an empty set, and source-template values are not executed-run settings.

## Decisions requested

- Are these the right minimal terms and module placements?
- Can the four provenance relations be the core contribution, with no new
  activity subclass required? Is an optional, explicitly classified
  `FineTuningRun` specialization useful in addition?
- Which initialization/continuation provenance should an optional completeness
  profile require, while preserving unidentified sources in the base model?
- Should continuation relate distinct `MLIPRun` activities, as in this prototype,
  or execution-level `mls:Run` instances reached through the existing
  `hasTrainingRun` link? Agree on activity granularity before adopting the terms.
- Is PROV qualified usage preferred for dataset roles, or is a narrower MLIPs
  usage class needed for later selection/weighting metadata?
- Which provenance pattern should record historical reconstruction versus
  directly observed execution facts? The draft keeps this distinction explicit
  in source links, plan typing and comments but does not standardize evidence levels.
- How should the new patterns be incorporated into the existing extraction
  protocol and SHACL without narrowing generic PROV usages?

After agreement, the proposed names can be implemented in the authoritative
XHTML, regenerated, and checked with corpus round-trips, CQs, SHACL and OWL
reasoning. The benchmark-reference/protocol extensions and the existing Grandel
preprint-to-final encoding update should be reviewed separately.
