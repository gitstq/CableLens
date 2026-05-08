"""
CableLens - Platform detection utilities.
Provides cross-platform system information gathering capabilities.
"""

import os
import platform
import subprocess
from dataclasses import dataclass
from typing import Optional


@dataclass
class SystemProfile:
    """System profile information for cable detection context."""
    os_name: str
    os_version: str
    os_release: str
    machine_arch: str
    processor: str
    hostname: str
    python_version: str
    has_usb_c_support: bool
    has_thunderbolt_support: bool
    has_pd_support: bool
    notes: str


def get_system_profile() -> SystemProfile:
    """Gather comprehensive system profile information."""
    system = platform.system()
    release = platform.release()
    version = platform.version()
    machine = platform.machine()
    processor = platform.processor()
    hostname = platform.node()
    py_ver = platform.python_version()

    usb_c = False
    thunderbolt = False
    pd = False
    notes = ""

    if system == "Darwin":
        # macOS
        usb_c = True
        thunderbolt = True
        pd = True
        mac_ver = _get_macos_version()
        if mac_ver:
            notes = f"macOS {mac_ver}"
            # Intel Macs have Thunderbolt 3, Apple Silicon have USB4
            if machine == "arm64":
                notes += " (Apple Silicon - USB4 native)"
                thunderbolt = True
            else:
                notes += " (Intel - Thunderbolt 3)"

    elif system == "Linux":
        # Linux
        usb_c = _check_linux_usb_c()
        thunderbolt = _check_linux_thunderbolt()
        pd = _check_linux_pd()
        kernel_ver = release
        distro = _get_linux_distro()
        notes = f"Kernel {kernel_ver}"
        if distro:
            notes = f"{distro} | {notes}"
        if usb_c:
            notes += " | Type-C subsystem available"
        if pd:
            notes += " | PD support detected"

    elif system == "Windows":
        # Windows
        win_ver = _get_windows_version()
        notes = win_ver
        # Windows 10 1809+ and Windows 11 have USB-C support
        try:
            major = int(release.split(".")[0])
            if major >= 10:
                usb_c = True
                pd = True
                notes += " | USB-C support available"
        except (ValueError, IndexError):
            pass

    return SystemProfile(
        os_name=system,
        os_version=version,
        os_release=release,
        machine_arch=machine,
        processor=processor or "N/A",
        hostname=hostname,
        python_version=py_ver,
        has_usb_c_support=usb_c,
        has_thunderbolt_support=thunderbolt,
        has_pd_support=pd,
        notes=notes,
    )


def _get_macos_version() -> Optional[str]:
    """Get macOS version string."""
    try:
        result = subprocess.run(
            ["sw_vers", "-productVersion"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return None


def _get_linux_distro() -> Optional[str]:
    """Get Linux distribution name."""
    try:
        if os.path.exists("/etc/os-release"):
            with open("/etc/os-release") as f:
                for line in f:
                    if line.startswith("PRETTY_NAME="):
                        return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return None


def _check_linux_usb_c() -> bool:
    """Check if Linux system has USB-C (Type-C) subsystem."""
    return os.path.exists("/sys/class/typec")


def _check_linux_thunderbolt() -> bool:
    """Check if Linux system has Thunderbolt support."""
    return os.path.exists("/sys/bus/thunderbolt")


def _check_linux_pd() -> bool:
    """Check if Linux system has USB Power Delivery support."""
    # Check for TCPC (Type-C Port Controller) devices
    tcpc_path = "/sys/class/typec"
    if os.path.exists(tcpc_path):
        try:
            for entry in os.listdir(tcpc_path):
                port_path = os.path.join(tcpc_path, entry)
                if os.path.exists(os.path.join(port_path, "power_role")):
                    return True
        except OSError:
            pass
    return False


def _get_windows_version() -> str:
    """Get detailed Windows version information."""
    try:
        result = subprocess.run(
            ["cmd", "/c", "ver"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return f"Windows {platform.release()}"
