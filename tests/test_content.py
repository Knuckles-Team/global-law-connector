"""Declared content: prompts, skills and their binding to the served tools
(row R009).

The installed package data registers through the SDK's ConnectorContent, and
the prompts and skills appear in native MCP discovery. The content carries no
deployment-specific values and no law text; every tool a prompt or a skill
procedure names is a tool this connector serves.
"""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

import pytest
from fastmcp import Client, FastMCP
from importlib.metadata import version

from scion_sdk.mcp.content import ConnectorContent, register_connector_content

pytestmark = pytest.mark.spec("CONN-GLOBAL-LAW-CONNECTOR-R009")

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "global_law_connector"
SNAPSHOT = ROOT / "global_law_connector" / "pinned" / "upstream-tools-list.json"


def _served_tool_names() -> set[str]:
    fixture = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    return {tool["name"] for tool in fixture["result"]["tools"]}


def _content() -> ConnectorContent:
    return ConnectorContent.for_package(
        "global_law_connector", PACKAGE, version("global-law-connector")
    )


async def test_prompts_and_skills_are_installed_content():
    # The installed package data: the packaging declares the content kinds.
    with (ROOT / "pyproject.toml").open("rb") as handle:
        pyproject = tomllib.load(handle)
    package_data = pyproject["tool"]["setuptools"]["package-data"][
        "global_law_connector"
    ]
    for kind in ("prompts/*.json", "skills/**/*", "ontology/**/*"):
        assert kind in package_data, f"the package must ship {kind}"
    # The SDK registers the content; native MCP discovery finds it. Skills
    # are discovered as skill:// resources, the way the served surface lists
    # them (the SDK's own surface check reads them the same way).
    server = FastMCP("global-law-content")
    registration = register_connector_content(server, _content())
    assert registration.prompts == 3
    assert registration.skills == 2
    async with Client(server) as client:
        prompts = await client.list_prompts()
        resources = {str(r.uri) for r in await client.list_resources()}
    served = _served_tool_names()
    assert {prompt.name for prompt in prompts} == {
        "global-law-connector-operator",
        "global-law-connector-legal-researcher",
        "global-law-connector-corpus-steward",
    }
    skills = {
        uri.removeprefix("skill://").split("/", 1)[0]
        for uri in resources
        if uri.startswith("skill://")
    }
    assert skills == {
        "global-law-connector-operations",
        "global-law-connector-development",
    }
    # Every tool a prompt names is a tool this connector serves, and the
    # skill procedure binds to the served tools.
    for path in sorted((PACKAGE / "prompts").glob("*.json")):
        document = json.loads(path.read_text(encoding="utf-8"))
        named = set(document["agent"]["tools"])
        assert named, f"{path.name} must name the tools it serves"
        assert named <= served, f"{path.name} names tools the surface does not serve"
        directive = document["instructions"]["core_directive"]
        for tool in named:
            assert tool in directive, f"{path.name} must use every tool it names"
    operations = (
        PACKAGE / "skills" / "global-law-connector-operations" / "SKILL.md"
    ).read_text(encoding="utf-8")
    bound = set(re.findall(r"`([a-z_]+)`", operations)) & served
    assert {
        "list_jurisdictions",
        "find_provision",
        "read_law",
        "search_law",
        "list_provisions",
        "world_on_date",
        "provision_history",
        "upcoming_changes",
        "changes_between",
    } <= bound, "the skill procedure must bind to the served tools"


def test_content_carries_no_deployment_values_and_no_law_text():
    statute_marks = re.compile(
        r"§\s*\d|^TITLE \d+|^\(\d+\)\s+[A-Z]|^Sec\.\s*\d", re.MULTILINE
    )
    deployment_values = re.compile(
        r"/var/lib|localhost|127\.0\.0\.1|\.invalid|GLOBAL_LAW_IMAGE|docker"
    )
    for path in sorted((PACKAGE / "prompts").glob("*.json")):
        text = path.read_text(encoding="utf-8")
        assert not deployment_values.search(text), (
            f"{path.name} carries a deployment-specific value"
        )
        assert len(statute_marks.findall(text)) < 3, (
            f"{path.name} looks like it carries law text"
        )
    for skill in sorted((PACKAGE / "skills").iterdir()):
        text = (skill / "SKILL.md").read_text(encoding="utf-8")
        # The development skill names the deploy tooling it documents; the
        # operations skill — the one a served agent reads — carries neither
        # deployment values nor law text.
        if skill.name == "global-law-connector-operations":
            assert not deployment_values.search(text), (
                f"{skill.name} carries a deployment-specific value"
            )
            assert len(statute_marks.findall(text)) < 3, (
                f"{skill.name} looks like it carries law text"
            )
    # The research-aid framing is preserved in the docs and skills (the
    # phrase may wrap across lines in the markdown body).
    operations_text = (
        PACKAGE / "skills" / "global-law-connector-operations" / "SKILL.md"
    ).read_text(encoding="utf-8")
    assert "research aid, not legal advice" in " ".join(operations_text.split())
