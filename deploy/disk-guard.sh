#!/bin/sh
# Disk-budget guard: the volume must hold the projected corpus set with
# headroom — free space >= projected corpora x 1.5 + projected index + cache
# headroom. The caches are the upstream heading-index files, which write into
# the tree. Every number is a deploy-config knob; re-measure at deploy time
# (the inventory's own rule: every figure is dated).
set -eu
LABEL="${1:-check}"
TARGET="${GLOBAL_LAW_DATA_DIR:-${GLOBAL_LAW_CLONE_PATH:-/var/lib/global-law}}"
CORPUS_GB="${GLOBAL_LAW_PROJECTED_CORPUS_GB:-0.8}"
INDEX_GB="${GLOBAL_LAW_PROJECTED_INDEX_GB:-1.5}"
CACHE_GB="${GLOBAL_LAW_CACHE_HEADROOM_GB:-5}"

if [ ! -d "$TARGET" ]; then
    echo "disk-guard ($LABEL): $TARGET is absent; create the volume mount first" >&2
    exit 1
fi
FREE_GB=$(df -BG -P "$TARGET" | awk 'NR==2 { gsub(/G/, "", $4); print $4 }')
python3 - "$LABEL" "$TARGET" "$FREE_GB" "$CORPUS_GB" "$INDEX_GB" "$CACHE_GB" <<'PY'
import math
import sys

label, target, free, corpus, index, cache = sys.argv[1:7]
free_gb = int(free)
required_gb = math.ceil(float(corpus) * 1.5 + float(index) + float(cache))
print(
    f"disk-guard ({label}): {target} free {free_gb} G; required {required_gb} G "
    f"(projected corpora {corpus} G x 1.5 + projected index {index} G "
    f"+ cache headroom {cache} G)"
)
if free_gb < required_gb:
    sys.exit(
        f"disk-guard ({label}): refusing — free {free_gb} G < required {required_gb} G; "
        "free space or shrink the projected set before provisioning or updating"
    )
PY
