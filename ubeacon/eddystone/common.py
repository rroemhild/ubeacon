"""
Shared helpers for Eddystone frames

https://github.com/google/eddystone
"""

from ubeacon import Beacon

# 16-bit Eddystone service UUID
EDDYSTONE_SERVICE_UUID = const(0xFEAA)

# ADV data structure type for service data with 16-bit UUID
_ADV_TYPE_SERVICE_DATA = const(0x16)


def service_frame(adv_data, frame_type):
    """
    Return the Eddystone frame (starting after the frame type byte) from
    advertising data. The position of the service data within the advertising
    data does not matter, so data with or without flags can be decoded.
    """
    svc = Beacon.find_adv_type(adv_data, _ADV_TYPE_SERVICE_DATA)
    if (
        svc is None
        or len(svc) < 3
        or svc[0] | (svc[1] << 8) != EDDYSTONE_SERVICE_UUID
        or svc[2] != frame_type
    ):
        raise ValueError("No Eddystone frame of type 0x{:02x} found".format(frame_type))
    return bytes(svc[3:])
