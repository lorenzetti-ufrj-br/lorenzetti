
# ============================================================================
#
# Wrapper Python para o algoritmo C++ MuonHitMaker.
#
# Geometria:
#   - Todas as dimensões são expressas em mm.
#   - Barrel: região cilíndrica, limitada por RMin/RMax e ZMin/ZMax.
#   - Endcaps: regiões circulares no plano XY, limitadas por RMin/RMax
#     e pela posição longitudinal Z.
#
# A geometria física de cada estação é recebida do MuonHitBuilder.
# A grade cartesiana é construída separadamente, sem depender dos hits.
#
# Códigos:
#   Detector: 0=MDT, 1=RPC, 2=TGC
#   Region:   0=Barrel, 1=Endcap A, 2=Endcap C
#   Sampling: 1=MDT Inner, 2=MDT Middle, 3=MDT Outer
#             4=RPC Middle, 5=RPC Outer
#             6=TGC Inner, 7=TGC Outer
# ============================================================================

__all__ = ["MuonHitMaker"]

from GaugiKernel import Cpp, LoggingLevel
from GaugiKernel.macros import *

import ROOT
import numpy as np


class MuonHitMaker(Cpp):

    def __init__(
        self,
        name,
        OutputCollectionKey=None,
        OutputLevel=LoggingLevel.toC('INFO'),
        HistogramPath="/MuonHitMaker",
        SamplingNoiseStd=0.0,
        UseCartesianGrid=True,

        # Corte de energia para considerar um hit real (soma dos steps na
        # celula), em MeV (unidade interna do Geant4). 0.005 MeV = 5 keV.
        EnergyThreshold=0.005,

        # Geometria recebida do MuonHitBuilder (mm)
        XBins=None,
        YBins=None,
        ZBins=None,

        RMin=0.0,
        RMax=8500.0,
        ZMin=-3500.0,
        ZMax=3500.0,

        # Identificação do detector
        Detector=None,
        Region=0,
        Sampling=1,

        # Bunch crossing
        BunchIdStart=-21,
        BunchIdEnd=21,
        BunchDuration=25.0,

        DetailedHistograms=False,

        # Compatibilidade com configurações anteriores
        Station=None,
        NPhiSegments=16,
        NEtaSegments=1,

        # Granularidade numérica da grade cartesiana (mm)
        GridStepXY=50.0,
        GridStepZ=50.0,
    ):

        # ------------------------------------------------------------
        # Inicialização do algoritmo C++
        # ------------------------------------------------------------

        Cpp.__init__(self, ROOT.MuonHitMaker(name))

        self.Tools = []

        # ------------------------------------------------------------
        # Identificação dos detectores
        # ------------------------------------------------------------

        detector_map = {
            "MDT": 0,
            "RPC": 1,
            "TGC": 2,
        }

        detector_names = {
            0: "MDT",
            1: "RPC",
            2: "TGC",
        }

        region_names = {
            0: "Barrel",
            1: "EndcapA",
            2: "EndcapC",
        }

        sampling_names = {
            1: "MDT_Inner",
            2: "MDT_Middle",
            3: "MDT_Outer",
            4: "RPC_Middle",
            5: "RPC_Outer",
            6: "TGC_Inner",
            7: "TGC_Outer",
        }

        if isinstance(Detector, str):

            detector_key = Detector.upper()

            if detector_key not in detector_map:
                raise ValueError(
                    f"Detector desconhecido: {Detector}. "
                    "Use MDT, RPC ou TGC."
                )

            detector_int = detector_map[detector_key]

        elif Detector is None:
            detector_int = 0

        else:
            detector_int = int(Detector)

        if detector_int not in detector_names:
            raise ValueError(
                f"Código de detector inválido: {detector_int}"
            )

        if Region not in region_names:
            raise ValueError(
                f"Região inválida: {Region}. "
                "Use 0=Barrel, 1=EndcapA ou 2=EndcapC."
            )

        if Sampling not in sampling_names:
            raise ValueError(
                f"Sampling inválido: {Sampling}."
            )

        detector_name = detector_names[detector_int]
        region_name = region_names[Region]
        layer_name = sampling_names[Sampling]

        # ------------------------------------------------------------
        # Verificação da combinação detector/região/sampling
        # ------------------------------------------------------------

        # A chave externa é Detector (0=MDT, 1=RPC, 2=TGC);
        # a chave interna é Region (0=Barrel, 1=Endcap A, 2=Endcap C).
        # MDT existe nas três regiões; RPC somente no Barrel;
        # TGC somente nos dois Endcaps.
        valid_sampling = {
            0: {  # MDT
                0: (1, 2, 3),
                1: (1, 2, 3),
                2: (1, 2, 3),
            },
            1: {  # RPC
                0: (4, 5),
            },
            2: {  # TGC
                1: (6, 7),
                2: (6, 7),
            },
        }

        if Sampling not in valid_sampling.get(
            detector_int, {}
        ).get(Region, ()):

            raise ValueError(
                f"Combinação física inválida: "
                f"{detector_name}, {region_name}, {layer_name}."
            )

        # ------------------------------------------------------------
        # Collection key
        # ------------------------------------------------------------

        if OutputCollectionKey is None:

            OutputCollectionKey = (
                f"{detector_name}_{layer_name}_{region_name}_Hits"
            )


        RMin = float(RMin)
        RMax = float(RMax)
        ZMin = float(ZMin)
        ZMax = float(ZMax)

        if RMin < 0.0:
            raise ValueError("RMin não pode ser negativo.")

        if RMax <= RMin:
            raise ValueError(
                f"Intervalo radial inválido: RMin={RMin}, RMax={RMax}"
            )

        if ZMax <= ZMin:
            raise ValueError(
                f"Intervalo longitudinal inválido: ZMin={ZMin}, ZMax={ZMax}"
            )

        EnergyThreshold = float(EnergyThreshold)

        if EnergyThreshold < 0.0:
            raise ValueError("EnergyThreshold não pode ser negativo.")

        GridStepXY = float(GridStepXY)
        GridStepZ = float(GridStepZ)

        if GridStepXY <= 0.0 or GridStepZ <= 0.0:
            raise ValueError(
                "GridStepXY e GridStepZ precisam ser positivos."
            )

        # ------------------------------------------------------------
        # Geração da grade cartesiana XY
        #
        # A grade cobre o quadrado [-RMax,+RMax] em X e Y.
        #
        # A região fisicamente válida é selecionada pelo intervalo
        # radial RMin <= sqrt(x²+y²) <= RMax.
        #
        # Assim:
        #   - Barrel: superfície cilíndrica.
        #   - Endcap: disco anular no plano XY.
        #
        # A grade é independente da distribuição dos hits.
        # ------------------------------------------------------------

        def make_axis_bins(minimum, maximum, step):

            number_of_bins = max(
                1,
                int(np.ceil((maximum - minimum) / step))
            )

            return np.linspace(
                minimum,
                maximum,
                number_of_bins + 1
            ).astype(float).tolist()

        # Se o Builder forneceu XBins/YBins, eles são respeitados;
        # caso contrário a grade regular é gerada a partir de GridStepXY.
        if XBins is None or len(XBins) < 2:
            XBins = make_axis_bins(-RMax, +RMax, GridStepXY)
        else:
            XBins = sorted(float(v) for v in XBins)

        if YBins is None or len(YBins) < 2:
            YBins = make_axis_bins(-RMax, +RMax, GridStepXY)
        else:
            YBins = sorted(float(v) for v in YBins)

        # ------------------------------------------------------------
        # Grade longitudinal Z
        #
        # Se o Builder forneceu ZBins, preservamos essa segmentação.
        # Caso contrário, criamos uma divisão regular em mm.
        # ------------------------------------------------------------

        if ZBins is None or len(ZBins) < 2:

            ZBins = make_axis_bins(
                ZMin,
                ZMax,
                GridStepZ
            )

        else:

            ZBins = sorted(
                float(value) for value in ZBins
            )

            if len(ZBins) < 2:
                raise ValueError("ZBins precisa ter pelo menos 2 valores.")

            if not np.all(np.isfinite(ZBins)):
                raise ValueError("ZBins contém valores não finitos.")

            if any(
                ZBins[i] >= ZBins[i + 1]
                for i in range(len(ZBins) - 1)
            ):
                raise ValueError(
                    "ZBins precisa ser estritamente crescente."
                )

            # ZBins deve cobrir exatamente o mesmo envelope longitudinal
            # informado por ZMin/ZMax e usado pela geometria física.
            tolerance = 1.0e-6
            if not np.isclose(ZBins[0], ZMin, rtol=0.0, atol=tolerance):
                raise ValueError(
                    f"ZBins começa em {ZBins[0]} mm, mas ZMin={ZMin} mm."
                )
            if not np.isclose(ZBins[-1], ZMax, rtol=0.0, atol=tolerance):
                raise ValueError(
                    f"ZBins termina em {ZBins[-1]} mm, mas ZMax={ZMax} mm."
                )

        # ------------------------------------------------------------
        # Validação final dos eixos
        # ------------------------------------------------------------

        for axis_name, bins in (
            ("XBins", XBins),
            ("YBins", YBins),
            ("ZBins", ZBins),
        ):

            if len(bins) < 2:
                raise ValueError(
                    f"{axis_name} precisa ter pelo menos 2 valores."
                )

            if not np.all(np.isfinite(bins)):
                raise ValueError(
                    f"{axis_name} contém valores não finitos."
                )

            if any(
                bins[i] >= bins[i + 1]
                for i in range(len(bins) - 1)
            ):
                raise ValueError(
                    f"{axis_name} precisa ser estritamente crescente."
                )

        # ------------------------------------------------------------
        # Bunch crossing
        # ------------------------------------------------------------

        if BunchIdEnd < BunchIdStart:
            raise ValueError(
                "BunchIdEnd não pode ser menor que BunchIdStart."
            )

        if BunchDuration <= 0.0:
            raise ValueError(
                "BunchDuration precisa ser positivo."
            )

        # ------------------------------------------------------------
        # Configuração das propriedades C++
        # ------------------------------------------------------------

        self.setProperty(
            "OutputCollectionKey",
            OutputCollectionKey
        )

        self.setProperty(
            "OutputLevel",
            OutputLevel
        )

        self.setProperty(
            "HistogramPath",
            HistogramPath
        )

        self.setProperty(
            "SamplingNoiseStd",
            SamplingNoiseStd
        )

        self.setProperty(
            "UseCartesianGrid",
            UseCartesianGrid
        )

        self.setProperty(
            "EnergyThreshold",
            EnergyThreshold
        )

        self.setProperty(
            "XBins",
            XBins
        )

        self.setProperty(
            "YBins",
            YBins
        )

        self.setProperty(
            "ZBins",
            ZBins
        )

        self.setProperty(
            "RMin",
            RMin
        )

        self.setProperty(
            "RMax",
            RMax
        )

        self.setProperty(
            "ZMin",
            ZMin
        )

        self.setProperty(
            "ZMax",
            ZMax
        )

        self.setProperty(
            "Detector",
            detector_int
        )

        self.setProperty(
            "Region",
            Region
        )

        self.setProperty(
            "Sampling",
            Sampling
        )

        self.setProperty(
            "BunchIdStart",
            BunchIdStart
        )

        self.setProperty(
            "BunchIdEnd",
            BunchIdEnd
        )

        self.setProperty(
            "BunchDuration",
            BunchDuration
        )

        self.setProperty(
            "DetailedHistograms",
            DetailedHistograms
        )

        # ------------------------------------------------------------
        # Diagnóstico da configuração
        # ------------------------------------------------------------

        print("\n========== MUON HIT MAKER ==========")

        print(f"Name:       {name}")
        print(f"Detector:   {detector_name} ({detector_int})")
        print(f"Region:     {region_name} ({Region})")
        print(f"Sampling:   {layer_name} ({Sampling})")

        print(f"Collection: {OutputCollectionKey}")
        print(f"Hit energy threshold: {EnergyThreshold * 1000.0:.1f} keV")

        print("\nGeometry [mm]:")

        print(f"RMin: {RMin:.2f}")
        print(f"RMax: {RMax:.2f}")
        print(f"ZMin: {ZMin:.2f}")
        print(f"ZMax: {ZMax:.2f}")

        print("\nCartesian grid:")

        print(
            f"X: {len(XBins)-1} bins "
            f"[{XBins[0]:.1f}, {XBins[-1]:.1f}] mm"
        )

        print(
            f"Y: {len(YBins)-1} bins "
            f"[{YBins[0]:.1f}, {YBins[-1]:.1f}] mm"
        )

        print(
            f"Z: {len(ZBins)-1} bins "
            f"[{ZBins[0]:.1f}, {ZBins[-1]:.1f}] mm"
        )

        print("\nBunch crossing:")

        print(f"BCID: [{BunchIdStart}, {BunchIdEnd}]")
        print(f"Bunch duration: {BunchDuration} ns")

        print("====================================\n")

    # ------------------------------------------------------------
    # Tools
    # ------------------------------------------------------------

    def core(self):

        for tool in self.Tools:
            self._core.push_back(tool.core())

        return self._core

    def __add__(self, tool):

        if isinstance(tool, list):
            self.Tools.extend(tool)
        else:
            self.Tools.append(tool)

        return self

