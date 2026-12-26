"""Read-write switch platform for Peer Link."""
from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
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
    setup_platform_entities(hass, entry, async_add_entities, "switch", PeerLinkSwitch)


class PeerLinkSwitch(PeerLinkEntity, SwitchEntity):
    """Native read-write switch backed by a remote peer switch."""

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
        if raw == STATE_ON:
            return True
        if raw == STATE_OFF:
            return False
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
