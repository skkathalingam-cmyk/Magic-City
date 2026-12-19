import json
import unreal

paths = [
    "/Game/IronCore/Meshes/Props/Traffic/traffic_light/traffic_light/Materials/TrafficLight_001",
    "/Game/IronCore/Meshes/Props/Traffic/pedestrian_traffic_light/pedestrian_traffic_light/Materials/01_-_Default",
    "/Game/IronCore/Meshes/Props/Traffic/traffic_light/traffic_light/Textures/traffic_light_texture_0",
    "/Game/IronCore/Meshes/Props/Traffic/traffic_light/traffic_light/Textures/traffic_light_texture_1",
    "/Game/IronCore/Meshes/Props/Traffic/traffic_light/traffic_light/Textures/traffic_light_texture_2",
    "/Game/IronCore/Meshes/Props/Traffic/pedestrian_traffic_light/pedestrian_traffic_light/Textures/pedestrian_traffic_light_texture_0",
    "/Game/IronCore/Meshes/Props/Traffic/pedestrian_traffic_light/pedestrian_traffic_light/Textures/pedestrian_traffic_light_texture_1",
    "/Game/IronCore/Meshes/Props/Traffic/pedestrian_traffic_light/pedestrian_traffic_light/Textures/pedestrian_traffic_light_texture_2",
]

out = {}
for p in paths:
    asset = unreal.EditorAssetLibrary.load_asset(p)
    if asset is None:
        out[p] = {"error": "NOT FOUND"}
        continue
    cls = asset.get_class().get_name()
    if isinstance(asset, unreal.MaterialInstance):
        parent = asset.get_editor_property("parent")
        tex_params = [(str(tp.parameter_info.name), tp.parameter_value.get_path_name() if tp.parameter_value else None) for tp in asset.texture_parameter_values]
        vec_params = [(str(vp.parameter_info.name), str(vp.parameter_value)) for vp in asset.vector_parameter_values]
        sca_params = [(str(sp.parameter_info.name), float(sp.parameter_value)) for sp in asset.scalar_parameter_values]
        out[p] = {"class": cls, "parent": parent.get_path_name() if parent else None, "tex": tex_params, "vec": vec_params, "sca": sca_params}
    elif isinstance(asset, unreal.Texture2D):
        srgb = bool(asset.get_editor_property("srgb"))
        comp = str(asset.get_editor_property("compression_settings"))
        out[p] = {"class": cls, "srgb": srgb, "compression": comp}
    else:
        out[p] = {"class": cls}

with open(r"c:\Games\magic-city\Docs\Reports\_mat_inspect.json", "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2)
