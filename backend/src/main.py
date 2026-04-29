import asyncio
import logging
import sys
from pathlib import Path

# Ensure both `backend/api/` and `backend/src/` are importable.
SRC_DIR = Path(__file__).resolve().parent
BACKEND_DIR = SRC_DIR.parent
PROJECT_DIR = BACKEND_DIR.parent
for path in (BACKEND_DIR / "api", SRC_DIR):
    p = str(path)
    if p not in sys.path:
        sys.path.insert(0, p)

# Load .env from the project root (so WHEREBY_API_KEY is picked up).
from dotenv import load_dotenv  # noqa: E402

load_dotenv(PROJECT_DIR / ".env")

from reboot.aio.applications import Application
from reboot.aio.aborted import SystemAborted
from rbt.v1alpha1.errors_pb2 import StateAlreadyConstructed

# Extend the MCP UI CSP so MCPJam (and any other ext-apps host) lets the
# Whereby iframe load. Reboot's CSP for embedded UI tools is set per
# request via a contextvar that's already monkey-patched onto
# `FastMCP.read_resource`; we wrap the wrapper to inject extra
# frame/connect/resource domains for Whereby.
import reboot.mcp.factories  # noqa: F401, E402  (applies reboot's monkey-patch)
from mcp.server.fastmcp import FastMCP  # noqa: E402

_WHEREBY_DOMAINS = [
    "https://whereby.com",
    "https://*.whereby.com",
    "https://whereby.dev",
    "https://*.whereby.dev",
]
_WHEREBY_WS = [
    "wss://*.whereby.com",
    "wss://*.whereby.dev",
]

_reboot_read_resource = FastMCP.read_resource  # already wrapped by reboot.


async def _read_resource_with_extra_csp(self, uri):
    results = await _reboot_read_resource(self, uri)
    for r in results:
        meta = getattr(r, "meta", None)
        if not isinstance(meta, dict):
            continue
        ui = meta.get("ui")
        if not isinstance(ui, dict):
            continue
        csp = ui.setdefault("csp", {})
        for key, extras in (
            ("frameDomains", _WHEREBY_DOMAINS),
            ("resourceDomains", _WHEREBY_DOMAINS),
            ("connectDomains", _WHEREBY_DOMAINS + _WHEREBY_WS),
        ):
            existing = list(csp.get(key, []))
            for d in extras:
                if d not in existing:
                    existing.append(d)
            csp[key] = existing
    return results


FastMCP.read_resource = _read_resource_with_extra_csp  # type: ignore[method-assign]

from servicers.dating import (  # noqa: E402
    LobbyServicer,
    UserServicer,
    VideoCallServicer,
)
from tandem.v1.dating_rbt import Lobby  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

LOBBY_ID = "global"


async def initialize(context) -> None:
    """Bootstrap the singleton lobby. Idempotent on restart."""
    try:
        await Lobby.create(context, LOBBY_ID)
        logging.info("Initialized global lobby singleton.")
    except SystemAborted as e:
        if isinstance(e.error, StateAlreadyConstructed):
            logging.info("Global lobby already exists.")
        else:
            raise


async def main() -> None:
    application = Application(
        servicers=[UserServicer, LobbyServicer, VideoCallServicer],
        initialize=initialize,
    )
    await application.run()


if __name__ == "__main__":
    asyncio.run(main())
