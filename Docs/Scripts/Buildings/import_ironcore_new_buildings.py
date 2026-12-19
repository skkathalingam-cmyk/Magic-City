import json
import os
import re
import unreal

PROCESSED_FBX_DIR = r"C:\Games\magic-city\Asset_Library\01_Raw\Buildings\Processed_FBX"
RAW_GLB_DIR = r"C:\Games\magic-city\Asset_Library\01_Raw\Buildings"
DEST_ROOT = "/Game/IronCore/Meshes/Buildings"
MASTER_MATERIAL_PATH = "/Game/IronCore/Materials/M_Master_Building"
MI_DEST_DIR = "/Game/IronCore/Materials/Buildings"
REPORT_JSON_PATH = r"C:\Games\magic-city\Docs\Reports\new_buildings_import_report.json"

# (folder_name, source_path, is_fbx, combine_meshes)
IMPORT_SPECS = [
    ("Bldg_01", os.path.join(PROCESSED_FBX_DIR, "Bldg_01.fbx"), True, False),
    ("Bldg_02", os.path.join(PROCESSED_FBX_DIR, "Bldg_02.fbx"), True, False),
    ("Bldg_03", os.path.join(PROCESSED_FBX_DIR, "Bldg_03.fbx"), True, True),
    ("Bldg_04", os.path.join(RAW_GLB_DIR, "Bldg_04.glb"), False, False),
    ("Bldg_05", os.path.join(RAW_GLB_DIR, "Bldg_05.glb"), False, False),
    ("Bldg_06", os.path.join(RAW_GLB_DIR, "Bldg_06.glb"), False, False),
    ("Bldg_07", os.path.join(RAW_GLB_DIR, "Bldg_07.glb"), False, False),
    ("Bldg_08", os.path.join(PROCESSED_FBX_DIR, "Bldg_08.fbx"), True, False),
    ("Bldg_09", os.path.join(PROCESSED_FBX_DIR, "Bldg_09.fbx"), True, False),
]


def ensure_dir(content_dir: str):
    if not unreal.EditorAssetLibrary.does_directory_exist(content_dir):
        unreal.EditorAssetLibrary.make_directory(content_dir)


def sanitize_asset_name(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_]", "_", name)
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    return cleaned or "Mat"


def ensure_collision(static_mesh: unreal.StaticMesh, sm_subsystem) -> str:
    if sm_subsystem is not None:
        count = sm_subsystem.get_simple_collision_count(static_mesh)
        if count > 0:
            return f"existing({count})"
        if os.environ.get("IRONCORE_COLLISION_ONLY", "0") != "1":
            sm_subsystem.set_convex_decomposition_collisions(static_mesh, 4, 16, 100000)
            new_count = sm_subsystem.get_simple_collision_count(static_mesh)
            if new_count > 0:
                return f"generated_convex({new_count})"
        # Fallback to bounding-box simple collision when VHACD produces 0 hulls (e.g. open shells)
        sm_subsystem.add_simple_collisions(static_mesh, unreal.ScriptingCollisionShapeType.BOX)
        box_count = sm_subsystem.get_simple_collision_count(static_mesh)
        if box_count > 0:
            return f"generated_box({box_count})"

    if hasattr(unreal, "EditorStaticMeshLibrary"):
        try:
            count = unreal.EditorStaticMeshLibrary.get_simple_collision_count(static_mesh)
            if count > 0:
                return f"existing({count})"
            unreal.EditorStaticMeshLibrary.set_convex_decomposition_collisions(static_mesh, 4, 16, 100000)
            new_count = unreal.EditorStaticMeshLibrary.get_simple_collision_count(static_mesh)
            return f"generated({new_count})"
        except Exception as exc:
            unreal.log_warning(f"[NewBldgImport] EditorStaticMeshLibrary collision fallback failed: {exc}")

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
    return "missing(0)"


def build_fbx_import_options(combine_meshes: bool) -> unreal.FbxImportUI:
    options = unreal.FbxImportUI()
    options.set_editor_property("import_mesh", True)
    options.set_editor_property("import_as_skeletal", False)
    options.set_editor_property("import_materials", True)
    options.set_editor_property("import_textures", True)

    sm_data = options.get_editor_property("static_mesh_import_data")
    sm_data.set_editor_property("combine_meshes", combine_meshes)
    sm_data.set_editor_property("auto_generate_collision", True)
    return options


def import_building_kit(folder_name: str, src_path: str, is_fbx: bool, combine_meshes: bool, asset_tools):
    if not os.path.exists(src_path):
        raise FileNotFoundError(f"Missing source asset: {src_path}")

    dest_path = f"{DEST_ROOT}/{folder_name}"
    ensure_dir(dest_path)

    task = unreal.AssetImportTask()
    task.filename = src_path
    task.destination_path = dest_path
    task.automated = True
    task.replace_existing = True
    task.save = True
    if is_fbx:
        task.options = build_fbx_import_options(combine_meshes)

    unreal.log(f"[NewBldgImport] Importing {src_path} -> {dest_path} (is_fbx={is_fbx}, combine_meshes={combine_meshes})")
    asset_tools.import_asset_tasks([task])
    return dest_path


