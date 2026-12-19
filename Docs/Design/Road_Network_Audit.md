# Iron Core Road Network Audit (`L_IronCore_Main`)

**Audit Mode:** Read-only (no level actors, meshes, or JSON files modified)  
**Level Audited:** `/Game/IronCore/Maps/L_IronCore_Main`  
**Audit Date:** 2026-12-19  
**CAD Sources Checked:**
- `Docs/Data/IronCore_CAD_Paths.json` (`47,760` bytes, SHA-256 `10d7031b8371`) == `Magic_City/Content/IronCore/Docs/IronCore_CAD_Paths.json` (byte-identical)
- `Docs/Data/IronCore_Master_Plots.json` (`25,250` bytes, SHA-256 `91b2e251e564`) == `Magic_City/Content/IronCore/Docs/IronCore_Master_Plots.json` (byte-identical)

---

## 1. Summary Count Table by Class

| Road / Transit Class | CAD JSON (`roads[]`) | Live `L_IronCore_Main` Corridors | Live Placed Actors | Status / Notes |
| --- | :---: | :---: | :---: | --- |
| **Grand Crossing Highway Approach** | 1 (`42 m`) | 1 (dual `48 m` West approach) | `6` (`RC_GrandCross_A/B_0..2`) | West approach only (`X = +5 m`, `Y = -950..-680 m`) |
| **Outer Perimeter Dual-Carriageway Boulevards** (`48 m` twin `24 m`) | 5 (`highway_42m` loop w/ SW & SE curves) | 4 rectilinear corridors | `102` (`RC_DualEW_0/1`: 52, `RC_DualNS_0/1`: 50) | Replaces old curved loop; **no SE curved boulevard** |
| **Internal Single `24 m` Arterials** | 11 (`arterial_24m`) | 9 active corridors | `125` (`RC_SingleEW_`: 60 straight, `RC_SingleNS_`: 65) | `Art_CommerceNorth` & `Art_EastChannel` folded into dual outer boulevards |
| **Local / Block-Divider Streets (`16 m`)** | 5 (`local_16m`) | 5 active corridors | `20` (`RC_Local_*`, 4 segs each) | All 5 connected via 8 `RC_24x16_*` junctions |
| **Service Alleys (`8 m`)** | 8 (`alley_8m`) | **0 (3D roads)** | `13` (`Alley_*` flat CAD guide strips only, `Z=5 cm`) | Not built as 3D asphalt/sidewalk meshes |
| **Rail / Transit Corridors** | 4 (`rail`, East `Y=180..750`) | **4 (East only)** | `2`× `Road3D_Mesh_RailCorridor` + `73` `Rail*` guide actors | **Old East rail still present**; **no West/NW rail or bridge** |
| **Total Road/Rail Corridors** | **34** | **19 road + 4 rail = 23** | **253 road + 2× `Road3D_` + 86 guide strips** | See Section 6 for master map mismatches |

**Placed Junctions & Props:**
- **Dual-Carriageway 4-Way Intersections (`RC_Clean_Dual4Way_*`)**: `4` (`SM_Dual_4Way_Clean`)
- **Dual-Carriageway T-Junctions (`RC_Clean_DualEW_T_*` + `RC_Clean_DualNS_T_*`)**: `18` (`SM_Dual_TJunc_Clean`)
- **Grand Crossing Dual-Arm T-Junction (`RC_Clean_GrandCross_T`)**: `1` (`SM_Dual_T_DualArm_Clean`)
- **Single `24 m × 24 m` 4-Way Intersections (`RC_IntCross_*`)**: `20` (`SM_Single_4Way_Clean`)
- **`24 m × 16 m` Local-to-Arterial Junctions (`RC_24x16_*`)**: `8` (`2` × `SM_24x16_4Way_Clean` + `6` × `SM_24x16_TJunc_Clean`)
- **Total Active Intersections**: **`51`**
- **U-Turn Signboards (`RC_UTurnSign_*`)**: **`55`** (`SM_UTurn_Signboard`, grounded at `Z = 15.16 cm` on bullnose medians)
- **Plots & Circular Pads**: **`48`** `Plot3D_*` + **`9`** `Pad3D_*` = **`57`**

