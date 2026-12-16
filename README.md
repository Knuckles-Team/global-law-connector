# global-law-connector

![PyPI - Version](https://img.shields.io/pypi/v/global-law-connector)
![PyPI - License](https://img.shields.io/pypi/l/global-law-connector)
![GitHub last commit](https://img.shields.io/github/last-commit/Knuckles-Team/global-law-connector)

> MCP connector for the self-hosted global-law runtime.

**Narrated overview:** [watch the video (about a minute)](https://github.com/Knuckles-Team/global-law-connector/releases/download/video-0.1.0/final.mp4) ·
[poster frame](https://github.com/Knuckles-Team/global-law-connector/releases/download/video-0.1.0/poster.png)

## Overview

The connector is built to serve the read-only tool surface of a self-hosted `global-law` clone. One container holds the connector, the unmodified upstream MCP server as a supervised stdio child, git and Python, and the pinned clone lives on a mounted volume. The connector serves streamable-http behind operator-supplied authenticated ingress. The request path makes no external calls, and the connector keeps no credentials.

The served surface answers research questions over public legal texts. It is a research aid, not legal advice. Read the official text.

The connector mounts the child's declared tool set one to one: names, input
schemas and the `additionalProperties:false` caps ride verbatim, every tool
carries the read-only effect contract, and every answer — citations, caveats,
paging state and the served tree commit — passes through unedited. A recorded
snapshot of the upstream tool list keeps the mount honest at pin upgrades.

## Tools

The connector serves the upstream's declared tool set, mounted one to one from
the running child's tool list; every tool is read-only. The table names the
tools the pinned upstream declares; the served set equals it one to one.

| Tool | What it does |
|---|---|
| `list_jurisdictions` | List every jurisdiction and body of law the tree holds, with how far each record reaches. |
| `find_provision` | Find the file path of a provision by its number and jurisdiction. |
| `read_law` | The text of a provision as it was in force on a date, with its history and the limits of the record. |
| `world_on_date` | What every jurisdiction in the tree looked like on one date. |
| `who_wrote` | Which law wrote each word of a provision as it stood on a date. |
| `compare_dates` | How a provision changed between two dates, with a word-level diff. |
| `provision_history` | Every law that changed a provision, oldest first, with its dates. |
| `laws_between` | Every law that took effect between two dates, across all or one jurisdiction. |
| `upcoming_changes` | The laws already published and recorded that take effect after today. |
| `search_law` | Search the text of all the law in force on a date, in the law's own language. |
| `changes_between` | Every provision whose text differs between two dates. |
| `list_provisions` | Browse a corpus: the provision files under a corpus or folder, with headings. |
| `search_changes` | Search the record of changes rather than the text of the law. |
| `resolve_citations` | Resolve every citation in a piece of text to its provision, with its state on a date. |
| `what_else_changes` | Which provisions rely on, cite or use the definitions of this one. |
| `phrase_history` | When words came into the law and when they left it. |
| `case_check` | A provision for one case. |
| `law_details` | The full record of a law's change: its commit message and what it did to each provision. |

Resources served beside the tools: `connector://status`, `connector://resources`, `connector://release`, the ontology and contract resources, and the skills `global-law-connector-operations` and `global-law-connector-development`.

## Data sources

The connector declares two metadata sources in `global_law_connector/connector_sources.py`: the jurisdiction registry (`jurisdictions`, from `list_jurisdictions`) and the change ledger (`changes`, from `laws_between`). Ingestion is metadata-and-citation only; statute text needs a per-corpus license review before any text lands in the graph. The corpora themselves are the pinned clone on the volume, and the connector ships no law text.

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
