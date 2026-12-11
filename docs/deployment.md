# Deployment

The self-hosted deployment of the global-law connector: one container, one
writable volume, one egress window. The serving path never leaves the
container; provisioning and pin updates are operator-action windows. The served
surface is a research aid, not legal advice; read the official text.

## Shape

One container serves the stack: the serving plane over streamable-http on port
8000, the unmodified upstream MCP server (`tools/mcp_server.py`, a declared
dependency) as a stdio child, git and Python. The pinned clone of the upstream
tree lives on a **writable** volume: git operations and the upstream
heading-index caches (`headings-v2-*.json`) write into the tree; serving itself
is read-only-by-nature.

The container contract lives in [`pyproject.toml`](../pyproject.toml)
(`[tool.pipelines.container]`): the published wheel plus git, a fixed non-root
uid, the clone volume as typed state, and the serving-plane defaults.
`connector-render` renders `docker/Dockerfile` and the compose files from that
table **at build time** — nothing under `docker/` is committed, and a committed
rendering would be a second source of truth (the connector-files gate enforces
it). The filled deploy values (image reference, volume path, issuer, policy
endpoint, placement, the internal DNS name at the ingress) live in the delivery
record, not in this repository; [`.env.example`](../.env.example) lists the
operator values the rendered stack needs.

## Host and volume

The deploy host and volume path are recorded in the private delivery record;
re-measure the disk at deploy time (every inventory figure is dated). Two
volume models, both documented by the stack:

