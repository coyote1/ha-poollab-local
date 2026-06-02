"""Button platform for PoolLab 1.0 Local BLE — manual refresh trigger."""
from __future__ import annotations

import logging

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_ADDRESS, CONF_NAME, DOMAIN
from .coordinator import PoolLabCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the PoolLab refresh button."""
    coordinator: PoolLabCoordinator = hass.data[DOMAIN][entry.entry_id]
    address = entry.data[CONF_ADDRESS]
    name = entry.data.get(CONF_NAME, f"PoolLab {address}")

    device_info = DeviceInfo(
        identifiers={(DOMAIN, address)},
        name=name,
        manufacturer="Water-i.d. GmbH",
        model="PoolLab 1.0",
    )

    async_add_entities([PoolLabRefreshButton(coordinator, entry, device_info, address)])


class PoolLabRefreshButton(ButtonEntity):
    """
    Button that triggers a BLE connection and fetches new measurements.

    Press this after doing a measurement on the PoolLab device and
    activating its Bluetooth mode.
    """

    _attr_has_entity_name = True
    _attr_name = "Daten abrufen"
    _attr_icon = "mdi:bluetooth-connect"

    def __init__(
        self,
        coordinator: PoolLabCoordinator,
        entry: ConfigEntry,
        device_info: DeviceInfo,
        address: str,
    ) -> None:
        self._coordinator = coordinator
        self._attr_unique_id = f"{address}_refresh"
        self._attr_device_info = device_info

    async def async_press(self) -> None:
        """Trigger BLE connection and data fetch."""
        _LOGGER.debug("PoolLab refresh button pressed")
        await self._coordinator.async_request_refresh()
