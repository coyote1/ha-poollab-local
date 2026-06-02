"""PoolLab 1.0 Local BLE integration."""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import CONF_ADDRESS, DOMAIN
from .coordinator import PoolLabCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.SENSOR, Platform.BUTTON]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up PoolLab Local BLE from a config entry."""
    address = entry.data[CONF_ADDRESS]

    coordinator = PoolLabCoordinator(hass, address, entry.title)

    # Load last known values from storage first — sensors show these immediately
    # even if the PoolLab is currently switched off.
    await coordinator.async_load_stored_data()

    # Schedule background refresh — silently skip if device is offline.
    hass.async_create_task(coordinator.async_refresh())

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)
    return unload_ok
