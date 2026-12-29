"""
Layer.py - Fluent subdetector builders for ATLAS built on top of GeoKernel primitives.

Re-exports the canonical primitives (Plates, ProductionCuts, ReadoutSegment,
CaloSamplingLayer, DeadMaterialVolume) from GeoKernel.Layer and provides
ATLAS-specific fluent builders without hardcoded Optimal Filter weight vectors.
"""

from typing import Any, Dict, List, Optional, Tuple, Union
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
    "AtlasEmbBuilder",
    "AtlasTileBuilder",
    "AtlasEmecBuilder",
    "AtlasHecBuilder",
    "AtlasFcalBuilder",
    "AtlasDeadMaterialBuilder",
]


def _validate_electronics(
    Name: str,
    ShaperFile: Optional[str],
    NSamples: Optional[int],
    BunchIdStart: Optional[int],
    BunchIdEnd: Optional[int],
    StartSamplingBC: Optional[int],
    OFWeightsEnergy: Optional[List[float]],
    OFWeightsTime: Optional[List[float]],
) -> None:
    """Validates that explicit electronics and Optimal Filter parameters were provided."""
    if not ShaperFile:
        raise ValueError(f"[{Name}] ShaperFile must be set explicitly via .electronics(...).")
    if NSamples is None or NSamples <= 0:
        raise ValueError(f"[{Name}] NSamples must be a positive integer via .electronics(...).")
    if BunchIdStart is None or BunchIdEnd is None or StartSamplingBC is None:
        raise ValueError(
            f"[{Name}] BunchIdStart, BunchIdEnd, and StartSamplingBC must be set via .electronics(...)."
        )
    if not OFWeightsEnergy or len(OFWeightsEnergy) != NSamples:
        raise ValueError(
            f"[{Name}] OFWeightsEnergy must be a list of length NSamples={NSamples} "
            f"(got {len(OFWeightsEnergy) if OFWeightsEnergy else 0})."
        )
    if not OFWeightsTime or len(OFWeightsTime) != NSamples:
        raise ValueError(
            f"[{Name}] OFWeightsTime must be a list of length NSamples={NSamples} "
            f"(got {len(OFWeightsTime) if OFWeightsTime else 0})."
        )


class _AtlasElectronicsMixin:
    """Shared explicit electronics configuration for ATLAS sampling builders."""

    def _init_electronics(self) -> None:
        self._noise: float = 0.0
        self._pulse_file: Optional[str] = None
        self._nsamples: Optional[int] = None
        self._bcid_start: Optional[int] = None
        self._bcid_end: Optional[int] = None
        self._start_sampling_bc: Optional[int] = None
        self._of_weights_energy: Optional[List[float]] = None
        self._of_weights_time: Optional[List[float]] = None

    def electronics(
        self,
        noise_mev: float,
        pulse_file: str,
        NSamples: int,
        BunchIdStart: int,
        BunchIdEnd: int,
        StartSamplingBC: int,
        OFWeightsEnergy: List[float],
        OFWeightsTime: List[float],
    ) -> Any:
        self._noise = float(noise_mev)
        self._pulse_file = str(pulse_file)
        self._nsamples = int(NSamples)
        self._bcid_start = int(BunchIdStart)
        self._bcid_end = int(BunchIdEnd)
        self._start_sampling_bc = int(StartSamplingBC)
        self._of_weights_energy = [float(x) for x in OFWeightsEnergy]
        self._of_weights_time = [float(x) for x in OFWeightsTime]
        return self

    def _check_electronics(self, name: str) -> None:
        _validate_electronics(
            Name=name,
            ShaperFile=self._pulse_file,
            NSamples=self._nsamples,
            BunchIdStart=self._bcid_start,
            BunchIdEnd=self._bcid_end,
            StartSamplingBC=self._start_sampling_bc,
            OFWeightsEnergy=self._of_weights_energy,
            OFWeightsTime=self._of_weights_time,
        )


