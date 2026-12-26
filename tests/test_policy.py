"""Unit tests for the Peer Link policy engine and security rules."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from tests.conftest import load_peer_link_submodule

const = load_peer_link_submodule("const")
policy = load_peer_link_submodule("policy")

VALID_SECRET = "a" * 43


class FakeEntityRegistry:
    def __init__(self, entries: dict[str, SimpleNamespace]) -> None:
        self._entries = entries

    def async_get(self, entity_id: str) -> SimpleNamespace | None:
        return self._entries.get(entity_id)


def test_target_platform_mapping() -> None:
    assert policy.resolve_target_platform("sensor", "read_only") == "sensor"
    assert policy.resolve_target_platform("binary_sensor", "read_only") == "binary_sensor"
    assert policy.resolve_target_platform("switch", "read_only") == "binary_sensor"
    assert policy.resolve_target_platform("light", "read_only") == "binary_sensor"
    assert policy.resolve_target_platform("lock", "read_only") == "binary_sensor"
    assert policy.resolve_target_platform("cover", "read_only") == "binary_sensor"
    assert policy.resolve_target_platform("alarm_control_panel", "read_only") == "sensor"
    assert policy.resolve_target_platform("climate", "read_only") == "sensor"
    assert policy.resolve_target_platform("weather", "read_only") == "sensor"

    assert policy.resolve_target_platform("script", "execute") == "button"
    assert policy.resolve_target_platform("automation", "execute") == "button"

    for domain in ("switch", "light", "climate", "cover", "lock", "alarm_control_panel"):
        assert policy.resolve_target_platform(domain, "read_write") == domain

    with pytest.raises(policy.PolicyConfigError):
        policy.resolve_target_platform("light", "execute")
    with pytest.raises(policy.PolicyConfigError):
        policy.resolve_target_platform("sensor", "read_write")


def test_secret_and_ws_url_validation() -> None:
    with pytest.raises(policy.PolicyConfigError):
        policy.validate_secret("too-short")
    assert policy.validate_secret(VALID_SECRET) == VALID_SECRET

    assert (
        policy.validate_ws_url("wss://ha.example.com/api/peer_link/ws")
        == "wss://ha.example.com/api/peer_link/ws"
    )
    with pytest.raises(policy.PolicyConfigError, match="Plain ws:// is disabled"):
        policy.validate_ws_url("ws://10.0.0.2:8123/api/peer_link/ws")
    assert (
        policy.validate_ws_url(
            "ws://10.0.0.2:8123/api/peer_link/ws", allow_insecure_ws=True
        )
        == "ws://10.0.0.2:8123/api/peer_link/ws"
    )
    with pytest.raises(policy.PolicyConfigError):
        policy.validate_ws_url("https://ha.example.com/api/peer_link/ws")


def test_default_deny_service_and_payload_allowlist() -> None:
    ep = policy.ExportPolicy.from_list(
        [
            {
                "entity_id": "alarm_control_panel.jablotron_house",
                "mode": "read_only",
                "attributes": ["changed_by"],
            },
            {
                "entity_id": "light.hallway",
                "mode": "read_write",
                "allowed_services": {
                    "turn_on": ["brightness", "color_temp_kelvin"],
                    "turn_off": [],
                },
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
        ]
    )

    # Unexported entity denied
    with pytest.raises(policy.PolicyViolationError):
        ep.validate_service_call("switch.secret_valve", "turn_on", {})

    # Read-only entity denied
    with pytest.raises(policy.PolicyViolationError):
        ep.validate_service_call("alarm_control_panel.jablotron_house", "alarm_disarm", {})

    # Allowed service + allowed keys pass, target entity_id injected locally
    call = ep.validate_service_call(
        "light.hallway", "turn_on", {"brightness": 180, "color_temp_kelvin": 3000}
    )
    assert call.domain == "light"
    assert call.service == "turn_on"
    assert call.data == {
        "brightness": 180,
        "color_temp_kelvin": 3000,
        "entity_id": "light.hallway",
    }

    # Disallowed payload key denied
    with pytest.raises(policy.PolicyViolationError):
        ep.validate_service_call("light.hallway", "turn_on", {"rgb_color": [255, 0, 0]})

    # Disallowed service denied
    with pytest.raises(policy.PolicyViolationError):
        ep.validate_service_call("light.hallway", "toggle", {})

    # Mismatched domain prefix denied
    with pytest.raises(policy.PolicyViolationError):
        ep.validate_service_call("light.hallway", "switch.turn_on", {})

    # Remote cannot inject entity_id / area_id / device_id
    with pytest.raises(policy.PolicyViolationError):
        ep.validate_service_call(
            "light.hallway", "turn_on", {"entity_id": "light.other"}
        )

    # Numeric bounds enforced (including NaN, inf, bool)
    ok_temp = ep.validate_service_call(
        "climate.living_room", "set_temperature", {"temperature": 21.5}
    )
    assert ok_temp.data == {"temperature": 21.5, "entity_id": "climate.living_room"}

    for bad_temp in (15.9, 24.1, float("nan"), float("inf"), True, "21"):
        with pytest.raises(policy.PolicyViolationError):
            ep.validate_service_call(
                "climate.living_room", "set_temperature", {"temperature": bad_temp}
            )


def test_execute_mode_enforces_skip_condition_false_by_default() -> None:
    ep = policy.ExportPolicy.from_list(
        [
            {
                "entity_id": "automation.night_mode_sync",
                "mode": "execute",
                "force_skip_condition": False,
            },
            {
                "entity_id": "script.good_night",
                "mode": "execute",
            },
        ]
    )

    # Automation trigger injects skip_condition: False
    call = ep.validate_service_call("automation.night_mode_sync", "trigger", {})
    assert call.domain == "automation"
    assert call.service == "trigger"
    assert call.data == {
        "entity_id": "automation.night_mode_sync",
        "skip_condition": False,
    }

    # Attempting to bypass local conditions is rejected
    with pytest.raises(policy.PolicyViolationError):
        ep.validate_service_call(
            "automation.night_mode_sync", "trigger", {"skip_condition": True}
        )

    # Turning off automation or script is forbidden
    with pytest.raises(policy.PolicyViolationError):
        ep.validate_service_call("automation.night_mode_sync", "turn_off", {})
    with pytest.raises(policy.PolicyViolationError):
        ep.validate_service_call("script.good_night", "turn_off", {})

    # Script execution works
    sc = ep.validate_service_call("script.good_night", "turn_on", {})
    assert sc.domain == "script"
    assert sc.service == "turn_on"
    assert sc.data == {"entity_id": "script.good_night"}


def test_attribute_allowlist_blocks_sensitive_attributes() -> None:
    ep = policy.ExportPolicy.from_list(
        [
            {
                "entity_id": "alarm_control_panel.jablotron_house",
                "mode": "read_only",
                "attributes": ["changed_by"],
            }
        ]
    )

    filtered = ep.filter_state_attributes(
        "alarm_control_panel.jablotron_house",
        {
            "changed_by": "Jaroslav",
            "code": "1234",
            "code_format": "number",
            "pin": "9999",
            "friendly_name": "House Alarm",
        },
    )
    assert filtered == {"changed_by": "Jaroslav"}


def test_anti_loop_protection_rejects_peer_link_entities() -> None:
    ep = policy.ExportPolicy.from_list(
        [
            {"entity_id": "sensor.local_temp", "mode": "read_only"},
            {"entity_id": "sensor.remote_temp", "mode": "read_only"},
        ]
    )
    registry = FakeEntityRegistry(
        {
            "sensor.local_temp": SimpleNamespace(platform="zha"),
            "sensor.remote_temp": SimpleNamespace(platform=const.DOMAIN),
        }
    )

    safe_policy, rejected = ep.filter_anti_loop(registry)
    assert rejected == ["sensor.remote_temp"]
    assert safe_policy.entity_ids == ["sensor.local_temp"]


def test_import_policy_consumer_filtering() -> None:
    imp = policy.ImportPolicy.from_dict(
        {
            "include": ["sensor.temp_*", "light.*"],
            "exclude": ["sensor.temp_debug_*"],
            "allowed_modes": ["read_only", "read_write"],
        }
    )

    assert imp.allows("sensor.temp_living", "read_only") is True
    assert imp.allows("sensor.temp_debug_cpu", "read_only") is False
    assert imp.allows("light.hallway", "read_write") is True
    assert imp.allows("switch.pump", "read_write") is False
    assert imp.allows("light.hallway", "execute") is False


def test_peer_config_yaml_defaults_match_handoff_contract() -> None:
    cfg = policy.PeerConfig.from_mapping(
        "instance_b",
        {
            "secret": VALID_SECRET,
            "exports": [
                {
                    "entity_id": "alarm_control_panel.jablotron_house",
                    "mode": "read_only",
                    "attributes": ["changed_by"],
                }
            ],
        },
    )
    assert cfg.peer_id == "instance_b"
    assert cfg.role == "server"
    assert cfg.entity_prefix == "instance_b"
    assert cfg.allow_insecure_ws is False
    assert cfg.import_policy.allows("sensor.anything", "read_only") is True

    # Empty prefix is preserved
    cfg_no_prefix = policy.PeerConfig.from_mapping(
        "instance_b",
        {"secret": VALID_SECRET, "entity_prefix": ""},
    )
    assert cfg_no_prefix.entity_prefix == ""
