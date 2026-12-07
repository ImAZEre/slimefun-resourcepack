#!/usr/bin/env python3
"""Map SF4 OptiFine/CIT textures onto NeoForge Bound* pack paths.

SF4 (https://modrinth.com/resourcepack/sf4) is CC-BY-SA-4.0. This script extracts
CIT `.properties` + PNGs and replaces matching Bound* layer0/cube textures in
`assets/`. Unmatched Bound* IDs keep procedural placeholders / MIT official art.

Usage:
  python3 tools/apply_sf4_base.py [/path/to/Sft4.zip|/path/to/extracted]
"""

from __future__ import annotations

import json
import re
import shutil
import sys
import tempfile
import zipfile
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
ASSETS = REPO_ROOT / "assets"
VENDOR = REPO_ROOT / "vendor" / "sf4"
GENERATED = REPO_ROOT / "generated"

# Bukkit UPPER_SNAKE → NeoForge path when names diverge.
ID_ALIASES: dict[str, tuple[str, str]] = {
    # infinityexpansion registers the sword as infinity_blade
    "infinity_sword": ("infinityexpansion", "infinity_blade"),
    # SF4 ships this under addons/sf_battle but NeoForge has it on BNG
    "enriched_uranium": ("betternucleargenerator", "enriched_uranium"),
}

# Prefer these namespaces when the same path exists in multiple mods.
NS_PRIORITY = (
    "slimefun",
    "infinityexpansion",
    "betternucleargenerator",
    "exoticgarden",
    "dynatech",
    "fluffymachines",
    "foxymachines",
    "gastronomicon",
    "mechanization",
    "supreme",
)


