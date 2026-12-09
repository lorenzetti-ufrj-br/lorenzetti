"""
GALTIC - General Argon Liquid and Tile Integrated Calorimeter.

Provides unified layer primitives, fluent builders, and file-driven Geant4 construction.
"""

from .Layer import (
    Plates,
    ProductionCuts,
    ReadoutSegment,
    CaloSamplingLayer,
    DeadMaterialVolume,
    LArBarrelBuilder,
    TileCalBuilder,
    LArEMECBuilder,
    HECBuilder,
    DeadMaterialBuilder,
)
from . import GalticCfg_v1
from . import GalticCfg_v2
from .DetectorConstruction import DetectorConstruction

__all__ = [
    "DetectorConstruction",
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
    "GalticCfg_v1",
    "GalticCfg_v2",
]
