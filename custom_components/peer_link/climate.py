"""Read-write climate platform for Peer Link (respecting owner temperature bounds)."""
from __future__ import annotations

from typing import Any

from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import PeerLinkCoordinator, RemoteEntityDescriptor
from .entity import PeerLinkEntity, setup_platform_entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    setup_platform_entities(hass, entry, async_add_entities, "climate", PeerLinkClimate)


class PeerLinkClimate(PeerLinkEntity, ClimateEntity):
    """Native read-write climate entity reflecting allowed services and bounds."""

    def __init__(
        self,
        coordinator: PeerLinkCoordinator,
        descriptor: RemoteEntityDescriptor,
    ) -> None:
        super().__init__(coordinator, descriptor)
        unit = descriptor.capabilities.get("temperature_unit") or descriptor.unit_of_measurement
        self._attr_temperature_unit = unit or UnitOfTemperature.CELSIUS

    @property
    def supported_features(self) -> ClimateEntityFeature:
        allowed = self._descriptor.allowed_services
        features = ClimateEntityFeature(0)
        if "set_temperature" in allowed:
            keys = set(allowed["set_temperature"])
            if "target_temp_high" in keys or "target_temp_low" in keys:
                features |= ClimateEntityFeature.TARGET_TEMPERATURE_RANGE
            if ATTR_TEMPERATURE in keys or not keys:
                features |= ClimateEntityFeature.TARGET_TEMPERATURE
        if "set_preset_mode" in allowed:
            features |= ClimateEntityFeature.PRESET_MODE
        if "set_fan_mode" in allowed:
            features |= ClimateEntityFeature.FAN_MODE
        if "turn_on" in allowed:
            features |= ClimateEntityFeature.TURN_ON
        if "turn_off" in allowed:
            features |= ClimateEntityFeature.TURN_OFF
        return features

    @property
    def hvac_modes(self) -> list[HVACMode]:
        raw_modes = self._descriptor.capabilities.get("hvac_modes")
        parsed: list[HVACMode] = []
        if isinstance(raw_modes, list):
            for mode in raw_modes:
                try:
                    parsed.append(HVACMode(mode))
                except ValueError:
                    continue
        if parsed:
            return parsed
        return [HVACMode.OFF, HVACMode.HEAT]

    @property
    def hvac_mode(self) -> HVACMode | None:
        raw = self._remote_state.state
        if not raw:
            return None
        try:
            return HVACMode(raw)
        except ValueError:
            return None

    @property
    def native_current_temperature(self) -> float | None:
        val = self._remote_state.attributes.get("current_temperature")
        return float(val) if isinstance(val, (int, float)) and not isinstance(val, bool) else None

    @property
    def native_target_temperature(self) -> float | None:
        val = self._remote_state.attributes.get(ATTR_TEMPERATURE)
        return float(val) if isinstance(val, (int, float)) and not isinstance(val, bool) else None

    @property
    def min_temp(self) -> float:
        bound = self._descriptor.bounds.get(ATTR_TEMPERATURE, {})
        if "min" in bound:
            return float(bound["min"])
        cap = self._descriptor.capabilities.get("min_temp")
        return float(cap) if isinstance(cap, (int, float)) else 7.0

    @property
    def max_temp(self) -> float:
        bound = self._descriptor.bounds.get(ATTR_TEMPERATURE, {})
        if "max" in bound:
            return float(bound["max"])
        cap = self._descriptor.capabilities.get("max_temp")
        return float(cap) if isinstance(cap, (int, float)) else 35.0

    @property
    def preset_modes(self) -> list[str] | None:
        val = self._descriptor.capabilities.get("preset_modes")
        return list(val) if isinstance(val, list) else None

    @property
    def preset_mode(self) -> str | None:
        val = self._remote_state.attributes.get("preset_mode")
        return str(val) if val is not None else None

    @property
    def fan_modes(self) -> list[str] | None:
        val = self._descriptor.capabilities.get("fan_modes")
        return list(val) if isinstance(val, list) else None

    @property
    def fan_mode(self) -> str | None:
        val = self._remote_state.attributes.get("fan_mode")
        return str(val) if val is not None else None

    async def async_set_temperature(self, **kwargs: Any) -> None:
        payload = self._filter_allowed_payload("set_temperature", kwargs)
        await self._coordinator.async_call_remote_service(
            self._remote_entity_id, "set_temperature", payload
        )

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        payload = self._filter_allowed_payload("set_hvac_mode", {"hvac_mode": str(hvac_mode)})
        await self._coordinator.async_call_remote_service(
            self._remote_entity_id, "set_hvac_mode", payload
        )

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        payload = self._filter_allowed_payload(
            "set_preset_mode", {"preset_mode": preset_mode}
        )
        await self._coordinator.async_call_remote_service(
            self._remote_entity_id, "set_preset_mode", payload
        )

    async def async_set_fan_mode(self, fan_mode: str) -> None:
        payload = self._filter_allowed_payload("set_fan_mode", {"fan_mode": fan_mode})
        await self._coordinator.async_call_remote_service(
            self._remote_entity_id, "set_fan_mode", payload
        )

    async def async_turn_on(self) -> None:
        await self._coordinator.async_call_remote_service(
            self._remote_entity_id, "turn_on", {}
        )

    async def async_turn_off(self) -> None:
        await self._coordinator.async_call_remote_service(
            self._remote_entity_id, "turn_off", {}
        )
