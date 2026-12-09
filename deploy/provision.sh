#!/bin/sh
# Provision the pinned clone — the deployment's one egress window (R001):
#   1. the disk-budget guard before anything heavy lands
#   2. the index repo, depth-1 (pins move forward-only by design)
#   3. the first corpus set through the upstream tools/countries.py add
#   4. corpus repos keep their full history — their dates are read from the
#      whole history, so deepen any repo the shallow boundary reached
#   5. commit graphs per corpus (provision-history speed, upstream's own tip)
#   6. tools/verify.py gates, then record the served pin
# Re-run it any time: every step is idempotent and the guard re-measures.
set -eu
CLONE="${GLOBAL_LAW_CLONE_PATH:-/var/lib/global-law}"
UPSTREAM="${GLOBAL_LAW_UPSTREAM_URL:-https://github.com/lexifina/global-law}"
FIRST_SET="${GLOBAL_LAW_FIRST_SET:-united-states/federal/usc united-states/texas/acts united-states/delaware/acts united-states/wyoming/acts united-states/nevada/acts}"
PIN="${GLOBAL_LAW_PIN:-}"
DIR=$(dirname "$0")

sh "$DIR/disk-guard.sh" pre

if [ ! -d "$CLONE/.git" ]; then
    if [ -d "$CLONE" ] && [ -n "$(ls -A "$CLONE" 2>/dev/null)" ]; then
        echo "provision: $CLONE exists and holds files but is not a clone; refusing to touch it" >&2
        exit 1
    fi
    git clone --depth 1 "$UPSTREAM" "$CLONE"
fi
if [ -n "$PIN" ]; then
    git -C "$CLONE" fetch --depth 1 origin "$PIN"
    git -C "$CLONE" checkout --detach FETCH_HEAD
fi

cd "$CLONE"
# Operator-action egress: the first corpus set is fetched from upstream, one
# corpus at a time (upstream's own loop; a failure is per-corpus, not fatal).
# shellcheck disable=SC2086
python3 tools/countries.py add $FIRST_SET

# A country repo is never shallow: the served dates come from its whole
# history. Deepen whatever the clone boundary reached.
for corpus in $FIRST_SET; do
    [ -d "$corpus" ] || continue
    gitdir=$(git -C "$corpus" rev-parse --absolute-git-dir)
    if [ -f "$gitdir/shallow" ]; then
        git -C "$corpus" fetch --unshallow --quiet
    fi
done

# Upstream's recommended commit graphs: provision history about three times
# faster; writes only git's own index under .git, never the law files.
git submodule foreach --quiet 'git commit-graph write --reachable --changed-paths'

python3 tools/verify.py

git -C "$CLONE" rev-parse HEAD > "$CLONE/.served-pin"
sh "$DIR/disk-guard.sh" post
echo "provision: clone ready at $CLONE (served pin $(cat "$CLONE/.served-pin")); a running server sees corpus changes within a few seconds"
