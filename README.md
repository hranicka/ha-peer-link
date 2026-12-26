# Peer Link

A lightweight, secure Home Assistant integration for **bidirectional sharing of selected entities and actions between two independent Home Assistant installations** — without an external bridge and without sharing Home Assistant Long-Lived Access Tokens.

## Highlights

- **Single bidirectional tunnel:** One instance acts as WebSocket server and the other connects as client; once connected, states and commands flow symmetrically in both directions.
- **Zero HA API tokens:** Uses a dedicated `/api/peer_link/ws` endpoint authenticated with a 256-bit shared secret (`hmac.compare_digest`), per-IP auth rate limiting, and TLS (`wss://`) enforced by default.
- **Granular owner-side access control (default-deny):** Decide per entity whether a peer can only read state/allowlisted attributes (`read_only`), call specific services with allowlisted parameters and numeric bounds (`read_write`), or trigger a one-shot script/automation (`execute`).
- **Granular consumer-side ingestion filters:** Filter which remote entities are created locally using `include`/`exclude` glob patterns and `allowed_modes`.
- **Native Home Assistant entities:** Remote entities appear as native `sensor`, `binary_sensor`, `button`, `switch`, `light`, `climate`, `cover`, `lock`, and `alarm_control_panel` entities grouped under one Peer Device with a configurable name prefix.
- **Dedicated Home Assistant management panel:** Visual sidebar page (**Peer Link**) designed for humans — search and click local entities to share with visual permission/bounds controls, toggle incoming entities offered by the remote peer on/off, view pairing details, and copy ready-to-use YAML snippets.
- **English & Czech UI:** Full localization (`en` / `cs`) across the sidebar panel, Config Flow, Options Flow, and services.
- **Hybrid UI + YAML:** Configure everything visually in the **Peer Link** panel (or Settings -> Devices & Services) or declaratively in YAML (`peer_link:` + live `peer_link.reload`). YAML-imported peers stay editable in the UI too — visual changes are saved as overrides and can be reset back to YAML at any time.

## Installation

### Home Assistant Marketplace / HACS (Recommended)

Install directly inside Home Assistant with one-click updates:

1. Open **Marketplace** (`/marketplace/browse?group=status`) or **HACS -> Integrations**.
2. Open **⋮ -> Custom repositories**, add `https://github.com/hranicka/ha-peer-link` with category **Integration**.
3. Search for **Peer Link**, click **Download / Install**, and restart Home Assistant.

## Where to Manage Peer Link in Home Assistant

After installing and restarting Home Assistant:

- **First-time setup:** **Settings -> Devices & Services -> + Add Integration** (`/config/integrations/dashboard`) -> search **Peer Link** (or add `peer_link:` to `configuration.yaml`).
- **Dedicated visual management panel (Recommended):** Once at least one peer is added (or `peer_link:` is loaded), open **Peer Link** directly from the Home Assistant **left sidebar** (`/peer-link`, admin-only):
  - **Shared Out (`exports`):** Search local entities by name, domain, or area; choose **Read only**, **Read & Control**, or **Execute**; tick allowlisted attributes, allowed actions, and min/max safety bounds — no JSON or YAML typing required.
  - **Incoming (`imports`):** See every entity offered by the remote peer with live one-click On/Off toggles, quick presets (*Accept all*, *Read-only only*, *Block all*), and glob pattern chips.
  - **Connection & YAML:** View copy-paste server pairing details, update connection settings / rotate secrets, copy the equivalent `peer_link:` YAML snippet (with `!secret` placeholder), or reload YAML peers in one click.
  - **YAML-managed peers are editable too:** YAML-imported peers can be edited in the panel just like UI peers. Changes are stored as option overrides layered over the YAML base (surviving reloads/restarts), shown with a *UI override* badge/banner, and can be discarded with **Reset to YAML** to fall back to `configuration.yaml`.
- **Standard Integration Options Flow:** **Settings -> Devices & Services -> Peer Link** (`/config/integrations/integration/peer_link`) -> **Configure** works for both UI-managed and YAML-imported peers and stays in sync with the sidebar panel.
- **Inspect imported devices and entities:** **Settings -> Devices & Services -> Peer Link -> Devices** -> **Peer Link: `<peer_id>`**.

## Quick Start

Peer Link **auto-generates a 256-bit shared secret** directly inside Home Assistant (no external scripts needed) and supports one-click **Pairing Codes (`PL1:...`)** so you never have to type long keys or URLs by hand.

### Option A: Local Network / Routed Subnets (No Internet Exposure — Recommended for LAN/VLAN)

Works directly across local subnets (for example Instance A on `192.168.50.151` and Instance B on `192.168.0.50`) — Peer Link uses standard unicast TCP/WebSocket (no mDNS/broadcast needed) and only requires **one-way TCP reachability** from the Client subnet to the Server HA port (`8123`, or your local proxy port):

