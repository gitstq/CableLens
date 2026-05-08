"""
CableLens - Cross-Platform USB-C Cable Intelligence Detection Tool

A lightweight, zero-dependency CLI tool that detects and analyzes USB-C cable
capabilities across macOS, Windows, and Linux platforms.
"""

import argparse
import json
import csv
import io
import os
import platform
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

from . import __version__

# Try to import platform-specific modules
try:
    import subprocess
except ImportError:
    subprocess = None


class CableInfo:
    """Represents information about a detected USB-C cable/port."""

    def __init__(self):
        self.port_name: str = "Unknown"
        self.connection_type: str = "USB-C"
        self.speed: str = "Unknown"
        self.speed_gbps: float = 0.0
        self.power_delivery: bool = False
        self.max_power_w: float = 0.0
        self.current_ma: int = 0
        self.voltage_mv: int = 0
        self.data_roles: list = []
        self.power_roles: list = []
        self.alt_modes: list = []
        self.vendor_id: str = ""
        self.product_id: str = ""
        self.device_class: str = ""
        self.serial_number: str = ""
        self.quality_score: int = 0
        self.quality_label: str = ""
        self.timestamp: str = ""

    def to_dict(self) -> dict:
        """Convert cable info to dictionary."""
        return {
            "port_name": self.port_name,
            "connection_type": self.connection_type,
            "speed": self.speed,
            "speed_gbps": self.speed_gbps,
            "power_delivery": self.power_delivery,
            "max_power_w": self.max_power_w,
            "current_ma": self.current_ma,
            "voltage_mv": self.voltage_mv,
            "data_roles": self.data_roles,
            "power_roles": self.power_roles,
            "alt_modes": self.alt_modes,
            "vendor_id": self.vendor_id,
            "product_id": self.product_id,
            "device_class": self.device_class,
            "serial_number": self.serial_number,
            "quality_score": self.quality_score,
            "quality_label": self.quality_label,
            "timestamp": self.timestamp,
        }

    def calculate_quality_score(self) -> None:
        """Calculate a quality score (0-100) based on cable capabilities."""
        score = 0

        # Speed scoring (0-35 points)
        speed_scores = {
            "USB 2.0": 5,
            "USB 3.2 Gen 1 (5 Gbps)": 15,
            "USB 3.2 Gen 2 (10 Gbps)": 22,
            "USB 3.2 Gen 2x2 (20 Gbps)": 28,
            "USB4 (20 Gbps)": 30,
            "USB4 Gen 3x2 (40 Gbps)": 33,
            "USB4 Gen 4x2 (80 Gbps)": 35,
            "Thunderbolt 3 (40 Gbps)": 32,
            "Thunderbolt 4 (40 Gbps)": 34,
            "Thunderbolt 5 (80 Gbps)": 35,
        }
        score += speed_scores.get(self.speed, 0)

        # Power delivery scoring (0-30 points)
        if self.power_delivery:
            score += 10
            if self.max_power_w >= 60:
                score += 15
            elif self.max_power_w >= 27:
                score += 10
            elif self.max_power_w >= 15:
                score += 5

        # Alt mode scoring (0-20 points)
        alt_mode_scores = {
            "DisplayPort": 8,
            "MHL": 5,
            "HDMI": 8,
            "VirtualLink": 10,
            "Thunderbolt": 10,
        }
        for mode in self.alt_modes:
            score += alt_mode_scores.get(mode, 3)

        # Data role scoring (0-15 points)
        if "DFP" in self.data_roles and "UFP" in self.data_roles:
            score += 10  # Dual role
        elif self.data_roles:
            score += 5

        if "Source" in self.power_roles and "Sink" in self.power_roles:
            score += 5

        self.quality_score = min(score, 100)

        # Quality label
        if self.quality_score >= 80:
            self.quality_label = "Excellent"
        elif self.quality_score >= 60:
            self.quality_label = "Good"
        elif self.quality_score >= 40:
            self.quality_label = "Average"
        elif self.quality_score >= 20:
            self.quality_label = "Basic"
        else:
            self.quality_label = "Limited"