**Legacy / Leftover / Broken Actors Check:**
| Pattern | Count in `L_IronCore_Main` | Status |
| --- | :---: | --- |
| `Elev` | `0` | Clean |
| `Bridge` | `0` | Clean |
| `Ramp` | `0` | Clean |
| `Pillar` | `0` | Clean |
| `Viaduct` | `0` | Clean |
| `Overpass` | `0` | Clean |
| `Hwy` | `0` | Clean |
| `Loop` | `0` | Clean |
| `Modular` | `0` | Clean |
| `RC_DualCorner` / `RC_DualEW_X` / `RC_DualNS_X` | `0` | Clean (replaced by `RC_Clean_*`) |
| **`Road3D_Mesh_RailCorridor` (DUPLICATE)** | **`2`** | **Legacy / Duplicate** — both at `(0,0,0)`, scale `(100,100,100)` (`StaticMeshActor_...1435538733` & `...1405805626`) |
| **`Alley_*` / `Rail_*` / `ZoneD_*` CAD guide strips** | `13` Alley + `73` Rail + `Metro`/`Station` strips | CAD reference strips (`Z = 5 cm`, thin flat cubes) |

---

## 2. Per-Corridor Table (Live `L_IronCore_Main`)

| Corridor Name / ID | Class | Orientation | Approx. Bounds (m) | Nominal Width / Placed Scale | Mesh / Asset Used | Placed Segments | Z Top (cm) | Status |
| --- | --- | --- | --- | --- | --- | :---: | :---: | --- |
| `GrandCrossing` (`RC_GrandCross_A/B`) | Highway-Dual | E–W | `X=+5`, `Y=-950..-680` | `48 m` (twin `24 m`, `scale=9.1576×7.777`) | `Plane_017_RoadAtlas_0` (twin, `Yaw=0/180`) | `6` | `15.16` sw / `6.0` asp | Complete (West approach) |
| `Commerce North` (`RC_DualEW_1`) | Arterial-Dual | E–W | `X=+680`, `Y=-680..+730` | `48 m` (`scale=9.1576`) | `Plane_017_RoadAtlas_0` (twin) | `26` | `15.16` / `6.0` | Complete |
| `Southpoint Blvd` (`RC_DualEW_0`) | Arterial-Dual | E–W | `X=-680`, `Y=-680..+730` | `48 m` (`scale=9.1576`) | `Plane_017_RoadAtlas_0` (twin) | `26` | `15.16` / `6.0` | Complete (rectilinear; no SE curve) |
| `West Perimeter` (`RC_DualNS_0`) | Arterial-Dual | N–S | `X=-680..+680`, `Y=-680` | `48 m` (`scale=9.1576`) | `Plane_017_RoadAtlas_0` (twin) | `24` | `15.16` / `6.0` | Complete |
| `East Waterfront` (`RC_DualNS_1`) | Arterial-Dual | N–S | `X=-680..+680`, `Y=+730` | `48 m` (`scale=9.1576`) | `Plane_017_RoadAtlas_0` (twin) | `26` | `15.16` / `6.0` | Complete (rectilinear; no SE curve) |
| `Exchange Blvd` (`RC_SingleEW_3`) | Arterial-Single | E–W | `X=+440`, `Y=-680..+730` | `24 m` (`scale=9.1576`) | `Plane_017` + `SM_Road24m_2Repeat` (short) | `15` | `15.16` / `6.0` | Complete |
| `Federal Way` (`RC_SingleEW_2`) | Arterial-Single | E–W | `X=+150`, `Y=-680..+730` | `24 m` (`scale=9.1576`) | `Plane_017` + `SM_Road24m_2Repeat` (short) | `17` | `15.16` / `6.0` | Complete |
| `42nd St / Midtown` (`RC_SingleEW_1`) | Arterial-Single | E–W | `X=-140`, `Y=-680..+730` | `24 m` (`scale=9.1576`) | `Plane_017` + `SM_Road24m_2Repeat` (short) | `15` | `15.16` / `6.0` | Complete |
| `Police Plaza / Justice` (`RC_SingleEW_0`) | Arterial-Single | E–W | `X=-430`, `Y=-680..+730` | `24 m` (`scale=9.1576`) | `Plane_017` + `SM_Road24m_2Repeat` (short) | `15` | `15.16` / `6.0` | Complete |
| `South Broadway` (`RC_SingleNS_0`) | Arterial-Single | N–S | `X=-680..+680`, `Y=-580` | `24 m` (`scale=9.1576`) | `Plane_017_RoadAtlas_0` | `13` | `15.16` / `6.0` | Complete |
| `42nd West Spine` (`RC_SingleNS_1`) | Arterial-Single | N–S | `X=-680..+680`, `Y=-315` | `24 m` (`scale=9.1576`) | `Plane_017_RoadAtlas_0` | `13` | `15.16` / `6.0` | Complete |
| `Broad Avenue` (`RC_SingleNS_2`) | Arterial-Single | N–S | `X=-680..+680`, `Y=-50` | `24 m` (`scale=9.1576`) | `Plane_017_RoadAtlas_0` | `13` | `15.16` / `6.0` | Complete |
| `Federal Way East` (`RC_SingleNS_3`) | Arterial-Single | N–S | `X=-680..+680`, `Y=+235` | `24 m` (`scale=9.1576`) | `Plane_017_RoadAtlas_0` | `13` | `15.16` / `6.0` | Complete |
| `East Local` (`RC_SingleNS_4`) | Arterial-Single | N–S | `X=-680..+680`, `Y=+520` | `24 m` (`scale=9.1576`) | `Plane_017_RoadAtlas_0` | `13` | `15.16` / `6.0` | Complete |
| `Local_BankersRow` | Local | N–S | `X=+159..+431`, `Y=-510` | `16 m` (`scale=6.1051×6.8611`) | `Plane_017_RoadAtlas_0` | `4` | `15.11` / `9.0` | Complete (2 T-juncs) |
| `Local_CivicPlazaWay` | Local | N–S | `X=-421..-149`, `Y=-410` | `16 m` (`scale=6.1051×6.8611`) | `Plane_017_RoadAtlas_0` | `4` | `15.11` / `9.0` | Complete (T + 4-way) |
| `Local_TimesBlvd` | Local | N–S | `X=-131..+141`, `Y=-410` | `16 m` (`scale=6.1051×6.8611`) | `Plane_017_RoadAtlas_0` | `4` | `15.11` / `9.0` | Complete (4-way + T) |
| `Local_SouthBroadwayD` | Local | N–S | `X=-421..-149`, `Y=+100` | `16 m` (`scale=6.1051×6.8611`) | `Plane_017_RoadAtlas_0` | `4` | `15.11` / `9.0` | Complete (T + 4-way) |
| `Local_TowerWay` | Local | N–S | `X=-131..+141`, `Y=+100` | `16 m` (`scale=6.1051×6.8611`) | `Plane_017_RoadAtlas_0` | `4` | `15.11` / `9.0` | Complete (4-way + T) |
| `Alley_*` (8 CAD alleys) | Alley | Mixed | Inside Zones A & D | `8 m` (CAD only) | Thin guide strips (`scale.z=0.02`) | `13` strips | `5.0` | **Not built in 3D** |
| `Road3D_Mesh_RailCorridor` (×2) | Rail | E–W | East sector (`Y=+180..+750`, `X=+260..+320`) | `6 m` × 4 tracks | Legacy merged mesh (duplicate) | `2` actors | `0.0` ref | **Legacy / Wrong side (East)** |

