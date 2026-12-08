"""
Layer.py - Fluent subdetector builders for GALTIC built on top of GeoKernel primitives.

Re-exports the canonical primitives (Plates, ProductionCuts, ReadoutSegment,
CaloSamplingLayer, DeadMaterialVolume) from GeoKernel.Layer and provides
GALTIC-specific fluent builders with canonical LAr/Tile Optimal Filter weights.
"""

from typing import List, Optional, Tuple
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
    "LAR_OF_WEIGHTS_ENERGY",
    "LAR_OF_WEIGHTS_TIME",
    "TILE_OF_WEIGHTS_ENERGY",
    "TILE_OF_WEIGHTS_TIME",
    "LArBarrelBuilder",
    "TileCalBuilder",
    "LArEMECBuilder",
    "HECBuilder",
    "DeadMaterialBuilder",
]

# Canonical Optimal Filter weights (matching Lorenzetti LAr 5-sample and Tile 7-sample shapers)
LAR_OF_WEIGHTS_ENERGY: List[float] = [
    -0.0000853580,
    0.265132,
    0.594162,
    0.389505,
    0.124353,
]
LAR_OF_WEIGHTS_TIME: List[float] = [
    -0.0000853580,
    -12.870312690734863,
    -27.39136505126953,
    8.075883865356445,
    13.768877029418945,
]

TILE_OF_WEIGHTS_ENERGY: List[float] = [
    -0.3781,
    -0.3572,
    0.1808,
    0.8125,
    0.2767,
    -0.2056,
    -0.3292,
]
TILE_OF_WEIGHTS_TIME: List[float] = [
    0.197277,
    -2.336666,
    -18.474749,
    -0.247639,
    14.832119,
    4.627806,
    1.401852,
]


class LArBarrelBuilder:
    """Fluent builder for LAr Electromagnetic Barrel (EMB) sampling layers."""

    def __init__(self, Name: str, Sampling: CaloSampling) -> None:
        self._name = Name
        self._sampling = Sampling
        self._rmin, self._rmax, self._z_size = 1500.0, 1596.0, 6800.0
        self._nof_layers, self._absorber_th, self._gap_th = 16, 1.51, 4.49
        self._absorber_mat, self._gap_mat = "G4_Pb", "liquidArgon"
        self._delta_eta, self._delta_phi, self._phi_shift = 0.025, np.pi / 32.0, -np.pi / 1024.0
        self._noise, self._pulse_file = 0.0, "pulseLar.dat"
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
        OFWeightsEnergy: Optional[List[float]] = None,
        OFWeightsTime: Optional[List[float]] = None,
    ) -> "LArBarrelBuilder":
        self._noise, self._pulse_file = float(Noise), str(ShaperFile)
        self._of_weights_energy = OFWeightsEnergy
        self._of_weights_time = OFWeightsTime
        return self

    def build(self) -> CaloSamplingLayer:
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
            NSamples=5,
            BunchIdStart=-21,
            BunchIdEnd=3,
            StartSamplingBC=-2,
            OFWeightsEnergy=self._of_weights_energy or list(LAR_OF_WEIGHTS_ENERGY),
            OFWeightsTime=self._of_weights_time or list(LAR_OF_WEIGHTS_TIME),
            DataPackage="GALTIC",
        )


class TileCalBuilder:
    """Fluent builder for TileCal Scintillator Calorimeter sampling layers."""

    def __init__(self, Name: str, Sampling: CaloSampling) -> None:
        self._name = Name
        self._sampling = Sampling
        self._rmin, self._rmax, self._z_size = 2283.0, 2683.0, 6048.0
        self._center = (0.0, 0.0, 0.0)
        self._delta_eta, self._delta_phi = 0.1, np.pi / 32.0
        self._noise, self._pulse_file = 20.0, "pulseTile.dat"
        self._nof_layers, self._absorber_th, self._gap_th = 4, 60.0, 40.0
        self._absorber_mat, self._gap_mat = "G4_Fe", "PLASTIC SCINTILLATOR"
        self._plates = Plates.Horizontal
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
        OFWeightsEnergy: Optional[List[float]] = None,
        OFWeightsTime: Optional[List[float]] = None,
    ) -> "TileCalBuilder":
        self._noise, self._pulse_file = float(Noise), str(ShaperFile)
        self._of_weights_energy = OFWeightsEnergy
        self._of_weights_time = OFWeightsTime
        return self

    def build(self) -> CaloSamplingLayer:
        parts = self._name.split("::")
        # e.g., "TILE::TileCal1" -> "TileCal1"; "TILE::TileCalExt1::A" -> "TileCalExt1_A"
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
            NSamples=7,
            BunchIdStart=-6,
            BunchIdEnd=4,
            StartSamplingBC=-3,
            OFWeightsEnergy=self._of_weights_energy or list(TILE_OF_WEIGHTS_ENERGY),
            OFWeightsTime=self._of_weights_time or list(TILE_OF_WEIGHTS_TIME),
            DataPackage="GALTIC",
        )


