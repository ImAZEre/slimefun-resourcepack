# slimefun-resourcepack

Combined Minecraft **Java Edition** resource pack for the Slimefun NeoForge mods targeting **Minecraft 26.3**.

## Target version

| Field | Value |
| --- | --- |
| Minecraft | 26.3 |
| Resource pack format | **97.1** |
| `pack.mcmeta` | `min_format: [97, 1]`, `max_format: 97` |

## What is included

1. **Official Slimefun Resourcepack (MIT)** textures under `assets/slimefun/`, adapted to 26.3 `items/` + `models/item` definitions.
2. **Coverage for every registered NeoForge item/block** in `slimefun-addons-neoforge` (Wave 1–3 + Mechanization) and core bridge samples — each gets `assets/<modid>/items/<path>.json`, `models/item`, and a texture.
3. **Procedural placeholders** where redistributable art is unavailable (ARR packs are not vendored).

See `THIRD_PARTY.md` and `generated/inventory.json` for license notes and counts.

## Layout

```
pack.mcmeta
pack.png
assets/
  slimefun/{items,models,textures,blockstates}/
  <addon-modid>/{items,models,textures,blockstates}/
generated/
  inventory.json
  covered-ids.txt
tools/
  generate_pack.py
  validate_pack.py
```

NeoForge registers real items as `<modid>:<path>`. Clients resolve `item_model` → `assets/<modid>/items/<path>.json` → `models/…` → textures. No vanilla `custom_model_data` overrides are required for mod items.

## Regenerate

Requires sibling checkouts (or edit paths in the script):

- `/agent/repos/slimefun-addons-neoforge`
- `/agent/repos/slimefun4-neoforge`
- Official pack clone at `/tmp/slimefun-official-pack` (MIT)

```bash
pip install pillow
python3 tools/generate_pack.py
python3 tools/validate_pack.py
```

## Planned merge sources (not vendored)

| Source | License | Status |
| --- | --- | --- |
| **To Infinity** | ARR | Gap — client optional; not in this repo |
| **EpicTech: Slimefun Chronicles** | ARR | Gap — client optional; not in this repo |
| **Official Slimefun Resourcepack** | MIT | Merged (textures + 26.3 models) |

## Sibling repos

- [slimefun4-neoforge](https://github.com/ImAZEre/slimefun4-neoforge)
- [slimefun-addons-neoforge](https://github.com/ImAZEre/slimefun-addons-neoforge)

## Status

Playable coverage pack: official MIT core art + full registered-ID placeholders for addons/Mechanization.
