"""End-to-end tests for live aiohttp WebSocket server <-> client transport."""
from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any

import aiohttp
from aiohttp import web
from homeassistant.core import Event, State
from homeassistant.exceptions import HomeAssistantError
import pytest

from tests.conftest import load_peer_link_submodule

const = load_peer_link_submodule("const")
policy = load_peer_link_submodule("policy")
coordinator_mod = load_peer_link_submodule("coordinator")
ws_view_mod = load_peer_link_submodule("ws_view")
client_mod = load_peer_link_submodule("client")

SECRET = "s" * 48


class FakeStates:
    def __init__(self, initial: dict[str, State] | None = None) -> None:
        self._states: dict[str, State] = dict(initial or {})
        self._listeners: list[tuple[set[str], Any]] = []

    def get(self, entity_id: str) -> State | None:
        return self._states.get(entity_id)

    def set(self, entity_id: str, state: str, attributes: dict[str, Any] | None = None) -> None:
        old_state = self._states.get(entity_id)
        new_state = State(entity_id, state, dict(attributes or {}))
        self._states[entity_id] = new_state
        event = Event(
            "state_changed",
            {"entity_id": entity_id, "old_state": old_state, "new_state": new_state},
        )
        for tracked_ids, cb in list(self._listeners):
            if entity_id in tracked_ids:
                cb(event)

    def track(self, entity_ids: list[str], cb: Any):
        entry = (set(entity_ids), cb)
        self._listeners.append(entry)

        def _unsub() -> None:
            if entry in self._listeners:
                self._listeners.remove(entry)

        return _unsub


class FakeServices:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, dict[str, Any]]] = []

    async def async_call(
        self, domain: str, service: str, data: dict[str, Any], blocking: bool = False
    ) -> None:
        self.calls.append((domain, service, dict(data)))


class FakeEntityRegistry:
    def __init__(self, platforms: dict[str, str] | None = None) -> None:
        self._platforms = dict(platforms or {})

    def async_get(self, entity_id: str) -> SimpleNamespace | None:
        platform = self._platforms.get(entity_id)
        return SimpleNamespace(platform=platform) if platform else None


class FakeHass:
    def __init__(
        self,
        states: dict[str, State] | None = None,
        registry_platforms: dict[str, str] | None = None,
        client_session: aiohttp.ClientSession | None = None,
    ) -> None:
        self.states = FakeStates(states)
        self.services = FakeServices()
        self.entity_registry = FakeEntityRegistry(registry_platforms)
        self.client_session = client_session
        self.tracked_entity_sets: list[list[str]] = []

    def track_state_changes(self, entity_ids: list[str], action: Any):
        self.tracked_entity_sets.append(list(entity_ids))
        return self.states.track(entity_ids, action)


async def _wait_until(predicate, timeout: float = 3.0) -> None:
    deadline = asyncio.get_running_loop().time() + timeout
    while not predicate():
        if asyncio.get_running_loop().time() > deadline:
            raise AssertionError("Condition not met within timeout")
        await asyncio.sleep(0.02)


async def _start_ws_server(view: ws_view_mod.PeerLinkWebSocketView):
    app = web.Application()
    app.router.add_get(const.WS_ENDPOINT, view.get)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]
    return runner, f"ws://127.0.0.1:{port}{const.WS_ENDPOINT}"


