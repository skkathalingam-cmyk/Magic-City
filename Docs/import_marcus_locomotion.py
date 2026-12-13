import unreal
import os

src_dir = r"C:\Users\Sakthi Bala S K\Downloads\Locomotion Pack"
dest_path = "/Game/Assets/Characters/Marcus/Animations"
skeleton_path = "/Game/Assets/Characters/Marcus/SK_Marcus_Skeleton.SK_Marcus_Skeleton"
bs_path = "/Game/Assets/Characters/Marcus/BS_Marcus_Locomotion"

skeleton = unreal.load_asset(skeleton_path)
if not skeleton:
    raise RuntimeError(f"Skeleton not found: {skeleton_path}")

import_map = [
    ("idle.fbx", "A_Marcus_Idle_Anim"),
    ("walking.fbx", "A_Marcus_Walk_Anim"),
    ("running.fbx", "A_Marcus_Run_Anim"),
    ("jump.fbx", "A_Marcus_Jump_Anim"),
    ("left strafe.fbx", "A_Marcus_Strafe_L_Anim"),
    ("right strafe.fbx", "A_Marcus_Strafe_R_Anim"),
    ("left turn 90.fbx", "A_Marcus_Turn_L90_Anim"),
    ("right turn 90.fbx", "A_Marcus_Turn_R90_Anim"),
]

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
tasks = []

for src_name, dst_name in import_map:
    full_src = os.path.join(src_dir, src_name)
    if not os.path.exists(full_src):
        unreal.log_warning(f"Source FBX missing, skipping: {full_src}")
        continue

    existing_asset = f"{dest_path}/{dst_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(existing_asset):
        unreal.EditorAssetLibrary.delete_asset(existing_asset)

    options = unreal.FbxImportUI()
    options.import_mesh = False
    options.import_textures = False
    options.import_materials = False
    options.import_animations = True
    options.automated_import_should_detect_type = False
    options.mesh_type_to_import = unreal.FBXImportType.FBXIT_ANIMATION
    options.skeleton = skeleton
    options.anim_sequence_import_data.set_editor_property("import_rotation", unreal.Rotator(roll=-90.0, pitch=0.0, yaw=0.0))

    task = unreal.AssetImportTask()
    task.filename = full_src
    task.destination_path = dest_path
    task.destination_name = dst_name
    task.automated = True
    task.replace_existing = True
    task.save = True
    task.options = options
    tasks.append(task)

asset_tools.import_asset_tasks(tasks)
unreal.log(f"Imported {len(tasks)} animation tasks into {dest_path}.")

# Verify Left Leg bone track data on A_Marcus_Walk_Anim
walk_anim = unreal.load_asset(f"{dest_path}/A_Marcus_Walk_Anim")
idle_anim = unreal.load_asset(f"{dest_path}/A_Marcus_Idle_Anim")
run_anim = unreal.load_asset(f"{dest_path}/A_Marcus_Run_Anim")

if walk_anim:
    data_model = walk_anim.get_data_model()
    num_frames = data_model.get_number_of_frames()
    tracks = [str(t.name) for t in data_model.get_bone_animation_tracks()]
    unreal.log(f"A_Marcus_Walk_Anim frames={num_frames}, total_tracks={len(tracks)}")
    for bone_name in ["mixamorig:LeftUpLeg", "mixamorig:LeftLeg", "mixamorig:RightUpLeg", "mixamorig:RightLeg"]:
        has_track = bone_name in tracks
        unreal.log(f"  Track '{bone_name}': {'PRESENT' if has_track else 'MISSING'}")
        if has_track:
            rots = data_model.evaluate_bone_track_transform(unreal.Name(bone_name), unreal.FrameTime(0), unreal.AnimInterpolationType.LINEAR)
            rots_mid = data_model.evaluate_bone_track_transform(unreal.Name(bone_name), unreal.FrameTime(num_frames // 2), unreal.AnimInterpolationType.LINEAR)
            unreal.log(f"    Frame 0 rot={rots.rotation.rotator()} | Mid rot={rots_mid.rotation.rotator()}")

# Re-link BS_Marcus_Locomotion (Idle@0, Walk@240, Run@550)
bs = unreal.load_asset(bs_path)
if bs and idle_anim and walk_anim and run_anim:
    # Clear old samples if editable via sample_data
    samples = bs.get_editor_property("sample_data")
    samples.clear()

    def make_sample(anim, x_val):
        s = unreal.BlendSample()
        s.set_editor_property("animation", anim)
        s.set_editor_property("sample_value", unreal.Vector(x_val, 0.0, 0.0))
        return s

    samples.append(make_sample(idle_anim, 0.0))
    samples.append(make_sample(walk_anim, 240.0))
    samples.append(make_sample(run_anim, 550.0))
    bs.set_editor_property("sample_data", samples)
    bs.resample_data()
    unreal.EditorAssetLibrary.save_asset(bs_path)
    unreal.log("Updated and saved BS_Marcus_Locomotion (Idle@0, Walk@240, Run@550).")
else:
    unreal.log_warning("Could not update BS_Marcus_Locomotion automatically (check if asset or animations exist).")
