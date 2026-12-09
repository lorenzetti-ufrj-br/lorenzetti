#!/usr/bin/env python3
"""
GalticCfg_v1.py - Canonical version 1 geometry generator for GALTIC.

Defines all 27 active sampling layers and 7 passive dead material volumes with explicit
electronics and Optimal Filter parameters. Run directly as a script to print the geometry
summary table and write galtic_v1_geometry.json.
"""

import argparse
from typing import List
import numpy as np

from CaloCell.CaloDefs import CaloSampling
from GALTIC.Layer import (
    CaloSamplingLayer,
    DeadMaterialVolume,
    LArBarrelBuilder,
    TileCalBuilder,
    LArEMECBuilder,
    HECBuilder,
    DeadMaterialBuilder,
    Plates,
)

__all__ = [
    "getGalticLArBarrelCfg",
    "getGalticTileBarrelCfg",
    "getGalticTileExtendedCfg",
    "getGalticLArEMECCfg",
    "getGalticHECCfg",
    "getGalticDeadMaterialsCfg",
    "getGalticAllSamplings",
    "getGalticAllDeadMaterials",
]

# Explicit LAr / Tile readout profiles written into galtic_v1_geometry.json
_LAR_SHAPER: str = "pulseLar.dat"
_LAR_NSAMPLES: int = 5
_LAR_BCID_START: int = -21
_LAR_BCID_END: int = 3
_LAR_START_SAMPLING_BC: int = -2
_LAR_OF_ENERGY: List[float] = [-0.0000853580, 0.265132, 0.594162, 0.389505, 0.124353]
_LAR_OF_TIME: List[float] = [
    -0.0000853580,
    -12.870312690734863,
    -27.39136505126953,
    8.075883865356445,
    13.768877029418945,
]

_TILE_SHAPER: str = "pulseTile.dat"
_TILE_NSAMPLES: int = 7
_TILE_BCID_START: int = -6
_TILE_BCID_END: int = 4
_TILE_START_SAMPLING_BC: int = -3
_TILE_OF_ENERGY: List[float] = [-0.3781, -0.3572, 0.1808, 0.8125, 0.2767, -0.2056, -0.3292]
_TILE_OF_TIME: List[float] = [
    0.197277,
    -2.336666,
    -18.474749,
    -0.247639,
    14.832119,
    4.627806,
    1.401852,
]


