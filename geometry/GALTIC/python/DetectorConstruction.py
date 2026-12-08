"""
DetectorConstruction.py - Top-level orchestrator for GALTIC detector geometry.

Implements file-driven JSON geometry saving/loading, Geant4 compilation,
and integration with the visualizer.
"""

from typing import Any, Dict, List, Optional, Set
import json
import os
import ROOT
from prettytable import PrettyTable

from GaugiKernel import Configurable
from GaugiKernel.DataPath import get_data_file
from GALTIC.Layer import CaloSamplingLayer, DeadMaterialVolume, Plates

__all__ = ["GalticDetectorConstruction", "DetectorConstruction"]


def _default_geo_file(Version: int = 1) -> str:
    """Returns the canonical JSON path in build/data/GALTIC/ for Version (1 or 2)."""
    if not isinstance(Version, int) or isinstance(Version, bool) or Version not in (1, 2):
        raise ValueError(f"Unsupported GALTIC Version={Version!r}. Expected integer 1 or 2.")
    filename = f"galtic_v{Version}_geometry.json"
    return get_data_file(Package="GALTIC", Filename=filename)


class GalticDetectorConstruction(Configurable):
    """
    Python orchestrator for the GALTIC calorimeter geometry.
    Supports file-driven JSON geometry, Version=1 and Version=2 configurations,
    Geant4 compilation, and 3D visualization.
    """

    def __init__(
        self,
        Name: str = "GALTIC",
        Version: int = 1,
        UseMagneticField: bool = False,
        CutOnPhi: bool = False,
        GeometryFile: Optional[str] = None,
        CheckOverlaps: bool = True,
    ) -> None:
        """
        Initializes GalticDetectorConstruction.

        Args:
            Name: Instance name.
            Version: Geometry version integer (1 or 2).
            UseMagneticField: Whether to activate magnetic field.
            CutOnPhi: Restrict phi range.
            GeometryFile: Optional path to JSON geometry file. Pass "" to force programmatic build.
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

        super().__init__(
            ROOT.DetectorConstruction_v1,
            Name,
            UseMagneticField=UseMagneticField,
            CutOnPhi=CutOnPhi,
            GeometryFile=self.geometry_file if os.path.isfile(self.geometry_file) else "",
        )

        self.samplings: List[CaloSamplingLayer] = []
        self.dead_materials: List[DeadMaterialVolume] = []

        if self.geometry_file and os.path.isfile(self.geometry_file):
            self.load(self.geometry_file)
        else:
            if self.Version == 2:
                from GALTIC.GalticCfg_v2 import getGalticAllSamplings, getGalticAllDeadMaterials
            else:
                from GALTIC.GalticCfg_v1 import getGalticAllSamplings, getGalticAllDeadMaterials
            self.samplings.extend(getGalticAllSamplings())
            self.dead_materials.extend(getGalticAllDeadMaterials())

    @property
    def layers(self) -> List[CaloSamplingLayer]:
        """Returns the list of active sampling layers."""
        return self.samplings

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
        """Displays summary tables of calorimeter layers and passive volumes."""
        table = PrettyTable()
        table.field_names = ["Sampling", "Detector", "Rmin (mm)", "Rmax (mm)", "Z_size (mm)", "dEta x dPhi", "Noise (MeV)"]
        for s in self.samplings:
            table.add_row([
                s.Name,
                s.Detector.name,
                f"{s.RMin:.1f}",
                f"{s.RMax:.1f}",
                f"{s.ZSize:.1f}",
                f"{s.DeltaEta:.3f} x {s.DeltaPhi:.3f}",
                f"{s.Noise:.1f}",
            ])
        print("\n=== GALTIC Calorimeter Samplings ===")
        print(table)


DetectorConstruction = GalticDetectorConstruction
