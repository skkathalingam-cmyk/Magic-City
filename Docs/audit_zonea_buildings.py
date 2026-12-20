import bpy
import bmesh
import mathutils
import os
import json

SRC_DIR = r"C:\Games\magic-city\Asset_Library\01_Raw\Buildings\Zone_A_Financial"
OUT_JSON = r"C:\Games\magic-city\Docs\Reports\zonea_buildings_raw_audit.json"
os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)


def world_bbox(objs):
    mins = [1e18, 1e18, 1e18]
    maxs = [-1e18, -1e18, -1e18]
    found = False
    for o in objs:
        if o.type != 'MESH' or not o.data.vertices:
            continue
        found = True
        for c in o.bound_box:
            wc = o.matrix_world @ mathutils.Vector(c)
            for i in range(3):
                mins[i] = min(mins[i], wc[i])
                maxs[i] = max(maxs[i], wc[i])
    if not found:
        return [0, 0, 0], [0, 0, 0]
    return mins, maxs


def mesh_integrity(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.faces.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.verts.ensure_lookup_table()
    degen_faces = sum(1 for f in bm.faces if f.calc_area() < 1e-8)
    loose_verts = sum(1 for v in bm.verts if not v.link_edges)
    loose_edges = sum(1 for e in bm.edges if not e.link_faces)
    non_manifold = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    return degen_faces, loose_verts, loose_edges, non_manifold


def inspect_materials_and_textures():
    mats_info = []
    seen_imgs = {}
    alpha_mats = []
    for m in bpy.data.materials:
        is_alpha = False
        if m.blend_method if hasattr(m, "blend_method") else False:
            if m.blend_method != 'OPAQUE':
                is_alpha = True
        channels = set()
        if m.use_nodes and m.node_tree:
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED':
                    if n.inputs.get("Alpha") and (n.inputs["Alpha"].is_linked or n.inputs["Alpha"].default_value < 0.99):
                        is_alpha = True
                    if n.inputs.get("Transmission Weight") and n.inputs["Transmission Weight"].default_value > 0.05:
                        is_alpha = True
                if n.type == 'TEX_IMAGE' and n.image:
                    img = n.image
                    w, h = img.size[0], img.size[1]
                    ch = "Unknown"
                    for out in n.outputs:
                        for lnk in out.links:
                            if lnk.to_node.type == 'BSDF_PRINCIPLED':
                                ch = lnk.to_socket.name
                            elif lnk.to_node.type == 'NORMAL_MAP':
                                ch = "Normal"
                            elif lnk.to_node.type == 'SEPARATE_COLOR':
                                ch = "ORM/MetalRough"
                    channels.add(ch)
                    seen_imgs[img.name] = {
                        "name": img.name,
                        "width": w,
                        "height": h,
                        "channel": ch,
                        "mb_rgba_uncomp": round((w * h * 4) / (1024 * 1024), 2),
                    }
        if is_alpha or any(k in m.name.lower() for k in ("glass", "window", "trans", "alpha")):
            alpha_mats.append(m.name)
        mats_info.append({
            "name": m.name,
            "channels": sorted(channels),
            "alpha_or_glass": m.name in alpha_mats,
        })
    tex_list = sorted(seen_imgs.values(), key=lambda x: (-(x["width"] * x["height"]), x["name"]))
    total_vram_mb = round(sum(t["mb_rgba_uncomp"] for t in tex_list), 2)
    return mats_info, tex_list, alpha_mats, total_vram_mb


def is_likely_base(name, sz, mn, total_h):
    low = name.lower()
    if any(k in low for k in ("base", "plinth", "podium", "ground", "floor", "paving", "sidewalk", "slab", "platform", "pedestal", "plaza")):
        return True
    # Flat wide geometry at the bottom (thickness < 8% of total height and < 2.5m)
    if total_h > 5.0 and sz[2] < min(2.5, total_h * 0.08) and max(sz[0], sz[1]) > 8.0 and mn[2] < 1.5:
        return True
    return False


def audit_one(fname):
    path = os.path.join(SRC_DIR, fname)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)

    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    armatures = [o.name for o in bpy.data.objects if o.type == 'ARMATURE']
    actions = [a.name for a in bpy.data.actions]

    mn_all, mx_all = world_bbox(meshes)
    sz_all = [round(mx_all[i] - mn_all[i], 3) for i in range(3)]
    total_h = sz_all[2]

    total_verts = 0
    total_tris = 0
    total_degen = 0
    total_loose_v = 0
    total_loose_e = 0
    total_nonman = 0

    obj_rows = []
    base_objs = []
    body_objs = []

    for o in sorted(meshes, key=lambda x: x.name):
        nv = len(o.data.vertices)
        o.data.calc_loop_triangles()
        nt = len(o.data.loop_triangles)
        total_verts += nv
        total_tris += nt
        dg, lv, le, nm = mesh_integrity(o)
        total_degen += dg
        total_loose_v += lv
        total_loose_e += le
        total_nonman += nm
        omn, omx = world_bbox([o])
        osz = [round(omx[i] - omn[i], 3) for i in range(3)]
        bflag = is_likely_base(o.name, osz, omn, total_h)
        if bflag:
            base_objs.append(o)
        else:
            body_objs.append(o)
        obj_rows.append({
            "name": o.name,
            "verts": nv,
            "tris": nt,
            "size_xyz": osz,
            "min_xyz": [round(v, 3) for v in omn],
            "max_xyz": [round(v, 3) for v in omx],
            "is_base_candidate": bflag,
            "degen": dg,
            "loose_v": lv,
            "loose_e": le,
            "non_manifold": nm,
        })

    base_mn, base_mx = world_bbox(base_objs) if base_objs else ([0,0,0], [0,0,0])
    body_mn, body_mx = world_bbox(body_objs) if body_objs else (mn_all, mx_all)
    base_sz = [round(base_mx[i] - base_mn[i], 3) for i in range(3)] if base_objs else None
    body_sz = [round(body_mx[i] - body_mn[i], 3) for i in range(3)]

    mats_info, tex_list, alpha_mats, vram_mb = inspect_materials_and_textures()

    return {
        "file": fname,
        "size_mb": round(os.path.getsize(path) / (1024 * 1024), 2),
        "total_objects": len(bpy.data.objects),
        "mesh_count": len(meshes),
        "armatures": armatures,
        "animations": actions,
        "total_verts": total_verts,
        "total_tris": total_tris,
        "integrity": {
            "degen_faces": total_degen,
            "loose_verts": total_loose_v,
            "loose_edges": total_loose_e,
            "non_manifold_edges": total_nonman,
        },
        "bounds_total": {
            "min": [round(v, 3) for v in mn_all],
            "max": [round(v, 3) for v in mx_all],
            "size_xyz_m": sz_all,
            "footprint_m2": round(sz_all[0] * sz_all[1], 1),
        },
        "base_candidates": [o.name for o in base_objs],
        "base_size_xyz_m": base_sz,
        "base_top_z_m": round(base_mx[2], 3) if base_objs else None,
        "body_size_xyz_m": body_sz,
        "body_min_z_m": round(body_mn[2], 3),
        "material_count": len(mats_info),
        "alpha_or_glass_materials": alpha_mats,
        "texture_count": len(tex_list),
        "estimated_vram_uncompressed_mb": vram_mb,
        "textures": tex_list,
        "objects": obj_rows,
    }


def main():
    files = sorted(f for f in os.listdir(SRC_DIR) if f.lower().endswith(".glb"))
    results = []
    for f in files:
        print(f"AUDITING: {f}")
        results.append(audit_one(f))
    with open(OUT_JSON, "w", encoding="utf-8") as fp:
        json.dump(results, fp, indent=2)
    print(f"WROTE {OUT_JSON} ({len(results)} GLBs)")


if __name__ == "__main__":
    main()
