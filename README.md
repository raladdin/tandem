# tandem

A dating video chat MCP app: you ask the AI to find you a match, it pairs
you with another online user, drops you both into a Whereby room, then
collects what you liked / didn't like at the end and silently builds a
profile that influences future matches.

Built with [Reboot](https://reboot.dev) on top of the
`reboot-chat-app` plugin.

## What the user does

Two actions, by design:

1. Say **"find me a match"** in chat.
2. After the call, type a few comma-separated likes / dislikes and submit.

Profiles, lobbies, room provisioning, and matching scores are entirely
hidden from the user.

## Architecture

Three Reboot types in `tandem.v1.dating`:

| Type | Role |
|---|---|
| `User` (auto per identity) | Holds hidden `likes`, `dislikes`, `is_online`, `current_call_id`. Exposes 3 AI tools — `find_match`, `submit_feedback`, `cancel_search` — plus the `show_app` UI. |
| `Lobby` (singleton id `"global"`) | Queue of waiting user IDs. |
| `VideoCall` | One per matched pair: stores both user IDs, the embeddable Whereby room URL, and per-side feedback flags. |

`find_match` is a Transaction: it atomically reads the lobby, reads
candidates' (hidden) profiles, picks the highest interest-overlap waiter,
provisions a Whereby room via the Meetings API, creates the `VideoCall`,
and pins the call ID onto both users.

## Prerequisites

- Python 3.10.4+ (Python 3.10.3 has a known concurrency bug — `uv` will
  install 3.10.19 from `.python-version`)
- `uv` (https://docs.astral.sh/uv/)
- Node 20+
- A [Whereby](https://whereby.dev) account + API key

## Setup

```sh
git clone https://github.com/raladdin/tandem.git
cd tandem

uv sync
cd web && npm install && cd ..

cp .env.example .env
# edit .env: paste your WHEREBY_API_KEY

uv run rbt generate              # Python bindings
uv run rbt generate              # again, now that node_modules exists, for React bindings
cd web && npm run build && cd .. # build the UI bundle
```

## Run

Two terminals from the project root:

```sh
# terminal 1 — backend (serves the MCP endpoint + the built UI)
uv run rbt dev run --config=dist
```

```sh
# terminal 2 — your MCP client
# Either point Claude / ChatGPT at the MCP endpoint via ngrok or
# Cloudflare Tunnel:
ngrok http 9991
# … then add https://<host>/mcp as a custom connector.

# Or run the inspector locally:
npx @mcpjam/inspector@2.4.0 --config mcp_servers.json --server tandem
```

For HMR while developing the UI, swap `--config=dist` for the default and
also run `cd web && npm run dev` in a third terminal.

## Demo

Open the app in two browser sessions with different OAuth identities.
Type "find me a match" in each. The first call queues; the second
matches both into a Whereby room provisioned just for the pair. Click
**Leave & Give Feedback**, type a few comma-separated tags, and submit.
Re-match later: profiles now have content, so the interest-overlap
scorer prefers waiters with shared likes/dislikes.

## Notable details

- **MCP UI CSP injection.** Reboot's default CSP only allowlists the
  Reboot server in `frame-src`. `backend/src/main.py` wraps
  `FastMCP.read_resource` to merge `https://*.whereby.com|.dev` into
  `frameDomains`, `resourceDomains`, and `connectDomains` so the
  Whereby iframe is allowed by hosts that honor `_meta.ui.csp` (e.g. a
  patched mcpjam).
- **Iframe permissions in some hosts.** Some MCP host surfaces don't
  forward `camera; microphone` through their wrapper iframe. The
  Whereby iframe sets `allow="camera; microphone; …"` but if the parent
  doesn't, no inner iframe can override that.
- **Whereby API call is inline in the `find_match` Transaction.**
  Acceptable for a hackathon (rooms auto-expire after 24h via the
  `endDate` field). For production, push the API call into a Workflow
  scheduled from the Transaction so a transaction retry doesn't
  provision a duplicate room.
- **Lobby singleton bootstrap.** `Application(initialize=…)` creates
  the lobby once at startup and swallows `StateAlreadyConstructed` on
  subsequent runs — `dev run --application-name=tandem` persists state
  across restarts; `uv run rbt dev expunge --application-name=tandem`
  resets it.

## License

MIT