---

## 3. Intersection Inventory (`51` Active Junctions)

| Group | Count | Coordinates (m) | Type | Asset (`CleanJunctions_v4` / `v6`) | Markings & Props | Issues |
| --- | :---: | --- | --- | --- | --- | --- |
| `RC_Clean_Dual4Way_*` | `4` | `(-680,-680)`, `(-680,730)`, `(680,-680)`, `(680,730)` | Dual-Carriageway 4-Way | `SM_Dual_4Way_Clean` | Tiled asphalt, stop lines, Lanes 1–4 arrows (1=L, 2=S, 3=S/R, 4=S), bullnose medians + `16` U-Turn signs | None |
| `RC_Clean_DualEW_T_*` | `10` | `X ∈ {-680, 680}`, `Y ∈ {-580, -315, -50, 235, 520}` | Single-into-Dual T-Junction | `SM_Dual_TJunc_Clean` | Continuous asphalt mouth, Lanes 1–4 arrows, bullnose medians + `20` U-Turn signs | None |
| `RC_Clean_DualNS_T_*` | `8` | `X ∈ {-430, -140, 150, 440}`, `Y ∈ {-680, 730}` | Single-into-Dual T-Junction | `SM_Dual_TJunc_Clean` | Continuous asphalt mouth, Lanes 1–4 arrows, bullnose medians + `16` U-Turn signs | None |
| `RC_Clean_GrandCross_T` | `1` | `(5, -680)` | Dual-into-Dual T-Junction | `SM_Dual_T_DualArm_Clean` | Continuous asphalt, bullnose medians + `3` U-Turn signs | None |
| `RC_IntCross_*` | `20` | `X ∈ {-430, -140, 150, 440}` × `Y ∈ {-580, -315, -50, 235, 520}` | Single `24 m` 4-Way | `SM_Single_4Way_Clean` | Tiled asphalt, stop lines, S/L & S/R arrows, dashed guide lines | None |
| `RC_24x16_*` (4-Way) | `2` | `(-140, -410)`, `(-140, 100)` | `24 m × 16 m` 4-Way | `SM_24x16_4Way_Clean` (`v6`) | Rounded fillets, yellow centerlines, white dashes, crosswalks, stop lines, arrows | None |
| `RC_24x16_*` (T) | `6` | `(-430,-410)`, `(-430,100)`, `(150,-510)`, `(150,-410)`, `(150,100)`, `(440,-510)` | `24 m × 16 m` T-Junction | `SM_24x16_TJunc_Clean` (`v6`) | Rounded fillets, yellow centerlines, white dashes, crosswalks, stop lines, arrows | None |

