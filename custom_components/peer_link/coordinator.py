"""In-memory state cache, exporter, and fail-safe availability coordinator."""
from __future__ import annotations

import asyncio
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
import logging
from typing import Any
import uuid

from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event

from .const import (
    MAX_PENDING_OUTBOUND_CALLS,
    MSG_CALL_RESULT,
    MSG_CALL_SERVICE,
    MSG_HELLO,
    MSG_PING,
    MSG_PONG,
    MSG_SNAPSHOT,
    MSG_STATE_CHANGED,
    SERVICE_CALL_TIMEOUT_SECONDS,
)
from .policy import ExportPolicy, PeerConfig, PolicyViolationError
from .protocol import (
    build_call_result,
    build_call_service,
    build_hello,
    build_pong,
    build_snapshot,
    build_state_changed,
    encode_message,
)

_LOGGER = logging.getLogger(__name__)

MAX_CONCURRENT_INCOMING_CALLS = 16


@dataclass
class RemoteEntityDescriptor:
    """Metadata for a single entity imported from the remote peer."""

    entity_id: str
    source_domain: str
    target_platform: str
    mode: str
    name: str
    device_class: str | None = None
    unit_of_measurement: str | None = None
    state_class: str | None = None
    icon: str | None = None
    allowed_services: dict[str, list[str]] = field(default_factory=dict)
    bounds: dict[str, dict[str, float]] = field(default_factory=dict)
    capabilities: dict[str, Any] = field(default_factory=dict)
    present_in_manifest: bool = True

    @classmethod
    def from_manifest_dict(cls, raw: Mapping[str, Any]) -> RemoteEntityDescriptor:
        return cls(
            entity_id=raw["entity_id"],
            source_domain=raw["source_domain"],
            target_platform=raw["target_platform"],
            mode=raw["mode"],
            name=raw["name"],
            device_class=raw.get("device_class"),
            unit_of_measurement=raw.get("unit_of_measurement"),
            state_class=raw.get("state_class"),
            icon=raw.get("icon"),
            allowed_services=dict(raw.get("allowed_services", {})),
            bounds=dict(raw.get("bounds", {})),
            capabilities=dict(raw.get("capabilities", {})),
            present_in_manifest=True,
        )


@dataclass
class RemoteEntityState:
    """Latest cached state and filtered attributes for a remote entity."""

    state: str | None = None
    attributes: dict[str, Any] = field(default_factory=dict)


