import unittest

from read_case_status import parse_case_status
from read_device_version import crc16


class DeviceToolTests(unittest.TestCase):
    def test_crc16_ccitt_false(self):
        self.assertEqual(crc16(b"123456789"), 0x29B1)

    def test_parse_case_status_banner_fields(self):
        text = (
            "****** B200 vol:4175 pct:100, open:0, usb:1, cur:-9, "
            "GLS_L:1, GLS_R:1 temp:200, chEn:1, aging:0, otaGls:0\n"
            "B200 1.2.57, 1524\n"
        )
        status = parse_case_status(text)
        self.assertEqual(status["case_version"], "1.2.57")
        self.assertTrue(status["left_present"])
        self.assertTrue(status["right_present"])
        self.assertEqual(status["battery_mv"], 4175)
        self.assertEqual(status["battery_percent"], 100)
        self.assertFalse(status["lid_open"])
        self.assertTrue(status["usb_present"])
        self.assertEqual(status["current_raw"], -9)
        self.assertEqual(status["temperature_raw"], 200)
        self.assertTrue(status["charging_enabled"])
        self.assertFalse(status["aging"])
        self.assertEqual(status["ota_gls"], 0)

    def test_parse_case_status_without_optional_fields(self):
        text = (
            "B200 1.2.57, 1524\n"
            "****** B200 vol:3900 pct:50, open:1, usb:0, cur:0, GLS_L:0, GLS_R:1 temp:190\n"
        )
        status = parse_case_status(text)
        self.assertFalse(status["left_present"])
        self.assertTrue(status["right_present"])
        self.assertIsNone(status["charging_enabled"])
        self.assertIsNone(status["ota_gls"])
        with self.assertRaises(ValueError):
            parse_case_status("no telemetry here")

    def test_parse_case_status_prefers_line_with_optional_fields(self):
        text = (
            "B200 1.2.57, 1524\n"
            "****** B200 vol:4170 pct:100, open:0, usb:1, cur:-15, "
            "GLS_L:1, GLS_R:1 temp:200\n"
            "****** B200 vol:4175 pct:100, open:0, usb:1, cur:-9, "
            "GLS_L:1, GLS_R:1 temp:200, chEn:1, aging:0, otaGls:0\n"
        )
        status = parse_case_status(text)
        self.assertEqual(status["battery_mv"], 4175)
        self.assertTrue(status["charging_enabled"])
        self.assertEqual(status["ota_gls"], 0)


if __name__ == "__main__":
    unittest.main()
