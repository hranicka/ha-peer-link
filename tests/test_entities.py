"""Unit tests for all native Peer Link entity platforms."""
from __future__ import annotations

from typing import Any

from homeassistant.components.alarm_control_panel import (
    AlarmControlPanelEntityFeature,
    AlarmControlPanelState,
)
from homeassistant.components.climate import ClimateEntityFeature, HVACMode
from homeassistant.components.cover import CoverEntityFeature
from homeassistant.components.light import ColorMode
from homeassistant.components.lock import LockEntityFeature
import pytest

from tests.conftest import load_peer_link_submodule

coord_mod = load_peer_link_submodule("coordinator")
load_peer_link_submodule("entity")
sensor_mod = load_peer_link_submodule("sensor")
bs_mod = load_peer_link_submodule("binary_sensor")
btn_mod = load_peer_link_submodule("button")
sw_mod = load_peer_link_submodule("switch")
light_mod = load_peer_link_submodule("light")
climate_mod = load_peer_link_submodule("climate")
cover_mod = load_peer_link_submodule("cover")
lock_mod = load_peer_link_submodule("lock")
alarm_mod = load_peer_link_submodule("alarm_control_panel")


class FakeCoordinator:
    def __init__(self, peer_id: str = "cabin", entity_prefix: str = "cabin") -> None:
        self.peer_id = peer_id
        self.entity_prefix = entity_prefix
        self.connected = True
        self.descriptors: dict[str, coord_mod.RemoteEntityDescriptor] = {}
        self.states: dict[str, coord_mod.RemoteEntityState] = {}
        self.calls: list[tuple[str, str, dict[str, Any]]] = []

    def add(
        self,
        desc: coord_mod.RemoteEntityDescriptor,
        state: str | None = None,
        attrs: dict[str, Any] | None = None,
    ) -> coord_mod.RemoteEntityDescriptor:
        self.descriptors[desc.entity_id] = desc
        self.states[desc.entity_id] = coord_mod.RemoteEntityState(
            state=state, attributes=dict(attrs or {})
        )
        return desc

    def is_entity_available(self, remote_entity_id: str) -> bool:
        return self.connected and remote_entity_id in self.descriptors

    def get_descriptor(self, remote_entity_id: str):
        return self.descriptors.get(remote_entity_id)

    def get_state(self, remote_entity_id: str):
        return self.states.get(remote_entity_id, coord_mod.RemoteEntityState())

    def add_entity_listener(self, remote_entity_id: str, listener):
        return lambda: None

    async def async_call_remote_service(
        self, remote_entity_id: str, service: str, data: dict[str, Any] | None = None
    ) -> None:
        self.calls.append((remote_entity_id, service, dict(data or {})))


def test_prefix_and_device_grouping() -> None:
    coord = FakeCoordinator(peer_id="cabin", entity_prefix="cabin")
    desc = coord.add(
        coord_mod.RemoteEntityDescriptor(
            entity_id="sensor.living_temp",
            source_domain="sensor",
            target_platform="sensor",
            mode="read_only",
            name="Living Temp",
            unit_of_measurement="°C",
            state_class="measurement",
        ),
        state="21.4",
    )
    ent = sensor_mod.PeerLinkSensor(coord, desc)
    assert ent.unique_id == "cabin__sensor.living_temp"
    assert ent.name == "cabin Living Temp"
    assert ent.suggested_object_id == "cabin_living_temp"
    assert ent.device_info["identifiers"] == {("peer_link", "cabin")}
    assert ent.native_value == 21.4
    assert ent.available is True

    coord.connected = False
    assert ent.available is False

    # Empty prefix keeps remote name & object_id unprefixed
    coord_no_prefix = FakeCoordinator(peer_id="cabin", entity_prefix="")
    desc2 = coord_no_prefix.add(desc, state="21.4")
    ent2 = sensor_mod.PeerLinkSensor(coord_no_prefix, desc2)
    assert ent2.name == "Living Temp"
    assert ent2.suggested_object_id == "living_temp"


def test_ro_binary_sensor_projections() -> None:
    coord = FakeCoordinator()
    lock_desc = coord.add(
        coord_mod.RemoteEntityDescriptor(
            entity_id="lock.front_door",
            source_domain="lock",
            target_platform="binary_sensor",
            mode="read_only",
            name="Front Door",
            device_class="lock",
        ),
        state="locked",
    )
    lock_bs = bs_mod.PeerLinkBinarySensor(coord, lock_desc)
    assert lock_bs.is_on is False
    coord.states["lock.front_door"].state = "unlocked"
    assert lock_bs.is_on is True

    sw_desc = coord.add(
        coord_mod.RemoteEntityDescriptor(
            entity_id="switch.boiler",
            source_domain="switch",
            target_platform="binary_sensor",
            mode="read_only",
            name="Boiler",
        ),
        state="on",
    )
    sw_bs = bs_mod.PeerLinkBinarySensor(coord, sw_desc)
    assert sw_bs.is_on is True


