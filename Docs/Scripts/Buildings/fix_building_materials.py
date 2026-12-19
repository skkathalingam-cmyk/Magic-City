"""Audit and fix material slots on all StaticMeshes under /Game/IronCore/Meshes/Buildings.

Connects to the live Unreal Editor MCP server (http://127.0.0.1:8000/mcp) and
executes an in-editor audit/fix via ProgrammaticToolset so all 940+ building
StaticMeshes and their 950+ material slots are verified to use
MaterialInstanceConstant assets parented to /Game/IronCore/Materials/M_Master_Building.
"""

import json
import urllib.request

MCP_URL = "http://127.0.0.1:8000/mcp"
BUILDINGS_ROOT = "/Game/IronCore/Meshes/Buildings"
MASTER_MATERIAL_REF = "/Game/IronCore/Materials/M_Master_Building.M_Master_Building"
MI_DEST_FOLDER = "/Game/IronCore/Materials/Buildings"
DEFAULT_MI_NAME = "MI_Default_Building"


class UnrealMCPClient:
    def __init__(self, url: str = MCP_URL):
        self.url = url
        self.session_id = None
        self._id = 0
        self._initialize()

    def _post(self, payload: dict):
        self._id += 1
        data = json.dumps(payload).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self.session_id:
            headers["Mcp-Session-Id"] = self.session_id
        req = urllib.request.Request(self.url, data=data, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=300) as resp:
            if not self.session_id:
                self.session_id = resp.headers.get("Mcp-Session-Id")
            raw = resp.read().decode("utf-8", errors="replace").strip()
            return json.loads(raw) if raw else None

    def _initialize(self):
        self._post({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "fix_building_materials", "version": "1.0"},
            },
        })
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})

    def call_tool(self, tool_name: str, arguments: dict, toolset_name: str):
        res = self._post({
            "jsonrpc": "2.0",
            "id": self._id + 1,
            "method": "tools/call",
            "params": {
                "name": "call_tool",
                "arguments": {
                    "toolset_name": toolset_name,
                    "tool_name": tool_name,
                    "arguments": arguments,
                },
            },
        })
        if "error" in res:
            raise RuntimeError(f"MCP error: {res['error']}")
        content = res.get("result", {}).get("content", [])
        return "\n".join(c.get("text", "") for c in content if c.get("type") == "text")


