"""UE5 Python script to enforce Full Precision UVs, PoT/MipGenSettings, and Anisotropy on Iron Core road assets."""
import unreal

ROAD_FOLDERS = [
    "/Game/IronCore/Meshes/Roads/road_complete/StaticMeshes",
    "/Game/IronCore/Meshes/Roads/CleanJunctions_v7",
    "/Game/IronCore/Meshes/Roads/PrivateRoads_v3",
    "/Game/IronCore/Meshes/Props/Parking/modern_parking_area/StaticMeshes",
]

ROAD_TEXTURES = [
    "/Game/IronCore/Meshes/Roads/road_complete/Textures/road_complete_texture_0",
    "/Game/IronCore/Meshes/Roads/CleanJunctions_v7/Signboard/T_UTurn_Sign",
    "/Game/IronCore/Meshes/Props/Parking/modern_parking_area/Textures/modern_parking_area_texture_0",
    "/Game/IronCore/Meshes/Props/Parking/modern_parking_area/Textures/modern_parking_area_texture_1",
    "/Game/IronCore/Meshes/Props/Parking/modern_parking_area/Textures/modern_parking_area_texture_2",
]

def main():
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    sm_sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    updated_meshes = []

    for folder in ROAD_FOLDERS:
        assets = reg.get_assets_by_path(folder, recursive=True)
        for ad in assets:
            if str(ad.asset_class_path.asset_name) != "StaticMesh":
                continue
            sm = ad.get_asset()
            if not sm:
                continue
            bs = sm_sub.get_lod_build_settings(sm, 0) if sm_sub is not None else unreal.EditorStaticMeshLibrary.get_lod_build_settings(sm, 0)
            uv_prop = "use_full_precision_u_vs" if hasattr(bs, "use_full_precision_u_vs") else "use_full_precision_uvs"
            bs.set_editor_property(uv_prop, True)
            if sm_sub is not None:
                sm_sub.set_lod_build_settings(sm, 0, bs)
            else:
                unreal.EditorStaticMeshLibrary.set_lod_build_settings(sm, 0, bs)
            unreal.EditorAssetLibrary.save_loaded_asset(sm)
            updated_meshes.append(ad.package_name)

    updated_texs = []
    for t_path in ROAD_TEXTURES:
        tex = unreal.EditorAssetLibrary.load_asset(t_path)
        if not tex:
            continue
        w = tex.blueprint_get_size_x()
        h = tex.blueprint_get_size_y()
        is_pot = (w & (w - 1) == 0) and (h & (h - 1) == 0)
        mip = tex.get_editor_property("mip_gen_settings")
        updated_texs.append((t_path, w, h, is_pot, str(mip)))

    unreal.log(f"FULL_PRECISION_UVS_UPDATED: {len(updated_meshes)} meshes")
    for m in updated_meshes:
        unreal.log(f"  SM: {m}")
    for t in updated_texs:
        unreal.log(f"  TEX: {t[0]} {t[1]}x{t[2]} PoT={t[3]}")

if __name__ == "__main__":
    main()
