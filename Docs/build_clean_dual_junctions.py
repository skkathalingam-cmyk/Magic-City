import bpy
import bmesh
import math
import mathutils
import os
import struct
import zlib

GLB_PATH = r"C:\Games\magic-city\Asset_Library\01_Raw\Roads\road_complete\road_complete.glb"
OUT_FBX = r"C:\Games\magic-city\Asset_Library\03_Exports\Roads\IronCore\IronCore_CleanDualJunctions.fbx"
SIGN_FBX = r"C:\Games\magic-city\Asset_Library\03_Exports\Roads\IronCore\SM_UTurn_Signboard.fbx"
SIGN_PNG = r"C:\Games\magic-city\Asset_Library\03_Exports\Roads\IronCore\T_UTurn_Sign.png"

ASPHALT_UV_MIN = (0.06, 0.06)
ASPHALT_UV_MAX = (0.22, 0.22)
WHITE_UV_MIN = (0.903, 0.055)
WHITE_UV_MAX = (0.913, 0.058)
YELLOW_UV_MIN = (0.004, 0.379)
YELLOW_UV_MAX = (0.018, 0.383)
SIDEWALK_UV_MIN = (0.765, 0.480)
SIDEWALK_UV_MAX = (0.865, 0.990)

Z_MARK = 0.0011


def write_uturn_sign_png(path, size=256):
    """Generate a crisp blue-and-white U-Turn traffic sign PNG."""
    rows = []
    cx, cy = size * 0.5, size * 0.5
    for y in range(size):
        row = bytearray([0])  # filter type 0
        for x in range(size):
            # Rounded white border on blue background
            dx = abs(x - cx) / (size * 0.5)
            dy = abs(y - cy) / (size * 0.5)
            in_border = (dx > 0.88 or dy > 0.88) and (dx <= 0.95 and dy <= 0.95)
            in_outer = (dx > 0.95 or dy > 0.95)

            # U-turn symbol in center (y=0 is top in PNG)
            nx = (x - cx) / (size * 0.5)   # -1..1
            ny = (y - cy) / (size * 0.5)   # -1..1 (down is +)
            # Right vertical stem going up into semicircle arch, then down on left to arrowhead
            in_stem_r = (0.18 <= nx <= 0.36) and (-0.15 <= ny <= 0.55)
            dist_arch = math.hypot(nx, ny + 0.15)
            in_arch = (ny <= -0.15) and (0.18 <= dist_arch <= 0.36)
            in_stem_l = (-0.36 <= nx <= -0.18) and (-0.15 <= ny <= 0.22)
            # Arrowhead pointing down at (-0.27, 0.22..0.48)
            in_head = (0.20 <= ny <= 0.48) and (abs(nx + 0.27) <= (0.48 - ny) * 0.85)
            is_symbol = in_stem_r or in_arch or in_stem_l or in_head

            if in_outer:
                r, g, b = 20, 45, 95
            elif in_border or is_symbol:
                r, g, b = 245, 245, 248
            else:
                r, g, b = 18, 72, 165
            row.extend((r, g, b, 255))
        rows.append(bytes(row))

    raw = b"".join(rows)
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    idat = zlib.compress(raw, 9)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def build_uturn_signboard():
    write_uturn_sign_png(SIGN_PNG)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # Materials
    mat_pole = bpy.data.materials.new("M_SignPole_Metal")
    mat_pole.use_nodes = True
    bsdf_p = mat_pole.node_tree.nodes.get("Principled BSDF")
    if bsdf_p:
        bsdf_p.inputs["Base Color"].default_value = (0.35, 0.37, 0.40, 1.0)
        bsdf_p.inputs["Metallic"].default_value = 0.85
        bsdf_p.inputs["Roughness"].default_value = 0.35

    mat_face = bpy.data.materials.new("M_UTurn_SignFace")
    mat_face.use_nodes = True
    nt = mat_face.node_tree
    bsdf_f = nt.nodes.get("Principled BSDF")
    tex_node = nt.nodes.new("ShaderNodeTexImage")
    tex_node.image = bpy.data.images.load(SIGN_PNG)
    nt.links.new(tex_node.outputs["Color"], bsdf_f.inputs["Base Color"])
    bsdf_f.inputs["Roughness"].default_value = 0.30

    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    # Metal pole: height 2.35 m, radius 0.04 m, grounded at Z=0
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=12,
        radius1=0.04, radius2=0.04, depth=2.35,
        matrix=mathutils.Matrix.Translation((0.0, 0.0, 1.175))
    )
    for f in bm.faces:
        f.material_index = 0

    # Sign backing plate at Z=1.75..2.35 (0.60m x 0.60m), facing +X (and -X back)
    # Placed slightly in front of pole (x = 0.04..0.06)
    x0, x1 = 0.04, 0.06
    y0, y1 = -0.30, 0.30
    z0, z1 = 1.75, 2.35
    v = [
        bm.verts.new((x0, y0, z0)), bm.verts.new((x1, y0, z0)),
        bm.verts.new((x1, y1, z0)), bm.verts.new((x0, y1, z0)),
        bm.verts.new((x0, y0, z1)), bm.verts.new((x1, y0, z1)),
        bm.verts.new((x1, y1, z1)), bm.verts.new((x0, y1, z1)),
    ]
    # Back, left, right, bottom, top = metal (mat 0)
    for quad in [(v[0], v[3], v[7], v[4]), (v[0], v[4], v[5], v[1]),
                 (v[3], v[2], v[6], v[7]), (v[0], v[1], v[2], v[3]), (v[4], v[7], v[6], v[5])]:
        f = bm.faces.new(quad)
        f.material_index = 0

    # Front face (+X normal) = U-turn sign (mat 1)
    ff = bm.faces.new((v[1], v[5], v[6], v[2]))
    ff.material_index = 1
    # Map UVs so sign is upright: (y1 -> u=0, y0 -> u=1) or (y0->0, y1->1)
    face_uvs = [(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)]
    for l, uvc in zip(ff.loops, face_uvs):
        l[uv].uv = uvc

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("SM_UTurn_Signboard")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat_pole)
    me.materials.append(mat_face)
    obj = bpy.data.objects.new("SM_UTurn_Signboard", me)
    bpy.context.collection.objects.link(obj)

    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.fbx(
        filepath=SIGN_FBX,
        use_selection=True,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Y',
        axis_up='Z',
        mesh_smooth_type='FACE',
        use_mesh_modifiers=True,
    )
    print("BUILT SM_UTurn_Signboard")