def getGalticLArBarrelCfg() -> List[CaloSamplingLayer]:
    """Returns the 4 active sampling layers of the central LAr Barrel (EMB) in version 1."""
    return [
        LArBarrelBuilder("LAr::PSB", CaloSampling.PSB)
        .radii(RMin=1460.0, RMax=1471.01)
        .z_length(ZSize=6800.0)
        .segmentation(NofLayers=1, AbsorberThickness=0.01, GapThickness=11.0)
        .materials(Absorber="Vacuum", Gap="liquidArgon")
        .granularity(DeltaEta=0.025, DeltaPhi=np.pi / 32.0)
        .electronics(
            Noise=90.0,
            ShaperFile=_LAR_SHAPER,
            NSamples=_LAR_NSAMPLES,
            BunchIdStart=_LAR_BCID_START,
            BunchIdEnd=_LAR_BCID_END,
            StartSamplingBC=_LAR_START_SAMPLING_BC,
            OFWeightsEnergy=_LAR_OF_ENERGY,
            OFWeightsTime=_LAR_OF_TIME,
        )
        .build(),

        LArBarrelBuilder("LAr::EMB1", CaloSampling.EMB1)
        .radii(RMin=1500.0, RMax=1596.0)
        .z_length(ZSize=6800.0)
        .segmentation(NofLayers=16, AbsorberThickness=1.51, GapThickness=4.49)
        .granularity(DeltaEta=0.00325, DeltaPhi=np.pi / 32.0)
        .electronics(
            Noise=26.0,
            ShaperFile=_LAR_SHAPER,
            NSamples=_LAR_NSAMPLES,
            BunchIdStart=_LAR_BCID_START,
            BunchIdEnd=_LAR_BCID_END,
            StartSamplingBC=_LAR_START_SAMPLING_BC,
            OFWeightsEnergy=_LAR_OF_ENERGY,
            OFWeightsTime=_LAR_OF_TIME,
        )
        .build(),

        LArBarrelBuilder("LAr::EMB2", CaloSampling.EMB2)
        .radii(RMin=1596.0, RMax=1926.0)
        .z_length(ZSize=6800.0)
        .segmentation(NofLayers=55, AbsorberThickness=1.70, GapThickness=4.30)
        .granularity(DeltaEta=0.025, DeltaPhi=np.pi / 128.0)
        .electronics(
            Noise=60.0,
            ShaperFile=_LAR_SHAPER,
            NSamples=_LAR_NSAMPLES,
            BunchIdStart=_LAR_BCID_START,
            BunchIdEnd=_LAR_BCID_END,
            StartSamplingBC=_LAR_START_SAMPLING_BC,
            OFWeightsEnergy=_LAR_OF_ENERGY,
            OFWeightsTime=_LAR_OF_TIME,
        )
        .build(),

        LArBarrelBuilder("LAr::EMB3", CaloSampling.EMB3)
        .radii(RMin=1926.0, RMax=1980.0)
        .z_length(ZSize=6800.0)
        .segmentation(NofLayers=9, AbsorberThickness=1.70, GapThickness=4.30)
        .granularity(DeltaEta=0.05, DeltaPhi=np.pi / 128.0)
        .electronics(
            Noise=40.0,
            ShaperFile=_LAR_SHAPER,
            NSamples=_LAR_NSAMPLES,
            BunchIdStart=_LAR_BCID_START,
            BunchIdEnd=_LAR_BCID_END,
            StartSamplingBC=_LAR_START_SAMPLING_BC,
            OFWeightsEnergy=_LAR_OF_ENERGY,
            OFWeightsTime=_LAR_OF_TIME,
        )
        .build(),
    ]


def getGalticTileBarrelCfg() -> List[CaloSamplingLayer]:
    """Returns the 3 radial sampling layers of the central TileCal Barrel in version 1."""
    return [
        TileCalBuilder("TILE::TileCal1", CaloSampling.TileCal1)
        .radii(RMin=2283.0, RMax=2683.0)
        .length_and_center(ZSize=6048.0, ZCenter=0.0)
        .segmentation(NofLayers=4, AbsorberThickness=60.0, GapThickness=40.0)
        .granularity(DeltaEta=0.1, DeltaPhi=np.pi / 32.0)
        .electronics(
            Noise=20.0,
            ShaperFile=_TILE_SHAPER,
            NSamples=_TILE_NSAMPLES,
            BunchIdStart=_TILE_BCID_START,
            BunchIdEnd=_TILE_BCID_END,
            StartSamplingBC=_TILE_START_SAMPLING_BC,
            OFWeightsEnergy=_TILE_OF_ENERGY,
            OFWeightsTime=_TILE_OF_TIME,
        )
        .build(),

        TileCalBuilder("TILE::TileCal2", CaloSampling.TileCal2)
        .radii(RMin=2683.0, RMax=3783.0)
        .length_and_center(ZSize=6048.0, ZCenter=0.0)
        .segmentation(NofLayers=11, AbsorberThickness=62.0, GapThickness=38.0)
        .granularity(DeltaEta=0.1, DeltaPhi=np.pi / 32.0)
        .electronics(
            Noise=20.0,
            ShaperFile=_TILE_SHAPER,
            NSamples=_TILE_NSAMPLES,
            BunchIdStart=_TILE_BCID_START,
            BunchIdEnd=_TILE_BCID_END,
            StartSamplingBC=_TILE_START_SAMPLING_BC,
            OFWeightsEnergy=_TILE_OF_ENERGY,
            OFWeightsTime=_TILE_OF_TIME,
        )
        .build(),

        TileCalBuilder("TILE::TileCal3", CaloSampling.TileCal3)
        .radii(RMin=3783.0, RMax=4283.0)
        .length_and_center(ZSize=6048.0, ZCenter=0.0)
        .segmentation(NofLayers=5, AbsorberThickness=62.0, GapThickness=38.0)
        .granularity(DeltaEta=0.2, DeltaPhi=np.pi / 32.0)
        .electronics(
            Noise=20.0,
            ShaperFile=_TILE_SHAPER,
            NSamples=_TILE_NSAMPLES,
            BunchIdStart=_TILE_BCID_START,
            BunchIdEnd=_TILE_BCID_END,
            StartSamplingBC=_TILE_START_SAMPLING_BC,
            OFWeightsEnergy=_TILE_OF_ENERGY,
            OFWeightsTime=_TILE_OF_TIME,
        )
        .build(),
    ]


