import unreal

anim_paths = [
    "/Game/Assets/Characters/Marcus/Animations/A_Marcus_Start_Walk_Anim",
    "/Game/Assets/Characters/Marcus/Animations/A_Marcus_Walk_Anim",
    "/Game/Assets/Characters/Marcus/Animations/A_Marcus_Run_Anim",
    "/Game/Assets/Characters/Marcus/Animations/A_Marcus_Stop_Walk_Anim",
    "/Game/Assets/Characters/Marcus/Animations/A_Marcus_Strafe_L_Anim",
    "/Game/Assets/Characters/Marcus/Animations/A_Marcus_Strafe_R_Anim",
]

for path in anim_paths:
    anim = unreal.EditorAssetLibrary.load_asset(path)
    if not anim:
        unreal.log_warning(f"Skipping missing asset: {path}")
        continue

    model = getattr(anim, "data_model", None) or anim.get_editor_property("data_model")
    ctrl = getattr(anim, "controller", None) or anim.get_editor_property("controller")
    if not model or not ctrl:
        raise RuntimeError(f"UE 5.8 Python does not expose data_model/controller on {path}")

    tracks = model.get_bone_animation_tracks()
    hips_track = None
    for t in tracks:
        if str(t.name) in ("Hips", "mixamorig:Hips"):
            hips_track = t
            break

    if not hips_track:
        unreal.log_warning(f"No Hips track found in {path}")
        continue

    num_frames = model.get_number_of_frames()
    bone_name = hips_track.name

    # Sample existing Hips transform at every frame
    positions = []
    rotations = []
    scales = []

    t0 = model.evaluate_bone_track_transform(bone_name, unreal.FrameTime(0), unreal.AnimInterpolationType.LINEAR)
    base_x = t0.translation.x
    base_y = t0.translation.y

    for f in range(num_frames):
        xf = model.evaluate_bone_track_transform(bone_name, unreal.FrameTime(f), unreal.AnimInterpolationType.LINEAR)
        # Lock horizontal X/Y to Frame 0 (in-place) while preserving vertical Z hip bobbing!
        positions.append(unreal.Vector(base_x, base_y, xf.translation.z))
        rotations.append(xf.rotation)
        scales.append(xf.scale3d)

    ctrl.open_bracket(unreal.Text("Strip Hips Horizontal Root Motion"))
    try:
        ctrl.set_bone_track_keys(bone_name, positions, rotations, scales)
    finally:
        ctrl.close_bracket()

    anim.set_editor_property("enable_root_motion", False)
    anim.set_editor_property("force_root_lock", True)
    unreal.EditorAssetLibrary.save_asset(path)
    unreal.log(f"Converted {path} to In-Place (locked {bone_name} X={base_x:.2f}, Y={base_y:.2f} across {num_frames} frames)")
