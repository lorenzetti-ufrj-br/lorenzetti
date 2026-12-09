"""
CaloCellIdentifierCfg.py - Unified cell identifier tool factory shared by CaloHitMaker and CaloCellMaker.

Dispatches purely on GeoKernel.Readout.ReadoutType so simulation (simu_trf.py) and
digitization (digit_trf.py) construct the exact same ICaloCellIdentifierTool without
introducing any horizontal dependency between CaloCellBuilder and CaloHitBuilder.
"""

from typing import Any, Callable, Dict

from GaugiKernel import Configurable, LoggingLevel
from GeoKernel.Readout import (
    AccordionReadout,
    AtlasReadoutId,
    BoxRZReadout,
    CellReadout,
    GridReadout,
    ReadoutType,
    TubeElectrodeReadout,
    WedgeModuleReadout,
    WheelCompartmentReadout,
)
from CaloHitTools.CaloHitTools import CaloGridCellToolCfg

__all__ = ["CaloCellIdentifierToolCfg"]


def _make_grid_cell_tool(
    Name: str,
    Sampling: Any,
    Volume: Any,
    Readout: GridReadout,
    OutputLevel: int,
) -> Configurable:
    from CaloHitBuilder.CaloHitFlags import CaloHitFlags

    return CaloGridCellToolCfg(
        f"{Name}_GridCellTool",
        EtaBins=Readout.EtaBins,
        PhiBins=Readout.PhiBins,
        Sampling=int(Sampling.Sampling),
        Segment=int(Readout.Segment),
        Detector=int(Sampling.Detector),
        ZMin=float(Volume.ZMin),
        ZMax=float(Volume.ZMax),
        Z=float(Volume.Z),
        RMin=float(Volume.RMin),
        RMax=float(Volume.RMax),
        ActiveEnergyOnly=bool(CaloHitFlags.ActiveEnergyOnly),
        BcDuration=25.0,
        BcidStart=int(Sampling.BunchIdStart),
        BcidEnd=int(Sampling.BunchIdEnd),
        OutputLevel=OutputLevel,
    )


def _make_tile_box_tool(
    Name: str,
    Sampling: Any,
    Volume: Any,
    Readout: BoxRZReadout,
    OutputLevel: int,
) -> Configurable:
    from AtlasCaloHitTools import TileBoxCellToolCfg

    atlas_id = Readout.AtlasId or AtlasReadoutId()
    return TileBoxCellToolCfg(
        f"{Name}_TileBoxCellTool",
        Sampling=int(Sampling.Sampling),
        Segment=int(Readout.Segment),
        Detector=int(Sampling.Detector),
        ZMin=float(Volume.ZMin),
        ZMax=float(Volume.ZMax),
        Z=float(Volume.Z),
        RMin=float(Volume.RMin),
        RMax=float(Volume.RMax),
        BcDuration=25.0,
        BcidStart=int(Sampling.BunchIdStart),
        BcidEnd=int(Sampling.BunchIdEnd),
        EtaBins=Readout.EtaBins,
        PhiBins=Readout.PhiBins,
        CellEta=Readout.CellEta,
        CellDeltaEta=Readout.CellDeltaEta,
        CellBoxRMin=Readout.BoxRMin,
        CellBoxRMax=Readout.BoxRMax,
        CellBoxZMin=Readout.BoxZMin,
        CellBoxZMax=Readout.BoxZMax,
        CellBoxIndex=Readout.BoxCell,
        CellNPmt=Readout.NPmt,
        SpecialModule=Readout.SpecialModule,
        SpecialNPmt=Readout.SpecialNPmt,
        ReplaceSection=Readout.ReplaceSection,
        ReplaceTower=Readout.ReplaceTower,
        ReplaceSampling=Readout.ReplaceSampling,
        ReplaceRCentre=Readout.ReplaceRCentre,
        ReplaceZCentre=Readout.ReplaceZCentre,
        ReplaceCollectionKey=Readout.ReplaceCollectionKey,
        ReplaceHashBase=Readout.ReplaceHashBase,
        CellAtlasSection=atlas_id.Section,
        CellAtlasTower=atlas_id.Tower,
        CellAtlasSampling=atlas_id.TileSampling,
        CellRCentre=Readout.RCentre,
        CellZCentre=Readout.ZCentre,
        OutputLevel=OutputLevel,
    )


