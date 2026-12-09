"""
DetectorConstruction.py - Top-level orchestrator for ATLAS v2 detector geometry.

Implements file-driven JSON geometry saving/loading, Geant4 compilation,
and integration with the visualizer.
"""

from typing import Any, Dict, List, Optional
import json
import os
import ROOT
from rich import box
from rich.console import Console
from rich.table import Table

from GaugiKernel import Configurable, Logger
from GaugiKernel.DataPath import get_data_file
from GeoKernel.DetectorFlags import DetectorType
from ATLAS.Layer import CaloSamplingLayer, DeadMaterialVolume, Plates

__all__ = ["AtlasDetectorConstruction", "DetectorConstruction"]


def _default_atlas_geo_file() -> str:
    """Returns the default path to canonical atlas_geometry.json in build/data/ATLAS/."""
    return get_data_file(Package="ATLAS", Filename="atlas_geometry.json")


class AtlasDetectorConstruction(Configurable):
    """
    Python orchestrator for the ATLAS calorimeter geometry (v2).
    Supports file-driven JSON geometry, fast C++ Geant4 compilation, and 3D visualization.
    """

    DetectorType: DetectorType = DetectorType.ATLAS
    AtlasG4: bool = False
    NeedsFastSimulation: bool = False

    def __init__(
        self,
        Name: str = "ATLAS",
        EnableMagneticField: bool = True,
        MagFieldMode: str = "",
        FieldBz: Optional[float] = None,
        AtlasFieldMap: str = "",
        AtlasFullField: bool = False,
        CutOnPhi: bool = False,
        GeometryFile: Optional[str] = None,
    ) -> None:
        """Initializes AtlasDetectorConstruction."""
        if GeometryFile is not None:
            self.geometry_file = GeometryFile
        else:
            self.geometry_file = _default_atlas_geo_file()

        if self.geometry_file and not os.path.isfile(self.geometry_file):
            raise FileNotFoundError(
                f"ATLAS geometry file not found: '{self.geometry_file}'. "
                "Generate it by running geometry/ATLAS/python/AtlasCfg.py."
            )

        super().__init__(
            ROOT.ATLAS.DetectorConstruction,
            Name,
            EnableMagneticField=bool(EnableMagneticField),
            MagFieldMode=str(MagFieldMode),
            FieldBz=float(FieldBz) if FieldBz is not None else 0.0,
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
        """Returns all active readout samplings."""
        expanded: List[CaloSamplingLayer] = []
        for samp in self.samplings:
            expanded.extend(samp.expand_segments() if hasattr(samp, "expand_segments") else [samp])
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
                "version": "1.0",
                "detector": "ATLAS",
                "description": "ATLAS Calorimeter official canonical geometry specification",
            },
            "volumes": [],
        }

        seen_names = set()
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
        """Saves current geometry to a JSON file."""
        data = self.to_dict()
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        self.geometry_file = filepath

    def load(self, filepath: str) -> None:
        """Loads the geometry from a JSON file into Python."""
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.samplings.clear()
        self.dead_materials.clear()
        self.geometry_file = filepath

        for item in data.get("volumes", []):
            if "readout" in item and item["readout"] is not None:
                self.samplings.append(CaloSamplingLayer.from_dict(item))
            else:
                self.dead_materials.append(DeadMaterialVolume.from_dict(item))

    def compile(self) -> None:
        """
        Prepares the C++ detector construction by configuring the JSON geometry file.
        If the geometry file does not exist on disk, saves it first.
        """
        if not self.geometry_file:
            raise ValueError("ATLAS geometry_file path must be set before compiling.")
        if not os.path.isfile(self.geometry_file):
            self.save(self.geometry_file)
        self._c_ptr.setProperty("GeometryFile", self.geometry_file)

    def view(self, port: int = 8080) -> None:
        """Launches the interactive 3D WebGL detector visualizer in browser."""
        from visualizer import launch_visualizer
        if not os.path.isfile(self.geometry_file):
            self.save(self.geometry_file)
        launch_visualizer(self.geometry_file, port=port)

    def export_vector_pdf(self, output_filepath: str, view: str = "rz") -> None:
        """Generates a 100% mathematically vectorized PDF technical drawing."""
        from visualizer import export_vector_pdf
        if not os.path.isfile(self.geometry_file):
            self.save(self.geometry_file)
        export_vector_pdf(self.geometry_file, output_filepath, view=view)

    def summary(self) -> None:
        """Displays colorized Rich summary tables of calorimeter layers and passive volumes."""
        base_console = Console()
        console = Console(width=max(140, base_console.width))
        det_styles: Dict[str, str] = {
            "TTEM": "bold cyan",
            "TILE": "bold magenta",
            "TTHEC": "bold yellow",
            "FCALEM": "bold green",
            "FCALHAD": "bold red",
        }

        table = Table(
            title="\n[bold blue]ATLAS v1 Calorimeter Samplings[/bold blue]",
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
                title="\n[bold yellow]ATLAS v1 Dead Material Volumes[/bold yellow]",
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
            dm_table.add_column("Magnetic Field", justify="center", style="bold red", no_wrap=True, footer="-")

            for dm in self.dead_materials:
                mf_str = "-"
                if dm.MagneticField:
                    mf_type = dm.MagneticField.get("type", "SOLENOID")
                    mf_bz = dm.MagneticField.get("bz", 0.0)
                    mf_str = f"{mf_type} ({mf_bz:.2f} T)"
                dm_table.add_row(
                    dm.Name,
                    dm.Plates.name,
                    dm.AbsorberMaterial,
                    dm.GapMaterial,
                    f"{dm.r_min:.1f}",
                    f"{dm.r_max:.1f}",
                    f"{dm.z_size:.1f}",
                    f"{dm.Z:.1f}",
                    mf_str,
                )
            console.print(dm_table)


DetectorConstruction = AtlasDetectorConstruction
