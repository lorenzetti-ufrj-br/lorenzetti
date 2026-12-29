"""
Layer.py - Fluent subdetector builders for GALTIC built on top of GeoKernel primitives.

Re-exports the canonical primitives (Plates, ProductionCuts, ReadoutSegment,
CaloSamplingLayer, DeadMaterialVolume) from GeoKernel.Layer and provides
GALTIC-specific fluent builders without hardcoded electronic defaults or
Optimal Filter weight vectors.
"""

from typing import Any, Dict, List, Optional, Tuple
import numpy as np

from CaloCell.CaloDefs import CaloSampling, Detector
from GeoKernel.Layer import (
    Plates,
    ProductionCuts,
    ReadoutSegment,
    CaloSamplingLayer,
    DeadMaterialVolume,
)

__all__ = [
    "Plates",
    "ProductionCuts",
    "ReadoutSegment",
    "CaloSamplingLayer",
    "DeadMaterialVolume",
    "LArBarrelBuilder",
    "TileCalBuilder",
    "LArEMECBuilder",
    "HECBuilder",
    "DeadMaterialBuilder",
]


def _validate_electronics(
    Name: str,
    ShaperFile: str,
    NSamples: Optional[int],
    BunchIdStart: Optional[int],
    BunchIdEnd: Optional[int],
    StartSamplingBC: Optional[int],
    OFWeightsEnergy: Optional[List[float]],
    OFWeightsTime: Optional[List[float]],
) -> None:
    """Validates that all electronics and Optimal Filter parameters were explicitly supplied."""
    if not ShaperFile:
        raise ValueError(f"[{Name}] ShaperFile must be explicitly configured via .electronics(...).")
    if NSamples is None or NSamples <= 0:
        raise ValueError(f"[{Name}] NSamples must be a positive integer configured via .electronics(...).")
    if BunchIdStart is None or BunchIdEnd is None or StartSamplingBC is None:
        raise ValueError(
            f"[{Name}] BunchIdStart, BunchIdEnd, and StartSamplingBC must be configured via .electronics(...)."
        )
    if not OFWeightsEnergy or len(OFWeightsEnergy) != NSamples:
        raise ValueError(
            f"[{Name}] OFWeightsEnergy must have exactly NSamples={NSamples} entries "
            f"(got {0 if not OFWeightsEnergy else len(OFWeightsEnergy)})."
        )
    if not OFWeightsTime or len(OFWeightsTime) != NSamples:
        raise ValueError(
            f"[{Name}] OFWeightsTime must have exactly NSamples={NSamples} entries "
            f"(got {0 if not OFWeightsTime else len(OFWeightsTime)})."
        )


