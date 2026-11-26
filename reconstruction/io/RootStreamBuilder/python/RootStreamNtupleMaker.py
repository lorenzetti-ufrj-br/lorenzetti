__all__ = ["RootStreamNtupleMaker"]

from GaugiKernel import Cpp
from GaugiKernel.macros import *
import ROOT


class RootStreamNtupleMaker(Cpp):

    def __init__(
        self,
        name,
        InputEventKey: str,
        InputTruthKey: str,
        InputSeedsKey: str,
        # --- Calorimetro ---
        InputClusterKey: str = None,
        InputRingerKeys: str = None,
        InputRingerKey: str = None,          # alias
        InputRingerL0Key: str = None,
        InputTruthClusterKey: str = None,
        InputTruthRingerKeys: str = None,
        InputTruthElectronKey: str = None,
        InputElectronKey: str = None,
        # --- Muon ---
        InputMuonKey: str = None,
        InputMuonClusterKey: str = None,
        InputMuonCellsKey: str = None,
        # --- Output ---
        OutputLevel: int = 0,
        OutputNtupleName: str = "events",
        # --- Flags ---
        EnableCaloOutput: bool = True,
        EnableMuonOutput: bool = True,
        DumpMuonClusters: bool = True,
        DumpMuonCells: bool = True,
    ):

        try:
            Cpp.__init__(self, ROOT.Gaugi.RootStreamNtupleMaker(name))
        except:
            Cpp.__init__(self, ROOT.RootStreamNtupleMaker(name))

        _ringer = InputRingerKey if InputRingerKey is not None else InputRingerKeys

        # Comuns
        self.setProperty("InputEventKey", InputEventKey)
        self.setProperty("InputTruthKey", InputTruthKey)
        self.setProperty("InputSeedsKey", InputSeedsKey)

        # Calorimeter
        if InputClusterKey:
            self.setProperty("InputClusterKey", InputClusterKey)
        if _ringer:
            self.setProperty("InputRingerKeys", _ringer)
        if InputRingerL0Key:
            self.setProperty("InputRingerL0Key", InputRingerL0Key)
        if InputTruthClusterKey:
            self.setProperty("InputTruthClusterKey", InputTruthClusterKey)
        if InputTruthRingerKeys:
            self.setProperty("InputTruthRingerKeys", InputTruthRingerKeys)
        if InputTruthElectronKey:
            self.setProperty("InputTruthElectronKey", InputTruthElectronKey)
        if InputElectronKey:
            self.setProperty("InputElectronKey", InputElectronKey)

        # Muon
        if EnableMuonOutput:
            if InputMuonKey:
                self.setProperty("InputMuonKey", InputMuonKey)
            if InputMuonClusterKey:
                self.setProperty("InputMuonClusterKey", InputMuonClusterKey)
            if InputMuonCellsKey:
                self.setProperty("InputMuonCellsKey", InputMuonCellsKey)
            self.setProperty("DumpMuonClusters", DumpMuonClusters)
            self.setProperty("DumpMuonCells", DumpMuonCells)

        # Output
        self.setProperty("OutputNtupleName", OutputNtupleName)
        self.setProperty("OutputLevel", OutputLevel)

        # Flags
        self.setProperty("EnableCaloOutput", EnableCaloOutput)
        self.setProperty("EnableMuonOutput", EnableMuonOutput)