def classify_material_textures(orig_mat):
    """Extract (base_color_tex, emissive_tex) from an imported Material or MaterialInstance."""
    if orig_mat is None:
        return None, None

    base_color_tex = None
    emissive_tex = None
    mel = unreal.MaterialEditingLibrary

    # 1. If MaterialInstance (typical for glTF/GLB Interchange imports), inspect texture_parameter_values
    if isinstance(orig_mat, unreal.MaterialInstance):
        try:
            tex_params = orig_mat.get_editor_property("texture_parameter_values")
            for tp in tex_params:
                pname = str(tp.parameter_info.name).lower()
                tex = tp.parameter_value
                if tex is None:
                    continue
                if any(k in pname for k in ("emissive", "emit", "glow")):
                    if emissive_tex is None:
                        emissive_tex = tex
                elif any(k in pname for k in ("basecolor", "base_color", "albedo", "diffuse", "color")):
                    if base_color_tex is None:
                        base_color_tex = tex
        except Exception as exc:
            unreal.log_warning(f"[NewBldgImport] Failed reading texture_parameter_values on {orig_mat.get_name()}: {exc}")

    # 2. Check used textures (works for both Material and MaterialInstance)
    used_textures = []
    try:
        used_textures = list(mel.get_used_textures(orig_mat) or [])
    except Exception:
        used_textures = []

    non_utility_textures = []
    for tex in used_textures:
        if tex is None:
            continue
        tname = tex.get_name().lower()
        if any(k in tname for k in ("emissive", "emit", "glow", "_em")):
            if emissive_tex is None:
                emissive_tex = tex
        elif any(k in tname for k in ("basecolor", "base_color", "albedo", "diffuse", "_bc", "_col", "color")):
            if base_color_tex is None:
                base_color_tex = tex
        elif any(k in tname for k in ("normal", "_nrm", "_norm", "rough", "metal", "orm", "occlusion", "_ao", "specular")):
            continue
        else:
            non_utility_textures.append(tex)

    # Fallback: if BaseColor_Tex is still None and we have an unclassified texture, use the first one
    if base_color_tex is None and non_utility_textures:
        base_color_tex = non_utility_textures[0]

    return base_color_tex, emissive_tex


def get_or_create_mi(mi_name: str, master_mat: unreal.Material, asset_tools) -> unreal.MaterialInstanceConstant:
    mi_path = f"{MI_DEST_DIR}/{mi_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(mi_path):
        mi = unreal.EditorAssetLibrary.load_asset(mi_path)
        if isinstance(mi, unreal.MaterialInstanceConstant):
            return mi

    factory = unreal.MaterialInstanceConstantFactoryNew()
    mi = asset_tools.create_asset(mi_name, MI_DEST_DIR, unreal.MaterialInstanceConstant, factory)
    if mi is None:
        raise RuntimeError(f"Failed to create MaterialInstanceConstant at {mi_path}")
    unreal.MaterialEditingLibrary.set_material_instance_parent(mi, master_mat)
    return mi