class PeerLinkCoordinator:
    """Symmetric coordinator managing export & import state for one peer."""

    def __init__(
        self,
        hass: HomeAssistant,
        config: PeerConfig,
        *,
        call_timeout: float = SERVICE_CALL_TIMEOUT_SECONDS,
    ) -> None:
        self.hass = hass
        self.config = config
        self._call_timeout = call_timeout

        self._export_policy: ExportPolicy = config.export_policy
        self._rejected_loop_entities: list[str] = []

        self._ws: Any | None = None
        self._send_lock = asyncio.Lock()
        self._connected: bool = False
        self._remote_peer_id: str | None = None
        self._last_error: str | None = None

        self._remote_offered: dict[str, RemoteEntityDescriptor] = {}
        self._remote_descriptors: dict[str, RemoteEntityDescriptor] = {}
        self._remote_states: dict[str, RemoteEntityState] = {}
        self._created_entities: set[str] = set()

        self._platform_callbacks: dict[
            str, Callable[[list[RemoteEntityDescriptor]], None]
        ] = {}
        self._entity_listeners: dict[str, set[Callable[[], None]]] = {}
        self._global_listeners: set[Callable[[], None]] = set()

        self._pending_calls: dict[str, asyncio.Future[tuple[bool, str | None]]] = {}
        self._incoming_call_tasks: set[asyncio.Task[None]] = set()
        self._send_tasks: set[asyncio.Task[None]] = set()
        self._incoming_call_semaphore = asyncio.Semaphore(MAX_CONCURRENT_INCOMING_CALLS)
        self._unsub_state_listener: Callable[[], None] | None = None

    @property
    def peer_id(self) -> str:
        return self.config.peer_id

    @property
    def entity_prefix(self) -> str:
        return self.config.entity_prefix

    @property
    def export_policy(self) -> ExportPolicy:
        return self._export_policy

    @property
    def rejected_loop_entities(self) -> list[str]:
        return list(self._rejected_loop_entities)

    @property
    def connected(self) -> bool:
        return self._connected

    @property
    def remote_peer_id(self) -> str | None:
        return self._remote_peer_id

    @property
    def last_error(self) -> str | None:
        return self._last_error

    def set_last_error(self, error: str | None) -> None:
        """Record the latest transport/handshake error for UI diagnostics."""
        if self._last_error != error:
            self._last_error = error
            self._notify_all()

    @property
    def offered_descriptors(self) -> list[RemoteEntityDescriptor]:
        """Return all descriptors offered by the remote peer (including filtered ones)."""
        return list(self._remote_offered.values())

    def is_entity_imported(self, remote_entity_id: str) -> bool:
        """Return True if a remote entity passed the consumer import filter."""
        desc = self._remote_descriptors.get(remote_entity_id)
        return desc is not None and desc.present_in_manifest

    def is_entity_available(self, remote_entity_id: str) -> bool:
        """Fail-safe availability: False whenever disconnected or removed from manifest."""
        if not self._connected:
            return False
        desc = self._remote_descriptors.get(remote_entity_id)
        if desc is None or not desc.present_in_manifest:
            return False
        state = self._remote_states.get(remote_entity_id)
        if state is not None and state.state == "unavailable":
            return False
        return True

    def get_descriptor(self, remote_entity_id: str) -> RemoteEntityDescriptor | None:
        return self._remote_descriptors.get(remote_entity_id)

    def get_state(self, remote_entity_id: str) -> RemoteEntityState:
        return self._remote_states.get(remote_entity_id, RemoteEntityState())

    def get_descriptors_for_platform(self, platform: str) -> list[RemoteEntityDescriptor]:
        return [
            desc
            for desc in self._remote_descriptors.values()
            if desc.target_platform == platform and desc.present_in_manifest
        ]

    @callback
    def register_platform_callback(
        self,
        platform: str,
        add_callback: Callable[[list[RemoteEntityDescriptor]], None],
    ) -> Callable[[], None]:
        """Register a platform callback for dynamic entity creation on `hello`."""
        self._platform_callbacks[platform] = add_callback
        # Immediately emit any already-known descriptors for this platform
        pending = [
            desc
            for desc in self._remote_descriptors.values()
            if desc.target_platform == platform
            and desc.present_in_manifest
            and desc.entity_id not in self._created_entities
        ]
        if pending:
            for desc in pending:
                self._created_entities.add(desc.entity_id)
            add_callback(pending)

        def _unsub() -> None:
            if self._platform_callbacks.get(platform) is add_callback:
                del self._platform_callbacks[platform]

        return _unsub

    @callback
    def add_entity_listener(
        self, remote_entity_id: str, listener: Callable[[], None]
    ) -> Callable[[], None]:
        """Subscribe a single remote entity to state/availability updates."""
        listeners = self._entity_listeners.setdefault(remote_entity_id, set())
        listeners.add(listener)

        def _unsub() -> None:
            listeners.discard(listener)
            if not listeners:
                self._entity_listeners.pop(remote_entity_id, None)

        return _unsub

    @callback
    def add_global_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Subscribe to peer-level connection/manifest changes."""
        self._global_listeners.add(listener)

        def _unsub() -> None:
            self._global_listeners.discard(listener)

        return _unsub

    def _notify_entity(self, remote_entity_id: str) -> None:
        for listener in list(self._entity_listeners.get(remote_entity_id, ())):
            listener()

    def _notify_all(self) -> None:
        for listeners in list(self._entity_listeners.values()):
            for listener in list(listeners):
                listener()
        for listener in list(self._global_listeners):
            listener()

    async def async_start(self) -> None:
        """Apply anti-loop protection and subscribe strictly to exported entity IDs."""
        registry = er.async_get(self.hass)
        safe_policy, rejected = self.config.export_policy.filter_anti_loop(registry)
        self._export_policy = safe_policy
        self._rejected_loop_entities = rejected
        if rejected:
            _LOGGER.error(
                "Anti-loop protection blocked re-exporting peer_link entities for peer %s: %s",
                self.peer_id,
                ", ".join(rejected),
            )

        exported_ids = self._export_policy.entity_ids
        if exported_ids:
            self._unsub_state_listener = async_track_state_change_event(
                self.hass, exported_ids, self._handle_local_state_change
            )

    async def async_stop(self) -> None:
        """Stop listeners, close transport, fail pending calls, and mark unavailable."""
        if self._unsub_state_listener is not None:
            self._unsub_state_listener()
            self._unsub_state_listener = None

        all_tasks = list(self._incoming_call_tasks) + list(self._send_tasks)
        for task in all_tasks:
            task.cancel()
        if all_tasks:
            await asyncio.gather(*all_tasks, return_exceptions=True)
        self._incoming_call_tasks.clear()
        self._send_tasks.clear()

        ws = self._ws
        if ws is not None and not ws.closed:
            await ws.close()
        await self.async_detach_transport(ws)

    async def async_attach_transport(self, ws: Any) -> None:
        """Bind a live WebSocket to this coordinator and send hello + snapshot."""
        old_ws = self._ws
        self._ws = ws
        self._connected = False
        self._last_error = None
        if old_ws is not None and old_ws is not ws and not old_ws.closed:
            _LOGGER.info(
                "Replacing existing WebSocket connection for peer %s", self.peer_id
            )
            await old_ws.close()

        await self._async_send_hello_and_snapshot()

    async def async_detach_transport(self, ws: Any | None) -> None:
        """Detach a closed WebSocket and immediately mark all remote entities unavailable."""
        if ws is not None and self._ws is not None and ws is not self._ws:
            # A newer socket has already replaced this old socket.
            return
        self._ws = None
        self._connected = False

        # Fail all in-flight outbound service calls immediately.
        for req_id, fut in list(self._pending_calls.items()):
            if not fut.done():
                fut.set_exception(
                    HomeAssistantError(f"Peer {self.peer_id} disconnected")
                )
            self._pending_calls.pop(req_id, None)

        self._notify_all()

    async def _async_send(self, message: Mapping[str, Any]) -> None:
        ws = self._ws
        if ws is None or ws.closed:
            return
        encoded = encode_message(message)
        async with self._send_lock:
            if self._ws is ws and not ws.closed:
                await ws.send_str(encoded)

    async def _async_send_hello_and_snapshot(self) -> None:
        manifest_entities: list[dict[str, Any]] = []
        snapshot_states: dict[str, dict[str, Any]] = {}

        for entity_id in self._export_policy.entity_ids:
            state_obj = self.hass.states.get(entity_id)
            manifest_entities.append(
                self._export_policy.build_manifest_item(entity_id, state_obj)
            )
            if state_obj is not None:
                snapshot_states[entity_id] = {
                    "state": state_obj.state,
                    "attributes": self._export_policy.filter_state_attributes(
                        entity_id, state_obj.attributes
                    ),
                }
            else:
                snapshot_states[entity_id] = {"state": None, "attributes": {}}

        await self._async_send(
            build_hello(self.config.client_id, manifest_entities)
        )
        await self._async_send(build_snapshot(snapshot_states))

    @callback
    def _handle_local_state_change(self, event: Event) -> None:
        """Forward a strictly allowlisted local entity state change to the peer."""
        if self._ws is None or self._ws.closed:
            return
        entity_id = event.data.get("entity_id")
        if not entity_id or self._export_policy.get(entity_id) is None:
            return
        new_state = event.data.get("new_state")
        if new_state is None:
            state_val = None
            attrs: dict[str, Any] = {}
        else:
            state_val = new_state.state
            attrs = self._export_policy.filter_state_attributes(
                entity_id, new_state.attributes
            )
        task = asyncio.create_task(
            self._async_send(build_state_changed(entity_id, state_val, attrs))
        )
        self._send_tasks.add(task)
        task.add_done_callback(self._send_tasks.discard)

    async def async_handle_message(self, message: dict[str, Any]) -> None:
        """Dispatch a validated incoming protocol message."""
        msg_type = message["type"]

        if msg_type == MSG_HELLO:
            self._handle_hello(message)
        elif msg_type == MSG_SNAPSHOT:
            self._handle_snapshot(message)
        elif msg_type == MSG_STATE_CHANGED:
            self._handle_state_changed(message)
        elif msg_type == MSG_CALL_SERVICE:
            task = asyncio.create_task(self._async_handle_call_service(message))
            self._incoming_call_tasks.add(task)
            task.add_done_callback(self._incoming_call_tasks.discard)
        elif msg_type == MSG_CALL_RESULT:
            self._handle_call_result(message)
        elif msg_type == MSG_PING:
            await self._async_send(build_pong())
        elif msg_type == MSG_PONG:
            return

    def _handle_hello(self, message: dict[str, Any]) -> None:
        self._remote_peer_id = message["peer_id"]
        seen_ids: set[str] = set()
        offered: dict[str, RemoteEntityDescriptor] = {}
        new_by_platform: dict[str, list[RemoteEntityDescriptor]] = {}

        for raw_item in message["entities"]:
            entity_id = raw_item["entity_id"]
            mode = raw_item["mode"]
            desc = RemoteEntityDescriptor.from_manifest_dict(raw_item)
            offered[entity_id] = desc
            if not self.config.import_policy.allows(entity_id, mode):
                continue
            seen_ids.add(entity_id)
            self._remote_descriptors[entity_id] = desc
            if entity_id not in self._created_entities:
                new_by_platform.setdefault(desc.target_platform, []).append(desc)

        self._remote_offered = offered

        # Mark previously imported entities that disappeared from the manifest as unavailable
        for entity_id, existing in self._remote_descriptors.items():
            if entity_id not in seen_ids:
                existing.present_in_manifest = False

        # Trigger dynamic entity registration for newly discovered items
        for platform, items in new_by_platform.items():
            cb = self._platform_callbacks.get(platform)
            if cb is not None:
                for item in items:
                    self._created_entities.add(item.entity_id)
                cb(items)

        self._notify_all()

    def _handle_snapshot(self, message: dict[str, Any]) -> None:
        for entity_id, entry in message["states"].items():
            if entity_id not in self._remote_descriptors:
                continue
            self._remote_states[entity_id] = RemoteEntityState(
                state=entry["state"],
                attributes=dict(entry["attributes"]),
            )
        self._connected = True
        self._notify_all()

    def _handle_state_changed(self, message: dict[str, Any]) -> None:
        entity_id = message["entity_id"]
        if entity_id not in self._remote_descriptors:
            return
        self._remote_states[entity_id] = RemoteEntityState(
            state=message["state"],
            attributes=dict(message["attributes"]),
        )
        self._notify_entity(entity_id)

    async def _async_handle_call_service(self, message: dict[str, Any]) -> None:
        req_id = message["req_id"]
        entity_id = message["entity_id"]
        service = message["service"]
        data = message["data"]

        try:
            validated = self._export_policy.validate_service_call(
                entity_id, service, data
            )
        except PolicyViolationError as err:
            _LOGGER.warning(
                "Peer %s service call denied (%s.%s on %s): %s",
                self.peer_id,
                entity_id,
                service,
                entity_id,
                err,
            )
            await self._async_send(build_call_result(req_id, ok=False, error=str(err)))
            return

        async with self._incoming_call_semaphore:
            try:
                await self.hass.services.async_call(
                    validated.domain,
                    validated.service,
                    validated.data,
                    blocking=True,
                )
            except Exception as err:
                _LOGGER.warning(
                    "Local service execution failed for peer %s (%s.%s): %s",
                    self.peer_id,
                    validated.domain,
                    validated.service,
                    err,
                )
                await self._async_send(
                    build_call_result(
                        req_id, ok=False, error="Local service execution failed"
                    )
                )
                return

        await self._async_send(build_call_result(req_id, ok=True, error=None))

    def _handle_call_result(self, message: dict[str, Any]) -> None:
        req_id = message["req_id"]
        fut = self._pending_calls.pop(req_id, None)
        if fut is not None and not fut.done():
            fut.set_result((message["ok"], message["error"]))

    async def async_call_remote_service(
        self,
        remote_entity_id: str,
        service: str,
        data: Mapping[str, Any] | None = None,
    ) -> None:
        """Send a service call to the remote peer and await its policy/execution result."""
        if not self._connected or self._ws is None or self._ws.closed:
            raise HomeAssistantError(
                f"Cannot call {service} on {remote_entity_id}: peer {self.peer_id} is unavailable"
            )
        if len(self._pending_calls) >= MAX_PENDING_OUTBOUND_CALLS:
            raise HomeAssistantError(
                f"Too many in-flight service calls to peer {self.peer_id}"
            )

        req_id = uuid.uuid4().hex
        loop = asyncio.get_running_loop()
        fut: asyncio.Future[tuple[bool, str | None]] = loop.create_future()
        self._pending_calls[req_id] = fut

        try:
            await self._async_send(
                build_call_service(req_id, remote_entity_id, service, data)
            )
            ok, error = await asyncio.wait_for(fut, timeout=self._call_timeout)
        except TimeoutError as err:
            self._pending_calls.pop(req_id, None)
            raise HomeAssistantError(
                f"Timed out waiting for peer {self.peer_id} to execute {service} on {remote_entity_id}"
            ) from err
        except Exception:
            self._pending_calls.pop(req_id, None)
            raise

        if not ok:
            raise HomeAssistantError(
                f"Peer {self.peer_id} rejected {service} on {remote_entity_id}: {error}"
            )