@pytest.mark.asyncio
async def test_bidirectional_e2e_policy_and_fail_safe_disconnect() -> None:
    hass_a = FakeHass(
        states={
            "alarm_control_panel.jablotron_house": State(
                "alarm_control_panel.jablotron_house",
                "armed_away",
                {"changed_by": "Jaroslav", "code": "9999", "friendly_name": "House Alarm"},
            ),
            "climate.living_room": State(
                "climate.living_room",
                "heat",
                {
                    "current_temperature": 21.0,
                    "temperature": 22.0,
                    "hvac_modes": ["off", "heat"],
                    "friendly_name": "Living Room",
                },
            ),
            "automation.night_mode_sync": State(
                "automation.night_mode_sync",
                "on",
                {"friendly_name": "Night Mode Sync"},
            ),
            "sensor.loop_entity": State("sensor.loop_entity", "42", {}),
        },
        registry_platforms={
            "sensor.loop_entity": const.DOMAIN,
            "climate.living_room": "zwave_js",
        },
    )

    cfg_a = policy.PeerConfig.from_mapping(
        "instance_b",
        {
            "role": "server",
            "secret": SECRET,
            "allow_insecure_ws": True,
            "exports": [
                {
                    "entity_id": "alarm_control_panel.jablotron_house",
                    "mode": "read_only",
                    "attributes": ["changed_by"],
                },
                {
                    "entity_id": "climate.living_room",
                    "mode": "read_write",
                    "allowed_services": {
                        "set_temperature": ["temperature"],
                        "set_hvac_mode": ["hvac_mode"],
                    },
                    "bounds": {"temperature": {"min": 16.0, "max": 24.0}},
                },
                {
                    "entity_id": "automation.night_mode_sync",
                    "mode": "execute",
                    "force_skip_condition": False,
                },
                {
                    "entity_id": "sensor.loop_entity",
                    "mode": "read_only",
                },
            ],
            "imports": {
                "include": ["sensor.*"],
                "exclude": ["sensor.ignored_*"],
            },
        },
    )
    coord_a = coordinator_mod.PeerLinkCoordinator(hass_a, cfg_a)
    await coord_a.async_start()

    # Anti-loop blocked sensor.loop_entity and subscription is strictly scoped
    assert coord_a.rejected_loop_entities == ["sensor.loop_entity"]
    assert hass_a.tracked_entity_sets == [
        [
            "alarm_control_panel.jablotron_house",
            "climate.living_room",
            "automation.night_mode_sync",
        ]
    ]

    server_peers = {"instance_b": coord_a}
    view = ws_view_mod.PeerLinkWebSocketView(server_peers)
    runner, ws_url = await _start_ws_server(view)

    async with aiohttp.ClientSession() as session:
        hass_b = FakeHass(
            states={
                "sensor.cabin_temp": State(
                    "sensor.cabin_temp",
                    "18.5",
                    {"unit_of_measurement": "°C", "friendly_name": "Cabin Temp"},
                ),
                "sensor.ignored_debug": State("sensor.ignored_debug", "99", {}),
            },
            client_session=session,
        )
        cfg_b = policy.PeerConfig.from_mapping(
            "instance_a",
            {
                "role": "client",
                "client_id": "instance_b",
                "url": ws_url,
                "secret": SECRET,
                "allow_insecure_ws": True,
                "exports": [
                    {"entity_id": "sensor.cabin_temp", "mode": "read_only"},
                    {"entity_id": "sensor.ignored_debug", "mode": "read_only"},
                ],
            },
        )
        coord_b = coordinator_mod.PeerLinkCoordinator(hass_b, cfg_b)
        await coord_b.async_start()

        discovered_on_b: list[str] = []
        coord_b.register_platform_callback(
            "sensor", lambda descs: discovered_on_b.extend(d.entity_id for d in descs)
        )

        client = client_mod.PeerLinkClient(hass_b, coord_b, min_delay=0.05, max_delay=0.2)
        client.start()

        try:
            await _wait_until(lambda: coord_a.connected and coord_b.connected)

            # Symmetric state exchange: B received A's entities (without loop entity or code attr)
            assert discovered_on_b == ["alarm_control_panel.jablotron_house"]
            assert coord_b.get_descriptor("sensor.loop_entity") is None
            alarm_state = coord_b.get_state("alarm_control_panel.jablotron_house")
            assert alarm_state.state == "armed_away"
            assert alarm_state.attributes == {"changed_by": "Jaroslav"}
            assert "code" not in alarm_state.attributes

            # Symmetric state exchange: A received B's entities respecting A's consumer import filter
            assert coord_a.get_descriptor("sensor.cabin_temp") is not None
            assert coord_a.get_descriptor("sensor.ignored_debug") is None
            assert coord_a.get_state("sensor.cabin_temp").state == "18.5"

            # Live state_changed flows in both directions
            hass_a.states.set(
                "alarm_control_panel.jablotron_house",
                "disarmed",
                {"changed_by": "Marti", "code": "0000"},
            )
            await _wait_until(
                lambda: coord_b.get_state("alarm_control_panel.jablotron_house").state == "disarmed"
            )
            assert coord_b.get_state("alarm_control_panel.jablotron_house").attributes == {
                "changed_by": "Marti"
            }

            hass_b.states.set("sensor.cabin_temp", "19.2", {"unit_of_measurement": "°C"})
            await _wait_until(lambda: coord_a.get_state("sensor.cabin_temp").state == "19.2")

            # Allowed RW service call succeeds
            await coord_b.async_call_remote_service(
                "climate.living_room", "set_temperature", {"temperature": 20.5}
            )
            assert hass_a.services.calls[-1] == (
                "climate",
                "set_temperature",
                {"temperature": 20.5, "entity_id": "climate.living_room"},
            )

            # Out-of-bounds call rejected by owner policy
            with pytest.raises(HomeAssistantError, match="exceeds allowed maximum"):
                await coord_b.async_call_remote_service(
                    "climate.living_room", "set_temperature", {"temperature": 30.0}
                )

            # Read-only entity call rejected
            with pytest.raises(HomeAssistantError, match="read-only"):
                await coord_b.async_call_remote_service(
                    "alarm_control_panel.jablotron_house", "alarm_disarm", {}
                )

            # Execute automation enforces skip_condition: False
            await coord_b.async_call_remote_service(
                "automation.night_mode_sync", "trigger", {}
            )
            assert hass_a.services.calls[-1] == (
                "automation",
                "trigger",
                {"entity_id": "automation.night_mode_sync", "skip_condition": False},
            )
            with pytest.raises(HomeAssistantError, match="skip_condition"):
                await coord_b.async_call_remote_service(
                    "automation.night_mode_sync", "trigger", {"skip_condition": True}
                )

            # Fail-safe availability: stopping server immediately marks remote entities unavailable
            assert coord_b.is_entity_available("climate.living_room") is True
            await client.async_stop()
            await _wait_until(lambda: not coord_b.is_entity_available("climate.living_room"))
            assert coord_b.connected is False
            await _wait_until(lambda: not coord_a.is_entity_available("sensor.cabin_temp"))
            assert coord_a.connected is False
        finally:
            await client.async_stop()
            await coord_b.async_stop()
            await coord_a.async_stop()
            await runner.cleanup()


