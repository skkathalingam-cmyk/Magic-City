"""Audit and fix MPC_Environment, M_Master_Building, and all building StaticMesh material slots via unreal-mcp."""

import json
import sys
import urllib.request
from typing import Any, Dict, Optional

MCP_URL = "http://localhost:8000/mcp"


class UnrealMCPClient:
    """Minimal JSON-RPC client for the live Unreal Editor MCP server."""

    def __init__(self, url: str = MCP_URL):
        self.url = url
        self.session_id: Optional[str] = None
        self._req_id = 0

    def _post(self, method: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        self._req_id += 1
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self.session_id:
            headers["Mcp-Session-Id"] = self.session_id
        body = json.dumps({
            "jsonrpc": "2.0",
            "id": self._req_id,
            "method": method,
            "params": params or {},
        }).encode("utf-8")
        req = urllib.request.Request(self.url, data=body, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=300) as resp:
            sid = resp.headers.get("Mcp-Session-Id")
            if sid:
                self.session_id = sid
            return json.loads(resp.read().decode("utf-8"))

    def initialize(self) -> None:
        self._post(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "fix_building_materials_and_mpc", "version": "1.0"},
            },
        )

    def call_tool(self, toolset_name: str, tool_name: str, arguments: Dict[str, Any]) -> Any:
        resp = self._post(
            "tools/call",
            {
                "name": "call_tool",
                "arguments": {
                    "toolset_name": toolset_name,
                    "tool_name": tool_name,
                    "arguments": arguments,
                },
            },
        )
        content = resp.get("result", {}).get("content", [])
        if not content:
            raise RuntimeError(f"Empty response from {toolset_name}.{tool_name}: {resp}")
        text = content[0].get("text", "")
        if resp.get("result", {}).get("isError"):
            raise RuntimeError(f"MCP tool error in {toolset_name}.{tool_name}: {text}")
        try:
            parsed = json.loads(text)
            return parsed.get("returnValue", parsed)
        except json.JSONDecodeError:
            return text

    def run_script(self, script: str) -> Dict[str, Any]:
        res = self.call_tool(
            "editor_toolset.toolsets.programmatic.ProgrammaticToolset",
            "execute_tool_script",
            {"script": script},
        )
        if isinstance(res, str):
            return json.loads(res)
        return res


def ensure_mpc_environment(client: UnrealMCPClient) -> Dict[str, Any]:
    mpc_asset = "/Game/IronCore/Materials/MPC_Environment"
    mpc_obj = f"{mpc_asset}.MPC_Environment"

    exists = client.call_tool("editor_toolset.toolsets.asset.AssetTools", "exists", {"path": mpc_asset})
    created = False
    if not exists:
        client.call_tool(
            "editor_toolset.toolsets.material.MaterialTools",
            "create_parameter_collection",
            {"folder_path": "/Game/IronCore/Materials", "asset_name": "MPC_Environment"},
        )
        created = True

    props_json = client.call_tool(
        "editor_toolset.toolsets.object.ObjectTools",
        "get_properties",
        {"instance": {"refPath": mpc_obj}, "properties": ["ScalarParameters"]},
    )
    props = json.loads(props_json) if isinstance(props_json, str) else props_json
    scalar_params = props.get("ScalarParameters", [])

    sun_param = next((p for p in scalar_params if p.get("parameterName") == "SunHeight"), None)
    updated = False
    if sun_param is None:
        scalar_params.append({"defaultValue": 0.5, "parameterName": "SunHeight"})
        updated = True
    elif abs(float(sun_param.get("defaultValue", 0.0)) - 0.5) > 1e-4:
        sun_param["defaultValue"] = 0.5
        updated = True

    if updated:
        client.call_tool(
            "editor_toolset.toolsets.object.ObjectTools",
            "set_properties",
            {
                "instance": {"refPath": mpc_obj},
                "values": json.dumps({"ScalarParameters": scalar_params}),
            },
        )

    saved = client.call_tool(
        "editor_toolset.toolsets.asset.AssetTools",
        "save_assets",
        {"asset_paths": [mpc_asset]},
    )

    verify_json = client.call_tool(
        "editor_toolset.toolsets.object.ObjectTools",
        "get_properties",
        {"instance": {"refPath": mpc_obj}, "properties": ["ScalarParameters"]},
    )
    verify_props = json.loads(verify_json) if isinstance(verify_json, str) else verify_json
    return {
        "created": created,
        "updated": updated,
        "saved": saved,
        "scalar_parameters": verify_props.get("ScalarParameters", []),
    }


