#!/usr/bin/env python3
"""Generate Minecraft 26.3 Slimefun NeoForge resource pack assets.

Sources:
  - Official Slimefun Resourcepack (MIT): textures + model ids from models.json
  - MIT texture reuse / derived forms for addon IDs that match official materials
  - Registered NeoForge item/block IDs from sibling slimefun4-neoforge +
    slimefun-addons-neoforge checkouts (procedural placeholders when no art)

Does NOT vendor All-Rights-Reserved packs (To Infinity, EpicTech, remake packs).

Placeholder textures/models use remake-compatible relative paths (and remake
namespace aliases such as exotic_garden) so a client-side remake pack can
override art by path without this repo redistributing ARR PNGs.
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
REMAKE_INDEX_PATH = Path(__file__).resolve().parent / "remake_path_index.json"

# Category → remake-style folder when no exact remake path is known.
CATEGORY_FOLDERS: dict[str, str] = {
    "plant": "plants",
    "food": "foods",
    "machine": "machines",
    "armor": "armor",
    "tool": "tools",
    "singularity": "singularities",
    "ingot": "materials",
    "dust": "materials",
    "circuit": "components",
    "fluid": "misc",
    "gem": "materials",
    "misc": "misc",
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
    "paxel",
)

# Exact basename → official texture path (under textures/).
# Only safe semantic matches — never ARR packs.
CURATED_ALIASES: dict[str, str] = {
    "advanced_circuit": "item/advanced_circuit_board",
    "basic_circuit": "item/basic_circuit_board",
    "auto_compressor": "item/multiblocks/compressor",
    "decompressor": "item/multiblocks/compressor",
    "fast_smeltery": "item/multiblocks/smeltery",
    "supreme_smeltery": "item/multiblocks/smeltery",
    "advanced_smeltery": "item/multiblocks/smeltery",
    "auto_enhanced_crafting_table": "item/multiblocks/enhanced_crafting_table",
    "auto_magic_workbench": "item/multiblocks/magic_workbench",
    "auto_armor_forge": "item/multiblocks/armor_forge",
    "ore_washer": "item/multiblocks/ore_washer",
    "compressor": "item/multiblocks/compressor",
    "fast_crusher": "item/multiblocks/ore_crusher",
    "ore_crusher": "item/multiblocks/ore_crusher",
    "tier1_battery": "item/battery",
    "tier2_battery": "item/battery",
    "tier3_battery": "item/battery",
    "portable_battery": "item/battery",
    "portable_battery_charged": "item/battery",
    "creative_battery": "item/battery",
    "quiet_cloth": "item/cloth",
    "nuclear_salt": "item/salt",
    "ultra_magnet": "item/magnet",
    "electro_magnet": "item/electro_magnet",
    "infused_magnet": "item/infused_magnet",
    "magsteel_plate": "item/steel_plate",
    "slimesteel_ingot": "item/steel_ingot",
    "stainless_steel_ingot": "item/steel_ingot",
    "titanium_steel_ingot": "item/steel_ingot",
    "titanium_steel_plate": "item/steel_plate",
    "uranium_pellet": "item/uranium",
    "enriched_uranium": "item/boosted_uranium",
    "fuel_rod": "item/uranium",
    "coolant_cell": "item/nether_ice_coolant_cell",
    "reactor_coolant_cell": "item/reactor_collant_cell",
    "reactor_collant_cell": "item/reactor_collant_cell",
    "portable_crafter": "item/portable_crafter",
    "ender_backpack": "item/backpacks/ender_backpack",
    "night_vision_goggles": "item/night_vision_goggles",
    "solar_panel": "item/solar_panel",
    "basic_panel": "item/solar_panel",
    "advanced_panel": "item/solar_panel",
    "celestial_panel": "item/solar_panel",
    "void_panel": "item/solar_panel",
    "infinite_panel": "item/solar_array",
    "advanced_solar_generator": "item/solar_panel",
    "solar_wafer": "item/solar_panel",
    "solar_array": "item/solar_array",
    "power_crystal": "item/power_crystal",
    "lava_crystal": "item/lava_crystal",
    "multimeter": "item/multimeter",
    "reinforced_cloth": "item/reinforced_cloth",
    "steel_ingot": "item/steel_ingot",
    "steel_plate": "item/steel_plate",
    "tin_ingot": "item/tin_ingot",
    "lead_ingot": "item/lead_ingot",
    "carbonado": "item/carbonado",
    "raw_carbonado": "item/raw_carbonado",
    "thornium_carbonado": "item/carbonado",
    "watering_can": "item/can",
    "fireproof_rune": "item/runes/fire",
    "unbreakable_rune": "item/runes/soulbound",
    "vein_miner_rune": "item/runes/earth",
    "plastic_sheet": "item/plastic_sheet",
    "stone_chunk": "item/stone_chunk",
    "sifted_ore": "item/sifted_ore",
    "crushed_ore": "item/crushed_ore",
    "pulverized_ore": "item/pulverized_ore",
    "pure_ore_cluster": "item/pure_ore_cluster",
    "compressed_carbon": "item/compressed_carbon",
    "carbon_chunk": "item/carbon_chunk",
    "small_uranium": "item/small_uranium",
    "tiny_uranium": "item/tiny_uranium",
    "bucket_of_oil": "item/bucket_of_oil",
    "bucket_of_fuel": "item/bucket_of_fuel",
    "chef_android_trainer": "item/android_memory_core",
    "android_memory_core": "item/android_memory_core",
    "portable_geo_scanner": "item/portable_geo_scanner",
    "synthetic_emerald": "item/synthetic_emerald",
    "synthetic_sapphire": "item/synthetic_sapphire",
}

# Singularity stem → official MIT dust/rune (derived with singularity badge).
SINGULARITY_BASE: dict[str, str] = {
    "aluminum": "item/aluminum_dust",
    "copper": "item/copper_dust",
    "gold": "item/gold_dust",
    "iron": "item/iron_dust",
    "lead": "item/lead_dust",
    "magnesium": "item/magnesium_dust",
    "silver": "item/silver_dust",
    "tin": "item/tin_dust",
    "zinc": "item/zinc_dust",
    "coal": "item/carbon",
    "carbon": "item/carbon",
    "earth": "item/runes/earth",
    "magic": "item/magical_lump3",
}

# Material stem → preferred official MIT base texture for derived forms.
MATERIAL_BASE: dict[str, str] = {
    "uranium": "item/uranium",
    "plutonium": "item/plutonium",
    "neptunium": "item/neptunium",
    "steel": "item/steel_ingot",
    "tin": "item/tin_ingot",
    "lead": "item/lead_ingot",
    "aluminum": "item/aluminum_ingot",
    "copper": "item/copper_ingot",
    "iron": "item/iron_dust",
    "gold": "item/gold_dust",
    "silver": "item/silver_ingot",
    "zinc": "item/zinc_ingot",
    "magnesium": "item/magnesium_ingot",
    "nickel": "item/nickel_ingot",
    "cobalt": "item/cobalt_ingot",
    "bronze": "item/bronze_ingot",
    "brass": "item/brass_ingot",
    "carbon": "item/carbon",
    "silicon": "item/silicon",
    "salt": "item/salt",
    "sulfate": "item/sulfate",
    "reinforced": "item/reinforced_plate",
    "damascus_steel": "item/damascus_steel_ingot",
    "hardened_metal": "item/hardened_metal_ingot",
    "redstone_alloy": "item/redstone_alloy_ingot",
    "aluminum_brass": "item/aluminum_brass_ingot",
    "billon": "item/billon_ingot",
    "duralumin": "item/duralumin_ingot",
    "gilded_iron": "item/gilded_iron_ingot",
    "reinforced_alloy": "item/reinforced_alloy_ingot",
    "carbonado": "item/carbonado",
    "ferrosilicon": "item/ferrosilicon",
}

MATERIAL_FORMS = (
    "ingot",
    "nugget",
    "plate",
    "gear",
    "rod",
    "raw",
    "block",
    "ore",
    "dust",
    "wire",
    "cable",
    "pellet",
    "scrap",
    "chunk",
    "singularity",
)

CATEGORY_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("plant", ("plant", "seed", "sapling", "bush", "tree", "crop", "berry", "fruit", "leaves", "flower")),
    (
        "food",
        (
            "pie",
            "juice",
            "smoothie",
            "jerky",
            "stew",
            "soup",
            "bread",
            "cake",
            "dish",
            "meal",
            "burger",
            "sandwich",
            "cookie",
            "candy",
            "salad",
            "flour",
            "butter",
            "cheese",
            "sauce",
            "pasta",
            "rice",
            "tofu",
        ),
    ),
    (
        "machine",
        (
            "machine",
            "generator",
            "reactor",
            "quarry",
            "press",
            "crusher",
            "smelter",
            "furnace",
            "fabricator",
            "assembler",
            "assembly",
            "extractor",
            "refinery",
            "centrifuge",
            "grinder",
            "mill",
            "oven",
            "chamber",
            "factory",
            "auto_",
            "electric",
            "synthesizer",
            "constructor",
            "harvester",
            "infuser",
            "charger",
            "enchanter",
            "forge",
            "stargate",
            "launch_pad",
            "observatory",
            "analyzer",
            "cooling_unit",
            "space_heater",
            "ion_disperser",
            "oxygen_sealer",
            "oxygen_filler",
            "oxygen_collector",
            "landing_hatch",
            "super_fan",
            "automatic_door",
            "forcefield",
            "salvager",
            "anvil",
            "electrolyzer",
            "upgrader",
        ),
    ),
    ("armor", ("helmet", "chestplate", "leggings", "boots", "armor", "suit", "goggles", "crown")),
    (
        "tool",
        (
            "sword",
            "pickaxe",
            "axe",
            "shovel",
            "hoe",
            "blade",
            "hammer",
            "knife",
            "staff",
            "wand",
            "bow",
            "paxel",
            "wrench",
            "multimeter",
            "shield",
            "scoop",
            "rocket",
            "engine",
            "nozzle",
            "nose_cone",
            "canister",
        ),
    ),
    ("singularity", ("singularity",)),
    ("ingot", ("ingot", "alloy", "plate", "nugget", "gear", "rod", "sheet", "foil", "channel")),
    ("dust", ("dust", "powder", "chunk", "ore", "pellet", "scrap", "raw", "rock", "stone", "meteor")),
    ("circuit", ("circuit", "chip", "board", "cpu", "memory", "processor", "card", "processing_unit")),
    ("fluid", ("bucket", "cell", "tank", "coolant", "fuel", "oil", "vial", "fluid", "atmospheric_gas", "gas_")),
    ("gem", ("gem", "crystal", "diamond", "emerald", "shard", "pearl", "panel", "laserite", "ice", "glass")),
]


def write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def item_model_json(namespace: str, texture_path: str, handheld: bool = False) -> dict:
    parent = "minecraft:item/handheld" if handheld else "minecraft:item/generated"
    return {
        "parent": parent,
        "textures": {"layer0": f"{namespace}:{texture_path}"},
    }


def item_definition(model_ns: str, model_path: str) -> dict:
    return {
        "model": {
            "type": "minecraft:model",
            "model": f"{model_ns}:{model_path}",
        }
    }


def load_remake_index() -> dict:
    if not REMAKE_INDEX_PATH.is_file():
        return {"neoforge_to_remake_ns": {}, "paths": {}}
    return json.loads(REMAKE_INDEX_PATH.read_text(encoding="utf-8"))


def remake_ns_for(neoforge_ns: str, index: dict) -> str:
    return index.get("neoforge_to_remake_ns", {}).get(neoforge_ns, neoforge_ns)


def resolve_remake_layout(
    neoforge_ns: str, item_path: str, index: dict
) -> tuple[str, str, str]:
    """Return (asset_ns, texture_rel, model_rel) for remake-compatible placeholders.

    NeoForge ``items/<id>.json`` stay under ``neoforge_ns``. Models/textures use
    remake namespaces/folders when known so a client remake pack can override.
    """
    base = item_path.rsplit("/", 1)[-1]
    asset_ns = remake_ns_for(neoforge_ns, index)
    paths = index.get("paths", {})
    entry = None
    for ns_try in (asset_ns, neoforge_ns):
        entry = paths.get(ns_try, {}).get(base)
        if entry:
            asset_ns = ns_try if ns_try in paths else asset_ns
            break
    if entry and entry.get("texture"):
        tex_rel = entry["texture"]
        model_rel = entry.get("model") or tex_rel
        # Remake slimefun listings were scanned with a leading ``slimefun/`` folder;
        # strip it so assets land at ``armor/...`` under the slimefun namespace.
        for ns_prefix in (f"{asset_ns}/", f"{neoforge_ns}/"):
            if tex_rel.startswith(ns_prefix):
                tex_rel = tex_rel[len(ns_prefix) :]
            if model_rel.startswith(ns_prefix):
                model_rel = model_rel[len(ns_prefix) :]
        return asset_ns, tex_rel, model_rel

    if "/" in item_path:
        rel = item_path
    else:
        folder = CATEGORY_FOLDERS.get(classify(item_path), "misc")
        rel = f"{folder}/{base}"
    return asset_ns, rel, rel


def is_handheld(path: str) -> bool:
    base = path.rsplit("/", 1)[-1].lower()
    return any(h in base for h in HANDHELD_HINTS)


def classify(path: str) -> str:
    p = path.lower()
    for cat, keys in CATEGORY_RULES:
        if any(k in p for k in keys):
            return cat
    return "misc"


# Vanilla-inspired base colors for CompressionCraft jc_<material>_<tier> families.
# Original procedural art — not traced from ARR remake packs.
CC_MATERIAL_COLORS: dict[str, tuple[int, int, int]] = {
    "cobblestone": (120, 120, 120),
    "stone": (125, 125, 125),
    "andesite": (136, 136, 136),
    "diorite": (188, 188, 188),
    "granite": (149, 103, 86),
    "cobbled_deepslate": (70, 70, 80),
    "deepslate": (70, 70, 80),
    "flint": (60, 60, 60),
    "gravel": (136, 126, 126),
    "dirt": (134, 96, 67),
    "clay_ball": (160, 166, 179),
    "clay": (160, 166, 179),
    "snow_ball": (240, 250, 250),
    "snow_block": (240, 250, 250),
    "obsidian": (20, 15, 30),
    "crying_obsidian": (40, 10, 60),
    "charcoal": (45, 40, 35),
    "coal": (30, 30, 30),
    "coal_block": (25, 25, 25),
    "iron_nugget": (200, 200, 200),
    "iron_ingot": (216, 216, 216),
    "iron_block": (220, 220, 220),
    "gold_nugget": (230, 200, 60),
    "gold_ingot": (246, 210, 60),
    "gold_block": (249, 220, 70),
    "redstone": (170, 30, 30),
    "redstone_block": (160, 20, 20),
    "lapis_lazuli": (40, 80, 180),
    "lapis_block": (35, 70, 170),
    "diamond": (90, 220, 220),
    "diamond_block": (80, 210, 210),
    "emerald": (40, 200, 90),
    "emerald_block": (30, 190, 80),
    "amethyst_shard": (150, 100, 200),
    "amethyst_block": (140, 90, 190),
    "small_amethyst_bud": (150, 100, 200),
    "medium_amethyst_bud": (150, 100, 200),
    "large_amethyst_bud": (150, 100, 200),
    "amethyst_cluster": (150, 100, 200),
    "oak_log": (110, 85, 50),
    "birch_log": (200, 190, 140),
    "spruce_log": (80, 60, 40),
    "dark_oak_log": (55, 40, 25),
    "jungle_log": (120, 90, 50),
    "acacia_log": (140, 80, 45),
    "oak_planks": (162, 130, 78),
    "birch_planks": (192, 175, 121),
    "spruce_planks": (114, 84, 48),
    "dark_oak_planks": (66, 43, 20),
    "jungle_planks": (160, 115, 60),
    "acacia_planks": (168, 90, 50),
}


def parse_compressioncraft(path: str) -> tuple[str, int] | None:
    """Return (material, tier) for jc_<material>_<1-6>, else None."""
    base = path.rsplit("/", 1)[-1].lower()
    m = re.fullmatch(r"jc_(.+)_([1-6])", base)
    if not m:
        return None
    return m.group(1), int(m.group(2))


def palette_for(namespace: str, path: str) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
    digest = hashlib.sha1(f"{namespace}:{path}".encode()).digest()
    if namespace == "galactifun":
        # Cool space palette (slate / cyan / ember) — original, not remake-derived.
        families = {
            "suit": ((36, 48, 72), (180, 220, 255)),
            "rocket": ((48, 42, 58), (255, 170, 90)),
            "stargate": ((28, 34, 64), (120, 220, 255)),
            "launch": ((52, 56, 64), (220, 200, 120)),
            "gas": ((40, 70, 90), (140, 230, 200)),
            "planet": ((90, 70, 55), (210, 190, 160)),
            "machine": ((42, 48, 62), (150, 200, 255)),
            "relic": ((70, 55, 40), (230, 190, 110)),
        }
        key = "machine"
        low = path.lower()
        if "suit" in low:
            key = "suit"
        elif "rocket" in low or "engine" in low or "nose_cone" in low:
            key = "rocket"
        elif "stargate" in low:
            key = "stargate"
        elif "launch_pad" in low:
            key = "launch"
        elif "gas" in low or low.startswith("atmospheric_") or "methane" in low:
            key = "gas"
        elif any(
            s in low
            for s in ("moon", "mars", "dust", "rock", "ice", "meteor", "vent", "sulfur")
        ):
            key = "planet"
        elif "relic" in low:
            key = "relic"
        bg, fg = families[key]
        nudge = digest[0] % 24 - 12
        bg = tuple(max(16, min(220, c + nudge)) for c in bg)
        return bg, fg  # type: ignore[return-value]
    if namespace == "compressioncraft":
        low = path.lower()
        if "decompressor" in low:
            bg, fg = (55, 70, 90), (200, 230, 255)
            return bg, fg
        if "compressor" in low or "compactor" in low or "compression" in low:
            bg, fg = (70, 70, 80), (220, 200, 120)
            return bg, fg
        parsed = parse_compressioncraft(path)
        if parsed:
            material, tier = parsed
            base = CC_MATERIAL_COLORS.get(material)
            if base is None:
                # Fallback: hash material name into a muted block color.
                md = hashlib.sha1(material.encode()).digest()
                base = (60 + md[0] % 140, 60 + md[1] % 140, 60 + md[2] % 140)
            # Higher tiers densify / darken — coherent family look.
            darken = 1.0 - 0.08 * (tier - 1)
            bg = tuple(max(12, min(240, int(c * darken))) for c in base)
            fg = tuple(min(255, c + 70) for c in bg)
            return bg, fg  # type: ignore[return-value]
        bg = (80 + digest[0] % 60, 80 + digest[1] % 60, 90 + digest[2] % 50)
        fg = (230, 220, 180)
        return bg, fg  # type: ignore[return-value]
    bg = (40 + digest[0] % 180, 40 + digest[1] % 180, 40 + digest[2] % 180)
    fg = (255 - bg[0], 255 - bg[1], 255 - bg[2])
    return bg, fg


def draw_category_silhouette(
    img: Image.Image, category: str, fg: tuple[int, int, int], accent: tuple[int, int, int]
) -> None:
    """Original silhouettes so placeholders read as item types, not ARR art."""
    draw = ImageDraw.Draw(img)
    fga = (*fg, 255)
    aca = (*accent, 255)

    if category == "plant":
        draw.rectangle([7, 10, 8, 14], fill=aca)
        for pts in (
            [(4, 9), (7, 6), (8, 6), (11, 9), (8, 9), (7, 9)],
            [(5, 7), (7, 4), (8, 4), (10, 7)],
        ):
            draw.polygon(pts, fill=fga)
    elif category == "food":
        draw.ellipse([3, 5, 12, 13], outline=fga, fill=aca)
        draw.arc([4, 3, 11, 8], 200, 340, fill=fga)
    elif category == "machine":
        draw.rectangle([3, 4, 12, 12], outline=fga, fill=aca)
        draw.rectangle([5, 6, 7, 8], fill=fga)
        draw.rectangle([9, 6, 10, 8], fill=fga)
        draw.rectangle([4, 12, 5, 14], fill=fga)
        draw.rectangle([10, 12, 11, 14], fill=fga)
    elif category == "armor":
        draw.polygon([(4, 5), (7, 3), (8, 3), (11, 5), (11, 8), (8, 10), (7, 10), (4, 8)], outline=fga)
        draw.rectangle([5, 6, 10, 8], fill=aca)
    elif category == "tool":
        # Rocket / thruster silhouette when path hints are rocket-like is drawn
        # by callers via category; default remains a handheld tool.
        draw.line([(4, 12), (10, 4)], fill=fga, width=2)
        draw.polygon([(9, 3), (12, 3), (12, 6)], fill=aca)
    elif category == "ingot":
        draw.polygon([(3, 7), (6, 4), (13, 4), (10, 7), (10, 11), (3, 11)], fill=aca, outline=fga)
    elif category == "dust":
        for cx, cy in ((5, 6), (9, 5), (7, 9), (11, 10), (4, 11)):
            draw.ellipse([cx - 1, cy - 1, cx + 1, cy + 1], fill=fga)
    elif category == "circuit":
        draw.rectangle([3, 3, 12, 12], outline=fga, fill=aca)
        draw.line([(3, 6), (12, 6)], fill=fga)
        draw.line([(3, 9), (12, 9)], fill=fga)
        draw.rectangle([6, 5, 9, 10], fill=fga)
    elif category == "fluid":
        draw.polygon([(5, 3), (10, 3), (12, 6), (12, 13), (3, 13), (3, 6)], outline=fga)
        draw.rectangle([4, 8, 11, 12], fill=aca)
    elif category == "gem":
        draw.polygon([(8, 2), (13, 8), (8, 14), (2, 8)], fill=aca, outline=fga)
    elif category == "singularity":
        draw.ellipse([3, 3, 12, 12], outline=fga, fill=aca)
        draw.ellipse([6, 6, 9, 9], fill=fga)
    else:
        draw.rectangle([3, 3, 12, 12], outline=fga)
        draw.line([(4, 4), (11, 11)], fill=fga)
        draw.line([(11, 4), (4, 11)], fill=fga)


def draw_galactifun_silhouette(
    img: Image.Image, path: str, fg: tuple[int, int, int], accent: tuple[int, int, int]
) -> bool:
    """Original Galactifun-specific glyphs (rockets, gate, suit, pad). Returns True if drawn."""
    draw = ImageDraw.Draw(img)
    fga = (*fg, 255)
    aca = (*accent, 255)
    low = path.lower()

    if "rocket_tier" in low or low in {"ion_rocket"}:
        draw.polygon([(8, 2), (11, 7), (11, 12), (5, 12), (5, 7)], fill=aca, outline=fga)
        draw.rectangle([6, 12, 7, 14], fill=fga)
        draw.rectangle([9, 12, 10, 14], fill=fga)
        draw.point((8, 5), fill=fga)
        return True
    if "rocket_engine" in low or low == "ion_engine" or "spark_plug" in low:
        draw.rectangle([5, 3, 10, 9], outline=fga, fill=aca)
        draw.polygon([(5, 9), (10, 9), (12, 14), (3, 14)], fill=fga)
        return True
    if "stargate" in low:
        draw.ellipse([2, 2, 13, 13], outline=fga)
        draw.ellipse([5, 5, 10, 10], outline=aca)
        draw.rectangle([7, 1, 8, 3], fill=fga)
        return True
    if "launch_pad" in low:
        draw.rectangle([2, 11, 13, 14], fill=aca, outline=fga)
        draw.rectangle([5, 5, 10, 11], outline=fga, fill=aca)
        draw.rectangle([7, 2, 8, 5], fill=fga)
        return True
    if "space_suit" in low:
        if "helmet" in low:
            draw.ellipse([3, 3, 12, 12], outline=fga, fill=aca)
            draw.rectangle([5, 6, 10, 9], fill=fga)
        elif "chest" in low:
            draw.rectangle([4, 3, 11, 12], outline=fga, fill=aca)
            draw.rectangle([6, 5, 9, 8], fill=fga)
        elif "pants" in low or "leggings" in low:
            draw.rectangle([4, 3, 11, 8], outline=fga, fill=aca)
            draw.rectangle([4, 8, 6, 14], fill=fga)
            draw.rectangle([9, 8, 11, 14], fill=fga)
        elif "boots" in low:
            draw.rectangle([3, 8, 7, 13], fill=aca, outline=fga)
            draw.rectangle([8, 8, 12, 13], fill=aca, outline=fga)
        else:
            draw.rectangle([4, 3, 11, 12], outline=fga, fill=aca)
        return True
    if "atmospheric_gas" in low or low.endswith("_gas"):
        draw.polygon([(5, 2), (10, 2), (12, 5), (12, 13), (3, 13), (3, 5)], outline=fga)
        draw.rectangle([4, 7, 11, 12], fill=aca)
        return True
    return False


def draw_compressioncraft_silhouette(
    img: Image.Image, path: str, fg: tuple[int, int, int], accent: tuple[int, int, int]
) -> bool:
    """Vanilla-inspired compressed block / compressor glyphs + tier badge."""
    draw = ImageDraw.Draw(img)
    fga = (*fg, 255)
    aca = (*accent, 255)
    low = path.rsplit("/", 1)[-1].lower()

    if "decompressor" in low:
        draw.rectangle([3, 3, 12, 12], outline=fga, fill=aca)
        draw.polygon([(5, 6), (11, 6), (8, 11)], fill=fga)
        return True
    if "compressor" in low or "compactor" in low:
        draw.rectangle([3, 3, 12, 12], outline=fga, fill=aca)
        draw.polygon([(5, 10), (11, 10), (8, 5)], fill=fga)
        return True

    parsed = parse_compressioncraft(path)
    if not parsed:
        return False
    _material, tier = parsed
    # Block face with nested compression rings denser by tier.
    draw.rectangle([2, 2, 13, 13], outline=fga, fill=aca)
    for i in range(min(tier, 4)):
        inset = 3 + i
        if inset >= 7:
            break
        draw.rectangle([inset, inset, 15 - inset, 15 - inset], outline=fga)
    # Speckle overlay suggesting denser matter at higher tiers.
    for ox, oy in ((4, 5), (9, 4), (6, 9), (10, 10), (5, 11))[: tier + 1]:
        draw.point((ox, oy), fill=fga)
    return True


def make_placeholder_png(dest: Path, namespace: str, path: str, size: int = 16) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    bg, fg = palette_for(namespace, path)
    # Soften bg slightly for readability
    bg2 = tuple(max(20, min(220, c)) for c in bg)
    accent = tuple((c + 80) % 200 + 40 for c in bg2)
    img = Image.new("RGBA", (size, size), (*bg2, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, size - 1, size - 1], outline=(*fg, 200))
    category = classify(path)
    drawn = False
    if namespace == "galactifun":
        drawn = draw_galactifun_silhouette(img, path, fg, accent)
    elif namespace == "compressioncraft":
        drawn = draw_compressioncraft_silhouette(img, path, fg, accent)
    if not drawn:
        draw_category_silhouette(img, category, fg, accent)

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
    # CompressionCraft: corner shows compression tier (1–6). Else first letter.
    cc = parse_compressioncraft(path) if namespace == "compressioncraft" else None
    if cc is not None:
        initial = str(cc[1])
    else:
        initial = path.rsplit("/", 1)[-1][:1].upper() or "?"
    pattern = glyphs.get(initial, glyphs["?"])
    ox, oy = 12, 11
    for y, row in enumerate(pattern):
        for x, bit in enumerate(row):
            if bit == "1":
                px, py = ox + x - 1, oy + y - 1
                if 0 <= px < size and 0 <= py < size:
                    img.putpixel((px, py), (*fg, 255))
    img.save(dest)


def index_official_textures(tex_root: Path) -> dict[str, Path]:
    """Map basename and full relative path (no .png) → file path."""
    index: dict[str, Path] = {}
    for png in tex_root.rglob("*.png"):
        rel = str(png.relative_to(tex_root)).replace("\\", "/")[:-4]
        index[rel] = png
        base = rel.rsplit("/", 1)[-1]
        # Prefer shorter/non-nested path when colliding
        if base not in index or len(rel) < len(
            str(index[base].relative_to(tex_root)).replace("\\", "/")[:-4]
        ):
            index[base] = png
    return index


def apply_form_overlay(img: Image.Image, form: str) -> Image.Image:
    """Original corner badge on a copied MIT texture to mark material form."""
    out = img.convert("RGBA").copy()
    draw = ImageDraw.Draw(out)
    badge = (20, 20, 20, 220)
    ink = (240, 240, 240, 255)
    # Clear 5x5 corner
    draw.rectangle([11, 11, 15, 15], fill=badge)
    if form in ("ingot",):
        draw.rectangle([12, 12, 14, 14], fill=ink)
    elif form in ("nugget", "pellet"):
        draw.point([(13, 13)], fill=ink)
    elif form in ("plate",):
        draw.rectangle([12, 12, 14, 13], fill=ink)
    elif form in ("gear",):
        draw.rectangle([12, 12, 14, 14], outline=ink)
        draw.point([(13, 13)], fill=ink)
    elif form in ("rod", "wire", "cable"):
        draw.line([(13, 11), (13, 15)], fill=ink)
    elif form in ("block",):
        draw.rectangle([12, 12, 14, 14], outline=ink)
    elif form in ("ore", "raw", "chunk", "scrap", "dust"):
        draw.point([(12, 12), (14, 12), (13, 14)], fill=ink)
    elif form in ("singularity",):
        draw.ellipse([12, 12, 14, 14], outline=ink)
        draw.point([(13, 13)], fill=ink)
    else:
        draw.point([(13, 13)], fill=ink)
    return out


def resolve_mit_source(
    item_path: str, official_index: dict[str, Path]
) -> tuple[str, Path, str] | None:
    """Return (mode, source_png, form_or_empty) for MIT reuse/derive, else None.

    mode: 'reuse' | 'derived'
    """
    base = item_path.rsplit("/", 1)[-1]

    if base in CURATED_ALIASES:
        rel = CURATED_ALIASES[base]
        if rel in official_index:
            return "reuse", official_index[rel], ""
    if base in official_index:
        return "reuse", official_index[base], ""

    for prefix in ("washed_", "card_"):
        if base.startswith(prefix):
            stem = base[len(prefix) :]
            if stem in official_index:
                return "reuse", official_index[stem], ""
            if stem in CURATED_ALIASES and CURATED_ALIASES[stem] in official_index:
                return "reuse", official_index[CURATED_ALIASES[stem]], ""

    # Material singularities → MIT dust/rune + singularity badge
    if base.endswith("_singularity"):
        stem = base[: -len("_singularity")]
        tex_rel = SINGULARITY_BASE.get(stem)
        if tex_rel and tex_rel in official_index:
            return "derived", official_index[tex_rel], "singularity"
        if stem in official_index:
            return "derived", official_index[stem], "singularity"
        if stem + "_dust" in official_index:
            return "derived", official_index[stem + "_dust"], "singularity"
        if stem + "_ingot" in official_index:
            return "derived", official_index[stem + "_ingot"], "singularity"

    # Carbonado-prefixed tools / chargers
    if "carbonado" in base and "carbonado" in official_index:
        return "derived", official_index["carbonado"], "gear" if any(
            h in base for h in HANDHELD_HINTS
        ) else "dust"

    # Solar / panel family without exact curated entry
    if base.endswith("_panel") or base.endswith("_solar") or "solar_generator" in base:
        if "item/solar_panel" in official_index:
            return "derived", official_index["item/solar_panel"], "plate"

    # Battery family
    if "battery" in base and "battery" in official_index:
        return "reuse", official_index["battery"], ""

    # Material + form derivation (longest stem first)
    for mat in sorted(MATERIAL_BASE.keys(), key=len, reverse=True):
        tex_rel = MATERIAL_BASE[mat]
        if tex_rel not in official_index and mat not in official_index:
            continue
        src = official_index.get(tex_rel) or official_index.get(mat)
        if src is None:
            continue
        if base == mat:
            return "reuse", src, ""
        if base.startswith(mat + "_"):
            form = base[len(mat) + 1 :]
            # Allow compound forms like structural_plate → treat last token
            form_token = form.rsplit("_", 1)[-1]
            if form in MATERIAL_FORMS or form_token in MATERIAL_FORMS:
                return "derived", src, form_token if form_token in MATERIAL_FORMS else form
        if base.endswith("_" + mat):
            # e.g. molten_steel — reuse base material art
            return "derived", src, "fluid" if "molten" in base or "vial" in base else "dust"

    return None


def install_texture(
    dest: Path,
    resolution: tuple[str, Path, str] | None,
    namespace: str,
    path: str,
) -> str:
    """Write texture to dest; return art kind: mit_reuse|mit_derived|placeholder."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if resolution is None:
        make_placeholder_png(dest, namespace, path)
        return "placeholder"
    mode, src, form = resolution
    img = Image.open(src)
    if mode == "derived":
        img = apply_form_overlay(img, form or "dust")
        img.save(dest)
        return "mit_derived"
    # Direct reuse — copy bytes when possible to preserve originals
    if form:
        apply_form_overlay(img, form).save(dest)
        return "mit_derived"
    shutil.copy2(src, dest)
    return "mit_reuse"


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
        if "mechanization" in p.parts:
            mapping["mechanization"] = m.group(1)
    return mapping


