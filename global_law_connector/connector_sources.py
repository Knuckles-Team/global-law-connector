"""Declared data sources: typed data the SDK reads with `load_declaration`."""

from scion_sdk.ingest.live_declaration import source_meta

SCHEMA_VERSION = 1

SOURCES = (
    source_meta(
        tool="global_law_connector_get_item",
        source_id="global_law_connector_items",
        record_type="GlobalLawConnectorItem",
        id_field="id",
        ontology_class="GlobalLawConnectorItem",
        fields={"name": "name"},
    ),
)
