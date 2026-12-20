import bpy
import mathutils
import json

def world_bbox(objs):
    mins = [1e9, 1e9, 1e9]
    maxs = [-1e9, -1e9, -1e9]
    for o in objs:
        if o.type != 'MESH':
            continue
        for c in o.bound_box:
            wc = o.matrix_world @ mathutils.Vector(c)
            for i in range(3):
                mins[i] = min(mins[i], wc[i])
                maxs[i] = max(maxs[i], wc[i])
    return mins, maxs

def inspect_glb(path, label):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    mins, maxs = world_bbox(meshes)
    size = [round(maxs[i] - mins[i], 4) for i in range(3)]
    print(f"\n=== {label} ===")
    print(f"Path: {path}")
    print(f"Total objects: {len(bpy.data.objects)}, Meshes: {len(meshes)}")
    print(f"World BBox min: {[round(v, 4) for v in mins]} max: {[round(v, 4) for v in maxs]}")
    print(f"Total Size (X, Y, Z) m: {size}")
    print(f"Materials ({len(bpy.data.materials)}): {[m.name for m in bpy.data.materials]}")
    print("Objects:")
    for o in sorted(meshes, key=lambda x: x.name):
        mn, mx = world_bbox([o])
        sz = [round(mx[i] - mn[i], 4) for i in range(3)]
        ctr = [round((mn[i] + mx[i]) * 0.5, 4) for i in range(3)]
        mats = [ms.material.name for ms in o.material_slots if ms.material]
        print(f"  {o.name} | verts={len(o.data.vertices)} polys={len(o.data.polygons)} | size={sz} | min={[round(v,3) for v in mn]} max={[round(v,3) for v in mx]} | center={ctr} | origin={[round(v,3) for v in o.matrix_world.translation]} | mats={mats}")

inspect_glb(r"C:\Games\magic-city\Asset_Library\01_Raw\Roads\parking\new_parking_lot.glb", "NEW_PARKING_LOT")
inspect_glb(r"C:\Games\magic-city\Asset_Library\01_Raw\Roads\private_roads\private_road_pack.glb", "PRIVATE_ROAD_PACK")
