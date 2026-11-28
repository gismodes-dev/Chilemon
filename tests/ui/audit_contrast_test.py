"""Contract tests for the contrast pass of the UI audit (WCAG 1.4.3).

The ratios were measured in a browser; these pin the rules that produce them.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CSS = (ROOT / "public" / "assets" / "css" / "dashboard.css").read_text(encoding="utf-8", errors="replace")


def luminance(hex_color: str) -> float:
    channels = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def ratio(a: str, b: str) -> float:
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def test_warning_and_info_badges_use_dark_text() -> None:
    assert re.search(r"\.badge\.bg-warning,\s*\.badge\.bg-info\s*\{\s*--bs-badge-color:\s*#000", CSS)
    assert ratio("#000000", "#ffc107") >= 4.5
    assert ratio("#000000", "#0dcaf0") >= 4.5


def test_outline_buttons_use_theme_emphasis_tokens() -> None:
    for variant in ("primary", "info", "warning", "success", "secondary", "danger"):
        assert f".btn-outline-{variant} {{ --bs-btn-color: var(--bs-{variant}-text-emphasis); }}" in CSS


def test_header_buttons_keep_light_tints_on_the_navy_header() -> None:
    for variant, tint in (("info", "#6edff6"), ("warning", "#ffda6a")):
        assert f".supermon-header .btn-outline-{variant} {{ --bs-btn-color: {tint}; }}" in CSS
        assert ratio(tint, "#00155a") >= 4.5


def test_connect_button_text_is_readable() -> None:
    assert ".btn-connect { background: var(--asl-green-dark); }" in CSS
    assert ratio("#ffffff", "#218838") >= 4.5


def test_system_info_header_uses_text_bg_helper() -> None:
    view = (ROOT / "public" / "views" / "dashboard.php").read_text(encoding="utf-8", errors="replace")
    assert "card-header bg-info text-white" not in view
    assert "card-header text-bg-info" in view
