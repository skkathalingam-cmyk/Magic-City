# MAGIC CITY — Milestone 0 Asset Migration & Discovery Report

**Date:** 2026-12-05
**Source Master:** `C:\Users\Sakthi Bala S K\OneDrive\Music\Magic City Assests` *(preserved untouched)*
**Workspace Destination:** `c:\Games\magic-city\Asset_Library`

## 1. Migration Verification Summary
- **Total Files Discovered in Source:** 341
- **Total Files Copied to Workspace:** 341
- **Skipped (Already Exists):** 0
- **Failed:** 0
- **Total Size Verified:** 932,836,362 bytes (~889.63 MB) — 100% byte-for-byte count/size match.
- **Full File Manifest:** See [asset_inventory.csv](file:///c:/Games/magic-city/Docs/asset_inventory.csv).

## 2. Category Breakdown

| Category | Workspace Path | File Count | Size (MB) |
| :--- | :--- | ---: | ---: |
| **Characters (Meshes & Lookouts)** | `Asset_Library/Characters/` | 10 | ~16.12 |
| **Characters (Animations)** | `Asset_Library/Characters/Animations/` | 296 | ~247.59 |
| **Vehicles** | `Asset_Library/Vehicles/` | 26 | 319.86 |
| **Industry Prop** | `Asset_Library/Industry Prop/` | 2 | 59.00 |
| **Roads & Street Props** | `Asset_Library/Roads & Street Props/` | 4 | 57.82 |
| **Vegetation & Mountains** | `Asset_Library/Vegetation & Mountains/` | 3 | 189.24 |
| **TOTAL** | — | **341** | **889.63** |

## 3. Character Source Assets Discovered
- `Asset_Library/Characters/Marcus/Marcus.glb` (7,151,124 bytes) + `Marcus_Lookout.png`
- `Asset_Library/Characters/Val/Val.glb` (10,896,128 bytes) + `Val_Lookout.png`
- `Asset_Library/Characters/Maya/Maya.glb` (8,310,448 bytes) + `Maya_Lookout.png`
- `Asset_Library/Characters/Enzo/Enzo.glb` (10,095,128 bytes) + `Enzo_lookout.png`
- `Asset_Library/Characters/Enzo/Enzo_Security_Gaurd.glb` (5,426,928 bytes) + `Enzo_Security_Gaurd_lookout.png`

## 4. Animation Library Categories & Duplicates
- **Commons (161 `.fbx`):** Adventures (23), Gestures (16), Basic Shooter Pack (17), Lite Rifle Pack (15), Pistol_Handgun Locomotion Pack (21), Pro Rifle Pack (50), Rifle 8-Way Locomotion Pack (50), Slim Shooter Pack (8). *(Note: `Rifle 8-Way` and `Pro Rifle` / `Basic Shooter` contain overlapping locomotion filenames).*
- **Male (48 `.fbx`):** Driving (3), Drunk (13), Injured (21), Locomotions (11).
- **Women (48 `.fbx`):** Driving (3), Drunk (13), Injured (21), Locomotions (11).
- **Duplicate Filenames Found (Untouched in Source):** `Y Bot.fbx` (11×), `X Bot.fbx` (3×), `idle.fbx` (6×), `walking.fbx` (5×), `running.fbx` (2×), plus overlapping directional locomotion/shooter/injured/drunk filenames across packs.

## 5. Unresolved M2 Compatibility Questions (To Verify in Blender 5.2)
1. **Character Rig Status & Pose:** Do `Marcus.glb`, `Val.glb`, `Maya.glb`, `Enzo.glb`, and `Enzo_Security_Gaurd.glb` contain an existing armature or mesh-only geometry, and are they in A-pose, T-pose, or another pose?
2. **Animation Skeletons:** `Y Bot.fbx` and `X Bot.fbx` indicate Mixamo skeletons, but exact bone naming/hierarchy across all 16 animation subfolders must be verified in Blender 5.2 before Action assignment.
3. **Minimum Essential Animation Set (Marcus M2 Prototype):** To be selected from `Male/Locomotions`, `Male/Driving`, and `Commons/Shooting/Pistol_Handgun Locomotion Pack` + `Basic Shooter Pack` (e.g., Idle, Walk, Run, Sprint, Jump, Fall, Aim, Fire, Reload, Driving Idle/Steer).
