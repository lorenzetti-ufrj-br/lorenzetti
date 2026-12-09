"""
Layer.py - Core geometric volume primitives and readout segment data structures for GeoKernel.

Defines the single source of truth shared across Lorenzetti detector models (GALTIC, ATLAS):
  - Plates: Geometry logical plate orientation (Horizontal, Vertical, Polycone)
  - ProductionCuts: Geant4 particle production thresholds
  - ReadoutSegment: Eta-segmented readout granularity specification
  - CaloSamplingLayer: Physical sampling layer and readout collection definition
  - DeadMaterialVolume: Passive material structures (cryostats, solenoid, boundaries)
"""

from enum import IntEnum
from typing import Any, Dict, List, Optional, Tuple, Union
import numpy as np

from CaloCell.CaloDefs import CaloSampling, Detector
from GaugiKernel import Logger
from GaugiKernel.DataPath import get_data_file
from GeoKernel.Readout import CellReadout, GridReadout

__all__ = [
    "Plates",
    "ProductionCuts",
    "ReadoutSegment",
    "CaloSamplingLayer",
    "DeadMaterialVolume",
    "compute_phi_bins",
    "compute_eta_bins",
]


def _xy_z_to_eta(r_xy: float, z: float) -> float:
    """Converts cylindrical (r_xy, z) coordinates to pseudorapidity eta."""
    theta = np.arctan2(r_xy, z) if z != 0.0 else np.pi / 2.0
    if theta <= 0.0:
        theta += np.pi
    return float(-np.log(np.tan(theta / 2.0)))


def compute_phi_bins(DeltaPhi: float, PhiShift: float = 0.0) -> List[float]:
    """Computes azimuthal bin edges covering [-pi, pi], applying optional LAr PhiShift."""
    base = np.round(np.arange(-np.pi, np.pi + DeltaPhi, step=DeltaPhi), 4)
    if PhiShift != 0.0:
        n = len(base) - 1
        dphi = 2.0 * np.pi / n
        return [round(-np.pi + k * dphi + PhiShift, 7) for k in range(n + 1)]
    return base.tolist()


def compute_eta_bins(
    RMin: float,
    RMax: float,
    ZMin: float,
    ZMax: float,
    DeltaEta: float,
    EtaMinOverride: Optional[float] = None,
    EtaMaxOverride: Optional[float] = None,
) -> List[float]:
    """Computes pseudorapidity bin edges matching Lorenzetti SensitiveDetector convention."""
    if ZMin > 0.0:  # Positive endcap (Side A)
        e_min = round(_xy_z_to_eta(RMax, ZMin), 4) if EtaMinOverride is None else abs(EtaMinOverride)
        e_max = round(_xy_z_to_eta(RMin, ZMax), 4) if EtaMaxOverride is None else abs(EtaMaxOverride)
        return np.round(np.arange(e_min, e_max, step=DeltaEta), 4).tolist()
    elif ZMax < 0.0:  # Negative endcap (Side B/C)
        e_min = round(_xy_z_to_eta(RMax, ZMax), 4) if EtaMinOverride is None else -abs(EtaMinOverride)
        e_max = round(_xy_z_to_eta(RMin, ZMin), 4) if EtaMaxOverride is None else -abs(EtaMaxOverride)
        return np.flip(np.round(np.arange(e_min, e_max, step=-DeltaEta), 4)).tolist()
    else:  # Barrel crossing z = 0
        e_min_pos = round(_xy_z_to_eta(RMax, 0.0), 4) if EtaMinOverride is None else EtaMinOverride
        e_max_pos = round(_xy_z_to_eta(RMin, ZMax), 4) if EtaMaxOverride is None else EtaMaxOverride
        right = np.round(np.arange(e_min_pos, e_max_pos, step=DeltaEta), 4)

        e_min_neg = round(_xy_z_to_eta(RMax, 0.0), 4) if EtaMinOverride is None else -EtaMinOverride
        e_max_neg = round(_xy_z_to_eta(RMin, ZMin), 4) if EtaMaxOverride is None else -EtaMaxOverride
        left = np.flip(np.round(np.arange(e_min_neg, e_max_neg, step=-DeltaEta), 4))
        return np.concatenate((left, right[1:])).tolist()


