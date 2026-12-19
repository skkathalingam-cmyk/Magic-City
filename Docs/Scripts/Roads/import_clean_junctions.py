import unreal

FBX_PATH = r"C:\Games\magic-city\Asset_Library\03_Exports\Roads\IronCore\IronCore_CleanDualJunctions.fbx"
SIGN_FBX = r"C:\Games\magic-city\Asset_Library\03_Exports\Roads\IronCore\SM_UTurn_Signboard.fbx"
DEST_PATH = "/Game/IronCore/Meshes/Roads/CleanJunctions_v7"
SIGN_DEST = "/Game/IronCore/Meshes/Roads/CleanJunctions_v7/Signboard"
REF_MAT_PATH = "/Game/IronCore/Meshes/Roads/road_complete/Materials/RoadAtlas.RoadAtlas"


def import_fbx(fbx_path, dest_path, import_mats=False):
    unreal.EditorAssetLibrary.make_directory(dest_path)
    task = unreal.AssetImportTask()
    task.filename = fbx_path
    task.destination_path = dest_path
    task.automated = True
    task.save = True
    task.replace_existing = True

    opts = unreal.FbxImportUI()
    opts.import_mesh = True
    opts.import_textures = import_mats
    opts.import_materials = import_mats
    opts.import_as_skeletal = False
    opts.static_mesh_import_data.combine_meshes = False
    opts.static_mesh_import_data.auto_generate_collision = False
    opts.static_mesh_import_data.generate_lightmap_u_vs = True
    task.options = opts
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])


def setup_mesh(mesh_path, road_mat=None):
    sm = unreal.load_asset(mesh_path)
    if not sm:
        unreal.log_error(f"Missing imported mesh: {mesh_path}")
        return
    if road_mat:
        sm.set_material(0, road_mat)
    body = sm.get_editor_property("body_setup")
    if body:
        body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    nanite_settings = sm.get_editor_property("nanite_settings")
    if nanite_settings:
        nanite_settings.enabled = False
        sm.set_editor_property("nanite_settings", nanite_settings)
    unreal.EditorAssetLibrary.save_asset(mesh_path)


def run():
    import_fbx(FBX_PATH, DEST_PATH, import_mats=False)
    import_fbx(SIGN_FBX, SIGN_DEST, import_mats=True)

    road_mat = unreal.load_asset(REF_MAT_PATH)
    for name in ["SM_Single_4Way_Clean", "SM_Dual_4Way_Clean", "SM_Dual_TJunc_Clean", "SM_Dual_T_DualArm_Clean"]:
        setup_mesh(f"{DEST_PATH}/{name}.{name}", road_mat=road_mat)

    setup_mesh(f"{SIGN_DEST}/SM_UTurn_Signboard.SM_UTurn_Signboard", road_mat=None)


run()
