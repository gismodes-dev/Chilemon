"""
The one-click updater always targets ``origin/main``.

``main`` is the only installable branch. Resolving the remote through the
checkout's ``@{upstream}`` let a Pi running ``develop`` advance silently: the
badge had no release to announce and the update happened without a modal.
These tests pin compare and pull to the release branch explicitly.

Run with: python -m pytest tests/install/update_wrapper_branch_test.py -v
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WRAPPER = (ROOT / "bin" / "chilemon-rpt").read_text(encoding="utf-8")


def _verb(name: str) -> str:
    """Return the body of one wrapper case, up to the next case label."""
    start = WRAPPER.index(f"    {name})")
    match = re.search(r"^    [a-z][a-z-]+\)$", WRAPPER[start + 1 :], re.MULTILINE)
    end = start + 1 + match.start() if match else len(WRAPPER)
    return WRAPPER[start:end]


def test_git_compare_always_uses_origin_main() -> None:
    compare = _verb("git-compare")

    assert "origin/main" in compare
    assert "@{upstream}" not in compare
    assert "HEAD..origin/main" in compare


def test_git_pull_always_uses_origin_main() -> None:
    pull = _verb("git-pull")

    assert "git pull origin main 2>&1" in pull
    assert "git pull 2>&1" not in pull
