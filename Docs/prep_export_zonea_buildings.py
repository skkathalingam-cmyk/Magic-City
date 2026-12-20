import bpy
import bmesh
import mathutils
import os
import json

SRC_DIR = r"C:\Games\magic-city\Asset_Library\01_Raw\Buildings\Zone_A_Financial"
OUT_DIR = r"C:\Games\magic-city\Asset_Library\03_Exports\Buildings\ZoneA"
os.makedirs(OUT_DIR, exist_ok=True)

SPECS = [
    ("Apex Capital Tower.glb",                 "SM_ZoneA_ApexCapitalTower",        85.0, False, False, False),
    ("Bull & Commerce Bronze Statue.glb",      "SM_ZoneA_BullStatue",               6.0, True,  True,  False),
    ("Exchange Plaza East & West.glb",         "SM_ZoneA_ExchangePlazaPair",       60.0, False, False, True),
    ("Federal Reserve & Vault Building.glb",   "SM_ZoneA_FederalReserve",          24.0, False, False, False),
    ("First National Bank HQ.glb",             "SM_ZoneA_FirstNationalBank",       40.0, False, False, False),
    ("Metropolis Stock Exchange.glb",          "SM_ZoneA_StockExchange",           52.0, False, False, False),
    ("Metropolis Trust Building.glb",          "SM_ZoneA_MetropolisTrust",         28.0, False, False, False),
    ("Northwest Multi-Level Parking Garage.glb","SM_ZoneA_NWParkingGarage",        32.0, False, False, False),
    ("The Atrium Commercial Arcade.glb",       "SM_ZoneA_AtriumArcade",            21.0, False, False, False),
    ("Vanguard Financial Center.glb",          "SM_ZoneA_VanguardFinancial",      110.0, False, True,  False),
]


def vert_bbox(obj):
    xs = [v.co.x for v in obj.data.vertices]
    ys = [v.co.y for v in obj.data.vertices]
    zs = [v.co.z for v in obj.data.vertices]
    return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


def center_bottom_pivot(obj):
    mn, mx = vert_bbox(obj)
    cx = (mn[0] + mx[0]) * 0.5
    cy = (mn[1] + mx[1]) * 0.5
    mz = mn[2]
    shift = mathutils.Vector((-cx, -cy, -mz))
    for v in obj.data.vertices:
        v.co += shift
    obj.location = (0.0, 0.0, 0.0)
    obj.data.update()


def downsize_images_to_2k():
    resized = 0
    for img in bpy.data.images:
        if img.size[0] > 2048 or img.size[1] > 2048:
            print(f"  DOWNSIZING IMAGE {img.name}: {img.size[0]}x{img.size[1]} -> 2048x2048")
            img.scale(2048, 2048)
            img.pack()
            resized += 1
    return resized


def export_obj(obj, out_name):
    obj.name = out_name
    obj.data.name = out_name
    center_bottom_pivot(obj)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    out_fbx = os.path.join(OUT_DIR, f"{out_name}.fbx")
    bpy.ops.export_scene.fbx(
        filepath=out_fbx,
        use_selection=True,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Y',
        axis_up='Z',
        mesh_smooth_type='FACE',
        path_mode='COPY',
        embed_textures=True,
    )
    mn, mx = vert_bbox(obj)
    obj.data.calc_loop_triangles()
    sz = [round(mx[i] - mn[i], 2) for i in range(3)]
    print(f"  EXPORTED {out_name}.fbx | size={sz} m | tris={len(obj.data.loop_triangles)}")
    return {"name": out_name, "fbx": out_fbx, "size_m": sz, "tris": len(obj.data.loop_triangles)}


def process_one(fname, out_name, scale, decimate_statue, downsize_2k, try_split):
    print(f"\n=== PROCESSING: {fname} (scale={scale}x) ===")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(SRC_DIR, fname))

    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes:
        o.select_set(True)
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    if len(meshes) > 1:
        bpy.context.view_layer.objects.active = meshes[0]
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active

    # Scale uniformly to real-world meters
    for v in obj.data.vertices:
        v.co *= scale
    obj.data.update()

    # Optional statue decimation (501k -> ~40k tris preserving UVs/silhouette)
    if decimate_statue:
        mod = obj.modifiers.new("DecimateStatue", 'DECIMATE')
        mod.ratio = 0.08
        mod.use_collapse_triangulate = True
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
        obj.data.calc_loop_triangles()
        print(f"  DECIMATED STATUE -> tris={len(obj.data.loop_triangles)}")

    # Optional 4K -> 2K texture resize
    if downsize_2k:
        downsize_images_to_2k()

    # Recalc outward normals
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')

    # Non-destructive Separate by Loose Parts test for Exchange Plaza East & West
    if try_split:
        total_v = len(obj.data.vertices)
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.mesh.separate(type='LOOSE')
        parts = [o for o in bpy.data.objects if o.type == 'MESH']
        major = [o for o in parts if len(o.data.vertices) > total_v * 0.10]
        print(f"  LOOSE PARTS TEST: total_parts={len(parts)}, major_shells(>10% verts)={len(major)}")
        if len(major) == 2:
            # Sort East/West by center X
            major.sort(key=lambda o: (vert_bbox(o)[0][0] + vert_bbox(o)[1][0]) * 0.5)
            # Re-join minor debris into nearest? No, export clean 2 major shells
            r1 = export_obj(major[0], "SM_ZoneA_ExchangePlazaWest")
            r2 = export_obj(major[1], "SM_ZoneA_ExchangePlazaEast")
            return {"split_succeeded": True, "exports": [r1, r2]}
        else:
            # Re-join all back into single fused pair mesh (non-destructive!)
            bpy.ops.object.select_all(action='DESELECT')
            for o in parts:
                o.select_set(True)
            bpy.context.view_layer.objects.active = parts[0]
            if len(parts) > 1:
                bpy.ops.object.join()
            obj = bpy.context.view_layer.objects.active
            print(f"  KEPT AS SINGLE FUSED MESH ({out_name})")
            return {"split_succeeded": False, "exports": [export_obj(obj, out_name)]}

    return {"split_succeeded": False, "exports": [export_obj(obj, out_name)]}


def main():
    report = []
    for spec in SPECS:
        report.append(process_one(*spec))
    rep_path = r"C:\Games\magic-city\Docs\Reports\zonea_prep_export_report.json"
    with open(rep_path, "w", encoding="utf-8") as fp:
        json.dump(report, fp, indent=2)
    print(f"\nDONE! Saved report to {rep_path}")


if __name__ == "__main__":
    main()
