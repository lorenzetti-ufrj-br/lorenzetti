"""
Readout.py - Fixed, typed, shareable calorimeter cell readout definitions for GeoKernel.

Separates physical cell segmentation geometry (shared across GALTIC, ATLAS, and future
detectors) from optional ATLAS hardware identifier metadata (AtlasReadoutId).
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional

__all__ = [
    "ReadoutType",
    "AtlasReadoutId",
    "CellReadout",
    "GridReadout",
    "BoxRZReadout",
    "AccordionReadout",
    "WheelCompartmentReadout",
    "WedgeModuleReadout",
    "TubeElectrodeReadout",
]


class ReadoutType(str, Enum):
    """Supported calorimeter cell readout geometries."""

    GRID = "GRID"
    BOX_RZ = "BOX_RZ"
    WEDGE_MODULE = "WEDGE_MODULE"
    ACCORDION = "ACCORDION"
    WHEEL_COMPARTMENT = "WHEEL_COMPARTMENT"
    TUBE_ELECTRODE = "TUBE_ELECTRODE"


@dataclass
class AtlasReadoutId:
    """Optional ATLAS hardware identifier metadata (used only for ATLAS free-running HITS)."""

    # LAr identifiers (EMB / EMEC / HEC)
    BarrelEc: int = 0
    LArSampling: int = 0
    LArRegion: int = 0
    LArPart: int = 1
    EtaIndex: List[int] = field(default_factory=list)

    # Tile identifiers
    Section: List[int] = field(default_factory=list)
    Tower: List[int] = field(default_factory=list)
    TileSampling: List[int] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.BarrelEc = int(self.BarrelEc)
        self.LArSampling = int(self.LArSampling)
        self.LArRegion = int(self.LArRegion)
        self.LArPart = int(self.LArPart)
        self.EtaIndex = [int(x) for x in self.EtaIndex]
        self.Section = [int(x) for x in self.Section]
        self.Tower = [int(x) for x in self.Tower]
        self.TileSampling = [int(x) for x in self.TileSampling]


@dataclass
class CellReadout:
    """Base contract shared by every calorimeter sampling layer."""

    Type: ReadoutType
    EtaBins: List[float] = field(default_factory=list)
    PhiBins: List[float] = field(default_factory=list)
    PhiShift: float = 0.0
    Segment: int = 0
    AtlasId: Optional[AtlasReadoutId] = None

    def __post_init__(self) -> None:
        self.EtaBins = [float(x) for x in self.EtaBins]
        self.PhiBins = [float(x) for x in self.PhiBins]
        self.PhiShift = float(self.PhiShift)
        self.Segment = int(self.Segment)


@dataclass
class GridReadout(CellReadout):
    """Regular (eta, phi) bin grid (GALTIC default and universal fallback)."""

    Type: ReadoutType = field(default=ReadoutType.GRID, init=False)


@dataclass
class BoxRZReadout(CellReadout):
    """Cells defined by (r, z) boxes per phi slice (e.g. TileCal)."""

    Type: ReadoutType = field(default=ReadoutType.BOX_RZ, init=False)
    CellEta: List[float] = field(default_factory=list)
    CellDeltaEta: List[float] = field(default_factory=list)
    BoxRMin: List[float] = field(default_factory=list)
    BoxRMax: List[float] = field(default_factory=list)
    BoxZMin: List[float] = field(default_factory=list)
    BoxZMax: List[float] = field(default_factory=list)
    BoxCell: List[int] = field(default_factory=list)
    RCentre: List[float] = field(default_factory=list)
    ZCentre: List[float] = field(default_factory=list)
    NPmt: List[int] = field(default_factory=list)
    SpecialModule: List[int] = field(default_factory=list)
    SpecialNPmt: List[int] = field(default_factory=list)
    UShapePart: int = -1
    UShapeLayer: int = -1
    ReplaceSection: int = 0
    ReplaceTower: int = 0
    ReplaceSampling: int = 0
    ReplaceRCentre: float = 0.0
    ReplaceZCentre: float = 0.0
    ReplaceCollectionKey: str = ""
    ReplaceHashBase: int = 0

    def __post_init__(self) -> None:
        super().__post_init__()
        self.CellEta = [float(x) for x in self.CellEta]
        self.CellDeltaEta = [float(x) for x in self.CellDeltaEta]
        self.BoxRMin = [float(x) for x in self.BoxRMin]
        self.BoxRMax = [float(x) for x in self.BoxRMax]
        self.BoxZMin = [float(x) for x in self.BoxZMin]
        self.BoxZMax = [float(x) for x in self.BoxZMax]
        self.BoxCell = [int(x) for x in self.BoxCell]
        self.RCentre = [float(x) for x in self.RCentre]
        self.ZCentre = [float(x) for x in self.ZCentre]
        self.NPmt = [int(x) for x in self.NPmt]
        self.SpecialModule = [int(x) for x in self.SpecialModule]
        self.SpecialNPmt = [int(x) for x in self.SpecialNPmt]
        self.UShapePart = int(self.UShapePart)
        self.UShapeLayer = int(self.UShapeLayer)
        self.ReplaceSection = int(self.ReplaceSection)
        self.ReplaceTower = int(self.ReplaceTower)
        self.ReplaceSampling = int(self.ReplaceSampling)
        self.ReplaceRCentre = float(self.ReplaceRCentre)
        self.ReplaceZCentre = float(self.ReplaceZCentre)
        self.ReplaceHashBase = int(self.ReplaceHashBase)


@dataclass
class AccordionReadout(CellReadout):
    """Barrel accordion cells (e.g. ATLAS EMB and presamplers)."""

    Type: ReadoutType = field(default=ReadoutType.ACCORDION, init=False)
    CellEta: List[float] = field(default_factory=list)
    CellDeltaEta: List[float] = field(default_factory=list)
    EmbMode: int = 0
    EmbSampling: int = 0
    EmbRegion: int = 0
    EmbZShift: float = 0.0
    PsbR0: float = 0.0
    EmbSampSeg: bool = False

    def __post_init__(self) -> None:
        super().__post_init__()
        self.CellEta = [float(x) for x in self.CellEta]
        self.CellDeltaEta = [float(x) for x in self.CellDeltaEta]
        self.EmbMode = int(self.EmbMode)
        self.EmbSampling = int(self.EmbSampling)
        self.EmbRegion = int(self.EmbRegion)
        self.EmbZShift = float(self.EmbZShift)
        self.PsbR0 = float(self.PsbR0)
        self.EmbSampSeg = bool(self.EmbSampSeg)


@dataclass
class WheelCompartmentReadout(CellReadout):
    """Endcap wheel compartments with z-separators (e.g. ATLAS EMEC)."""

    Type: ReadoutType = field(default=ReadoutType.WHEEL_COMPARTMENT, init=False)
    CellEta: List[float] = field(default_factory=list)
    CellDeltaEta: List[float] = field(default_factory=list)
    EmecCompartment: int = 0
    EmecEtaScale: float = 0.0
    EmecEtaOffset: float = 0.0
    EmecMaxEta: int = 0
    EmecFocalShift: float = 0.0
    EmecZSep12: List[int] = field(default_factory=list)
    EmecZSep23: List[int] = field(default_factory=list)
    EmecZInner: List[int] = field(default_factory=list)
    EmecWheelRMin: List[float] = field(default_factory=list)
    EmecWheelRMax: List[float] = field(default_factory=list)
    EmecWheelZMin: List[float] = field(default_factory=list)
    EmecWheelZMax: List[float] = field(default_factory=list)

    def __post_init__(self) -> None:
        super().__post_init__()
        self.CellEta = [float(x) for x in self.CellEta]
        self.CellDeltaEta = [float(x) for x in self.CellDeltaEta]
        self.EmecCompartment = int(self.EmecCompartment)
        self.EmecEtaScale = float(self.EmecEtaScale)
        self.EmecEtaOffset = float(self.EmecEtaOffset)
        self.EmecMaxEta = int(self.EmecMaxEta)
        self.EmecFocalShift = float(self.EmecFocalShift)
        self.EmecZSep12 = [int(x) for x in self.EmecZSep12]
        self.EmecZSep23 = [int(x) for x in self.EmecZSep23]
        self.EmecZInner = [int(x) for x in self.EmecZInner]
        self.EmecWheelRMin = [float(x) for x in self.EmecWheelRMin]
        self.EmecWheelRMax = [float(x) for x in self.EmecWheelRMax]
        self.EmecWheelZMin = [float(x) for x in self.EmecWheelZMin]
        self.EmecWheelZMax = [float(x) for x in self.EmecWheelZMax]


@dataclass
class WedgeModuleReadout(CellReadout):
    """Endcap wedge modules in phi with (r, z) boxes (e.g. ATLAS HEC)."""

    Type: ReadoutType = field(default=ReadoutType.WEDGE_MODULE, init=False)
    CellEta: List[float] = field(default_factory=list)
    CellDeltaEta: List[float] = field(default_factory=list)
    BoxRMin: List[float] = field(default_factory=list)
    BoxRMax: List[float] = field(default_factory=list)
    BoxZMin: List[float] = field(default_factory=list)
    BoxZMax: List[float] = field(default_factory=list)
    BoxCell: List[int] = field(default_factory=list)
    RadiusModules: int = 32

    def __post_init__(self) -> None:
        super().__post_init__()
        self.CellEta = [float(x) for x in self.CellEta]
        self.CellDeltaEta = [float(x) for x in self.CellDeltaEta]
        self.BoxRMin = [float(x) for x in self.BoxRMin]
        self.BoxRMax = [float(x) for x in self.BoxRMax]
        self.BoxZMin = [float(x) for x in self.BoxZMin]
        self.BoxZMax = [float(x) for x in self.BoxZMax]
        self.BoxCell = [int(x) for x in self.BoxCell]
        self.RadiusModules = int(self.RadiusModules)


@dataclass
class TubeElectrodeReadout(CellReadout):
    """Tubular electrode array grouped into tiles (e.g. ATLAS FCal)."""

    Type: ReadoutType = field(default=ReadoutType.TUBE_ELECTRODE, init=False)
    Module: int = 0
    Side: int = 1
    GapVolume: str = ""
    CopyEtaIndex: List[int] = field(default_factory=list)
    CopyPhiIndex: List[int] = field(default_factory=list)
    CopyEta: List[float] = field(default_factory=list)
    CopyPhi: List[float] = field(default_factory=list)
    CopyDeltaEta: List[float] = field(default_factory=list)
    CopyDeltaPhi: List[float] = field(default_factory=list)
    CopyI: List[int] = field(default_factory=list)
    CopyJ: List[int] = field(default_factory=list)
    X: List[float] = field(default_factory=list)
    Y: List[float] = field(default_factory=list)

    def __post_init__(self) -> None:
        super().__post_init__()
        self.Module = int(self.Module)
        self.Side = int(self.Side)
        self.CopyEtaIndex = [int(x) for x in self.CopyEtaIndex]
        self.CopyPhiIndex = [int(x) for x in self.CopyPhiIndex]
        self.CopyEta = [float(x) for x in self.CopyEta]
        self.CopyPhi = [float(x) for x in self.CopyPhi]
        self.CopyDeltaEta = [float(x) for x in self.CopyDeltaEta]
        self.CopyDeltaPhi = [float(x) for x in self.CopyDeltaPhi]
        self.CopyI = [int(x) for x in self.CopyI]
        self.CopyJ = [int(x) for x in self.CopyJ]
        self.X = [float(x) for x in self.X]
        self.Y = [float(x) for x in self.Y]
