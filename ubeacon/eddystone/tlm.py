"""
Eddystone Protocol Specification

https://github.com/google/eddystone
"""

from struct import pack, unpack
from ubeacon import Beacon, FLAGS_LENGTH, FLAGS_TYPE, FLAGS_DATA


# A 1-byte value representing the average received signal strength at 0m from the advertiser
_BATTERY_DEFAULT = const(0)  # in mV - Default: 0 (not used)
_TEMPERATURE_DEFAULT = const(-0x8000)  # 8.8 fixed point - Default: 0x8000, -128°C (not used)

_SERVICE_LENGTH = const(0x03)
_SERVICE_UUID_TYPES = const(0x03)

_EDDYSTONE_COMPANY_ID = const(0xFEAA)
_EDDYSTONE_FRAME_LENGTH = const(0x11)
_EDDYSTONE_SERVICE_DATA = const(0x16)
_EDDYSTONE_TLM_VERSION = const(0x00)

EDDYSTONE_FRAME_TYPE_TLM = const(0x20)


class EddystoneTLM(Beacon):
    def __init__(
        self,
        *,
        adv_data=None,
    ):
        self._adv_count = 0

        self.battery = _BATTERY_DEFAULT
        self._temperature = _TEMPERATURE_DEFAULT
        self._sec_count = 0

        # If adv_data is provided, decode it to initialize the beacon
        if adv_data:
            self.decode(adv_data)

    @property
    def adv_count(self):
        return self._adv_count

    @property
    def temperature(self):
        return round(self._temperature / 256, 1)

    @property
    def sec_count(self):
        return self._sec_count

    @sec_count.setter
    def sec_count(self, value):
        if not 0 <= value <= 0xFFFFFFFF:
            raise ValueError("Sec count is not in the specification range.")
        self._sec_count = value

    def increment_adv_count(self):
        self._adv_count = (self._adv_count + 1) & 0xFFFFFFFF

    @temperature.setter
    def temperature(self, value):
        if value == -128:
            raw_value = -32768
        else:
            raw_value = round(value * 256)

        if not -32768 <= raw_value <= 32767:
            raise ValueError("Temperature is not in the specification range.")

        self._temperature = raw_value

    @property
    def adv(self):
        """Generate the advertising data for the Eddystone-TLM type beacon"""

        adv = bytearray((
            FLAGS_LENGTH,
            FLAGS_TYPE,
            FLAGS_DATA,
            _SERVICE_LENGTH,
            _SERVICE_UUID_TYPES,
        ))
        adv.extend(pack("<H", _EDDYSTONE_COMPANY_ID))
        adv.append(_EDDYSTONE_FRAME_LENGTH)
        adv.append(_EDDYSTONE_SERVICE_DATA)
        adv.extend(pack("<H", _EDDYSTONE_COMPANY_ID))
        adv.append(EDDYSTONE_FRAME_TYPE_TLM)
        adv.append(_EDDYSTONE_TLM_VERSION)
        adv.extend(self.validate(pack(">H", self.battery), 2))
        adv.extend(self.validate(pack(">h", self._temperature), 2))
        adv.extend(self.validate(pack(">I", self._adv_count), 4))
        adv.extend(self.validate(pack(">I", self.sec_count), 4))
        return adv

    def _payload(self, adv_data):
        """Eddystone decodes the complete advertising data"""
        return adv_data

    def decode(self, data):
        """
        Decode the received advertising data and set the corresponding attributes
        """
        if data.startswith(b"\x02\x01\x06"):
            data = data[7:]
        else:
            data = data[4:]

        frame_length = data[0]

        if frame_length != _EDDYSTONE_FRAME_LENGTH:
            raise ValueError("Invalid size of Eddystone TLM frame")

        # Get TLM version (1 byte)
        tlm_version = data[5]
        if tlm_version != _EDDYSTONE_TLM_VERSION:
            raise ValueError("Currently only supporting version 0")

        self.battery, self._temperature, self._adv_count, self.sec_count = unpack(
            ">HhII", data[6:18]
        )
