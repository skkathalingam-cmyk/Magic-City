"""Unreal Python script to import bridge and road prop .glb assets.

Run via UnrealEditor-Cmd.exe:
  "C:\\Users\\Sakthi Bala S K\\Epic Games\\UE_5.8\\Engine\\Binaries\\Win64\\UnrealEditor-Cmd.exe" ^
    "C:\\Games\\magic-city\\Magic_City\\Magic_City.uproject" ^
    -run=pythonscript -script="c:\\Games\\magic-city\\Docs\\Scripts\\Roads\\import_ironcore_bridges_props.py"
"""

import json
import os
import unreal

REPORT_JSON_PATH = r"c:\Games\magic-city\Docs\Reports\bridges_props_import_report.json"

IMPORT_SPECS = [
    (
        "bridge_roads",
        r"C:\Games\magic-city\Asset_Library\01_Raw\Roads\modular-bridge\source\bridge roads.glb",
        "/Game/IronCore/Meshes/Roads/Bridges",
    ),
    (
        "road_props",
        r"C:\Games\magic-city\Asset_Library\01_Raw\Roads\street_props\road_props.glb",
        "/Game/IronCore/Meshes/Roads/Props",
    ),
    (
        "traffic__delineator__post_02",
        r"C:\Games\magic-city\Asset_Library\01_Raw\Roads\street_props\traffic__delineator__post_02.glb",
        "/Game/IronCore/Meshes/Roads/Props",
    ),
]


def ensure_dir(content_dir: str) -> None:
    if not unreal.EditorAssetLibrary.does_directory_exist(content_dir):
        unreal.EditorAssetLibrary.make_directory(content_dir)


def get_collision_count(static_mesh: unreal.StaticMesh, sm_subsystem) -> int:
    if sm_subsystem is not None:
        return int(sm_subsystem.get_simple_collision_count(static_mesh))
    if hasattr(unreal, "EditorStaticMeshLibrary"):
        return int(unreal.EditorStaticMeshLibrary.get_simple_collision_count(static_mesh))
    body_setup = static_mesh.get_editor_property("body_setup")
    if body_setup is not None:
        agg = body_setup.get_editor_property("agg_geom")
        if agg is not None:
            return (
                len(agg.get_editor_property("box_elems"))
                + len(agg.get_editor_property("sphere_elems"))
                + len(agg.get_editor_property("sphyl_elems"))
                + len(agg.get_editor_property("convex_elems"))
            )
    return 0


def ensure_collision(static_mesh: unreal.StaticMesh, sm_subsystem) -> tuple[str, int]:
    count = get_collision_count(static_mesh, sm_subsystem)
    if count > 0:
        return f"existing({count})", count

    if sm_subsystem is not None:
        sm_subsystem.set_convex_decomposition_collisions(static_mesh, 4, 16, 100000)
        new_count = int(sm_subsystem.get_simple_collision_count(static_mesh))
        if new_count > 0:
            return f"generated_convex({new_count})", new_count
        sm_subsystem.add_simple_collisions(static_mesh, unreal.ScriptingCollisionShapeType.BOX)
        box_count = int(sm_subsystem.get_simple_collision_count(static_mesh))
        return f"generated_box({box_count})", box_count

    if hasattr(unreal, "EditorStaticMeshLibrary"):
        unreal.EditorStaticMeshLibrary.set_convex_decomposition_collisions(static_mesh, 4, 16, 100000)
        new_count = int(unreal.EditorStaticMeshLibrary.get_simple_collision_count(static_mesh))
        if new_count > 0:
            return f"generated_convex({new_count})", new_count
        unreal.EditorStaticMeshLibrary.add_simple_collisions(static_mesh, unreal.ScriptingCollisionShapeType.BOX)
        box_count = int(unreal.EditorStaticMeshLibrary.get_simple_collision_count(static_mesh))
        return f"generated_box({box_count})", box_count

    return "missing(0)", 0