def ensure_master_building_material(client: UnrealMCPClient) -> Dict[str, Any]:
    mat_asset = "/Game/IronCore/Materials/M_Master_Building"
    mat_obj = f"{mat_asset}.M_Master_Building"
    mpc_obj = "/Game/IronCore/Materials/MPC_Environment.MPC_Environment"

    # 1. Ensure TwoSided = True
    props_json = client.call_tool(
        "editor_toolset.toolsets.object.ObjectTools",
        "get_properties",
        {"instance": {"refPath": mat_obj}, "properties": ["TwoSided"]},
    )
    props = json.loads(props_json) if isinstance(props_json, str) else props_json
    two_sided_updated = False
    if not props.get("TwoSided", False):
        client.call_tool(
            "editor_toolset.toolsets.object.ObjectTools",
            "set_properties",
            {"instance": {"refPath": mat_obj}, "values": json.dumps({"TwoSided": True})},
        )
        two_sided_updated = True

    # 2. Verify MP_EmissiveColor chain:
    #    Multiply(A = Multiply(Emissive_Tex.RGB, Night_Emissive_Multiplier), B = OneMinus(Clamp(CollectionParameter(SunHeight))))
    emissive_input = client.call_tool(
        "editor_toolset.toolsets.material.MaterialTools",
        "get_property_input",
        {"material": {"refPath": mat_obj}, "material_property": "MP_EmissiveColor"},
    )
    emissive_expr = (emissive_input or {}).get("expression", {}).get("refPath", "")
    chain_ok = False
    if "MaterialExpressionMultiply" in emissive_expr:
        inputs = client.call_tool(
            "editor_toolset.toolsets.material.MaterialTools",
            "get_expression_inputs",
            {"material_or_function": {"refPath": mat_obj}, "expression": {"refPath": emissive_expr}},
        )
        by_pin = {item["input_name"]: item.get("expression", {}).get("refPath", "") for item in inputs}
        pin_b = by_pin.get("B", "")
        if "MaterialExpressionOneMinus" in pin_b:
            om_inputs = client.call_tool(
                "editor_toolset.toolsets.material.MaterialTools",
                "get_expression_inputs",
                {"material_or_function": {"refPath": mat_obj}, "expression": {"refPath": pin_b}},
            )
            clamp_ref = om_inputs[0].get("expression", {}).get("refPath", "") if om_inputs else ""
            if "MaterialExpressionClamp" in clamp_ref:
                cl_inputs = client.call_tool(
                    "editor_toolset.toolsets.material.MaterialTools",
                    "get_expression_inputs",
                    {"material_or_function": {"refPath": mat_obj}, "expression": {"refPath": clamp_ref}},
                )
                coll_ref = cl_inputs[0].get("expression", {}).get("refPath", "") if cl_inputs else ""
                if "MaterialExpressionCollectionParameter" in coll_ref:
                    cp_json = client.call_tool(
                        "editor_toolset.toolsets.object.ObjectTools",
                        "get_properties",
                        {"instance": {"refPath": coll_ref}, "properties": ["Collection", "ParameterName"]},
                    )
                    cp = json.loads(cp_json) if isinstance(cp_json, str) else cp_json
                    if (
                        cp.get("Collection", {}).get("refPath") == mpc_obj
                        and cp.get("ParameterName") == "SunHeight"
                    ):
                        chain_ok = True

    if not chain_ok:
        raise RuntimeError(
            f"M_Master_Building MP_EmissiveColor chain did not match expected SunHeight graph: {emissive_input}"
        )

    client.call_tool(
        "editor_toolset.toolsets.material.MaterialTools",
        "recompile",
        {"material_or_function": {"refPath": mat_obj}},
    )
    saved = client.call_tool(
        "editor_toolset.toolsets.asset.AssetTools",
        "save_assets",
        {"asset_paths": [mat_asset]},
    )
    return {
        "two_sided": True,
        "two_sided_updated": two_sided_updated,
        "emissive_chain_verified": chain_ok,
        "emissive_output_node": emissive_expr,
        "recompiled": True,
        "saved": saved,
    }


