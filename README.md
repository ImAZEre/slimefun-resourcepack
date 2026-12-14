# slimefun-resourcepack

Combined Minecraft **Java Edition** resource pack for the Slimefun NeoForge mods targeting **Minecraft 26.3**.

## Target version

| Field | Value |
| --- | --- |
| Minecraft | 26.3 |
| Resource pack format | **97.1** |
| `pack.mcmeta` | `min_format: [97, 1]`, `max_format: 97` |

## What is included

1. **SF4 base art (CC BY-SA 4.0)** — textures from [Modrinth SF4](https://modrinth.com/resourcepack/sf4) mapped from OptiFine/CIT onto NeoForge Bound* paths (no OptiFine required at runtime). See `ATTRIBUTION.md`.
2. **Official Slimefun Resourcepack (MIT)** textures under `assets/slimefun/` where SF4 has no match, adapted to 26.3 `items/` + `models/item` definitions.
3. **MIT reuse / derived forms** for addon IDs that match official materials or curated aliases (see `generated/inventory.json`).
4. **Coverage for every registered NeoForge item/block** in `slimefun-addons-neoforge` (Wave 1–3 + Mechanization) and core bridge samples — each gets `assets/<modid>/items/<path>.json` plus a model and texture.
5. **Original procedural placeholders** where neither SF4 nor redistributable MIT art matches. Paths follow typical remake layouts so a **client-side remake pack** can still override.

**Credits / art policy:** SF4 CC may be vendored as base art; ARR remake packs are **not** committed. See `THIRD_PARTY.md`, `ATTRIBUTION.md`, `generated/sf4_mapping.md`, and `generated/arr_blocked_ids.md`.

## Layout

```
pack.mcmeta
pack.png
ATTRIBUTION.md
assets/
  slimefun/{items,models,textures,blockstates}/
  <addon-modid>/{items,models,textures,blockstates}/
vendor/sf4/mapped/<modid>/*.png
generated/
  inventory.json
  covered-ids.txt
  sf4_mapping.json
tools/
  generate_pack.py
  apply_sf4_base.py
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
python3 tools/generate_pack.py          # re-applies vendor/sf4/mapped when present
python3 tools/apply_sf4_base.py /path/to/Sft4.zip   # refresh mapping from SF4 zip
python3 tools/apply_sf4_base.py --from-vendor       # re-copy vendored PNGs only
python3 tools/validate_pack.py
```

## Planned merge sources (not vendored)

| Source | License | Status |
| --- | --- | --- |
| **SF4** | CC BY-SA 4.0 | **Vendored as Bound* base** (mapped; no CIT runtime) |
| **To Infinity** | ARR | Blocked — client optional; not in this repo (includes Galactifun overlays) |
| **EpicTech: Slimefun Chronicles** | ARR | Blocked — client optional; not in this repo |
| **xMikux / Infinity OptiFine / 1.21.5+ remake** | Mixed / ARR | Blocked — install client-side for art; see `THIRD_PARTY.md` |
| **Official Slimefun Resourcepack** | MIT | Merged (+ addon reuse/derive where IDs match) |

### Remake path alignment

Addon placeholders use remake-compatible folders/namespaces (`tools/remake_path_index.json` — path metadata only). NeoForge `items/<id>.json` stay under the registered mod id (e.g. `exoticgarden:…`) while models/textures may live under the remake alias (`exotic_garden:…`) so dropping a remake pack client-side overrides art without changing item IDs.

## Sibling repos

- [slimefun4-neoforge](https://github.com/ImAZEre/slimefun4-neoforge)
- [slimefun-addons-neoforge](https://github.com/ImAZEre/slimefun-addons-neoforge)

## Status

Playable coverage pack: SF4 CC base textures where mapped, official MIT + MIT reuse/derive elsewhere, and remake-aligned category placeholders for the rest. ARR packs stay blocked from this repo.
