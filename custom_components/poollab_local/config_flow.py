"""Config Flow for PoolLab 1.0 Local BLE integration."""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.components.bluetooth import (
    BluetoothServiceInfoBleak,
    async_discovered_service_info,
)
from homeassistant.data_entry_flow import FlowResult

from .const import (
    AVAILABLE_PARAMS,
    CONF_ADDRESS,
    CONF_ENABLED_PARAMS,
    CONF_NAME,
    DEFAULT_PARAMS,
    DOMAIN,
    POOLLAB_SERVICE_UUID,
)
from .poollab_ble import scan_for_poollabs

_LOGGER = logging.getLogger(__name__)


class PoolLabConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle config flow for PoolLab 1.0 Local BLE."""

    VERSION = 1

    def __init__(self) -> None:
        self._discovered_devices: dict[str, str] = {}
        self._selected_address: str | None = None

    @staticmethod
    @config_entries.callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry) -> PoolLabOptionsFlow:
        """Return the options flow."""
        return PoolLabOptionsFlow(config_entry)

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}

        already_discovered = {
            info.address: info.name or f"PoolLab ({info.address})"
            for info in async_discovered_service_info(self.hass, connectable=True)
            if POOLLAB_SERVICE_UUID.lower() in [u.lower() for u in info.service_uuids]
        }

        if not already_discovered and user_input is None:
            devices = await scan_for_poollabs(timeout=10.0)
            self._discovered_devices = {
                d.address: d.name or f"PoolLab ({d.address})"
                for d in devices
            }
        else:
            self._discovered_devices = already_discovered

        if user_input is not None:
            address = user_input.get(CONF_ADDRESS, "").strip().upper()
            if not _is_valid_mac(address):
                errors[CONF_ADDRESS] = "invalid_mac"
            else:
                await self.async_set_unique_id(address)
                self._abort_if_unique_id_configured()
                name = self._discovered_devices.get(address, f"PoolLab {address}")
                return self.async_create_entry(
                    title=name,
                    data={CONF_ADDRESS: address, CONF_NAME: name},
                )

        if self._discovered_devices:
            device_options = {
                addr: f"{name} — {addr}"
                for addr, name in self._discovered_devices.items()
            }
            schema = vol.Schema({
                vol.Required(CONF_ADDRESS): vol.In(device_options),
            })
        else:
            schema = vol.Schema({
                vol.Required(CONF_ADDRESS, description={"suggested_value": "AA:BB:CC:DD:EE:FF"}): str,
            })

        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
        )

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> FlowResult:
        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()
        self._selected_address = discovery_info.address
        self.context["title_placeholders"] = {
            "name": discovery_info.name or f"PoolLab ({discovery_info.address})"
        }
        return await self.async_step_bluetooth_confirm()

    async def async_step_bluetooth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if user_input is not None:
            return self.async_create_entry(
                title=f"PoolLab ({self._selected_address})",
                data={
                    CONF_ADDRESS: self._selected_address,
                    CONF_NAME: f"PoolLab ({self._selected_address})",
                },
            )
        return self.async_show_form(
            step_id="bluetooth_confirm",
            description_placeholders={"address": self._selected_address},
        )


class PoolLabOptionsFlow(config_entries.OptionsFlow):
    """Options flow to select which parameters create sensors."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if user_input is not None:
            enabled = [k for k in AVAILABLE_PARAMS if user_input.get(k, False)]
            if not enabled:
                enabled = list(DEFAULT_PARAMS)
            return self.async_create_entry(
                title="", data={CONF_ENABLED_PARAMS: enabled}
            )

        current = self._config_entry.options.get(CONF_ENABLED_PARAMS, DEFAULT_PARAMS)

        schema = vol.Schema({
            vol.Optional(key, default=(key in current)): bool
            for key in AVAILABLE_PARAMS
        })

        return self.async_show_form(step_id="init", data_schema=schema)


def _is_valid_mac(address: str) -> bool:
    parts = address.split(":")
    if len(parts) != 6:
        return False
    try:
        return all(0 <= int(p, 16) <= 255 and len(p) == 2 for p in parts)
    except ValueError:
        return False
