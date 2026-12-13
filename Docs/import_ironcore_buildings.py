import os
import unreal

SRC_DIR = r"C:\Games\magic-city\Asset_Library\Buildings\FBX"

BUILDING_KITS = [
    ("NY_Buildings.fbx", "/Game/IronCore/Meshes/Buildings/NY_Buildings"),
    ("Residential_Building_Set.fbx", "/Game/IronCore/Meshes/Buildings/Residential_Building_Set"),
    ("Background_Buildings.fbx", "/Game/IronCore/Meshes/Buildings/Background_Buildings"),
]


def ensure_collision(static_mesh: unreal.StaticMesh, sm_subsystem) -> str:
    if sm_subsystem is not None:
        count = sm_subsystem.get_simple_collision_count(static_mesh)
        if count > 0:
            return f"existing({count})"
        sm_subsystem.set_convex_decomposition_collisions(static_mesh, 4, 16, 100000)
        new_count = sm_subsystem.get_simple_collision_count(static_mesh)
        return f"generated({new_count})"

    if hasattr(unreal, "EditorStaticMeshLibrary"):
        try:
            count = unreal.EditorStaticMeshLibrary.get_simple_collision_count(static_mesh)
            if count > 0:
                return f"existing({count})"
            unreal.EditorStaticMeshLibrary.set_convex_decomposition_collisions(static_mesh, 4, 16, 100000)
            new_count = unreal.EditorStaticMeshLibrary.get_simple_collision_count(static_mesh)
            return f"generated({new_count})"
        except Exception as exc:
            unreal.log_warning(f"[BuildingImport] EditorStaticMeshLibrary collision fallback failed: {exc}")

    body_setup = static_mesh.get_editor_property("body_setup")
    if body_setup is not None:
        agg = body_setup.get_editor_property("agg_geom")
        if agg is not None:
            total = (
                len(agg.get_editor_property("box_elems"))
                + len(agg.get_editor_property("sphere_elems"))
                + len(agg.get_editor_property("sphyl_elems"))
                + len(agg.get_editor_property("convex_elems"))
            )
            return f"existing({total})" if total > 0 else "missing(0)"
    return "unknown"


def build_fbx_import_options() -> unreal.FbxImportUI:
    options = unreal.FbxImportUI()
    options.set_editor_property("import_mesh", True)
    options.set_editor_property("import_as_skeletal", False)
    options.set_editor_property("import_materials", True)
    options.set_editor_property("import_textures", True)

    sm_data = options.get_editor_property("static_mesh_import_data")
    sm_data.set_editor_property("combine_meshes", False)
    sm_data.set_editor_property("auto_generate_collision", True)
    return options


def import_kit(fbx_filename: str, dest_path: str, asset_tools, sm_subsystem):
    full_src = os.path.join(SRC_DIR, fbx_filename)
    if not os.path.exists(full_src):
        raise FileNotFoundError(f"Missing source FBX: {full_src}")

    if not unreal.EditorAssetLibrary.does_directory_exist(dest_path):
        unreal.EditorAssetLibrary.make_directory(dest_path)

    task = unreal.AssetImportTask()
    task.filename = full_src
    task.destination_path = dest_path
    task.automated = True
    task.replace_existing = True
    task.save = True
    task.options = build_fbx_import_options()

    asset_tools.import_asset_tasks([task])

    imported_assets = unreal.EditorAssetLibrary.list_assets(dest_path, recursive=True, include_folder=False)
    mesh_count = 0
    existing_col = 0
    generated_col = 0
    missing_col = 0
    saved_count = 0

    for asset_path in imported_assets:
        asset = unreal.EditorAssetLibrary.load_asset(asset_path)
        if isinstance(asset, unreal.StaticMesh):
            mesh_count += 1
            col_status = ensure_collision(asset, sm_subsystem)
            if col_status.startswith("existing"):
                existing_col += 1
            elif col_status.startswith("generated(0)"):
                missing_col += 1
            else:
                generated_col += 1
            unreal.log(f"[BuildingImport] StaticMesh: {asset_path} | collision={col_status}")
        if asset:
            unreal.EditorAssetLibrary.save_asset(asset_path, only_if_is_dirty=False)
            saved_count += 1

    unreal.log(
        f"[BuildingImport] {fbx_filename} -> {dest_path}: "
        f"{mesh_count} StaticMeshes (existing_col={existing_col}, generated_col={generated_col}, missing_col={missing_col}), "
        f"{saved_count} total assets saved."
    )
    return {
        "fbx": fbx_filename,
        "dest": dest_path,
        "mesh_count": mesh_count,
        "existing_col": existing_col,
        "generated_col": generated_col,
        "missing_col": missing_col,
        "saved_count": saved_count,
    }


def inspect_ny_buildings():
    dest_path = "/Game/IronCore/Meshes/Buildings/NY_Buildings"
    assets = unreal.EditorAssetLibrary.list_assets(dest_path, recursive=True, include_folder=False)
    unreal.log("[NY_Buildings Inspection] Begin")
    results = []
    for asset_path in sorted(assets):
        asset = unreal.EditorAssetLibrary.load_asset(asset_path)
        if isinstance(asset, unreal.StaticMesh):
            bounds = asset.get_bounds()
            origin = bounds.origin
            extent = bounds.box_extent
            min_z = origin.z - extent.z
            max_z = origin.z + extent.z
            size_x = extent.x * 2.0
            size_y = extent.y * 2.0
            size_z = extent.z * 2.0
            info = (
                f"{asset_path} | size=({size_x:.1f}, {size_y:.1f}, {size_z:.1f}) cm | "
                f"origin_z={origin.z:.1f} | extent_z={extent.z:.1f} | min_z={min_z:.1f} | max_z={max_z:.1f}"
            )
            unreal.log(f"[NY_Buildings] {info}")
            results.append(info)
    unreal.log(f"[NY_Buildings Inspection] Total StaticMeshes: {len(results)}")
    return results


def main():
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    sm_subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)

    summaries = []
    for fbx_name, dest_path in BUILDING_KITS:
        summaries.append(import_kit(fbx_name, dest_path, asset_tools, sm_subsystem))

    inspect_ny_buildings()
    unreal.log(f"[BuildingImport] All kits complete: {summaries}")


if __name__ == "__main__":
    main()
