import os
import struct
import zlib
import random
import unreal

FBX_PATH = r"C:\Games\magic-city\Asset_Library\03_Exports\Buildings\ZoneA\ZoneA_BaseKit.fbx"
TEX_PNG = r"C:\Games\magic-city\Asset_Library\03_Exports\Buildings\ZoneA\T_ZoneA_SlabGrid.png"
MESH_DEST = "/Game/IronCore/Meshes/ZoneA_v3"
MAT_DEST = "/Game/IronCore/Materials/ZoneA_v3"

# (Name, BaseColor, GroutColor, GridSizeCm, GroutAmount, Roughness, Metallic)
MI_SPECS = [
    ("MI_ZoneA_PlazaStone",     (0.847, 0.796, 0.722, 1.0), (0.620, 0.565, 0.485, 1.0), 180.0, 0.85, 0.80, 0.0),
    ("MI_ZoneA_PodiumConcrete", (0.839, 0.831, 0.808, 1.0), (0.670, 0.662, 0.638, 1.0), 110.0, 0.65, 0.85, 0.0),
    ("MI_ZoneA_Asphalt",        (0.290, 0.294, 0.282, 1.0), (0.290, 0.294, 0.282, 1.0), 200.0, 0.00, 0.85, 0.0),
    ("MI_ZoneA_FountainWater",  (0.290, 0.537, 0.667, 1.0), (0.290, 0.537, 0.667, 1.0), 200.0, 0.00, 0.10, 0.0),
    ("MI_ZoneA_DarkDetail",     (0.220, 0.215, 0.205, 1.0), (0.220, 0.215, 0.205, 1.0), 200.0, 0.00, 0.55, 0.25),
]


def write_slab_grid_png(path, size=256):
    rng = random.Random(42)
    rows = []
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            if x < 7 or y < 7:
                v = 10 + rng.randint(0, 15)
            elif x < 10 or y < 10:
                v = 120 + rng.randint(0, 20)
            else:
                v = 225 + rng.randint(-18, 18)
                v = max(0, min(255, v))
            row.extend((v, v, v, 255))
        rows.append(bytes(row))
    raw = b"".join(rows)
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def import_slab_texture():
    write_slab_grid_png(TEX_PNG)
    task = unreal.AssetImportTask()
    task.filename = TEX_PNG
    task.destination_path = MAT_DEST
    task.automated = True
    task.save = True
    task.replace_existing = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    return unreal.load_asset(f"{MAT_DEST}/T_ZoneA_SlabGrid.T_ZoneA_SlabGrid")


