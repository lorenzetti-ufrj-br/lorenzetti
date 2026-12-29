"""
CaloHitMaker configuration helper.

Creates and configures ROOT.CaloHitMaker algorithm instances for calorimeter hit creation:
- CaloHitMakerCfg: generic detector-agnostic geometry (GALTIC and universal fallbacks).
- AtlasCaloHitMakerCfg: ATLAS calorimeter geometry with stage-based tool factories.
"""

from typing import Any
import ROOT

from GaugiKernel import Configurable, LoggingLevel
from CaloHitBuilder.CaloHitFlags import CaloHitFlags, FreeRunningFlags
from CaloHitTools import (
    CaloCellIdentifierToolCfg,
    CaloBirksLawToolCfg,
    CaloTofCorrectionToolCfg,
    CaloStandardHitRecorderToolCfg,
)

__all__ = ["CaloHitMakerCfg", "AtlasCaloHitMakerCfg", "CaloHitMaker"]


def CaloHitMakerCfg(
    Name: str,
    Sampling: Any,
    OutputCollectionKey: str = "Hits",
    HistogramPath: str = "Expert",
    OutputLevel: int = LoggingLevel.toC("INFO"),
    DetailedHistograms: bool = False,
    SamplingNoiseStd: float = 0.0,
) -> Configurable:
    """
    Configures a generic detector-agnostic CaloHitMaker instance using universal tools.
    Connects tools using += operator for tool lists.
    """
    sensitive = Sampling.sensitive()
    skip_materials = (
        list(set(m for m in [Sampling.AbsorberMaterial, "Vacuum", "G4_AIR"] if m))
        if CaloHitFlags.ActiveEnergyOnly
        else []
    )

    maker = Configurable(
        ROOT.CaloHitMaker,
        Name,
        OutputCollectionKey=OutputCollectionKey,
        HistogramPath=HistogramPath,
        OutputLevel=OutputLevel,
        DetailedHistograms=DetailedHistograms,
        SkipMaterials=skip_materials,
    )

    maker.CellIdentifier = CaloCellIdentifierToolCfg(Name, Sampling, OutputLevel)

    if CaloHitFlags.DoBirksLaw:
        maker.EnergyModifiers += CaloBirksLawToolCfg(
            f"{Name}_BirksLawTool",
            BirksLArK=float(sensitive.BirksLArK),
            OutputLevel=OutputLevel,
        )

    if CaloHitFlags.DoTofCorrection:
        maker.TimeCorrection = CaloTofCorrectionToolCfg(
            f"{Name}_TofCorrectionTool",
            ApplyTof=True,
            OutputLevel=OutputLevel,
        )

    maker.HitRecorders += CaloStandardHitRecorderToolCfg(
        f"{Name}_StandardHitRecorderTool",
        OutputCollectionKey=OutputCollectionKey,
        NoiseStd=SamplingNoiseStd,
        OutputLevel=OutputLevel,
    )

    return maker


def AtlasCaloHitMakerCfg(
    Name: str,
    Sampling: Any,
    OutputCollectionKey: str = "Hits",
    HistogramPath: str = "Expert",
    OutputLevel: int = LoggingLevel.toC("INFO"),
    DetailedHistograms: bool = False,
    SamplingNoiseStd: float = 0.0,
    FreeRunningListKey: str = "FreeRunningHits",
) -> Configurable:
    """
    Configures a CaloHitMaker instance for ATLAS detectors.
    Simulation properties are captured directly from CaloHitFlags and FreeRunningFlags.
    Delegates stage-specific ATLAS tools to AtlasCaloHitTools factories.
    """
    from AtlasCaloHitTools import (
        validate_atlas_hit_flags,
        AtlasCaloEnergyModifiersCfg,
        AtlasCaloTimeCorrectionToolCfg,
        AtlasFreeRunningHitRecorderToolCfg,
    )

    validate_atlas_hit_flags()
    skip_materials = (
        list(
            set(
                m
                for m in [
                    Sampling.AbsorberMaterial,
                    "G4_Pb",
                    "G4_Fe",
                    "G4_Cu",
                    "G4_W",
                    "G4_Al",
                    "Vacuum",
                    "G4_AIR",
                ]
                if m
            )
        )
        if CaloHitFlags.ActiveEnergyOnly
        else []
    )

    maker = Configurable(
        ROOT.CaloHitMaker,
        Name,
        OutputCollectionKey=OutputCollectionKey,
        HistogramPath=HistogramPath,
        OutputLevel=OutputLevel,
        DetailedHistograms=DetailedHistograms,
        SkipMaterials=skip_materials,
    )

    # 1. Cell identifier tool (shared with CaloCellMaker via ReadoutType)
    maker.CellIdentifier = CaloCellIdentifierToolCfg(Name, Sampling, OutputLevel)

    # 2. Energy modifiers (Birks + readout-specific detector response)
    for tool in AtlasCaloEnergyModifiersCfg(Name, Sampling, OutputLevel):
        maker.EnergyModifiers += tool

    # 3. Time correction (Tile PMT propagation or generic TOF)
    time_tool = AtlasCaloTimeCorrectionToolCfg(Name, Sampling, OutputLevel)
    if time_tool is not None:
        maker.TimeCorrection = time_tool

    # 4. Hit recorders (standard + optional ATLAS free-running)
    maker.HitRecorders += CaloStandardHitRecorderToolCfg(
        f"{Name}_StandardHitRecorderTool",
        OutputCollectionKey=OutputCollectionKey,
        NoiseStd=SamplingNoiseStd,
        OutputLevel=OutputLevel,
    )
    if FreeRunningFlags.Enable:
        fr_tool = AtlasFreeRunningHitRecorderToolCfg(Name, Sampling, FreeRunningListKey, OutputLevel)
        if fr_tool is not None:
            maker.HitRecorders += fr_tool

    return maker


CaloHitMaker = CaloHitMakerCfg
