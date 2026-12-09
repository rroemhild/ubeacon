import unittest

from ubeacon import Beacon, BeaconFilter, FLAGS_LENGTH, FLAGS_TYPE, FLAGS_DATA
from ubeacon.lintech import LinTechBeacon
from ubeacon.ibeacon import IBeacon
from ubeacon.mikrotik import MikroTik
from ubeacon.ruuvitag import RuuviTag
from ubeacon.altbeacon import AltBeacon
from ubeacon.eddystone.uid import EddystoneUID
from ubeacon.eddystone.url import EddystoneURL
from ubeacon.eddystone.tlm import EddystoneTLM
from ubeacon.sgwireless import SGWirelessCAPT


class ValidationTest(unittest.TestCase):

    beacon = Beacon()

    def test_validate_error(self):
        beacon = Beacon()
        self.assertEqual(beacon.validate(b"MicroPython BLE!", 16), b"MicroPython BLE!")
        self.assertEqual(
            beacon.validate(bytes([0, 0, 0, 0, 0, 1]), 6), b"\x00\x00\x00\x00\x00\x01"
        )
        self.assertEqual(beacon.validate(123, 1), b"{")

        self.assertRaises(ValueError, beacon.validate, b"MicroPython BLE!!!", 16)
        self.assertRaises(ValueError, beacon.validate, 1.1, 1)
        self.assertRaises(ValueError, beacon.validate, "1", 1)
        self.assertRaises(ValueError, beacon.validate, [1], 1)


class AltBeaconTest(unittest.TestCase):

    uuid = "3df93d5a-a1f2-47bb-a3cf-3e49e6a89bb6"

    company_id = 1337  # 2-bytes
    major = 17
    minor = 42
    reference_rssi = -69
    mfg_reserved = 35

    adv_data = b"\x02\x01\x06\x1b\xff9\x05\xbe\xac=\xf9=Z\xa1\xf2G\xbb\xa3\xcf>I\xe6\xa8\x9b\xb6\x00\x11\x00*\xbb#"

    def test_encode(self):
        beacon = AltBeacon(
            company_id=self.company_id,
            uuid=self.uuid,
            major=self.major,
            minor=self.minor,
            reference_rssi=self.reference_rssi,
            mfg_reserved=self.mfg_reserved,
        )
        self.assertEqual(beacon.adv_data, self.adv_data)

    def test_decode(self):
        beacon = AltBeacon(company_id=self.company_id, data=self.adv_data[7:])
        self.assertEqual(beacon.company_id, self.company_id)
        self.assertEqual(beacon.uuid, self.uuid)
        self.assertEqual(beacon.major, self.major)
        self.assertEqual(beacon.minor, self.minor)
        self.assertEqual(beacon.mfg_reserved, self.mfg_reserved)
        self.assertEqual(beacon.reference_rssi, self.reference_rssi)


class IBeaconTest(unittest.TestCase):

    uuid = "acbdf5ff-d272-45f5-8e45-01672fe51c47"
    major = 1337
    minor = 21
    reference_rssi = -65

    adv_data = b"\x02\x01\x06\x1a\xffL\x00\x02\x15\xac\xbd\xf5\xff\xd2rE\xf5\x8eE\x01g/\xe5\x1cG\x059\x00\x15\xbf"

    def test_encode(self):
        beacon = IBeacon(
            uuid=self.uuid,
            major=self.major,
            minor=self.minor,
            reference_rssi=self.reference_rssi,
        )
        self.assertEqual(beacon.adv_data, self.adv_data)

    def test_decode(self):
        beacon = IBeacon(data=self.adv_data[7:])
        self.assertEqual(beacon.uuid, self.uuid)
        self.assertEqual(beacon.major, self.major)
        self.assertEqual(beacon.minor, self.minor)
        self.assertEqual(beacon.reference_rssi, self.reference_rssi)


