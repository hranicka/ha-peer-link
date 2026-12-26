"""Tests for Peer Link management panel WebSocket API, panel lifecycle, and translations."""
from __future__ import annotations

import json
from pathlib import Path
import re
from types import SimpleNamespace
from typing import Any

from homeassistant.components.websocket_api import ActiveConnection
from homeassistant.config_entries import SOURCE_IMPORT, SOURCE_USER, ConfigEntry
from homeassistant.core import State
import pytest

from custom_components.peer_link.const import (
    DOMAIN,
    PANEL_STATIC_URL,
    PANEL_URL_PATH,
    PANEL_VERSION,
)
from custom_components.peer_link.coordinator import PeerLinkCoordinator
from custom_components.peer_link.panel import (
    async_register_peer_link_panel,
    async_unregister_peer_link_panel,
)
from custom_components.peer_link.panel_api import (
    async_notify_panel_subscribers,
    async_register_ws_commands,
    build_yaml_snippet,
    ws_create_peer,
    ws_delete_peer,
    ws_list_peers,
    ws_local_entities,
    ws_reload_yaml,
    ws_reset_overrides,
    ws_set_exports,
    ws_set_imports,
    ws_subscribe,
    ws_update_connection,
)
from custom_components.peer_link.policy import PeerConfig
from custom_components.peer_link.protocol import build_hello, build_snapshot

SECRET_A = "A" * 44
SECRET_B = "B" * 44
COMPONENT_DIR = Path(__file__).resolve().parent.parent / "custom_components" / "peer_link"


class _FakeEntityRegistry:
    def __init__(self, entries: dict[str, Any] | None = None) -> None:
        self._entries = dict(entries or {})

    def async_get(self, entity_id: str) -> Any | None:
        return self._entries.get(entity_id)

    def async_get_entity_id(self, domain: str, platform: str, unique_id: str) -> str | None:
        for eid, entry in self._entries.items():
            if (
                eid.startswith(f"{domain}.")
                and getattr(entry, "platform", None) == platform
                and getattr(entry, "unique_id", None) == unique_id
            ):
                return eid
        return None


class _FakeStates:
    def __init__(self, states: dict[str, State] | None = None) -> None:
        self._states = dict(states or {})

    def get(self, entity_id: str) -> State | None:
        return self._states.get(entity_id)

    def async_all(self) -> list[State]:
        return list(self._states.values())


class _FakeHTTP:
    def __init__(self) -> None:
        self.static_paths: list[Any] = []

    async def async_register_static_paths(self, configs: list[Any]) -> None:
        self.static_paths.extend(configs)


class _FakeFlowManager:
    def __init__(self, entries_manager: _FakeConfigEntries) -> None:
        self._entries = entries_manager

    async def async_init(
        self, domain: str, *, context: dict[str, Any], data: dict[str, Any]
    ) -> dict[str, Any]:
        cfg = PeerConfig.from_mapping(data["peer_id"], data)
        entry = ConfigEntry(
            entry_id=f"entry_{cfg.peer_id}",
            data=cfg.to_entry_data(),
            unique_id=cfg.peer_id,
            source=context.get("source", SOURCE_USER),
            title=f"Peer: {cfg.peer_id} ({cfg.role})",
        )
        entry.domain = domain
        self._entries.add(entry)
        return {"type": "create_entry", "result": entry}


class _FakeConfigEntries:
    def __init__(self, entries: list[ConfigEntry] | None = None) -> None:
        self._entries: dict[str, ConfigEntry] = {}
        for e in entries or []:
            e.domain = DOMAIN
            self._entries[e.entry_id] = e
        self.flow = _FakeFlowManager(self)
        self.removed_ids: list[str] = []

    def add(self, entry: ConfigEntry) -> None:
        entry.domain = DOMAIN
        self._entries[entry.entry_id] = entry

    def async_entries(self, domain: str) -> list[ConfigEntry]:
        return [e for e in self._entries.values() if getattr(e, "domain", DOMAIN) == domain]

    def async_get_entry(self, entry_id: str) -> ConfigEntry | None:
        return self._entries.get(entry_id)

    def async_update_entry(
        self,
        entry: ConfigEntry,
        *,
        title: str | None = None,
        data: dict[str, Any] | None = None,
        options: dict[str, Any] | None = None,
    ) -> None:
        if title is not None:
            entry.title = title
        if data is not None:
            entry.data = dict(data)
        if options is not None:
            entry.options = dict(options)

    async def async_remove(self, entry_id: str) -> None:
        self.removed_ids.append(entry_id)
        self._entries.pop(entry_id, None)


