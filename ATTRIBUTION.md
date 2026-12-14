# Attribution

## SF4 — Slimefun Texture Pack (base art)

This pack vendors selected textures from **SF4** as Bound* base art (no OptiFine/CIT required at runtime).

| Field | Value |
| --- | --- |
| Project | [SF4 on Modrinth](https://modrinth.com/resourcepack/sf4) (`slug: sf4`) |
| Upstream source | [github.com/6512345/sf4](https://github.com/6512345/sf4) |
| License | **CC BY-SA 4.0** (Creative Commons Attribution-ShareAlike 4.0 International) — full text in `licenses/SF4_CC-BY-SA-4.0.txt` |
| Pack credits (from uploaded zip `pack.mcmeta`) | `v14.1 3/30/24 By 6512345` |
| Texture author notes (CIT model JSON `author` fields) | `winicu` |
| Modrinth license field | `CC-BY-SA-4.0` (verified 2026-12-07) |

**Adaptation:** OptiFine/CIT `.properties` + PNGs under `assets/minecraft/optifine/cit/` were mapped to NeoForge Bound* item/block texture paths under `assets/<modid>/…` for Minecraft **26.3** (`pack_format` min `[97,1]`). The NeoForge pack does **not** ship or require CIT/OptiFine.

**ShareAlike:** SF4-derived PNGs under `vendor/sf4/mapped/` and the corresponding replaced files in `assets/` remain under CC BY-SA 4.0. See `THIRD_PARTY.md` and `generated/sf4_mapping.md` for counts.

## Official Slimefun Resourcepack (MIT)

See `THIRD_PARTY.md` and `licenses/OFFICIAL_SLIMEFUN_RESOURCEPACK_MIT.txt`.

## Galactifun textures (original procedural)

| Field | Value |
| --- | --- |
| Upstream addon | [Slimefun-Addon-Community/Galactifun](https://github.com/Slimefun-Addon-Community/Galactifun) (**GPL-3.0** code; **no PNG resource pack** in-repo or linked) |
| Candidate remake art | [To Infinity](https://modrinth.com/resourcepack/to-infinity) lists Galactifun machine overlays — **ARR**, blocked from this repo |
| SF4 / official MIT | No Galactifun CIT/texture matches found |
| Decision | **Do not vendor** ARR/unclear art. Ship **original procedural 16×16** textures under `assets/galactifun/` (space-themed palettes + silhouettes), mapped to NeoForge Bound* IDs for Minecraft **26.3** |
| Generator | `tools/generate_pack.py` + `tools/refresh_galactifun.py` |