class LArBarrelBuilder:
    """Fluent builder for LAr Electromagnetic Barrel (EMB) sampling layers."""

    def __init__(self, Name: str, Sampling: CaloSampling) -> None:
        self._name = Name
        self._sampling = Sampling
        self._rmin, self._rmax, self._z_size = 0.0, 0.0, 0.0
        self._nof_layers, self._absorber_th, self._gap_th = 0, 0.0, 0.0
        self._absorber_mat, self._gap_mat = "G4_Pb", "liquidArgon"
        self._delta_eta, self._delta_phi, self._phi_shift = 0.025, np.pi / 32.0, -np.pi / 1024.0
        self._noise: float = 0.0
        self._pulse_file: str = ""
        self._n_samples: Optional[int] = None
        self._bunch_id_start: Optional[int] = None
        self._bunch_id_end: Optional[int] = None
        self._start_sampling_bc: Optional[int] = None
        self._of_weights_energy: Optional[List[float]] = None
        self._of_weights_time: Optional[List[float]] = None

    def radii(self, RMin: float, RMax: float) -> "LArBarrelBuilder":
        self._rmin, self._rmax = float(RMin), float(RMax)
        return self

    def z_length(self, ZSize: float) -> "LArBarrelBuilder":
        self._z_size = float(ZSize)
        return self

    def segmentation(
        self, NofLayers: int, AbsorberThickness: float, GapThickness: float
    ) -> "LArBarrelBuilder":
        self._nof_layers = int(NofLayers)
        self._absorber_th = float(AbsorberThickness)
        self._gap_th = float(GapThickness)
        return self

    def materials(self, Absorber: str = "G4_Pb", Gap: str = "liquidArgon") -> "LArBarrelBuilder":
        """Sets the absorber and gap material names."""
        self._absorber_mat, self._gap_mat = str(Absorber), str(Gap)
        return self

    def granularity(
        self, DeltaEta: float, DeltaPhi: float, PhiShift: float = -np.pi / 1024.0
    ) -> "LArBarrelBuilder":
        self._delta_eta, self._delta_phi, self._phi_shift = (
            float(DeltaEta),
            float(DeltaPhi),
            float(PhiShift),
        )
        return self

    def electronics(
        self,
        Noise: float,
        ShaperFile: str,
        NSamples: int,
        BunchIdStart: int,
        BunchIdEnd: int,
        StartSamplingBC: int,
        OFWeightsEnergy: List[float],
        OFWeightsTime: List[float],
    ) -> "LArBarrelBuilder":
        self._noise = float(Noise)
        self._pulse_file = str(ShaperFile)
        self._n_samples = int(NSamples)
        self._bunch_id_start = int(BunchIdStart)
        self._bunch_id_end = int(BunchIdEnd)
        self._start_sampling_bc = int(StartSamplingBC)
        self._of_weights_energy = [float(w) for w in OFWeightsEnergy]
        self._of_weights_time = [float(w) for w in OFWeightsTime]
        return self

    def build(self) -> CaloSamplingLayer:
        _validate_electronics(
            Name=self._name,
            ShaperFile=self._pulse_file,
            NSamples=self._n_samples,
            BunchIdStart=self._bunch_id_start,
            BunchIdEnd=self._bunch_id_end,
            StartSamplingBC=self._start_sampling_bc,
            OFWeightsEnergy=self._of_weights_energy,
            OFWeightsTime=self._of_weights_time,
        )
        parts = self._name.split("::")
        samp_name = "_".join(parts[1:]) if len(parts) > 1 else parts[0]
        return CaloSamplingLayer(
            Name=self._name,
            CollectionKey=f"Collection_{samp_name}",
            Sampling=self._sampling,
            Detector=Detector.TTEM,
            RMin=self._rmin,
            RMax=self._rmax,
            ZSize=self._z_size,
            NofLayers=self._nof_layers,
            AbsorberThickness=self._absorber_th,
            GapThickness=self._gap_th,
            AbsorberMaterial=self._absorber_mat,
            GapMaterial=self._gap_mat,
            Plates=Plates.Horizontal,
            DeltaEta=self._delta_eta,
            DeltaPhi=self._delta_phi,
            PhiShift=self._phi_shift,
            Noise=self._noise,
            ShaperFile=self._pulse_file,
            NSamples=int(self._n_samples),
            BunchIdStart=int(self._bunch_id_start),
            BunchIdEnd=int(self._bunch_id_end),
            StartSamplingBC=int(self._start_sampling_bc),
            OFWeightsEnergy=list(self._of_weights_energy),
            OFWeightsTime=list(self._of_weights_time),
            DataPackage="GALTIC",
        )


