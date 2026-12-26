"""Read-only binary_sensor platform (binary_sensors, RO switches/lights/locks/covers)."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import PeerLinkCoordinator, RemoteEntityDescriptor
from .entity import PeerLinkEntity, setup_platform_entities

_LOCK_ON_STATES = frozenset({"unlocked", "unlocking", "open", "opening", "jammed"})
_LOCK_OFF_STATES = frozenset({"locked", "locking"})
_COVER_ON_STATES = frozenset({"open", "opening"})
_COVER_OFF_STATES = frozenset({"closed", "closing"})


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    setup_platform_entities(
        hass, entry, async_add_entities, "binary_sensor", PeerLinkBinarySensor
    )


class PeerLinkBinarySensor(PeerLinkEntity, BinarySensorEntity):
    """Native read-only binary sensor projected from a remote peer entity."""

    def __init__(
        self,
        coordinator: PeerLinkCoordinator,
        descriptor: RemoteEntityDescriptor,
    ) -> None:
        super().__init__(coordinator, descriptor)
        if descriptor.device_class:
            self._attr_device_class = descriptor.device_class

    @property
    def is_on(self) -> bool | None:
        raw = self._remote_state.state
        if raw is None or raw in (STATE_UNKNOWN, STATE_UNAVAILABLE):
            return None

        source = self._descriptor.source_domain
        if source == "lock":
            if raw in _LOCK_ON_STATES:
                return True
            if raw in _LOCK_OFF_STATES:
                return False
            return None
        if source == "cover":
            if raw in _COVER_ON_STATES:
                return True
            if raw in _COVER_OFF_STATES:
                return False
            return None

        if raw == STATE_ON:
            return True
        if raw == STATE_OFF:
            return False
        return None
