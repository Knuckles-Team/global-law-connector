#!/usr/bin/env python3
"""Standalone serving smoke (the R001 gate).

Starts the unmodified upstream tools/mcp_server.py from a provisioned clone as
a stdio child, speaks newline-delimited JSON-RPC (the initialize handshake,
then tools/list and one tools/call), and prints what the server answered.

Run it with the container's network detached (docker run --network none ...):
the request path must need no egress, and a smoke that only passes with network
access is not a pass. Provisioning (deploy/provision.sh) is the operator-action
egress window; this script itself opens no network connection of its own.

Env knobs:
  GLOBAL_LAW_CLONE_PATH     the provisioned clone (default /var/lib/global-law)
  GLOBAL_LAW_JURISDICTIONS  passed to the child when set (the child's own scope)
  GLOBAL_LAW_SMOKE_EXPECT   comma-separated substrings the answer must hold
                            (default "united-states")
  GLOBAL_LAW_SMOKE_TIMEOUT_S  per-step timeout in seconds (default 300; the
                            first answer reads the whole timeline and can take
                            minutes on a full checkout)
"""

from __future__ import annotations

import json
import os
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path

CLONE = Path(os.environ.get("GLOBAL_LAW_CLONE_PATH", "/var/lib/global-law"))
SERVER = CLONE / "tools" / "mcp_server.py"
TIMEOUT_S = float(os.environ.get("GLOBAL_LAW_SMOKE_TIMEOUT_S", "300"))
EXPECT = tuple(
    s
    for s in os.environ.get("GLOBAL_LAW_SMOKE_EXPECT", "united-states").split(",")
    if s
)


def fail(message: str) -> None:
    print(f"smoke: FAIL — {message}", file=sys.stderr)
    raise SystemExit(1)


def main() -> None:
    if not SERVER.is_file():
        fail(f"{SERVER} is absent; provision the clone first (deploy/provision.sh)")
    proc = subprocess.Popen(
        [sys.executable, str(SERVER)],
        cwd=CLONE,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
    )
    out: queue.Queue = queue.Queue()
    err: queue.Queue = queue.Queue()

    def pump(stream, dest):
        try:
            for line in stream:
                dest.put(line)
        finally:
            dest.put(None)

    threading.Thread(target=pump, args=(proc.stdout, out), daemon=True).start()
    threading.Thread(target=pump, args=(proc.stderr, err), daemon=True).start()

    def send(payload: dict) -> None:
        proc.stdin.write(json.dumps(payload) + "\n")
        proc.stdin.flush()

    def recv(want_id: int) -> dict:
        deadline = time.monotonic() + TIMEOUT_S
        while True:
            remain = deadline - time.monotonic()
            if remain <= 0:
                fail(f"no reply {TIMEOUT_S:g}s after request {want_id}")
            try:
                line = out.get(timeout=remain)
            except queue.Empty:
                fail(f"no reply {TIMEOUT_S:g}s after request {want_id}")
            if line is None:
                drained = []
                while not err.empty() and len(drained) < 40:
                    drained.append(err.get_nowait())
                fail("the server closed its stdout; stderr tail:\n" + "".join(drained))
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                continue
            if msg.get("id") == want_id:
                return msg

    send(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {
                    "name": "global-law-connector-smoke",
                    "version": "0.1.0",
                },
            },
        }
    )
    hello = recv(1)
    if "result" not in hello:
        fail(f"initialize refused: {hello}")
    info = hello["result"].get("serverInfo", {})
    send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    listed = recv(2)
    tools = listed.get("result", {}).get("tools", [])
    if not tools:
        fail("tools/list answered no tools")

    send(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "list_jurisdictions", "arguments": {}},
        }
    )
    called = recv(3)
    result = called.get("result")
    if result is None or result.get("isError"):
        fail(f"list_jurisdictions did not answer: {called}")
    text = "\n".join(
        part.get("text", "")
        for part in result.get("content", [])
        if isinstance(part, dict)
    )
    if not text.strip():
        fail("list_jurisdictions answered empty content")
    for needle in EXPECT:
        if needle not in text:
            fail(f"the answer does not mention {needle!r}; is the scope right?")

    print(
        f"smoke: PASS — upstream {info.get('name')} {info.get('version')} "
        f"answered list_jurisdictions over stdio; {len(tools)} tools declared"
    )
    print(
        "smoke: declared tools: " + ", ".join(sorted(t.get("name", "?") for t in tools))
    )
    print("smoke: answer excerpt: " + text[:600].replace("\n", " "))
    proc.stdin.close()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()


if __name__ == "__main__":
    main()
