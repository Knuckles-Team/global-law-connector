"""What the Global Law Connector surface declares: tool use, links, data locations and roles.

The SDK serves these as the `ontology://` contracts resource and answers "how
do I do task X" from them. Every tool is called by a step and named by a link.
"""

from scion_sdk.surface_contracts import (
    BusinessRole,
    DataLocation,
    Refusal,
    SurfaceLink,
    ToolStep,
    ToolUseContract,
)

CONTRACTS = (
    ToolUseContract(
        "read-item",
        (
            ToolStep(
                "global_law_connector_get_item",
                params=("item_id",),
                result=("id", "name"),
                refusals=(Refusal("NOT_FOUND", "no item has the id"),),
            ),
        ),
    ),
    ToolUseContract(
        "change-item",
        (
            ToolStep(
                "global_law_connector_get_item",
                params=("item_id",),
                result=("id", "name"),
            ),
            ToolStep(
                "global_law_connector_create_item",
                params=("name",),
                result=("id", "name"),
            ),
            ToolStep(
                "global_law_connector_update_item",
                params=("item_id", "name"),
                result=("id", "name"),
                refusals=(Refusal("NOT_FOUND", "no item has the id"),),
            ),
        ),
    ),
    ToolUseContract(
        "delete-item",
        (
            ToolStep(
                "global_law_connector_delete_item",
                params=("item_id",),
                result=("id",),
                refusals=(Refusal("NOT_FOUND", "no item has the id"),),
            ),
        ),
    ),
)
LINKS = (
    SurfaceLink(
        "read-item",
        tools=("global_law_connector_get_item",),
        prompts=("global-law-connector-operator", "global-law-connector-steward"),
        skills=("global-law-connector-operations",),
    ),
    SurfaceLink(
        "change-item",
        tools=(
            "global_law_connector_get_item",
            "global_law_connector_create_item",
            "global_law_connector_update_item",
        ),
        prompts=("global-law-connector-operator", "global-law-connector-steward"),
        skills=("global-law-connector-operations",),
    ),
    SurfaceLink(
        "delete-item",
        tools=("global_law_connector_delete_item",),
        prompts=("global-law-connector-operator", "global-law-connector-steward"),
        skills=("global-law-connector-operations",),
    ),
)
LOCATIONS = (
    DataLocation(
        "global_law_connector_items",
        ("GlobalLawConnectorItem",),
        "GLOBAL_LAW_CONNECTOR_BASE_URL",
        "global_law_connector_get_item",
        federation_key="id",
    ),
)
ROLES = (BusinessRole("steward", tasks=("read-item", "change-item", "delete-item")),)
