"""
scan_async.py

Example script for asynchronously scanning Bluetooth Low Energy (BLE) beacons
using the aioble library with MicroPython. This script detects and identifies
various beacon types (Eddystone UID/URL/TLM, iBeacon, AltBeacon, RuuviTag,
MikroTik, LinTech, SGWirelessCAPT) by parsing service and manufacturer data.

Detected beacons are printed with their MAC address, RSSI and parsed beacon
data. Malformed advertisements are skipped, so a single broken device does not
stop the scan. The scan restarts in rounds of _SCAN_DURATION_MS and runs until
it is stopped with a KeyboardInterrupt.

Dependencies:
  - aioble
  - asyncio
  - ubeacon.* beacon parsers

Usage:
  Run this script on a MicroPython device with BLE support.

Initialization:
  $ mpremote mip install aioble github:rroemhild/ubeacon
  $ mpremote cp examples/scan_async.py :main.py
"""

import aioble
import asyncio

from micropython import const

from ubeacon import Beacon
from ubeacon.ibeacon import IBeacon, IBEACON_COMPANY_ID
from ubeacon.lintech import LinTechBeacon, LINTECH_COMPANY_ID
from ubeacon.mikrotik import MikroTik, MIKROTIK_COMPANY_ID
from ubeacon.ruuvitag import RuuviTag, RUUVITAG_COMPANY_ID
from ubeacon.altbeacon import AltBeacon, ALTBEACON_DEVICE_TYPE
from ubeacon.eddystone import (
    EddystoneUID,
    EddystoneURL,
    EddystoneTLM,
    EDDYSTONE_FRAME_TYPE_UID,
    EDDYSTONE_FRAME_TYPE_URL,
    EDDYSTONE_FRAME_TYPE_TLM,
)
from ubeacon.eddystone.common import EDDYSTONE_SERVICE_UUID
from ubeacon.sgwireless import SGWirelessCAPT, SGWIRELESS_COMPANY_ID


# Scan in rounds instead of endlessly (duration 0): aioble keeps a result
# for every device seen during a scan, and devices with rotating random
# addresses (e.g. phones) would make that list grow without limit. Each new
# round starts with an empty list, so memory usage stays stable.
_SCAN_DURATION_MS = const(10000)

# Interval == window: listen continuously (100 % duty cycle) for the best
# detection rate. On ESP32 with active WiFi, BLE and WiFi share the radio;
# lower the duty cycle there (e.g. window 30 ms, interval 100 ms) to keep
# WiFi usable.
_SCAN_INTERVAL_US = const(30000)
_SCAN_WINDOW_US = const(30000)

# ADV data structure type for service data with 16-bit UUID
_ADV_TYPE_SERVICE_DATA = const(0x16)

# Eddystone frame type -> decoder class
_EDDYSTONE_FRAMES = {
    EDDYSTONE_FRAME_TYPE_UID: EddystoneUID,
    EDDYSTONE_FRAME_TYPE_URL: EddystoneURL,
    EDDYSTONE_FRAME_TYPE_TLM: EddystoneTLM,
}

# Company ID -> decoder class for manufacturer specific data
_MFG_BEACONS = {
    LINTECH_COMPANY_ID: LinTechBeacon,
    IBEACON_COMPANY_ID: IBeacon,
    RUUVITAG_COMPANY_ID: RuuviTag,
    MIKROTIK_COMPANY_ID: MikroTik,
    SGWIRELESS_COMPANY_ID: SGWirelessCAPT,
}


def decode_eddystone(adv_data):
    """Return an Eddystone beacon from the service data or None"""
    svc = Beacon.find_adv_type(adv_data, _ADV_TYPE_SERVICE_DATA)
    if svc is None or len(svc) < 3:
        return None
    if svc[0] | (svc[1] << 8) != EDDYSTONE_SERVICE_UUID:
        return None
    cls = _EDDYSTONE_FRAMES.get(svc[2])
    return cls(adv_data=adv_data) if cls else None


def decode_manufacturer(result):
    """Return a beacon from the manufacturer specific data or None"""
    for mfg_id, mfg_data in result.manufacturer():
        # AltBeacon can use any company ID (often a chip vendor's ID that
        # other beacon types share), so check the beacon code first
        if len(mfg_data) >= 2 and (mfg_data[0] << 8 | mfg_data[1]) == ALTBEACON_DEVICE_TYPE:
            cls = AltBeacon
        else:
            cls = _MFG_BEACONS.get(mfg_id)
        if cls is None:
            continue
        try:
            if cls is AltBeacon:
                return AltBeacon(company_id=mfg_id, data=mfg_data)
            return cls(data=mfg_data)
        except Exception:
            # The company ID matches, but the payload is something else,
            # e.g. Apple Continuity data (0x004C) that is not an iBeacon.
            # Skip it quietly: such devices are everywhere and printing an
            # error for every advertisement would slow down the scan loop.
            continue
    return None


def decode(result):
    """Return the decoded beacon of a scan result or None"""
    try:
        beacon = decode_eddystone(result.adv_data)
    except Exception:
        # Eddystone service data with an unexpected frame, skip it
        beacon = None
    return beacon or decode_manufacturer(result)


async def scan_round():
    """Scan for _SCAN_DURATION_MS and print the detected beacons"""
    async with aioble.scan(
        _SCAN_DURATION_MS,
        interval_us=_SCAN_INTERVAL_US,
        window_us=_SCAN_WINDOW_US,
        active=False,
    ) as scanner:
        async for result in scanner:
            beacon = decode(result)
            if beacon:
                print(
                    f"MAC: {result.device.addr_hex()}, RSSI: {result.rssi}, "
                    f"Beacon: {beacon!r}"
                )


async def scan():
    """Restart the scan in rounds until stopped"""
    while True:
        await scan_round()


if __name__ == "__main__":
    try:
        asyncio.run(scan())
    except KeyboardInterrupt:
        pass
    finally:
        aioble.stop()
