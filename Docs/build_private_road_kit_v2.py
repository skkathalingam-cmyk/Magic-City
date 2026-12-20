import bpy
import bmesh
import math
import mathutils
import os

OUT_DIR = r"C:\Games\magic-city\Asset_Library\03_Exports\Roads\private_roads"
OUT_FBX = os.path.join(OUT_DIR, "PrivateRoadKit_v2.fbx")
os.makedirs(OUT_DIR, exist_ok=True)

MAT_SPECS = [
    ("MI_ZA_Asphalt",        (0.165, 0.168, 0.172, 1.0), 0.80, 1.0/6.0),
    ("MI_ZA_PaintYellow",    (0.860, 0.620, 0.120, 1.0), 0.62, 1.0/2.0),
    ("MI_ZA_PaintWhite",     (0.880, 0.880, 0.860, 1.0), 0.62, 1.0/2.0),
    ("MI_ZA_PodiumConcrete", (0.720, 0.715, 0.695, 1.0), 0.84, 1.0/6.0),
]

W_ROAD = 6.0
Z_BOT = -0.25
Z_TOP = 0.1516
LINE_H = 0.016
EDGE_W = 0.14
EDGE_OFF = 2.68
DASH_W = 0.14
DASH_LEN = 3.0
DASH_GAP = 3.0
LANE_OFF = 1.34  # center of each lane


def ensure_materials():
    mats = []
    for name, col, rough, _ in MAT_SPECS:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = col
            bsdf.inputs["Roughness"].default_value = rough
        mats.append(m)
    return mats


