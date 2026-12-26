"""Shared symmetric WebSocket session runner for server and client connections."""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from aiohttp import WSCloseCode, WSMsgType

from .protocol import ProtocolError, parse_message

_LOGGER = logging.getLogger(__name__)


async def run_ws_session(ws: Any, coordinator: Any, peer_label: str) -> None:
    """Run a bidirectional Peer Link session over an established WebSocket.

    Used identically by both the server view (`WebSocketResponse`) and the
    outgoing client (`ClientWebSocketResponse`). Always detaches the transport
    on exit so remote entities transition immediately to `unavailable`.
    """
    await coordinator.async_attach_transport(ws)
    try:
        async for msg in ws:
            if msg.type == WSMsgType.TEXT:
                try:
                    parsed = parse_message(msg.data)
                except ProtocolError as err:
                    _LOGGER.warning(
                        "Peer %s sent invalid protocol frame: %s", peer_label, err
                    )
                    await ws.close(
                        code=WSCloseCode.POLICY_VIOLATION,
                        message=b"Invalid protocol frame",
                    )
                    break
                await coordinator.async_handle_message(parsed)
            elif msg.type == WSMsgType.BINARY:
                _LOGGER.warning("Peer %s sent unsupported binary frame", peer_label)
                await ws.close(
                    code=WSCloseCode.UNSUPPORTED_DATA,
                    message=b"Binary frames are not supported",
                )
                break
            elif msg.type in (WSMsgType.CLOSE, WSMsgType.CLOSING, WSMsgType.CLOSED):
                break
            elif msg.type == WSMsgType.ERROR:
                _LOGGER.debug(
                    "WebSocket error for peer %s: %s", peer_label, ws.exception()
                )
                break
    except asyncio.CancelledError:
        if not ws.closed:
            await ws.close(code=WSCloseCode.GOING_AWAY, message=b"Shutting down")
        raise
    finally:
        await coordinator.async_detach_transport(ws)