class AtlasEmbBuilder(_AtlasElectronicsMixin):
    """Fluent builder for ATLAS Electromagnetic Barrel (EMB) sampling layers."""

    def __init__(self, name: str, sampling: Union[CaloSampling, int]) -> None:
        self._name = str(name)
        self._sampling = sampling
        self._rmin = 1500.0
        self._rmax = 1600.0
        self._z_size = 6330.0
        self._lead_th = 1.53
        self._lar_gap = 4.5
        self._n_layers = 16
        self._delta_eta = 0.025
        self._delta_phi = np.pi / 128.0
        self._init_electronics()

    def radii(self, rmin: float, rmax: float) -> "AtlasEmbBuilder":
        self._rmin = float(rmin)
        self._rmax = float(rmax)
        return self

    def z_length(self, z_size: float) -> "AtlasEmbBuilder":
        self._z_size = float(z_size)
        return self

    def accordion(self, lead_th: float, lar_gap: float, n_layers: int) -> "AtlasEmbBuilder":
        self._lead_th = float(lead_th)
        self._lar_gap = float(lar_gap)
        self._n_layers = int(n_layers)
        return self

    def granularity(self, d_eta: float, d_phi: float) -> "AtlasEmbBuilder":
        self._delta_eta = float(d_eta)
        self._delta_phi = float(d_phi)
        return self

    def build(self) -> CaloSamplingLayer:
        self._check_electronics(self._name)
        return CaloSamplingLayer(
            Name=self._name,
            CollectionKey="Collection_" + self._name.replace("::", "_"),
            Sampling=self._sampling,
            Detector=Detector.TTEM,
            RMin=self._rmin,
            RMax=self._rmax,
            ZSize=self._z_size,
            NofLayers=self._n_layers,
            AbsorberThickness=self._lead_th,
            GapThickness=self._lar_gap,
            AbsorberMaterial="G4_Pb",
            GapMaterial="liquidArgon",
            Plates=Plates.Horizontal,
            DeltaEta=self._delta_eta,
            DeltaPhi=self._delta_phi,
            Noise=self._noise,
            ShaperFile=self._pulse_file or "",
            NSamples=int(self._nsamples),
            BunchIdStart=int(self._bcid_start),
            BunchIdEnd=int(self._bcid_end),
            StartSamplingBC=int(self._start_sampling_bc),
            OFWeightsEnergy=list(self._of_weights_energy or []),
            OFWeightsTime=list(self._of_weights_time or []),
            ValidateThickness=False,
        )


