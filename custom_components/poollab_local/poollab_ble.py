"""
PoolLab 1.0 BLE client.
Single BLE connection fetches info + measurements together.
"""
from __future__ import annotations

import asyncio
import logging
import struct
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from bleak import BleakClient, BleakScanner
from bleak.backends.device import BLEDevice

from .const import (
    CHAR_CMD_MISO_UUID, CHAR_CMD_MOSI_UUID, CHAR_MISO_SIG_UUID,
    CMD_GET_INFO, CMD_GET_MEASURES, CMD_GET_UNIT,
    COMMAND_LENGTH, PARAM_TYPES, POOLLAB_SERVICE_UUID, PREAMBLE,
    STATUS_CALCULATED, STATUS_OK, STATUS_OVERRANGE, STATUS_UNDERRANGE,
    UNIT_MGL, UNIT_PPM,
)

_LOGGER = logging.getLogger(__name__)

SCAN_TIMEOUT    = 15.0
CONNECT_TIMEOUT = 20.0
RESPONSE_TIMEOUT = 15.0


@dataclass
class PoolLabMeasurement:
    id: int
    type_id: int
    status: int
    timestamp: datetime
    value: float | None
    unit: str | None

    @property
    def type_name(self) -> str:
        return PARAM_TYPES.get(self.type_id, {}).get("name", f"unknown_{self.type_id}")

    @property
    def friendly_name(self) -> str:
        return PARAM_TYPES.get(self.type_id, {}).get("friendly", f"Parameter {self.type_id}")

    @property
    def is_valid(self) -> bool:
        return self.status == STATUS_OK and self.value is not None

    @property
    def is_overrange(self) -> bool:
        return self.status == STATUS_OVERRANGE

    @property
    def is_underrange(self) -> bool:
        return self.status == STATUS_UNDERRANGE


@dataclass
class PoolLabInfo:
    oem_id: int
    fw_version: int
    result_count: int
    device_time: datetime
    battery_level: int


async def scan_for_poollabs(timeout: float = SCAN_TIMEOUT) -> list[BLEDevice]:
    """Scan for PoolLab 1.0 devices."""
    _LOGGER.debug("Scanning for PoolLab devices (timeout=%.1fs)...", timeout)
    found: list[BLEDevice] = []

    def detection_callback(device: BLEDevice, advertisement_data: Any) -> None:
        uuids = [u.lower() for u in (advertisement_data.service_uuids or [])]
        if POOLLAB_SERVICE_UUID.lower() in uuids and device not in found:
            _LOGGER.debug("Found PoolLab: %s (%s)", device.name, device.address)
            found.append(device)

    scanner = BleakScanner(detection_callback=detection_callback)
    await scanner.start()
    await asyncio.sleep(timeout)
    await scanner.stop()
    return found


