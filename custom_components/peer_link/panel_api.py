"""Admin-only Home Assistant WebSocket API for the Peer Link management UI."""
from __future__ import annotations

from collections.abc import Callable
import logging
from typing import Any

from homeassistant.components import websocket_api
from homeassistant.config_entries import SOURCE_IMPORT, SOURCE_USER, ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
)
import voluptuous as vol

from .const import (
    CONF_ALLOW_INSECURE_WS,
    CONF_ALLOW_SKIP_CONDITION,
    CONF_ALLOWED_MODES,
    CONF_ALLOWED_NETWORKS,
    CONF_ALLOWED_SERVICES,
    CONF_ATTRIBUTES,
    CONF_BOUNDS,
    CONF_CLIENT_ID,
    CONF_ENTITY_ID,
    CONF_ENTITY_PREFIX,
    CONF_EXCLUDE,
    CONF_EXPORTS,
    CONF_IMPORTS,
    CONF_INCLUDE,
    CONF_MANAGED_BY,
    CONF_MODE,
    CONF_PAIRING_CODE,
    CONF_PEER_ID,
    CONF_ROLE,
    CONF_SECRET,
    CONF_URL,
    DEFAULT_RW_SERVICES,
    DOMAIN,
    DOMAIN_SERVICE_CATALOG,
    EXECUTE_DOMAINS,
    MANAGED_BY_UI,
    MANAGED_BY_YAML,
    MODE_EXECUTE,
    MODE_READ_ONLY,
    MODE_READ_WRITE,
    PRIVATE_LAN_NETWORKS,
    ROLE_SERVER,
    RW_PLATFORMS,
    SERVICE_RELOAD,
    VALID_MODES,
    WS_ENDPOINT,
)
from .coordinator import PeerLinkCoordinator
from .policy import (
    ExportRule,
    PeerConfig,
    PolicyConfigError,
    decode_pairing_code,
    resolve_target_platform,
)

_LOGGER = logging.getLogger(__name__)

# UI-noise attributes hidden from the default clickable attribute picker
_UI_IGNORED_ATTRIBUTES: frozenset[str] = frozenset(
    {
        "friendly_name",
        "icon",
        "entity_picture",
        "supported_features",
        "supported_color_modes",
        "min_color_temp_kelvin",
        "max_color_temp_kelvin",
        "min_mireds",
        "max_mireds",
        "effect_list",
        "hvac_modes",
        "preset_modes",
        "fan_modes",
        "swing_modes",
        "min_temp",
        "max_temp",
        "target_temp_step",
        "options",
        "editable",
        "restored",
        "assumed_state",
        "attribution",
        "device_class",
        "state_class",
        "unit_of_measurement",
    }
)

_SENSITIVE_ATTR_SUBSTRINGS: tuple[str, ...] = (
    "code",
    "pin",
    "pass",
    "secret",
    "token",
    "key",
)


def _merged_entry_dict(entry: ConfigEntry) -> dict[str, Any]:
    # Options always contain a full PeerConfig snapshot when UI overrides exist.
    # Using them as the sole source lets UI edits clear fields that exist in the
    # YAML base (e.g. allowed_networks or exports) instead of inheriting them.
    return dict(entry.options) if entry.options else dict(entry.data)


def _merged_peer_config(entry: ConfigEntry) -> PeerConfig:
    merged = _merged_entry_dict(entry)
    peer_id = merged.get(CONF_PEER_ID) or entry.unique_id
    return PeerConfig.from_mapping(peer_id, merged)


