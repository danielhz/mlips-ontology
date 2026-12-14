#!/usr/bin/env python3
"""Offline regression checks for the unapproved fine-tuning proposal.

Run with the repository's build environment. Optional --archive-root points to
the directory holding models.tar and training_data.tar; no files are extracted,
no archive code is executed, and no checkpoint is deserialized.
"""

import argparse
import hashlib
import json
import re
import tarfile
import unittest
from pathlib import Path

from owlrl import DeductiveClosure, OWLRL_Semantics, RDFS_Semantics
from pyshacl import validate
from rdflib import OWL, RDF, Graph, Literal, Namespace
from rdflib.compare import isomorphic

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DRAFT = Namespace("urn:mlips-proposal:finetuning:")
EX = Namespace("urn:mlips-proposal:grandel2026:")
CONT = Namespace("urn:mlips-proposal:synthetic-continuation:")
MLIPS = Namespace("https://w3id.org/mlips#")
PROV = Namespace("http://www.w3.org/ns/prov#")


def example():
    return Graph().parse(HERE / "grandel-example.ttl")


def continuation_example():
    return Graph().parse(HERE / "continuation-example.ttl")


def vocabulary():
    graph = Graph().parse(ROOT / "artifacts/ontology/mlips.ttl")
    graph.parse(ROOT / "artifacts/ontology/imports/prov-o.ttl")
    graph.parse(ROOT / "artifacts/ontology/imports/mls.ttl")
    graph.parse(HERE / "draft.ttl")
    return graph


def conforms(graph):
    result, report, _ = validate(
        graph, shacl_graph=Graph().parse(HERE / "shapes.ttl"),
        ont_graph=vocabulary(), inference="rdfs", do_owl_imports=False,
        advanced=False, js=False, allow_warnings=False, allow_infos=False,
    )
    return result, report


def closure(graph, semantics=RDFS_Semantics):
    merged = vocabulary() + graph
    DeductiveClosure(semantics).expand(merged)
    return merged


def extraction(graph):
    result = Graph()
    for path in sorted((ROOT / "artifacts/kg/queries").glob("q*.rq")):
        if int(path.name[1:3]) <= 11:
            result += graph.query(path.read_text()).graph
    return result


