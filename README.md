# slimefun-resourcepack

Combined Minecraft **Java Edition** resource pack for the Slimefun NeoForge mods targeting **Minecraft 26.3**.

This repository is a **scaffold**: valid pack layout and documentation only. Third-party textures and models are **not** vendored yet.

## Target version

| Field | Value |
| --- | --- |
| Minecraft | 26.3 |
| Resource pack format | **97.1** |
| `pack.mcmeta` | `min_format: [97, 1]`, `max_format: 97` |

`pack_format` / `supported_formats` are omitted on purpose: this pack only targets the post-1.21.9 format range (26.3).

## Layout

```
pack.mcmeta
assets/
  minecraft/models/item/    # vanilla overrides (empty)
  minecraft/textures/item/
  slimefun/models/item/     # Slimefun / addon assets (empty)
  slimefun/textures/item/
```

Empty directories are kept with `.gitkeep` so the tree is tracked before assets land.

## Planned merge sources

Do **not** bulk-download these into the repo until licenses are cleared and size limits are acceptable. Prefer original authors' terms, attribution, and any redistributable subsets.

| Source | Link | License (as published) | Notes |
| --- | --- | --- | --- |
| **To Infinity** | [modrinth.com/resourcepack/to-infinity](https://modrinth.com/resourcepack/to-infinity) | **ARR** (All Rights Reserved) | Racingsky. Do not vendor without permission. |
| **EpicTech: Slimefun Chronicles** | [CurseForge](https://www.curseforge.com/minecraft/texture-packs/epictech-slimefun-chronicles) | **All Rights Reserved** | MechanicalOdyssey. OptiFine/CIT-oriented; do not vendor without permission. |
| **Official Slimefun Resourcepack** | [github.com/Slimefun/Resourcepack](https://github.com/Slimefun/Resourcepack) | **MIT** | Safe candidate to merge (keep copyright notice). Older `pack_format`; needs 26.3 adaptation. |

When merging is authorized:

1. Record attribution and license files under something like `licenses/` or `THIRD_PARTY.md`.
2. Adapt models/textures to Minecraft 26.3 item model / pack format rules.
3. Prefer NeoForge-friendly namespaces (`slimefun`, addon ids) over legacy plugin CIT-only paths where possible.

## Sibling repos

- [slimefun4-neoforge](https://github.com/ImAZEre/slimefun4-neoforge)
- [slimefun-addons-neoforge](https://github.com/ImAZEre/slimefun-addons-neoforge)

## Status

WIP scaffold — structure + docs only.
