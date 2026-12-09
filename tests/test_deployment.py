"""Deployment proofs for the served surface (rows R001 and R008).

The stdio smoke and the network-detached proof need a provisioned clone (and,
for the latter, the built image and docker); without those fixtures they skip
honestly and run on the deploy host, where `deploy/smoke.py` is the gate. The
contract and script invariants run everywhere: the container contract the
renderer consumes, the no-committed-rendering rule, the operator env surface,
the provision and update gates, the timer cadence and the disk budget.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

pytestmark = [
    pytest.mark.spec("CONN-GLOBAL-LAW-CONNECTOR-R001"),
    pytest.mark.spec("CONN-GLOBAL-LAW-CONNECTOR-R008"),
]

ROOT = Path(__file__).resolve().parents[1]
PYPROJECT = ROOT / "pyproject.toml"
ENV_EXAMPLE = ROOT / ".env.example"
PROVISION = ROOT / "deploy" / "provision.sh"
PIN_UPDATE = ROOT / "deploy" / "pin-update.sh"
DISK_GUARD = ROOT / "deploy" / "disk-guard.sh"
SMOKE = ROOT / "deploy" / "smoke.py"
TIMER = ROOT / "deploy" / "timers" / "global-law-pin-update.timer"
TIMER_EXEC = ROOT / "deploy" / "timers" / "timer-exec.sh"
RUNBOOK = ROOT / "docs" / "deployment.md"


def _container_table() -> dict:
    with PYPROJECT.open("rb") as handle:
        pyproject = tomllib.load(handle)
    return pyproject["tool"]["pipelines"]["container"]


def _smoke_clone() -> Path | None:
    raw = os.environ.get("GLOBAL_LAW_SMOKE_CLONE", "")
    path = Path(raw) if raw else None
    if path is not None and (path / "tools" / "mcp_server.py").is_file():
        return path
    return None


def test_container_contract_declares_the_served_runtime():
    table = _container_table()
    assert int(table["uid"]) != 0, "the runtime never runs as root"
    assert "git" in table["runtime_apt"], "the upstream child and the windows need git"
    volumes = {entry["target"]: entry["name"] for entry in table["state_volumes"]}
    assert "/var/lib/global-law" in volumes, "the pinned clone is typed state"
    compose_env = "\n".join(table["compose_env"])
    assert "GLOBAL_LAW_CLONE_PATH=/var/lib/global-law" in compose_env
    # The owner-chosen first set: US federal USC plus the TX/DE/WY/NV acts.
    for corpus in (
        "united-states/federal/usc",
        "united-states/texas/acts",
        "united-states/delaware/acts",
        "united-states/wyoming/acts",
        "united-states/nevada/acts",
    ):
        assert corpus in compose_env, f"the first set must carry {corpus}"
    assert table["image_var"] == "GLOBAL_LAW_IMAGE"


def test_no_rendered_container_file_is_committed():
    # connector-render renders these at build time from the contract table; a
    # committed copy is a second source of truth (the connector-files gate
    # enforces the same rule).
    for name in (
        "Dockerfile",
        "debug.Dockerfile",
        "mcp.compose.yml",
        "agent.compose.yml",
    ):
        assert not (ROOT / "docker" / name).exists(), (
            f"docker/{name} must not be committed"
        )


def test_env_example_declares_the_operator_values():
    env = ENV_EXAMPLE.read_text()
    for needle in (
        "GLOBAL_LAW_IMAGE=",
        "AUTH_TYPE=jwt",
        "FASTMCP_SERVER_AUTH_JWT_ISSUER=",
        "MCP_ALLOWED_HOSTS=",
        "EUNOMIA_REMOTE_URL=",
    ):
        assert needle in env, f"the operator env surface must declare {needle!r}"
    # No credentials: the served surface keeps none.
    lowered = env.lower()
    assert "password" not in lowered
    assert "secret" not in lowered


def test_upstream_child_answers_list_jurisdictions():
    clone = _smoke_clone()
    if clone is None:
        pytest.skip(
            "needs a provisioned clone (GLOBAL_LAW_SMOKE_CLONE); "
            "the standalone smoke runs on the deploy volume"
        )
    done = subprocess.run(
        [sys.executable, str(SMOKE)],
        env={**os.environ, "GLOBAL_LAW_CLONE_PATH": str(clone)},
        capture_output=True,
        text=True,
        check=False,
        timeout=900,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    assert "list_jurisdictions" in done.stdout


def test_request_path_makes_no_external_calls():
    # The contract half runs everywhere: the smoke opens no network connection
    # of its own, and egress appears only inside the provision window.
    smoke = SMOKE.read_text()
    assert "import socket" not in smoke
    assert "import urllib" not in smoke
    assert "import http" not in smoke
    provision = PROVISION.read_text()
    assert "git clone" in provision
    assert "countries.py" in provision
    assert "verify.py" in provision
    # The proof half: the same smoke with the container's network detached,
    # the deploy scripts bind-mounted from this checkout.
    clone = _smoke_clone()
    image = os.environ.get("GLOBAL_LAW_SMOKE_IMAGE", "")
    if clone is None or not image or shutil.which("docker") is None:
        pytest.skip(
            "the network-detached proof needs the built image "
            "(GLOBAL_LAW_SMOKE_IMAGE), a provisioned clone and docker"
        )
    done = subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "--network",
            "none",
            "-v",
            f"{clone}:/var/lib/global-law",
            "-v",
            f"{ROOT / 'deploy'}:/deploy:ro",
            "-e",
            "GLOBAL_LAW_CLONE_PATH=/var/lib/global-law",
            "--entrypoint",
            "python3",
            image,
            "/deploy/smoke.py",
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=900,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    assert "PASS" in done.stdout


def test_provision_runs_the_upstream_first_set_gates():
    provision = PROVISION.read_text()
    assert "tools/countries.py add" in provision
    assert "commit-graph write" in provision
    assert "verify.py" in provision
    assert "--depth 1" in provision  # the index repo clones depth-1
    assert "unshallow" in provision  # a corpus repo is never shallow
    assert "disk-guard.sh" in provision  # the budget is checked before and after


def test_pin_update_is_fast_forward_only_and_gated():
    script = PIN_UPDATE.read_text()
    assert "pull --ff-only" in script
    assert script.count("verify.py") >= 2  # the gate runs before and after
    assert "checkout --quiet" in script  # rollback to the prior consistent pin
    assert ".served-pin" in script  # the served pin is recorded
    # A bare `submodule update --init` would try to fetch the whole tree: the
    # index names every corpus, served or not. Only initialized corpora move.
    assert "submodule update --init" not in script
    runbook = RUNBOOK.read_text()
    assert "rollback" in runbook.lower()


def test_pin_update_timer_runs_twice_daily_off_peak():
    unit = TIMER.read_text()
    hours = [int(h) for h in re.findall(r"OnCalendar=\*-\*-\* (\d{2}):", unit)]
    assert len(hours) >= 2
    assert all(0 <= h < 6 for h in hours), "the cadence is off peak"
    assert "RandomizedDelaySec" in unit


def test_timer_wrapper_runs_a_helper_container():
    script = TIMER_EXEC.read_text()
    # The served image holds no scripts of its own: the wrapper runs the
    # repository's deploy scripts in a helper container against the volume.
    assert "docker run --rm" in script
    assert "/deploy:" in script
    assert "GLOBAL_LAW_CLONE_PATH" in script


def test_runbook_covers_the_lifecycle():
    runbook = RUNBOOK.read_text()
    for needle in (
        "provision.sh",
        "pin-update.sh",
        "smoke.py",
        "disk-guard.sh",
        "--network none",
        "connector-render",
    ):
        assert needle in runbook, f"the runbook must cover {needle!r}"


def test_disk_guard_refuses_when_headroom_is_short(tmp_path):
    env = {**os.environ, "GLOBAL_LAW_DATA_DIR": str(tmp_path)}
    tight = subprocess.run(
        ["sh", str(DISK_GUARD)],
        env={**env, "GLOBAL_LAW_CACHE_HEADROOM_GB": "100000"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert tight.returncode == 1
    loose = subprocess.run(
        ["sh", str(DISK_GUARD)],
        env={
            **env,
            "GLOBAL_LAW_PROJECTED_CORPUS_GB": "0",
            "GLOBAL_LAW_PROJECTED_INDEX_GB": "0",
            "GLOBAL_LAW_CACHE_HEADROOM_GB": "0",
        },
        capture_output=True,
        text=True,
        check=False,
    )
    assert loose.returncode == 0, loose.stdout + loose.stderr
