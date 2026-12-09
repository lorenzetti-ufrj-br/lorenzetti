"""
DetectorConstruction.py - Top-level orchestrator for GALTIC detector geometry.

Implements file-driven JSON geometry saving/loading, Geant4 compilation,
and integration with the visualizer.
"""

from typing import Any, Dict, List, Optional, Set
import json
import os
import ROOT
from rich import box
from rich.console import Console
from rich.table import Table

from GaugiKernel import Configurable
from GaugiKernel.DataPath import get_data_file
from GeoKernel.DetectorFlags import DetectorType
from GALTIC.Layer import CaloSamplingLayer, DeadMaterialVolume, Plates

__all__ = ["DetectorConstruction"]


def _default_geo_file(Version: int = 1) -> str:
    """Returns the canonical JSON path in build/data/GALTIC/ for Version (1 or 2)."""
    if not isinstance(Version, int) or isinstance(Version, bool) or Version not in (1, 2):
        raise ValueError(f"Unsupported GALTIC Version={Version!r}. Expected integer 1 or 2.")
    filename = f"galtic_v{Version}_geometry.json"
    return get_data_file(Package="GALTIC", Filename=filename)


class DetectorConstruction(Configurable):
    """
    Python orchestrator for the GALTIC calorimeter geometry.
    Supports file-driven JSON geometry, Version=1 and Version=2 configurations,
    Geant4 compilation, and 3D visualization.
    """

    DetectorType: DetectorType = DetectorType.GALTIC
    AtlasG4: bool = False
    NeedsFastSimulation: bool = False

    def __init__(
        self,
        Name: str = "GALTIC",
        Version: int = 1,
        MagFieldMode: str = "NONE",
        FieldBz: float = 2.0,
        SolenoidRIn: float = 1200.0,
        SolenoidROut: float = 1250.0,
        SolenoidHalfZ: float = 2650.0,
        FieldRMax: float = 4500.0,
        FieldZMax: float = 6500.0,
        AtlasFieldMap: str = "",
        AtlasFullField: bool = False,
        CutOnPhi: bool = False,
        GeometryFile: Optional[str] = None,
        CheckOverlaps: bool = True,
    ) -> None:
        """
        Initializes GALTIC DetectorConstruction.

        Args:
            Name: Instance name.
            Version: Geometry version integer (1 or 2).
            MagFieldMode: Magnetic field model ('NONE', 'SOLENOID', or 'ATLAS_MAP').
            FieldBz: Central axial field Bz(0, 0) in Tesla (SOLENOID mode).
            SolenoidRIn: Coil inner radius in mm (SOLENOID mode).
            SolenoidROut: Coil outer radius in mm (SOLENOID mode).
            SolenoidHalfZ: Coil half-length in mm (SOLENOID mode).
            FieldRMax: Radial evaluation envelope in mm (SOLENOID mode).
            FieldZMax: Longitudinal |z| evaluation envelope in mm (SOLENOID mode).
            AtlasFieldMap: Path to ATLAS 3D field map ROOT file (ATLAS_MAP mode).
            AtlasFullField: Full-world ATLAS map toggle (ATLAS_MAP mode).
            CutOnPhi: Restrict phi range.
            GeometryFile: Optional path to JSON geometry file. Pass "" for an empty container
                to be populated programmatically via add_layer()/add_dead_material().
            CheckOverlaps: Whether to enable Geant4 overlap checking.
        """
        if not isinstance(Version, int) or isinstance(Version, bool) or Version not in (1, 2):
            raise ValueError(f"Unsupported GALTIC Version={Version!r}. Expected integer 1 or 2.")

        self.Version: int = Version
        self.CheckOverlaps: bool = bool(CheckOverlaps)

        if GeometryFile is not None:
            self.geometry_file = GeometryFile
        else:
            self.geometry_file = _default_geo_file(Version=self.Version)

        if self.geometry_file and not os.path.isfile(self.geometry_file):
            raise FileNotFoundError(
                f"GALTIC geometry file not found: '{self.geometry_file}'. "
                f"Ensure build/data/GALTIC/galtic_v{self.Version}_geometry.json exists "
                f"(or generate it by running GalticCfg_v{self.Version}.py)."
            )

        super().__init__(
            ROOT.GALTIC.DetectorConstruction,
            Name,
            MagFieldMode=str(MagFieldMode),
            FieldBz=float(FieldBz),
            SolenoidRIn=float(SolenoidRIn),
            SolenoidROut=float(SolenoidROut),
            SolenoidHalfZ=float(SolenoidHalfZ),
            FieldRMax=float(FieldRMax),
            FieldZMax=float(FieldZMax),
            AtlasFieldMap=str(AtlasFieldMap),
            AtlasFullField=bool(AtlasFullField),
            CutOnPhi=CutOnPhi,
            GeometryFile=self.geometry_file,
        )

        self.samplings: List[CaloSamplingLayer] = []
        self.dead_materials: List[DeadMaterialVolume] = []

        if self.geometry_file:
            self.load(self.geometry_file)

    @property
    def layers(self) -> List[CaloSamplingLayer]:
        """Returns the list of active sampling layers."""
        return self.samplings

    def get_samplings(self) -> List[CaloSamplingLayer]:
        """Returns all active readout samplings with multi-segment layers expanded."""
        expanded: List[CaloSamplingLayer] = []
        for samp in self.samplings:
            expanded.extend(samp.expand_segments())
        return expanded

    def add_layer(self, layer: CaloSamplingLayer) -> None:
        """Adds an active calorimeter sampling layer."""
        self.samplings.append(layer)

    def add_dead_material(self, dm: DeadMaterialVolume) -> None:
        """Adds a passive dead material volume."""
        self.dead_materials.append(dm)

    def to_dict(self) -> Dict[str, Any]:
        """Returns geometry data serialized as a dictionary."""
        data: Dict[str, Any] = {
            "metadata": {
                "version": str(self.Version),
                "detector": "GALTIC",
                "description": (
                    "General Argon Liquid and Tile Integrated Calorimeter canonical specification"
                ),
            },
            "volumes": [],
        }

        seen_names: Set[str] = set()

        for layer in self.samplings:
            if layer.Name not in seen_names:
                seen_names.add(layer.Name)
                data["volumes"].append(layer.to_dict())

        for dm in self.dead_materials:
            if dm.Name not in seen_names:
                seen_names.add(dm.Name)
                data["volumes"].append(dm.to_dict())

        return data

    def save(self, filepath: str) -> None:
        """
        Exports the entire detector definition to a JSON file.

        Args:
            filepath: Target file path.
        """
        data = self.to_dict()
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def load(self, filepath: str) -> None:
        """
        Loads the geometry from a JSON file into Python.

        Args:
            filepath: Path to JSON geometry file.
        """
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.samplings.clear()
        self.dead_materials.clear()
        self.geometry_file = filepath

        for item in data.get("volumes", []):
            if "readout" in item and item["readout"] is not None:
                self.samplings.append(CaloSamplingLayer.from_dict(item, DataPackage="GALTIC"))
            else:
                self.dead_materials.append(DeadMaterialVolume.from_dict(item))

    def compile(self) -> None:
        """
        Prepares the C++ detector construction by configuring the JSON geometry file.
        If the geometry file does not exist on disk, saves it first.
        """
        if not self.geometry_file:
            raise ValueError("GALTIC geometry_file path must be set before compiling.")
        if not os.path.isfile(self.geometry_file):
            self.save(self.geometry_file)
        self._c_ptr.setProperty("GeometryFile", self.geometry_file)

    def summary(self) -> None:
        """Displays colorized Rich summary tables of calorimeter layers and passive volumes."""
        base_console = Console()
        console = Console(width=max(140, base_console.width))
        det_styles: Dict[str, str] = {
            "TTEM": "bold cyan",
            "TILE": "bold magenta",
            "TTHEC": "bold yellow",
        }

        table = Table(
            title=f"\n[bold blue]GALTIC v{self.Version} Calorimeter Samplings[/bold blue]",
            box=box.ROUNDED,
            border_style="grey50",
            header_style="bold blue",
            show_footer=True,
            footer_style="bold blue",
        )
        table.add_column("Sampling", style="bold white", no_wrap=True, footer=f"Total: {len(self.samplings)}")
        table.add_column("Detector", justify="center", no_wrap=True, footer="-")
        table.add_column("Rmin (mm)", justify="right", style="green", no_wrap=True, footer="-")
        table.add_column("Rmax (mm)", justify="right", style="green", no_wrap=True, footer="-")
        table.add_column("Z_size (mm)", justify="right", style="cyan", no_wrap=True, footer="-")
        table.add_column("Z (mm)", justify="right", style="cyan", no_wrap=True, footer="-")
        table.add_column("dEta x dPhi", justify="center", style="blue", no_wrap=True, footer="-")
        table.add_column("Noise (MeV)", justify="right", style="yellow", no_wrap=True, footer="-")
        table.add_column("Shaper", style="dim cyan", no_wrap=True, footer="-")

        for s in self.samplings:
            det_name = s.detector_name
            det_style = det_styles.get(det_name, "bold white")
            table.add_row(
                s.Name,
                f"[{det_style}]{det_name}[/{det_style}]",
                f"{s.RMin:.1f}",
                f"{s.RMax:.1f}",
                f"{s.ZSize:.1f}",
                f"{s.Z:.1f}",
                f"{s.DeltaEta:.4f} x {s.DeltaPhi:.4f}",
                f"{s.Noise:.1f}",
                s.PulseFile,
            )
        console.print(table)

        if self.dead_materials:
            dm_table = Table(
                title=f"\n[bold yellow]GALTIC v{self.Version} Dead Material Volumes[/bold yellow]",
                box=box.ROUNDED,
                border_style="grey50",
                header_style="bold yellow",
                show_footer=True,
                footer_style="bold yellow",
            )
            dm_table.add_column("Dead Material", style="bold white", no_wrap=True, footer=f"Total: {len(self.dead_materials)}")
            dm_table.add_column("Plates", justify="center", style="magenta", no_wrap=True, footer="-")
            dm_table.add_column("Absorber", style="green", no_wrap=True, footer="-")
            dm_table.add_column("Gap", style="dim white", no_wrap=True, footer="-")
            dm_table.add_column("Rmin (mm)", justify="right", style="green", no_wrap=True, footer="-")
            dm_table.add_column("Rmax (mm)", justify="right", style="green", no_wrap=True, footer="-")
            dm_table.add_column("Z_size (mm)", justify="right", style="cyan", no_wrap=True, footer="-")
            dm_table.add_column("Z (mm)", justify="right", style="cyan", no_wrap=True, footer="-")

            for dm in self.dead_materials:
                dm_table.add_row(
                    dm.Name,
                    dm.Plates.name,
                    dm.AbsorberMaterial,
                    dm.GapMaterial,
                    f"{dm.RMin:.1f}",
                    f"{dm.RMax:.1f}",
                    f"{dm.ZSize:.1f}",
                    f"{dm.Z:.1f}",
                )
            console.print(dm_table)
