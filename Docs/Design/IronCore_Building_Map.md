# IronCore Building Map & Material Guide

Reference mapping for the `Bldg_01`–`Bldg_10` asset slots in the IronCore district (`/Game/IronCore`), Blender/FBX import requirements for combined kits, and the `M_Master_Building` master material specification.

---

## Building Slot Mapping (`01`–`10`)

| Slot | Intended Asset | District / Role | Notes |
| :--- | :--- | :--- | :--- |
| `Bldg_01` | **Low Poly Night City Building Skyline** | Background filler | Combined / Kitbash asset — must be split before import (see warning below). |
| `Bldg_02` | **Asian Themed Low Poly Night City Buildings** | Times Square / Neon area | Combined / Kitbash asset — must be split before import (see warning below). |
| `Bldg_03` | **Atlanta Corporate Office Building** | Financial Exchange Plaza | Corporate tower landmark. |
| `Bldg_04` | **Singapore Office Skyscraper** | Hero Centerpiece | Primary skyline focal skyscraper. |
| `Bldg_05` | **London Skyscraper** | Civic Center | Civic / institutional high-rise. |
| `Bldg_06` | **European Buildings** | Mid-rise / Perimeter blocks | Combined Asset — must be split before import (see warning below). |
| `Bldg_07` | **Residential Building with Road** | Residential block | Single mesh (no kit splitting required). |
| `Bldg_08` | **Apartment Houses - Modular Pack** | Modular residential districts | **16 parts (`40x5x40m` tiles)**. Combined Asset — split in Blender and **assemble piece-by-piece**; do **NOT** drop as one mesh. |
| `Bldg_09` | **Apartment Houses - Three and Four pack level** | Futuristic apartment towers (Cluster 1) | Combined Asset — must be split before import (see warning below). |
| `Bldg_10` | **Futuristic Apartment Towers (Variant / Cluster 2)** | Futuristic apartment towers (Cluster 2) | Second cluster/variant of the futuristic apartment towers (`Bldg_09` family). |

---

## Combined Asset & Blender Import Warning

> [!WARNING]
> **Kitbash / Combined Assets (`Bldg_01`, `Bldg_02`, `Bldg_06`, `Bldg_08`, `Bldg_09`) MUST NOT be imported into Unreal Engine as a single merged mesh.**

Importing a combined pack as one static mesh breaks culling, collision, material assignment, and level layout. Before exporting FBX to Unreal:

1. Open the source asset in **Blender**.
2. Select the combined mesh in **Edit Mode** (`Tab`) -> Select All (`A`).
3. Run **`Separate by Loose Parts`** (`P` -> **`By Loose Parts`**).
4. Return to **Object Mode**, reset/align object origins as needed (e.g. `Object -> Set Origin -> Origin to Geometry` or bottom-center pivot for modular placement), and name each part cleanly.
5. Export to **FBX** with individual objects preserved so Unreal imports discrete Static Mesh assets.

### Special Note on `Bldg_08` (Modular Pack)
- `Bldg_08` (**Apartment Houses - Modular Pack**) consists of **16 parts** built on **`40x5x40m` tiles**.
- After splitting via `P -> By Loose Parts` in Blender and importing the 16 modular meshes into Unreal, **assemble the buildings piece-by-piece** in the level — **never** drop the entire pack as a single combined mesh.

---

## Master Material: `M_Master_Building`

- **Asset Path:** `/Game/IronCore/Materials/M_Master_Building`
- **Generator Script:** [create_master_building_material.py](file:///c:/Games/magic-city/Docs/Scripts/Buildings/create_master_building_material.py)

### Exposed Parameters

| Parameter Name | Type | Default Value | Material Output | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| `BaseColor_Tex` | `TextureSampleParameter2D` | Engine default | `MP_BASE_COLOR` | Albedo / diffuse facade texture. |
| `Roughness` | `ScalarParameter` | `0.6` | `MP_ROUGHNESS` | Surface roughness control. |
| `Emissive_Tex` | `TextureSampleParameter2D` | Engine default | `MP_EMISSIVE_COLOR` (via multiply) | Window / neon emissive mask texture. |
| `Night_Emissive_Multiplier` | `ScalarParameter` | `1.0` | Multiplies `Emissive_Tex` -> `MP_EMISSIVE_COLOR` | Toggles building window lights **on** at night (`1.0` or higher) and **off** during daytime (`0.0`). |

### Daytime / Nighttime Light Toggle
Material Instances (`MI_*`) derived from `M_Master_Building` can toggle window illumination globally or per-building by driving `Night_Emissive_Multiplier`:
- **Night / Default:** `Night_Emissive_Multiplier = 1.0`
- **Daytime (lights off):** `Night_Emissive_Multiplier = 0.0`