class ProposalChecks(unittest.TestCase):
    def test_example_conforms_to_proposed_structural_profile(self):
        result, report = conforms(example())
        self.assertTrue(result, report.serialize(format="turtle"))

    def test_lineage_query_returns_distinct_per_material_checkpoints(self):
        rows = list(example().query((HERE / "queries/lineage.rq").read_text()))
        self.assertEqual(len(rows), 2)
        self.assertEqual({row.model for row in rows}, {EX["l2-model"], EX["multihead-model"]})
        self.assertEqual({row.initial for row in rows}, {EX.foundation})
        self.assertEqual([row.regularizationReference for row in rows if row.regularizationReference],
                         [EX.foundation])

    def test_data_role_query_reports_five_qualified_usages(self):
        rows = list(example().query((HERE / "queries/dataset-roles.rq").read_text()))
        self.assertEqual(len(rows), 5)
        self.assertEqual({row.role for row in rows}, {
            DRAFT.TrainingDataRole, DRAFT.ValidationDataRole, DRAFT.ReplayDataRole})
        replay = [row for row in rows if row.role == DRAFT.ReplayDataRole]
        self.assertEqual(replay[0].dataset, EX["replay-selection"])
        self.assertIn("No replay member identities", str(replay[0].description))

    def test_unidentified_source_of_known_fine_tuning_remains_unknown(self):
        graph = example()
        graph.remove((EX["l2-run"], DRAFT.initializedFrom, None))
        self.assertTrue(conforms(graph)[0])
        rows = list(graph.query((HERE / "queries/lineage.rq").read_text()))
        row = next(row for row in rows if row.model == EX["l2-model"])
        self.assertIsNone(row.initial)
        self.assertEqual(row.regularizationReference, EX.foundation)

    def test_common_run_type_is_sufficient_for_queries_and_validation(self):
        graph = example()
        graph.remove((None, RDF.type, DRAFT.FineTuningRun))
        self.assertTrue(conforms(graph)[0])
        self.assertEqual(len(list(graph.query((HERE / "queries/lineage.rq").read_text()))), 2)
        self.assertEqual(len(list(graph.query((HERE / "queries/dataset-roles.rq").read_text()))), 5)

    def test_initialization_does_not_infer_fine_tuning(self):
        graph = Graph()
        graph.add((CONT.control, DRAFT.initializedFrom, CONT["partial-weights"]))
        graph.add((CONT["partial-weights"], RDF.type, MLIPS.TrainedModel))
        for semantics in [RDFS_Semantics, OWLRL_Semantics]:
            with self.subTest(reasoner=semantics.__name__):
                inferred = closure(graph, semantics)
                self.assertIn((CONT.control, RDF.type, MLIPS.MLIPRun), inferred)
                self.assertNotIn((CONT.control, RDF.type, DRAFT.FineTuningRun), inferred)

    def test_missing_initialization_does_not_drop_or_classify_a_run(self):
        graph = Graph()
        graph.add((CONT.unknown, RDF.type, MLIPS.MLIPRun))
        graph.add((CONT.unknown, MLIPS.produces, CONT.model))
        graph.add((CONT.model, RDF.type, MLIPS.TrainedModel))
        self.assertTrue(conforms(graph)[0])
        rows = list(graph.query((HERE / "queries/lineage.rq").read_text()))
        self.assertEqual(len(rows), 1)
        self.assertIsNone(rows[0].initial)
        self.assertIsNone(rows[0].resumeCheckpoint)
        self.assertNotIn((CONT.unknown, RDF.type, DRAFT.FineTuningRun), closure(graph))

    def test_synthetic_continuation_conforms_and_is_queryable(self):
        graph = continuation_example()
        self.assertTrue(conforms(graph)[0])
        rows = list(graph.query((HERE / "queries/lineage.rq").read_text()))
        row = next(row for row in rows if row.run == CONT["resumed-run"])
        self.assertEqual(row.previousRun, CONT["interrupted-run"])
        self.assertEqual(row.resumeCheckpoint, CONT["training-checkpoint"])
        self.assertEqual(row.initial, CONT["partial-weights"])

    def test_resumption_does_not_infer_adaptation_or_retype_full_checkpoint(self):
        for semantics in [RDFS_Semantics, OWLRL_Semantics]:
            with self.subTest(reasoner=semantics.__name__):
                inferred = closure(continuation_example(), semantics)
                self.assertNotIn((CONT["resumed-run"], RDF.type, DRAFT.FineTuningRun), inferred)
                self.assertNotIn((CONT["training-checkpoint"], RDF.type, MLIPS.TrainedModel), inferred)
                self.assertIn((CONT["training-checkpoint"], RDF.type, PROV.Entity), inferred)

    def test_resuming_fine_tuning_is_allowed(self):
        graph = continuation_example()
        graph.add((CONT["resumed-run"], RDF.type, DRAFT.FineTuningRun))
        self.assertTrue(conforms(graph)[0])

    def test_checkpoint_can_be_known_without_an_identified_previous_run(self):
        graph = Graph()
        graph.add((CONT["resumed-run"], RDF.type, MLIPS.MLIPRun))
        graph.add((CONT["resumed-run"], DRAFT.resumedFromCheckpoint, CONT["training-checkpoint"]))
        graph.add((CONT["resumed-run"], MLIPS.produces, CONT["continued-model"]))
        graph.add((CONT["training-checkpoint"], RDF.type, PROV.Entity))
        graph.add((CONT["continued-model"], RDF.type, MLIPS.TrainedModel))
        self.assertTrue(conforms(graph)[0])
        rows = list(graph.query((HERE / "queries/lineage.rq").read_text()))
        row = next(row for row in rows if row.run == CONT["resumed-run"])
        self.assertIsNone(row.previousRun)
        self.assertEqual(row.resumeCheckpoint, CONT["training-checkpoint"])

    def test_literal_previous_activity_is_rejected(self):
        graph = continuation_example()
        graph.set((CONT["resumed-run"], DRAFT.resumesRun, Literal("old job")))
        self.assertFalse(conforms(graph)[0])

    def test_literal_continuation_checkpoint_is_rejected(self):
        graph = continuation_example()
        graph.set((CONT["resumed-run"], DRAFT.resumedFromCheckpoint, Literal("state.ckpt")))
        self.assertFalse(conforms(graph)[0])

    def test_no_historical_grandel_resumption_is_invented(self):
        graph = example()
        self.assertFalse(list(graph.triples((None, DRAFT.resumesRun, None))))
        self.assertFalse(list(graph.triples((None, DRAFT.resumedFromCheckpoint, None))))

    def test_literal_initialization_is_rejected(self):
        graph = example()
        graph.set((EX["l2-run"], DRAFT.initializedFrom, Literal("weights.model")))
        self.assertFalse(conforms(graph)[0])

    def test_literal_regularization_reference_is_rejected(self):
        graph = example()
        graph.set((EX["l2-run"], DRAFT.regularizationReferenceModel, Literal("weights.model")))
        self.assertFalse(conforms(graph)[0])

    def test_missing_qualified_entity_is_rejected(self):
        graph = example()
        graph.remove((EX["l2-validation-usage"], PROV.entity, None))
        self.assertFalse(conforms(graph)[0])

    def test_missing_usage_role_is_rejected(self):
        graph = example()
        graph.remove((EX["l2-validation-usage"], PROV.hadRole, None))
        self.assertFalse(conforms(graph)[0])

    def test_validation_does_not_acquire_training_dataset_type(self):
        graph = closure(example())
        self.assertIn((EX.validation, RDF.type, PROV.Entity), graph)
        self.assertNotIn((EX.validation, RDF.type, MLIPS.TrainingDataset), graph)

    def test_regularization_alone_does_not_imply_initialization(self):
        graph = Graph()
        graph.add((EX.control, RDF.type, MLIPS.MLIPRun))
        graph.add((EX.control, DRAFT.regularizationReferenceModel, EX.foundation))
        graph.add((EX.foundation, RDF.type, MLIPS.TrainedModel))
        inferred = closure(graph)
        self.assertNotIn((EX.control, RDF.type, DRAFT.FineTuningRun), inferred)
        self.assertFalse(list(inferred.objects(EX.control, DRAFT.initializedFrom)))

    def test_initialization_and_regularization_references_can_differ(self):
        graph = example()
        graph.add((EX.other, RDF.type, MLIPS.TrainedModel))
        graph.set((EX["l2-run"], DRAFT.regularizationReferenceModel, EX.other))
        self.assertTrue(conforms(graph)[0])
        self.assertNotIn((EX.other, OWL.sameAs, EX.foundation), closure(graph))

    def test_roles_are_contextual_and_can_be_reused(self):
        graph = example()
        # A dataset can have several roles. Whether that represents unacceptable
        # leakage is a protocol check, not a global dataset-disjointness axiom.
        graph.set((EX["l2-validation-usage"], PROV.entity, EX["material-training"]))
        self.assertTrue(conforms(graph)[0])

    def test_unknown_replay_is_not_an_empty_or_counted_dataset(self):
        graph = example()
        for node in [EX["replay-selection"], EX["combined-training"]]:
            self.assertFalse(list(graph.objects(node, MLIPS.numConfigurations)))
            self.assertNotIn((node, RDF.type, PROV.EmptyCollection), graph)
        self.assertFalse(list(graph.objects(EX["replay-selection"], PROV.hadMember)))
        # The existing single-training-dataset restriction remains untouched.
        self.assertEqual(list(graph.objects(EX["multihead-run"], MLIPS.runsOn)),
                         [EX["combined-training"]])

    def test_template_values_are_not_executed_settings(self):
        graph = example()
        self.assertIn((EX["l2-template"], RDF.type, PROV.Plan), graph)
        self.assertNotIn((EX["l2-template"], RDF.type, MLIPS.HyperparameterSetting), graph)
        self.assertEqual(json.loads(str(graph.value(EX["l2-template"], PROV.value))), {"epochs": 400})
        self.assertEqual(json.loads(str(graph.value(EX["multihead-template"], PROV.value))),
                         {"num_samples_pt": 100})

    def test_existing_grandel_encoding_still_roundtrips(self):
        graph = Graph().parse(ROOT / "artifacts/kg/papers/grandel2026.ttl")
        self.assertTrue(isomorphic(graph, extraction(graph)))

    def test_proposed_query_extension_restores_roundtrip(self):
        graph = example()
        result = extraction(graph)
        self.assertFalse(isomorphic(graph, result), "Existing protocol unexpectedly covers new terms")
        result += graph.query((HERE / "queries/extract-extension.rq").read_text()).graph
        self.assertTrue(isomorphic(graph, result))

    def test_synthetic_continuation_roundtrips_with_query_extension(self):
        graph = continuation_example()
        result = extraction(graph)
        result += graph.query((HERE / "queries/extract-extension.rq").read_text()).graph
        self.assertTrue(isomorphic(graph, result))


