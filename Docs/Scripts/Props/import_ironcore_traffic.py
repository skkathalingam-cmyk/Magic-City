r"""Import IronCore traffic light & pedestrian traffic light GLB assets.

Stage 1 (UE Python via UnrealEditor-Cmd.exe):
  "C:\Users\Sakthi Bala S K\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" ^
    "C:\Games\magic-city\Magic_City\Magic_City.uproject" ^
    -run=pythonscript -script="c:\Games\magic-city\Docs\Scripts\Props\import_ironcore_traffic.py"

Stage 2 (Standard Python via unreal-mcp at http://localhost:8000/mcp):
  Enables Nanite, generates convex collisions, inspects/configures Emissive glow
  materials, verifies bounds & front_axis, saves assets, and writes
  c:\Games\magic-city\Docs\Reports\traffic_import_report.json.
"""

import json
import os
import sys

SRC_DIR = r"C:\Games\magic-city\Asset_Library\01_Raw\Roads"
TRAFFIC_DIR = "/Game/IronCore/Meshes/Props/Traffic/traffic_light"
PED_DIR = "/Game/IronCore/Meshes/Props/Traffic/pedestrian_traffic_light"
REPORT_PATH = r"c:\Games\magic-city\Docs\Reports\traffic_import_report.json"
MCP_URL = "http://localhost:8000/mcp"

GLB_SPECS = [
    ("traffic_light", os.path.join(SRC_DIR, "traffic_light.glb"), TRAFFIC_DIR),
    ("pedestrian_traffic_light", os.path.join(SRC_DIR, "pedestrian_traffic_light.glb"), PED_DIR),
]


def run_ue_import():
    import unreal

    def ensure_dir(content_dir: str):
        if not unreal.EditorAssetLibrary.does_directory_exist(content_dir):
            unreal.EditorAssetLibrary.make_directory(content_dir)

    ensure_dir(TRAFFIC_DIR)
    ensure_dir(PED_DIR)

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    tasks = []
    for asset_name, src_path, dest_dir in GLB_SPECS:
        if not os.path.exists(src_path):
            raise FileNotFoundError(f"Missing source GLB: {src_path}")
        task = unreal.AssetImportTask()
        task.filename = src_path
        task.destination_path = dest_dir
        task.destination_name = asset_name
        task.automated = True
        task.replace_existing = True
        task.save = True
        tasks.append(task)
        unreal.log(f"[TrafficImport] Queued GLB {asset_name}: {src_path} -> {dest_dir}")

    asset_tools.import_asset_tasks(tasks)

    all_paths = []
    for _, _, dest_dir in GLB_SPECS:
        paths = unreal.EditorAssetLibrary.list_assets(dest_dir, recursive=True, include_folder=False)
        for p in paths:
            unreal.EditorAssetLibrary.save_asset(p, only_if_is_dirty=False)
            all_paths.append(p)
    unreal.log(f"[TrafficImport] Done. Imported/saved {len(all_paths)} assets: {all_paths}")


