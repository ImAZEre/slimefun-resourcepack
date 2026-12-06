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
2. **MIT reuse / derived forms** for addon IDs that match official materials or curated aliases (see `generated/inventory.json`).
3. **Coverage for every registered NeoForge item/block** in `slimefun-addons-neoforge` (Wave 1–3 + Mechanization) and core bridge samples — each gets `assets/<modid>/items/<path>.json` plus a model and texture.
4. **Original procedural placeholders** (MIT/CC0-style generator output) where redistributable art is unavailable. Paths follow typical remake layouts (`machines/`, `foods/`, `exotic_garden`, …) so a **client-side remake pack** can override art by path.

**Credits / art policy:** this repo ships **placeholders only** for addon coverage. Install your remake pack (e.g. Slimefun 1.21.5+ v2 / xMikux-style) **on the client** above this pack for real textures. ARR remake art is **not** vendored, copied, or committed here.

See `THIRD_PARTY.md`, `generated/inventory.json`, and `generated/arr_blocked_ids.md` for license notes, counts, and ARR-blocked ID TODOs.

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
| **To Infinity** | ARR | Blocked — client optional; not in this repo |
| **EpicTech: Slimefun Chronicles** | ARR | Blocked — client optional; not in this repo |
| **xMikux / Infinity OptiFine / 1.21.5+ remake** | Mixed / ARR | Blocked — install client-side for art; see `THIRD_PARTY.md` |
| **Official Slimefun Resourcepack** | MIT | Merged (+ addon reuse/derive where IDs match) |

### Remake path alignment

Addon placeholders use remake-compatible folders/namespaces (`tools/remake_path_index.json` — path metadata only). NeoForge `items/<id>.json` stay under the registered mod id (e.g. `exoticgarden:…`) while models/textures may live under the remake alias (`exotic_garden:…`) so dropping a remake pack client-side overrides art without changing item IDs.

## Sibling repos

- [slimefun4-neoforge](https://github.com/ImAZEre/slimefun4-neoforge)
- [slimefun-addons-neoforge](https://github.com/ImAZEre/slimefun-addons-neoforge)

## Status

Playable coverage pack: official MIT core art, MIT reuse/derive for matching addon IDs, and remake-aligned category placeholders elsewhere. Players should load their remake pack client-side for full art; ARR packs stay blocked from this repo.
