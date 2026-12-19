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
# 3: MI_ZoneA_Hedge
# 4: MI_ZoneA_FountainWater
# 5: MI_ZoneA_DarkDetail

MAT_SPECS = [
    ("MI_ZoneA_PlazaStone", (0.847, 0.796, 0.722, 1.0), 0.75),
    ("MI_ZoneA_PodiumConcrete", (0.839, 0.831, 0.808, 1.0), 0.70),
    ("MI_ZoneA_Asphalt", (0.290, 0.294, 0.282, 1.0), 0.85),
    ("MI_ZoneA_Hedge", (0.310, 0.420, 0.227, 1.0), 0.85),
    ("MI_ZoneA_FountainWater", (0.290, 0.537, 0.667, 1.0), 0.10),
    ("MI_ZoneA_DarkDetail", (0.220, 0.215, 0.205, 1.0), 0.55),
]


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


def apply_box_uvs(bm, uv_layer, scale=0.25):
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


def add_rounded_slab(bm, w, l, z0, h, r, mat_idx, segs=4):
    """Create an extruded rounded-rectangle slab centered at (0,0) from z0 to z0+h."""
    hw, hl = w * 0.5, l * 0.5
    r = min(r, hw * 0.4, hl * 0.4)
    pts = []
    for sx, sy, a0 in [(1, 1, 0), (-1, 1, math.pi * 0.5), (-1, -1, math.pi), (1, -1, math.pi * 1.5)]:
        cx, cy = sx * (hw - r), sy * (hl - r)
        for i in range(segs + 1):
            ang = a0 + (math.pi * 0.5) * i / segs
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    bot_vs = [bm.verts.new((x, y, z0)) for x, y in pts]
    top_vs = [bm.verts.new((x, y, z0 + h)) for x, y in pts]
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


def add_cylinder(bm, cx, cy, z0, r, h, mat_idx, segs=24):
    m = mathutils.Matrix.Translation((cx, cy, z0 + h * 0.5))
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=h, matrix=m)
    for v in res["verts"]:
        for f in v.link_faces:
            f.material_index = mat_idx


def add_ring(bm, cx, cy, z0, r_in, r_out, h, mat_idx, segs=28):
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


def add_arc_planter(bm, cx, cy, z0, r_in, r_out, a_deg0, a_deg1, curb_h, hedge_h, segs=12):
    """Curved stone planter curb + recessed green hedge arc."""
    a0, a1 = math.radians(a_deg0), math.radians(a_deg1)
    # Outer curb + hedge inner block
    for r0, r1, h, midx in [(r_in, r_out, curb_h, 0), (r_in + 0.45, r_out - 0.45, curb_h + hedge_h, 3)]:
        ib, it, ob, ot = [], [], [], []
        for i in range(segs + 1):
            ang = a0 + (a1 - a0) * i / segs
            ca, sa = math.cos(ang), math.sin(ang)
            ib.append(bm.verts.new((cx + r0 * ca, cy + r0 * sa, z0)))
            it.append(bm.verts.new((cx + r0 * ca, cy + r0 * sa, z0 + h)))
            ob.append(bm.verts.new((cx + r1 * ca, cy + r1 * sa, z0)))
            ot.append(bm.verts.new((cx + r1 * ca, cy + r1 * sa, z0 + h)))
        for i in range(segs):
            for quad in [
                (it[i], ot[i], ot[i + 1], it[i + 1]),
                (ob[i], ob[i + 1], ot[i + 1], ot[i]),
                (ib[i + 1], ib[i], it[i], it[i + 1]),
            ]:
                try:
                    f = bm.faces.new(quad)
                    f.material_index = midx
                except ValueError:
                    pass
        for quad in [(ib[0], ob[0], ot[0], it[0]), (ob[-1], ib[-1], it[-1], ot[-1])]:
            try:
                f = bm.faces.new(quad)
                f.material_index = midx
            except ValueError:
                pass


def add_podium(bm, cx, cy, z0, sx, sy, h, parapet_h=0.35, parapet_w=0.6):
    """Podium massing with recessed roof deck and subtle parapet rim."""
    add_box(bm, cx, cy, z0, sx, sy, h, 1)
    # 4 parapet walls
    add_box(bm, cx + (sx - parapet_w) * 0.5, cy, z0 + h, parapet_w, sy, parapet_h, 1)
    add_box(bm, cx - (sx - parapet_w) * 0.5, cy, z0 + h, parapet_w, sy, parapet_h, 1)
    add_box(bm, cx, cy + (sy - parapet_w) * 0.5, z0 + h, sx - 2 * parapet_w, parapet_w, parapet_h, 1)
    add_box(bm, cx, cy - (sy - parapet_w) * 0.5, z0 + h, sx - 2 * parapet_w, parapet_w, parapet_h, 1)


