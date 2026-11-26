# ============================================================================
# Descrição: Builder responsável por montar a cadeia de criação de hits de
#            muon. Para cada câmara da geometria (MuonChamber.py barrel +
#            MuonEndcap.py endcaps A e C) cria um MuonHitMaker cuja janela
#            (RMin/RMax/ZMin/ZMax) é LIDA DA PRÓPRIA GEOMETRIA, de modo que
#            Builder e geometria nunca ficam dessincronizados. Ao final,
#            cria o MuonHitMerge que unifica todas as coleções.
#
#            Todas as dimensões estão em mm (unidade interna do Geant4;
#            "cm" nos arquivos de geometria vale 10 mm).
#
#            Samplings: 1=MDT Inner 2=MDT Middle 3=MDT Outer
#                       4=RPC Middle 5=RPC Outer 6=TGC Inner 7=TGC Outer
# ============================================================================

__all__ = ["MuonHitBuilder", "stations_from_chambers"]

from GaugiKernel        import Logger, LoggingLevel
from GaugiKernel.macros import *
from G4Kernel import ComponentAccumulator


_LAYER_NAME = {1: "Inner", 2: "Middle", 3: "Outer",
               4: "Middle", 5: "Outer", 6: "Inner", 7: "Outer"}
_REGION_NAME = {0: "Barrel", 1: "EndcapA", 2: "EndcapC"}

# Duração do bunch por (é_endcap, sampling) -- mesmos valores de antes.
_BUNCH_DURATION_ENDCAP = {1: 35.0, 6: 35.0, 2: 40.0, 7: 40.0, 3: 50.0}
_BUNCH_DURATION_BARREL = 25.0


def stations_from_chambers(chambers, barrel_z_half=None, z_margin=1.0):
    """
    Converte as câmaras da geometria em uma lista de estações:
      (collection, detector, region, sampling, rmin, rmax, zmin, zmax, bc_duration)

    Parameters
    ----------
    chambers : lista de MuonChamberBuilder (barrel + endcaps)
    barrel_z_half : meio-comprimento em z (mm) das câmaras do barrel.
        None -> usa ZSize/2 (ZSize interpretado como comprimento total).
        Se o seu C++ usa ZSize como meio-comprimento (G4Tubs), passe ZSize.
    z_margin : folga (mm) somada a cada lado da janela em z.
    """
    stations = []
    for ch in chambers:
        pv      = ch.volume()
        region  = int(ch.Region)
        sampling = int(ch.Sampling)
        det     = str(ch.Detector)

        zc = float(getattr(pv, "Z", 0.0))
        if region == 0:
            half = float(barrel_z_half) if barrel_z_half is not None \
                   else float(pv.ZSize) / 2.0
        else:
            half = float(pv.ZSize) / 2.0     # espessura da roda / 2

        layer = _LAYER_NAME[sampling]
        if region == 0:
            collection = f"{det}_{layer}_Barrel_Hits"
            bc = _BUNCH_DURATION_BARREL
        else:
            collection = f"{det}_{_REGION_NAME[region]}_{layer}_Hits"
            bc = _BUNCH_DURATION_ENDCAP[sampling]

        stations.append((collection, det, region, sampling,
                         float(pv.RMin), float(pv.RMax),
                         zc - half - z_margin, zc + half + z_margin, bc))
    return stations


