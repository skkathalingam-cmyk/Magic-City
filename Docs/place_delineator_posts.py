"""Place 5-meter spaced traffic__delineator__post_02 arrays along straight road centerlines.

Connects to the live Unreal Editor via unreal-mcp (http://localhost:8000/mcp) and uses
ProgrammaticToolset.execute_tool_script to query all Road_NS_* and Road_EW_* actors,
compute their exact world-space centerlines and spans from Plane_017_RoadAtlas_0 bounds,
and spawn traffic__delineator__post_02 (Object_5 base + Object_4 post) every 500.0 cm
at Z = 1.0 cm under Outliner folder Props/Delineators in safe batches.
"""

import json
import math
import urllib.request

MCP_URL = "http://localhost:8000/mcp"

ROAD_LOCAL_MIN_X = 756.80224609375
ROAD_LOCAL_MAX_X = 1018.8788452148438
ROAD_LOCAL_MIN_Y = -495.5835876464844
ROAD_LOCAL_MAX_Y = 494.05572509765625

SPACING_CM = 500.0
END_MARGIN_CM = 250.0
SURFACE_Z_CM = 1.0
BATCH_SIZE = 100


class UnrealMCPClient:
    def __init__(self, url: str = MCP_URL):
        self.url = url
        self.sid = None
        self._rid = 0
        self._rpc(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "place_delineator_posts", "version": "1.0"},
            },
        )

    def _rpc(self, method: str, params: dict):
        self._rid += 1
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self.sid:
            headers["Mcp-Session-Id"] = self.sid
        req = urllib.request.Request(
            self.url,
            data=json.dumps({"jsonrpc": "2.0", "id": self._rid, "method": method, "params": params}).encode("utf-8"),
            headers=headers,
        )
        resp = urllib.request.urlopen(req, timeout=180)
        if not self.sid:
            self.sid = resp.headers.get("Mcp-Session-Id")
        return json.loads(resp.read().decode("utf-8"))

    def execute_script(self, script: str) -> dict:
        res = self._rpc(
            "tools/call",
            {
                "name": "call_tool",
                "arguments": {
                    "toolset_name": "editor_toolset.toolsets.programmatic.ProgrammaticToolset",
                    "tool_name": "execute_tool_script",
                    "arguments": {"script": script},
                },
            },
        )
        if "error" in res:
            raise RuntimeError(res["error"])
        content = res.get("result", {}).get("content", [])
        text = "\n".join(c.get("text", "") for c in content if c.get("type") == "text")
        if res.get("result", {}).get("isError"):
            raise RuntimeError(text)
        outer = json.loads(text)
        ret = outer.get("returnValue")
        return json.loads(ret) if isinstance(ret, str) else ret


QUERY_ROADS_AND_CLEAR_SCRIPT = r"""
import json

FOLDER_PATH = "Props/Delineators"

def t(name, args=None):
    return execute_tool(name, json.dumps(args or {}))["returnValue"]

def run():
    folders = t("editor_toolset.toolsets.scene.SceneTools.get_folders")
    removed = 0
    if FOLDER_PATH in folders:
        existing = t("editor_toolset.toolsets.scene.SceneTools.get_actors_in_folder", {
            "folder_path": FOLDER_PATH,
            "recursive": True,
        })
        for a in existing:
            t("editor_toolset.toolsets.scene.SceneTools.remove_from_scene", {"actor": a})
            removed += 1

    roads_ns = t("editor_toolset.toolsets.scene.SceneTools.find_actors", {
        "name": "Road_NS_",
        "tag": "",
        "collision_channels": [],
    })
    roads_ew = t("editor_toolset.toolsets.scene.SceneTools.find_actors", {
        "name": "Road_EW_",
        "tag": "",
        "collision_channels": [],
    })

    ns_xforms = [t("editor_toolset.toolsets.actor.ActorTools.get_actor_transform", {"actor": a}) for a in roads_ns]
    ew_xforms = [t("editor_toolset.toolsets.actor.ActorTools.get_actor_transform", {"actor": a}) for a in roads_ew]
    return {"removed": removed, "ns": ns_xforms, "ew": ew_xforms}
"""


def world_bounds_from_xform(xf: dict) -> tuple[float, float, float, float]:
    loc = xf["location"]
    rot = xf["rotation"]
    scl = xf["scale"]
    yaw_rad = math.radians(rot["yaw"])
    cos_y = math.cos(yaw_rad)
    sin_y = math.sin(yaw_rad)

    xs, ys = [], []
    for lx in (ROAD_LOCAL_MIN_X, ROAD_LOCAL_MAX_X):
        for ly in (ROAD_LOCAL_MIN_Y, ROAD_LOCAL_MAX_Y):
            sx = lx * scl["x"]
            sy = ly * scl["y"]
            xs.append(loc["x"] + sx * cos_y - sy * sin_y)
            ys.append(loc["y"] + sx * sin_y + sy * cos_y)
    return min(xs), max(xs), min(ys), max(ys)


