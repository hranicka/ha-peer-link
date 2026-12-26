"""Base entity class and shared dynamic platform setup for Peer Link."""
from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import slugify

from .const import DOMAIN
from .coordinator import PeerLinkCoordinator, RemoteEntityDescriptor, RemoteEntityState


def setup_platform_entities(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
    platform: str,
    entity_cls: type[PeerLinkEntity],
) -> None:
    """Register dynamic entity creation for a Peer Link platform."""
    coordinator: PeerLinkCoordinator = hass.data[DOMAIN]["coordinators"][entry.entry_id]

    @callback
    def _async_add_discovered(descriptors: list[RemoteEntityDescriptor]) -> None:
        entities = [entity_cls(coordinator, desc) for desc in descriptors]
        if entities:
            async_add_entities(entities)

    unsub = coordinator.register_platform_callback(platform, _async_add_discovered)
    entry.async_on_unload(unsub)


class PeerLinkEntity(Entity):
    """Base class for all native entities backed by a remote Peer Link peer."""

    _attr_should_poll = False
    _attr_has_entity_name = False

    def __init__(
        self,
        coordinator: PeerLinkCoordinator,
        descriptor: RemoteEntityDescriptor,
    ) -> None:
        self._coordinator = coordinator
        self._remote_entity_id = descriptor.entity_id
        self._attr_unique_id = f"{coordinator.peer_id}__{descriptor.entity_id}"

        remote_object_id = descriptor.entity_id.split(".", 1)[1]
        prefix = coordinator.entity_prefix
        if prefix:
            self._attr_name = f"{prefix} {descriptor.name}"
            self._attr_suggested_object_id = f"{slugify(prefix)}_{remote_object_id}"
        else:
            self._attr_name = descriptor.name
            self._attr_suggested_object_id = remote_object_id

        if descriptor.icon:
            self._attr_icon = descriptor.icon

        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.peer_id)},
            name=f"Peer Link: {coordinator.peer_id}",
            manufacturer="Peer Link",
            model="Home Assistant Peer",
        )

    @property
    def _descriptor(self) -> RemoteEntityDescriptor:
        desc = self._coordinator.get_descriptor(self._remote_entity_id)
        assert desc is not None
        return desc

    @property
    def _remote_state(self) -> RemoteEntityState:
        return self._coordinator.get_state(self._remote_entity_id)

    @property
    def available(self) -> bool:
        """Return False immediately whenever the peer WebSocket is disconnected."""
        return self._coordinator.is_entity_available(self._remote_entity_id)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs = dict(self._remote_state.attributes)
        attrs["peer_id"] = self._coordinator.peer_id
        attrs["remote_entity_id"] = self._remote_entity_id
        return attrs

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            self._coordinator.add_entity_listener(
                self._remote_entity_id, self.async_write_ha_state
            )
        )

    def _filter_allowed_payload(
        self, service: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        """Filter outgoing payload keys to those declared in the peer's manifest."""
        allowed = set(self._descriptor.allowed_services.get(service, ()))
        return {k: v for k, v in payload.items() if k in allowed and v is not None}