def assign_master_material_instances(folder_name: str, dest_path: str, master_mat, asset_tools, sm_subsystem, mi_cache: dict):
    mel = unreal.MaterialEditingLibrary
    assets = sorted(unreal.EditorAssetLibrary.list_assets(dest_path, recursive=True, include_folder=False))

    mesh_records = []
    existing_col = 0
    generated_col = 0
    missing_col = 0
    mi_assigned_slots = 0

    for asset_path in assets:
        asset = unreal.EditorAssetLibrary.load_asset(asset_path)
        if not isinstance(asset, unreal.StaticMesh):
            if asset:
                unreal.EditorAssetLibrary.save_asset(asset_path, only_if_is_dirty=False)
            continue

        col_status = ensure_collision(asset, sm_subsystem)
        if col_status.startswith("existing"):
            existing_col += 1
        elif col_status.startswith("generated"):
            generated_col += 1
        else:
            missing_col += 1

        static_materials = list(asset.get_editor_property("static_materials") or [])
        num_slots = len(static_materials)
        slot_summaries = []

        for slot_idx in range(num_slots):
            orig_mat = asset.get_material(slot_idx)
            if orig_mat is None:
                continue

            orig_path = orig_mat.get_path_name()
            # If already an MI in MI_DEST_DIR parented to M_Master_Building, reuse
            if orig_path.startswith(MI_DEST_DIR + "/"):
                mi_cache[orig_path] = orig_mat
                slot_summaries.append({"slot": slot_idx, "mi": orig_path, "reused": True})
                continue

            if orig_path in mi_cache:
                mi = mi_cache[orig_path]
            else:
                base_tex, emissive_tex = classify_material_textures(orig_mat)
                orig_name = sanitize_asset_name(orig_mat.get_name())
                mi_name = f"MI_{folder_name}_{orig_name}"
                # Keep asset name reasonably short for Unreal path limits
                if len(mi_name) > 80:
                    mi_name = mi_name[:80]

                mi = get_or_create_mi(mi_name, master_mat, asset_tools)
                mel.set_material_instance_parent(mi, master_mat)

                if base_tex is not None:
                    mel.set_material_instance_texture_parameter_value(mi, "BaseColor_Tex", base_tex)
                if emissive_tex is not None:
                    mel.set_material_instance_texture_parameter_value(mi, "Emissive_Tex", emissive_tex)
                    mel.set_material_instance_scalar_parameter_value(mi, "Night_Emissive_Multiplier", 1.0)
                else:
                    mel.set_material_instance_scalar_parameter_value(mi, "Night_Emissive_Multiplier", 0.0)

                mel.update_material_instance(mi)
                unreal.EditorAssetLibrary.save_loaded_asset(mi, only_if_is_dirty=False)
                mi_cache[orig_path] = mi
                unreal.log(
                    f"[NewBldgMat] Created/Updated {mi.get_path_name()} | "
                    f"BaseColor={base_tex.get_name() if base_tex else 'None'} | "
                    f"Emissive={emissive_tex.get_name() if emissive_tex else 'None'} | "
                    f"NightMult={1.0 if emissive_tex else 0.0}"
                )

            asset.set_material(slot_idx, mi)
            mi_assigned_slots += 1
            slot_summaries.append({"slot": slot_idx, "mi": mi.get_path_name()})

        unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False)

        bounds = asset.get_bounds()
        origin = bounds.origin
        extent = bounds.box_extent
        size_x = round(extent.x * 2.0, 2)
        size_y = round(extent.y * 2.0, 2)
        size_z = round(extent.z * 2.0, 2)
        min_z = round(origin.z - extent.z, 2)
        max_z = round(origin.z + extent.z, 2)

        mesh_records.append(
            {
                "asset_path": asset.get_path_name().split(".")[0],
                "name": asset.get_name(),
                "collision": col_status,
                "material_slots": num_slots,
                "size_cm": [size_x, size_y, size_z],
                "min_z": min_z,
                "max_z": max_z,
            }
        )

    return {
        "folder": folder_name,
        "dest_path": dest_path,
        "mesh_count": len(mesh_records),
        "existing_col": existing_col,
        "generated_col": generated_col,
        "missing_col": missing_col,
        "mi_assigned_slots": mi_assigned_slots,
        "meshes": mesh_records,
    }


def main():
    ensure_dir(DEST_ROOT)
    ensure_dir(MI_DEST_DIR)

    if not unreal.EditorAssetLibrary.does_asset_exist(MASTER_MATERIAL_PATH):
        raise RuntimeError(f"Missing master material: {MASTER_MATERIAL_PATH}")
    master_mat = unreal.EditorAssetLibrary.load_asset(MASTER_MATERIAL_PATH)
    if not isinstance(master_mat, unreal.Material):
        raise RuntimeError(f"Asset at {MASTER_MATERIAL_PATH} is not a Material")

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    sm_subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)

    mi_cache = {}
    folder_reports = []

    collision_only = os.environ.get("IRONCORE_COLLISION_ONLY", "0") == "1"
    for folder_name, src_path, is_fbx, combine_meshes in IMPORT_SPECS:
        if collision_only:
            dest_path = f"{DEST_ROOT}/{folder_name}"
        else:
            dest_path = import_building_kit(folder_name, src_path, is_fbx, combine_meshes, asset_tools)
        report = assign_master_material_instances(folder_name, dest_path, master_mat, asset_tools, sm_subsystem, mi_cache)
        folder_reports.append(report)
        unreal.log(
            f"[NewBldgSummary] {folder_name}: {report['mesh_count']} meshes | "
            f"col(existing={report['existing_col']}, gen={report['generated_col']}, miss={report['missing_col']}) | "
            f"slots_assigned={report['mi_assigned_slots']}"
        )

    # Count unique MaterialInstances created/used in MI_DEST_DIR
    all_mis = unreal.EditorAssetLibrary.list_assets(MI_DEST_DIR, recursive=True, include_folder=False)
    summary = {
        "total_static_meshes": sum(r["mesh_count"] for r in folder_reports),
        "total_material_instances_in_dir": len(all_mis),
        "folders": folder_reports,
    }

    with open(REPORT_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    unreal.log(
        f"[NewBldgImport] ALL DONE: {summary['total_static_meshes']} StaticMeshes, "
        f"{summary['total_material_instances_in_dir']} MaterialInstances in {MI_DEST_DIR}. "
        f"Report saved to {REPORT_JSON_PATH}"
    )


if __name__ == "__main__":
    main()