class AtlasTileBuilder(_AtlasElectronicsMixin):
    """Fluent builder for ATLAS Tile calorimeter sampling layers."""

    def __init__(self, name: str, sampling: Union[CaloSampling, int]) -> None:
        self._name = str(name)
        self._sampling = sampling
        self._rmin = 2280.0
        self._rmax = 2600.0
        self._zmin = -2820.0
        self._zmax = 2820.0
        self._steel_th = 14.0
        self._tile_th = 3.0
        self._wrap_th = 1.0
        self._delta_eta = 0.1
        self._delta_phi = 0.1
        self._init_electronics()

    def radii(self, rmin: float, rmax: float) -> "AtlasTileBuilder":
        self._rmin = float(rmin)
        self._rmax = float(rmax)
        return self

    def z_span(self, zmin: float, zmax: float) -> "AtlasTileBuilder":
        self._zmin = float(zmin)
        self._zmax = float(zmax)
        return self

    def period(self, steel_mm: float, scint_mm: float, wrap_mm: float) -> "AtlasTileBuilder":
        self._steel_th = float(steel_mm)
        self._tile_th = float(scint_mm)
        self._wrap_th = float(wrap_mm)
        return self

    def cells(self, d_eta: float, d_phi: float) -> "AtlasTileBuilder":
        self._delta_eta = float(d_eta)
        self._delta_phi = float(d_phi)
        return self

    def build(self) -> CaloSamplingLayer:
        self._check_electronics(self._name)
        z_size = self._zmax - self._zmin
        z_center = (self._zmax + self._zmin) / 2.0
        nof_layers = max(1, int(z_size / (self._steel_th + self._tile_th + self._wrap_th)))

        return CaloSamplingLayer(
            Name=self._name,
            CollectionKey="Collection_" + self._name.replace("::", "_"),
            Sampling=self._sampling,
            Detector=Detector.TILE,
            RMin=self._rmin,
            RMax=self._rmax,
            ZSize=z_size,
            NofLayers=nof_layers,
            AbsorberThickness=self._steel_th,
            GapThickness=self._tile_th,
            AbsorberMaterial="G4_Fe",
            GapMaterial="Scintillator",
            Plates=Plates.Vertical,
            Center=(0.0, 0.0, z_center),
            DeltaEta=self._delta_eta,
            DeltaPhi=self._delta_phi,
            Noise=self._noise,
            ShaperFile=self._pulse_file or "",
            NSamples=int(self._nsamples),
            BunchIdStart=int(self._bcid_start),
            BunchIdEnd=int(self._bcid_end),
            StartSamplingBC=int(self._start_sampling_bc),
            OFWeightsEnergy=list(self._of_weights_energy or []),
            OFWeightsTime=list(self._of_weights_time or []),
            ValidateThickness=False,
        )


class AtlasEmecBuilder(_AtlasElectronicsMixin):
    """Fluent builder for ATLAS Electromagnetic Endcap (EMEC) sampling layers."""

    def __init__(self, name: str, sampling: Union[CaloSampling, int]) -> None:
        self._name = str(name)
        self._sampling = sampling
        self._rmin = 330.0
        self._rmax = 2034.0
        self._zmin = 3680.0
        self._zmax = 4320.0
        self._lead_th = 1.7
        self._lar_gap = 2.0
        self._n_layers = 12
        self._absorber_mat = "G4_Pb"
        self._gap_mat = "liquidArgon"
        self._delta_eta = 0.025
        self._delta_phi = 0.025
        self._segments: List[ReadoutSegment] = []
        self._init_electronics()

    def radii(self, rmin: float, rmax: float) -> "AtlasEmecBuilder":
        self._rmin = float(rmin)
        self._rmax = float(rmax)
        return self

    def z_span(self, zmin: float, zmax: float) -> "AtlasEmecBuilder":
        self._zmin = float(zmin)
        self._zmax = float(zmax)
        return self

    def layers_and_absorber(self, n_layers: int, lead_th: float, lar_gap: float) -> "AtlasEmecBuilder":
        self._n_layers = int(n_layers)
        self._lead_th = float(lead_th)
        self._lar_gap = float(lar_gap)
        return self

    def materials(self, absorber: str = "G4_Pb", gap: str = "liquidArgon") -> "AtlasEmecBuilder":
        """Sets the absorber and gap material names for EMEC/PSE."""
        self._absorber_mat, self._gap_mat = str(absorber), str(gap)
        return self

    def granularity(self, d_eta: float, d_phi: float) -> "AtlasEmecBuilder":
        self._delta_eta = float(d_eta)
        self._delta_phi = float(d_phi)
        return self

    def add_segment(
        self,
        segment: int,
        delta_eta: float,
        delta_phi: float,
        eta_min: Optional[float] = None,
        eta_max: Optional[float] = None,
        noise_mev: Optional[float] = None,
        pulse_file: Optional[str] = None,
        phi_shift: float = 0.0,
    ) -> "AtlasEmecBuilder":
        """Adds a readout eta-segment to this sampling layer."""
        samp_name = self._name.split("::")[-2] if "::" in self._name else self._name
        side_tag = self._name.split("::")[-1] if "::" in self._name else ""
        if side_tag in ("A", "B"):
            key = f"Collection_{samp_name}_{segment}{side_tag}"
        else:
            key = f"Collection_{self._name.replace('::', '_')}_{segment}"
        seg_noise = float(noise_mev) if noise_mev is not None else self._noise
        seg_pulse = str(pulse_file) if pulse_file is not None else (self._pulse_file or "")
        self._segments.append(
            ReadoutSegment(
                Segment=int(segment),
                CollectionKey=key,
                DeltaEta=float(delta_eta),
                DeltaPhi=float(delta_phi),
                EtaMin=float(eta_min) if eta_min is not None else None,
                EtaMax=float(eta_max) if eta_max is not None else None,
                Noise=seg_noise,
                ShaperFile=seg_pulse,
                PhiShift=float(phi_shift),
            )
        )
        return self

    def build(self) -> CaloSamplingLayer:
        self._check_electronics(self._name)
        z_size = abs(self._zmax - self._zmin)
        z_center = (self._zmax + self._zmin) / 2.0
        segments = self._segments if self._segments else None

        return CaloSamplingLayer(
            Name=self._name,
            CollectionKey="Collection_" + self._name.replace("::", "_"),
            Sampling=self._sampling,
            Detector=Detector.TTEM,
            RMin=self._rmin,
            RMax=self._rmax,
            ZSize=z_size,
            NofLayers=self._n_layers,
            AbsorberThickness=self._lead_th,
            GapThickness=self._lar_gap,
            AbsorberMaterial=self._absorber_mat,
            GapMaterial=self._gap_mat,
            Plates=Plates.Vertical,
            Center=(0.0, 0.0, z_center),
            DeltaEta=self._delta_eta,
            DeltaPhi=self._delta_phi,
            Noise=self._noise,
            ShaperFile=self._pulse_file or "",
            NSamples=int(self._nsamples),
            BunchIdStart=int(self._bcid_start),
            BunchIdEnd=int(self._bcid_end),
            StartSamplingBC=int(self._start_sampling_bc),
            OFWeightsEnergy=list(self._of_weights_energy or []),
            OFWeightsTime=list(self._of_weights_time or []),
            Segments=segments,
            ValidateThickness=False,
        )