class Plates(IntEnum):
    """Plate geometry orientation enum."""

    Horizontal = 0
    Vertical = 1
    Polycone = 2


_PlatesEnum = Plates


class ProductionCuts:
    """Production cuts for Geant4 particle generation (in mm)."""

    def __init__(
        self,
        ElectronCut: float = 1.0,
        PositronCut: float = 1.0,
        GammaCut: float = 1.0,
        ProtonCut: float = 1.0,
    ) -> None:
        """Initializes Geant4 particle cuts in mm."""
        self.ElectronCut = float(ElectronCut)
        self.PositronCut = float(PositronCut)
        self.GammaCut = float(GammaCut)
        self.ProtonCut = float(ProtonCut)

    @property
    def PhotonCut(self) -> float:
        """Legacy alias for ProtonCut."""
        return self.ProtonCut

    def to_dict(self) -> Dict[str, float]:
        """Serializes cuts to canonical JSON dictionary matching C++ LoadGeometryFile."""
        return {
            "electron": self.ElectronCut,
            "positron": self.PositronCut,
            "gamma": self.GammaCut,
            "proton": self.ProtonCut,
        }

    @classmethod
    def from_dict(cls, Data: Dict[str, Any]) -> "ProductionCuts":
        """Deserializes cuts from dictionary."""
        return cls(
            ElectronCut=Data.get("electron", Data.get("electron_cut", 1.0)),
            PositronCut=Data.get("positron", Data.get("positron_cut", 1.0)),
            GammaCut=Data.get("gamma", Data.get("gamma_cut", 1.0)),
            ProtonCut=Data.get("proton", Data.get("photon_cut", 1.0)),
        )


class ReadoutSegment:
    """Specification of an active readout segment with its granularity, noise, and bounds."""

    def __init__(
        self,
        Segment: int,
        CollectionKey: str,
        DeltaEta: float,
        DeltaPhi: float,
        EtaMin: Optional[float] = None,
        EtaMax: Optional[float] = None,
        Noise: float = 0.0,
        ShaperFile: str = "",
        PhiShift: float = 0.0,
    ) -> None:
        """Initializes a ReadoutSegment with explicit CamelCase arguments."""
        self.Segment = int(Segment)
        self.CollectionKey = str(CollectionKey)
        self.DeltaEta = float(DeltaEta)
        self.DeltaPhi = float(DeltaPhi)
        self.EtaMin = float(EtaMin) if EtaMin is not None else None
        self.EtaMax = float(EtaMax) if EtaMax is not None else None
        self.Noise = float(Noise)
        self.PulseFile = str(ShaperFile)
        self.PhiShift = float(PhiShift)

    @property
    def segment(self) -> int:
        return self.Segment

    @property
    def collection_key(self) -> str:
        return self.CollectionKey

    @property
    def delta_eta(self) -> float:
        return self.DeltaEta

    @property
    def delta_phi(self) -> float:
        return self.DeltaPhi

    @property
    def eta_min(self) -> Optional[float]:
        return self.EtaMin

    @property
    def eta_max(self) -> Optional[float]:
        return self.EtaMax

    @property
    def noise(self) -> float:
        return self.Noise

    @property
    def shaper(self) -> str:
        return self.PulseFile

    @property
    def phi_shift(self) -> float:
        return self.PhiShift

    def to_dict(self) -> Dict[str, Any]:
        """Serializes segment to canonical dictionary."""
        return {
            "segment": self.Segment,
            "collection_key": self.CollectionKey,
            "delta_eta": self.DeltaEta,
            "delta_phi": self.DeltaPhi,
            "eta_min": self.EtaMin,
            "eta_max": self.EtaMax,
            "noise": self.Noise,
            "shaper": self.PulseFile,
            "phi_shift": self.PhiShift,
        }

    @classmethod
    def from_dict(cls, Data: Dict[str, Any]) -> "ReadoutSegment":
        """Deserializes segment from dictionary."""
        return cls(
            Segment=int(Data.get("segment", 0)),
            CollectionKey=str(Data.get("collection_key", "")),
            DeltaEta=float(Data.get("delta_eta", 0.025)),
            DeltaPhi=float(Data.get("delta_phi", 0.025)),
            EtaMin=float(Data["eta_min"]) if Data.get("eta_min") is not None else None,
            EtaMax=float(Data["eta_max"]) if Data.get("eta_max") is not None else None,
            Noise=float(Data.get("noise", Data.get("noise_sigma", 0.0))),
            ShaperFile=str(Data.get("shaper", Data.get("shaper_file", ""))),
            PhiShift=float(Data.get("phi_shift", 0.0)),
        )