def load_base_plane006():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=GLB_PATH)
    src = bpy.data.objects["Plane.006_RoadAtlas_0"]
    mw = src.matrix_world.copy()
    src.parent = None
    src.matrix_world = mathutils.Matrix.Identity(4)
    for v in src.data.vertices:
        v.co = mw @ v.co

    verts = [v.co for v in src.data.vertices]
    cx = (min(v.x for v in verts) + max(v.x for v in verts)) * 0.5
    cy = (min(v.y for v in verts) + max(v.y for v in verts)) * 0.5
    mz = min(v.z for v in verts)
    for v in src.data.vertices:
        v.co.x -= cx
        v.co.y -= cy
        v.co.z -= mz
    src.data.update()

    for o in list(bpy.data.objects):
        if o != src:
            bpy.data.objects.remove(o, do_unlink=True)
    return src


def copy_poly_with_uv(src_bm, face, dst_bm, dst_uv, dx=0.0, dy=0.0):
    src_uv = src_bm.loops.layers.uv.active
    verts = [dst_bm.verts.new((l.vert.co.x + dx, l.vert.co.y + dy, l.vert.co.z)) for l in face.loops]
    try:
        nf = dst_bm.faces.new(verts)
    except ValueError:
        return None
    nf.material_index = face.material_index
    for l_src, l_dst in zip(face.loops, nf.loops):
        l_dst[dst_uv].uv = l_src[src_uv].uv.copy()
    return nf


def add_quad(bm, uv_layer, p0, p1, p2, p3, uv_min, uv_max, mat_idx=0):
    vs = [bm.verts.new(p) for p in (p0, p1, p2, p3)]
    try:
        f = bm.faces.new(vs)
    except ValueError:
        return None
    f.material_index = mat_idx
    uvs = [
        (uv_min[0], uv_min[1]),
        (uv_max[0], uv_min[1]),
        (uv_max[0], uv_max[1]),
        (uv_min[0], uv_max[1]),
    ]
    for l, uv in zip(f.loops, uvs):
        l[uv_layer].uv = uv
    return f


