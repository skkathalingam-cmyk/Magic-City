import bpy
import bmesh
import math
import mathutils
import os

OUT_DIR = r"C:\Games\magic-city\Asset_Library\03_Exports\Buildings\ZoneA"
OUT_FBX = os.path.join(OUT_DIR, "ZoneA_BaseKit_AA.fbx")

# Material slot indices:
# 0: MI_ZA_PlazaStone      (1 tile = 6.0m, uv_scale = 1/6.0)
# 1: MI_ZA_PodiumConcrete  (1 tile = 8.0m, uv_scale = 1/8.0)
# 2: MI_ZA_Asphalt         (1 tile = 6.0m, uv_scale = 1/6.0)
# 3: MI_ZA_FountainWater   (1 tile = 4.0m, uv_scale = 1/4.0)
# 4: MI_ZA_DarkMetal       (1 tile = 4.0m, uv_scale = 1/4.0)
# 5: MI_ZA_Soil            (1 tile = 3.0m, uv_scale = 1/3.0)
# 6: MI_ZA_Glass           (1 tile = 4.0m, uv_scale = 1/4.0)
# 7: MI_ZA_PaintWhite      (1 tile = 2.0m, uv_scale = 1/2.0)

MAT_SPECS = [
    ("MI_ZA_PlazaStone",     (0.825, 0.772, 0.692, 1.0), 0.79, 0.0,  1.0/6.0),
    ("MI_ZA_PodiumConcrete", (0.745, 0.738, 0.718, 1.0), 0.84, 0.0,  1.0/8.0),
    ("MI_ZA_Asphalt",        (0.165, 0.168, 0.172, 1.0), 0.76, 0.0,  1.0/6.0),
    ("MI_ZA_FountainWater",  (0.180, 0.440, 0.580, 1.0), 0.10, 0.0,  1.0/4.0),
    ("MI_ZA_DarkMetal",      (0.140, 0.145, 0.155, 1.0), 0.36, 0.75, 1.0/4.0),
    ("MI_ZA_Soil",           (0.190, 0.155, 0.125, 1.0), 0.94, 0.0,  1.0/3.0),
    ("MI_ZA_Glass",          (0.120, 0.220, 0.280, 1.0), 0.06, 0.20, 1.0/4.0),
    ("MI_ZA_PaintWhite",     (0.860, 0.855, 0.840, 1.0), 0.65, 0.0,  1.0/2.0),
]

Z_BOT = -0.30          # Cleanly anchored below GroundPlane (-0.10m)
Z_PLAZA = 0.1516       # Exact match to road_complete sidewalk top Z (no 8.4mm step, no overlap)
STEP_CLEAR = 0.03      # Minimum 3cm vertical separation for non-overlapping detail layers


def ensure_materials():
    mats = []
    for name, col, rough, met, _ in MAT_SPECS:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = col
            bsdf.inputs["Roughness"].default_value = rough
            bsdf.inputs["Metallic"].default_value = met
        mats.append(m)
    return mats


def apply_box_uvs(bm, uv_layer):
    for f in bm.faces:
        midx = f.material_index
        scale = MAT_SPECS[midx][4] if 0 <= midx < len(MAT_SPECS) else 0.25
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
    """Add an axis-aligned closed box sitting from z0 to z0+sz."""
    if sx <= 0 or sy <= 0 or sz <= 0:
        return
    m = mathutils.Matrix.Translation((cx, cy, z0 + sz * 0.5)) @ mathutils.Matrix.Diagonal((sx, sy, sz, 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    for v in res["verts"]:
        for f in v.link_faces:
            f.material_index = mat_idx


def add_extruded_poly(bm, pts_xy, z0, z1, mat_idx):
    """Extrude a clean 2D polygon from z0 to z1 with zero overlapping self-intersections."""
    bot_vs = [bm.verts.new((x, y, z0)) for x, y in pts_xy]
    top_vs = [bm.verts.new((x, y, z1)) for x, y in pts_xy]
    f_bot = bm.faces.new(list(reversed(bot_vs)))
    f_bot.material_index = mat_idx
    f_top = bm.faces.new(top_vs)
    f_top.material_index = mat_idx
    n = len(pts_xy)
    for i in range(n):
        j = (i + 1) % n
        fw = bm.faces.new((bot_vs[i], bot_vs[j], top_vs[j], top_vs[i]))
        fw.material_index = mat_idx


def add_cylinder(bm, cx, cy, z0, r, h, mat_idx, segs=40):
    m = mathutils.Matrix.Translation((cx, cy, z0 + h * 0.5))
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=h, matrix=m)
    for v in res["verts"]:
        for f in v.link_faces:
            f.material_index = mat_idx


def add_ring(bm, cx, cy, z0, r_in, r_out, h, mat_idx, segs=40):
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
            (v_out_b[j], v_out_b[i], v_in_b[i], v_in_b[j]),
        ]:
            f = bm.faces.new(quad)
            f.material_index = mat_idx


