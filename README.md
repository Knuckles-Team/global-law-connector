# global-law-connector

![PyPI - Version](https://img.shields.io/pypi/v/global-law-connector)
![PyPI - License](https://img.shields.io/pypi/l/global-law-connector)
![GitHub last commit](https://img.shields.io/github/last-commit/Knuckles-Team/global-law-connector)

> MCP connector for the self-hosted global-law runtime.

## Overview

The connector is built to serve the read-only tool surface of a self-hosted `global-law` clone. One container holds the connector, the unmodified upstream MCP server as a supervised stdio child, git and Python, and the pinned clone lives on a mounted volume. The connector serves streamable-http behind operator-supplied authenticated ingress. The request path makes no external calls, and the connector keeps no credentials.

The served surface answers research questions over public legal texts. It is a research aid, not legal advice. Read the official text.

The deployment slice has landed: the container contract, the provisioning and pin-update tooling, the smoke and the runbook. The proxy slice is not landed yet. Until it is, the serving plane still serves the scaffolded declared surface listed below, and the 1:1 mount of the upstream tool set is the target of the rows `CONN-GLOBAL-LAW-CONNECTOR-R002` and `CONN-GLOBAL-LAW-CONNECTOR-R003`.

## Tools

The SDK serves one tool per `Api` method of `global_law_connector/api_client.py`, named `global_law_connector_<method>`. The table is generated from the served tool list and shows the scaffold surface that the proxy slice replaces.

| Tool | What it does |
|---|---|
| `global_law_connector_create_item` | POST /items: create an item. |
| `global_law_connector_delete_item` | DELETE /items/{item_id}: delete an item by id. |
| `global_law_connector_get_item` | GET /items/{item_id}: read one item by id. |
| `global_law_connector_update_item` | PUT /items/{item_id}: replace an item by id. |

Resources served beside the tools: `connector://status`, `connector://resources`, `connector://release`, the ontology and contract resources, and the skills `global-law-connector-operations` and `global-law-connector-development`.

## Data sources

The connector declares one scaffold source, `global_law_connector_items`, in `global_law_connector/connector_sources.py`. The corpora themselves are the pinned clone on the volume, and the connector ships no law text.

## Installation

```bash
pip install global-law-connector
global-law-connector --transport stdio
```

The served image is a contract, not a committed file. [`pyproject.toml`](pyproject.toml) declares it under `[tool.pipelines.container]`: the published wheel plus git, a fixed non-root uid, the clone volume as typed state and the serving-plane defaults. `connector-render` renders the Dockerfile and compose at build time. [`deploy/`](deploy/) holds the operator tooling: the provision, pin-update, disk-budget-guard and standalone-smoke scripts and the timer units. The runbook is [`docs/deployment.md`](docs/deployment.md). Provisioning and pin updates are the operator-action egress windows, and the request path makes no external calls.

## Configuration

Environment only, and no credentials in the deployment. [`.env.example`](.env.example) lists the operator values.

| Variable | Kind |
|---|---|
| `GLOBAL_LAW_CLONE_PATH` | Deploy value (required; the pinned clone the child serves) |
| `GLOBAL_LAW_JURISDICTIONS` | Deploy value (jurisdiction allow-list passed to the child) |
| `GLOBAL_LAW_TIMEOUT_S` | Deploy value (per-call timeout, default 100) |
| `GLOBAL_LAW_MAX_QUEUE` | Deploy value (bounded pending calls, default 64) |
| `GLOBAL_LAW_MIN_INTERVAL_S` | Deploy value (request pacing, default 0) |
| `GLOBAL_LAW_AUDIT_DIR` | Deploy value (optional upstream audit directory) |
| `GLOBAL_LAW_PYTHON` | Deploy value (launcher override for the child) |
| `GLOBAL_LAW_CONNECTOR_BASE_URL` | Endpoint (scaffold client only) |
| `GLOBAL_LAW_CONNECTOR_TOKEN` | Credential (scaffold client only) |

Transport, auth, TLS profile, retries and credential rotation are SDK components. See the scion-sdk documentation for the inherited `SCION_*` and `MCP_*` variables.

## Specifications

Spec-first delivery: every behavior is a row in [specs/global-law-connector/](specs/global-law-connector/spec.md) with a bound test, and [specs/README.md](specs/README.md) indexes the specs. No code ships for a row before its spec. Status is computed, never written.

## Development

```bash
uv sync --all-extras
uv run pytest -q -p no:cacheprovider
uvx pre-commit run --all-files
```

`AGENTS.md` holds the contributor guidance, the spec-driven flow and the release steps.

## License

MIT. See [LICENSE](LICENSE).