def add_tiled_asphalt(bm, uv_layer, x0, x1, y0, y1, tile_size=0.9, z=0.0):
    nx = max(1, int(math.ceil((x1 - x0) / tile_size)))
    ny = max(1, int(math.ceil((y1 - y0) / tile_size)))
    dx = (x1 - x0) / nx
    dy = (y1 - y0) / ny
    for ix in range(nx):
        ax0, ax1 = x0 + ix * dx, x0 + (ix + 1) * dx
        for iy in range(ny):
            ay0, ay1 = y0 + iy * dy, y0 + (iy + 1) * dy
            add_quad(bm, uv_layer, (ax0, ay0, z), (ax1, ay0, z), (ax1, ay1, z), (ax0, ay1, z),
                     ASPHALT_UV_MIN, ASPHALT_UV_MAX)


def sidewalk_planar_uv(x, y):
    """Map world XY continuously (triangle-wave, zero seam jumps) to stone tile UVs."""
    su = SIDEWALK_UV_MAX[0] - SIDEWALK_UV_MIN[0]
    sv = SIDEWALK_UV_MAX[1] - SIDEWALK_UV_MIN[1]
    tx = abs(((x + 0.35) * 1.4) % 2.0 - 1.0)
    ty = abs(((y + 0.35) * 0.65) % 2.0 - 1.0)
    return (SIDEWALK_UV_MIN[0] + tx * su, SIDEWALK_UV_MIN[1] + ty * sv)


def add_sidewalk_box_planar(bm, uv_layer, x0, x1, y0, y1, z_bot=0.0, z_top=0.01,
                            cap_x0=True, cap_x1=True, cap_y0=True, cap_y1=True):
    vs = [bm.verts.new(p) for p in ((x0, y0, z_top), (x1, y0, z_top), (x1, y1, z_top), (x0, y1, z_top))]
    try:
        f = bm.faces.new(vs)
        for l in f.loops:
            l[uv_layer].uv = sidewalk_planar_uv(l.vert.co.x, l.vert.co.y)
    except ValueError:
        pass
    for cond, pts in [
        (cap_x0, ((x0, y1, z_bot), (x0, y0, z_bot), (x0, y0, z_top), (x0, y1, z_top))),
        (cap_x1, ((x1, y0, z_bot), (x1, y1, z_bot), (x1, y1, z_top), (x1, y0, z_top))),
        (cap_y0, ((x0, y0, z_bot), (x1, y0, z_bot), (x1, y0, z_top), (x0, y0, z_top))),
        (cap_y1, ((x1, y1, z_bot), (x0, y1, z_bot), (x0, y1, z_top), (x1, y1, z_top))),
    ]:
        if cond:
            add_quad(bm, uv_layer, pts[0], pts[1], pts[2], pts[3], SIDEWALK_UV_MIN, SIDEWALK_UV_MAX)


