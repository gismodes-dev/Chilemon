"""
Contract for the favorites backup endpoints and modal controls.

A restore must never destroy favorites already on the machine: the importer
validates a versioned envelope and only inserts nodes that are missing. These
checks pin that contract at source level, alongside the JS behaviour test.

Run with: python -m pytest tests/api/favorites_backup_test.py -v
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IMPORT = (ROOT / "public/api/favorites/import.php").read_text(encoding="utf-8")
JS = (ROOT / "public/assets/js/dashboard.js").read_text(encoding="utf-8")
DASHBOARD = (ROOT / "public/views/dashboard.php").read_text(encoding="utf-8")


def test_import_requires_auth_csrf_and_rate_limit() -> None:
    assert "Auth::isLoggedIn()" in IMPORT
    assert "Auth::validateCsrf" in IMPORT
    assert "RateLimiter::check('api-favorites-import', 10, 60)" in IMPORT
    assert "is_uploaded_file" in IMPORT


def test_import_only_adds_missing_favorites() -> None:
    assert "INSERT OR IGNORE INTO favorites" in IMPORT
    assert "DELETE FROM favorites" not in IMPORT
    assert "$db->beginTransaction()" in IMPORT
    assert "$db->commit()" in IMPORT


def test_import_validates_envelope_and_limits() -> None:
    assert "'chilemon-favorites'" in IMPORT
    assert "($data['version'] ?? 0) !== 1" in IMPORT
    assert "($file['size'] ?? 0) > 1048576" in IMPORT
    assert "count($data['items']) > 500" in IMPORT
    assert "preg_replace('/[^0-9A-Za-z_-]/', '', $node)" in IMPORT


def test_modal_exposes_backup_controls() -> None:
    for element_id in ("fav_export", "fav_import_btn", "fav_import_file"):
        assert f'id="{element_id}"' in DASHBOARD
    assert '"format": "chilemon-favorites"' in JS or 'format: "chilemon-favorites"' in JS
    assert "api/favorites/import.php" in JS
