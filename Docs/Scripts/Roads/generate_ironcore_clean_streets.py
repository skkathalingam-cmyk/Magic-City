import bpy
import bmesh
import json
import math

CAD_JSON = r"c:\Games\magic-city\Docs\Data\IronCore_CAD_Paths.json"
OUT_FBX = r"C:\Games\magic-city\Asset_Library\03_Exports\Roads\IronCore\IronCore_CleanStreets.fbx"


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


def finalize_bm(bm):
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


def add_strip(bm, p0, p1, width, z0, z1, mat_idx, lat_off=0.0):
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy)
    if length < 0.02:
        return
    ang = math.atan2(dy, dx)
    nx, ny = -math.sin(ang), math.cos(ang)
    cx = (x0 + x1) * 0.5 + nx * lat_off
    cy = (y0 + y1) * 0.5 + ny * lat_off
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    bmesh.ops.scale(bm, vec=(length, width, z1 - z0), verts=verts)
    ca, sa = math.cos(ang), math.sin(ang)
    for v in verts:
        vx, vy, vz = v.co.x, v.co.y, v.co.z + (z0 + z1) * 0.5
        v.co.x = cx + vx * ca - vy * sa
        v.co.y = cy + vx * sa + vy * ca
        v.co.z = vz
    for f in bm.faces:
        if all(v in verts for v in f.verts):
            f.material_index = mat_idx


def split_intervals(a0, a1, cuts):
    segs = [(a0, a1)]
    for c0, c1 in sorted(cuts):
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