class PoolLabBLEClient:
    """BLE client for PoolLab 1.0. All communication in a single connection."""

    def __init__(self, address: str) -> None:
        self._address = address
        self._notification_event: asyncio.Event = asyncio.Event()

    async def fetch_all(self, address: str) -> tuple[PoolLabInfo | None, list[PoolLabMeasurement]]:
        """
        Open a single BLE connection, fetch device info + all measurements, disconnect.
        Returns (info, measurements) or (None, []) if device is unreachable.
        """
        try:
            async with BleakClient(self._address, timeout=CONNECT_TIMEOUT) as client:
                _LOGGER.debug("Connected to PoolLab %s", self._address)

                # Fresh event for this session
                self._notification_event = asyncio.Event()
                await client.start_notify(CHAR_MISO_SIG_UUID, self._on_notification)
                await asyncio.sleep(0.3)

                # 1. Device info
                info = await self._cmd_get_info(client)
                if info is None:
                    _LOGGER.debug("GET_INFO returned no data")
                    return None, []

                _LOGGER.debug("PoolLab info: FW=%d results=%d battery=%d%%",
                              info.fw_version, info.result_count, info.battery_level)

                if info.result_count == 0:
                    return info, []

                # 2. Unit
                device_unit = await self._cmd_get_unit(client)

                # 3. Measurements — read first 4 batches (32 slots)
                measurements: list[PoolLabMeasurement] = []
                for batch_start in range(0, min(info.result_count, 32), 8):
                    batch = await self._cmd_get_measures(client, batch_start, device_unit)
                    measurements.extend(batch)
                    if len(batch) == 0:
                        break

                return info, sorted(measurements, key=lambda m: m.timestamp, reverse=True)

        except Exception as exc:
            _LOGGER.debug("PoolLab connection failed: %s", exc)
            return None, []

    # ── Notification ──────────────────────────────────────────────────────────

    def _on_notification(self, sender: Any, data: bytearray) -> None:
        _LOGGER.debug("MISO_SIG notification: %s", data.hex())
        self._notification_event.set()

    async def _wait_for_notification(self) -> bool:
        try:
            await asyncio.wait_for(self._notification_event.wait(), timeout=RESPONSE_TIMEOUT)
            return True
        except asyncio.TimeoutError:
            _LOGGER.warning("Timeout waiting for PoolLab response")
            return False

    # ── Commands ──────────────────────────────────────────────────────────────

    def _build_command(self, cmd_id: int, *extra_bytes: int) -> bytes:
        payload = bytes([PREAMBLE, cmd_id, 0x00] + list(extra_bytes))
        return payload.ljust(COMMAND_LENGTH, b'\x00')

    async def _send_command(self, client: BleakClient, cmd: bytes) -> bytes | None:
        # New event for each command
        self._notification_event = asyncio.Event()
        _LOGGER.debug("Sending command: %s", cmd.hex())
        await client.write_gatt_char(CHAR_CMD_MOSI_UUID, cmd, response=True)
        if not await self._wait_for_notification():
            return None
        response = await client.read_gatt_char(CHAR_CMD_MISO_UUID)
        _LOGGER.debug("MISO response (%d bytes): %s", len(response), bytes(response).hex())
        return bytes(response)

    async def _cmd_get_info(self, client: BleakClient) -> PoolLabInfo | None:
        response = await self._send_command(client, self._build_command(CMD_GET_INFO))
        if response is None or len(response) < 18:
            return None
        try:
            oem_id       = response[1]
            fw_version   = struct.unpack_from("<H", response, 2)[0]
            result_count = struct.unpack_from("<H", response, 4)[0]
            unix_time    = struct.unpack_from("<I", response, 6)[0]
            battery      = struct.unpack_from("<H", response, 16)[0]
            device_time  = datetime.fromtimestamp(unix_time) if unix_time > 0 else datetime.min
            return PoolLabInfo(oem_id=oem_id, fw_version=fw_version,
                               result_count=result_count, device_time=device_time,
                               battery_level=min(battery, 100))
        except struct.error as exc:
            _LOGGER.error("Failed to parse GET_INFO: %s", exc)
            return None

    async def _cmd_get_unit(self, client: BleakClient) -> int:
        response = await self._send_command(client, self._build_command(CMD_GET_UNIT))
        if response is None or len(response) < 2:
            return UNIT_PPM
        return response[1]

    async def _cmd_get_measures(
        self, client: BleakClient, start_index: int, device_unit: int
    ) -> list[PoolLabMeasurement]:
        cell     = start_index // 16
        selector = (start_index // 8) % 2
        cmd = self._build_command(CMD_GET_MEASURES, 0x00, cell, 0x00, selector)
        response = await self._send_command(client, cmd)

        if response is None or len(response) < 17:
            return []

        measurements: list[PoolLabMeasurement] = []
        unit_str = "mg/L" if device_unit == UNIT_MGL else "ppm"
        offset = 1

        while offset + 16 <= len(response):
            record = response[offset:offset + 16]
            offset += 16
            try:
                meas_id   = struct.unpack_from("<H", record, 0)[0]
                type_id   = record[2]
                status    = record[3]
                unix_time = struct.unpack_from("<I", record, 4)[0]
                raw_value = struct.unpack_from("<f", record, 8)[0]

                if type_id == 0:
                    continue

                timestamp  = datetime.fromtimestamp(unix_time) if unix_time > 0 else datetime.min
                param_info = PARAM_TYPES.get(type_id, {})
                has_unit   = param_info.get("unit_with") is not None
                value      = float(raw_value) if status in (STATUS_OK, STATUS_CALCULATED) else None
                meas_unit  = unit_str if has_unit else None

                measurements.append(PoolLabMeasurement(
                    id=meas_id, type_id=type_id, status=status,
                    timestamp=timestamp, value=value, unit=meas_unit,
                ))
                _LOGGER.debug("Measurement: type=%d (%s) value=%s %s",
                              type_id, param_info.get("name", "?"), value, meas_unit or "")
            except struct.error as exc:
                _LOGGER.warning("Parse error at offset %d: %s", offset - 16, exc)

        return measurements
