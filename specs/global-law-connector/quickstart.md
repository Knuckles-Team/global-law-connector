# CONN-GLOBAL-LAW-CONNECTOR — Quickstart

How to run the served-behaviour proofs of this spec.

## Scenario: the served surface answers read-only

1. Provision the pinned clone on the deploy volume — the operator's one egress window (`docs/deployment.md`); today only the standalone smoke below starts the upstream child; the connector-supervised child is planned (row R002).
2. Start the served surface: `uv run global-law-connector` serves streamable-http on the configured port.
3. Planned for the proxy slice (today the surface serves the scaffold item tools): call any served tool and read the answer: citation fields, record-limit notes and the served tree commit pass through unchanged.

## Scenario: the standalone smoke

With the network detached, `deploy/smoke.py` starts the unmodified upstream
server from the provisioned clone, calls `list_jurisdictions` over its stdio and
prints the answer — the request-path egress-free proof of row R001.

## Proving the rows

Run the bound tests with `uv run pytest tests/ -q`:

- `tests/test_deployment.py` proves rows R001 and R008 (the child answers, the request path is egress-free, the contract and script invariants); its stdio smokes skip without a provisioned clone and run on the deploy volume.
- `tests/test_tool_surface.py` proves rows R002 and R003 (the 1:1 mount, the read-only annotations).
- `tests/test_scoping.py`, `tests/test_governor.py` and `tests/test_provenance.py` prove rows R004, R005 and R006.
- `tests/test_pin_update.py`, `tests/test_content.py`, `tests/test_ontology.py` and `tests/test_delivery.py` prove rows R007, R009, R010 and R011.

The deployment proofs of `tests/test_deployment.py` have landed; every other
test is planned, and the owning change adds it.
