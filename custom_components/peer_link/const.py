"""Constants for the Peer Link integration."""
from __future__ import annotations

DOMAIN = "peer_link"
PROTOCOL_VERSION = 1

# Dedicated WebSocket endpoint (custom auth, never standard HA API)
WS_ENDPOINT = "/api/peer_link/ws"
WS_VIEW_NAME = "api:peer_link:ws"

# Authentication headers
HEADER_PEER_ID = "X-Peer-Id"
HEADER_PEER_TOKEN = "X-Peer-Token"

# Security limits
MIN_SECRET_LENGTH = 32
MAX_WS_MESSAGE_BYTES = 1024 * 1024  # 1 MiB
MAX_MANIFEST_ENTITIES = 500
MAX_ENTITY_ATTRIBUTES = 64
MAX_PENDING_OUTBOUND_CALLS = 64
AUTH_RATE_LIMIT_MAX_FAILURES = 10
AUTH_RATE_LIMIT_WINDOW_SECONDS = 60.0
AUTH_RATE_LIMIT_MAX_TRACKED_IPS = 1024
SERVICE_CALL_TIMEOUT_SECONDS = 15.0
WS_HEARTBEAT_SECONDS = 30.0
RECONNECT_MIN_DELAY_SECONDS = 2.0
RECONNECT_MAX_DELAY_SECONDS = 60.0

# Roles
ROLE_SERVER = "server"
ROLE_CLIENT = "client"
VALID_ROLES = (ROLE_SERVER, ROLE_CLIENT)

# Share modes
MODE_READ_ONLY = "read_only"
MODE_READ_WRITE = "read_write"
MODE_EXECUTE = "execute"
VALID_MODES = (MODE_READ_ONLY, MODE_READ_WRITE, MODE_EXECUTE)

# Config keys
CONF_PEERS = "peers"
CONF_PEER_ID = "peer_id"
CONF_CLIENT_ID = "client_id"
CONF_ROLE = "role"
CONF_URL = "url"
CONF_SECRET = "secret"
CONF_ALLOW_INSECURE_WS = "allow_insecure_ws"
CONF_ENTITY_PREFIX = "entity_prefix"
CONF_EXPORTS = "exports"
CONF_IMPORTS = "imports"
CONF_MANAGED_BY = "managed_by"

MANAGED_BY_UI = "ui"
MANAGED_BY_YAML = "yaml"

# Export item keys
CONF_ENTITY_ID = "entity_id"
CONF_MODE = "mode"
CONF_ATTRIBUTES = "attributes"
CONF_ALLOWED_SERVICES = "allowed_services"
CONF_BOUNDS = "bounds"
CONF_MIN = "min"
CONF_MAX = "max"
CONF_FORCE_SKIP_CONDITION = "force_skip_condition"
CONF_ALLOW_SKIP_CONDITION = "allow_skip_condition"

# Import filter keys
CONF_INCLUDE = "include"
CONF_EXCLUDE = "exclude"
CONF_ALLOWED_MODES = "allowed_modes"

# Supported native Home Assistant platforms created by Peer Link
PLATFORMS: tuple[str, ...] = (
    "sensor",
    "binary_sensor",
    "button",
    "switch",
    "light",
    "climate",
    "cover",
    "lock",
    "alarm_control_panel",
)

# Domains allowed in execute mode (projected to button)
EXECUTE_DOMAINS: frozenset[str] = frozenset({"script", "automation"})

# Domains that support native read_write projection
RW_PLATFORMS: frozenset[str] = frozenset(
    {
        "switch",
        "light",
        "climate",
        "cover",
        "lock",
        "alarm_control_panel",
    }
)

# Read-only domains projected to binary_sensor
RO_BINARY_SENSOR_DOMAINS: frozenset[str] = frozenset(
    {
        "binary_sensor",
        "switch",
        "light",
        "lock",
        "cover",
    }
)

# Default allowed services per RW domain when configured explicitly as empty/shortcut in UI
DEFAULT_RW_SERVICES: dict[str, dict[str, list[str]]] = {
    "switch": {"turn_on": [], "turn_off": []},
    "light": {"turn_on": ["brightness", "color_temp_kelvin"], "turn_off": []},
    "climate": {"set_temperature": ["temperature"], "set_hvac_mode": ["hvac_mode"]},
    "cover": {"open_cover": [], "close_cover": [], "stop_cover": [], "set_cover_position": ["position"]},
    "lock": {"lock": [], "unlock": []},
    "alarm_control_panel": {"alarm_arm_away": [], "alarm_arm_home": [], "alarm_disarm": []},
}

# Protocol message types
MSG_HELLO = "hello"
MSG_SNAPSHOT = "snapshot"
MSG_STATE_CHANGED = "state_changed"
MSG_CALL_SERVICE = "call_service"
MSG_CALL_RESULT = "call_result"
MSG_PING = "ping"
MSG_PONG = "pong"

# Service names
SERVICE_RELOAD = "reload"
