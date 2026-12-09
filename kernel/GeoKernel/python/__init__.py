"""
GeoKernel - Central geometry kernel and foundational primitives for Lorenzetti.

Provides:
  - Primitives: Plates, ProductionCuts, ReadoutSegment, CaloSamplingLayer, DeadMaterialVolume
  - Helpers: compute_phi_bins, compute_eta_bins
  - Factory: DetectorType, DetectorFlags, DetectorConstructionCfg, get_available_detectors, get_data_dir
  - Visualizer: VectorPdfExporter, CadReader, launch_visualizer, export_vector_pdf
"""

from GeoKernel.Layer import (
    Plates,
    ProductionCuts,
    ReadoutSegment,
    CaloSamplingLayer,
    DeadMaterialVolume,
    compute_phi_bins,
    compute_eta_bins,
)
from GeoKernel.Readout import (
    ReadoutType,
    AtlasReadoutId,
    CellReadout,
    GridReadout,
    BoxRZReadout,
    AccordionReadout,
    WheelCompartmentReadout,
    WedgeModuleReadout,
    TubeElectrodeReadout,
)
from GeoKernel.DetectorFlags import DetectorFlags, DetectorType
from GeoKernel.DetectorConstructionCfg import (
    DetectorConstructionCfg,
    get_available_detectors,
    get_data_dir,
)
from GeoKernel.visualizer import (
    launch_visualizer,
    VectorPdfExporter,
    export_vector_pdf,
    CadReader,
)

__all__ = [
    "Plates",
    "ProductionCuts",
    "ReadoutSegment",
    "CaloSamplingLayer",
    "DeadMaterialVolume",
    "compute_phi_bins",
    "compute_eta_bins",
    "ReadoutType",
    "AtlasReadoutId",
    "CellReadout",
    "GridReadout",
    "BoxRZReadout",
    "AccordionReadout",
    "WheelCompartmentReadout",
    "WedgeModuleReadout",
    "TubeElectrodeReadout",
    "DetectorType",
    "DetectorFlags",
    "DetectorConstructionCfg",
    "get_available_detectors",
    "get_data_dir",
    "launch_visualizer",
    "VectorPdfExporter",
    "export_vector_pdf",
    "CadReader",
]
