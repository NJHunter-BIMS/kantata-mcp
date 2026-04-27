# kantata-mcp

A Model Context Protocol (MCP) server that connects Claude to Kantata — your team's system of record. Create tasks, assign work, and query projects directly from Claude without leaving the conversation.

---

## Tools exposed

| Tool | Description |
|---|---|
| `list_projects` | List all Kantata projects |
| `get_project` | Get details for a specific project |
| `list_tasks` | List tasks in a project |
| `create_task` | Create a task with optional assignee + due date |
| `update_task` | Update title, description, due date, or status |
| `assign_task` | Assign a task to a team member by name |
| `list_users` | List users, optionally scoped to a project |

---

## Local development

### 1. Clone and install

```bash
git clone https://github.com/your-org/kantata-mcp.git
cd kantata-mcp
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Set environment variables

```bash
cp .env.example .env
# Edit .env and add your Kantata API key
```

Get your Kantata API key from: **Settings → Integrations → API Access** in your Kantata dashboard.

### 3. Run locally

```bash
mcp dev src/server.py
```

This starts the server with the MCP Inspector UI so you can test tools before deploying.

---

## AWS Lambda deployment

### First-time setup (do once)

1. **Create the Lambda function** in AWS Console:
   - Runtime: Python 3.12
   - Handler: `lambda_handler.handler`
   - Memory: 256 MB, Timeout: 30s

2. **Enable a Function URL:**
   - Lambda → Configuration → Function URL → Create
   - Auth type: `NONE` (Claude authenticates via the MCP layer)
   - Copy the URL — this is your MCP endpoint

3. **Set the environment variable in Lambda:**
   - Configuration → Environment variables → Add `KANTATA_API_KEY`

4. **Add GitHub Actions secrets** in your repo settings:
   - `AWS_ACCESS_KEY_ID`
   - `AWS_SECRET_ACCESS_KEY`

5. **Point your domain at the Function URL:**
   - In Cloudflare DNS, add a CNAME for `mcp.bimsynergistics.com` pointing at the Lambda Function URL host

### Ongoing deploys

Push to `main` — GitHub Actions handles the rest.

---

## Connecting to Claude

Once deployed, add to your Claude MCP settings:

```json
{
  "mcpServers": {
    "kantata": {
      "url": "https://mcp.bimsynergistics.com/mcp"
    }
  }
}
```

---

## Extending

To add new tools, add a new function in `src/server.py` decorated with `@mcp.tool()`. The Kantata API client lives in `src/kantata_client.py` — add new API methods there first, then expose them as tools.

Kantata API reference: https://developer.kantata.com
