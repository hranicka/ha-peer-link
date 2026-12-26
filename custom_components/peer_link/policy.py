"""Access-control policy engine, config validation, and anti-loop guards."""
from __future__ import annotations

from collections.abc import Mapping
import base64
from dataclasses import dataclass, field
from fnmatch import fnmatchcase
import ipaddress
import json
import math
import re
from typing import Any
from urllib.parse import urlparse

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
    CONF_MAX,
    CONF_MIN,
    CONF_MODE,
    CONF_PEER_ID,
    CONF_ROLE,
    CONF_SECRET,
    CONF_URL,
    DOMAIN,
    EXECUTE_DOMAINS,
    MANAGED_BY_UI,
    MIN_SECRET_LENGTH,
    MODE_EXECUTE,
    MODE_READ_ONLY,
    MODE_READ_WRITE,
    PAIRING_CODE_PREFIX,
    RO_BINARY_SENSOR_DOMAINS,
    ROLE_CLIENT,
    ROLE_SERVER,
    RW_PLATFORMS,
    VALID_MODES,
    VALID_ROLES,
)

ENTITY_ID_RE = re.compile(r"^[a-z0-9_]+\.[a-z0-9_]+$")
PEER_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
SERVICE_NAME_RE = re.compile(r"^[a-z0-9_]+$")

# Target keys that a remote caller may NEVER override in service data.
FORBIDDEN_REMOTE_DATA_KEYS: frozenset[str] = frozenset(
    {"entity_id", "device_id", "area_id", "floor_id", "label_id"}
)

# Minimal non-sensitive live state attributes automatically exported for RW entities
# so native controls render accurately. Sensitive fields (e.g. code, changed_by)
# are NEVER included here and require explicit allowlisting in `attributes`.
RW_LIVE_STATE_ATTRIBUTES: dict[str, frozenset[str]] = {
    "light": frozenset(
        {"brightness", "color_temp_kelvin", "rgb_color", "hs_color", "color_mode"}
    ),
    "climate": frozenset(
        {
            "current_temperature",
            "temperature",
            "target_temp_high",
            "target_temp_low",
            "hvac_action",
            "preset_mode",
            "fan_mode",
        }
    ),
    "cover": frozenset({"current_position", "current_tilt_position"}),
    "switch": frozenset(),
    "lock": frozenset(),
    "alarm_control_panel": frozenset(),
}

# Static metadata extracted into the `hello` manifest for native UI rendering.
MANIFEST_CAPABILITY_KEYS: dict[str, tuple[str, ...]] = {
    "light": ("supported_color_modes", "min_color_temp_kelvin", "max_color_temp_kelvin"),
    "climate": (
        "hvac_modes",
        "preset_modes",
        "fan_modes",
        "min_temp",
        "max_temp",
        "target_temp_step",
        "temperature_unit",
    ),
    "cover": ("supported_features",),
    "lock": ("supported_features",),
    "alarm_control_panel": ("supported_features", "code_arm_required"),
}


class PolicyConfigError(ValueError):
    """Raised when a Peer Link configuration or policy definition is invalid."""


class PolicyViolationError(PermissionError):
    """Raised when an incoming remote service call violates the local policy."""


def validate_peer_id(peer_id: Any) -> str:
    """Validate and return a normalized peer identifier."""
    if not isinstance(peer_id, str) or not PEER_ID_RE.match(peer_id):
        raise PolicyConfigError(
            "peer_id must be 1-64 lowercase characters (a-z, 0-9, '_', '-'), starting with a-z or 0-9"
        )
    return peer_id


def validate_entity_id(entity_id: Any) -> str:
    """Validate a Home Assistant entity_id string."""
    if not isinstance(entity_id, str) or not ENTITY_ID_RE.match(entity_id):
        raise PolicyConfigError(f"Invalid entity_id: {entity_id!r}")
    return entity_id


def validate_secret(secret: Any) -> str:
    """Validate the shared authentication secret."""
    if not isinstance(secret, str):
        raise PolicyConfigError("secret must be a string")
    cleaned = secret.strip()
    if len(cleaned) < MIN_SECRET_LENGTH:
        raise PolicyConfigError(
            f"secret must be at least {MIN_SECRET_LENGTH} characters (256-bit secret recommended)"
        )
    return cleaned


