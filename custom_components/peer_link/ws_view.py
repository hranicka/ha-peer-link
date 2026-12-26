"""Dedicated Home Assistant WebSocket view for incoming Peer Link connections."""
from __future__ import annotations

import hmac
import logging
from typing import Any

from aiohttp import web
from homeassistant.components.http import HomeAssistantView

from .const import (
    HEADER_PEER_ID,
    HEADER_PEER_TOKEN,
    MAX_WS_MESSAGE_BYTES,
    WS_ENDPOINT,
    WS_HEARTBEAT_SECONDS,
    WS_VIEW_NAME,
)
from .session import run_ws_session

_LOGGER = logging.getLogger(__name__)

# Constant-length dummy secret used when peer_id is unknown to avoid timing leaks.
_DUMMY_SECRET = "0" * 64


def _is_request_secure(request: web.Request) -> bool:
    """Return True if the request arrived over HTTPS or a TLS-terminating proxy."""
    if request.secure:
        return True
    forwarded_proto = request.headers.get("X-Forwarded-Proto", "")
    first_proto = forwarded_proto.split(",", 1)[0].strip().lower()
    return first_proto == "https"


class PeerLinkWebSocketView(HomeAssistantView):
    """Dedicated aiohttp WebSocket endpoint with custom shared-secret auth.

    Never accepts standard Home Assistant API tokens and never exposes standard
    Home Assistant WebSocket or REST APIs.
    """

    url = WS_ENDPOINT
    name = WS_VIEW_NAME
    requires_auth = False

    def __init__(self, server_peers: dict[str, Any]) -> None:
        self._server_peers = server_peers

    async def get(self, request: web.Request) -> web.StreamResponse:
        """Authenticate and upgrade an incoming Peer Link WebSocket connection."""
        peer_id = request.headers.get(HEADER_PEER_ID, "").strip()
        token = request.headers.get(HEADER_PEER_TOKEN, "").strip()

        coordinator = self._server_peers.get(peer_id) if peer_id else None
        expected_secret = (
            coordinator.config.secret if coordinator is not None else _DUMMY_SECRET
        )

        # Always run constant-time comparison even for unknown peer IDs.
        token_valid = bool(token) and hmac.compare_digest(token, expected_secret)
        if coordinator is None or not token_valid:
            _LOGGER.warning(
                "Rejected unauthorized Peer Link connection attempt from %s",
                request.remote,
            )
            return web.Response(status=401, text="Unauthorized")

        if not coordinator.config.allow_insecure_ws and not _is_request_secure(request):
            _LOGGER.warning(
                "Rejected non-TLS Peer Link connection for peer %s from %s "
                "(configure TLS/reverse proxy with X-Forwarded-Proto: https or "
                "enable allow_insecure_ws for VPN/LAN)",
                peer_id,
                request.remote,
            )
            return web.Response(status=403, text="TLS required")

        ws = web.WebSocketResponse(
            heartbeat=WS_HEARTBEAT_SECONDS,
            max_msg_size=MAX_WS_MESSAGE_BYTES,
        )
        await ws.prepare(request)
        _LOGGER.info("Peer Link server accepted connection from peer %s", peer_id)
        await run_ws_session(ws, coordinator, peer_label=f"server:{peer_id}")
        _LOGGER.info("Peer Link server disconnected from peer %s", peer_id)
        return ws
