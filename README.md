# uBeacon

__uBeacon__ is a simple Bluetooth Low Energy (BLE) beacon library for MicroPython. It can be used to create beacons for BLE advertisement or to decode advertised beacons. It does not handle the advertisement or scanning part directly, as different MicroPython forks handle Bluetooth in various ways.

Supported BLE beacons:

* AltBeacon
* Eddystone-TLM
* Eddystone-UID
* Eddystone-URL
* iBeacon
* LinTech
* MikroTik (decode only)
* RuuviTag (decode only)
* SG Wireless CAP/T (decode only)


## Installation

### Install with mip

You can install __uBeacon__ with mip using the following command:

```
mpremote mip install github:rroemhild/ubeacon
```

### Copy files

You can also manually copy the files from the `ubeacon` directory to your MicroPython device. You may exclude the beacon types that are not required for your project, ensure to keep the *\_\_init\_\_.py* file as it is mandatory.

```sh
mpremote mkdir lib
mpremote mkdir lib/ubeacon
mpremote cp -r ubeacon :lib/
```

## Usage

The __uBeacon__ library provides several examples in the `examples` directory, where you can find examples on how to advertise a beacon and decode beacons scanned by your device.

```sh
mpremote cp -r examples/scan_async.py :main.py
```

### Advertise Beacon

To advertise a beacon, you first need to create a beacon object using one of the provided classes. For example, to create an iBeacon object:

```python
from ubeacon.ibeacon import IBeacon

beacon = IBeacon(
    uuid="acbdf5ff-d272-45f5-8e45-01672fe51c47",
    major=42,
    minor=21,
)
```

Once you have created a beacon object, you can start advertising it using i.e. the `bluetooth.BLE` module:

```python
import bluetooth

ble = bluetooth.BLE()
ble.active(True)
ble.gap_advertise(250_000, adv_data=beacon.adv_data, resp_data=beacon.resp_bytes, connectable=False)
```

### Decode Beacon

To decode a beacon, start by extracting the payload data from a scan result. For most beacon types supported by this library (with the exception of the Eddystone class), you need to pass the manufacturer data to the corresponding beacon class. In MicroPython, you can retrieve this data using `result.manufacturer()`.

#### Async Scan Example

For a complete example that demonstrates asynchronous scanning, see `examples/scan_async.py`.

```python
import aioble
import asyncio

async def scan():
    async with aioble.scan(10000, interval_us=30000, window_us=30000, active=False) as scanner:
        async for result in scanner:
            for mfg_id, mfg_data in result.manufacturer():
                print(f"MAC:{result.device.addr_hex()} MFG_ID:{mfg_id} MFG_DATA:{mfg_data}")

asyncio.run(scan())
```

#### Decode Example: AltBeacon

The following example shows how to decode an AltBeacon by passing the extracted mfg_data to the AltBeacon class:

```python
from ubeacon.altbeacon import AltBeacon

payload_data = b'\xbe\xac=\xf9=Z\xa1\xf2G\xbb\xa3\xcf>I\xe6\xa8\x9b\xb6\x00\x11\x00*\xbb#'  # Example mfg_data from ADV
beacon = AltBeacon(data=payload_data)
print(f"{beacon!r}")
```

#### Decode from complete advertising data

Alternatively, the complete advertising data of a scan result can be assigned to an existing beacon object via `adv_data`. This works the same way for all beacon types, the relevant payload is extracted automatically:

```python
beacon.adv_data = result.adv_data
```

### Filter Beacon

The __uBeacon__ library provides a `BeaconFilter` class that allows you to filter beacons based on their UUID, Major, and Minor. For example:

```python
from ubeacon import BeaconFilter

# Initialize the filter object to filter by uuid and major
beacon_filter = BeaconFilter(
    uuid="7dc04cb6-ed25-420a-ae02-f31674a1f946",
    major=1337,
)

if not beacon_filter.match(beacon):
    print("Beacon does not match filter.")
```

## Beacon Naming

The beacon name is included in the response data.

To ensure compatibility with different MicroPython forks, __uBeacon__ utilizes `micropython.unique_id` to obtain a unique ID based on the Wi-Fi MAC address. To change the beacon name, it can be set after instantiation. For example, to use the last 2 bytes from the Bluetooth MAC address:

