"""Offline behavior checks; no device, external network, or Windows required."""
import unittest
from unittest.mock import Mock

import nullwave


class HealthTests(unittest.TestCase):
    def test_private_ip(self):
        self.assertEqual(nullwave.confirmed_private_ip("10.10.10.10"), "10.10.10.10")
        for value in ("127.0.0.1", "203.0.113.1", "example.test"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                nullwave.confirmed_private_ip(value)

    def test_health_fields_are_numeric_and_limited(self):
        data = {"clients": 2, "uptime": 30, "memory": {"used": 10, "unknown": "text"},
                "sd_card": {"free_bytes": 100}, "extra": "not retained"}
        self.assertEqual(nullwave.safe_health_fields(data), {
            "clients_connected": 2, "uptime": 30, "memory_usage": {"used": 10},
            "sd_card_usage": {"free_bytes": 100}})

    def test_invalid_health_numbers(self):
        for value in (True, "5", -1, float("nan"), float("inf")):
            with self.subTest(value=value):
                self.assertIsNone(nullwave.safe_number(value))

    def test_unconfigured_health_checks(self):
        self.assertIn("Configure", nullwave.get_marauder_web_status(None)["message"])
        self.assertIn("Configure", nullwave.get_sd_card_status(None)["message"])


class SerialTests(unittest.TestCase):
    def test_only_recognized_device_fields(self):
        link = nullwave.MarauderLink("COM3")
        link.parse("Firmware: v1.22.0")
        link.parse("Hardware: CYD 2432S028 2USB")
        link.parse("Beacon: 42")
        link.parse("Unknown field: example")
        self.assertEqual(link.status()["info"], {
            "firmware": "v1.22.0", "hardware": "CYD 2432S028 2USB"})
        self.assertEqual(link.status()["metrics"], {"Beacon": 42})

    def test_fixed_device_commands(self):
        link = nullwave.MarauderLink("COM3")
        link.ser = Mock()
        link.command("unsupported")
        link.ser.write.assert_not_called()
        link.command("info")
        link.ser.write.assert_called_once_with(b"info\n")
        link.ser.write.reset_mock()
        link.command("stop")
        link.ser.write.assert_called_once_with(b"stopscan\n")


if __name__ == "__main__":
    unittest.main()
