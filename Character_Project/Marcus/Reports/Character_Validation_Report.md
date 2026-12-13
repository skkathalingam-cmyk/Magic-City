# MAGIC CITY — M2 Character Validation Report (Marcus)

**Character:** Marcus "Crash" Callahan
**Date:** 2026-12-05
**Pipeline:** Meshy AI GLB → Blender 5.2.2 LTS → Mixamo Auto-Rig → Unreal Engine 5.8
**Status:** **PASSED — Ready for Unreal Engine 5.8 Integration**

---

## 1. Non-Destructive Source & Blender Checkpoints
- **Original Master (Untouched):** [Marcus.glb](file:///c:/Games/magic-city/Asset_Library/Characters/Marcus/Marcus.glb) (`7,151,124` bytes)
- **Preserved Backup:** [Character_Original.glb](file:///c:/Games/magic-city/Character_Project/Marcus/Source/Character_Original.glb) (`7,151,124` bytes)
- **Extracted Texture Backups (`2048×2048` PNG):**
  - [Image_0.png](file:///c:/Games/magic-city/Character_Project/Marcus/Source/Textures/Image_0.png) (`sRGB` → Base Color)
  - [Image_1.png](file:///c:/Games/magic-city/Character_Project/Marcus/Source/Textures/Image_1.png) (`Non-Color` → Metallic/Roughness/AO ORM)
  - [Image_2.png](file:///c:/Games/magic-city/Character_Project/Marcus/Source/Textures/Image_2.png) (`Non-Color` → Normal Map)
- **Blender Checkpoints:**
  - [Character_Rigging_Working.blend](file:///c:/Games/magic-city/Character_Project/Marcus/Blender/Character_Rigging_Working.blend) (Phase 1–3)
  - [Character_01_Rigged.blend](file:///c:/Games/magic-city/Character_Project/Marcus/Blender/Character_01_Rigged.blend) (Phase 5)
  - [Character_Animation_Final.blend](file:///c:/Games/magic-city/Character_Project/Marcus/Blender/Character_Animation_Final.blend) (Phase 6–9 + Preview Scene)

---

## 2. Mesh, Skeleton & Skinning Validation
- **Mesh Object:** `Marcus_Rigged.001` (`31,533` vertices, `50,170` triangles, `UVMap`, `Material_0`).
- **Armature:** `Marcus_Armature` (`41` Mixamo bones, root `mixamorig:Hips`, includes Thumb1–4 & Index1–4).
- **Skinning:** `ARMATURE` modifier bound to `Marcus_Armature`, `34` vertex groups, **`0` unweighted vertices**, max `6` weights per vertex.
- **Pose Mode Validation:** Verified joint rotations on arms, forearms, hands, spine, head, thighs, calves, and feet without mesh tearing or collapsing.

---

## 3. Validated Animation Actions (`41 / 41` Bones Matched)

| Source FBX | Blender Action | UE 5.8 Export FBX | Frames | FPS | Root Motion (`Hips` Delta) | Visual Status |
| :--- | :--- | :--- | :---: | :---: | :--- | :--- |
| `Idle.fbx` | `MC_Idle` | `Character_Idle.fbx` | 1 – 501 | 60 | In-Place (`0, 0, 0`) | Verified |
| `Walking.fbx` | `MC_Walk` | `Character_Walk.fbx` | 1 – 62 | 60 | Root Motion (`+179.21` fwd) | Verified |
| `Start Walking.fbx` | `MC_Start_Walk` | `Character_Start_Walk.fbx` | 1 – 177 | 60 | Root Motion (`+192.82` fwd) | Verified |
| `Walking Turn 180.fbx` | `MC_Walk_Turn_180` | `Character_Walk_Turn_180.fbx` | 1 – 61 | 60 | Root Motion (`-10.32` Z) | Verified |
| `Running.fbx` | `MC_Run` | `Character_Run.fbx` | 1 – 43 | 60 | Root Motion (`+322.86` fwd) | Verified |
| `Jumping.fbx` | `MC_Jump` | `Character_Jump.fbx` | 1 – 143 | 60 | In-Place (`0, 0, 0`) | Verified |
| `Driving.fbx` | `MC_Driving` | `Character_Driving.fbx` | 1 – 301 | 60 | In-Place (`0, 0, 0`) | Verified |

---

## 4. Unreal Engine 5.8 Export Artifacts

- **Base Skeletal Mesh (`Bake Animation = OFF`, Rest A-Pose):**
  - [Character_UE5_Base.fbx](file:///c:/Games/magic-city/Character_Project/Marcus/Unreal_Engine_5_8/Character_UE5_Base.fbx) (`10,119,388` bytes)
- **Individual Animation FBXs (`Armature only`, `Bake Animation = ON`, `Add Leaf Bones = OFF`):**
  - [Character_Idle.fbx](file:///c:/Games/magic-city/Character_Project/Marcus/Unreal_Engine_5_8/Animations/Character_Idle.fbx) (`1,467,596` bytes)
  - [Character_Walk.fbx](file:///c:/Games/magic-city/Character_Project/Marcus/Unreal_Engine_5_8/Animations/Character_Walk.fbx) (`434,300` bytes)
  - [Character_Start_Walk.fbx](file:///c:/Games/magic-city/Character_Project/Marcus/Unreal_Engine_5_8/Animations/Character_Start_Walk.fbx) (`727,228` bytes)
  - [Character_Walk_Turn_180.fbx](file:///c:/Games/magic-city/Character_Project/Marcus/Unreal_Engine_5_8/Animations/Character_Walk_Turn_180.fbx) (`432,620` bytes)
  - [Character_Run.fbx](file:///c:/Games/magic-city/Character_Project/Marcus/Unreal_Engine_5_8/Animations/Character_Run.fbx) (`385,484` bytes)
  - [Character_Jump.fbx](file:///c:/Games/magic-city/Character_Project/Marcus/Unreal_Engine_5_8/Animations/Character_Jump.fbx) (`646,332` bytes)
  - [Character_Driving.fbx](file:///c:/Games/magic-city/Character_Project/Marcus/Unreal_Engine_5_8/Animations/Character_Driving.fbx) (`998,140` bytes)

## 5. UE 5.8 Import Notes
1. Import `Character_UE5_Base.fbx` first as **Skeletal Mesh** (enable **Import Mesh**, **Import Materials/Textures**; if ORM `Image_1.png` needs channel splitting in UE5 Material Editor, connect `G` → Roughness and `B` → Metallic, `R` → AO).
2. Import all 7 FBXs in `Animations/` as **Animations** targeting the generated `Character_UE5_Base_Skeleton`.
3. For `Character_Walk`, `Character_Start_Walk`, `Character_Walk_Turn_180`, and `Character_Run`, enable **EnableRootMotion** (or **Force Root Lock** if driving movement purely from `UCharacterMovementComponent` velocity in C++).