def _yaml_scalar(value: Any) -> str:
    """Format a simple YAML scalar cleanly without PyYAML quoting noise."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    text = str(value)
    if text == "":
        return '""'
    special_chars = set(":#[]{}&*!|>'\"%@`,?")
    if (
        any(ch in special_chars for ch in text)
        or text.strip() != text
        or text.lower() in {"true", "false", "null", "yes", "no", "on", "off"}
    ):
        escaped = text.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    return text


def build_yaml_snippet(cfg: PeerConfig) -> str:
    """Build a clean, copy-paste-ready YAML snippet (never exposing raw secrets)."""
    lines: list[str] = [
        "peer_link:",
        "  peers:",
        f"    {cfg.peer_id}:",
        f"      role: {cfg.role}",
        f"      secret: !secret peer_{cfg.peer_id}_token",
    ]
    if cfg.url:
        lines.append(f"      url: {_yaml_scalar(cfg.url)}")
    if cfg.client_id and cfg.client_id != cfg.peer_id:
        lines.append(f"      client_id: {_yaml_scalar(cfg.client_id)}")
    if cfg.allow_insecure_ws:
        lines.append("      allow_insecure_ws: true")
    if cfg.allowed_networks:
        nets = ", ".join(_yaml_scalar(n) for n in cfg.allowed_networks)
        lines.append(f"      allowed_networks: [{nets}]")
    lines.append(f"      entity_prefix: {_yaml_scalar(cfg.entity_prefix)}")

    if cfg.export_policy.rules:
        lines.append("      exports:")
        for rule in cfg.export_policy.rules.values():
            lines.append(f"        - entity_id: {rule.entity_id}")
            lines.append(f"          mode: {rule.mode}")
            if rule.attributes:
                attr_list = ", ".join(_yaml_scalar(a) for a in sorted(rule.attributes))
                lines.append(f"          attributes: [{attr_list}]")
            if rule.mode == MODE_READ_WRITE and rule.allowed_services:
                lines.append("          allowed_services:")
                for svc, keys in sorted(rule.allowed_services.items()):
                    key_list = ", ".join(_yaml_scalar(k) for k in sorted(keys))
                    lines.append(f"            {svc}: [{key_list}]")
            if rule.mode == MODE_READ_WRITE and rule.bounds:
                lines.append("          bounds:")
                for param, bound in sorted(rule.bounds.items()):
                    parts: list[str] = []
                    if bound.min_value is not None:
                        parts.append(f"min: {bound.min_value}")
                    if bound.max_value is not None:
                        parts.append(f"max: {bound.max_value}")
                    lines.append(f"            {param}: {{ {', '.join(parts)} }}")
            if rule.mode == MODE_EXECUTE and rule.source_domain == "automation":
                if rule.enforce_skip_condition_false:
                    lines.append("          force_skip_condition: false")
                else:
                    lines.append("          allow_skip_condition: true")
    else:
        lines.append("      exports: []")

    inc_str = ", ".join(_yaml_scalar(p) for p in cfg.import_policy.include)
    exc_str = ", ".join(_yaml_scalar(p) for p in cfg.import_policy.exclude)
    modes_str = ", ".join(sorted(cfg.import_policy.allowed_modes))
    lines.extend(
        [
            "      imports:",
            f"        include: [{inc_str}]",
            f"        exclude: [{exc_str}]",
            f"        allowed_modes: [{modes_str}]",
        ]
    )
    return "\n".join(lines) + "\n"


def _serialize_peer(
    hass: HomeAssistant,
    entry: ConfigEntry,
    coordinator: PeerLinkCoordinator | None,
) -> dict[str, Any]:
    """Serialize a peer ConfigEntry + live runtime status (NEVER includes secret)."""
    cfg = _merged_peer_config(entry)
    registry = er.async_get(hass)
    managed_by = MANAGED_BY_YAML if entry.source == SOURCE_IMPORT else MANAGED_BY_UI
    has_ui_overrides = entry.source == SOURCE_IMPORT and bool(entry.options)

    exports_payload: list[dict[str, Any]] = []
    for rule in cfg.export_policy.rules.values():
        state_obj = hass.states.get(rule.entity_id)
        attrs = getattr(state_obj, "attributes", {}) or {}
        friendly_name = (
            attrs.get("friendly_name")
            or rule.entity_id.split(".", 1)[1].replace("_", " ").title()
        )
        exports_payload.append(
            {
                **rule.to_config_dict(),
                "source_domain": rule.source_domain,
                "target_platform": rule.target_platform,
                "name": str(friendly_name),
                "state": state_obj.state if state_obj is not None else None,
                "exists": state_obj is not None,
                "icon": attrs.get("icon"),
                "enforce_skip_condition_false": rule.enforce_skip_condition_false,
            }
        )

    remote_offered: list[dict[str, Any]] = []
    if coordinator is not None:
        for desc in sorted(
            coordinator.offered_descriptors, key=lambda d: (d.source_domain, d.name.lower())
        ):
            imported = coordinator.is_entity_imported(desc.entity_id)
            local_entity_id: str | None = None
            if imported and registry is not None:
                unique_id = f"{cfg.peer_id}__{desc.entity_id}"
                getter = getattr(registry, "async_get_entity_id", None)
                if callable(getter):
                    local_entity_id = getter(desc.target_platform, DOMAIN, unique_id)
            state_cache = coordinator.get_state(desc.entity_id)
            remote_offered.append(
                {
                    "entity_id": desc.entity_id,
                    "source_domain": desc.source_domain,
                    "target_platform": desc.target_platform,
                    "mode": desc.mode,
                    "name": desc.name,
                    "device_class": desc.device_class,
                    "unit_of_measurement": desc.unit_of_measurement,
                    "icon": desc.icon,
                    "allowed_services": desc.allowed_services,
                    "bounds": desc.bounds,
                    "imported": imported,
                    "available": coordinator.is_entity_available(desc.entity_id)
                    if imported
                    else coordinator.connected,
                    "state": state_cache.state if imported else None,
                    "local_entity_id": local_entity_id,
                }
            )

    return {
        "entry_id": entry.entry_id,
        "peer_id": cfg.peer_id,
        "title": entry.title,
        "role": cfg.role,
        "url": cfg.url or "",
        "client_id": cfg.client_id,
        "allow_insecure_ws": cfg.allow_insecure_ws,
        "allowed_networks": list(cfg.allowed_networks),
        "entity_prefix": cfg.entity_prefix,
        "managed_by": managed_by,
        "has_ui_overrides": has_ui_overrides,
        "has_secret": True,
        "connected": coordinator.connected if coordinator is not None else False,
        "remote_peer_id": coordinator.remote_peer_id if coordinator is not None else None,
        "last_error": coordinator.last_error if coordinator is not None else None,
        "rejected_loop_entities": (
            coordinator.rejected_loop_entities if coordinator is not None else []
        ),
        "exports": exports_payload,
        "imports": cfg.import_policy.to_config_dict(),
        "remote_offered": remote_offered,
        "yaml_snippet": build_yaml_snippet(cfg),
    }


def _get_entry_or_error(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg_id: int,
    entry_id: str,
    *,
    require_ui_managed: bool = False,
) -> ConfigEntry | None:
    entry = hass.config_entries.async_get_entry(entry_id)
    if entry is None or getattr(entry, "domain", DOMAIN) != DOMAIN:
        connection.send_error(msg_id, "not_found", f"Peer Link entry {entry_id!r} not found")
        return None
    if require_ui_managed and entry.source == SOURCE_IMPORT:
        connection.send_error(
            msg_id,
            "yaml_managed",
            "YAML-managed peers must be removed from configuration.yaml instead of deleted in the UI.",
        )
        return None
    return entry


def _supported_modes_for_domain(domain: str) -> list[str]:
    modes = [MODE_READ_ONLY]
    if domain in RW_PLATFORMS:
        modes.append(MODE_READ_WRITE)
    if domain in EXECUTE_DOMAINS:
        modes.append(MODE_EXECUTE)
    return modes


def _is_sensitive_attr(attr_name: str) -> bool:
    lowered = attr_name.lower()
    return any(part in lowered for part in _SENSITIVE_ATTR_SUBSTRINGS)


def _http_to_ws_url(base_url: str | None) -> str | None:
    if not base_url:
        return None
    cleaned = base_url.strip().rstrip("/")
    if cleaned.startswith("https://"):
        return "wss://" + cleaned[len("https://") :] + WS_ENDPOINT
    if cleaned.startswith("http://"):
        return "ws://" + cleaned[len("http://") :] + WS_ENDPOINT
    return None


def _discover_server_ws_urls(hass: HomeAssistant) -> tuple[str | None, str | None]:
    """Best-effort detection of this HA instance's local LAN and external WS URLs."""
    local_ws: str | None = None
    external_ws: str | None = None
    try:
        from homeassistant.helpers import network as ha_network

        get_url = getattr(ha_network, "get_url", None)
        if callable(get_url):
            try:
                local_ws = _http_to_ws_url(
                    get_url(hass, allow_external=False, allow_internal=True)
                )
            except Exception:
                local_ws = None
            try:
                external_ws = _http_to_ws_url(
                    get_url(hass, allow_external=True, allow_internal=False)
                )
            except Exception:
                external_ws = None
    except Exception:
        pass

    # Fallback to hass.config.internal_url / external_url if set
    cfg = getattr(hass, "config", None)
    if local_ws is None and cfg is not None:
        local_ws = _http_to_ws_url(getattr(cfg, "internal_url", None))
    if external_ws is None and cfg is not None:
        external_ws = _http_to_ws_url(getattr(cfg, "external_url", None))

    return local_ws, external_ws


