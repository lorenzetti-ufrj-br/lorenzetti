"""
DetectorFlags.py - Global geometry configuration flags and detector type enum for GeoKernel.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, Union

from GaugiKernel import JobFlags


class DetectorType(str, Enum):
    """Supported top-level detector geometry models in Lorenzetti."""

    GALTIC = "GALTIC"
    ATLAS = "ATLAS"

    @classmethod
    def fromstring(cls, Value: Union["DetectorType", str]) -> "DetectorType":
        """Converts a string or DetectorType into a canonical DetectorType member."""
        if isinstance(Value, cls):
            return Value
        normalized = str(Value).strip().upper()
        try:
            return cls[normalized]
        except KeyError:
            allowed = [m.value for m in cls]
            raise ValueError(
                f"Unknown Detector='{Value}'. Expected one of {allowed} (DetectorType enum)."
            )


@dataclass(init=False)
class DetectorFlags(JobFlags):
    """Global configuration flags for detector geometry selection."""

    Detector: DetectorType = DetectorType.GALTIC
    Version: int = 1

    @classmethod
    def reset(cls) -> None:
        """Resets detector flags to default."""
        cls.Detector = DetectorType.GALTIC
        cls.Version = 1

    @classmethod
    def to_dict(cls) -> Dict[str, Any]:
        """Returns dictionary of detector flags."""
        return {"Detector": cls.Detector.value, "Version": cls.Version}
