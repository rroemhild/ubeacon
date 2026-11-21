"""
Eddystone Protocol Specification

https://github.com/google/eddystone
"""

from struct import pack, unpack

from ubeacon import Beacon, FLAGS_LENGTH, FLAGS_TYPE, FLAGS_DATA


# A 1-byte value representing the average received signal strength at 0m from the advertiser
_REFERENCE_RSSI = const(-70)

_SERVICE_LENGTH = const(0x03)
_SERVICE_UUID_TYPES = const(0x03)

EDDYSTONE_FRAME_TYPE_URL = const(0x10)

_EDDYSTONE_COMPANY_ID = const(0xFEAA)
_EDDYSTONE_SERVICE_DATA = const(0x16)

_URL_SCHEME = (
    b"http://www.",
    b"https://www.",
    b"http://",
    b"https://",
)

_URL_TLD = (
    b".com/",
    b".org/",
    b".edu/",
    b".net/",
    b".info/",
    b".biz/",
    b".gov/",
    b".com",
    b".org",
    b".edu",
    b".net",
    b".info",
    b".biz",
    b".gov",
)


class EddystoneURL(Beacon):
    def __init__(self, url=None, reference_rssi=_REFERENCE_RSSI, *, adv_data=None):
        # If adv_data is provided, decode it to initialize the beacon
        if adv_data:
            self.decode(adv_data)
        # If url is provided, use it to initialize the beacon
        elif url:
            self.url = url.encode()
            self.reference_rssi = reference_rssi
        else:
            raise ValueError("Could not initialize beacon")

    @property
    def adv(self):
        """Generate the advertising data for the Eddystone-URL type beacon"""
        url = self.url
        url_scheme = 3

        # Set URL scheme and remove scheme from url
        for key, val in enumerate(_URL_SCHEME):
            if url.startswith(val):
                url = url.replace(val, b"")
                url_scheme = key

        # Find and replace top level domain
        for key, val in enumerate(_URL_TLD):
            if val in url:
                url = url.replace(val, bytes([key]))

        # Length is URL length plus first 6 bytes from Eddystone URL frame
        url_frame_length = len(url) + 6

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
        adv.append(url_frame_length)
        adv.append(_EDDYSTONE_SERVICE_DATA)
        adv.extend(pack("<H", _EDDYSTONE_COMPANY_ID))
        adv.append(EDDYSTONE_FRAME_TYPE_URL)
        adv.extend(self.validate(pack(">b", self.reference_rssi), 1))
        adv.append(url_scheme)
        adv.extend(url)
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

        # Extract URL scheme and encoded URL
        scheme_idx = data[6]
        url = bytearray(_URL_SCHEME[scheme_idx])
        url += data[7 : frame_length + 1]

        # Replace TLD IDs with actual TLDs
        i = 0
        while i < len(url):
            byte = url[i]
            if 0 <= byte <= 13:
                tld = _URL_TLD[byte]
                url[i : i + 1] = tld
                i += len(tld)
            else:
                i += 1

        self.url = url.decode()
        self.reference_rssi = unpack(">b", bytes([data[5]]))[0]
