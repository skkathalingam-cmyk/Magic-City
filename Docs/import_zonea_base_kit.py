import unreal

FBX_PATH = r"C:\Games\magic-city\Asset_Library\03_Exports\Buildings\ZoneA\ZoneA_BaseKit.fbx"
MESH_DEST = "/Game/IronCore/Meshes/ZoneA"
MAT_DEST = "/Game/IronCore/Materials/ZoneA"

MI_SPECS = [
    ("MI_ZoneA_PlazaStone", (0.847, 0.796, 0.722, 1.0), 0.75, 0.0, 0.08),
    ("MI_ZoneA_PodiumConcrete", (0.839, 0.831, 0.808, 1.0), 0.68, 0.0, 0.04),
    ("MI_ZoneA_Asphalt", (0.290, 0.294, 0.282, 1.0), 0.85, 0.0, 0.03),
    ("MI_ZoneA_Hedge", (0.310, 0.420, 0.227, 1.0), 0.85, 0.0, 0.06),
    ("MI_ZoneA_FountainWater", (0.290, 0.537, 0.667, 1.0), 0.10, 0.0, 0.02),
    ("MI_ZoneA_DarkDetail", (0.220, 0.215, 0.205, 1.0), 0.55, 0.25, 0.02),
]


def create_master_material():
    m_path = f"{MAT_DEST}/M_ZoneA_Master"
    if unreal.EditorAssetLibrary.does_asset_exist(m_path):
        unreal.EditorAssetLibrary.delete_asset(m_path)
    at = unreal.AssetToolsHelpers.get_asset_tools()
    mat = at.create_asset("M_ZoneA_Master", MAT_DEST, unreal.Material, unreal.MaterialFactoryNew())
    mel = unreal.MaterialEditingLibrary

    p_col = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -600, -100)
    p_col.set_editor_property("parameter_name", "BaseColor")
    p_col.set_editor_property("default_value", unreal.LinearColor(0.8, 0.8, 0.8, 1.0))

    # Subtle world-aligned grain variation
    wp = mel.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -900, 150)
    noise = mel.create_material_expression(mat, unreal.MaterialExpressionNoise, -700, 150)
    noise.set_editor_property("scale", 0.008)
    noise.set_editor_property("levels", 3)
    mel.connect_material_expressions(wp, "", noise, "Position")

    p_var = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -700, 320)
    p_var.set_editor_property("parameter_name", "NoiseAmount")
    p_var.set_editor_property("default_value", 0.05)

    mul_n = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -500, 200)
    mel.connect_material_expressions(noise, "", mul_n, "A")
    mel.connect_material_expressions(p_var, "", mul_n, "B")

    add_c = mel.create_material_expression(mat, unreal.MaterialExpressionAdd, -300, -50)
    mel.connect_material_expressions(p_col, "", add_c, "A")
    mel.connect_material_expressions(mul_n, "", add_c, "B")
    mel.connect_material_property(add_c, "", unreal.MaterialProperty.MP_BASE_COLOR)

    p_rough = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -300, 120)
    p_rough.set_editor_property("parameter_name", "Roughness")
    p_rough.set_editor_property("default_value", 0.75)
    mel.connect_material_property(p_rough, "", unreal.MaterialProperty.MP_ROUGHNESS)

    p_met = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -300, 240)
    p_met.set_editor_property("parameter_name", "Metallic")
    p_met.set_editor_property("default_value", 0.0)
    mel.connect_material_property(p_met, "", unreal.MaterialProperty.MP_METALLIC)

    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(m_path)
    return mat


def create_material_instances(master):
    at = unreal.AssetToolsHelpers.get_asset_tools()
    mel = unreal.MaterialEditingLibrary
    mis = []
    for name, rgba, rough, met, n_amt in MI_SPECS:
        p = f"{MAT_DEST}/{name}"
        if unreal.EditorAssetLibrary.does_asset_exist(p):
            unreal.EditorAssetLibrary.delete_asset(p)
        mi = at.create_asset(name, MAT_DEST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mi.set_editor_property("parent", master)
        mel.set_material_instance_vector_parameter_value(mi, "BaseColor", unreal.LinearColor(*rgba))
        mel.set_material_instance_scalar_parameter_value(mi, "Roughness", rough)
        mel.set_material_instance_scalar_parameter_value(mi, "Metallic", met)
        mel.set_material_instance_scalar_parameter_value(mi, "NoiseAmount", n_amt)
        unreal.EditorAssetLibrary.save_asset(p)
        mis.append(mi)
    return mis


def run():
    unreal.EditorAssetLibrary.make_directory(MESH_DEST)
    unreal.EditorAssetLibrary.make_directory(MAT_DEST)

    master = create_master_material()
    mis = create_material_instances(master)

    task = unreal.AssetImportTask()
    task.filename = FBX_PATH
    task.destination_path = MESH_DEST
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

    mesh_names = [
        "SM_ZoneA_MainPlaza_Base",
        "SM_ZoneA_ParkingRamp_Block",
        "SM_ZoneA_Courtyard_U",
        "SM_ZoneA_Courtyard_Square",
        "SM_ZoneA_Podium_Block_A",
        "SM_ZoneA_Podium_Block_B",
        "SM_ZoneA_Podium_Block_C",
        "SM_ZoneA_Podium_Pair",
    ]
    mi_map = {name: mi for (name, _, _, _, _), mi in zip(MI_SPECS, mis)}
    for mname in mesh_names:
        mpath = f"{MESH_DEST}/{mname}.{mname}"
        sm = unreal.load_asset(mpath)
        if not sm:
            unreal.log_error(f"Missing {mpath}")
            continue
        for idx, smat in enumerate(sm.static_materials):
            slot_name = str(smat.imported_material_slot_name)
            for key, mi in mi_map.items():
                if key in slot_name:
                    sm.set_material(idx, mi)
                    break
        body = sm.get_editor_property("body_setup")
        if body:
            body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        nanite_settings = sm.get_editor_property("nanite_settings")
        if nanite_settings:
            nanite_settings.enabled = True
            sm.set_editor_property("nanite_settings", nanite_settings)
        unreal.EditorAssetLibrary.save_asset(mpath)


run()