```python
import bluetooth
from binascii import hexlify
from ubeacon.eddystone import EddystoneUID

NAMESPACE = "85b9ae954b59c3d6f69d"
INSTANCE = "000000001337"

ble = bluetooth.BLE()

beacon = EddystoneUID(NAMESPACE, INSTANCE)
beacon.name = b"ubeacon " + hexlify(ble.config("mac")[1][4:]).upper()
```

## Migrating from v1 to v2

Version 2 changes how scanned beacons are decoded. Encoding beacons for advertising (`adv_data`, `resp_bytes`) works as before.

### Decoding: `data` instead of `adv_data`

All beacon classes except Eddystone now take the manufacturer specific payload **without** the company ID as `data`. In v1 they took `adv_data` with the AD structure header (and optionally the flags). With aioble, pass the payload from `result.manufacturer()` and select the class by company ID:

```python
# v1
beacon = IBeacon(adv_data=result.adv_data)

# v2
for mfg_id, mfg_data in result.manufacturer():
    if mfg_id == IBEACON_COMPANY_ID:
        beacon = IBeacon(data=mfg_data)
```

This applies to `IBeacon`, `AltBeacon`, `LinTechBeacon`, `MikroTik` and `RuuviTag`. If you have the complete advertising data, assign it to an existing beacon object instead: `beacon.adv_data = result.adv_data` (see [Decode from complete advertising data](#decode-from-complete-advertising-data)).

The company IDs are available as module constants: `IBEACON_COMPANY_ID`, `LINTECH_COMPANY_ID`, `MIKROTIK_COMPANY_ID`, `RUUVITAG_COMPANY_ID`, `SGWIRELESS_COMPANY_ID`. AltBeacon can use any company ID and is detected by `ALTBEACON_DEVICE_TYPE` (`0xBEAC`) in the first two payload bytes.

### AltBeacon company ID

The payload no longer contains the company ID, so pass it explicitly when decoding. Otherwise the default `0x0118` (Radius Networks) is set:

```python
beacon = AltBeacon(company_id=mfg_id, data=mfg_data)
```

When decoding via `beacon.adv_data = result.adv_data`, the company ID is taken from the advertising data.

### Eddystone

* Eddystone is now a package. `from ubeacon.eddystone import EddystoneUID, EddystoneURL` works as before; when copying files manually, copy the complete `ubeacon/eddystone/` directory instead of `ubeacon/eddystone.py`.
* Eddystone classes still take the complete advertising data as `adv_data`. The frame is now located by the service data structure, so data with or without flags and in any order of AD structures can be decoded.
* The frame types are public constants: `EDDYSTONE_FRAME_TYPE_UID`, `EDDYSTONE_FRAME_TYPE_URL`, `EDDYSTONE_FRAME_TYPE_TLM`.
* `EddystoneURL.url` is always a `str`. In v1 it was `bytes` when the beacon was created with a URL and `str` when it was decoded.
* `EddystoneURL` raises a `ValueError` if the encoded URL exceeds 17 bytes.

### RuuviTag

* `decode_data_format_3()` and `decode_data_format_5()` are renamed to `decode_3()` and `decode_5()`.
* Unsupported data formats raise a `ValueError` instead of being silently ignored.

### MikroTik

Acceleration values are now decoded as signed values. In v1, negative acceleration was reported as a large positive value.

### New beacon types

* `EddystoneTLM` for Eddystone telemetry frames
* `SGWirelessCAPT` for SG Wireless CAP/T sensors (decode only)

### Removed and changed internals

* `ubeaconDecorators` (and `remove_adv_header`) is removed. Custom beacon classes should implement `decode(data)` for the payload and, if the payload is not manufacturer specific data, override `_payload(adv_data)`.
* All decoders validate the payload length and raise a `ValueError` on invalid data. Catch it when decoding data from unknown devices.
* On ESP32, importing `ubeacon` no longer deactivates an active BLE interface. On ports other than ESP32 and PyCom, the beacon name falls back to `machine.unique_id()` instead of failing.
