# Changelog

All notable changes to **Peer Link** are documented here.

## 0.5.0 - 2026-12-26

### Added

- **Editable YAML-managed peers:** YAML-imported peers are no longer read-only in the **Peer Link** panel. Exports, import filters, and connection settings can now be edited visually; UI changes are stored as ConfigEntry option overrides layered over the YAML base and persist across `peer_link.reload` calls and restarts.
- **UI override badge, banner and Reset to YAML action:** Peers with active UI overrides are clearly marked, and the new `peer_link/reset_overrides` WebSocket command discards overrides and reloads the YAML base in one click.
- **Options Flow for YAML peers:** **Settings → Devices & Services → Peer Link → Configure** now works for YAML-imported peers as well.

## 0.4.0 - 2026-12-26

### Added

- **Local network & cross-subnet support (`allowed_networks`):** Optional per-peer CIDR/IP allowlist on server peers (e.g. `192.168.0.0/24` or the one-click **Private LAN / subnets only** preset) so two Home Assistants on different local subnets (`192.168.50.x` <-> `192.168.0.x`) can connect directly without internet exposure, blocking public internet IPs even if Home Assistant itself is publicly reachable.
- **One-click Client Pairing Codes (`PL1:...`):** Server peer creation (and secret rotation) now generates a copy-paste pairing code bundling URL, `client_id`, 256-bit secret, and LAN/WSS mode — paste it once on the Client HA (in either the Peer Link panel or Config Flow) with no external key generators needed.
- **Auto-detected LAN & External URLs + Live Connection Diagnostics:** Server pairing panel now shows both the detected local LAN WebSocket URL (`ws://<local-ip>:8123/api/peer_link/ws`) and external `wss://` URL, and offline peers surface their last handshake/connection error directly in the UI.

## 0.3.0 - 2026-12-26

### Added

- **Dedicated Peer Link sidebar panel (`/peer-link`, admin-only):** Native Home Assistant light/dark-themed management page with zero external CDN dependencies:
  - **Shared Out ("klikátko"):** Visual local entity browser (search by name/ID/area + domain pills, anti-loop protected), mode cards (`read_only` / `read_write` / `execute`), clickable live attribute chips (flagging sensitive fields), service & parameter checkboxes, and inline min/max numeric safety bounds — no hand-written JSON required.
  - **Incoming (consumer side):** Displays all entities offered by the remote peer with instant On/Off import toggles, clickable links to native HA entity dialogs, quick presets, and glob pattern chip editors.
  - **Connection & YAML:** Server pairing helper with one-click copy, secret generator/rotator (never echoing existing secrets), ready-to-copy `peer_link:` YAML snippet (using `!secret` placeholder), and one-click **Reload YAML** for YAML-managed peers.
  - **Add Peer wizard** right inside the panel plus live WebSocket status updates.
- **Admin WebSocket API (`panel_api.py`):** `@require_admin`-guarded `peer_link/*` commands backed by the same `PeerConfig` validation and anti-loop engine.
- **Complete Czech (`cs`) & English (`en`) translations:** Added `translations/cs.json`, selector option labels (`role`, `mode`), service translations, and automatic `en`/`cs` language switching in the Peer Link sidebar panel.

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