def add_bullnose_median(bm, uv_layer, axis, sign, start_edge, nose_center,
                        trunk_half_w=0.3104, nose_r=0.24, z_bot=0.0, z_top=0.01, segs=16):
    """
    Smooth tapered & beveled 3D bullnose curb island:
    - Tapers from trunk_half_w (at start_edge) down to nose_r (at nose_center)
    - Smooth 16-segment semi-circular bullnose with 3D beveled curb lip
    - Continuous planar stone-tile UVs across top
    - Yellow painted curb warning border around the curved nose
    """
    taper_len = 0.65
    taper_start = nose_center + sign * min(taper_len, abs(start_edge - nose_center))

    # 1. Straight trunk from start_edge to taper_start (if any)
    if abs(start_edge - taper_start) > 0.02:
        if axis == 'y':
            ya, yb = (taper_start, start_edge) if sign > 0 else (start_edge, taper_start)
            add_sidewalk_box_planar(bm, uv_layer, -trunk_half_w, trunk_half_w, ya, yb, z_bot, z_top,
                                    cap_y0=False, cap_y1=False)
        else:
            xa, xb = (taper_start, start_edge) if sign > 0 else (start_edge, taper_start)
            add_sidewalk_box_planar(bm, uv_layer, xa, xb, -trunk_half_w, trunk_half_w, z_bot, z_top,
                                    cap_x0=False, cap_x1=False)

    # 2. Tapered neck from taper_start (half_w = trunk_half_w) to nose_center (half_w = nose_r)
    if axis == 'y':
        p_t0 = (-trunk_half_w, taper_start)
        p_t1 = ( trunk_half_w, taper_start)
        p_n0 = (-nose_r, nose_center)
        p_n1 = ( nose_r, nose_center)
        neck_top = [p_t0, p_t1, p_n1, p_n0] if sign < 0 else [p_n0, p_n1, p_t1, p_t0]
    else:
        p_t0 = (taper_start, -trunk_half_w)
        p_t1 = (taper_start,  trunk_half_w)
        p_n0 = (nose_center, -nose_r)
        p_n1 = (nose_center,  nose_r)
        neck_top = [p_t0, p_n0, p_n1, p_t1] if sign > 0 else [p_n0, p_t0, p_t1, p_n1]

    # Top of neck with planar UVs
    n_vs = [bm.verts.new((px, py, z_top)) for px, py in neck_top]
    try:
        nf = bm.faces.new(n_vs)
        for l in nf.loops:
            l[uv_layer].uv = sidewalk_planar_uv(l.vert.co.x, l.vert.co.y)
    except ValueError:
        pass

    # Side curbs of tapered neck
    for a, b in [(p_t0, p_n0), (p_n1, p_t1)]:
        pts = ((a[0], a[1], z_bot), (b[0], b[1], z_bot), (b[0], b[1], z_top), (a[0], a[1], z_top))
        add_quad(bm, uv_layer, pts[0], pts[1], pts[2], pts[3], SIDEWALK_UV_MIN, SIDEWALK_UV_MAX)

    # 3. Rounded 3D bullnose (flush with tapered neck at nose_r, zero step/gap)
    lip_r = nose_r
    top_center = bm.verts.new((0.0, nose_center, z_top) if axis == 'y' else (nose_center, 0.0, z_top))
    ring_top, ring_bot, border_in, border_out = [], [], [], []
    border_w = 0.025
    for i in range(segs + 1):
        ang = math.pi * i / segs
        if axis == 'y':
            px, py = -nose_r * math.cos(ang), nose_center - sign * nose_r * math.sin(ang)
            lx, ly = -lip_r * math.cos(ang), nose_center - sign * lip_r * math.sin(ang)
            bx0, by0 = -(lip_r + 0.002) * math.cos(ang), nose_center - sign * (lip_r + 0.002) * math.sin(ang)
            bx1, by1 = -(lip_r + border_w) * math.cos(ang), nose_center - sign * (lip_r + border_w) * math.sin(ang)
        else:
            px, py = nose_center - sign * nose_r * math.sin(ang), nose_r * math.cos(ang)
            lx, ly = nose_center - sign * lip_r * math.sin(ang), lip_r * math.cos(ang)
            bx0, by0 = nose_center - sign * (lip_r + 0.002) * math.sin(ang), (lip_r + 0.002) * math.cos(ang)
            bx1, by1 = nose_center - sign * (lip_r + border_w) * math.sin(ang), (lip_r + border_w) * math.cos(ang)

        ring_top.append(bm.verts.new((px, py, z_top)))
        ring_bot.append(bm.verts.new((lx, ly, z_bot)))
        border_in.append(bm.verts.new((bx0, by0, Z_MARK)))
        border_out.append(bm.verts.new((bx1, by1, Z_MARK)))

    for i in range(segs):
        try:
            f = bm.faces.new((top_center, ring_top[i], ring_top[i + 1]))
            for l in f.loops:
                l[uv_layer].uv = sidewalk_planar_uv(l.vert.co.x, l.vert.co.y)
        except ValueError:
            pass
        try:
            f = bm.faces.new((ring_bot[i], ring_bot[i + 1], ring_top[i + 1], ring_top[i]))
            for l in f.loops:
                l[uv_layer].uv = ((SIDEWALK_UV_MIN[0] + SIDEWALK_UV_MAX[0]) * 0.5,
                                  (SIDEWALK_UV_MIN[1] + SIDEWALK_UV_MAX[1]) * 0.5)
        except ValueError:
            pass
        try:
            f = bm.faces.new((border_in[i], border_out[i], border_out[i + 1], border_in[i + 1]))
            for l in f.loops:
                l[uv_layer].uv = ((YELLOW_UV_MIN[0] + YELLOW_UV_MAX[0]) * 0.5,
                                  (YELLOW_UV_MIN[1] + YELLOW_UV_MAX[1]) * 0.5)
        except ValueError:
            pass


