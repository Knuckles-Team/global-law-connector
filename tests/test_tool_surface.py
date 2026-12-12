"""The proxy tool surface: 1:1 mount, parity against the recorded snapshot,
and the read-only effect contract (rows R002 and R003).

No live upstream calls: the parity suite runs against the recorded
``tools/list`` snapshot (``global_law_connector/pinned/upstream-tools-list.json``,
the package's pinned declaration, recorded from the unmodified upstream server
at the pinned commit) and the mount path is proven through the SDK's tool
surface with an in-process server.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest
from fastmcp import Client, FastMCP

from global_law_connector.api_client import (
    PINNED_DECLARATION,
    READ_ONLY_ANNOTATIONS,
    ChildConfig,
    ChildSession,
    ParityDriftError,
    build_mount_table,
    find_parity_drift,
    load_recorded_snapshot,
    mount_tool_set,
    register_mounted_tools,
)

pytestmark = [
    pytest.mark.spec("CONN-GLOBAL-LAW-CONNECTOR-R002"),
    pytest.mark.spec("CONN-GLOBAL-LAW-CONNECTOR-R003"),
]

ROOT = Path(__file__).resolve().parents[1]


def _recorded_tools() -> list[dict[str, Any]]:
    return load_recorded_snapshot(PINNED_DECLARATION)["result"]["tools"]


def test_mount_matches_recorded_tools_list_snapshot():
    recorded = _recorded_tools()
    mounted = build_mount_table(recorded)
    # One mounted tool per declared tool, in the child's order.
    assert [tool.name for tool in mounted] == [tool["name"] for tool in recorded]
    for tool, declared in zip(mounted, recorded, strict=True):
        assert tool.description == declared.get("description") or ""
        assert tool.input_schema == declared["inputSchema"]
        # The child's caps ride verbatim: additionalProperties stays false.
        assert tool.input_schema.get("additionalProperties") is False


async def test_served_tool_set_equals_the_declared_set_one_to_one():
    recorded = _recorded_tools()
    server = FastMCP("global-law-surface")
    calls: list[tuple[str, dict[str, Any]]] = []

    def dispatch(name: str, arguments: dict[str, Any]) -> Any:
        calls.append((name, arguments))
        return {"results": ["the child's answer"]}

    mount_tool_set(server, build_mount_table(recorded), dispatch)
    async with Client(server) as client:
        served = {tool.name: tool for tool in await client.list_tools()}
    assert set(served) == {tool["name"] for tool in recorded}
    for name, tool in served.items():
        declared = next(t for t in recorded if t["name"] == name)
        assert tool.inputSchema == declared["inputSchema"]
        assert (tool.description or "") == declared.get("description") or ""
    # Unknown arguments pass through unmodified: the child refuses them.
    async with Client(server) as client:
        await client.call_tool("find_provision", {"query": "debtor", "bogus": 1})
    assert calls[-1] == ("find_provision", {"query": "debtor", "bogus": 1})


def test_pin_drift_fails_the_parity_test():
    recorded = _recorded_tools()
    # An unmodified set carries no drift.
    assert find_parity_drift(recorded, recorded) == []
    # An added tool is drift.
    added = recorded + [
        {
            "name": "new_tool",
            "description": "a tool the pin added",
            "inputSchema": {"type": "object", "properties": {}},
        }
    ]
    assert find_parity_drift(added, recorded) == ["added tool: new_tool"]
    # A removed tool is drift.
    assert find_parity_drift(recorded[:-1], recorded) == [
        f"removed tool: {recorded[-1]['name']}"
    ]
    # A changed schema or description is drift, named per tool and key.
    changed_schema = json.loads(json.dumps(recorded))
    changed_schema[0]["inputSchema"]["properties"]["jurisdiction"]["description"] = (
        "reworded by the pin"
    )
    assert "changed inputSchema: list_jurisdictions" in find_parity_drift(
        changed_schema, recorded
    )
    changed_description = json.loads(json.dumps(recorded))
    changed_description[0]["description"] = "reworded"
    assert "changed description: list_jurisdictions" in find_parity_drift(
        changed_description, recorded
    )


async def test_registration_serves_the_pinned_declaration_without_a_child():
    # The build-time mount: the connector registers the pinned declaration
    # with no child running — the child spawns at the first call and is held
    # against the declaration then. The served surface never depends on a
    # live child to exist.
    server = FastMCP("global-law-registered")
    register_mounted_tools(server)
    async with Client(server) as client:
        served = {tool.name: tool for tool in await client.list_tools()}
    assert set(served) == {tool["name"] for tool in _recorded_tools()}
    for tool in served.values():
        assert tool.annotations is not None
        assert tool.annotations.readOnlyHint is True


# A child that answers initialize and then lists the tool set it is handed.
_LISTING_CHILD = """
import json, sys
tools = %s
for raw in sys.stdin.buffer:
    line = raw.decode('utf-8').strip()
    if not line:
        continue
    msg = json.loads(line)
    if 'id' not in msg:
        continue
    if msg.get('method') == 'initialize':
        result = {'protocolVersion': '2025-06-18', 'capabilities': {},
                  'serverInfo': {'name': 'listing-upstream', 'version': '1'}}
    else:
        result = {'tools': tools}
    sys.stdout.buffer.write(
        (json.dumps({'jsonrpc': '2.0', 'id': msg['id'], 'result': result})
         + '\\n').encode('utf-8'))
    sys.stdout.buffer.flush()