@pytest.mark.asyncio
async def test_execute_buttons_and_rw_platforms() -> None:
    coord = FakeCoordinator()

    # Execute automation button always sends skip_condition=False
    auto_desc = coord.add(
        coord_mod.RemoteEntityDescriptor(
            entity_id="automation.night_sync",
            source_domain="automation",
            target_platform="button",
            mode="execute",
            name="Night Sync",
        )
    )
    auto_btn = btn_mod.PeerLinkButton(coord, auto_desc)
    await auto_btn.async_press()
    assert coord.calls[-1] == ("automation.night_sync", "trigger", {"skip_condition": False})

    # Execute script button calls script.turn_on
    script_desc = coord.add(
        coord_mod.RemoteEntityDescriptor(
            entity_id="script.good_night",
            source_domain="script",
            target_platform="button",
            mode="execute",
            name="Good Night",
        )
    )
    script_btn = btn_mod.PeerLinkButton(coord, script_desc)
    await script_btn.async_press()
    assert coord.calls[-1] == ("script.good_night", "turn_on", {})

    # RW switch
    sw_desc = coord.add(
        coord_mod.RemoteEntityDescriptor(
            entity_id="switch.pump",
            source_domain="switch",
            target_platform="switch",
            mode="read_write",
            name="Pump",
            allowed_services={"turn_on": [], "turn_off": []},
        ),
        state="off",
    )
    sw = sw_mod.PeerLinkSwitch(coord, sw_desc)
    assert sw.is_on is False
    await sw.async_turn_on()
    assert coord.calls[-1] == ("switch.pump", "turn_on", {})

    # RW light reflects allowed color modes & strips disallowed keys
    light_desc = coord.add(
        coord_mod.RemoteEntityDescriptor(
            entity_id="light.hallway",
            source_domain="light",
            target_platform="light",
            mode="read_write",
            name="Hallway",
            allowed_services={"turn_on": ["brightness", "color_temp_kelvin"], "turn_off": []},
        ),
        state="on",
        attrs={"brightness": 150, "color_temp_kelvin": 3200},
    )
    light = light_mod.PeerLinkLight(coord, light_desc)
    assert light.supported_color_modes == {ColorMode.COLOR_TEMP}
    assert light.brightness == 150
    await light.async_turn_on(brightness=200, rgb_color=(255, 0, 0))
    assert coord.calls[-1] == ("light.hallway", "turn_on", {"brightness": 200})

    # RW climate reflects bounds & features
    clim_desc = coord.add(
        coord_mod.RemoteEntityDescriptor(
            entity_id="climate.living_room",
            source_domain="climate",
            target_platform="climate",
            mode="read_write",
            name="Living Room",
            allowed_services={
                "set_temperature": ["temperature"],
                "set_hvac_mode": ["hvac_mode"],
            },
            bounds={"temperature": {"min": 16.0, "max": 24.0}},
            capabilities={"hvac_modes": ["off", "heat"]},
        ),
        state="heat",
        attrs={"current_temperature": 21.0, "temperature": 22.0},
    )
    clim = climate_mod.PeerLinkClimate(coord, clim_desc)
    assert clim.min_temp == 16.0
    assert clim.max_temp == 24.0
    assert clim.native_current_temperature == 21.0
    assert clim.native_target_temperature == 22.0
    assert clim.hvac_mode == HVACMode.HEAT
    assert clim.supported_features == ClimateEntityFeature.TARGET_TEMPERATURE
    await clim.async_set_temperature(temperature=21.5)
    assert coord.calls[-1] == ("climate.living_room", "set_temperature", {"temperature": 21.5})

    # RW cover
    cov_desc = coord.add(
        coord_mod.RemoteEntityDescriptor(
            entity_id="cover.garage",
            source_domain="cover",
            target_platform="cover",
            mode="read_write",
            name="Garage",
            allowed_services={"open_cover": [], "close_cover": [], "set_cover_position": ["position"]},
        ),
        state="open",
        attrs={"current_position": 80},
    )
    cov = cover_mod.PeerLinkCover(coord, cov_desc)
    assert cov.supported_features == (
        CoverEntityFeature.OPEN | CoverEntityFeature.CLOSE | CoverEntityFeature.SET_POSITION
    )
    assert cov.current_cover_position == 80
    await cov.async_set_cover_position(position=50)
    assert coord.calls[-1] == ("cover.garage", "set_cover_position", {"position": 50})

    # RW lock
    lock_desc = coord.add(
        coord_mod.RemoteEntityDescriptor(
            entity_id="lock.front_door",
            source_domain="lock",
            target_platform="lock",
            mode="read_write",
            name="Front Door",
            allowed_services={"lock": [], "unlock": [], "open": []},
        ),
        state="locked",
    )
    lock = lock_mod.PeerLinkLock(coord, lock_desc)
    assert lock.is_locked is True
    assert lock.supported_features == LockEntityFeature.OPEN
    await lock.async_unlock()
    assert coord.calls[-1] == ("lock.front_door", "unlock", {})

    # RW alarm_control_panel
    alarm_desc = coord.add(
        coord_mod.RemoteEntityDescriptor(
            entity_id="alarm_control_panel.house",
            source_domain="alarm_control_panel",
            target_platform="alarm_control_panel",
            mode="read_write",
            name="House Alarm",
            allowed_services={"alarm_arm_away": [], "alarm_disarm": ["code"]},
        ),
        state="armed_away",
    )
    alarm = alarm_mod.PeerLinkAlarmControlPanel(coord, alarm_desc)
    assert alarm.alarm_state == AlarmControlPanelState.ARMED_AWAY
    assert alarm.supported_features == AlarmControlPanelEntityFeature.ARM_AWAY
    await alarm.async_alarm_disarm(code="1234")
    assert coord.calls[-1] == ("alarm_control_panel.house", "alarm_disarm", {"code": "1234"})
    await alarm.async_alarm_arm_away(code="1234")
    # code not in allowed_services for alarm_arm_away -> stripped
    assert coord.calls[-1] == ("alarm_control_panel.house", "alarm_arm_away", {})
