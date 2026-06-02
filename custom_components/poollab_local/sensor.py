"""Sensor platform for PoolLab 1.0 Local BLE integration."""
from __future__ import annotations

import logging
from datetime import datetime

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    AVAILABLE_PARAMS,
    CONF_ADDRESS,
    CONF_ENABLED_PARAMS,
    CONF_NAME,
    DEFAULT_PARAMS,
    DOMAIN,
    PARAM_TYPES,
    STATUS_OK,
)
from .coordinator import PoolLabCoordinator
from .poollab_ble import PoolLabMeasurement

_LOGGER = logging.getLogger(__name__)

# Sensor definitions for known parameters
# (param_name, friendly_name, device_class, icon, unit_ppm, unit_mgl)
SENSOR_DEFINITIONS = {
    "ph":               ("pH-Wert",               None, "mdi:ph",            None,  None),
    "ph_liq":           ("pH-Wert (flüssig)",      None, "mdi:ph",            None,  None),
    "free_chlorine":    ("Chlor (frei)",            None, "mdi:water-check",   "ppm", "mg/L"),
    "free_chlorine_liq":("Chlor frei (flüssig)",   None, "mdi:water-check",   "ppm", "mg/L"),
    "total_chlorine":   ("Gesamtchlor",             None, "mdi:water",         "ppm", "mg/L"),
    "total_chlorine_liq":("Gesamtchlor (flüssig)", None, "mdi:water",         "ppm", "mg/L"),
    "bound_chlorine":   ("Gebundenes Chlor",        None, "mdi:water-minus",   "ppm", "mg/L"),
    "total_alkalinity": ("Alkalinität",             None, "mdi:beaker",        "ppm", "mg/L"),
    "cyanuric_acid":    ("Cyanursäure",             None, "mdi:molecule",      "ppm", "mg/L"),
    "calcium_hardness": ("Kalziumhärte",            None, "mdi:water-percent", "ppm", "mg/L"),
    "total_hardness":   ("Gesamthärte",             None, "mdi:water-percent", "ppm", "mg/L"),
    "total_hardness_hr":("Gesamthärte HR",          None, "mdi:water-percent", "ppm", "mg/L"),
    "bromine":          ("Brom",                    None, "mdi:water",         "ppm", "mg/L"),
    "active_oxygen":    ("Aktivsauerstoff (MPS)",   None, "mdi:atom",          "ppm", "mg/L"),
    "hydrogen_peroxide":("Wasserstoffperoxid",      None, "mdi:water",         "ppm", "mg/L"),
    "urea":             ("Harnstoff",               None, "mdi:molecule",      "ppm", "mg/L"),
    "phmb":             ("PHMB",                    None, "mdi:molecule",      "ppm", "mg/L"),
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up PoolLab sensors from a config entry."""
    coordinator: PoolLabCoordinator = hass.data[DOMAIN][entry.entry_id]
    address = entry.data[CONF_ADDRESS]
    name = entry.data.get(CONF_NAME, f"PoolLab {address}")

    device_info = DeviceInfo(
        identifiers={(DOMAIN, address)},
        name=name,
        manufacturer="Water-i.d. GmbH",
        model="PoolLab 1.0",
        sw_version=str(coordinator.data.get("__fw_version__", "")) if coordinator.data else None,
    )

    entities: list[SensorEntity] = []

    # Battery sensor
    entities.append(PoolLabBatterySensor(coordinator, entry, device_info, address))

    # Last updated sensor
    entities.append(PoolLabLastUpdatedSensor(coordinator, entry, device_info, address))

    # Result count sensor
    entities.append(PoolLabResultCountSensor(coordinator, entry, device_info, address))

    # Only create sensors for parameters selected in Options
    raw = entry.options.get(CONF_ENABLED_PARAMS, DEFAULT_PARAMS)
    # Support both list format and bool-dict format
    if isinstance(raw, list):
        enabled = raw
    else:
        enabled = [k for k, v in raw.items() if v]
    if not enabled:
        enabled = DEFAULT_PARAMS

    # One sensor per enabled parameter
    for param_name, (friendly, device_class, icon, unit_ppm, unit_mgl) in SENSOR_DEFINITIONS.items():
        if param_name not in enabled:
            continue
        entities.append(
            PoolLabMeasurementSensor(
                coordinator=coordinator,
                entry=entry,
                device_info=device_info,
                address=address,
                param_name=param_name,
                friendly_name=friendly,
                device_class=device_class,
                icon=icon,
                unit_ppm=unit_ppm,
                unit_mgl=unit_mgl,
            )
        )

    async_add_entities(entities)


class PoolLabMeasurementSensor(CoordinatorEntity[PoolLabCoordinator], SensorEntity):
    """Sensor for a single PoolLab measurement parameter."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: PoolLabCoordinator,
        entry: ConfigEntry,
        device_info: DeviceInfo,
        address: str,
        param_name: str,
        friendly_name: str,
        device_class: SensorDeviceClass | None,
        icon: str,
        unit_ppm: str | None,
        unit_mgl: str | None,
    ) -> None:
        super().__init__(coordinator)
        self._param_name = param_name
        self._unit_ppm = unit_ppm
        self._unit_mgl = unit_mgl

        self._attr_unique_id = f"{address}_{param_name}"
        self._attr_name = friendly_name
        self._attr_device_class = device_class
        self._attr_icon = icon
        self._attr_device_info = device_info

    @property
    def native_value(self) -> float | None:
        if not self.coordinator.data:
            return None
        meas: PoolLabMeasurement | None = self.coordinator.data.get(self._param_name)
        if meas is None:
            return None
        if meas.is_overrange or meas.is_underrange:
            return None
        return round(meas.value, 2) if meas.value is not None else None

    @property
    def extra_state_attributes(self) -> dict:
        if not self.coordinator.data:
            return {}
        meas: PoolLabMeasurement | None = self.coordinator.data.get(self._param_name)
        if meas is None:
            return {}
        attrs = {
            "timestamp": meas.timestamp.isoformat() if meas.timestamp != datetime.min else None,
            "measurement_id": meas.id,
        }
        if meas.is_overrange:
            attrs["status"] = "overrange"
        elif meas.is_underrange:
            attrs["status"] = "underrange"
        else:
            attrs["status"] = "ok"
        return attrs

    @property
    def native_unit_of_measurement(self) -> str | None:
        if not self.coordinator.data:
            return self._unit_ppm
        meas: PoolLabMeasurement | None = self.coordinator.data.get(self._param_name)
        if meas and meas.unit == "mg/L":
            return self._unit_mgl
        return self._unit_ppm

    @property
    def available(self) -> bool:
        return self.coordinator.data is not None and self._param_name in self.coordinator.data


