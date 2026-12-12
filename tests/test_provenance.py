"""Provenance and attribution pass-through, and the no-law-text scan
(row R006).

Every answer preserves the upstream's citation fields, record-limit notes,
paging state and the served tree commit — the connector edits none of them.
The research-aid framing lives in the docs and skills, and the connector
ships no statute text: its content declares metadata sources only.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

import pytest
from scion_sdk.ingest.source_metadata import META_KEY

from global_law_connector.api_client import ChildConfig, ChildSession
from global_law_connector.connector_sources import SOURCES

pytestmark = pytest.mark.spec("CONN-GLOBAL-LAW-CONNECTOR-R006")

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "global_law_connector"

# A canned read_law answer in the upstream's answer shape: the citation set,
# the record-limit notes, the paging state and the served tree commit — the
# fields every answer must keep unchanged.
_CITED_ANSWER: dict[str, Any] = {
    "content": [
        {"type": "text", "text": "11 U.S.C. 1101(1), as in force on 2026-12-01."}
    ],
    "structuredContent": {
        "summary": "The provision as in force on the date.",
        "cite": {
            "pincite": "11 U.S.C. 1101(1), Title 11, as in force on 2026-12-01",
            "official_url": "https://uscode.house.gov/view.xhtml?req=granuleid:USC-2024-title11-section1101",
            "shows": None,
            "version_url": "https://uscode.house.gov/2024/title11s1101.xhtml",
            "law_url": "https://uscode.house.gov/browse/prelim@title11&edition=prelim",
            "archived_copies": [],
        },
        "caveats": ["Record limits: complete to 2026-11-03."],
        "not_searched_note": "Left out: the case-law corpora of one state.",
        "page": {"total": 1, "total_at_least": 1, "shown": 1},
        "tree": "f906a0094f4c",
    },
    "isError": False,
}

_CITING_CHILD = """
import json, sys
answer = %s
for raw in sys.stdin.buffer:
    line = raw.decode('utf-8').strip()
    if not line:
        continue
    msg = json.loads(line)
    if 'id' not in msg:
        continue
    if msg.get('method') == 'initialize':
        result = {'protocolVersion': '2025-06-18', 'capabilities': {},
                  'serverInfo': {'name': 'citing-upstream', 'version': '1'}}
    else:
        result = answer
    sys.stdout.buffer.write(
        (json.dumps({'jsonrpc': '2.0', 'id': msg['id'], 'result': result})
         + '\\n').encode('utf-8'))
    sys.stdout.buffer.flush()
""".replace("%s", repr(_CITED_ANSWER))


def test_citation_and_caveat_fields_pass_through():
    session = ChildSession(
        ChildConfig(clone_path=".", timeout_s=10.0),
        command=[sys.executable, "-c", _CITING_CHILD],
    )
    session.start()
    try:
        answer = session.call_tool("read_law", {"path": "title-11/title-1101.md"})
    finally:
        session.close()
    # The whole answer rides out unedited: text content, structured content
    # and the error flag alike.
    assert answer == _CITED_ANSWER
    cite = answer["structuredContent"]["cite"]
    # The upstream citation fields survive, each with its value.
    assert cite["pincite"] == _CITED_ANSWER["structuredContent"]["cite"]["pincite"]
    assert cite["official_url"].startswith("https://uscode.house.gov/")
    assert cite["version_url"].startswith("https://uscode.house.gov/")
    assert cite["law_url"].startswith("https://uscode.house.gov/")
    assert cite["archived_copies"] == []
    # The record-limit notes and the paging state ride through as well.
    assert answer["structuredContent"]["caveats"]
    assert answer["structuredContent"]["not_searched_note"]
    assert answer["structuredContent"]["page"]["total_at_least"] == 1
    # The served tree commit names what was read.
    assert answer["structuredContent"]["tree"] == "f906a0094f4c"


def test_repo_ships_no_law_text():
    # The ingest declaration is metadata-only: no source declares a text
    # field, so no statute text can land in the graph through it.
    for wrapper in SOURCES:
        entry = wrapper[META_KEY][0]
        assert "text_field" not in entry, (
            f"source {entry['source_id']} must not declare a text field"
        )
        assert entry.get("tool") in {
            "list_jurisdictions",
            "laws_between",
        }, "only registry and change-ledger tools are ingestible"
    # The package content scan: no statute text in the repository's content.
    # Statute text carries section structure — section marks, title headings
    # and subsection numbering in runs — which no prompt, skill, ontology or
    # manifest of this connector carries.
    statute_marks = re.compile(
        r"§\s*\d|^TITLE \d+|^\(\d+\)\s+[A-Z]|^Sec\.\s*\d", re.MULTILINE
    )
    for content in sorted(PACKAGE.rglob("*")):
        if not content.is_file() or content.suffix not in {
            ".md",
            ".json",
            ".ttl",
            ".toml",
        }:
            continue
        text = content.read_text(encoding="utf-8")
        hits = statute_marks.findall(text)
        assert len(hits) < 3, (
            f"{content.relative_to(ROOT)} looks like it ships statute text"
        )
    # The recorded fixture holds the tool declarations only — no answer text.
    fixture = json.loads(
        (
            ROOT / "global_law_connector" / "pinned" / "upstream-tools-list.json"
        ).read_text()
    )
    assert set(fixture["result"]) == {"tools"}