def _make_accordion_tool(
    Name: str,
    Sampling: Any,
    Volume: Any,
    Readout: AccordionReadout,
    OutputLevel: int,
) -> Configurable:
    from AtlasCaloHitTools import LArAccordionToolCfg

    atlas_id = Readout.AtlasId or AtlasReadoutId()
    return LArAccordionToolCfg(
        f"{Name}_LArAccordionTool",
        Sampling=int(Sampling.Sampling),
        Segment=int(Readout.Segment),
        Detector=int(Sampling.Detector),
        ZMin=float(Volume.ZMin),
        ZMax=float(Volume.ZMax),
        Z=float(Volume.Z),
        RMin=float(Volume.RMin),
        RMax=float(Volume.RMax),
        BcDuration=25.0,
        BcidStart=int(Sampling.BunchIdStart),
        BcidEnd=int(Sampling.BunchIdEnd),
        EtaBins=Readout.EtaBins,
        PhiBins=Readout.PhiBins,
        CellEta=Readout.CellEta,
        CellDeltaEta=Readout.CellDeltaEta,
        EmbMode=Readout.EmbMode,
        EmbSampling=Readout.EmbSampling,
        EmbRegion=Readout.EmbRegion,
        EmbZShift=Readout.EmbZShift,
        PsbR0=Readout.PsbR0,
        EmbSampSeg=Readout.EmbSampSeg,
        AtlasBarrelEc=atlas_id.BarrelEc,
        AtlasLArSampling=atlas_id.LArSampling,
        AtlasLArRegion=atlas_id.LArRegion,
        CellAtlasEtaIndex=atlas_id.EtaIndex,
        PhiShift=Readout.PhiShift,
        OutputLevel=OutputLevel,
    )


def _make_emec_compartment_tool(
    Name: str,
    Sampling: Any,
    Volume: Any,
    Readout: WheelCompartmentReadout,
    OutputLevel: int,
) -> Configurable:
    from AtlasCaloHitTools import LArEmecCompartmentToolCfg

    atlas_id = Readout.AtlasId or AtlasReadoutId()
    return LArEmecCompartmentToolCfg(
        f"{Name}_LArEmecCompartmentTool",
        Sampling=int(Sampling.Sampling),
        Segment=int(Readout.Segment),
        Detector=int(Sampling.Detector),
        ZMin=float(Volume.ZMin),
        ZMax=float(Volume.ZMax),
        Z=float(Volume.Z),
        RMin=float(Volume.RMin),
        RMax=float(Volume.RMax),
        BcDuration=25.0,
        BcidStart=int(Sampling.BunchIdStart),
        BcidEnd=int(Sampling.BunchIdEnd),
        EtaBins=Readout.EtaBins,
        PhiBins=Readout.PhiBins,
        CellEta=Readout.CellEta,
        CellDeltaEta=Readout.CellDeltaEta,
        EmecCompartment=Readout.EmecCompartment,
        EmecEtaScale=Readout.EmecEtaScale,
        EmecEtaOffset=Readout.EmecEtaOffset,
        EmecMaxEta=Readout.EmecMaxEta,
        EmecFocalShift=Readout.EmecFocalShift,
        EmecZSep12=Readout.EmecZSep12,
        EmecZSep23=Readout.EmecZSep23,
        EmecZInner=Readout.EmecZInner,
        EmecWheelRMin=Readout.EmecWheelRMin,
        EmecWheelRMax=Readout.EmecWheelRMax,
        EmecWheelZMin=Readout.EmecWheelZMin,
        EmecWheelZMax=Readout.EmecWheelZMax,
        AtlasBarrelEc=atlas_id.BarrelEc,
        AtlasLArSampling=atlas_id.LArSampling,
        AtlasLArRegion=atlas_id.LArRegion,
        CellAtlasEtaIndex=atlas_id.EtaIndex,
        PhiShift=Readout.PhiShift,
        OutputLevel=OutputLevel,
    )


