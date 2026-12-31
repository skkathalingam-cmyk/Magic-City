# Marcus Player Vehicle Asset Audit & UE 5.8 Feasibility Report

**Date:** 2026-12-31  
**Target File:** `C:\Games\magic-city\Asset_Library\01_Raw\Vehicles\Player\Marcus\marcus.glb` (`16,620,660` bytes)  
**Folder Contents:** Only `marcus.glb` (no reference/lookout image present).  
**Identity Confirmation:** Confirmed — `marcus.glb` is Marcus's **player vehicle** (classic convertible roadster), NOT the character Marcus Callahan.  
**Recommended UE Asset Name:** `SK_MarcusCar` (rigged SkeletalMesh for Chaos Vehicles) / `SM_MarcusCar` (static fallback).

---

## Phase 1: Read-Only Blender 5.2.2 LTS Inspection

### 1. Geometry & Hierarchy
- **Total Objects:** `45` (`7` Empty hierarchy nodes + `38` Mesh objects)
- **Armatures / Animations:** `0` Armatures, `0` Animation Actions
- **Total Polycount:** `121,006` vertices, `184,258` triangles
- **Hierarchy:** `Sketchfab_model -> root -> GLTF_SceneRootNode -> HUB_LF_3 -> WHEEL_LF_2 -> TYRE_LF_1 -> Object203.002_0` (all `38` meshes sit flat under `Object203.002_0`; the `LF` node names are export relics).
- **Wheel Separation:** **NO (Merged)** — All 4 wheels are combined into 5 symmetric multi-wheel meshes (`Object_7` `tires_mat`, `Object_8` `EXT_hubcaps`, `Object_9` `rimsblur`, `Object_10` `EXT_RIMS`, `Object_11` `EXT_rim_plastic`). Must be split into 4 separate `FL/FR/RL/RR` wheel groups in Blender before UE import.
- **Body Structure:** Split by material (`Object_43` `EXT_paint`, `Object_39` `chrome_mat`, `Object_21` `underbody`, `Object_22` `EXT_GRILLE`, `Object_28` `EXT_rubber`, `Object_37` `hedlights_ON`, `Object_41` `EXT_headlight_glass`, `Object_38` `INT_windshield`, `Object_40` `exhausts_stock`, plus interior seats, dashboard, gauges, steering wheel, and seatbelts). No hinged door/hood/trunk rigs.

### 2. Dimensions, Wheels & Orientation (Native vs `1.30×` Normalized)
| Metric | Native (`1.0×`) | Recommended (`1.30×` Uniform) | Notes |
|---|---:|---:|---|
| **Length (`Y` local → UE `+X`)** | `3.3461 m` | **`4.350 m`** | Front = `-Y`, Rear = `+Y` |
| **Width (`X` local → UE `±Y`)** | `1.5420 m` | **`2.005 m`** | Symmetric `±0.7710 m` native |
| **Height (`+Z` up)** | `1.1996 m` | **`1.559 m`** | Ground `Z_min = -0.0023 m` native |
| **Wheelbase** | `2.0203 m` | **`2.626 m`** | Front `Y = -1.1073 m`, Rear `Y = +0.9130 m` |
| **Track Width (Front / Rear)** | `1.1897 m` / `1.1670 m` | **`1.547 m` / `1.517 m`** | `FL/FR` at `X = ±0.5949 m`, `RL/RR` at `X = ±0.5835 m` |
| **Tire Radius / Diameter** | `0.2941 m` / `0.5881 m` | **`0.382 m` / `0.765 m`** | Tire width `0.1559 m` → `0.203 m` |

- **Recommended Normalization:** Rotate `-90°` around Z so car front (`-Y`) faces **UE `+X` forward** (`+Z` up, `+Y` right), scale uniformly **`1.30×`**, set ground contact `Z_min = 0.0`, and center XY at the wheelbase/track midpoint.

### 3. Materials & Textures
- **Material Slots:** `38` materials, `34` packed embedded textures (`Image_0`..`Image_33`, `4×4` up to `1024×1024`).
- **ORM Packing:** `FLAT_TOP_FABRIC_MAT`, `INT_carpet_mat`, `INT_dashboard`, `INT_dashpanel`, `INT_LEATHER_mat`, and `tires_mat` use glTF ORM (`G = Roughness`, `B = Metallic`) + separate Normal maps (`Non-Color`). In UE 5.8, set `CompressionSettings = Masks` (`sRGB = False`) on ORM textures and wire `G -> Roughness`, `B -> Metallic` (no external image splitting needed).
- **Key Vehicle Slots:**
  - Paint / Exterior: `EXT_paint`, `chrome_mat`, `EXT_rubber`, `EXT_GRILLE`, `underbody`, `exhausts_stock`, `EXT_badges`, `EXT_badges_plate`
  - Glass / Mirrors: `INT_windshield`, `EXT_headlight_glass`, `mirrors_mat`, `plastic_reflective`
  - Lights / Emissive: `hedlights_ON` (`Object_37`, front), `INT_lights` (`Object_20`)
  - Tires / Rims: `tires_mat`, `EXT_RIMS`, `EXT_hubcaps`, `EXT_rim_plastic` (`rimsblur` should be hidden/removed for static/Chaos spinning wheels)