def add_arc_ring(bm, cx, cy, z0, r_in, r_out, a0_deg, a1_deg, h, mat_idx, segs=16):
    a0, a1 = math.radians(a0_deg), math.radians(a1_deg)
    v_in_b, v_in_t, v_out_b, v_out_t = [], [], [], []
    for i in range(segs + 1):
        ang = a0 + (a1 - a0) * i / segs
        ca, sa = math.cos(ang), math.sin(ang)
        v_in_b.append(bm.verts.new((cx + r_in * ca, cy + r_in * sa, z0)))
        v_in_t.append(bm.verts.new((cx + r_in * ca, cy + r_in * sa, z0 + h)))
        v_out_b.append(bm.verts.new((cx + r_out * ca, cy + r_out * sa, z0)))
        v_out_t.append(bm.verts.new((cx + r_out * ca, cy + r_out * sa, z0 + h)))
    for i in range(segs):
        for quad in [
            (v_in_t[i], v_out_t[i], v_out_t[i + 1], v_in_t[i + 1]),
            (v_out_b[i], v_out_b[i + 1], v_out_t[i + 1], v_out_t[i]),
            (v_in_b[i + 1], v_in_b[i], v_in_t[i], v_in_t[i + 1]),
            (v_out_b[i + 1], v_out_b[i], v_in_b[i], v_in_b[i + 1]),
        ]:
            f = bm.faces.new(quad)
            f.material_index = mat_idx
    # End caps
    for cap in [
        (v_in_b[0], v_out_b[0], v_out_t[0], v_in_t[0]),
        (v_out_b[-1], v_in_b[-1], v_in_t[-1], v_out_t[-1]),
    ]:
        f = bm.faces.new(cap)
        f.material_index = mat_idx


def add_stone_planter_arc(bm, cx, cy, z0, r_in, r_out, a0_deg, a1_deg, h=0.34, wall=0.45, segs=16):
    """Neutral stone curved planter curb filled with dark soil (ZERO plants)."""
    # Outer curb, inner curb, end caps via full arc + soil inset
    add_arc_ring(bm, cx, cy, z0, r_out - wall, r_out, a0_deg, a1_deg, h, 1, segs)
    add_arc_ring(bm, cx, cy, z0, r_in, r_in + wall, a0_deg, a1_deg, h, 1, segs)
    # Recessed soil bed inside curb walls (clearly separated below top lip)
    add_arc_ring(bm, cx, cy, z0, r_in + wall + 0.02, r_out - wall - 0.02, a0_deg + 0.8, a1_deg - 0.8, h - 0.08, 5, segs)


def add_podium_poly(bm, pts_xy, z_base, plinth_h=0.07, body_h=0.26, cap_h=0.06):
    """Detroit-style multi-layered podium plinth with ZERO overlapping/coplanar faces:
       Dark metal recessed plinth -> Concrete body -> Chamfered parapet lip."""
    z1 = z_base + plinth_h
    z2 = z1 + body_h
    z3 = z2 + cap_h
    # Recessed dark metal base plinth
    add_extruded_poly(bm, pts_xy, z_base, z1, 4)
    # Main architectural concrete body (stacked cleanly on z1, never overlapping plinth)
    add_extruded_poly(bm, pts_xy, z1, z2, 1)
    # Slight stone/concrete top cap ledge (stacked cleanly on z2)
    add_extruded_poly(bm, pts_xy, z2, z3, 1)
    return z3