def add_marking_rect(bm, uv_layer, cx, cy, w, h, yaw_deg=0.0, is_yellow=False):
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    hw, hh = w * 0.5, h * 0.5
    corners = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
    pts = [(cx + x * ca - y * sa, cy + x * sa + y * ca, Z_MARK) for x, y in corners]
    uv0, uv1 = (YELLOW_UV_MIN, YELLOW_UV_MAX) if is_yellow else (WHITE_UV_MIN, WHITE_UV_MAX)
    add_quad(bm, uv_layer, pts[0], pts[1], pts[2], pts[3], uv0, uv1)


def add_arrow(bm, uv_layer, cx, cy, dir_deg=0.0, kind="straight"):
    """
    Crisp lane arrow at (cx, cy, Z_MARK).
    dir_deg=0 points +X; 90 +Y; 180 -X; -90 -Y.
    """
    rad = math.radians(dir_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def xform(lx, ly):
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, Z_MARK)

    s_pts = [xform(-0.16, -0.022), xform(0.08, -0.022), xform(0.08, 0.022), xform(-0.16, 0.022)]
    add_quad(bm, uv_layer, s_pts[0], s_pts[1], s_pts[2], s_pts[3], WHITE_UV_MIN, WHITE_UV_MAX)

    if kind in ("straight", "straight_right", "straight_left"):
        t_vs = [bm.verts.new(xform(0.06, -0.065)), bm.verts.new(xform(0.19, 0.0)), bm.verts.new(xform(0.06, 0.065))]
        try:
            f = bm.faces.new(t_vs)
            for l in f.loops:
                l[uv_layer].uv = WHITE_UV_MIN
        except ValueError:
            pass
    if kind in ("left", "straight_left"):
        b_pts = [xform(-0.02, 0.022), xform(0.025, 0.022), xform(0.025, 0.115), xform(-0.02, 0.115)]
        add_quad(bm, uv_layer, b_pts[0], b_pts[1], b_pts[2], b_pts[3], WHITE_UV_MIN, WHITE_UV_MAX)
        h_vs = [bm.verts.new(xform(-0.05, 0.095)), bm.verts.new(xform(0.002, 0.19)), bm.verts.new(xform(0.055, 0.095))]
        try:
            f = bm.faces.new(h_vs)
            for l in f.loops:
                l[uv_layer].uv = WHITE_UV_MIN
        except ValueError:
            pass
    if kind in ("right", "straight_right"):
        b_pts = [xform(-0.02, -0.115), xform(0.025, -0.115), xform(0.025, -0.022), xform(-0.02, -0.022)]
        add_quad(bm, uv_layer, b_pts[0], b_pts[1], b_pts[2], b_pts[3], WHITE_UV_MIN, WHITE_UV_MAX)
        h_vs = [bm.verts.new(xform(0.055, -0.095)), bm.verts.new(xform(0.002, -0.19)), bm.verts.new(xform(-0.05, -0.095))]
        try:
            f = bm.faces.new(h_vs)
            for l in f.loops:
                l[uv_layer].uv = WHITE_UV_MIN
        except ValueError:
            pass


def finalize_mesh(name, bm, mat):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    return obj