def _make_hec_module_tool(
    Name: str,
    Sampling: Any,
    Volume: Any,
    Readout: WedgeModuleReadout,
    OutputLevel: int,
) -> Configurable:
    from AtlasCaloHitTools import LArHecModuleToolCfg

    atlas_id = Readout.AtlasId or AtlasReadoutId()
    return LArHecModuleToolCfg(
        f"{Name}_LArHecModuleTool",
        Sampling=int(Sampling.Sampling),
        Segment=int(Readout.Segment),
        Detector=int(Sampling.Detector),
        ZMin=float(Volume.ZMin),
        ZMax=float(Volume.ZMax),
        Z=float(Volume.Z),
        RMin=float(Volume.RMin),
        RMax=float(Volume.RMax),
        BcDuration=25.0,
        BcidStart=int(Sampling.BunchIdStart),
        BcidEnd=int(Sampling.BunchIdEnd),
        EtaBins=Readout.EtaBins,
        PhiBins=Readout.PhiBins,
        CellEta=Readout.CellEta,
        CellDeltaEta=Readout.CellDeltaEta,
        CellBoxRMin=Readout.BoxRMin,
        CellBoxRMax=Readout.BoxRMax,
        CellBoxZMin=Readout.BoxZMin,
        CellBoxZMax=Readout.BoxZMax,
        CellBoxIndex=Readout.BoxCell,
        CellRadiusModules=Readout.RadiusModules,
        AtlasBarrelEc=atlas_id.BarrelEc,
        AtlasLArSampling=atlas_id.LArSampling,
        AtlasLArRegion=atlas_id.LArRegion,
        CellAtlasEtaIndex=atlas_id.EtaIndex,
        PhiShift=Readout.PhiShift,
        OutputLevel=OutputLevel,
    )


def _make_fcal_electrode_tool(
    Name: str,
    Sampling: Any,
    Volume: Any,
    Readout: TubeElectrodeReadout,
    OutputLevel: int,
) -> Configurable:
    from AtlasCaloHitTools import LArFCalElectrodeToolCfg

    return LArFCalElectrodeToolCfg(
        f"{Name}_FCalElectrodeTool",
        Sampling=int(Sampling.Sampling),
        Segment=int(Readout.Segment),
        Detector=int(Sampling.Detector),
        ZMin=float(Volume.ZMin),
        ZMax=float(Volume.ZMax),
        Z=float(Volume.Z),
        RMin=float(Volume.RMin),
        RMax=float(Volume.RMax),
        BcDuration=25.0,
        BcidStart=int(Sampling.BunchIdStart),
        BcidEnd=int(Sampling.BunchIdEnd),
        EtaBins=Readout.EtaBins,
        PhiBins=Readout.PhiBins,
        FCalModule=Readout.Module,
        FCalSide=Readout.Side,
        FCalGapVolume=Readout.GapVolume,
        FCalCopyEtaIndex=Readout.CopyEtaIndex,
        FCalCopyPhiIndex=Readout.CopyPhiIndex,
        FCalCopyEta=Readout.CopyEta,
        FCalCopyPhi=Readout.CopyPhi,
        FCalCopyDeltaEta=Readout.CopyDeltaEta,
        FCalCopyDeltaPhi=Readout.CopyDeltaPhi,
        FCalCopyI=Readout.CopyI,
        FCalCopyJ=Readout.CopyJ,
        FCalCopyX=Readout.X,
        FCalCopyY=Readout.Y,
        OutputLevel=OutputLevel,
    )


def CaloCellIdentifierToolCfg(
    Name: str,
    Sampling: Any,
    OutputLevel: int = LoggingLevel.toC("INFO"),
) -> Configurable:
    """
    Creates the matching ICaloCellIdentifierTool for any Sampling based on ReadoutType.
    Shared by CaloHitMakerCfg, AtlasCaloHitMakerCfg, and CaloCellMakerCfg without
    creating any dependency between CaloCellBuilder and CaloHitBuilder.
    """
    volume = Sampling.volume()
    readout: CellReadout = Sampling.sensitive().Readout

    builders: Dict[ReadoutType, Callable[..., Configurable]] = {
        ReadoutType.GRID: _make_grid_cell_tool,
        ReadoutType.BOX_RZ: _make_tile_box_tool,
        ReadoutType.ACCORDION: _make_accordion_tool,
        ReadoutType.WHEEL_COMPARTMENT: _make_emec_compartment_tool,
        ReadoutType.WEDGE_MODULE: _make_hec_module_tool,
        ReadoutType.TUBE_ELECTRODE: _make_fcal_electrode_tool,
    }
    if readout.Type not in builders:
        raise ValueError(f"Unsupported ReadoutType={readout.Type!r} for sampling '{Name}'.")
    return builders[readout.Type](Name, Sampling, volume, readout, OutputLevel)