def audit_and_fix_building_meshes(client: UnrealMCPClient) -> Dict[str, Any]:
    subfolders = client.call_tool(
        "editor_toolset.toolsets.asset.AssetTools",
        "list_folders",
        {"root_path": "/Game/IronCore/Meshes/Buildings", "recursive": False},
    )
    folders = sorted(subfolders) if subfolders else ["/Game/IronCore/Meshes/Buildings"]

    script_template = r'''
import json

TARGET_FOLDER = "__TARGET_FOLDER__"
MASTER_MAT_OBJ = "/Game/IronCore/Materials/M_Master_Building.M_Master_Building"
DEFAULT_MI_FOLDER = "/Game/IronCore/Materials/Buildings"
DEFAULT_MI_NAME = "MI_Default_Building"
DEFAULT_MI_ASSET = f"{DEFAULT_MI_FOLDER}/{DEFAULT_MI_NAME}"
DEFAULT_MI_OBJ = f"{DEFAULT_MI_ASSET}.{DEFAULT_MI_NAME}"

def to_obj_path(asset_path):
    if "." in asset_path.split("/")[-1]:
        return asset_path
    return f"{asset_path}.{asset_path.split('/')[-1]}"

def to_asset_path(obj_path):
    return obj_path.split(".")[0]

def find_assets(folder_path, asset_type):
    return execute_tool(
        "editor_toolset.toolsets.asset.AssetTools.find_assets",
        json.dumps({"folder_path": folder_path, "name": "", "asset_type": {"refPath": asset_type}, "recursive": True})
    )["returnValue"]

def asset_exists(path):
    return execute_tool(
        "editor_toolset.toolsets.asset.AssetTools.exists",
        json.dumps({"path": path})
    )["returnValue"]

def save_assets(paths):
    if not paths:
        return True
    return execute_tool(
        "editor_toolset.toolsets.asset.AssetTools.save_assets",
        json.dumps({"asset_paths": list(paths)})
    )["returnValue"]

def get_slots(mesh_ref):
    return execute_tool(
        "editor_toolset.toolsets.static_mesh.StaticMeshTools.get_material_slots",
        json.dumps({"mesh": {"refPath": mesh_ref}})
    )["returnValue"]

def get_mat(mesh_ref, slot_name):
    return execute_tool(
        "editor_toolset.toolsets.static_mesh.StaticMeshTools.get_material",
        json.dumps({"mesh": {"refPath": mesh_ref}, "slot_name": slot_name})
    )["returnValue"]

def set_mat(mesh_ref, slot_name, mat_ref):
    return execute_tool(
        "editor_toolset.toolsets.static_mesh.StaticMeshTools.set_material",
        json.dumps({"mesh": {"refPath": mesh_ref}, "slot_name": slot_name, "material": {"refPath": mat_ref}})
    )["returnValue"]

def get_props(ref, props):
    res = execute_tool(
        "editor_toolset.toolsets.object.ObjectTools.get_properties",
        json.dumps({"instance": {"refPath": ref}, "properties": props})
    )["returnValue"]
    return json.loads(res)

def get_asset_class(asset_path):
    return execute_tool(
        "editor_toolset.toolsets.asset.AssetTools.get_asset_class",
        json.dumps({"asset_path": asset_path})
    )["returnValue"]

def ensure_default_mi():
    if not asset_exists(DEFAULT_MI_ASSET):
        execute_tool(
            "editor_toolset.toolsets.material_instance.MaterialInstanceTools.create",
            json.dumps({
                "folder_path": DEFAULT_MI_FOLDER,
                "asset_name": DEFAULT_MI_NAME,
                "parent": {"refPath": MASTER_MAT_OBJ}
            })
        )
        execute_tool(
            "editor_toolset.toolsets.material_instance.MaterialInstanceTools.set_scalar_parameter",
            json.dumps({
                "instance": {"refPath": DEFAULT_MI_OBJ},
                "name": "Night_Emissive_Multiplier",
                "value": 0.0
            })
        )
        save_assets([DEFAULT_MI_ASSET])
    return DEFAULT_MI_OBJ

def run():
    meshes = find_assets(TARGET_FOLDER, "/Script/Engine.StaticMesh")
    total_meshes = len(meshes)
    total_slots = 0
    mi_cache = {}
    fixed_slots = []
    modified_meshes = set()
    default_mi = None

    for m in meshes:
        m_asset = to_asset_path(m if isinstance(m, str) else m.get("refPath", ""))
        m_obj = to_obj_path(m_asset)
        slots = get_slots(m_obj)
        for s in slots:
            total_slots += 1
            mat = get_mat(m_obj, s)
            mat_ref = mat.get("refPath") if isinstance(mat, dict) else (mat if isinstance(mat, str) else None)

            needs_fix = False
            reason = ""
            if not mat_ref or mat_ref == "None" or "WorldGridMaterial" in mat_ref:
                needs_fix = True
                reason = "missing_or_worldgrid"
            else:
                if mat_ref not in mi_cache:
                    mat_asset = to_asset_path(mat_ref)
                    cls = get_asset_class(mat_asset)
                    parent_ref = ""
                    if "MaterialInstanceConstant" in str(cls):
                        p = get_props(mat_ref, ["Parent"])
                        parent_val = p.get("Parent", {})
                        parent_ref = parent_val.get("refPath", "") if isinstance(parent_val, dict) else str(parent_val)
                    mi_cache[mat_ref] = (str(cls), parent_ref)

                cls, parent_ref = mi_cache[mat_ref]
                if "MaterialInstanceConstant" not in cls or parent_ref != MASTER_MAT_OBJ:
                    needs_fix = True
                    reason = f"invalid_class_or_parent({cls}, {parent_ref})"

            if needs_fix:
                if default_mi is None:
                    default_mi = ensure_default_mi()
                set_mat(m_obj, s, default_mi)
                modified_meshes.add(m_asset)
                fixed_slots.append({
                    "mesh": m_asset,
                    "slot": s,
                    "old_mat": mat_ref,
                    "reason": reason,
                    "new_mat": default_mi
                })

    if modified_meshes:
        save_assets(sorted(modified_meshes))

    return {
        "meshes": total_meshes,
        "slots": total_slots,
        "unique_mis": len(mi_cache),
        "all_parented_to_master": all(p == MASTER_MAT_OBJ for _, p in mi_cache.values()),
        "fixed_count": len(fixed_slots),
        "fixed_slots": fixed_slots[:25],
        "modified_meshes_saved": len(modified_meshes),
    }
'''
    total_meshes = 0
    total_slots = 0
    total_fixed = 0
    per_folder = {}
    all_fixed_samples = []
    all_parented = True

    for folder in folders:
        folder_name = folder.rstrip("/").split("/")[-1]
        res = client.run_script(script_template.replace("__TARGET_FOLDER__", folder))
        total_meshes += res["meshes"]
        total_slots += res["slots"]
        total_fixed += res["fixed_count"]
        all_parented = all_parented and res["all_parented_to_master"]
        all_fixed_samples.extend(res["fixed_slots"])
        per_folder[folder_name] = {
            "meshes": res["meshes"],
            "slots": res["slots"],
            "unique_mis": res["unique_mis"],
            "fixed": res["fixed_count"],
        }

    return {
        "total_meshes": total_meshes,
        "total_slots": total_slots,
        "all_parented_to_master": all_parented,
        "fixed_count": total_fixed,
        "fixed_sample": all_fixed_samples[:25],
        "per_folder": per_folder,
    }


def main() -> int:
    client = UnrealMCPClient()
    client.initialize()

    mpc_res = ensure_mpc_environment(client)
    mat_res = ensure_master_building_material(client)
    mesh_res = audit_and_fix_building_meshes(client)

    report = {
        "mpc_environment": mpc_res,
        "m_master_building": mat_res,
        "building_meshes_audit": mesh_res,
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
