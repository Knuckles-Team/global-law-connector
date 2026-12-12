"""Jurisdiction scoping and the corpus registry (row R004).

The connector passes the configured allow-list to the child at spawn — the
upstream's own precedence rules (environment over the clone's git config)
decide what is served — and the served/not-served guidance rides through
verbatim. Every corpus the deployment serves records its source-license terms
in the deploy config's registry.
"""

from __future__ import annotations

import json
import re
import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest

from global_law_connector.api_client import ChildConfig, ChildSession

pytestmark = pytest.mark.spec("CONN-GLOBAL-LAW-CONNECTOR-R004")

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "deploy" / "corpus-registry.toml"
PYPROJECT = ROOT / "pyproject.toml"

# A canned tools/call answer in the upstream's answer shape: the guidance the
# upstream writes for a scoped server, and the record limits of the tree.
_GUIDE_ANSWER: dict[str, Any] = {
    "summary": "3 bodies of law served; 977 more in the tree are not served here.",
    "corpora": [],
    "not_served": [{"path": "germany/bund/gesetze", "reason": "not chosen"}],
    "chosen": ["united-states/federal/usc"],
    "record_limits": "Every record: complete to its last checked date.",
    "not_served_note": (
        "977 bodies of law are not served here. They are not available on "
        "this server."
    ),
    "tree": "0123456789ab",
}

_FAKE_CHILD = """
import json, sys
for raw in sys.stdin.buffer:
    line = raw.decode('utf-8').strip()
    if not line:
        continue
    msg = json.loads(line)
    if 'id' not in msg:
        continue
    method = msg.get('method')
    if method == 'initialize':
        result = {'protocolVersion': '2025-06-18', 'capabilities': {},
                  'serverInfo': {'name': 'fake-upstream', 'version': '1'}}
    elif method == 'tools/list':
        result = {'tools': []}
    elif method == 'tools/call':
        result = {'content': [{'type': 'text', 'text': 'the guide'}],
                  'structuredContent': %s}
    else:
        result = {}
    sys.stdout.buffer.write(
        (json.dumps({'jsonrpc': '2.0', 'id': msg['id'], 'result': result})
         + '\\n').encode('utf-8'))
    sys.stdout.buffer.flush()
""" % repr(_GUIDE_ANSWER)


def test_the_allow_list_reaches_the_child_environment_verbatim(monkeypatch):
    monkeypatch.setenv(
        "GLOBAL_LAW_JURISDICTIONS", "germany,united-states/federal/usc,france"
    )
    config = ChildConfig.from_env()
    assert config.jurisdictions == (
        "germany",
        "united-states/federal/usc",
        "france",
    )
    env = config.child_environment()
    # The scope rides to the child verbatim, in the operator's order; the
    # upstream's precedence rules (environment over the clone's git config)
    # then decide what is served.
    assert env["GLOBAL_LAW_JURISDICTIONS"] == (
        "germany,united-states/federal/usc,france"
    )


def test_scoped_corpora_guide_passes_through_verbatim():
    # A scoped child answers with its served/not-served guidance; the session
    # hands the answer through unedited — the connector never rewrites the
    # guide or invents coverage of its own.
    session = ChildSession(
        ChildConfig(clone_path=str(ROOT)),
        command=[sys.executable, "-c", _FAKE_CHILD],
    )
    session.start()
    try:
        answer = session.call_tool("list_jurisdictions", {"jurisdiction": "de"})
    finally:
        session.close()
    served = answer["structuredContent"]
    assert served["not_served_note"] == _GUIDE_ANSWER["not_served_note"]
    assert served["not_served"] == _GUIDE_ANSWER["not_served"]
    assert served["summary"] == _GUIDE_ANSWER["summary"]
    # Nothing found stays nothing in the record searched: the guide names what
    # is not served, and the connector adds no coverage claim of its own.
    assert "not served" in served["not_served_note"]


def test_every_added_corpus_records_its_license_terms():
    with PYPROJECT.open("rb") as handle:
        pyproject = tomllib.load(handle)
    compose_env = "\n".join(pyproject["tool"]["pipelines"]["container"]["compose_env"])
    match = re.search(
        r"GLOBAL_LAW_JURISDICTIONS=\$\{GLOBAL_LAW_JURISDICTIONS:-([^}]+)\}",
        compose_env,
    )
    assert match, "the deploy config carries the first set as a default"
    served = [name.strip() for name in match.group(1).split(",") if name.strip()]
    with REGISTRY.open("rb") as handle:
        registry = tomllib.load(handle)["corpora"]
    assert served, "the deploy config serves a first set of corpora"
    for corpus in served:
        assert corpus in registry, (
            f"{corpus} is served but records no license terms in the registry"
        )
        entry = registry[corpus]
        for field in ("publisher", "license", "source"):
            assert entry.get(field, "").strip(), (
                f"{corpus} must record its {field} in the registry"
            )
