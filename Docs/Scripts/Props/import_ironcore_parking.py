r"""Import IronCore parking assets into /Game/IronCore/Meshes/Props/Parking/.

Two-stage script:
  Stage 1 (UE Python via UnrealEditor-Cmd.exe):
    Imports the 3 .glb files and Parking Garage Entry.fbx (SkeletalMesh + AnimSequences
    in Gate/, plus separated StaticMesh parts in Gate/Static/).
    Command:
      "C:\Users\Sakthi Bala S K\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" ^
        "C:\Games\magic-city\Magic_City\Magic_City.uproject" ^
        -run=pythonscript -script="c:\Games\magic-city\Docs\Scripts\Props\import_ironcore_parking.py"

  Stage 2 (Standard Python via unreal-mcp at http://localhost:8000/mcp):
    Enables Nanite and generates convex collisions on the StaticMeshes, verifies
    SkeletalMesh + AnimSequences + bounds (size_cm, min_z, max_z, pivot), saves all
    imported assets, and writes c:\Games\magic-city\Docs\Reports\parking_import_report.json.
"""

import json
import os
import sys

SRC_DIR = r"C:\Games\magic-city\Asset_Library\01_Raw\Roads"
PARKING_FOLDER = "/Game/IronCore/Meshes/Props/Parking"
GATE_FOLDER = "/Game/IronCore/Meshes/Props/Parking/Gate"
GATE_STATIC_FOLDER = "/Game/IronCore/Meshes/Props/Parking/Gate/Static"
REPORT_PATH = r"c:\Games\magic-city\Docs\Reports\parking_import_report.json"
MCP_URL = "http://localhost:8000/mcp"

GLB_SPECS = [
    ("modern_parking_area", os.path.join(SRC_DIR, "modern_parking_area.glb"), PARKING_FOLDER),
    ("concrete_wall_protection", os.path.join(SRC_DIR, "concrete_wall_protection.glb"), PARKING_FOLDER),
    ("security_room__parking", os.path.join(SRC_DIR, "security_room__parking.glb"), PARKING_FOLDER),
]
GATE_FBX = os.path.join(SRC_DIR, "Parking Garage Entry.fbx")


def run_ue_import():
    import unreal

    def ensure_dir(content_dir: str):
        if not unreal.EditorAssetLibrary.does_directory_exist(content_dir):
            unreal.EditorAssetLibrary.make_directory(content_dir)

    ensure_dir(PARKING_FOLDER)
    ensure_dir(GATE_FOLDER)
    ensure_dir(GATE_STATIC_FOLDER)

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    tasks = []

    # 1. Queue 3 GLBs (Interchange handles .glb automatically)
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
        unreal.log(f"[ParkingImport] Queued GLB {asset_name}: {src_path} -> {dest_dir}")

    # 2. Queue Parking Garage Entry.fbx as SkeletalMesh + AnimSequences
    if not os.path.exists(GATE_FBX):
        raise FileNotFoundError(f"Missing source FBX: {GATE_FBX}")

    sk_opts = unreal.FbxImportUI()
    sk_opts.import_mesh = True
    sk_opts.import_as_skeletal = True
    sk_opts.import_animations = True
    sk_opts.import_materials = True
    sk_opts.import_textures = True
    sk_opts.create_physics_asset = True
    sk_opts.automated_import_should_detect_type = False
    sk_opts.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
    try:
        sk_opts.skeletal_mesh_import_data.set_editor_property("import_meshes_in_bone_hierarchy", True)
    except Exception as exc:
        unreal.log_warning(f"[ParkingImport] Could not set import_meshes_in_bone_hierarchy: {exc}")

    sk_task = unreal.AssetImportTask()
    sk_task.filename = GATE_FBX
    sk_task.destination_path = GATE_FOLDER
    sk_task.destination_name = "Parking_Garage_Entry"
    sk_task.automated = True
    sk_task.replace_existing = True
    sk_task.save = True
    sk_task.options = sk_opts
    tasks.append(sk_task)
    unreal.log(f"[ParkingImport] Queued Gate SkeletalMesh+Anims: {GATE_FBX} -> {GATE_FOLDER}")

    # 3. Queue Parking Garage Entry.fbx as separated StaticMeshes in Gate/Static/
    sm_opts = unreal.FbxImportUI()
    sm_opts.import_mesh = True
    sm_opts.import_as_skeletal = False
    sm_opts.import_animations = False
    sm_opts.import_materials = True
    sm_opts.import_textures = True
    sm_opts.automated_import_should_detect_type = False
    sm_opts.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    sm_opts.static_mesh_import_data.set_editor_property("combine_meshes", False)

    sm_task = unreal.AssetImportTask()
    sm_task.filename = GATE_FBX
    sm_task.destination_path = GATE_STATIC_FOLDER
    sm_task.automated = True
    sm_task.replace_existing = True
    sm_task.save = True
    sm_task.options = sm_opts
    tasks.append(sm_task)
    unreal.log(f"[ParkingImport] Queued Gate StaticMesh parts: {GATE_FBX} -> {GATE_STATIC_FOLDER}")

    asset_tools.import_asset_tasks(tasks)

    # Save everything under /Game/IronCore/Meshes/Props/Parking
    imported_paths = unreal.EditorAssetLibrary.list_assets(PARKING_FOLDER, recursive=True, include_folder=False)
    for p in sorted(imported_paths):
        unreal.EditorAssetLibrary.save_asset(p, only_if_is_dirty=False)
    unreal.log(f"[ParkingImport] Done. Total assets in {PARKING_FOLDER}: {len(imported_paths)}")


