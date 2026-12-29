"""
CaloHitFlags module.

Provides dataclass-based steering flags for calorimeter hit simulation,
energy response models, and free-running ATLAS format hits.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional
import os

from GaugiKernel import JobFlags
from GeoKernel.DetectorFlags import DetectorType

__all__ = ["CaloHitFlags", "FreeRunningFlags"]


@dataclass(init=False)
class CaloHitFlags(JobFlags):
    """
    Steering flags for hit creation and energy response.
    """

    # Keep only energy deposited in active media (auto-populates SkipMaterials with absorber/passive media)
    ActiveEnergyOnly: Optional[bool] = None

    # Apply Birks' law saturation correction to scintillator and liquid argon energy deposits
    DoBirksLaw: Optional[bool] = None

    # Use time-of-flight (TOF) corrected global time for bunch-crossing assignment
    DoTofCorrection: Optional[bool] = None

    # Simulate two photomultiplier tubes (PMTs) per Tile calorimeter cell (dual readout)
    DoTileDualReadout: Optional[bool] = None

    # Energy sharing model between Tile PMTs ('ushape' for realistic light guide response or 'linear')
    TilePmtSplit: str = "ushape"

    # Save all calorimeter hits regardless of Region of Interest (RoI) bounds
    SaveAllHits: bool = False

    @classmethod
    def apply_defaults(cls, Detector: DetectorType = DetectorType.ATLAS) -> None:
        """Applies defaults based on DetectorType."""
        is_atlas = DetectorType.fromstring(Detector) == DetectorType.ATLAS
        if cls.ActiveEnergyOnly is None:
            cls.ActiveEnergyOnly = is_atlas
        if cls.DoBirksLaw is None:
            cls.DoBirksLaw = is_atlas
        if cls.DoTofCorrection is None:
            cls.DoTofCorrection = is_atlas
        if cls.DoTileDualReadout is None:
            cls.DoTileDualReadout = is_atlas


@dataclass(init=False)
class FreeRunningFlags(JobFlags):
    """
    Steering flags for ATLAS free-running hit generation.
    """

    # Write calorimeter hits in ATLAS HITS ntuple layout (CollectionTree)
    Enable: bool = False

    # Compress and filter LAr hits exactly as Athena FilterHit_tf without tglobal branches
    AtlasFormat: bool = False

    # Retain standard HIT stream and write free-running hits alongside in FreeRunningTree
    KeepHits: bool = False

    # Record raw energy per Geant4 step without grouping into ATLAS time bins
    NoBinning: bool = False

    # Enable ported Athena 23.0.14 charge collection and electric field model for EMEC
    DoEmecChargeCollection: bool = False

    # Path to EMEC calibration tables CSV file
    EmecTables: str = ""

    # Path to EMEC electric field map file (ec.fieldzv03)
    EmecFieldMap: str = ""

    # Path to EMEC high-voltage map file (hv_emec_map_v02.dat)
    EmecHVMap: str = ""

    @classmethod
    def writes_standard_hits(cls) -> bool:
        """True when RootStreamHITMaker should write the standard Lorenzetti HIT tree."""
        return (not cls.Enable) or cls.KeepHits

    @classmethod
    def ntuple_name(cls) -> str:
        """Target TTree name for CaloFreeRunningHitWriter."""
        return "FreeRunningTree" if cls.KeepHits else "CollectionTree"

    @classmethod
    def apply_defaults(cls, Detector: DetectorType = DetectorType.ATLAS) -> None:
        """Resolves EMEC data paths if charge collection is enabled."""
        is_atlas = DetectorType.fromstring(Detector) == DetectorType.ATLAS
        data_dir = cls.get_data_dir()
        if not cls.EmecTables:
            cls.EmecTables = os.path.join(data_dir, "emec_tables_atlas_p2_run4_01_01_00.csv") if data_dir else ""
        if not cls.EmecFieldMap:
            cls.EmecFieldMap = os.path.join(data_dir, "ec.fieldzv03") if data_dir else ""
        if not cls.EmecHVMap:
            cls.EmecHVMap = os.path.join(data_dir, "hv_emec_map_v02.dat") if data_dir else ""

        if cls.Enable and is_atlas:
            from G4Kernel import G4Flags
            CaloHitFlags.ActiveEnergyOnly = True
            CaloHitFlags.DoBirksLaw = True
            CaloHitFlags.DoTileDualReadout = True
            CaloHitFlags.TilePmtSplit = "ushape"
            G4Flags.NeutronTimeCut = 150.0

    @classmethod
    def get_data_dir(cls) -> str:
        """Finds the geometry v2 data directory containing EMEC tables and maps."""
        for p in (
            os.environ.get("LORENZETTI_ATLAS_DATA_DIR"),
            os.environ.get("LORENZETTI_GEOV2_DATA_DIR"),
            os.environ.get("LORENZETTI_GEOMETRY_V2_DATA_DIR"),
            os.environ.get("LORENZETTI_GEOMETRY_DATA_DIR"),
            str(Path(__file__).resolve().parents[4] / "geometry" / "ATLAS" / "data"),
            str(Path(__file__).resolve().parents[4] / "geometry" / "GeoV2" / "data"),
        ):
            if p and os.path.isdir(p):
                return p
        return ""
