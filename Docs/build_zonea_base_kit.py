import bpy
import bmesh
import math
import mathutils
import os

OUT_DIR = r"C:\Games\magic-city\Asset_Library\03_Exports\Buildings\ZoneA"
OUT_FBX = os.path.join(OUT_DIR, "ZoneA_BaseKit.fbx")

# Material slot indices:
# 0: MI_ZoneA_PlazaStone
# 1: MI_ZoneA_PodiumConcrete
# 2: MI_ZoneA_Asphalt
# 3: MI_ZoneA_FountainWater
# 4: MI_ZoneA_DarkDetail

MAT_SPECS = [
    ("MI_ZoneA_PlazaStone", (0.847, 0.796, 0.722, 1.0), 0.80),
    ("MI_ZoneA_PodiumConcrete", (0.839, 0.831, 0.808, 1.0), 0.85),
    ("MI_ZoneA_Asphalt", (0.290, 0.294, 0.282, 1.0), 0.85),
    ("MI_ZoneA_FountainWater", (0.290, 0.537, 0.667, 1.0), 0.10),
    ("MI_ZoneA_DarkDetail", (0.220, 0.215, 0.205, 1.0), 0.55),
]

Z_BOT = -0.25       # Embedded below GroundPlane (-0.10m)
Z_PLAZA = 0.16      # Flush with road sidewalks (0.1516m)
Z_POD_BOT = -1.50   # Buried podium base
Z_POD_TOP = 0.24    # 0.08m (8cm) above plaza paving


def ensure_materials():
    mats = []
    for name, col, rough in MAT_SPECS:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = col
            bsdf.inputs["Roughness"].default_value = rough
        mats.append(m)
    return mats


def apply_box_uvs(bm, uv_layer, scale=0.5):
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


