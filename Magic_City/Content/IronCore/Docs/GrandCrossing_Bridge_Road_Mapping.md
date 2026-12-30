# Grand Crossing Bridge & Road Mapping Report (Read-Only Audit)

**Date:** 2026-12-30  
**Scope:** Read-only inspection of `L_IronCore_Main` (`RC_GrandCross_*`) and `C:\Games\magic-city\Asset_Library\01_Raw\Roads\bridges\grand_crossing_bridge(without_roads).glb` in Blender 5.2.2 LTS. No assets imported or placed.

---

## 1. Current Unreal Approach (`L_IronCore_Main`)

| Actor | Bounds X (cm) | Bounds Y (cm) | Bounds Z (cm) | Yaw (°) | Scale `(X, Y, Z)` |
|---|---:|---:|---:|---:|---|
| `RC_GrandCross_A_0` | `[-1900.0, 500.0]` | `[-95000.0, -87303.48]` | `[6.0, 15.16]` | `0.0` | `(9.1576, 7.7771, 9.1576)` |
| `RC_GrandCross_A_1` | `[-1900.0, 500.0]` | `[-87303.48, -79606.97]` | `[6.0, 15.16]` | `0.0` | `(9.1576, 7.7771, 9.1576)` |
| `RC_GrandCross_A_2` | `[-1900.0, 500.0]` | `[-79606.97, -71910.45]` | `[6.0, 15.16]` | `0.0` | `(9.1576, 7.7771, 9.1576)` |
| `RC_GrandCross_B_0` | `[500.0, 2900.0]` | `[-95000.0, -87303.48]` | `[6.0, 15.16]` | `180.0` | `(9.1576, 7.7771, 9.1576)` |
| `RC_GrandCross_B_1` | `[500.0, 2900.0]` | `[-87303.48, -79606.97]` | `[6.0, 15.16]` | `180.0` | `(9.1576, 7.7771, 9.1576)` |
| `RC_GrandCross_B_2` | `[500.0, 2900.0]` | `[-79606.97, -71910.45]` | `[6.0, 15.16]` | `180.0` | `(9.1576, 7.7771, 9.1576)` |
| `RC_Clean_GrandCross_T` | `[-3410.48, 4410.48]` | `[-71910.48, -65599.98]` | `[6.0, 15.16]` | `90.0` | `(9.1576, 9.1576, 9.1576)` |
| `GroundPlane` | `[-120000.0, 120000.0]` | `[-120000.0, 120000.0]` | `[-110.0, -10.0]` | `0.0` | — |

### Approach Datum & Geometry Summary
- **Corridor Centerline X:** `+500.0 cm` (`+5.0 m`), total width **`48.0 m`** (`X ∈ [-1900.0, +2900.0] cm`).
  - Carriageway A (`Yaw = 0°`): `X ∈ [-1900.0, +500.0] cm` (`24.0 m` wide).
  - Carriageway B (`Yaw = 180°`): `X ∈ [+500.0, +2900.0] cm` (`24.0 m` wide).
- **Bridge Abutment / Start Endpoint:** **`Y = -95000.0 cm` (`-950.0 m`)** (west edge of `RC_GrandCross_A_0` and `RC_GrandCross_B_0`).
- **East T-Junction (`RC_Clean_GrandCross_T`):** Meets `A_2` / `B_2` flush at `Y = -71910.45 cm`.
- **Traced Surface Elevations (`trace_world` at `Y = -80000 cm`):**
  - Asphalt top (`X = -700`, `X = +1700`): **`Z = 6.0 cm`**
  - Sidewalk top (`X = -1850..-1750`, `+450`, `+550`, `+2750..+2850`): **`Z = 15.158 cm`**
  - `GroundPlane` top: **`Z = -10.0 cm`**
- **Open Bay Clearance West of `Y = -950.0 m`:** Zero non-ground actors in `X ∈ [-15000, +15000] cm, Y < -95000 cm`. `GroundPlane` extends to `Y = -120000.0 cm` (`-1200.0 m`), giving **`250.0 m`** of bay over `GroundPlane` (and open void beyond `Y = -1200.0 m`).

---

## 2. Blender 5.2.2 LTS Inspection: `grand_crossing_bridge(without_roads).glb`

