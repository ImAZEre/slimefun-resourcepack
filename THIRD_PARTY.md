# Third-party assets

## Included

| Source | Path / use | License |
| --- | --- | --- |
| [Official Slimefun Resourcepack](https://github.com/Slimefun/Resourcepack) | `assets/slimefun/textures/**` (and generated models/items for those textures) where not overridden by SF4 | MIT — see `licenses/OFFICIAL_SLIMEFUN_RESOURCEPACK_MIT.txt` |
| Official MIT (reused / derived) | Selected `assets/<addon>/textures/item/**` where addon IDs match official materials or curated aliases | MIT (same notice) |
| **[SF4 — Slimefun Texture Pack](https://modrinth.com/resourcepack/sf4)** | Bound* base textures mapped from OptiFine/CIT → `assets/<modid>/…`; canonical copies in `vendor/sf4/mapped/` | **CC BY-SA 4.0** — see `licenses/SF4_CC-BY-SA-4.0.txt` and `ATTRIBUTION.md` |

Copyright (c) 2019 TheBusyBiscuit and contributors (official MIT). SF4 pack by **6512345** (Modrinth/GitHub); CIT model author notes credit **winicu**. The MIT notice is preserved under `licenses/`.

Textures were adapted into Minecraft **26.3** item model definitions (`assets/*/items/*.json` + models). SF4 art is applied as flat PNG replacements on those models — **OptiFine / CIT Resewn are not required** for this NeoForge pack.

Where an addon registered ID matches an official texture basename, a curated alias, or a known material+form pair (e.g. `uranium_plate`), the generator **reuses** or lightly **derives** (corner form badge) that MIT art under remake-compatible paths — then `tools/apply_sf4_base.py` overlays SF4 when a CIT match exists. See `generated/inventory.json` and `generated/sf4_mapping.json`.

## Not included (blocked — no redistribution rights)

Do **not** vendor these without explicit permission from the authors:

| Source | Link | Why excluded |
| --- | --- | --- |
| **To Infinity** | [modrinth.com/resourcepack/to-infinity](https://modrinth.com/resourcepack/to-infinity) | ARR (Racingsky) — InfinityExpansion / high-tier fantasy art; also the only pack that lists **Galactifun** overlays — **not vendored** |
| **EpicTech: Slimefun Chronicles** | [CurseForge EpicTech](https://www.curseforge.com/minecraft/texture-packs/epictech-slimefun-chronicles) | ARR (MechanicalOdyssey) — machine/CIT art |
| **xMikux Slimefun Resourcepack / 1.21.5+ remake** | [github.com/xMikux/Slimefun-Resourcepack](https://github.com/xMikux/Slimefun-Resourcepack) | Author warns most textures retain original authors' rights — **client-side only** |
| **InfinityTextures OptiFine** | [Mooy1/InfinityExpansion releases](https://github.com/Mooy1/InfinityExpansion/releases/tag/v1) | No clear redistribution grant found |

Players may still install a remake pack **client-side** (above this pack) for IDs SF4 does not cover. This repo does **not** redistribute ARR remake PNGs.

## Original placeholders

Remaining Bound* IDs without an SF4 (or official MIT) match use **original procedural 16×16** category placeholders from `tools/generate_pack.py` (hashed colors + silhouette + glyph). These are MIT/CC0 original generator output, not derived from ARR remake packs.

Per-ID TODO lists for placeholders that would need ARR/unlicensed art live in `generated/arr_blocked_ids.md` and `generated/inventory.json` → `arr_blocked_item_ids`. SF4 coverage counts: `generated/sf4_mapping.md`.
