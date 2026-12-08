# CONN-GLOBAL-LAW-CONNECTOR — Quickstart

How to run the served-behaviour proofs of this spec.

## Scenario: the served surface answers read-only

1. Provision the pinned clone on the deploy volume (deployment slice): the upstream child starts from `tools/mcp_server.py` under the connector's supervision.
2. Start the served surface: `uv run global-law-connector` serves streamable-http on the configured port.
3. Call any served tool and read the answer: citation fields, record-limit notes and the served tree commit pass through unchanged.

## Proving the rows

Run the bound tests with `uv run pytest tests/ -q`:

- `tests/test_deployment.py` proves rows R001 and R008 (the child answers, the request path is egress-free, the registration happens at connect).
- `tests/test_tool_surface.py` proves rows R002 and R003 (the 1:1 mount, the read-only annotations).
- `tests/test_scoping.py`, `tests/test_governor.py` and `tests/test_provenance.py` prove rows R004, R005 and R006.
- `tests/test_pin_update.py`, `tests/test_content.py`, `tests/test_ontology.py` and `tests/test_delivery.py` prove rows R007, R009, R010 and R011.

Every test above is planned; the owning change adds it.
