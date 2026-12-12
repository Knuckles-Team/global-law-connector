"""The delivery gates (row R011): the spec bundle, the bound tests and the
hooks that stand between a change and the ground it lands on.

Spec-first delivery: every capability carries its spec bundle, every row
binds to a test, and the repository's hooks run the spec gate and the tests
before a change lands.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.spec("CONN-GLOBAL-LAW-CONNECTOR-R011")

ROOT = Path(__file__).resolve().parents[1]
SPECS = ROOT / "specs" / "global-law-connector"
REQUIREMENTS = SPECS / "requirements.md"
TESTS = ROOT / "tests"

#: The bundle every capability carries (the spec standard's six files).
BUNDLE = (
    "spec.md",
    "requirements.md",
    "test-spec.md",
    "plan.md",
    "tasks.md",
    "research.md",
    "checklists/requirements.md",
)


def test_spec_bundle_and_trailers_gate_green():
    # The bundle exists and is complete.
    for name in BUNDLE:
        assert (SPECS / name).is_file(), f"the spec bundle is missing {name}"
    # Every row of the requirements binds to a test in tests/.
    rows = set(re.findall(r"CONN-GLOBAL-LAW-CONNECTOR-R\d+", REQUIREMENTS.read_text()))
    assert rows, "the requirements name rows"
    bound: set[str] = set()
    for test in TESTS.glob("test_*.py"):
        bound |= set(
            re.findall(r'spec\("(CONN-GLOBAL-LAW-CONNECTOR-R\d+)"\)', test.read_text())
        )
    assert rows <= bound, f"rows without a bound test: {sorted(rows - bound)}"
    # The hooks run the spec gate and the tests before a change lands.
    config = yaml.safe_load((ROOT / ".pre-commit-config.yaml").read_text())
    hooks = {
        hook["id"]: hook
        for repo in config["repos"]
        if "pipelines" in repo["repo"]
        for hook in repo["hooks"]
    }
    assert "spec" in hooks, "the spec gate must be wired"
    assert "tests-fast" in hooks, "the fast tests must be wired"
    assert "connector-standard" in hooks
    # The development skill carries the delivery contract and discipline.
    skill = (
        ROOT
        / "global_law_connector"
        / "skills"
        / "global-law-connector-development"
        / "SKILL.md"
    ).read_text()
    assert "## Delivery contract" in skill
    assert "## Delivery discipline" in skill
    assert "Spec:" in skill, "the skill must state the trailer rule"
