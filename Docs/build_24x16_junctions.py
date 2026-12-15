import bpy
import bmesh
import math

GLB_PATH = r"C:\Games\magic-city\Asset_Library\01_Raw\Roads\road_complete\road_complete.glb"
OUT_FBX = r"C:\Games\magic-city\Asset_Library\03_Exports\Roads\IronCore\IronCore_24x16Junctions.fbx"

ASPHALT_UV_MIN = (0.06, 0.06)
ASPHALT_UV_MAX = (0.22, 0.22)
WHITE_UV_MIN = (0.903, 0.055)
WHITE_UV_MAX = (0.913, 0.058)
YELLOW_UV_MIN = (0.004, 0.379)
YELLOW_UV_MAX = (0.018, 0.383)
SIDEWALK_UV_MIN = (0.765, 0.480)
SIDEWALK_UV_MAX = (0.865, 0.990)

Z_ASP = 0.06
Z_MARK = 0.07
Z_SW = 0.1516

X_EDGE = 12.0       # 24m arterial outer sidewalk edge
X_ASP = 9.1576      # 24m arterial asphalt half-width
Y_EDGE = 22.0       # 24m arterial arm extent (room for crosswalk + stop line + lane arrows)
Y_LOC_SW = 8.0      # 16m local street outer sidewalk edge
Y_LOC_ASP = 6.1051  # 16m local street asphalt half-width
FILLET_R = 2.8424   # X_EDGE - X_ASP = 2.8424m corner curb fillet radius


def add_quad(bm, uv_layer, p0, p1, p2, p3, uv_min, uv_max):
    vs = [bm.verts.new(p) for p in (p0, p1, p2, p3)]
    try:
        f = bm.faces.new(vs)
    except ValueError:
        return None
    uvs = [(uv_min[0], uv_min[1]), (uv_max[0], uv_min[1]), (uv_max[0], uv_max[1]), (uv_min[0], uv_max[1])]
    for l, uv in zip(f.loops, uvs):
        l[uv_layer].uv = uv
    return f


def add_tiled_asphalt(bm, uv_layer, x0, x1, y0, y1, tile_size=6.0):
    nx = max(1, int(math.ceil((x1 - x0) / tile_size)))
    ny = max(1, int(math.ceil((y1 - y0) / tile_size)))
    dx, dy = (x1 - x0) / nx, (y1 - y0) / ny
    for ix in range(nx):
        ax0, ax1 = x0 + ix * dx, x0 + (ix + 1) * dx
        for iy in range(ny):
            ay0, ay1 = y0 + iy * dy, y0 + (iy + 1) * dy
            add_quad(bm, uv_layer, (ax0, ay0, Z_ASP), (ax1, ay0, Z_ASP), (ax1, ay1, Z_ASP), (ax0, ay1, Z_ASP),
                     ASPHALT_UV_MIN, ASPHALT_UV_MAX)


def add_sidewalk_strip(bm, uv_layer, x0, x1, y0, y1, cap_x0=True, cap_x1=True, cap_y0=True, cap_y1=True):
    """Tile sidewalk at exact Plane.017 stone-tile scale (~6.0m per V-tile, full U-width)."""
    tile_y = 6.0
    ny = max(1, int(math.ceil((y1 - y0) / tile_y)))
    dy = (y1 - y0) / ny
    for iy in range(ny):
        ay0, ay1 = y0 + iy * dy, y0 + (iy + 1) * dy
        add_quad(bm, uv_layer, (x0, ay0, Z_SW), (x1, ay0, Z_SW), (x1, ay1, Z_SW), (x0, ay1, Z_SW),
                 SIDEWALK_UV_MIN, SIDEWALK_UV_MAX)
    if cap_x0:
        add_quad(bm, uv_layer, (x0, y1, Z_ASP), (x0, y0, Z_ASP), (x0, y0, Z_SW), (x0, y1, Z_SW), SIDEWALK_UV_MIN, SIDEWALK_UV_MAX)
    if cap_x1:
        add_quad(bm, uv_layer, (x1, y0, Z_ASP), (x1, y1, Z_ASP), (x1, y1, Z_SW), (x1, y0, Z_SW), SIDEWALK_UV_MIN, SIDEWALK_UV_MAX)
    if cap_y0:
        add_quad(bm, uv_layer, (x0, y0, Z_ASP), (x1, y0, Z_ASP), (x1, y0, Z_SW), (x0, y0, Z_SW), SIDEWALK_UV_MIN, SIDEWALK_UV_MAX)
    if cap_y1:
        add_quad(bm, uv_layer, (x1, y1, Z_ASP), (x0, y1, Z_ASP), (x0, y1, Z_SW), (x1, y1, Z_SW), SIDEWALK_UV_MIN, SIDEWALK_UV_MAX)


