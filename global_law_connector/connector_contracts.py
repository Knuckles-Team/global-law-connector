"""What the Global Law Connector surface declares: tool use, links, data locations and roles.

The SDK serves these as the `ontology://` contracts resource and answers "how
do I do task X" from them. Every served tool is called by a step and named by a
link — the five tasks cover the eighteen upstream tools one to one. The
connector is read-only: no task changes or deletes anything, and the two
governor refusals (R005) ride every step that can meet them — every call,
since every call passes the queue and the per-call budget.
"""

from scion_sdk.surface_contracts import (
    BusinessRole,
    DataLocation,
    Refusal,
    SurfaceLink,
    ToolStep,
    ToolUseContract,
)

#: The served jurisdiction tree is the one data location: every read names it.
_CORPUS_LOCATION = DataLocation(
    name="served-jurisdiction-tree",
    holds=("Jurisdiction", "Act", "Provision", "Decision", "Citation", "Change"),
    instance="the provisioned pinned clone at GLOBAL_LAW_CLONE_PATH",
    read_tool="find_provision",
    store="the upstream tree, read-only",
)

CONTRACTS: tuple[ToolUseContract, ...] = (
    ToolUseContract(
        "research-provision",
        (
            ToolStep(
                "list_jurisdictions",
                params=("jurisdiction",),
                result=("result",),
                refusals=(
                    Refusal(
                        "QUEUE_FULL", "the call queue is at its depth bound; retry"
                    ),
                    Refusal(
                        "CALL_TIMEOUT",
                        "the child did not answer within the budget; retry",
                    ),
                ),
            ),
            ToolStep(
                "find_provision",
                params=("query", "jurisdiction", "max_results", "offset"),
                result=("result",),
                refusals=(
                    Refusal(
                        "QUEUE_FULL", "the call queue is at its depth bound; retry"
                    ),
                    Refusal(
                        "CALL_TIMEOUT",
                        "the child did not answer within the budget; retry",
                    ),
                ),
            ),
            ToolStep(
                "read_law",
                params=("path", "paths", "date", "include_text", "max_chars", "offset"),
                result=("result",),
                refusals=(
                    Refusal(
                        "QUEUE_FULL", "the call queue is at its depth bound; retry"
                    ),
                    Refusal(
                        "CALL_TIMEOUT",
                        "the child did not answer within the budget; retry",
                    ),
                ),
            ),
            ToolStep(
                "case_check",
                params=(
                    "path",
                    "commenced",
                    "decided",
                    "date",
                    "case_name",
                    "max_results",
                    "include_period_texts",
                ),
                result=("result",),
                refusals=(
                    Refusal(
                        "QUEUE_FULL", "the call queue is at its depth bound; retry"
                    ),
                    Refusal(
                        "CALL_TIMEOUT",
                        "the child did not answer within the budget; retry",
                    ),
                ),
            ),
        ),
        description="Find one provision in a jurisdiction tree and read its text.",
    ),
    ToolUseContract(
        "scan-corpus",
        (
            ToolStep(
                "search_law",
                params=(
                    "query",
                    "date",
                    "jurisdiction",
                    "kind",
                    "regex",
                    "case_sensitive",
                    "max_results",
                    "offset",
                    "order",
                ),
                result=("result",),
                refusals=(
                    Refusal(
                        "QUEUE_FULL", "the call queue is at its depth bound; retry"
                    ),
                    Refusal(
                        "CALL_TIMEOUT",
                        "the child did not answer within the budget; retry",
                    ),
                ),
            ),
            ToolStep(
                "list_provisions",
                params=("path", "date", "by_folder", "max_results", "offset"),
                result=("result",),
                refusals=(
                    Refusal(
                        "QUEUE_FULL", "the call queue is at its depth bound; retry"
                    ),
                    Refusal(
                        "CALL_TIMEOUT",
                        "the child did not answer within the budget; retry",
                    ),
                ),
            ),
            ToolStep(
                "resolve_citations",
                params=("text", "date", "max_results"),
                result=("result",),
                refusals=(
                    Refusal(
                        "QUEUE_FULL", "the call queue is at its depth bound; retry"
                    ),
                    Refusal(
                        "CALL_TIMEOUT",
                        "the child did not answer within the budget; retry",
                    ),
                ),
            ),
        ),
        description="Search and browse the served corpora, and resolve citations in text.",
    ),
    ToolUseContract(
        "world-on-date",
        (
            ToolStep(
                "world_on_date",
                params=("date", "jurisdiction", "kind"),
                result=("result",),
                refusals=(
                    Refusal(
                        "QUEUE_FULL", "the call queue is at its depth bound; retry"
                    ),
                    Refusal(
                        "CALL_TIMEOUT",
                        "the child did not answer within the budget; retry",
                    ),
                ),
            ),
            ToolStep(
                "provision_history",
                params=("path",),
                result=("result",),
                refusals=(
                    Refusal(
                        "QUEUE_FULL", "the call queue is at its depth bound; retry"
                    ),
                    Refusal(
                        "CALL_TIMEOUT",
                        "the child did not answer within the budget; retry",
                    ),
                ),
            ),
            ToolStep(
                "phrase_history",
                params=(
                    "query",
                    "jurisdiction",
                    "kind",
                    "regex",
                    "max_results",
                    "offset",
                ),
                result=("result",),
                refusals=(
                    Refusal(
                        "QUEUE_FULL", "the call queue is at its depth bound; retry"
                    ),
                    Refusal(
                        "CALL_TIMEOUT",
                        "the child did not answer within the budget; retry",
                    ),
                ),
            ),
        ),
        description="Reconstruct the law as of a date and trace how words and provisions moved.",
    ),
    ToolUseContract(
        "change-tracking",
        (
            ToolStep(
                "upcoming_changes",
                params=("jurisdiction", "days", "max_results", "offset"),
                result=("result",),
                refusals=(
                    Refusal(
                        "QUEUE_FULL", "the call queue is at its depth bound; retry"
                    ),
                    Refusal(
                        "CALL_TIMEOUT",
                        "the child did not answer within the budget; retry",
                    ),
                ),
            ),
            ToolStep(
                "changes_between",
                params=("date_a", "date_b", "jurisdiction", "kind"),
                result=("result",),
                refusals=(
                    Refusal(
                        "QUEUE_FULL", "the call queue is at its depth bound; retry"
                    ),
                    Refusal(
                        "CALL_TIMEOUT",
                        "the child did not answer within the budget; retry",
                    ),
                ),
            ),
            ToolStep(
                "laws_between",
                params=(
                    "start",
                    "end",
                    "jurisdiction",
                    "kind",
                    "max_results",
                    "offset",
                ),
                result=("result",),
                refusals=(
                    Refusal(
                        "QUEUE_FULL", "the call queue is at its depth bound; retry"
                    ),
                    Refusal(
                        "CALL_TIMEOUT",
                        "the child did not answer within the budget; retry",
                    ),
                ),
            ),
            ToolStep(
                "search_changes",
                params=(
                    "query",
                    "jurisdiction",
                    "kind",
                    "start",
                    "end",
                    "max_results",
                    "offset",
                ),
                result=("result",),
                refusals=(
                    Refusal(
                        "QUEUE_FULL", "the call queue is at its depth bound; retry"
                    ),
                    Refusal(
                        "CALL_TIMEOUT",
                        "the child did not answer within the budget; retry",
                    ),
                ),
            ),
            ToolStep(
                "law_details",
                params=(
                    "law",
                    "commit",
                    "jurisdiction",
                    "max_message_chars",
                    "include_diffs",
                ),
                result=("result",),
                refusals=(
                    Refusal(
                        "QUEUE_FULL", "the call queue is at its depth bound; retry"
                    ),
                    Refusal(
                        "CALL_TIMEOUT",
                        "the child did not answer within the budget; retry",
                    ),
                ),
            ),
        ),
        description="Track what changed, when, and what each change did.",
    ),
    ToolUseContract(
        "attribution",
        (
            ToolStep(
                "who_wrote",
                params=(
                    "path",
                    "date",
                    "granularity",
                    "include_runs",
                    "max_chars",
                    "offset",
                ),
                result=("result",),
                refusals=(
                    Refusal(
                        "QUEUE_FULL", "the call queue is at its depth bound; retry"
                    ),
                    Refusal(
                        "CALL_TIMEOUT",
                        "the child did not answer within the budget; retry",
                    ),
                ),
            ),
            ToolStep(
                "compare_dates",
                params=("path", "date_a", "date_b", "max_chars", "offset"),
                result=("result",),
                refusals=(
                    Refusal(
                        "QUEUE_FULL", "the call queue is at its depth bound; retry"
                    ),
                    Refusal(
                        "CALL_TIMEOUT",
                        "the child did not answer within the budget; retry",
                    ),
                ),
            ),
            ToolStep(
                "what_else_changes",
                params=("path", "date", "max_results", "offset"),
                result=("result",),
                refusals=(
                    Refusal(
                        "QUEUE_FULL", "the call queue is at its depth bound; retry"
                    ),
                    Refusal(
                        "CALL_TIMEOUT",
                        "the child did not answer within the budget; retry",
                    ),
                ),
            ),
        ),
        description="Trace who wrote what: authorship, diffs between dates and dependents.",
    ),
)

