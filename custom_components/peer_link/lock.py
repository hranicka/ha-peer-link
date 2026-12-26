"""Read-write lock platform for Peer Link."""
from __future__ import annotations

from typing import Any

from homeassistant.components.lock import LockEntity, LockEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import PeerLinkCoordinator, RemoteEntityDescriptor
from .entity import PeerLinkEntity, setup_platform_entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    setup_platform_entities(hass, entry, async_add_entities, "lock", PeerLinkLock)


class PeerLinkLock(PeerLinkEntity, LockEntity):
    """Native read-write lock exposing only services allowed by the peer policy."""

    def __init__(
        self,
        coordinator: PeerLinkCoordinator,
        descriptor: RemoteEntityDescriptor,
    ) -> None:
        super().__init__(coordinator, descriptor)

    @property
    def supported_features(self) -> LockEntityFeature:
        if "open" in self._descriptor.allowed_services:
            return LockEntityFeature.OPEN
        return LockEntityFeature(0)

    @property
    def is_locked(self) -> bool | None:
        raw = self._remote_state.state
        if raw == "locked":
            return True
        if raw in ("unlocked", "unlocking", "locking", "open", "opening", "jammed"):
            return False
        return None

    @property
    def is_locking(self) -> bool:
        return self._remote_state.state == "locking"

    @property
    def is_unlocking(self) -> bool:
        return self._remote_state.state == "unlocking"

    @property
    def is_jammed(self) -> bool:
        return self._remote_state.state == "jammed"

    @property
    def is_open(self) -> bool:
        return self._remote_state.state == "open"

    @property
    def is_opening(self) -> bool:
        return self._remote_state.state == "opening"

    async def async_lock(self, **kwargs: Any) -> None:
        payload = self._filter_allowed_payload("lock", kwargs)
        await self._coordinator.async_call_remote_service(
            self._remote_entity_id, "lock", payload
        )

    async def async_unlock(self, **kwargs: Any) -> None:
        payload = self._filter_allowed_payload("unlock", kwargs)
        await self._coordinator.async_call_remote_service(
            self._remote_entity_id, "unlock", payload
        )

    async def async_open(self, **kwargs: Any) -> None:
        payload = self._filter_allowed_payload("open", kwargs)
        await self._coordinator.async_call_remote_service(
            self._remote_entity_id, "open", payload
        )