def create_master_material(tex):
    m_path = f"{MAT_DEST}/M_ZoneA_Master"
    if unreal.EditorAssetLibrary.does_asset_exist(m_path):
        unreal.EditorAssetLibrary.delete_asset(m_path)
    at = unreal.AssetToolsHelpers.get_asset_tools()
    mat = at.create_asset("M_ZoneA_Master", MAT_DEST, unreal.Material, unreal.MaterialFactoryNew())
    mel = unreal.MaterialEditingLibrary

    p_col = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -700, -250)
    p_col.set_editor_property("parameter_name", "BaseColor")
    p_col.set_editor_property("default_value", unreal.LinearColor(0.84, 0.80, 0.72, 1.0))

    p_grout = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -700, -50)
    p_grout.set_editor_property("parameter_name", "GroutColor")
    p_grout.set_editor_property("default_value", unreal.LinearColor(0.62, 0.56, 0.48, 1.0))

    wp = mel.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -1150, 150)
    mask_xy = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -950, 150)
    mask_xy.set_editor_property("r", True)
    mask_xy.set_editor_property("g", True)
    mask_xy.set_editor_property("b", False)
    mask_xy.set_editor_property("a", False)
    mel.connect_material_expressions(wp, "", mask_xy, "")

    p_grid = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -950, 300)
    p_grid.set_editor_property("parameter_name", "GridSizeCm")
    p_grid.set_editor_property("default_value", 180.0)

    div = mel.create_material_expression(mat, unreal.MaterialExpressionDivide, -780, 180)
    mel.connect_material_expressions(mask_xy, "", div, "A")
    mel.connect_material_expressions(p_grid, "", div, "B")

    ts = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -600, 180)
    ts.set_editor_property("texture", tex)
    mel.connect_material_expressions(div, "", ts, "UVs")

    # Lerp(GroutColor, BaseColor, mask * GroutAmount + (1 - GroutAmount))
    p_gamt = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -600, 380)
    p_gamt.set_editor_property("parameter_name", "GroutAmount")
    p_gamt.set_editor_property("default_value", 0.85)

    lerp_mask = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -420, 220)
    c1 = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -560, 460)
    c1.set_editor_property("r", 1.0)
    mel.connect_material_expressions(c1, "", lerp_mask, "A")
    mel.connect_material_expressions(ts, "R", lerp_mask, "B")
    mel.connect_material_expressions(p_gamt, "", lerp_mask, "Alpha")

    lerp_col = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -240, -100)
    mel.connect_material_expressions(p_grout, "", lerp_col, "A")
    mel.connect_material_expressions(p_col, "", lerp_col, "B")
    mel.connect_material_expressions(lerp_mask, "", lerp_col, "Alpha")
    mel.connect_material_property(lerp_col, "", unreal.MaterialProperty.MP_BASE_COLOR)

    p_rough = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -240, 120)
    p_rough.set_editor_property("parameter_name", "Roughness")
    p_rough.set_editor_property("default_value", 0.80)
    mel.connect_material_property(p_rough, "", unreal.MaterialProperty.MP_ROUGHNESS)

    p_met = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -240, 240)
    p_met.set_editor_property("parameter_name", "Metallic")
    p_met.set_editor_property("default_value", 0.0)
    mel.connect_material_property(p_met, "", unreal.MaterialProperty.MP_METALLIC)

    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(m_path)
    return mat


def create_material_instances(master):
    at = unreal.AssetToolsHelpers.get_asset_tools()
    mel = unreal.MaterialEditingLibrary
    mi_map = {}
    for name, rgba, g_rgba, gs, ga, rough, met in MI_SPECS:
        p = f"{MAT_DEST}/{name}"
        if unreal.EditorAssetLibrary.does_asset_exist(p):
            unreal.EditorAssetLibrary.delete_asset(p)
        mi = at.create_asset(name, MAT_DEST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mi.set_editor_property("parent", master)
        mel.set_material_instance_vector_parameter_value(mi, "BaseColor", unreal.LinearColor(*rgba))
        mel.set_material_instance_vector_parameter_value(mi, "GroutColor", unreal.LinearColor(*g_rgba))
        mel.set_material_instance_scalar_parameter_value(mi, "GridSizeCm", gs)
        mel.set_material_instance_scalar_parameter_value(mi, "GroutAmount", ga)
        mel.set_material_instance_scalar_parameter_value(mi, "Roughness", rough)
        mel.set_material_instance_scalar_parameter_value(mi, "Metallic", met)
        unreal.EditorAssetLibrary.save_asset(p)
        mi_map[name] = mi
    return mi_map


def run():
    unreal.EditorAssetLibrary.make_directory(MESH_DEST)
    unreal.EditorAssetLibrary.make_directory(MAT_DEST)

    tex = import_slab_texture()
    master = create_master_material(tex)
    mi_map = create_material_instances(master)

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
    for mname in mesh_names:
        mpath = f"{MESH_DEST}/{mname}.{mname}"
        sm = unreal.load_asset(mpath)
        if not sm:
            unreal.log_error(f"Missing {mpath}")
            continue
        for smat in sm.static_materials:
            sname = str(smat.imported_material_slot_name)
            for key, mi in mi_map.items():
                if key in sname:
                    sm.set_material(sm.get_material_index(smat.material_slot_name), mi)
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
