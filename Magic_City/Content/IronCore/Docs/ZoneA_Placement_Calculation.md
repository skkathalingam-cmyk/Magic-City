# Zone A Financial District — Measurement & Placement Calculation Audit (Read-Only)

**Status:** Read-only measurement complete. **No assets imported, no actors placed/modified, no JSON/CAD changed.**

---

## Reference Elevations (`SceneTools.trace_world` Live Level)
| Surface | Measured `Z_top` (cm) |
|---|---:|
| Main Road Sidewalks (South / North / West / East) | **`6.0000`** |
| Zone A Private Roads (`PR2_H1`, `PR2_H2`, `PR2_V_Park`) | **`6.0000`** |
| `ZoneA_NewParkingLot` Asphalt Center | **`6.0026`** |
| `ZoneA_MainPlaza_Base` Paving | **`6.0000`** |
| `ZoneA_MainPlaza_Base` / Zone A Podium Tops | **`45.0000`** (`+39 cm` above plaza paving) |

---

## Table A — In-Game Zone A Block-Out Actors (`L_IronCore_Main`)

| Actor Label / ID | StaticMesh Asset | Center XY (m) | Footprint L × W (m) | Loc Z (cm) | Trace `Z_top` (cm) | Yaw | Scale | Mapped Zone A Parcel |
|---|---|---|---:|---:|---:|---:|---|---|
| `...1548158041` | `SM_ZA_SM_ZoneA_MainPlaza_Base` | `(295.0, -414.5)` | `265.30 × 174.30` | `-9.16` | `6.0` (pav) / `45.0` (pod) / `112.0` (fountain) | `0°` | `100×` | `ZoneA_MainPlaza_Base` |
| `...1548498042` | `SM_ZA_SM_ZoneA_Podium_Block_C` | `(295.0, -543.0)` | `265.30 × 49.30` | `-9.16` | `45.0` (pod) | `0°` | `100×` | `ZoneA_BankersRow_Base` (3 bays) |
| `...1548514043` | `SM_ZA_SM_ZoneA_Podium_Block_A` | `(202.18, -244.83)` | `79.65 × 115.65` | `-9.16` | `45.0` (pod) | `0°` | `100×` | `ZoneA_ExchangePlazaEast_Base` |
| `...1548537044` | `SM_ZA_SM_ZoneA_Podium_Block_A` | `(268.50, -244.83)` | `79.65 × 115.65` | `-9.16` | `45.0` (pod) | `0°` | `100×` | `ZoneA_AtriumArcade_Base` |
| `...1548597045` | `SM_ZA_SM_ZoneA_Courtyard_U` | `(363.83, -244.83)` | `127.65 × 115.65` | `-9.16` | `6.0` (ctyd) / `45.0` (wings) | `0°` | `100×` | `ZoneA_ApexCapital_Base` |
| `...1548643046` | `SM_ZA_SM_ZoneA_Courtyard_Square` | `(228.18, -150.0)` | `131.65 × 62.00` | `-9.16` | `40.0` (planter) / `45.0` (wings) | `0°` | `100×` | `ZoneA_VanguardFinancial_Base` |
| `...1548730048` | `SM_ZA_SM_ZoneA_Podium_Pair` | `(228.18, -87.68)` | `131.65 × 50.65` | `-9.16` | `6.0` (gap) / `45.0` (bays) | `0°` | `100×` | `ZoneA_Metropolis_FirstNat_Pair` |
| `...1548749049` | `SM_ZA_SM_ZoneA_Podium_Block_B` | `(363.83, -87.68)` | `127.65 × 50.65` | `-9.16` | `45.0` (pod) | `0°` | `100×` | `ZoneA_FederalReserve_Base` |
| `...1208628754` | `SM_ZoneA_NewParkingLot_Clean` | `(364.05, -150.0)` | `127.71 × 61.22` | `6.00` | `6.0026` | `180°` | `100×` | `ZoneA_NW_ParkingGarage_Base` *(keep intact)* |
| `...2075596331` | `Cube` (Underlay Apron) | `(363.83, -150.0)` | `127.64 × 61.98` | `-7.16` | `6.0026` | `0°` | `127.6×62×0.2` | Parking perimeter underlay |
| `...2075930332` | `Cube` (Gate Threshold) | `(300.09, -150.0)` | `0.62 × 24.00` | `-6.44` | `6.06` | `0°` | `0.6×24×0.2` | Parking gate threshold |

---

## Table B — GLB Base vs Building Body (`Asset_Library/01_Raw/Buildings/Zone_A_Financial/`)

All 10 GLBs are **single fused meshes** (`meshes = 1`, `mats = 1`, `tex = 3`), so any included base slab is **fused into the building mesh** (not a separate toggleable object).

