import unreal
import os

target_seconds = 0.7
skeleton_path = "/Game/Assets/Characters/Marcus/SK_Marcus_Skeleton.SK_Marcus_Skeleton"
fbx_sources = {
    "/Game/Assets/Characters/Marcus/Animations/A_Marcus_Start_Walk_Anim": r"C:\Users\Sakthi Bala S K\Downloads\Locomotion Pack\Start Walking.fbx",
    "/Game/Assets/Characters/Marcus/Animations/A_Marcus_Stop_Walk_Anim": r"C:\Users\Sakthi Bala S K\Downloads\Locomotion Pack\Stop Walking.fbx",
}

skeleton = unreal.load_asset(skeleton_path)

for asset_path, fbx_path in fbx_sources.items():
    anim = unreal.EditorAssetLibrary.load_asset(asset_path)
    if not anim:
        unreal.log_warning(f"Could not load {asset_path}")
        continue

    trimmed = False
    # Attempt 1: UE5 data_model / controller property
    try:
        model = getattr(anim, "data_model", None) or anim.get_editor_property("data_model")
        ctrl = getattr(anim, "controller", None) or anim.get_editor_property("controller")
        if model and ctrl:
            fps = model.get_frame_rate()
            fps_float = float(fps.numerator) / float(fps.denominator)
            old_frames = model.get_number_of_frames()
            target_frames = max(2, int(round(target_seconds * fps_float)))
            ctrl.open_bracket(unreal.Text("Trim Animation to 0.7s"))
            try:
                if hasattr(ctrl, "set_number_of_frames"):
                    ctrl.set_number_of_frames(unreal.FrameNumber(target_frames))
                elif hasattr(ctrl, "resize_number_of_frames"):
                    ctrl.resize_number_of_frames(unreal.FrameNumber(target_frames), unreal.FrameNumber(0), unreal.FrameNumber(old_frames))
                trimmed = True
            finally:
                ctrl.close_bracket()
    except Exception as e:
        unreal.log_warning(f"Controller trim unavailable ({e}), falling back to FBX range re-import.")

    # Attempt 2: Re-import exact 0..42 frame range (0.7s @ 60fps) from source FBX
    if not trimmed:
        if not os.path.exists(fbx_path):
            raise FileNotFoundError(f"Source FBX not found for range re-import: {fbx_path}")

        dest_folder, dest_name = asset_path.rsplit("/", 1)
        options = unreal.FbxImportUI()
        options.import_mesh = False
        options.import_textures = False
        options.import_materials = False
        options.import_animations = True
        options.automated_import_should_detect_type = False
        options.mesh_type_to_import = unreal.FBXImportType.FBXIT_ANIMATION
        options.skeleton = skeleton
        options.anim_sequence_import_data.set_editor_property("import_rotation", unreal.Rotator(roll=-90.0, pitch=0.0, yaw=0.0))
        options.anim_sequence_import_data.set_editor_property(
            "animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_SET_RANGE
        )
        options.anim_sequence_import_data.set_editor_property(
            "frame_import_range", unreal.Int32Interval(min=0, max=42)
        )

        task = unreal.AssetImportTask()
        task.filename = fbx_path
        task.destination_path = dest_folder
        task.destination_name = dest_name
        task.automated = True
        task.replace_existing = True
        task.save = True
        task.options = options
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

        anim = unreal.EditorAssetLibrary.load_asset(asset_path)

    if anim:
        anim.set_editor_property("enable_root_motion", False)
        anim.set_editor_property("force_root_lock", True)
        try:
            anim.set_editor_property("bLoop", False)
        except Exception:
            pass
        unreal.EditorAssetLibrary.save_asset(asset_path)
        unreal.log(f"Verified {asset_path}: play_length={anim.get_play_length():.3f}s, force_root_lock=True")
