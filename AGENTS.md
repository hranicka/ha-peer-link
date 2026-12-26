# AGENTS — Navigation Guide

Quick architecture and development reference for the **Peer Link** (`custom_components/peer_link`) integration.

## Core Modules (Dependency Order)

1. `custom_components/peer_link/const.py` — Domain constants, protocol version, security limits, supported platforms, and config keys.
2. `custom_components/peer_link/policy.py` — Immutable `ExportPolicy`, `ImportPolicy`, `PeerConfig`, numeric `NumericBound`, attribute allowlisting, domain-to-platform mapping, anti-loop check, and `wss://` / secret validation.
3. `custom_components/peer_link/protocol.py` — Symmetric JSON WebSocket message builders and strict validators (`hello`, `snapshot`, `state_changed`, `call_service`, `call_result`, `ping`, `pong`).
4. `custom_components/peer_link/coordinator.py` — Per-peer runtime coordinator: anti-loop filtering, scoped `async_track_state_change_event`, incoming `call_service` policy enforcement, outbound `call_service` correlation, dynamic entity discovery, and fail-safe disconnect -> `unavailable`.
5. `custom_components/peer_link/session.py` — Shared symmetric WebSocket message loop used by both server and client transports.
6. `custom_components/peer_link/ws_view.py` — Dedicated `HomeAssistantView` (`/api/peer_link/ws`, `requires_auth = False`) with constant-time `hmac.compare_digest` auth and TLS enforcement.
7. `custom_components/peer_link/client.py` — Outgoing WebSocket client with exponential backoff reconnect.
8. `custom_components/peer_link/entity.py` + platform files (`sensor.py`, `binary_sensor.py`, `button.py`, `switch.py`, `light.py`, `climate.py`, `cover.py`, `lock.py`, `alarm_control_panel.py`) — Native HA entities grouped under one Peer Device with configurable prefix.
9. `custom_components/peer_link/config_flow.py` — UI Config Flow, Options Flow (HA 2024.11+ `self.config_entry` style), and `SOURCE_IMPORT` handler for YAML peers.
10. `custom_components/peer_link/panel_api.py` + `panel.py` + `frontend/peer-link-panel.js` — Admin-only HA WebSocket API (`@require_admin`, never echoes secrets) and custom HA sidebar panel (`/peer-link`) with full EN/CS localization for visual management of exports, offered remote entities, imports, connection settings, and YAML snippets.
11. `custom_components/peer_link/__init__.py` — Hybrid YAML `async_setup` + `async_setup_entry` / `async_unload_entry` / `async_remove_entry`, single WS view registration, sidebar panel & WS API registration, and `peer_link.reload` service.

## Security Invariants (Do Not Break)

- Never use HA Long-Lived Access Tokens or expose `/api/websocket` / `/api/services`.
- Always compare shared secrets with `hmac.compare_digest` (even when `peer_id` is unknown).
- Never accept `entity_id` / `device_id` / `area_id` from remote `call_service` payloads; inject `entity_id` locally from the validated rule.
- Enforce `skip_condition: False` on `automation.trigger` by default.
- Never subscribe globally to `EVENT_STATE_CHANGED`; subscribe strictly to exported `entity_id`s.
- Always run anti-loop check against `entity_registry` (`platform == "peer_link"`).
- Always mark remote entities `unavailable` immediately on WebSocket disconnect.

## Verification Commands

```bash
.venv/bin/pytest -v
python3 -m compileall -q custom_components tests
python3 -m json.tool custom_components/peer_link/manifest.json > /dev/null
python3 -m json.tool custom_components/peer_link/strings.json > /dev/null
python3 -m json.tool custom_components/peer_link/translations/en.json > /dev/null
python3 -m json.tool custom_components/peer_link/translations/cs.json > /dev/null
node --check custom_components/peer_link/frontend/peer-link-panel.js
git diff --check
```