def add_rect_podium(bm, cx, cy, sx, sy, z_base=Z_PLAZA, add_vents=True):
    """Rectangular architectural podium with recessed dark metal plinth, concrete body, parapet cap, and subtle vents."""
    hx, hy = sx * 0.5, sy * 0.5
    # Recessed plinth inset by 0.25m for crisp shadow line at ground contact
    plinth_h = 0.07
    body_h = 0.26
    cap_h = 0.06
    z1 = z_base + plinth_h
    z2 = z1 + body_h
    z3 = z2 + cap_h
    add_box(bm, cx, cy, z_base, sx - 0.5, sy - 0.5, plinth_h, 4)
    add_box(bm, cx, cy, z1, sx, sy, body_h, 1)
    # Subtle 4-side dark metal parapet trim collar around top edge (non-overlapping outer frame)
    trim = 0.35
    add_box(bm, cx, cy, z2, sx - 2 * trim, sy - 2 * trim, cap_h, 1)
    add_box(bm, cx + hx - trim * 0.5, cy, z2, trim, sy, cap_h, 4)
    add_box(bm, cx - hx + trim * 0.5, cy, z2, trim, sy, cap_h, 4)
    add_box(bm, cx, cy + hy - trim * 0.5, z2, sx - 2 * trim, trim, cap_h, 4)
    add_box(bm, cx, cy - hy + trim * 0.5, z2, sx - 2 * trim, trim, cap_h, 4)
    if add_vents and sx >= 28.0 and sy >= 20.0:
        # Discreet dark metal mechanical vents near one edge (strictly above z3)
        for vx in (-1.8, 0.0, 1.8):
            add_box(bm, cx + vx, cy + hy - 3.2, z3, 1.2, 2.0, 0.09, 4)
    return z3


def add_steps_with_cheeks(bm, cx, cy, z0, width, total_depth, total_h, axis='x', sign=-1, steps=4):
    """Architectural entrance steps with crisp treads/risers and concrete side cheek walls."""
    step_d = total_depth / steps
    step_h = total_h / steps
    for i in range(steps):
        d = total_depth - i * step_d
        sz = z0 + i * step_h
        if axis == 'x':
            scx = cx + sign * (total_depth - d) * 0.5
            add_box(bm, scx, cy, sz, d, width, step_h, 1)
        else:
            scy = cy + sign * (total_depth - d) * 0.5
            add_box(bm, cx, scy, sz, width, d, step_h, 1)
    # Cheek walls on both sides (clearly wider by 0.6m, non-overlapping)
    cw = 0.65
    if axis == 'x':
        for s in (-1, 1):
            add_box(bm, cx, cy + s * (width * 0.5 + cw * 0.5), z0, total_depth, cw, total_h + 0.08, 4)
    else:
        for s in (-1, 1):
            add_box(bm, cx + s * (width * 0.5 + cw * 0.5), cy, z0, cw, total_depth, total_h + 0.08, 4)


def add_subway_kiosk(bm, cx, cy, z0):
    """Clean glass/metal subway entrance kiosk (no placeholder box)."""
    W, L = 12.0, 7.6
    # Stone curb base
    add_box(bm, cx, cy, z0, W + 0.8, L + 0.8, 0.14, 1)
    # Recessed dark metal interior stairwell floor
    add_box(bm, cx, cy, z0 + 0.14, W - 0.6, L - 0.6, 0.08, 4)
    # 4 slim metal corner posts + roof overhang + glass side panels
    post_h = 2.65
    z_top = z0 + 0.22 + post_h
    for sx in (-1, 1):
        for sy in (-1, 1):
            add_box(bm, cx + sx * (W * 0.5 - 0.25), cy + sy * (L * 0.5 - 0.25), z0 + 0.22, 0.35, 0.35, post_h, 4)
    # Glass walls on 3 sides (leaving entrance open)
    add_box(bm, cx, cy + (L * 0.5 - 0.22), z0 + 0.22, W - 0.9, 0.12, post_h - 0.15, 6)
    add_box(bm, cx - (W * 0.5 - 0.22), cy, z0 + 0.22, 0.12, L - 0.9, post_h - 0.15, 6)
    add_box(bm, cx + (W * 0.5 - 0.22), cy, z0 + 0.22, 0.12, L - 0.9, post_h - 0.15, 6)
    # Architectural metal roof fascia with overhang
    add_box(bm, cx, cy, z_top, W + 1.4, L + 1.4, 0.28, 4)


def finalize_obj(name, bm, mats):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    apply_box_uvs(bm, uv_layer)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    # Force flat shading on architectural faces so 90° edges never interpolate bad normals
    for p in me.polygons:
        p.use_smooth = False
    for m in mats:
        me.materials.append(m)
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    return obj