class _FakeServices:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, dict[str, Any]]] = []

    async def async_call(
        self, domain: str, service: str, data: dict[str, Any], blocking: bool = False
    ) -> None:
        self.calls.append((domain, service, dict(data)))


def _make_hass(
    entries: list[ConfigEntry] | None = None,
    states: dict[str, State] | None = None,
    registry_entries: dict[str, Any] | None = None,
) -> Any:
    hass = SimpleNamespace(
        data={DOMAIN: {"coordinators": {}, "server_peers": {}, "clients": {}}},
        states=_FakeStates(states),
        entity_registry=_FakeEntityRegistry(registry_entries),
        device_registry=None,
        area_registry=None,
        config_entries=_FakeConfigEntries(entries),
        services=_FakeServices(),
        http=_FakeHTTP(),
    )
    return hass


def _make_ui_entry(peer_id: str = "cabin", role: str = "server") -> ConfigEntry:
    cfg = PeerConfig.from_mapping(
        peer_id,
        {
            "role": role,
            "secret": SECRET_A,
            "exports": [
                {
                    "entity_id": "sensor.temp_living",
                    "mode": "read_only",
                    "attributes": ["battery"],
                }
            ],
            "imports": {
                "include": ["sensor.*"],
                "exclude": ["sensor.debug_only"],
                "allowed_modes": ["read_only", "read_write"],
            },
        },
    )
    return ConfigEntry(
        entry_id=f"entry_{peer_id}",
        data=cfg.to_entry_data(),
        unique_id=peer_id,
        source=SOURCE_USER,
        title=f"Peer: {peer_id} ({role})",
    )


def test_all_ws_commands_require_admin_and_register_once():
    hass = _make_hass()
    async_register_ws_commands(hass)
    first_count = len(hass._ws_commands)
    assert first_count == 10
    for handler in hass._ws_commands:
        assert getattr(handler, "_ws_command", False) is True
        assert getattr(handler, "_require_admin", False) is True

    # Calling again is idempotent
    async_register_ws_commands(hass)
    assert len(hass._ws_commands) == first_count


@pytest.mark.asyncio
async def test_non_admin_user_is_rejected_on_ws_commands():
    entry = _make_ui_entry()
    hass = _make_hass([entry])
    conn = ActiveConnection(is_admin=False)

    await ws_list_peers(hass, conn, {"id": 1, "type": "peer_link/list"})
    assert conn.results == []
    assert conn.errors == [(1, "unauthorized", "Unauthorized")]


@pytest.mark.asyncio
async def test_ws_list_never_leaks_secret_and_exposes_offered_entities():
    entry = _make_ui_entry("cabin")
    states = {
        "sensor.temp_living": State(
            "sensor.temp_living", "21.5", {"friendly_name": "Living Temp"}
        )
    }
    reg = {
        "sensor.cabin_outside": SimpleNamespace(
            platform=DOMAIN, unique_id="cabin__sensor.outside"
        )
    }
    hass = _make_hass([entry], states=states, registry_entries=reg)

    cfg = PeerConfig.from_mapping("cabin", entry.data)
    coord = PeerLinkCoordinator(hass, cfg)
    # Simulate remote peer offering 2 entities: one accepted, one excluded by import filter
    await coord.async_handle_message(
        build_hello(
            "cabin",
            [
                {
                    "entity_id": "sensor.outside",
                    "source_domain": "sensor",
                    "target_platform": "sensor",
                    "mode": "read_only",
                    "name": "Outside Temp",
                    "unit_of_measurement": "°C",
                },
                {
                    "entity_id": "sensor.debug_only",
                    "source_domain": "sensor",
                    "target_platform": "sensor",
                    "mode": "read_only",
                    "name": "Debug Sensor",
                },
            ],
        )
    )
    await coord.async_handle_message(
        build_snapshot({"sensor.outside": {"state": "8.2", "attributes": {}}})
    )
    hass.data[DOMAIN]["coordinators"][entry.entry_id] = coord

    conn = ActiveConnection(is_admin=True)
    await ws_list_peers(hass, conn, {"id": 1, "type": "peer_link/list"})

    assert len(conn.results) == 1
    payload = conn.results[0][1]
    assert SECRET_A not in json.dumps(payload)

    peer = payload["peers"][0]
    assert peer["peer_id"] == "cabin"
    assert peer["managed_by"] == "ui"
    assert peer["has_ui_overrides"] is False
    assert peer["has_secret"] is True
    assert "secret" not in peer
    assert peer["connected"] is True
    assert "!secret peer_cabin_token" in peer["yaml_snippet"]
    assert SECRET_A not in peer["yaml_snippet"]

    offered = {o["entity_id"]: o for o in peer["remote_offered"]}
    assert set(offered.keys()) == {"sensor.outside", "sensor.debug_only"}
    assert offered["sensor.outside"]["imported"] is True
    assert offered["sensor.outside"]["local_entity_id"] == "sensor.cabin_outside"
    assert offered["sensor.outside"]["state"] == "8.2"
    assert offered["sensor.debug_only"]["imported"] is False