def run_mcp_verify():
    import urllib.request

    class McpClient:
        def __init__(self, url: str = MCP_URL):
            self.url = url
            self.sid = None
            self.req_id = 0
            self._init()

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
            with urllib.request.urlopen(req, timeout=300) as resp:
                sid = resp.headers.get("Mcp-Session-Id")
                if sid:
                    self.sid = sid
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw.strip() else {}

        def _init(self):
            self.req_id += 1
            self._post(
                {
                    "jsonrpc": "2.0",
                    "id": self.req_id,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {},
                        "clientInfo": {"name": "import_ironcore_parking", "version": "1.0"},
                    },
                }
            )
            self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})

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

    def compute_pivot_desc(min_z: float, max_z: float, size_z: float) -> str:
        if abs(min_z) < 0.5:
            return "bottom"
        if abs(min_z + size_z * 0.5) < 1.0:
            return "center"
        return f"offset(min_z={min_z}, max_z={max_z})"

    def inspect_static_mesh(client: McpClient, asset_ts: str, sm_ts: str, mesh_path: str) -> dict:
        obj_path = mesh_path if "." in mesh_path else f"{mesh_path}.{mesh_path.rsplit('/', 1)[-1]}"
        mesh_ref = {"refPath": obj_path}

        client.call(sm_ts, "set_nanite_enabled", {"mesh": mesh_ref, "enabled": True})
        nanite_enabled = bool(client.call(sm_ts, "is_nanite_enabled", {"mesh": mesh_ref}))

        col_ok = bool(
            client.call(
                sm_ts,
                "generate_convex_collisions",
                {"mesh": mesh_ref, "hull_count": 8, "max_hull_verts": 16, "hull_precision": 100000},
            )
        )

        bounds = client.call(sm_ts, "get_bounds", {"mesh": mesh_ref}) or {}
        bmin = bounds.get("min", {})
        bmax = bounds.get("max", {})
        size_cm = [
            round(float(bmax.get("x", 0)) - float(bmin.get("x", 0)), 2),
            round(float(bmax.get("y", 0)) - float(bmin.get("y", 0)), 2),
            round(float(bmax.get("z", 0)) - float(bmin.get("z", 0)), 2),
        ]
        min_z = round(float(bmin.get("z", 0)), 2)
        max_z = round(float(bmax.get("z", 0)), 2)
        pivot = compute_pivot_desc(min_z, max_z, size_cm[2])

        verts = client.call(sm_ts, "get_vertex_count", {"mesh": mesh_ref})
        tris = client.call(sm_ts, "get_triangle_count", {"mesh": mesh_ref})
        slots = client.call(sm_ts, "get_material_slots", {"mesh": mesh_ref}) or []
        tags = client.call(asset_ts, "get_asset_tags", {"asset_path": mesh_path}) or {}
        col_prims = tags.get("CollisionPrims")

        return {
            "asset_path": mesh_path,
            "nanite_enabled": nanite_enabled,
            "convex_collision_generated": col_ok,
            "collision_prims": col_prims,
            "vertex_count": verts,
            "triangle_count": tris,
            "material_slot_count": len(slots),
            "size_cm": size_cm,
            "min_z": min_z,
            "max_z": max_z,
            "pivot": pivot,
        }

    client = McpClient()
    asset_ts = "editor_toolset.toolsets.asset.AssetTools"
    sm_ts = "editor_toolset.toolsets.static_mesh.StaticMeshTools"
    sk_ts = "editor_toolset.toolsets.skeletal_mesh.SkeletalMeshTools"

    all_sm_paths = client.call(
        asset_ts,
        "find_assets",
        {
            "folder_path": PARKING_FOLDER,
            "name": "",
            "asset_type": {"refPath": "/Script/Engine.StaticMesh"},
            "recursive": True,
        },
    ) or []

    all_sk_paths = client.call(
        asset_ts,
        "find_assets",
        {
            "folder_path": PARKING_FOLDER,
            "name": "",
            "asset_type": {"refPath": "/Script/Engine.SkeletalMesh"},
            "recursive": True,
        },
    ) or []

    all_anim_paths = client.call(
        asset_ts,
        "find_assets",
        {
            "folder_path": PARKING_FOLDER,
            "name": "",
            "asset_type": {"refPath": "/Script/Engine.AnimSequence"},
            "recursive": True,
        },
    ) or []

    all_assets = client.call(
        asset_ts,
        "find_assets",
        {"folder_path": PARKING_FOLDER, "name": "", "recursive": True},
    ) or []

    static_meshes = []
    gate_static_parts = []
    for sm_path in sorted(all_sm_paths):
        info = inspect_static_mesh(client, asset_ts, sm_ts, sm_path)
        if sm_path.startswith(GATE_STATIC_FOLDER):
            gate_static_parts.append(info)
        else:
            static_meshes.append(info)

    skeletal_meshes = []
    for sk_path in sorted(all_sk_paths):
        sk_obj = sk_path if "." in sk_path else f"{sk_path}.{sk_path.rsplit('/', 1)[-1]}"
        sk_ref = {"refPath": sk_obj}
        sk_bounds = client.call(sk_ts, "get_bounds", {"mesh": sk_ref}) or {}
        bmin = sk_bounds.get("min", {})
        bmax = sk_bounds.get("max", {})
        size_cm = [
            round(float(bmax.get("x", 0)) - float(bmin.get("x", 0)), 2),
            round(float(bmax.get("y", 0)) - float(bmin.get("y", 0)), 2),
            round(float(bmax.get("z", 0)) - float(bmin.get("z", 0)), 2),
        ]
        min_z = round(float(bmin.get("z", 0)), 2)
        max_z = round(float(bmax.get("z", 0)), 2)
        bones = client.call(sk_ts, "get_bone_names", {"mesh": sk_ref}) or []
        skeletal_meshes.append(
            {
                "asset_path": sk_path,
                "size_cm": size_cm,
                "min_z": min_z,
                "max_z": max_z,
                "pivot": compute_pivot_desc(min_z, max_z, size_cm[2]),
                "bones": bones,
            }
        )

    save_paths = [p.split(".")[0] if "." in p else p for p in all_assets]
    all_saved = False
    if save_paths:
        all_saved = bool(client.call(asset_ts, "save_assets", {"asset_paths": save_paths}))

    report = {
        "parking_folder": PARKING_FOLDER,
        "total_assets_in_folder": len(all_assets),
        "all_saved": all_saved,
        "static_meshes": static_meshes,
        "gate_skeletal_meshes": skeletal_meshes,
        "gate_anim_sequences": sorted(all_anim_paths),
        "gate_static_parts": gate_static_parts,
    }

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(f"Report written to {REPORT_PATH}")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    try:
        import unreal  # noqa: F401
        IS_UE = True
    except ImportError:
        IS_UE = False

    if IS_UE:
        run_ue_import()
    else:
        run_mcp_verify()
