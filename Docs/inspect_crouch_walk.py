import unreal

anim_paths = [
    "/Game/Assets/Characters/Marcus/Animations/A_Marcus_Crouch_Walk_Anim",
    "/Game/Assets/Characters/Marcus/Animations/A_Marcus_Crouched_Walking_Anim",
]

for path in anim_paths:
    anim = unreal.EditorAssetLibrary.load_asset(path)
    if not anim:
        unreal.log_warning(f"[InspectCrouch] Missing asset: {path}")
        continue

    play_len = anim.get_play_length()
    enable_rm = anim.get_editor_property("enable_root_motion")
    force_rl = anim.get_editor_property("force_root_lock")
    rate_scale = anim.get_editor_property("rate_scale")

    unreal.log(
        f"[InspectCrouch] Asset={path} | SequenceLength={play_len:.4f}s | "
        f"bEnableRootMotion={enable_rm} | bForceRootLock={force_rl} | RateScale={rate_scale:.3f}"
    )

    model = anim.get_data_model() if hasattr(anim, "get_data_model") else None
    if not model:
        # Fallback: sample via AnimationLibrary
        num_frames = unreal.AnimationLibrary.get_num_frames(anim)
        unreal.log(f"[InspectCrouch] Frames(AnimLib)={num_frames}")
        for candidate in ("Hips", "mixamorig:Hips"):
            if unreal.AnimationLibrary.does_bone_name_exist(anim, candidate):
                xs, ys, zs = [], [], []
                for f in range(num_frames):
                    xf = unreal.AnimationLibrary.get_bone_pose_for_frame(anim, candidate, f, False)
                    xs.append(xf.translation.x)
                    ys.append(xf.translation.y)
                    zs.append(xf.translation.z)
                unreal.log(
                    f"[InspectCrouch] Bone={candidate} | "
                    f"Frame0=({xs[0]:.3f}, {ys[0]:.3f}, {zs[0]:.3f}) | "
                    f"FrameLast=({xs[-1]:.3f}, {ys[-1]:.3f}, {zs[-1]:.3f})"
                )
                unreal.log(
                    f"[InspectCrouch] Bone={candidate} Ranges | "
                    f"X=[{min(xs):.3f}, {max(xs):.3f}] (span={max(xs)-min(xs):.3f}) | "
                    f"Y=[{min(ys):.3f}, {max(ys):.3f}] (span={max(ys)-min(ys):.3f}) | "
                    f"Z=[{min(zs):.3f}, {max(zs):.3f}] (span={max(zs)-min(zs):.3f})"
                )
                samples = [f"f{f}:({xs[f]:.2f},{ys[f]:.2f},{zs[f]:.2f})" for f in range(0, num_frames, 30)]
                unreal.log(f"[InspectCrouch] Samples: {' | '.join(samples)}")
                break
        continue

    num_frames = model.get_number_of_frames()
    frame_rate = model.get_frame_rate()
    unreal.log(f"[InspectCrouch] Frames={num_frames} | FrameRate={frame_rate.numerator}/{frame_rate.denominator}")

    tracks = model.get_bone_animation_tracks()
    hips_track = None
    for t in tracks:
        if str(t.name) in ("Hips", "mixamorig:Hips"):
            hips_track = t
            break

    if not hips_track:
        unreal.log_warning(f"[InspectCrouch] No Hips track found on {path}")
        continue

    bone_name = hips_track.name
    xs, ys, zs = [], [], []
    for f in range(num_frames):
        xf = model.evaluate_bone_track_transform(
            bone_name, unreal.FrameTime(f), unreal.AnimInterpolationType.LINEAR
        )
        xs.append(xf.translation.x)
        ys.append(xf.translation.y)
        zs.append(xf.translation.z)

    unreal.log(
        f"[InspectCrouch] Bone={bone_name} | "
        f"Frame0=({xs[0]:.3f}, {ys[0]:.3f}, {zs[0]:.3f}) | "
        f"FrameLast=({xs[-1]:.3f}, {ys[-1]:.3f}, {zs[-1]:.3f})"
    )
    unreal.log(
        f"[InspectCrouch] Bone={bone_name} Ranges | "
        f"X=[{min(xs):.3f}, {max(xs):.3f}] (span={max(xs)-min(xs):.3f}) | "
        f"Y=[{min(ys):.3f}, {max(ys):.3f}] (span={max(ys)-min(ys):.3f}) | "
        f"Z=[{min(zs):.3f}, {max(zs):.3f}] (span={max(zs)-min(zs):.3f})"
    )

    # Sample every 30 frames to see trajectory
    samples = []
    for f in range(0, num_frames, 30):
        samples.append(f"f{f}:({xs[f]:.2f},{ys[f]:.2f},{zs[f]:.2f})")
    unreal.log(f"[InspectCrouch] Samples: {' | '.join(samples)}")