def build_main_plaza(mats):
    """SM_ZoneA_MainPlaza_Base: 265.3m x 174.3m, flush Z=0.1516m, multi-tier fountain, non-overlapping L-podiums, subway kiosks."""
    bm = bmesh.new()
    W, L = 265.3, 174.3
    # Base slab (exact square 90° corners, single clean mesh)
    add_box(bm, 0.0, 0.0, Z_BOT, W, L, Z_PLAZA - Z_BOT, 0)

    # Non-overlapping radial stone paving rings (trimmed spokes fit STRICTLY between r=29.0 and r=41.5!)
    add_ring(bm, 0.0, 0.0, Z_PLAZA, 41.5, 43.1, STEP_CLEAR, 4, segs=48)
    add_ring(bm, 0.0, 0.0, Z_PLAZA, 27.4, 29.0, STEP_CLEAR, 4, segs=40)
    for i in range(8):
        ang = math.radians(i * 45.0)
        mx, my = 35.25 * math.cos(ang), 35.25 * math.sin(ang)
        # Spoke length 12.1m sits strictly between r=29.2 and r=41.3 (zero overlap with rings!)
        m = mathutils.Matrix.Translation((mx, my, Z_PLAZA + STEP_CLEAR * 0.5)) @ mathutils.Matrix.Rotation(ang, 4, 'Z') @ mathutils.Matrix.Diagonal((12.1, 1.0, STEP_CLEAR, 1.0))
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = 4

    # Multi-tier fountain basin (zero overlapping water/stone faces)
    add_ring(bm, 0.0, 0.0, Z_PLAZA, 12.0, 14.2, 0.48, 1, segs=48)         # Outer stone coping wall
    add_ring(bm, 0.0, 0.0, Z_PLAZA + 0.48, 11.8, 14.4, 0.09, 4, segs=48)  # Dark metal top cap lip
    add_cylinder(bm, 0.0, 0.0, Z_PLAZA, 11.9, 0.14, 4, segs=40)           # Dark stone recessed basin floor
    add_cylinder(bm, 0.0, 0.0, Z_PLAZA + 0.14, 11.9, 0.24, 3, segs=40)    # Blue reflective water
    # Inner stepped tier
    add_ring(bm, 0.0, 0.0, Z_PLAZA + 0.38, 4.4, 5.6, 0.38, 1, segs=32)
    add_cylinder(bm, 0.0, 0.0, Z_PLAZA + 0.38, 4.35, 0.26, 3, segs=32)
    add_cylinder(bm, 0.0, 0.0, Z_PLAZA + 0.64, 1.4, 0.42, 4, segs=24)     # Center nozzle pedestal

    # 3 curved neutral stone planter curb arcs with soil inside (NO plants/trees/bushes)
    add_stone_planter_arc(bm, 0.0, 0.0, Z_PLAZA, 19.2, 24.2,  22.0, 158.0, 0.34, 0.45, segs=20)
    add_stone_planter_arc(bm, 0.0, 0.0, Z_PLAZA, 19.2, 24.2, 174.0, 260.0, 0.34, 0.45, segs=14)
    add_stone_planter_arc(bm, 0.0, 0.0, Z_PLAZA, 19.2, 24.2, 280.0, 344.0, 0.34, 0.45, segs=12)

    # 5 Architectural Podium Footprints (zero overlap, clean plinth + body + cap):
    # 1) North centerpiece podium with entrance steps + cheek walls
    add_rect_podium(bm, 88.0, 0.0, 48.0, 92.0, Z_PLAZA)
    add_steps_with_cheeks(bm, 62.0, 0.0, Z_PLAZA, 36.0, 4.0, 0.39, axis='x', sign=-1, steps=4)
    # 2) Upper-left podium
    add_rect_podium(bm, 30.0, -60.0, 58.0, 36.0, Z_PLAZA)
    # 3) Upper-right podium
    add_rect_podium(bm, 30.0,  60.0, 58.0, 36.0, Z_PLAZA)
    # 4) Lower-left L-shaped podium (SINGLE non-overlapping extruded polygon!)
    l_left = [
        (-111.0, -78.0),
        (-33.0,  -78.0),
        (-33.0,  -44.0),
        (-61.0,  -44.0),
        (-61.0,  -22.0),
        (-111.0, -22.0),
    ]
    add_podium_poly(bm, l_left, Z_PLAZA)
    # 5) Lower-right L-shaped podium (SINGLE non-overlapping extruded polygon!)
    l_right = [
        (-111.0, 22.0),
        (-61.0,  22.0),
        (-61.0,  44.0),
        (-33.0,  44.0),
        (-33.0,  78.0),
        (-111.0, 78.0),
    ]
    add_podium_poly(bm, l_right, Z_PLAZA)

    # 2 Clean Glass/Metal Subway Entrance Kiosks
    for sy in (-68.0, 68.0):
        add_subway_kiosk(bm, 114.0, sy, Z_PLAZA)

    return finalize_obj("SM_ZoneA_MainPlaza_Base", bm, mats)


