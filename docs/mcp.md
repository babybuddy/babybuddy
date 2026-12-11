# Baby Buddy MCP server

Connect a client that supports MCP Streamable HTTP and custom authorization headers to
`https://YOUR-BABY-BUDDY/api/v2/mcp/`. Keep the trailing slash. Set the header
`Authorization: Bearer <token>` through the client's secret settings. Use HTTPS.
A personal API key works. A separate token from Connected Apps lets you revoke
this client's access independently. No login cookie is required.

The endpoint supports MCP version `2025-06-18`, JSON responses and stateless
requests. Initialize the connection, discover tools with `tools/list`, then call
them with `tools/call`. For example, to list the first page of children, use:

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tools/call",
  "params": {
    "name": "workspace_entries",
    "arguments": { "kind": "children", "page": 1 }
  }
}
```

Use `workspace_workspace` to discover workspace resource kinds available to the
account. Use `workspace_entry` for a record by kind and primary key. The tool
catalog also covers history, inventory, milestones, treatments, countdowns,
custom activities, measurements, reports and authorized audit queries.
Note attachments and ready PDF reports return base64 chunks. Pass each
`next_offset` as `offset` until it is null, decoding each chunk separately.

All tools are read-only. The underlying endpoint checks the account's permissions
on every call. Credentials, direct database queries and internal application
tables are outside the catalog. Data returned to a client, including notes and
attachments, becomes visible to that client and any model it forwards data to.

## Connect from ChatGPT Web

Create a custom MCP server named **Baby**. Enter the public HTTPS address
(e.g. `https://babybuddy.gcl.app.br/api/v2/mcp/`) and select **OAuth**.
Choose dynamic client registration (DCR) if prompted. Leave the optional static
client ID and secret empty. Sign in to Baby Buddy and approve read access.
Install the resulting plugin and select **@Baby** in a conversation.

The server returns a Bearer challenge with public discovery metadata on HTTP 401.
Registration is limited to ChatGPT callbacks. Authorization uses PKCE S256 and
checks the requested resource. Rotating refresh tokens support ongoing use.
Review and revoke access at `/api/v2/oauth/connections/` on your instance.
Choosing “No authentication” does not grant access to data.

## Separate MCP server with write tools

Baby Buddy has a [Model Context Protocol](https://modelcontextprotocol.io) (MCP)
server that lets AI assistants — like Claude Desktop — log and query Baby Buddy
data using natural language. Ask your assistant to record a feeding, check last
night's sleep, or summarize the day, and it reads and writes through Baby Buddy's
[API](api.md).

The server lives in its own repository:
[**babybuddy/babybuddy-mcp**](https://github.com/babybuddy/babybuddy-mcp).

### What it can do

The server exposes tools grouped by domain, covering create, list, update, and
delete operations where applicable:

- Children
- Diaper changes
- Feedings
- Sleep
- Pumping
- Tummy times
- Timers
- Measurements (weight, height, head circumference, BMI, temperature)
- Notes (and tags)

### Setup

The MCP server connects to a running Baby Buddy instance and authenticates with an
API token. Generate a token from the User Settings page of the user the assistant
should act as (see [Authentication](api.md#authentication)).

!!! note

    Installation and configuration — including Docker (`http` transport) and Claude
    Desktop (`stdio` transport) setups and the `BABYBUDDY_URL` / `BABYBUDDY_TOKEN`
    environment variables — are documented in the
    [babybuddy/babybuddy-mcp](https://github.com/babybuddy/babybuddy-mcp) repository.
    Because the server is maintained there, that repository is the source of truth
    for setup steps.
