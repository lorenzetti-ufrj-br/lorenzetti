"""
MagFieldFlags module.

Provides dataclass-based steering flags and mode enum for realistic detector
magnetic field configuration (shared by GALTIC and ATLAS).
"""

from dataclasses import dataclass
from enum import Enum
from typing import Any, Optional
import os

from GaugiKernel import JobFlags

__all__ = ["MagFieldMode", "MagFieldFlags"]


class MagFieldMode(str, Enum):
    """Supported physical magnetic field configurations."""

    NONE = "NONE"            # No magnetic field
    SOLENOID = "SOLENOID"    # Realistic finite cylindrical solenoid (Biot-Savart R-Z table)
    ATLAS_MAP = "ATLAS_MAP"  # Full 3D ATLAS ROOT field map (AtlasFieldMap)

    @classmethod
    def fromstring(cls, value: "MagFieldMode | str") -> "MagFieldMode":
        if isinstance(value, cls):
            return value
        normalized = str(value).strip().upper()
        for member in cls:
            if member.value == normalized:
                return member
        raise ValueError(
            f"Unsupported MagFieldMode={value!r}. Expected one of {[m.value for m in cls]}."
        )


@dataclass(init=False)
class MagFieldFlags(JobFlags):
    """Steering flags for detector magnetic field configuration."""

    # Active magnetic field model (NONE, SOLENOID, or ATLAS_MAP)
    Mode: Optional[MagFieldMode] = None

    # Central axial field Bz(0, 0) in Tesla (used by SOLENOID)
    FieldBz: float = 2.0

    # Coil inner radius in mm (used by SOLENOID; matches GALTIC v2 inner cryostat wall)
    SolenoidRIn: float = 1200.0

    # Coil outer radius in mm (used by SOLENOID)
    SolenoidROut: float = 1250.0

    # Coil half-length in mm (used by SOLENOID)
    SolenoidHalfZ: float = 2650.0

    # Radial evaluation envelope in mm (field returns 0 beyond this radius)
    FieldRMax: float = 4500.0

    # Longitudinal |z| evaluation envelope in mm (field returns 0 beyond |z|)
    FieldZMax: float = 6500.0

    # Path to ATLAS 3D field map ROOT file (used by ATLAS_MAP; falls back to LORENZETTI_FIELD_MAP)
    AtlasFieldMap: str = ""

    # Evaluate ATLAS_MAP in the whole world with MuonsOnly SwitchingFieldManager in EMB1-3
    AtlasFullField: bool = False

    @classmethod
    def resolved_mode(cls) -> MagFieldMode:
        """Returns the normalized MagFieldMode (defaults to NONE when unset)."""
        if cls.Mode is None:
            return MagFieldMode.NONE
        return MagFieldMode.fromstring(cls.Mode)

    @classmethod
    def resolved_atlas_map(cls) -> str:
        """Returns the configured ATLAS field map path or LORENZETTI_FIELD_MAP env var."""
        return cls.AtlasFieldMap or os.environ.get("LORENZETTI_FIELD_MAP", "")

    @classmethod
    def apply_defaults(cls, Detector: Any = "GALTIC") -> None:
        """Applies detector-aware defaults without overwriting user overrides."""
        from GeoKernel.DetectorFlags import DetectorType

        is_atlas = DetectorType.fromstring(Detector) == DetectorType.ATLAS
        if cls.Mode is None:
            cls.Mode = MagFieldMode.SOLENOID if is_atlas else MagFieldMode.NONE
        else:
            cls.Mode = MagFieldMode.fromstring(cls.Mode)
