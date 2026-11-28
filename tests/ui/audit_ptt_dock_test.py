"""The PTT control is a bottom dock that reserves its own space.

As a floating card it covered the node filter and table actions (desktop)
and the quick-connect button (mobile).
"""

import re
from pathlib import Path

CSS = (Path(__file__).resolve().parents[2] / "public" / "assets" / "css" / "dashboard.css").read_text(
    encoding="utf-8", errors="replace"
)


def test_page_reserves_the_dock_height() -> None:
    assert re.search(r"body:has\(#ptt-widget\)\s*\{\s*padding-bottom:\s*calc\(var\(--cm-ptt-dock-height\)", CSS)


def test_dock_spans_the_bottom_edge() -> None:
    dock = re.findall(r"\n\.ptt-widget\s*\{([^}]*)\}", CSS)[-1]
    for rule in ("left: 0", "right: 0", "bottom: 0", "flex-direction: row"):
        assert rule in dock