def add_box(bm, cx, cy, z0, sx, sy, sz, mat_idx):
    m = mathutils.Matrix.Translation((cx, cy, z0 + sz * 0.5)) @ mathutils.Matrix.Diagonal((sx, sy, sz, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    for v in res["verts"]:
        for f in v.link_faces:
            f.material_index = mat_idx


def add_rounded_slab(bm, w, l, z0, z1, r, mat_idx, segs=4):
    hw, hl = w * 0.5, l * 0.5
    r = min(r, hw * 0.35, hl * 0.35)
    pts = []
    for sx, sy, a0 in [(1, 1, 0), (-1, 1, math.pi * 0.5), (-1, -1, math.pi), (1, -1, math.pi * 1.5)]:
        cx, cy = sx * (hw - r), sy * (hl - r)
        for i in range(segs + 1):
            ang = a0 + (math.pi * 0.5) * i / segs
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    bot_vs = [bm.verts.new((x, y, z0)) for x, y in pts]
    top_vs = [bm.verts.new((x, y, z1)) for x, y in pts]
    try:
        f_bot = bm.faces.new(list(reversed(bot_vs)))
        f_bot.material_index = mat_idx
        f_top = bm.faces.new(top_vs)
        f_top.material_index = mat_idx
    except ValueError:
        pass
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        try:
            fw = bm.faces.new((bot_vs[i], bot_vs[j], top_vs[j], top_vs[i]))
            fw.material_index = mat_idx
        except ValueError:
            pass


def add_cylinder(bm, cx, cy, z0, r, h, mat_idx, segs=28):
    m = mathutils.Matrix.Translation((cx, cy, z0 + h * 0.5))
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=h, matrix=m)
    for v in res["verts"]:
        for f in v.link_faces:
            f.material_index = mat_idx


def add_ring(bm, cx, cy, z0, r_in, r_out, h, mat_idx, segs=32):
    v_in_b, v_in_t, v_out_b, v_out_t = [], [], [], []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        ca, sa = math.cos(ang), math.sin(ang)
        v_in_b.append(bm.verts.new((cx + r_in * ca, cy + r_in * sa, z0)))
        v_in_t.append(bm.verts.new((cx + r_in * ca, cy + r_in * sa, z0 + h)))
        v_out_b.append(bm.verts.new((cx + r_out * ca, cy + r_out * sa, z0)))
        v_out_t.append(bm.verts.new((cx + r_out * ca, cy + r_out * sa, z0 + h)))
    for i in range(segs):
        j = (i + 1) % segs
        for quad in [
            (v_in_t[i], v_out_t[i], v_out_t[j], v_in_t[j]),
            (v_out_b[i], v_out_b[j], v_out_t[j], v_out_t[i]),
            (v_in_b[j], v_in_b[i], v_in_t[i], v_in_t[j]),
        ]:
            try:
                f = bm.faces.new(quad)
                f.material_index = mat_idx
            except ValueError:
                pass


def add_stone_arc_curb(bm, cx, cy, z0, r_in, r_out, a_deg0, a_deg1, curb_h, segs=12):
    """Neutral stone planter curb arc (no dummy green vegetation)."""
    a0, a1 = math.radians(a_deg0), math.radians(a_deg1)
    ib, it, ob, ot = [], [], [], []
    for i in range(segs + 1):
        ang = a0 + (a1 - a0) * i / segs
        ca, sa = math.cos(ang), math.sin(ang)
        ib.append(bm.verts.new((cx + r_in * ca, cy + r_in * sa, z0)))
        it.append(bm.verts.new((cx + r_in * ca, cy + r_in * sa, z0 + curb_h)))
        ob.append(bm.verts.new((cx + r_out * ca, cy + r_out * sa, z0)))
        ot.append(bm.verts.new((cx + r_out * ca, cy + r_out * sa, z0 + curb_h)))
    for i in range(segs):
        for quad in [
            (it[i], ot[i], ot[i + 1], it[i + 1]),
            (ob[i], ob[i + 1], ot[i + 1], ot[i]),
            (ib[i + 1], ib[i], it[i], it[i + 1]),
        ]:
            try:
                f = bm.faces.new(quad)
                f.material_index = 1
            except ValueError:
                pass
    for quad in [(ib[0], ob[0], ot[0], it[0]), (ob[-1], ib[-1], it[-1], ot[-1])]:
        try:
            f = bm.faces.new(quad)
            f.material_index = 1
        except ValueError:
            pass


def add_buried_podium(bm, cx, cy, sx, sy, lip_h=0.04, lip_w=0.45):
    """Buried podium footprint: body Z=-1.50..0.24m (0.08m above plaza), subtle 0.04m outline rim."""
    add_box(bm, cx, cy, Z_POD_BOT, sx, sy, Z_POD_TOP - Z_POD_BOT, 1)
    add_box(bm, cx + (sx - lip_w) * 0.5, cy, Z_POD_TOP, lip_w, sy, lip_h, 4)
    add_box(bm, cx - (sx - lip_w) * 0.5, cy, Z_POD_TOP, lip_w, sy, lip_h, 4)
    add_box(bm, cx, cy + (sy - lip_w) * 0.5, Z_POD_TOP, sx - 2 * lip_w, lip_w, lip_h, 4)
    add_box(bm, cx, cy - (sy - lip_w) * 0.5, Z_POD_TOP, sx - 2 * lip_w, lip_w, lip_h, 4)


def add_steps(bm, cx, cy, z0, w, depth, h, axis='x', sign=-1, steps=3):
    for i in range(steps):
        sd = depth * (1.0 - i / steps)
        sh = h / steps
        sz = z0 + i * sh
        if axis == 'x':
            add_box(bm, cx + sign * (depth - sd) * 0.5, cy, sz, sd, w, sh, 4)
        else:
            add_box(bm, cx, cy + sign * (depth - sd) * 0.5, sz, w, sd, sh, 4)


def finalize_obj(name, bm, mats):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    apply_box_uvs(bm, uv_layer, scale=0.5)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    return obj


def build_main_plaza(mats):
    """SM_ZoneA_MainPlaza_Base: 265.3m (X) x 174.3m (Y), flush Z=0.16m, buried podium footprints."""
    bm = bmesh.new()
    W, L = 265.3, 174.3
    add_rounded_slab(bm, W, L, Z_BOT, Z_PLAZA, 3.0, 0)

    # Central circular plaza paving rings + 8 radial spokes
    add_ring(bm, 0.0, 0.0, Z_PLAZA, 41.5, 43.0, 0.02, 4, segs=36)
    add_ring(bm, 0.0, 0.0, Z_PLAZA, 27.5, 29.0, 0.02, 4, segs=32)
    for i in range(8):
        ang = math.radians(i * 45.0)
        mx, my = 35.0 * math.cos(ang), 35.0 * math.sin(ang)
        m = mathutils.Matrix.Translation((mx, my, Z_PLAZA + 0.01)) @ mathutils.Matrix.Rotation(ang, 4, 'Z') @ mathutils.Matrix.Diagonal((13.0, 1.1, 0.02, 1.0))
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = 4

    # Central circular fountain basin (low profile, crisp stone rim + blue water)
    add_ring(bm, 0.0, 0.0, Z_PLAZA, 12.2, 14.0, 0.45, 1, segs=32)
    add_cylinder(bm, 0.0, 0.0, Z_PLAZA + 0.05, 12.2, 0.30, 3, segs=32)
    add_ring(bm, 0.0, 0.0, Z_PLAZA + 0.35, 4.8, 5.8, 0.35, 1, segs=24)
    add_cylinder(bm, 0.0, 0.0, Z_PLAZA + 0.40, 4.8, 0.25, 3, segs=24)

    # 3 curved neutral stone planter curb arcs (NO green geometry)
    add_stone_arc_curb(bm, 0.0, 0.0, Z_PLAZA, 19.5, 24.0,  25.0, 155.0, 0.26, segs=12)
    add_stone_arc_curb(bm, 0.0, 0.0, Z_PLAZA, 19.5, 24.0, 175.0, 260.0, 0.26, segs=10)
    add_stone_arc_curb(bm, 0.0, 0.0, Z_PLAZA, 19.5, 24.0, 280.0, 345.0, 0.26, segs=10)

    # 5 Buried Podium Footprints (Z_POD_TOP = 0.24m, 0.08m above plaza):
    # 1) Top-center stepped rectangular podium (+X North) with entrance steps facing fountain
    add_buried_podium(bm, 88.0, 0.0, 46.0, 90.0)
    add_steps(bm, 63.0, 0.0, Z_PLAZA, 38.0, 3.6, 0.08, axis='x', sign=-1)
    # 2) Upper-left rectangular podium
    add_buried_podium(bm, 30.0, -60.0, 58.0, 36.0)
    # 3) Upper-right rectangular podium
    add_buried_podium(bm, 30.0,  60.0, 58.0, 36.0)
    # 4) Lower-left L-shaped podium
    add_buried_podium(bm, -86.0, -50.0, 50.0, 56.0)
    add_buried_podium(bm, -50.0, -61.0, 34.0, 34.0)
    # 5) Lower-right L-shaped podium
    add_buried_podium(bm, -86.0,  50.0, 50.0, 56.0)
    add_buried_podium(bm, -50.0,  61.0, 34.0, 34.0)

    # 2 Corner Subway Entrance Kiosk outlines
    for sy in (-68.0, 68.0):
        add_box(bm, 112.0, sy, Z_PLAZA, 14.0, 10.0, 0.22, 4)

    return finalize_obj("SM_ZoneA_MainPlaza_Base", bm, mats)


def build_parking_ramp_block(mats):
    """SM_ZoneA_ParkingRamp_Block: 127.65m (X) x 62.0m (Y), flush Z=0.16m, curved asphalt ramp + stripes."""
    bm = bmesh.new()
    W, L = 127.65, 62.0
    add_rounded_slab(bm, W, L, Z_BOT, Z_PLAZA, 3.0, 0)

    # Buried upper parking deck footprint
    add_buried_podium(bm, 18.0, 0.0, 76.0, 48.0)
    for i in range(-6, 7):
        add_box(bm, 18.0 + i * 5.2, -13.0, Z_POD_TOP + 0.01, 0.22, 9.0, 0.02, 4)
        add_box(bm, 18.0 + i * 5.2,  13.0, Z_POD_TOP + 0.01, 0.22, 9.0, 0.02, 4)

    # Descending asphalt parking approach + curved ramp cutout
    add_box(bm, -38.0, 0.0, Z_PLAZA, 36.0, 44.0, 0.03, 2)
    m_ramp = mathutils.Matrix.Translation((-23.0, -9.0, Z_PLAZA - 0.15)) @ mathutils.Matrix.Rotation(math.radians(4.0), 4, 'Y') @ mathutils.Matrix.Diagonal((16.0, 14.0, 0.18, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=m_ramp)
    for v in res["verts"]:
        for f in v.link_faces:
            f.material_index = 2
    return finalize_obj("SM_ZoneA_ParkingRamp_Block", bm, mats)


def build_courtyard_u(mats):
    """SM_ZoneA_Courtyard_U: 127.65m (X) x 115.65m (Y), flush Z=0.16m, buried U-wings + center stone feature."""
    bm = bmesh.new()
    W, L = 127.65, 115.65
    add_rounded_slab(bm, W, L, Z_BOT, Z_PLAZA, 3.0, 0)
    add_buried_podium(bm,  28.0,   0.0, 48.0, 96.0)
    add_buried_podium(bm, -20.0, -34.0, 48.0, 28.0)
    add_buried_podium(bm, -20.0,  34.0, 48.0, 28.0)
    # Neutral stone inner courtyard planter curb
    add_box(bm, -20.0, 0.0, Z_PLAZA, 14.0, 14.0, 0.14, 1)
    return finalize_obj("SM_ZoneA_Courtyard_U", bm, mats)


def build_courtyard_square(mats):
    """SM_ZoneA_Courtyard_Square: 131.65m (X) x 62.0m (Y), flush Z=0.16m, buried hollow-square footprint."""
    bm = bmesh.new()
    W, L = 131.65, 62.0
    add_rounded_slab(bm, W, L, Z_BOT, Z_PLAZA, 3.0, 0)
    add_buried_podium(bm,  46.0, 0.0, 24.0, 48.0)
    add_buried_podium(bm, -46.0, 0.0, 24.0, 48.0)
    add_buried_podium(bm,  0.0,  18.0, 68.0, 12.0)
    add_buried_podium(bm,  0.0, -18.0, 68.0, 12.0)
    add_box(bm, 0.0, 0.0, Z_PLAZA, 10.0, 10.0, 0.14, 1)
    return finalize_obj("SM_ZoneA_Courtyard_Square", bm, mats)


def build_podium_block(name, W, L, mats, bays=1):
    bm = bmesh.new()
    add_rounded_slab(bm, W, L, Z_BOT, Z_PLAZA, 3.0, 0)
    if bays == 1:
        add_buried_podium(bm, 0.0, 0.0, W - 12.0, L - 10.0)
        add_steps(bm, 0.0, -(L - 10.0) * 0.5 - 1.5, Z_PLAZA, min(18.0, W * 0.3), 3.0, 0.08, axis='y', sign=-1)
    elif bays == 2:
        bw = (W - 20.0) * 0.5
        add_buried_podium(bm, -(bw * 0.5 + 4.0), 0.0, bw, L - 9.0)
        add_buried_podium(bm,  (bw * 0.5 + 4.0), 0.0, bw, L - 9.0)
    else:
        bw = (W - 26.0) / 3.0
        for i in (-1, 0, 1):
            add_buried_podium(bm, i * (bw + 5.0), 0.0, bw, L - 9.0)
    return finalize_obj(name, bm, mats)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = ensure_materials()

    objs = [
        build_main_plaza(mats),
        build_parking_ramp_block(mats),
        build_courtyard_u(mats),
        build_courtyard_square(mats),
        build_podium_block("SM_ZoneA_Podium_Block_A", 79.65, 115.65, mats, bays=1),
        build_podium_block("SM_ZoneA_Podium_Block_B", 127.65, 50.65, mats, bays=1),
        build_podium_block("SM_ZoneA_Podium_Block_C", 265.30, 49.30, mats, bays=3),
        build_podium_block("SM_ZoneA_Podium_Pair", 131.65, 50.65, mats, bays=2),
    ]

    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.fbx(
        filepath=OUT_FBX,
        use_selection=True,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Y',
        axis_up='Z',
        mesh_smooth_type='FACE',
        use_mesh_modifiers=True,
    )
    for o in objs:
        print(f"BUILT {o.name}: polys={len(o.data.polygons)}")


if __name__ == "__main__":
    main()
