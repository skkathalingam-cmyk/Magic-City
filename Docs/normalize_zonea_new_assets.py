import bpy
import mathutils
import os

PARK_GLB = r"C:\Games\magic-city\Asset_Library\01_Raw\Roads\parking\new_parking_lot.glb"
PARK_OUT = r"C:\Games\magic-city\Asset_Library\03_Exports\Buildings\ZoneA\SM_ZoneA_NewParkingLot.fbx"

ROAD_GLB = r"C:\Games\magic-city\Asset_Library\01_Raw\Roads\private_roads\private_road_pack.glb"
ROAD_OUT_DIR = r"C:\Games\magic-city\Asset_Library\03_Exports\Roads\private_roads"

os.makedirs(os.path.dirname(PARK_OUT), exist_ok=True)
os.makedirs(ROAD_OUT_DIR, exist_ok=True)


def world_bbox(objs):
    mins = [1e9, 1e9, 1e9]
    maxs = [-1e9, -1e9, -1e9]
    for o in objs:
        if o.type != 'MESH':
            continue
        for c in o.bound_box:
            wc = o.matrix_world @ mathutils.Vector(c)
            for i in range(3):
                mins[i] = min(mins[i], wc[i])
                maxs[i] = max(maxs[i], wc[i])
    return mins, maxs


def export_parking_lot():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=PARK_GLB)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    # Unparent while keeping world transforms, delete empties
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes:
        o.select_set(True)
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    # Shift all meshes so bottom-center (asphalt Base_base_m_0 Z=-0.042, center XY) sits at origin (0,0,0)
    mn, mx = world_bbox(meshes)
    cx = (mn[0] + mx[0]) * 0.5
    cy = (mn[1] + mx[1]) * 0.5
    z_min = -0.0422  # Base_base_m_0 asphalt surface
    # Ensure nothing drops below z=0 except slight curb footing
    for o in meshes:
        o.location.x -= cx
        o.location.y -= cy
        o.location.z -= z_min
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes:
        o.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Join into one clean multi-material static mesh SM_ZoneA_NewParkingLot for crisp placement
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = "SM_ZoneA_NewParkingLot"
    joined.data.name = "SM_ZoneA_NewParkingLot"
    bpy.ops.object.select_all(action='DESELECT')
    joined.select_set(True)

    mn2, mx2 = world_bbox([joined])
    print(f"PARKING NORMALIZED: size={[round(mx2[i]-mn2[i],3) for i in range(3)]}, min={[round(v,3) for v in mn2]}, max={[round(v,3) for v in mx2]}, mats={len(joined.data.materials)}")

    bpy.ops.export_scene.fbx(
        filepath=PARK_OUT,
        use_selection=True,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Y',
        axis_up='Z',
        mesh_smooth_type='FACE',
        path_mode='COPY',
        embed_textures=True,
    )
    print(f"EXPORTED {PARK_OUT}")


def export_private_roads():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=ROAD_GLB)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes:
        o.select_set(True)
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    name_map = {
        "Object_8":  "SM_PrivRoad_LongStraight_A",
        "Object_10": "SM_PrivRoad_LongStraight_B",
        "Object_4":  "SM_PrivRoad_ShortStraight_A",
        "Object_6":  "SM_PrivRoad_ShortStraight_B",
        "Object_12": "SM_PrivRoad_Curve90_A",
        "Object_14": "SM_PrivRoad_Curve90_B",
    }

    for o in meshes:
        new_name = name_map.get(o.name, o.name)
        o.name = new_name
        o.data.name = new_name
        mn, mx = world_bbox([o])
        cx = (mn[0] + mx[0]) * 0.5
        cy = (mn[1] + mx[1]) * 0.5
        z_min = mn[2]
        # Shift vertices into local origin at bottom-center (0,0,0)
        shift = mathutils.Vector((-cx, -cy, -z_min))
        for v in o.data.vertices:
            v.co += shift
        o.location = (0.0, 0.0, 0.0)
        o.data.update()

        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        out_fbx = os.path.join(ROAD_OUT_DIR, f"{new_name}.fbx")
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
        sz = [round(mx[i] - mn[i], 4) for i in range(3)]
        print(f"EXPORTED {new_name}: native_size={sz} -> {out_fbx}")


export_parking_lot()
export_private_roads()