class TileCalBuilder:
    """Fluent builder for TileCal Scintillator Calorimeter sampling layers."""

    def __init__(self, Name: str, Sampling: CaloSampling) -> None:
        self._name = Name
        self._sampling = Sampling
        self._rmin, self._rmax, self._z_size = 0.0, 0.0, 0.0
        self._center = (0.0, 0.0, 0.0)
        self._delta_eta, self._delta_phi = 0.1, np.pi / 32.0
        self._nof_layers, self._absorber_th, self._gap_th = 0, 0.0, 0.0
        self._absorber_mat, self._gap_mat = "G4_Fe", "PLASTIC SCINTILLATOR"
        self._plates = Plates.Horizontal
        self._noise: float = 0.0
        self._pulse_file: str = ""
        self._n_samples: Optional[int] = None
        self._bunch_id_start: Optional[int] = None
        self._bunch_id_end: Optional[int] = None
        self._start_sampling_bc: Optional[int] = None
        self._of_weights_energy: Optional[List[float]] = None
        self._of_weights_time: Optional[List[float]] = None

    def radii(self, RMin: float, RMax: float) -> "TileCalBuilder":
        self._rmin, self._rmax = float(RMin), float(RMax)
        return self

    def length_and_center(self, ZSize: float, ZCenter: float = 0.0) -> "TileCalBuilder":
        self._z_size, self._center = float(ZSize), (0.0, 0.0, float(ZCenter))
        return self

    def segmentation(
        self, NofLayers: int, AbsorberThickness: float, GapThickness: float
    ) -> "TileCalBuilder":
        """Sets the number of layers and plate thicknesses."""
        self._nof_layers = int(NofLayers)
        self._absorber_th = float(AbsorberThickness)
        self._gap_th = float(GapThickness)
        return self

    def materials(
        self,
        Absorber: str = "G4_Fe",
        Gap: str = "PLASTIC SCINTILLATOR",
        Plates: Plates = Plates.Horizontal,
    ) -> "TileCalBuilder":
        """Sets the absorber and gap materials and plate orientation."""
        self._absorber_mat, self._gap_mat, self._plates = str(Absorber), str(Gap), Plates
        return self

    def granularity(self, DeltaEta: float, DeltaPhi: float) -> "TileCalBuilder":
        self._delta_eta, self._delta_phi = float(DeltaEta), float(DeltaPhi)
        return self

    def electronics(
        self,
        Noise: float,
        ShaperFile: str,
        NSamples: int,
        BunchIdStart: int,
        BunchIdEnd: int,
        StartSamplingBC: int,
        OFWeightsEnergy: List[float],
        OFWeightsTime: List[float],
    ) -> "TileCalBuilder":
        self._noise = float(Noise)
        self._pulse_file = str(ShaperFile)
        self._n_samples = int(NSamples)
        self._bunch_id_start = int(BunchIdStart)
        self._bunch_id_end = int(BunchIdEnd)
        self._start_sampling_bc = int(StartSamplingBC)
        self._of_weights_energy = [float(w) for w in OFWeightsEnergy]
        self._of_weights_time = [float(w) for w in OFWeightsTime]
        return self

    def build(self) -> CaloSamplingLayer:
        _validate_electronics(
            Name=self._name,
            ShaperFile=self._pulse_file,
            NSamples=self._n_samples,
            BunchIdStart=self._bunch_id_start,
            BunchIdEnd=self._bunch_id_end,
            StartSamplingBC=self._start_sampling_bc,
            OFWeightsEnergy=self._of_weights_energy,
            OFWeightsTime=self._of_weights_time,
        )
        parts = self._name.split("::")
        samp_name = "_".join(parts[1:]) if len(parts) > 1 else parts[0]
        return CaloSamplingLayer(
            Name=self._name,
            CollectionKey=f"Collection_{samp_name}",
            Sampling=self._sampling,
            Detector=Detector.TILE,
            RMin=self._rmin,
            RMax=self._rmax,
            ZSize=self._z_size,
            NofLayers=self._nof_layers,
            AbsorberThickness=self._absorber_th,
            GapThickness=self._gap_th,
            AbsorberMaterial=self._absorber_mat,
            GapMaterial=self._gap_mat,
            Plates=self._plates,
            Center=self._center,
            DeltaEta=self._delta_eta,
            DeltaPhi=self._delta_phi,
            Noise=self._noise,
            ShaperFile=self._pulse_file,
            NSamples=int(self._n_samples),
            BunchIdStart=int(self._bunch_id_start),
            BunchIdEnd=int(self._bunch_id_end),
            StartSamplingBC=int(self._start_sampling_bc),
            OFWeightsEnergy=list(self._of_weights_energy),
            OFWeightsTime=list(self._of_weights_time),
            DataPackage="GALTIC",
        )


