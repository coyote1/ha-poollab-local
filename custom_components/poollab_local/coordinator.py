"""DataUpdateCoordinator for PoolLab 1.0 Local BLE integration."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from homeassistant.components.persistent_notification import async_create
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN, PARAM_TYPES
from .poollab_ble import PoolLabBLEClient, PoolLabMeasurement

_LOGGER = logging.getLogger(__name__)

SCAN_INTERVAL = timedelta(hours=24)
STORAGE_VERSION = 1


def _measurements_to_dict(data: dict) -> dict:
    result = {}
    for key, value in data.items():
        if key.startswith("__"):
            result[key] = value.isoformat() if isinstance(value, datetime) else value
        elif isinstance(value, PoolLabMeasurement):
            result[key] = {
                "id": value.id, "type_id": value.type_id, "status": value.status,
                "timestamp": value.timestamp.isoformat(),
                "value": value.value, "unit": value.unit,
            }
    return result


def _dict_to_measurements(data: dict) -> dict:
    result = {}
    for key, value in data.items():
        if key.startswith("__"):
            if key == "__last_updated__" and isinstance(value, str):
                try:
                    result[key] = datetime.fromisoformat(value)
                except ValueError:
                    result[key] = None
            else:
                result[key] = value
        elif isinstance(value, dict):
            try:
                result[key] = PoolLabMeasurement(
                    id=value["id"], type_id=value["type_id"], status=value["status"],
                    timestamp=datetime.fromisoformat(value["timestamp"]),
                    value=value["value"], unit=value["unit"],
                )
            except (KeyError, ValueError) as exc:
                _LOGGER.warning("Could not restore measurement %s: %s", key, exc)
    return result


class PoolLabCoordinator(DataUpdateCoordinator[dict]):
    """Fetches measurements from PoolLab via BLE in a single connection."""

    def __init__(self, hass: HomeAssistant, address: str, name: str) -> None:
        self._ble_client = PoolLabBLEClient(address)
        self._address = address
        self._store = Store(hass, STORAGE_VERSION, f"{DOMAIN}_{address.replace(':', '_')}")
        super().__init__(hass, _LOGGER, name=f"{DOMAIN}_{address}", update_interval=SCAN_INTERVAL)

    async def async_load_stored_data(self) -> None:
        stored = await self._store.async_load()
        if stored:
            _LOGGER.debug("Restoring persisted PoolLab data from storage")
            self.async_set_updated_data(_dict_to_measurements(stored))

    async def _async_update_data(self) -> dict:
        _LOGGER.debug("Fetching measurements from PoolLab %s", self._address)

        # Single connection: fetch info + measurements together
        info, measurements = await self._ble_client.fetch_all(self._address)

        if info is None:
            if self.data:
                _LOGGER.debug("PoolLab offline, keeping last known values")
                return self.data
            _LOGGER.debug("PoolLab offline and no stored data available")
            raise UpdateFailed(
                f"Konnte keine Verbindung zum PoolLab {self._address} aufbauen. "
                "Stelle sicher, dass BT am Gerät aktiv ist."
            )

        result: dict = {
            "__battery__":      info.battery_level,
            "__fw_version__":   info.fw_version,
            "__result_count__": info.result_count,
            "__last_updated__": datetime.now(timezone.utc),
        }

        seen_types: set[int] = set()
        for meas in measurements:
            if meas.type_id not in seen_types:
                seen_types.add(meas.type_id)
                result[meas.type_name] = meas

        await self._store.async_save(_measurements_to_dict(result))

        # Notification
        lines = []
        for key, value in result.items():
            if key.startswith("__"):
                continue
            if isinstance(value, PoolLabMeasurement) and value.value is not None:
                friendly = PARAM_TYPES.get(value.type_id, {}).get("friendly", key)
                unit = value.unit or ""
                lines.append(f"**{friendly}:** {round(value.value, 2)} {unit}".strip())

        if lines:
            now = datetime.now(timezone.utc).strftime("%H:%M")
            async_create(
                self.hass,
                message="\n".join(lines) + f"\n\n🔋 Batterie: {info.battery_level}%",
                title=f"PoolLab — Neue Messwerte ({now} UTC)",
                notification_id="poollab_local_update",
            )

        _LOGGER.debug("PoolLab update complete: %d parameter(s), battery=%d%%",
                      len(seen_types), info.battery_level)
        return result
