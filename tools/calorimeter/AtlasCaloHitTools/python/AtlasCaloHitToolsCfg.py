"""
AtlasCaloHitToolsCfg.py - Stage-based tool factories for ATLAS calorimeter hit makers.

Dispatches purely on GeoKernel.Readout.ReadoutType so CaloHitMaker stays a thin
orchestrator without ATLAS-specific subdetector branches.
"""

from typing import Any, Callable, Dict, List, Optional

from GaugiKernel import Configurable, LoggingLevel
from GeoKernel.Readout import (
    AccordionReadout,
    BoxRZReadout,
    CellReadout,
    ReadoutType,
    TubeElectrodeReadout,
    WedgeModuleReadout,
    WheelCompartmentReadout,
)
from CaloHitBuilder.CaloHitFlags import CaloHitFlags, FreeRunningFlags
from CaloHitTools import CaloBirksLawToolCfg, CaloTofCorrectionToolCfg
from .AtlasCaloHitTools import (
    CaloFreeRunningHitRecorderToolCfg,
    LArEmecChargeCollectionToolCfg,
    TileDualReadoutSplitToolCfg,
    TilePmtPropagationTimeToolCfg,
)

__all__ = [
    "AtlasCaloEnergyModifiersCfg",
    "AtlasCaloTimeCorrectionToolCfg",
    "AtlasFreeRunningHitRecorderToolCfg",
]


def _make_tile_dual_readout_tool(
    Name: str,
    Sampling: Any,
    Readout: BoxRZReadout,
    OutputLevel: int,
) -> Optional[Configurable]:
    if not CaloHitFlags.DoTileDualReadout:
        return None
    return TileDualReadoutSplitToolCfg(
        f"{Name}_TileDualReadoutSplitTool",
        Sampling=int(Sampling.Sampling),
        PhiBins=Readout.PhiBins,
        UShapePart=Readout.UShapePart,
        UShapeLayer=Readout.UShapeLayer,
        OutputLevel=OutputLevel,
    )


def _make_emec_charge_collection_tool(
    Name: str,
    Sampling: Any,
    Readout: WheelCompartmentReadout,
    OutputLevel: int,
) -> Optional[Configurable]:
    if not FreeRunningFlags.DoEmecChargeCollection:
        return None
    volume = Sampling.volume()
    return LArEmecChargeCollectionToolCfg(
        f"{Name}_LArEmecChargeCollectionTool",
        EmecCompartment=Readout.EmecCompartment,
        EmecFocalShift=Readout.EmecFocalShift,
        ZMin=float(volume.ZMin),
        ZMax=float(volume.ZMax),
        OutputLevel=OutputLevel,
    )


def _make_tile_pmt_time_tool(
    Name: str,
    Readout: BoxRZReadout,
    OutputLevel: int,
) -> Configurable:
    return TilePmtPropagationTimeToolCfg(
        f"{Name}_TilePmtPropagationTimeTool",
        PhiBins=Readout.PhiBins,
        CellRCentre=Readout.RCentre,
        CellZCentre=Readout.ZCentre,
        ReplaceRCentre=Readout.ReplaceRCentre,
        ReplaceZCentre=Readout.ReplaceZCentre,
        OutputLevel=OutputLevel,
    )


def _make_fcal_free_running_recorder(
    Name: str,
    Readout: TubeElectrodeReadout,
    FreeRunningListKey: str,
    OutputLevel: int,
) -> Configurable:
    return CaloFreeRunningHitRecorderToolCfg(
        f"{Name}_FreeRunningHitRecorderTool",
        FreeRunningListKey=FreeRunningListKey,
        Subdet=4,
        FCalModule=Readout.Module,
        FCalCopyEtaIndex=Readout.CopyEtaIndex,
        FCalCopyPhiIndex=Readout.CopyPhiIndex,
        FCalCopyEta=Readout.CopyEta,
        FCalCopyPhi=Readout.CopyPhi,
        OutputLevel=OutputLevel,
    )


def _make_tile_free_running_recorder(
    Name: str,
    Readout: BoxRZReadout,
    FreeRunningListKey: str,
    OutputLevel: int,
) -> Configurable:
    atlas_id = Readout.AtlasId
    return CaloFreeRunningHitRecorderToolCfg(
        f"{Name}_FreeRunningHitRecorderTool",
        FreeRunningListKey=FreeRunningListKey,
        Subdet=0,
        PhiBins=Readout.PhiBins,
        CellEta=Readout.CellEta,
        CellAtlasSection=atlas_id.Section if atlas_id else [],
        CellAtlasTower=atlas_id.Tower if atlas_id else [],
        CellAtlasSampling=atlas_id.TileSampling if atlas_id else [],
        CellRCentre=Readout.RCentre,
        CellZCentre=Readout.ZCentre,
        ReplaceSection=Readout.ReplaceSection,
        ReplaceTower=Readout.ReplaceTower,
        ReplaceSampling=Readout.ReplaceSampling,
        ReplaceRCentre=Readout.ReplaceRCentre,
        ReplaceZCentre=Readout.ReplaceZCentre,
        OutputLevel=OutputLevel,
    )


