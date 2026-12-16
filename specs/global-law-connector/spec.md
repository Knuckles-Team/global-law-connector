# CONN-GLOBAL-LAW-CONNECTOR — Global law connector

Component: Global law connector (read-only proxy over a self-hosted `global-law` runtime)
Part: conn.security.global-law-connector — global-law-connector

Owner: global-law-connector.

## Purpose and user stories

The target connector serves the read-only tool surface of a self-hosted `global-law` clone (see Implementation state for what the code does today). It hosts the unmodified upstream MCP server as a supervised stdio child over a pinned clone, mounts the child's declared tool set 1:1, and serves streamable-http behind operator-supplied authenticated ingress. Answers carry the upstream provenance fields unchanged. The request path makes no external calls and the connector keeps no credentials.

## Why a new spec

The specs of this repository were read; none owns the global-law operations. The search `git grep -in "global law" -- specs` finds only the scaffold placeholder rows this change rewrites. The owner decisions this spec implements are recorded in [plan.md](plan.md).

## Scope and interfaces

In scope: the pinned upstream clone runtime, the 1:1 proxied tool surface, the read-only annotation contract, jurisdiction scoping and the corpus registry, the call governor, provenance pass-through, the pin-update path, deployment and catalog registration, the declared prompts and skills, the ontology layer (design-gated, later slice), and the delivery gates. Out of scope: upstream server behavior (the unmodified upstream owns it), fleet admission and capacity (arbora owns it), edge authentication (the operator's ingress owns it), and the knowledge engine's storage and query (the engine owns it).

## Implementation state

Implemented: the container contract (`pyproject.toml:39`), the operator tooling under `deploy/` (provision, pin update, disk guard, timers, standalone smoke), the runbook, and the bound deployment tests of R001, R007 and R008. The served surface is still the scaffold: `global_law_connector/api_client.py:10` serves four item tools (`get_item`, `create_item`, `update_item`, `delete_item`) over an HTTP base URL with a bearer token (`global_law_connector/auth.py:10`). Planned, with no code yet: the stdio child session and the 1:1 mount (R002), the read-only annotations (R003), the scope list passed by the connector (R004), the governor (R005), provenance pass-through (R006), the manifest registration and onboarding capture (R008, catalog part), the declared prompts, skills and ontology of the target (R009, R010) and the delivery tests (R011). Every scenario below describes the target unless it names a landed test. `research.md` records the contradictions this creates (C-1 to C-4).

## User Scenarios & Testing

### User Story 1 - A researcher reads served statutes with provenance (Priority: P1)

A legal researcher asks for the text of a provision and needs the official source link and the record's own caveats with the answer, so that every statement can be verified against the official text.

**Acceptance Scenarios**:

1. **Given** a served jurisdiction and a query, **When** the researcher calls a search tool, **Then** the answer carries the upstream citation fields and record-limit notes unchanged.
2. **Given** a query over a corpus the deployment does not serve, **When** the researcher calls a search tool, **Then** the answer says nothing was found in the record searched and never claims wider coverage.

### User Story 2 - An operator scopes and bounds the served surface (Priority: P1)

An operator controls which corpora the served surface covers and how busy traffic is bounded, so that one fleet burst cannot stack git work on the host.

**Acceptance Scenarios**:

1. **Given** a jurisdiction allow-list in deploy config, **When** the child is started, **Then** the served corpora follow the allow-list and the served/not-served guidance passes through verbatim.
2. **Given** a queue at its depth bound, **When** a further call arrives, **Then** the call is refused honestly and no call is dropped silently.

### User Story 3 - An operator updates the pin safely (Priority: P1)

An operator moves the clone to a new upstream pin without interrupting the served surface, so that freshness never trades away consistency.

**Acceptance Scenarios**:

1. **Given** a running server, **When** the pin moves fast-forward and the verification gate passes, **Then** the running server picks the change up without a restart.
2. **Given** a diverged history, **When** an update is attempted, **Then** the update is refused fast-forward-only and the divergence is reported.

### User Story 4 - The fleet discovers and governs the connector (Priority: P2)

The fleet registers the served surface at connect and binds governance at its own layers, so that the connector needs no credentials and no external service at runtime.

**Acceptance Scenarios**:

1. **Given** the connector at connect, **When** fleet onboarding captures the declared surface, **Then** one idempotent pass imports every served tool and lease renewal keeps the registration live.
2. **Given** the served surface, **When** a caller invokes any tool, **Then** every tool is annotated read-only and the request path makes no external calls.

### Edge Cases

- The upstream child dies: the session reopens and the health probe (`list_jurisdictions`) decides readiness; the served surface refuses while the child is down.
- A corpus add fetches from the upstream forge: operator-action egress is accepted and recorded; the request path itself stays egress-free.
- Upstream surface drift at a pin move: the recorded-snapshot parity test fails for review before the pin lands.
- A partial answer: upstream's partial-answer floors pass through; the connector never dresses a partial as complete.
- The connector ships no law text: package content carries prompts and skills only, never statute text.

## Assumptions

- The deployment host runs git and Python ≥3.9 and holds a writable volume for the pinned clone and the upstream caches.
- The served corpora are public-domain texts or texts under recorded open-license terms; every corpus add records its license terms.
- The connector answers research questions over public texts; it is a research aid, not legal advice, and every answer points at the official text.
- The fleet layer (arbora admission, edge policy) binds around the connector; the connector keeps no credentials.

## Cross-connector use cases

The onboarding video family follows the fleet's shared video pattern: every connector commits its own narration source and digest record, the explainer-video production skill renders it offline, and the hosting rule owned in pipelines publishes it as a release asset. The competency questions below answer the family's own surface; no cross-connector join enters the source.

### CQ-1 What does the connector video state?

- Join keys: none — the narration source joins no ontology classes; the scene content digest is the family's only identity.
- OWL: none — the family declares no properties and enters no vocabulary; the words are prose, not triples.
- SHACL: none — no shapes are declared; the bound test holds the JSON shape and the sentence ceilings instead.
- UQL: none — no graph queries exist; the surface is the README embed and the release asset.
- Source: `docs/video/script.json` — one sentence per beat; every sentence echoes a beat of this repository's README and the bound test proves the grounding.

### CQ-2 Where does the video publish and who hosts it?

- Join keys: none — publication joins no classes; the release asset URL is the stable identity.
- OWL: none — the hosting rule declares no ontology; it is a publication policy.
- SHACL: none — the release procedure gates the assets, not a graph; the bound test holds the embed vectors.
- UQL: none — no graph queries exist; consumers read the README link.
- Hosting rule: pipelines' video hosting rule (cited in prose above) — the video publishes as a release asset of the dedicated immutable `video-<version>` release; the Pages deploy carries zero video bytes.

### CQ-3 When does the video re-render?

- Join keys: none — the re-render rule keys on the scene content digest alone.
- OWL: none — the digest is a hash of the committed JSON, not an ontology record.
- SHACL: none — the digest check in the bound test is the only shape the record holds.
- UQL: none — no graph queries exist; the suite reads the record directly.
- Digest: the scene content digest recorded in `docs/video/digest.json` is the SHA-256 of the canonical JSON of the two scene sources, hashed in name order.

Cross-repo ID: PIPE-PAGES-R071 (pipelines' video hosting rule — the release-asset publication of CONN-GLOBAL-LAW-CONNECTOR-R014; it resolves against pipelines' main when its hosting PR merges).