class PoolLabBatterySensor(CoordinatorEntity[PoolLabCoordinator], SensorEntity):
    """Battery level sensor."""

    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "%"
    _attr_has_entity_name = True
    _attr_name = "Batterie"

    def __init__(self, coordinator, entry, device_info, address):
        super().__init__(coordinator)
        self._attr_unique_id = f"{address}_battery"
        self._attr_device_info = device_info

    @property
    def native_value(self) -> int | None:
        if not self.coordinator.data:
            return None
        return self.coordinator.data.get("__battery__")


class PoolLabLastUpdatedSensor(CoordinatorEntity[PoolLabCoordinator], SensorEntity):
    """Timestamp of last successful data fetch."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_has_entity_name = True
    _attr_name = "Letzte Aktualisierung"
    _attr_icon = "mdi:clock-check"

    def __init__(self, coordinator, entry, device_info, address):
        super().__init__(coordinator)
        self._attr_unique_id = f"{address}_last_updated"
        self._attr_device_info = device_info

    @property
    def native_value(self):
        if not self.coordinator.data:
            return None
        return self.coordinator.data.get("__last_updated__")


class PoolLabResultCountSensor(CoordinatorEntity[PoolLabCoordinator], SensorEntity):
    """Number of stored measurement results on the device."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_has_entity_name = True
    _attr_name = "Gespeicherte Messungen"
    _attr_icon = "mdi:counter"
    _attr_entity_registry_enabled_default = False  # Hidden by default

    def __init__(self, coordinator, entry, device_info, address):
        super().__init__(coordinator)
        self._attr_unique_id = f"{address}_result_count"
        self._attr_device_info = device_info

    @property
    def native_value(self) -> int | None:
        if not self.coordinator.data:
            return None
        return self.coordinator.data.get("__result_count__")
