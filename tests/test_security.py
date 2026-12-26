"""Security regression tests for Peer Link hardening."""
from __future__ import annotations

import ipaddress
from types import SimpleNamespace

import aiohttp
import pytest

from tests.conftest import load_peer_link_submodule
from tests.test_transport_e2e import FakeHass, _start_ws_server

const = load_peer_link_submodule("const")
policy = load_peer_link_submodule("policy")
protocol = load_peer_link_submodule("protocol")
coordinator_mod = load_peer_link_submodule("coordinator")
ws_view_mod = load_peer_link_submodule("ws_view")
cf_mod = load_peer_link_submodule("config_flow")

SECRET = "z" * 48


def test_peer_config_repr_hides_secret() -> None:
    cfg = policy.PeerConfig.from_mapping("peer_a", {"secret": SECRET})
    assert SECRET not in repr(cfg)


def test_trusted_proxy_check_blocks_spoofed_forwarded_proto() -> None:
    # Untrusted public IP cannot spoof X-Forwarded-Proto: https
    spoofed_req = SimpleNamespace(
        secure=False,
        remote="203.0.113.50",
        headers={"X-Forwarded-Proto": "https"},
    )
    assert ws_view_mod._is_request_secure(spoofed_req, trusted_proxies=None) is False
    assert (
        ws_view_mod._is_request_secure(
            spoofed_req, trusted_proxies=[ipaddress.ip_network("192.168.50.0/24")]
        )
        is False
    )

    # Configured trusted proxy IS accepted
    proxied_req = SimpleNamespace(
        secure=False,
        remote="192.168.50.10",
        headers={"X-Forwarded-Proto": "https"},
    )
    assert (
        ws_view_mod._is_request_secure(
            proxied_req, trusted_proxies=[ipaddress.ip_network("192.168.50.0/24")]
        )
        is True
    )

    # Loopback local reverse proxy IS accepted (both https and wss headers)
    loopback_req = SimpleNamespace(
        secure=False,
        scheme="http",
        remote="127.0.0.1",
        headers={"X-Forwarded-Proto": "https"},
    )
    assert ws_view_mod._is_request_secure(loopback_req, trusted_proxies=None) is True

    # Remote public client IP behind a trusted LAN proxy (TCP peername is proxy IP)
    proxied_wss_req = SimpleNamespace(
        secure=False,
        scheme="http",
        remote="85.160.10.20",
        transport=SimpleNamespace(get_extra_info=lambda k: ("192.168.50.10", 54321)),
        headers={"X-Forwarded-Proto": "wss"},
    )
    assert (
        ws_view_mod._is_request_secure(
            proxied_wss_req, trusted_proxies=[ipaddress.ip_network("192.168.50.0/24")]
        )
        is True
    )


def test_protocol_rejects_oversized_manifest() -> None:
    entities = [
        {
            "entity_id": f"sensor.e_{i}",
            "source_domain": "sensor",
            "target_platform": "sensor",
            "mode": "read_only",
            "name": f"Entity {i}",
        }
        for i in range(const.MAX_MANIFEST_ENTITIES + 1)
    ]
    msg = protocol.encode_message(protocol.build_hello("peer", entities))
    with pytest.raises(protocol.ProtocolError, match="exceeds limit"):
        protocol.parse_message(msg)


@pytest.mark.asyncio
async def test_ws_view_rate_limits_failed_auth() -> None:
    hass = FakeHass()
    cfg = policy.PeerConfig.from_mapping(
        "peer_rl", {"role": "server", "secret": SECRET, "allow_insecure_ws": True}
    )
    coord = coordinator_mod.PeerLinkCoordinator(hass, cfg)
    await coord.async_start()

    limiter = ws_view_mod._AuthFailureRateLimiter(max_failures=3, window_seconds=60.0)
    view = ws_view_mod.PeerLinkWebSocketView({"peer_rl": coord}, rate_limiter=limiter)
    runner, ws_url = await _start_ws_server(view)
    http_url = ws_url.replace("ws://", "http://")

    try:
        async with aiohttp.ClientSession() as session:
            for _ in range(3):
                async with session.get(
                    http_url,
                    headers={
                        const.HEADER_PEER_ID: "peer_rl",
                        const.HEADER_PEER_TOKEN: "bad-token",
                    },
                ) as resp:
                    assert resp.status == 401

            # 4th attempt is rate-limited with 429
            async with session.get(
                http_url,
                headers={
                    const.HEADER_PEER_ID: "peer_rl",
                    const.HEADER_PEER_TOKEN: SECRET,
                },
            ) as resp:
                assert resp.status == 429
    finally:
        await coord.async_stop()
        await runner.cleanup()


@pytest.mark.asyncio
async def test_options_flow_does_not_echo_secret_and_preserves_when_blank() -> None:
    from homeassistant.config_entries import ConfigEntry

    entry = ConfigEntry(
        entry_id="e1",
        unique_id="cabin",
        data={
            "peer_id": "cabin",
            "role": "server",
            "secret": SECRET,
            "allow_insecure_ws": False,
            "entity_prefix": "cabin",
        },
    )
    opts = cf_mod.PeerLinkOptionsFlow()
    opts._config_entry = entry

    form = await opts.async_step_connection()
    # Verify secret is NOT leaked in schema defaults
    schema_defaults = {
        k.schema: k.default() if callable(k.default) else k.default
        for k in form["data_schema"].schema
    }
    assert schema_defaults["secret"] == ""

    # Submitting blank secret keeps existing secret intact
    res = await opts.async_step_connection(
        {
            "role": "server",
            "secret": "",
            "allow_insecure_ws": False,
            "entity_prefix": "new_prefix",
        }
    )
    assert res["type"] == "create_entry"
    assert res["data"]["secret"] == SECRET
    assert res["data"]["entity_prefix"] == "new_prefix"


@pytest.mark.asyncio
async def test_ws_view_enforces_allowed_networks_cidr() -> None:
    """Server peers with allowed_networks reject public/disallowed IPs with 403."""
    from types import SimpleNamespace

    from custom_components.peer_link.const import HEADER_PEER_ID, HEADER_PEER_TOKEN
    from custom_components.peer_link.coordinator import PeerLinkCoordinator
    from custom_components.peer_link.policy import PeerConfig
    from custom_components.peer_link.ws_view import PeerLinkWebSocketView

    secret = "N" * 44
    cfg = PeerConfig.from_mapping(
        "lan_peer",
        {
            "role": "server",
            "secret": secret,
            "allow_insecure_ws": True,
            "allowed_networks": ["192.168.0.0/24"],
        },
    )
    coord = PeerLinkCoordinator(None, cfg)
    view = PeerLinkWebSocketView({"lan_peer": coord})

    # Internet IP arriving via reverse proxy must be rejected even with valid secret
    req = SimpleNamespace(
        headers={HEADER_PEER_ID: "lan_peer", HEADER_PEER_TOKEN: secret},
        remote="203.0.113.55",
        secure=True,
        scheme="https",
        transport=None,
    )
    resp = await view.get(req)
    assert resp.status == 403
    assert "Network not allowed" in resp.text
    assert coord.last_error is not None and "203.0.113.55" in coord.last_error