def _make_lar_free_running_recorder(
    Subdet: int,
    Name: str,
    Readout: CellReadout,
    FreeRunningListKey: str,
    OutputLevel: int,
) -> Optional[Configurable]:
    atlas_id = Readout.AtlasId
    if atlas_id is None or not atlas_id.EtaIndex:
        return None
    n_phi_bins = len(Readout.PhiBins) - 1 if len(Readout.PhiBins) > 1 else 64
    cell_eta = (
        Readout.CellEta
        if isinstance(Readout, (AccordionReadout, WheelCompartmentReadout, WedgeModuleReadout))
        else []
    )
    return CaloFreeRunningHitRecorderToolCfg(
        f"{Name}_FreeRunningHitRecorderTool",
        FreeRunningListKey=FreeRunningListKey,
        Subdet=Subdet,
        AtlasBarrelEc=atlas_id.BarrelEc,
        AtlasLArSampling=atlas_id.LArSampling,
        AtlasLArRegion=atlas_id.LArRegion,
        AtlasLArPart=atlas_id.LArPart,
        CellAtlasEtaIndex=atlas_id.EtaIndex,
        NPhiBins=n_phi_bins,
        PhiBins=Readout.PhiBins,
        CellEta=cell_eta,
        OutputLevel=OutputLevel,
    )


def AtlasCaloEnergyModifiersCfg(
    Name: str,
    Sampling: Any,
    OutputLevel: int = LoggingLevel.toC("INFO"),
) -> List[Configurable]:
    """Builds the ordered list of energy modifier tools for an ATLAS sampling."""
    sensitive = Sampling.sensitive()
    readout: CellReadout = sensitive.Readout
    modifiers: List[Configurable] = []

    if CaloHitFlags.DoBirksLaw:
        modifiers.append(
            CaloBirksLawToolCfg(
                f"{Name}_BirksLawTool",
                BirksLArK=float(sensitive.BirksLArK),
                OutputLevel=OutputLevel,
            )
        )

    builders: Dict[ReadoutType, Callable[..., Optional[Configurable]]] = {
        ReadoutType.BOX_RZ: _make_tile_dual_readout_tool,
        ReadoutType.WHEEL_COMPARTMENT: _make_emec_charge_collection_tool,
    }
    builder = builders.get(readout.Type)
    if builder is not None:
        tool = builder(Name, Sampling, readout, OutputLevel)
        if tool is not None:
            modifiers.append(tool)

    return modifiers


def AtlasCaloTimeCorrectionToolCfg(
    Name: str,
    Sampling: Any,
    OutputLevel: int = LoggingLevel.toC("INFO"),
) -> Optional[Configurable]:
    """Builds the time correction tool for an ATLAS sampling based on ReadoutType."""
    readout: CellReadout = Sampling.sensitive().Readout

    builders: Dict[ReadoutType, Callable[..., Configurable]] = {
        ReadoutType.BOX_RZ: _make_tile_pmt_time_tool,
    }
    builder = builders.get(readout.Type)
    if builder is not None:
        return builder(Name, readout, OutputLevel)

    if CaloHitFlags.DoTofCorrection:
        return CaloTofCorrectionToolCfg(
            f"{Name}_TofCorrectionTool",
            ApplyTof=True,
            OutputLevel=OutputLevel,
        )

    return None


def AtlasFreeRunningHitRecorderToolCfg(
    Name: str,
    Sampling: Any,
    FreeRunningListKey: str = "FreeRunningHits",
    OutputLevel: int = LoggingLevel.toC("INFO"),
) -> Optional[Configurable]:
    """Builds the ATLAS free-running hit recorder tool based on ReadoutType."""
    readout: CellReadout = Sampling.sensitive().Readout

    builders: Dict[ReadoutType, Callable[..., Optional[Configurable]]] = {
        ReadoutType.TUBE_ELECTRODE: _make_fcal_free_running_recorder,
        ReadoutType.BOX_RZ: _make_tile_free_running_recorder,
        ReadoutType.ACCORDION: lambda n, r, k, lvl: _make_lar_free_running_recorder(1, n, r, k, lvl),
        ReadoutType.WHEEL_COMPARTMENT: lambda n, r, k, lvl: _make_lar_free_running_recorder(2, n, r, k, lvl),
        ReadoutType.WEDGE_MODULE: lambda n, r, k, lvl: _make_lar_free_running_recorder(3, n, r, k, lvl),
    }
    builder = builders.get(readout.Type)
    if builder is None:
        return None
    return builder(Name, readout, FreeRunningListKey, OutputLevel)