"""


def _listing_session(
    tools: list[dict[str, Any]], pinned: list[dict[str, Any]]
) -> ChildSession:
    script = _LISTING_CHILD % repr(tools)
    return ChildSession(
        ChildConfig(clone_path=".", timeout_s=10.0),
        command=[sys.executable, "-c", script],
        pinned_tools=pinned,
    )


def test_spawn_holds_the_child_against_the_pinned_declaration():
    recorded = _recorded_tools()
    # The unmodified child passes the hold: its declared set is the pin's.
    session = _listing_session(recorded, recorded)
    session.start()
    try:
        assert session.list_tools() == recorded
    finally:
        session.close()
    # A child whose tool set grew past the pin fails closed: the served
    # surface stays the record's, and the drifted child is closed, not served.
    drifted = recorded + [
        {
            "name": "new_tool",
            "description": "a tool the pin added",
            "inputSchema": {"type": "object", "properties": {}},
        }
    ]
    session = _listing_session(drifted, recorded)
    with pytest.raises(ParityDriftError) as drift:
        session.start()
    assert "added tool: new_tool" in str(drift.value)
    assert not session.running, "the drifted child is closed, not served"


async def test_every_served_tool_is_annotated_read_only():
    recorded = _recorded_tools()
    server = FastMCP("global-law-surface")
    mount_tool_set(
        server,
        build_mount_table(recorded),
        lambda name, arguments: {"results": []},
    )
    async with Client(server) as client:
        served = await client.list_tools()
    assert served, "the surface serves the declared tool set"
    for tool in served:
        annotations = tool.annotations
        assert annotations is not None
        assert annotations.readOnlyHint is True
        assert annotations.destructiveHint is False
        assert annotations.idempotentHint is True
        assert annotations.openWorldHint is True


def test_the_connector_declares_no_write_back_port():
    # The proxy is read-only by contract: no package module reaches for the
    # SDK's write-back surface, and the effect contract never relaxes.
    package = ROOT / "global_law_connector"
    for source in package.rglob("*.py"):
        text = source.read_text(encoding="utf-8")
        assert "scion_sdk.writeback" not in text, (
            f"{source.name} must not declare a write-back port"
        )
    assert READ_ONLY_ANNOTATIONS.destructiveHint is False
    assert READ_ONLY_ANNOTATIONS.readOnlyHint is True
