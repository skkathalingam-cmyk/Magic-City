import bpy
import bmesh
import mathutils
import os

SRC_GLB = r"C:\Games\magic-city\Asset_Library\01_Raw\Roads\parking\new_parking_lot.glb"
OUT_FBX = r"C:\Games\magic-city\Asset_Library\03_Exports\Buildings\ZoneA\SM_ZoneA_NewParkingLot_HS.fbx"

# Exact horizontal scale to fill the 127.65m x 62.0m Zone A parking parcel
SX = 3.548
SY = 3.548
Z_ASPHALT = -0.0422  # Base_base_m_0 native Z

# Entrance opening half-width (total 12.0m unobstructed gap centered at Y=0 on +X gate edge)
OPEN_Y_HALF = 6.0

# Objects to DELETE completely (boom gate posts + arms)
DELETE_NAMES = {
    "gate1_static_gate_m_0",
    "gate1_movable_gate_m_0",
    "gate2_static_gate_m_0",
    "gate2_movable_gate_m_0",
}

# Perimeter / ground layers stretched in XY to fill parcel, capped to human-scale Z
GROUND_ONLY = {"Base_base_m_0", "Base_marks_m_0"}
WALL_FENCE_Z = {
    "Base_fencebase_mat_0":  1.20,  # ~0.83m tall concrete barrier wall
    "Base_fenceframe_mat_0": 0.96,  # ~2.29m tall fence frame
    "Base_fencemesh_mat_0":  0.96,  # ~2.20m tall chain-link mesh
    "Base_fencerings_mat_0": 0.96,
}
# Lamp posts: scale XY positions out to perimeter, keep Z height human-scale (~6.8m)
LAMP_NAMES = {
    "Base_lampframe_m_0",
    "Base_lampgrill_m_0",
    "Base_lamp3_m_0",
    "Base_fix_m_0",
    "Base_Lights_m_0",
}
# Guard booth + sign + chair: keep 1:1 REAL-WORLD HUMAN SCALE (~2.6m tall booth, ~4.3m sign),
# anchor to the +X south-corner entrance next to the opening (NOT blocking the opening!)
BOOTH_ANCHOR_X = 17.10
BOOTH_ANCHOR_Y = -6.93
BOOTH_TARGET_X = 17.10 * SX - 0.5   # ~60.17m (just inside +X edge)
BOOTH_TARGET_Y = -10.5              # cleanly south of the Y=[-6..+6] opening!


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


def cut_opening_on_mesh(obj, x_min=55.0, y_half=OPEN_Y_HALF):
    """Remove any wall/fence polygon crossing the unobstructed entrance opening on the +X side."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.faces.ensure_lookup_table()
    to_del = []
    for f in bm.faces:
        c = f.calc_center_median()
        if c.x >= x_min and abs(c.y) < y_half:
            to_del.append(f)
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context='FACES')
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return len(to_del)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SRC_GLB)

    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes:
        o.select_set(True)
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    # Shift everything so asphalt surface sits at Z=0
    for o in meshes:
        o.location.z -= Z_ASPHALT
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes:
        o.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    kept = []
    for o in list(bpy.data.objects):
        if o.type != 'MESH':
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        if o.name in DELETE_NAMES:
            print(f"DELETED BOOM GATE: {o.name}")
            bpy.data.objects.remove(o, do_unlink=True)
            continue

        # Scale vertices cleanly by category
        if o.name in GROUND_ONLY:
            for v in o.data.vertices:
                v.co.x *= SX
                v.co.y *= SY
            o.data.update()
        elif o.name in WALL_FENCE_Z:
            zs = WALL_FENCE_Z[o.name]
            for v in o.data.vertices:
                v.co.x *= SX
                v.co.y *= SY
                v.co.z = max(v.co.z * zs, -0.05)
            o.data.update()
            removed = cut_opening_on_mesh(o, x_min=55.0, y_half=OPEN_Y_HALF)
            if removed:
                print(f"OPENED ENTRANCE on {o.name}: removed {removed} polys")
        elif o.name in LAMP_NAMES:
            # Move lamp XY positions to scaled perimeter while keeping Z human-scale (~6.8m)
            for v in o.data.vertices:
                v.co.x *= SX
                v.co.y *= SY
                v.co.z = v.co.z * 1.0
            o.data.update()
        else:
            # Guard booth, chair, P 24h sign: keep 1:1 REAL-WORLD HUMAN SCALE!
            # Translate cleanly to south side of entrance opening (outside the 12m gap)
            dx = BOOTH_TARGET_X - BOOTH_ANCHOR_X
            dy = BOOTH_TARGET_Y - BOOTH_ANCHOR_Y
            for v in o.data.vertices:
                v.co.x += dx
                v.co.y += dy
            o.data.update()
        kept.append(o)

    # Join into one clean multi-material mesh with bottom-center asphalt pivot
    bpy.ops.object.select_all(action='DESELECT')
    for o in kept:
        o.select_set(True)
    bpy.context.view_layer.objects.active = kept[0]
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = "SM_ZoneA_NewParkingLot_HS"
    joined.data.name = "SM_ZoneA_NewParkingLot_HS"

    mn, mx = world_bbox([joined])
    print(f"FINAL HUMAN-SCALE PARKING LOT: size={[round(mx[i]-mn[i],3) for i in range(3)]}, min={[round(v,3) for v in mn]}, max={[round(v,3) for v in mx]}, mats={len(joined.data.materials)}")

    bpy.ops.object.select_all(action='DESELECT')
    joined.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=OUT_FBX,
        use_selection=True,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Y',
        axis_up='Z',
        mesh_smooth_type='FACE',
        path_mode='COPY',
        embed_textures=True,
    )
    print(f"EXPORTED {OUT_FBX}")


if __name__ == "__main__":
    main()