class BaseDetector:
    """Base class for platform-specific cable detectors."""

    def __init__(self):
        self.system = platform.system()
        self.cables: list[CableInfo] = []

    def detect(self) -> list[CableInfo]:
        """Detect all USB-C cables. Override in subclasses."""
        raise NotImplementedError("Subclasses must implement detect()")

    def get_system_info(self) -> dict:
        """Get system information."""
        return {
            "os": self.system,
            "os_version": platform.version(),
            "machine": platform.machine(),
            "hostname": platform.node(),
            "python_version": platform.python_version(),
        }


class MacOSDetector(BaseDetector):
    """macOS-specific USB-C cable detector using system_profiler."""

    def detect(self) -> list[CableInfo]:
        """Detect USB cables on macOS using system_profiler."""
        self.cables = []

        try:
            result = subprocess.run(
                ["system_profiler", "SPUSBDataType", "-json"],
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result.returncode != 0:
                return self.cables

            data = json.loads(result.stdout)
            usb_data = data.get("SPUSBDataType", [])

            for bus in usb_data:
                self._parse_usb_node(bus, depth=0)

        except (FileNotFoundError, json.JSONDecodeError, subprocess.TimeoutExpired):
            pass
        except Exception:
            pass

        return self.cables

    def _parse_usb_node(self, node: dict, depth: int) -> None:
        """Recursively parse USB device tree."""
        if depth > 10:
            return

        cable = CableInfo()
        cable.timestamp = datetime.now().isoformat()

        # Extract device info
        name = node.get("_name", "")
        cable.port_name = name

        vendor_id = node.get("vendor_id", "")
        if vendor_id:
            cable.vendor_id = f"0x{vendor_id}" if not vendor_id.startswith("0x") else vendor_id

        product_id = node.get("device_id", "")
        if product_id:
            cable.product_id = f"0x{product_id}" if not product_id.startswith("0x") else product_id

        cable.serial_number = node.get("serial_num", "")
        cable.device_class = node.get("device_class", "")

        # Speed detection
        speed_str = node.get("device_speed", "")
        speed_map = {
            "up_to_480_mbit": ("USB 2.0 (480 Mbps)", 0.48),
            "up_to_5_gbit": ("USB 3.2 Gen 1 (5 Gbps)", 5.0),
            "up_to_10_gbit": ("USB 3.2 Gen 2 (10 Gbps)", 10.0),
            "up_to_20_gbit": ("USB 3.2 Gen 2x2 (20 Gbps)", 20.0),
            "up_to_40_gbit": ("USB4 / Thunderbolt (40 Gbps)", 40.0),
            "speed_up_to_480_mbit": ("USB 2.0 (480 Mbps)", 0.48),
            "speed_up_to_5_gbit": ("USB 3.2 Gen 1 (5 Gbps)", 5.0),
            "speed_up_to_10_gbit": ("USB 3.2 Gen 2 (10 Gbps)", 10.0),
            "speed_up_to_20_gbit": ("USB 3.2 Gen 2x2 (20 Gbps)", 20.0),
            "speed_up_to_40_gbit": ("USB4 / Thunderbolt (40 Gbps)", 40.0),
        }
        if speed_str:
            mapped = speed_map.get(speed_str)
            if mapped:
                cable.speed = mapped[0]
                cable.speed_gbps = mapped[1]

        # Current available
        current = node.get("bus_power", "")
        if current:
            try:
                cable.current_ma = int(float(str(current).replace(" mA", "")))
            except (ValueError, TypeError):
                pass

        # Check for PD
        if cable.current_ma >= 3000 or cable.speed_gbps >= 5.0:
            cable.power_delivery = True
            cable.max_power_w = round(cable.current_ma * 5 / 1000, 1)  # Assume 5V base

        # Connection type
        location_id = node.get("location_id", "")
        if "Type-C" in name or "USB-C" in name or "typec" in str(location_id).lower():
            cable.connection_type = "USB-C"
        elif "Thunderbolt" in name:
            cable.connection_type = "Thunderbolt / USB-C"
        else:
            cable.connection_type = "USB"

        # Data roles
        if cable.speed_gbps >= 5.0:
            cable.data_roles = ["Host (DFP)", "Device (UFP)"]

        # Power roles
        if cable.power_delivery:
            cable.power_roles = ["Source", "Sink"]

        # Alt modes
        if cable.speed_gbps >= 10.0:
            cable.alt_modes.append("DisplayPort")
        if "Thunderbolt" in cable.connection_type:
            cable.alt_modes.append("Thunderbolt")

        cable.calculate_quality_score()

        # Add if it looks like a real device
        if name and name != "USB Bus":
            self.cables.append(cable)

        # Recurse into children
        items = node.get("_items", [])
        for item in items:
            self._parse_usb_node(item, depth + 1)


class LinuxDetector(BaseDetector):
    """Linux-specific USB-C cable detector using sysfs."""

    SYSFS_USB_PATH = "/sys/bus/usb/devices"
    SYSFS_TYPEC_PATH = "/sys/class/typec"

    def detect(self) -> list[CableInfo]:
        """Detect USB-C cables on Linux using sysfs."""
        self.cables = []

        # Try Type-C subsystem first (modern kernels)
        if Path(self.SYSFS_TYPEC_PATH).exists():
            self._detect_typec()

        # Also scan USB devices via sysfs
        if Path(self.SYSFS_USB_PATH).exists():
            self._detect_usb_sysfs()

        # Fallback to lsusb
        if not self.cables:
            self._detect_lsusb()

        return self.cables

    def _read_sysfs(self, path: str) -> str:
        """Safely read a sysfs file."""
        try:
            with open(path, "r") as f:
                return f.read().strip()
        except (OSError, IOError):
            return ""

    def _detect_typec(self) -> None:
        """Detect Type-C ports via sysfs typec class."""
        try:
            typec_ports = sorted(Path(self.SYSFS_TYPEC_PATH).iterdir())
        except OSError:
            return

        for port_path in typec_ports:
            if not port_path.name.startswith("port"):
                continue

            cable = CableInfo()
            cable.timestamp = datetime.now().isoformat()
            cable.port_name = port_path.name

            # Read cable type
            cable_type = self._read_sysfs(str(port_path / "cable_type"))
            if cable_type:
                cable.connection_type = f"USB-C ({cable_type})"
            else:
                cable.connection_type = "USB-C"

            # Read data role
            data_role = self._read_sysfs(str(port_path / "data_role"))
            if data_role:
                cable.data_roles = [data_role]

            # Read power role
            power_role = self._read_sysfs(str(port_path / "power_role"))
            if power_role:
                cable.power_roles = [power_role]

            # Read VDO (Vendor Defined Object) for cable capabilities
            vdo = self._read_sysfs(str(port_path / "cable_vdo"))
            if vdo:
                try:
                    vdo_int = int(vdo, 16)
                    # Parse USB Power Delivery VDO
                    speed_bits = (vdo_int >> 0) & 0x7
                    speed_map = {
                        0: ("USB 2.0", 0.48),
                        1: ("USB 3.2 Gen 1 (5 Gbps)", 5.0),
                        2: ("USB 3.2 Gen 2 (10 Gbps)", 10.0),
                        3: ("USB 3.2 Gen 2x2 (20 Gbps)", 20.0),
                        4: ("USB4 Gen 2x2 (20 Gbps)", 20.0),
                        5: ("USB4 Gen 3x2 (40 Gbps)", 40.0),
                    }
                    mapped = speed_map.get(speed_bits)
                    if mapped:
                        cable.speed = mapped[0]
                        cable.speed_gbps = mapped[1]

                    # Check current carrying capability
                    current_bits = (vdo_int >> 3) & 0x3
                    current_map = {0: 500, 1: 1500, 2: 3000, 3: 5000}
                    cable.current_ma = current_map.get(current_bits, 0)

                    # Check SOP support
                    sop_bits = (vdo_int >> 5) & 0x7
                    if sop_bits > 0:
                        cable.power_delivery = True

                    # VBUS only
                    vbus_only = (vdo_int >> 7) & 0x1
                    if not vbus_only:
                        cable.alt_modes.append("SOP Supported")

                except (ValueError, TypeError):
                    pass

            # Calculate power
            if cable.current_ma > 0:
                cable.max_power_w = round(cable.current_ma * 5 / 1000, 1)

            # Alt modes from partner
            partner_path = port_path / "partner"
            if partner_path.exists():
                for alt_mode_path in partner_path.glob("alt_mode_*"):
                    mode_desc = self._read_sysfs(str(alt_mode_path / "description"))
                    mode_vdo = self._read_sysfs(str(alt_mode_path / "vdo"))
                    if mode_desc:
                        cable.alt_modes.append(mode_desc)
                    elif mode_vdo:
                        try:
                            svid = int(mode_vdo.split()[0], 16)
                            # DisplayPort SVID: 0xff01
                            if svid == 0xFF01:
                                cable.alt_modes.append("DisplayPort")
                        except (ValueError, IndexError):
                            pass

            cable.calculate_quality_score()
            if cable.connection_type:
                self.cables.append(cable)

    def _detect_usb_sysfs(self) -> None:
        """Detect USB devices via sysfs."""
        try:
            usb_devices = sorted(Path(self.SYSFS_USB_PATH).iterdir())
        except OSError:
            return

        existing_ports = {c.port_name for c in self.cables}

        for dev_path in usb_devices:
            if not dev_path.name.startswith("1-") and not dev_path.name.startswith("2-"):
                continue

            vendor_file = dev_path / "idVendor"
            product_file = dev_path / "idProduct"
            if not vendor_file.exists() or not product_file.exists():
                continue

            cable = CableInfo()
            cable.timestamp = datetime.now().isoformat()
            cable.port_name = dev_path.name

            cable.vendor_id = self._read_sysfs(str(vendor_file))
            cable.product_id = self._read_sysfs(str(product_file))
            cable.serial_number = self._read_sysfs(str(dev_path / "serial"))
            cable.device_class = self._read_sysfs(str(dev_path / "bDeviceClass"))

            # Speed
            speed_str = self._read_sysfs(str(dev_path / "speed"))
            try:
                speed_val = float(speed_str)
                if speed_val <= 480:
                    cable.speed = "USB 2.0 (480 Mbps)"
                    cable.speed_gbps = 0.48
                elif speed_val <= 5000:
                    cable.speed = "USB 3.2 Gen 1 (5 Gbps)"
                    cable.speed_gbps = 5.0
                elif speed_val <= 10000:
                    cable.speed = "USB 3.2 Gen 2 (10 Gbps)"
                    cable.speed_gbps = 10.0
                elif speed_val <= 20000:
                    cable.speed = "USB 3.2 Gen 2x2 (20 Gbps)"
                    cable.speed_gbps = 20.0
            except (ValueError, TypeError):
                pass

            # Power
            b_max_power = self._read_sysfs(str(dev_path / "bMaxPower"))
            if b_max_power:
                try:
                    cable.max_power_w = float(b_max_power.replace("mA", "")) * 5 / 1000
                    cable.current_ma = int(float(b_max_power.replace("mA", "")))
                except (ValueError, TypeError):
                    pass

            product_name = self._read_sysfs(str(dev_path / "product"))
            if product_name:
                cable.port_name = product_name

            cable.connection_type = "USB"
            cable.calculate_quality_score()

            if cable.port_name not in existing_ports:
                self.cables.append(cable)
                existing_ports.add(cable.port_name)

    def _detect_lsusb(self) -> None:
        """Fallback: detect USB devices using lsusb command."""
        try:
            result = subprocess.run(
                ["lsusb", "-v"],
                capture_output=True,
                text=True,
                timeout=15,
            )
            if result.returncode != 0:
                return

            # Parse lsusb output
            current_cable = None
            for line in result.stdout.splitlines():
                line = line.strip()

                if line.startswith("Bus ") and "Device" in line:
                    if current_cable:
                        current_cable.calculate_quality_score()
                        self.cables.append(current_cable)
                    current_cable = CableInfo()
                    current_cable.timestamp = datetime.now().isoformat()
                    current_cable.port_name = line

                elif current_cable:
                    if line.startswith("idVendor"):
                        parts = line.split()
                        current_cable.vendor_id = parts[-1] if parts else ""
                    elif line.startswith("idProduct"):
                        parts = line.split()
                        current_cable.product_id = parts[-1] if parts else ""
                    elif line.startswith("iSerial"):
                        parts = line.split()
                        if len(parts) >= 3:
                            current_cable.serial_number = parts[-1]
                    elif line.startswith("bDeviceClass"):
                        parts = line.split()
                        if len(parts) >= 3:
                            current_cable.device_class = parts[-1]
                    elif "bcdUSB" in line:
                        try:
                            ver = float(line.split()[-1])
                            if ver >= 3.0:
                                current_cable.speed = "USB 3.x"
                                current_cable.speed_gbps = 5.0
                            else:
                                current_cable.speed = "USB 2.0"
                                current_cable.speed_gbps = 0.48
                        except (ValueError, IndexError):
                            pass
                    elif "MaxPower" in line:
                        try:
                            power_str = line.split()[-1].replace("mA", "")
                            current_cable.current_ma = int(power_str)
                            current_cable.max_power_w = round(int(power_str) * 5 / 1000, 1)
                        except (ValueError, IndexError):
                            pass

            if current_cable:
                current_cable.calculate_quality_score()
                self.cables.append(current_cable)

        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass


class WindowsDetector(BaseDetector):
    """Windows-specific USB detector using WMI/PnPUtil."""

    def detect(self) -> list[CableInfo]:
        """Detect USB devices on Windows using PowerShell."""
        self.cables = []

        try:
            # Use PowerShell to query USB devices via WMI/CIM
            ps_script = (
                "Get-PnpDevice -Class 'USB' -Status OK | "
                "Select-Object FriendlyName, InstanceId, Status | "
                "ConvertTo-Json -Depth 2"
            )

            result = subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps_script],
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result.returncode != 0:
                # Fallback: try WMIC
                return self._detect_wmic()

            devices = json.loads(result.stdout)
            if isinstance(devices, dict):
                devices = [devices]

            for dev in devices:
                cable = CableInfo()
                cable.timestamp = datetime.now().isoformat()

                cable.port_name = dev.get("FriendlyName", "Unknown USB Device")
                instance_id = dev.get("InstanceId", "")

                # Extract VID/PID from instance ID
                if "VID_" in instance_id and "PID_" in instance_id:
                    parts = instance_id.split("\\")
                    for part in parts:
                        if part.startswith("VID_"):
                            vid = part.split("&")[0].replace("VID_", "")
                            cable.vendor_id = f"0x{vid}"
                        if "PID_" in part:
                            pid = part.split("&")[0].replace("PID_", "")
                            cable.product_id = f"0x{pid}"

                cable.connection_type = "USB"

                # Try to detect USB-C
                if "USB-C" in cable.port_name or "Type-C" in cable.port_name:
                    cable.connection_type = "USB-C"
                elif "Thunderbolt" in cable.port_name:
                    cable.connection_type = "Thunderbolt / USB-C"

                # Try to get more details with a second query
                self._get_device_details(cable, instance_id)

                cable.calculate_quality_score()
                self.cables.append(cable)

        except (FileNotFoundError, json.JSONDecodeError, subprocess.TimeoutExpired):
            # Fallback to WMIC
            self._detect_wmic()
        except Exception:
            self._detect_wmic()

        return self.cables

    def _get_device_details(self, cable: CableInfo, instance_id: str) -> None:
        """Get detailed device information from Windows."""
        try:
            ps_script = (
                f"Get-PnpDeviceProperty -InstanceId '{instance_id}' -KeyName "
                f"'DEVPKEY_Device_HardwareIds','DEVPKEY_Device_SerialNumber',"
                f"'DEVPKEY_Device_PowerData','DEVPKEY_USB_Speed' "
                f"-ErrorAction SilentlyContinue | Select-Object KeyName,Data | ConvertTo-Json"
            )
            result = subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps_script],
                capture_output=True,
                text=True,
                timeout=15,
            )

            if result.returncode == 0:
                props = json.loads(result.stdout)
                if isinstance(props, dict):
                    props = [props]
                for prop in props:
                    key = prop.get("KeyName", "")
                    data = prop.get("Data", "")
                    if "SerialNumber" in key and data:
                        cable.serial_number = str(data)
                    if "Speed" in key and data:
                        try:
                            speed_val = float(data)
                            if speed_val >= 10000:
                                cable.speed = "USB 3.2 Gen 2 (10 Gbps)"
                                cable.speed_gbps = 10.0
                            elif speed_val >= 5000:
                                cable.speed = "USB 3.2 Gen 1 (5 Gbps)"
                                cable.speed_gbps = 5.0
                            else:
                                cable.speed = "USB 2.0 (480 Mbps)"
                                cable.speed_gbps = 0.48
                        except (ValueError, TypeError):
                            pass
        except Exception:
            pass

    def _detect_wmic(self) -> None:
        """Fallback: detect USB devices using WMIC."""
        try:
            result = subprocess.run(
                ["wmic", "path", "Win32_USBControllerDevice", "get", "Dependent", "/format:csv"],
                capture_output=True,
                text=True,
                timeout=15,
            )

            if result.returncode != 0:
                return

            seen = set()
            for line in result.stdout.splitlines():
                line = line.strip()
                if line and line not in seen and "USB" in line.upper():
                    seen.add(line)
                    cable = CableInfo()
                    cable.timestamp = datetime.now().isoformat()
                    cable.port_name = line
                    cable.connection_type = "USB"
                    cable.calculate_quality_score()
                    self.cables.append(cable)

        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass


def get_detector() -> BaseDetector:
    """Get the appropriate detector for the current platform."""
    system = platform.system()
    if system == "Darwin":
        return MacOSDetector()
    elif system == "Linux":
        return LinuxDetector()
    elif system == "Windows":
        return WindowsDetector()
    else:
        raise OSError(f"Unsupported platform: {system}")


def format_output(cables: list[CableInfo], format_type: str = "table",
                  verbose: bool = False) -> str:
    """Format cable information for display."""
    if not cables:
        return "No USB devices detected. Please connect a USB-C cable and try again."

    if format_type == "json":
        return json.dumps(
            [c.to_dict() for c in cables],
            indent=2,
            ensure_ascii=False,
        )

    if format_type == "csv":
        output = io.StringIO()
        if cables:
            writer = csv.DictWriter(output, fieldnames=cables[0].to_dict().keys())
            writer.writeheader()
            for cable in cables:
                writer.writerow(cable.to_dict())
        return output.getvalue()

    # Table format
    lines = []
    lines.append("")
    lines.append("=" * 72)
    lines.append("  CableLens - USB-C Cable Intelligence Report")
    lines.append("=" * 72)
    lines.append(f"  System: {platform.system()} {platform.release()} ({platform.machine()})")
    lines.append(f"  Detected: {len(cables)} device(s)")
    lines.append(f"  Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("=" * 72)

    for i, cable in enumerate(cables, 1):
        lines.append("")
        lines.append(f"  [{ 'USB-C' if 'USB-C' in cable.connection_type else 'USB' }] "
                     f"Device #{i}: {cable.port_name}")
        lines.append("  " + "-" * 68)

        lines.append(f"  Connection Type : {cable.connection_type}")
        lines.append(f"  Speed           : {cable.speed}")
        if cable.speed_gbps > 0:
            lines.append(f"  Bandwidth       : {cable.speed_gbps} Gbps")

        if cable.power_delivery:
            lines.append(f"  Power Delivery  : Yes")
            lines.append(f"  Max Power       : {cable.max_power_w}W")
            lines.append(f"  Current         : {cable.current_ma}mA")
        else:
            lines.append(f"  Power Delivery  : No")

        if cable.data_roles:
            lines.append(f"  Data Roles      : {', '.join(cable.data_roles)}")
        if cable.power_roles:
            lines.append(f"  Power Roles     : {', '.join(cable.power_roles)}")
        if cable.alt_modes:
            lines.append(f"  Alt Modes       : {', '.join(cable.alt_modes)}")

        if verbose:
            if cable.vendor_id:
                lines.append(f"  Vendor ID       : {cable.vendor_id}")
            if cable.product_id:
                lines.append(f"  Product ID      : {cable.product_id}")
            if cable.serial_number:
                lines.append(f"  Serial Number   : {cable.serial_number}")
            if cable.device_class:
                lines.append(f"  Device Class    : {cable.device_class}")

        # Quality score with visual bar
        bar_len = 20
        filled = int(cable.quality_score / 100 * bar_len)
        bar = "█" * filled + "░" * (bar_len - filled)
        lines.append(f"  Quality Score   : {bar} {cable.quality_score}/100 ({cable.quality_label})")

        # Charging speed assessment
        if cable.power_delivery and cable.max_power_w > 0:
            if cable.max_power_w >= 100:
                charge_tier = "Fast Charging (100W+)"
            elif cable.max_power_w >= 60:
                charge_tier = "Fast Charging (60W)"
            elif cable.max_power_w >= 27:
                charge_tier = "Standard Fast Charging (27W)"
            elif cable.max_power_w >= 15:
                charge_tier = "Basic Fast Charging (15W)"
            else:
                charge_tier = "Standard Charging"
            lines.append(f"  Charging Tier   : {charge_tier}")

    lines.append("")
    lines.append("=" * 72)
    lines.append("  Tips:")
    lines.append("  - For full USB-C cable analysis, use a USB-C cable (not USB-A)")
    lines.append("  - Quality score considers speed, power delivery, and alt modes")
    lines.append("  - Run with --verbose for detailed hardware information")
    lines.append("  - Use --watch for real-time monitoring mode")
    lines.append("=" * 72)
    lines.append("")

    return "\n".join(lines)


def watch_mode(detector: BaseDetector, interval: int = 5) -> None:
    """Run in continuous monitoring mode."""
    print(f"\n  CableLens Watch Mode - Monitoring every {interval}s (Ctrl+C to stop)")
    print("  " + "=" * 50)

    prev_count = -1
    try:
        while True:
            cables = detector.detect()
            current_count = len(cables)

            timestamp = datetime.now().strftime("%H:%M:%S")

            if current_count != prev_count:
                print(f"\n  [{timestamp}] Device change detected: {current_count} device(s)")
                for cable in cables:
                    print(f"    - {cable.port_name} | {cable.connection_type} | "
                          f"{cable.speed} | {cable.quality_score}/100")
                prev_count = current_count
            else:
                print(f"\r  [{timestamp}] Monitoring... {current_count} device(s)  ", end="", flush=True)

            time.sleep(interval)
    except KeyboardInterrupt:
        print("\n\n  Watch mode stopped.")


def main() -> None:
    """Main entry point for CableLens CLI."""
    parser = argparse.ArgumentParser(
        prog="cablelens",
        description="CableLens - Cross-Platform USB-C Cable Intelligence Detection Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  cablelens                  Detect all USB devices
  cablelens --verbose        Show detailed hardware info
  cablelens --json           Output in JSON format
  cablelens --csv            Output in CSV format
  cablelens --watch          Real-time monitoring mode
  cablelens --watch -i 10    Monitor every 10 seconds
  cablelens --output report  Save report to report.json
        """,
    )

    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Show detailed hardware information (VID, PID, serial, etc.)",
    )
    parser.add_argument(
        "-f", "--format",
        choices=["table", "json", "csv"],
        default="table",
        help="Output format (default: table)",
    )
    parser.add_argument(
        "-o", "--output",
        type=str,
        default=None,
        help="Save output to file (extension determines format: .json, .csv, .txt)",
    )
    parser.add_argument(
        "-w", "--watch",
        action="store_true",
        help="Enable real-time monitoring mode",
    )
    parser.add_argument(
        "-i", "--interval",
        type=int,
        default=5,
        help="Monitoring interval in seconds (default: 5, used with --watch)",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"CableLens v{__version__}",
    )

    args = parser.parse_args()

    # Get platform-specific detector
    try:
        detector = get_detector()
    except OSError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    # Watch mode
    if args.watch:
        watch_mode(detector, args.interval)
        return

    # Single detection
    cables = detector.detect()

    # Determine output format
    fmt = args.format
    if args.output:
        ext = Path(args.output).suffix.lower()
        if ext == ".json":
            fmt = "json"
        elif ext == ".csv":
            fmt = "csv"
        else:
            fmt = "table"

    output = format_output(cables, format_type=fmt, verbose=args.verbose)

    # Save to file or print
    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(output, encoding="utf-8")
        print(f"Report saved to: {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()