def compute_bounds_info(static_mesh: unreal.StaticMesh) -> dict:
    bounds = static_mesh.get_bounds()
    origin = bounds.origin
    extent = bounds.box_extent
    size_x = round(extent.x * 2.0, 2)
    size_y = round(extent.y * 2.0, 2)
    size_z = round(extent.z * 2.0, 2)
    min_z = round(origin.z - extent.z, 2)
    max_z = round(origin.z + extent.z, 2)
    if abs(min_z) < 0.5:
        pivot = "bottom"
    elif abs(min_z + size_z * 0.5) < 1.0:
        pivot = "center"
    else:
        pivot = f"offset(min_z={min_z}, max_z={max_z})"
    return {
        "size_cm": [size_x, size_y, size_z],
        "min_z": min_z,
        "max_z": max_z,
        "pivot": pivot,
    }


def main() -> None:
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    sm_subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)

    tasks = []
    for label, src_path, dest_path in IMPORT_SPECS:
        if not os.path.exists(src_path):
            raise FileNotFoundError(f"Missing source GLB: {src_path}")
        ensure_dir(dest_path)

        task = unreal.AssetImportTask()
        task.filename = src_path
        task.destination_path = dest_path
        task.automated = True
        task.replace_existing = True
        task.save = True
        tasks.append(task)
        unreal.log(f"[BridgePropsImport] Queued {label}: {src_path} -> {dest_path}")

    asset_tools.import_asset_tasks(tasks)

    target_folders = [
        ("Bridges", "/Game/IronCore/Meshes/Roads/Bridges"),
        ("Props", "/Game/IronCore/Meshes/Roads/Props"),
    ]

    folder_reports = {}
    total_saved = 0

    for label, folder in target_folders:
        asset_paths = unreal.EditorAssetLibrary.list_assets(folder, recursive=True, include_folder=False)
        mesh_records = []
        existing_col = 0
        generated_col = 0
        missing_col = 0
        saved_in_folder = 0

        for asset_path in sorted(asset_paths):
            asset = unreal.EditorAssetLibrary.load_asset(asset_path)
            if isinstance(asset, unreal.StaticMesh):
                col_status, col_prims = ensure_collision(asset, sm_subsystem)
                if col_status.startswith("existing"):
                    existing_col += 1
                elif col_prims > 0:
                    generated_col += 1
                else:
                    missing_col += 1

                binfo = compute_bounds_info(asset)
                mesh_records.append(
                    {
                        "asset_path": asset.get_path_name().split(".")[0],
                        "name": asset.get_name(),
                        "collision": col_status,
                        "collision_prims": col_prims,
                        **binfo,
                    }
                )
            if asset:
                unreal.EditorAssetLibrary.save_asset(asset_path, only_if_is_dirty=False)
                saved_in_folder += 1

        total_saved += saved_in_folder
        folder_reports[label] = {
            "folder": folder,
            "static_mesh_count": len(mesh_records),
            "total_assets_saved": saved_in_folder,
            "existing_col": existing_col,
            "generated_col": generated_col,
            "missing_col": missing_col,
            "meshes": mesh_records,
        }
        unreal.log(
            f"[BridgePropsImport] {label} ({folder}): {len(mesh_records)} StaticMeshes | "
            f"existing_col={existing_col}, generated_col={generated_col}, missing_col={missing_col} | "
            f"saved={saved_in_folder}"
        )

    summary = {
        "total_static_meshes": sum(r["static_mesh_count"] for r in folder_reports.values()),
        "total_assets_saved": total_saved,
        "folders": folder_reports,
    }
    with open(REPORT_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    unreal.log(
        f"[BridgePropsImport] DONE: {summary['total_static_meshes']} StaticMeshes, "
        f"{summary['total_assets_saved']} assets saved. Report: {REPORT_JSON_PATH}"
    )


if __name__ == "__main__":
    main()