def validate_ws_url(url: Any, *, allow_insecure_ws: bool = False) -> str:
    """Validate a WebSocket URL, enforcing wss:// unless insecure WS is explicitly opted in."""
    if not isinstance(url, str) or not url.strip():
        raise PolicyConfigError("url is required for client role")
    cleaned = url.strip()
    parsed = urlparse(cleaned)
    if parsed.scheme == "wss":
        if not parsed.netloc:
            raise PolicyConfigError(f"Invalid WebSocket URL: {cleaned!r}")
        return cleaned
    if parsed.scheme == "ws":
        if not allow_insecure_ws:
            raise PolicyConfigError(
                "Plain ws:// is disabled by default. Use wss:// or explicitly enable allow_insecure_ws for VPN/LAN."
            )
        if not parsed.netloc:
            raise PolicyConfigError(f"Invalid WebSocket URL: {cleaned!r}")
        return cleaned
    raise PolicyConfigError(
        f"Unsupported URL scheme {parsed.scheme!r}; expected 'wss://' (or 'ws://' with allow_insecure_ws)"
    )


def validate_allowed_networks(raw: Any) -> tuple[str, ...]:
    """Validate optional CIDR/IP allowlist for incoming server peer connections."""
    if raw is None:
        return ()
    if not isinstance(raw, (list, tuple, set, frozenset)):
        raise PolicyConfigError(
            "allowed_networks must be a list of IP addresses or CIDR ranges (e.g. 192.168.0.0/24)"
        )
    normalized: list[str] = []
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, str) or not item.strip():
            raise PolicyConfigError(f"Invalid network entry in allowed_networks: {item!r}")
        try:
            net = ipaddress.ip_network(item.strip(), strict=False)
        except ValueError as err:
            raise PolicyConfigError(
                f"Invalid IP or CIDR in allowed_networks {item!r}: {err}"
            ) from err
        cidr = str(net)
        if cidr not in seen:
            seen.add(cidr)
            normalized.append(cidr)
    return tuple(normalized)


def encode_pairing_code(
    *,
    url: str,
    client_id: str,
    secret: str,
    allow_insecure_ws: bool = False,
) -> str:
    """Encode a compact copy-paste client pairing bundle (`PL1:<base64url>`)."""
    norm_id = validate_peer_id(client_id)
    norm_secret = validate_secret(secret)
    norm_url = validate_ws_url(url, allow_insecure_ws=allow_insecure_ws)
    payload = {
        "v": 1,
        "url": norm_url,
        "client_id": norm_id,
        "secret": norm_secret,
        "ws": bool(allow_insecure_ws),
    }
    raw_bytes = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    encoded = base64.urlsafe_b64encode(raw_bytes).decode("ascii").rstrip("=")
    return f"{PAIRING_CODE_PREFIX}{encoded}"


def decode_pairing_code(raw: Any) -> dict[str, Any]:
    """Decode and strictly validate a `PL1:` client pairing code."""
    if not isinstance(raw, str) or not raw.strip():
        raise PolicyConfigError("Pairing code must be a non-empty string")
    text = raw.strip()
    if not text.startswith(PAIRING_CODE_PREFIX):
        raise PolicyConfigError(
            f"Invalid pairing code format (expected prefix {PAIRING_CODE_PREFIX!r})"
        )
    b64 = text[len(PAIRING_CODE_PREFIX) :].strip()
    padding = "=" * (-len(b64) % 4)
    try:
        decoded = base64.urlsafe_b64decode(b64 + padding).decode("utf-8")
        obj = json.loads(decoded)
    except Exception as err:
        raise PolicyConfigError(f"Corrupted pairing code: {err}") from err
    if not isinstance(obj, dict) or obj.get("v") != 1:
        raise PolicyConfigError("Unsupported pairing code version")

    allow_insecure = bool(obj.get("ws", False))
    url = validate_ws_url(obj.get("url"), allow_insecure_ws=allow_insecure)
    client_id = validate_peer_id(obj.get("client_id"))
    secret = validate_secret(obj.get("secret"))
    return {
        CONF_ROLE: ROLE_CLIENT,
        CONF_URL: url,
        CONF_CLIENT_ID: client_id,
        CONF_SECRET: secret,
        CONF_ALLOW_INSECURE_WS: allow_insecure,
    }


