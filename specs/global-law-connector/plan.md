# CONN-GLOBAL-LAW-CONNECTOR — Implementation plan

Governing spec: [spec.md](spec.md). Rows: [requirements.md](requirements.md).

## Summary

The connector proxies a self-hosted `global-law` runtime. It hosts the unmodified upstream MCP server as a supervised stdio child over a pinned clone, mounts the child's declared tool set 1:1, and serves streamable-http behind operator-supplied authenticated ingress. The request path makes no external calls and the connector keeps no credentials. This slice lands the spec scaffold only: no code for any row.

### Recorded decisions

- Backend: a stdio MCP child session. The closest mcp-builder backend is the CLI adapter's subprocess boundary (operator-configured executable, reviewed fixed argument vectors, no shell); the SDK `McpTransport` is the client vehicle either way. The upstream server is never forked and never modified.
- First corpus set (owner disposition): US federal USC plus the TX, DE, WY and NV acts, ≈0.80 GB. No caselaw in the first set. The texts are public-domain with CC BY 4.0 arrangement.
- Ingestion stance: metadata and citation first; text ingestion is gated per corpus license review (row R010 records the gate under R004).
- Refresh: 2×/day off-peak plus on-demand operator adds. Operator-action egress (a git fetch from the upstream corpus repositories on GitHub during add and update) is accepted; the request path stays egress-free (hard, row R001).
- Deployment: one container holding the connector, the supervised child, git and Python; a fleet data-volume host (recorded in the private delivery record; re-measured at deploy time).
- Slice sequence: Slice 2 deployment, Slice 3 proxy, Slice 4 prompts and skills, Slice 5 ontology (design-gated).

## Technical Context

- **Language/Version**: Python 3.12+ (the connector floor); the upstream runtime needs Python ≥3.9 and git on the deploy host
- **Primary Dependencies**: scion-sdk (the one code dependency); the unmodified upstream `global-law` runtime as a supervised child
- **Storage**: the pinned clone on a writable volume; the upstream heading-index caches beside it; no database
- **Testing**: pytest with recorded fixtures; no live upstream calls in CI; one deployment smoke per release
- **Target Platform**: Linux containers; one container
- **Project Type**: connector (an MCP server proxying a self-hosted stdio MCP server)
- **Performance Goals**: serialized calls; a per-call timeout at or above upstream's own 120 s cap; a bounded queue with honest refusal past depth
- **Constraints**: public-repo surface (names the integration target only); no credentials at runtime; the request path is egress-free; no fork of upstream
- **Scale/Scope**: 11 rows, one capability, one served tool surface

## Constitution Check

- R-I One external system: pass. The connector wraps the self-hosted `global-law` runtime and nothing else.
- R-II One tool per API operation: pass. The mount is 1:1 from the child's `tools/list`; no tool condenses operations behind a dispatch.
- R-III The SDK is the only dependency: pass. scion-sdk is the one code dependency; the upstream runtime is a supervised child process, not an import.
- Public surface: pass. Every artifact names the integration target and this ecosystem only; no internal host, path or domain appears in a public file.

## Project Structure

```text
global_law_connector/api_client.py        child session, mount, scoping, pass-through
global_law_connector/governor.py          queue (planned; the owning change adds it)
global_law_connector/connector_sources.py data-source declaration
global_law_connector/connector_contracts.py  surface contracts
global_law_connector/prompts/  global_law_connector/skills/  global_law_connector/ontology/
specs/global-law-connector/               this bundle
tests/                                    proving tests (planned; the owning change adds them)
```

## Phase 0: Research

No unknowns. Each row names the code it touches. The owner decisions are recorded above; the deploy host and volume are re-measured at deploy time.

## Phase 1: Design

- **Owner:** this connector owns the proxy: the child session, the mount, scoping, the queue, the provenance pass-through and the declared content. Upstream owns its own server behavior; arbora owns fleet admission; the operator's ingress owns authentication.
- **Cohesion:** one file owns the child session and the mount (`api_client.py`); one owns the queue (`governor.py`); one declares the sources and the surface contracts; deploy config owns the pin and the scope list.
- **Dependency direction:** the connector depends on the SDK only. It never imports the knowledge engine and never calls an external service on the request path.
- **Interface depth:** one mounted tool per upstream operation hides the child session, the queue and the pin from every caller.
- **Special cases:** partial answers and record-limit notes pass through unchanged; a diverged pin refuses fast-forward-only; the child-death path reopens the session before the health probe passes.
- **State:** no per-request state. The child session and the queue are the connector's only runtime state; the clone on the volume is the data state.
- **Environment:** `GLOBAL_LAW_CLONE_PATH` (required), `GLOBAL_LAW_JURISDICTIONS`, `GLOBAL_LAW_TIMEOUT_S`, `GLOBAL_LAW_MAX_QUEUE`, `GLOBAL_LAW_MIN_INTERVAL_S`, optional `GLOBAL_LAW_AUDIT_DIR` and `GLOBAL_LAW_PYTHON`; no credentials anywhere.

### Architecture

`global_law_connector/api_client.py` opens the stdio child (`python3 <clone>/tools/mcp_server.py`) through the SDK MCP transport, mounts the child's `tools/list` 1:1 onto the served surface, and passes answers through unedited. `global_law_connector/governor.py` (planned; the owning change adds it) serializes calls with a bounded queue and refuses honestly past depth. The SDK serves streamable-http; JWT and remote policy bind at the operator's ingress.

### Interfaces

Entry point `scion_sdk.connector`: `global-law-connector = "global_law_connector:connector"`. Script: `global-law-connector = "scion_sdk.cli:serve"`.

## Phase 2: Task approach

`tasks.md` holds one task line per row, producer first. Rows land in slice order: the runtime and the mount first, then scoping and governance, then content and the design-gated ontology.

## Complexity Tracking

None. The constitution check passed.

## Build contract

The repository pre-commit hooks apply: the hygiene hooks, ruff, `connector-standard` and `secrets` on changed files; `spec` and `tests-fast` before push. Each row names its proving test. No suppression and no duplicate implementation. Code lands only for a row whose spec is in this bundle; state is computed and never written.

## Production caller chain

MCP tool call → `global_law_connector/api_client.py` (queue admission in `global_law_connector/governor.py`, planned) → stdio child session → upstream `tools/mcp_server.py` → answer with citation fields, record-limit notes and paging state → served answer unchanged.

## Cross-repo seams

n/a: this slice lands no cross-repo seam. The deployment seams (container image, compose stack, workspace-manifest registration, fleet onboarding) belong to the deployment slice; row `CONN-GLOBAL-LAW-CONNECTOR-R008` owns them.
