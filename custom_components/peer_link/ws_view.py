"""Dedicated Home Assistant WebSocket view for incoming Peer Link connections."""
from __future__ import annotations

from collections import deque
import hmac
import ipaddress
import logging
import time
from typing import Any

from aiohttp import web
from homeassistant.components.http import HomeAssistantView

from .const import (
    AUTH_RATE_LIMIT_MAX_FAILURES,
    AUTH_RATE_LIMIT_MAX_TRACKED_IPS,
    AUTH_RATE_LIMIT_WINDOW_SECONDS,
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


def _is_trusted_proxy(remote_ip: str | None, trusted_proxies: Any) -> bool:
    """Return True if remote_ip is loopback or inside HA's configured trusted_proxies."""
    if not remote_ip:
        return False
    try:
        addr = ipaddress.ip_address(remote_ip)
    except ValueError:
        return False
    if addr.is_loopback:
        return True
    if not trusted_proxies:
        return False
    for proxy in trusted_proxies:
        try:
            if isinstance(proxy, (ipaddress.IPv4Network, ipaddress.IPv6Network)):
                if addr in proxy:
                    return True
            elif isinstance(proxy, (ipaddress.IPv4Address, ipaddress.IPv6Address)):
                if addr == proxy:
                    return True
            else:
                if addr in ipaddress.ip_network(str(proxy), strict=False):
                    return True
        except ValueError:
            continue
    return False


def _get_direct_peer_ip(request: web.Request) -> str | None:
    """Return the direct TCP peer IP (proxy IP if behind a reverse proxy).

    HA's forwarded middleware rewrites `request.remote` to the client's IP from
    X-Forwarded-For, so checking proxy trust must inspect the underlying TCP
    socket peer address first.
    """
    transport = getattr(request, "transport", None)
    if transport is not None:
        peername = transport.get_extra_info("peername")
        if isinstance(peername, (tuple, list)) and peername:
            return str(peername[0])
    return request.remote


def _is_ip_allowed(remote_ip: str | None, allowed_networks: tuple[str, ...]) -> bool:
    """Return True if remote_ip matches at least one CIDR in allowed_networks."""
    if not allowed_networks:
        return True
    if not remote_ip:
        return False
    try:
        addr = ipaddress.ip_address(remote_ip)
    except ValueError:
        return False
    for cidr in allowed_networks:
        try:
            if addr in ipaddress.ip_network(cidr, strict=False):
                return True
        except ValueError:
            continue
    return False


def _is_request_secure(request: web.Request, trusted_proxies: Any = None) -> bool:
    """Return True if request is TLS-encrypted or forwarded by a trusted HTTPS/WSS proxy.

    Never trusts X-Forwarded-Proto from untrusted TCP peers (prevents header spoofing).
    """
    if request.secure:
        return True
    scheme = getattr(request, "scheme", "")
    if isinstance(scheme, str) and scheme.lower() in ("https", "wss"):
        return True
    direct_ip = _get_direct_peer_ip(request)
    if not _is_trusted_proxy(direct_ip, trusted_proxies):
        return False
    forwarded_proto = request.headers.get("X-Forwarded-Proto", "")
    first_proto = forwarded_proto.split(",", 1)[0].strip().lower()
    return first_proto in ("https", "wss")


class _AuthFailureRateLimiter:
    """Bounded per-IP sliding-window rate limiter for failed WebSocket handshakes."""

    def __init__(
        self,
        max_failures: int = AUTH_RATE_LIMIT_MAX_FAILURES,
        window_seconds: float = AUTH_RATE_LIMIT_WINDOW_SECONDS,
        max_tracked_ips: int = AUTH_RATE_LIMIT_MAX_TRACKED_IPS,
    ) -> None:
        self._max_failures = max_failures
        self._window = window_seconds
        self._max_tracked = max_tracked_ips
        self._failures: dict[str, deque[float]] = {}

    def _prune(self, ip: str, now: float) -> deque[float]:
        bucket = self._failures.get(ip)
        if bucket is None:
            return deque()
        cutoff = now - self._window
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if not bucket:
            self._failures.pop(ip, None)
        return bucket

    def is_limited(self, ip: str) -> bool:
        now = time.monotonic()
        return len(self._prune(ip, now)) >= self._max_failures

    def record_failure(self, ip: str) -> None:
        now = time.monotonic()
        bucket = self._prune(ip, now)
        if ip not in self._failures:
            if len(self._failures) >= self._max_tracked:
                # Evict oldest tracked key to keep memory strictly bounded
                oldest_ip = next(iter(self._failures))
                self._failures.pop(oldest_ip, None)
            self._failures[ip] = bucket
        bucket.append(now)

    def clear(self, ip: str) -> None:
        self._failures.pop(ip, None)


class PeerLinkWebSocketView(HomeAssistantView):
    """Dedicated aiohttp WebSocket endpoint with custom shared-secret auth.

    Never accepts standard Home Assistant API tokens and never exposes standard
    Home Assistant WebSocket or REST APIs.
    """

    url = WS_ENDPOINT
    name = WS_VIEW_NAME
    requires_auth = False

    def __init__(
        self,
        server_peers: dict[str, Any],
        *,
        hass: Any = None,
        rate_limiter: _AuthFailureRateLimiter | None = None,
    ) -> None:
        self._server_peers = server_peers
        self._hass = hass
        self._rate_limiter = rate_limiter or _AuthFailureRateLimiter()

    def _get_trusted_proxies(self) -> Any:
        http_comp = getattr(self._hass, "http", None) if self._hass is not None else None
        return getattr(http_comp, "trusted_proxies", None)

    async def get(self, request: web.Request) -> web.StreamResponse:
        """Authenticate and upgrade an incoming Peer Link WebSocket connection."""
        remote_ip = request.remote or "unknown"
        if self._rate_limiter.is_limited(remote_ip):
            _LOGGER.warning(
                "Rate-limited Peer Link connection attempts from %s", remote_ip
            )
            return web.Response(status=429, text="Too Many Requests")

        peer_id = request.headers.get(HEADER_PEER_ID, "").strip()
        token = request.headers.get(HEADER_PEER_TOKEN, "").strip()

        coordinator = self._server_peers.get(peer_id) if peer_id else None
        expected_secret = (
            coordinator.config.secret if coordinator is not None else _DUMMY_SECRET
        )

        # Always run constant-time comparison even for unknown peer IDs.
        token_valid = bool(token) and hmac.compare_digest(token, expected_secret)
        if coordinator is None or not token_valid:
            self._rate_limiter.record_failure(remote_ip)
            _LOGGER.warning(
                "Rejected unauthorized Peer Link connection attempt from %s",
                remote_ip,
            )
            return web.Response(status=401, text="Unauthorized")

        self._rate_limiter.clear(remote_ip)

        if coordinator.config.allowed_networks and not _is_ip_allowed(
            remote_ip, coordinator.config.allowed_networks
        ):
            _LOGGER.warning(
                "Rejected Peer Link connection for peer %s from %s: IP not in allowed_networks %s",
                peer_id,
                remote_ip,
                coordinator.config.allowed_networks,
            )
            if hasattr(coordinator, "set_last_error"):
                coordinator.set_last_error(
                    f"Blocked connection from {remote_ip} (outside allowed_networks)"
                )
            return web.Response(status=403, text="Network not allowed")

        if not coordinator.config.allow_insecure_ws and not _is_request_secure(
            request, self._get_trusted_proxies()
        ):
            _LOGGER.warning(
                "Rejected non-TLS Peer Link connection for peer %s from %s "
                "(direct_peer=%s scheme=%s xfp=%r; terminate TLS via a trusted proxy "
                "with X-Forwarded-Proto: https/wss or enable allow_insecure_ws for VPN)",
                peer_id,
                remote_ip,
                _get_direct_peer_ip(request),
                getattr(request, "scheme", None),
                request.headers.get("X-Forwarded-Proto"),
            )
            if hasattr(coordinator, "set_last_error"):
                coordinator.set_last_error(
                    f"Rejected plain ws:// from {remote_ip} (enable allow_insecure_ws on server or use wss://)"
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
