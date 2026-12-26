"""The Peer Link integration for secure bidirectional HA-to-HA entity sharing."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import SOURCE_IMPORT, ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv
import voluptuous as vol

from .client import PeerLinkClient
from .const import (
    CONF_MANAGED_BY,
    CONF_PEER_ID,
    CONF_PEERS,
    DOMAIN,
    MANAGED_BY_YAML,
    PLATFORMS,
    ROLE_CLIENT,
    ROLE_SERVER,
    SERVICE_RELOAD,
)
from .coordinator import PeerLinkCoordinator
from .panel import async_register_peer_link_panel, async_unregister_peer_link_panel
from .panel_api import async_notify_panel_subscribers, async_register_ws_commands
from .policy import PeerConfig, PolicyConfigError
from .ws_view import PeerLinkWebSocketView

_LOGGER = logging.getLogger(__name__)


def _validate_yaml_domain_config(raw: Any) -> dict[str, Any]:
    """Validate the top-level `peer_link:` YAML configuration block."""
    if raw is None:
        return {CONF_PEERS: {}}
    if not isinstance(raw, dict):
        raise vol.Invalid("peer_link configuration must be a mapping")
    peers = raw.get(CONF_PEERS, {})
    if peers is None:
        peers = {}
    if not isinstance(peers, dict):
        raise vol.Invalid("peer_link.peers must be a mapping of peer_id -> config")

    validated_peers: dict[str, dict[str, Any]] = {}
    for peer_id, peer_raw in peers.items():
        try:
            cfg = PeerConfig.from_mapping(
                peer_id, {**(peer_raw or {}), CONF_MANAGED_BY: MANAGED_BY_YAML}
            )
        except PolicyConfigError as err:
            raise vol.Invalid(f"Invalid peer_link peer {peer_id!r}: {err}") from err
        validated_peers[cfg.peer_id] = cfg.to_entry_data()
    return {CONF_PEERS: validated_peers}


CONFIG_SCHEMA = vol.Schema(
    {DOMAIN: _validate_yaml_domain_config},
    extra=vol.ALLOW_EXTRA,
)


def _ensure_domain_data(hass: HomeAssistant) -> dict[str, Any]:
    data = hass.data.setdefault(
        DOMAIN,
        {
            "view_registered": False,
            "server_peers": {},
            "coordinators": {},
            "clients": {},
        },
    )
    if not data["view_registered"] and getattr(hass, "http", None) is not None:
        hass.http.register_view(PeerLinkWebSocketView(data["server_peers"], hass=hass))
        data["view_registered"] = True
    return data


async def _async_sync_yaml_peers(
    hass: HomeAssistant, domain_config: dict[str, Any] | None
) -> None:
    """Sync YAML-defined peers into SOURCE_IMPORT config entries."""
    yaml_peers: dict[str, dict[str, Any]] = (
        domain_config.get(CONF_PEERS, {}) if domain_config else {}
    )
    existing_entries = hass.config_entries.async_entries(DOMAIN)
    by_unique_id = {entry.unique_id: entry for entry in existing_entries if entry.unique_id}

    for peer_id, entry_data in yaml_peers.items():
        existing = by_unique_id.get(peer_id)
        if existing is None:
            hass.async_create_task(
                hass.config_entries.flow.async_init(
                    DOMAIN,
                    context={"source": SOURCE_IMPORT},
                    data=entry_data,
                )
            )
        elif existing.source == SOURCE_IMPORT:
            if existing.data != entry_data:
                if existing.options:
                    _LOGGER.info(
                        "Peer Link YAML peer %s has UI overrides; updated YAML base is kept "
                        "under the active UI overrides until reset to YAML.",
                        peer_id,
                    )
                hass.config_entries.async_update_entry(existing, data=entry_data)
                if existing.state is not ConfigEntryState.LOADED:
                    hass.config_entries.async_schedule_reload(existing.entry_id)
        else:
            _LOGGER.warning(
                "Peer Link peer %s is defined in YAML but already configured via UI; "
                "keeping UI entry",
                peer_id,
            )

    # Remove stale YAML-managed entries that were deleted from configuration.yaml
    for existing in existing_entries:
        if existing.source == SOURCE_IMPORT and existing.unique_id not in yaml_peers:
            await hass.config_entries.async_remove(existing.entry_id)


async def async_setup(hass: HomeAssistant, config: dict[str, Any]) -> bool:
    """Set up Peer Link from configuration.yaml (optional; UI-only works too)."""
    _ensure_domain_data(hass)
    async_register_ws_commands(hass)
    await async_register_peer_link_panel(hass)

    if DOMAIN in config:
        await _async_sync_yaml_peers(hass, config[DOMAIN])

    async def _handle_reload(_call: ServiceCall) -> None:
        from homeassistant.helpers.reload import async_integration_yaml_config

        fresh = await async_integration_yaml_config(hass, DOMAIN)
        await _async_sync_yaml_peers(hass, fresh.get(DOMAIN) if fresh else None)
        async_notify_panel_subscribers(hass)

    if not hass.services.has_service(DOMAIN, SERVICE_RELOAD):
        hass.services.async_register(DOMAIN, SERVICE_RELOAD, _handle_reload)

    return True


def _merged_entry_config(entry: ConfigEntry) -> PeerConfig:
    merged = dict(entry.options) if entry.options else dict(entry.data)
    peer_id = merged.get(CONF_PEER_ID) or entry.unique_id
    return PeerConfig.from_mapping(peer_id, merged)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up a single Peer Link peer from a ConfigEntry (UI or YAML import)."""
    domain_data = _ensure_domain_data(hass)
    async_register_ws_commands(hass)
    await async_register_peer_link_panel(hass)
    peer_config = _merged_entry_config(entry)

    coordinator = PeerLinkCoordinator(hass, peer_config)
    await coordinator.async_start()

    domain_data["coordinators"][entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    unsub_panel = coordinator.add_global_listener(
        lambda: async_notify_panel_subscribers(hass)
    )
    entry.async_on_unload(unsub_panel)

    if peer_config.role == ROLE_SERVER:
        domain_data["server_peers"][peer_config.peer_id] = coordinator
    elif peer_config.role == ROLE_CLIENT:
        client = PeerLinkClient(hass, coordinator)
        domain_data["clients"][entry.entry_id] = client
        client.start()

    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    async_notify_panel_subscribers(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a Peer Link ConfigEntry cleanly."""
    domain_data = hass.data.get(DOMAIN)
    if not domain_data:
        return True

    coordinator: PeerLinkCoordinator | None = domain_data["coordinators"].pop(
        entry.entry_id, None
    )
    client: PeerLinkClient | None = domain_data["clients"].pop(entry.entry_id, None)

    if coordinator is not None:
        if domain_data["server_peers"].get(coordinator.peer_id) is coordinator:
            domain_data["server_peers"].pop(coordinator.peer_id, None)

    if client is not None:
        await client.async_stop()

    if coordinator is not None:
        await coordinator.async_stop()

    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    async_notify_panel_subscribers(hass)
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Remove the custom sidebar panel when the last peer entry is deleted."""
    remaining = [
        e for e in hass.config_entries.async_entries(DOMAIN) if e.entry_id != entry.entry_id
    ]
    if not remaining:
        async_unregister_peer_link_panel(hass)


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload a Peer Link ConfigEntry after options change."""
    await hass.config_entries.async_reload(entry.entry_id)