def parse_properties(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        out[key.strip()] = val.strip()
    return out


def resolve_cit_png(prop_path: Path, props: dict[str, str]) -> Path | None:
    """Resolve the primary PNG for a CIT properties file."""
    directory = prop_path.parent

    def exists(name: str) -> Path | None:
        name = name.strip()
        if not name:
            return None
        stem = Path(name).name
        if stem.endswith(".png"):
            stem = stem[:-4]
        for cand in (directory / f"{stem}.png", directory / Path(name).name):
            if cand.is_file():
                return cand
        return None

    if "texture" in props:
        hit = exists(props["texture"])
        if hit:
            return hit

    if "model" in props:
        model_name = props["model"]
        model_json = directory / f"{model_name}.json"
        if model_json.is_file():
            try:
                data = json.loads(model_json.read_text(encoding="utf-8", errors="ignore"))
            except json.JSONDecodeError:
                data = {}
            textures = data.get("textures") or {}
            for key in ("layer0", "all", "particle", "texture"):
                if key in textures:
                    hit = exists(str(textures[key]))
                    if hit:
                        return hit
            # any local texture ref
            for val in textures.values():
                hit = exists(str(val))
                if hit:
                    return hit
        hit = exists(model_name)
        if hit:
            return hit

    # fallback: same stem as properties
    hit = exists(prop_path.stem)
    return hit


def index_pack_items() -> dict[str, list[str]]:
    """path → [namespaces] for every assets/<ns>/items/<path>.json"""
    index: dict[str, list[str]] = defaultdict(list)
    if not ASSETS.is_dir():
        return {}
    for ns_dir in ASSETS.iterdir():
        items = ns_dir / "items"
        if not items.is_dir():
            continue
        for item in items.glob("*.json"):
            index[item.stem].append(ns_dir.name)
    for path, nss in index.items():
        index[path] = sorted(
            nss,
            key=lambda n: (NS_PRIORITY.index(n) if n in NS_PRIORITY else 99, n),
        )
    return dict(index)


def pick_target(sf_id: str, prop_path: Path, index: dict[str, list[str]]) -> tuple[str, str] | None:
    lower = sf_id.lower()
    if lower in ID_ALIASES:
        ns, path = ID_ALIASES[lower]
        if (ASSETS / ns / "items" / f"{path}.json").is_file():
            return ns, path

    # Hint namespace from CIT folder
    parts = prop_path.parts
    hint = None
    if "infinity_expansion" in parts:
        hint = "infinityexpansion"
    elif "sf_battle" in parts:
        hint = "betternucleargenerator"

    nss = index.get(lower, [])
    if not nss:
        return None
    if hint and hint in nss:
        return hint, lower
    return nss[0], lower


def texture_files_for_item(ns: str, path: str) -> list[Path]:
    """Return PNG paths referenced by the item (and block) models."""
    item_file = ASSETS / ns / "items" / f"{path}.json"
    if not item_file.is_file():
        return []
    try:
        item = json.loads(item_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []

    pngs: list[Path] = []
    seen: set[Path] = set()

    def add_from_model(model_ns: str, model_rel: str) -> None:
        model_path = ASSETS / model_ns / "models" / f"{model_rel}.json"
        if not model_path.is_file():
            return
        try:
            model = json.loads(model_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return
        for val in (model.get("textures") or {}).values():
            if not isinstance(val, str) or ":" not in val:
                continue
            tns, trel = val.split(":", 1)
            png = ASSETS / tns / "textures" / f"{trel}.png"
            if png.is_file() and png not in seen:
                seen.add(png)
                pngs.append(png)

    model_ref = (item.get("model") or {}).get("model")
    if isinstance(model_ref, str) and ":" in model_ref:
        mns, mrel = model_ref.split(":", 1)
        add_from_model(mns, mrel)

    block_model = ASSETS / ns / "models" / "block" / f"{path}.json"
    if block_model.is_file():
        add_from_model(ns, f"block/{path}")

    return pngs


def extract_zip(zip_path: Path, dest: Path) -> Path:
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(dest)
    # find cit root
    for cand in dest.rglob("optifine/cit"):
        if cand.is_dir():
            return cand
    raise SystemExit(f"No assets/minecraft/optifine/cit found in {zip_path}")


def collect_sf4_entries(cit_root: Path) -> list[dict]:
    entries: list[dict] = []
    for prop in sorted(cit_root.rglob("*.properties")):
        props = parse_properties(prop.read_text(encoding="utf-8", errors="ignore"))
        sf_id = None
        for key, val in props.items():
            if key.endswith("slimefun_item") or key.endswith(":slimefun_item"):
                sf_id = val
                break
        if not sf_id:
            continue
        png = resolve_cit_png(prop, props)
        entries.append(
            {
                "sf_id": sf_id,
                "prop": str(prop.relative_to(cit_root)).replace("\\", "/"),
                "png": png,
            }
        )
    return entries


def apply(sf4_source: Path) -> dict:
    tmp: tempfile.TemporaryDirectory[str] | None = None
    try:
        if sf4_source.is_file() and sf4_source.suffix.lower() == ".zip":
            tmp = tempfile.TemporaryDirectory(prefix="sf4-")
            cit_root = extract_zip(sf4_source, Path(tmp.name))
        elif sf4_source.is_dir():
            cit = list(sf4_source.rglob("optifine/cit"))
            if not cit:
                raise SystemExit(f"No optifine/cit under {sf4_source}")
            cit_root = cit[0]
        else:
            raise SystemExit(f"SF4 source not found: {sf4_source}")

        index = index_pack_items()
        entries = collect_sf4_entries(cit_root)

        mapped: list[dict] = []
        unmatched_sf4: list[dict] = []
        missing_png: list[str] = []
        replaced_files = 0

        VENDOR.mkdir(parents=True, exist_ok=True)
        # clear previous vendored mapped textures
        vendor_tex = VENDOR / "mapped"
        if vendor_tex.exists():
            shutil.rmtree(vendor_tex)
        vendor_tex.mkdir(parents=True)

        for entry in entries:
            sf_id = entry["sf_id"]
            png: Path | None = entry["png"]
            if png is None or not png.is_file():
                missing_png.append(entry["prop"])
                unmatched_sf4.append(
                    {"sf_id": sf_id, "prop": entry["prop"], "reason": "missing_png"}
                )
                continue

            target = pick_target(sf_id, cit_root / entry["prop"], index)
            if not target:
                unmatched_sf4.append(
                    {"sf_id": sf_id, "prop": entry["prop"], "reason": "no_bound_id"}
                )
                continue

            ns, path = target
            dests = texture_files_for_item(ns, path)
            if not dests:
                unmatched_sf4.append(
                    {
                        "sf_id": sf_id,
                        "prop": entry["prop"],
                        "reason": "no_pack_texture",
                        "bound": f"{ns}:{path}",
                    }
                )
                continue

            # vendor one canonical copy per Bound id
            vendor_png = vendor_tex / ns / f"{path}.png"
            vendor_png.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(png, vendor_png)

            for dest in dests:
                shutil.copy2(png, dest)
                replaced_files += 1

            mapped.append(
                {
                    "sf_id": sf_id,
                    "bound": f"{ns}:{path}",
                    "prop": entry["prop"],
                    "source_png": png.name,
                    "replaced": [str(d.relative_to(REPO_ROOT)).replace("\\", "/") for d in dests],
                }
            )

        # Bound* still without SF4
        mapped_bounds = {m["bound"] for m in mapped}
        still_placeholder: list[str] = []
        covered = GENERATED / "covered-ids.txt"
        if covered.is_file():
            for line in covered.read_text(encoding="utf-8").splitlines():
                iid = line.strip()
                if iid and iid not in mapped_bounds:
                    still_placeholder.append(iid)

        report = {
            "source": str(sf4_source),
            "license": "CC-BY-SA-4.0",
            "modrinth": "https://modrinth.com/resourcepack/sf4",
            "sf4_cit_entries": len(entries),
            "mapped_bound_ids": len(mapped),
            "replaced_texture_files": replaced_files,
            "unmatched_sf4": len(unmatched_sf4),
            "missing_png": len(missing_png),
            "still_placeholder_bound_ids": len(still_placeholder),
            "mapped": mapped,
            "unmatched": unmatched_sf4,
            "still_placeholder_sample": still_placeholder[:50],
        }

        GENERATED.mkdir(parents=True, exist_ok=True)
        (GENERATED / "sf4_mapping.json").write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8"
        )

        # short markdown summary
        md = [
            "# SF4 → Bound* mapping",
            "",
            f"- SF4 CIT entries with `slimefun_item`: **{len(entries)}**",
            f"- Mapped to NeoForge Bound* IDs: **{len(mapped)}**",
            f"- Texture files replaced: **{replaced_files}**",
            f"- SF4 entries without Bound* match: **{len(unmatched_sf4)}**",
            f"- Bound* IDs still on placeholder/MIT (no SF4): **{len(still_placeholder)}**",
            "",
            "License: [CC-BY-SA-4.0](https://creativecommons.org/licenses/by-sa/4.0/) — "
            "see `ATTRIBUTION.md` / `THIRD_PARTY.md`.",
            "",
        ]
        (GENERATED / "sf4_mapping.md").write_text("\n".join(md) + "\n", encoding="utf-8")
        return report
    finally:
        if tmp is not None:
            tmp.cleanup()


def reapply_from_vendor() -> dict:
    """Copy previously vendored mapped PNGs onto current pack texture paths."""
    vendor_tex = VENDOR / "mapped"
    if not vendor_tex.is_dir():
        raise SystemExit(f"Missing vendored SF4 textures at {vendor_tex}")

    mapping_path = GENERATED / "sf4_mapping.json"
    mapped_meta = []
    if mapping_path.is_file():
        mapped_meta = json.loads(mapping_path.read_text(encoding="utf-8")).get("mapped", [])

    replaced = 0
    if mapped_meta:
        for entry in mapped_meta:
            bound = entry["bound"]
            ns, path = bound.split(":", 1)
            src = vendor_tex / ns / f"{path}.png"
            if not src.is_file():
                continue
            for dest in texture_files_for_item(ns, path):
                shutil.copy2(src, dest)
                replaced += 1
    else:
        for src in vendor_tex.rglob("*.png"):
            ns = src.parent.name
            path = src.stem
            for dest in texture_files_for_item(ns, path):
                shutil.copy2(src, dest)
                replaced += 1

    report = {"mode": "vendor_reapply", "replaced_texture_files": replaced}
    print(json.dumps(report, indent=2))
    return report


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] in {"--from-vendor", "--reapply"}:
        reapply_from_vendor()
        return

    default_zip = Path(
        "/cursor/stores/bc-d14b9da9-525d-4b50-86a3-3d7dca282224/uploads/Sft4.zip"
    )
    alt_zip = Path("/cursor/stores/self/uploads/Sft4.zip")
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else (
        default_zip if default_zip.is_file() else alt_zip
    )
    report = apply(source)
    print(
        json.dumps(
            {
                "mapped_bound_ids": report["mapped_bound_ids"],
                "replaced_texture_files": report["replaced_texture_files"],
                "unmatched_sf4": report["unmatched_sf4"],
                "still_placeholder_bound_ids": report["still_placeholder_bound_ids"],
                "sf4_cit_entries": report["sf4_cit_entries"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