1. **Server instance (Instance A, e.g. `192.168.50.151`):**
   - Open **Peer Link** -> **+ Add peer** (or **Settings -> Devices & Services -> + Add Integration -> Peer Link**).
   - Choose **Server** + **Local network / subnets (LAN only)** — this automatically enables `ws://`, restricts incoming connections via `allowed_networks` to private LAN/subnet CIDRs (blocking public internet access even if HA is also exposed externally), and auto-generates the 256-bit key.
   - Optionally narrow `allowed_networks` to the exact remote subnet (e.g. `192.168.0.0/24`).
   - Click **Create peer** and click **Copy pairing code** from the confirmation dialog.
2. **Client instance (Instance B, e.g. `192.168.0.50`):**
   - Add **Peer Link** (in the **Peer Link** panel or **Settings -> + Add Integration -> Peer Link**).
   - Enter a local `peer_id` (e.g. `home`) and paste the **Pairing Code (`PL1:...`)** — Role, Server LAN URL (`ws://192.168.50.151:8123/api/peer_link/ws`), Client Peer ID, 256-bit secret, and `allow_insecure_ws` are filled in automatically.

> **Firewall note for routed subnets (`192.168.50.x` <-> `192.168.0.x`):** Allow TCP from Instance B (`192.168.0.xxx`) to Instance A (`192.168.50.151:8123`) on your router/firewall. No port needs to be opened back to Instance B — once connected, traffic flows symmetrically in both directions over that single socket. If you run a local LAN reverse proxy with TLS or a WireGuard/Tailscale tunnel, you can also use `wss://` (or `ws://` over WireGuard).

### Option B: Over the Internet (HTTPS / WSS)

1. **Server instance (Instance A):** Add **Peer Link**, choose **Server** + **Internet / HTTPS (WSS)**, copy the generated **Pairing Code** (select **External WSS**, e.g. `wss://instance-a.example.com/api/peer_link/ws`).
2. **Client instance (Instance B):** Add **Peer Link**, enter a local `peer_id`, and paste the **Pairing Code**.

*(For YAML-only setups, you can generate a 256-bit secret anytime with `python3 -c "import secrets; print(secrets.token_urlsafe(32))"`.)*

---

## Granular Control Guide (Exposing & Ingesting Entities)

Both sides are completely independent:
- **Owner side (`exports`)** defines what *this* Home Assistant allows the remote peer to read, control, or execute. Nothing is shared unless explicitly listed (**default-deny**).
- **Consumer side (`imports`)** defines which entities offered by the remote peer *this* Home Assistant chooses to create locally.

### 1. Share Modes (Owner Side)

| Mode | What the remote peer can do | How it appears on the consuming HA |
|---|---|---|
| `read_only` | Read entity state + explicitly allowlisted `attributes` only. All service calls are rejected. | `sensor` -> `sensor`; `binary_sensor`, `switch`, `light`, `lock`, `cover` -> `binary_sensor`; `alarm_control_panel`, `climate`, other domains -> `sensor` |
| `read_write` | Read state + call **only** explicitly listed services and payload keys, enforced against optional numeric `min`/`max` `bounds`. | Matching native domain (`switch`, `light`, `climate`, `cover`, `lock`, `alarm_control_panel`) exposing only the allowed UI controls and bounds |
| `execute` | One-shot execution of `script.*` (`turn_on`) or `automation.*` (`trigger`). Cannot turn off or edit them. For automations, `skip_condition: false` is enforced by default. | `button` |

### 2. Configuring Granular Control in the UI

Open **Settings -> Devices & Services -> Peer Link** and click **Configure** on a peer:

- **Add or update exported entity:**
  1. **Local entity to export:** Pick any local entity (anti-loop protection blocks re-exporting Peer Link entities).
  2. **Access mode:** Choose `read_only`, `read_write`, or `execute`.
  3. **Allowlisted attributes** *(optional, comma-separated)*: e.g. `changed_by` for an alarm panel or `current_temperature` for a read-only thermostat. Leave empty to export state only (never leaks sensitive fields such as PINs/codes).
  4. **Allowed services JSON** *(`read_write` only)*: Leave blank to apply safe per-domain defaults, or enter a strict JSON map of `service -> [allowed payload keys]`:
     - Light (brightness + color temp only, no RGB): `{"turn_on": ["brightness", "color_temp_kelvin"], "turn_off": []}`
     - Climate (temperature + HVAC mode only): `{"set_temperature": ["temperature"], "set_hvac_mode": ["hvac_mode"]}`
     - Switch (on/off only): `{"turn_on": [], "turn_off": []}`
     - Cover (open/close/stop/position): `{"open_cover": [], "close_cover": [], "stop_cover": [], "set_cover_position": ["position"]}`
     - Lock (lock only — remote can lock but never unlock): `{"lock": []}`
     - Alarm panel (arm away only — remote cannot disarm): `{"alarm_arm_away": []}`
  5. **Numeric bounds JSON** *(`read_write` only, optional)*: Enforce hard `min`/`max` ranges server-side and on the remote thermostat/cover UI:
     - Climate temperature guardrails: `{"temperature": {"min": 16.0, "max": 24.0}}`
     - Cover position guardrails: `{"position": {"min": 0, "max": 100}}`
  6. **Allow remote peer to bypass automation conditions** *(`execute` automations only)*: Leave unchecked (default) so `skip_condition: false` is strictly enforced.
