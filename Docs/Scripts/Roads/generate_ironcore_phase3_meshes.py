import bpy
import bmesh
import json
import math
import os

CAD_JSON = r"c:\Games\magic-city\Docs\Data\IronCore_CAD_Paths.json"
OUT_ROADS_FBX = r"C:\Games\magic-city\Asset_Library\03_Exports\Roads\IronCore\IronCore_Phase3_Roads.fbx"
OUT_PLOTS_FBX = r"C:\Games\magic-city\Asset_Library\03_Exports\Roads\IronCore\IronCore_Phase3_Plots.fbx"


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, rgba, roughness=0.85):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def add_clean_box_uvs_and_triangulate(bm):
    """Triangulate concave n-gons and assign non-degenerate planar/box UVs for MikkTSpace."""
    bmesh.ops.dissolve_degenerate(bm, dist=0.001, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                loop[uv_layer].uv = (co.x, co.y)
            elif ax >= ay:
                loop[uv_layer].uv = (co.y, co.z)
            else:
                loop[uv_layer].uv = (co.x, co.z)
def add_box_to_bm(bm, x0, x1, y0, y1, z0, z1, mat_idx):
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    bmesh.ops.scale(bm, vec=(x1 - x0, y1 - y0, z1 - z0), verts=verts)
    bmesh.ops.translate(bm, vec=((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5), verts=verts)
    for f in bm.faces:
        if all(v in verts for v in f.verts):
            f.material_index = mat_idx


def add_oriented_strip_to_bm(bm, p0, p1, width, z0, z1, mat_idx, y_offset=0.0):
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy)
    if length < 0.01:
        return
    ang = math.atan2(dy, dx)
    nx, ny = -math.sin(ang), math.cos(ang)
    cx = (x0 + x1) * 0.5 + nx * y_offset
    cy = (y0 + y1) * 0.5 + ny * y_offset

    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    bmesh.ops.scale(bm, vec=(length, width, z1 - z0), verts=verts)
    rot_m = math.cos(ang), math.sin(ang)
    for v in verts:
        vx, vy, vz = v.co.x, v.co.y, v.co.z + (z0 + z1) * 0.5
        v.co.x = cx + vx * rot_m[0] - vy * rot_m[1]
        v.co.y = cy + vx * rot_m[1] + vy * rot_m[0]
        v.co.z = vz
    for f in bm.faces:
        if all(v in verts for v in f.verts):
            f.material_index = mat_idx


def add_arc_to_bm(bm, pts, width, z0, z1, mat_idx, radial_offset=0.0):
    # Compute smooth polyline offset
    for i in range(len(pts) - 1):
        add_oriented_strip_to_bm(bm, pts[i], pts[i + 1], width, z0, z1, mat_idx, radial_offset)


def build_roads_fbx(cad):
    clear_scene()
    mats = [
        make_mat("M_Road_Asphalt", (0.09, 0.095, 0.105, 1.0), 0.9),       # 0
        make_mat("M_Road_Sidewalk", (0.58, 0.58, 0.56, 1.0), 0.85),       # 1
        make_mat("M_Road_YellowLine", (0.92, 0.70, 0.08, 1.0), 0.6),      # 2
        make_mat("M_Road_WhiteLine", (0.94, 0.94, 0.94, 1.0), 0.6),       # 3
        make_mat("M_Road_Median", (0.48, 0.48, 0.48, 1.0), 0.85),         # 4
        make_mat("M_Rail_Steel", (0.35, 0.37, 0.40, 1.0), 0.4),           # 5
    ]

    def new_obj(name):
        m = bpy.data.meshes.new(name)
        o = bpy.data.objects.new(name, m)
        bpy.context.collection.objects.link(o)
        for mt in mats:
            o.data.materials.append(mt)
        return o, bmesh.new()

    o_hwy, bm_hwy = new_obj("Mesh_Highways")
    o_art, bm_art = new_obj("Mesh_Arterials")
    o_loc, bm_loc = new_obj("Mesh_Locals_Alleys")
    o_rail, bm_rail = new_obj("Mesh_RailCorridor")

    # Collect N-S and E-W crossing bands to split sidewalks cleanly at intersections (no sidewalk strips crossing asphalt!)
    ew_bands = []  # (x_center, half_w, y_min, y_max)
    ns_bands = []  # (y_center, half_w, x_min, x_max)
    for r in cad["roads"]:
        if r["class"] not in ("arterial_24m", "local_16m"):
            continue
        p0, p1 = r["points_xy"][0], r["points_xy"][1]
        hw = r["width_m"] * 0.5
        if abs(p0[0] - p1[0]) < 0.1:  # E-W road (constant X)
            ew_bands.append((p0[0], hw, min(p0[1], p1[1]), max(p0[1], p1[1])))
        elif abs(p0[1] - p1[1]) < 0.1:  # N-S road (constant Y)
            ns_bands.append((p0[1], hw, min(p0[0], p1[0]), max(p0[0], p1[0])))

    def split_intervals(a0, a1, cuts):
        segs = [(a0, a1)]
        for c0, c1 in cuts:
            new_segs = []
            for s0, s1 in segs:
                if c1 <= s0 or c0 >= s1:
                    new_segs.append((s0, s1))
                else:
                    if s0 < c0:
                        new_segs.append((s0, c0))
                    if c1 < s1:
                        new_segs.append((c1, s1))
            segs = new_segs
        return segs

    for r in cad["roads"]:
        rc = r["class"]
        # Negate Y so Blender FBX export (axis_forward='-Y', axis_up='Z') maps +Y_cad -> +Y_unreal
        pts = [(p[0], -p[1]) for p in r["points_xy"]]
        if rc == "highway_42m":
            if r["id"] == "Hwy_EastLoop":
                # Ground approaches only before South Ramp (<-480) and after North Ramp (>+540); elevated span uses BridgeAssembled modules!
                for s0, s1 in [(-480.0, -480.0), (540.0, 740.0)]:
                    if s1 > s0:
                        add_oriented_strip_to_bm(bm_hwy, (s0, -580.0), (s1, -580.0), 42.0, 0.0, 0.15, 0)
                        add_oriented_strip_to_bm(bm_hwy, (s0, -580.0), (s1, -580.0), 1.2, 0.15, 0.65, 4)
                        add_oriented_strip_to_bm(bm_hwy, (s0, -580.0), (s1, -580.0), 0.25, 0.15, 0.17, 2, 1.0)
                        add_oriented_strip_to_bm(bm_hwy, (s0, -580.0), (s1, -580.0), 0.25, 0.15, 0.17, 2, -1.0)
                continue
            z_base = 0.15
            # 42m ground highway: asphalt + median + shoulders + double yellow
            add_arc_to_bm(bm_hwy, pts, 42.0, z_base - 0.15, z_base, 0)
            add_arc_to_bm(bm_hwy, pts, 1.2, z_base, z_base + 0.50, 4)
            add_arc_to_bm(bm_hwy, pts, 1.0, z_base, z_base + 0.70, 4, 20.5)
            add_arc_to_bm(bm_hwy, pts, 1.0, z_base, z_base + 0.70, 4, -20.5)
            add_arc_to_bm(bm_hwy, pts, 0.25, z_base, z_base + 0.02, 2, 1.0)
            add_arc_to_bm(bm_hwy, pts, 0.25, z_base, z_base + 0.02, 2, -1.0)

        elif rc == "arterial_24m":
            p0_cad, p1_cad = r["points_xy"][0], r["points_xy"][1]
            # 18m continuous asphalt (Z=0.15m)
            add_oriented_strip_to_bm(bm_art, pts[0], pts[1], 18.0, 0.0, 0.15, 0)
            add_oriented_strip_to_bm(bm_art, pts[0], pts[1], 0.2, 0.15, 0.16, 2, 0.22)
            add_oriented_strip_to_bm(bm_art, pts[0], pts[1], 0.2, 0.15, 0.16, 2, -0.22)
            add_oriented_strip_to_bm(bm_art, pts[0], pts[1], 0.15, 0.15, 0.16, 3, 4.5)
            add_oriented_strip_to_bm(bm_art, pts[0], pts[1], 0.15, 0.15, 0.16, 3, -4.5)
            # 3m sidewalks (Z=0.20m) ONLY between intersections!
            if abs(p0_cad[0] - p1_cad[0]) < 0.1:  # E-W road
                xc = p0_cad[0]
                y0, y1 = min(p0_cad[1], p1_cad[1]), max(p0_cad[1], p1_cad[1])
                cuts = [(yc - hw, yc + hw) for (yc, hw, xmin, xmax) in ns_bands if xmin - 1.0 <= xc <= xmax + 1.0]
                for sy0, sy1 in split_intervals(y0, y1, cuts):
                    add_oriented_strip_to_bm(bm_art, (xc, -sy0), (xc, -sy1), 3.0, 0.0, 0.20, 1, 10.5)
                    add_oriented_strip_to_bm(bm_art, (xc, -sy0), (xc, -sy1), 3.0, 0.0, 0.20, 1, -10.5)
            else:  # N-S road
                yc = p0_cad[1]
                x0, x1 = min(p0_cad[0], p1_cad[0]), max(p0_cad[0], p1_cad[0])
                cuts = [(xc - hw, xc + hw) for (xc, hw, ymin, ymax) in ew_bands if ymin - 1.0 <= yc <= ymax + 1.0]
                for sx0, sx1 in split_intervals(x0, x1, cuts):
                    add_oriented_strip_to_bm(bm_art, (sx0, -yc), (sx1, -yc), 3.0, 0.0, 0.20, 1, 10.5)
                    add_oriented_strip_to_bm(bm_art, (sx0, -yc), (sx1, -yc), 3.0, 0.0, 0.20, 1, -10.5)

        elif rc == "local_16m":
            p0_cad, p1_cad = r["points_xy"][0], r["points_xy"][1]
            add_oriented_strip_to_bm(bm_loc, pts[0], pts[1], 10.0, 0.0, 0.15, 0)
            add_oriented_strip_to_bm(bm_loc, pts[0], pts[1], 0.18, 0.15, 0.16, 2, 0.18)
            add_oriented_strip_to_bm(bm_loc, pts[0], pts[1], 0.18, 0.15, 0.16, 2, -0.18)
            if abs(p0_cad[0] - p1_cad[0]) < 0.1:
                xc = p0_cad[0]
                y0, y1 = min(p0_cad[1], p1_cad[1]), max(p0_cad[1], p1_cad[1])
                cuts = [(yc - hw, yc + hw) for (yc, hw, xmin, xmax) in ns_bands if xmin - 1.0 <= xc <= xmax + 1.0]
                for sy0, sy1 in split_intervals(y0, y1, cuts):
                    add_oriented_strip_to_bm(bm_loc, (xc, -sy0), (xc, -sy1), 3.0, 0.0, 0.20, 1, 6.5)
                    add_oriented_strip_to_bm(bm_loc, (xc, -sy0), (xc, -sy1), 3.0, 0.0, 0.20, 1, -6.5)
            else:
                yc = p0_cad[1]
                x0, x1 = min(p0_cad[0], p1_cad[0]), max(p0_cad[0], p1_cad[0])
                cuts = [(xc - hw, xc + hw) for (xc, hw, ymin, ymax) in ew_bands if ymin - 1.0 <= yc <= ymax + 1.0]
                for sx0, sx1 in split_intervals(x0, x1, cuts):
                    add_oriented_strip_to_bm(bm_loc, (sx0, -yc), (sx1, -yc), 3.0, 0.0, 0.20, 1, 6.5)
                    add_oriented_strip_to_bm(bm_loc, (sx0, -yc), (sx1, -yc), 3.0, 0.0, 0.20, 1, -6.5)

        elif rc == "alley_8m":
            add_oriented_strip_to_bm(bm_loc, pts[0], pts[1], 8.0, 0.0, 0.15, 0)

        elif rc == "rail":
            add_oriented_strip_to_bm(bm_rail, pts[0], pts[1], 5.0, 0.0, 0.12, 4)
            add_oriented_strip_to_bm(bm_rail, pts[0], pts[1], 0.15, 0.12, 0.25, 5, 0.72)
            add_oriented_strip_to_bm(bm_rail, pts[0], pts[1], 0.15, 0.12, 0.25, 5, -0.72)

    # Bay Rail Tunnel Portal at Y_unreal=+580 (Y_blender=-580, under Hwy_EastLoop)
    add_box_to_bm(bm_rail, 250.0, 330.0, -602.0, -558.0, 0.0, 6.8, 4)

    for obj, bm in [(o_hwy, bm_hwy), (o_art, bm_art), (o_loc, bm_loc), (o_rail, bm_rail)]:
        add_clean_box_uvs_and_triangulate(bm)
        bm.to_mesh(obj.data)
        bm.free()

    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = 1.0
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.fbx(
        filepath=OUT_ROADS_FBX,
        use_selection=True,
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Y',
        axis_up='Z',
        mesh_smooth_type='FACE',
        bake_space_transform=True
    )


def build_plots_fbx(cad):
    clear_scene()
    zone_mats = {
        "A": make_mat("M_Zone_A", (0.76, 0.65, 0.45, 1.0), 0.8),
        "B": make_mat("M_Zone_B", (0.80, 0.56, 0.30, 1.0), 0.8),
        "C": make_mat("M_Zone_C", (0.52, 0.42, 0.68, 1.0), 0.8),
        "D": make_mat("M_Zone_D", (0.62, 0.44, 0.56, 1.0), 0.8),
        "Civic": make_mat("M_Zone_Civic", (0.34, 0.44, 0.56, 1.0), 0.8),
        "GrandTower": make_mat("M_Zone_GrandTower", (0.42, 0.52, 0.68, 1.0), 0.8),
        "Vacant": make_mat("M_Zone_Vacant", (0.62, 0.60, 0.54, 1.0), 0.9),
        "Parking": make_mat("M_Zone_Parking", (0.40, 0.42, 0.46, 1.0), 0.85),
        "Plaza": make_mat("M_Zone_Plaza", (0.38, 0.62, 0.42, 1.0), 0.85),
        "Fountain": make_mat("M_Zone_Fountain", (0.20, 0.55, 0.72, 1.0), 0.2),
    }

    for p in cad["plots"]:
        cx, cy = p["centroid_xy"]
        pts = p["vertices_xy"]
        mesh = bpy.data.meshes.new(p["id"])
        obj = bpy.data.objects.new(p["id"], mesh)
        bpy.context.collection.objects.link(obj)
        mat = zone_mats["Plaza"] if p["type"] == "plaza" else zone_mats.get(p["zone"], zone_mats["Vacant"])
        obj.data.materials.append(mat)

        bm = bmesh.new()
        # Local coords relative to centroid; negate Y so FBX export preserves +Y_unreal
        bv = [bm.verts.new((x - cx, -(y - cy), 0.20)) for (x, y) in pts]
        tv = [bm.verts.new((x - cx, -(y - cy), 0.35)) for (x, y) in pts]
        bm.faces.new(list(reversed(bv)))
        bm.faces.new(tv)
        n = len(pts)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((bv[i], bv[j], tv[j], tv[i]))
        add_clean_box_uvs_and_triangulate(bm)
        bm.to_mesh(mesh)
        bm.free()

    for fc in cad["fountains_and_curves"]:
        if fc["kind"] == "highway_curve":
            continue
        mesh = bpy.data.meshes.new(fc["id"])
        obj = bpy.data.objects.new(fc["id"], mesh)
        bpy.context.collection.objects.link(obj)
        mat = zone_mats["Fountain"] if fc["kind"] == "fountain" else zone_mats["Parking"]
        obj.data.materials.append(mat)
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=fc["radius_m"], radius2=fc["radius_m"], depth=0.10)
        bmesh.ops.translate(bm, vec=(0.0, 0.0, 0.40), verts=bm.verts)
        add_clean_box_uvs_and_triangulate(bm)
        bm.to_mesh(mesh)
        bm.free()

    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = 1.0
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.fbx(
        filepath=OUT_PLOTS_FBX,
        use_selection=True,
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Y',
        axis_up='Z',
        mesh_smooth_type='FACE',
        bake_space_transform=True
    )


def main():
    cad = json.load(open(CAD_JSON))
    build_roads_fbx(cad)
    build_plots_fbx(cad)
    print(f"Exported Roads ({OUT_ROADS_FBX}) and Plots ({OUT_PLOTS_FBX})")


if __name__ == "__main__":
    main()