def build_single_4way(src_obj):
    src_bm = bmesh.new()
    src_bm.from_mesh(src_obj.data)
    src_bm.faces.ensure_lookup_table()
    dst_bm = bmesh.new()
    dst_uv = dst_bm.loops.layers.uv.new("UVMap")

    for f in src_bm.faces:
        c = f.calc_center_median()
        zs = [v.co.z for v in f.verts]
        is_asphalt = max(zs) <= 0.0005
        if not is_asphalt or abs(c.x) > 1.31 or abs(c.y) > 1.31:
            copy_poly_with_uv(src_bm, f, dst_bm, dst_uv, 0.0, 0.0)
    src_bm.free()

    add_tiled_asphalt(dst_bm, dst_uv, -1.31, 1.31, -1.00, 1.00, tile_size=0.8)
    add_tiled_asphalt(dst_bm, dst_uv, -1.00, 1.00, 1.00, 1.31, tile_size=0.8)
    add_tiled_asphalt(dst_bm, dst_uv, -1.00, 1.00, -1.31, -1.00, tile_size=0.8)

    for yaw in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(yaw)
        ca, sa = math.cos(rad), math.sin(rad)
        def rpt(lx, ly):
            return (lx * ca - ly * sa, lx * sa + ly * ca)
        sx, sy = rpt(1.88, 0.51)
        add_marking_rect(dst_bm, dst_uv, sx, sy, 0.06, 0.86, yaw_deg=yaw)
        ax1, ay1 = rpt(2.35, 0.28)
        add_arrow(dst_bm, dst_uv, ax1, ay1, dir_deg=yaw + 180.0, kind="straight_left")
        ax2, ay2 = rpt(2.35, 0.74)
        add_arrow(dst_bm, dst_uv, ax2, ay2, dir_deg=yaw + 180.0, kind="straight_right")

    for d in (-0.65, 0.0, 0.65):
        add_marking_rect(dst_bm, dst_uv, d, 0.0, 0.25, 0.02, yaw_deg=0.0)
        add_marking_rect(dst_bm, dst_uv, 0.0, d, 0.02, 0.25, yaw_deg=0.0)

    return finalize_mesh("SM_Single_4Way_Clean", dst_bm, src_obj.data.materials[0])


def build_dual_4way(src_obj):
    src_bm = bmesh.new()
    src_bm.from_mesh(src_obj.data)
    src_bm.faces.ensure_lookup_table()
    dst_bm = bmesh.new()
    dst_uv = dst_bm.loops.layers.uv.new("UVMap")

    D = 1.3104
    for sx in (-1, 1):
        for sy in (-1, 1):
            dx, dy = sx * D, sy * D
            for f in src_bm.faces:
                c = f.calc_center_median()
                wx, wy = c.x + dx, c.y + dy
                is_asphalt = max(v.co.z for v in f.verts) <= 0.0005
                if wx * sx >= 2.25 and wy * sy >= 2.25:
                    copy_poly_with_uv(src_bm, f, dst_bm, dst_uv, dx, dy)
                    continue
                if wx * sx > 2.61 and abs(wy) >= 0.305 and wy * sy >= 0.305:
                    if is_asphalt or wy * sy >= 2.25:
                        copy_poly_with_uv(src_bm, f, dst_bm, dst_uv, dx, dy)
                    continue
                if wy * sy > 2.61 and abs(wx) >= 0.305 and wx * sx >= 0.305:
                    if is_asphalt or wx * sx >= 2.25:
                        copy_poly_with_uv(src_bm, f, dst_bm, dst_uv, dx, dy)
                    continue
    src_bm.free()

    add_tiled_asphalt(dst_bm, dst_uv, -2.6208, 2.6208, -2.3104, 2.3104, tile_size=0.9)
    add_tiled_asphalt(dst_bm, dst_uv, -2.3104, 2.3104, 2.3104, 2.6208, tile_size=0.9)
    add_tiled_asphalt(dst_bm, dst_uv, -2.3104, 2.3104, -2.6208, -2.3104, tile_size=0.9)
    add_tiled_asphalt(dst_bm, dst_uv, -0.3104, 0.3104, 2.6208, 4.2702, tile_size=0.7)
    add_tiled_asphalt(dst_bm, dst_uv, -0.3104, 0.3104, -4.2702, -2.6208, tile_size=0.7)
    add_tiled_asphalt(dst_bm, dst_uv, 2.6208, 4.2702, -0.3104, 0.3104, tile_size=0.7)
    add_tiled_asphalt(dst_bm, dst_uv, -4.2702, -2.6208, -0.3104, 0.3104, tile_size=0.7)

    # Polished tapered 3D bullnose center medians (nose_center at +/-3.35, nose_r=0.24)
    add_bullnose_median(dst_bm, dst_uv, 'y',  1,  4.2702,  3.35)
    add_bullnose_median(dst_bm, dst_uv, 'y', -1, -4.2702, -3.35)
    add_bullnose_median(dst_bm, dst_uv, 'x',  1,  4.2702,  3.35)
    add_bullnose_median(dst_bm, dst_uv, 'x', -1, -4.2702, -3.35)

    # Task 1: Lanes 1-4 (left=median side to right=curb side):
    # Lane 1: Left-turn, Lane 2: Straight, Lane 3: Variable turn (straight+right), Lane 4: Straight
    for yaw in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(yaw)
        ca, sa = math.cos(rad), math.sin(rad)
        def rpt(lx, ly):
            return (lx * ca - ly * sa, lx * sa + ly * ca)
        sx, sy = rpt(3.15, 1.31)
        add_marking_rect(dst_bm, dst_uv, sx, sy, 0.06, 1.85, yaw_deg=yaw)
        for lane_y, kind in [(0.56, "left"), (1.06, "straight"), (1.56, "straight_right"), (2.06, "straight")]:
            ax, ay = rpt(3.72, lane_y)
            add_arrow(dst_bm, dst_uv, ax, ay, dir_deg=yaw + 180.0, kind=kind)

    for d in (-1.31, 0.0, 1.31):
        add_marking_rect(dst_bm, dst_uv, d, -1.31, 0.35, 0.025, yaw_deg=0.0)
        add_marking_rect(dst_bm, dst_uv, d,  1.31, 0.35, 0.025, yaw_deg=0.0)
        add_marking_rect(dst_bm, dst_uv, -1.31, d, 0.025, 0.35, yaw_deg=0.0)
        add_marking_rect(dst_bm, dst_uv,  1.31, d, 0.025, 0.35, yaw_deg=0.0)

    return finalize_mesh("SM_Dual_4Way_Clean", dst_bm, src_obj.data.materials[0])


