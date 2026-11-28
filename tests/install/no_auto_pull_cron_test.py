"""
Updates must reach the operator through the dashboard badge and modal.

Regression guard for an invisible update: a root cron installed during an
earlier verification run executed `git pull --ff-only origin develop` every
minute. It consumed each pushed commit before the badge could announce it, so
the release landed with no pulse and no confirmation modal. The shipped
installer must never schedule a git pull, and the documentation must state
that updates are applied from the dashboard.

Run with: python -m pytest tests/install/no_auto_pull_cron_test.py -v
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INSTALL_FILES = [
    ROOT / "install/bootstrap.sh",
    ROOT / "install/install_chilemon.sh",
]
SERVICE_FILES = sorted((ROOT / "install").glob("*.service"))
README = (ROOT / "README.md").read_text(encoding="utf-8")


def _install_text() -> str:
    return "\n".join(
        path.read_text(encoding="utf-8") for path in INSTALL_FILES + SERVICE_FILES
    )


def test_installer_never_schedules_a_git_pull() -> None:
    text = _install_text()
    assert "crontab" not in text
    assert "*/1 * * * *" not in text
    assert "git pull --ff-only origin develop" not in text


def test_wrapper_is_the_only_git_pull_path() -> None:
    wrapper = (ROOT / "bin/chilemon-rpt").read_text(encoding="utf-8")
    assert "git pull origin main 2>&1" in wrapper
    assert "origin develop" not in wrapper


def test_readme_states_updates_are_applied_from_the_dashboard() -> None:
    start = README.index("Which branch should I use?")
    section = README[start : README.index("\n---", start)]
    assert "dashboard" in section.lower()
    assert "cron" in section.lower()
