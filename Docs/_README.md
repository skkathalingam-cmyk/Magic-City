# Magic City — Docs Index

Organized documentation, canonical data, import reports, and automation scripts for the Iron Core district and character pipelines.

## Folder Structure

| Folder | Purpose |
| --- | --- |
| `Design/` | Design specs, building layout maps, road audits, and story/world notes (`IronCore_Building_Map.md`, `Road_Network_Audit.md`, `world_and_story_notes.md`). |
| `Data/` | **Canonical source** for JSON data (`IronCore_CAD_Paths.json`, `IronCore_Master_Plots.json`, `IronCore_Traffic_Stops.json`). Must be re-mirrored to `Magic_City/Content/IronCore/Docs/` whenever updated. |
| `Reports/` | Generated CSV/MD/JSON inventories, migration logs, and asset import/inspection reports. |
| `Scripts/Characters/` | Marcus animation import, root-lock, in-place conversion, and ABP audit/setup scripts. |
| `Scripts/Roads/` | CAD path generation, Blender road/junction/bridge builders, UE import scripts, and delineator placement. |
| `Scripts/Buildings/` | Building FBX/GLB importers, master building material generator, and material/MPC fix scripts. |
| `Scripts/Props/` | Parking lot & traffic light importers, emissive setup, and material inspection scripts. |
| `Scripts/Maintenance/` | World Partition diagnostics, repair, and world-streaming revert utilities. |

## How to Run Scripts

### Blender Scripts (mesh builders / animation utilities)
Run headless with Blender 5.2:
```powershell
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background --python "C:\Games\magic-city\Docs\Scripts\Roads\<script>.py"
```

### Unreal Editor Python Scripts (importers / asset setup)
Run via `UnrealEditor-Cmd.exe` (note: avoid overwriting `.uasset` files currently loaded in an open Editor):
```powershell
& "C:\Users\Sakthi Bala S K\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "C:\Games\magic-city\Magic_City\Magic_City.uproject" -run=pythonscript -script="C:\Games\magic-city\Docs\Scripts\<Category>\<script>.py" -unattended -nop4 -nosplash
```

### Standard Python / `unreal-mcp` Scripts
Scripts that connect to the live Editor MCP server (`http://localhost:8000/mcp`) or process JSON data locally:
```powershell
python "C:\Games\magic-city\Docs\Scripts\<Category>\<script>.py"
```
