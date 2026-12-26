"""Symmetric JSON WebSocket protocol for Peer Link."""
from __future__ import annotations

from collections.abc import Mapping
import json
from typing import Any

from .const import (
    MAX_ENTITY_ATTRIBUTES,
    MAX_MANIFEST_ENTITIES,
    MSG_CALL_RESULT,
    MSG_CALL_SERVICE,
    MSG_HELLO,
    MSG_PING,
    MSG_PONG,
    MSG_SNAPSHOT,
    MSG_STATE_CHANGED,
    PLATFORMS,
    PROTOCOL_VERSION,
    VALID_MODES,
)
from .policy import ENTITY_ID_RE

VALID_PLATFORMS_SET = frozenset(PLATFORMS)
VALID_MODES_SET = frozenset(VALID_MODES)


class ProtocolError(ValueError):
    """Raised when a WebSocket protocol message is malformed or incompatible."""


def build_hello(peer_id: str, entities: list[dict[str, Any]]) -> dict[str, Any]:
    """Build a `hello` handshake message declaring exported entities."""
    return {
        "type": MSG_HELLO,
        "protocol_version": PROTOCOL_VERSION,
        "peer_id": peer_id,
        "entities": entities,
    }


def build_snapshot(states: Mapping[str, dict[str, Any]]) -> dict[str, Any]:
    """Build a `snapshot` message with current states for all exported entities."""
    return {
        "type": MSG_SNAPSHOT,
        "states": dict(states),
    }


def build_state_changed(
    entity_id: str, state: str | None, attributes: Mapping[str, Any]
) -> dict[str, Any]:
    """Build a `state_changed` event message for a single exported entity."""
    return {
        "type": MSG_STATE_CHANGED,
        "entity_id": entity_id,
        "state": state,
        "attributes": dict(attributes),
    }


