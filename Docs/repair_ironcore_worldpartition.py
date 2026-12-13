import os
import shutil
import unreal

EXT_DIR = r"c:\Games\magic-city\Magic_City\Content\__ExternalActors__\IronCore\Maps\L_IronCore_Main"
BACKUP_DIR = r"c:\Games\magic-city\Magic_City\Saved\Backup_ExternalActors"
MAP_PATH = "/Game/IronCore/Maps/L_IronCore_Main"

BROKEN_PREFIXES = (
    "/Game/IronCore/Meshes/Buildings/Bldg_06",
    "/Game/IronCore/Meshes/Buildings/Bldg_07",
    "/Game/IronCore/Meshes/Buildings/Bldg_08",
)


def main():
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    registry.scan_paths_synchronous(["/Game/__ExternalActors__/IronCore/Maps/L_IronCore_Main"], True)

    assets = registry.get_assets_by_path("/Game/__ExternalActors__/IronCore/Maps/L_IronCore_Main", recursive=True)
    unreal.log(f"[RepairWP] Found {len(assets)} ExternalActor registry entries")

    bad_packages = []
    dep_options = unreal.AssetRegistryDependencyOptions(
        include_soft_package_references=False,
        include_hard_package_references=True,
        include_searchable_names=False,
        include_soft_management_references=False,
        include_hard_management_references=False,
    )

    for ad in assets:
        pkg = str(ad.package_name)
        cls_path = str(ad.asset_class_path.asset_name) if hasattr(ad, "asset_class_path") else str(ad.asset_class)
        reason = None

        if cls_path in ("Object", "None", "", "Default__Object"):
            reason = f"invalid_class({cls_path})"
        else:
            deps = registry.get_dependencies(ad.package_name, dep_options) or []
            for d in deps:
                ds = str(d)
                if any(ds.startswith(p) for p in BROKEN_PREFIXES):
                    reason = f"deleted_dep({ds})"
                    break

        if reason:
            bad_packages.append((pkg, cls_path, reason))

    unreal.log(f"[RepairWP] Identified {len(bad_packages)} corrupt/orphaned ExternalActors")
    os.makedirs(BACKUP_DIR, exist_ok=True)
    moved = 0
    for pkg, cls_path, reason in bad_packages:
        rel = pkg.replace("/Game/__ExternalActors__/IronCore/Maps/L_IronCore_Main/", "").replace("/", os.sep) + ".uasset"
        src = os.path.join(EXT_DIR, rel)
        dst = os.path.join(BACKUP_DIR, rel)
        unreal.log_warning(f"[RepairWP] Backing up & removing {pkg} ({reason})")
        if os.path.exists(src):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.move(src, dst)
            moved += 1
        else:
            unreal.log_warning(f"[RepairWP] File not found on disk: {src}")

    unreal.log(f"[RepairWP] Moved {moved} corrupt/orphaned ExternalActor files to {BACKUP_DIR}")

    # Load and re-save L_IronCore_Main to refresh WorldPartition descriptors
    if unreal.EditorAssetLibrary.does_asset_exist(MAP_PATH):
        unreal.EditorLoadingAndSavingUtils.load_map(MAP_PATH)
        saved = unreal.EditorLoadingAndSavingUtils.save_current_level()
        unreal.log(f"[RepairWP] Reloaded and saved {MAP_PATH}: {saved}")


if __name__ == "__main__":
    main()