def module_for(path: Path) -> str | None:
    if "modules" in path.parts:
        return path.parts[path.parts.index("modules") + 1]
    if "mechanization" in path.parts:
        return "mechanization"
    return None


def _list_of_strings(java_text: str, list_name: str) -> list[str]:
    match = re.search(
        rf"(?:private |public )?static final List<String> {list_name}\s*=\s*List\.of\((.*?)\);",
        java_text,
        re.S,
    )
    if not match:
        return []
    return re.findall(r'"([a-z0-9_]+)"', match.group(1))


def extract_core_bound_ids(core_root: Path) -> dict[str, str]:
    """Return {path: kind} for slimefun Bound* gameplay registrations (core #18+)."""
    gameplay = core_root / "src/main/java/io/github/imazere/slimefun/api/catalog/gameplay"
    bridge = (
        core_root
        / "src/main/java/io/github/imazere/slimefun/bridge/catalog/CoreGameplayBindings.java"
    )
    result: dict[str, str] = {}

    materials = gameplay / "CoreMaterialBindings.java"
    if materials.is_file():
        for path in _list_of_strings(materials.read_text(errors="ignore"), "MATERIALS"):
            result[path] = "item"

    tools = gameplay / "CoreToolListeners.java"
    if tools.is_file():
        for path in _list_of_strings(tools.read_text(errors="ignore"), "TOOLS"):
            result[path] = "item"

    if bridge.is_file():
        for path in _list_of_strings(bridge.read_text(errors="ignore"), "PLACEABLE_BLOCKS"):
            result[path] = "block"

    multiblocks = gameplay / "CoreMultiblockBindings.java"
    if multiblocks.is_file():
        text = multiblocks.read_text(errors="ignore")
        for path in re.findall(r'\bid\(\s*"([a-z0-9_]+)"\s*\)', text):
            result[path] = "block"

    machines = gameplay / "CoreMachineBehaviors.java"
    if machines.is_file():
        text = machines.read_text(errors="ignore")
        for path in re.findall(r'\bid\(\s*"([a-z0-9_]+)"\s*\)', text):
            result[path] = "machine"
        for match in re.finditer(r"List\.of\((.*?)\);", text, re.S):
            for path in re.findall(r'"([a-z0-9_]+)"', match.group(1)):
                # Cargo / idle machine string lists inside behaviors.
                if path not in result:
                    result[path] = "machine"

    # Bridge samples always present for NeoForge smoke assets.
    result.setdefault("bridge_dust", "item")
    result.setdefault("bridge_marker", "block")
    result.setdefault("bridge_generator", "machine")
    return result


