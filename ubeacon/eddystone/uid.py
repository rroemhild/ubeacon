"""
Eddystone Protocol Specification

https://github.com/google/eddystone
"""

from struct import pack, unpack
from binascii import hexlify, unhexlify

from ubeacon import Beacon, FLAGS_LENGTH, FLAGS_TYPE, FLAGS_DATA


# A 1-byte value representing the average received signal strength at 0m from the advertiser
_REFERENCE_RSSI = const(-70)

_SERVICE_LENGTH = const(0x03)
_SERVICE_UUID_TYPES = const(0x03)

EDDYSTONE_FRAME_TYPE_UID = const(0x00)

_EDDYSTONE_COMPANY_ID = const(0xFEAA)
_EDDYSTONE_FRAME_LENGTH = const(0x17)
_EDDYSTONE_FRAME_LENGTH_LEGACY = const(0x15)
_EDDYSTONE_RESERVED = const(0x00)
_EDDYSTONE_SERVICE_DATA = const(0x16)


class EddystoneUID(Beacon):
    def __init__(
        self,
        namespace=None,  # 10-bytes
        instance=None,  # 6-bytes
        reference_rssi=_REFERENCE_RSSI,  # 1-byte
        *,
        adv_data=None,
    ):
        # If adv_data is provided, decode it to initialize the beacon
        if adv_data:
            self.decode(adv_data)
        # If namespace_id and instance_id are provided, use them to initialize the beacon
        elif namespace and instance:
            self.namespace = namespace
            self.instance = instance
            self.reference_rssi = reference_rssi
        else:
            # If neither adv_data nor required IDs are provided, raise an error
            raise ValueError("Could not initialize beacon")

    @property
    def adv(self):
        """Generate the advertising data for the Eddystone-UID type beacon"""
        adv = bytearray(
            (
                FLAGS_LENGTH,
                FLAGS_TYPE,
                FLAGS_DATA,
                _SERVICE_LENGTH,
                _SERVICE_UUID_TYPES,
            )
        )
        adv.extend(pack("<H", _EDDYSTONE_COMPANY_ID))
        adv.append(_EDDYSTONE_FRAME_LENGTH)
        adv.append(_EDDYSTONE_SERVICE_DATA)
        adv.extend(pack("<H", _EDDYSTONE_COMPANY_ID))
        adv.append(EDDYSTONE_FRAME_TYPE_UID)
        adv.extend(self.validate(pack(">b", self.reference_rssi), 1))
        adv.extend(self.validate(unhexlify(self.namespace), 10))
        adv.extend(self.validate(unhexlify(self.instance), 6))
        adv.append(_EDDYSTONE_RESERVED)
        adv.append(_EDDYSTONE_RESERVED)
        return adv

    def _payload(self, adv_data):
        """Eddystone decodes the complete advertising data"""
        return adv_data

    def decode(self, data):
        """
        Decode the received advertising data and set the corresponding attributes
        """
        data = data[7:]
        frame_length = data[0]

        if (
            frame_length != _EDDYSTONE_FRAME_LENGTH
            and frame_length != _EDDYSTONE_FRAME_LENGTH_LEGACY
        ):
            raise ValueError("Invalid size of Eddystone UID frame")

        self.namespace = hexlify(data[6:16]).decode()
        self.instance = hexlify(data[16:22]).decode()
        self.reference_rssi = unpack(">b", bytes([data[5]]))[0]
