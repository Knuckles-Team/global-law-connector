"""Data sources of this connector, declared by tool name.

Served live as ``connector://resources``. Metadata-and-citation ingestion
only: these sources page the tree's registry and its change ledger, never
statute text — text ingestion requires a per-corpus license review recorded
under the jurisdiction-scoping row before any text lands in the graph. Node
ids follow the fleet ingest precedent: the upstream's own stable record key
(the corpus path, the corpus commit of the change).
"""

from __future__ import annotations

from scion_sdk.ingest.live_declaration import source_meta

SOURCES = (
    source_meta(
        tool="list_jurisdictions",
        source_id="jurisdictions",
        record_type="Jurisdiction",
        id_field="path",
        records_path="corpora",
        title_field="name",
        ontology_class="Jurisdiction",
        fields={
            "name": "name",
            "language": "language",
            "coverage": "coverage",
            "record_starts": "record_starts",
            "last_change_in_record": "last_change_in_record",
            "complete_to": "complete_to",
        },
        description="The jurisdictions and bodies of law the served tree holds.",
    ),
    source_meta(
        tool="laws_between",
        source_id="changes",
        record_type="Change",
        id_field="corpus_commit",
        records_path="changes",
        title_field="law",
        ontology_class="Change",
        fields={
            "in_force": "in_force",
            "corpus": "corpus",
            "law": "law",
            "provisions_changed": "provisions_changed",
        },
        pagination="offset",
        offset_param="offset",
        page_size_param="max_results",
        page_size=200,
        description="Laws and decisions taking effect in a window, oldest first.",
    ),
)

SCHEMA_VERSION = 1

SCHEMA_MAPPINGS = {
    "Jurisdiction": {
        "ontology_class": "Jurisdiction",
    },
    "Change": {
        "ontology_class": "Change",
    },
}

RESOURCES = (
    {
        "id_prefix": "jurisdiction",
        "label": "Jurisdiction",
        "name": "Jurisdiction",
    },
    {
        "id_prefix": "change",
        "label": "Change",
        "name": "Change",
    },
)
