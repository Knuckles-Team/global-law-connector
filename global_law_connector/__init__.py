"""MCP connector for the self-hosted global-law runtime.

The connector proxies the unmodified upstream ``tools/mcp_server.py`` as a
supervised stdio child of a provisioned pinned clone: it mounts the child's
declared tool set 1:1, states the read-only effect contract on every served
tool, serializes calls through a bounded queue, and passes every answer —
citations, caveats, paging state and the served tree commit — through
unedited. The request path makes no external calls and the connector keeps no
credentials; the operator ingress authenticates callers.

The connector is a research aid, not legal advice; read the official text.
"""

from scion_sdk.connector import Connector

from .api_client import register_mounted_tools

connector = Connector(
    instructions=(
        "Answer legal-research questions from the served jurisdiction tree. "
        "Start with list_jurisdictions, then find_provision and read_law. "
        "Every answer keeps the upstream citations and caveats; nothing found "
        "means nothing in the record searched, never that the law is silent. "
        "This is a research aid, not legal advice: read the official text."
    ),
    extra_registrations=(register_mounted_tools,),
)