class LArEMECBuilder:
    """Fluent builder for LAr Electromagnetic Endcap (EMEC) sampling layers."""

    def __init__(self, Name: str, Sampling: CaloSampling, SideA: bool = True) -> None:
        self._name, self._sampling, self._side_a = Name, Sampling, SideA
        self._rmin, self._rmax, self._z_size = 302.0, 2042.0, 96.0
        self._z_center = 3788.0 if SideA else -3788.0
        self._delta_eta, self._delta_phi = 0.025, np.pi / 32.0
        self._noise, self._pulse_file = 26.0, "pulseLar.dat"
        self._nof_layers, self._absorber_th, self._gap_th = 16, 2.27, 3.73
        self._absorber_mat, self._gap_mat = "G4_Pb", "liquidArgon"
        self._segments: List[ReadoutSegment] = []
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
        OFWeightsEnergy: Optional[List[float]] = None,
        OFWeightsTime: Optional[List[float]] = None,
    ) -> "LArEMECBuilder":
        self._noise, self._pulse_file = float(Noise), str(ShaperFile)
        self._of_weights_energy = OFWeightsEnergy
        self._of_weights_time = OFWeightsTime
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
            NSamples=5,
            BunchIdStart=-21,
            BunchIdEnd=3,
            StartSamplingBC=-2,
            OFWeightsEnergy=self._of_weights_energy or list(LAR_OF_WEIGHTS_ENERGY),
            OFWeightsTime=self._of_weights_time or list(LAR_OF_WEIGHTS_TIME),
            Segments=segments,
            DataPackage="GALTIC",
        )


class HECBuilder:
    """Fluent builder for Hadronic Endcap (HEC) sampling layers."""

    def __init__(self, Name: str, Sampling: CaloSampling, SideA: bool = True) -> None:
        self._name, self._sampling, self._side_a = Name, Sampling, SideA
        self._rmin, self._rmax, self._z_size = 372.0, 2030.0, 189.0
        self._z_center = 4356.5 if SideA else -4356.5
        self._delta_eta, self._delta_phi = 0.1, np.pi / 32.0
        self._noise, self._pulse_file = 250.0, "pulseLar.dat"
        self._nof_layers, self._absorber_th, self._gap_th = 9, 12.5, 8.5
        self._absorber_mat, self._gap_mat = "G4_Cu", "liquidArgon"
        self._segments: List[ReadoutSegment] = []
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
        OFWeightsEnergy: Optional[List[float]] = None,
        OFWeightsTime: Optional[List[float]] = None,
    ) -> "HECBuilder":
        self._noise, self._pulse_file = float(Noise), str(ShaperFile)
        self._of_weights_energy = OFWeightsEnergy
        self._of_weights_time = OFWeightsTime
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
            NSamples=5,
            BunchIdStart=-21,
            BunchIdEnd=3,
            StartSamplingBC=-2,
            OFWeightsEnergy=self._of_weights_energy or list(LAR_OF_WEIGHTS_ENERGY),
            OFWeightsTime=self._of_weights_time or list(LAR_OF_WEIGHTS_TIME),
            Segments=segments,
            DataPackage="GALTIC",
        )


class DeadMaterialBuilder:
    """Fluent builder for passive dead material volumes."""

    def __init__(self, Name: str) -> None:
        self._name = Name
        self._rmin, self._rmax, self._z_size = 1000.0, 1100.0, 6000.0
        self._center = (0.0, 0.0, 0.0)
        self._absorber_mat, self._gap_mat = "G4_Al", "Vacuum"
        self._plates = Plates.Horizontal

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
        )
