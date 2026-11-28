"""
APP_VERSION must have exactly one source of truth.

Every release must bump one line in config/app.php. The dashboard, admin page
and health endpoint all read that constant, so a release can never report a
different version depending on which entry point answers. This guard fails if
the single definition is duplicated or if a stale literal fallback reappears.

Run with: python -m pytest tests/config/app_version_test.py -v
"""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]

CONFIG = (ROOT / "config/app.php").read_text(encoding="utf-8")
ENTRY_POINTS = {
    "index.php": (ROOT / "public/index.php").read_text(encoding="utf-8"),
    "admin.php": (ROOT / "public/admin.php").read_text(encoding="utf-8"),
    "health.php": (ROOT / "public/api/health.php").read_text(encoding="utf-8"),
}

VERSION_LITERAL = re.compile(r"'\d+\.\d+\.\d+'")


def test_app_version_is_defined_once_as_a_literal() -> None:
    assert CONFIG.count("define('APP_VERSION'") == 1
    match = re.search(r"define\('APP_VERSION',\s*'([^']+)'\)", CONFIG)
    assert match, "APP_VERSION must be a literal in config/app.php"
    assert re.fullmatch(r"\d+\.\d+\.\d+", match.group(1))


def test_entry_points_have_no_version_fallbacks() -> None:
    for name, source in ENTRY_POINTS.items():
        assert "defined('APP_VERSION')" not in source, name
        assert "define('APP_VERSION'" not in source, name
        assert not VERSION_LITERAL.search(source), name


def test_version_consumers_read_the_constant() -> None:
    assert "APP_VERSION" in ENTRY_POINTS["admin.php"]
    assert "APP_VERSION" in ENTRY_POINTS["health.php"]
    assert "config/app.php" in ENTRY_POINTS["index.php"]