def build_dual_tjunc_single(src_obj):
    src_bm = bmesh.new()
    src_bm.from_mesh(src_obj.data)
    src_bm.faces.ensure_lookup_table()
    dst_bm = bmesh.new()
    dst_uv = dst_bm.loops.layers.uv.new("UVMap")

    D = 1.3104
    for f in src_bm.faces:
        c = f.calc_center_median()
        wx, wy = c.x + D, c.y
        if wx >= 2.25 and abs(wy) >= 0.99:
            copy_poly_with_uv(src_bm, f, dst_bm, dst_uv, D, 0.0)
        elif wx >= 2.61 and abs(wy) <= 1.32:
            copy_poly_with_uv(src_bm, f, dst_bm, dst_uv, D, 0.0)

    for sx in (-1, 1):
        dx = sx * D
        for f in src_bm.faces:
            c = f.calc_center_median()
            wx, wy = c.x + dx, c.y
            is_asphalt = max(v.co.z for v in f.verts) <= 0.0005
            if abs(wy) > 1.315 and (wx * sx >= 0.305) and abs(wx) <= 2.315:
                if is_asphalt or abs(wx) >= 2.25:
                    copy_poly_with_uv(src_bm, f, dst_bm, dst_uv, dx, 0.0)
    src_bm.free()

    add_tiled_asphalt(dst_bm, dst_uv, -2.3104, 2.3104, -1.32, 1.32, tile_size=0.9)
    add_tiled_asphalt(dst_bm, dst_uv, 2.3104, 2.6208, -1.00, 1.00, tile_size=0.6)
    add_tiled_asphalt(dst_bm, dst_uv, -0.3104, 0.3104, 1.3104, 2.9598, tile_size=0.7)
    add_tiled_asphalt(dst_bm, dst_uv, -0.3104, 0.3104, -2.9598, -1.3104, tile_size=0.7)

    add_sidewalk_box_planar(dst_bm, dst_uv, -2.6208, -2.3104, -2.9598, 2.9598, cap_y0=False, cap_y1=False)
    add_marking_rect(dst_bm, dst_uv, -2.29, 0.0, 0.025, 5.80, yaw_deg=0.0, is_yellow=True)

    add_bullnose_median(dst_bm, dst_uv, 'y',  1,  2.9598,  2.10)
    add_bullnose_median(dst_bm, dst_uv, 'y', -1, -2.9598, -2.10)

    # Perpendicular single street (+X approach)
    add_marking_rect(dst_bm, dst_uv, 3.15, 0.51, 0.06, 0.86, yaw_deg=0.0)
    add_arrow(dst_bm, dst_uv, 3.65, 0.28, dir_deg=180.0, kind="left")
    add_arrow(dst_bm, dst_uv, 3.65, 0.74, dir_deg=180.0, kind="right")

    # +Y dual carriageway approaching -Y: left (median) at X=-0.56 to right (curb) at X=-2.06
    add_marking_rect(dst_bm, dst_uv, -1.31, 1.90, 1.85, 0.06, yaw_deg=0.0)
    for lx, kind in [(-0.56, "left"), (-1.06, "straight"), (-1.56, "straight_right"), (-2.06, "straight")]:
        add_arrow(dst_bm, dst_uv, lx, 2.42, dir_deg=-90.0, kind=kind)

    # -Y dual carriageway approaching +Y: left (median) at X=+0.56 to right (curb) at X=+2.06
    add_marking_rect(dst_bm, dst_uv, 1.31, -1.90, 1.85, 0.06, yaw_deg=0.0)
    for lx, kind in [(0.56, "left"), (1.06, "straight"), (1.56, "straight_right"), (2.06, "straight")]:
        add_arrow(dst_bm, dst_uv, lx, -2.42, dir_deg=90.0, kind=kind)

    return finalize_mesh("SM_Dual_TJunc_Clean", dst_bm, src_obj.data.materials[0])


