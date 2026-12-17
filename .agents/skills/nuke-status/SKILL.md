---
name: nuke-status
description: Check the Antigravity <-> live Nuke bridge (NukeMCP) end to end and diagnose breaks.
---

# NukeMCP Status Check

Check the live-Nuke bridge, stopping at the first failure:

1. **Nuke running?** `Get-Process Nuke* | Select Name,Id,Path`.
2. **Listener up?** `Get-NetTCPConnection -LocalPort 54321 -State Listen`.
   If not, the likely causes are that `~/.nuke/init.py` lacks
   `nuke.pluginAddPath('L:/Nuke')`, a stale `~/.nuke/nuke_mcp_listener.py`
   exists, or Nuke wasn't restarted.
3. **MCP server registered and connected?** Look for `nuke` in the available
   `mcp__nuke__*` tools or run `/mcp list` (`agy mcp list`). Check that its command is
   `L:\Nuke\tools\mcp\.venv\Scripts\python.exe L:\Nuke\tools\mcp\nuke_mcp_server.py`
   and that the venv exists (`.venv\Scripts\python.exe -c "import mcp"`).
4. **Round trip:** call `execute_python` / `get_project_settings` and
   `get_node_graph` on the `nuke` MCP server, and report the script name, frame range, and node count.

Summarize as a short table with each step marked OK or FAIL. For the first
failure, give the one most likely fix.