def run_mcp_setup():
    import urllib.request

    class McpClient:
        def __init__(self, url: str = MCP_URL):
            self.url = url
            self.sid = None
            self.req_id = 0
            self._post(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {},
                        "clientInfo": {"name": "import_ironcore_traffic", "version": "1.0"},
                    },
                }
            )
            self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})

        def _post(self, body: dict):
            headers = {
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
            }
            if self.sid:
                headers["Mcp-Session-Id"] = self.sid
            req = urllib.request.Request(
                self.url,
                data=json.dumps(body).encode("utf-8"),
                headers=headers,
            )
            with urllib.request.urlopen(req, timeout=180) as resp:
                sid = resp.headers.get("Mcp-Session-Id")
                if sid:
                    self.sid = sid
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw.strip() else {}

        def call(self, toolset: str, tool: str, arguments: dict):
            self.req_id += 1
            res = self._post(
                {
                    "jsonrpc": "2.0",
                    "id": self.req_id,
                    "method": "tools/call",
                    "params": {
                        "name": "call_tool",
                        "arguments": {
                            "toolset_name": toolset,
                            "tool_name": tool,
                            "arguments": arguments,
                        },
                    },
                }
            )
            result = res.get("result", {})
            if result.get("isError"):
                text = "\n".join(c.get("text", "") for c in result.get("content", []))
                raise RuntimeError(f"MCP tool error ({tool}): {text}")
            sc = result.get("structuredContent")
            if sc is not None and "returnValue" in sc:
                return sc["returnValue"]
            for c in result.get("content", []):
                if c.get("type") == "text":
                    try:
                        parsed = json.loads(c["text"])
                        if isinstance(parsed, dict) and "returnValue" in parsed:
                            return parsed["returnValue"]
                        return parsed
                    except json.JSONDecodeError:
                        return c["text"]
            return None

    client = McpClient()
    asset_ts = "editor_toolset.toolsets.asset.AssetTools"
    sm_ts = "editor_toolset.toolsets.static_mesh.StaticMeshTools"

    all_assets = client.call(
        asset_ts,
        "find_assets",
        {"folder_path": "/Game/IronCore/Meshes/Props/Traffic", "name": "", "recursive": True},
    ) or []

    # Assign our custom emissive materials to slot 0 of each StaticMesh
    mat_assignments = {
        "/Game/IronCore/Meshes/Props/Traffic/traffic_light/traffic_light/StaticMeshes/traffic_light": (
            "TrafficLight_001",
            "/Game/IronCore/Meshes/Props/Traffic/traffic_light/traffic_light/Materials/M_TrafficLight_GreenGlow.M_TrafficLight_GreenGlow",
            "+X",
            "Green lens emissive (0.0, 1.0, 0.25) * 8.0 via GreenMask on traffic_light_texture_0",
        ),
        "/Game/IronCore/Meshes/Props/Traffic/pedestrian_traffic_light/pedestrian_traffic_light/StaticMeshes/pedestrian_traffic_light": (
            "01_-_Default",
            "/Game/IronCore/Meshes/Props/Traffic/pedestrian_traffic_light/pedestrian_traffic_light/Materials/M_PedestrianLight_Glow.M_PedestrianLight_Glow",
            "+Y",
            "Walk/Don't-Walk screen emissive BaseColor * 4.0 via ChromaMask on pedestrian_traffic_light_texture_0",
        ),
    }

    sms = client.call(
        asset_ts,
        "find_assets",
        {
            "folder_path": "/Game/IronCore/Meshes/Props/Traffic",
            "name": "",
            "asset_type": {"refPath": "/Script/Engine.StaticMesh"},
            "recursive": True,
        },
    ) or []

    report_meshes = {}
    for sm_path in sorted(sms):
        name = sm_path.rsplit("/", 1)[-1]
        obj_path = sm_path if "." in sm_path else f"{sm_path}.{name}"
        ref = {"refPath": obj_path}

        if sm_path in mat_assignments:
            slot_name, mat_obj_path, _, _ = mat_assignments[sm_path]
            client.call(
                sm_ts,
                "set_material",
                {"mesh": ref, "slot_name": slot_name, "material": {"refPath": mat_obj_path}},
            )

        client.call(sm_ts, "set_nanite_enabled", {"mesh": ref, "enabled": True})
        nanite = bool(client.call(sm_ts, "is_nanite_enabled", {"mesh": ref}))
        col = bool(
            client.call(
                sm_ts,
                "generate_convex_collisions",
                {"mesh": ref, "hull_count": 8, "max_hull_verts": 16, "hull_precision": 100000},
            )
        )
        bounds = client.call(sm_ts, "get_bounds", {"mesh": ref}) or {}
        bmin = bounds.get("min", {})
        bmax = bounds.get("max", {})
        size_cm = [
            round(float(bmax.get("x", 0)) - float(bmin.get("x", 0)), 2),
            round(float(bmax.get("y", 0)) - float(bmin.get("y", 0)), 2),
            round(float(bmax.get("z", 0)) - float(bmin.get("z", 0)), 2),
        ]
        slots = client.call(sm_ts, "get_material_slots", {"mesh": ref}) or []
        slot_details = []
        for idx, slot in enumerate(slots):
            mat = client.call(sm_ts, "get_material", {"mesh": ref, "slot_name": slot})
            slot_details.append({"index": idx, "slot_name": slot, "material": mat})

        verts = client.call(sm_ts, "get_vertex_count", {"mesh": ref})
        tris = client.call(sm_ts, "get_triangle_count", {"mesh": ref})
        tags = client.call(asset_ts, "get_asset_tags", {"asset_path": sm_path}) or {}

        front_axis = mat_assignments.get(sm_path, (None, None, "unknown", ""))[2]
        emissive_desc = mat_assignments.get(sm_path, (None, None, "unknown", ""))[3]

        report_meshes[name] = {
            "asset_path": sm_path,
            "nanite_enabled": nanite,
            "convex_collision_generated": col,
            "collision_prims": tags.get("CollisionPrims"),
            "vertex_count": verts,
            "triangle_count": tris,
            "bounds": bounds,
            "size_cm": size_cm,
            "front_axis": front_axis,
            "emissive_setup": emissive_desc,
            "material_slots": slot_details,
        }

    save_paths = [p.split(".")[0] if "." in p else p for p in all_assets]
    all_saved = bool(client.call(asset_ts, "save_assets", {"asset_paths": save_paths})) if save_paths else False

    report = {
        "all_saved": all_saved,
        "imported_assets": sorted(all_assets),
        "static_meshes": report_meshes,
    }
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    try:
        import unreal  # noqa: F401
        in_ue = True
    except ImportError:
        in_ue = False

    if in_ue:
        run_ue_import()
    else:
        run_mcp_setup()
