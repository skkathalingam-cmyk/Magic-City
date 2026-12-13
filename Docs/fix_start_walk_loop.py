import unreal

anim_path = "/Game/Assets/Characters/Marcus/Animations/A_Marcus_Start_Walk_Anim"
anim = unreal.EditorAssetLibrary.load_asset(anim_path)
if not anim:
    raise RuntimeError(f"Could not load {anim_path}")

# Disable looping on one-shot Start Walk transition animation
# Note: UAnimSequence exposes bLoop (or loop in Python depending on UE version)
for prop in ("bLoop", "loop"):
    try:
        anim.set_editor_property(prop, False)
        unreal.log(f"Set {prop} = False on {anim_path}")
        break
    except Exception:
        pass

unreal.EditorAssetLibrary.save_asset(anim_path)
unreal.log(f"Saved {anim_path}")
