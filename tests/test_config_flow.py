"""Tests for Peer Link hybrid UI Config Flow, Options Flow, and YAML schema."""
from __future__ import annotations

from types import SimpleNamespace

from homeassistant.config_entries import SOURCE_IMPORT, ConfigEntry
import pytest
import voluptuous as vol

from tests.conftest import load_peer_link_submodule

const = load_peer_link_submodule("const")
cf_mod = load_peer_link_submodule("config_flow")
init_mod = load_peer_link_submodule("__init__")

SECRET = "k" * 44


@pytest.mark.asyncio
async def test_ui_config_flow_server_and_client_validation() -> None:
    flow = cf_mod.PeerLinkConfigFlow()

    # Initial form renders
    form = await flow.async_step_user()
    assert form["type"] == "form"
    assert form["step_id"] == "user"

    # Rejects insecure ws:// without allow_insecure_ws
    err_form = await flow.async_step_user(
        {
            "peer_id": "cabin",
            "role": "client",
            "secret": SECRET,
            "url": "ws://10.0.0.5:8123/api/peer_link/ws",
            "allow_insecure_ws": False,
        }
    )
    assert err_form["type"] == "form"
    assert err_form["errors"]["base"] == "invalid_config"

    # Valid wss:// client creates entry with default prefix = peer_id
    created = await flow.async_step_user(
        {
            "peer_id": "cabin",
            "role": "client",
            "secret": SECRET,
            "url": "wss://cabin.example.com/api/peer_link/ws",
            "allow_insecure_ws": False,
            "entity_prefix": "",
        }
    )
    assert created["type"] == "create_entry"
    assert created["data"]["peer_id"] == "cabin"
    assert created["data"]["entity_prefix"] == "cabin"
    assert created["data"]["role"] == "client"


@pytest.mark.asyncio
async def test_options_flow_exports_anti_loop_and_imports() -> None:
    entry = ConfigEntry(
        entry_id="entry-1",
        unique_id="cabin",
        data={
            "peer_id": "cabin",
            "role": "server",
            "secret": SECRET,
            "allow_insecure_ws": False,
            "entity_prefix": "cabin",
            "exports": [],
            "imports": {"include": ["*"], "exclude": [], "allowed_modes": ["read_only", "read_write", "execute"]},
        },
    )
    opts = cf_mod.PeerLinkOptionsFlow()
    opts._config_entry = entry
    opts.hass = SimpleNamespace(
        entity_registry=SimpleNamespace(
            async_get=lambda eid: SimpleNamespace(platform=const.DOMAIN)
            if eid == "sensor.from_peer"
            else SimpleNamespace(platform="zha")
        )
    )

    menu = await opts.async_step_init()
    assert menu["type"] == "menu"
    assert "add_export" in menu["menu_options"]

    # Anti-loop blocks re-exporting peer_link entities right in the UI
    loop_res = await opts.async_step_add_export(
        {"entity_id": "sensor.from_peer", "mode": "read_only"}
    )
    assert loop_res["type"] == "form"
    assert loop_res["errors"]["base"] == "anti_loop"

    # Adding a RW climate with bounds succeeds
    ok_export = await opts.async_step_add_export(
        {
            "entity_id": "climate.living_room",
            "mode": "read_write",
            "allowed_services": '{"set_temperature": ["temperature"]}',
            "bounds": '{"temperature": {"min": 17, "max": 23}}',
        }
    )
    assert ok_export["type"] == "create_entry"
    assert ok_export["data"]["exports"][0]["entity_id"] == "climate.living_room"
    assert ok_export["data"]["exports"][0]["bounds"] == {
        "temperature": {"min": 17.0, "max": 23.0}
    }

    # Consumer import filtering options
    imp_res = await opts.async_step_imports(
        {
            "include": "sensor.temp_*, light.hallway",
            "exclude": "sensor.temp_debug_*",
            "allowed_modes": ["read_only", "read_write"],
        }
    )
    assert imp_res["type"] == "create_entry"
    assert imp_res["data"]["imports"]["include"] == ["sensor.temp_*", "light.hallway"]
    assert imp_res["data"]["imports"]["exclude"] == ["sensor.temp_debug_*"]


@pytest.mark.asyncio
async def test_yaml_managed_entry_options_flow_and_validates_schema() -> None:
    yaml_entry = ConfigEntry(
        entry_id="entry-yaml",
        unique_id="instance_b",
        source=SOURCE_IMPORT,
        data={"peer_id": "instance_b", "role": "server", "secret": SECRET},
    )
    opts = cf_mod.PeerLinkOptionsFlow()
    opts._config_entry = yaml_entry
    menu = await opts.async_step_init()
    assert menu["type"] == "menu"
    assert "connection" in menu["menu_options"]

    # Saving import filters from Options Flow works for YAML-managed peers too
    res = await opts.async_step_imports(
        {
            "include": "sensor.*",
            "exclude": "sensor.debug_*",
            "allowed_modes": ["read_only"],
        }
    )
    assert res["type"] == "create_entry"
    assert res["data"]["imports"]["include"] == ["sensor.*"]
    assert res["data"]["imports"]["exclude"] == ["sensor.debug_*"]
    assert res["data"]["imports"]["allowed_modes"] == ["read_only"]

    # Validate full handoff YAML schema
    validated = init_mod.CONFIG_SCHEMA(
        {
            "peer_link": {
                "peers": {
                    "instance_b": {
                        "secret": SECRET,
                        "exports": [
                            {
                                "entity_id": "alarm_control_panel.jablotron_house",
                                "mode": "read_only",
                                "attributes": ["changed_by"],
                            },
                            {
                                "entity_id": "automation.night_mode_sync",
                                "mode": "execute",
                                "force_skip_condition": False,
                            },
                        ],
                    }
                }
            }
        }
    )
    assert "instance_b" in validated["peer_link"]["peers"]

    with pytest.raises(vol.Invalid):
        init_mod.CONFIG_SCHEMA({"peer_link": {"peers": {"bad": {"secret": "short"}}}})
