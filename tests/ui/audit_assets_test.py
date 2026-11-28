"""Asset loading: offline-safe vendors, cacheable app scripts, Leaflet on demand."""

import base64
import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGES = (
    "public/views/partials/head.php",
    "public/views/partials/scripts.php",
    "public/admin.php",
    "app/Views/auth/login.view.php",
)


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8", errors="replace")


def test_core_vendors_are_served_locally() -> None:
    for page in PAGES:
        assert "cdn.jsdelivr.net" not in read(page), page


def test_local_vendor_files_match_their_sri_hashes() -> None:
    for page in PAGES:
        for path, sri in re.findall(r'/(assets/lib/[^"?]+)"[^>]*integrity="(sha384-[^"]+)"', read(page)):
            digest = hashlib.sha384((ROOT / "public" / path).read_bytes()).digest()
            assert "sha384-" + base64.b64encode(digest).decode() == sri, path


def test_icon_fonts_are_shipped_next_to_their_stylesheet() -> None:
    css = read("public/assets/lib/bootstrap-icons/bootstrap-icons.min.css")
    for font in re.findall(r'url\("(fonts/[^"?]+)', css):
        assert (ROOT / "public/assets/lib/bootstrap-icons" / font).is_file(), font


def test_app_scripts_are_cacheable() -> None:
    assert "?v=<?= time() ?>" not in read("public/views/partials/scripts.php")


def test_leaflet_loads_only_with_the_map() -> None:
    for page in ("public/views/partials/head.php", "public/views/partials/scripts.php"):
        assert "leaflet" not in read(page).lower(), page
    dashboard = read("public/views/dashboard.php")
    assert "function loadLeaflet()" in dashboard
    assert "loadLeaflet().then(initRegMap)" in dashboard
