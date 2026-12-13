import unreal
import os

src_dir = r"C:\Users\Sakthi Bala S K\Downloads\Locomotion Pack"
dest_path = "/Game/Assets/Characters/Marcus/Animations"
skeleton_path = "/Game/Assets/Characters/Marcus/SK_Marcus_Skeleton.SK_Marcus_Skeleton"

skeleton = unreal.load_asset(skeleton_path)
if not skeleton:
    raise RuntimeError(f"Skeleton not found: {skeleton_path}")

jump_map = [
    ("New_Jump.fbx", "A_Marcus_Jump_Anim"),
    ("Running_Jump.fbx", "A_Marcus_Running_Jump_Anim"),
]

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
tasks = []

for src_name, dst_name in jump_map:
    full_src = os.path.join(src_dir, src_name)
    if not os.path.exists(full_src):
        raise FileNotFoundError(f"Source FBX not found: {full_src}")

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

for _, dst_name in jump_map:
    asset_path = f"{dest_path}/{dst_name}"
    anim = unreal.EditorAssetLibrary.load_asset(asset_path)
    if anim:
        anim.set_editor_property("enable_root_motion", False)
        anim.set_editor_property("force_root_lock", True)
        try:
            anim.set_editor_property("bLoop", False)
        except Exception:
            pass
        unreal.EditorAssetLibrary.save_asset(asset_path)
        unreal.log(f"Imported & saved {asset_path} (len={anim.get_play_length():.3f}s, force_root_lock=True, bLoop=False)")
