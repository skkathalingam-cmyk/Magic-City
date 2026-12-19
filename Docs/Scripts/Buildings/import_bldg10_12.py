r"""Import Bldg_10.glb, Bldg_11.glb, and Bldg_12.glb (via Blender-processed FBX) into UE 5.8 via unreal-mcp.

Source GLBs:
  C:\Games\magic-city\Asset_Library\01_Raw\Buildings\Bldg_10.glb -> Processed_FBX\Bldg_10_Bank.fbx
  C:\Games\magic-city\Asset_Library\01_Raw\Buildings\Bldg_11.glb -> Processed_FBX\Bldg_11_Bank.fbx (0.01x unit fix)
  C:\Games\magic-city\Asset_Library\01_Raw\Buildings\Bldg_12.glb -> Processed_FBX\Bldg_12_Apartments.fbx

Destination folders:
  /Game/IronCore/Meshes/Buildings/Bldg_10_Bank
  /Game/IronCore/Meshes/Buildings/Bldg_11_Bank
  /Game/IronCore/Meshes/Buildings/Bldg_12_Apartments
"""

import json
import os
import urllib.request

MCP_URL = "http://localhost:8000/mcp"
REPORT_PATH = r"c:\Games\magic-city\Docs\Reports\bldg10_12_import_report.json"

IMPORT_SPECS = [
    {
        "label": "Bldg_10_Bank",
        "source_file": r"C:\Games\magic-city\Asset_Library\01_Raw\Buildings\Processed_FBX\Bldg_10_Bank.fbx",
        "folder_path": "/Game/IronCore/Meshes/Buildings/Bldg_10_Bank",
        "asset_name": "Bldg_10_Bank",
    },
    {
        "label": "Bldg_11_Bank",
        "source_file": r"C:\Games\magic-city\Asset_Library\01_Raw\Buildings\Processed_FBX\Bldg_11_Bank.fbx",
        "folder_path": "/Game/IronCore/Meshes/Buildings/Bldg_11_Bank",
        "asset_name": "Bldg_11_Bank",
    },
    {
        "label": "Bldg_12_Apartments",
        "source_file": r"C:\Games\magic-city\Asset_Library\01_Raw\Buildings\Processed_FBX\Bldg_12_Apartments.fbx",
        "folder_path": "/Game/IronCore/Meshes/Buildings/Bldg_12_Apartments",
        "asset_name": "Bldg_12_Apartments",
    },
]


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
                    "clientInfo": {"name": "import_bldg10_12", "version": "1.0"},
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


def main():
    client = McpClient()
    asset_ts = "editor_toolset.toolsets.asset.AssetTools"
    sm_ts = "editor_toolset.toolsets.static_mesh.StaticMeshTools"

    report = {"buildings": []}

    for spec in IMPORT_SPECS:
        src = spec["source_file"]
        if not os.path.exists(src):
            raise FileNotFoundError(f"Missing source file: {src}")

        folder = spec["folder_path"]
        client.call(asset_ts, "create_folder", {"path": folder})

        target_pkg = f"{folder}/{spec['asset_name']}"
        already_exists = bool(client.call(asset_ts, "exists", {"path": target_pkg}))
        imported_refs = []
        if already_exists:
            print(f"Skipping import for {spec['label']}: {target_pkg} already exists.")
        else:
            print(f"Importing {spec['label']} from {src} -> {target_pkg} ...")
            imported = client.call(
                sm_ts,
                "import_file",
                {
                    "folder_path": folder,
                    "asset_name": spec["asset_name"],
                    "source_file": src,
                    "import_materials": True,
                    "import_textures": True,
                    "combine_meshes": True,
                },
            )
            imported_refs = [x.get("refPath") for x in (imported or []) if isinstance(x, dict) and x.get("refPath")]

        sm_paths = client.call(
            asset_ts,
            "find_assets",
            {
                "folder_path": folder,
                "name": "",
                "asset_type": {"refPath": "/Script/Engine.StaticMesh"},
                "recursive": True,
            },
        ) or []

        all_folder_assets = client.call(
            asset_ts,
            "find_assets",
            {
                "folder_path": folder,
                "name": "",
                "recursive": True,
            },
        ) or []

        mesh_reports = []
        for mesh_path in sm_paths:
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

            mesh_reports.append(
                {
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
            )

        # Save all assets in folder
        save_paths = [p.split(".")[0] if "." in p else p for p in all_folder_assets]
        saved = False
        if save_paths:
            saved = bool(client.call(asset_ts, "save_assets", {"asset_paths": save_paths}))

        report["buildings"].append(
            {
                "label": spec["label"],
                "folder_path": folder,
                "imported_count": len(imported_refs),
                "total_assets_in_folder": len(all_folder_assets),
                "saved": saved,
                "static_meshes": mesh_reports,
            }
        )

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(f"Report written to {REPORT_PATH}")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