def add_rounded_corner_fillet(bm, uv_layer, sx, sy, segs=8):
    """
    Build a smooth rounded corner sidewalk fillet in quadrant (sx, sy) where sx, sy in {-1, +1}.
    Outer corner is at (sx*X_EDGE, sy*(Y_LOC_ASP + FILLET_R)), inner curve of radius FILLET_R
    connects (sx*X_EDGE, sy*Y_LOC_ASP) to (sx*X_ASP, sy*(Y_LOC_ASP + FILLET_R)).
    """
    cx = sx * X_EDGE
    cy = sy * (Y_LOC_ASP + FILLET_R)
    su = SIDEWALK_UV_MAX[0] - SIDEWALK_UV_MIN[0]
    sv = SIDEWALK_UV_MAX[1] - SIDEWALK_UV_MIN[1]

    def sw_uv(px, py):
        u = SIDEWALK_UV_MIN[0] + min(1.0, max(0.0, abs(px - sx * X_ASP) / FILLET_R)) * su
        v = SIDEWALK_UV_MIN[1] + min(1.0, max(0.0, abs(py - sy * Y_LOC_ASP) / FILLET_R)) * sv * 0.5
        return (u, v)

    v_outer = bm.verts.new((cx, cy, Z_SW))
    arc_top, arc_bot = [], []
    for i in range(segs + 1):
        ang = (math.pi * 0.5) * i / segs
        px = cx - sx * FILLET_R * math.cos(ang)
        py = cy - sy * FILLET_R * math.sin(ang)
        arc_top.append(bm.verts.new((px, py, Z_SW)))
        arc_bot.append(bm.verts.new((px, py, Z_ASP)))

    for i in range(segs):
        pts = (v_outer, arc_top[i], arc_top[i + 1]) if sx * sy > 0 else (v_outer, arc_top[i + 1], arc_top[i])
        try:
            f = bm.faces.new(pts)
            for l in f.loops:
                l[uv_layer].uv = sw_uv(l.vert.co.x, l.vert.co.y)
        except ValueError:
            pass
        wpts = (arc_bot[i], arc_bot[i + 1], arc_top[i + 1], arc_top[i]) if sx * sy > 0 else (arc_bot[i + 1], arc_bot[i], arc_top[i], arc_top[i + 1])
        try:
            f = bm.faces.new(wpts)
            for l in f.loops:
                l[uv_layer].uv = SIDEWALK_UV_MIN
        except ValueError:
            pass


def add_rect_mark(bm, uv_layer, cx, cy, w, h, is_yellow=False):
    hw, hh = w * 0.5, h * 0.5
    uv0, uv1 = (YELLOW_UV_MIN, YELLOW_UV_MAX) if is_yellow else (WHITE_UV_MIN, WHITE_UV_MAX)
    add_quad(bm, uv_layer, (cx - hw, cy - hh, Z_MARK), (cx + hw, cy - hh, Z_MARK),
             (cx + hw, cy + hh, Z_MARK), (cx - hw, cy + hh, Z_MARK), uv0, uv1)