def add_stairs(bm, cx, cy, z0, w, depth, h, axis='x', sign=-1, steps=5):
    for i in range(steps):
        frac = (i + 1) / steps
        sd = depth * (1.0 - i / steps)
        sh = h / steps
        sz = z0 + i * sh
        if axis == 'x':
            add_box(bm, cx + sign * (depth - sd) * 0.5, cy, sz, sd, w, sh, 5)
        else:
            add_box(bm, cx, cy + sign * (depth - sd) * 0.5, sz, w, sd, sh, 5)


def add_tree(bm, cx, cy, z0, scale=1.0):
    add_box(bm, cx, cy, z0, 1.8 * scale, 1.8 * scale, 0.35, 0)
    add_cylinder(bm, cx, cy, z0 + 0.35, 0.35 * scale, 2.2 * scale, 5, segs=8)
    m = mathutils.Matrix.Translation((cx, cy, z0 + 3.6 * scale))
    res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.9 * scale, matrix=m)
    for v in res["verts"]:
        for f in v.link_faces:
            f.material_index = 3


def finalize_obj(name, bm, mats):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    apply_box_uvs(bm, uv_layer, scale=0.12)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    return obj


def build_main_plaza(mats):
    """SM_ZoneA_MainPlaza_Base: 258m (X) x 168m (Y), bottom-center pivot."""
    bm = bmesh.new()
    W, L = 258.0, 168.0
    Z_PLAZA = 0.50

    # Base slab (0..0.30 dark curb, 0.30..0.50 beige plaza)
    add_rounded_slab(bm, W, L, 0.0, 0.30, 5.0, 5)
    add_rounded_slab(bm, W - 1.2, L - 1.2, 0.30, 0.20, 4.5, 0)

    # Central circular plaza paving rings + 8 radial accents
    add_ring(bm, 0.0, 0.0, Z_PLAZA, 41.5, 43.0, 0.04, 5, segs=36)
    add_ring(bm, 0.0, 0.0, Z_PLAZA, 27.5, 29.0, 0.04, 5, segs=32)
    for i in range(8):
        ang = math.radians(i * 45.0)
        ca, sa = math.cos(ang), math.sin(ang)
        mx, my = 35.0 * ca, 35.0 * sa
        m = mathutils.Matrix.Translation((mx, my, Z_PLAZA + 0.02)) @ mathutils.Matrix.Rotation(ang, 4, 'Z') @ mathutils.Matrix.Diagonal((13.0, 1.2, 0.04, 1.0))
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = 5

    # Central circular fountain basin + blue water disc + inner tier
    add_ring(bm, 0.0, 0.0, Z_PLAZA, 12.2, 14.0, 1.15, 1, segs=32)
    add_cylinder(bm, 0.0, 0.0, Z_PLAZA + 0.20, 12.2, 0.75, 4, segs=32)
    add_ring(bm, 0.0, 0.0, Z_PLAZA + 0.95, 4.8, 5.8, 0.75, 1, segs=24)
    add_cylinder(bm, 0.0, 0.0, Z_PLAZA + 1.05, 4.8, 0.50, 4, segs=24)

    # 3 curved green hedge/planter arcs surrounding the fountain
    add_arc_planter(bm, 0.0, 0.0, Z_PLAZA, 19.5, 24.5,  25.0, 155.0, 0.55, 0.85, segs=12)
    add_arc_planter(bm, 0.0, 0.0, Z_PLAZA, 19.5, 24.5, 175.0, 260.0, 0.55, 0.85, segs=10)
    add_arc_planter(bm, 0.0, 0.0, Z_PLAZA, 19.5, 24.5, 280.0, 345.0, 0.55, 0.85, segs=10)

    # 5 Podium Footprints (Z = 0.50 .. 3.50m):
    # 1) Top-center stepped/rectangular podium (+X North) with stairs facing plaza (-X)
    add_podium(bm, 86.0, 0.0, Z_PLAZA, 44.0, 86.0, 3.2)
    add_stairs(bm, 62.0, 0.0, Z_PLAZA, 36.0, 4.5, 1.4, axis='x', sign=-1)
    # 2) Upper-left rectangular podium (-Y West)
    add_podium(bm, 30.0, -58.0, Z_PLAZA, 56.0, 34.0, 2.8)
    add_box(bm, 30.0, -39.5, Z_PLAZA, 52.0, 2.5, 1.1, 3)  # hedge along plaza edge
    # 3) Upper-right rectangular podium (+Y East)
    add_podium(bm, 30.0, 58.0, Z_PLAZA, 56.0, 34.0, 2.8)
    add_box(bm, 30.0, 39.5, Z_PLAZA, 52.0, 2.5, 1.1, 3)
    # 4) Lower-left L-shaped podium (-X SW corner)
    add_podium(bm, -84.0, -48.0, Z_PLAZA, 48.0, 54.0, 2.8)
    add_podium(bm, -48.0, -59.0, Z_PLAZA, 32.0, 32.0, 2.8)
    add_box(bm, -58.0, -41.5, Z_PLAZA, 44.0, 2.5, 1.1, 3)
    # 5) Lower-right L-shaped podium (-X SE corner)
    add_podium(bm, -84.0, 48.0, Z_PLAZA, 48.0, 54.0, 2.8)
    add_podium(bm, -48.0, 59.0, Z_PLAZA, 32.0, 32.0, 2.8)
    add_box(bm, -58.0, 41.5, Z_PLAZA, 44.0, 2.5, 1.1, 3)

    # 2 Corner Subway Entrance Kiosks (top-left & top-right)
    for sy in (-66.0, 66.0):
        add_box(bm, 108.0, sy, Z_PLAZA, 14.0, 10.0, 2.4, 5)
        add_box(bm, 108.0, sy, Z_PLAZA + 2.4, 15.0, 11.0, 0.35, 1)

    # Perimeter trees
    for tx in (-95.0, -45.0, 10.0, 65.0):
        add_tree(bm, tx, -78.0, Z_PLAZA, scale=1.2)
        add_tree(bm, tx,  78.0, Z_PLAZA, scale=1.2)
    for ty in (-50.0, -25.0, 25.0, 50.0):
        add_tree(bm, 118.0, ty, Z_PLAZA, scale=1.1)

    return finalize_obj("SM_ZoneA_MainPlaza_Base", bm, mats)