def build_dual_t_dualarm(src_obj):
    src_bm = bmesh.new()
    src_bm.from_mesh(src_obj.data)
    src_bm.faces.ensure_lookup_table()
    dst_bm = bmesh.new()
    dst_uv = dst_bm.loops.layers.uv.new("UVMap")

    D = 1.3104
    for sx in (-1, 1):
        for sy in (-1, 1):
            dx, dy = sx * D, sy * D
            for f in src_bm.faces:
                c = f.calc_center_median()
                wx, wy = c.x + dx, c.y + dy
                if wx * sx >= 2.25 and wy * sy >= 2.25 and wx < 2.3104:
                    copy_poly_with_uv(src_bm, f, dst_bm, dst_uv, dx, dy)
                    continue
                if wx < 0 and wx * sx > 2.61 and abs(wy) >= 0.305 and wy * sy >= 0.305:
                    copy_poly_with_uv(src_bm, f, dst_bm, dst_uv, dx, dy)
                    continue
                if wy * sy > 2.61 and abs(wx) >= 0.305 and wx * sx >= 0.305 and wx < 2.3104:
                    copy_poly_with_uv(src_bm, f, dst_bm, dst_uv, dx, dy)
                    continue
    src_bm.free()

    add_tiled_asphalt(dst_bm, dst_uv, -2.6208, 2.3104, -2.3104, 2.3104, tile_size=0.9)
    add_tiled_asphalt(dst_bm, dst_uv, -2.3104, 2.3104, 2.3104, 2.6208, tile_size=0.9)
    add_tiled_asphalt(dst_bm, dst_uv, -2.3104, 2.3104, -2.6208, -2.3104, tile_size=0.9)
    add_tiled_asphalt(dst_bm, dst_uv, -0.3104, 0.3104, 2.6208, 4.2702, tile_size=0.7)
    add_tiled_asphalt(dst_bm, dst_uv, -0.3104, 0.3104, -4.2702, -2.6208, tile_size=0.7)
    add_tiled_asphalt(dst_bm, dst_uv, -4.2702, -2.6208, -0.3104, 0.3104, tile_size=0.7)

    add_bullnose_median(dst_bm, dst_uv, 'y',  1,  4.2702,  3.35)
    add_bullnose_median(dst_bm, dst_uv, 'y', -1, -4.2702, -3.35)
    add_bullnose_median(dst_bm, dst_uv, 'x', -1, -4.2702, -3.35)
    add_sidewalk_box_planar(dst_bm, dst_uv, 2.3104, 2.6208, -4.2702, 4.2702, cap_y0=False, cap_y1=False)
    add_marking_rect(dst_bm, dst_uv, 2.29, 0.0, 0.025, 8.40, yaw_deg=0.0, is_yellow=True)

    return finalize_mesh("SM_Dual_T_DualArm_Clean", dst_bm, src_obj.data.materials[0])


def main():
    build_uturn_signboard()

    src = load_base_plane006()
    objs = [
        build_single_4way(src),
        build_dual_4way(src),
        build_dual_tjunc_single(src),
        build_dual_t_dualarm(src),
    ]
    bpy.data.objects.remove(src, do_unlink=True)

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
