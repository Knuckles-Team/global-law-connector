# CONN-GLOBAL-LAW-CONNECTOR — Research

Governing spec: [spec.md](spec.md). Plan: [plan.md](plan.md).

## Grounding

- Entry point: `global_law_connector/__init__.py:8` declares the SDK `Connector` over `Api` and `get_client`.
- Caller: the four served scaffold tools call `global_law_connector/api_client.py:16`, `:20`, `:24` and `:28` on the class at line 10.
- Client factory: `global_law_connector/auth.py:10` declares a base-URL variable and a bearer token, and `:18` returns the client.
- Source declaration: `global_law_connector/connector_sources.py:7` holds the one scaffold `source_meta` entry.
- Contract: `global_law_connector/connector_contracts.py:16` declares `CONTRACTS`, `:61` declares `LINKS`, `:85` declares `LOCATIONS` and `:94` declares `ROLES`.
- Declared refusal: `global_law_connector/connector_contracts.py:24` names `NOT_FOUND` for the scaffold read step.
- Data store: the pinned clone on the volume declared at `pyproject.toml:45`; the connector holds no database.
- Container contract: `pyproject.toml:39` opens the served-image table, with `git` at line 42 and the environment defaults at line 55.
- Operator tooling: `deploy/provision.sh:25` (depth-one clone), `deploy/provision.sh:36` (first corpus set), `deploy/pin-update.sh:23` (fast-forward pull) and `deploy/disk-guard.sh:33` (budget refusal).
- Smoke: `deploy/smoke.py:132` calls `list_jurisdictions` on the child over stdio.
- Timer: `deploy/timers/global-law-pin-update.timer:5` and `:6` set the two off-peak runs.
- Tests: `tests/test_deployment.py:54`, `:105`, `:124` and `:181` bind R001, R007 and R008, and `tests/test_api_client.py:8` covers the scaffold client.
- Runbook: `docs/deployment.md:1` covers volume, provisioning, smoke, pin update and rollback.
- Existing rows: `CONN-GLOBAL-LAW-CONNECTOR-R001` to `CONN-GLOBAL-LAW-CONNECTOR-R011` in [requirements.md](requirements.md).

## Assumptions

- A-1: The served surface today is the four scaffold item tools. Status: resolved-by-fact `global_law_connector/api_client.py:10`. Decision: the proxy rows describe the target surface, and the owning change lands them.
- A-2: The upstream child needs git on the host. Status: resolved-by-fact `pyproject.toml:42`. Decision: the image carries git.
- A-3: The clone is typed state on a volume. Status: resolved-by-fact `pyproject.toml:45`. Decision: provisioning writes only to that volume.
- A-4: A pin update moves fast-forward only. Status: resolved-by-fact `deploy/pin-update.sh:23`. Decision: R007 states that rule.
- A-5: The target request path makes no external call. Status: decided D-4. Decision: operator windows carry all egress; `tests/test_deployment.py:124` proves only that the smoke source opens no connection, and the scaffold client calls an HTTP base URL until the proxy slice lands.
- A-6: A planned refusal declares no code yet. Status: decided D-2. Decision: the rows list `Refuses: none.` until the owning change declares a code.
- A-7: The first corpus set is the US federal code plus four state acts. Status: resolved-by-fact `tests/test_deployment.py:63`. Decision: R004 scopes the served corpora by an allow-list.

## Gap sweep

- crud: `CONN-GLOBAL-LAW-CONNECTOR-R003`
- consumers: `CONN-GLOBAL-LAW-CONNECTOR-R008`
- config: `CONN-GLOBAL-LAW-CONNECTOR-R004`
- docs: `CONN-GLOBAL-LAW-CONNECTOR-R009`
- observability: n/a: the SDK serve path owns trace events and metrics for every tool
- security-privacy: `CONN-GLOBAL-LAW-CONNECTOR-R006`
- performance: `CONN-GLOBAL-LAW-CONNECTOR-R005`
- deploy: `CONN-GLOBAL-LAW-CONNECTOR-R008`
- non-goals: n/a: spec.md Scope names upstream behavior, fleet admission, edge authentication and engine storage as out of scope