@pytest.mark.asyncio
async def test_ws_local_entities_filters_peer_link_and_flags_sensitive_attrs():
    states = {
        "alarm_control_panel.house": State(
            "alarm_control_panel.house",
            "disarmed",
            {"friendly_name": "House Alarm", "changed_by": "Jaroslav", "code_format": "number"},
        ),
        "sensor.cabin_temp": State(
            "sensor.cabin_temp", "19.0", {"friendly_name": "Cabin Temp"}
        ),
        "automation.night": State(
            "automation.night", "on", {"friendly_name": "Night Mode"}
        ),
    }
    reg = {
        "sensor.cabin_temp": SimpleNamespace(platform=DOMAIN),
        "alarm_control_panel.house": SimpleNamespace(platform="jablotron_web"),
    }
    hass = _make_hass([], states=states, registry_entries=reg)
    conn = ActiveConnection(is_admin=True)

    await ws_local_entities(hass, conn, {"id": 2, "type": "peer_link/local_entities"})
    entities = {e["entity_id"]: e for e in conn.results[0][1]["entities"]}

    # Anti-loop: peer_link entity must be excluded
    assert "sensor.cabin_temp" not in entities
    assert "alarm_control_panel.house" in entities
    assert "read_write" in entities["alarm_control_panel.house"]["supported_modes"]

    attrs = {a["key"]: a["sensitive"] for a in entities["alarm_control_panel.house"]["attributes"]}
    assert attrs["changed_by"] is False
    assert attrs["code_format"] is True

    assert "execute" in entities["automation.night"]["supported_modes"]