| # | GLB File | Total Native L × W × H (m) | Origin `min Z` | Degen Faces | Tris | Textures | Base Slab Separate? |
|---:|---|---|---:|---:|---:|---|---|
| 1 | `Apex Capital Tower.glb` | `0.737 × 0.652 × 1.899` | `-0.952` (center) | `0` | `30,180` | `3 × 2K` | Fused |
| 2 | `Bull & Commerce Bronze Statue.glb` | `1.000 × 1.000 × 0.562` | `0.000` (bottom) | `526` | `501,072` *(decimated to `40,085`)* | `3 × 4K` *(→ `2K`)* | Fused plinth |
| 3 | `Exchange Plaza East & West.glb` | `1.168 × 1.167 × 1.901` | `-0.952` (center) | `3` | `133,294` | `3 × 2K` | Fused *(893 loose micro-parts; cannot split cleanly)* |
| 4 | `Federal Reserve & Vault Building.glb` | `1.900 × 1.900 × 1.098` | `-0.551` (center) | `1` | `497,084` | `3 × 2K` | Fused |
| 5 | `First National Bank HQ.glb` | `1.000 × 0.985 × 0.976` | `0.000` (bottom) | `74` | `251,670` | `3 × 2K` | Fused |
| 6 | `Metropolis Stock Exchange.glb` | `0.842 × 1.000 × 0.569` | `0.000` (bottom) | `46` | `252,816` | `3 × 2K` | Fused |
| 7 | `Metropolis Trust Building.glb` | `1.673 × 1.446 × 1.899` | `-0.952` (center) | `1` | `217,238` | `3 × 2K` | Fused |
| 8 | `Northwest Multi-Level Parking Garage.glb` | `1.899 × 1.318 × 0.700` | `-0.350` (center) | `8` | `362,332` | `3 × 2K` | Fused |
| 9 | `The Atrium Commercial Arcade.glb` | `1.894 × 1.899 × 0.724` | `-0.365` (center) | `7` | `316,510` | `3 × 2K` | Fused |
| 10 | `Vanguard Financial Center.glb` | `0.686 × 0.427 × 1.000` | `0.000` (bottom) | `339` | `351,284` | `3 × 4K` *(→ `2K`)* | Fused |

---

## Table C — Placement Calculation (Proposed — NOT Applied)

All target podium tops are **`Z_top = 45.0 cm`** (`44.5 cm` anchors the building `5 mm` into the podium to prevent floating/Z-fighting). Plaza paving is **`Z_top = 6.0 cm`**.

| Asset | Target Parcel (Size m) | Proposed Scale | Final Size L × W × H (m) | Proposed `(X, Y, Z)` cm | Yaw | Base Handling | Notes / Flags |
|---|---|---:|---|---|---:|---|---|
| `Apex Capital Tower` | `ZoneA_ApexCapital_Base` (`127.7 × 115.7`) | `85×` | `62.7 × 55.4 × 161.5` | `(36383, -24483, 44.5)` | `0°` | Anchor `-0.5 cm` | Clean fit inside Courtyard U |
| `Bull & Commerce Bronze Statue` | `MainPlaza` fountain area | `6×` | `6.0 × 6.0 × 3.4` | `(26800, -41450, 6.0)` | `0°` | Keep fused plinth | Decimated `40k` tris, `2K` |
| `Exchange Plaza East & West` | `ZoneA_ExchangePlazaEast_Base` (`79.7 × 115.7`) | `60×` | `70.1 × 70.0 × 114.0` | `(20218, -24483, 44.5)` | `0°` | Anchor `-0.5 cm` | Single fused pair mesh |
| `Federal Reserve & Vault` | `ZoneA_FederalReserve_Base` (`127.7 × 50.7`) | `24×` | `45.6 × 45.6 × 26.4` | `(36383, -8768, 44.5)` | `0°` | Anchor `-0.5 cm` | Clean fit inside `50.7 m` depth |
| `First National Bank HQ` | `Metropolis_FirstNat_Pair` W (`~55 × 41`) | `40×` | `40.0 × 39.4 × 39.0` | `(19800, -8768, 44.5)` | `0°` | Anchor `-0.5 cm` | Clean fit inside West bay |
| `Metropolis Stock Exchange` | `MainPlaza` North Podium (`48 × 92`) | `52×` | `43.8 × 52.0 × 29.6` | `(38300, -41450, 44.5)` | `0°` | Anchor `-0.5 cm` | Faces South toward fountain |
| `Metropolis Trust Building` | `Metropolis_FirstNat_Pair` E (`~55 × 41`) | `28×` | `46.8 × 40.5 × 53.2` | `(25800, -8768, 44.5)` | `0°` | Anchor `-0.5 cm` | Clean fit inside East bay |
| `NW Multi-Level Parking Garage` | `ZoneA_BankersRow_Base` center (`~80 × 49`) | `32×` | `60.8 × 42.2 × 22.4` | `(29500, -54300, 44.5)` | `0°` | Anchor `-0.5 cm` | Keeps `ZoneA_NewParkingLot` intact |
| `The Atrium Commercial Arcade` | `ZoneA_AtriumArcade_Base` (`79.7 × 115.7`) | `21×` | `39.8 × 39.9 × 15.2` | `(26850, -24483, 44.5)` | `0°` | Anchor `-0.5 cm` | Clean fit with margin |
| `Vanguard Financial Center` | `ZoneA_VanguardFinancial_Base` (`131.7 × 62.0`) | `110×` | `75.5 × 47.0 × 110.0` | `(22818, -15000, 44.5)` | `0°` | Anchor `-0.5 cm` | `2K` textures; hero tower |

---

## Coverage Gaps & Performance Note
- **Open / Unfilled Podiums**: `ZoneA_BankersRow_Base` West & East bays (`2` bays), and `MainPlaza` South L-shaped podiums (`2` bays) + Upper flanking podiums (`2` bays).
- **Performance Budget**: With statue decimated (`40k` tris) and all `4K` textures downsized to `2K`: **`~2,252,503` tris**, **`10` materials**, **`30 × 2K` textures (`480 MB` raw RGBA / `~80–120 MB` compressed in UE5)**. Enable **Nanite** on all 9 buildings and **`TwoSided = True`** on non-manifold single-shell building materials.
