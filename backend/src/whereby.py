import os
from datetime import datetime, timedelta, timezone

import httpx

WHEREBY_API_URL = "https://api.whereby.dev/v1/meetings"
EMBED_QS = "?embed&minimal&background=off&logo=off&precallReview=off"


async def create_room() -> tuple[str, str]:
    """Provision a Whereby meeting room.

    Returns (embeddable_room_url, host_room_url). Reads WHEREBY_API_KEY from
    the environment; raises a clear error if missing.

    NOTE: This is called inline from a Transaction, so a transaction retry
    can provision a duplicate room. Acceptable for hackathon demos (rooms
    auto-expire after 24h via endDate). For production, move this call into
    a Workflow scheduled from the Transaction.
    """
    api_key = os.environ.get("WHEREBY_API_KEY")
    if not api_key:
        raise RuntimeError(
            "WHEREBY_API_KEY environment variable is required. "
            "Get a key from https://whereby.dev and set it before "
            "starting the backend."
        )

    end_date = (datetime.now(timezone.utc) + timedelta(hours=24)).isoformat()
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(
            WHEREBY_API_URL,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={"endDate": end_date, "fields": ["hostRoomUrl"]},
        )
        resp.raise_for_status()
        data = resp.json()

    room_url = data["roomUrl"] + EMBED_QS
    host_room_url = data.get("hostRoomUrl", data["roomUrl"])
    return room_url, host_room_url
