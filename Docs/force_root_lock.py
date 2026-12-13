import unreal

anim_paths = [
    "/Game/Assets/Characters/Marcus/Animations/A_Marcus_Idle_Anim",
    "/Game/Assets/Characters/Marcus/Animations/A_Marcus_Start_Walk_Anim",
    "/Game/Assets/Characters/Marcus/Animations/A_Marcus_Walk_Anim",
    "/Game/Assets/Characters/Marcus/Animations/A_Marcus_Run_Anim",
    "/Game/Assets/Characters/Marcus/Animations/A_Marcus_Stop_Walk_Anim",
    "/Game/Assets/Characters/Marcus/Animations/A_Marcus_Jump_Anim",
]

for path in anim_paths:
    anim = unreal.EditorAssetLibrary.load_asset(path)
    if anim:
        anim.set_editor_property("enable_root_motion", False)
        anim.set_editor_property("force_root_lock", True)
        unreal.EditorAssetLibrary.save_asset(path)
        unreal.log(f"Locked root motion on {path}")
