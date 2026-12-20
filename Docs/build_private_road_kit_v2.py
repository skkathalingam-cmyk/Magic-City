import bpy
import bmesh
import math
import mathutils
import os

OUT_DIR = r"C:\Games\magic-city\Asset_Library\03_Exports\Roads\private_roads"
OUT_FBX = os.path.join(OUT_DIR, "PrivateRoadKit_v2.fbx")
os.makedirs(OUT_DIR, exist_ok=True)

# Material slots:
# 0: MI_ZA_Asphalt       (1 tile = 6.0m)
# 1: MI_ZA_PaintYellow   (crisp double-yellow/edge yellow)
# 2: MI_ZA_PaintWhite    (dashed centerline / stop bar)
# 3: MI_ZA_PodiumConcrete (subtle flush concrete curb edge)

MAT_SPECS = [
    ("MI_ZA_Asphalt",        (0.165, 0.168, 0.172, 1.0), 0.80, 1.0/6.0),
    ("MI_ZA_PaintYellow",    (0.860, 0.620, 0.120, 1.0), 0.62, 1.0/2.0),
    ("MI_ZA_PaintWhite",     (0.880, 0.880, 0.860, 1.0), 0.62, 1.0/2.0),
    ("MI_ZA_PodiumConcrete", (0.720, 0.715, 0.695, 1.0), 0.84, 1.0/6.0),
]

W_ROAD = 6.0          # Exact 6.0m total private road width
Z_BOT = -0.25         # Solid closed slab anchored below GroundPlane (-0.10m)
Z_TOP = 0.1516        # Exact flush with Zone A paving & road sidewalks
LINE_H = 0.016        # 1.6cm crisp raised paint geometry (no coplanar Z-fighting!)
EDGE_W = 0.14         # Yellow edge line width
EDGE_OFF = 2.68       # Distance from road center to yellow edge line center (leaves 0.25m curb shoulder)
DASH_W = 0.14         # White dashed centerline width
DASH_LEN = 3.0        # White dash length
DASH_GAP = 3.0        # White dash gap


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


def build_straight(name, length_m, mats, yellow_left=True, yellow_right=True, gate_gap=False):
    """Straight private road running along X (length_m in X, 6.0m in Y)."""
    bm = bmesh.new()
    # Solid closed asphalt slab (Z_BOT .. Z_TOP)
    add_box(bm, 0.0, 0.0, Z_BOT, length_m, W_ROAD - 0.24, Z_TOP - Z_BOT, 0)
    # Subtle flush concrete curb edges (0.12m each side, +0.008m proud for crisp framing)
    for sy in (-1, 1):
        add_box(bm, 0.0, sy * (W_ROAD * 0.5 - 0.06), Z_BOT, length_m, 0.12, (Z_TOP - Z_BOT) + 0.008, 3)
    # Yellow outer edge lines
    if yellow_left:
        add_box(bm, 0.0,  EDGE_OFF, Z_TOP, length_m, EDGE_W, LINE_H, 1)
    if yellow_right:
        if gate_gap:
            # Break yellow line cleanly across the parking gate opening (center ~0, 14m opening)
            half_gap = 7.5
            side_len = max(0.0, (length_m * 0.5) - half_gap)
            if side_len > 0.2:
                add_box(bm, -(half_gap + side_len * 0.5), -EDGE_OFF, Z_TOP, side_len, EDGE_W, LINE_H, 1)
                add_box(bm,  (half_gap + side_len * 0.5), -EDGE_OFF, Z_TOP, side_len, EDGE_W, LINE_H, 1)
        else:
            add_box(bm, 0.0, -EDGE_OFF, Z_TOP, length_m, EDGE_W, LINE_H, 1)
    # White dashed centerline
    x = -length_m * 0.5 + 1.5
    while x + DASH_LEN * 0.5 <= length_m * 0.5 - 0.5:
        add_box(bm, x + DASH_LEN * 0.5, 0.0, Z_TOP, DASH_LEN, DASH_W, LINE_H, 2)
        x += DASH_LEN + DASH_GAP
    return finalize(name, bm, mats)


