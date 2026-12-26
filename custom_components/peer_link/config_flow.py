"""Config flow and options flow for the Peer Link integration."""
from __future__ import annotations

import json
import secrets
from typing import Any

from homeassistant.config_entries import SOURCE_IMPORT, ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er, selector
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
    CONF_FORCE_SKIP_CONDITION,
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
    MANAGED_BY_UI,
    MANAGED_BY_YAML,
    MODE_EXECUTE,
    MODE_READ_ONLY,
    MODE_READ_WRITE,
    ROLE_CLIENT,
    ROLE_SERVER,
    VALID_MODES,
    VALID_ROLES,
)
from .policy import ExportRule, PeerConfig, PolicyConfigError, decode_pairing_code


def _parse_csv(value: str) -> list[str]:
    return [part.strip() for part in value.split(",") if part.strip()]


def _parse_optional_json_object(raw: str | None, field_label: str) -> dict[str, Any]:
    if not raw or not raw.strip():
        return {}
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as err:
        raise PolicyConfigError(f"Invalid JSON in {field_label}: {err}") from err
    if not isinstance(parsed, dict):
        raise PolicyConfigError(f"{field_label} must be a JSON object")
    return parsed


def _generate_secret() -> str:
    return secrets.token_urlsafe(32)


def _connection_schema(
    defaults: dict[str, Any], *, include_peer_id: bool, mask_secret: bool = False
) -> vol.Schema:
    fields: dict[Any, Any] = {}
    if include_peer_id:
        fields[vol.Required(CONF_PEER_ID, default=defaults.get(CONF_PEER_ID, ""))] = (
            selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.TEXT)
            )
        )
        fields[
            vol.Optional(CONF_PAIRING_CODE, default=defaults.get(CONF_PAIRING_CODE, ""))
        ] = selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.TEXT)
        )
    fields[vol.Required(CONF_ROLE, default=defaults.get(CONF_ROLE, ROLE_SERVER))] = (
        selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=list(VALID_ROLES),
                mode=selector.SelectSelectorMode.DROPDOWN,
                translation_key="role",
            )
        )
    )
    if mask_secret:
        # Never echo an existing shared secret back to the browser in Options Flow.
        fields[vol.Optional(CONF_SECRET, default="")] = selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
        )
    else:
        fields[
            vol.Required(
                CONF_SECRET,
                default=defaults.get(CONF_SECRET) or _generate_secret(),
            )
        ] = selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.TEXT)
        )
    fields[vol.Optional(CONF_URL, default=defaults.get(CONF_URL, ""))] = (
        selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.URL)
        )
    )
    fields[vol.Optional(CONF_CLIENT_ID, default=defaults.get(CONF_CLIENT_ID, ""))] = (
        selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.TEXT)
        )
    )
    fields[
        vol.Optional(
            CONF_ALLOW_INSECURE_WS,
            default=bool(defaults.get(CONF_ALLOW_INSECURE_WS, False)),
        )
    ] = selector.BooleanSelector()
    raw_nets = defaults.get(CONF_ALLOWED_NETWORKS, "")
    nets_default = ", ".join(raw_nets) if isinstance(raw_nets, (list, tuple)) else str(raw_nets or "")
    fields[vol.Optional(CONF_ALLOWED_NETWORKS, default=nets_default)] = (
        selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.TEXT)
        )
    )
    fields[
        vol.Optional(
            CONF_ENTITY_PREFIX,
            default=defaults.get(CONF_ENTITY_PREFIX, ""),
        )
    ] = selector.TextSelector(
        selector.TextSelectorConfig(type=selector.TextSelectorType.TEXT)
    )
    return vol.Schema(fields)


class PeerLinkConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle UI and YAML-import config flows for Peer Link."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        errors: dict[str, str] = {}
        error_detail = ""

        if user_input is not None:
            peer_id = str(user_input.get(CONF_PEER_ID, "")).strip()
            raw_prefix = user_input.get(CONF_ENTITY_PREFIX)
            # In initial creation, leaving prefix blank defaults to peer_id.
            # Users can clear it explicitly in Options -> Connection if desired.
            effective_prefix = (
                peer_id
                if raw_prefix is None or str(raw_prefix).strip() == ""
                else str(raw_prefix).strip()
            )
            pairing_code = str(user_input.get(CONF_PAIRING_CODE, "")).strip()
            try:
                if pairing_code:
                    paired = decode_pairing_code(pairing_code)
                    candidate: dict[str, Any] = {
                        **paired,
                        CONF_ENTITY_PREFIX: effective_prefix,
                        CONF_MANAGED_BY: MANAGED_BY_UI,
                    }
                else:
                    candidate = {
                        CONF_ROLE: user_input.get(CONF_ROLE, ROLE_SERVER),
                        CONF_SECRET: user_input.get(CONF_SECRET, ""),
                        CONF_ALLOW_INSECURE_WS: bool(
                            user_input.get(CONF_ALLOW_INSECURE_WS, False)
                        ),
                        CONF_ENTITY_PREFIX: effective_prefix,
                        CONF_MANAGED_BY: MANAGED_BY_UI,
                    }
                    url_val = str(user_input.get(CONF_URL, "")).strip()
                    if url_val:
                        candidate[CONF_URL] = url_val
                    client_id_val = str(user_input.get(CONF_CLIENT_ID, "")).strip()
                    if client_id_val:
                        candidate[CONF_CLIENT_ID] = client_id_val
                    raw_nets = user_input.get(CONF_ALLOWED_NETWORKS, "")
                    nets = (
                        list(raw_nets)
                        if isinstance(raw_nets, (list, tuple))
                        else _parse_csv(str(raw_nets))
                    )
                    if nets:
                        candidate[CONF_ALLOWED_NETWORKS] = nets

                peer_cfg = PeerConfig.from_mapping(peer_id, candidate)
            except PolicyConfigError as err:
                errors["base"] = "invalid_config"
                error_detail = str(err)
            else:
                await self.async_set_unique_id(peer_cfg.peer_id)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"Peer: {peer_cfg.peer_id} ({peer_cfg.role})",
                    data=peer_cfg.to_entry_data(),
                )

        return self.async_show_form(
            step_id="user",
            data_schema=_connection_schema(user_input or {}, include_peer_id=True),
            errors=errors,
            description_placeholders={"error_detail": error_detail},
        )

    async def async_step_import(self, import_data: dict[str, Any]) -> dict[str, Any]:
        """Create a ConfigEntry imported from configuration.yaml."""
        peer_id = import_data[CONF_PEER_ID]
        peer_cfg = PeerConfig.from_mapping(
            peer_id, {**import_data, CONF_MANAGED_BY: MANAGED_BY_YAML}
        )
        await self.async_set_unique_id(peer_cfg.peer_id)
        self._abort_if_unique_id_configured(updates=peer_cfg.to_entry_data())
        return self.async_create_entry(
            title=f"Peer: {peer_cfg.peer_id} ({peer_cfg.role}, YAML)",
            data=peer_cfg.to_entry_data(),
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return PeerLinkOptionsFlow()


class PeerLinkOptionsFlow(OptionsFlow):
    """UI Options Flow to manage connection, exports, and consumer import filters.

    The config entry is provided by HA's base OptionsFlow.config_entry property.
    """

    def _current_merged(self) -> dict[str, Any]:
        return {**self.config_entry.data, **self.config_entry.options}

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        if self.config_entry.source == SOURCE_IMPORT:
            return self.async_abort(reason="yaml_managed")

        return self.async_show_menu(
            step_id="init",
            menu_options=["connection", "add_export", "remove_export", "imports"],
        )

    async def async_step_connection(
        self, user_input: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        merged = self._current_merged()
        peer_id = merged[CONF_PEER_ID]
        errors: dict[str, str] = {}
        error_detail = ""

        if user_input is not None:
            updated = dict(merged)
            updated[CONF_ROLE] = user_input[CONF_ROLE]
            new_secret = str(user_input.get(CONF_SECRET, "")).strip()
            if new_secret:
                updated[CONF_SECRET] = new_secret
            updated[CONF_ALLOW_INSECURE_WS] = bool(
                user_input.get(CONF_ALLOW_INSECURE_WS, False)
            )
            updated[CONF_ENTITY_PREFIX] = str(
                user_input.get(CONF_ENTITY_PREFIX, "")
            ).strip()
            url_val = str(user_input.get(CONF_URL, "")).strip()
            if url_val:
                updated[CONF_URL] = url_val
            else:
                updated.pop(CONF_URL, None)
            client_id_val = str(user_input.get(CONF_CLIENT_ID, "")).strip()
            if client_id_val:
                updated[CONF_CLIENT_ID] = client_id_val
            else:
                updated.pop(CONF_CLIENT_ID, None)
            raw_nets = user_input.get(CONF_ALLOWED_NETWORKS, "")
            nets = (
                list(raw_nets)
                if isinstance(raw_nets, (list, tuple))
                else _parse_csv(str(raw_nets))
            )
            if nets:
                updated[CONF_ALLOWED_NETWORKS] = nets
            else:
                updated.pop(CONF_ALLOWED_NETWORKS, None)

            try:
                peer_cfg = PeerConfig.from_mapping(peer_id, updated)
            except PolicyConfigError as err:
                errors["base"] = "invalid_config"
                error_detail = str(err)
            else:
                return self.async_create_entry(title="", data=peer_cfg.to_entry_data())

        return self.async_show_form(
            step_id="connection",
            data_schema=_connection_schema(
                user_input if user_input is not None else merged,
                include_peer_id=False,
                mask_secret=True,
            ),
            errors=errors,
            description_placeholders={"error_detail": error_detail},
        )

    async def async_step_add_export(
        self, user_input: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        merged = self._current_merged()
        peer_id = merged[CONF_PEER_ID]
        errors: dict[str, str] = {}
        error_detail = ""

        if user_input is not None:
            entity_id = str(user_input.get(CONF_ENTITY_ID, "")).strip()
            mode = str(user_input.get(CONF_MODE, MODE_READ_ONLY))
            registry = er.async_get(self.hass) if self.hass is not None else None
            reg_entry = registry.async_get(entity_id) if registry is not None else None
            if reg_entry is not None and getattr(reg_entry, "platform", None) == DOMAIN:
                errors["base"] = "anti_loop"
                error_detail = f"Cannot re-export Peer Link entity {entity_id}"
            else:
                try:
                    raw_rule: dict[str, Any] = {
                        CONF_ENTITY_ID: entity_id,
                        CONF_MODE: mode,
                        CONF_ATTRIBUTES: _parse_csv(
                            str(user_input.get(CONF_ATTRIBUTES, ""))
                        ),
                    }
                    if mode == MODE_READ_WRITE:
                        services = _parse_optional_json_object(
                            user_input.get(CONF_ALLOWED_SERVICES), "allowed_services"
                        )
                        if not services and "." in entity_id:
                            domain = entity_id.split(".", 1)[0]
                            services = dict(DEFAULT_RW_SERVICES.get(domain, {}))
                        raw_rule[CONF_ALLOWED_SERVICES] = services
                        bounds = _parse_optional_json_object(
                            user_input.get(CONF_BOUNDS), "bounds"
                        )
                        if bounds:
                            raw_rule[CONF_BOUNDS] = bounds
                    elif mode == MODE_EXECUTE and entity_id.startswith("automation."):
                        if user_input.get(CONF_ALLOW_SKIP_CONDITION):
                            raw_rule[CONF_ALLOW_SKIP_CONDITION] = True
                        else:
                            raw_rule[CONF_FORCE_SKIP_CONDITION] = False

                    rule = ExportRule.from_dict(raw_rule)
                    existing_exports = [
                        e
                        for e in merged.get(CONF_EXPORTS, [])
                        if e.get(CONF_ENTITY_ID) != rule.entity_id
                    ]
                    existing_exports.append(rule.to_config_dict())
                    updated = {**merged, CONF_EXPORTS: existing_exports}
                    peer_cfg = PeerConfig.from_mapping(peer_id, updated)
                except PolicyConfigError as err:
                    errors["base"] = "invalid_config"
                    error_detail = str(err)
                else:
                    return self.async_create_entry(
                        title="", data=peer_cfg.to_entry_data()
                    )

        schema = vol.Schema(
            {
                vol.Required(CONF_ENTITY_ID): selector.EntitySelector(),
                vol.Required(CONF_MODE, default=MODE_READ_ONLY): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=list(VALID_MODES),
                        mode=selector.SelectSelectorMode.DROPDOWN,
                        translation_key="mode",
                    )
                ),
                vol.Optional(CONF_ATTRIBUTES, default=""): selector.TextSelector(),
                vol.Optional(CONF_ALLOWED_SERVICES, default=""): selector.TextSelector(),
                vol.Optional(CONF_BOUNDS, default=""): selector.TextSelector(),
                vol.Optional(
                    CONF_ALLOW_SKIP_CONDITION, default=False
                ): selector.BooleanSelector(),
            }
        )
        return self.async_show_form(
            step_id="add_export",
            data_schema=schema,
            errors=errors,
            description_placeholders={"error_detail": error_detail},
        )

    async def async_step_remove_export(
        self, user_input: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        merged = self._current_merged()
        peer_id = merged[CONF_PEER_ID]
        exports = list(merged.get(CONF_EXPORTS, []))
        if not exports:
            return self.async_abort(reason="no_exports")

        if user_input is not None:
            to_remove = set(user_input.get(CONF_EXPORTS, []))
            remaining = [e for e in exports if e.get(CONF_ENTITY_ID) not in to_remove]
            updated = {**merged, CONF_EXPORTS: remaining}
            peer_cfg = PeerConfig.from_mapping(peer_id, updated)
            return self.async_create_entry(title="", data=peer_cfg.to_entry_data())

        options = [e[CONF_ENTITY_ID] for e in exports]
        schema = vol.Schema(
            {
                vol.Required(CONF_EXPORTS, default=[]): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=options,
                        multiple=True,
                        mode=selector.SelectSelectorMode.LIST,
                    )
                )
            }
        )
        return self.async_show_form(step_id="remove_export", data_schema=schema)

    async def async_step_imports(
        self, user_input: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        merged = self._current_merged()
        peer_id = merged[CONF_PEER_ID]
        current_imports = merged.get(CONF_IMPORTS) or {}
        errors: dict[str, str] = {}
        error_detail = ""

        if user_input is not None:
            include_list = _parse_csv(str(user_input.get(CONF_INCLUDE, "*")))
            exclude_list = _parse_csv(str(user_input.get(CONF_EXCLUDE, "")))
            allowed_modes = list(user_input.get(CONF_ALLOWED_MODES, list(VALID_MODES)))
            updated = {
                **merged,
                CONF_IMPORTS: {
                    CONF_INCLUDE: include_list or ["*"],
                    CONF_EXCLUDE: exclude_list,
                    CONF_ALLOWED_MODES: allowed_modes,
                },
            }
            try:
                peer_cfg = PeerConfig.from_mapping(peer_id, updated)
            except PolicyConfigError as err:
                errors["base"] = "invalid_config"
                error_detail = str(err)
            else:
                return self.async_create_entry(title="", data=peer_cfg.to_entry_data())

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_INCLUDE,
                    default=", ".join(current_imports.get(CONF_INCLUDE, ["*"])),
                ): selector.TextSelector(),
                vol.Optional(
                    CONF_EXCLUDE,
                    default=", ".join(current_imports.get(CONF_EXCLUDE, [])),
                ): selector.TextSelector(),
                vol.Required(
                    CONF_ALLOWED_MODES,
                    default=list(
                        current_imports.get(CONF_ALLOWED_MODES, list(VALID_MODES))
                    ),
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=list(VALID_MODES),
                        multiple=True,
                        mode=selector.SelectSelectorMode.LIST,
                        translation_key="mode",
                    )
                ),
            }
        )
        return self.async_show_form(
            step_id="imports",
            data_schema=schema,
            errors=errors,
            description_placeholders={"error_detail": error_detail},
        )