class LinTechBeaconTest(unittest.TestCase):
    uuid = "beff1020-2920-ff44-0103-ff4a400abfd7"  # 16-bytes
    major = 1025
    minor = 42
    reference_rssi = -69

    adv_data = b"\x02\x01\x06\x1b\xffD\x01\xff\x03\xbe\xff\x10 ) \xffD\x01\x03\xffJ@\n\xbf\xd7\x04\x01\x00*\xbb\xfc"

    def test_encode(self):
        beacon = LinTechBeacon(
            uuid=self.uuid,
            major=self.major,
            minor=self.minor,
            reference_rssi=self.reference_rssi,
        )
        self.assertEqual(beacon.adv_data, self.adv_data)

    def test_decode(self):
        beacon = LinTechBeacon(data=self.adv_data[7:])
        self.assertEqual(beacon.uuid, self.uuid)
        self.assertEqual(beacon.major, self.major)
        self.assertEqual(beacon.minor, self.minor)
        self.assertEqual(beacon.reference_rssi, self.reference_rssi)


class EddystoneUidTest(unittest.TestCase):

    namespace = "85b9ae954b59c3d6f69d"  # 10-bytes
    instance = "000000001337"  # 6-bytes
    reference_rssi = -65

    adv_data = b"\x02\x01\x06\x03\x03\xaa\xfe\x17\x16\xaa\xfe\x00\xbf\x85\xb9\xae\x95KY\xc3\xd6\xf6\x9d\x00\x00\x00\x00\x137\x00\x00"

    def test_encode(self):
        beacon = EddystoneUID(
            namespace=self.namespace,
            instance=self.instance,
            reference_rssi=self.reference_rssi,
        )
        self.assertEqual(beacon.adv_data, self.adv_data)

    def test_decode(self):
        beacon = EddystoneUID(adv_data=self.adv_data)
        self.assertEqual(beacon.namespace, self.namespace)
        self.assertEqual(beacon.instance, self.instance)
        self.assertEqual(beacon.reference_rssi, self.reference_rssi)


class EddystoneUrlTest(unittest.TestCase):

    url = "https://micropython.com"
    reference_rssi = -68

    adv_data = b"\x02\x01\x06\x03\x03\xaa\xfe\x12\x16\xaa\xfe\x10\xbc\x03micropython\x07"

    def test_encode(self):
        beacon = EddystoneURL(
            url=self.url,
            reference_rssi=self.reference_rssi,
        )
        self.assertEqual(beacon.adv_data, self.adv_data)

    def test_decode(self):
        beacon = EddystoneURL(adv_data=self.adv_data)
        self.assertEqual(beacon.url, self.url)
        self.assertEqual(beacon.reference_rssi, self.reference_rssi)

    def test_encode_url_unkonwn_tld(self):
        beacon = EddystoneURL(
            url="https://micropython.de",
            reference_rssi=self.reference_rssi,
        )
        self.assertEqual(
            beacon.adv_data,
            b"\x02\x01\x06\x03\x03\xaa\xfe\x14\x16\xaa\xfe\x10\xbc\x03micropython.de",
        )

    def test_url_is_str(self):
        self.assertEqual(EddystoneURL(url=self.url).url, self.url)
        self.assertEqual(EddystoneURL(url=self.url.encode()).url, self.url)

    def test_reencode_decoded(self):
        beacon = EddystoneURL(adv_data=self.adv_data)
        self.assertEqual(beacon.adv_data, self.adv_data)
        self.assertIn("Bytes: 26", str(beacon))


class RuuviTagTest(unittest.TestCase):

    data_v5 = b"\x05\x12\xfcS\x94\xc3|\x00\x04\xff\xfc\x04\x0c\xac6B\x00\xcd\xcb\xb83L\x88O"

    def test_decode_df_5(self):
        beacon = RuuviTag(data=self.data_v5)
        self.assertEqual(beacon.data_format, 5)
        self.assertEqual(beacon.temperature, 24.3)
        self.assertEqual(beacon.humidity, 53.49)
        self.assertEqual(beacon.pressure, 100044)
        self.assertEqual(beacon.acceleration_x, 4)
        self.assertEqual(beacon.acceleration_y, -4)
        self.assertEqual(beacon.acceleration_z, 1036)
        self.assertEqual(beacon.battery_voltage, 2977)
        self.assertEqual(beacon.tx_power, 4)
        self.assertEqual(beacon.movement_counter, 66)
        self.assertEqual(beacon.measurement_sequence, 205)

    data_v3 = b"\x03)\x1a\x1e\xce\x1e\xfc\x18\xf9B\x02\xca\x0bS"

    def test_decode_df_3(self):
        beacon = RuuviTag(data=self.data_v3)
        self.assertEqual(beacon.data_format, 3)
        self.assertEqual(beacon.temperature, 26.3)
        self.assertEqual(beacon.humidity, 20.5)
        self.assertEqual(beacon.pressure, 102766)
        self.assertEqual(beacon.acceleration_x, -1000)
        self.assertEqual(beacon.acceleration_y, -1726)
        self.assertEqual(beacon.acceleration_z, 714)
        self.assertEqual(beacon.battery_voltage, 2899)