class AtlasHecBuilder(_AtlasElectronicsMixin):
    """Fluent builder for ATLAS Hadronic Endcap (HEC) sampling layers."""

    def __init__(self, name: str, sampling: Union[CaloSampling, int]) -> None:
        self._name = str(name)
        self._sampling = sampling
        self._rmin = 372.0
        self._rmax = 2030.0
        self._zmin = 4277.0
        self._zmax = 4797.0
        self._copper_th = 25.0
        self._lar_gap = 8.5
        self._n_layers = 8
        self._delta_eta = 0.1
        self._delta_phi = 0.1
        self._segments: List[ReadoutSegment] = []
        self._init_electronics()

    def radii(self, rmin: float, rmax: float) -> "AtlasHecBuilder":
        self._rmin = float(rmin)
        self._rmax = float(rmax)
        return self

    def z_span(self, zmin: float, zmax: float) -> "AtlasHecBuilder":
        self._zmin = float(zmin)
        self._zmax = float(zmax)
        return self

    def copper_plates(self, copper_th: float, lar_gap: float, n_layers: int) -> "AtlasHecBuilder":
        self._copper_th = float(copper_th)
        self._lar_gap = float(lar_gap)
        self._n_layers = int(n_layers)
        return self

    def granularity(self, d_eta: float, d_phi: float) -> "AtlasHecBuilder":
        self._delta_eta = float(d_eta)
        self._delta_phi = float(d_phi)
        return self

    def add_segment(
        self,
        segment: int,
        delta_eta: float,
        delta_phi: float,
        eta_min: Optional[float] = None,
        eta_max: Optional[float] = None,
        noise_mev: Optional[float] = None,
        pulse_file: Optional[str] = None,
        phi_shift: float = 0.0,
    ) -> "AtlasHecBuilder":
        """Adds a readout eta-segment to this sampling layer."""
        samp_name = self._name.split("::")[-2] if "::" in self._name else self._name
        side_tag = self._name.split("::")[-1] if "::" in self._name else ""
        if side_tag in ("A", "B"):
            key = f"Collection_{samp_name}_{segment}{side_tag}"
        else:
            key = f"Collection_{self._name.replace('::', '_')}_{segment}"
        seg_noise = float(noise_mev) if noise_mev is not None else self._noise
        seg_pulse = str(pulse_file) if pulse_file is not None else (self._pulse_file or "")
        self._segments.append(
            ReadoutSegment(
                Segment=int(segment),
                CollectionKey=key,
                DeltaEta=float(delta_eta),
                DeltaPhi=float(delta_phi),
                EtaMin=float(eta_min) if eta_min is not None else None,
                EtaMax=float(eta_max) if eta_max is not None else None,
                Noise=seg_noise,
                ShaperFile=seg_pulse,
                PhiShift=float(phi_shift),
            )
        )
        return self

    def build(self) -> CaloSamplingLayer:
        self._check_electronics(self._name)
        z_size = abs(self._zmax - self._zmin)
        z_center = (self._zmax + self._zmin) / 2.0
        segments = self._segments if self._segments else None

        return CaloSamplingLayer(
            Name=self._name,
            CollectionKey="Collection_" + self._name.replace("::", "_"),
            Sampling=self._sampling,
            Detector=Detector.TTHEC,
            RMin=self._rmin,
            RMax=self._rmax,
            ZSize=z_size,
            NofLayers=self._n_layers,
            AbsorberThickness=self._copper_th,
            GapThickness=self._lar_gap,
            AbsorberMaterial="G4_Cu",
            GapMaterial="liquidArgon",
            Plates=Plates.Vertical,
            Center=(0.0, 0.0, z_center),
            DeltaEta=self._delta_eta,
            DeltaPhi=self._delta_phi,
            Noise=self._noise,
            ShaperFile=self._pulse_file or "",
            NSamples=int(self._nsamples),
            BunchIdStart=int(self._bcid_start),
            BunchIdEnd=int(self._bcid_end),
            StartSamplingBC=int(self._start_sampling_bc),
            OFWeightsEnergy=list(self._of_weights_energy or []),
            OFWeightsTime=list(self._of_weights_time or []),
            Segments=segments,
            ValidateThickness=False,
        )


