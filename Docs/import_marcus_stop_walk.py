import unreal
import os

src_file = r"C:\Users\Sakthi Bala S K\Downloads\Locomotion Pack\Stop Walking.fbx"
dest_path = "/Game/Assets/Characters/Marcus/Animations"
dest_name = "A_Marcus_Stop_Walk_Anim"
skeleton_path = "/Game/Assets/Characters/Marcus/SK_Marcus_Skeleton.SK_Marcus_Skeleton"

if not os.path.exists(src_file):
    raise FileNotFoundError(f"Source FBX not found: {src_file}")

skeleton = unreal.load_asset(skeleton_path)
if not skeleton:
    raise RuntimeError(f"Skeleton not found: {skeleton_path}")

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
task.filename = src_file
task.destination_path = dest_path
task.destination_name = dest_name
task.automated = True
task.replace_existing = False
task.save = True
task.options = options

unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

# Ensure one-shot Stop Walk does not loop
stop_anim = unreal.load_asset(f"{dest_path}/{dest_name}")
if stop_anim:
    try:
        stop_anim.set_editor_property("bLoop", False)
    except Exception:
        pass
    unreal.EditorAssetLibrary.save_asset(f"{dest_path}/{dest_name}")
    unreal.log(f"Imported and saved {dest_path}/{dest_name} (bLoop=False)")