def resolve_target_platform(source_domain: str, mode: str) -> str:
    """Map an exported entity's source domain and share mode to a native consumer platform."""
    if mode == MODE_EXECUTE:
        if source_domain not in EXECUTE_DOMAINS:
            raise PolicyConfigError(
                f"Mode 'execute' is only supported for {sorted(EXECUTE_DOMAINS)}, got {source_domain!r}"
            )
        return "button"

    if mode == MODE_READ_WRITE:
        if source_domain not in RW_PLATFORMS:
            raise PolicyConfigError(
                f"Mode 'read_write' is not supported for domain {source_domain!r}. "
                f"Supported domains: {sorted(RW_PLATFORMS)}"
            )
        return source_domain

    if mode == MODE_READ_ONLY:
        if source_domain in RO_BINARY_SENSOR_DOMAINS:
            return "binary_sensor"
        return "sensor"

    raise PolicyConfigError(f"Unsupported mode: {mode!r}")


def _is_valid_number(value: Any) -> bool:
    """Return True if value is an int/float (not bool) and finite."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return math.isfinite(float(value))


def _sanitize_json_value(value: Any) -> Any:
    """Convert an attribute value into a JSON-safe primitive/collection."""
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, (list, tuple)):
        return [_sanitize_json_value(item) for item in value]
    if isinstance(value, Mapping):
        return {str(k): _sanitize_json_value(v) for k, v in value.items()}
    return str(value)


@dataclass(frozen=True)
class NumericBound:
    """Inclusive numeric range constraint for a service payload parameter."""

    min_value: float | None = None
    max_value: float | None = None

    def __post_init__(self) -> None:
        if self.min_value is not None and not _is_valid_number(self.min_value):
            raise PolicyConfigError(f"Invalid min bound: {self.min_value!r}")
        if self.max_value is not None and not _is_valid_number(self.max_value):
            raise PolicyConfigError(f"Invalid max bound: {self.max_value!r}")
        if (
            self.min_value is not None
            and self.max_value is not None
            and float(self.min_value) > float(self.max_value)
        ):
            raise PolicyConfigError(
                f"Bound min ({self.min_value}) cannot exceed max ({self.max_value})"
            )

    def check(self, key: str, value: Any) -> None:
        """Raise PolicyViolationError if value is non-numeric or outside bounds."""
        if not _is_valid_number(value):
            raise PolicyViolationError(
                f"Parameter {key!r} must be a finite number, got {type(value).__name__}"
            )
        num = float(value)
        if self.min_value is not None and num < float(self.min_value):
            raise PolicyViolationError(
                f"Parameter {key!r}={num} is below allowed minimum {self.min_value}"
            )
        if self.max_value is not None and num > float(self.max_value):
            raise PolicyViolationError(
                f"Parameter {key!r}={num} exceeds allowed maximum {self.max_value}"
            )

    def to_dict(self) -> dict[str, float]:
        out: dict[str, float] = {}
        if self.min_value is not None:
            out[CONF_MIN] = float(self.min_value)
        if self.max_value is not None:
            out[CONF_MAX] = float(self.max_value)
        return out


@dataclass(frozen=True)
class ExportRule:
    """Immutable export rule for a single local entity."""

    entity_id: str
    mode: str
    attributes: frozenset[str] = field(default_factory=frozenset)
    allowed_services: dict[str, frozenset[str]] = field(default_factory=dict)
    bounds: dict[str, NumericBound] = field(default_factory=dict)
    enforce_skip_condition_false: bool = True

    @property
    def source_domain(self) -> str:
        return self.entity_id.split(".", 1)[0]

    @property
    def target_platform(self) -> str:
        return resolve_target_platform(self.source_domain, self.mode)

    def to_config_dict(self) -> dict[str, Any]:
        """Serialize rule back to plain config dict for ConfigEntry storage."""
        out: dict[str, Any] = {
            CONF_ENTITY_ID: self.entity_id,
            CONF_MODE: self.mode,
        }
        if self.attributes:
            out[CONF_ATTRIBUTES] = sorted(self.attributes)
        if self.mode == MODE_READ_WRITE:
            out[CONF_ALLOWED_SERVICES] = {
                svc: sorted(keys) for svc, keys in sorted(self.allowed_services.items())
            }
            if self.bounds:
                out[CONF_BOUNDS] = {
                    key: bound.to_dict() for key, bound in sorted(self.bounds.items())
                }
        if self.mode == MODE_EXECUTE and self.source_domain == "automation":
            if self.enforce_skip_condition_false:
                out[CONF_FORCE_SKIP_CONDITION] = False
            else:
                out[CONF_ALLOW_SKIP_CONDITION] = True
        return out

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> ExportRule:
        """Validate and construct an ExportRule from a YAML or UI mapping."""
        if not isinstance(raw, Mapping):
            raise PolicyConfigError("Each export entry must be a mapping")

        entity_id = validate_entity_id(raw.get(CONF_ENTITY_ID))
        mode = raw.get(CONF_MODE, MODE_READ_ONLY)
        if mode not in VALID_MODES:
            raise PolicyConfigError(f"Invalid mode {mode!r} for {entity_id}")

        source_domain = entity_id.split(".", 1)[0]
        # Validates domain + mode compatibility
        resolve_target_platform(source_domain, mode)

        raw_attrs = raw.get(CONF_ATTRIBUTES, [])
        if raw_attrs is None:
            raw_attrs = []
        if not isinstance(raw_attrs, (list, tuple, set, frozenset)) or not all(
            isinstance(a, str) and a.strip() for a in raw_attrs
        ):
            raise PolicyConfigError(
                f"attributes for {entity_id} must be a list of non-empty strings"
            )
        attributes = frozenset(a.strip() for a in raw_attrs)

        allowed_services: dict[str, frozenset[str]] = {}
        bounds: dict[str, NumericBound] = {}
        enforce_skip_condition_false = True

        if mode == MODE_READ_ONLY:
            if raw.get(CONF_ALLOWED_SERVICES):
                raise PolicyConfigError(
                    f"read_only entity {entity_id} cannot define allowed_services"
                )
        elif mode == MODE_EXECUTE:
            if raw.get(CONF_ALLOWED_SERVICES):
                raise PolicyConfigError(
                    f"execute entity {entity_id} cannot define custom allowed_services"
                )
            if source_domain == "script":
                allowed_services = {"turn_on": frozenset()}
            elif source_domain == "automation":
                allow_skip = bool(raw.get(CONF_ALLOW_SKIP_CONDITION, False))
                force_skip = raw.get(CONF_FORCE_SKIP_CONDITION)
                if force_skip is not None and not isinstance(force_skip, bool):
                    raise PolicyConfigError(
                        f"force_skip_condition for {entity_id} must be a boolean"
                    )
                if force_skip is True:
                    raise PolicyConfigError(
                        f"force_skip_condition: true is not allowed for {entity_id}; "
                        "use allow_skip_condition: true to let the remote peer supply skip_condition"
                    )
                enforce_skip_condition_false = not allow_skip
                if enforce_skip_condition_false:
                    allowed_services = {"trigger": frozenset()}
                else:
                    allowed_services = {"trigger": frozenset({"skip_condition"})}
        elif mode == MODE_READ_WRITE:
            raw_services = raw.get(CONF_ALLOWED_SERVICES)
            if not isinstance(raw_services, Mapping) or not raw_services:
                raise PolicyConfigError(
                    f"read_write entity {entity_id} must explicitly define non-empty allowed_services"
                )
            for svc_name, keys in raw_services.items():
                if not isinstance(svc_name, str) or not SERVICE_NAME_RE.match(svc_name):
                    raise PolicyConfigError(
                        f"Invalid service name {svc_name!r} for {entity_id}"
                    )
                if keys is None:
                    keys = []
                if not isinstance(keys, (list, tuple, set, frozenset)) or not all(
                    isinstance(k, str) and k.strip() for k in keys
                ):
                    raise PolicyConfigError(
                        f"Allowed payload keys for {entity_id}.{svc_name} must be a list of strings"
                    )
                key_set = frozenset(k.strip() for k in keys)
                forbidden = key_set & FORBIDDEN_REMOTE_DATA_KEYS
                if forbidden:
                    raise PolicyConfigError(
                        f"Forbidden payload keys {sorted(forbidden)} in allowed_services for {entity_id}"
                    )
                allowed_services[svc_name] = key_set

            raw_bounds = raw.get(CONF_BOUNDS, {})
            if raw_bounds is None:
                raw_bounds = {}
            if not isinstance(raw_bounds, Mapping):
                raise PolicyConfigError(f"bounds for {entity_id} must be a mapping")
            for param_key, bound_spec in raw_bounds.items():
                if not isinstance(param_key, str) or not param_key.strip():
                    raise PolicyConfigError(f"Invalid bound key {param_key!r} for {entity_id}")
                if not isinstance(bound_spec, Mapping):
                    raise PolicyConfigError(
                        f"Bound for {entity_id}.{param_key} must be a mapping with min/max"
                    )
                unknown_bound_keys = set(bound_spec.keys()) - {CONF_MIN, CONF_MAX}
                if unknown_bound_keys:
                    raise PolicyConfigError(
                        f"Unknown bound keys {sorted(unknown_bound_keys)} for {entity_id}.{param_key}"
                    )
                min_v = bound_spec.get(CONF_MIN)
                max_v = bound_spec.get(CONF_MAX)
                if min_v is None and max_v is None:
                    raise PolicyConfigError(
                        f"Bound for {entity_id}.{param_key} must specify min and/or max"
                    )
                bounds[param_key.strip()] = NumericBound(
                    min_value=float(min_v) if _is_valid_number(min_v) else min_v,
                    max_value=float(max_v) if _is_valid_number(max_v) else max_v,
                )

        return cls(
            entity_id=entity_id,
            mode=mode,
            attributes=attributes,
            allowed_services=allowed_services,
            bounds=bounds,
            enforce_skip_condition_false=enforce_skip_condition_false,
        )


@dataclass(frozen=True)
class ValidatedServiceCall:
    """A remote service call that has passed strict local policy validation."""

    domain: str
    service: str
    data: dict[str, Any]


class ExportPolicy:
    """Owner-side default-deny export policy for a single peer."""

    def __init__(self, rules: list[ExportRule] | tuple[ExportRule, ...] = ()) -> None:
        seen: dict[str, ExportRule] = {}
        for rule in rules:
            if rule.entity_id in seen:
                raise PolicyConfigError(
                    f"Duplicate export rule for entity_id {rule.entity_id!r}"
                )
            seen[rule.entity_id] = rule
        self._rules: dict[str, ExportRule] = seen

    @classmethod
    def from_list(cls, raw_exports: Any) -> ExportPolicy:
        if raw_exports is None:
            return cls(())
        if not isinstance(raw_exports, (list, tuple)):
            raise PolicyConfigError("exports must be a list of export rules")
        return cls([ExportRule.from_dict(item) for item in raw_exports])

    @property
    def entity_ids(self) -> list[str]:
        return list(self._rules.keys())

    @property
    def rules(self) -> Mapping[str, ExportRule]:
        return self._rules

    def get(self, entity_id: str) -> ExportRule | None:
        return self._rules.get(entity_id)

    def to_config_list(self) -> list[dict[str, Any]]:
        return [rule.to_config_dict() for rule in self._rules.values()]

    def filter_anti_loop(self, entity_registry: Any) -> tuple[ExportPolicy, list[str]]:
        """Return a new ExportPolicy excluding any entity owned by peer_link.

        Checks Home Assistant's entity registry so remote peer entities can never
        be re-exported back across peers.
        """
        kept: list[ExportRule] = []
        rejected: list[str] = []
        for entity_id, rule in self._rules.items():
            entry = entity_registry.async_get(entity_id) if entity_registry is not None else None
            if entry is not None and getattr(entry, "platform", None) == DOMAIN:
                rejected.append(entity_id)
            else:
                kept.append(rule)
        return ExportPolicy(kept), rejected

    def validate_service_call(
        self,
        entity_id: str,
        service: str,
        data: Mapping[str, Any] | None = None,
    ) -> ValidatedServiceCall:
        """Strictly validate a remote service call against this policy."""
        rule = self._rules.get(entity_id)
        if rule is None:
            raise PolicyViolationError(f"Entity {entity_id!r} is not exported to this peer")

        if rule.mode == MODE_READ_ONLY:
            raise PolicyViolationError(f"Entity {entity_id!r} is read-only")

        if not isinstance(service, str) or not service:
            raise PolicyViolationError("Service name must be a non-empty string")

        # Accept either 'turn_on' or '<source_domain>.turn_on'; reject any other domain.
        if "." in service:
            req_domain, norm_service = service.split(".", 1)
            if req_domain != rule.source_domain:
                raise PolicyViolationError(
                    f"Service domain {req_domain!r} does not match entity domain {rule.source_domain!r}"
                )
        else:
            norm_service = service

        if norm_service not in rule.allowed_services:
            raise PolicyViolationError(
                f"Service {norm_service!r} is not allowed for {entity_id!r}"
            )

        if data is None:
            incoming: dict[str, Any] = {}
        elif isinstance(data, Mapping):
            incoming = dict(data)
        else:
            raise PolicyViolationError("Service data must be an object")

        allowed_keys = rule.allowed_services[norm_service]

        # Special enforcement for automation.trigger skip_condition safety rule
        if rule.mode == MODE_EXECUTE and rule.source_domain == "automation":
            if rule.enforce_skip_condition_false:
                if "skip_condition" in incoming and incoming["skip_condition"] is not False:
                    raise PolicyViolationError(
                        f"Bypassing conditions (skip_condition) is forbidden for {entity_id!r}"
                    )
                extra_keys = set(incoming.keys()) - {"skip_condition"}
                if extra_keys:
                    raise PolicyViolationError(
                        f"Disallowed payload keys {sorted(extra_keys)} for {entity_id!r}.{norm_service}"
                    )
                return ValidatedServiceCall(
                    domain="automation",
                    service="trigger",
                    data={"entity_id": rule.entity_id, "skip_condition": False},
                )

        sanitized: dict[str, Any] = {}
        for key, value in incoming.items():
            if key in FORBIDDEN_REMOTE_DATA_KEYS:
                raise PolicyViolationError(
                    f"Payload key {key!r} cannot be controlled by remote peer"
                )
            if key not in allowed_keys:
                raise PolicyViolationError(
                    f"Payload key {key!r} is not allowed for {entity_id!r}.{norm_service}"
                )
            if key in rule.bounds:
                rule.bounds[key].check(key, value)
            if key == "skip_condition" and not isinstance(value, bool):
                raise PolicyViolationError("skip_condition must be a boolean")
            sanitized[key] = value

        sanitized["entity_id"] = rule.entity_id
        return ValidatedServiceCall(
            domain=rule.source_domain,
            service=norm_service,
            data=sanitized,
        )

    def filter_state_attributes(
        self, entity_id: str, raw_attributes: Mapping[str, Any] | None
    ) -> dict[str, Any]:
        """Export strictly allowlisted attributes for an entity."""
        rule = self._rules.get(entity_id)
        if rule is None or not raw_attributes:
            return {}

        allowed_keys = set(rule.attributes)
        if rule.mode == MODE_READ_WRITE:
            allowed_keys |= RW_LIVE_STATE_ATTRIBUTES.get(rule.source_domain, frozenset())

        filtered: dict[str, Any] = {}
        for key in allowed_keys:
            if key in raw_attributes:
                filtered[key] = _sanitize_json_value(raw_attributes[key])
        return filtered

    def build_manifest_item(
        self, entity_id: str, state_obj: Any | None
    ) -> dict[str, Any]:
        """Build a manifest descriptor for the `hello` handshake."""
        rule = self._rules[entity_id]
        attrs = getattr(state_obj, "attributes", None) or {}
        friendly_name = attrs.get("friendly_name") or entity_id.split(".", 1)[1].replace("_", " ").title()

        capabilities: dict[str, Any] = {}
        if rule.mode == MODE_READ_WRITE:
            for cap_key in MANIFEST_CAPABILITY_KEYS.get(rule.source_domain, ()):
                if cap_key in attrs:
                    capabilities[cap_key] = _sanitize_json_value(attrs[cap_key])
            # Clamp climate capabilities to local bounds when present
            if rule.source_domain == "climate" and "temperature" in rule.bounds:
                temp_bound = rule.bounds["temperature"]
                if temp_bound.min_value is not None:
                    capabilities["min_temp"] = max(
                        float(capabilities.get("min_temp", temp_bound.min_value)),
                        temp_bound.min_value,
                    )
                if temp_bound.max_value is not None:
                    capabilities["max_temp"] = min(
                        float(capabilities.get("max_temp", temp_bound.max_value)),
                        temp_bound.max_value,
                    )

        device_class = attrs.get("device_class")
        if rule.mode == MODE_READ_ONLY and rule.source_domain == "lock":
            device_class = "lock"
        elif rule.mode == MODE_READ_ONLY and rule.source_domain == "cover" and not device_class:
            device_class = "opening"

        return {
            "entity_id": rule.entity_id,
            "source_domain": rule.source_domain,
            "target_platform": rule.target_platform,
            "mode": rule.mode,
            "name": str(friendly_name),
            "device_class": str(device_class) if device_class is not None else None,
            "unit_of_measurement": (
                str(attrs["unit_of_measurement"])
                if attrs.get("unit_of_measurement") is not None
                and rule.target_platform in ("sensor", "climate")
                else None
            ),
            "state_class": (
                str(attrs["state_class"])
                if attrs.get("state_class") is not None and rule.target_platform == "sensor"
                else None
            ),
            "icon": str(attrs["icon"]) if attrs.get("icon") is not None else None,
            "allowed_services": {
                svc: sorted(keys) for svc, keys in sorted(rule.allowed_services.items())
            },
            "bounds": {
                key: bound.to_dict() for key, bound in sorted(rule.bounds.items())
            },
            "capabilities": capabilities,
        }


@dataclass(frozen=True)
class ImportPolicy:
    """Consumer-side filter controlling which remote peer entities are imported."""

    include: tuple[str, ...] = ("*",)
    exclude: tuple[str, ...] = ()
    allowed_modes: frozenset[str] = frozenset(VALID_MODES)

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any] | None) -> ImportPolicy:
        if raw is None:
            return cls()
        if not isinstance(raw, Mapping):
            raise PolicyConfigError("imports must be a mapping")

        raw_inc = raw.get(CONF_INCLUDE, ["*"])
        if raw_inc is None:
            raw_inc = ["*"]
        if not isinstance(raw_inc, (list, tuple)) or not all(
            isinstance(p, str) and p.strip() for p in raw_inc
        ):
            raise PolicyConfigError("imports.include must be a list of non-empty glob patterns")

        raw_exc = raw.get(CONF_EXCLUDE, [])
        if raw_exc is None:
            raw_exc = []
        if not isinstance(raw_exc, (list, tuple)) or not all(
            isinstance(p, str) and p.strip() for p in raw_exc
        ):
            raise PolicyConfigError("imports.exclude must be a list of non-empty glob patterns")

        raw_modes = raw.get(CONF_ALLOWED_MODES, list(VALID_MODES))
        if raw_modes is None:
            raw_modes = list(VALID_MODES)
        if not isinstance(raw_modes, (list, tuple, set, frozenset)) or not all(
            m in VALID_MODES for m in raw_modes
        ):
            raise PolicyConfigError(
                f"imports.allowed_modes must be a subset of {list(VALID_MODES)}"
            )

        return cls(
            include=tuple(p.strip() for p in raw_inc),
            exclude=tuple(p.strip() for p in raw_exc),
            allowed_modes=frozenset(raw_modes),
        )

    def allows(self, entity_id: str, mode: str) -> bool:
        """Return True if the consumer allows importing this remote entity."""
        if mode not in self.allowed_modes:
            return False
        if not self.include:
            return False
        if not any(fnmatchcase(entity_id, pattern) for pattern in self.include):
            return False
        if any(fnmatchcase(entity_id, pattern) for pattern in self.exclude):
            return False
        return True

    def to_config_dict(self) -> dict[str, Any]:
        return {
            CONF_INCLUDE: list(self.include),
            CONF_EXCLUDE: list(self.exclude),
            CONF_ALLOWED_MODES: sorted(self.allowed_modes),
        }


@dataclass(frozen=True)
class PeerConfig:
    """Validated configuration for a single Peer Link connection."""

    peer_id: str
    role: str
    secret: str = field(repr=False)
    url: str | None
    client_id: str
    allow_insecure_ws: bool
    entity_prefix: str
    export_policy: ExportPolicy
    import_policy: ImportPolicy
    managed_by: str = MANAGED_BY_UI
    allowed_networks: tuple[str, ...] = ()

    @classmethod
    def from_mapping(cls, peer_id: str, raw: Mapping[str, Any]) -> PeerConfig:
        """Validate and construct a PeerConfig from YAML or ConfigEntry data."""
        if not isinstance(raw, Mapping):
            raise PolicyConfigError(f"Configuration for peer {peer_id!r} must be a mapping")

        norm_peer_id = validate_peer_id(peer_id)
        allow_insecure = bool(raw.get(CONF_ALLOW_INSECURE_WS, False))

        raw_url = raw.get(CONF_URL)
        raw_role = raw.get(CONF_ROLE)
        if raw_role is None:
            role = ROLE_CLIENT if raw_url else ROLE_SERVER
        else:
            role = raw_role
        if role not in VALID_ROLES:
            raise PolicyConfigError(f"Invalid role {role!r}; expected {VALID_ROLES}")

        secret = validate_secret(raw.get(CONF_SECRET))

        url: str | None = None
        if role == ROLE_CLIENT:
            url = validate_ws_url(raw_url, allow_insecure_ws=allow_insecure)
        elif raw_url:
            # Ignore/validate only if accidentally set on server? Better: reject ambiguity.
            raise PolicyConfigError(
                f"Peer {norm_peer_id!r} has role 'server' and should not set 'url'"
            )

        raw_client_id = raw.get(CONF_CLIENT_ID)
        client_id = validate_peer_id(raw_client_id) if raw_client_id else norm_peer_id

        if CONF_ENTITY_PREFIX in raw and raw[CONF_ENTITY_PREFIX] is not None:
            prefix = str(raw[CONF_ENTITY_PREFIX]).strip()
        else:
            prefix = norm_peer_id

        export_policy = ExportPolicy.from_list(raw.get(CONF_EXPORTS, []))
        import_policy = ImportPolicy.from_dict(raw.get(CONF_IMPORTS))
        managed_by = str(raw.get(CONF_MANAGED_BY, MANAGED_BY_UI))
        allowed_networks = validate_allowed_networks(raw.get(CONF_ALLOWED_NETWORKS))

        return cls(
            peer_id=norm_peer_id,
            role=role,
            secret=secret,
            url=url,
            client_id=client_id,
            allow_insecure_ws=allow_insecure,
            entity_prefix=prefix,
            export_policy=export_policy,
            import_policy=import_policy,
            managed_by=managed_by,
            allowed_networks=allowed_networks,
        )

    def to_entry_data(self) -> dict[str, Any]:
        """Serialize into a ConfigEntry-compatible dict."""
        data: dict[str, Any] = {
            CONF_PEER_ID: self.peer_id,
            CONF_ROLE: self.role,
            CONF_SECRET: self.secret,
            CONF_CLIENT_ID: self.client_id,
            CONF_ALLOW_INSECURE_WS: self.allow_insecure_ws,
            CONF_ENTITY_PREFIX: self.entity_prefix,
            CONF_EXPORTS: self.export_policy.to_config_list(),
            CONF_IMPORTS: self.import_policy.to_config_dict(),
            CONF_MANAGED_BY: self.managed_by,
        }
        if self.url is not None:
            data[CONF_URL] = self.url
        if self.allowed_networks:
            data[CONF_ALLOWED_NETWORKS] = list(self.allowed_networks)
        return data
