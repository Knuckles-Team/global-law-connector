# global-law-connector

MCP connector for the self-hosted `global-law` runtime. One container holds the
connector, the unmodified upstream MCP server as a supervised stdio child, git and
Python; the pinned clone lives on a mounted volume. The connector mounts the child's
declared tool set 1:1 and serves streamable-http behind operator-supplied
authenticated ingress. The request path makes no external calls and the connector
keeps no credentials.

The served surface answers research questions over public legal texts. It is a
research aid, not legal advice; read the official text.

## Install

    pip install global-law-connector
    global-law-connector

## Configuration

Environment only; no credentials anywhere.

| Variable | Meaning |
|---|---|
| `GLOBAL_LAW_CLONE_PATH` | required; the pinned clone the child serves |
| `GLOBAL_LAW_JURISDICTIONS` | jurisdiction allow-list passed to the child |
| `GLOBAL_LAW_TIMEOUT_S` | per-call timeout (default 100) |
| `GLOBAL_LAW_MAX_QUEUE` | bounded pending calls; honest refusal past depth |
| `GLOBAL_LAW_MIN_INTERVAL_S` | request pacing (default 0) |
| `GLOBAL_LAW_AUDIT_DIR` | optional upstream audit directory |
| `GLOBAL_LAW_PYTHON` | launcher override for the child |

## Deployment

The served image is a contract, not a committed file: [`pyproject.toml`](pyproject.toml)
declares it under `[tool.pipelines.container]` (the published wheel plus git, a fixed
non-root uid, the clone volume as typed state, the serving-plane defaults) and
`connector-render` renders the Dockerfile and compose at build time.
[`deploy/`](deploy/) holds the operator tooling — the provision, pin-update,
disk-budget-guard and standalone-smoke scripts and the timer units — and
[`.env.example`](.env.example) lists the operator values. The runbook — volume,
budget, provisioning window, first set, smoke, pin update and rollback — is
[`docs/deployment.md`](docs/deployment.md). Provisioning and pin updates are
the operator-action egress windows; the request path makes no external calls.

## Delivery

Spec-first: see [`specs/global-law-connector/`](specs/global-law-connector/spec.md).
Every requirement row owns its planned proving tests; no code ships for a row before
its spec. MIT licensed.