## Contradictions

- same-repo: C-1 and C-2 below; no other conflict among the eleven rows
- cross-repo-index: none found with `pipelines-hook spec-id-index`; this connector cites no cross-repository row
- constitution: none found; plan.md records the constitution check as passed
- ecosystem-boundaries: none found; the connector owns the proxy and the content, and the engine owns storage and query
- C-1: R001 says the connector keeps no credentials, and the scaffold client declares a bearer token at `global_law_connector/auth.py:10`. Resolution: decided D-1.
- C-2: R003 says every served tool is read-only, and the scaffold serves create, update and delete tools. Resolution: decided D-1.
- C-3: spec.md, plan.md and the quickstart described the child session, the mount and streamable-http serving in the present tense, and `global_law_connector/api_client.py:10` is the scaffold. Resolution: decided D-4.
- C-4: R001, R007 and R008 labeled their landed deployment tests and scripts as planned, and the plan said no code landed and that `docker/` and `compose.yml` are committed. Resolution: resolved `tests/test_deployment.py:181` and `pyproject.toml:39`.

## Decisions

- D-1: The scaffold surface and its bearer settings stay until the proxy slice replaces them under R002. R001 and R003 bind the target state.
- D-2: The queue refusal and the diverged-pin refusal declare no contract code yet. The owning change declares each code with its test.
- D-4: The spec states the implemented and the planned parts apart (spec.md Implementation state). Every row that names the child session, the mount, the governor or the registration binds the target state, and its tests stay planned under D-3.
- D-3: The planned tests named in the rows stay planned. The matrix cites rows and not tests.

## Alternatives

- Fork the upstream server and embed it in the connector. Rejected: the connector runs the unmodified upstream so a pin move never needs a merge.
- Query the corpus hosts at request time. Rejected: the request path stays free of external calls.
- Serve one tool with an `action` argument. Rejected: the platform serves one tool per operation.
- Ingest statute text into the graph in the first slice. Rejected: R004 requires a per-corpus license review first.
- Restart the server on each pin move. Rejected: the upstream re-reads HEAD within two seconds, so R007 needs no restart.

## Review

Author: connector author agent
Reviewer: independent reviewer agent
- R-1: The scaffold tools write items and use a bearer token, which conflicts with R001 and R003. Closed by: decided D-1
- R-2: The queue and pin refusals have no declared code. Closed by: decided D-2
- R-3: Most rows name tests that do not exist yet. Closed by: decided D-3
- R-4: Grounding cited `deploy/disk-guard.sh:16`, which is the absent-volume exit; the budget refusal is at line 33. Closed by: `CONN-GLOBAL-LAW-CONNECTOR-R008`
- R-5: A-5 claimed the request path makes no external call as a fact; the landed test checks the smoke source only and the scaffold client calls an HTTP base URL. Closed by: decided D-4
- R-6: The plan listed `GLOBAL_LAW_AUDIT_DIR` and `GLOBAL_LAW_PYTHON`, which no code, compose default or env example defines, and said `docker/` and `compose.yml` are committed. Closed by: `CONN-GLOBAL-LAW-CONNECTOR-R008`
- R-7: R001, R007 and R008 marked landed tests and scripts as planned and named no landed test for R007 and R008. Closed by: `CONN-GLOBAL-LAW-CONNECTOR-R007`
- R-8: The present-tense descriptions of the proxy, the child session and the serving in spec.md, plan.md and the quickstart outrun the scaffold code. Closed by: decided D-4
- The hosting rule and the digest reference implementation are owned in pipelines (PIPE-PAGES-R071): CONN-GLOBAL-LAW-CONNECTOR-R013 and CONN-GLOBAL-LAW-CONNECTOR-R014 consume them by reference; this connector commits the scene sources, the digest record and the README embed.
