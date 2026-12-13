import os
import unreal

SRC_DIR = r"C:\Games\magic-city\Asset_Library\Roads & Street Props"
DEST_PATH = "/Game/IronCore/Meshes/Roads"

GLB_FILES = [
    "road_closed_sign.glb",
    "road_complete.glb",
    "road_intersection.glb",
    "street_asset_pack.glb",
]


def has_simple_collision(static_mesh: unreal.StaticMesh, sm_subsystem: unreal.StaticMeshEditorSubsystem) -> bool:
    return sm_subsystem.get_simple_collision_count(static_mesh) > 0


def ensure_collision(static_mesh: unreal.StaticMesh, sm_subsystem: unreal.StaticMeshEditorSubsystem) -> str:
    count = sm_subsystem.get_simple_collision_count(static_mesh)
    if count > 0:
        return f"existing({count})"
    # Auto-generate convex collision when missing
    sm_subsystem.set_convex_decomposition_collisions(static_mesh, 4, 16, 100000)
    new_count = sm_subsystem.get_simple_collision_count(static_mesh)
    return f"generated({new_count})"


def main():
    if not unreal.EditorAssetLibrary.does_directory_exist(DEST_PATH):
        unreal.EditorAssetLibrary.make_directory(DEST_PATH)

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    sm_subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)

    tasks = []
    for fname in GLB_FILES:
        full_src = os.path.join(SRC_DIR, fname)
        if not os.path.exists(full_src):
            raise FileNotFoundError(f"Missing source GLB: {full_src}")

        task = unreal.AssetImportTask()
        task.filename = full_src
        task.destination_path = DEST_PATH
        task.automated = True
        task.replace_existing = True
        task.save = True
        tasks.append(task)

    asset_tools.import_asset_tasks(tasks)

    imported_assets = unreal.EditorAssetLibrary.list_assets(DEST_PATH, recursive=True, include_folder=False)
    mesh_count = 0
    saved_paths = []

    for asset_path in imported_assets:
        asset = unreal.EditorAssetLibrary.load_asset(asset_path)
        if isinstance(asset, unreal.StaticMesh):
            mesh_count += 1
            col_status = ensure_collision(asset, sm_subsystem)
            unreal.log(f"[RoadImport] StaticMesh: {asset_path} | collision={col_status}")
        if asset:
            unreal.EditorAssetLibrary.save_asset(asset_path, only_if_is_dirty=False)
            saved_paths.append(asset_path)

    unreal.log(f"[RoadImport] Completed: {mesh_count} StaticMeshes, {len(saved_paths)} total assets saved in {DEST_PATH}.")


if __name__ == "__main__":
    main()
