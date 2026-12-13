import unreal

abp_path = "/Game/Assets/Characters/Marcus/ABP_Marcus"
abp = unreal.EditorAssetLibrary.load_asset(abp_path)
if not abp:
    raise RuntimeError(f"Could not load {abp_path}")

unreal.log(f"=== ABP_Marcus Audit: {abp_path} ===")
unreal.log(f"Generated Class: {abp.generated_class().get_name() if abp.generated_class() else 'None'}")
unreal.log(f"Target Skeleton: {abp.get_editor_property('target_skeleton')}")

# Inspect all animation graphs & state machines exposed to Python
found_any_graph = False
for prop_name in ("function_graphs", "ubergraph_pages", "anim_graphs"):
    try:
        graphs = abp.get_editor_property(prop_name)
    except Exception:
        graphs = None
    if not graphs:
        continue
    found_any_graph = True
    for g in graphs:
        unreal.log(f"Graph [{prop_name}]: {g.get_name()}")
        try:
            nodes = g.get_editor_property("nodes")
        except Exception:
            nodes = []
        for n in nodes:
            n_class = n.get_class().get_name()
            unreal.log(f"  Node: {n.get_name()} ({n_class})")
            # Check if node has a bound state machine graph
            for sm_prop in ("editor_state_machine_graph", "bound_graph"):
                try:
                    sm_graph = n.get_editor_property(sm_prop)
                    if sm_graph:
                        unreal.log(f"    -> SubGraph: {sm_graph.get_name()}")
                        for sn in sm_graph.get_editor_property("nodes"):
                            sn_name = sn.get_name()
                            sn_cls = sn.get_class().get_name()
                            unreal.log(f"       State/Trans: {sn_name} ({sn_cls})")
                except Exception:
                    pass

if not found_any_graph:
    unreal.log_warning("UE 5.8 Python does not expose AnimGraph/StateMachine node lists directly via get_editor_property.")

# Also verify BP_Marcus AnimClass assignment
bp_marcus = unreal.EditorAssetLibrary.load_asset("/Game/Characters/Marcus/BP_Marcus")
if bp_marcus:
    cdo = unreal.get_default_object(bp_marcus.generated_class())
    mesh_comp = cdo.get_editor_property("mesh") if cdo else None
    anim_cls = mesh_comp.get_editor_property("anim_class") if mesh_comp else None
    unreal.log(f"BP_Marcus Mesh AnimClass: {anim_cls}")
