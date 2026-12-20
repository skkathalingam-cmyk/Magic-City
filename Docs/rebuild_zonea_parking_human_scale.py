import bpy
import bmesh
import mathutils
import os

SRC_GLB = r"C:\Games\magic-city\Asset_Library\01_Raw\Roads\parking\new_parking_lot.glb"
OUT_FBX = r"C:\Games\magic-city\Asset_Library\03_Exports\Buildings\ZoneA\SM_ZoneA_NewParkingLot_HS.fbx"

SX = 3.548
SY = 3.548
Z_ASPHALT = -0.0422

DELETE_NAMES = {
    "gate1_static_gate_m_0",
    "gate1_movable_gate_m_0",
    "gate2_static_gate_m_0",
    "gate2_movable_gate_m_0",
}

GROUND_ONLY = {"Base_base_m_0", "Base_marks_m_0"}
WALL_FENCE_Z = {
    "Base_fencebase_mat_0":  1.20,
    "Base_fenceframe_mat_0": 0.96,
    "Base_fencemesh_mat_0":  0.96,
    "Base_fencerings_mat_0": 0.96,
}
LAMP_NAMES = {
    "Base_lampframe_m_0",
    "Base_lampgrill_m_0",
    "Base_lamp3_m_0",
    "Base_fix_m_0",
    "Base_Lights_m_0",
}

BOOTH_ANCHOR_X = 17.10
BOOTH_ANCHOR_Y = -6.93
BOOTH_TARGET_X = 60.5
BOOTH_TARGET_Y = -9.5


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


def add_box(bm, cx, cy, z0, sx, sy, sz):
    m = mathutils.Matrix.Translation((cx, cy, z0 + sz * 0.5)) @ mathutils.Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)


def make_obj(name, bm, mat):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if mat:
        me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SRC_GLB)

    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes:
        o.select_set(True)
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    for o in meshes:
        o.location.z -= Z_ASPHALT
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes:
        o.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    kept = []
    frame_mat = None
    wall_mat = None
    mesh_mat = None
    sign_obj = None

    for o in list(bpy.data.objects):
        if o.type != 'MESH':
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        if o.name in DELETE_NAMES:
            bpy.data.objects.remove(o, do_unlink=True)
            continue

        if o.name == "Base_fenceframe_mat_0" and o.data.materials:
            frame_mat = o.data.materials[0]
        elif o.name == "Base_fencebase_mat_0" and o.data.materials:
            wall_mat = o.data.materials[0]
        elif o.name == "Base_fencemesh_mat_0" and o.data.materials:
            mesh_mat = o.data.materials[0]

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
        elif o.name in LAMP_NAMES:
            for v in o.data.vertices:
                v.co.x *= SX
                v.co.y *= SY
            o.data.update()
        else:
            dx = BOOTH_TARGET_X - BOOTH_ANCHOR_X
            dy = BOOTH_TARGET_Y - BOOTH_ANCHOR_Y
            for v in o.data.vertices:
                v.co.x += dx
                v.co.y += dy
            o.data.update()
            if o.name == "Base_atlas_mat_0":
                sign_obj = o
        kept.append(o)

    # 1. Add grounded steel pole right beneath the P 24h PARKING sign (eliminates floating sign!)
    if sign_obj is not None:
        mn_s, mx_s = world_bbox([sign_obj])
        sx_c = (mn_s[0] + mx_s[0]) * 0.5
        sy_c = (mn_s[1] + mx_s[1]) * 0.5
        bm_pole = bmesh.new()
        add_box(bm_pole, sx_c, sy_c, 0.0, 0.12, 0.12, mx_s[2] + 0.08)
        kept.append(make_obj("FrontSignPole", bm_pole, frame_mat))

    # 2. Build clean front (+X edge) compound fence panels, posts, top rail & concrete barrier ends
    #    framing an unobstructed 12.0m wide entrance opening (Y = -6.0 .. +6.0)
    x_front = 63.3
    bm_wall = bmesh.new()
    bm_frame = bmesh.new()
    bm_fmesh = bmesh.new()
    for y0, y1 in [(-30.3, -6.0), (6.0, 30.3)]:
        span = y1 - y0
        yc = (y0 + y1) * 0.5
        # Solid concrete base barrier (0.82m tall)
        add_box(bm_wall, x_front, yc, 0.0, 0.42, span, 0.82)
        # Top rail & bottom rail for chain-link fence (0.82m .. 2.24m)
        add_box(bm_frame, x_front, yc, 2.18, 0.09, span, 0.09)
        add_box(bm_frame, x_front, yc, 0.86, 0.08, span, 0.08)
        # Chain-link fence infill panel
        add_box(bm_fmesh, x_front, yc, 0.88, 0.03, span - 0.16, 1.32)
        # Vertical steel posts every ~4m + heavy end post at entrance edge
        n_posts = max(2, int(round(span / 4.0)))
        for i in range(n_posts + 1):
            py = y0 + span * i / n_posts
            is_end = (abs(py - (-6.0)) < 0.1 or abs(py - 6.0) < 0.1)
            pw = 0.22 if is_end else 0.10
            ph = 2.38 if is_end else 2.28
            add_box(bm_frame, x_front, py, 0.0, pw, pw, ph)

    kept.append(make_obj("FrontCompoundWall", bm_wall, wall_mat))
    kept.append(make_obj("FrontCompoundFrame", bm_frame, frame_mat))
    kept.append(make_obj("FrontCompoundMesh", bm_fmesh, mesh_mat))

    # Join all into one clean multi-material static mesh
    bpy.ops.object.select_all(action='DESELECT')
    for o in kept:
        o.select_set(True)
    bpy.context.view_layer.objects.active = kept[0]
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = "SM_ZoneA_NewParkingLot_HS"
    joined.data.name = "SM_ZoneA_NewParkingLot_HS"

    mn, mx = world_bbox([joined])
    print(f"REBUILT WITH FRONT FENCE & SIGN POLE: size={[round(mx[i]-mn[i],3) for i in range(3)]}, mats={len(joined.data.materials)}")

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