class AtlasFcalBuilder(_AtlasElectronicsMixin):
    """Fluent builder for ATLAS Forward Calorimeter (FCAL) modules."""

    def __init__(self, name: str, sampling: Union[CaloSampling, int]) -> None:
        self._name = str(name)
        self._sampling = sampling
        self._rmin = 72.0
        self._rmax = 450.0
        self._zmin = 4668.0
        self._zmax = 5118.0
        self._absorber_mat = "G4_Cu"
        self._abso_th = 20.0
        self._lar_gap = 1.0
        self._n_layers = 15
        self._delta_eta = 0.2
        self._delta_phi = 0.2
        self._init_electronics()

    def radii(self, rmin: float, rmax: float) -> "AtlasFcalBuilder":
        self._rmin = float(rmin)
        self._rmax = float(rmax)
        return self

    def z_span(self, zmin: float, zmax: float) -> "AtlasFcalBuilder":
        self._zmin = float(zmin)
        self._zmax = float(zmax)
        return self

    def material_and_gap(self, absorber_mat: str, abso_th: float, lar_gap: float, n_layers: int) -> "AtlasFcalBuilder":
        self._absorber_mat = str(absorber_mat)
        self._abso_th = float(abso_th)
        self._lar_gap = float(lar_gap)
        self._n_layers = int(n_layers)
        return self

    def granularity(self, d_eta: float, d_phi: float) -> "AtlasFcalBuilder":
        self._delta_eta = float(d_eta)
        self._delta_phi = float(d_phi)
        return self

    def build(self) -> CaloSamplingLayer:
        self._check_electronics(self._name)
        z_size = abs(self._zmax - self._zmin)
        z_center = (self._zmax + self._zmin) / 2.0
        det = Detector.FCALEM if int(self._sampling) == int(CaloSampling.FCAL1) else Detector.FCALHAD

        return CaloSamplingLayer(
            Name=self._name,
            CollectionKey="Collection_" + self._name.replace("::", "_"),
            Sampling=self._sampling,
            Detector=det,
            RMin=self._rmin,
            RMax=self._rmax,
            ZSize=z_size,
            NofLayers=self._n_layers,
            AbsorberThickness=self._abso_th,
            GapThickness=self._lar_gap,
            AbsorberMaterial=self._absorber_mat,
            GapMaterial="liquidArgon",
            Plates=Plates.Vertical,
            Center=(0.0, 0.0, z_center),
            DeltaEta=self._delta_eta,
            DeltaPhi=self._delta_phi,
            Noise=self._noise,
            ShaperFile=self._pulse_file or "",
            NSamples=int(self._nsamples),
            BunchIdStart=int(self._bcid_start),
            BunchIdEnd=int(self._bcid_end),
            StartSamplingBC=int(self._start_sampling_bc),
            OFWeightsEnergy=list(self._of_weights_energy or []),
            OFWeightsTime=list(self._of_weights_time or []),
            ValidateThickness=False,
        )