def main():
    cad = json.load(open(CAD_JSON))
    clear_scene()
    mats = [
        make_mat("M_Street_Asphalt", (0.08, 0.085, 0.095, 1.0), 0.90),  # 0
        make_mat("M_Street_Sidewalk", (0.56, 0.56, 0.53, 1.0), 0.85),   # 1
        make_mat("M_Street_Yellow", (0.92, 0.70, 0.08, 1.0), 0.60),     # 2
        make_mat("M_Street_White", (0.94, 0.94, 0.94, 1.0), 0.60),      # 3
    ]

    def new_mesh(name):
        m = bpy.data.meshes.new(name)
        o = bpy.data.objects.new(name, m)
        bpy.context.collection.objects.link(o)
        for mt in mats:
            o.data.materials.append(mt)
        return o, bmesh.new()

    o_art, bm_art = new_mesh("SM_CleanStreets_Arterials")
    o_loc, bm_loc = new_mesh("SM_CleanStreets_LocalsAlleys")

    # Collect all surface roads (arterial_24m, local_16m, alley_8m)
    surface_roads = [r for r in cad["roads"] if r["class"] in ("arterial_24m", "local_16m", "alley_8m")]

    ew_roads = []  # constant X
    ns_roads = []  # constant Y
    for r in surface_roads:
        p0, p1 = r["points_xy"][0], r["points_xy"][1]
        hw = r["width_m"] * 0.5
        asph_hw = 9.0 if r["class"] == "arterial_24m" else (5.0 if r["class"] == "local_16m" else 4.0)
        if abs(p0[0] - p1[0]) < 0.1:
            ew_roads.append((r, p0[0], min(p0[1], p1[1]), max(p0[1], p1[1]), hw, asph_hw))
        else:
            ns_roads.append((r, p0[1], min(p0[0], p1[0]), max(p0[0], p1[0]), hw, asph_hw))

    def draw_crosswalk(bm, cx, cy, is_ew_approach, half_asph):
        # Yellow crosswalk bars across road width
        pos = -half_asph + 1.0
        while pos + 0.6 <= half_asph - 0.5:
            if is_ew_approach:
                add_strip(bm, (cx + pos, cy - 1.2), (cx + pos, cy + 1.2), 0.65, 0.15, 0.17, 2)
            else:
                add_strip(bm, (cx - 1.2, cy + pos), (cx + 1.2, cy + pos), 0.65, 0.15, 0.17, 2)
            pos += 1.4

    # 1. Process E-W Roads
    for r, xc, y0, y1, hw, asph_hw in ew_roads:
        bm = bm_art if r["class"] == "arterial_24m" else bm_loc
        # Find all N-S roads that touch or cross this E-W road
        cross_all = []       # cuts for centerlines/markings
        cuts_side_pos = []   # cuts for +X sidewalk (+lat) -> Y_unreal = -Y_cad!
        cuts_side_neg = []   # cuts for -X sidewalk (-lat)
        for rn, yc, xmin, xmax, nhw, nasph_hw in ns_roads:
            # Does N-S road intersect or T-meet this E-W road?
            if xmin - hw - 1.0 <= xc <= xmax + hw + 1.0 and y0 - nhw - 1.0 <= yc <= y1 + nhw + 1.0:
                cross_all.append((yc - nhw, yc + nhw))
                # If N-S road extends to +X side of xc (xmax > xc + 1.0), cut +X sidewalk
                if xmax > xc + 1.0:
                    cuts_side_pos.append((yc - nasph_hw, yc + nasph_hw))
                # If N-S road extends to -X side of xc (xmin < xc - 1.0), cut -X sidewalk
                if xmin < xc - 1.0:
                    cuts_side_neg.append((yc - nasph_hw, yc + nasph_hw))

        # Extend asphalt slightly if T-ending inside a N-S road's sidewalk
        ay0, ay1 = y0, y1
        for rn, yc, xmin, xmax, nhw, nasph_hw in ns_roads:
            if xmin - 1.0 <= xc <= xmax + 1.0:
                if abs(y0 - (yc + nhw)) < 1.5:
                    ay0 = yc + nasph_hw  # cut through main road's 3m sidewalk!
                    draw_crosswalk(bm, xc, - (yc + nhw + 1.5), True, asph_hw)
                if abs(y1 - (yc - nhw)) < 1.5:
                    ay1 = yc - nasph_hw
                    draw_crosswalk(bm, xc, - (yc - nhw - 1.5), True, asph_hw)

        # Continuous asphalt (Z=0.0..0.15m)
        add_strip(bm, (xc, -ay0), (xc, -ay1), asph_hw * 2.0, 0.0, 0.15, 0)

        # Lane markings ONLY between crossings
        for sy0, sy1 in split_intervals(ay0, ay1, cross_all):
            if sy1 - sy0 < 2.0:
                continue
            add_strip(bm, (xc, -sy0), (xc, -sy1), 0.18, 0.15, 0.165, 2, 0.22)
            add_strip(bm, (xc, -sy0), (xc, -sy1), 0.18, 0.15, 0.165, 2, -0.22)
            if r["class"] == "arterial_24m":
                # Stop lines at ends & dashed white lines
                for d_off in [4.5, -4.5]:
                    y_cur = sy0 + 3.0
                    while y_cur + 3.0 <= sy1 - 3.0:
                        add_strip(bm, (xc, -y_cur), (xc, -(y_cur + 3.0)), 0.15, 0.15, 0.165, 3, d_off)
                        y_cur += 7.0

        # Sidewalks (Z=0.0..0.20m) cut cleanly at BOTH 4-way crossings and T-junction mouths
        if hw > asph_hw:
            sw_w = hw - asph_hw
            sw_off = asph_hw + sw_w * 0.5
            # Note: in Blender with negated Y, +lat_off on (xc,-y0)->(xc,-y1) points toward +X!
            # Wait: let's check tangent of (xc, -y0)->(xc, -y1): dx=0, dy=-(y1-y0)<0 -> ang=-90deg -> nx=+1, ny=0 -> +X!
            for sy0, sy1 in split_intervals(y0, y1, cuts_side_pos):
                add_strip(bm, (xc, -sy0), (xc, -sy1), sw_w, 0.0, 0.20, 1, sw_off)
            for sy0, sy1 in split_intervals(y0, y1, cuts_side_neg):
                add_strip(bm, (xc, -sy0), (xc, -sy1), sw_w, 0.0, 0.20, 1, -sw_off)

    # 2. Process N-S Roads
    for r, yc, x0, x1, hw, asph_hw in ns_roads:
        bm = bm_art if r["class"] == "arterial_24m" else bm_loc
        cross_all = []
        cuts_side_pos = []  # +Y_cad -> -Y_blender
        cuts_side_neg = []  # -Y_cad -> +Y_blender
        for re, xc, ymin, ymax, ehw, easph_hw in ew_roads:
            if ymin - hw - 1.0 <= yc <= ymax + hw + 1.0 and x0 - ehw - 1.0 <= xc <= x1 + ehw + 1.0:
                cross_all.append((xc - ehw, xc + ehw))
                if ymax > yc + 1.0:
                    cuts_side_pos.append((xc - easph_hw, xc + easph_hw))
                if ymin < yc - 1.0:
                    cuts_side_neg.append((xc - easph_hw, xc + easph_hw))

        ax0, ax1 = x0, x1
        for re, xc, ymin, ymax, ehw, easph_hw in ew_roads:
            if ymin - 1.0 <= yc <= ymax + 1.0:
                if abs(x0 - (xc + ehw)) < 1.5:
                    ax0 = xc + easph_hw
                    draw_crosswalk(bm, xc + ehw + 1.5, -yc, False, asph_hw)
                if abs(x1 - (xc - ehw)) < 1.5:
                    ax1 = xc - easph_hw
                    draw_crosswalk(bm, xc - ehw - 1.5, -yc, False, asph_hw)

        add_strip(bm, (ax0, -yc), (ax1, -yc), asph_hw * 2.0, 0.0, 0.15, 0)

        for sx0, sx1 in split_intervals(ax0, ax1, cross_all):
            if sx1 - sx0 < 2.0:
                continue
            add_strip(bm, (sx0, -yc), (sx1, -yc), 0.18, 0.15, 0.165, 2, 0.22)
            add_strip(bm, (sx0, -yc), (sx1, -yc), 0.18, 0.15, 0.165, 2, -0.22)
            if r["class"] == "arterial_24m":
                for d_off in [4.5, -4.5]:
                    x_cur = sx0 + 3.0
                    while x_cur + 3.0 <= sx1 - 3.0:
                        add_strip(bm, (x_cur, -yc), (x_cur + 3.0, -yc), 0.15, 0.15, 0.165, 3, d_off)
                        x_cur += 7.0

        # For (x0, -yc)->(x1, -yc): dx>0, dy=0 -> ang=0 -> nx=0, ny=+1 (which is +Y_blender = -Y_cad!)
        if hw > asph_hw:
            sw_w = hw - asph_hw
            sw_off = asph_hw + sw_w * 0.5
            for sx0, sx1 in split_intervals(x0, x1, cuts_side_neg):
                add_strip(bm, (sx0, -yc), (sx1, -yc), sw_w, 0.0, 0.20, 1, sw_off)
            for sx0, sx1 in split_intervals(x0, x1, cuts_side_pos):
                add_strip(bm, (sx0, -yc), (sx1, -yc), sw_w, 0.0, 0.20, 1, -sw_off)

    # 3. 4-Way Arterial Crosswalks & Stop Lines
    for re, xc, ymin, ymax, ehw, easph_hw in ew_roads:
        if re["class"] != "arterial_24m":
            continue
        for rn, yc, xmin, xmax, nhw, nasph_hw in ns_roads:
            if rn["class"] != "arterial_24m":
                continue
            if xmin - 1.0 <= xc <= xmax + 1.0 and ymin - 1.0 <= yc <= ymax + 1.0:
                draw_crosswalk(bm_art, xc + 10.5, -yc, False, 9.0)
                draw_crosswalk(bm_art, xc - 10.5, -yc, False, 9.0)
                draw_crosswalk(bm_art, xc, -(yc + 10.5), True, 9.0)
                draw_crosswalk(bm_art, xc, -(yc - 10.5), True, 9.0)
                # White stop lines
                add_strip(bm_art, (xc + 12.2, -(yc - 9.0)), (xc + 12.2, -(yc - 0.3)), 0.4, 0.15, 0.165, 3)
                add_strip(bm_art, (xc - 12.2, -(yc + 0.3)), (xc - 12.2, -(yc + 9.0)), 0.4, 0.15, 0.165, 3)
                add_strip(bm_art, (xc + 0.3, -(yc + 12.2)), (xc + 9.0, -(yc + 12.2)), 0.4, 0.15, 0.165, 3)
                add_strip(bm_art, (xc - 9.0, -(yc - 12.2)), (xc - 0.3, -(yc - 12.2)), 0.4, 0.15, 0.165, 3)

    for o, bm in [(o_art, bm_art), (o_loc, bm_loc)]:
        finalize_bm(bm)
        bm.to_mesh(o.data)
        bm.free()

    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = 1.0
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.fbx(
        filepath=OUT_FBX,
        use_selection=True,
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Y',
        axis_up='Z',
        mesh_smooth_type='FACE',
        bake_space_transform=True
    )
    print(f"EXPORTED: {OUT_FBX}")


if __name__ == "__main__":
    main()