def apply_box_uvs(bm, uv_layer):
    for f in bm.faces:
        midx = f.material_index
        scale = MAT_SPECS[midx][3] if 0 <= midx < len(MAT_SPECS) else 0.25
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
    if sx <= 0 or sy <= 0 or sz <= 0:
        return
    m = mathutils.Matrix.Translation((cx, cy, z0 + sz * 0.5)) @ mathutils.Matrix.Diagonal((sx, sy, sz, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    for v in res["verts"]:
        for f in v.link_faces:
            f.material_index = mat_idx


def add_straight_arrow(bm, cx, cy, yaw_deg=0.0, length=2.4, width=0.95):
    """Crisp solid white directional arrow (shaft + triangular head), raised LINE_H above Z_TOP."""
    # Local points pointing along +X
    hw_s = 0.14
    hw_h = width * 0.5
    x_back = -length * 0.5
    x_mid = length * 0.12
    x_tip = length * 0.5
    rot = mathutils.Matrix.Rotation(math.radians(yaw_deg), 4, 'Z')
    trans = mathutils.Matrix.Translation((cx, cy, 0.0))
    xf = trans @ rot

    # Shaft quad
    shaft = [
        (x_back, -hw_s), (x_mid, -hw_s), (x_mid, hw_s), (x_back, hw_s)
    ]
    # Head triangle
    head = [
        (x_mid, -hw_h), (x_tip, 0.0), (x_mid, hw_h)
    ]
    for poly in (shaft, head):
        bot = [bm.verts.new(xf @ mathutils.Vector((x, y, Z_TOP))) for x, y in poly]
        top = [bm.verts.new(xf @ mathutils.Vector((x, y, Z_TOP + LINE_H))) for x, y in poly]
        fb = bm.faces.new(list(reversed(bot)))
        fb.material_index = 2
        ft = bm.faces.new(top)
        ft.material_index = 2
        n = len(poly)
        for i in range(n):
            j = (i + 1) % n
            fw = bm.faces.new((bot[i], bot[j], top[j], top[i]))
            fw.material_index = 2


def add_turn_arrow(bm, cx, cy, yaw_deg=0.0, turn_sign=1.0):
    """Crisp white straight+turn lane arrow (turn_sign=+1 left, -1 right in local +X forward)."""
    add_straight_arrow(bm, cx, cy, yaw_deg=yaw_deg, length=2.2, width=0.88)
    rot = mathutils.Matrix.Rotation(math.radians(yaw_deg), 4, 'Z')
    trans = mathutils.Matrix.Translation((cx, cy, 0.0))
    xf = trans @ rot
    # Side branch shaft
    by0 = 0.0
    by1 = turn_sign * 0.58
    y_min, y_max = min(by0, by1), max(by0, by1)
    hw = 0.12
    shaft = [(-0.25, y_min), (0.0, y_min), (0.0, y_max), (-0.25, y_max)]
    head = [(-0.34, by1), (0.09, by1), (-0.125, by1 + turn_sign * 0.36)]
    if turn_sign < 0:
        head = list(reversed(head))
    for poly in (shaft, head):
        bot = [bm.verts.new(xf @ mathutils.Vector((x, y, Z_TOP))) for x, y in poly]
        top = [bm.verts.new(xf @ mathutils.Vector((x, y, Z_TOP + LINE_H))) for x, y in poly]
        bm.faces.new(list(reversed(bot))).material_index = 2
        bm.faces.new(top).material_index = 2
        n = len(poly)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((bot[i], bot[j], top[j], top[i])).material_index = 2


def add_crosswalk_x(bm, x_center, band_depth=0.95):
    """Zebra crosswalk spanning across road width (Y) at x_center."""
    y = -2.15
    while y <= 2.15:
        add_box(bm, x_center, y, Z_TOP, band_depth, 0.28, LINE_H, 2)
        y += 0.62


def add_crosswalk_y(bm, y_center, band_depth=0.95):
    """Zebra crosswalk spanning across road width (X) at y_center."""
    x = -2.15
    while x <= 2.15:
        add_box(bm, x, y_center, Z_TOP, 0.28, band_depth, LINE_H, 2)
        x += 0.62


def finalize(name, bm, mats):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    apply_box_uvs(bm, uv_layer)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    for m in mats:
        me.materials.append(m)
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    return obj


def build_straight(name, length_m, mats, yellow_left=True, yellow_right=True, gate_gap=False, add_arrows=True):
    bm = bmesh.new()
    add_box(bm, 0.0, 0.0, Z_BOT, length_m, W_ROAD - 0.24, Z_TOP - Z_BOT, 0)
    for sy in (-1, 1):
        add_box(bm, 0.0, sy * (W_ROAD * 0.5 - 0.06), Z_BOT, length_m, 0.12, (Z_TOP - Z_BOT) + 0.008, 3)
    if yellow_left:
        add_box(bm, 0.0,  EDGE_OFF, Z_TOP, length_m, EDGE_W, LINE_H, 1)
    if yellow_right:
        if gate_gap:
            half_gap = 7.5
            side_len = max(0.0, (length_m * 0.5) - half_gap)
            if side_len > 0.2:
                add_box(bm, -(half_gap + side_len * 0.5), -EDGE_OFF, Z_TOP, side_len, EDGE_W, LINE_H, 1)
                add_box(bm,  (half_gap + side_len * 0.5), -EDGE_OFF, Z_TOP, side_len, EDGE_W, LINE_H, 1)
            # Subtle white entry yield dashes across the 12m gate mouth
            gx = -5.4
            while gx <= 5.4:
                add_box(bm, gx, -EDGE_OFF, Z_TOP, 0.9, 0.18, LINE_H, 2)
                gx += 1.8
        else:
            add_box(bm, 0.0, -EDGE_OFF, Z_TOP, length_m, EDGE_W, LINE_H, 1)
    # White dashed centerline
    x = -length_m * 0.5 + 1.5
    while x + DASH_LEN * 0.5 <= length_m * 0.5 - 0.5:
        add_box(bm, x + DASH_LEN * 0.5, 0.0, Z_TOP, DASH_LEN, DASH_W, LINE_H, 2)
        x += DASH_LEN + DASH_GAP

    # Crisp directional lane arrows (matching main road right-hand traffic)
    if add_arrows and length_m >= 18.0:
        if gate_gap:
            # Straight + right-turn entry arrows pointing toward the parking lot (-Y edge)
            add_straight_arrow(bm, -22.0, -LANE_OFF, yaw_deg=0.0, length=2.4, width=0.95)
            add_straight_arrow(bm,  22.0,  LANE_OFF, yaw_deg=180.0, length=2.4, width=0.95)
            add_turn_arrow(bm, -12.0, -LANE_OFF, yaw_deg=0.0, turn_sign=-1.0)
            add_turn_arrow(bm,  12.0,  LANE_OFF, yaw_deg=180.0, turn_sign=1.0)
        else:
            add_straight_arrow(bm, 0.0, -LANE_OFF, yaw_deg=0.0, length=2.4, width=0.95)
            add_straight_arrow(bm, 0.0,  LANE_OFF, yaw_deg=180.0, length=2.4, width=0.95)

    return finalize(name, bm, mats)


def build_tjunc(name, mats):
    """6.0m x 6.0m T-junction: through road along X, branch opening toward +Y, zebra crosswalks + stop bars."""
    bm = bmesh.new()
    add_box(bm, 0.0, 0.0, Z_BOT, W_ROAD, W_ROAD - 0.12, Z_TOP - Z_BOT, 0)
    add_box(bm, 0.0, -(W_ROAD * 0.5 - 0.06), Z_BOT, W_ROAD, 0.12, (Z_TOP - Z_BOT) + 0.008, 3)
    add_box(bm, 0.0, -EDGE_OFF, Z_TOP, W_ROAD, EDGE_W, LINE_H, 1)
    for sx in (-1, 1):
        add_box(bm, sx * (W_ROAD * 0.5 - 0.25),  EDGE_OFF, Z_TOP, 0.50, EDGE_W, LINE_H, 1)
        add_box(bm, sx * EDGE_OFF, (W_ROAD * 0.5 - 0.25), Z_TOP, EDGE_W, 0.50, LINE_H, 1)
    # Crosswalks on all 3 arms matching main road style
    add_crosswalk_y(bm,  2.10, band_depth=0.92)
    add_crosswalk_x(bm, -2.10, band_depth=0.92)
    add_crosswalk_x(bm,  2.10, band_depth=0.92)
    # Thick white stop bars at mouth edges (incoming right-hand lane per arm)
    add_box(bm, -LANE_OFF,  2.78, Z_TOP, 2.2, 0.26, LINE_H, 2)
    add_box(bm, -2.78, -LANE_OFF, Z_TOP, 0.26, 2.2, LINE_H, 2)
    add_box(bm,  2.78,  LANE_OFF, Z_TOP, 0.26, 2.2, LINE_H, 2)
    return finalize(name, bm, mats)


def build_4way(name, mats):
    """6.0m x 6.0m 4-way junction with 4 zebra crosswalks, stop bars, and center cross guide."""
    bm = bmesh.new()
    add_box(bm, 0.0, 0.0, Z_BOT, W_ROAD, W_ROAD, Z_TOP - Z_BOT, 0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            add_box(bm, sx * (W_ROAD * 0.5 - 0.20), sy * EDGE_OFF, Z_TOP, 0.40, EDGE_W, LINE_H, 1)
            add_box(bm, sx * EDGE_OFF, sy * (W_ROAD * 0.5 - 0.20), Z_TOP, EDGE_W, 0.40, LINE_H, 1)
    # 4 Zebra crosswalks matching main road style
    add_crosswalk_y(bm,  2.10, band_depth=0.92)
    add_crosswalk_y(bm, -2.10, band_depth=0.92)
    add_crosswalk_x(bm, -2.10, band_depth=0.92)
    add_crosswalk_x(bm,  2.10, band_depth=0.92)
    # Thick white stop bars (incoming right-hand lane on each of the 4 arms)
    add_box(bm, -LANE_OFF,  2.78, Z_TOP, 2.2, 0.26, LINE_H, 2)
    add_box(bm,  LANE_OFF, -2.78, Z_TOP, 2.2, 0.26, LINE_H, 2)
    add_box(bm, -2.78, -LANE_OFF, Z_TOP, 0.26, 2.2, LINE_H, 2)
    add_box(bm,  2.78,  LANE_OFF, Z_TOP, 0.26, 2.2, LINE_H, 2)
    # Subtle center '+' guide mark
    add_box(bm, 0.0, 0.0, Z_TOP, 0.90, 0.14, LINE_H, 2)
    add_box(bm, 0.0, 0.0, Z_TOP, 0.14, 0.90, LINE_H, 2)
    return finalize(name, bm, mats)


def build_curve90(name, mats):
    bm = bmesh.new()
    r_in, r_out = 3.0, 9.0
    segs = 20
    cx, cy = -3.0, -3.0
    vs_ib, vs_it, vs_ob, vs_ot = [], [], [], []
    for i in range(segs + 1):
        ang = (math.pi * 0.5) * i / segs
        ca, sa = math.cos(ang), math.sin(ang)
        vs_ib.append(bm.verts.new((cx + r_in * ca, cy + r_in * sa, Z_BOT)))
        vs_it.append(bm.verts.new((cx + r_in * ca, cy + r_in * sa, Z_TOP)))
        vs_ob.append(bm.verts.new((cx + r_out * ca, cy + r_out * sa, Z_BOT)))
        vs_ot.append(bm.verts.new((cx + r_out * ca, cy + r_out * sa, Z_TOP)))
    for i in range(segs):
        for quad in [
            (vs_it[i], vs_ot[i], vs_ot[i + 1], vs_it[i + 1]),
            (vs_ob[i], vs_ob[i + 1], vs_ot[i + 1], vs_ot[i]),
            (vs_ib[i + 1], vs_ib[i], vs_it[i], vs_it[i + 1]),
            (vs_ob[i + 1], vs_ob[i], vs_ib[i], vs_ib[i + 1]),
        ]:
            bm.faces.new(quad).material_index = 0
    for cap in [
        (vs_ib[0], vs_ob[0], vs_ot[0], vs_it[0]),
        (vs_ob[-1], vs_ib[-1], vs_it[-1], vs_ot[-1]),
    ]:
        bm.faces.new(cap).material_index = 0
    return finalize(name, bm, mats)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = ensure_materials()
    objs = [
        build_straight("SM_PrivRoad_Straight_20m", 20.0, mats, add_arrows=True),
        build_straight("SM_PrivRoad_Straight_10m", 10.0, mats, add_arrows=False),
        build_straight("SM_PrivRoad_Straight_Gate_62m", 62.0, mats, yellow_left=True, yellow_right=True, gate_gap=True, add_arrows=True),
        build_tjunc("SM_PrivRoad_TJunc_6m", mats),
        build_4way("SM_PrivRoad_4Way_6m", mats),
        build_curve90("SM_PrivRoad_Curve90", mats),
    ]
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.fbx(
        filepath=OUT_FBX,
        use_selection=True,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Y',
        axis_up='Z',
        mesh_smooth_type='FACE',
    )
    for o in objs:
        print(f"BUILT {o.name}: polys={len(o.data.polygons)}")


if __name__ == "__main__":
    main()
