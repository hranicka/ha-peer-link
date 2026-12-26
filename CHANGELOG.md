# Changelog

All notable changes to **Peer Link** are documented here.

## 0.2.0 - 2026-12-26

### Added

- Local Home Assistant brand icons (`brand/icon.png`, `brand/icon@2x.png`, `brand/dark_icon.png`, `brand/dark_icon@2x.png`) for light and dark themes.
- Comprehensive Granular Control guide in `README.md` documenting per-entity owner exports (modes, allowlisted attributes, services, numeric bounds, automation safety) and consumer import filtering in both UI and YAML.

### Changed

- Cleaned up user-facing documentation and metadata to refer cleanly to **Peer Link** without internal path clutter.

## 0.1.4 - 2026-12-26

### Fixed

- Set `_attr_has_entity_name = False` on `PeerLinkEntity` so imported entities use the configured `entity_prefix` cleanly (`sensor.cabin_temp`) instead of prepending the Peer Device name twice in HA 2026.

## 0.1.3 - 2026-12-26

### Fixed

- Fixed reverse-proxy WebSocket TLS detection in `ws_view.py`: inspect the direct TCP socket peer address (`peername`) instead of rewritten `request.remote` when checking `trusted_proxies`, and accept both `https` and `wss` schemes / `X-Forwarded-Proto` headers.

## 0.1.2 - 2026-12-26

### Fixed

- Fixed `ConfigEntry` unload/reload calling `hass.config_entries.async_unload_platforms` (preventing `failed_unload` when saving Options Flow changes).
- Updated `PeerLinkClimate` to use `native_current_temperature` and `native_target_temperature` (eliminating HA 2026.12 deprecation warnings).

## 0.1.1 - 2026-12-26

### Changed

- Standardized repository and documentation naming to **Peer Link** (`hranicka/ha-peer-link`, domain `peer_link`).
- Updated `README.md` with Home Assistant Marketplace installation instructions and UI management locations.

## 0.1.0 - 2026-12-26

### Added

- **Bidirectional HA-to-HA WebSocket link** without an external bridge and without sharing Home Assistant Long-Lived Access Tokens.
- **Dedicated server endpoint** (`/api/peer_link/ws`, `requires_auth = False`) with constant-time 256-bit shared-secret authentication (`hmac.compare_digest`), per-IP failed-auth rate limiting, and TLS/trusted-proxy enforcement (`wss://` by default, explicit `allow_insecure_ws` opt-in for WireGuard/Tailscale VPNs or LAN).
- **Strict owner-side export policy (default-deny):**
  - `read_only` (state + explicitly allowlisted attributes only)
  - `read_write` (state + explicitly allowlisted services, payload keys, and numeric `min`/`max` bounds)
  - `execute` (one-shot `script.*` and `automation.*` buttons enforcing `skip_condition: false` by default)
- **Consumer-side import filtering:** `include`/`exclude` glob patterns and `allowed_modes` per peer.
- **Native Home Assistant platforms:** `sensor`, `binary_sensor`, `button`, `switch`, `light`, `climate`, `cover`, `lock`, and `alarm_control_panel`, grouped under one Peer Device with configurable entity prefix.
- **Hybrid configuration:** UI Config Flow & Options Flow (HA 2026-compatible) plus full YAML support (`peer_link:` + `peer_link.reload` action).
- **Safety & resilience:** Scoped `async_track_state_change_event`, `entity_registry` anti-loop guard, bounded protocol caps, fail-safe immediate `unavailable` on disconnect, and exponential-backoff client reconnect.
- **Packaging & CI:** HACS `peer_link.zip` release packaging, automated pytest suite (23 tests including live aiohttp WebSocket E2E and security regression tests), `hassfest`, and HACS validation pipelines.