class LArEMECBuilder:
    """Fluent builder for LAr Electromagnetic Endcap (EMEC) sampling layers."""

    def __init__(self, Name: str, Sampling: CaloSampling, SideA: bool = True) -> None:
        self._name, self._sampling, self._side_a = Name, Sampling, SideA
        self._rmin, self._rmax, self._z_size = 0.0, 0.0, 0.0
        self._z_center = 0.0
        self._delta_eta, self._delta_phi = 0.025, np.pi / 32.0
        self._nof_layers, self._absorber_th, self._gap_th = 0, 0.0, 0.0
        self._absorber_mat, self._gap_mat = "G4_Pb", "liquidArgon"
        self._segments: List[ReadoutSegment] = []
        self._noise: float = 0.0
        self._pulse_file: str = ""
        self._n_samples: Optional[int] = None
        self._bunch_id_start: Optional[int] = None
        self._bunch_id_end: Optional[int] = None
        self._start_sampling_bc: Optional[int] = None
        self._of_weights_energy: Optional[List[float]] = None
        self._of_weights_time: Optional[List[float]] = None

    def geometry(self, RMin: float, RMax: float, ZSize: float, ZCenter: float) -> "LArEMECBuilder":
        self._rmin, self._rmax, self._z_size = float(RMin), float(RMax), float(ZSize)
        self._z_center = float(ZCenter) if self._side_a else -abs(float(ZCenter))
        return self

    def segmentation(
        self, NofLayers: int, AbsorberThickness: float, GapThickness: float
    ) -> "LArEMECBuilder":
        """Sets the number of layers and thicknesses for EMEC."""
        self._nof_layers = int(NofLayers)
        self._absorber_th = float(AbsorberThickness)
        self._gap_th = float(GapThickness)
        return self

    def materials(self, Absorber: str = "G4_Pb", Gap: str = "liquidArgon") -> "LArEMECBuilder":
        """Sets the absorber and gap material names for EMEC."""
        self._absorber_mat, self._gap_mat = str(Absorber), str(Gap)
        return self

    def granularity(self, DeltaEta: float, DeltaPhi: float) -> "LArEMECBuilder":
        self._delta_eta, self._delta_phi = float(DeltaEta), float(DeltaPhi)
        return self

    def electronics(
        self,
        Noise: float,
        ShaperFile: str,
        NSamples: int,
        BunchIdStart: int,
        BunchIdEnd: int,
        StartSamplingBC: int,
        OFWeightsEnergy: List[float],
        OFWeightsTime: List[float],
    ) -> "LArEMECBuilder":
        self._noise = float(Noise)
        self._pulse_file = str(ShaperFile)
        self._n_samples = int(NSamples)
        self._bunch_id_start = int(BunchIdStart)
        self._bunch_id_end = int(BunchIdEnd)
        self._start_sampling_bc = int(StartSamplingBC)
        self._of_weights_energy = [float(w) for w in OFWeightsEnergy]
        self._of_weights_time = [float(w) for w in OFWeightsTime]
        return self

    def add_segment(
        self,
        Segment: int,
        DeltaEta: float,
        DeltaPhi: float,
        EtaMin: Optional[float] = None,
        EtaMax: Optional[float] = None,
        Noise: Optional[float] = None,
        ShaperFile: Optional[str] = None,
        PhiShift: float = 0.0,
    ) -> "LArEMECBuilder":
        """Adds a readout eta-segment to this sampling layer."""
        samp_name = self._name.split("::")[-1]
        side_tag = "A" if self._side_a else "B"
        key = f"Collection_{samp_name}_{Segment}{side_tag}"
        seg_noise = float(Noise) if Noise is not None else self._noise
        seg_pulse = str(ShaperFile) if ShaperFile is not None else self._pulse_file
        self._segments.append(
            ReadoutSegment(
                Segment=int(Segment),
                CollectionKey=key,
                DeltaEta=float(DeltaEta),
                DeltaPhi=float(DeltaPhi),
                EtaMin=float(EtaMin) if EtaMin is not None else None,
                EtaMax=float(EtaMax) if EtaMax is not None else None,
                Noise=seg_noise,
                ShaperFile=seg_pulse,
                PhiShift=float(PhiShift),
            )
        )
        return self

    def build(self) -> CaloSamplingLayer:
        _validate_electronics(
            Name=self._name,
            ShaperFile=self._pulse_file,
            NSamples=self._n_samples,
            BunchIdStart=self._bunch_id_start,
            BunchIdEnd=self._bunch_id_end,
            StartSamplingBC=self._start_sampling_bc,
            OFWeightsEnergy=self._of_weights_energy,
            OFWeightsTime=self._of_weights_time,
        )
        samp_name = self._name.split("::")[-1]
        side_tag = "A" if self._side_a else "B"
        segments = self._segments if self._segments else None
        return CaloSamplingLayer(
            Name=f"{self._name}::{side_tag}",
            CollectionKey=f"Collection_{samp_name}_{side_tag}",
            Sampling=self._sampling,
            Detector=Detector.TTEM,
            RMin=self._rmin,
            RMax=self._rmax,
            ZSize=self._z_size,
            NofLayers=self._nof_layers,
            AbsorberThickness=self._absorber_th,
            GapThickness=self._gap_th,
            AbsorberMaterial=self._absorber_mat,
            GapMaterial=self._gap_mat,
            Plates=Plates.Vertical,
            Center=(0.0, 0.0, self._z_center),
            DeltaEta=self._delta_eta,
            DeltaPhi=self._delta_phi,
            Noise=self._noise,
            ShaperFile=self._pulse_file,
            NSamples=int(self._n_samples),
            BunchIdStart=int(self._bunch_id_start),
            BunchIdEnd=int(self._bunch_id_end),
            StartSamplingBC=int(self._start_sampling_bc),
            OFWeightsEnergy=list(self._of_weights_energy),
            OFWeightsTime=list(self._of_weights_time),
            Segments=segments,
            DataPackage="GALTIC",
        )