- **Named volume** (the rendered stack's default, `global-law-data`): the image
  pre-creates the volume target owned by the runtime uid, so a fresh volume is
  writable by the non-root container out of the box.
- **Bind mount** (the GitOps shape): create the host directory and chown it to
  the container uid before the first start — a bind mount keeps host ownership:

```sh
install -d -o 65532 -g 65532 -m 750 <volume path>   # the bind source
df -h <volume path>                                  # re-measure; see the budget below
```

## Disk budget

`deploy/disk-guard.sh` refuses to provision or update when the volume free
space is short of the budget:

```
free >= projected corpus set x 1.5 + projected index + cache headroom
```

Defaults: projected corpora 0.8 G (the first set below), projected index 1.5 G,
cache headroom 5 G — every number is an env knob (see `.env.example`). The
guard runs before provisioning, before every pin update, and on a daily timer.

## Provisioning — the one egress window

Provisioning is an explicit operator step (the served image holds no scripts of
its own; the helper runs the repository's `deploy/` scripts against the volume,
bind-mounted read-only):

```sh
docker run --rm \
  -v <volume path>:/var/lib/global-law \
  -v <checkout>/deploy:/deploy:ro \
  -e GLOBAL_LAW_CLONE_PATH=/var/lib/global-law \
  --entrypoint sh <image reference> /deploy/provision.sh
```

`deploy/provision.sh` runs, in order:

1. the disk-budget guard;
2. the index repo, depth-1 (its pins move forward-only by design);
3. the first corpus set through the upstream `tools/countries.py add`;
4. a deepen guard: a corpus repo is never shallow — its served dates come from
   its whole history;
5. `git commit-graph write --reachable --changed-paths` per corpus;
6. `tools/verify.py` gates; the served pin is recorded in `.served-pin`.

It is idempotent: run it again any time to finish an interrupted provisioning
or to add corpora (`GLOBAL_LAW_FIRST_SET`). Never run a bare
`git submodule update --init` on the index clone: the tree names every corpus,
and `--init` fetches them all. Provisioning goes through the upstream
`tools/countries.py add <paths>` (path-scoped by design).

## First corpus set

The owner-chosen first set, all legislation, no case law (≈0.80 G total):

| Corpus | Record | Size | Terms |
|---|---|---|---|
| `united-states/federal/usc` | in force | ≈0.29 G | US government works — public domain |
| `united-states/texas/acts` | in force | ≈0.30 G | US government works — public domain |
| `united-states/delaware/acts` | current text | ≈0.06 G | US government works — public domain |
| `united-states/wyoming/acts` | as enacted | ≈0.05 G | US government works — public domain |
| `united-states/nevada/acts` | in force | ≈0.10 G | US government works — public domain |

The upstream tree (index, manifest, tools) is dedicated to the public domain
(CC0 1.0). Each corpus repository carries its own LICENSE and SOURCES terms;
record every add's terms here or in the delivery record as corpora are added.
The connector ships no law text: the clone is runtime data on the volume.

## Serving

Start the rendered stack (the build-time compose artifact) with the operator
env filled from [`.env.example`](../.env.example), or the delivery record's
GitOps stack — one service, streamable-http on 8000, JWT auth at the operator's
ingress, remote policy at our edge, the exact allowed hosts the SDK requires of
an exposed listener, read-only rootfs except the volume, all capabilities
dropped, no new privileges, a healthcheck on the served port and log rotation.
Until the package's first release the image comes from the private image lane
(the delivery record holds the wiring); after it, the rendered wheel-install
image.

## Standalone smoke (the R001 gate)

The smoke starts the unmodified upstream server from the provisioned clone,
speaks newline-delimited JSON-RPC over its stdio, calls `list_jurisdictions`
and prints the answer. Run it with the network detached — a smoke that only
passes with network access is not a pass:

```sh
docker run --rm --network none \
  -v <volume path>:/var/lib/global-law \
  -v <checkout>/deploy:/deploy:ro \
  -e GLOBAL_LAW_CLONE_PATH=/var/lib/global-law \
  --entrypoint python3 <image reference> /deploy/smoke.py
```

Expect `smoke: PASS` with the declared tool list and an answer excerpt. The
bound tests in `tests/test_deployment.py` run the same smoke when
`GLOBAL_LAW_SMOKE_CLONE` (and, for the network-detached proof,
`GLOBAL_LAW_SMOKE_IMAGE`) point at the deploy fixtures; elsewhere they skip
honestly.

## Pin update

The running server re-reads HEAD within two seconds — updates need **no
restart**. The path (`deploy/pin-update.sh`, run in the same helper shape as
provisioning):

1. disk-budget guard;
2. `tools/verify.py` (the gate before);
3. `git pull --ff-only` on the index — a diverged state is an upstream
   anomaly: stop and investigate (`tools/verify.py --remote` names pin
   problems); rewritten corpus repositories are held at their last pin, never
   followed;
4. `git submodule update` moves the **initialized** corpora to the pins the new
   tree records (never a bare `--init`: the index names every corpus in the
   tree, and `--init` would try to fetch the whole — served or not), then
   commit graphs are refreshed;
5. `tools/verify.py` again (the gate after); the served pin is recorded.

**Tool-surface review:** the served surface is the pinned declaration of the
upstream tool set (`global_law_connector/pinned/upstream-tools-list.json`);
the running child is held against it at spawn and a drifted tool set fails
closed. A pin move that changes the surface must re-record the declaration
from the unmodified upstream server and pass the parity suite before the new
pin is served.

**Rollback:** any failure checks the prior consistent pin back out (`.served-pin`
holds it; a shallow index re-fetches the pin by SHA), updates the submodules and
verifies. A rollback is a deliberate detach from the forward-only tree —
document it when it happens.

### Timer

Twice daily, off peak, plus a daily disk-budget check: install
`deploy/timers/timer-exec.sh` as `/usr/local/libexec/global-law-timer-exec.sh`
(on the host that runs the stack), write the timer's environment file
(`GLOBAL_LAW_IMAGE`, `GLOBAL_LAW_DATA_DIR`, `GLOBAL_LAW_DEPLOY_DIR` — the
checkout whose `deploy/` scripts run) and the units:

```sh
install -m 755 deploy/timers/timer-exec.sh /usr/local/libexec/global-law-timer-exec.sh
install -m 644 deploy/timers/global-law-pin-update.{service,timer} \
             deploy/timers/global-law-disk-guard.{service,timer} /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now global-law-pin-update.timer global-law-disk-guard.timer
```

The wrapper runs the script in a helper container against the volume; it needs
no running container and makes no network calls of its own.
