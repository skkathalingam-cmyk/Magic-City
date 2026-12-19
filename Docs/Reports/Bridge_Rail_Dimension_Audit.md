# Bridge & Rail Assets — Blender Dimension Audit

**Audit Mode:** Read-only (no level actors, meshes, or CAD JSONs modified; nothing imported into Unreal)  
**Tool:** Blender 5.2.2 LTS (metric, `+Z` up)  
**Source Folder:** `C:\Games\magic-city\Asset_Library\01_Raw\Roads\`  
**Audit Date:** 2026-12-19

---

## 1. Summary Table

| Asset File | Meshes | Total Size `L × W × H` (m) | Bounds `min` → `max` (m) | Origin / Pivot | Anim / Armatures |
| --- | :---: | --- | --- | --- | --- |
| `bridges\grand_crossing_bridge(without_roads).glb` | 13 | `82.994 × 3.217 × 4.463` | `(-25.31,-16.87,-0.03)` → `(57.69,-13.65,4.43)` | Off-center (`-25.31,-16.87,-0.03`) | None |
| `bridges\grand_railway_bridge(without_tracks).glb` | 8 | `2025.822 × 90.115 × 228.691` | `(-693.67,-46.75,12.18)` → `(1332.16,43.36,240.87)` | Near center (`0.62,-1.03,178.94`) | None |
| `rail_props\railroad_tracks_pack.glb` | 5 | `19.011 × 123.640 × 0.304` | `(-6.06,-40.00,-0.07)` → `(12.95,83.64,0.23)` | `(0, 0, 0)` (bottom-rail level) | None |
| `rail_props\old_railway_pack.glb` | 10 | `22.292 × 25.581 × 0.534` | `(-11.31,-11.17,-0.19)` → `(10.98,14.41,0.34)` | Per-object off-center | None |
| `rail_props\road_barrier_animated.glb` | 4 | `0.836 × 12.289 × 3.853` | `(-0.44,-12.07,-1.00)` → `(0.39,0.22,2.85)` | Stand bases at `Z=0`; pole at `Z=0.883` | `pole\|poleAction` (`0–205` fr), 0 armatures |
| `rail_props\railway_barrier.glb` | 3 | `1.902 × 3.392 × 5.674` | `(-0.95,-1.00,-1.00)` → `(0.95,2.39,4.67)` | `(0, 0, 0)` (includes leftover `Icosphere`) | 0 actions, 1 armature |
| `rail_props\rail_closed_model.glb` | 1 | `1.134 × 6.221 × 4.148` | `(-0.58,-3.11,0.00)` → `(0.55,3.11,4.15)` | `(0, 0, 0)` (bottom-center) | None |

---

## 2. Detailed Notes & Specifics

### A. `grand_crossing_bridge(without_roads).glb`
- **Orientation**: Length along local **`X`** (`82.994 m`), Width along **`Y`** (`3.217 m` outer), Up along **`Z`** (`4.463 m`).
- **Structure**: 13 mesh objects (`Object_3`–`Object_15`), straight span only (no approach curves).
- **Roadway Deck**: Inner deck objects (`Object_7`/`Object_8`/`Object_12`/`Object_13`/`Object_14`) span **`2.505–2.547 m`** wide at **`Z = 3.016–3.158 m`** (top surface `~3.158 m` above origin).
- **Scale Warning**: Exported at ~**`1/19`th** of highway scale.
- **Mapping to Grand Crossing (`X = +5, Y = -950..-680`)**:
  - To fit our **twin `24 m` = `48 m`** roadway side-by-side without non-uniform stretching: uniform scale **`19.16×`** (`48.0 / 2.505`).
  - At `19.16×`: inner deck width = **`48.0 m`**, outer structure width = **`61.6 m`**, span length = **`1,590 m`** (spans across Central Bay starting west of `Y = -680`).
  - Rotate `Yaw = 90°` so local `X` (length) aligns with Unreal **`Y`**.
  - Offset `Z` so deck surface (`3.158 * 19.16 = 60.51 m`) matches the `6.0 cm` asphalt plane (i.e. bridge actor `Z ≈ -60.45 m`, or re-center pivot in Blender to deck top center before importing).

### B. `grand_railway_bridge(without_tracks).glb`
- **Orientation**: Length along local **`X`** (`2,025.822 m`), Width along **`Y`** (`90.115 m` outer), Up along **`Z`** (`228.691 m`).
- **Structure**: 8 mesh objects (`Object_8`, `11`, `14`, `17`, `20`, `23`, `26`, `29`), straight span only (no curves).
- **Deck Surface**: `Object_26` is a flat deck plane at **`Z = 235.702 m`**, width **`70.671 m`**, length **`2,025.819 m`**.
- **Scale Warning**: Exported ~**`7.4×` oversized** (over 2 km long).
- **Mapping to West Rail Approach → Zone C (`A1–B2`)**:
  - Uniform scale **`0.135×`** yields: length **`273.5 m`**, flat rail-bed deck width **`9.54 m`** (supports **2 parallel tracks** at `~4.0 m` center-to-center spacing), outer truss width **`12.17 m`**.
  - Rotate `Yaw = 90°` (local `X` → Unreal `Y`), align deck `Z` (`235.702 * 0.135 = 31.82 m`) to the city rail bed height, then transition via curved `railroad_tracks_pack` turnouts heading north into Zone C (`A1–B2`).

### C. `railroad_tracks_pack.glb`
- **5 mesh objects**, **origin at `(0, 0, 0)`**, ballast bottom `Z = -0.071 m`, rail top `Z = +0.234 m`.
- `Object_2` + `Object_3`: Straight track + ballast, **`123.64 m` long**, **`1.697 m` rail gauge**, **`2.422 m` ballast width**.
- `Object_4` + `Object_5` + `Object_6`: Curved/switch turnout pieces, **`30.91 m` long**, **`1.697 m` rail gauge**.

### D. `old_railway_pack.glb`
- **10 mesh objects**, `~25.5 m` modular straight/switch segments with sleepers & ballast (`Cube_0`–`Cube.009_0`), rail/ballast top `Z = 0.235–0.344 m`.

### E. Barriers / Gates
- **`road_barrier_animated.glb`**: 4 objects (`left stand`, `right stand`, `pole`, `sign`), `12.29 m` arm span, **animated** (`pole|poleAction`, frames `0–205`), no armature.
- **`railway_barrier.glb`**: 3 objects (contains leftover `Icosphere` to strip before import), `1` armature, `0` actions.
- **`rail_closed_model.glb`**: Single static mesh (`1.134 × 6.221 × 4.148 m`), clean bottom-center origin `(0, 0, 0)`.

---

## 3. Next Steps (Awaiting Approval)
No level actors, CAD JSONs, or Unreal assets have been modified. Upon approval:
1. Normalize pivots (deck-top-center) and strip `railway_barrier`'s leftover `Icosphere` in Blender.
2. Confirm whether to uniform-scale `grand_crossing_bridge` to `19.16×` (`1,590 m` bay span) and `grand_railway_bridge` to `0.135×` (`273.5 m` span, `9.54 m` twin-track deck).
3. Proceed with Zone C relocation (`A1–B2`), East rail cleanup, and CAD JSON updates.
