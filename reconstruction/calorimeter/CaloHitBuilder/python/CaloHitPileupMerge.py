"""
CaloHitPileupMerge module.

Provides the configurable wrapper for the CaloHitPileupMerge algorithm,
overlaying minimum-bias pileup hits onto hard-scatter signal events.
"""

from typing import List, Optional
import ROOT
from GaugiKernel import Configurable, LoggingLevel

__all__ = ["CaloHitPileupMergeCfg"]


def CaloHitPileupMergeCfg(
    Name: str = "CaloHitPileupMerge",
    PileupFiles: Optional[List[str]] = None,
    PileupAvg: float = 0.0,
    PileupSigma: float = 0.0,
    InputHitsKey: str = "Hits",
    InputEventKey: str = "Events",
    OutputHitsKey: str = "Hits_Merged",
    OutputEventKey: str = "Events_Merged",
    PileupHitsKey: str = "Hits",
    BunchIdStart: int = -21,
    BunchIdEnd: int = 7,
    TruncMu: float = 1000.0,
    Seed: int = 0,
    StartEntry: int = -1,
    NtupleName: str = "CollectionTree",
    OutputLevel: int = LoggingLevel.toC("INFO"),
) -> Configurable:
    """
    Creates and configures a CaloHitPileupMerge algorithm.

    Args:
        Name: Algorithm instance name.
        PileupFiles: List of file paths containing MinBias events (BC=0).
        PileupAvg: Average pileup interaction value (mu).
        PileupSigma: Fluctuation in mu.
        InputHitsKey: StoreGate key for input signal hits.
        InputEventKey: StoreGate key for input signal event info.
        OutputHitsKey: StoreGate key for output merged hits.
        OutputEventKey: StoreGate key for output merged event info.
        PileupHitsKey: Hits collection key inside MinBias files (branch CaloHitContainer_<key>).
        BunchIdStart: First bunch crossing ID in the pileup simulation window.
        BunchIdEnd: Last bunch crossing ID in the pileup simulation window.
        TruncMu: Maximum truncation cut on sampled interactions per bunch crossing.
        Seed: Random number generator seed.
        StartEntry: Optional starting MinBias entry (-1 for random circular offset).
        NtupleName: TTree name inside input ROOT files.
        OutputLevel: Logging verbosity level.

    Returns:
        Configurable: Configured algorithm instance.
    """
    return Configurable(
        ROOT.CaloHitPileupMerge,
        Name,
        PileupFiles=PileupFiles or [],
        PileupAvg=PileupAvg,
        PileupSigma=PileupSigma,
        InputHitsKey=InputHitsKey,
        InputEventKey=InputEventKey,
        OutputHitsKey=OutputHitsKey,
        OutputEventKey=OutputEventKey,
        PileupHitsKey=PileupHitsKey,
        BunchIdStart=BunchIdStart,
        BunchIdEnd=BunchIdEnd,
        TruncMu=TruncMu,
        Seed=Seed,
        StartEntry=StartEntry,
        NtupleName=NtupleName,
        OutputLevel=OutputLevel,
    )
