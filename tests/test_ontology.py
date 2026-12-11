"""The ontology layer and the metadata-only ingestion binding (row R010).

The connector's ontology pack federates the served tree's own kinds —
jurisdiction, act, provision, decision, citation and change — and the
ingest declaration binds metadata records onto those classes. Text ingestion
stays gated: no source declares a text field until a per-corpus license
review records one.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from rdflib import RDF, Graph, URIRef
from rdflib.namespace import OWL

from global_law_connector.connector_sources import (
    RESOURCES,
    SCHEMA_MAPPINGS,
    SOURCES,
)
from scion_sdk.ingest.source_metadata import META_KEY

pytestmark = pytest.mark.spec("CONN-GLOBAL-LAW-CONNECTOR-R010")

ROOT = Path(__file__).resolve().parents[1]
ONTOLOGY = (
    ROOT / "global_law_connector" / "ontology" / "global-law-connector.ttl"
)

#: The kinds the served tree holds, federated by the pack.
FEDERATED_CLASSES = {
    "Jurisdiction",
    "Act",
    "Provision",
    "Decision",
    "Citation",
    "Change",
}

# Metadata-only fixtures: the answers the declared tools give, in the
# upstream's answer shape, with metadata and citations only — no statute text.
_JURISDICTIONS_ANSWER = {
    "summary": "1 body of law served.",
    "corpora": [
        {
            "path": "united-states/federal/usc",
            "name": "United States Code",
            "language": "en",
            "coverage": "from 2018-01-12",
            "record_starts": "2018-01-12",
            "last_change_in_record": "2026-11-03",
            "complete_to": "2026-11-03",
            "example_path": "united-states/federal/usc/title-11/title-1101.md",
        }
    ],
    "not_served": [],
    "chosen": [],
    "tree": "0123456789ab",
}

_CHANGES_ANSWER = {
    "summary": "1 law took effect.",
    "changes": [
        {
            "in_force": "2026-12-01",
            "corpus": "united-states/federal/usc",
            "law": "Pub. L. 119-21",
            "summary": "Amended title 11.",
            "provisions_changed": 3,
            "world_commit": "0123456789ab",
            "corpus_commit": "abcdef012345",
        }
    ],
    "total": 1,
    "page": {"total": 1, "shown": 1},
    "tree": "0123456789ab",
}


def _ontology_classes() -> set[str]:
    graph = Graph()
    graph.parse(data=ONTOLOGY.read_text(encoding="utf-8"), format="turtle")
    namespace = "https://knuckles-team.github.io/ontology/connector/global-law-connector#"
    return {
        str(subject).removeprefix(namespace)
        for subject in graph.subjects(RDF.type, OWL.Class)
        if isinstance(subject, URIRef) and str(subject).startswith(namespace)
    }


def test_ontology_manifest_matches_classes():
    classes = _ontology_classes()
    # The pack federates the tree's own kinds.
    assert FEDERATED_CLASSES <= classes
    # The ingest manifest agrees with the schema: every record type maps to
    # a class the pack declares, and every mapped class is declared.
    for record_type, mapping in SCHEMA_MAPPINGS.items():
        assert mapping["ontology_class"] in classes, (
            f"{record_type} maps to a class the pack does not declare"
        )
    for wrapper in SOURCES:
        entry = wrapper[META_KEY][0]
        assert entry["record_type"] in SCHEMA_MAPPINGS, (
            f"source {entry['source_id']} declares an unmapped record type"
        )
    # The resources the connector serves name the federated kinds.
    assert {resource["name"] for resource in RESOURCES} <= classes


def test_metadata_only_ingestion_binds_types():
    answers = {"list_jurisdictions": _JURISDICTIONS_ANSWER, "laws_between": _CHANGES_ANSWER}
    classes = _ontology_classes()
    bound = 0
    for wrapper in SOURCES:
        entry = wrapper[META_KEY][0]
        record_type = entry["record_type"]
        ontology_class = SCHEMA_MAPPINGS[record_type]["ontology_class"]
        assert ontology_class in classes
        # Metadata-only: no source may carry a text field, so no statute text
        # can land in the graph through ingestion.
        assert "text_field" not in entry
        answer = answers[entry["tool"]]
        records = answer
        for part in entry.get("records_path", "").split("."):
            if part:
                records = records[part]
        assert records, f"source {entry['source_id']} found no records"
        for record in records:
            identifier = record.get(entry["id_field"])
            assert identifier, (
                f"a {record_type} record carries no {entry['id_field']}"
            )
            for field in entry.get("mapping", {}).get("fields", {}):
                assert field in record, (
                    f"the mapped field {field} is missing from a {record_type} record"
                )
            bound += 1
    assert bound >= 2, "the metadata fixtures bind more than one type"
    # The text-bearing tools stay out of the ingest declaration: read_law and
    # find_provision answer with law text, and text ingestion waits on the
    # license review.
    declared_tools = {wrapper[META_KEY][0]["tool"] for wrapper in SOURCES}
    assert "read_law" not in declared_tools
    assert "find_provision" not in declared_tools
