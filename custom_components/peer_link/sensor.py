"""Read-only sensor platform for Peer Link (sensors, RO alarms, RO climates)."""
from __future__ import annotations

import math
from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import PeerLinkCoordinator, RemoteEntityDescriptor
from .entity import PeerLinkEntity, setup_platform_entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    setup_platform_entities(hass, entry, async_add_entities, "sensor", PeerLinkSensor)


class PeerLinkSensor(PeerLinkEntity, SensorEntity):
    """Native read-only sensor backed by a remote peer entity."""

    def __init__(
        self,
        coordinator: PeerLinkCoordinator,
        descriptor: RemoteEntityDescriptor,
    ) -> None:
        super().__init__(coordinator, descriptor)
        if descriptor.device_class:
            self._attr_device_class = descriptor.device_class
        if descriptor.unit_of_measurement:
            self._attr_native_unit_of_measurement = descriptor.unit_of_measurement
        if descriptor.state_class:
            self._attr_state_class = descriptor.state_class

    @property
    def native_value(self) -> Any:
        raw = self._remote_state.state
        if raw is None or raw in (STATE_UNKNOWN, STATE_UNAVAILABLE):
            return None
        if self._descriptor.state_class or self._descriptor.unit_of_measurement:
            try:
                num = float(raw)
                if math.isfinite(num):
                    return num
            except (TypeError, ValueError):
                pass
        return raw