class CaloSamplingLayer(Logger):
    """
    Unified representation of an active calorimeter sampling layer.
    Combines physical dimensions, absorber/gap materials, cell readout granularity,
    computed EtaBins/PhiBins, and electronics/Optimal Filter configuration.
    """

    def __init__(
        self,
        Name: str,
        CollectionKey: str,
        Sampling: Union[CaloSampling, int],
        Detector: Union[Detector, int] = Detector.TTEM,
        RMin: float = 0.0,
        RMax: float = 0.0,
        ZSize: float = 0.0,
        NofLayers: int = 1,
        AbsorberThickness: float = 0.0,
        GapThickness: float = 0.0,
        AbsorberMaterial: str = "G4_Pb",
        GapMaterial: str = "liquidArgon",
        Plates: Plates = Plates.Horizontal,
        Center: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        Color: str = "cyan",
        DeltaEta: float = 0.025,
        DeltaPhi: float = np.pi / 32.0,
        PhiShift: float = 0.0,
        Segment: int = 0,
        Noise: float = 0.0,
        ShaperFile: str = "",
        NSamples: int = 5,
        BunchIdStart: int = -21,
        BunchIdEnd: int = 3,
        StartSamplingBC: int = -2,
        OFWeightsEnergy: Optional[List[float]] = None,
        OFWeightsTime: Optional[List[float]] = None,
        ElectronCut: float = 1.0,
        PositronCut: float = 1.0,
        GammaCut: float = 1.0,
        ProtonCut: float = 1.0,
        Segments: Optional[List[ReadoutSegment]] = None,
        BirksLArK: float = 0.05832,
        Readout: Optional[CellReadout] = None,
        ValidateThickness: bool = True,
        DataPackage: str = "GALTIC",
    ) -> None:
        """Initializes an active calorimeter sampling layer with explicit CamelCase arguments."""
        super().__init__()
        self.Name = str(Name)
        self.BirksLArK: float = float(BirksLArK)
        self._readout: Optional[CellReadout] = Readout
        self.Sampling = int(Sampling)
        self.Detector = int(Detector)
        self.RMin = float(RMin)
        self.RMax = float(RMax)
        self.ZSize = float(ZSize)
        self.NofLayers = int(NofLayers)
        self.AbsorberThickness = float(AbsorberThickness)
        self.GapThickness = float(GapThickness)
        self.AbsorberMaterial = str(AbsorberMaterial)
        self.GapMaterial = str(GapMaterial)
        self.Plates = Plates if isinstance(Plates, _PlatesEnum) else _PlatesEnum(int(Plates))
        self.X, self.Y, self.Z = float(Center[0]), float(Center[1]), float(Center[2])
        self.Color = str(Color)
        self.Visualization = True
        self._data_package = str(DataPackage)

        self.NSamples = int(NSamples)
        self.BunchIdStart = int(BunchIdStart)
        self.BunchIdEnd = int(BunchIdEnd)
        self.StartSamplingBc = int(StartSamplingBC)
        self.OFWeightsEnergy: List[float] = list(OFWeightsEnergy) if OFWeightsEnergy is not None else []
        self.OFWeightsTime: List[float] = list(OFWeightsTime) if OFWeightsTime is not None else []
        self.Cuts = ProductionCuts(
            ElectronCut=ElectronCut,
            PositronCut=PositronCut,
            GammaCut=GammaCut,
            ProtonCut=ProtonCut,
        )

        if ValidateThickness and self.NofLayers > 0 and (self.AbsorberThickness + self.GapThickness) > 0.0:
            span = self.NofLayers * (self.AbsorberThickness + self.GapThickness)
            if self.Plates == _PlatesEnum.Horizontal and self.RMax > self.RMin:
                expected = self.RMax - self.RMin
                if abs(span - expected) > 1e-2:
                    raise ValueError(
                        f"[{self.Name}] Radial thickness mismatch: "
                        f"NofLayers*(AbsorberThickness+GapThickness)={span:.3f} mm "
                        f"!= (RMax - RMin)={expected:.3f} mm"
                    )
            elif self.Plates == _PlatesEnum.Vertical and self.ZSize > 0.0:
                if abs(span - self.ZSize) > 1e-2:
                    raise ValueError(
                        f"[{self.Name}] Longitudinal thickness mismatch: "
                        f"NofLayers*(AbsorberThickness+GapThickness)={span:.3f} mm "
                        f"!= ZSize={self.ZSize:.3f} mm"
                    )

        if Segments:
            self.segments: List[ReadoutSegment] = list(Segments)
            primary = self.segments[0]
            self.Segment = primary.Segment
            self.CollectionKey = primary.CollectionKey
            self.DeltaEta = primary.DeltaEta
            self.DeltaPhi = primary.DeltaPhi
            self.Noise = primary.Noise
            self.PulseFile = primary.PulseFile
            self.PhiShift = primary.PhiShift
        else:
            self.Segment = int(Segment)
            self.CollectionKey = str(CollectionKey)
            self.DeltaEta = float(DeltaEta)
            self.DeltaPhi = float(DeltaPhi)
            self.Noise = float(Noise)
            self.PulseFile = str(ShaperFile)
            self.PhiShift = float(PhiShift)
            self.segments = [
                ReadoutSegment(
                    Segment=self.Segment,
                    CollectionKey=self.CollectionKey,
                    DeltaEta=self.DeltaEta,
                    DeltaPhi=self.DeltaPhi,
                    Noise=self.Noise,
                    ShaperFile=self.PulseFile,
                    PhiShift=self.PhiShift,
                )
            ]

    # Readout / Reconstruction Interface Properties
    @property
    def Samples(self) -> int:
        return self.NSamples

    @property
    def Shaper(self) -> str:
        return get_data_file(Package=self._data_package, Filename=self.PulseFile)

    @property
    def StartSamplingBC(self) -> int:
        return self.StartSamplingBc

    @property
    def OfWeightsEnergy(self) -> List[float]:
        return self.OFWeightsEnergy

    @property
    def OfWeightsTime(self) -> List[float]:
        return self.OFWeightsTime

    @property
    def ZMin(self) -> float:
        return self.Z - self.ZSize / 2.0

    @property
    def ZMax(self) -> float:
        return self.Z + self.ZSize / 2.0

    @property
    def PhiBins(self) -> List[float]:
        return compute_phi_bins(DeltaPhi=self.DeltaPhi, PhiShift=self.PhiShift)

    @property
    def EtaBins(self) -> List[float]:
        seg = self.segments[0] if self.segments else None
        return compute_eta_bins(
            RMin=self.RMin,
            RMax=self.RMax,
            ZMin=self.ZMin,
            ZMax=self.ZMax,
            DeltaEta=self.DeltaEta,
            EtaMinOverride=seg.EtaMin if seg else None,
            EtaMaxOverride=seg.EtaMax if seg else None,
        )

    @property
    def Readout(self) -> CellReadout:
        """Returns the typed CellReadout contract for this sampling layer."""
        if self._readout is not None:
            return self._readout
        return GridReadout(
            EtaBins=self.EtaBins,
            PhiBins=self.PhiBins,
            PhiShift=self.PhiShift,
            Segment=self.Segment,
        )

    @Readout.setter
    def Readout(self, Value: CellReadout) -> None:
        """Assigns an explicit CellReadout instance to this sampling layer."""
        self._readout = Value

    @property
    def sampling(self) -> int:
        return int(self.Sampling)

    @property
    def detector_name(self) -> str:
        return Detector.tostring(self.Detector) or str(self.Detector)

    @property
    def r_min(self) -> float:
        return self.RMin

    @property
    def r_max(self) -> float:
        return self.RMax

    @property
    def z_min(self) -> float:
        return self.ZMin

    @property
    def z_max(self) -> float:
        return self.ZMax

    @property
    def z_size(self) -> float:
        return self.ZSize

    @property
    def delta_eta(self) -> float:
        return self.DeltaEta

    @property
    def delta_phi(self) -> float:
        return self.DeltaPhi

    @property
    def noise(self) -> float:
        return self.Noise

    @noise.setter
    def noise(self, Value: float) -> None:
        self.Noise = float(Value)

    @property
    def plates(self) -> Plates:
        return self.Plates

    @property
    def readout_segments(self) -> List[ReadoutSegment]:
        """Returns all readout segments associated with this physical volume."""
        return self.segments

    def name(self) -> str:
        """Returns volume name formatted for Geant4."""
        return self.Name.replace("::", "_")

    def volume(self) -> "CaloSamplingLayer":
        """Returns self as the volume provider."""
        return self

    def sensitive(self) -> "CaloSamplingLayer":
        """Returns self as the sensitive detector provider."""
        return self

    def expand_segments(self) -> List["CaloSamplingLayer"]:
        """Returns one sampling view per ReadoutSegment for multi-segment layers."""
        if len(self.segments) <= 1:
            return [self]
        expanded: List[CaloSamplingLayer] = []
        for seg in self.segments:
            expanded.append(
                CaloSamplingLayer(
                    Name=f"{self.Name}_seg{seg.Segment}",
                    CollectionKey=seg.CollectionKey,
                    Sampling=self.Sampling,
                    Detector=self.Detector,
                    RMin=self.RMin,
                    RMax=self.RMax,
                    ZSize=self.ZSize,
                    NofLayers=self.NofLayers,
                    AbsorberThickness=self.AbsorberThickness,
                    GapThickness=self.GapThickness,
                    AbsorberMaterial=self.AbsorberMaterial,
                    GapMaterial=self.GapMaterial,
                    Plates=self.Plates,
                    Center=(self.X, self.Y, self.Z),
                    Color=self.Color,
                    DeltaEta=seg.DeltaEta,
                    DeltaPhi=seg.DeltaPhi,
                    PhiShift=seg.PhiShift,
                    Segment=seg.Segment,
                    Noise=seg.Noise,
                    ShaperFile=seg.PulseFile,
                    NSamples=self.NSamples,
                    BunchIdStart=self.BunchIdStart,
                    BunchIdEnd=self.BunchIdEnd,
                    StartSamplingBC=self.StartSamplingBc,
                    OFWeightsEnergy=list(self.OFWeightsEnergy),
                    OFWeightsTime=list(self.OFWeightsTime),
                    ElectronCut=self.Cuts.ElectronCut,
                    PositronCut=self.Cuts.PositronCut,
                    GammaCut=self.Cuts.GammaCut,
                    ProtonCut=self.Cuts.ProtonCut,
                    Segments=[seg],
                    BirksLArK=self.BirksLArK,
                    Readout=self._readout,
                    ValidateThickness=False,
                    DataPackage=self._data_package,
                )
            )
        return expanded

    def to_dict(self) -> Dict[str, Any]:
        """Serializes the layer into the canonical Lorenzetti JSON format read by C++ and Visualizer."""
        plates_str = "Horizontal"
        if self.Plates == Plates.Vertical:
            plates_str = "Vertical"
        elif self.Plates == Plates.Polycone:
            plates_str = "Polycone"

        return {
            "name": self.Name,
            "plates": plates_str,
            "materials": {
                "absorber": self.AbsorberMaterial,
                "gap": self.GapMaterial,
            },
            "geometry": {
                "nof_layers": self.NofLayers,
                "absorber_thickness": self.AbsorberThickness,
                "gap_thickness": self.GapThickness,
                "rmin": self.RMin,
                "rmax": self.RMax,
                "z_size": self.ZSize,
                "center": [self.X, self.Y, self.Z],
            },
            "readout": {
                "detector": str(int(self.Detector)),
                "sampling": str(int(self.Sampling)),
                "collection_key": self.CollectionKey,
                "delta_eta": self.DeltaEta,
                "delta_phi": self.DeltaPhi,
                "phi_shift": self.PhiShift,
                "segment": self.Segment,
                "noise": self.Noise,
                "shaper": self.PulseFile,
                "n_samples": self.NSamples,
                "bunch_id_start": self.BunchIdStart,
                "bunch_id_end": self.BunchIdEnd,
                "start_sampling_bc": self.StartSamplingBc,
                "of_weights_energy": self.OFWeightsEnergy,
                "of_weights_time": self.OFWeightsTime,
            },
            "readouts": [s.to_dict() for s in self.segments],
            "cuts": self.Cuts.to_dict(),
        }

    @classmethod
    def from_dict(cls, Data: Dict[str, Any], DataPackage: str = "GALTIC") -> "CaloSamplingLayer":
        """Reconstructs a CaloSamplingLayer from canonical JSON dictionary with strict readout validation."""
        name = Data["name"]
        geom = Data["geometry"]
        readout = Data.get("readout")
        if not isinstance(readout, dict):
            raise ValueError(f"[{name}] Missing 'readout' section in geometry JSON.")
        mats = Data.get("materials", {})
        cuts = Data.get("cuts", {})

        required_readout_keys = (
            "shaper",
            "n_samples",
            "bunch_id_start",
            "bunch_id_end",
            "start_sampling_bc",
            "of_weights_energy",
            "of_weights_time",
        )
        missing = [k for k in required_readout_keys if k not in readout]
        if missing:
            raise ValueError(
                f"[{name}] Missing required readout field(s) in geometry JSON: {missing}."
            )

        shaper = str(readout["shaper"])
        if not shaper:
            raise ValueError(f"[{name}] Empty 'shaper' in geometry JSON readout section.")

        n_samples = int(readout["n_samples"])
        of_energy = [float(w) for w in readout["of_weights_energy"]]
        of_time = [float(w) for w in readout["of_weights_time"]]
        if n_samples <= 0 or len(of_energy) != n_samples or len(of_time) != n_samples:
            raise ValueError(
                f"[{name}] Invalid Optimal Filter weights in geometry JSON: "
                f"n_samples={n_samples}, len(of_weights_energy)={len(of_energy)}, "
                f"len(of_weights_time)={len(of_time)}."
            )

        plates_raw = Data.get("plates", geom.get("plates", "Horizontal"))
        if isinstance(plates_raw, str):
            plates = (
                Plates.Vertical
                if plates_raw == "Vertical"
                else (Plates.Polycone if plates_raw == "Polycone" else Plates.Horizontal)
            )
        else:
            plates = Plates(int(plates_raw))

        det_raw = readout.get("detector", Data.get("detector", Detector.TTEM))
        if isinstance(det_raw, str) and not det_raw.isdigit():
            det = getattr(Detector, det_raw, Detector.TTEM)
        else:
            det = int(det_raw)

        segments = None
        if "readouts" in Data and isinstance(Data["readouts"], list) and Data["readouts"]:
            segments = [ReadoutSegment.from_dict(s) for s in Data["readouts"]]

        return cls(
            Name=name,
            CollectionKey=readout["collection_key"],
            Sampling=int(readout["sampling"]),
            Detector=det,
            RMin=geom.get("rmin", geom.get("r_min", 0.0)),
            RMax=geom.get("rmax", geom.get("r_max", 0.0)),
            ZSize=geom.get("z_size", 0.0),
            NofLayers=geom.get("nof_layers", 1),
            AbsorberThickness=geom.get("absorber_thickness", 0.0),
            GapThickness=geom.get("gap_thickness", 0.0),
            AbsorberMaterial=mats.get("absorber", geom.get("absorber_material", "G4_Pb")),
            GapMaterial=mats.get("gap", geom.get("gap_material", "liquidArgon")),
            Plates=plates,
            Center=tuple(geom.get("center", [0.0, 0.0, 0.0])),
            Color=geom.get("color", "cyan"),
            DeltaEta=readout.get("delta_eta", 0.025),
            DeltaPhi=readout.get("delta_phi", np.pi / 32.0),
            PhiShift=readout.get("phi_shift", 0.0),
            Segment=readout.get("segment", 0),
            Noise=readout.get("noise", readout.get("noise_sigma", 0.0)),
            ShaperFile=shaper,
            NSamples=n_samples,
            BunchIdStart=int(readout["bunch_id_start"]),
            BunchIdEnd=int(readout["bunch_id_end"]),
            StartSamplingBC=int(readout["start_sampling_bc"]),
            OFWeightsEnergy=of_energy,
            OFWeightsTime=of_time,
            ElectronCut=cuts.get("electron", cuts.get("electron_cut", 1.0)),
            PositronCut=cuts.get("positron", cuts.get("positron_cut", 1.0)),
            GammaCut=cuts.get("gamma", cuts.get("gamma_cut", 1.0)),
            ProtonCut=cuts.get("proton", cuts.get("photon_cut", 1.0)),
            Segments=segments,
            ValidateThickness=False,
            DataPackage=DataPackage,
        )


