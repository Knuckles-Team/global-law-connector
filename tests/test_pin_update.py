"""The pin-update path under test (row R007).

The update runs fast-forward-only between two verification gates: the test
builds a sandbox clone with a remote and a verify stub that records the HEAD
it saw, runs the operator script, and proves the gates ran before and after
the pull — and that a diverged state is refused fast-forward-only and rolled
back to the prior consistent pin.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.spec("CONN-GLOBAL-LAW-CONNECTOR-R007")

ROOT = Path(__file__).resolve().parents[1]
PIN_UPDATE = ROOT / "deploy" / "pin-update.sh"


def _stub(log: Path) -> str:
    """The verify stub: it records the HEAD it saw, and passes."""
    return (
        "import subprocess\n"
        "head = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True,"
        " text=True, check=True).stdout.strip()\n"
        f"open({str(log)!r}, 'a', encoding='utf-8').write(head + '\\n')\n"
    )


def _git(args: list[str], cwd: Path) -> str:
    done = subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, check=True
    )
    return done.stdout.strip()


def _sandbox(tmp_path: Path) -> tuple[Path, Path, Path]:
    """A bare remote, a worker clone and the served clone holding one pin."""
    remote = tmp_path / "remote.git"
    subprocess.run(
        ["git", "init", "--bare", "-q", str(remote)], check=True, capture_output=True
    )
    worker = tmp_path / "worker"
    served = tmp_path / "served"
    for repo in (worker, served):
        subprocess.run(
            ["git", "clone", "-q", str(remote), str(repo)],
            check=True,
            capture_output=True,
        )
    for repo in (worker, served):
        _git(["config", "user.email", "operator@example.invalid"], repo)
        _git(["config", "user.name", "Pin-update test"], repo)
    # The served tree: the verify stub (logging to the sandbox) and the
    # upstream server stand-in, committed as the first pin.
    tools = served / "tools"
    tools.mkdir()
    (tools / "verify.py").write_text(_stub(tmp_path / "verify.log"), encoding="utf-8")
    (tools / "mcp_server.py").write_text(
        "# the upstream server stand-in\n", encoding="utf-8"
    )
    _git(["add", "tools"], served)
    _git(["commit", "-qm", "first pin"], served)
    _git(["push", "-q", "origin", "HEAD"], served)
    _git(["pull", "-q", "--ff-only"], worker)
    # The worker moves the remote forward: the second pin waits for the
    # served clone's update window.
    (worker / "tools" / "verify.py").write_text(
        _stub(tmp_path / "verify.log") + "print('verified')\n", encoding="utf-8"
    )
    _git(["add", "tools"], worker)
    _git(["commit", "-qm", "second pin"], worker)
    _git(["push", "-q", "origin", "HEAD"], worker)
    return remote, worker, served


def _run_update(served: Path, tmp_path: Path) -> subprocess.CompletedProcess[str]:
    env = {
        **os.environ,
        "GLOBAL_LAW_CLONE_PATH": str(served),
        "GLOBAL_LAW_DATA_DIR": str(tmp_path),
        "GLOBAL_LAW_PROJECTED_CORPUS_GB": "0",
        "GLOBAL_LAW_PROJECTED_INDEX_GB": "0",
        "GLOBAL_LAW_CACHE_HEADROOM_GB": "0",
    }
    return subprocess.run(
        ["sh", str(PIN_UPDATE)], env=env, capture_output=True, text=True, check=False
    )


def test_update_runs_verify_before_and_after(tmp_path):
    _remote, worker, served = _sandbox(tmp_path)
    first = _git(["rev-parse", "HEAD"], served)
    done = _run_update(served, tmp_path)
    assert done.returncode == 0, done.stdout + done.stderr
    gate_log = tmp_path / "verify.log"
    heads = [line.strip() for line in gate_log.read_text().splitlines() if line.strip()]
    # The gate ran before the pull (at the first pin) and after it (at the
    # second): two heads, the pin moved between them.
    assert len(heads) >= 2, "the verify gate ran before and after the pull"
    assert heads[0] == first
    assert heads[-1] != first, "the pin moved between the two gates"
    served_pin = (served / ".served-pin").read_text().strip()
    assert served_pin == _git(["rev-parse", "HEAD"], served)
    assert served_pin == _git(["rev-parse", "HEAD"], worker)
    assert "ok" in done.stdout


def test_divergence_is_refused_fast_forward_only(tmp_path):
    _remote, _worker, served = _sandbox(tmp_path)
    # The served clone diverges: a local commit the remote does not hold,
    # while the remote moved forward. An upstream anomaly — the update must
    # refuse fast-forward-only, roll back to the prior consistent pin and
    # stop; a silent merge is never the answer.
    (served / "local-only.md").write_text("a diverged commit\n", encoding="utf-8")
    _git(["add", "local-only.md"], served)
    _git(["commit", "-qm", "diverged locally"], served)
    diverged = _git(["rev-parse", "HEAD"], served)
    done = _run_update(served, tmp_path)
    assert done.returncode == 1, "a diverged state stops the update"
    assert "rolling back" in done.stderr or "ff-only" in done.stderr.lower()
    # The rollback keeps the clone at the pin it was at, and the served pin
    # is never written for a failed update.
    assert _git(["rev-parse", "HEAD"], served) == diverged
    assert not (served / ".served-pin").exists()
