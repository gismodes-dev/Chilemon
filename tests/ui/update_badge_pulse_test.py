"""
The update badge must pulse only when a release is actually pending.

Regression guard for the reported symptom: the Pi advanced to a new commit
while the badge stayed quiet, so the release was never announced and the
confirmation modal never opened. These checks pin the render path at source
level: background polling must check silently, a pending update must add the
pulsing class, and an explicit badge click must request the modal.

Run with: python -m pytest tests/ui/update_badge_pulse_test.py -v
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
JS = (ROOT / "public/assets/js/dashboard.js").read_text(encoding="utf-8")
CSS = (ROOT / "public/assets/css/dashboard.css").read_text(encoding="utf-8")
HEADER = (ROOT / "public/views/partials/header.php").read_text(encoding="utf-8")


def _pending_block() -> str:
    start = JS.index("if (json.update_available) {")
    end = JS.index("if (openModalOnResult) {", start)
    return JS[start:end]


def test_background_polling_only_checks_silently() -> None:
    assert "setTimeout(function () { checkForUpdate(false); }, 2000);" in JS
    assert "setInterval(function () { checkForUpdate(false); }, 300000);" in JS
    assert "showUpdateModal(json);" not in _pending_block()


def test_pending_update_adds_the_pulsing_class() -> None:
    assert "btn-update-available" in _pending_block()

    no_update = JS[
        JS.index("// No update — info state") : JS.index("if (openModalOnResult)", JS.index("// No update — info state"))
    ]
    assert 'badge.classList.remove("btn-outline-secondary", "btn-outline-warning", "btn-update-available")' in no_update


def test_badge_click_opens_the_modal() -> None:
    assert "onclick=\"window.checkForUpdate(true)\"" in HEADER
    assert "if (openModalOnResult) {" in JS
    assert "showUpdateModal(json);" in JS


def test_pulse_animation_is_defined() -> None:
    start = CSS.index(".btn-update-available {")
    assert "animation: pulse-update" in CSS[start : start + 200]
