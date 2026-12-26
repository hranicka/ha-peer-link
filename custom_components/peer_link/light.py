"""Read-write light platform for Peer Link."""
from __future__ import annotations

from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_TEMP_KELVIN,
    ATTR_HS_COLOR,
    ATTR_RGB_COLOR,
    ColorMode,
    LightEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import PeerLinkCoordinator, RemoteEntityDescriptor
from .entity import PeerLinkEntity, setup_platform_entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    setup_platform_entities(hass, entry, async_add_entities, "light", PeerLinkLight)


class PeerLinkLight(PeerLinkEntity, LightEntity):
    """Native read-write light exposing only controls allowed by the peer policy."""

    def __init__(
        self,
        coordinator: PeerLinkCoordinator,
        descriptor: RemoteEntityDescriptor,
    ) -> None:
        super().__init__(coordinator, descriptor)
        caps = descriptor.capabilities
        if "min_color_temp_kelvin" in caps:
            self._attr_min_color_temp_kelvin = int(caps["min_color_temp_kelvin"])
        if "max_color_temp_kelvin" in caps:
            self._attr_max_color_temp_kelvin = int(caps["max_color_temp_kelvin"])

    @property
    def supported_color_modes(self) -> set[ColorMode]:
        allowed_keys = set(self._descriptor.allowed_services.get("turn_on", ()))
        modes: set[ColorMode] = set()
        if ATTR_RGB_COLOR in allowed_keys:
            modes.add(ColorMode.RGB)
        if ATTR_HS_COLOR in allowed_keys:
            modes.add(ColorMode.HS)
        if ATTR_COLOR_TEMP_KELVIN in allowed_keys:
            modes.add(ColorMode.COLOR_TEMP)
        if not modes:
            if ATTR_BRIGHTNESS in allowed_keys:
                modes.add(ColorMode.BRIGHTNESS)
            else:
                modes.add(ColorMode.ONOFF)
        return modes

    @property
    def color_mode(self) -> ColorMode:
        raw_mode = self._remote_state.attributes.get("color_mode")
        supported = self.supported_color_modes
        if isinstance(raw_mode, str):
            try:
                parsed = ColorMode(raw_mode)
                if parsed in supported:
                    return parsed
            except ValueError:
                pass
        return next(iter(supported))

    @property
    def is_on(self) -> bool | None:
        raw = self._remote_state.state
        if raw is None or raw in (STATE_UNKNOWN, STATE_UNAVAILABLE):
            return None
        if raw == STATE_ON:
            return True
        if raw == STATE_OFF:
            return False
        return None

    @property
    def brightness(self) -> int | None:
        val = self._remote_state.attributes.get(ATTR_BRIGHTNESS)
        return int(val) if isinstance(val, (int, float)) and not isinstance(val, bool) else None

    @property
    def color_temp_kelvin(self) -> int | None:
        val = self._remote_state.attributes.get(ATTR_COLOR_TEMP_KELVIN)
        return int(val) if isinstance(val, (int, float)) and not isinstance(val, bool) else None

    @property
    def rgb_color(self) -> tuple[int, int, int] | None:
        val = self._remote_state.attributes.get(ATTR_RGB_COLOR)
        if isinstance(val, (list, tuple)) and len(val) == 3:
            return (int(val[0]), int(val[1]), int(val[2]))
        return None

    @property
    def hs_color(self) -> tuple[float, float] | None:
        val = self._remote_state.attributes.get(ATTR_HS_COLOR)
        if isinstance(val, (list, tuple)) and len(val) == 2:
            return (float(val[0]), float(val[1]))
        return None

    async def async_turn_on(self, **kwargs: Any) -> None:
        payload = self._filter_allowed_payload("turn_on", kwargs)
        await self._coordinator.async_call_remote_service(
            self._remote_entity_id, "turn_on", payload
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        payload = self._filter_allowed_payload("turn_off", kwargs)
        await self._coordinator.async_call_remote_service(
            self._remote_entity_id, "turn_off", payload
        )