- **Remove exported entities:** Revoke access to one or more exported entities at any time.
- **Consumer import filter:**
  - **Include glob patterns** (comma-separated): e.g. `sensor.cabin_*, light.hallway, automation.night_*` (default `*`).
  - **Exclude glob patterns** (comma-separated, always wins over include): e.g. `sensor.*_rssi, sensor.*_debug`.
  - **Allowed share modes to import:** e.g. check only `read_only` if you want to strictly monitor a peer without importing any writable controls or buttons.
- **Connection & naming settings:** Change role, URL, `entity_prefix` (defaults to `peer_id`; set blank for no prefix), `allow_insecure_ws`, or rotate the shared secret (existing secrets are never echoed back to the browser).

### 3. Configuring Granular Control in YAML

Add `peer_link:` to `configuration.yaml` (or a package file) and store secrets in `secrets.yaml`. After editing YAML, run the **`peer_link.reload`** action in Developer Tools -> Actions (no restart required). YAML-imported peers are still editable in the panel or Options Flow; such UI changes are stored as overrides that take precedence over YAML (including after reloads/restarts) until you click **Reset to YAML**.

```yaml
peer_link:
  peers:
    cabin:
      role: server
      secret: !secret peer_cabin_token
      allow_insecure_ws: false
      # Optional: restrict incoming connections to local subnets only (blocks internet even if HA is public)
      # allowed_networks: ["192.168.0.0/24", "192.168.50.0/24"]
      entity_prefix: cabin

      # Owner-side policy: exact entities, attributes, services, and bounds exposed to "cabin"
      exports:
        # Read-only alarm status + changed_by only (never exposes PINs/codes)
        - entity_id: alarm_control_panel.jablotron_house
          mode: read_only
          attributes: [changed_by]

        # Read-only switch -> appears as a binary_sensor on the remote HA
        - entity_id: switch.boiler_pump
          mode: read_only

        # Read-write light with brightness & color temp only
        - entity_id: light.hallway
          mode: read_write
          allowed_services:
            turn_on: [brightness, color_temp_kelvin]
            turn_off: []

        # Read-write thermostat with strict 16–24 °C bounds
        - entity_id: climate.living_room
          mode: read_write
          allowed_services:
            set_temperature: [temperature]
            set_hvac_mode: [hvac_mode]
          bounds:
            temperature: { min: 16.0, max: 24.0 }

        # One-shot automation trigger -> appears as a button; safety conditions cannot be bypassed
        - entity_id: automation.night_mode_sync
          mode: execute
          force_skip_condition: false

        # One-shot script -> appears as a button
        - entity_id: script.good_night
          mode: execute

      # Consumer-side policy: filter what we ingest from "cabin"
      imports:
        include: ["sensor.*", "binary_sensor.*", "switch.cabin_*"]
        exclude: ["sensor.*_debug"]
        allowed_modes: [read_only, read_write, execute]
```

See full two-instance examples in [examples/instance_a_server.yaml](examples/instance_a_server.yaml) and [examples/instance_b_client.yaml](examples/instance_b_client.yaml).

---

## Security Model

1. **No HA API tokens:** Never creates or exchanges Long-Lived Access Tokens and never exposes `/api/websocket` or `/api/services`.
2. **Dedicated authenticated endpoint:** `/api/peer_link/ws` authenticates with a 256-bit shared secret (`X-Peer-Id` + `X-Peer-Token`) using constant-time `hmac.compare_digest` and per-IP sliding-window rate limiting on failed auth attempts.
3. **TLS by default:** Enforces `wss://` on the client and HTTPS / trusted-proxy `X-Forwarded-Proto: https|wss` (verified against the TCP proxy IP) on the server unless `allow_insecure_ws: true` is explicitly opted in for an encrypted WireGuard/Tailscale VPN.
4. **Strict owner-side validation:** Remote callers cannot pass `entity_id`, `device_id`, `area_id`, or unallowlisted keys; target `entity_id` is always injected locally, numeric bounds reject out-of-range/`NaN`/`inf`/boolean values, and `automation.trigger` forces `skip_condition: false` by default.
5. **Minimal event scope:** Uses `async_track_state_change_event` exclusively for exported `entity_id`s (never subscribes globally to the event bus).
6. **Anti-loop protection:** Checks `entity_registry` at startup and in the UI to prevent re-exporting Peer Link entities.
7. **Fail-safe availability:** On WebSocket disconnect, all remote entities immediately transition to `unavailable`.

## Development & Testing

```bash
python3 -m venv .venv
.venv/bin/pip install pytest pytest-asyncio aiohttp voluptuous pyyaml
.venv/bin/pytest -v
```

Enable debug logging in Home Assistant:

```yaml
logger:
  logs:
    custom_components.peer_link: debug
```
