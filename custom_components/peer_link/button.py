"""Execute-only button platform for remote scripts and automations."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity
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
    setup_platform_entities(hass, entry, async_add_entities, "button", PeerLinkButton)


class PeerLinkButton(PeerLinkEntity, ButtonEntity):
    """One-shot execution button for a remote script or automation."""

    def __init__(
        self,
        coordinator: PeerLinkCoordinator,
        descriptor: RemoteEntityDescriptor,
    ) -> None:
        super().__init__(coordinator, descriptor)

    async def async_press(self) -> None:
        source = self._descriptor.source_domain
        if source == "script":
            await self._coordinator.async_call_remote_service(
                self._remote_entity_id, "turn_on", {}
            )
        elif source == "automation":
            await self._coordinator.async_call_remote_service(
                self._remote_entity_id, "trigger", {"skip_condition": False}
            )