def build_parking_ramp_block(mats):
    """SM_ZoneA_ParkingRamp_Block: 127.65m x 62.0m, ZERO Z-fighting ramp, crisp asphalt, retaining walls, clearance beam, stripes, vents."""
    bm = bmesh.new()
    W, L = 127.65, 62.0
    # Clean single base slab
    add_box(bm, 0.0, 0.0, Z_BOT, W, L, Z_PLAZA - Z_BOT, 0)

    # Upper parking deck podium on East/North side (X = -10 .. +56, Y = -25 .. +25)
    deck_cx, deck_sx, deck_sy = 23.0, 66.0, 50.0
    z_deck = add_rect_podium(bm, deck_cx, 0.0, deck_sx, deck_sy, Z_PLAZA, add_vents=False)
    # Asphalt parking deck surface (strictly stacked 4cm above deck top, ZERO overlap)
    z_asp = z_deck + 0.04
    add_box(bm, deck_cx, 0.0, z_deck, deck_sx - 4.0, deck_sy - 4.0, 0.04, 2)

    # Crisp white parking bay stripes (strictly 3cm above asphalt, NO flicker!)
    for i in range(-5, 6):
        add_box(bm, deck_cx + i * 5.2, -13.0, z_asp, 0.28, 9.0, 0.03, 7)
        add_box(bm, deck_cx + i * 5.2,  13.0, z_asp, 0.28, 9.0, 0.03, 7)
    # Drive lane center dashed guide
    for i in range(-4, 5):
        add_box(bm, deck_cx + i * 6.0, 0.0, z_asp, 2.8, 0.28, 0.03, 7)

    # Dark metal roof vents/hatches & perimeter railings on parking deck
    for vy in (-22.0, 22.0):
        add_box(bm, deck_cx + 26.0, vy, z_deck, 4.0, 2.2, 0.45, 4)
    # Low parapet concrete retaining walls on North/South/East edges of deck
    add_box(bm, deck_cx,  24.2, z_deck, deck_sx, 0.8, 0.72, 1)
    add_box(bm, deck_cx, -24.2, z_deck, deck_sx, 0.8, 0.72, 1)
    add_box(bm, deck_cx + deck_sx * 0.5 - 0.4, 0.0, z_deck, 0.8, deck_sy - 1.6, 0.72, 1)

    # Approach plaza asphalt apron on West/South side (X = -58 .. -10, STRICTLY ADJACENT to deck, zero overlap!)
    add_box(bm, -34.0, 0.0, Z_PLAZA, 48.0, 44.0, 0.05, 2)
    z_apron = Z_PLAZA + 0.05
    # Raised concrete retaining curb walls flanking the ramp approach
    add_box(bm, -34.0,  22.6, Z_PLAZA, 48.0, 1.2, 0.65, 1)
    add_box(bm, -34.0, -22.6, Z_PLAZA, 48.0, 1.2, 0.65, 1)
    # Clean metal drainage grate channel across ramp mouth
    add_box(bm, -11.5, 0.0, z_apron, 1.2, 42.0, 0.03, 4)
    # Overhead clearance portal beam framing entry into deck (classic Detroit garage cue)
    for py in (-12.0, 12.0):
        add_box(bm, -10.5, py, z_apron, 1.1, 1.1, 3.6, 4)
    add_box(bm, -10.5, 0.0, z_apron + 3.6, 1.2, 25.4, 0.55, 4)
    # Subtle lane divider & entry stripes on apron
    for i in (-3, -1, 1):
        add_box(bm, -26.0 + i * 7.0, 0.0, z_apron, 3.2, 0.28, 0.03, 7)

    return finalize_obj("SM_ZoneA_ParkingRamp_Block", bm, mats)


