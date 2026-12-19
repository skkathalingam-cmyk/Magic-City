import unreal

MEL = unreal.MaterialEditingLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
mat_factory = unreal.MaterialFactoryNew()


def create_or_load_material(pkg_path: str, name: str) -> unreal.Material:
    full = f"{pkg_path}/{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(full):
        mat = unreal.EditorAssetLibrary.load_asset(full)
        MEL.delete_all_material_expressions(mat)
        return mat
    return asset_tools.create_asset(name, pkg_path, unreal.Material, mat_factory)


def make_const(mat, val: float, x: int, y: int):
    c = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant, x, y)
    c.set_editor_property("r", float(val))
    return c


def make_const3(mat, r: float, g: float, b: float, x: int, y: int):
    c = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, x, y)
    c.set_editor_property("constant", unreal.LinearColor(r, g, b, 1.0))
    return c


def wire_pbr_base(mat, bc_tex_path: str, mr_tex_path: str, n_tex_path: str):
    bc = unreal.EditorAssetLibrary.load_asset(bc_tex_path)
    mr = unreal.EditorAssetLibrary.load_asset(mr_tex_path)
    nm = unreal.EditorAssetLibrary.load_asset(n_tex_path)

    s_bc = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -600, -200)
    s_bc.texture = bc
    s_bc.sampler_type = unreal.MaterialSamplerType.SAMPLERTYPE_COLOR
    MEL.connect_material_property(s_bc, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)

    s_mr = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -600, 100)
    s_mr.texture = mr
    s_mr.sampler_type = unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
    MEL.connect_material_property(s_mr, "G", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(s_mr, "B", unreal.MaterialProperty.MP_METALLIC)
    MEL.connect_material_property(s_mr, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)

    s_n = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -600, 400)
    s_n.texture = nm
    s_n.sampler_type = unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL
    MEL.connect_material_property(s_n, "RGB", unreal.MaterialProperty.MP_NORMAL)

    return s_bc


def build_traffic_light_material():
    pkg = "/Game/IronCore/Meshes/Props/Traffic/traffic_light/traffic_light/Materials"
    name = "M_TrafficLight_GreenGlow"
    mat = create_or_load_material(pkg, name)
    s_bc = wire_pbr_base(
        mat,
        "/Game/IronCore/Meshes/Props/Traffic/traffic_light/traffic_light/Textures/traffic_light_texture_0",
        "/Game/IronCore/Meshes/Props/Traffic/traffic_light/traffic_light/Textures/traffic_light_texture_1",
        "/Game/IronCore/Meshes/Props/Traffic/traffic_light/traffic_light/Textures/traffic_light_texture_2",
    )

    # Green mask: Clamp(((G - max(R, B)) - 0.12) * 12.0, 0, 1)
    max_rb = MEL.create_material_expression(mat, unreal.MaterialExpressionMax, -350, -450)
    MEL.connect_material_expressions(s_bc, "R", max_rb, "A")
    MEL.connect_material_expressions(s_bc, "B", max_rb, "B")

    g_diff = MEL.create_material_expression(mat, unreal.MaterialExpressionSubtract, -200, -450)
    MEL.connect_material_expressions(s_bc, "G", g_diff, "A")
    MEL.connect_material_expressions(max_rb, "", g_diff, "B")

    thresh = make_const(mat, 0.12, -200, -350)
    g_sub = MEL.create_material_expression(mat, unreal.MaterialExpressionSubtract, -50, -450)
    MEL.connect_material_expressions(g_diff, "", g_sub, "A")
    MEL.connect_material_expressions(thresh, "", g_sub, "B")

    gain = make_const(mat, 12.0, -50, -350)
    g_scaled = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, 100, -450)
    MEL.connect_material_expressions(g_sub, "", g_scaled, "A")
    MEL.connect_material_expressions(gain, "", g_scaled, "B")

    mask = MEL.create_material_expression(mat, unreal.MaterialExpressionClamp, 250, -450)
    MEL.connect_material_expressions(g_scaled, "", mask, "")

    # (0.0, 1.0, 0.25) * 8.0 = (0.0, 8.0, 2.0)
    glow_color = make_const3(mat, 0.0, 8.0, 2.0, 250, -320)
    emissive = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, 420, -400)
    MEL.connect_material_expressions(mask, "", emissive, "A")
    MEL.connect_material_expressions(glow_color, "", emissive, "B")
    MEL.connect_material_property(emissive, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    MEL.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat, False)

    sm = unreal.EditorAssetLibrary.load_asset(
        "/Game/IronCore/Meshes/Props/Traffic/traffic_light/traffic_light/StaticMeshes/traffic_light"
    )
    sm.set_material(0, mat)
    unreal.EditorAssetLibrary.save_loaded_asset(sm, False)
    return mat.get_path_name()


