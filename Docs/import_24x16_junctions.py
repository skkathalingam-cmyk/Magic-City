import unreal

FBX_PATH = r"C:\Games\magic-city\Asset_Library\03_Exports\Roads\IronCore\IronCore_24x16Junctions.fbx"
DEST_PATH = "/Game/IronCore/Meshes/Roads/CleanJunctions_v7"
REF_MAT_PATH = "/Game/IronCore/Meshes/Roads/road_complete/Materials/RoadAtlas.RoadAtlas"


def run():
    unreal.EditorAssetLibrary.make_directory(DEST_PATH)
    task = unreal.AssetImportTask()
    task.filename = FBX_PATH
    task.destination_path = DEST_PATH
    task.automated = True
    task.save = True
    task.replace_existing = True

    opts = unreal.FbxImportUI()
    opts.import_mesh = True
    opts.import_textures = False
    opts.import_materials = False
    opts.import_as_skeletal = False
    opts.static_mesh_import_data.combine_meshes = False
    opts.static_mesh_import_data.auto_generate_collision = False
    opts.static_mesh_import_data.generate_lightmap_u_vs = True
    task.options = opts
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

    road_mat = unreal.load_asset(REF_MAT_PATH)
    for name in ["SM_24x16_4Way_Clean", "SM_24x16_TJunc_Clean", "SM_Road24m_2Repeat"]:
        mesh_path = f"{DEST_PATH}/{name}.{name}"
        sm = unreal.load_asset(mesh_path)
        if not sm:
            unreal.log_error(f"Missing {mesh_path}")
            continue
        if road_mat:
            sm.set_material(0, road_mat)
        body = sm.get_editor_property("body_setup")
        if body:
            body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        nanite_settings = sm.get_editor_property("nanite_settings")
        if nanite_settings:
            nanite_settings.enabled = True
            sm.set_editor_property("nanite_settings", nanite_settings)
        unreal.EditorAssetLibrary.save_asset(mesh_path)


run()
