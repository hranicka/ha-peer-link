"""Read-write alarm_control_panel platform for Peer Link."""
from __future__ import annotations

from homeassistant.components.alarm_control_panel import (
    AlarmControlPanelEntity,
    AlarmControlPanelEntityFeature,
    AlarmControlPanelState,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import PeerLinkCoordinator, RemoteEntityDescriptor
from .entity import PeerLinkEntity, setup_platform_entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    setup_platform_entities(
        hass,
        entry,
        async_add_entities,
        "alarm_control_panel",
        PeerLinkAlarmControlPanel,
    )


class PeerLinkAlarmControlPanel(PeerLinkEntity, AlarmControlPanelEntity):
    """Native read-write alarm panel exposing only allowed arm/disarm actions."""

    def __init__(
        self,
        coordinator: PeerLinkCoordinator,
        descriptor: RemoteEntityDescriptor,
    ) -> None:
        super().__init__(coordinator, descriptor)

    @property
    def supported_features(self) -> AlarmControlPanelEntityFeature:
        allowed = self._descriptor.allowed_services
        features = AlarmControlPanelEntityFeature(0)
        if "alarm_arm_home" in allowed:
            features |= AlarmControlPanelEntityFeature.ARM_HOME
        if "alarm_arm_away" in allowed:
            features |= AlarmControlPanelEntityFeature.ARM_AWAY
        if "alarm_arm_night" in allowed:
            features |= AlarmControlPanelEntityFeature.ARM_NIGHT
        if "alarm_arm_vacation" in allowed:
            features |= AlarmControlPanelEntityFeature.ARM_VACATION
        if "alarm_arm_custom_bypass" in allowed:
            features |= AlarmControlPanelEntityFeature.ARM_CUSTOM_BYPASS
        if "alarm_trigger" in allowed:
            features |= AlarmControlPanelEntityFeature.TRIGGER
        return features

    @property
    def code_arm_required(self) -> bool:
        return bool(self._descriptor.capabilities.get("code_arm_required", False))

    @property
    def alarm_state(self) -> AlarmControlPanelState | None:
        raw = self._remote_state.state
        if not raw:
            return None
        try:
            return AlarmControlPanelState(raw)
        except ValueError:
            return None

    async def _async_alarm_call(self, service: str, code: str | None) -> None:
        payload = self._filter_allowed_payload(
            service, {"code": code} if code is not None else {}
        )
        await self._coordinator.async_call_remote_service(
            self._remote_entity_id, service, payload
        )

    async def async_alarm_disarm(self, code: str | None = None) -> None:
        await self._async_alarm_call("alarm_disarm", code)

    async def async_alarm_arm_home(self, code: str | None = None) -> None:
        await self._async_alarm_call("alarm_arm_home", code)

    async def async_alarm_arm_away(self, code: str | None = None) -> None:
        await self._async_alarm_call("alarm_arm_away", code)

    async def async_alarm_arm_night(self, code: str | None = None) -> None:
        await self._async_alarm_call("alarm_arm_night", code)

    async def async_alarm_arm_vacation(self, code: str | None = None) -> None:
        await self._async_alarm_call("alarm_arm_vacation", code)

    async def async_alarm_arm_custom_bypass(self, code: str | None = None) -> None:
        await self._async_alarm_call("alarm_arm_custom_bypass", code)

    async def async_alarm_trigger(self, code: str | None = None) -> None:
        await self._async_alarm_call("alarm_trigger", code)