class MikroTikBeaconTest(unittest.TestCase):

    adv_data = b"\x02\x01\x06\x15\xffO\t\x01\x00\xce\xa6\x00\x00\x00\x00\x02\x00\xa0\x1c\x91\x08W\x00\x00_"

    def test_decode(self):
        beacon = MikroTik(data=self.adv_data[7:])
        self.assertEqual(beacon.encrypted, 0)
        self.assertEqual(beacon.acceleration_x, 0)
        self.assertEqual(beacon.acceleration_y, 0)
        self.assertEqual(beacon.acceleration_z, 0.0078125)
        self.assertEqual(beacon.temperature, 28.625)
        self.assertEqual(beacon.uptime, 5703825)
        self.assertEqual(beacon.trigger, 0)
        self.assertEqual(beacon.battery, 95)


class MikroTikSignedTest(unittest.TestCase):
    # Payload after company id with acc X=-1.0, Y=-0.5, Z=+1.0, temp=-5.5°C
    data = b"\x01\x00\x00\x00\x00\xff\x80\xff\x00\x01\x80\xfa\x10\x00\x00\x00\x00\x40"

    def test_negative_values(self):
        beacon = MikroTik(data=self.data)
        self.assertEqual(beacon.acceleration_x, -1.0)
        self.assertEqual(beacon.acceleration_y, -0.5)
        self.assertEqual(beacon.acceleration_z, 1.0)
        self.assertEqual(beacon.temperature, -5.5)
        self.assertEqual(beacon.uptime, 16)
        self.assertEqual(beacon.battery, 64)


class EddystoneUrlLengthTest(unittest.TestCase):
    def test_max_length_ok(self):
        # "https://" -> scheme byte, ".com" -> 1 byte: 16 + 1 = 17 bytes
        beacon = EddystoneURL(url="https://abcdefghijklmnop.com")
        # 14 bytes header + 17 bytes URL = 31 bytes, the BLE ADV maximum
        self.assertEqual(len(beacon.adv_data), 31)

    def test_too_long(self):
        beacon = EddystoneURL(url="https://abcdefghijklmnopq.com")
        with self.assertRaises(ValueError):
            beacon.adv_data


class EddystoneDecodeLayoutTest(unittest.TestCase):
    def test_uid_without_flags(self):
        beacon = EddystoneUID(adv_data=EddystoneUidTest.adv_data[3:])
        self.assertEqual(beacon.namespace, EddystoneUidTest.namespace)
        self.assertEqual(beacon.instance, EddystoneUidTest.instance)
        self.assertEqual(beacon.reference_rssi, EddystoneUidTest.reference_rssi)

    def test_uid_legacy_frame_without_rfu(self):
        adv = EddystoneUidTest.adv_data
        # Drop the 2 RFU bytes and fix the service data length (0x17 -> 0x15)
        legacy = adv[:7] + b"\x15" + adv[8:-2]
        beacon = EddystoneUID(adv_data=legacy)
        self.assertEqual(beacon.instance, EddystoneUidTest.instance)

    def test_url_without_flags(self):
        beacon = EddystoneURL(adv_data=EddystoneUrlTest.adv_data[3:])
        self.assertEqual(beacon.url, EddystoneUrlTest.url)
        self.assertEqual(beacon.reference_rssi, EddystoneUrlTest.reference_rssi)

    def test_url_with_name_structure_first(self):
        adv = b"\x05\x09test" + EddystoneUrlTest.adv_data
        beacon = EddystoneURL(adv_data=adv)
        self.assertEqual(beacon.url, EddystoneUrlTest.url)

    def test_wrong_frame_type(self):
        with self.assertRaises(ValueError):
            EddystoneUID(adv_data=EddystoneUrlTest.adv_data)
        with self.assertRaises(ValueError):
            EddystoneTLM(adv_data=EddystoneUidTest.adv_data)

    def test_no_eddystone_data(self):
        with self.assertRaises(ValueError):
            EddystoneURL(adv_data=IBeaconTest.adv_data)

    def test_invalid_url_scheme(self):
        adv = bytearray(EddystoneUrlTest.adv_data)
        adv[13] = 0x07
        with self.assertRaises(ValueError):
            EddystoneURL(adv_data=bytes(adv))