@pytest.mark.asyncio
async def test_ws_crud_exports_imports_connection_and_yaml_overrides():
    ui_entry = _make_ui_entry("cabin")
    yaml_entry = ConfigEntry(
        entry_id="entry_yaml",
        data=PeerConfig.from_mapping(
            "yaml_peer",
            {
                "role": "server",
                "secret": SECRET_A,
                "allowed_networks": ["192.168.0.0/24"],
                "exports": [{"entity_id": "sensor.from_yaml", "mode": "read_only"}],
            },
        ).to_entry_data(),
        unique_id="yaml_peer",
        source=SOURCE_IMPORT,
        title="Peer: yaml_peer (server, YAML)",
    )
    reg = {"sensor.remote_loop": SimpleNamespace(platform=DOMAIN)}
    hass = _make_hass([ui_entry, yaml_entry], registry_entries=reg)
    conn = ActiveConnection(is_admin=True)

    # Anti-loop rejection in set_exports
    await ws_set_exports(
        hass,
        conn,
        {
            "id": 10,
            "type": "peer_link/set_exports",
            "entry_id": ui_entry.entry_id,
            "exports": [{"entity_id": "sensor.remote_loop", "mode": "read_only"}],
        },
    )
    assert conn.errors[-1][0] == 10
    assert conn.errors[-1][1] == "anti_loop"

    # Valid RW export with bounds saved
    await ws_set_exports(
        hass,
        conn,
        {
            "id": 11,
            "type": "peer_link/set_exports",
            "entry_id": ui_entry.entry_id,
            "exports": [
                {
                    "entity_id": "climate.living",
                    "mode": "read_write",
                    "allowed_services": {"set_temperature": ["temperature"]},
                    "bounds": {"temperature": {"min": 16.0, "max": 24.0}},
                }
            ],
        },
    )
    assert conn.results[-1] == (11, {"ok": True, "exports_count": 1})
    assert ui_entry.options["exports"][0]["bounds"]["temperature"] == {"min": 16.0, "max": 24.0}

    # Update imports
    await ws_set_imports(
        hass,
        conn,
        {
            "id": 12,
            "type": "peer_link/set_imports",
            "entry_id": ui_entry.entry_id,
            "include": ["*"],
            "exclude": ["sensor.noisy"],
            "allowed_modes": ["read_only"],
        },
    )
    assert conn.results[-1][0] == 12
    assert ui_entry.options["imports"]["allowed_modes"] == ["read_only"]

    # Update connection keeping secret blank preserves existing secret
    await ws_update_connection(
        hass,
        conn,
        {
            "id": 13,
            "type": "peer_link/update_connection",
            "entry_id": ui_entry.entry_id,
            "role": "server",
            "secret": "",
            "url": "",
            "client_id": "",
            "allow_insecure_ws": False,
            "entity_prefix": "chata",
        },
    )
    assert conn.results[-1] == (13, {"ok": True, "peer_id": "cabin"})
    assert ui_entry.options["secret"] == SECRET_A
    assert ui_entry.options["entity_prefix"] == "chata"

    # YAML-managed peer can be edited via UI; changes are stored as option overrides
    await ws_set_exports(
        hass,
        conn,
        {
            "id": 14,
            "type": "peer_link/set_exports",
            "entry_id": yaml_entry.entry_id,
            "exports": [{"entity_id": "climate.living", "mode": "read_only"}],
        },
    )
    assert conn.results[-1] == (14, {"ok": True, "exports_count": 1})
    assert yaml_entry.options["exports"][0]["entity_id"] == "climate.living"
    assert yaml_entry.data["exports"][0]["entity_id"] == "sensor.from_yaml"

    # Clearing allowed_networks in UI must not resurrect the YAML base value
    await ws_update_connection(
        hass,
        conn,
        {
            "id": 140,
            "type": "peer_link/update_connection",
            "entry_id": yaml_entry.entry_id,
            "role": "server",
            "secret": "",
            "url": "",
            "client_id": "",
            "allow_insecure_ws": False,
            "allowed_networks": [],
            "entity_prefix": "yaml_ui",
        },
    )
    assert conn.results[-1] == (140, {"ok": True, "peer_id": "yaml_peer"})
    assert "allowed_networks" not in yaml_entry.options
    assert yaml_entry.options["entity_prefix"] == "yaml_ui"
    assert yaml_entry.data["allowed_networks"] == ["192.168.0.0/24"]

    # Listing surfaces the YAML base together with active UI overrides
    await ws_list_peers(hass, conn, {"id": 141, "type": "peer_link/list"})
    listed = {p["peer_id"]: p for p in conn.results[-1][1]["peers"]}
    assert listed["yaml_peer"]["managed_by"] == "yaml"
    assert listed["yaml_peer"]["has_ui_overrides"] is True
    assert listed["yaml_peer"]["exports"][0]["entity_id"] == "climate.living"
    assert listed["yaml_peer"]["allowed_networks"] == []
    assert listed["yaml_peer"]["entity_prefix"] == "yaml_ui"

    # Resetting overrides clears options and reloads YAML
    await ws_reset_overrides(
        hass,
        conn,
        {"id": 142, "type": "peer_link/reset_overrides", "entry_id": yaml_entry.entry_id},
    )
    assert conn.results[-1] == (142, {"ok": True})
    assert yaml_entry.options == {}
    assert hass.services.calls == [(DOMAIN, "reload", {})]

    await ws_list_peers(hass, conn, {"id": 143, "type": "peer_link/list"})
    listed = {p["peer_id"]: p for p in conn.results[-1][1]["peers"]}
    assert listed["yaml_peer"]["has_ui_overrides"] is False
    assert listed["yaml_peer"]["exports"][0]["entity_id"] == "sensor.from_yaml"
    assert listed["yaml_peer"]["allowed_networks"] == ["192.168.0.0/24"]
    assert listed["yaml_peer"]["entity_prefix"] == "yaml_peer"

    # Reset is only available for YAML-managed peers
    await ws_reset_overrides(
        hass,
        conn,
        {"id": 144, "type": "peer_link/reset_overrides", "entry_id": ui_entry.entry_id},
    )
    assert conn.errors[-1][0] == 144
    assert conn.errors[-1][1] == "not_yaml_managed"

    # YAML-managed peers still cannot be deleted from the UI
    await ws_delete_peer(
        hass,
        conn,
        {"id": 145, "type": "peer_link/delete_peer", "entry_id": yaml_entry.entry_id},
    )
    assert conn.errors[-1][0] == 145
    assert conn.errors[-1][1] == "yaml_managed"

    # Create new client peer
    await ws_create_peer(
        hass,
        conn,
        {
            "id": 15,
            "type": "peer_link/create_peer",
            "peer_id": "office",
            "role": "client",
            "secret": SECRET_B,
            "url": "wss://office.example.com/api/peer_link/ws",
            "client_id": "home",
            "allow_insecure_ws": False,
            "entity_prefix": "office",
        },
    )
    assert conn.results[-1] == (15, {"entry_id": "entry_office", "peer_id": "office"})

    # Reload YAML service call
    await ws_reload_yaml(hass, conn, {"id": 16, "type": "peer_link/reload_yaml"})
    assert hass.services.calls == [(DOMAIN, "reload", {}), (DOMAIN, "reload", {})]

    # Delete created peer
    await ws_delete_peer(
        hass,
        conn,
        {"id": 17, "type": "peer_link/delete_peer", "entry_id": "entry_office"},
    )
    assert "entry_office" in hass.config_entries.removed_ids