def getGalticTileExtendedCfg(SideA: bool = True) -> List[CaloSamplingLayer]:
    """Returns the 3 sampling layers of TileCal Extended Barrel for Side A or Side B in version 1."""
    z_center = 5119.0 if SideA else -5119.0
    side_tag = "A" if SideA else "B"
    return [
        TileCalBuilder(f"TILE::TileCalExt1::{side_tag}", CaloSampling.TileExt1)
        .radii(RMin=2283.0, RMax=2683.0)
        .length_and_center(ZSize=2830.0, ZCenter=z_center)
        .segmentation(NofLayers=4, AbsorberThickness=60.0, GapThickness=40.0)
        .granularity(DeltaEta=0.1, DeltaPhi=np.pi / 32.0)
        .electronics(
            Noise=20.0,
            ShaperFile=_TILE_SHAPER,
            NSamples=_TILE_NSAMPLES,
            BunchIdStart=_TILE_BCID_START,
            BunchIdEnd=_TILE_BCID_END,
            StartSamplingBC=_TILE_START_SAMPLING_BC,
            OFWeightsEnergy=_TILE_OF_ENERGY,
            OFWeightsTime=_TILE_OF_TIME,
        )
        .build(),

        TileCalBuilder(f"TILE::TileCalExt2::{side_tag}", CaloSampling.TileExt2)
        .radii(RMin=2683.0, RMax=3783.0)
        .length_and_center(ZSize=2830.0, ZCenter=z_center)
        .segmentation(NofLayers=11, AbsorberThickness=62.0, GapThickness=38.0)
        .granularity(DeltaEta=0.1, DeltaPhi=np.pi / 32.0)
        .electronics(
            Noise=20.0,
            ShaperFile=_TILE_SHAPER,
            NSamples=_TILE_NSAMPLES,
            BunchIdStart=_TILE_BCID_START,
            BunchIdEnd=_TILE_BCID_END,
            StartSamplingBC=_TILE_START_SAMPLING_BC,
            OFWeightsEnergy=_TILE_OF_ENERGY,
            OFWeightsTime=_TILE_OF_TIME,
        )
        .build(),

        TileCalBuilder(f"TILE::TileCalExt3::{side_tag}", CaloSampling.TileExt3)
        .radii(RMin=3783.0, RMax=4283.0)
        .length_and_center(ZSize=2830.0, ZCenter=z_center)
        .segmentation(NofLayers=5, AbsorberThickness=62.0, GapThickness=38.0)
        .granularity(DeltaEta=0.2, DeltaPhi=np.pi / 32.0)
        .electronics(
            Noise=20.0,
            ShaperFile=_TILE_SHAPER,
            NSamples=_TILE_NSAMPLES,
            BunchIdStart=_TILE_BCID_START,
            BunchIdEnd=_TILE_BCID_END,
            StartSamplingBC=_TILE_START_SAMPLING_BC,
            OFWeightsEnergy=_TILE_OF_ENERGY,
            OFWeightsTime=_TILE_OF_TIME,
        )
        .build(),
    ]


