"""
CaloCellMaker configuration helper.

Creates a Configurable instance for ROOT.CaloCellMaker reusing the exact same
ICaloCellIdentifierTool factory as CaloHitMaker.
"""

from typing import Any
import ROOT

from GaugiKernel import Configurable, LoggingLevel
from CaloHitTools import CaloCellIdentifierToolCfg

__all__ = ["CaloCellMakerCfg", "CaloCellMaker"]


def CaloCellMakerCfg(
    Name: str,
    Sampling: Any,
    InputHitsKey: str = "Hits",
    OutputCollectionKey: str = "Collection",
    OutputLevel: int = LoggingLevel.toC("INFO"),
    DetailedHistograms: bool = False,
    HistogramPath: str = "/Hists/Cells",
) -> Configurable:
    """
    Configures and returns a CaloCellMaker algorithm instance for a given calorimeter sampling.

    Args:
        Name: Name of the algorithm instance.
        Sampling: Calorimeter sampling descriptor object (from geometry configuration).
        InputHitsKey: StoreGate key for input hits container.
        OutputCollectionKey: StoreGate key for output descriptor collection.
        OutputLevel: Logging verbosity level.
        DetailedHistograms: If True, book fine-grained diagnostic histograms.
        HistogramPath: Base path in histogram service.

    Returns:
        Configurable: Configured ROOT.CaloCellMaker algorithm wrapper.
    """
    maker = Configurable(
        ROOT.CaloCellMaker,
        Name,
        InputHitsKey=InputHitsKey,
        OutputCollectionKey=OutputCollectionKey,
        OutputLevel=OutputLevel,
        DetailedHistograms=DetailedHistograms,
        HistogramPath=HistogramPath,
    )
    maker.CellIdentifier = CaloCellIdentifierToolCfg(Name, Sampling, OutputLevel)
    return maker


CaloCellMaker = CaloCellMakerCfg