def test_ws_subscribe_and_notify():
    hass = _make_hass()
    conn = ActiveConnection(is_admin=True)
    ws_subscribe(hass, conn, {"id": 99, "type": "peer_link/subscribe"})
    assert conn.results == [(99, None)]
    assert 99 in conn.subscriptions

    async_notify_panel_subscribers(hass)
    assert conn.events == [(99, {"event": "updated"})]

    conn.subscriptions[99]()
    async_notify_panel_subscribers(hass)
    assert len(conn.events) == 1


@pytest.mark.asyncio
async def test_panel_registration_and_cleanup():
    hass = _make_hass()
    await async_register_peer_link_panel(hass)

    assert len(hass.http.static_paths) == 1
    assert hass.http.static_paths[0].url_path == PANEL_STATIC_URL
    panel = hass.data["frontend_panels"][PANEL_URL_PATH]
    assert panel["require_admin"] is True
    assert panel["webcomponent_name"] == "peer-link-panel"
    assert PANEL_VERSION in panel["module_url"]

    # Idempotent re-registration does not duplicate static paths
    await async_register_peer_link_panel(hass)
    assert len(hass.http.static_paths) == 1

    async_unregister_peer_link_panel(hass)
    assert PANEL_URL_PATH not in hass.data["frontend_panels"]


