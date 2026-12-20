import bpy
import bmesh
import mathutils
import os

SRC_GLB = r"C:\Games\magic-city\Asset_Library\01_Raw\Roads\parking\new_parking_lot.glb"
OUT_FBX = r"C:\Games\magic-city\Asset_Library\03_Exports\Buildings\ZoneA\SM_ZoneA_NewParkingLot_Clean.fbx"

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
    "Base_fencebase_mat_0":  1.20,  # ~0.83m tall concrete barrier wall
    "Base_fenceframe_mat_0": 0.96,  # ~2.29m tall fence frame
    "Base_fencemesh_mat_0":  0.96,  # ~2.20m tall chain-link mesh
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


def vert_bbox(obj):
    xs = [v.co.x for v in obj.data.vertices]
    ys = [v.co.y for v in obj.data.vertices]
    zs = [v.co.z for v in obj.data.vertices]
    return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


def add_box(bm, cx, cy, z0, sx, sy, sz):
    m = mathutils.Matrix.Translation((cx, cy, z0 + sz * 0.5)) @ mathutils.Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)


def apply_box_uvs(bm, scale=0.25):
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for l in f.loops:
            co = l.vert.co
            if az >= ax and az >= ay:
                l[uv_layer].uv = (co.x * scale, co.y * scale)
            elif ax >= ay:
                l[uv_layer].uv = (co.y * scale, co.z * scale)
            else:
                l[uv_layer].uv = (co.x * scale, co.z * scale)


def make_obj(name, bm, mat, uv_scale=0.25):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    apply_box_uvs(bm, uv_scale)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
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
    ground_obj = None

    for o in list(bpy.data.objects):
        if o.type != 'MESH':
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        if o.name in DELETE_NAMES:
            print(f"DELETED BOOM GATE: {o.name}")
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
            if o.name == "Base_base_m_0":
                ground_obj = o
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

    # Read TRUE vertex bounds of asphalt parcel (zero stale bound_box!)
    g_min, g_max = vert_bbox(ground_obj)
    x_min, x_max = g_min[0], g_max[0]
    y_min, y_max = g_min[1], g_max[1]
    print(f"PARCEL BOUNDS: X=[{x_min:.2f}, {x_max:.2f}], Y=[{y_min:.2f}, {y_max:.2f}]")

    # 1. Grounded steel pole directly under the TRUE vertex position of P 24h PARKING sign (NO stray center pole!)
    if sign_obj is not None:
        s_min, s_max = vert_bbox(sign_obj)
        sx_c = (s_min[0] + s_max[0]) * 0.5
        sy_c = (s_min[1] + s_max[1]) * 0.5
        print(f"SIGN POLE EXACT POS: ({sx_c:.2f}, {sy_c:.2f}), top={s_max[2]:.2f}")
        bm_pole = bmesh.new()
        add_box(bm_pole, sx_c, sy_c, 0.0, 0.12, 0.12, s_max[2] + 0.05)
        kept.append(make_obj("SignPoleExact", bm_pole, frame_mat, uv_scale=0.5))

    # 2. Continuous sealed perimeter concrete barrier wall + chain-link fence + heavy corner pillars around ALL 4 sides
    #    ONLY the 12.0m wide entrance opening (Y = -6.0 .. +6.0 on x_max side) is left passable!
    bm_wall = bmesh.new()
    bm_frame = bmesh.new()
    bm_fmesh = bmesh.new()

    wall_t = 0.44
    wall_h = 0.85
    fence_top = 2.24

    # Front (+X entrance edge) in two solid segments leaving exact 12.0m opening
    for y0, y1 in [(y_min, -6.0), (6.0, y_max)]:
        span = y1 - y0
        yc = (y0 + y1) * 0.5
        add_box(bm_wall, x_max - wall_t * 0.5, yc, -0.05, wall_t, span, wall_h + 0.05)
        add_box(bm_frame, x_max - wall_t * 0.5, yc, fence_top - 0.06, 0.09, span, 0.09)
        add_box(bm_frame, x_max - wall_t * 0.5, yc, wall_h + 0.02, 0.08, span, 0.08)
        add_box(bm_fmesh, x_max - wall_t * 0.5, yc, wall_h + 0.04, 0.04, span, fence_top - wall_h - 0.10)
        n_posts = max(2, int(round(span / 4.0)))
        for i in range(n_posts + 1):
            py = y0 + span * i / n_posts
            is_end = (abs(py - (-6.0)) < 0.15 or abs(py - 6.0) < 0.15)
            pw = 0.30 if is_end else 0.10
            ph = 2.38 if is_end else 2.28
            add_box(bm_frame, x_max - wall_t * 0.5, py, 0.0, pw, pw, ph)

    # Rear (-X) & Side (y_min, y_max) continuous solid barrier backing so ZERO trespass gaps exist anywhere
    add_box(bm_wall, x_min + wall_t * 0.5, (y_min + y_max) * 0.5, -0.05, wall_t, (y_max - y_min), wall_h + 0.05)
    add_box(bm_fmesh, x_min + wall_t * 0.5, (y_min + y_max) * 0.5, wall_h + 0.02, 0.05, (y_max - y_min), fence_top - wall_h - 0.04)
    for y_side, sgn in [(y_min + wall_t * 0.5, 1), (y_max - wall_t * 0.5, -1)]:
        add_box(bm_wall, (x_min + x_max) * 0.5, y_side, -0.05, (x_max - x_min), wall_t, wall_h + 0.05)
        add_box(bm_fmesh, (x_min + x_max) * 0.5, y_side, wall_h + 0.02, (x_max - x_min), 0.05, fence_top - wall_h - 0.04)

    # 4 heavy sealed corner pillars closing EVERY corner seam tightly
    for cx in (x_min + 0.25, x_max - 0.25):
        for cy in (y_min + 0.25, y_max - 0.25):
            add_box(bm_wall, cx, cy, -0.05, 0.65, 0.65, 2.40)

    kept.append(make_obj("SealedPerimeterWall", bm_wall, wall_mat, uv_scale=0.35))
    kept.append(make_obj("SealedPerimeterFrame", bm_frame, frame_mat, uv_scale=0.5))
    kept.append(make_obj("SealedPerimeterMesh", bm_fmesh, mesh_mat, uv_scale=0.6))

    bpy.ops.object.select_all(action='DESELECT')
    for o in kept:
        o.select_set(True)
    bpy.context.view_layer.objects.active = kept[0]
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = "SM_ZoneA_NewParkingLot_Clean"
    joined.data.name = "SM_ZoneA_NewParkingLot_Clean"

    mn, mx = vert_bbox(joined)
    print(f"CLEAN PARKING LOT: size={[round(mx[i]-mn[i],3) for i in range(3)]}, mats={len(joined.data.materials)}")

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
