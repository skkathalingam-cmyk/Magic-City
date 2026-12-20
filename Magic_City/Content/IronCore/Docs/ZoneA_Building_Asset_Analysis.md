# Zone A Financial District — Building & Prop Asset Audit (Read-Only)

**Tool:** Blender 5.2 LTS (`--background`, `Docs/audit_zonea_buildings.py`)  
**Source Folder:** `C:\Games\magic-city\Asset_Library\01_Raw\Buildings\Zone_A_Financial\`  
**Status:** Read-only audit complete. **No assets imported, no map/JSON modified, no actors placed.**

---

## 1. Summary Table (All 10 GLBs)

All 10 GLBs are **single merged static meshes** (`1 object, 1 mesh, 1 baked PBR material, 3 textures`: BaseColor, Normal, ORM/MetalRough). None contain armatures, animations, loose vertices/edges, or alpha/translucent glass materials.

| # | File | Size (MB) | Verts | Tris | Textures (Res) | Raw VRAM (MB) | Native L×W×H (m) | Origin (min Z) | Degen / Non-Manifold | Target Zone A Parcel | Recommended Uniform Scale |
|---:|---|---:|---:|---:|---|---:|---|---|---:|---|---|
| 1 | `Apex Capital Tower.glb` | 7.45 | 20,252 | 30,180 | 3 × 2K | 48 | 0.737 × 0.652 × 1.899 | Center (`-0.952`) | 0 / 9,990 | `ZoneA_ApexCapital_Base` (127.65 × 115.65 m) | **~85×** → 63 × 55 × **161 m** |
| 2 | `Bull & Commerce Bronze Statue.glb` | 20.80 | 263,768 | **501,072** | **3 × 4K** | **192** | 1.000 × 1.000 × 0.562 | Bottom (`0.000`) | **526** / 26,092 | Central Plaza Fountain (`ZoneA_MainPlaza_Base`) | **~6×** → 6.0 × 6.0 × **3.4 m** *(plaza prop)* |
| 3 | `Exchange Plaza East & West.glb` | 13.44 | 89,432 | 133,294 | 3 × 2K | 48 | 1.168 × 1.167 × 1.901 | Center (`-0.952`) | 3 / 43,874 | `ZoneA_ExchangePlazaEast_Base` / MainPlaza flanks | **~60×** → 70 × 70 × **114 m** *(single merged mesh)* |
| 4 | `Federal Reserve & Vault Building.glb` | 23.70 | 326,645 | **497,084** | 3 × 2K | 48 | 1.900 × 1.900 × 1.098 | Center (`-0.551`) | 1 / 150,810 | `ZoneA_FederalReserve_Base` (127.65 × 50.65 m) | **~24×** → 46 × 46 × **26 m** |
| 5 | `First National Bank HQ.glb` | 9.85 | 136,521 | 251,670 | 3 × 2K | 48 | 1.000 × 0.985 × 0.976 | Bottom (`0.000`) | 74 / 20,930 | `ZoneA_Metropolis_FirstNat_Pair` (West bay, ~55 × 41 m) | **~40×** → 40 × 39 × **39 m** |
| 6 | `Metropolis Stock Exchange.glb` | 10.10 | 149,015 | 252,816 | 3 × 2K | 48 | 0.842 × 1.000 × 0.569 | Bottom (`0.000`) | 46 / 43,224 | `ZoneA_MainPlaza_Base` North Podium (48 × 92 m) | **~52×** → 44 × 52 × **30 m** |
| 7 | `Metropolis Trust Building.glb` | 15.31 | 136,930 | 217,238 | 3 × 2K | 48 | 1.673 × 1.446 × 1.899 | Center (`-0.952`) | 1 / 55,092 | `ZoneA_Metropolis_FirstNat_Pair` (East bay, ~55 × 41 m) | **~28×** → 47 × 40 × **53 m** |
| 8 | `Northwest Multi-Level Parking Garage.glb` | 17.98 | 245,419 | **362,332** | 3 × 2K | 48 | 1.899 × 1.318 × 0.700 | Center (`-0.350`) | 8 / 124,714 | `ZoneA_NW_ParkingGarage_Base` *(conflict check: current open parking lot occupies this parcel)* | **~32×** → 61 × 42 × **22 m** |
| 9 | `The Atrium Commercial Arcade.glb` | 17.29 | 197,786 | **316,510** | 3 × 2K | 48 | 1.894 × 1.899 × 0.724 | Center (`-0.365`) | 7 / 77,320 | `ZoneA_AtriumArcade_Base` (43.0 × 115.65 m) | **~21×** → 40 × 40 × **15 m** |
| 10 | `Vanguard Financial Center.glb` | 24.36 | 188,494 | **351,284** | **3 × 4K** | **192** | 0.686 × 0.427 × 1.000 | Bottom (`0.000`) | **339** / 25,122 | `ZoneA_VanguardFinancial_Base` (131.65 × 62.0 m) | **~110×** → 75 × 47 × **110 m** |

---

## 2. Performance & VRAM Summary

| Metric | Value (All 10 Placed) |
|---|---|
| Total Objects / Meshes | `10` |
| Total Vertices | **`1,756,422`** |
| Total Triangles | **`2,713,490` (~2.71M)** |
| Total Materials | **`10`** (1 per asset, all opaque baked PBR) |
| Total Textures | **`30`** (`24 × 2K` + `6 × 4K`) |
| Uncompressed RGBA VRAM | **`768 MB`** (~128–192 MB BC1/BC5/BC7 compressed in UE5) |
| Models > 250k Tris | **7 of 10** (Statue 501k, Fed Reserve 497k, Parking Garage 362k, Vanguard 351k, Atrium 317k, Stock Exchange 253k, First Nat 252k) |
| Models with 4K Textures | **2** (`Bull & Commerce Bronze Statue`, `Vanguard Financial Center`) |

### Recommended Optimization Plan Before Placing
1. **Enable Nanite** on all 9 building meshes (`Apex`, `Exchange Plaza`, `Fed Reserve`, `First Nat`, `Stock Exchange`, `Metropolis Trust`, `Parking Garage`, `Atrium`, `Vanguard`) so `2.71M` tris render efficiently with zero LOD authoring.
2. **Decimate & downsize `Bull & Commerce Bronze Statue.glb`**: 501k tris + 3 × 4K textures (192 MB raw) is excessively heavy for a plaza statue. Decimate in Blender to **~25k–50k tris** and downscale textures to **2K** (saves ~144 MB raw VRAM).
3. **Clean degenerate faces** (`Merge by Distance` + `Delete Loose`) in Blender prior to FBX export — especially on `Bull & Commerce` (526 degen), `Vanguard` (339), `First National` (74), and `Stock Exchange` (46).
4. **Collision**: Use **simple box/convex hulls** (or low-poly collision proxy meshes) instead of `CTF_UseComplexAsSimple` on 300k–500k tri baked buildings to avoid heavy physics/trace cost.
5. **Pivot Normalization**: Shift the 6 center-origin GLBs (`Apex`, `Exchange Plaza`, `Fed Reserve`, `Metropolis Trust`, `Parking Garage`, `Atrium`) so `min_Z = 0.0` (bottom-center pivot) before exporting FBXs.

---

## 3. Base Slab / Podium Structure & Z-Fighting Risk

- All 10 GLBs are **single fused meshes** (`meshes = 1`), meaning any built-in base plinth/sidewalk slab is **fused into the building geometry** (not a separate toggleable object).
- **Handling Recommendation**:
  - Do **NOT** leave fused base slabs coplanar with Zone A paving (`Z_top = 6.0 cm`).
  - During Blender prep, inspect each building's lowest `Z` faces; either **trim off thin flat ground slabs** so only the solid building body sits on our Zone A podiums (`Z_top = 45.0 cm`), **or sink the model by `1–3 cm` (`Z = 42–44 cm`)** so its base anchors solidly into the Zone A podium with zero floating and zero Z-fighting.

---

## 4. Proposed Placement Transforms (NOT Applied Yet)

| Asset | Target Parcel | Proposed Location `(X, Y, Z)` cm | Yaw | Uniform Scale | Note |
|---|---|---|---:|---:|---|
| `Metropolis Stock Exchange` | `MainPlaza` North Podium | `(38300, -41450, 45.0)` | `0°` | `5200` (52×) | Faces South toward central fountain |
| `Bull & Commerce Bronze Statue` | `MainPlaza` Fountain/Plaza | `(27000, -41450, 6.0)` | `0°` | `600` (6×) | Decimate to ~40k tris first |
| `Exchange Plaza East & West` | `MainPlaza` / `ExchangePlazaEast` | `(20218, -24483, 45.0)` | `0°` | `6000` (60×) | **Single merged mesh**; confirm split vs keep as pair |
| `The Atrium Commercial Arcade` | `ZoneA_AtriumArcade_Base` | `(26850, -24483, 45.0)` | `0°` | `2100` (21×) | Sits flush on podium |
| `Apex Capital Tower` | `ZoneA_ApexCapital_Base` | `(36383, -24483, 45.0)` | `0°` | `8500` (85×) | Hero tower (~161 m tall) |
| `Vanguard Financial Center` | `ZoneA_VanguardFinancial_Base` | `(22818, -15000, 45.0)` | `0°` | `11000` (110×) | Hero tower (~110 m tall) |
| `First National Bank HQ` | `ZoneA_Metropolis_FirstNat_Pair` (W) | `(19800, -8768, 45.0)` | `0°` | `4000` (40×) | West bay |
| `Metropolis Trust Building` | `ZoneA_Metropolis_FirstNat_Pair` (E) | `(25800, -8768, 45.0)` | `0°` | `2800` (28×) | East bay |
| `Federal Reserve & Vault` | `ZoneA_FederalReserve_Base` | `(36383, -8768, 45.0)` | `0°` | `2400` (24×) | Wide civic vault footprint |
| `NW Multi-Level Parking Garage` | `ZoneA_NW_ParkingGarage_Base` | **DECISION NEEDED** | — | `3200` (32×) | Currently occupied by `ZoneA_NewParkingLot` (open lot) |

---

## 5. Coverage / Gap List (Missing From This 10-GLB Pack)

1. **Bankers Row (`ZoneA_BankersRow_Base`, 265.3 × 49.3 m, 3 podium bays)**: No dedicated Bankers Row buildings in this pack — remains as clean podium bases for future assets.
2. **MainPlaza South L-Shaped Flank Towers (2 podiums) & Upper Flanking Buildings**: Partially covered only if `Exchange Plaza East & West` is split; otherwise remain podium bases.
3. **Subway Entrance Kiosks**: Already modeled as clean glass/metal kiosks inside `SM_ZoneA_MainPlaza_Base`.
4. **Decision Needed on Parking Parcel**: Confirm whether to **keep the open `ZoneA_NewParkingLot`** or **replace it with `Northwest Multi-Level Parking Garage.glb`** (or place the garage on a Bankers Row / vacant block).

---

*Raw JSON audit saved at `Docs/Reports/zonea_buildings_raw_audit.json`.*
