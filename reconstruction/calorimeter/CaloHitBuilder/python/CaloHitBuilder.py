"""
CaloHitBuilder module.

Provides the CaloHitBuilder coordinator class that creates and attaches
sampling-level CaloHitMaker algorithms, the optional CaloFreeRunningHitWriter,
and the master CaloHitMerge algorithm to the simulation ComponentAccumulator.
"""

from typing import Any, Callable, Dict, List, Optional
import ROOT

from GaugiKernel import Logger, LoggingLevel, Configurable
from GaugiKernel.macros import MSG_INFO
from GeoKernel.DetectorFlags import DetectorType
from CaloHitBuilder.CaloHitFlags import FreeRunningFlags
from G4Kernel import ComponentAccumulator

__all__ = ["CaloHitBuilder"]


class CaloHitBuilder(Logger):
    """
    Coordinator class to set up calorimeter hit creation and merging.

    Iterates over all detector samplings configured in the detector description,
    spawns a CaloHitMaker instance per sampling, and appends a CaloHitMerge
    algorithm to combine all sampling collections into a unified CaloHitContainer.
    Optionally attaches CaloFreeRunningHitWriter for ATLAS free-running hits.
    """

    def __init__(
        self,
        name: str,
        OutputHitsKey: str = "Hits",
        OnlyRoI: bool = False,
        EtaWindow: float = 0.4,
        PhiWindow: float = 0.4,
        TruthKey: str = "Particles",
        FilterEmptyHits: bool = False,
        MinEnergy: float = 0.0,
        HistogramPath: str = "Expert",
        OutputLevel: int = LoggingLevel.toC("INFO"),
        FreeRunningNtupleName: Optional[str] = None,
        InputEventKey: str = "Events",
        HitMakerCfg: Optional[Callable[..., Configurable]] = None,
    ) -> None:
        """
        Initializes the CaloHitBuilder.

        Args:
            name: Name of the builder instance.
            OutputHitsKey: StoreGate key for the output merged CaloHitContainer.
            OnlyRoI: Enable Region of Interest (RoI) hit filtering around truth particles.
            EtaWindow: Eta window size for RoI matching.
            PhiWindow: Phi window size for RoI matching.
            TruthKey: StoreGate key for truth particles used in RoI matching.
            FilterEmptyHits: Flag to filter out hits with energy <= MinEnergy.
            MinEnergy: Minimum energy threshold for hit retention in MeV.
            HistogramPath: Root path for monitoring histograms.
            OutputLevel: Logging verbosity level.
            FreeRunningNtupleName: Target TTree name for free-running hits.
            InputEventKey: StoreGate key for input event headers.
            HitMakerCfg: Optional explicit CaloHitMaker configurator override.
        """
        super().__init__(name)
        self.RecoAlgs: List[Configurable] = []
        self.HistogramPath: str = HistogramPath
        self.OutputLevel: int = OutputLevel
        self.OutputHitsKey: str = OutputHitsKey
        self.OnlyRoI: bool = OnlyRoI
        self.EtaWindow: float = EtaWindow
        self.PhiWindow: float = PhiWindow
        self.TruthKey: str = TruthKey
        self.FilterEmptyHits: bool = FilterEmptyHits
        self.MinEnergy: float = MinEnergy
        self.FreeRunningNtupleName: Optional[str] = FreeRunningNtupleName
        self.InputEventKey: str = InputEventKey
        self.OutputCollectionKeys: List[str] = []

    def compile(self, detector_construction: Any) -> None:
        """
        Configures all CaloHitMaker algorithms, the optional CaloFreeRunningHitWriter,
        and the master CaloHitMerge algorithm.
        """
        MSG_INFO(self, "Configure CaloHitBuilder.")

        from CaloHitBuilder.CaloHitMaker import CaloHitMakerCfg, AtlasCaloHitMakerCfg

        hit_maker_map: Dict[DetectorType, Callable[..., Configurable]] = {
            DetectorType.GALTIC: CaloHitMakerCfg,
            DetectorType.ATLAS: AtlasCaloHitMakerCfg,
        }

        det_type: DetectorType = detector_construction.DetectorType
        if det_type not in hit_maker_map:
            raise ValueError(f"Unsupported DetectorType={det_type} in CaloHitBuilder.")

        CaloHitMaker =  hit_maker_map[det_type]

        for samp in detector_construction.get_samplings():
            MSG_INFO(
                self,
                f"Create new CaloHitMaker and dump all hits into {samp.CollectionKey}",
            )

            histogramPath: str = f"{self.HistogramPath}/{samp.name()}"
            alg: Configurable = CaloHitMaker(
                f"CaloHitMaker_{samp.CollectionKey}",
                samp,
                OutputCollectionKey=samp.CollectionKey,
                SamplingNoiseStd=samp.Noise,
                HistogramPath=histogramPath,
                OutputLevel=self.OutputLevel,
                DetailedHistograms=False,
            )

            self.RecoAlgs.append(alg)
            self.OutputCollectionKeys.append(samp.CollectionKey)

        MSG_INFO(
            self,
            f"Create CaloHitMerge and dump all hit collections into {self.OutputHitsKey} container",
        )

        # Merge all collections into a master container
        mergeAlg: Configurable = Configurable(
            ROOT.CaloHitMerge,
            "CaloHitMerge",
            InputCollectionKeys=self.OutputCollectionKeys,
            OutputHitsKey=self.OutputHitsKey,
            OnlyRoI=self.OnlyRoI,
            EtaWindow=self.EtaWindow,
            PhiWindow=self.PhiWindow,
            TruthKey=self.TruthKey,
            FilterEmptyHits=self.FilterEmptyHits,
            MinEnergy=self.MinEnergy,
            OutputLevel=self.OutputLevel,
        )

        self.RecoAlgs.append(mergeAlg)

        if FreeRunningFlags.Enable:
            from AtlasCaloHitTools import CaloFreeRunningHitWriter
            ntuple_name = self.FreeRunningNtupleName or FreeRunningFlags.ntuple_name()
            MSG_INFO(
                self,
                f"Create CaloFreeRunningHitWriter (tree {ntuple_name})",
            )
            self.RecoAlgs.append(
                CaloFreeRunningHitWriter(
                    "CaloFreeRunningHitWriter",
                    InputEventKey=self.InputEventKey,
                    NtupleName=ntuple_name,
                    AtlasFormat=FreeRunningFlags.AtlasFormat,
                    OutputLevel=self.OutputLevel,
                )
            )

    def merge(self, acc: ComponentAccumulator) -> None:
        """
        Obtains the detector description from the ComponentAccumulator,
        configures the hit maker/merger algorithms, and appends them to the accumulator.

        Args:
            acc: The ComponentAccumulator to merge with.
        """
        self.compile(
            acc.detector_construction
            if hasattr(acc, "detector_construction")
            else acc.get_detector_construction()
        )
        for reco in self.RecoAlgs:
            acc += reco

        if FreeRunningFlags.Enable and FreeRunningFlags.AtlasFormat:
            from AtlasCaloHitTools import keep_only_collection_tree
            acc.add_post_merge_hook(keep_only_collection_tree)
