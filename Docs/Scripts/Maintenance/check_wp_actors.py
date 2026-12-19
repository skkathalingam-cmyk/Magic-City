import unreal

world = unreal.EditorLoadingAndSavingUtils.load_map("/Game/IronCore/Maps/L_IronCore_Main")
ar = unreal.AssetRegistryHelpers.get_asset_registry()
ar.scan_paths_synchronous(["/Game/__ExternalActors__/IronCore/Maps/L_IronCore_Main"], True)
assets = ar.get_assets_by_path("/Game/__ExternalActors__/IronCore/Maps/L_IronCore_Main", recursive=True)
unreal.log(f"[WPCheck] AssetRegistry ExternalActors count = {len(assets)}")

descs = unreal.WorldPartitionBlueprintLibrary.get_actor_descs()
unreal.log(f"[WPCheck] WorldPartition ActorDescs count = {len(descs)}")
for d in descs[:15]:
    unreal.log(f"[WPCheck] Desc: {d.label} ({d.native_class}) actor_path={d.actor_path}")

actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
all_actors = actor_sub.get_all_level_actors()
unreal.log(f"[WPCheck] Loaded actors in world = {len(all_actors)}")
for a in all_actors[:15]:
    unreal.log(f"[WPCheck] Actor: {a.get_actor_label()} ({a.get_class().get_name()})")