def build_call_service(
    req_id: str,
    entity_id: str,
    service: str,
    data: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a `call_service` request message."""
    return {
        "type": MSG_CALL_SERVICE,
        "req_id": req_id,
        "entity_id": entity_id,
        "service": service,
        "data": dict(data) if data else {},
    }


def build_call_result(
    req_id: str, ok: bool, error: str | None = None
) -> dict[str, Any]:
    """Build a `call_result` response message."""
    return {
        "type": MSG_CALL_RESULT,
        "req_id": req_id,
        "ok": bool(ok),
        "error": error,
    }


def build_ping() -> dict[str, Any]:
    return {"type": MSG_PING}


def build_pong() -> dict[str, Any]:
    return {"type": MSG_PONG}


def encode_message(message: Mapping[str, Any]) -> str:
    """Serialize a protocol message to compact JSON."""
    return json.dumps(message, separators=(",", ":"), ensure_ascii=False)


def _validate_entity_descriptor(item: Any) -> dict[str, Any]:
    if not isinstance(item, dict):
        raise ProtocolError("Manifest entity descriptor must be an object")

    entity_id = item.get("entity_id")
    if not isinstance(entity_id, str) or not ENTITY_ID_RE.match(entity_id):
        raise ProtocolError(f"Invalid manifest entity_id: {entity_id!r}")

    source_domain = item.get("source_domain")
    if not isinstance(source_domain, str) or source_domain != entity_id.split(".", 1)[0]:
        raise ProtocolError(f"Mismatched source_domain for {entity_id!r}")

    target_platform = item.get("target_platform")
    if target_platform not in VALID_PLATFORMS_SET:
        raise ProtocolError(f"Unsupported target_platform: {target_platform!r}")

    mode = item.get("mode")
    if mode not in VALID_MODES_SET:
        raise ProtocolError(f"Unsupported mode: {mode!r}")

    name = item.get("name")
    if not isinstance(name, str) or not name:
        raise ProtocolError(f"Manifest entity {entity_id!r} requires a non-empty name")

    allowed_services = item.get("allowed_services", {})
    if not isinstance(allowed_services, dict):
        raise ProtocolError(f"allowed_services for {entity_id!r} must be an object")

    bounds = item.get("bounds", {})
    if not isinstance(bounds, dict):
        raise ProtocolError(f"bounds for {entity_id!r} must be an object")

    capabilities = item.get("capabilities", {})
    if not isinstance(capabilities, dict):
        raise ProtocolError(f"capabilities for {entity_id!r} must be an object")

    return item


def _validate_state_entry(entry: Any) -> dict[str, Any]:
    if not isinstance(entry, dict):
        raise ProtocolError("State entry must be an object")
    state = entry.get("state")
    if state is not None and not isinstance(state, str):
        raise ProtocolError("State value must be a string or null")
    attributes = entry.get("attributes", {})
    if not isinstance(attributes, dict):
        raise ProtocolError("State attributes must be an object")
    if len(attributes) > MAX_ENTITY_ATTRIBUTES:
        raise ProtocolError(
            f"State attributes exceed limit ({MAX_ENTITY_ATTRIBUTES})"
        )
    return {"state": state, "attributes": attributes}


def parse_message(raw_text: str) -> dict[str, Any]:
    """Parse and strictly validate a raw JSON WebSocket message."""
    if not isinstance(raw_text, str):
        raise ProtocolError("Message payload must be text")
    try:
        payload = json.loads(raw_text)
    except json.JSONDecodeError as err:
        raise ProtocolError(f"Invalid JSON: {err}") from err

    if not isinstance(payload, dict):
        raise ProtocolError("Protocol message must be a JSON object")

    msg_type = payload.get("type")
    if not isinstance(msg_type, str):
        raise ProtocolError("Protocol message requires a string 'type'")

    if msg_type == MSG_HELLO:
        version = payload.get("protocol_version")
        if version != PROTOCOL_VERSION:
            raise ProtocolError(
                f"Unsupported protocol_version {version!r}; expected {PROTOCOL_VERSION}"
            )
        peer_id = payload.get("peer_id")
        if not isinstance(peer_id, str) or not peer_id:
            raise ProtocolError("hello message requires a non-empty 'peer_id'")
        entities = payload.get("entities")
        if not isinstance(entities, list):
            raise ProtocolError("hello message requires an 'entities' list")
        if len(entities) > MAX_MANIFEST_ENTITIES:
            raise ProtocolError(
                f"hello manifest exceeds limit ({MAX_MANIFEST_ENTITIES} entities)"
            )
        validated_entities = [_validate_entity_descriptor(e) for e in entities]
        return {
            "type": MSG_HELLO,
            "protocol_version": version,
            "peer_id": peer_id,
            "entities": validated_entities,
        }

    if msg_type == MSG_SNAPSHOT:
        states = payload.get("states")
        if not isinstance(states, dict):
            raise ProtocolError("snapshot message requires a 'states' object")
        if len(states) > MAX_MANIFEST_ENTITIES:
            raise ProtocolError(
                f"snapshot exceeds limit ({MAX_MANIFEST_ENTITIES} entities)"
            )
        validated_states: dict[str, dict[str, Any]] = {}
        for entity_id, entry in states.items():
            if not isinstance(entity_id, str) or not ENTITY_ID_RE.match(entity_id):
                raise ProtocolError(f"Invalid entity_id in snapshot: {entity_id!r}")
            validated_states[entity_id] = _validate_state_entry(entry)
        return {"type": MSG_SNAPSHOT, "states": validated_states}

    if msg_type == MSG_STATE_CHANGED:
        entity_id = payload.get("entity_id")
        if not isinstance(entity_id, str) or not ENTITY_ID_RE.match(entity_id):
            raise ProtocolError(f"Invalid entity_id in state_changed: {entity_id!r}")
        entry = _validate_state_entry(
            {
                "state": payload.get("state"),
                "attributes": payload.get("attributes", {}),
            }
        )
        return {
            "type": MSG_STATE_CHANGED,
            "entity_id": entity_id,
            "state": entry["state"],
            "attributes": entry["attributes"],
        }

    if msg_type == MSG_CALL_SERVICE:
        req_id = payload.get("req_id")
        entity_id = payload.get("entity_id")
        service = payload.get("service")
        data = payload.get("data", {})
        if not isinstance(req_id, str) or not req_id:
            raise ProtocolError("call_service requires a non-empty 'req_id'")
        if not isinstance(entity_id, str) or not ENTITY_ID_RE.match(entity_id):
            raise ProtocolError(f"Invalid entity_id in call_service: {entity_id!r}")
        if not isinstance(service, str) or not service:
            raise ProtocolError("call_service requires a non-empty 'service'")
        if not isinstance(data, dict):
            raise ProtocolError("call_service 'data' must be an object")
        return {
            "type": MSG_CALL_SERVICE,
            "req_id": req_id,
            "entity_id": entity_id,
            "service": service,
            "data": data,
        }

    if msg_type == MSG_CALL_RESULT:
        req_id = payload.get("req_id")
        ok = payload.get("ok")
        error = payload.get("error")
        if not isinstance(req_id, str) or not req_id:
            raise ProtocolError("call_result requires a non-empty 'req_id'")
        if not isinstance(ok, bool):
            raise ProtocolError("call_result requires a boolean 'ok'")
        if error is not None and not isinstance(error, str):
            raise ProtocolError("call_result 'error' must be a string or null")
        return {
            "type": MSG_CALL_RESULT,
            "req_id": req_id,
            "ok": ok,
            "error": error,
        }

    if msg_type in (MSG_PING, MSG_PONG):
        return {"type": msg_type}

    raise ProtocolError(f"Unknown message type: {msg_type!r}")
