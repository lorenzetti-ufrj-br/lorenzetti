"""
DetectorConstructionCfg.py - Centralized factory function for detector instantiation in GeoKernel.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional
import os

from GaugiKernel.DataPath import get_data_root, get_package_data_dir
from magfield.MagFieldFlags import MagFieldFlags, MagFieldMode
from GeoKernel.DetectorFlags import DetectorFlags, DetectorType


AVAILABLE_DETECTORS: Dict[DetectorType, str] = {
    DetectorType.GALTIC: "General Argon Liquid and Tile Integrated Calorimeter (Version=1 canonical / Version=2 compact)",
    DetectorType.ATLAS: "Full High-Fidelity ATLAS Detector (Version=1 declarative JSON)",
}


def get_available_detectors() -> List[DetectorType]:
    """Returns the list of registered DetectorType enum values."""
    return list(AVAILABLE_DETECTORS.keys())


def get_data_dir() -> str:
    """Returns the canonical geometry data directory from build/data (LORENZETTI_DATA_DIR)."""
    repo_root = Path(__file__).resolve().parents[3]
    for candidate in (
        get_package_data_dir("GeoKernel"),
        get_package_data_dir("GALTIC"),
        get_package_data_dir("ATLAS"),
        os.environ.get("LORENZETTI_GEOMETRY_DATA_DIR", ""),
        get_data_root(),
        str(repo_root.parent / "lorenzetti-files" / "calorimeter" / "pulses"),
        str(Path(__file__).resolve().parent.parent / "data"),
    ):
        if candidate and os.path.isdir(candidate):
            return candidate
    return ""


def DetectorConstructionCfg(
    Name: str = "ATLAS",
    Detector: Optional[DetectorType] = None,
    Version: Optional[int] = None,
    CutOnPhi: bool = False,
    GeometryFile: Optional[str] = None,
    CheckOverlaps: bool = False,
) -> Any:
    """Instantiates and returns the configured detector construction object."""
    resolved_version: int = DetectorFlags.Version if Version is None else Version
    if not isinstance(resolved_version, int) or isinstance(resolved_version, bool) or resolved_version not in (1, 2, 3):
        raise ValueError(
            f"Unsupported Version={resolved_version!r}. Expected integer 1, 2, or 3."
        )

    chosen: DetectorType = (
        DetectorType.fromstring(Detector) if Detector is not None else DetectorFlags.Detector
    )

    enable_mag: bool = MagFieldFlags.resolved_enable()
    mag_mode: str = MagFieldFlags.resolved_mode().value
    cut_phi: bool = bool(CutOnPhi)

    if chosen == DetectorType.GALTIC:
        if MagFieldFlags.resolved_mode() == MagFieldMode.ATLAS_MAP:
            raise ValueError(
                "MagFieldMode.ATLAS_MAP is only supported for DetectorType.ATLAS."
            )
        from GALTIC import DetectorConstruction as GalticDetectorConstruction

        return GalticDetectorConstruction(
            Name=Name,
            Version=resolved_version,
            EnableMagneticField=enable_mag,
            CutOnPhi=cut_phi,
            GeometryFile=GeometryFile,
            CheckOverlaps=bool(CheckOverlaps),
        )

    if chosen == DetectorType.ATLAS:
        if resolved_version != 1:
            raise ValueError(
                f"Unsupported ATLAS Version={resolved_version!r}. Expected 1."
            )
        from ATLAS import DetectorConstruction as AtlasDetectorConstruction

        return AtlasDetectorConstruction(
            Name=Name,
            EnableMagneticField=enable_mag,
            MagFieldMode=mag_mode if enable_mag else "",
            FieldBz=MagFieldFlags.FieldBz,
            AtlasFieldMap=MagFieldFlags.resolved_atlas_map(),
            AtlasFullField=bool(MagFieldFlags.AtlasFullField),
            CutOnPhi=cut_phi,
            GeometryFile=GeometryFile,
        )

    raise ValueError(f"Unknown Detector specification: {Detector!r} (resolved: {chosen!r})")
