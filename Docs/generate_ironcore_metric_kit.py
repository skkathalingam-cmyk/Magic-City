import bpy
import bmesh
import math
import os

OUTPUT_FBX = r"C:\Games\magic-city\Asset_Library\03_Exports\Roads\IronCore\IronCore_Metric_Kit.fbx"

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def make_mat(name, color_rgba, roughness=0.85, metallic=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color_rgba
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
    return mat

def assign_mat_to_bm_faces(obj, mat, face_indices=None):
    if mat.name not in [m.name for m in obj.data.materials]:
        obj.data.materials.append(mat)
    mat_idx = [m.name for m in obj.data.materials].index(mat.name)
    for idx, poly in enumerate(obj.data.polygons):
        if face_indices is None or idx in face_indices:
            poly.material_index = mat_idx

def create_box_mesh(name, sx, sy, sz, z_top=0.0, mat=None):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, z_top - sz * 0.5), verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()
    if mat:
        obj.data.materials.append(mat)
    return obj

def create_road_straight(name, length, width, sidewalk_w, has_median, mats):
    """Create a 1:1 metric straight road centered at (0,0), top surface at Z=0."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for m in mats.values():
        obj.data.materials.append(m)

    bm = bmesh.new()
    asphalt_idx = 0
    sidewalk_idx = 1
    yellow_idx = 2
    white_idx = 3
    median_idx = 4

    def add_strip(x0, x1, y0, y1, z0, z1, m_idx):
        res = bmesh.ops.create_cube(bm, size=1.0)
        verts = res["verts"]
        sx, sy, sz = x1 - x0, y1 - y0, z1 - z0
        cx, cy, cz = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5
        bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=verts)
        bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=verts)
        for f in bm.faces:
            if all(v in verts for v in f.verts):
                f.material_index = m_idx

    hx = length * 0.5
    hy = width * 0.5
    # Base asphalt
    add_strip(-hx, hx, -hy, hy, -0.15, 0.0, asphalt_idx)

    # Sidewalks
    if sidewalk_w > 0.0:
        add_strip(-hx, hx, -hy, -hy + sidewalk_w, 0.0, 0.02, sidewalk_idx)
        add_strip(-hx, hx, hy - sidewalk_w, hy, 0.0, 0.02, sidewalk_idx)

    # Center markings
    if has_median:
        add_strip(-hx, hx, -0.6, 0.6, 0.0, 0.45, median_idx)
        add_strip(-hx, hx, -0.85, -0.7, 0.0, 0.005, yellow_idx)
        add_strip(-hx, hx, 0.7, 0.85, 0.0, 0.005, yellow_idx)
    else:
        add_strip(-hx, hx, -0.22, -0.07, 0.0, 0.005, yellow_idx)
        add_strip(-hx, hx, 0.07, 0.22, 0.0, 0.005, yellow_idx)

    # Dashed white lane lines for wide roads
    road_clear = width - 2.0 * sidewalk_w
    if road_clear >= 18.0:
        # 4-lane or 6-lane dashed lines
        offsets = [-road_clear * 0.25, road_clear * 0.25]
        if road_clear >= 34.0:
            offsets = [-road_clear * 0.16, -road_clear * 0.33, road_clear * 0.16, road_clear * 0.33]
        dash_len = 3.0
        gap_len = 3.0
        x = -hx + 1.5
        while x + dash_len <= hx:
            for oy in offsets:
                add_strip(x, x + dash_len, oy - 0.08, oy + 0.08, 0.0, 0.005, white_idx)
            x += dash_len + gap_len

    bm.to_mesh(mesh)
    bm.free()
    return obj

def create_road_cross(name, size, sidewalk_w, mats):
    """Create a square intersection with corner sidewalks and crosswalks."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for m in mats.values():
        obj.data.materials.append(m)

    bm = bmesh.new()
    def add_strip(x0, x1, y0, y1, z0, z1, m_idx):
        res = bmesh.ops.create_cube(bm, size=1.0)
        verts = res["verts"]
        bmesh.ops.scale(bm, vec=(x1 - x0, y1 - y0, z1 - z0), verts=verts)
        bmesh.ops.translate(bm, vec=((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5), verts=verts)
        for f in bm.faces:
            if all(v in verts for v in f.verts):
                f.material_index = m_idx

    hs = size * 0.5
    add_strip(-hs, hs, -hs, hs, -0.15, 0.0, 0)
    if sidewalk_w > 0.0:
        # 4 corner sidewalk pads
        for sx in (-1, 1):
            for sy in (-1, 1):
                x0 = hs - sidewalk_w if sx > 0 else -hs
                x1 = hs if sx > 0 else -hs + sidewalk_w
                y0 = hs - sidewalk_w if sy > 0 else -hs
                y1 = hs if sy > 0 else -hs + sidewalk_w
                add_strip(x0, x1, y0, y1, 0.0, 0.02, 1)
    # Crosswalk bars on 4 sides
    cw_span = hs - sidewalk_w - 0.8
    step = 1.2
    pos = -cw_span
    while pos + 0.5 <= cw_span:
        add_strip(-hs + 0.4, -hs + 2.4, pos, pos + 0.5, 0.0, 0.005, 3)
        add_strip(hs - 2.4, hs - 0.4, pos, pos + 0.5, 0.0, 0.005, 3)
        add_strip(pos, pos + 0.5, -hs + 0.4, -hs + 2.4, 0.0, 0.005, 3)
        add_strip(pos, pos + 0.5, hs - 2.4, hs - 0.4, 0.0, 0.005, 3)
        pos += step

    bm.to_mesh(mesh)
    bm.free()
    return obj

def create_highway_curve90(name, radius_center, width, segments, mats):
    """Create a clean 90-degree curved highway arc centered at origin of arc (0,0) from angle 0 to 90 deg."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for m in mats.values():
        obj.data.materials.append(m)

    bm = bmesh.new()
    r_in = radius_center - width * 0.5
    r_out = radius_center + width * 0.5

    def add_arc_ring(r0, r1, z0, z1, m_idx):
        rings = []
        for i in range(segments + 1):
            ang = (math.pi * 0.5) * (i / segments)
            c, s = math.cos(ang), math.sin(ang)
            v00 = bm.verts.new((r0 * c, r0 * s, z0))
            v10 = bm.verts.new((r1 * c, r1 * s, z0))
            v11 = bm.verts.new((r1 * c, r1 * s, z1))
            v01 = bm.verts.new((r0 * c, r0 * s, z1))
            rings.append((v00, v10, v11, v01))
        for i in range(segments):
            a00, a10, a11, a01 = rings[i]
            b00, b10, b11, b01 = rings[i + 1]
            faces = [
                bm.faces.new((a01, a11, b11, b01)),  # top
                bm.faces.new((a00, b00, b10, a10)),  # bottom
                bm.faces.new((a00, a01, b01, b00)),  # inner
                bm.faces.new((a10, b10, b11, a11)),  # outer
            ]
            for f in faces:
                f.material_index = m_idx
        f_start = bm.faces.new((rings[0][0], rings[0][1], rings[0][2], rings[0][3]))
        f_end = bm.faces.new((rings[-1][3], rings[-1][2], rings[-1][1], rings[-1][0]))
        f_start.material_index = m_idx
        f_end.material_index = m_idx

    add_arc_ring(r_in, r_out, -0.35, 0.0, 0)
    add_arc_ring(radius_center - 0.5, radius_center + 0.5, 0.0, 0.45, 4)
    add_arc_ring(r_in, r_in + 0.6, 0.0, 0.65, 1)
    add_arc_ring(r_out - 0.6, r_out, 0.0, 0.65, 1)

    bm.to_mesh(mesh)
    bm.free()
    return obj

def create_rail_straight(name, length, width, mats):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for m in mats.values():
        obj.data.materials.append(m)

    bm = bmesh.new()
    def add_strip(x0, x1, y0, y1, z0, z1, m_idx):
        res = bmesh.ops.create_cube(bm, size=1.0)
        verts = res["verts"]
        bmesh.ops.scale(bm, vec=(x1 - x0, y1 - y0, z1 - z0), verts=verts)
        bmesh.ops.translate(bm, vec=((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5), verts=verts)
        for f in bm.faces:
            if all(v in verts for v in f.verts):
                f.material_index = m_idx

    hx = length * 0.5
    hy = width * 0.5
    add_strip(-hx, hx, -hy, hy, -0.15, 0.0, 0)  # ballast
    # Twin tracks (2 pairs)
    for center_y in (-1.5, 1.5):
        add_strip(-hx, hx, center_y - 0.72, center_y - 0.62, 0.0, 0.14, 4)
        add_strip(-hx, hx, center_y + 0.62, center_y + 0.72, 0.0, 0.14, 4)
        x = -hx + 0.5
        while x <= hx - 0.5:
            add_strip(x - 0.12, x + 0.12, center_y - 1.1, center_y + 1.1, 0.0, 0.07, 1)
            x += 1.0

    bm.to_mesh(mesh)
    bm.free()
    return obj

def create_tunnel_portal(name, length, width, height, mat_concrete):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_concrete)

    bm = bmesh.new()
    def add_box(x0, x1, y0, y1, z0, z1):
        res = bmesh.ops.create_cube(bm, size=1.0)
        verts = res["verts"]
        bmesh.ops.scale(bm, vec=(x1 - x0, y1 - y0, z1 - z0), verts=verts)
        bmesh.ops.translate(bm, vec=((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5), verts=verts)

    hx = length * 0.5
    hy = width * 0.5
    wall_t = 2.0
    # Left/Right/Center pier walls + top roof slab
    add_box(-hx, hx, -hy, -hy + wall_t, 0.0, height)
    add_box(-hx, hx, hy - wall_t, hy, 0.0, height)
    add_box(-hx, hx, -1.0, 1.0, 0.0, height)
    add_box(-hx, hx, -hy, hy, height - 2.0, height)

    bm.to_mesh(mesh)
    bm.free()
    return obj

def create_poly_slab(name, pts_2d, height, z_bottom, mat):
    """Extrude a 2D polygon footprint cleanly into a metric slab."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)

    bm = bmesh.new()
    bottom_verts = [bm.verts.new((x, y, z_bottom)) for (x, y) in pts_2d]
    top_verts = [bm.verts.new((x, y, z_bottom + height)) for (x, y) in pts_2d]
    bm.faces.new(list(reversed(bottom_verts)))
    bm.faces.new(top_verts)
    n = len(pts_2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bottom_verts[i], bottom_verts[j], top_verts[j], top_verts[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    return obj

def create_cylinder_plaza(name, radius, height, z_bottom, mat):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=32, radius1=radius, radius2=radius, depth=height)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, z_bottom + height * 0.5), verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()
    return obj

def main():
    clear_scene()

    mats = {
        "asphalt": make_mat("M_Metric_Asphalt", (0.08, 0.085, 0.095, 1.0), 0.9),
        "sidewalk": make_mat("M_Metric_Sidewalk", (0.45, 0.45, 0.43, 1.0), 0.85),
        "yellow": make_mat("M_Metric_YellowLine", (0.9, 0.68, 0.08, 1.0), 0.6),
        "white": make_mat("M_Metric_WhiteLine", (0.92, 0.92, 0.92, 1.0), 0.6),
        "median": make_mat("M_Metric_ConcreteMedian", (0.55, 0.55, 0.54, 1.0), 0.85),
    }

    mat_plaza_green = make_mat("M_Metric_PlazaGreen", (0.28, 0.42, 0.28, 1.0), 0.9)
    mat_plaza_stone = make_mat("M_Metric_PlazaStone", (0.62, 0.60, 0.56, 1.0), 0.85)
    mat_vacant_pad = make_mat("M_Metric_VacantPad", (0.52, 0.50, 0.44, 1.0), 0.9)
    mat_zone_a = make_mat("M_Metric_ZoneA_Gold", (0.68, 0.58, 0.42, 1.0), 0.8)
    mat_zone_b = make_mat("M_Metric_ZoneB_Amber", (0.72, 0.52, 0.30, 1.0), 0.8)
    mat_zone_civic = make_mat("M_Metric_ZoneCivic_Slate", (0.28, 0.36, 0.46, 1.0), 0.8)
    mat_zone_d = make_mat("M_Metric_ZoneD_Plum", (0.48, 0.36, 0.48, 1.0), 0.8)
    mat_water = make_mat("M_Metric_FountainWater", (0.16, 0.42, 0.58, 1.0), 0.15)

    # 1. Roads
    create_road_straight("Road_Highway_42m_50m", 50.0, 42.0, 1.5, True, mats)
    create_highway_curve90("Road_Highway_42m_Curve90_R100m", 100.0, 42.0, 24, mats)
    create_road_straight("Road_Arterial_24m_50m", 50.0, 24.0, 2.5, False, mats)
    create_road_cross("Road_Arterial_24m_Cross", 24.0, 2.5, mats)
    create_road_straight("Road_Local_16m_50m", 50.0, 16.0, 2.0, False, mats)
    create_road_cross("Road_Local_16m_Cross", 16.0, 2.0, mats)
    create_road_straight("Road_Alley_8m_50m", 50.0, 8.0, 0.0, False, mats)
    create_rail_straight("Rail_Track_6m_50m", 50.0, 6.0, mats)
    create_tunnel_portal("Rail_Tunnel_Portal_30m", 30.0, 32.0, 10.0, mats["median"])

    # 2. Plot Pads & Architectural Silhouettes
    create_box_mesh("Plot_Pad_50x50", 50.0, 50.0, 0.2, z_top=0.04, mat=mat_vacant_pad)
    create_box_mesh("Plot_Pad_100x80", 100.0, 80.0, 0.2, z_top=0.04, mat=mat_vacant_pad)
    create_box_mesh("Plot_Plaza_Base_50x50", 50.0, 50.0, 0.2, z_top=0.04, mat=mat_plaza_stone)

    # Circular Plaza & Fountain
    create_cylinder_plaza("Plot_Plaza_Circular_30m", 15.0, 0.12, 0.04, mat_plaza_stone)
    create_cylinder_plaza("Plot_Fountain_Water_12m", 6.0, 0.35, 0.16, mat_water)

    # Bowtie Times Square Plaza (44m x 80m hourglass/bowtie)
    bowtie_pts = [
        (-22, -40), (22, -40), (10, 0), (22, 40),
        (-22, 40), (-10, 0)
    ]
    create_poly_slab("Plot_Plaza_Bowtie_TimesSq", bowtie_pts, 0.15, 0.04, mat_plaza_green)

    # U-Shape Courtyard Footprint (50m x 50m)
    u_pts = [
        (-25, -25), (25, -25), (25, 25), (10, 25),
        (10, -10), (-10, -10), (-10, 25), (-25, 25)
    ]
    create_poly_slab("Plot_Footprint_UShape_50m", u_pts, 0.4, 0.04, mat_zone_a)

    # L-Shape Footprint (45m x 45m)
    l_pts = [
        (-22.5, -22.5), (22.5, -22.5), (22.5, -2.5),
        (-2.5, -2.5), (-2.5, 22.5), (-22.5, 22.5)
    ]
    create_poly_slab("Plot_Footprint_LShape_45m", l_pts, 0.4, 0.04, mat_zone_b)

    # Chamfered Octagon Tower Footprint (44m x 44m)
    oct_pts = [
        (-12, -22), (12, -22), (22, -12), (22, 12),
        (12, 22), (-12, 22), (-22, 12), (-22, -12)
    ]
    create_poly_slab("Plot_Footprint_Octagon_44m", oct_pts, 0.4, 0.04, mat_zone_civic)

    # Crescent / Curved Atrium Footprint
    cres_pts = []
    for i in range(13):
        a = -math.pi * 0.4 + (math.pi * 0.8) * (i / 12)
        cres_pts.append((22 * math.cos(a), 22 * math.sin(a)))
    for i in range(12, -1, -1):
        a = -math.pi * 0.4 + (math.pi * 0.8) * (i / 12)
        cres_pts.append((10 * math.cos(a), 10 * math.sin(a)))
    create_poly_slab("Plot_Footprint_Crescent_44m", cres_pts, 0.4, 0.04, mat_zone_a)

    # Cruciform Supertall Footprint (Grand Tower)
    cru_pts = [
        (-10, -24), (10, -24), (10, -10), (24, -10),
        (24, 10), (10, 10), (10, 24), (-10, 24),
        (-10, 10), (-24, 10), (-24, -10), (-10, -10)
    ]
    create_poly_slab("Plot_Footprint_Cruciform_48m", cru_pts, 0.5, 0.04, mat_zone_d)

    # Ensure units are metric and export FBX
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = 1.0

    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.fbx(
        filepath=OUTPUT_FBX,
        use_selection=True,
        global_scale=100.0,
        apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Y',
        axis_up='Z',
        mesh_smooth_type='FACE',
        use_mesh_modifiers=True,
        bake_space_transform=True
    )
    print(f"EXPORTED: {OUTPUT_FBX} ({len(bpy.data.objects)} objects)")

if __name__ == "__main__":
    main()