class HECBuilder:
    """Fluent builder for Hadronic Endcap (HEC) sampling layers."""

    def __init__(self, Name: str, Sampling: CaloSampling, SideA: bool = True) -> None:
        self._name, self._sampling, self._side_a = Name, Sampling, SideA
        self._rmin, self._rmax, self._z_size = 0.0, 0.0, 0.0
        self._z_center = 0.0
        self._delta_eta, self._delta_phi = 0.1, np.pi / 32.0
        self._nof_layers, self._absorber_th, self._gap_th = 0, 0.0, 0.0
        self._absorber_mat, self._gap_mat = "G4_Cu", "liquidArgon"
        self._segments: List[ReadoutSegment] = []
        self._noise: float = 0.0
        self._pulse_file: str = ""
        self._n_samples: Optional[int] = None
        self._bunch_id_start: Optional[int] = None
        self._bunch_id_end: Optional[int] = None
        self._start_sampling_bc: Optional[int] = None
        self._of_weights_energy: Optional[List[float]] = None
        self._of_weights_time: Optional[List[float]] = None

    def geometry(self, RMin: float, RMax: float, ZSize: float, ZCenter: float) -> "HECBuilder":
        self._rmin, self._rmax, self._z_size = float(RMin), float(RMax), float(ZSize)
        self._z_center = float(ZCenter) if self._side_a else -abs(float(ZCenter))
        return self

    def segmentation(
        self, NofLayers: int, AbsorberThickness: float, GapThickness: float
    ) -> "HECBuilder":
        """Sets the number of layers and thicknesses for HEC."""
        self._nof_layers = int(NofLayers)
        self._absorber_th = float(AbsorberThickness)
        self._gap_th = float(GapThickness)
        return self

    def materials(self, Absorber: str = "G4_Cu", Gap: str = "liquidArgon") -> "HECBuilder":
        """Sets the absorber and gap material names for HEC."""
        self._absorber_mat, self._gap_mat = str(Absorber), str(Gap)
        return self

    def granularity(self, DeltaEta: float, DeltaPhi: float) -> "HECBuilder":
        self._delta_eta, self._delta_phi = float(DeltaEta), float(DeltaPhi)
        return self

    def electronics(
        self,
        Noise: float,
        ShaperFile: str,
        NSamples: int,
        BunchIdStart: int,
        BunchIdEnd: int,
        StartSamplingBC: int,
        OFWeightsEnergy: List[float],
        OFWeightsTime: List[float],
    ) -> "HECBuilder":
        self._noise = float(Noise)
        self._pulse_file = str(ShaperFile)
        self._n_samples = int(NSamples)
        self._bunch_id_start = int(BunchIdStart)
        self._bunch_id_end = int(BunchIdEnd)
        self._start_sampling_bc = int(StartSamplingBC)
        self._of_weights_energy = [float(w) for w in OFWeightsEnergy]
        self._of_weights_time = [float(w) for w in OFWeightsTime]
        return self

    def add_segment(
        self,
        Segment: int,
        DeltaEta: float,
        DeltaPhi: float,
        EtaMin: Optional[float] = None,
        EtaMax: Optional[float] = None,
        Noise: Optional[float] = None,
        ShaperFile: Optional[str] = None,
        PhiShift: float = 0.0,
    ) -> "HECBuilder":
        """Adds a readout eta-segment to this sampling layer."""
        samp_name = self._name.split("::")[-1]
        side_tag = "A" if self._side_a else "B"
        key = f"Collection_{samp_name}_{Segment}{side_tag}"
        seg_noise = float(Noise) if Noise is not None else self._noise
        seg_pulse = str(ShaperFile) if ShaperFile is not None else self._pulse_file
        self._segments.append(
            ReadoutSegment(
                Segment=int(Segment),
                CollectionKey=key,
                DeltaEta=float(DeltaEta),
                DeltaPhi=float(DeltaPhi),
                EtaMin=float(EtaMin) if EtaMin is not None else None,
                EtaMax=float(EtaMax) if EtaMax is not None else None,
                Noise=seg_noise,
                ShaperFile=seg_pulse,
                PhiShift=float(PhiShift),
            )
        )
        return self

    def build(self) -> CaloSamplingLayer:
        _validate_electronics(
            Name=self._name,
            ShaperFile=self._pulse_file,
            NSamples=self._n_samples,
            BunchIdStart=self._bunch_id_start,
            BunchIdEnd=self._bunch_id_end,
            StartSamplingBC=self._start_sampling_bc,
            OFWeightsEnergy=self._of_weights_energy,
            OFWeightsTime=self._of_weights_time,
        )
        samp_name = self._name.split("::")[-1]
        side_tag = "A" if self._side_a else "B"
        segments = self._segments if self._segments else None
        return CaloSamplingLayer(
            Name=f"{self._name}::{side_tag}",
            CollectionKey=f"Collection_{samp_name}_{side_tag}",
            Sampling=self._sampling,
            Detector=Detector.TTHEC,
            RMin=self._rmin,
            RMax=self._rmax,
            ZSize=self._z_size,
            NofLayers=self._nof_layers,
            AbsorberThickness=self._absorber_th,
            GapThickness=self._gap_th,
            AbsorberMaterial=self._absorber_mat,
            GapMaterial=self._gap_mat,
            Plates=Plates.Vertical,
            Center=(0.0, 0.0, self._z_center),
            DeltaEta=self._delta_eta,
            DeltaPhi=self._delta_phi,
            Noise=self._noise,
            ShaperFile=self._pulse_file,
            NSamples=int(self._n_samples),
            BunchIdStart=int(self._bunch_id_start),
            BunchIdEnd=int(self._bunch_id_end),
            StartSamplingBC=int(self._start_sampling_bc),
            OFWeightsEnergy=list(self._of_weights_energy),
            OFWeightsTime=list(self._of_weights_time),
            Segments=segments,
            DataPackage="GALTIC",
        )