class DeadMaterialVolume(Logger):
    """Unified representation of passive dead materials (cryostats, solenoid, cracks)."""

    def __init__(
        self,
        Name: str,
        Plates: Plates = Plates.Horizontal,
        NofLayers: int = 1,
        AbsorberThickness: float = 0.0,
        GapThickness: float = 0.0,
        RMin: float = 0.0,
        RMax: float = 0.0,
        ZSize: float = 0.0,
        Center: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        AbsorberMaterial: str = "G4_Al",
        GapMaterial: str = "Vacuum",
        Color: str = "gray",
        MagneticField: Optional[Dict[str, Any]] = None,
        PolyconePlanes: Optional[Dict[str, List[float]]] = None,
        ElectronCut: float = 1.0,
        PositronCut: float = 1.0,
        GammaCut: float = 1.0,
        ProtonCut: float = 1.0,
    ) -> None:
        """Initializes a passive dead material volume with explicit CamelCase arguments."""
        super().__init__()
        self.Name = str(Name)
        self.Plates = Plates if isinstance(Plates, _PlatesEnum) else _PlatesEnum(int(Plates))
        self.NofLayers = int(NofLayers)
        if AbsorberThickness > 0.0:
            self.AbsorberThickness = float(AbsorberThickness)
        else:
            self.AbsorberThickness = float(ZSize) if self.Plates == _PlatesEnum.Vertical else float(RMax - RMin)
        self.GapThickness = float(GapThickness)
        self.RMin = float(RMin)
        self.RMax = float(RMax)
        self.ZSize = float(ZSize)
        self.X, self.Y, self.Z = float(Center[0]), float(Center[1]), float(Center[2])
        self.AbsorberMaterial = str(AbsorberMaterial)
        self.GapMaterial = str(GapMaterial)
        self.Material = self.AbsorberMaterial
        self.Color = str(Color)
        self.MagneticField: Optional[Dict[str, Any]] = dict(MagneticField) if MagneticField else None
        self.PolyconePlanes = PolyconePlanes
        self.Visualization = True
        self.Cuts = ProductionCuts(
            ElectronCut=ElectronCut,
            PositronCut=PositronCut,
            GammaCut=GammaCut,
            ProtonCut=ProtonCut,
        )

    @property
    def r_min(self) -> float:
        return self.RMin

    @property
    def r_max(self) -> float:
        return self.RMax

    @property
    def z_size(self) -> float:
        return self.ZSize

    @property
    def plates(self) -> Plates:
        return self.Plates

    def name(self) -> str:
        """Returns volume name formatted for Geant4."""
        return self.Name.replace("::", "_")

    def volume(self) -> "DeadMaterialVolume":
        """Returns self as the volume provider."""
        return self

    def to_dict(self) -> Dict[str, Any]:
        """Serializes the passive volume to canonical JSON dictionary."""
        plates_str = "Horizontal"
        if self.Plates == Plates.Vertical:
            plates_str = "Vertical"
        elif self.Plates == Plates.Polycone:
            plates_str = "Polycone"

        d: Dict[str, Any] = {
            "name": self.Name,
            "plates": plates_str,
            "materials": {
                "absorber": self.AbsorberMaterial,
                "gap": self.GapMaterial,
            },
            "geometry": {
                "nof_layers": self.NofLayers,
                "absorber_thickness": self.AbsorberThickness,
                "gap_thickness": self.GapThickness,
                "rmin": self.RMin,
                "rmax": self.RMax,
                "z_size": self.ZSize,
                "center": [self.X, self.Y, self.Z],
            },
            "cuts": self.Cuts.to_dict(),
        }
        if self.MagneticField is not None:
            d["magnetic_field"] = dict(self.MagneticField)
        if self.PolyconePlanes:
            d["polycone"] = self.PolyconePlanes
        return d

    @classmethod
    def from_dict(cls, Data: Dict[str, Any]) -> "DeadMaterialVolume":
        """Deserializes a DeadMaterialVolume from canonical JSON dictionary."""
        geom = Data.get("geometry", {})
        mats = Data.get("materials", {})
        cuts = Data.get("cuts", {})

        plates_raw = Data.get("plates", geom.get("plates", "Horizontal"))
        if isinstance(plates_raw, str):
            plates = (
                Plates.Vertical
                if plates_raw == "Vertical"
                else (Plates.Polycone if plates_raw == "Polycone" else Plates.Horizontal)
            )
        else:
            plates = Plates(int(plates_raw))

        return cls(
            Name=Data["name"],
            Plates=plates,
            NofLayers=geom.get("nof_layers", 1),
            AbsorberThickness=geom.get("absorber_thickness", 0.0),
            GapThickness=geom.get("gap_thickness", 0.0),
            RMin=geom.get("rmin", geom.get("r_min", 0.0)),
            RMax=geom.get("rmax", geom.get("r_max", 0.0)),
            ZSize=geom.get("z_size", 0.0),
            Center=tuple(geom.get("center", [0.0, 0.0, 0.0])),
            AbsorberMaterial=mats.get("absorber", Data.get("material", "G4_Al")),
            GapMaterial=mats.get("gap", "Vacuum"),
            Color=geom.get("color", "gray"),
            MagneticField=Data.get("magnetic_field", None),
            PolyconePlanes=Data.get("polycone", Data.get("polycone_planes", None)),
            ElectronCut=cuts.get("electron", cuts.get("electron_cut", 1.0)),
            PositronCut=cuts.get("positron", cuts.get("positron_cut", 1.0)),
            GammaCut=cuts.get("gamma", cuts.get("gamma_cut", 1.0)),
            ProtonCut=cuts.get("proton", cuts.get("photon_cut", 1.0)),
        )