def verify_archive(root):
    """Check selected primary bytes and nested checkpoint paths; no execution."""
    evidence = json.loads((HERE / "evidence.json").read_text())
    for archive_name in ["models.tar", "training_data.tar"]:
        with tarfile.open(root / archive_name) as archive:
            for record in evidence["members"]:
                if record["archive"] != archive_name:
                    continue
                data = archive.extractfile(record["member"]).read()
                if hashlib.sha256(data).hexdigest() != record["sha256"]:
                    raise ValueError("Source-member checksum mismatch: " + record["member"])
                if record["member"].endswith("l2_tsp_fine_tuning.py"):
                    if not re.search(rb"train_args\.epochs\s*=\s*400\b", data):
                        raise ValueError("Expected L2-TSP template limit is absent")
                if record["member"].endswith("multi_head_fine_tuning.sh"):
                    if not re.search(rb"--num_samples_pt=100\b", data):
                        raise ValueError("Expected replay template count is absent")
            if archive_name == "models.tar":
                for checkpoint in evidence["checkpoints"]:
                    with tarfile.open(fileobj=archive.extractfile(checkpoint["outer_member"]),
                                      mode="r|gz") as inner:
                        member = next((m for m in inner if m.name == checkpoint["inner_member"]), None)
                        if member is None or member.size != checkpoint["size"]:
                            raise ValueError("Checkpoint is missing: " + checkpoint["inner_member"])
            else:
                record = next(r for r in evidence["members"] if r["member"].endswith("/10.xyz"))
                lines = archive.extractfile(record["member"]).read().decode().splitlines()
                frames, isolated, index = 0, 0, 0
                geometries = set()
                while index < len(lines):
                    if not lines[index].strip():
                        index += 1
                        continue
                    atoms = int(lines[index])
                    if index + atoms + 2 > len(lines):
                        raise ValueError("Truncated XYZ frame")
                    header = lines[index + 1]
                    if "Properties=species:S:1:pos:R:3" not in header:
                        raise ValueError("Unexpected column order in selected XYZ source")
                    lattice = re.search(r'Lattice="([^"]+)"', header)
                    pbc = re.search(r'pbc="([^"]+)"', header)
                    positions = []
                    for line in lines[index + 2:index + 2 + atoms]:
                        fields = line.split()
                        positions.append((fields[0], *(float(value) for value in fields[1:4])))
                    geometries.add((tuple(float(x) for x in lattice[1].split()) if lattice else (),
                                    pbc[1] if pbc else None, tuple(positions)))
                    isolated += bool(re.search(r"config_type=[\"']?IsolatedAtom", header))
                    frames += 1
                    index += atoms + 2
                if (frames, isolated, len(geometries)) != (12, 2, 12):
                    raise ValueError("Unexpected source XYZ counts")
    print("Archive evidence: member checksums, template values, two nested checkpoint paths "
          "and 12 distinct ordered source geometries (including two isolated atoms) verified.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-root", type=Path)
    args = parser.parse_args()
    if args.archive_root:
        verify_archive(args.archive_root)
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(ProposalChecks))
    raise SystemExit(0 if result.wasSuccessful() else 1)
