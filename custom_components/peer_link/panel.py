"""Custom sidebar panel registration for Peer Link."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant

from .const import (
    DOMAIN,
    PANEL_ICON,
    PANEL_STATIC_URL,
    PANEL_TITLE,
    PANEL_URL_PATH,
    PANEL_VERSION,
    PANEL_WEBCOMPONENT_NAME,
)

_LOGGER = logging.getLogger(__name__)

_FRONTEND_DIR = Path(__file__).resolve().parent / "frontend"


async def async_register_peer_link_panel(hass: HomeAssistant) -> None:
    """Serve frontend static assets and register the admin Peer Link sidebar panel."""
    domain_data: dict[str, Any] = hass.data.setdefault(DOMAIN, {})

    if not domain_data.get("static_path_registered"):
        http_comp = getattr(hass, "http", None)
        if http_comp is not None and hasattr(http_comp, "async_register_static_paths"):
            await http_comp.async_register_static_paths(
                [
                    StaticPathConfig(
                        PANEL_STATIC_URL,
                        str(_FRONTEND_DIR),
                        cache_headers=False,
                    )
                ]
            )
            domain_data["static_path_registered"] = True

    if domain_data.get("panel_registered"):
        return

    if PANEL_URL_PATH in hass.data.get("frontend_panels", {}):
        domain_data["panel_registered"] = True
        return

    await panel_custom.async_register_panel(
        hass,
        webcomponent_name=PANEL_WEBCOMPONENT_NAME,
        frontend_url_path=PANEL_URL_PATH,
        sidebar_title=PANEL_TITLE,
        sidebar_icon=PANEL_ICON,
        module_url=f"{PANEL_STATIC_URL}/peer-link-panel.js?v={PANEL_VERSION}",
        embed_iframe=False,
        require_admin=True,
    )
    domain_data["panel_registered"] = True
    _LOGGER.debug("Registered Peer Link management panel at /%s", PANEL_URL_PATH)


def async_unregister_peer_link_panel(hass: HomeAssistant) -> None:
    """Remove the Peer Link sidebar panel when no peers remain configured."""
    domain_data = hass.data.get(DOMAIN)
    if not domain_data or not domain_data.get("panel_registered"):
        return

    try:
        frontend.async_remove_panel(hass, PANEL_URL_PATH)
    except Exception:
        _LOGGER.debug("Failed to remove Peer Link panel", exc_info=True)
    finally:
        domain_data["panel_registered"] = False
