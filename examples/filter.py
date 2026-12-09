import aioble
import uasyncio as asyncio

from ubinascii import hexlify
from ubeacon import BeaconFilter
from ubeacon.ibeacon import IBeacon, IBEACON_COMPANY_ID


_SCAN_DURATION_MS = const(0)


async def scan():

    # Initialize the filter object to filter by uuid and major
    beacon_filter = BeaconFilter(
        uuid="f2a52d43-e0ab-489c-b64c-4a8300146720",
    )

    async with aioble.scan(_SCAN_DURATION_MS) as scanner:
        async for result in scanner:
            for mfg_id, mfg_data in result.manufacturer():
                if mfg_id == IBEACON_COMPANY_ID:
                    beacon = IBeacon(data=mfg_data)

                    # Print the beacon if match the filter
                    if beacon_filter.match(beacon):
                        print(f"MAC: {result.device.addr_hex()}, RSSI: {result.rssi}, {beacon!r}")
                        # print(f"ADV Data: {hexlify(result.adv_data)}")


if __name__ == "__main__":
    try:
        asyncio.run(scan())
    except KeyboardInterrupt:
        aioble.stop()