@pytest.mark.asyncio
async def test_server_auth_and_tls_enforcement() -> None:
    hass = FakeHass()
    cfg = policy.PeerConfig.from_mapping(
        "peer_secure",
        {"role": "server", "secret": SECRET, "allow_insecure_ws": False},
    )
    coord = coordinator_mod.PeerLinkCoordinator(hass, cfg)
    await coord.async_start()

    view = ws_view_mod.PeerLinkWebSocketView({"peer_secure": coord})
    runner, ws_url = await _start_ws_server(view)

    try:
        async with aiohttp.ClientSession() as session:
            # Missing headers -> 401
            async with session.get(ws_url.replace("ws://", "http://")) as resp:
                assert resp.status == 401

            # Wrong secret -> 401
            async with session.get(
                ws_url.replace("ws://", "http://"),
                headers={const.HEADER_PEER_ID: "peer_secure", const.HEADER_PEER_TOKEN: "wrong"},
            ) as resp:
                assert resp.status == 401

            # Valid secret over plain HTTP without X-Forwarded-Proto -> 403 TLS required
            async with session.get(
                ws_url.replace("ws://", "http://"),
                headers={const.HEADER_PEER_ID: "peer_secure", const.HEADER_PEER_TOKEN: SECRET},
            ) as resp:
                assert resp.status == 403

            # Valid secret with reverse-proxy X-Forwarded-Proto: https upgrades cleanly
            async with session.ws_connect(
                ws_url,
                headers={
                    const.HEADER_PEER_ID: "peer_secure",
                    const.HEADER_PEER_TOKEN: SECRET,
                    "X-Forwarded-Proto": "https",
                },
            ) as ws:
                first_msg = await ws.receive_json()
                assert first_msg["type"] == "hello"
    finally:
        await coord.async_stop()
        await runner.cleanup()
