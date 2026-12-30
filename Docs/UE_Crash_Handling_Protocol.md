# Unreal Engine Crash Handling & Prevention Protocol

## 1. On Any Crash, Hang, or Unresponsive Editor
1. **Immediately STOP** all `unreal-mcp` / tool activity. Do **not** retry, relaunch, or continue edits automatically.
2. **Record & Report:**
   - Exact timestamp and last tool call / action / actor / asset being edited.
   - Editor log path (`Magic_City/Saved/Logs/*.log`) and crash dump path (`Magic_City/Saved/Crashes/` or `%LOCALAPPDATA%/UnrealEngine/<ver>/Saved/Crashes/`).
   - Whether any unsaved map/asset changes were lost.
3. **Wait for User:** Wait for the user to restart Unreal Editor and confirm before continuing.

## 2. Crash-Prone Editor Operations to Avoid
1. **No giant actor batches:** Do not bulk-spawn or bulk-delete more than ~50 actors in a single script; chunk operations and save between chunks.
2. **Split heavy asset edits:** Do not edit material graphs + recompile + toggle `Use Full Precision UVs` / `Nanite` on 20+ meshes in one rapid live batch; split, save, and verify between steps.
3. **Restart after Renderer CVar changes:** When `DefaultEngine.ini` renderer CVars change (e.g. `r.MaxAnisotropy=16`), save, restart the Editor once, wait for full load, then reconnect MCP.
4. **Prefer offline commandlet scripts for bulk property updates:** Use `UnrealEditor-Cmd.exe -run=pythonscript` (verifying `0 error(s)`) for texture/mip/UV/mesh property batches instead of heavy live editor churn.
5. **Verify state after any restart:** After any Editor restart, run a read-only persistence check before making further modifications.
6. **Prevent Auto-Reimport Modal Deadlocks:** Avoid modifying `Magic_City/Content/IronCore/Docs/IronCore_Master_Plots.json` while Unreal Editor is open if DataTable auto-reimport is active, or dismiss any modal prompt immediately.
7. **Always Save Level Before Material Graph Edits:** Always save `L_IronCore_Main` immediately after actor edits and *before* any material graph edit, reparent, compile, or `save_assets` on material packages. Run material reparent/validation offline (`UnrealEditor-Cmd.exe`) or in an isolated step, and restart the Editor if `LogContentValidation` runs—preventing loss of unsaved level changes (root cause of the lost Zone C blocks).