def getGalticLArEMECCfg(SideA: bool = True) -> List[CaloSamplingLayer]:
    """Returns the active sampling layers of LAr EMEC for Side A or Side B in version 1."""
    return [
        LArEMECBuilder("LAr::PSE", CaloSampling.PSE, SideA=SideA)
        .geometry(RMin=1232.0, RMax=1700.0, ZSize=5.0, ZCenter=3737.5)
        .materials(Absorber="Vacuum", Gap="liquidArgon")
        .segmentation(NofLayers=1, AbsorberThickness=0.01, GapThickness=4.99)
        .granularity(DeltaEta=0.025, DeltaPhi=np.pi / 32.0)
        .electronics(
            Noise=26.0,
            ShaperFile=_LAR_SHAPER,
            NSamples=_LAR_NSAMPLES,
            BunchIdStart=_LAR_BCID_START,
            BunchIdEnd=_LAR_BCID_END,
            StartSamplingBC=_LAR_START_SAMPLING_BC,
            OFWeightsEnergy=_LAR_OF_ENERGY,
            OFWeightsTime=_LAR_OF_TIME,
        )
        .build(),

        LArEMECBuilder("LAr::EMEC1", CaloSampling.EMEC1, SideA=SideA)
        .geometry(RMin=302.0, RMax=2042.0, ZSize=96.0, ZCenter=3788.0)
        .materials(Absorber="G4_Pb", Gap="liquidArgon")
        .segmentation(NofLayers=16, AbsorberThickness=2.27, GapThickness=3.73)
        .electronics(
            Noise=26.0,
            ShaperFile=_LAR_SHAPER,
            NSamples=_LAR_NSAMPLES,
            BunchIdStart=_LAR_BCID_START,
            BunchIdEnd=_LAR_BCID_END,
            StartSamplingBC=_LAR_START_SAMPLING_BC,
            OFWeightsEnergy=_LAR_OF_ENERGY,
            OFWeightsTime=_LAR_OF_TIME,
        )
        .add_segment(Segment=0, EtaMin=None, EtaMax=1.80, DeltaEta=0.00325, DeltaPhi=np.pi / 32.0)
        .add_segment(Segment=1, EtaMin=1.80, EtaMax=2.00, DeltaEta=0.025, DeltaPhi=np.pi / 32.0)
        .add_segment(Segment=2, EtaMin=2.00, EtaMax=2.37, DeltaEta=0.006, DeltaPhi=np.pi / 32.0)
        .add_segment(Segment=3, EtaMin=2.37, EtaMax=None, DeltaEta=0.100, DeltaPhi=np.pi / 32.0)
        .build(),

        LArEMECBuilder("LAr::EMEC2", CaloSampling.EMEC2, SideA=SideA)
        .geometry(RMin=302.0, RMax=2042.0, ZSize=330.0, ZCenter=4001.0)
        .materials(Absorber="G4_Pb", Gap="liquidArgon")
        .segmentation(NofLayers=55, AbsorberThickness=2.27, GapThickness=3.73)
        .electronics(
            Noise=60.0,
            ShaperFile=_LAR_SHAPER,
            NSamples=_LAR_NSAMPLES,
            BunchIdStart=_LAR_BCID_START,
            BunchIdEnd=_LAR_BCID_END,
            StartSamplingBC=_LAR_START_SAMPLING_BC,
            OFWeightsEnergy=_LAR_OF_ENERGY,
            OFWeightsTime=_LAR_OF_TIME,
        )
        .add_segment(Segment=0, EtaMin=None, EtaMax=2.50, DeltaEta=0.025, DeltaPhi=np.pi / 128.0)
        .add_segment(Segment=1, EtaMin=2.50, EtaMax=None, DeltaEta=0.100, DeltaPhi=np.pi / 32.0)
        .build(),

        LArEMECBuilder("LAr::EMEC3", CaloSampling.EMEC3, SideA=SideA)
        .geometry(RMin=302.0, RMax=2042.0, ZSize=54.0, ZCenter=4193.0)
        .materials(Absorber="G4_Pb", Gap="liquidArgon")
        .segmentation(NofLayers=9, AbsorberThickness=2.41, GapThickness=3.59)
        .electronics(
            Noise=40.0,
            ShaperFile=_LAR_SHAPER,
            NSamples=_LAR_NSAMPLES,
            BunchIdStart=_LAR_BCID_START,
            BunchIdEnd=_LAR_BCID_END,
            StartSamplingBC=_LAR_START_SAMPLING_BC,
            OFWeightsEnergy=_LAR_OF_ENERGY,
            OFWeightsTime=_LAR_OF_TIME,
        )
        .add_segment(Segment=0, EtaMin=None, EtaMax=2.50, DeltaEta=0.050, DeltaPhi=np.pi / 128.0)
        .add_segment(Segment=1, EtaMin=2.50, EtaMax=None, DeltaEta=0.100, DeltaPhi=np.pi / 32.0)
        .build(),
    ]


