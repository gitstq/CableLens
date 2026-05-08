"""
CableLens - Quality scoring engine for USB-C cables.
Provides intelligent cable quality assessment and recommendations.
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class QualityAssessment:
    """Detailed quality assessment for a USB-C cable."""
    overall_score: int = 0
    overall_label: str = ""
    speed_score: int = 0
    speed_label: str = ""
    power_score: int = 0
    power_label: str = ""
    versatility_score: int = 0
    versatility_label: str = ""
    recommendations: list = field(default_factory=list)
    warnings: list = field(default_factory=list)


def assess_cable_quality(
    speed_gbps: float = 0,
    speed_name: str = "",
    power_delivery: bool = False,
    max_power_w: float = 0,
    current_ma: int = 0,
    alt_modes: Optional[list] = None,
    data_roles: Optional[list] = None,
    power_roles: Optional[list] = None,
    connection_type: str = "",
) -> QualityAssessment:
    """
    Perform comprehensive quality assessment of a USB-C cable.

    Args:
        speed_gbps: Maximum data speed in Gbps
        speed_name: Human-readable speed name
        power_delivery: Whether Power Delivery is supported
        max_power_w: Maximum power in watts
        current_ma: Maximum current in mA
        alt_modes: List of supported alternate modes
        data_roles: List of supported data roles
        power_roles: List of supported power roles
        connection_type: Type of connection (USB-C, Thunderbolt, etc.)

    Returns:
        QualityAssessment with detailed scoring and recommendations
    """
    assessment = QualityAssessment()
    alt_modes = alt_modes or []
    data_roles = data_roles or []
    power_roles = power_roles or []

    # === Speed Scoring (0-35 points) ===
    speed_score = 0
    speed_label = "Unknown"

    if speed_gbps <= 0:
        speed_score = 0
        speed_label = "No Data"
    elif speed_gbps <= 0.48:
        speed_score = 5
        speed_label = "USB 2.0 Speed"
    elif speed_gbps <= 5:
        speed_score = 15
        speed_label = "USB 3.2 Gen 1"
    elif speed_gbps <= 10:
        speed_score = 22
        speed_label = "USB 3.2 Gen 2"
    elif speed_gbps <= 20:
        speed_score = 28
        speed_label = "USB 3.2 Gen 2x2"
    elif speed_gbps <= 40:
        speed_score = 33
        speed_label = "USB4 / TB4"
    else:
        speed_score = 35
        speed_label = "USB4 / TB5 (80Gbps)"

    assessment.speed_score = speed_score
    assessment.speed_label = speed_label

    # === Power Scoring (0-30 points) ===
    power_score = 0
    power_label = "Basic"

    if power_delivery:
        power_score += 10  # PD support base
        power_label = "PD Supported"

        if max_power_w >= 240:
            power_score += 20
            power_label = "PD 3.1 (240W EPR)"
        elif max_power_w >= 100:
            power_score += 17
            power_label = "PD 3.0 (100W)"
        elif max_power_w >= 60:
            power_score += 14
            power_label = "PD (60W)"
        elif max_power_w >= 27:
            power_score += 10
            power_label = "PD (27W)"
        elif max_power_w >= 15:
            power_score += 6
            power_label = "PD (15W)"
        else:
            power_label = "PD (Low Power)"

    elif max_power_w >= 7.5:
        power_score = 5
        power_label = "BC 1.2"

    assessment.power_score = power_score
    assessment.power_label = power_label

    # === Versatility Scoring (0-35 points) ===
    vers_score = 0
    vers_label = "Basic Cable"

    # Alt modes (0-20 points)
    alt_mode_points = {
        "DisplayPort": 8,
        "MHL": 4,
        "HDMI": 8,
        "VirtualLink": 6,
        "Thunderbolt": 10,
        "SOP Supported": 3,
    }
    for mode in alt_modes:
        vers_score += alt_mode_points.get(mode, 2)

    # Data roles (0-8 points)
    has_dfp = "DFP" in data_roles or "Host" in data_roles
    has_ufp = "UFP" in data_roles or "Device" in data_roles
    if has_dfp and has_ufp:
        vers_score += 8
        vers_label = "Dual-Role Data"
    elif has_dfp or has_ufp:
        vers_score += 4
        vers_label = "Single-Role Data"

    # Power roles (0-7 points)
    has_source = "Source" in power_roles
    has_sink = "Sink" in power_roles
    if has_source and has_sink:
        vers_score += 7
        if vers_label == "Dual-Role Data":
            vers_label = "Full-Featured"
        else:
            vers_label = "Dual-Role Power"
    elif has_source or has_sink:
        vers_score += 3

    assessment.versatility_score = min(vers_score, 35)
    assessment.versatility_label = vers_label

    # === Overall Score ===
    overall = speed_score + power_score + assessment.versatility_score
    assessment.overall_score = min(overall, 100)

    if assessment.overall_score >= 80:
        assessment.overall_label = "Excellent"
    elif assessment.overall_score >= 60:
        assessment.overall_label = "Good"
    elif assessment.overall_score >= 40:
        assessment.overall_label = "Average"
    elif assessment.overall_score >= 20:
        assessment.overall_label = "Basic"
    else:
        assessment.overall_label = "Limited"

    # === Recommendations ===
    if speed_gbps <= 0.48:
        assessment.recommendations.append(
            "This cable only supports USB 2.0 speeds. For data transfer, "
            "consider a USB 3.2 Gen 2 (10 Gbps) cable."
        )
    if not power_delivery:
        assessment.recommendations.append(
            "No Power Delivery support detected. A PD-capable cable enables "
            "faster charging and higher power delivery."
        )
    elif max_power_w < 60:
        assessment.recommendations.append(
            f"Current max power is {max_power_w}W. For laptop charging, "
            "a 60W+ PD cable is recommended."
        )
    if not alt_modes:
        assessment.recommendations.append(
            "No alternate modes detected. For video output (DisplayPort/HDMI), "
            "ensure your cable supports the required alt mode."
        )
    if not assessment.recommendations:
        assessment.recommendations.append(
            "This cable appears to be well-equipped for most use cases."
        )

    # === Warnings ===
    if speed_gbps > 0 and speed_gbps < 5 and connection_type == "USB-C":
        assessment.warnings.append(
            "USB-C cable with only USB 2.0 data speed detected. "
            "This is common for charge-only cables."
        )
    if power_delivery and max_power_w > 0 and current_ma < 3000:
        assessment.warnings.append(
            "Low current detected despite PD support. "
            "The cable may be limiting charging speed."
        )
    if assessment.overall_score >= 60 and "USB 2.0" in speed_name:
        assessment.warnings.append(
            "Mixed capability cable: good power/alt-mode support but "
            "limited data speed. Verify this meets your needs."
        )

    return assessment


def format_assessment(assessment: QualityAssessment, cable_name: str = "USB-C Cable") -> str:
    """Format a quality assessment as a human-readable report."""
    lines = []
    lines.append(f"\n  Quality Assessment: {cable_name}")
    lines.append("  " + "-" * 50)

    # Overall score with bar
    bar_len = 20
    filled = int(assessment.overall_score / 100 * bar_len)
    bar = "█" * filled + "░" * (bar_len - filled)
    lines.append(f"  Overall: {bar} {assessment.overall_score}/100 ({assessment.overall_label})")

    # Category scores
    lines.append(f"  Speed:        {assessment.speed_score}/35 - {assessment.speed_label}")
    lines.append(f"  Power:        {assessment.power_score}/30 - {assessment.power_label}")
    lines.append(f"  Versatility:  {assessment.versatility_score}/35 - {assessment.versatility_label}")

    # Recommendations
    if assessment.recommendations:
        lines.append("\n  Recommendations:")
        for rec in assessment.recommendations:
            lines.append(f"    * {rec}")

    # Warnings
    if assessment.warnings:
        lines.append("\n  Warnings:")
        for warn in assessment.warnings:
            lines.append(f"    ! {warn}")

    return "\n".join(lines)