def extract_bound_ids(addons_root: Path) -> dict[str, dict[str, str]]:
    """Return {namespace: {path: kind}} where kind in item|block|machine."""
    mod_ids = discover_mod_ids(addons_root)
    result: dict[str, dict[str, str]] = defaultdict(dict)

    field_pat = re.compile(
        r"public\s+static\s+final\s+SlimefunItemId\s+([A-Z0-9_]+)\s*=\s*"
        r"(?:[A-Za-z0-9_]+\.)?id\(\s*\"([a-z0-9_./-]+)\"\s*\)"
    )
    # Direct calls: registerBound*(items, FIELD) | item(FIELD) | new SlimefunItem(FIELD)
    bound_pat = re.compile(
        r"registerBound(Item|Block|Machine)\(\s*\w+\s*,\s*"
        r"(?:(?:[A-Za-z0-9_]+\.)?item\(\s*|new\s+SlimefunItem\(\s*)?([A-Z0-9_]+)"
    )
    # Inline literals: registerBound*(items, new SlimefunItem(id("path"), …))
    # Used heavily by CompressionCraft upstream catalog ports.
    bound_literal_pat = re.compile(
        r"registerBound(Item|Block|Machine)\(\s*\w+\s*,\s*new\s+SlimefunItem\(\s*"
        r"(?:[A-Za-z0-9_]+\.)?id\(\s*\"([a-z0-9_./-]+)\"\s*\)"
    )
    reg_item_pat = re.compile(
        r"register(?:Item|Block|Machine)\(\s*\w+\s*,\s*\w+\s*,\s*([A-Z0-9_]+)\s*,"
    )
    # Helpers like Galactifun registerBlock(...) { bridge.registerBoundMachine(...); }
    helper_kind_pat = re.compile(
        r"static\s+void\s+(register(?:Item|Block|Machine))\s*\([^)]*\)\s*\{"
        r".{0,500}?registerBound(Item|Block|Machine)",
        re.S,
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

        helper_kinds = {
            name: kind.lower() for name, kind in helper_kind_pat.findall(text)
        }

        for kind, field in bound_pat.findall(text):
            path = fields.get(field)
            if not path:
                continue
            if path.startswith(("guide_", "research_", "group_")):
                continue
            result[ns][path] = kind.lower()

        for kind, path in bound_literal_pat.findall(text):
            if path.startswith(("guide_", "research_", "group_")):
                continue
            result[ns][path] = kind.lower()

        for helper, kind in helper_kinds.items():
            call_pat = re.compile(
                rf"{re.escape(helper)}\(\s*\w+\s*,\s*\w+\s*,\s*([A-Z0-9_]+)\s*,",
                re.S,
            )
            for field in call_pat.findall(text):
                path = fields.get(field)
                if not path or path.startswith(("guide_", "research_", "group_")):
                    continue
                result[ns][path] = kind

        for field in reg_item_pat.findall(text):
            path = fields.get(field)
            if not path or path.startswith(("guide_", "research_", "group_")):
                continue
            result[ns].setdefault(path, "item")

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
            "RocketsAndSuits.java",
            "Gases.java",
            "Relics.java",
        }:
            has_register = (
                "registerBound" in text
                or "registerItem(" in text
                or "registerMachine(" in text
                or "registerBlock(" in text
            )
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
    model_ns: str | None = None,
    model_rel: str | None = None,
    texture_ns: str | None = None,
) -> None:
    """Write items/ under NeoForge ns; models/textures under remake-compatible paths."""
    model_ns = model_ns or namespace
    texture_ns = texture_ns or namespace
    model_rel = model_rel or f"item/{item_path}"
    write_json(
        assets / model_ns / "models" / f"{model_rel}.json",
        item_model_json(texture_ns, texture_rel, handheld=handheld),
    )
    write_json(
        assets / namespace / "items" / f"{item_path}.json",
        item_definition(model_ns, model_rel),
    )
    if also_block:
        # World block uses cube_all; inventory keeps remake-style flat item model.
        write_json(
            assets / namespace / "models" / "block" / f"{item_path}.json",
            {
                "parent": "minecraft:block/cube_all",
                "textures": {"all": f"{texture_ns}:{texture_rel}"},
            },
        )
        write_json(
            assets / namespace / "blockstates" / f"{item_path}.json",
            {"variants": {"": {"model": f"{namespace}:block/{item_path}"}}},
        )


