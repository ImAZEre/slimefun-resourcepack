#!/usr/bin/env python3
"""Validate generated pack integrity for CI."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"


def main() -> int:
    errors: list[str] = []
    meta = json.loads((ROOT / "pack.mcmeta").read_text(encoding="utf-8"))
    pack = meta.get("pack", {})
    if pack.get("min_format") != [97, 1] or pack.get("max_format") != 97:
        errors.append(f"Unexpected pack.mcmeta format fields: {pack}")

    inventory = ROOT / "generated" / "inventory.json"
    if not inventory.is_file():
        errors.append("missing generated/inventory.json — run tools/generate_pack.py")
    else:
        data = json.loads(inventory.read_text(encoding="utf-8"))
        counts = data.get("counts", {})
        if counts.get("official_items", 0) < 200:
            errors.append(f"official_items too low: {counts.get('official_items')}")
        if counts.get("addon_registered_items", 0) < 1000:
            errors.append(f"addon_registered_items too low: {counts.get('addon_registered_items')}")
        # MIT reuse/derive should stay above zero once wired (regression guard).
        if "mit_improved_addons" in counts and counts.get("mit_improved_addons", 0) < 80:
            errors.append(
                f"mit_improved_addons too low: {counts.get('mit_improved_addons')}"
            )
        if "arr_blocked" in data and not data.get("arr_blocked"):
            errors.append("arr_blocked map missing entries")
        if "arr_blocked_item_ids" in data and not data.get("arr_blocked_item_ids"):
            errors.append("arr_blocked_item_ids map missing entries")
        arr_md = ROOT / "generated" / "arr_blocked_ids.md"
        if not arr_md.is_file():
            errors.append("missing generated/arr_blocked_ids.md — run tools/generate_pack.py")
        remake_idx = ROOT / "tools" / "remake_path_index.json"
        if not remake_idx.is_file():
            errors.append("missing tools/remake_path_index.json (remake path metadata)")
        covered = {
            ln.strip()
            for ln in (ROOT / "generated" / "covered-ids.txt")
            .read_text(encoding="utf-8")
            .splitlines()
            if ln.strip()
        }
        for ns, paths in data.get("addon_registered", {}).items():
            for path in paths:
                iid = f"{ns}:{path}"
                if iid not in covered:
                    errors.append(f"registered id missing from covered-ids: {iid}")
                item_file = ASSETS / ns / "items" / f"{path}.json"
                if not item_file.is_file():
                    errors.append(f"missing items def for registered id: {iid}")
        for path in data.get("core_registered", {}):
            iid = f"slimefun:{path}"
            if iid not in covered:
                errors.append(f"core id missing from covered-ids: {iid}")
            if not (ASSETS / "slimefun" / "items" / f"{path}.json").is_file():
                errors.append(f"missing items def for core id: {iid}")


    json_files = list(ASSETS.rglob("*.json"))
    if len(json_files) < 1000:
        errors.append(f"too few asset JSON files: {len(json_files)}")

    for path in json_files:
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"invalid JSON {path.relative_to(ROOT)}: {exc}")

    # Every NeoForge items/<id>.json should point at an existing models/*.json.
    # Do not use assets.rglob("items/**") — remake layouts place models under
    # models/items/... which would be mistaken for item definitions.
    for ns_dir in sorted(p for p in ASSETS.iterdir() if p.is_dir()):
        items_dir = ns_dir / "items"
        if not items_dir.is_dir():
            continue
        for item_def in items_dir.rglob("*.json"):
            try:
                data = json.loads(item_def.read_text(encoding="utf-8"))
                model = data["model"]["model"]  # ns:path/...
                if ":" not in model:
                    errors.append(f"{item_def}: model missing namespace")
                    continue
                mns, mpath = model.split(":", 1)
                model_file = ASSETS / mns / "models" / f"{mpath}.json"
                if not model_file.is_file():
                    errors.append(
                        f"missing model for {item_def.relative_to(ROOT)} -> {model}"
                    )
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{item_def.relative_to(ROOT)}: {exc}")

    if errors:
        print("VALIDATION FAILED")
        for e in errors[:50]:
            print(" -", e)
        if len(errors) > 50:
            print(f" ... and {len(errors) - 50} more")
        return 1

    print(
        "OK:",
        len(json_files),
        "json files;",
        "inventory counts",
        json.loads(inventory.read_text())["counts"],
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