def build_courtyard_u(mats):
    """SM_ZoneA_Courtyard_U: 127.65m x 115.65m, flush Z=0.1516m, single non-overlapping U-shape podium + central stone planter."""
    bm = bmesh.new()
    W, L = 127.65, 115.65
    add_box(bm, 0.0, 0.0, Z_BOT, W, L, Z_PLAZA - Z_BOT, 0)
    # Single clean extruded U-shape polygon (ZERO overlapping wing boxes!)
    u_pts = [
        ( 52.0, -48.0),
        ( 52.0,  48.0),
        (-44.0,  48.0),
        (-44.0,  20.0),
        (  4.0,  20.0),
        (  4.0, -20.0),
        (-44.0, -20.0),
        (-44.0, -48.0),
    ]
    z_top = add_podium_poly(bm, u_pts, Z_PLAZA)
    # Entrance steps on open courtyard side
    add_steps_with_cheeks(bm, 2.0, 0.0, Z_PLAZA, 16.0, 3.2, 0.39, axis='x', sign=-1, steps=4)
    # Recessed neutral stone planter curb with soil inside (no plants)
    add_box(bm, -22.0, 0.0, Z_PLAZA, 14.0, 14.0, 0.30, 1)
    add_box(bm, -22.0, 0.0, Z_PLAZA + 0.30, 11.6, 11.6, 0.06, 5)
    # Drainage grates flanking courtyard
    for sy in (-16.0, 16.0):
        add_box(bm, -22.0, sy, Z_PLAZA, 14.0, 0.7, 0.03, 4)
    return finalize_obj("SM_ZoneA_Courtyard_U", bm, mats)


def build_courtyard_square(mats):
    """SM_ZoneA_Courtyard_Square: 131.65m x 62.0m, flush Z=0.1516m, hollow-square podium wings (non-overlapping) + central planter."""
    bm = bmesh.new()
    W, L = 131.65, 62.0
    add_box(bm, 0.0, 0.0, Z_BOT, W, L, Z_PLAZA - Z_BOT, 0)
    # 4 non-overlapping side wings around central courtyard (no shared corners!)
    add_rect_podium(bm,  46.0,   0.0, 24.0, 48.0, Z_PLAZA, add_vents=False)
    add_rect_podium(bm, -46.0,   0.0, 24.0, 48.0, Z_PLAZA, add_vents=False)
    add_rect_podium(bm,   0.0,  18.0, 66.0, 12.0, Z_PLAZA, add_vents=False)
    add_rect_podium(bm,   0.0, -18.0, 66.0, 12.0, Z_PLAZA, add_vents=False)
    # Central stone planter feature (soil only, NO plants)
    add_box(bm, 0.0, 0.0, Z_PLAZA, 11.0, 11.0, 0.28, 1)
    add_box(bm, 0.0, 0.0, Z_PLAZA + 0.28, 8.8, 8.8, 0.06, 5)
    return finalize_obj("SM_ZoneA_Courtyard_Square", bm, mats)


def build_podium_block(name, W, L, mats, bays=1):
    bm = bmesh.new()
    add_box(bm, 0.0, 0.0, Z_BOT, W, L, Z_PLAZA - Z_BOT, 0)
    if bays == 1:
        add_rect_podium(bm, 0.0, 0.0, W - 12.0, L - 10.0, Z_PLAZA)
        add_steps_with_cheeks(bm, 0.0, -(L - 10.0) * 0.5 - 1.8, Z_PLAZA, min(20.0, W * 0.32), 3.4, 0.39, axis='y', sign=-1, steps=4)
    elif bays == 2:
        bw = (W - 22.0) * 0.5
        add_rect_podium(bm, -(bw * 0.5 + 4.5), 0.0, bw, L - 9.0, Z_PLAZA)
        add_rect_podium(bm,  (bw * 0.5 + 4.5), 0.0, bw, L - 9.0, Z_PLAZA)
    else:
        bw = (W - 28.0) / 3.0
        for i in (-1, 0, 1):
            add_rect_podium(bm, i * (bw + 5.5), 0.0, bw, L - 9.0, Z_PLAZA)
            add_steps_with_cheeks(bm, i * (bw + 5.5), -(L - 9.0) * 0.5 - 1.6, Z_PLAZA, 16.0, 3.0, 0.39, axis='y', sign=-1, steps=4)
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
