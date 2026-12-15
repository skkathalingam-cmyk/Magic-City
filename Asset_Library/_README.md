# Magic City — Asset Library

Standardized game asset library organized by **pipeline stage** and **game function**.

## Pipeline Stages
- `01_Raw/` — Untouched source downloads (`.glb`, `.fbx`, original textures). Never edit files here.
- `02_Working/` — Intermediate `.blend` scenes, extracted parts, and work-in-progress meshes.
- `03_Exports/` — Unreal-ready `.fbx`/`.glb` and generated textures produced by our pipeline.
- `04_References/` — Lookout renders (`*_lookout.png`), previews, and reference maps.
- `05_Archive/` — Deprecated or superseded assets (never deleted).
- `_MANIFEST/` — `ASSET_INDEX.csv` and `LICENSES.md`.

## Naming & Organization Rules
1. Top-level categories: `Characters`, `Vehicles`, `Buildings`, `Roads`, `Environment`, `Audio`.
2. Buildings & Roads are grouped by Iron Core district/set (`Zone_A_Financial`, `road_complete`, `modular_bridge`, etc.).
3. Set folders use `lowercase_snake_case` (e.g., `road_complete`, `street_props`).
4. All preview/lookout images live in `04_References/` mirroring the asset category path.