def add_arrow(bm, uv_layer, cx, cy, dir_deg=0.0, kind="straight_left"):
    rad = math.radians(dir_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def xform(lx, ly):
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, Z_MARK)

    s_pts = [xform(-1.45, -0.20), xform(0.75, -0.20), xform(0.75, 0.20), xform(-1.45, 0.20)]
    add_quad(bm, uv_layer, s_pts[0], s_pts[1], s_pts[2], s_pts[3], WHITE_UV_MIN, WHITE_UV_MAX)

    t_vs = [bm.verts.new(xform(0.55, -0.60)), bm.verts.new(xform(1.75, 0.0)), bm.verts.new(xform(0.55, 0.60))]
    try:
        f = bm.faces.new(t_vs)
        for l in f.loops:
            l[uv_layer].uv = WHITE_UV_MIN
    except ValueError:
        pass

    if kind == "straight_left":
        b_pts = [xform(-0.20, 0.20), xform(0.22, 0.20), xform(0.22, 1.05), xform(-0.20, 1.05)]
        add_quad(bm, uv_layer, b_pts[0], b_pts[1], b_pts[2], b_pts[3], WHITE_UV_MIN, WHITE_UV_MAX)
        h_vs = [bm.verts.new(xform(-0.45, 0.85)), bm.verts.new(xform(0.02, 1.70)), bm.verts.new(xform(0.50, 0.85))]
    else:
        b_pts = [xform(-0.20, -1.05), xform(0.22, -1.05), xform(0.22, -0.20), xform(-0.20, -0.20)]
        add_quad(bm, uv_layer, b_pts[0], b_pts[1], b_pts[2], b_pts[3], WHITE_UV_MIN, WHITE_UV_MAX)
        h_vs = [bm.verts.new(xform(0.50, -0.85)), bm.verts.new(xform(0.02, -1.70)), bm.verts.new(xform(-0.45, -0.85))]
    try:
        f = bm.faces.new(h_vs)
        for l in f.loops:
            l[uv_layer].uv = WHITE_UV_MIN
    except ValueError:
        pass


def add_crosswalk(bm, uv_layer, axis, pos, span_half_w, stripe_len=3.4, n_bars=11):
    step = (span_half_w * 2.0) / n_bars
    bar_w = step * 0.52
    for i in range(n_bars):
        c = -span_half_w + (i + 0.5) * step
        if axis == 'y':
            add_rect_mark(bm, uv_layer, c, pos, bar_w, stripe_len, is_yellow=True)
        else:
            add_rect_mark(bm, uv_layer, pos, c, stripe_len, bar_w, is_yellow=True)


def build_24x16(name, is_4way, mat):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Full asphalt base under junction + rounded corner fillets
    add_tiled_asphalt(bm, uv_layer, -X_EDGE, X_EDGE, -Y_EDGE, Y_EDGE, tile_size=6.0)

    # +X side: rounded corner fillets + straight sidewalk strips from Y_LOC_ASP + FILLET_R to Y_EDGE
    y_fillet_end = Y_LOC_ASP + FILLET_R
    add_rounded_corner_fillet(bm, uv_layer, 1, 1)
    add_rounded_corner_fillet(bm, uv_layer, 1, -1)
    add_sidewalk_strip(bm, uv_layer, X_ASP, X_EDGE, y_fillet_end, Y_EDGE, cap_x1=False, cap_y0=False, cap_y1=False)
    add_sidewalk_strip(bm, uv_layer, X_ASP, X_EDGE, -Y_EDGE, -y_fillet_end, cap_x1=False, cap_y0=False, cap_y1=False)

    if is_4way:
        add_rounded_corner_fillet(bm, uv_layer, -1, 1)
        add_rounded_corner_fillet(bm, uv_layer, -1, -1)
        add_sidewalk_strip(bm, uv_layer, -X_EDGE, -X_ASP, y_fillet_end, Y_EDGE, cap_x0=False, cap_y0=False, cap_y1=False)
        add_sidewalk_strip(bm, uv_layer, -X_EDGE, -X_ASP, -Y_EDGE, -y_fillet_end, cap_x0=False, cap_y0=False, cap_y1=False)
    else:
        add_sidewalk_strip(bm, uv_layer, -X_EDGE, -X_ASP, -Y_EDGE, Y_EDGE, cap_x0=False, cap_y0=False, cap_y1=False)

    # 24m arterial approaches: crosswalks at Y=+/-10.8, stop lines at Y=+/-13.4, arrows at Y=+/-16.8
    add_crosswalk(bm, uv_layer, 'y',  10.8, X_ASP - 0.3, stripe_len=3.2, n_bars=11)
    add_crosswalk(bm, uv_layer, 'y', -10.8, X_ASP - 0.3, stripe_len=3.2, n_bars=11)
    # Yellow double centerlines & white lane dashes on 24m arterial arms (Y in [12.8, 22.0] and [-22.0, -12.8])
    for sy in (-1, 1):
        yc = sy * 17.4
        add_rect_mark(bm, uv_layer, -0.16, yc, 0.14, 9.2, is_yellow=True)
        add_rect_mark(bm, uv_layer,  0.16, yc, 0.14, 9.2, is_yellow=True)
        for dy_dash in (15.5, 19.8):
            add_rect_mark(bm, uv_layer, -4.6, sy * dy_dash, 0.18, 2.2)
            add_rect_mark(bm, uv_layer,  4.6, sy * dy_dash, 0.18, 2.2)

    # +Y approach (moving -Y, right-hand lanes X in [-8.7, -0.4])
    add_rect_mark(bm, uv_layer, -4.6, 13.4, 8.0, 0.55)
    add_arrow(bm, uv_layer, -2.5, 16.8, dir_deg=-90.0, kind="straight_left")
    add_arrow(bm, uv_layer, -6.7, 16.8, dir_deg=-90.0, kind="straight_right")
    # -Y approach (moving +Y, right-hand lanes X in [0.4, 8.7])
    add_rect_mark(bm, uv_layer,  4.6, -13.4, 8.0, 0.55)
    add_arrow(bm, uv_layer,  2.5, -16.8, dir_deg=90.0, kind="straight_left")
    add_arrow(bm, uv_layer,  6.7, -16.8, dir_deg=90.0, kind="straight_right")

    # 16m local approaches: crosswalk at X=+/-6.8 (2.2m deep), stop line at X=+/-8.6 (clear gap!)
    add_crosswalk(bm, uv_layer, 'x', 6.8, Y_LOC_ASP - 0.25, stripe_len=2.2, n_bars=8)
    add_rect_mark(bm, uv_layer, 8.6, Y_LOC_ASP * 0.5, 0.45, Y_LOC_ASP - 0.4)
    if is_4way:
        add_crosswalk(bm, uv_layer, 'x', -6.8, Y_LOC_ASP - 0.25, stripe_len=2.2, n_bars=8)
        add_rect_mark(bm, uv_layer, -8.6, -Y_LOC_ASP * 0.5, 0.45, Y_LOC_ASP - 0.4)

    # Dashed center guide lines through junction box
    for d in (-4.5, 0.0, 4.5):
        add_rect_mark(bm, uv_layer, d, 0.0, 2.0, 0.18)
        add_rect_mark(bm, uv_layer, 0.0, d, 0.18, 2.0)

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    return obj