class SGWirelessCAPTTest(unittest.TestCase):

    adv_data = b"\x03\x19\x00\x02\x02\x01\x06\x0b\xffY\x00\xac\x07\xd6\x17c\x00\x00\x00\x06\tCAP/T"

    def test_decode(self):
        beacon = SGWirelessCAPT(data=self.adv_data[11:19])
        self.assertEqual(beacon.temperature, 19.64)
        self.assertEqual(beacon.humidity, 61.02)
        self.assertEqual(beacon.battery, 99)


class EddystoneTlmTest(unittest.TestCase):

    battery = 3000
    temperature = 21.5
    adv_count = 5
    sec_count = 99

    adv_data = b"\x02\x01\x06\x03\x03\xaa\xfe\x11\x16\xaa\xfe\x20\x00\x0b\xb8\x15\x80\x00\x00\x00\x05\x00\x00\x00\x63"

    def test_encode(self):
        beacon = EddystoneTLM()
        beacon.battery = self.battery
        beacon.temperature = self.temperature
        beacon.sec_count = self.sec_count
        for _ in range(self.adv_count):
            beacon.increment_adv_count()
        self.assertEqual(beacon.adv_data, self.adv_data)

    def test_decode(self):
        beacon = EddystoneTLM(adv_data=self.adv_data)
        self.assertEqual(beacon.battery, self.battery)
        self.assertEqual(beacon.temperature, self.temperature)
        self.assertEqual(beacon.adv_count, self.adv_count)
        self.assertEqual(beacon.sec_count, self.sec_count)

    def test_decode_without_flags(self):
        beacon = EddystoneTLM(adv_data=self.adv_data[3:])
        self.assertEqual(beacon.battery, self.battery)
        self.assertEqual(beacon.sec_count, self.sec_count)

    def test_default_temperature_not_used(self):
        beacon = EddystoneTLM()
        self.assertEqual(beacon.temperature, -128)
        self.assertEqual(beacon.adv_data[15:17], b"\x80\x00")


class EddystonePackageTest(unittest.TestCase):
    def test_package_exports(self):
        from ubeacon.eddystone import (
            EddystoneUID as UID,
            EddystoneURL as URL,
            EddystoneTLM as TLM,
            EDDYSTONE_FRAME_TYPE_UID,
            EDDYSTONE_FRAME_TYPE_URL,
            EDDYSTONE_FRAME_TYPE_TLM,
        )

        self.assertIs(UID, EddystoneUID)
        self.assertIs(URL, EddystoneURL)
        self.assertIs(TLM, EddystoneTLM)
        self.assertEqual(EDDYSTONE_FRAME_TYPE_UID, 0x00)
        self.assertEqual(EDDYSTONE_FRAME_TYPE_URL, 0x10)
        self.assertEqual(EDDYSTONE_FRAME_TYPE_TLM, 0x20)


class ZeroMajorMinorTest(unittest.TestCase):
    uuid = "acbdf5ff-d272-45f5-8e45-01672fe51c47"

    def test_ibeacon(self):
        beacon = IBeacon(uuid=self.uuid, major=0, minor=0)
        decoded = IBeacon(data=beacon.adv_data[7:])
        self.assertEqual((decoded.major, decoded.minor), (0, 0))

    def test_altbeacon(self):
        beacon = AltBeacon(uuid=self.uuid, major=0, minor=0)
        self.assertEqual(beacon.adv_data[25:29], b"\x00\x00\x00\x00")

    def test_lintech(self):
        beacon = LinTechBeacon(major=0, minor=0)
        self.assertEqual((beacon.major, beacon.minor), (0, 0))

    def test_missing_values_still_rejected(self):
        self.assertRaises(ValueError, IBeacon, uuid=self.uuid, major=1)
        self.assertRaises(ValueError, LinTechBeacon, minor=1)


