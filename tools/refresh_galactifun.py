#!/usr/bin/env python3
"""Refresh Galactifun textures + BoundMachine blockstates without a full pack regen."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from generate_pack import (
    ADDONS_ROOT,
    REPO_ROOT,
    emit_item_assets,
    extract_bound_ids,
    make_placeholder_png,
    write_json,
)

ASSETS = REPO_ROOT / "assets" / "galactifun"


def find_texture_rel(item_path: str) -> str | None:
    """Locate existing texture relative path under galactifun/textures/."""
    matches = list((ASSETS / "textures").rglob(f"{item_path}.png"))
    if not matches:
        return None
    rel = matches[0].relative_to(ASSETS / "textures")
    return str(rel.with_suffix("")).replace("\\", "/")


def main() -> int:
    if not ADDONS_ROOT.is_dir():
        print(f"Addons checkout missing at {ADDONS_ROOT}", file=sys.stderr)
        return 1

    bound = extract_bound_ids(ADDONS_ROOT).get("galactifun", {})
    if not bound:
        print("No galactifun Bound* ids discovered", file=sys.stderr)
        return 1

    refreshed = 0
    blockstates = 0
    missing_tex: list[str] = []

    for path, kind in sorted(bound.items()):
        tex_rel = find_texture_rel(path)
        if not tex_rel:
            missing_tex.append(path)
            continue
        tex_file = ASSETS / "textures" / f"{tex_rel}.png"
        make_placeholder_png(tex_file, "galactifun", path)
        refreshed += 1

        # Keep inventory item model; add world cube for BoundMachine/BoundBlock.
        if kind in ("machine", "block"):
            model_json = ASSETS / "models" / f"{tex_rel}.json"
            if not model_json.is_file():
                # Fall back to emitting a flat model at the texture path.
                emit_item_assets(
                    REPO_ROOT / "assets",
                    "galactifun",
                    path,
                    tex_rel,
                    also_block=True,
                    model_ns="galactifun",
                    model_rel=tex_rel,
                    texture_ns="galactifun",
                )
            else:
                # Preserve remake-style flat item model; only add block + blockstate.
                write_json(
                    ASSETS / "models" / "block" / f"{path}.json",
                    {
                        "parent": "minecraft:block/cube_all",
                        "textures": {"all": f"galactifun:{tex_rel}"},
                    },
                )
                write_json(
                    ASSETS / "blockstates" / f"{path}.json",
                    {"variants": {"": {"model": f"galactifun:block/{path}"}}},
                )
            blockstates += 1

    # Update inventory note for galactifun machine kinds (optional metadata).
    inv_path = REPO_ROOT / "generated" / "inventory.json"
    if inv_path.is_file():
        inv = json.loads(inv_path.read_text(encoding="utf-8"))
        inv.setdefault("galactifun", {})
        inv["galactifun"] = {
            "bound_total": len(bound),
            "bound_machines": sorted(p for p, k in bound.items() if k == "machine"),
            "bound_items": sorted(p for p, k in bound.items() if k == "item"),
            "license_decision": (
                "No redistributable Galactifun texture pack found. "
                "To Infinity (ARR) covers Galactifun but cannot be vendored. "
                "Upstream Galactifun (GPL-3.0) ships no PNG pack. "
                "Original procedural textures used."
            ),
            "textures_refreshed": refreshed,
            "blockstates_emitted": blockstates,
        }
        # Expand to_infinity ARR impact to mention Galactifun.
        arr = inv.get("arr_blocked", {})
        if "to_infinity" in arr:
            arr["to_infinity"]["impact"] = (
                "InfinityExpansion / high-tier fantasy art and Galactifun "
                "machine overlays not vendored (ARR)"
            )
        inv_path.write_text(json.dumps(inv, indent=2) + "\n", encoding="utf-8")

    print(
        f"galactifun Bound*={len(bound)} textures_refreshed={refreshed} "
        f"blockstates={blockstates} missing_tex={len(missing_tex)}"
    )
    if missing_tex:
        print("missing textures:", ", ".join(missing_tex))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