### Overall Bounds & Orientation
- **Object Count:** `13` mesh objects (`Object_3` through `Object_15`)
- **Total Bounds (m):**
  - `X` (Span Length): `[-25.3066, 57.6875]` → **`82.9941 m`**
  - `Y` (Width): `[-16.8650, -13.6482]` → **`3.2168 m`** (center `Y = -15.2566 m`)
  - `Z` (Height): `[-0.0298, 4.4328]` → **`4.4626 m`**
- **Pivot / Origin:** Off-center! Span is shifted along `+X` (`X_center = +16.1905 m`) and `-Y` (`Y_center = -15.2566 m`), with pier bases at `Z = -0.0298 m` and deck top at `Z = +3.0167 m`. Needs origin normalization before Unreal import.

### Deck Surface Audit
| Mesh | Role | `Z` Range (m) | `Y_rel` Span (m) | UVs / Degenerate Faces |
|---|---|---:|---:|---|
| `Object_9` | Main flat deck slab + parapet bases + end portals | `2.8601 .. 4.4328` | `[-1.301, +1.301]` | 1 UV, `0` degen |
| `Object_14` | Sidewalk strips / raised inner curbs | `2.9756 .. 3.1584` | `±1.06 .. ±1.2735` | 1 UV, `0` degen |
| `Object_7`, `Object_8`, `Object_12`, `Object_13` | Outer barrier / rail trim | `3.0157 .. 3.1584` | `±1.24 .. ±1.27` | 1 UV, `0` degen |
| `Object_6`, `Object_10`, `Object_11` | Side railings & upper arch/bracing | `1.1012 .. 4.4328` | `±1.23 .. ±1.30` | 1 UV, `0` degen |
| `Object_3` | 6-span arch & pier support structure | `-0.0298 .. 4.4142` | `[-1.608, +1.608]` | 0 UVs, `0` degen |
| `Object_4`, `Object_5`, `Object_15` | Under-deck truss ribs | `0.4047 .. 2.8607` | `[-1.359, +1.359]` | 0–1 UV, `0` degen |

- **Deck Flatness & Divider:** `Object_9` top surface at `y_rel ∈ [-1.06, +1.06] m` is **completely flat at `Z = 3.0167 m`** with **no center median/divider strip** and **no baked roadway markings**.
- **Inner Clear Roadway Width:** **`2.12 m`** between `Object_14` inner sidewalk/curb edges (`y_rel = -1.06` to `+1.06 m`), or **`2.44 m`** between outer barrier faces (`y_rel = ±1.22 m`).
- **Materials:** `1` material (`Scene_-_Root`), `0` embedded image textures. `0` degenerate faces across all 13 meshes.

### Towers / Piers / Anchors
- **6 Pier/Arch Clusters** (`Object_3` + under-deck `Object_4/5/10/15`) along `X`:
  - `[-24.78, -17.72]`, `[-14.72, -1.53]`, `[+1.48, +14.69]`, `[+17.69, +30.91]`, `[+33.91, +47.10]`, `[+50.10, +57.16] m`
- **Pier Base Z:** `Z_min = -0.0298 m` (`3.0465 m` below deck top `Z = 3.0167 m`).
- **Overhead Arch Z:** `Z_max = 4.4328 m` (`1.4161 m` above deck top `Z = 3.0167 m`).

---

## 3. Uniform Scale Options & Aspect-Ratio Reality Check

| Option | Uniform Scale | Inner Roadway (`2.12 m`) | Outer Width (`3.2168 m`) | Span Length (`82.9941 m`) | Deck-to-Pier Drop (`3.0465 m`) | Overhead Arch (`1.4161 m`) | Fits `GroundPlane` (`250 m` bay)? |
|---|---:|---:|---:|---:|---:|---:|---|
| **A: Full Twin 48 m** | `22.6415×` | `48.00 m` | `72.83 m` | `1,879.1 m` | `68.98 m` | `32.06 m` | No (`1,629 m` past edge) |
| **B: Prompt Example (`19.16×`)** | `19.1600×` | `40.62 m` | `61.63 m` | `1,590.2 m` | `58.37 m` | `27.13 m` | No (`1,340 m` past edge) |
| **C: Single 24 m** | `11.3208×` | `24.00 m` | `36.42 m` | `939.6 m` | `34.49 m` | `16.03 m` | No (`690 m` past edge) |
| **D: Fit 250 m Bay (`3.01×`)** | `3.0123×` | `6.39 m` | `9.69 m` | `250.0 m` | `9.18 m` | `4.27 m` | Yes, but too narrow (`6.39 m`) |