def getGalticHECCfg(SideA: bool = True) -> List[CaloSamplingLayer]:
    """Returns the 3 longitudinal sampling layers of HEC for Side A or Side B in version 1."""
    return [
        HECBuilder("FCal::HEC1", CaloSampling.HEC1, SideA=SideA)
        .geometry(RMin=372.0, RMax=2030.0, ZSize=189.0, ZCenter=4356.5)
        .materials(Absorber="G4_Cu", Gap="liquidArgon")
        .segmentation(NofLayers=9, AbsorberThickness=12.5, GapThickness=8.5)
        .electronics(
            Noise=250.0,
            ShaperFile=_LAR_SHAPER,
            NSamples=_LAR_NSAMPLES,
            BunchIdStart=_LAR_BCID_START,
            BunchIdEnd=_LAR_BCID_END,
            StartSamplingBC=_LAR_START_SAMPLING_BC,
            OFWeightsEnergy=_LAR_OF_ENERGY,
            OFWeightsTime=_LAR_OF_TIME,
        )
        .add_segment(Segment=0, EtaMin=None, EtaMax=2.50, DeltaEta=0.1, DeltaPhi=np.pi / 32.0)
        .add_segment(Segment=1, EtaMin=2.50, EtaMax=None, DeltaEta=0.2, DeltaPhi=np.pi / 16.0)
        .build(),

        HECBuilder("FCal::HEC2", CaloSampling.HEC2, SideA=SideA)
        .geometry(RMin=475.0, RMax=2030.0, ZSize=336.0, ZCenter=4808.0)
        .materials(Absorber="G4_Cu", Gap="liquidArgon")
        .segmentation(NofLayers=16, AbsorberThickness=12.5, GapThickness=8.5)
        .electronics(
            Noise=400.0,
            ShaperFile=_LAR_SHAPER,
            NSamples=_LAR_NSAMPLES,
            BunchIdStart=_LAR_BCID_START,
            BunchIdEnd=_LAR_BCID_END,
            StartSamplingBC=_LAR_START_SAMPLING_BC,
            OFWeightsEnergy=_LAR_OF_ENERGY,
            OFWeightsTime=_LAR_OF_TIME,
        )
        .add_segment(Segment=0, EtaMin=None, EtaMax=2.50, DeltaEta=0.1, DeltaPhi=np.pi / 32.0)
        .add_segment(Segment=1, EtaMin=2.50, EtaMax=None, DeltaEta=0.2, DeltaPhi=np.pi / 16.0)
        .build(),

        HECBuilder("FCal::HEC3", CaloSampling.HEC3, SideA=SideA)
        .geometry(RMin=475.0, RMax=2030.0, ZSize=936.0, ZCenter=5444.0)
        .materials(Absorber="G4_Cu", Gap="liquidArgon")
        .segmentation(NofLayers=16, AbsorberThickness=50.0, GapThickness=8.5)
        .electronics(
            Noise=250.0,
            ShaperFile=_LAR_SHAPER,
            NSamples=_LAR_NSAMPLES,
            BunchIdStart=_LAR_BCID_START,
            BunchIdEnd=_LAR_BCID_END,
            StartSamplingBC=_LAR_START_SAMPLING_BC,
            OFWeightsEnergy=_LAR_OF_ENERGY,
            OFWeightsTime=_LAR_OF_TIME,
        )
        .add_segment(Segment=0, EtaMin=None, EtaMax=2.50, DeltaEta=0.1, DeltaPhi=np.pi / 32.0)
        .add_segment(Segment=1, EtaMin=2.50, EtaMax=None, DeltaEta=0.2, DeltaPhi=np.pi / 16.0)
        .build(),
    ]


