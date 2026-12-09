"""
ATLAS - High-fidelity declarative JSON ATLAS detector package (v1).
"""

from ATLAS.DetectorConstruction import AtlasDetectorConstruction, DetectorConstruction
from ATLAS.Layer import (
    CaloSamplingLayer,
    DeadMaterialVolume,
    Plates,
    ProductionCuts,
    ReadoutSegment,
    AtlasEmbBuilder,
    AtlasTileBuilder,
    AtlasEmecBuilder,
    AtlasHecBuilder,
    AtlasFcalBuilder,
    AtlasDeadMaterialBuilder,
)
from ATLAS.AtlasCfg import getAtlasAllSamplings, getAtlasAllDeadMaterials

__all__ = [
    "AtlasDetectorConstruction",
    "DetectorConstruction",
    "CaloSamplingLayer",
    "DeadMaterialVolume",
    "Plates",
    "ProductionCuts",
    "ReadoutSegment",
    "AtlasEmbBuilder",
    "AtlasTileBuilder",
    "AtlasEmecBuilder",
    "AtlasHecBuilder",
    "AtlasFcalBuilder",
    "AtlasDeadMaterialBuilder",
    "getAtlasAllSamplings",
    "getAtlasAllDeadMaterials",
]
