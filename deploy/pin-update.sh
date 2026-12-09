#!/bin/sh
# Pin update — the operator-action window (the request path stays egress-free):
# verify gate, then a fast-forward-only pull (the tree grows forward-only by
# design; a diverged state is an upstream anomaly — stop and investigate), then
# the corpus pins move to what the new tree records, then the verify gate again.
# Any failure rolls back to the prior consistent pin. The running server
# re-reads HEAD within two seconds: no restart, no downtime.
set -eu
CLONE="${GLOBAL_LAW_CLONE_PATH:-/var/lib/global-law}"
STATE="$CLONE/.served-pin"
DIR=$(dirname "$0")

PREV=$(git -C "$CLONE" rev-parse HEAD)
if [ -f "$STATE" ]; then
    PREV=$(cat "$STATE")
fi

sh "$DIR/disk-guard.sh" pre

update() {
    cd "$CLONE" || return 1
    python3 tools/verify.py || return 1
    git pull --ff-only || return 1
    # Only the initialized corpora move — a bare `--init` would try to fetch
    # the whole tree (the index names every corpus, served or not).
    git submodule update --quiet || return 1
    git submodule foreach --quiet 'git commit-graph write --reachable --changed-paths' || return 1
    python3 tools/verify.py || return 1
}

rollback() {
    echo "pin-update: update failed — rolling back to $PREV" >&2
    git -C "$CLONE" checkout --quiet "$PREV" 2>/dev/null \
        || {
            git -C "$CLONE" fetch --depth 1 origin "$PREV" \
                && git -C "$CLONE" checkout --quiet FETCH_HEAD
        }
    git -C "$CLONE" submodule update --quiet || true
    python3 tools/verify.py >&2 \
        || echo "pin-update: rollback verify FAILED — operator action needed" >&2
}

if update; then
    git -C "$CLONE" rev-parse HEAD > "$STATE"
    echo "pin-update: ok — served pin $(cat "$STATE"); the running server picks it up within two seconds (no restart)"
else
    rollback
    echo "pin-update: FAILED — rolled back to $PREV; investigate (tools/verify.py --remote names pin problems)" >&2
    exit 1
fi
