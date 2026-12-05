#!/usr/bin/env python3
"""Generate Minecraft 26.3 Slimefun NeoForge resource pack assets.

Sources:
  - Official Slimefun Resourcepack (MIT): textures + model ids from models.json
  - Registered NeoForge item/block IDs from sibling slimefun4-neoforge +
    slimefun-addons-neoforge checkouts (procedural placeholders when no art)

Does NOT vendor All-Rights-Reserved packs (To Infinity, EpicTech).
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from collections import defaultdict
from pathlib import Path

from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parents[1]
OFFICIAL_PACK = Path("/tmp/slimefun-official-pack")
ADDONS_ROOT = Path("/agent/repos/slimefun-addons-neoforge")
CORE_ROOT = Path("/agent/repos/slimefun4-neoforge")

ITEM_DEF = {
    "model": {
        "type": "minecraft:model",
        "model": None,  # filled per item
    }
}

HANDHELD_HINTS = (
    "sword",
    "pickaxe",
    "axe",
    "shovel",
    "hoe",
    "blade",
    "crook",
    "bow",
    "staff",
    "wand",
    "hammer",
    "knife",
    "dagger",
    "scythe",
)


def write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def item_model_json(namespace: str, texture_path: str, handheld: bool = False) -> dict:
    parent = "minecraft:item/handheld" if handheld else "minecraft:item/generated"
    return {
        "parent": parent,
        "textures": {"layer0": f"{namespace}:{texture_path}"},
    }


def item_definition(namespace: str, model_path: str) -> dict:
    return {
        "model": {
            "type": "minecraft:model",
            "model": f"{namespace}:{model_path}",
        }
    }


def is_handheld(path: str) -> bool:
    base = path.rsplit("/", 1)[-1].lower()
    return any(h in base for h in HANDHELD_HINTS)


def palette_for(namespace: str, path: str) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
    digest = hashlib.sha1(f"{namespace}:{path}".encode()).digest()
    # Distinct, readable placeholder colors (avoid pure black/white).
    bg = (40 + digest[0] % 180, 40 + digest[1] % 180, 40 + digest[2] % 180)
    fg = (255 - bg[0], 255 - bg[1], 255 - bg[2])
    return bg, fg


def make_placeholder_png(dest: Path, namespace: str, path: str, size: int = 16) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    bg, fg = palette_for(namespace, path)
    img = Image.new("RGBA", (size, size), (*bg, 255))
    draw = ImageDraw.Draw(img)
    # Border + diagonal so missing art is obvious in-game.
    draw.rectangle([0, 0, size - 1, size - 1], outline=(*fg, 255))
    draw.line([(1, 1), (size - 2, size - 2)], fill=(*fg, 255))
    draw.line([(size - 2, 1), (1, size - 2)], fill=(*fg, 255))
    # Initial from path
    initial = path.rsplit("/", 1)[-1][:1].upper() or "?"
    # Tiny 3x5 bitmap font for one letter
    glyphs = {
        "A": ["010", "101", "111", "101", "101"],
        "B": ["110", "101", "110", "101", "110"],
        "C": ["011", "100", "100", "100", "011"],
        "D": ["110", "101", "101", "101", "110"],
        "E": ["111", "100", "110", "100", "111"],
        "F": ["111", "100", "110", "100", "100"],
        "G": ["011", "100", "101", "101", "011"],
        "H": ["101", "101", "111", "101", "101"],
        "I": ["111", "010", "010", "010", "111"],
        "J": ["111", "001", "001", "101", "010"],
        "K": ["101", "101", "110", "101", "101"],
        "L": ["100", "100", "100", "100", "111"],
        "M": ["101", "111", "111", "101", "101"],
        "N": ["101", "111", "111", "111", "101"],
        "O": ["010", "101", "101", "101", "010"],
        "P": ["110", "101", "110", "100", "100"],
        "Q": ["010", "101", "101", "111", "011"],
        "R": ["110", "101", "110", "101", "101"],
        "S": ["011", "100", "010", "001", "110"],
        "T": ["111", "010", "010", "010", "010"],
        "U": ["101", "101", "101", "101", "111"],
        "V": ["101", "101", "101", "101", "010"],
        "W": ["101", "101", "111", "111", "101"],
        "X": ["101", "101", "010", "101", "101"],
        "Y": ["101", "101", "010", "010", "010"],
        "Z": ["111", "001", "010", "100", "111"],
        "?": ["010", "101", "001", "010", "010"],
        "0": ["010", "101", "101", "101", "010"],
        "1": ["010", "110", "010", "010", "111"],
        "2": ["110", "001", "010", "100", "111"],
        "3": ["111", "001", "011", "001", "111"],
        "4": ["101", "101", "111", "001", "001"],
        "5": ["111", "100", "110", "001", "110"],
        "6": ["011", "100", "110", "101", "010"],
        "7": ["111", "001", "010", "010", "010"],
        "8": ["010", "101", "010", "101", "010"],
        "9": ["010", "101", "011", "001", "110"],
        "_": ["000", "000", "000", "000", "111"],
    }
    pattern = glyphs.get(initial, glyphs["?"])
    ox, oy = 6, 5
    for y, row in enumerate(pattern):
        for x, bit in enumerate(row):
            if bit == "1":
                px, py = ox + x, oy + y
                if 0 <= px < size and 0 <= py < size:
                    img.putpixel((px, py), (*fg, 255))
    img.save(dest)


def discover_mod_ids(root: Path) -> dict[str, str]:
    """Map module folder name -> MOD_ID string."""
    mapping: dict[str, str] = {}
    for p in root.rglob("*.java"):
        if "build" in p.parts or "test" in p.parts:
            continue
        text = p.read_text(errors="ignore")
        m = re.search(r'MOD_ID\s*=\s*"([^"]+)"', text)
        if not m:
            continue
        if "modules" in p.parts:
            module = p.parts[p.parts.index("modules") + 1]
            mapping[module] = m.group(1)
        elif p.parts[0] == "mechanization" or (len(p.parts) > 1 and p.parts[0] == "."):
            mapping["mechanization"] = m.group(1)
        if "mechanization" in p.parts:
            mapping["mechanization"] = m.group(1)
    return mapping


def module_for(path: Path) -> str | None:
    if "modules" in path.parts:
        return path.parts[path.parts.index("modules") + 1]
    if "mechanization" in path.parts:
        return "mechanization"
    return None


def extract_bound_ids(addons_root: Path) -> dict[str, dict[str, str]]:
    """Return {namespace: {path: kind}} where kind in item|block|machine."""
    mod_ids = discover_mod_ids(addons_root)
    result: dict[str, dict[str, str]] = defaultdict(dict)

    # id("x") or EgIds.id("x") / GastroIds.id("x") / ModIds.id("x")
    field_pat = re.compile(
        r"public\s+static\s+final\s+SlimefunItemId\s+([A-Z0-9_]+)\s*=\s*"
        r"(?:[A-Za-z0-9_]+\.)?id\(\s*\"([a-z0-9_./-]+)\"\s*\)"
    )
    bound_pat = re.compile(
        r"registerBound(Item|Block|Machine)\(\s*\w+\s*,\s*"
        r"(?:(?:[A-Za-z0-9_]+\.)?item\(\s*)?([A-Z0-9_]+)"
    )
    # registerItem(bridge, items, FIELD, "Name")
    reg_item_pat = re.compile(
        r"register(?:Item|Block|Machine)\(\s*\w+\s*,\s*\w+\s*,\s*([A-Z0-9_]+)\s*,"
    )

    for p in addons_root.rglob("*.java"):
        if "build" in p.parts or "test" in p.parts:
            continue
        mod = module_for(p)
        if not mod or mod not in mod_ids:
            continue
        ns = mod_ids[mod]
        text = p.read_text(errors="ignore")
        fields: dict[str, str] = dict(field_pat.findall(text))

        for kind, field in bound_pat.findall(text):
            path = fields.get(field)
            if not path:
                continue
            if path.startswith(("guide_", "research_", "group_")):
                continue
            result[ns][path] = kind.lower()

        for field in reg_item_pat.findall(text):
            path = fields.get(field)
            if not path or path.startswith(("guide_", "research_", "group_")):
                continue
            # Prefer existing more specific kind
            result[ns].setdefault(path, "item")

        # Catalog files: treat all non-guide fields as items if register methods present
        if p.parent.name == "items" or p.name in {
            "Materials.java",
            "Machines.java",
            "Foods.java",
            "Plants.java",
            "Trees.java",
            "Tools.java",
            "Crops.java",
            "MagicalPlants.java",
            "Weapons.java",
            "Armor.java",
            "Generators.java",
            "Gear.java",
            "Blocks.java",
        }:
            has_register = "registerBound" in text or "registerItem(" in text or "registerMachine(" in text
            if has_register or "public static void register" in text:
                for field, path in fields.items():
                    if path.startswith(("guide_", "research_", "group_")):
                        continue
                    result[ns].setdefault(path, "item")

    return {k: dict(v) for k, v in result.items()}


def load_official_models() -> dict[str, dict]:
    models_path = OFFICIAL_PACK / "src" / "models.json"
    return json.loads(models_path.read_text(encoding="utf-8"))


def copy_official_textures(assets: Path) -> list[str]:
    src = OFFICIAL_PACK / "assets" / "slimefun" / "textures"
    dest = assets / "slimefun" / "textures"
    copied: list[str] = []
    for png in src.rglob("*.png"):
        rel = png.relative_to(src)
        out = dest / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(png, out)
        copied.append(str(rel).replace("\\", "/")[:-4])
    return copied


def emit_item_assets(
    assets: Path,
    namespace: str,
    item_path: str,
    texture_rel: str,
    *,
    handheld: bool = False,
    also_block: bool = False,
) -> None:
    """Write items/, models/item/, optional blockstate + block model."""
    # Texture may already exist (official) or be created by caller.
    model_rel = f"item/{item_path}"
    write_json(
        assets / namespace / "models" / "item" / f"{item_path}.json",
        item_model_json(namespace, texture_rel, handheld=handheld),
    )
    write_json(
        assets / namespace / "items" / f"{item_path}.json",
        item_definition(namespace, model_rel),
    )
    if also_block:
        # Simple cube using the item texture on all faces.
        write_json(
            assets / namespace / "models" / "block" / f"{item_path}.json",
            {
                "parent": "minecraft:block/cube_all",
                "textures": {"all": f"{namespace}:{texture_rel}"},
            },
        )
        write_json(
            assets / namespace / "blockstates" / f"{item_path}.json",
            {"variants": {"": {"model": f"{namespace}:block/{item_path}"}}},
        )
        # Item model for blocks: point at block model
        write_json(
            assets / namespace / "models" / "item" / f"{item_path}.json",
            {"parent": f"{namespace}:block/{item_path}"},
        )


def main() -> None:
    assets = REPO_ROOT / "assets"
    # Clean previous generated trees but keep structure roots
    if assets.exists():
        shutil.rmtree(assets)
    assets.mkdir(parents=True)

    inventory: dict[str, dict] = {
        "official_textures": [],
        "official_items": [],
        "core_registered": {},
        "addon_registered": {},
        "placeholder_items": [],
        "official_covered_registered": [],
        "gaps": {},
    }

    # --- Official MIT pack ---
    textures = copy_official_textures(assets)
    inventory["official_textures"] = textures
    tex_set = set(textures)
    official = load_official_models()
    for key, cfg in official.items():
        item_id = cfg.get("id") or key.lower()
        texture = cfg.get("texture") or item_id
        # Official textures live under textures/item/...
        texture_rel = f"item/{texture}"
        if texture_rel not in tex_set and f"item/{texture}" not in tex_set:
            # Some textures nested (talismans/, etc.) — accept if any endswith
            if not any(t == texture_rel or t.endswith("/" + texture) or t == f"item/{texture}" for t in tex_set):
                inventory["gaps"].setdefault("official_missing_texture", []).append(item_id)
                continue
        handheld = cfg.get("template") == "HANDHELD" or is_handheld(item_id)
        emit_item_assets(
            assets,
            "slimefun",
            item_id,
            texture_rel if texture_rel in tex_set or any(t == texture_rel for t in tex_set) else f"item/{texture}",
            handheld=handheld,
            also_block=False,
        )
        inventory["official_items"].append(item_id)

    # --- Core registered samples ---
    core = {
        "bridge_dust": "item",
        "bridge_marker": "block",
        "bridge_generator": "machine",
    }
    inventory["core_registered"] = core
    for path, kind in core.items():
        # Prefer official texture if names match; else placeholder
        texture_rel = f"item/{path}"
        tex_path = assets / "slimefun" / "textures" / f"{texture_rel}.png"
        if not tex_path.exists():
            make_placeholder_png(tex_path, "slimefun", path)
            inventory["placeholder_items"].append(f"slimefun:{path}")
        emit_item_assets(
            assets,
            "slimefun",
            path,
            texture_rel,
            handheld=False,
            also_block=kind in ("block", "machine"),
        )

    # --- Addon + mechanization registered ---
    bound = extract_bound_ids(ADDONS_ROOT)
    inventory["addon_registered"] = {ns: sorted(paths) for ns, paths in sorted(bound.items())}

    for ns, paths in sorted(bound.items()):
        for path, kind in sorted(paths.items()):
            texture_rel = f"item/{path}"
            # Official slimefun textures don't apply to addon namespaces.
            tex_path = assets / ns / "textures" / f"{texture_rel}.png"
            if not tex_path.exists():
                make_placeholder_png(tex_path, ns, path)
                inventory["placeholder_items"].append(f"{ns}:{path}")
            emit_item_assets(
                assets,
                ns,
                path,
                texture_rel,
                handheld=is_handheld(path),
                also_block=kind in ("block", "machine"),
            )

    # Stats
    inventory["counts"] = {
        "official_textures": len(inventory["official_textures"]),
        "official_items": len(inventory["official_items"]),
        "core_registered": len(core),
        "addon_namespaces": len(bound),
        "addon_registered_items": sum(len(v) for v in bound.values()),
        "placeholders": len(inventory["placeholder_items"]),
    }

    # Write inventory for docs / CI
    out = REPO_ROOT / "generated" / "inventory.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    # Trim huge placeholder list in summary file — keep counts + per-ns
    slim = {
        "counts": inventory["counts"],
        "core_registered": inventory["core_registered"],
        "addon_registered_counts": {ns: len(v) for ns, v in inventory["addon_registered"].items()},
        "addon_registered": inventory["addon_registered"],
        "official_items": inventory["official_items"],
        "official_textures": inventory["official_textures"],
        "gaps": inventory["gaps"],
        "placeholder_policy": (
            "Addon/mechanization/core sample items without redistributable art "
            "use original procedural 16x16 placeholders. ARR packs (To Infinity, "
            "EpicTech) are not vendored."
        ),
    }
    out.write_text(json.dumps(slim, indent=2) + "\n", encoding="utf-8")

    # Manifest of every generated namespaced id
    all_ids = [f"slimefun:{i}" for i in inventory["official_items"]]
    all_ids += [f"slimefun:{p}" for p in core]
    for ns, paths in inventory["addon_registered"].items():
        all_ids += [f"{ns}:{p}" for p in paths]
    (REPO_ROOT / "generated" / "covered-ids.txt").write_text(
        "\n".join(sorted(set(all_ids))) + "\n", encoding="utf-8"
    )

    print(json.dumps(slim["counts"], indent=2))
    print("namespaces:", ", ".join(sorted(bound)))


if __name__ == "__main__":
    main()