@websocket_api.websocket_command({vol.Required("type"): "peer_link/list"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_list_peers(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return all configured peers, live connection status, and UI metadata."""
    domain_data = hass.data.get(DOMAIN, {})
    coordinators: dict[str, PeerLinkCoordinator] = domain_data.get("coordinators", {})
    entries = hass.config_entries.async_entries(DOMAIN)

    peers: list[dict[str, Any]] = []
    for entry in sorted(entries, key=lambda e: (e.unique_id or e.entry_id)):
        try:
            peers.append(_serialize_peer(hass, entry, coordinators.get(entry.entry_id)))
        except PolicyConfigError as err:
            _LOGGER.warning("Skipping invalid Peer Link entry %s: %s", entry.entry_id, err)

    local_ws_url, external_ws_url = _discover_server_ws_urls(hass)

    connection.send_result(
        msg["id"],
        {
            "peers": peers,
            "ws_endpoint": WS_ENDPOINT,
            "local_ws_url": local_ws_url,
            "external_ws_url": external_ws_url,
            "private_lan_networks": list(PRIVATE_LAN_NETWORKS),
            "rw_domains": sorted(RW_PLATFORMS),
            "execute_domains": sorted(EXECUTE_DOMAINS),
            "default_rw_services": DEFAULT_RW_SERVICES,
            "domain_service_catalog": DOMAIN_SERVICE_CATALOG,
            "valid_modes": list(VALID_MODES),
        },
    )


@websocket_api.websocket_command({vol.Required("type"): "peer_link/local_entities"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_local_entities(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """List local entities eligible for sharing (excluding peer_link anti-loop entities)."""
    entity_reg = er.async_get(hass)
    device_reg = dr.async_get(hass) if hasattr(dr, "async_get") else None
    area_reg = ar.async_get(hass) if hasattr(ar, "async_get") else None

    states_getter = getattr(hass.states, "async_all", None) or getattr(
        hass.states, "all", None
    )
    all_states = list(states_getter()) if callable(states_getter) else []

    entities: list[dict[str, Any]] = []
    for state_obj in all_states:
        entity_id = state_obj.entity_id
        if "." not in entity_id:
            continue
        reg_entry = entity_reg.async_get(entity_id) if entity_reg is not None else None
        # Strict anti-loop protection: never allow selecting peer_link entities
        if reg_entry is not None and getattr(reg_entry, "platform", None) == DOMAIN:
            continue

        domain = entity_id.split(".", 1)[0]
        attrs = getattr(state_obj, "attributes", {}) or {}
        friendly_name = (
            attrs.get("friendly_name")
            or entity_id.split(".", 1)[1].replace("_", " ").title()
        )

        area_name: str | None = None
        if reg_entry is not None and area_reg is not None:
            area_id = getattr(reg_entry, "area_id", None)
            if not area_id and device_reg is not None:
                device_id = getattr(reg_entry, "device_id", None)
                if device_id:
                    dev = device_reg.async_get(device_id)
                    if dev is not None:
                        area_id = getattr(dev, "area_id", None)
            if area_id:
                area = area_reg.async_get_area(area_id)
                if area is not None:
                    area_name = getattr(area, "name", None)

        selectable_attrs = [
            {
                "key": str(key),
                "sensitive": _is_sensitive_attr(str(key)),
            }
            for key in sorted(attrs.keys())
            if str(key) not in _UI_IGNORED_ATTRIBUTES
        ]

        ro_target = resolve_target_platform(domain, MODE_READ_ONLY)
        entities.append(
            {
                "entity_id": entity_id,
                "domain": domain,
                "name": str(friendly_name),
                "state": state_obj.state,
                "icon": attrs.get("icon"),
                "device_class": attrs.get("device_class"),
                "unit_of_measurement": attrs.get("unit_of_measurement"),
                "area_name": area_name,
                "attributes": selectable_attrs,
                "supported_modes": _supported_modes_for_domain(domain),
                "read_only_target_platform": ro_target,
            }
        )

    entities.sort(key=lambda item: (item["domain"], item["name"].lower(), item["entity_id"]))
    connection.send_result(msg["id"], {"entities": entities})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "peer_link/create_peer",
        vol.Required(CONF_PEER_ID): str,
        vol.Optional(CONF_ROLE, default=ROLE_SERVER): str,
        vol.Optional(CONF_SECRET, default=""): str,
        vol.Optional(CONF_URL, default=""): str,
        vol.Optional(CONF_CLIENT_ID, default=""): str,
        vol.Optional(CONF_ALLOW_INSECURE_WS, default=False): bool,
        vol.Optional(CONF_ALLOWED_NETWORKS, default=[]): [str],
        vol.Optional(CONF_ENTITY_PREFIX, default=""): str,
        vol.Optional(CONF_PAIRING_CODE, default=""): str,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_create_peer(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Create a new UI-managed Peer Link connection via ConfigFlow."""
    peer_id = msg[CONF_PEER_ID].strip()
    raw_prefix = msg.get(CONF_ENTITY_PREFIX, "").strip()
    pairing_code = msg.get(CONF_PAIRING_CODE, "").strip()

    try:
        if pairing_code:
            paired = decode_pairing_code(pairing_code)
            candidate: dict[str, Any] = {
                **paired,
                CONF_ENTITY_PREFIX: raw_prefix or peer_id,
                CONF_MANAGED_BY: MANAGED_BY_UI,
            }
        else:
            candidate = {
                CONF_ROLE: msg[CONF_ROLE],
                CONF_SECRET: msg[CONF_SECRET],
                CONF_ALLOW_INSECURE_WS: bool(msg.get(CONF_ALLOW_INSECURE_WS, False)),
                CONF_ENTITY_PREFIX: raw_prefix or peer_id,
                CONF_MANAGED_BY: MANAGED_BY_UI,
            }
            url_val = msg.get(CONF_URL, "").strip()
            if url_val:
                candidate[CONF_URL] = url_val
            client_id_val = msg.get(CONF_CLIENT_ID, "").strip()
            if client_id_val:
                candidate[CONF_CLIENT_ID] = client_id_val
            allowed_nets = [
                n.strip() for n in msg.get(CONF_ALLOWED_NETWORKS, []) if n and n.strip()
            ]
            if allowed_nets:
                candidate[CONF_ALLOWED_NETWORKS] = allowed_nets

        peer_cfg = PeerConfig.from_mapping(peer_id, candidate)
    except PolicyConfigError as err:
        connection.send_error(msg["id"], "invalid_config", str(err))
        return

    existing = {
        e.unique_id for e in hass.config_entries.async_entries(DOMAIN) if e.unique_id
    }
    if peer_cfg.peer_id in existing:
        connection.send_error(
            msg["id"],
            "already_configured",
            f"Peer {peer_cfg.peer_id!r} is already configured",
        )
        return

    flow_input = {
        CONF_PEER_ID: peer_cfg.peer_id,
        CONF_ROLE: peer_cfg.role,
        CONF_SECRET: peer_cfg.secret,
        CONF_URL: peer_cfg.url or "",
        CONF_CLIENT_ID: peer_cfg.client_id,
        CONF_ALLOW_INSECURE_WS: peer_cfg.allow_insecure_ws,
        CONF_ALLOWED_NETWORKS: list(peer_cfg.allowed_networks),
        CONF_ENTITY_PREFIX: peer_cfg.entity_prefix,
    }
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": SOURCE_USER},
        data=flow_input,
    )
    result_type = str(result.get("type", ""))
    if result_type.endswith("create_entry") or result_type == "create_entry":
        created_entry = result.get("result")
        connection.send_result(
            msg["id"],
            {
                "entry_id": getattr(created_entry, "entry_id", None),
                "peer_id": peer_cfg.peer_id,
            },
        )
        return

    reason = result.get("reason") or result.get("errors", {}).get("base") or "create_failed"
    detail = result.get("description_placeholders", {}).get("error_detail") or str(reason)
    connection.send_error(msg["id"], str(reason), detail)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "peer_link/update_connection",
        vol.Required("entry_id"): str,
        vol.Required(CONF_ROLE): str,
        vol.Optional(CONF_SECRET, default=""): str,
        vol.Optional(CONF_URL, default=""): str,
        vol.Optional(CONF_CLIENT_ID, default=""): str,
        vol.Optional(CONF_ALLOW_INSECURE_WS, default=False): bool,
        vol.Optional(CONF_ALLOWED_NETWORKS, default=[]): [str],
        vol.Optional(CONF_ENTITY_PREFIX, default=""): str,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_update_connection(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Update connection settings for a peer (blank secret keeps existing)."""
    entry = _get_entry_or_error(hass, connection, msg["id"], msg["entry_id"])
    if entry is None:
        return

    merged = _merged_entry_dict(entry)
    peer_id = merged.get(CONF_PEER_ID) or entry.unique_id
    updated = dict(merged)
    updated[CONF_ROLE] = msg[CONF_ROLE]
    new_secret = msg.get(CONF_SECRET, "").strip()
    if new_secret:
        updated[CONF_SECRET] = new_secret
    updated[CONF_ALLOW_INSECURE_WS] = bool(msg.get(CONF_ALLOW_INSECURE_WS, False))
    updated[CONF_ENTITY_PREFIX] = msg.get(CONF_ENTITY_PREFIX, "").strip()

    allowed_nets = [
        n.strip() for n in msg.get(CONF_ALLOWED_NETWORKS, []) if n and n.strip()
    ]
    if allowed_nets:
        updated[CONF_ALLOWED_NETWORKS] = allowed_nets
    else:
        updated.pop(CONF_ALLOWED_NETWORKS, None)

    url_val = msg.get(CONF_URL, "").strip()
    if url_val:
        updated[CONF_URL] = url_val
    else:
        updated.pop(CONF_URL, None)

    client_id_val = msg.get(CONF_CLIENT_ID, "").strip()
    if client_id_val:
        updated[CONF_CLIENT_ID] = client_id_val
    else:
        updated.pop(CONF_CLIENT_ID, None)

    try:
        peer_cfg = PeerConfig.from_mapping(peer_id, updated)
    except PolicyConfigError as err:
        connection.send_error(msg["id"], "invalid_config", str(err))
        return

    hass.config_entries.async_update_entry(
        entry,
        title=f"Peer: {peer_cfg.peer_id} ({peer_cfg.role})",
        options=peer_cfg.to_entry_data(),
    )
    connection.send_result(msg["id"], {"ok": True, "peer_id": peer_cfg.peer_id})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "peer_link/delete_peer",
        vol.Required("entry_id"): str,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_delete_peer(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Delete a UI-managed peer ConfigEntry."""
    entry = _get_entry_or_error(
        hass, connection, msg["id"], msg["entry_id"], require_ui_managed=True
    )
    if entry is None:
        return
    await hass.config_entries.async_remove(entry.entry_id)
    connection.send_result(msg["id"], {"ok": True})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "peer_link/set_exports",
        vol.Required("entry_id"): str,
        vol.Required(CONF_EXPORTS): list,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_set_exports(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Validate and save the full owner-side exports list for a peer."""
    entry = _get_entry_or_error(hass, connection, msg["id"], msg["entry_id"])
    if entry is None:
        return

    merged = _merged_entry_dict(entry)
    peer_id = merged.get(CONF_PEER_ID) or entry.unique_id
    registry = er.async_get(hass)

    normalized_exports: list[dict[str, Any]] = []
    try:
        for raw_rule in msg[CONF_EXPORTS]:
            if not isinstance(raw_rule, dict):
                raise PolicyConfigError("Each export entry must be an object")
            rule = ExportRule.from_dict(raw_rule)
            if registry is not None:
                reg_entry = registry.async_get(rule.entity_id)
                if reg_entry is not None and getattr(reg_entry, "platform", None) == DOMAIN:
                    connection.send_error(
                        msg["id"],
                        "anti_loop",
                        f"Cannot re-export Peer Link entity {rule.entity_id}",
                    )
                    return
            normalized_exports.append(rule.to_config_dict())

        updated = {**merged, CONF_EXPORTS: normalized_exports}
        peer_cfg = PeerConfig.from_mapping(peer_id, updated)
    except PolicyConfigError as err:
        connection.send_error(msg["id"], "invalid_config", str(err))
        return

    hass.config_entries.async_update_entry(entry, options=peer_cfg.to_entry_data())
    connection.send_result(
        msg["id"],
        {"ok": True, "exports_count": len(peer_cfg.export_policy.rules)},
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): "peer_link/set_imports",
        vol.Required("entry_id"): str,
        vol.Required(CONF_INCLUDE): [str],
        vol.Required(CONF_EXCLUDE): [str],
        vol.Required(CONF_ALLOWED_MODES): [str],
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_set_imports(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Validate and save consumer-side import filters for a peer."""
    entry = _get_entry_or_error(hass, connection, msg["id"], msg["entry_id"])
    if entry is None:
        return

    merged = _merged_entry_dict(entry)
    peer_id = merged.get(CONF_PEER_ID) or entry.unique_id
    updated = {
        **merged,
        CONF_IMPORTS: {
            CONF_INCLUDE: list(msg[CONF_INCLUDE]),
            CONF_EXCLUDE: list(msg[CONF_EXCLUDE]),
            CONF_ALLOWED_MODES: list(msg[CONF_ALLOWED_MODES]),
        },
    }
    try:
        peer_cfg = PeerConfig.from_mapping(peer_id, updated)
    except PolicyConfigError as err:
        connection.send_error(msg["id"], "invalid_config", str(err))
        return

    hass.config_entries.async_update_entry(entry, options=peer_cfg.to_entry_data())
    connection.send_result(
        msg["id"],
        {"ok": True, "imports": peer_cfg.import_policy.to_config_dict()},
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): "peer_link/reset_overrides",
        vol.Required("entry_id"): str,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_reset_overrides(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Discard UI overrides on a YAML-managed peer and reload its YAML base."""
    entry = _get_entry_or_error(hass, connection, msg["id"], msg["entry_id"])
    if entry is None:
        return
    if entry.source != SOURCE_IMPORT:
        connection.send_error(
            msg["id"],
            "not_yaml_managed",
            "Only YAML-managed peers can reset UI overrides to YAML.",
        )
        return

    hass.config_entries.async_update_entry(entry, options={})
    await hass.services.async_call(DOMAIN, SERVICE_RELOAD, {}, blocking=True)
    connection.send_result(msg["id"], {"ok": True})


@websocket_api.websocket_command({vol.Required("type"): "peer_link/reload_yaml"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_reload_yaml(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Reload YAML-defined peers via the peer_link.reload service."""
    await hass.services.async_call(DOMAIN, SERVICE_RELOAD, {}, blocking=True)
    connection.send_result(msg["id"], {"ok": True})


@websocket_api.websocket_command({vol.Required("type"): "peer_link/subscribe"})
@websocket_api.require_admin
@callback
def ws_subscribe(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Subscribe the management panel to peer connection & manifest change pings."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    panel_subscribers: set[Callable[[], None]] = domain_data.setdefault(
        "panel_subscribers", set()
    )

    @callback
    def _notify() -> None:
        connection.send_event(msg["id"], {"event": "updated"})

    panel_subscribers.add(_notify)

    @callback
    def _unsub() -> None:
        panel_subscribers.discard(_notify)

    connection.subscriptions[msg["id"]] = _unsub
    connection.send_result(msg["id"])


@callback
def async_notify_panel_subscribers(hass: HomeAssistant) -> None:
    """Notify all connected management panels that peer status/config changed."""
    domain_data = hass.data.get(DOMAIN)
    if not domain_data:
        return
    for subscriber in list(domain_data.get("panel_subscribers", ())):
        try:
            subscriber()
        except Exception:  # pragma: no cover - defensive
            _LOGGER.debug("Ignoring failed panel subscriber callback", exc_info=True)


@callback
def async_register_ws_commands(hass: HomeAssistant) -> None:
    """Register Peer Link admin WebSocket API commands once."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    if domain_data.get("ws_commands_registered"):
        return

    for handler in (
        ws_list_peers,
        ws_local_entities,
        ws_create_peer,
        ws_update_connection,
        ws_delete_peer,
        ws_set_exports,
        ws_set_imports,
        ws_reset_overrides,
        ws_reload_yaml,
        ws_subscribe,
    ):
        websocket_api.async_register_command(hass, handler)

    domain_data["ws_commands_registered"] = True