def build_tjunc(name, mats):
    """Clean 6.0m x 6.0m T-junction: through road along X, branch opening toward +Y.
       ZERO yellow lines blocking the +Y branch mouth!"""
    bm = bmesh.new()
    # Continuous solid asphalt box
    add_box(bm, 0.0, 0.0, Z_BOT, W_ROAD, W_ROAD - 0.12, Z_TOP - Z_BOT, 0)
    # Only the -Y through edge has continuous concrete curb + yellow line
    add_box(bm, 0.0, -(W_ROAD * 0.5 - 0.06), Z_BOT, W_ROAD, 0.12, (Z_TOP - Z_BOT) + 0.008, 3)
    add_box(bm, 0.0, -EDGE_OFF, Z_TOP, W_ROAD, EDGE_W, LINE_H, 1)
    # Small crisp corner curb + yellow tabs on +Y corners matching incoming straight edges
    for sx in (-1, 1):
        add_box(bm, sx * (W_ROAD * 0.5 - 0.25),  EDGE_OFF, Z_TOP, 0.50, EDGE_W, LINE_H, 1)
        add_box(bm, sx * EDGE_OFF, (W_ROAD * 0.5 - 0.25), Z_TOP, EDGE_W, 0.50, LINE_H, 1)
    # Crisp white stop line on the +Y branch mouth
    add_box(bm, 0.0, W_ROAD * 0.5 - 0.45, Z_TOP, 2.4, 0.24, LINE_H, 2)
    return finalize(name, bm, mats)


def build_4way(name, mats):
    """Clean 6.0m x 6.0m 4-way junction: continuous asphalt, ZERO yellow lines crossing the box!"""
    bm = bmesh.new()
    add_box(bm, 0.0, 0.0, Z_BOT, W_ROAD, W_ROAD, Z_TOP - Z_BOT, 0)
    # Crisp corner yellow tabs only at the 4 corners (aligned with EDGE_OFF)
    for sx in (-1, 1):
        for sy in (-1, 1):
            add_box(bm, sx * (W_ROAD * 0.5 - 0.20), sy * EDGE_OFF, Z_TOP, 0.40, EDGE_W, LINE_H, 1)
            add_box(bm, sx * EDGE_OFF, sy * (W_ROAD * 0.5 - 0.20), Z_TOP, EDGE_W, 0.40, LINE_H, 1)
    # Subtle white dashed cross guide center mark
    add_box(bm, 0.0, 0.0, Z_TOP, 0.85, 0.14, LINE_H, 2)
    add_box(bm, 0.0, 0.0, Z_TOP, 0.14, 0.85, LINE_H, 2)
    return finalize(name, bm, mats)


def build_curve90(name, mats):
    """Clean 90° curved private road segment (6.0m wide, inner radius 3.0m, outer radius 9.0m)."""
    bm = bmesh.new()
    r_in, r_out = 3.0, 9.0
    segs = 20
    # Center arc at (-3, -3) so ends sit cleanly at (0..6, -3) and (-3, 0..6)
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
            f = bm.faces.new(quad)
            f.material_index = 0
    for cap in [
        (vs_ib[0], vs_ob[0], vs_ot[0], vs_it[0]),
        (vs_ob[-1], vs_ib[-1], vs_it[-1], vs_ot[-1]),
    ]:
        f = bm.faces.new(cap)
        f.material_index = 0
    return finalize(name, bm, mats)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = ensure_materials()
    objs = [
        build_straight("SM_PrivRoad_Straight_20m", 20.0, mats),
        build_straight("SM_PrivRoad_Straight_10m", 10.0, mats),
        build_straight("SM_PrivRoad_Straight_Gate_62m", 62.0, mats, yellow_left=True, yellow_right=True, gate_gap=True),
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
