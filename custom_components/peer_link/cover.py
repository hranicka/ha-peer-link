"""Read-write cover platform for Peer Link."""
from __future__ import annotations

from typing import Any

from homeassistant.components.cover import (
    ATTR_POSITION,
    ATTR_TILT_POSITION,
    CoverEntity,
    CoverEntityFeature,
)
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
    setup_platform_entities(hass, entry, async_add_entities, "cover", PeerLinkCover)


class PeerLinkCover(PeerLinkEntity, CoverEntity):
    """Native read-write cover exposing only services allowed by the peer policy."""

    def __init__(
        self,
        coordinator: PeerLinkCoordinator,
        descriptor: RemoteEntityDescriptor,
    ) -> None:
        super().__init__(coordinator, descriptor)
        if descriptor.device_class:
            self._attr_device_class = descriptor.device_class

    @property
    def supported_features(self) -> CoverEntityFeature:
        allowed = self._descriptor.allowed_services
        features = CoverEntityFeature(0)
        if "open_cover" in allowed:
            features |= CoverEntityFeature.OPEN
        if "close_cover" in allowed:
            features |= CoverEntityFeature.CLOSE
        if "stop_cover" in allowed:
            features |= CoverEntityFeature.STOP
        if "set_cover_position" in allowed:
            features |= CoverEntityFeature.SET_POSITION
        if "open_cover_tilt" in allowed:
            features |= CoverEntityFeature.OPEN_TILT
        if "close_cover_tilt" in allowed:
            features |= CoverEntityFeature.CLOSE_TILT
        if "stop_cover_tilt" in allowed:
            features |= CoverEntityFeature.STOP_TILT
        if "set_cover_tilt_position" in allowed:
            features |= CoverEntityFeature.SET_TILT_POSITION
        return features

    @property
    def is_closed(self) -> bool | None:
        raw = self._remote_state.state
        if raw == "closed":
            return True
        if raw in ("open", "opening", "closing"):
            return False
        return None

    @property
    def is_opening(self) -> bool:
        return self._remote_state.state == "opening"

    @property
    def is_closing(self) -> bool:
        return self._remote_state.state == "closing"

    @property
    def current_cover_position(self) -> int | None:
        val = self._remote_state.attributes.get("current_position")
        return int(val) if isinstance(val, (int, float)) and not isinstance(val, bool) else None

    @property
    def current_cover_tilt_position(self) -> int | None:
        val = self._remote_state.attributes.get("current_tilt_position")
        return int(val) if isinstance(val, (int, float)) and not isinstance(val, bool) else None

    async def async_open_cover(self, **kwargs: Any) -> None:
        await self._coordinator.async_call_remote_service(
            self._remote_entity_id, "open_cover", {}
        )

    async def async_close_cover(self, **kwargs: Any) -> None:
        await self._coordinator.async_call_remote_service(
            self._remote_entity_id, "close_cover", {}
        )

    async def async_stop_cover(self, **kwargs: Any) -> None:
        await self._coordinator.async_call_remote_service(
            self._remote_entity_id, "stop_cover", {}
        )

    async def async_set_cover_position(self, **kwargs: Any) -> None:
        payload = self._filter_allowed_payload(
            "set_cover_position", {ATTR_POSITION: kwargs.get(ATTR_POSITION)}
        )
        await self._coordinator.async_call_remote_service(
            self._remote_entity_id, "set_cover_position", payload
        )

    async def async_set_cover_tilt_position(self, **kwargs: Any) -> None:
        payload = self._filter_allowed_payload(
            "set_cover_tilt_position",
            {ATTR_TILT_POSITION: kwargs.get(ATTR_TILT_POSITION)},
        )
        await self._coordinator.async_call_remote_service(
            self._remote_entity_id, "set_cover_tilt_position", payload
        )