class MuonHitBuilder(Logger):
    """Constrói e encadeia todos os MuonHitMaker e o MuonHitMerge final."""

    def __init__(self, name,
                 InputEventKey: str = "Events",
                 OutputHitsKey: str = "MuonHits",
                 HistogramPath: str = "/MuonHitBuilder",
                 OutputLevel: int = LoggingLevel.toC('INFO'),
                 GridStepXY: float = 500.0,
                 GridStepZ: float = 500.0,
                 Chambers=None,
                 BarrelZHalfLength=None,
                 ZMargin: float = 1.0,
                 ):

        Logger.__init__(self)

        self.__recoAlgs = []

        self.HistogramPath        = HistogramPath
        self.OutputLevel          = OutputLevel
        self.OutputHitsKey        = OutputHitsKey
        self.OutputCollectionKeys = []
        self.GridStepXY           = GridStepXY
        self.GridStepZ            = GridStepZ
        self.Chambers             = Chambers   # opcional: reaproveitar as do DetectorConstruction
        self.BarrelZHalfLength    = BarrelZHalfLength
        self.ZMargin              = ZMargin
        self.__name               = name

    def _get_chambers(self):
        if self.Chambers is not None:
            return list(self.Chambers)

        from geometry.v1.MuonChamber import getMuonBarrelCfg
        from geometry.v1.MuonEndcap  import getMuonEndcapCfg

        chambers = []
        chambers.extend(getMuonBarrelCfg())
        chambers.extend(getMuonEndcapCfg())                  # Endcap A (+z)
        chambers.extend(getMuonEndcapCfg(left_side=True))    # Endcap C (-z)
        return chambers

    def configure(self):
        """Cria um MuonHitMaker por câmara e o MuonHitMerge final."""

        MSG_INFO(self, "Configure MuonHitBuilder.")

        from MuonHitMaker import MuonHitMaker

        stations = stations_from_chambers(
            self._get_chambers(),
            barrel_z_half=self.BarrelZHalfLength,
            z_margin=self.ZMargin,
        )

        for (collection, detector, region, sampling,
             rmin, rmax, zmin, zmax, bc_duration) in stations:

            station_name = collection.replace("_Hits", "")

            MSG_INFO(
                self,
                "Create new MuonHitMaker for %s and dump hits into %s collection",
                station_name, collection
            )

            maker = MuonHitMaker(
                f"MuonHitMaker_{station_name}",
                OutputCollectionKey=collection,
                OutputLevel=self.OutputLevel,
                HistogramPath=f"{self.HistogramPath}/{station_name}",
                SamplingNoiseStd=0.0,
                UseCartesianGrid=True,
                DetailedHistograms=True,
                GridStepXY=self.GridStepXY,
                GridStepZ=self.GridStepZ,
                RMin=rmin,
                RMax=rmax,
                ZMin=zmin,
                ZMax=zmax,
                Detector=detector,
                Region=region,
                Sampling=sampling,
                BunchIdStart=-21,
                BunchIdEnd=21,
                BunchDuration=bc_duration,
            )

            self.__recoAlgs.append(maker)
            self.OutputCollectionKeys.append(collection)

        # ============================================
        # M E R G E   A L G O R I T H M
        # ============================================
        MSG_INFO(
            self,
            "Create MuonHitMerge and dump all hit collections into %s container",
            self.OutputHitsKey
        )

        try:
            from MuonHitMerge import MuonHitMerge
            mergeAlg = MuonHitMerge(
                "MuonHitMerge",
                InputCollectionKeys=self.OutputCollectionKeys,
                OutputHitsKey=self.OutputHitsKey,
                OutputLevel=self.OutputLevel
            )
            self.__recoAlgs.append(mergeAlg)
            MSG_INFO(self, "MuonHitMerge created successfully")
        except ImportError as e:
            MSG_WARNING(self, f"MuonHitMerge not available: {e}. Continuing without merge...")
        except Exception as e:
            MSG_WARNING(self, f"Error creating MuonHitMerge: {e}")

    def merge(self, acc: ComponentAccumulator):
        """Adiciona todos os algoritmos ao ComponentAccumulator."""
        self.configure()

        for reco in self.__recoAlgs:
            acc += reco

        MSG_INFO(self, f"Added {len(self.__recoAlgs)} algorithms to accumulator")

    def __add__(self, other):
        """Permite adicionar algoritmos diretamente."""
        if isinstance(other, list):
            self.__recoAlgs.extend(other)
        else:
            self.__recoAlgs.append(other)
        return self