class DeadMaterialBuilder:
    """Fluent builder for passive dead material volumes."""

    def __init__(self, Name: str) -> None:
        self._name = Name
        self._rmin, self._rmax, self._z_size = 0.0, 0.0, 0.0
        self._center = (0.0, 0.0, 0.0)
        self._absorber_mat, self._gap_mat = "G4_Al", "Vacuum"
        self._plates = Plates.Horizontal
        self._magnetic_field: Optional[Dict[str, Any]] = None

    def geometry(
        self,
        RMin: float,
        RMax: float,
        ZSize: float,
        Center: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> "DeadMaterialBuilder":
        self._rmin, self._rmax, self._z_size, self._center = (
            float(RMin),
            float(RMax),
            float(ZSize),
            Center,
        )
        return self

    def materials(
        self, Absorber: str, Gap: str = "Vacuum", Plates: Plates = Plates.Horizontal
    ) -> "DeadMaterialBuilder":
        self._absorber_mat, self._gap_mat, self._plates = str(Absorber), str(Gap), Plates
        return self

    def magnetic_field(
        self,
        Bz: float = 2.0,
        FieldRMax: float = 4500.0,
        FieldZMax: float = 6500.0,
        FieldType: str = "SOLENOID",
    ) -> "DeadMaterialBuilder":
        """Associates a solenoid magnetic field definition with this physical volume."""
        self._magnetic_field = {
            "type": str(FieldType).upper(),
            "bz": float(Bz),
            "field_r_max": float(FieldRMax),
            "field_z_max": float(FieldZMax),
        }
        return self

    def build(self) -> DeadMaterialVolume:
        """Builds a DeadMaterialVolume with appropriate absorber thickness."""
        thickness = (
            self._z_size if self._plates == Plates.Vertical else (self._rmax - self._rmin)
        )
        return DeadMaterialVolume(
            Name=self._name,
            Plates=self._plates,
            NofLayers=1,
            AbsorberThickness=thickness,
            GapThickness=0.0,
            RMin=self._rmin,
            RMax=self._rmax,
            ZSize=self._z_size,
            Center=self._center,
            AbsorberMaterial=self._absorber_mat,
            GapMaterial=self._gap_mat,
            MagneticField=self._magnetic_field,
        )