LINKS: tuple[SurfaceLink, ...] = (
    SurfaceLink(
        task="research-provision",
        tools=("list_jurisdictions", "find_provision", "read_law", "case_check"),
        prompts=(
            "global-law-connector-operator",
            "global-law-connector-legal-researcher",
        ),
        skills=("global-law-connector-operations",),
    ),
    SurfaceLink(
        task="scan-corpus",
        tools=("search_law", "list_provisions", "resolve_citations"),
        prompts=(
            "global-law-connector-operator",
            "global-law-connector-legal-researcher",
            "global-law-connector-corpus-steward",
        ),
        skills=("global-law-connector-operations",),
    ),
    SurfaceLink(
        task="world-on-date",
        tools=("world_on_date", "provision_history", "phrase_history"),
        prompts=(
            "global-law-connector-operator",
            "global-law-connector-legal-researcher",
        ),
        skills=("global-law-connector-operations",),
    ),
    SurfaceLink(
        task="change-tracking",
        tools=(
            "upcoming_changes",
            "changes_between",
            "laws_between",
            "search_changes",
            "law_details",
        ),
        prompts=(
            "global-law-connector-operator",
            "global-law-connector-corpus-steward",
        ),
        skills=("global-law-connector-operations",),
    ),
    SurfaceLink(
        task="attribution",
        tools=("who_wrote", "compare_dates", "what_else_changes"),
        prompts=(
            "global-law-connector-operator",
            "global-law-connector-legal-researcher",
            "global-law-connector-corpus-steward",
        ),
        skills=("global-law-connector-operations",),
    ),
)

LOCATIONS: tuple[DataLocation, ...] = (_CORPUS_LOCATION,)

ROLES: tuple[BusinessRole, ...] = (
    BusinessRole(
        name="legal-researcher",
        tasks=("research-provision", "scan-corpus", "world-on-date", "attribution"),
        description="Answers legal-research questions from the served tree; a research aid, not legal advice.",
    ),
    BusinessRole(
        name="corpus-steward",
        tasks=("scan-corpus", "change-tracking", "attribution"),
        description="Keeps the served corpus honest: scans it, tracks its changes, attributes them.",
    ),
)
