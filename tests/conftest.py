"""Shared pytest fixtures and minimal Home Assistant stubs.

Allows running the entire test suite (policy, protocol, real aiohttp WebSocket
transport, coordinator, entity platforms, and config flow) without requiring a
full Home Assistant installation.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntFlag, StrEnum
import importlib.util
from pathlib import Path
import sys
import types
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
COMPONENT_DIR = REPO_ROOT / "custom_components" / "peer_link"


def _ensure_module(name: str, is_pkg: bool = False) -> types.ModuleType:
    if name in sys.modules:
        return sys.modules[name]
    mod = types.ModuleType(name)
    if is_pkg:
        mod.__path__ = []
    sys.modules[name] = mod
    if "." in name:
        parent_name, child = name.rsplit(".", 1)
        parent = _ensure_module(parent_name, is_pkg=True)
        setattr(parent, child, mod)
    return mod


def install_homeassistant_stubs() -> None:
    """Install lightweight Home Assistant stubs for unit and integration tests."""
    _ensure_module("homeassistant", is_pkg=True)

    # homeassistant.core
    core = _ensure_module("homeassistant.core")

    @dataclass
    class State:
        entity_id: str
        state: str
        attributes: dict[str, Any] = field(default_factory=dict)

    class Event:
        def __init__(self, event_type: str, data: dict[str, Any]) -> None:
            self.event_type = event_type
            self.data = data

    class HomeAssistant:
        pass

    class ServiceCall:
        def __init__(self, data: dict[str, Any] | None = None) -> None:
            self.data = data or {}

    def callback(func):
        return func

    core.HomeAssistant = HomeAssistant
    core.ServiceCall = ServiceCall
    core.State = State
    core.Event = Event
    core.callback = callback

    # homeassistant.const
    ha_const = _ensure_module("homeassistant.const")
    ha_const.STATE_UNAVAILABLE = "unavailable"
    ha_const.STATE_UNKNOWN = "unknown"
    ha_const.STATE_ON = "on"
    ha_const.STATE_OFF = "off"
    ha_const.ATTR_TEMPERATURE = "temperature"
    ha_const.UnitOfTemperature = types.SimpleNamespace(
        CELSIUS="°C", FAHRENHEIT="°F", KELVIN="K"
    )

    # homeassistant.exceptions
    ha_exc = _ensure_module("homeassistant.exceptions")

    class HomeAssistantError(Exception):
        pass

    ha_exc.HomeAssistantError = HomeAssistantError

    # homeassistant.components.http
    http_mod = _ensure_module("homeassistant.components.http")

    class HomeAssistantView:
        url: str = ""
        name: str = ""
        requires_auth: bool = True

    @dataclass(frozen=True)
    class StaticPathConfig:
        url_path: str
        path: str
        cache_headers: bool = True

    http_mod.HomeAssistantView = HomeAssistantView
    http_mod.StaticPathConfig = StaticPathConfig

    # homeassistant.components.websocket_api
    ws_api_mod = _ensure_module("homeassistant.components.websocket_api")

    class ActiveConnection:
        def __init__(self, *, is_admin: bool = True) -> None:
            self.user = types.SimpleNamespace(is_admin=is_admin)
            self.results: list[tuple[int, Any]] = []
            self.errors: list[tuple[int, str, str]] = []
            self.events: list[tuple[int, Any]] = []
            self.subscriptions: dict[int, Any] = {}

        def send_result(self, msg_id: int, result: Any = None) -> None:
            self.results.append((msg_id, result))

        def send_error(self, msg_id: int, code: str, message: str) -> None:
            self.errors.append((msg_id, code, message))

        def send_event(self, msg_id: int, event: Any) -> None:
            self.events.append((msg_id, event))

    def websocket_command(schema):
        def _decorator(func):
            func._ws_schema = schema
            func._ws_command = True
            return func

        return _decorator

    def require_admin(func):
        import functools
        import inspect

        if inspect.iscoroutinefunction(func):
            @functools.wraps(func)
            async def _async_wrapped(hass, connection, msg):
                if not getattr(getattr(connection, "user", None), "is_admin", False):
                    connection.send_error(msg["id"], "unauthorized", "Unauthorized")
                    return
                return await func(hass, connection, msg)

            _async_wrapped._require_admin = True
            return _async_wrapped

        @functools.wraps(func)
        def _sync_wrapped(hass, connection, msg):
            if not getattr(getattr(connection, "user", None), "is_admin", False):
                connection.send_error(msg["id"], "unauthorized", "Unauthorized")
                return
            return func(hass, connection, msg)

        _sync_wrapped._require_admin = True
        return _sync_wrapped

    def async_response(func):
        func._ws_async_response = True
        return func

    def async_register_command(hass, handler):
        cmds = getattr(hass, "_ws_commands", None)
        if cmds is None:
            cmds = []
            hass._ws_commands = cmds
        cmds.append(handler)

    ws_api_mod.ActiveConnection = ActiveConnection
    ws_api_mod.websocket_command = websocket_command
    ws_api_mod.require_admin = require_admin
    ws_api_mod.async_response = async_response
    ws_api_mod.async_register_command = async_register_command

    # homeassistant.components.panel_custom & frontend
    panel_custom_mod = _ensure_module("homeassistant.components.panel_custom")

    async def async_register_panel(hass, **kwargs):
        panels = hass.data.setdefault("frontend_panels", {})
        panels[kwargs["frontend_url_path"]] = kwargs

    panel_custom_mod.async_register_panel = async_register_panel

    frontend_mod = _ensure_module("homeassistant.components.frontend")

    def async_remove_panel(hass, url_path):
        hass.data.get("frontend_panels", {}).pop(url_path, None)

    frontend_mod.async_remove_panel = async_remove_panel

    # homeassistant.helpers.*
    event_mod = _ensure_module("homeassistant.helpers.event")

    def async_track_state_change_event(hass, entity_ids, action):
        return hass.track_state_changes(entity_ids, action)

    event_mod.async_track_state_change_event = async_track_state_change_event

    er_mod = _ensure_module("homeassistant.helpers.entity_registry")

    def async_get_er(hass):
        return getattr(hass, "entity_registry", None)

    er_mod.async_get = async_get_er

    aiohttp_client_mod = _ensure_module("homeassistant.helpers.aiohttp_client")

    def async_get_clientsession(hass):
        return hass.client_session

    aiohttp_client_mod.async_get_clientsession = async_get_clientsession

    di_mod = _ensure_module("homeassistant.helpers.device_registry")

    class DeviceInfo(dict):
        pass

    def async_get_dr(hass):
        return getattr(hass, "device_registry", None)

    di_mod.DeviceInfo = DeviceInfo
    di_mod.async_get = async_get_dr

    ar_mod = _ensure_module("homeassistant.helpers.area_registry")

    def async_get_ar(hass):
        return getattr(hass, "area_registry", None)

    ar_mod.async_get = async_get_ar

    entity_mod = _ensure_module("homeassistant.helpers.entity")

    class Entity:
        _attr_unique_id: str | None = None
        _attr_name: str | None = None
        _attr_icon: str | None = None
        _attr_device_info: Any = None
        _attr_should_poll: bool = False
        _attr_available: bool = True
        _attr_extra_state_attributes: dict[str, Any] | None = None
        _attr_suggested_object_id: str | None = None
        hass: Any = None

        @property
        def unique_id(self) -> str | None:
            return self._attr_unique_id

        @property
        def name(self) -> str | None:
            return self._attr_name

        @property
        def icon(self) -> str | None:
            return self._attr_icon

        @property
        def device_info(self) -> Any:
            return self._attr_device_info

        @property
        def available(self) -> bool:
            return self._attr_available

        @property
        def extra_state_attributes(self) -> dict[str, Any] | None:
            return self._attr_extra_state_attributes

        @property
        def suggested_object_id(self) -> str | None:
            return self._attr_suggested_object_id

        def async_write_ha_state(self) -> None:
            self._state_writes = getattr(self, "_state_writes", 0) + 1

        def async_on_remove(self, func) -> None:
            self._on_remove = getattr(self, "_on_remove", [])
            self._on_remove.append(func)

        async def async_added_to_hass(self) -> None:
            pass

    entity_mod.Entity = Entity

    entity_platform_mod = _ensure_module("homeassistant.helpers.entity_platform")
    entity_platform_mod.AddEntitiesCallback = Any

    selector_mod = _ensure_module("homeassistant.helpers.selector")

    class _PassthroughSelector:
        def __init__(self, *args, **kwargs) -> None:
            self.args = args
            self.kwargs = kwargs

        def __call__(self, value):
            return value

    for name in (
        "SelectSelector",
        "SelectSelectorConfig",
        "SelectSelectorMode",
        "EntitySelector",
        "EntitySelectorConfig",
        "TextSelector",
        "TextSelectorConfig",
        "TextSelectorType",
        "BooleanSelector",
        "ObjectSelector",
    ):
        if name == "SelectSelectorMode":
            setattr(
                selector_mod,
                name,
                types.SimpleNamespace(DROPDOWN="dropdown", LIST="list"),
            )
        elif name == "TextSelectorType":
            setattr(
                selector_mod,
                name,
                types.SimpleNamespace(TEXT="text", PASSWORD="password", URL="url"),
            )
        else:
            setattr(selector_mod, name, _PassthroughSelector)

    cv_mod = _ensure_module("homeassistant.helpers.config_validation")
    cv_mod.string = str
    cv_mod.boolean = bool

    # homeassistant.util
    util_mod = _ensure_module("homeassistant.util")

    def slugify(text: str) -> str:
        import re

        return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")

    util_mod.slugify = slugify

    # homeassistant.config_entries
    ce_mod = _ensure_module("homeassistant.config_entries")
    ce_mod.SOURCE_IMPORT = "import"
    ce_mod.SOURCE_USER = "user"
    ce_mod.ConfigEntryState = types.SimpleNamespace(
        LOADED="loaded", NOT_LOADED="not_loaded"
    )

    class ConfigEntry:
        def __init__(
            self,
            entry_id: str,
            data: dict[str, Any],
            options: dict[str, Any] | None = None,
            unique_id: str | None = None,
            source: str = "user",
            title: str = "",
        ) -> None:
            self.entry_id = entry_id
            self.data = dict(data)
            self.options = dict(options or {})
            self.unique_id = unique_id
            self.source = source
            self.title = title
            self._unload_callbacks: list[Any] = []

        def async_on_unload(self, cb) -> None:
            self._unload_callbacks.append(cb)

        def add_update_listener(self, cb):
            return lambda: None

    class ConfigFlow:
        def __init_subclass__(cls, domain: str | None = None, **kwargs: Any) -> None:
            cls.domain = domain

        def __init__(self) -> None:
            self.hass: Any = None
            self.context: dict[str, Any] = {}
            self._unique_id: str | None = None

        async def async_set_unique_id(self, unique_id: str) -> None:
            self._unique_id = unique_id

        def _abort_if_unique_id_configured(self, updates: dict[str, Any] | None = None) -> None:
            existing = getattr(self, "_existing_unique_ids", {})
            if self._unique_id in existing:
                if updates is not None:
                    existing[self._unique_id].update(updates)
                raise _AbortFlow("already_configured")

        def async_show_form(
            self,
            *,
            step_id: str,
            data_schema: Any = None,
            errors: dict[str, str] | None = None,
            description_placeholders: dict[str, str] | None = None,
        ) -> dict[str, Any]:
            return {
                "type": "form",
                "step_id": step_id,
                "data_schema": data_schema,
                "errors": errors or {},
                "description_placeholders": description_placeholders or {},
            }

        def async_create_entry(
            self, *, title: str, data: dict[str, Any], options: dict[str, Any] | None = None
        ) -> dict[str, Any]:
            return {
                "type": "create_entry",
                "title": title,
                "data": data,
                "options": options or {},
            }

        def async_abort(self, *, reason: str) -> dict[str, Any]:
            return {"type": "abort", "reason": reason}

        def async_show_menu(
            self, *, step_id: str, menu_options: list[str]
        ) -> dict[str, Any]:
            return {"type": "menu", "step_id": step_id, "menu_options": menu_options}

    class OptionsFlow(ConfigFlow):
        """Matches HA 2024.11+ OptionsFlow where config_entry is provided by the base class."""

        _config_entry: ConfigEntry | None = None

        @property
        def config_entry(self) -> ConfigEntry:
            assert self._config_entry is not None
            return self._config_entry

    class _AbortFlow(Exception):
        def __init__(self, reason: str) -> None:
            super().__init__(reason)
            self.reason = reason

    ce_mod.ConfigEntry = ConfigEntry
    ce_mod.ConfigFlow = ConfigFlow
    ce_mod.OptionsFlow = OptionsFlow
    ce_mod.AbortFlow = _AbortFlow

    # Platform entity base classes & enums
    sensor_mod = _ensure_module("homeassistant.components.sensor")

    class SensorEntity(Entity):
        @property
        def native_value(self) -> Any:
            return getattr(self, "_attr_native_value", None)

    sensor_mod.SensorEntity = SensorEntity

    bs_mod = _ensure_module("homeassistant.components.binary_sensor")

    class BinarySensorEntity(Entity):
        @property
        def is_on(self) -> bool | None:
            return getattr(self, "_attr_is_on", None)

    bs_mod.BinarySensorEntity = BinarySensorEntity

    btn_mod = _ensure_module("homeassistant.components.button")

    class ButtonEntity(Entity):
        async def async_press(self) -> None:
            raise NotImplementedError

    btn_mod.ButtonEntity = ButtonEntity

    sw_mod = _ensure_module("homeassistant.components.switch")

    class SwitchEntity(Entity):
        @property
        def is_on(self) -> bool | None:
            return getattr(self, "_attr_is_on", None)

    sw_mod.SwitchEntity = SwitchEntity

    light_mod = _ensure_module("homeassistant.components.light")

    class ColorMode(StrEnum):
        UNKNOWN = "unknown"
        ONOFF = "onoff"
        BRIGHTNESS = "brightness"
        COLOR_TEMP = "color_temp"
        HS = "hs"
        RGB = "rgb"

    class LightEntity(Entity):
        pass

    light_mod.ColorMode = ColorMode
    light_mod.LightEntity = LightEntity
    light_mod.ATTR_BRIGHTNESS = "brightness"
    light_mod.ATTR_COLOR_TEMP_KELVIN = "color_temp_kelvin"
    light_mod.ATTR_RGB_COLOR = "rgb_color"
    light_mod.ATTR_HS_COLOR = "hs_color"

    climate_mod = _ensure_module("homeassistant.components.climate")

    class HVACMode(StrEnum):
        OFF = "off"
        HEAT = "heat"
        COOL = "cool"
        HEAT_COOL = "heat_cool"
        AUTO = "auto"
        DRY = "dry"
        FAN_ONLY = "fan_only"

    class ClimateEntityFeature(IntFlag):
        TARGET_TEMPERATURE = 1
        TARGET_TEMPERATURE_RANGE = 2
        PRESET_MODE = 16
        FAN_MODE = 8
        TURN_OFF = 128
        TURN_ON = 256

    class ClimateEntity(Entity):
        pass

    climate_mod.HVACMode = HVACMode
    climate_mod.ClimateEntityFeature = ClimateEntityFeature
    climate_mod.ClimateEntity = ClimateEntity

    cover_mod = _ensure_module("homeassistant.components.cover")

    class CoverEntityFeature(IntFlag):
        OPEN = 1
        CLOSE = 2
        SET_POSITION = 4
        STOP = 8
        OPEN_TILT = 16
        CLOSE_TILT = 32
        STOP_TILT = 64
        SET_TILT_POSITION = 128

    class CoverEntity(Entity):
        pass

    cover_mod.CoverEntityFeature = CoverEntityFeature
    cover_mod.CoverEntity = CoverEntity
    cover_mod.ATTR_POSITION = "position"
    cover_mod.ATTR_TILT_POSITION = "tilt_position"

    lock_mod = _ensure_module("homeassistant.components.lock")

    class LockEntityFeature(IntFlag):
        OPEN = 1

    class LockEntity(Entity):
        pass

    lock_mod.LockEntityFeature = LockEntityFeature
    lock_mod.LockEntity = LockEntity

    alarm_mod = _ensure_module("homeassistant.components.alarm_control_panel")

    class AlarmControlPanelEntityFeature(IntFlag):
        ARM_HOME = 1
        ARM_AWAY = 2
        ARM_NIGHT = 4
        TRIGGER = 8
        ARM_CUSTOM_BYPASS = 16
        ARM_VACATION = 32

    class AlarmControlPanelState(StrEnum):
        DISARMED = "disarmed"
        ARMED_HOME = "armed_home"
        ARMED_AWAY = "armed_away"
        ARMED_NIGHT = "armed_night"
        ARMED_VACATION = "armed_vacation"
        ARMED_CUSTOM_BYPASS = "armed_custom_bypass"
        PENDING = "pending"
        ARMING = "arming"
        DISARMING = "disarming"
        TRIGGERED = "triggered"

    class AlarmControlPanelEntity(Entity):
        pass

    alarm_mod.AlarmControlPanelEntityFeature = AlarmControlPanelEntityFeature
    alarm_mod.AlarmControlPanelState = AlarmControlPanelState
    alarm_mod.AlarmControlPanelEntity = AlarmControlPanelEntity


# Install stubs and add repo root to sys.path before tests import custom_components.peer_link
install_homeassistant_stubs()
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def load_peer_link_submodule(name: str) -> types.ModuleType:
    """Load a peer_link submodule without triggering __init__.py if not yet present."""
    pkg_name = "custom_components"
    subpkg_name = "custom_components.peer_link"
    if pkg_name not in sys.modules:
        pkg = types.ModuleType(pkg_name)
        pkg.__path__ = [str(REPO_ROOT / "custom_components")]
        sys.modules[pkg_name] = pkg
    if subpkg_name not in sys.modules:
        subpkg = types.ModuleType(subpkg_name)
        subpkg.__path__ = [str(COMPONENT_DIR)]
        sys.modules[subpkg_name] = subpkg
        setattr(sys.modules[pkg_name], "peer_link", subpkg)

    full_name = f"{subpkg_name}.{name}"
    if full_name in sys.modules:
        return sys.modules[full_name]
    spec = importlib.util.spec_from_file_location(full_name, COMPONENT_DIR / f"{name}.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[full_name] = mod
    setattr(sys.modules[subpkg_name], name, mod)
    spec.loader.exec_module(mod)
    return mod