### 4. Mesh Integrity & Go/No-Go
- **Degenerate Faces:** `14` total (`Object_12`: 4, `Object_25`: 1, `Object_28`: 3, `Object_36`: 4, `Object_44`: 2); `0` on tires/paint/chrome.
- **UVs:** `1–4` UV layers on all `38` meshes (`0` missing UVs).
- **Non-Manifold Edges:** High count across interior/chrome kitbash parts (normal for Sketchfab multi-part exports; clean degenerate faces & recalc normals before export).
- **Go / No-Go:** **CONDITIONAL GO** — Proceed to UE 5.8 import *after* Blender prep (`1.30×` uniform scale, `+X` forward normalization, splitting `Object_7/8/10/11` into 4 wheel bones + `Root` bone for `SK_MarcusCar`, removing `rimsblur` (`Object_9`) and the 14 degenerate faces).

---

## Phase 2: UE 5.8 Import Feasibility Assessment

| Feature | Feasible | Prerequisites from Model | Risks / Limitations in UE 5.8 | Recommended Next Step |
|---|---|---|---|---|
| **(a) Collision & Rigid Bodies** | **Yes** (after wheel split) | Split `Object_7/8/10/11` into 4 separate wheel groups + chassis `Root` bone (`SK_MarcusCar`) | Chaos Vehicles requires a `PhysicsAsset` with 1 convex/box hull on `Root` (raised above ground clearance) and 4 sphere/cylinder wheel bodies | Build `Root` + 4 wheel bones in Blender; create `PA_MarcusCar` with 1 chassis convex/box + 4 wheel physics shapes |
| **(b) Gravity** | **Yes** | Standard `PhysicsAsset` + `SimulatePhysics = true` on root body | None (uses standard UE world gravity `-980 cm/s²`) | Enable physics simulation on `SK_MarcusCar` root in `ChaosWheeledVehiclePawn` |
| **(c) Tire Friction** | **Yes** (after wheel split) | Separate 4 wheel bones, exact scaled wheel radius (`38.2 cm`) and width (`20.3 cm`) | Merged wheels in raw GLB cannot spin or grip independently | Split wheels in Blender; configure `ChaosVehicleWheel` BP (`WheelRadius = 38.2`, `WheelWidth = 20.3`, `FrictionForceMultiplier`) |
| **(d) Spring Suspension** | **Yes** (after wheel split) | Wheel bone pivots centered at `(FL/FR/RL/RR)` axles, wheelbase `262.6 cm`, track `154.7/151.7 cm` | Off-center wheel pivots cause wobble; `SuspensionMaxRaise/Drop` must fit wheel-well clearance | Set each wheel bone origin to exact bounding-box center of its tire/rim island in Blender |
| **(e) Restitution** | **Yes** | Standard `UPhysicalMaterial` assigned to `PA_MarcusCar` chassis & tires | High restitution on tires causes jittery bouncing on curbs | Assign low-restitution `PM_CarTire` (`Restitution ≈ 0.05`) and `PM_CarChassis` (`Restitution ≈ 0.15`) |
| **(f) Soft Body Deformation** | **No** (not native in Chaos Vehicles) | Single/material-split body (`EXT_paint`/`chrome_mat`) with no pre-fractured panels or morph targets | UE 5.8 `ChaosWheeledVehicleMovementComponent` does **not** deform skeletal meshes on impact. Options: (1) **Morph targets / blendshapes** (low-medium effort, reliable), (2) **Chaos Destruction Geometry Collection** for detachable bumpers/hoods (medium-high effort), (3) **Chaos Deformable** (experimental/high CPU cost) | Skip real-time soft-body for M5; if denting is needed later, author 2–4 front/rear/side **Morph Targets** in Blender on `EXT_paint`/`chrome_mat` driven by `OnComponentHit` impulse |
| **(i) PBR Materials** | **Yes** | `34` packed textures + ORM-packed roughness/metallic + normal maps | `EXT_paint` has no texture (uses solid color/clearcoat); `INT_windshield` & `EXT_headlight_glass` need translucent material setup | Set ORM textures to `Masks` (`sRGB=False`), wire `G=Roughness, B=Metallic`; use `ClearCoat` shader for `EXT_paint` and `Translucent` for glass |
| **(ii) Fog & Lighting** | **Partial** (Fog = scene, Lights = per-car) | `hedlights_ON` (`Object_37`) and `EXT_headlight_glass` (`Object_41`) support emissive headlights; rear taillight lens in `EXT_headlight_glass` | Fog is scene-level (`ExponentialHeightFog`), not per-car. Raw GLB has no UE light components | Add 2 `SpotLightComponent`s (headlights) + `Emissive` parameter on `hedlights_ON` and brake-light material instance on `BP_MarcusCar` |
| **(iii) Motion Blur** | **Yes** | Movable `SkeletalMeshComponent` writes velocity automatically | Spinning wheels at high RPM can smear if wheel-blur mesh (`Object_9` `rimsblur`) is left visible | Remove `Object_9` (`rimsblur`), enable `Project Settings -> Rendering -> Motion Blur`, let UE per-object velocity blur `SK_MarcusCar` |

---

## Recommended Next Step (Awaiting User Approval)
1. In Blender 5.2 LTS: Clean the 14 degenerate faces, remove `Object_9` (`rimsblur`), split `Object_7/8/10/11` into `FL/FR/RL/RR`, scale uniformly **`1.30×`**, orient **`+X` forward / `+Z` up**, rig with `Root` + `Wheel_FL/FR/RL/RR` bones, and export `SK_MarcusCar.fbx` to `Asset_Library/03_Exports/Vehicles/Player/Marcus/`.
2. Import into `/Game/IronCore/Vehicles/Player/Marcus/SK_MarcusCar`, configure ORM/ClearCoat/Glass/Emissive materials, `PA_MarcusCar`, and `BP_MarcusCar` (`ChaosWheeledVehiclePawn`).
