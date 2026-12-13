import unreal

PACKAGE_PATH = "/Game/IronCore/Materials"
ASSET_NAME = "M_Master_Building"
ASSET_PATH = f"{PACKAGE_PATH}/{ASSET_NAME}"


def get_or_create_material(package_path: str, asset_name: str) -> unreal.Material:
    asset_path = f"{package_path}/{asset_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        mat = unreal.EditorAssetLibrary.load_asset(asset_path)
        if not isinstance(mat, unreal.Material):
            raise RuntimeError(f"Existing asset at {asset_path} is not a Material: {type(mat)}")
        unreal.MaterialEditingLibrary.delete_all_material_expressions(mat)
        return mat

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    factory = unreal.MaterialFactoryNew()
    mat = asset_tools.create_asset(asset_name, package_path, unreal.Material, factory)
    if mat is None:
        raise RuntimeError(f"Failed to create material at {asset_path}")
    return mat


def build_master_building_material() -> unreal.Material:
    mat = get_or_create_material(PACKAGE_PATH, ASSET_NAME)
    mel = unreal.MaterialEditingLibrary

    # BaseColor_Tex -> MP_BASE_COLOR
    base_color_tex = mel.create_material_expression(
        mat, unreal.MaterialExpressionTextureSampleParameter2D, node_pos_x=-500, node_pos_y=-250
    )
    base_color_tex.set_editor_property("parameter_name", "BaseColor_Tex")
    mel.connect_material_property(base_color_tex, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)

    # Roughness (default 0.6) -> MP_ROUGHNESS
    roughness_param = mel.create_material_expression(
        mat, unreal.MaterialExpressionScalarParameter, node_pos_x=-300, node_pos_y=0
    )
    roughness_param.set_editor_property("parameter_name", "Roughness")
    roughness_param.set_editor_property("default_value", 0.6)
    mel.connect_material_property(roughness_param, "", unreal.MaterialProperty.MP_ROUGHNESS)

    # Emissive_Tex * Night_Emissive_Multiplier (default 1.0) -> MP_EMISSIVE_COLOR
    emissive_tex = mel.create_material_expression(
        mat, unreal.MaterialExpressionTextureSampleParameter2D, node_pos_x=-600, node_pos_y=220
    )
    emissive_tex.set_editor_property("parameter_name", "Emissive_Tex")

    night_mult = mel.create_material_expression(
        mat, unreal.MaterialExpressionScalarParameter, node_pos_x=-600, node_pos_y=450
    )
    night_mult.set_editor_property("parameter_name", "Night_Emissive_Multiplier")
    night_mult.set_editor_property("default_value", 1.0)

    emissive_mul = mel.create_material_expression(
        mat, unreal.MaterialExpressionMultiply, node_pos_x=-250, node_pos_y=300
    )
    mel.connect_material_expressions(emissive_tex, "RGB", emissive_mul, "A")
    mel.connect_material_expressions(night_mult, "", emissive_mul, "B")
    mel.connect_material_property(emissive_mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    mel.layout_material_expressions(mat)
    mel.recompile_material(mat)

    saved = unreal.EditorAssetLibrary.save_loaded_asset(mat, only_if_is_dirty=False)
    if not saved:
        raise RuntimeError(f"Failed to save {ASSET_PATH}")

    return mat


def verify_material():
    if not unreal.EditorAssetLibrary.does_asset_exist(ASSET_PATH):
        raise RuntimeError(f"Verification failed: {ASSET_PATH} does not exist")

    mat = unreal.EditorAssetLibrary.load_asset(ASSET_PATH)
    mel = unreal.MaterialEditingLibrary

    scalar_names = [str(n) for n in mel.get_scalar_parameter_names(mat)]
    texture_names = [str(n) for n in mel.get_texture_parameter_names(mat)]
    roughness_val = mel.get_material_default_scalar_parameter_value(mat, "Roughness")
    night_mult_val = mel.get_material_default_scalar_parameter_value(mat, "Night_Emissive_Multiplier")

    unreal.log(f"[M_Master_Building] Saved at: {ASSET_PATH}")
    unreal.log(f"[M_Master_Building] Texture parameters: {texture_names}")
    unreal.log(f"[M_Master_Building] Scalar parameters: {scalar_names}")
    unreal.log(f"[M_Master_Building] Roughness default = {roughness_val}")
    unreal.log(f"[M_Master_Building] Night_Emissive_Multiplier default = {night_mult_val}")

    assert "BaseColor_Tex" in texture_names, "Missing BaseColor_Tex"
    assert "Emissive_Tex" in texture_names, "Missing Emissive_Tex"
    assert "Roughness" in scalar_names, "Missing Roughness"
    assert "Night_Emissive_Multiplier" in scalar_names, "Missing Night_Emissive_Multiplier"
    assert abs(roughness_val - 0.6) < 1e-4, f"Unexpected Roughness default: {roughness_val}"
    assert abs(night_mult_val - 1.0) < 1e-4, f"Unexpected Night_Emissive_Multiplier default: {night_mult_val}"
    unreal.log("[M_Master_Building] VERIFICATION PASSED")


if __name__ == "__main__":
    build_master_building_material()
    verify_material()