def build_pedestrian_light_material():
    pkg = "/Game/IronCore/Meshes/Props/Traffic/pedestrian_traffic_light/pedestrian_traffic_light/Materials"
    name = "M_PedestrianLight_Glow"
    mat = create_or_load_material(pkg, name)
    s_bc = wire_pbr_base(
        mat,
        "/Game/IronCore/Meshes/Props/Traffic/pedestrian_traffic_light/pedestrian_traffic_light/Textures/pedestrian_traffic_light_texture_0",
        "/Game/IronCore/Meshes/Props/Traffic/pedestrian_traffic_light/pedestrian_traffic_light/Textures/pedestrian_traffic_light_texture_1",
        "/Game/IronCore/Meshes/Props/Traffic/pedestrian_traffic_light/pedestrian_traffic_light/Textures/pedestrian_traffic_light_texture_2",
    )

    # Chroma mask: Clamp(((max(R,G,B) - min(R,G,B)) - 0.18) * 10.0, 0, 1)
    max_rg = MEL.create_material_expression(mat, unreal.MaterialExpressionMax, -400, -520)
    MEL.connect_material_expressions(s_bc, "R", max_rg, "A")
    MEL.connect_material_expressions(s_bc, "G", max_rg, "B")
    max_rgb = MEL.create_material_expression(mat, unreal.MaterialExpressionMax, -280, -520)
    MEL.connect_material_expressions(max_rg, "", max_rgb, "A")
    MEL.connect_material_expressions(s_bc, "B", max_rgb, "B")

    min_rg = MEL.create_material_expression(mat, unreal.MaterialExpressionMin, -400, -400)
    MEL.connect_material_expressions(s_bc, "R", min_rg, "A")
    MEL.connect_material_expressions(s_bc, "G", min_rg, "B")
    min_rgb = MEL.create_material_expression(mat, unreal.MaterialExpressionMin, -280, -400)
    MEL.connect_material_expressions(min_rg, "", min_rgb, "A")
    MEL.connect_material_expressions(s_bc, "B", min_rgb, "B")

    chroma = MEL.create_material_expression(mat, unreal.MaterialExpressionSubtract, -150, -460)
    MEL.connect_material_expressions(max_rgb, "", chroma, "A")
    MEL.connect_material_expressions(min_rgb, "", chroma, "B")

    thresh = make_const(mat, 0.18, -150, -350)
    c_sub = MEL.create_material_expression(mat, unreal.MaterialExpressionSubtract, -10, -460)
    MEL.connect_material_expressions(chroma, "", c_sub, "A")
    MEL.connect_material_expressions(thresh, "", c_sub, "B")

    gain = make_const(mat, 10.0, -10, -350)
    c_scaled = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, 120, -460)
    MEL.connect_material_expressions(c_sub, "", c_scaled, "A")
    MEL.connect_material_expressions(gain, "", c_scaled, "B")

    mask = MEL.create_material_expression(mat, unreal.MaterialExpressionClamp, 260, -460)
    MEL.connect_material_expressions(c_scaled, "", mask, "")

    boost = make_const(mat, 4.0, 120, -250)
    bc_boost = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, 260, -300)
    MEL.connect_material_expressions(s_bc, "RGB", bc_boost, "A")
    MEL.connect_material_expressions(boost, "", bc_boost, "B")

    emissive = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, 420, -380)
    MEL.connect_material_expressions(bc_boost, "", emissive, "A")
    MEL.connect_material_expressions(mask, "", emissive, "B")
    MEL.connect_material_property(emissive, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    MEL.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat, False)

    sm = unreal.EditorAssetLibrary.load_asset(
        "/Game/IronCore/Meshes/Props/Traffic/pedestrian_traffic_light/pedestrian_traffic_light/StaticMeshes/pedestrian_traffic_light"
    )
    sm.set_material(0, mat)
    unreal.EditorAssetLibrary.save_loaded_asset(sm, False)
    return mat.get_path_name()


m1 = build_traffic_light_material()
m2 = build_pedestrian_light_material()
unreal.log(f"[EMISSIVE_DONE] traffic={m1} ped={m2}")
