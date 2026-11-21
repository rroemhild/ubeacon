import sys

from binascii import hexlify, unhexlify


# Constants for the advertising data flags
FLAGS_DATA = const(0x06)  # Discoverable, without BR/EDR support
FLAGS_TYPE = const(0x01)
FLAGS_LENGTH = const(0x02)

# ADV data frame type for the manufacturer specific ADV data structure
ADV_TYPE_MFG_DATA = const(0xFF)

# ADV data frame Frame type for complete local name
_ADV_TYPE_COMPLETE_NAME = const(0x09)


def _unique_id():
    """Return a 2-byte unique ID as upper-case hex bytes, based on the platform"""
    if sys.platform == "linux":
        return b"LINUX"

    if sys.platform == "esp32":
        try:
            import bluetooth

            ble = bluetooth.BLE()
            # Keep the BLE state as found: only toggle if it was inactive
            was_active = ble.active()
            if not was_active:
                ble.active(True)
            mac = ble.config("mac")[1]
            if not was_active:
                ble.active(False)
            return hexlify(mac[-2:]).upper()
        except Exception:
            pass

    # Generic fallback (PyCom, rp2, nrf, stm32, ...)
    try:
        import machine

        return hexlify(machine.unique_id()[-2:]).upper()
    except Exception:
        return b"0000"


class UUID:
    def __init__(self, bytes):
        if len(bytes) != 16:
            raise ValueError("bytes arg must be 16 bytes long")
        self._bytes = bytes

    @property
    def hex(self):
        return hexlify(self._bytes).decode()

    def __str__(self):
        h = self.hex
        return "-".join((h[0:8], h[8:12], h[12:16], h[16:20], h[20:32]))

    def __repr__(self):
        return f"UUID({str(self)})"


class Beacon:
    """Base class for all beacons. Should not be used by itself."""

    # Use the Wifi MAC address to get a 2-byte unique id
    name = b"ubeacon " + _unique_id()

    def __str__(self):
        """Convert the advertising data to a human-readable string"""
        adv = self.adv_data
        return "Bytes: {:d} data: {:s}".format(len(adv), hexlify(adv))

    def __repr__(self):
        """Convert the object representation to a string"""
        args = ", ".join(f"{k}={v!r}" for k, v in self.__dict__.items())
        return f"{self.__class__.__name__}({args})"

    @property
    def adv(self):
        """
        Generate the advertising data for the AltBeacon (needs to be
        implemented in child classes)
        """
        raise NotImplementedError("ADV Data is not supported")

    @property
    def adv_data(self):
        """Get the advertising data as bytes"""
        return bytes(self.adv)

    @adv_data.setter
    def adv_data(self, value):
        """
        Decode complete advertising data (e.g. ``result.adv_data`` from a
        scan) and set the beacon attributes. Works the same for all beacon
        types, the payload for ``decode()`` is extracted by ``_payload()``.
        """
        self.decode(self._payload(value))

    def _payload(self, adv_data):
        """
        Extract the payload expected by ``decode()`` from complete advertising
        data. Default: manufacturer specific data without the company id.
        Override in child classes with a different payload format.
        """
        return self._mfg_data(adv_data)[1]

    @classmethod
    def _mfg_data(cls, adv_data):
        """Return (company_id, payload) of the manufacturer specific data"""
        mfg = cls.find_adv_type(adv_data, ADV_TYPE_MFG_DATA)
        if mfg is None or len(mfg) < 2:
            raise ValueError("No manufacturer specific data found")
        return mfg[0] | (mfg[1] << 8), bytes(mfg[2:])

    @staticmethod
    def find_adv_type(adv_data, adv_type):
        """Return the data of the first AD structure with the given type"""
        i = 0
        n = len(adv_data)
        while i + 1 < n:
            length = adv_data[i]
            if length == 0:
                break
            if adv_data[i + 1] == adv_type:
                return adv_data[i + 2 : i + 1 + length]
            i += 1 + length
        return None

    @property
    def resp(self):
        """Generate response data for beacon"""
        name = self.name
        return [
            FLAGS_LENGTH,
            FLAGS_TYPE,
            FLAGS_DATA,
            len(name) + 1,
            _ADV_TYPE_COMPLETE_NAME,
        ] + list(name)

    @property
    def resp_bytes(self):
        """Get the response data as bytes"""
        return bytes(self.resp)

    def decode(self, data):
        """
        Placeholder method to decode received advertising data (needs to be
        implemented in child classes)
        """
        raise NotImplementedError("No decode method in child class implemented")

    @staticmethod
    def uuid_to_bin(uuid):
        uuid = uuid.replace("-", "")
        return unhexlify(uuid.encode())

    @staticmethod
    def validate(value, size: int) -> bytes:
        """
        Validate and convert the provided value into bytes with the given size
        """
        _bytes = b""

        if isinstance(value, bytes):
            _bytes = value
            if len(_bytes) != size:
                raise ValueError("Value has to be {}-bytes long".format(size))
        elif isinstance(value, int):
            _bytes = value.to_bytes(size, "big")
        else:
            raise ValueError("Value has to be int or bytes")

        return _bytes


class BeaconFilter:
    """Beacon filter class"""

    filter_types = {"uuid", "major", "minor", "namespace", "instance"}

    def __init__(self, **kwargs):
        # Only keep valid filter keys
        self.properties = {k: v for k, v in kwargs.items() if k in self.filter_types}
        # Raise error if any invalid keys are present
        invalid = set(kwargs) - self.filter_types
        if invalid:
            raise ValueError(f"Filter type(s) not available: {', '.join(invalid)}")

    def match(self, beacon):
        """Check if the filter matches the supplied properties."""
        return all(getattr(beacon, k, None) == v for k, v in self.properties.items())