def test_manifest_panel_version_and_translations_parity():
    manifest = json.loads((COMPONENT_DIR / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["version"] == PANEL_VERSION
    assert set(manifest["dependencies"]) >= {"frontend", "http", "panel_custom", "websocket_api"}

    strings = json.loads((COMPONENT_DIR / "strings.json").read_text(encoding="utf-8"))
    en = json.loads((COMPONENT_DIR / "translations" / "en.json").read_text(encoding="utf-8"))
    cs = json.loads((COMPONENT_DIR / "translations" / "cs.json").read_text(encoding="utf-8"))

    def _collect_keys_and_placeholders(obj: Any, prefix: str = "") -> dict[str, set[str]]:
        out: dict[str, set[str]] = {}
        if isinstance(obj, dict):
            for k, v in obj.items():
                path = f"{prefix}.{k}" if prefix else k
                out.update(_collect_keys_and_placeholders(v, path))
        elif isinstance(obj, str):
            out[prefix] = set(re.findall(r"\{[a-zA-Z0-9_]+\}", obj))
        return out

    s_map = _collect_keys_and_placeholders(strings)
    en_map = _collect_keys_and_placeholders(en)
    cs_map = _collect_keys_and_placeholders(cs)

    assert s_map == en_map
    assert set(s_map.keys()) == set(cs_map.keys())
    for key, placeholders in s_map.items():
        assert cs_map[key] == placeholders, f"Placeholder mismatch for {key}"

    # Verify YAML snippet never leaks raw secret
    cfg = PeerConfig.from_mapping(
        "chalupa",
        {
            "role": "server",
            "secret": SECRET_A,
            "allow_insecure_ws": True,
            "allowed_networks": ["192.168.0.0/24"],
        },
    )
    snippet = build_yaml_snippet(cfg)
    assert "!secret peer_chalupa_token" in snippet
    assert "allowed_networks: [192.168.0.0/24]" in snippet
    assert SECRET_A not in snippet


@pytest.mark.asyncio
async def test_pairing_code_and_allowed_networks_across_subnets():
    from custom_components.peer_link.config_flow import PeerLinkConfigFlow
    from custom_components.peer_link.policy import (
        PolicyConfigError,
        decode_pairing_code,
        encode_pairing_code,
    )
    from custom_components.peer_link.ws_view import _is_ip_allowed

    # Roundtrip pairing code for local cross-subnet connection (192.168.0.x -> 192.168.50.151)
    code = encode_pairing_code(
        url="ws://192.168.50.151:8123/api/peer_link/ws",
        client_id="subnet_b",
        secret=SECRET_A,
        allow_insecure_ws=True,
    )
    assert code.startswith("PL1:")
    decoded = decode_pairing_code(code)
    assert decoded["role"] == "client"
    assert decoded["url"] == "ws://192.168.50.151:8123/api/peer_link/ws"
    assert decoded["client_id"] == "subnet_b"
    assert decoded["secret"] == SECRET_A
    assert decoded["allow_insecure_ws"] is True

    with pytest.raises(PolicyConfigError):
        decode_pairing_code("INVALID:abc")

    # Subnet allowlist checks
    nets = ("192.168.0.0/24", "192.168.50.0/24")
    assert _is_ip_allowed("192.168.0.42", nets) is True
    assert _is_ip_allowed("192.168.50.151", nets) is True
    assert _is_ip_allowed("203.0.113.10", nets) is False
    assert _is_ip_allowed("10.0.0.5", nets) is False

    # Create client peer via WS API using only peer_id + pairing_code
    hass = _make_hass()
    hass.config = SimpleNamespace(
        internal_url="http://192.168.50.151:8123",
        external_url="https://ha.hranas.cz",
    )
    conn = ActiveConnection(is_admin=True)
    await ws_create_peer(
        hass,
        conn,
        {
            "id": 20,
            "type": "peer_link/create_peer",
            "peer_id": "main_home",
            "role": "server",
            "secret": "",
            "url": "",
            "client_id": "",
            "allow_insecure_ws": False,
            "allowed_networks": [],
            "entity_prefix": "home",
            "pairing_code": code,
        },
    )
    assert conn.results[-1] == (20, {"entry_id": "entry_main_home", "peer_id": "main_home"})
    created = hass.config_entries.async_get_entry("entry_main_home")
    assert created is not None
    assert created.data["role"] == "client"
    assert created.data["url"] == "ws://192.168.50.151:8123/api/peer_link/ws"
    assert created.data["client_id"] == "subnet_b"
    assert created.data["allow_insecure_ws"] is True

    # ConfigFlow also accepts pairing_code directly
    flow = PeerLinkConfigFlow()
    flow_res = await flow.async_step_user({"peer_id": "from_flow", "pairing_code": code})
    assert flow_res["type"] == "create_entry"
    assert flow_res["data"]["role"] == "client"
    assert flow_res["data"]["url"] == "ws://192.168.50.151:8123/api/peer_link/ws"

    # ws_list_peers exposes discovered local_ws_url and external_ws_url
    await ws_list_peers(hass, conn, {"id": 21, "type": "peer_link/list"})
    list_res = conn.results[-1][1]
    assert list_res["local_ws_url"] == "ws://192.168.50.151:8123/api/peer_link/ws"
    assert list_res["external_ws_url"] == "wss://ha.hranas.cz/api/peer_link/ws"
