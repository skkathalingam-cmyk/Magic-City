import unreal

abp_path = "/Game/Assets/Characters/Marcus/ABP_Marcus"
abp = unreal.EditorAssetLibrary.load_asset(abp_path)
if not abp:
    raise RuntimeError(f"Could not load {abp_path}")

unreal.log(f"Loaded AnimBlueprint: {abp.get_name()}")
unreal.log(f"Target Skeleton: {abp.get_editor_property('target_skeleton')}")

# Check if AnimGraph / StateMachine node classes are exposed to UE 5.8 Python
has_sm_api = hasattr(unreal, "AnimGraphNode_StateMachine") and hasattr(unreal, "AnimStateNode")
unreal.log(f"AnimGraph StateMachine Python API exposed: {has_sm_api}")

# Verify animation assets exist
anim_paths = {
    "Idle": "/Game/Assets/Characters/Marcus/Animations/A_Marcus_Idle_Anim",
    "Walk": "/Game/Assets/Characters/Marcus/Animations/A_Marcus_Walk_Anim",
    "Run": "/Game/Assets/Characters/Marcus/Animations/A_Marcus_Run_Anim",
    "Jump": "/Game/Assets/Characters/Marcus/Animations/A_Marcus_Jump_Anim",
}
for k, p in anim_paths.items():
    asset = unreal.EditorAssetLibrary.load_asset(p)
    unreal.log(f"  Anim [{k}]: {'OK' if asset else 'MISSING'} -> {p}")

if not has_sm_api:
    unreal.log_warning(
        "UE 5.8 Python does not expose UAnimStateNode / UAnimStateTransitionNode for programmatic State Machine wiring. "
        "Recommended fast setup in ABP_Marcus: create a 1D BlendSpace (BS_Marcus_Locomotion, Axis: GroundSpeed 0..680, "
        "Idle@0, Walk@240, Run@550) so Locomotion needs only 2 states (Locomotion <-> Jump using bIsInAir)."
    )
