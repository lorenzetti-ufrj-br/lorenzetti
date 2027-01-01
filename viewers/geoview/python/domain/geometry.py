"""Pure geometry domain models and subsystem classification."""

from typing import List, Optional, Tuple
from pydantic import BaseModel, Field


class ReadoutSegmentBounds(BaseModel):
    """Single eta-segment readout granularity within a calorimeter volume."""

    eta_min: Optional[float] = None
    eta_max: Optional[float] = None
    deta: float
    dphi: float


class VolumeBounds(BaseModel):
    """Normalized cylindrical/polycone bounds for a detector volume."""

    name: str
    group: str
    rmin: float = 0.0
    rmax: float = 0.0
    zmin: float = 0.0
    zmax: float = 0.0
    color: str = "#64748b"
    is_solenoid: bool = False
    has_grid: bool = False
    deta: Optional[float] = None
    dphi: Optional[float] = None
    segments: List[ReadoutSegmentBounds] = Field(default_factory=list)
    eta_bins: List[float] = Field(default_factory=list)
    r_profile: List[Tuple[float, float, float]] = Field(default_factory=list)


class SubsystemGroup(BaseModel):
    """Logical subsystem grouping (EMB, EMEC, TILE, HEC, FCAL, Solenoid, ...)."""

    name: str
    color: str
    visible: bool = True
    volumes: List[str] = Field(default_factory=list)


def classify_volume_group(name: str) -> str:
    """Classifies a detector volume name into a canonical subsystem group."""
    u = name.upper()
    if "SOLENOID" in u or "COIL" in u:
        return "Solenoid"
    if "CRYO" in u or "VESSEL" in u or "VACUUM" in u:
        return "Cryostat"
    if "CRACK" in u or "GAP" in u:
        return "Cracks"
    if "TRACKER" in u or "PIXEL" in u or "SCT" in u or "TRT" in u or "BEAMPIPE" in u:
        return "Tracker"
    if "FCAL" in u:
        return "FCAL"
    if "HEC" in u:
        return "HEC"
    if "EMEC" in u:
        return "EMEC"
    if "TILE" in u or "HAD" in u:
        return "TILE"
    if "EMB" in u or "PSB" in u or "PRESAMPLER" in u or "ECAL" in u:
        return "EMB"
    return "Other"
