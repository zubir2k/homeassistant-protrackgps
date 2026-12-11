"""Manifest, brand asset, translation parity, and platform metadata tests."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
COMP = ROOT / "custom_components" / "protrack_gps"

ALLOWED_BRAND_FILES = {
    "icon.png",
    "icon@2x.png",
    "logo.png",
    "logo@2x.png",
    "dark_icon.png",
    "dark_icon@2x.png",
    "dark_logo.png",
    "dark_logo@2x.png",
}


def _flat_keys(data: dict, prefix: str = "") -> dict[str, str]:
    out: dict[str, str] = {}
    for key, val in data.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(val, dict):
            out.update(_flat_keys(val, path))
        else:
            out[path] = str(val)
    return out


def test_manifest_hassfest_key_order_and_version_sync() -> None:
    """Verify Hassfest manifest key sorting and VERSION constant sync."""
    manifest = json.loads((COMP / "manifest.json").read_text(encoding="utf-8"))
    keys = list(manifest.keys())
    assert keys[:2] == ["domain", "name"]
    assert keys[2:] == sorted(keys[2:])
    assert manifest["quality_scale"] == "silver"

    const_text = (COMP / "const.py").read_text(encoding="utf-8")
    assert f'VERSION = "{manifest["version"]}"' in const_text


def test_brand_assets_strict_and_distinct_dark_variants() -> None:
    """Brand folder must contain only allowed PNGs with no identical dark/light duplicates."""
    brand_dir = COMP / "brand"
    files = {p.name: p for p in brand_dir.iterdir() if p.is_file()}
    assert set(files).issubset(ALLOWED_BRAND_FILES)
    assert {"icon.png", "icon@2x.png", "logo.png", "logo@2x.png"}.issubset(files)

    for base_name in ("icon.png", "icon@2x.png", "logo.png", "logo@2x.png"):
        dark_name = f"dark_{base_name}"
        if dark_name in files:
            light_sha = hashlib.sha256(files[base_name].read_bytes()).hexdigest()
            dark_sha = hashlib.sha256(files[dark_name].read_bytes()).hexdigest()
            assert light_sha != dark_sha, f"{dark_name} is byte-identical to {base_name}"


def test_translations_and_placeholders_in_sync() -> None:
    """strings.json, translations/en.json, and translations/ms.json must have exact parity."""
    strings = json.loads((COMP / "strings.json").read_text(encoding="utf-8"))
    en = json.loads((COMP / "translations" / "en.json").read_text(encoding="utf-8"))
    ms = json.loads((COMP / "translations" / "ms.json").read_text(encoding="utf-8"))
    assert strings == en

    en_flat = _flat_keys(en)
    ms_flat = _flat_keys(ms)
    assert set(en_flat) == set(ms_flat)

    placeholder_re = re.compile(r"\{[a-zA-Z0-9_]+\}")
    for key, en_val in en_flat.items():
        assert set(placeholder_re.findall(en_val)) == set(
            placeholder_re.findall(ms_flat[key])
        ), f"Placeholder mismatch on {key}"


def test_platform_parallel_updates() -> None:
    """All entity platforms must declare PARALLEL_UPDATES = 0."""
    from custom_components.protrack_gps import binary_sensor, device_tracker, sensor

    assert sensor.PARALLEL_UPDATES == 0
    assert binary_sensor.PARALLEL_UPDATES == 0
    assert device_tracker.PARALLEL_UPDATES == 0
