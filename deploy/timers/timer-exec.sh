#!/bin/sh
# Host-side timer wrapper: runs a deploy script in a helper container against
# the clone volume. The image carries the runtime (python + git); the deploy
# scripts come from the operator's checkout of this repository, bind-mounted
# read-only — the served image holds no scripts of its own (the image is
# rendered from the package contract at build time). Install per the runbook
# (docs/deployment.md); the timer units call this by name.
#
# Host-side environment (the timer's environment file):
#   GLOBAL_LAW_IMAGE       the image reference
#   GLOBAL_LAW_DATA_DIR   the clone volume path on the host
#   GLOBAL_LAW_DEPLOY_DIR the checkout whose deploy/ scripts run
set -eu
WHAT="${1:?usage: global-law-timer-exec.sh <script-basename>}"
: "${GLOBAL_LAW_IMAGE:?set GLOBAL_LAW_IMAGE to the image reference}"
: "${GLOBAL_LAW_DATA_DIR:?set GLOBAL_LAW_DATA_DIR to the clone volume path}"
: "${GLOBAL_LAW_DEPLOY_DIR:?set GLOBAL_LAW_DEPLOY_DIR to the checkout path}"
exec docker run --rm \
    -v "$GLOBAL_LAW_DATA_DIR:/var/lib/global-law" \
    -v "$GLOBAL_LAW_DEPLOY_DIR/deploy:/deploy:ro" \
    -e GLOBAL_LAW_CLONE_PATH=/var/lib/global-law \
    --entrypoint sh "$GLOBAL_LAW_IMAGE" "/deploy/$WHAT.sh"
