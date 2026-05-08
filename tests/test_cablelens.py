"""
Tests for CableLens CLI and detection modules.
"""

import json
import os
import platform
import sys
import tempfile
import unittest
from io import StringIO
from unittest.mock import patch, MagicMock

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from cablelens.cli import (
    CableInfo,
    MacOSDetector,
    LinuxDetector,
    WindowsDetector,
    get_detector,
    format_output,
    main,
)
from cablelens.scoring import assess_cable_quality, format_assessment, QualityAssessment
from cablelens.platform import get_system_profile, SystemProfile


class TestCableInfo(unittest.TestCase):
    """Test CableInfo data class."""

    def test_default_values(self):
        cable = CableInfo()
        self.assertEqual(cable.port_name, "Unknown")
        self.assertEqual(cable.speed, "Unknown")
        self.assertEqual(cable.speed_gbps, 0.0)
        self.assertFalse(cable.power_delivery)
        self.assertEqual(cable.quality_score, 0)

    def test_to_dict(self):
        cable = CableInfo()
        cable.port_name = "Test Port"
        cable.speed = "USB 3.2 Gen 2 (10 Gbps)"
        cable.speed_gbps = 10.0
        d = cable.to_dict()
        self.assertEqual(d["port_name"], "Test Port")
        self.assertEqual(d["speed_gbps"], 10.0)
        self.assertIn("quality_score", d)
        self.assertIn("timestamp", d)

    def test_quality_score_basic(self):
        cable = CableInfo()
        cable.speed = "USB 2.0"
        cable.calculate_quality_score()
        self.assertEqual(cable.quality_score, 5)
        self.assertEqual(cable.quality_label, "Limited")

    def test_quality_score_excellent(self):
        cable = CableInfo()
        cable.speed = "USB4 Gen 3x2 (40 Gbps)"
        cable.power_delivery = True
        cable.max_power_w = 100
        cable.current_ma = 5000
        cable.data_roles = ["Host (DFP)", "Device (UFP)"]
        cable.power_roles = ["Source", "Sink"]
        cable.alt_modes = ["DisplayPort", "Thunderbolt"]
        cable.calculate_quality_score()
        self.assertGreaterEqual(cable.quality_score, 60)
        self.assertIn(cable.quality_label, ["Good", "Excellent"])

    def test_quality_score_labels(self):
        """Test all quality label thresholds via actual cable configurations."""
        # Limited: USB 2.0 only, no PD
        cable = CableInfo()
        cable.speed = "USB 2.0"
        cable.calculate_quality_score()
        self.assertEqual(cable.quality_label, "Limited")

        # Basic: USB 2.0 + PD 15W
        cable = CableInfo()
        cable.speed = "USB 2.0"
        cable.power_delivery = True
        cable.max_power_w = 15
        cable.calculate_quality_score()
        self.assertEqual(cable.quality_label, "Basic")

        # Average: USB 3.2 Gen 1 + PD 27W
        cable = CableInfo()
        cable.speed = "USB 3.2 Gen 1 (5 Gbps)"
        cable.power_delivery = True
        cable.max_power_w = 27
        cable.data_roles = ["Host (DFP)"]
        cable.calculate_quality_score()
        self.assertEqual(cable.quality_label, "Average")

        # Good: USB 3.2 Gen 2 + PD 60W + DisplayPort
        cable = CableInfo()
        cable.speed = "USB 3.2 Gen 2 (10 Gbps)"
        cable.power_delivery = True
        cable.max_power_w = 60
        cable.data_roles = ["Host (DFP)", "Device (UFP)"]
        cable.power_roles = ["Source", "Sink"]
        cable.alt_modes = ["DisplayPort"]
        cable.calculate_quality_score()
        self.assertEqual(cable.quality_label, "Good")

        # Excellent: USB4 + PD 100W + DisplayPort + Thunderbolt
        cable = CableInfo()
        cable.speed = "USB4 Gen 3x2 (40 Gbps)"
        cable.power_delivery = True
        cable.max_power_w = 100
        cable.current_ma = 5000
        cable.data_roles = ["Host (DFP)", "Device (UFP)"]
        cable.power_roles = ["Source", "Sink"]
        cable.alt_modes = ["DisplayPort", "Thunderbolt"]
        cable.calculate_quality_score()
        self.assertEqual(cable.quality_label, "Excellent")