> [!WARNING]
> **Critical Aspect-Ratio Finding:** Because `grand_crossing_bridge(without_roads).glb` has a `26:1` length-to-width ratio (`82.99 m × 3.22 m`), scaling it **uniformly** to carry a `48.0 m` twin carriageway (`22.64×`) makes the bridge **`1.88 km` long**, extending `1,629 m` beyond `GroundPlane` (`Y = -1200 m`). Conversely, scaling it to `250 m` long makes the roadway only `6.39 m` wide.

---

## 4. Recommended `road_complete` Mapping

### Recommended Strategy: **Option A (`22.6415×` Uniform Scale) — OR Two Parallel `11.3208×` Bridges Side-by-Side**
1. **If keeping ONE unified bridge (`22.6415×` uniform scale):**
   - **Road Pieces:** Twin parallel `Plane_017_RoadAtlas_0` strips at exact existing approach scale **`(9.1576, 7.7771, 9.1576)`** (`24.0 m` wide each = `48.0 m` total, matching `RC_GrandCross_A/B` 1:1 with zero seam/width step!).
   - **Alignment:**
     - Carriageway A strip center `X = -700.0 cm` (`X ∈ [-1900.0, +500.0] cm`), `Yaw = 0.0°`.
     - Carriageway B strip center `X = +1700.0 cm` (`X ∈ [+500.0, +2900.0] cm`), `Yaw = 180.0°`.
   - **Segment Count:** At `7.7771×` (`77.0652 m` per `Plane_017` segment), `1,879.1 m / 77.0652 m = 24.38` → **24 segments per carriageway** (`48` total, spanning `1,849.6 m`), or **25 segments** (`1,926.6 m`) if trimmed/extended at the west end.
   - **Z Alignment (Flat Level Crossing):** Place bridge mesh so its `Object_9` deck top (`3.0167 m × 22.6415 = +6830.26 cm` local) sits at **`Z = 5.9 cm`** (1 mm below `RC_GrandCross` asphalt `Z = 6.0 cm` to avoid Z-fighting), and place the `Plane_017` strips at **`Z = 6.0 cm`** (exact flush match with `RC_GrandCross_A_0/B_0` at `Y = -95000.0 cm`).
   - **Bay / GroundPlane Extension Required:** `GroundPlane` (or a water/bay plane) must extend west to `Y = -285000 cm` (`-2.85 km`) so the piers (`Z = -68.98 m` below deck) sit over bay water instead of void.

2. **Alternative (Cleaner Proportions if Bay is ~940 m): Twin Parallel `11.3208×` Bridges:**
   - Place two `11.3208×` bridges side-by-side (`X = -700 cm` and `X = +1700 cm`? Note outer width is `36.42 m`, so centerlines would need `≥ 36.5 m` spacing, creating a `12.5 m` gap between `A` and `B` — would require diverging `RC_GrandCross_A/B`). **Therefore, a single `22.6415×` bridge is cleaner if `1.88 km` span is acceptable, OR trimming the GLB span length in Blender to ~`500–700 m` (removing middle arch bays) while keeping `22.6415×` cross-section!**

### Blockers / Decisions Needed Before Phase 2
1. **Span Length (`1,879 m` at `22.6415×`) vs Bay Size (`250 m`):** Confirm whether to (a) keep the full `1,879 m` span and extend `GroundPlane`/bay water west, or (b) trim the bridge in Blender to fewer arch bays (e.g., `~626 m` = 2 bays) at `22.6415×` width.
2. **Elevation Profile:** Confirm whether the bridge deck stays flat at `Z = 6.0 cm` (flush with `RC_GrandCross_A_0/B_0`) or rises to an elevated deck (which would require approach ramps on `RC_GrandCross_A/B`).
3. **No-Placement Guarantee:** No assets were imported or placed; `L_IronCore_Main` is untouched.
