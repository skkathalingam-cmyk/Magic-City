import unreal

MAP_PATH = "/Game/IronCore/Maps/L_IronCore_Main"


def main():
    unreal.EditorLoadingAndSavingUtils.load_map(MAP_PATH)
    editor_actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    sm_sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)

    reset_components = 0
    unique_meshes = set()

    for actor in editor_actor_sub.get_all_level_actors():
        folder = str(actor.get_folder_path())
        if not folder.startswith("City"):
            continue
        for comp in actor.get_components_by_class(unreal.StaticMeshComponent):
            comp.set_editor_property("ld_max_draw_distance", 0.0)
            reset_components += 1
            sm = comp.static_mesh
            if sm:
                unique_meshes.add(sm)

    lods_removed = 0
    for sm in unique_meshes:
        if sm_sub.get_lod_count(sm) > 1:
            sm_sub.remove_lods(sm)
            lods_removed += 1
        unreal.EditorAssetLibrary.save_loaded_asset(sm)

    saved_map = unreal.EditorLoadingAndSavingUtils.save_current_level()
    unreal.log(
        f"[RevertWS] Reset LDMaxDrawDistance on {reset_components} components, "
        f"removed LODs on {lods_removed}/{len(unique_meshes)} meshes, saved_map={saved_map}"
    )


if __name__ == "__main__":
    main()