def build_road24m_2repeat(src_p17):
    """Copy Plane.017_RoadAtlas_0 with 2 clean asphalt UV repeats instead of 6 (no squished dots on short segments)."""
    me = src_p17.data.copy()
    obj = bpy.data.objects.new("SM_Road24m_2Repeat", me)
    bpy.context.collection.objects.link(obj)
    mw = src_p17.matrix_world.copy()
    for v in me.vertices:
        v.co = mw @ v.co

    bm = bmesh.new()
    bm.from_mesh(me)
    uv_layer = bm.loops.layers.uv.active
    for f in bm.faces:
        zs = [v.co.z for v in f.verts]
        if max(zs) <= 0.0005:
            for l in f.loops:
                wy = l.vert.co.y
                t = (wy - (-4.9406)) / 9.8964
                v_frac = abs((t * 2.0) % 2.0 - 1.0)
                l[uv_layer].uv.y = 0.645 + v_frac * (0.990 - 0.645)
    bm.to_mesh(me)
    bm.free()
    me.update()
    return obj


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=GLB_PATH)
    src_p17 = bpy.data.objects["Plane.017_RoadAtlas_0"]
    mat = bpy.data.objects["Plane.006_RoadAtlas_0"].data.materials[0]

    o1 = build_24x16("SM_24x16_4Way_Clean", True, mat)
    o2 = build_24x16("SM_24x16_TJunc_Clean", False, mat)
    o3 = build_road24m_2repeat(src_p17)

    for o in list(bpy.data.objects):
        if o not in (o1, o2, o3):
            bpy.data.objects.remove(o, do_unlink=True)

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
    print(f"BUILT {o1.name}: polys={len(o1.data.polygons)}")
    print(f"BUILT {o2.name}: polys={len(o2.data.polygons)}")
    print(f"BUILT {o3.name}: polys={len(o3.data.polygons)}")


if __name__ == "__main__":
    main()