AUDIT_AND_FIX_SCRIPT = f'''
import json

def call(tool_name, args):
    return execute_tool(tool_name, json.dumps(args))

def get_or_create_default_mi():
    default_path = "{MI_DEST_FOLDER}/{DEFAULT_MI_NAME}"
    exists = call("editor_toolset.toolsets.asset.AssetTools.exists", {{"path": default_path}})["returnValue"]
    if not exists:
        call("editor_toolset.toolsets.material_instance.MaterialInstanceTools.create", {{
            "folder_path": "{MI_DEST_FOLDER}",
            "asset_name": "{DEFAULT_MI_NAME}",
            "parent": {{"refPath": "{MASTER_MATERIAL_REF}"}}
        }})
        call("editor_toolset.toolsets.material_instance.MaterialInstanceTools.set_scalar_parameter", {{
            "material_instance": {{"refPath": f"{{default_path}}.{DEFAULT_MI_NAME}"}},
            "parameter_name": "Night_Emissive_Multiplier",
            "value": 0.0
        }})
        call("editor_toolset.toolsets.asset.AssetTools.save_assets", {{"asset_paths": [default_path]}})
    return f"{{default_path}}.{DEFAULT_MI_NAME}"

def run():
    folder = "{{TARGET_FOLDER}}"
    meshes = call("editor_toolset.toolsets.asset.AssetTools.find_assets", {{
        "folder_path": folder,
        "name": "",
        "asset_type": {{"refPath": "/Script/Engine.StaticMesh"}}
    }})["returnValue"]

    master_ref = "{MASTER_MATERIAL_REF}"
    mi_parent_cache = {{}}
    total_slots = 0
    ok_slots = 0
    fixed_none = 0
    fixed_reparented = 0
    fixed_replaced = 0
    modified_assets = set()
    default_mi_ref = None

    for mesh_path in meshes:
        asset_name = mesh_path.rsplit("/", 1)[-1]
        mesh_ref = {{"refPath": f"{{mesh_path}}.{{asset_name}}"}}
        slots = call("editor_toolset.toolsets.static_mesh.StaticMeshTools.get_material_slots", {{"mesh": mesh_ref}})["returnValue"]

        for slot_name in slots:
            total_slots += 1
            mat_res = call("editor_toolset.toolsets.static_mesh.StaticMeshTools.get_material", {{
                "mesh": mesh_ref,
                "slot_name": slot_name
            }})["returnValue"]

            if not mat_res or not mat_res.get("refPath"):
                if default_mi_ref is None:
                    default_mi_ref = get_or_create_default_mi()
                call("editor_toolset.toolsets.static_mesh.StaticMeshTools.set_material", {{
                    "mesh": mesh_ref,
                    "slot_name": slot_name,
                    "material": {{"refPath": default_mi_ref}}
                }})
                fixed_none += 1
                modified_assets.add(mesh_path)
                continue

            mat_ref = mat_res["refPath"]
            mat_asset_path = mat_ref.split(".")[0]
            if mat_ref not in mi_parent_cache:
                cls = call("editor_toolset.toolsets.asset.AssetTools.get_asset_class", {{"asset_path": mat_asset_path}})["returnValue"]
                parent_ref = None
                if "MaterialInstanceConstant" in str(cls):
                    props = json.loads(call("editor_toolset.toolsets.object.ObjectTools.get_properties", {{
                        "instance": {{"refPath": mat_ref}},
                        "properties": ["Parent"]
                    }})["returnValue"])
                    p = props.get("Parent")
                    parent_ref = p.get("refPath") if isinstance(p, dict) else p
                mi_parent_cache[mat_ref] = (str(cls), parent_ref)

            cls, parent_ref = mi_parent_cache[mat_ref]
            if "MaterialInstanceConstant" in cls and parent_ref == master_ref:
                ok_slots += 1
            elif "MaterialInstanceConstant" in cls:
                call("editor_toolset.toolsets.material_instance.MaterialInstanceTools.set_parent", {{
                    "material_instance": {{"refPath": mat_ref}},
                    "parent": {{"refPath": master_ref}}
                }})
                mi_parent_cache[mat_ref] = (cls, master_ref)
                fixed_reparented += 1
                modified_assets.add(mat_asset_path)
            else:
                if default_mi_ref is None:
                    default_mi_ref = get_or_create_default_mi()
                call("editor_toolset.toolsets.static_mesh.StaticMeshTools.set_material", {{
                    "mesh": mesh_ref,
                    "slot_name": slot_name,
                    "material": {{"refPath": default_mi_ref}}
                }})
                fixed_replaced += 1
                modified_assets.add(mesh_path)

    saved = True
    if modified_assets:
        saved = call("editor_toolset.toolsets.asset.AssetTools.save_assets", {{
            "asset_paths": sorted(modified_assets)
        }})["returnValue"]

    return {{
        "folder": folder,
        "total_meshes": len(meshes),
        "total_slots": total_slots,
        "already_ok_slots": ok_slots,
        "fixed_none_slots": fixed_none,
        "fixed_reparented_mis": fixed_reparented,
        "fixed_replaced_slots": fixed_replaced,
        "modified_assets_saved": saved,
        "modified_count": len(modified_assets)
    }}
'''


def main():
    client = UnrealMCPClient()
    folders_raw = client.call_tool(
        "list_folders",
        {"root_path": BUILDINGS_ROOT, "recursive": False},
        toolset_name="editor_toolset.toolsets.asset.AssetTools",
    )
    folders = json.loads(folders_raw).get("returnValue", [])
    if not folders:
        folders = [BUILDINGS_ROOT]

    totals = {
        "total_meshes": 0,
        "total_slots": 0,
        "already_ok_slots": 0,
        "fixed_none_slots": 0,
        "fixed_reparented_mis": 0,
        "fixed_replaced_slots": 0,
        "modified_count": 0,
        "folders": [],
    }

    for folder in sorted(folders):
        script = AUDIT_AND_FIX_SCRIPT.replace("{TARGET_FOLDER}", folder)
        raw = client.call_tool(
            "execute_tool_script",
            {"script": script},
            toolset_name="editor_toolset.toolsets.programmatic.ProgrammaticToolset",
        )
        try:
            outer = json.loads(raw)
        except json.JSONDecodeError:
            raise RuntimeError(f"Non-JSON response for folder {folder}: {raw}")
        res = json.loads(outer["returnValue"]) if isinstance(outer.get("returnValue"), str) else outer.get("returnValue", outer)
        print(f"[{folder}] meshes={res['total_meshes']} slots={res['total_slots']} ok={res['already_ok_slots']} fixed={res['fixed_none_slots'] + res['fixed_reparented_mis'] + res['fixed_replaced_slots']}")
        for k in ("total_meshes", "total_slots", "already_ok_slots", "fixed_none_slots", "fixed_reparented_mis", "fixed_replaced_slots", "modified_count"):
            totals[k] += res[k]
        totals["folders"].append(res)

    print("SUMMARY:", json.dumps({k: v for k, v in totals.items() if k != "folders"}, indent=2))


if __name__ == "__main__":
    main()