def getGalticDeadMaterialsCfg() -> List[DeadMaterialVolume]:
    """Returns all passive dead material volumes (solenoid, cryostats, and crack supports) in version 1."""
    return [
        DeadMaterialBuilder("DM::Solenoid")
        .geometry(RMin=1200.0, RMax=1250.0, ZSize=5300.0)
        .materials(Absorber="G4_Al", Gap="Vacuum", Plates=Plates.Horizontal)
        .magnetic_field(Bz=2.0, FieldRMax=4500.0, FieldZMax=6500.0)
        .build(),

        DeadMaterialBuilder("DM::PS::Boundary")
        .geometry(RMin=1380.0, RMax=1460.0, ZSize=6800.0)
        .materials(Absorber="G4_Al", Gap="Vacuum", Plates=Plates.Horizontal)
        .build(),

        DeadMaterialBuilder("DM::LAr::Boundary")
        .geometry(RMin=1980.0, RMax=2083.0, ZSize=6800.0)
        .materials(Absorber="G4_Al", Gap="Vacuum", Plates=Plates.Horizontal)
        .build(),

        DeadMaterialBuilder("DM::TILE::Boundary")
        .geometry(RMin=2180.0, RMax=2283.0, ZSize=6048.0)
        .materials(Absorber="G4_Al", Gap="Vacuum", Plates=Plates.Horizontal)
        .build(),

        DeadMaterialBuilder("DM::Crack::EM::A")
        .geometry(RMin=900.0, RMax=2232.0, ZSize=300.0, Center=(0.0, 0.0, 3567.5))
        .materials(Absorber="G4_Al", Gap="liquidArgon", Plates=Plates.Vertical)
        .build(),

        DeadMaterialBuilder("DM::Crack::EM::B")
        .geometry(RMin=900.0, RMax=2232.0, ZSize=300.0, Center=(0.0, 0.0, -3567.5))
        .materials(Absorber="G4_Al", Gap="liquidArgon", Plates=Plates.Vertical)
        .build(),

        DeadMaterialBuilder("DM::Crack::TILE::A")
        .geometry(RMin=2283.0, RMax=4284.0, ZSize=680.0, Center=(0.0, 0.0, 3364.0))
        .materials(Absorber="G4_Al", Gap="Vacuum", Plates=Plates.Horizontal)
        .build(),

        DeadMaterialBuilder("DM::Crack::TILE::B")
        .geometry(RMin=2283.0, RMax=4284.0, ZSize=680.0, Center=(0.0, 0.0, -3364.0))
        .materials(Absorber="G4_Al", Gap="Vacuum", Plates=Plates.Horizontal)
        .build(),
    ]


def getGalticAllSamplings() -> List[CaloSamplingLayer]:
    """Returns the full list of active calorimeter sampling layers for GALTIC (version 1)."""
    layers: List[CaloSamplingLayer] = []
    layers.extend(getGalticLArBarrelCfg())
    layers.extend(getGalticTileBarrelCfg())
    layers.extend(getGalticTileExtendedCfg(SideA=True))
    layers.extend(getGalticTileExtendedCfg(SideA=False))
    layers.extend(getGalticLArEMECCfg(SideA=True))
    layers.extend(getGalticLArEMECCfg(SideA=False))
    layers.extend(getGalticHECCfg(SideA=True))
    layers.extend(getGalticHECCfg(SideA=False))
    return layers


def getGalticAllDeadMaterials() -> List[DeadMaterialVolume]:
    """Returns all passive dead material volumes for GALTIC (version 1)."""
    return getGalticDeadMaterialsCfg()


if __name__ == "__main__":
    from GALTIC.DetectorConstruction import DetectorConstruction

    parser = argparse.ArgumentParser(description="Build and export canonical GALTIC Version=1 geometry JSON.")
    parser.add_argument(
        "-o",
        "--output",
        default="galtic_v1_geometry.json",
        help="Destination JSON file path (default: galtic_v1_geometry.json).",
    )
    args = parser.parse_args()

    det = DetectorConstruction(Name="GALTIC", Version=1, GeometryFile="")
    for layer in getGalticAllSamplings():
        det.add_layer(layer)

    for dm in getGalticAllDeadMaterials():
        det.add_dead_material(dm)

    det.summary()
    det.save(args.output)
    print(f"\nSaved GALTIC Version=1 geometry to: {args.output}")
