"""The governor: serialized child calls, a bounded queue, honest refusals and
the upstream's partial-answer floors (row R005).

Every call serializes through the queue; a call arriving past the depth bound
is refused with the connector's stable code and no call is dropped silently.
The per-call timeout covers the upstream's own caps, and the floors the
upstream writes into a partial answer ("At least", "Partial:", the paging
floor) ride through unedited.
"""

from __future__ import annotations

import sys
import threading
import time
from typing import Any

import pytest
from scion_sdk.exceptions import RefusalError

from global_law_connector.api_client import ChildConfig, ChildSession
from global_law_connector.governor import (
    CALL_TIMEOUT,
    QUEUE_FULL,
    CallGovernor,
    governor_timeout_satisfies_upstream_cap,
)

pytestmark = pytest.mark.spec("CONN-GLOBAL-LAW-CONNECTOR-R005")

# A child that answers initialize at once and holds every tools/call for two
# seconds: the queue admits the first call and refuses the second past depth.
_HOLDING_CHILD = """
import json, sys, time
for raw in sys.stdin.buffer:
    line = raw.decode('utf-8').strip()
    if not line:
        continue
    msg = json.loads(line)
    if 'id' not in msg:
        continue
    if msg.get('method') == 'initialize':
        result = {'protocolVersion': '2025-06-18', 'capabilities': {},
                  'serverInfo': {'name': 'holding-upstream', 'version': '1'}}
    else:
        time.sleep(2)
        result = {'content': [{'type': 'text', 'text': 'the answer'}],
                  'structuredContent': {'results': []}, 'isError': False}
    sys.stdout.buffer.write(
        (json.dumps({'jsonrpc': '2.0', 'id': msg['id'], 'result': result})
         + '\\n').encode('utf-8'))
    sys.stdout.buffer.flush()
"""

# A child that answers initialize and then never answers a tools/call.
_SILENT_CHILD = """
import json, sys
for raw in sys.stdin.buffer:
    line = raw.decode('utf-8').strip()
    if not line:
        continue
    msg = json.loads(line)
    if 'id' not in msg:
        continue
    if msg.get('method') == 'initialize':
        result = {'protocolVersion': '2025-06-18', 'capabilities': {},
                  'serverInfo': {'name': 'silent-upstream', 'version': '1'}}
        sys.stdout.buffer.write(
            (json.dumps({'jsonrpc': '2.0', 'id': msg['id'], 'result': result})
             + '\\n').encode('utf-8'))
        sys.stdout.buffer.flush()
"""

# A child whose answer carries the upstream's partial-answer floors: the
# headline says "At least", the notes say "Partial:", and the paging state
# keeps its floor.
_FLOORED_ANSWER: dict[str, Any] = {
    "content": [
        {
            "type": "text",
            "text": "At least 42 match(es) for 'debtor' in the served corpora.",
        }
    ],
    "structuredContent": {
        "summary": "At least 42 match(es).",
        "results": [{"path": "united-states/federal/usc/title-11.md", "score": 1}],
        "caveats": [
            "Partial: 2 bodies of law were not read in the time this answer may take."
        ],
        "not_searched_note": "Left out: france/bund/codes.",
        "page": {"total": None, "total_at_least": 42, "shown": 1},
        "tree": "0123456789ab",
    },
    "isError": False,
}

_FLOORED_CHILD = """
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
                  'serverInfo': {'name': 'floored-upstream', 'version': '1'}}
    else:
        result = answer
    sys.stdout.buffer.write(
        (json.dumps({'jsonrpc': '2.0', 'id': msg['id'], 'result': result})
         + '\\n').encode('utf-8'))
    sys.stdout.buffer.flush()
""".replace("%s", repr(_FLOORED_ANSWER))


def _session(script: str) -> ChildSession:
    return ChildSession(
        ChildConfig(clone_path=".", timeout_s=10.0),
        command=[sys.executable, "-c", script],
    )


def test_queue_refuses_past_depth():
    governor = CallGovernor(max_queue=1, timeout_s=10.0)
    session = _session(_HOLDING_CHILD)
    session.start()
    served: list[Any] = []
    try:
        first = threading.Thread(
            target=lambda: served.append(governor.run(session, "search_law", {})),
            daemon=True,
        )
        first.start()
        time.sleep(0.5)  # the first call now holds the serialized turn
        # The second call arrives past the depth bound: refused at once with
        # the stable code — never dropped silently, never queued behind an
        # unbounded wait.
        with pytest.raises(RefusalError) as refusal:
            governor.run(session, "search_law", {})
        assert refusal.value.reason == QUEUE_FULL
        first.join(timeout=15)
        assert served, "the admitted call was served, not dropped"
    finally:
        session.close()


def test_child_timeout_is_an_honest_refusal():
    governor = CallGovernor(max_queue=4, timeout_s=0.5)
    session = _session(_SILENT_CHILD)
    session.start()
    try:
        with pytest.raises(RefusalError) as refusal:
            governor.run(session, "search_law", {})
        assert refusal.value.reason == CALL_TIMEOUT
        assert "0.5" in str(refusal.value)
    finally:
        session.close()


def test_partial_answer_floors_pass_through():
    governor = CallGovernor(max_queue=4, timeout_s=10.0)
    session = _session(_FLOORED_CHILD)
    session.start()
    try:
        answer = governor.run(session, "search_law", {"query": "debtor"})
    finally:
        session.close()
    assert answer == _FLOORED_ANSWER, "the answer passes through unedited"
    structured = answer["structuredContent"]
    # The floors the upstream writes stay the upstream's: the headline says
    # "At least", the notes say "Partial:", and the paging state keeps its
    # floor — the connector never rounds a partial answer up to a whole one.
    assert answer["content"][0]["text"].startswith("At least ")
    assert structured["caveats"][0].startswith("Partial: ")
    assert structured["page"]["total_at_least"] == 42
    assert structured["page"]["total"] is None
    assert structured["not_searched_note"] == "Left out: france/bund/codes."
    assert structured["tree"] == "0123456789ab"


def test_the_default_budget_covers_the_upstream_caps():
    config = ChildConfig()
    assert governor_timeout_satisfies_upstream_cap(config.timeout_s)
    assert CallGovernor.from_config(config).timeout_s >= config.timeout_s
