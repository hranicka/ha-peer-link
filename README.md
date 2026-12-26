# Peer Link (`custom_components/peer_link`)

A lightweight, secure custom Home Assistant integration for **bidirectional sharing of selected entities and actions between two independent Home Assistant installations** — without an external bridge and without sharing Home Assistant Long-Lived Access Tokens.

## Features

- **Zero external bridge:** Runs directly as a Home Assistant custom integration on both instances over a single bidirectional WebSocket tunnel (one side acts as server, the other connects as client).
- **Hardware-agnostic:** Works uniformly across Zigbee, Wi-Fi, Z-Wave, Jablotron, helpers, scripts, and automations.
- **Hybrid configuration (UI + YAML):** Configure peers, export policies, and consumer import filters via the Home Assistant UI (**Config Flow & Options Flow**) or via `configuration.yaml` / packages (with live `peer_link.reload`).
- **Per-entity owner allowlist (default-deny):**
  - `read_only`: State + explicitly allowlisted attributes only.
  - `read_write`: State + explicitly allowlisted services, payload keys, and optional numeric `min`/`max` bounds.
  - `execute`: One-shot execution of `script.*` and `automation.*` (enforcing `skip_condition: false` by default).
- **Consumer-side import filtering:** Each consuming instance can filter incoming remote entities with `include`/`exclude` glob patterns and `allowed_modes`.
- **Native Home Assistant entities:**
  - Read-only projections: `sensor`, `binary_sensor` (`switch`/`light`/`lock`/`cover` -> `binary_sensor`, `alarm_control_panel`/`climate` -> `sensor`).
  - Execute-only projection: `button` (`script`/`automation`).
  - Read-write native domains: `switch`, `light`, `climate`, `cover`, `lock`, `alarm_control_panel` (exposing only controls allowed by the owner's policy).
- **Clean organization:** One HA Device per peer (`Peer Link: <peer_id>`) + configurable entity prefix (defaults to `peer_id`, or `""` for no prefix).

## Security Model

1. **No HA API tokens:** Never creates or exchanges Long-Lived Access Tokens and never exposes `/api/websocket` or `/api/services`.
2. **Dedicated endpoint:** Custom `HomeAssistantView` at `/api/peer_link/ws` (`requires_auth = False`) authenticated with a dedicated 256-bit shared secret (`X-Peer-Id` + `X-Peer-Token`), verified in constant time via `hmac.compare_digest`.
3. **TLS by default:** Enforces `wss://` on the client and HTTPS / `X-Forwarded-Proto: https` on the server unless `allow_insecure_ws: true` is explicitly opted in (for encrypted WireGuard/Tailscale VPNs or local LAN testing).
4. **Strict default-deny allowlist:** Every remote service call is validated locally against exported `entity_id`, allowed service name, allowed payload keys, numeric bounds, and `skip_condition: false` for automations. Entity attributes are exported strictly via explicit allowlists.
5. **Minimal event subscription:** Subscribes via `async_track_state_change_event` exclusively to exported entity IDs — never globally to the event bus.
6. **Anti-loop protection:** Checks `entity_registry` at startup and in the UI to prevent re-exporting `peer_link` entities.
7. **Fail-safe availability:** On WebSocket disconnect, all remote entities immediately transition to `unavailable`.

## Installation

### Home Assistant Marketplace / HACS (Recommended)
Install directly from GitHub without copying files or extracting zip archives:
1. Open **Marketplace** in Home Assistant (e.g. `/marketplace/browse?group=status` or **HACS -> Integrations**).
2. Open the menu (**⋮**) -> **Custom repositories**, add `https://github.com/hranicka/ha-peer-link` with category **Integration**.
3. Search for **Peer Link**, click **Download / Install**, and restart Home Assistant.

### Direct Release Zip (Optional, Without Marketplace/HACS)
If your instance does not use Marketplace/HACS, download `peer_link.zip` and `peer_link.zip.sha256` from [GitHub Releases](https://github.com/hranicka/ha-peer-link/releases), verify the checksum, extract into `/config/custom_components/peer_link`, and restart Home Assistant:

```bash
sha256sum -c peer_link.zip.sha256
mkdir -p /config/custom_components/peer_link
unzip -o peer_link.zip -d /config/custom_components/peer_link
```

## Where to Manage Peer Link in Home Assistant

After installing and restarting Home Assistant:
- **Add a peer:** Go to **Settings -> Devices & Services -> Add Integration** (`/config/integrations/dashboard`) and search for **Peer Link**.
- **Manage exports, consumer filters, and connection settings:** Open **Settings -> Devices & Services -> Peer Link** and click **Configure** on any peer entry to:
  - Edit connection settings, entity prefix, or rotate the shared secret
  - Add or remove exported local entities (with allowlisted attributes, services, and numeric bounds)
  - Configure consumer import glob filters (`include`, `exclude`, `allowed_modes`)
- **View imported entities:** Each connected peer creates a native device **Peer Link: `<peer_id>`** under **Settings -> Devices & Services -> Peer Link -> Devices**.

## Quick Start

### Generate a 256-bit Shared Secret
```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

### Option 1: UI Configuration
1. **Server instance (Instance A):**
   - Go to **Settings -> Devices & Services -> Add Integration -> Peer Link**.
   - Set `peer_id` (e.g., `instance_b`), `role: server`, and copy the generated 256-bit secret.
   - Open **Configure** on the entry to add exported entities and optional consumer import filters.
2. **Client instance (Instance B):**
   - Add **Peer Link** with `peer_id` (e.g., `instance_a`), `role: client`, `client_id: instance_b` (the ID Instance A expects in `X-Peer-Id`), `url: wss://instance-a.example.com/api/peer_link/ws`, and the same shared secret.
   - Open **Configure** to define what Instance B exports back to Instance A and any import filters.

### Option 2: YAML Configuration
See complete two-instance examples in:
- [examples/instance_a_server.yaml](examples/instance_a_server.yaml)
- [examples/instance_b_client.yaml](examples/instance_b_client.yaml)

After editing YAML, run the `peer_link.reload` action from Developer Tools -> Actions (no restart required).

## Domain Mapping

| Source Domain | Share Mode | Consumer Platform |
|---|---|---|
| `sensor` | `read_only` | `sensor` |
| `binary_sensor`, `switch`, `light`, `lock`, `cover` | `read_only` | `binary_sensor` |
| `alarm_control_panel`, `climate`, other domains | `read_only` | `sensor` |
| `script`, `automation` | `execute` | `button` |
| `switch`, `light`, `climate`, `cover`, `lock`, `alarm_control_panel` | `read_write` | Matching native domain |

## Development & Testing

Tests run standalone without Home Assistant installed (using lightweight stubs + live `aiohttp` WebSocket server/client loops):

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
