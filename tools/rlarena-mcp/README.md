# RLArena local MCP helper (optional)

A tiny, **optional** [MCP](https://modelcontextprotocol.io) server exposing non-sensitive
local developer helpers. It is **not** required to run RLArena and stores **no
credentials**.

## Tools

| Tool | What it does |
|------|--------------|
| `list_project_commands` | Lists the common Make targets. |
| `run_backend_tests` | Runs `pytest` in `backend/`. |
| `run_frontend_build` | Runs `npm run build` in `frontend/`. |
| `summarize_latest_metrics` | Summarizes recent runs + leaderboard from the local API. |

## Run it

```bash
pip install -r tools/rlarena-mcp/requirements.txt
python tools/rlarena-mcp/server.py
```

## Register it (example, no secrets)

Add to your MCP client config (e.g. a project `.mcp.json`). This contains **no tokens** —
only a command and a path:

```json
{
  "mcpServers": {
    "rlarena": {
      "command": "python",
      "args": ["tools/rlarena-mcp/server.py"]
    }
  }
}
```

> Do **not** add credentialed MCP servers (e.g. a GitHub token server) or place any token
> in `.mcp.json`. See [`docs/security.md`](../../docs/security.md).