class TestScoring(unittest.TestCase):
    """Test quality scoring engine."""

    def test_basic_cable(self):
        result = assess_cable_quality(speed_gbps=0.48)
        self.assertEqual(result.speed_score, 5)
        self.assertEqual(result.speed_label, "USB 2.0 Speed")
        self.assertGreater(result.overall_score, 0)

    def test_excellent_cable(self):
        result = assess_cable_quality(
            speed_gbps=40,
            speed_name="USB4 Gen 3x2",
            power_delivery=True,
            max_power_w=100,
            current_ma=5000,
            alt_modes=["DisplayPort", "Thunderbolt"],
            data_roles=["DFP", "UFP"],
            power_roles=["Source", "Sink"],
        )
        self.assertGreaterEqual(result.overall_score, 70)
        self.assertIn(result.overall_label, ["Good", "Excellent"])

    def test_pd_240w(self):
        result = assess_cable_quality(
            power_delivery=True,
            max_power_w=240,
        )
        self.assertEqual(result.power_label, "PD 3.1 (240W EPR)")
        self.assertGreaterEqual(result.power_score, 27)

    def test_no_pd(self):
        result = assess_cable_quality(power_delivery=False, max_power_w=0)
        self.assertEqual(result.power_score, 0)
        self.assertEqual(result.power_label, "Basic")

    def test_recommendations_generated(self):
        result = assess_cable_quality(speed_gbps=0.48, power_delivery=False)
        self.assertTrue(len(result.recommendations) > 0)

    def test_warnings_for_slow_cable(self):
        result = assess_cable_quality(
            speed_gbps=0.48,
            speed_name="USB 2.0",
            connection_type="USB-C",
        )
        has_usb2_warning = any("USB 2.0" in w for w in result.warnings)
        self.assertTrue(has_usb2_warning)

    def test_format_assessment(self):
        result = assess_cable_quality(speed_gbps=10)
        text = format_assessment(result, "Test Cable")
        self.assertIn("Quality Assessment", text)
        self.assertIn("Test Cable", text)
        self.assertIn("Speed:", text)

    def test_full_featured_cable(self):
        result = assess_cable_quality(
            speed_gbps=80,
            speed_name="USB4 Gen 4x2",
            power_delivery=True,
            max_power_w=240,
            current_ma=5000,
            alt_modes=["DisplayPort", "Thunderbolt", "HDMI"],
            data_roles=["DFP", "UFP"],
            power_roles=["Source", "Sink"],
            connection_type="Thunderbolt / USB-C",
        )
        self.assertEqual(result.overall_label, "Excellent")
        self.assertEqual(result.speed_label, "USB4 / TB5 (80Gbps)")
        self.assertEqual(result.versatility_label, "Full-Featured")


class TestFormatOutput(unittest.TestCase):
    """Test output formatting."""

    def test_empty_cables(self):
        result = format_output([])
        self.assertIn("No USB devices detected", result)

    def test_json_format(self):
        cable = CableInfo()
        cable.port_name = "Test"
        cable.timestamp = "2026-01-01T00:00:00"
        result = format_output([cable], format_type="json")
        data = json.loads(result)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["port_name"], "Test")

    def test_csv_format(self):
        cable = CableInfo()
        cable.port_name = "Test"
        cable.timestamp = "2026-01-01T00:00:00"
        result = format_output([cable], format_type="csv")
        self.assertIn("port_name", result)
        self.assertIn("Test", result)

    def test_table_format(self):
        cable = CableInfo()
        cable.port_name = "Test Device"
        cable.connection_type = "USB-C"
        cable.speed = "USB 3.2 Gen 2 (10 Gbps)"
        cable.speed_gbps = 10.0
        cable.power_delivery = True
        cable.max_power_w = 27.0
        cable.current_ma = 3000
        cable.quality_score = 50
        cable.quality_label = "Average"
        cable.timestamp = "2026-01-01T00:00:00"
        result = format_output([cable], format_type="table")
        self.assertIn("CableLens", result)
        self.assertIn("Test Device", result)
        self.assertIn("USB-C", result)

    def test_verbose_output(self):
        cable = CableInfo()
        cable.port_name = "Verbose Test"
        cable.vendor_id = "0x1234"
        cable.product_id = "0x5678"
        cable.serial_number = "ABC123"
        cable.timestamp = "2026-01-01T00:00:00"
        result = format_output([cable], format_type="table", verbose=True)
        self.assertIn("0x1234", result)
        self.assertIn("0x5678", result)
        self.assertIn("ABC123", result)


