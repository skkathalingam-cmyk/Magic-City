import unreal
import os

src_dir = r"C:\Users\Sakthi Bala S K\Downloads\Locomotion Pack\Crouch"
dest_path = "/Game/Assets/Characters/Marcus/Animations"
skeleton_path = "/Game/Assets/Characters/Marcus/SK_Marcus_Skeleton.SK_Marcus_Skeleton"

skeleton = unreal.load_asset(skeleton_path)
if not skeleton:
    raise RuntimeError(f"Skeleton not found: {skeleton_path}")

# (source_fbx, target_asset_name, should_loop)
crouch_map = [
    ("Crouch Idle.fbx", "A_Marcus_Crouch_Idle_Anim", True),
    ("Crouch Walk.fbx", "A_Marcus_Crouch_Walk_Anim", True),
    ("Crouched Walking.fbx", "A_Marcus_Crouched_Walking_Anim", True),
    ("Crouched Sneaking Left.fbx", "A_Marcus_Crouched_Sneaking_Left_Anim", True),
    ("Crouch To Stand.fbx", "A_Marcus_Crouch_To_Stand_Anim", False),
    ("Crouched To Standing.fbx", "A_Marcus_Crouched_To_Standing_Anim", False),
    ("Crouched To Sprinting.fbx", "A_Marcus_Crouched_To_Sprinting_Anim", False),
    ("Left Turn 90.fbx", "A_Marcus_Crouch_Turn_L90_Anim", False),
    ("Right Turn 90.fbx", "A_Marcus_Crouch_Turn_R90_Anim", False),
]

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
tasks = []

for src_name, dst_name, _ in crouch_map:
    full_src = os.path.join(src_dir, src_name)
    if not os.path.exists(full_src):
        unreal.log_warning(f"Missing FBX, skipping: {full_src}")
        continue

    existing = f"{dest_path}/{dst_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(existing):
        unreal.EditorAssetLibrary.delete_asset(existing)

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

for _, dst_name, should_loop in crouch_map:
    asset_path = f"{dest_path}/{dst_name}"
    anim = unreal.EditorAssetLibrary.load_asset(asset_path)
    if anim:
        anim.set_editor_property("enable_root_motion", False)
        anim.set_editor_property("force_root_lock", True)
        try:
            anim.set_editor_property("bLoop", should_loop)
        except Exception:
            pass
        unreal.EditorAssetLibrary.save_asset(asset_path)
        unreal.log(f"Imported & saved {asset_path} (len={anim.get_play_length():.3f}s, bLoop={should_loop}, bForceRootLock=True)")