def main() -> None:
    if not OFFICIAL_PACK.is_dir():
        raise SystemExit(
            f"Official MIT pack missing at {OFFICIAL_PACK}. "
            "Clone https://github.com/Slimefun/Resourcepack there first."
        )
    if not ADDONS_ROOT.is_dir():
        raise SystemExit(f"Addons checkout missing at {ADDONS_ROOT}")

    assets = REPO_ROOT / "assets"
    if assets.exists():
        shutil.rmtree(assets)
    assets.mkdir(parents=True)

    inventory: dict[str, object] = {
        "official_textures": [],
        "official_items": [],
        "core_registered": {},
        "addon_registered": {},
        "placeholder_items": [],
        "mit_reused": [],
        "mit_derived": [],
        "gaps": {},
        "arr_blocked": {
            "to_infinity": {
                "license": "ARR (Racingsky)",
                "link": "https://modrinth.com/resourcepack/to-infinity",
                "impact": (
                    "InfinityExpansion / high-tier fantasy art and Galactifun "
                    "machine overlays not vendored (ARR)"
                ),
            },
            "epictech": {
                "license": "ARR (MechanicalOdyssey)",
                "link": "https://www.curseforge.com/minecraft/texture-packs/epictech-slimefun-chronicles",
                "impact": "Machine/CIT EpicTech art not vendored",
            },
            "xmikux_slimefun_resourcepack": {
                "license": "Mixed / third-party ARR textures (author warning)",
                "link": "https://github.com/xMikux/Slimefun-Resourcepack",
                "impact": "Not vendored; remix pack warns most textures retain original authors' rights",
            },
            "infinity_textures_optifine": {
                "license": "Unclear / no redistribution grant found",
                "link": "https://github.com/Mooy1/InfinityExpansion/releases/tag/v1",
                "impact": "InfinityExpansion OptiFine pack not vendored without explicit rights",
            },
        },
        "arr_blocked_item_ids": {},
    }

    textures = copy_official_textures(assets)
    inventory["official_textures"] = textures
    tex_set = set(textures)
    official_src_index = index_official_textures(
        OFFICIAL_PACK / "assets" / "slimefun" / "textures"
    )

    official = load_official_models()
    for key, cfg in official.items():
        item_id = cfg.get("id") or key.lower()
        texture = cfg.get("texture") or item_id
        texture_rel = f"item/{texture}"
        if texture_rel not in tex_set and not any(
            t == texture_rel or t.endswith("/" + texture) or t == f"item/{texture}"
            for t in tex_set
        ):
            inventory["gaps"].setdefault("official_missing_texture", []).append(item_id)
            continue
        handheld = cfg.get("template") == "HANDHELD" or is_handheld(item_id)
        emit_item_assets(
            assets,
            "slimefun",
            item_id,
            texture_rel if texture_rel in tex_set else f"item/{texture}",
            handheld=handheld,
            also_block=False,
        )
        inventory["official_items"].append(item_id)

    remake_index = load_remake_index()
    remake_aligned = 0

    if not CORE_ROOT.is_dir():
        raise SystemExit(f"Core checkout missing at {CORE_ROOT}")

    core = extract_core_bound_ids(CORE_ROOT)
    inventory["core_registered"] = core
    official_item_set = set(inventory["official_items"])
    for path, kind in sorted(core.items()):
        # Official MIT models already emitted flat ids under items/<id>.json — skip
        # duplicate asset write, but keep the Bound* id in core_registered / covered.
        # Still emit cube blockstates when the Bound* kind is placeable.
        if path in official_item_set and (
            assets / "slimefun" / "items" / f"{path}.json"
        ).is_file():
            if kind in ("block", "machine"):
                item_def = json.loads(
                    (assets / "slimefun" / "items" / f"{path}.json").read_text(
                        encoding="utf-8"
                    )
                )
                model_ref = item_def["model"]["model"]
                mns, mpath = model_ref.split(":", 1)
                model_file = assets / mns / "models" / f"{mpath}.json"
                tex_rel = f"item/{path}"
                tex_ns = "slimefun"
                if model_file.is_file():
                    mdata = json.loads(model_file.read_text(encoding="utf-8"))
                    layer = mdata.get("textures", {}).get("layer0", "")
                    if ":" in layer:
                        tex_ns, tex_rel = layer.split(":", 1)
                write_json(
                    assets / "slimefun" / "models" / "block" / f"{path}.json",
                    {
                        "parent": "minecraft:block/cube_all",
                        "textures": {"all": f"{tex_ns}:{tex_rel}"},
                    },
                )
                write_json(
                    assets / "slimefun" / "blockstates" / f"{path}.json",
                    {"variants": {"": {"model": f"slimefun:block/{path}"}}},
                )
            continue
        asset_ns, texture_rel, model_rel = resolve_remake_layout(
            "slimefun", path, remake_index
        )
        if texture_rel != f"item/{path}" or asset_ns != "slimefun" or model_rel != texture_rel:
            remake_aligned += 1
        # Bridge samples stay on slimefun:item/ paths for NeoForge smoke assets.
        if path.startswith("bridge_"):
            asset_ns, texture_rel, model_rel = "slimefun", f"item/{path}", f"item/{path}"
        tex_path = assets / asset_ns / "textures" / f"{texture_rel}.png"
        resolution = resolve_mit_source(path, official_src_index)
        kind_art = install_texture(tex_path, resolution, "slimefun", path)
        if kind_art == "placeholder":
            inventory["placeholder_items"].append(f"slimefun:{path}")
        elif kind_art == "mit_reuse":
            inventory["mit_reused"].append(f"slimefun:{path}")
        else:
            inventory["mit_derived"].append(f"slimefun:{path}")
        emit_item_assets(
            assets,
            "slimefun",
            path,
            texture_rel,
            handheld=is_handheld(path),
            also_block=kind in ("block", "machine"),
            model_ns=asset_ns,
            model_rel=model_rel,
            texture_ns=asset_ns,
        )

    bound = extract_bound_ids(ADDONS_ROOT)
    inventory["addon_registered"] = {ns: sorted(paths) for ns, paths in sorted(bound.items())}

    for ns, paths in sorted(bound.items()):
        for path, kind in sorted(paths.items()):
            asset_ns, texture_rel, model_rel = resolve_remake_layout(
                ns, path, remake_index
            )
            if texture_rel != f"item/{path}" or asset_ns != ns:
                remake_aligned += 1
            tex_path = assets / asset_ns / "textures" / f"{texture_rel}.png"
            resolution = resolve_mit_source(path, official_src_index)
            kind_art = install_texture(tex_path, resolution, ns, path)
            full_id = f"{ns}:{path}"
            if kind_art == "placeholder":
                inventory["placeholder_items"].append(full_id)
            elif kind_art == "mit_reuse":
                inventory["mit_reused"].append(full_id)
            else:
                inventory["mit_derived"].append(full_id)
            emit_item_assets(
                assets,
                ns,
                path,
                texture_rel,
                handheld=is_handheld(path),
                also_block=kind in ("block", "machine"),
                model_ns=asset_ns,
                model_rel=model_rel,
                texture_ns=asset_ns,
            )

    # IDs that still use placeholders where ARR/unlicensed packs would supply art.
    # These stay as original placeholders — do NOT invent lookalike "official" SF art.
    arr_id_lists: dict[str, list[str]] = {
        "to_infinity": [],
        "epictech": [],
        "xmikux_or_unclear": [],
    }
    ie_fantasy_hints = (
        "infinity_",
        "void_",
        "singularity",
        "nether_star",
        "mythril",
        "adamantite",
        "magnonium",
        "magsteel",
    )
    machine_hints = (
        "generator",
        "reactor",
        "quarry",
        "press",
        "crusher",
        "smelter",
        "furnace",
        "fabricator",
        "assembler",
        "extractor",
        "factory",
        "chamber",
        "harvester",
        "constructor",
        "synthesizer",
        "charger",
        "enchanter",
        "disenchanter",
        "freezer",
        "forge",
        "mill",
        "oven",
        "refinery",
        "centrifuge",
        "grinder",
        "infuser",
        "grower",
        "farm",
        "storage",
        "panel",
        "capacitor",
    )
    for full_id in inventory["placeholder_items"]:
        ns, _, path = full_id.partition(":")
        base = path.rsplit("/", 1)[-1]
        if ns == "infinityexpansion" and any(h in base for h in ie_fantasy_hints):
            arr_id_lists["to_infinity"].append(full_id)
        elif any(h in base for h in machine_hints):
            arr_id_lists["epictech"].append(full_id)
        elif ns in ("infinityexpansion", "mechanization", "supreme", "foxymachines", "dynatech"):
            # Remaining high-tier / machine-adjacent placeholders without MIT match
            arr_id_lists["xmikux_or_unclear"].append(full_id)

    for key in arr_id_lists:
        arr_id_lists[key] = sorted(set(arr_id_lists[key]))
    inventory["arr_blocked_item_ids"] = arr_id_lists

    inventory["counts"] = {
        "official_textures": len(inventory["official_textures"]),
        "official_items": len(inventory["official_items"]),
        "core_registered": len(core),
        "addon_namespaces": len(bound),
        "addon_registered_items": sum(len(v) for v in bound.values()),
        "placeholders": len(inventory["placeholder_items"]),
        "mit_reused": len(inventory["mit_reused"]),
        "mit_derived": len(inventory["mit_derived"]),
        "mit_improved_addons": len(inventory["mit_reused"]) + len(inventory["mit_derived"]),
        "arr_blocked_ids": sum(len(v) for v in arr_id_lists.values()),
        "remake_path_aligned": remake_aligned,
    }

    out = REPO_ROOT / "generated" / "inventory.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    slim = {
        "counts": inventory["counts"],
        "core_registered": inventory["core_registered"],
        "addon_registered_counts": {ns: len(v) for ns, v in inventory["addon_registered"].items()},
        "addon_registered": inventory["addon_registered"],
        "official_items": inventory["official_items"],
        "official_textures": inventory["official_textures"],
        "mit_reused": inventory["mit_reused"],
        "mit_derived": inventory["mit_derived"],
        "gaps": inventory["gaps"],
        "arr_blocked": inventory["arr_blocked"],
        "arr_blocked_item_ids": inventory["arr_blocked_item_ids"],
        "placeholder_policy": (
            "Addon/mechanization/core Bound* gameplay ids without redistributable "
            "art use original procedural 16x16 category placeholders on remake-"
            "compatible paths (tools/remake_path_index.json). Where an id matches "
            "Official Slimefun Resourcepack (MIT) art, that texture is reused or "
            "lightly derived (form badge). ARR remake packs (To Infinity, "
            "EpicTech, xMikux-style Slimefun 1.21.5+ remake) are client-side only "
            "and are not vendored — see arr_blocked_item_ids and "
            "generated/arr_blocked_ids.md."
        ),
        "remake_client_note": (
            "Install your remake resource pack on the client above this pack for "
            "real art. This repo ships placeholders only at remake-compatible "
            "paths/namespaces (e.g. exotic_garden alias, machines/, foods/)."
        ),
    }
    out.write_text(json.dumps(slim, indent=2) + "\n", encoding="utf-8")

    all_ids = [f"slimefun:{i}" for i in inventory["official_items"]]
    all_ids += [f"slimefun:{p}" for p in core]
    # Covered set is the union; Bound* paths that reuse official flat ids are
    # already present once via official_items / core.
    for ns, paths in inventory["addon_registered"].items():
        all_ids += [f"{ns}:{p}" for p in paths]
    (REPO_ROOT / "generated" / "covered-ids.txt").write_text(
        "\n".join(sorted(set(all_ids))) + "\n", encoding="utf-8"
    )

    # Human-readable ARR TODO / attribution notes (blocked IDs only).
    arr_md_lines = [
        "# ARR / unclear-license blocked item IDs",
        "",
        "These registered NeoForge IDs still use **original procedural placeholders**.",
        "Do **not** vendor or invent lookalike textures from ARR Spigot resource packs.",
        "",
        "## Sources (not redistributed)",
        "",
    ]
    for key, meta in inventory["arr_blocked"].items():
        arr_md_lines.append(
            f"- **{key}**: {meta['license']} — {meta['link']} — {meta['impact']}"
        )
    arr_md_lines += ["", "## Blocked ID lists", ""]
    for key, ids in arr_id_lists.items():
        arr_md_lines.append(f"### {key} ({len(ids)})")
        arr_md_lines.append("")
        if not ids:
            arr_md_lines.append("_None in this generation._")
        else:
            for item_id in ids:
                arr_md_lines.append(f"- `{item_id}`")
        arr_md_lines.append("")
    (REPO_ROOT / "generated" / "arr_blocked_ids.md").write_text(
        "\n".join(arr_md_lines) + "\n", encoding="utf-8"
    )

    print(json.dumps(slim["counts"], indent=2))
    print("namespaces:", ", ".join(sorted(bound)))
    print("ARR blocked:", ", ".join(sorted(inventory["arr_blocked"].keys())))
    print(
        "ARR blocked IDs:",
        {k: len(v) for k, v in arr_id_lists.items()},
    )

    # Re-apply vendored SF4 CC-BY-SA base textures after placeholders/MIT copy.
    vendor_mapped = REPO_ROOT / "vendor" / "sf4" / "mapped"
    if vendor_mapped.is_dir() and any(vendor_mapped.rglob("*.png")):
        import importlib.util

        sf4_path = Path(__file__).resolve().parent / "apply_sf4_base.py"
        spec = importlib.util.spec_from_file_location("apply_sf4_base", sf4_path)
        if spec and spec.loader:
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            print("Re-applying vendored SF4 base textures…")
            mod.reapply_from_vendor()

        # Merge SF4 mapping stats into inventory (kept across regenerations).
        mapping_path = REPO_ROOT / "generated" / "sf4_mapping.json"
        if mapping_path.is_file():
            mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
            by_ns: dict[str, int] = defaultdict(int)
            mapped_bounds = set()
            for entry in mapping.get("mapped", []):
                bound = entry.get("bound", "")
                if ":" in bound:
                    by_ns[bound.split(":", 1)[0]] += 1
                    mapped_bounds.add(bound)
            covered_ids = {
                ln.strip()
                for ln in (REPO_ROOT / "generated" / "covered-ids.txt")
                .read_text(encoding="utf-8")
                .splitlines()
                if ln.strip()
            }
            still_after = sorted(covered_ids - mapped_bounds)
            mapping["still_placeholder_bound_ids"] = len(still_after)
            mapping["still_placeholder_sample"] = still_after[:50]
            mapping_path.write_text(json.dumps(mapping, indent=2) + "\n", encoding="utf-8")

            slim["sf4"] = {
                "license": mapping.get("license", "CC-BY-SA-4.0"),
                "modrinth": mapping.get("modrinth", "https://modrinth.com/resourcepack/sf4"),
                "mapped_bound_ids": mapping.get("mapped_bound_ids", len(mapped_bounds)),
                "by_namespace": dict(sorted(by_ns.items())),
                "note": (
                    "SF4 CIT textures vendored as Bound* base art; OptiFine not "
                    "required. See ATTRIBUTION.md and generated/sf4_mapping.json."
                ),
            }
            slim["counts"]["sf4_mapped_bound_ids"] = slim["sf4"]["mapped_bound_ids"]
            slim["counts"]["sf4_cit_entries"] = mapping.get("sf4_cit_entries", 0)
            slim["counts"]["sf4_unmatched"] = mapping.get("unmatched_sf4", 0)
            slim["counts"]["still_placeholder_after_sf4"] = len(still_after)
            slim["placeholder_policy"] = (
                "Bound* IDs use SF4 (CC BY-SA 4.0) base textures when a CIT "
                "slimefun_item maps to a NeoForge path (vendor/sf4/mapped + "
                "tools/apply_sf4_base.py). Remaining ids without SF4 use Official "
                "Slimefun Resourcepack (MIT) reuse/derive when possible, else "
                "original procedural 16x16 category placeholders (addon families "
                "such as Galactifun / CompressionCraft get coherent palettes). "
                "ARR remake packs are not vendored — see arr_blocked_item_ids."
            )
            out.write_text(json.dumps(slim, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
