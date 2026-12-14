import bpy
import bmesh
import math
import os

MOD_ROADS_GLB = r"C:\Games\magic-city\Asset_Library\Roads & Street Props\modular-bridge\modular_roads.glb"
OUT_FBX = r"C:\Games\magic-city\Asset_Library\Roads & Street Props\IronCore_BridgeAssembled.fbx"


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


def add_box(bm, x0, x1, y0, y1, z0, z1, mat_idx):
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    bmesh.ops.scale(bm, vec=(x1 - x0, y1 - y0, z1 - z0), verts=verts)
    bmesh.ops.translate(bm, vec=((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5), verts=verts)
    for f in bm.faces:
        if all(v in verts for v in f.verts):
            f.material_index = mat_idx


def add_sloped_box(bm, x0, x1, y0, y1, z_start_bot, z_start_top, z_end_bot, z_end_top, mat_idx):
    v000 = bm.verts.new((x0, y0, z_start_bot))
    v010 = bm.verts.new((x0, y1, z_start_bot))
    v011 = bm.verts.new((x0, y1, z_start_top))
    v001 = bm.verts.new((x0, y0, z_start_top))

    v100 = bm.verts.new((x1, y0, z_end_bot))
    v110 = bm.verts.new((x1, y1, z_end_bot))
    v111 = bm.verts.new((x1, y1, z_end_top))
    v101 = bm.verts.new((x1, y0, z_end_top))

    faces = [
        bm.faces.new((v001, v011, v111, v101)),  # top
        bm.faces.new((v000, v100, v110, v010)),  # bottom
        bm.faces.new((v000, v001, v101, v100)),  # side y0
        bm.faces.new((v010, v110, v111, v011)),  # side y1
        bm.faces.new((v000, v010, v011, v001)),  # cap x0
        bm.faces.new((v100, v101, v111, v110)),  # cap x1
    ]
    for f in faces:
        f.material_index = mat_idx


def add_y_pillar(bm, cx, cy, z_ground, z_deck_bottom, mat_idx):
    """Clean Y-shaped concrete bridge pier anchored at z_ground up to z_deck_bottom."""
    mid_z = z_ground + (z_deck_bottom - z_ground) * 0.65
    # Base footing + central column
    add_box(bm, cx - 2.0, cx + 2.0, cy - 2.2, cy + 2.2, z_ground, z_ground + 0.5, mat_idx)
    add_box(bm, cx - 1.2, cx + 1.2, cy - 1.5, cy + 1.5, z_ground + 0.5, mid_z, mat_idx)
    # Crosshead cap beam supporting the 42m dual carriageway
    add_box(bm, cx - 1.4, cx + 1.4, cy - 16.0, cy + 16.0, z_deck_bottom - 1.1, z_deck_bottom, mat_idx)
    # Two angled Y-arms (approximated cleanly with stepped/sloped boxes)
    add_box(bm, cx - 1.1, cx + 1.1, cy - 11.0, cy - 1.0, mid_z - 0.3, z_deck_bottom - 1.0, mat_idx)
    add_box(bm, cx - 1.1, cx + 1.1, cy + 1.0, cy + 11.0, mid_z - 0.3, z_deck_bottom - 1.0, mat_idx)


def main():
    clear_scene()
    mats = [
        make_mat("M_Bridge_Asphalt", (0.09, 0.095, 0.105, 1.0), 0.9),   # 0
        make_mat("M_Bridge_Concrete", (0.55, 0.55, 0.54, 1.0), 0.85),    # 1
        make_mat("M_Bridge_Yellow", (0.92, 0.70, 0.08, 1.0), 0.6),       # 2
        make_mat("M_Bridge_White", (0.94, 0.94, 0.94, 1.0), 0.6),        # 3
    ]

    def new_mesh(name):
        m = bpy.data.meshes.new(name)
        o = bpy.data.objects.new(name, m)
        bpy.context.collection.objects.link(o)
        for mt in mats:
            o.data.materials.append(mt)
        return o, bmesh.new()

    # 1. SM_Bridge_Straight_42m (40m long x 42m wide, deck top Z=7.0m, grounded pillars Z=0.15m)
    o_str, bm_str = new_mesh("SM_Bridge_Straight_42m")
    # Deck concrete underside (5.8m..6.85m) + Asphalt top (6.85m..7.0m)
    add_box(bm_str, -20.0, 20.0, -21.0, 21.0, 5.80, 6.85, 1)
    add_box(bm_str, -20.0, 20.0, -20.2, 20.2, 6.85, 7.00, 0)
    # Center 2m concrete median + outer barriers ONLY (no interior guardrails!)
    add_box(bm_str, -20.0, 20.0, -0.8, 0.8, 7.00, 7.65, 1)
    add_box(bm_str, -20.0, 20.0, -21.0, -20.2, 7.00, 7.90, 1)
    add_box(bm_str, -20.0, 20.0, 20.2, 21.0, 7.00, 7.90, 1)
    # Double yellow lines along median & dashed white lane lines
    add_box(bm_str, -20.0, 20.0, -1.25, -1.0, 7.00, 7.02, 2)
    add_box(bm_str, -20.0, 20.0, 1.0, 1.25, 7.00, 7.02, 2)
    for oy in [-14.0, -7.5, 7.5, 14.0]:
        x = -18.0
        while x + 3.0 <= 18.0:
            add_box(bm_str, x, x + 3.0, oy - 0.1, oy + 0.1, 7.00, 7.02, 3)
            x += 6.0
    # Grounded Y-pillar at center X=0 (Z=0.15m to Z=5.80m)
    add_y_pillar(bm_str, 0.0, 0.0, 0.15, 5.80, 1)
    finalize_bm(bm_str)
    bm_str.to_mesh(o_str.data)
    bm_str.free()

    # 2. SM_Bridge_Ramp_Approach (120m long x 42m wide, smooth slope Z=0.15m at X=-60m -> Z=7.0m at X=+60m)
    o_rmp, bm_rmp = new_mesh("SM_Bridge_Ramp_Approach")
    segs = 12
    for i in range(segs):
        t0, t1 = i / segs, (i + 1) / segs
        x0, x1 = -60.0 + 120.0 * t0, -60.0 + 120.0 * t1
        z0 = 0.15 + (7.00 - 0.15) * t0
        z1 = 0.15 + (7.00 - 0.15) * t1
        # Concrete base (clamped to ground Z=0.0 on low end)
        add_sloped_box(bm_rmp, x0, x1, -21.0, 21.0, max(0.0, z0 - 1.2), z0 - 0.15, max(0.0, z1 - 1.2), z1 - 0.15, 1)
        # Asphalt surface
        add_sloped_box(bm_rmp, x0, x1, -20.2, 20.2, z0 - 0.15, z0, z1 - 0.15, z1, 0)
        # Center median + outer barriers
        add_sloped_box(bm_rmp, x0, x1, -0.8, 0.8, z0, z0 + 0.65, z1, z1 + 0.65, 1)
        add_sloped_box(bm_rmp, x0, x1, -21.0, -20.2, z0, z0 + 0.90, z1, z1 + 0.90, 1)
        add_sloped_box(bm_rmp, x0, x1, 20.2, 21.0, z0, z0 + 0.90, z1, z1 + 0.90, 1)
        # Double yellow lines
        add_sloped_box(bm_rmp, x0, x1, -1.25, -1.0, z0, z0 + 0.02, z1, z1 + 0.02, 2)
        add_sloped_box(bm_rmp, x0, x1, 1.0, 1.25, z0, z0 + 0.02, z1, z1 + 0.02, 2)
    # Support pillars on elevated half of ramp (X=+20m and X=+50m)
    add_y_pillar(bm_rmp, 20.0, 0.0, 0.15, 4.72 - 1.2, 1)
    add_y_pillar(bm_rmp, 50.0, 0.0, 0.15, 6.43 - 1.2, 1)
    finalize_bm(bm_rmp)
    bm_rmp.to_mesh(o_rmp.data)
    bm_rmp.free()

    # 3. SM_Bridge_Curve_R90 (Smooth 90-deg R=200m elevated 42m deck with Y-pillars, Z=7.0m)
    o_crv, bm_crv = new_mesh("SM_Bridge_Curve_R90")
    r_c = 200.0
    c_segs = 18
    for i in range(c_segs):
        a0 = (math.pi * 0.5) * (i / c_segs)
        a1 = (math.pi * 0.5) * ((i + 1) / c_segs)
        for r_in, r_out, zb, zt, mi in [
            (r_c - 21.0, r_c + 21.0, 5.80, 6.85, 1),
            (r_c - 20.2, r_c + 20.2, 6.85, 7.00, 0),
            (r_c - 0.8, r_c + 0.8, 7.00, 7.65, 1),
            (r_c - 21.0, r_c - 20.2, 7.00, 7.90, 1),
            (r_c + 20.2, r_c + 21.0, 7.00, 7.90, 1),
        ]:
            # Negate Y so FBX export preserves +Y_unreal
            p00b = bm_crv.verts.new((r_in * math.cos(a0), -r_in * math.sin(a0), zb))
            p01b = bm_crv.verts.new((r_out * math.cos(a0), -r_out * math.sin(a0), zb))
            p11b = bm_crv.verts.new((r_out * math.cos(a1), -r_out * math.sin(a1), zb))
            p10b = bm_crv.verts.new((r_in * math.cos(a1), -r_in * math.sin(a1), zb))
            p00t = bm_crv.verts.new((r_in * math.cos(a0), -r_in * math.sin(a0), zt))
            p01t = bm_crv.verts.new((r_out * math.cos(a0), -r_out * math.sin(a0), zt))
            p11t = bm_crv.verts.new((r_out * math.cos(a1), -r_out * math.sin(a1), zt))
            p10t = bm_crv.verts.new((r_in * math.cos(a1), -r_in * math.sin(a1), zt))
            for f in [
                bm_crv.faces.new((p00t, p01t, p11t, p10t)),
                bm_crv.faces.new((p00b, p10b, p11b, p01b)),
                bm_crv.faces.new((p00b, p00t, p10t, p10b)),
                bm_crv.faces.new((p01b, p11b, p11t, p01t)),
                bm_crv.faces.new((p00b, p01b, p01t, p00t)),
                bm_crv.faces.new((p10b, p10t, p11t, p11b)),
            ]:
                f.material_index = mi
    finalize_bm(bm_crv)
    bm_crv.to_mesh(o_crv.data)
    bm_crv.free()

    # 4. SM_Bridge_Interchange (42m x 42m elevated junction deck + Y-pillar at Z=7.0m)
    o_int, bm_int = new_mesh("SM_Bridge_Interchange")
    add_box(bm_int, -21.0, 21.0, -21.0, 21.0, 5.80, 6.85, 1)
    add_box(bm_int, -21.0, 21.0, -21.0, 21.0, 6.85, 7.00, 0)
    add_y_pillar(bm_int, 0.0, 0.0, 0.15, 5.80, 1)
    finalize_bm(bm_int)
    bm_int.to_mesh(o_int.data)
    bm_int.free()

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
