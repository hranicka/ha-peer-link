"""Outgoing WebSocket client with exponential backoff reconnect."""
from __future__ import annotations

import asyncio
import logging
from typing import Any

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    HEADER_PEER_ID,
    HEADER_PEER_TOKEN,
    MAX_WS_MESSAGE_BYTES,
    RECONNECT_MAX_DELAY_SECONDS,
    RECONNECT_MIN_DELAY_SECONDS,
    WS_HEARTBEAT_SECONDS,
)
from .policy import validate_ws_url
from .session import run_ws_session

_LOGGER = logging.getLogger(__name__)


class PeerLinkClient:
    """Maintains an outgoing persistent WebSocket connection to a server peer."""

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator: Any,
        *,
        min_delay: float = RECONNECT_MIN_DELAY_SECONDS,
        max_delay: float = RECONNECT_MAX_DELAY_SECONDS,
    ) -> None:
        self._hass = hass
        self._coordinator = coordinator
        self._min_delay = min_delay
        self._max_delay = max_delay
        self._task: asyncio.Task[None] | None = None
        self._stop_event = asyncio.Event()

    def start(self) -> None:
        """Start the background reconnect loop."""
        if self._task is not None and not self._task.done():
            return
        self._stop_event.clear()
        self._task = asyncio.create_task(
            self._run_loop(),
            name=f"peer_link_client_{self._coordinator.peer_id}",
        )

    async def async_stop(self) -> None:
        """Stop the reconnect loop and close any active connection."""
        self._stop_event.set()
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

    async def _run_loop(self) -> None:
        config = self._coordinator.config
        url = validate_ws_url(config.url, allow_insecure_ws=config.allow_insecure_ws)
        headers = {
            HEADER_PEER_ID: config.client_id,
            HEADER_PEER_TOKEN: config.secret,
        }
        session = async_get_clientsession(self._hass)
        delay = self._min_delay

        while not self._stop_event.is_set():
            connected_once = False
            try:
                _LOGGER.debug("Connecting Peer Link client %s to %s", config.peer_id, url)
                async with session.ws_connect(
                    url,
                    headers=headers,
                    heartbeat=WS_HEARTBEAT_SECONDS,
                    max_msg_size=MAX_WS_MESSAGE_BYTES,
                ) as ws:
                    connected_once = True
                    delay = self._min_delay
                    _LOGGER.info("Peer Link client connected to peer %s", config.peer_id)
                    await run_ws_session(
                        ws, self._coordinator, peer_label=f"client:{config.peer_id}"
                    )
                    _LOGGER.info("Peer Link client disconnected from peer %s", config.peer_id)
            except asyncio.CancelledError:
                raise
            except aiohttp.WSServerHandshakeError as err:
                _LOGGER.warning(
                    "Peer Link handshake failed for %s (HTTP %s): %s",
                    config.peer_id,
                    err.status,
                    err.message,
                )
                if hasattr(self._coordinator, "set_last_error"):
                    self._coordinator.set_last_error(
                        f"HTTP {err.status}: {err.message}"
                    )
            except (aiohttp.ClientError, OSError) as err:
                _LOGGER.warning(
                    "Peer Link connection error for %s: %s", config.peer_id, err
                )
                if hasattr(self._coordinator, "set_last_error"):
                    self._coordinator.set_last_error(str(err))
            except Exception:
                _LOGGER.exception(
                    "Unexpected error in Peer Link client loop for %s", config.peer_id
                )

            if self._stop_event.is_set():
                break

            wait_seconds = self._min_delay if connected_once else delay
            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=wait_seconds)
            except TimeoutError:
                pass
            delay = min(delay * 2.0, self._max_delay)