class AtlasDeadMaterialBuilder:
    """Fluent builder for passive dead materials, cryostats, and solenoid in ATLAS."""

    def __init__(self, name: str) -> None:
        self._name = str(name)
        self._material = "G4_Al"
        self._rmin = 0.0
        self._rmax = 0.0
        self._z_size = 0.0
        self._center = (0.0, 0.0, 0.0)
        self._plates = Plates.Horizontal
        self._magnetic_field: Optional[Dict[str, Any]] = None
        self._polycone_planes: Optional[Dict[str, List[float]]] = None

    def tubular(
        self,
        rmin: float,
        rmax: float,
        z_size: float,
        material: str = "G4_Al",
        center: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> "AtlasDeadMaterialBuilder":
        self._rmin = float(rmin)
        self._rmax = float(rmax)
        self._z_size = float(z_size)
        self._material = str(material)
        self._center = center
        self._plates = Plates.Horizontal
        return self

    def polycone(
        self,
        z_planes: List[float],
        r_min: List[float],
        r_max: List[float],
        material: str = "G4_Al",
    ) -> "AtlasDeadMaterialBuilder":
        self._plates = Plates.Polycone
        self._material = str(material)
        self._polycone_planes = {
            "z": [float(z) for z in z_planes],
            "rmin": [float(r) for r in r_min],
            "rmax": [float(r) for r in r_max],
        }
        return self

    def magnetic_field(
        self,
        Bz: float = 2.0,
        FieldRMax: float = 4500.0,
        FieldZMax: float = 6500.0,
        FieldType: str = "SOLENOID",
    ) -> "AtlasDeadMaterialBuilder":
        """Associates a realistic finite solenoid magnetic field with this physical volume."""
        self._magnetic_field = {
            "type": str(FieldType).upper(),
            "bz": float(Bz),
            "field_r_max": float(FieldRMax),
            "field_z_max": float(FieldZMax),
        }
        return self

    def build(self) -> DeadMaterialVolume:
        return DeadMaterialVolume(
            Name=self._name,
            AbsorberMaterial=self._material,
            RMin=self._rmin,
            RMax=self._rmax,
            ZSize=self._z_size,
            Center=self._center,
            Plates=self._plates,
            MagneticField=self._magnetic_field,
            PolyconePlanes=self._polycone_planes,
        )