def build_parking_ramp_block(mats):
    """SM_ZoneA_ParkingRamp_Block: 122m (X) x 56m (Y), bottom-center pivot."""
    bm = bmesh.new()
    W, L = 122.0, 56.0
    Z_PLAZA = 0.50
    add_rounded_slab(bm, W, L, 0.0, 0.30, 4.0, 5)
    add_rounded_slab(bm, W - 1.0, L - 1.0, 0.30, 0.20, 3.6, 0)

    # Upper parking deck (North/West portion)
    add_podium(bm, 18.0, 0.0, Z_PLAZA, 72.0, 44.0, 2.4, parapet_h=0.55)
    # Parking bay stripes on deck roof
    for i in range(-5, 6):
        add_box(bm, 18.0 + i * 5.5, -12.0, Z_PLAZA + 2.42, 0.25, 9.0, 0.04, 5)
        add_box(bm, 18.0 + i * 5.5,  12.0, Z_PLAZA + 2.42, 0.25, 9.0, 0.04, 5)

    # Descending asphalt ramp area on South (-X) side
    add_box(bm, -34.0, 0.0, Z_PLAZA, 32.0, 40.0, 0.12, 2)
    # Ramp slope up to deck
    m_ramp = mathutils.Matrix.Translation((-22.0, -8.0, Z_PLAZA + 1.2)) @ mathutils.Matrix.Rotation(math.radians(-11.0), 4, 'Y') @ mathutils.Matrix.Diagonal((16.0, 14.0, 0.3, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=m_ramp)
    for v in res["verts"]:
        for f in v.link_faces:
            f.material_index = 2
    # Hedge strip + trees
    add_box(bm, -54.0, 0.0, Z_PLAZA, 2.5, 42.0, 1.1, 3)
    add_tree(bm, -52.0, -22.0, Z_PLAZA)
    add_tree(bm, -52.0,  22.0, Z_PLAZA)
    add_tree(bm,  54.0, -22.0, Z_PLAZA)
    return finalize_obj("SM_ZoneA_ParkingRamp_Block", bm, mats)


def build_courtyard_u(mats):
    """SM_ZoneA_Courtyard_U: 112m (X) x 106m (Y), U-shaped podium with central courtyard."""
    bm = bmesh.new()
    W, L = 112.0, 106.0
    Z_PLAZA = 0.50
    add_rounded_slab(bm, W, L, 0.0, 0.30, 4.0, 5)
    add_rounded_slab(bm, W - 1.0, L - 1.0, 0.30, 0.20, 3.6, 0)
    # U-wings
    add_podium(bm, 24.0, 0.0, Z_PLAZA, 44.0, 90.0, 3.0)
    add_podium(bm, -18.0, -32.0, Z_PLAZA, 44.0, 26.0, 3.0)
    add_podium(bm, -18.0,  32.0, Z_PLAZA, 44.0, 26.0, 3.0)
    # Inner courtyard planter + tree + hedges
    add_box(bm, -18.0, 0.0, Z_PLAZA, 16.0, 16.0, 0.65, 3)
    add_tree(bm, -18.0, 0.0, Z_PLAZA + 0.65, scale=1.3)
    add_tree(bm, -48.0, -42.0, Z_PLAZA)
    add_tree(bm, -48.0,  42.0, Z_PLAZA)
    return finalize_obj("SM_ZoneA_Courtyard_U", bm, mats)


def build_courtyard_square(mats):
    """SM_ZoneA_Courtyard_Square: 124m (X) x 56m (Y), hollow-square podium with central courtyard."""
    bm = bmesh.new()
    W, L = 124.0, 56.0
    Z_PLAZA = 0.50
    add_rounded_slab(bm, W, L, 0.0, 0.30, 4.0, 5)
    add_rounded_slab(bm, W - 1.0, L - 1.0, 0.30, 0.20, 3.6, 0)
    # 4 perimeter podium bars around hollow courtyard
    add_podium(bm,  42.0, 0.0, Z_PLAZA, 24.0, 44.0, 3.0)
    add_podium(bm, -42.0, 0.0, Z_PLAZA, 24.0, 44.0, 3.0)
    add_podium(bm, 0.0,  16.0, Z_PLAZA, 60.0, 12.0, 3.0)
    add_podium(bm, 0.0, -16.0, Z_PLAZA, 60.0, 12.0, 3.0)
    # Central courtyard planter + tree
    add_box(bm, 0.0, 0.0, Z_PLAZA, 12.0, 10.0, 0.60, 3)
    add_tree(bm, 0.0, 0.0, Z_PLAZA + 0.60, scale=1.1)
    return finalize_obj("SM_ZoneA_Courtyard_Square", bm, mats)


def build_podium_block(name, W, L, h, mats, bays=1):
    bm = bmesh.new()
    Z_PLAZA = 0.50
    add_rounded_slab(bm, W, L, 0.0, 0.30, 4.0, 5)
    add_rounded_slab(bm, W - 1.0, L - 1.0, 0.30, 0.20, 3.6, 0)
    if bays == 1:
        add_podium(bm, 0.0, 0.0, Z_PLAZA, W - 14.0, L - 12.0, h)
        add_stairs(bm, 0.0, -(L - 12.0) * 0.5 - 2.0, Z_PLAZA, min(18.0, W * 0.3), 4.0, 1.2, axis='y', sign=-1)
    elif bays == 2:
        bw = (W - 22.0) * 0.5
        add_podium(bm, -(bw * 0.5 + 4.0), 0.0, Z_PLAZA, bw, L - 10.0, h)
        add_podium(bm,  (bw * 0.5 + 4.0), 0.0, Z_PLAZA, bw, L - 10.0, h)
        add_box(bm, 0.0, 0.0, Z_PLAZA, 4.0, L - 16.0, 0.85, 3)
    else:
        bw = (W - 28.0) / 3.0
        for i in (-1, 0, 1):
            add_podium(bm, i * (bw + 5.0), 0.0, Z_PLAZA, bw, L - 10.0, h)
            add_tree(bm, i * (bw + 5.0), -(L * 0.5 - 2.5), Z_PLAZA)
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
        build_podium_block("SM_ZoneA_Podium_Block_A", 74.0, 106.0, 3.0, mats, bays=1),
        build_podium_block("SM_ZoneA_Podium_Block_B", 122.0, 44.0, 3.4, mats, bays=1),
        build_podium_block("SM_ZoneA_Podium_Block_C", 258.0, 46.0, 3.0, mats, bays=3),
        build_podium_block("SM_ZoneA_Podium_Pair", 124.0, 44.0, 3.0, mats, bays=2),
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
