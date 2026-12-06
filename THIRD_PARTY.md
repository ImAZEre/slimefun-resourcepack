# Third-party assets

## Included

| Source | Path / use | License |
| --- | --- | --- |
| [Official Slimefun Resourcepack](https://github.com/Slimefun/Resourcepack) | `assets/slimefun/textures/**` (and generated models/items for those textures) | MIT — see `licenses/OFFICIAL_SLIMEFUN_RESOURCEPACK_MIT.txt` |
| Official MIT (reused / derived) | Selected `assets/<addon>/textures/item/**` where addon IDs match official materials or curated aliases | MIT (same notice) |

Copyright (c) 2019 TheBusyBiscuit and contributors. The MIT notice is preserved under `licenses/`.

Textures were adapted into Minecraft **26.3** item model definitions (`assets/*/items/*.json` + models).

Where an addon registered ID matches an official texture basename, a curated alias, or a known material+form pair (e.g. `uranium_plate`), the generator **reuses** or lightly **derives** (corner form badge) that MIT art under remake-compatible paths. See `generated/inventory.json` (`mit_reused`, `mit_derived`).

## Not included (blocked — no redistribution rights)

Do **not** vendor these without explicit permission from the authors:

| Source | Link | Why excluded |
| --- | --- | --- |
| **To Infinity** | [modrinth.com/resourcepack/to-infinity](https://modrinth.com/resourcepack/to-infinity) | ARR (Racingsky) — InfinityExpansion / high-tier fantasy art |
| **EpicTech: Slimefun Chronicles** | [CurseForge EpicTech](https://www.curseforge.com/minecraft/texture-packs/epictech-slimefun-chronicles) | ARR (MechanicalOdyssey) — machine/CIT art |
| **xMikux Slimefun Resourcepack / 1.21.5+ remake** | [github.com/xMikux/Slimefun-Resourcepack](https://github.com/xMikux/Slimefun-Resourcepack) | Author warns most textures retain original authors' rights — **client-side only** |
| **InfinityTextures OptiFine** | [Mooy1/InfinityExpansion releases](https://github.com/Mooy1/InfinityExpansion/releases/tag/v1) | No clear redistribution grant found |

Players should install their remake pack **client-side** (above this pack) for real art if those licenses allow personal use. This repo does **not** redistribute remake PNGs — only original placeholders at compatible paths (`tools/remake_path_index.json` stores path metadata, not art).

## Original placeholders

Remaining addon / Mechanization / core sample IDs use **original procedural 16×16** category placeholders from `tools/generate_pack.py` (hashed colors + silhouette + glyph). These are MIT/CC0 original generator output, not derived from ARR remake packs.

Per-ID TODO lists for placeholders that would need ARR/unlicensed art (InfinityExpansion fantasy, EpicTech-style machines, etc.) live in `generated/arr_blocked_ids.md` and `generated/inventory.json` → `arr_blocked_item_ids`. Do not invent lookalike “official” textures for those IDs.