def build_batch_script(items: list[tuple[int, float, float, float, float]]) -> str:
    items_json = json.dumps(items)
    return f"""
import json

POST_ASSET = "/Game/IronCore/Meshes/Roads/Props/traffic__delineator__post_02/StaticMeshes/Object_4"
BASE_ASSET = "/Game/IronCore/Meshes/Roads/Props/traffic__delineator__post_02/StaticMeshes/Object_5"
FOLDER_PATH = "Props/Delineators"
ITEMS = {items_json}

def t(name, args=None):
    return execute_tool(name, json.dumps(args or {{}}))["returnValue"]

def run():
    for idx, x, y, z, yaw in ITEMS:
        xform = {{
            "location": {{"x": float(x), "y": float(y), "z": float(z)}},
            "rotation": {{"pitch": 0.0, "yaw": float(yaw), "roll": 0.0}},
            "scale": {{"x": 1.0, "y": 1.0, "z": 1.0}},
        }}
        base_actor = t("editor_toolset.toolsets.scene.SceneTools.add_to_scene_from_asset", {{
            "asset_path": BASE_ASSET,
            "name": f"DelineatorBase_{{idx:04d}}",
            "xform": xform,
            "snap_to_ground": False,
        }})
        t("editor_toolset.toolsets.scene.SceneTools.set_actor_folder", {{
            "actor": base_actor,
            "folder_path": FOLDER_PATH,
        }})
        post_actor = t("editor_toolset.toolsets.scene.SceneTools.add_to_scene_from_asset", {{
            "asset_path": POST_ASSET,
            "name": f"DelineatorPost_{{idx:04d}}",
            "xform": xform,
            "snap_to_ground": False,
        }})
        t("editor_toolset.toolsets.scene.SceneTools.set_actor_folder", {{
            "actor": post_actor,
            "folder_path": FOLDER_PATH,
        }})
    return {{"spawned": len(ITEMS)}}
"""


def main() -> None:
    client = UnrealMCPClient()
    info = client.execute_script(QUERY_ROADS_AND_CLEAR_SCRIPT)
    print(f"Cleared {info['removed']} old actors; found {len(info['ns'])} Road_NS and {len(info['ew'])} Road_EW.", flush=True)

    placements = []
    idx = 0
    for xf in info["ns"]:
        min_x, max_x, min_y, max_y = world_bounds_from_xform(xf)
        cx = 0.5 * (min_x + max_x)
        cy = 0.5 * (min_y + max_y)
        half_span = 0.5 * (max_y - min_y) - END_MARGIN_CM
        k_max = int(math.floor(half_span / SPACING_CM))
        for k in range(-k_max, k_max + 1):
            placements.append((idx, cx, cy + k * SPACING_CM, SURFACE_Z_CM, 0.0))
            idx += 1

    for xf in info["ew"]:
        min_x, max_x, min_y, max_y = world_bounds_from_xform(xf)
        cx = 0.5 * (min_x + max_x)
        cy = 0.5 * (min_y + max_y)
        half_span = 0.5 * (max_x - min_x) - END_MARGIN_CM
        k_max = int(math.floor(half_span / SPACING_CM))
        for k in range(-k_max, k_max + 1):
            placements.append((idx, cx + k * SPACING_CM, cy, SURFACE_Z_CM, 90.0))
            idx += 1

    total = len(placements)
    print(f"Spawning {total} delineator posts ({total * 2} actors) in batches of {BATCH_SIZE}...", flush=True)
    for start in range(0, total, BATCH_SIZE):
        batch = placements[start : start + BATCH_SIZE]
        client.execute_script(build_batch_script(batch))
        print(f"  Batch {start // BATCH_SIZE + 1}/{(total + BATCH_SIZE - 1) // BATCH_SIZE}: {start + len(batch)}/{total} posts", flush=True)

    print(json.dumps({
        "ns_segments": len(info["ns"]),
        "ew_segments": len(info["ew"]),
        "total_delineator_posts": total,
        "spacing_cm": SPACING_CM,
        "surface_z_cm": SURFACE_Z_CM,
        "folder": "Props/Delineators",
    }, indent=2), flush=True)


if __name__ == "__main__":
    main()