class AdvDataSetterTest(unittest.TestCase):
    def test_setter_decodes(self):
        source = EddystoneURL(url="https://micropython.org", reference_rssi=-60)
        beacon = EddystoneURL(url="https://example.com")
        beacon.adv_data = source.adv_data
        self.assertEqual(beacon.url, "https://micropython.org")
        self.assertEqual(beacon.reference_rssi, -60)

    def test_setter_ibeacon(self):
        source = IBeacon(uuid=IBeaconTest.uuid, major=7, minor=8, reference_rssi=-61)
        beacon = IBeacon(uuid=IBeaconTest.uuid, major=1, minor=1)
        beacon.adv_data = source.adv_data
        self.assertEqual((beacon.major, beacon.minor), (7, 8))
        self.assertEqual(beacon.reference_rssi, -61)

    def test_setter_altbeacon_takes_company_id(self):
        beacon = AltBeacon(uuid=AltBeaconTest.uuid, major=1, minor=1)
        beacon.adv_data = AltBeaconTest.adv_data
        self.assertEqual(beacon.company_id, AltBeaconTest.company_id)
        self.assertEqual(beacon.uuid, AltBeaconTest.uuid)
        self.assertEqual((beacon.major, beacon.minor), (17, 42))

    def test_setter_lintech(self):
        beacon = LinTechBeacon(major=1, minor=1)
        beacon.adv_data = LinTechBeacon(major=3, minor=4).adv_data
        self.assertEqual((beacon.major, beacon.minor), (3, 4))

    def test_setter_eddystone_tlm(self):
        beacon = EddystoneTLM()
        beacon.adv_data = EddystoneTlmTest.adv_data
        self.assertEqual(beacon.sec_count, EddystoneTlmTest.sec_count)

    def test_setter_with_resp_and_extra_structures(self):
        # Manufacturer data does not need to be the first AD structure
        source = IBeacon(uuid=IBeaconTest.uuid, major=5, minor=6)
        adv = b"\x05\x09test" + source.adv_data[3:]
        beacon = IBeacon(uuid=IBeaconTest.uuid, major=1, minor=1)
        beacon.adv_data = adv
        self.assertEqual((beacon.major, beacon.minor), (5, 6))

    def test_setter_without_mfg_data(self):
        beacon = IBeacon(uuid=IBeaconTest.uuid, major=1, minor=1)
        with self.assertRaises(ValueError):
            beacon.adv_data = b"\x02\x01\x06\x05\x09test"


class BeaconFilterTest(unittest.TestCase):
    uuid = "acbdf5ff-d272-45f5-8e45-01672fe51c47"
    uuid2 = "12345678-1234-5678-1234-567812345678"

    beacon = IBeacon(
        uuid=uuid,
        major=1,
        minor=2
    )

    def test_match_uuid(self):
        beacon = self.beacon
        f = BeaconFilter(uuid=self.uuid)
        self.assertTrue(f.match(beacon))
        f2 = BeaconFilter(uuid=self.uuid2)
        self.assertFalse(f2.match(beacon))

    def test_match_multiple(self):
        beacon = self.beacon
        f = BeaconFilter(uuid=self.uuid, major=1)
        self.assertTrue(f.match(beacon))
        f2 = BeaconFilter(uuid=self.uuid, major=2)
        self.assertFalse(f2.match(beacon))

    def test_invalid_filter_key(self):
        with self.assertRaises(ValueError):
            BeaconFilter(foo="bar")

    def test_partial_match(self):
        beacon = self.beacon
        f = BeaconFilter(uuid="1234", minor=2)
        self.assertFalse(f.match(beacon))


class DummyBeacon(Beacon):
    name = b"ubeacon test"
    @property
    def adv(self):
        return b"\x01\x02"

class BeaconRespTest(unittest.TestCase):
    def test_resp(self):
        beacon = DummyBeacon()
        resp = beacon.resp

        # Check header fields
        self.assertEqual(resp[0], FLAGS_LENGTH)
        self.assertEqual(resp[1], FLAGS_TYPE)
        self.assertEqual(resp[2], FLAGS_DATA)
        self.assertEqual(resp[3], len(beacon.name) + 1)
        self.assertEqual(resp[4], 0x09)  # _ADV_TYPE_COMPLETE_NAME

        # Check name bytes
        self.assertEqual(resp[5:], list(beacon.name))


if __name__ == "__main__":
    unittest.main()