class TestPlatform(unittest.TestCase):
    """Test platform detection."""

    def test_get_system_profile(self):
        profile = get_system_profile()
        self.assertIsInstance(profile, SystemProfile)
        self.assertIn(profile.os_name, ["Darwin", "Linux", "Windows"])
        self.assertIsInstance(profile.python_version, str)
        self.assertTrue(len(profile.python_version) > 0)

    def test_get_detector(self):
        detector = get_detector()
        self.assertIsNotNone(detector)
        system = platform.system()
        if system == "Darwin":
            self.assertIsInstance(detector, MacOSDetector)
        elif system == "Linux":
            self.assertIsInstance(detector, LinuxDetector)
        elif system == "Windows":
            self.assertIsInstance(detector, WindowsDetector)


class TestDetectorDetect(unittest.TestCase):
    """Test detector detect method (should not crash)."""

    def test_macos_detector(self):
        detector = MacOSDetector()
        cables = detector.detect()
        self.assertIsInstance(cables, list)

    def test_linux_detector(self):
        detector = LinuxDetector()
        cables = detector.detect()
        self.assertIsInstance(cables, list)

    def test_windows_detector(self):
        detector = WindowsDetector()
        cables = detector.detect()
        self.assertIsInstance(cables, list)


class TestCLIMain(unittest.TestCase):
    """Test CLI main function."""

    def test_version_flag(self):
        with self.assertRaises(SystemExit) as ctx:
            with patch("sys.argv", ["cablelens", "--version"]):
                main()
        self.assertEqual(ctx.exception.code, 0)

    def test_help_flag(self):
        with self.assertRaises(SystemExit) as ctx:
            with patch("sys.argv", ["cablelens", "--help"]):
                main()
        self.assertEqual(ctx.exception.code, 0)

    def test_json_output_to_file(self):
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w") as f:
            temp_path = f.name
        try:
            with patch("sys.argv", ["cablelens", "-o", temp_path]):
                main()
            with open(temp_path) as f:
                content = f.read()
            # File may contain "No USB devices detected" if no devices present
            # or valid JSON if devices are detected
            if content.strip().startswith("["):
                data = json.loads(content)
                self.assertIsInstance(data, list)
            else:
                self.assertIn("No USB devices detected", content)
        finally:
            os.unlink(temp_path)

    def test_csv_output_to_file(self):
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="w") as f:
            temp_path = f.name
        try:
            with patch("sys.argv", ["cablelens", "-o", temp_path]):
                main()
            with open(temp_path) as f:
                content = f.read()
            self.assertTrue(len(content) > 0)
        finally:
            os.unlink(temp_path)

    def test_txt_output_to_file(self):
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False, mode="w") as f:
            temp_path = f.name
        try:
            with patch("sys.argv", ["cablelens", "-o", temp_path]):
                main()
            with open(temp_path) as f:
                content = f.read()
            # Content is either a full report or "no devices" message
            self.assertTrue(
                "CableLens" in content or "No USB devices detected" in content,
                f"Unexpected content: {content[:100]}"
            )
        finally:
            os.unlink(temp_path)


if __name__ == "__main__":
    unittest.main()