---

## 4. Connectivity Topology Summary

- **Outer Dual-Carriageway Perimeter Ring (Rectilinear Rectangle)**:
  - `Commerce North` (`X=+680`) ↔ `East Waterfront` (`Y=+730`) ↔ `Southpoint Blvd` (`X=-680`) ↔ `West Perimeter` (`Y=-680`), joined by the `4` `RC_Clean_Dual4Way_*` corner junctions.
  - `Grand Crossing` West approach enters `West Perimeter` at `(5, -680)` via `RC_Clean_GrandCross_T`.
- **Internal `24 m` Arterial Grid (4 E–W × 5 N–S = 20 `RC_IntCross_*` nodes)**:
  - Every internal arterial connects end-to-end into the outer dual-carriageway ring via the `18` `RC_Clean_DualEW_T_*` and `RC_Clean_DualNS_T_*` junctions.
- **Internal `16 m` Local Streets (5 streets = 8 `RC_24x16_*` nodes)**:
  - `BankersRow` connects `Federal Way` (`+150`) ↔ `Exchange Blvd` (`+440`) at `Y=-510`.
  - `CivicPlazaWay` + `TimesBlvd` form a continuous spine `Police Plaza` (`-430`) ↔ `42nd St` (`-140`) ↔ `Federal Way` (`+150`) at `Y=-410`.
  - `SouthBroadwayD` + `TowerWay` form a continuous spine `Police Plaza` (`-430`) ↔ `42nd St` (`-140`) ↔ `Federal Way` (`+150`) at `Y=+100`.
- **Dead-Ends / Disconnected Roads**:
  - **0** dead-ending `24 m` or `16 m` streets.
  - **8** `8 m` service alleys exist only as CAD guide strips (`Z = 5 cm`), not 3D roads.

---

## 5. Comparison Against Latest Master Map (`media_1797662544476_980f723e.jpg`)

| Master Map Requirement | Current State in `L_IronCore_Main` & CAD JSON | Match? |
| --- | --- | :---: |
| **Zone C (Grand Central East Station / only rail terminus) relocated to West/NW (`A1–B2`)** | Still in **NE/East** (`Plot3D_ZoneC_GrandCentral_100x80` at `X=210..370, Y=20..200`) | **MISMATCH** |
| **Separate Railway Bridge on West curving north into Zone C** | Not present on West; only East `Road3D_Mesh_RailCorridor` (×2 duplicate) exists | **MISMATCH** |
| **Old NE Zone C replaced by vacant/dev plots `C-01`, `C-02`, `C-03`, `LOT C-04`, `C-7`, `C-8`, `D-9`, `D-0`** | `Vacant_C7` & `Vacant_D9` exist, **missing** `C-01`, `C-02`, `C-03`, `C-04`, `C-8`, `D-0` | **MISMATCH** |
| **No East/Northeast rail tracks** | `2`× duplicate `Road3D_Mesh_RailCorridor` + `73` `Rail*` guide strips still on East | **MISMATCH** |
| **No internal elevated bridges/ramps/pillars** | `0` `Elev`/`Bridge`/`Ramp`/`Pillar`/`Viaduct`/`Overpass` actors | **MATCH** |
| **SE East Waterfront curve & Metro Sub-Surface `50×50 m` alignment** | `Plot3D_ZoneD_D4_MetroPortal` exists at `(-285.5, 443.5)`, but `East Waterfront` (`Y=+730`) & `Southpoint Blvd` (`X=-680`) are **straight/rectilinear** (no SE curved boulevard) | **PARTIAL** |
