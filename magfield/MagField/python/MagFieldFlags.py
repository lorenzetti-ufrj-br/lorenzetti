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
    """Steering flags for detector magnetic field configuration.

    Solenoid coil dimensions (RIn, ROut, HalfZ) and evaluation envelope
    (FieldRMax, FieldZMax) are declared directly on the physical solenoid
    volume (DM::Solenoid) in the detector geometry JSON. These flags provide
    runtime activation and optional overrides.
    """

    # Master switch to enable/disable the magnetic field (defaults: True for ATLAS, False for GALTIC)
    Enable: Optional[bool] = None

    # Active magnetic field model (NONE, SOLENOID, or ATLAS_MAP); None resolves from Enable + geometry JSON
    Mode: Optional[MagFieldMode] = None

    # Optional runtime override for central axial field Bz(0, 0) in Tesla (None = use geometry JSON)
    FieldBz: Optional[float] = None

    # Path to ATLAS 3D field map ROOT file (used by ATLAS_MAP; falls back to LORENZETTI_FIELD_MAP)
    AtlasFieldMap: str = ""

    # Evaluate ATLAS_MAP in the whole world with MuonsOnly SwitchingFieldManager in EMB1-3
    AtlasFullField: bool = False

    @classmethod
    def resolved_mode(cls) -> MagFieldMode:
        """Returns the normalized MagFieldMode (defaults to NONE when disabled/unset)."""
        if cls.Mode is not None:
            return MagFieldMode.fromstring(cls.Mode)
        if cls.Enable:
            return MagFieldMode.SOLENOID
        return MagFieldMode.NONE

    @classmethod
    def resolved_enable(cls) -> bool:
        """Returns whether the magnetic field is enabled."""
        return cls.resolved_mode() != MagFieldMode.NONE

    @classmethod
    def resolved_atlas_map(cls) -> str:
        """Returns the configured ATLAS field map path or LORENZETTI_FIELD_MAP env var."""
        return cls.AtlasFieldMap or os.environ.get("LORENZETTI_FIELD_MAP", "")

    @classmethod
    def apply_defaults(cls, Detector: Any = "GALTIC") -> None:
        """Applies detector-aware defaults without overwriting user overrides."""
        from GeoKernel.DetectorFlags import DetectorType

        is_atlas = DetectorType.fromstring(Detector) == DetectorType.ATLAS
        if cls.Mode is not None:
            cls.Mode = MagFieldMode.fromstring(cls.Mode)
            if cls.Enable is None:
                cls.Enable = cls.Mode != MagFieldMode.NONE
            elif not cls.Enable:
                cls.Mode = MagFieldMode.NONE
        else:
            if cls.Enable is None:
                cls.Enable = is_atlas
            cls.Mode = MagFieldMode.SOLENOID if cls.Enable else MagFieldMode.NONE
