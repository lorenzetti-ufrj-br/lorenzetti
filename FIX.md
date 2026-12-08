# Plano de Correções Pendentes (`FIX.md`): Execução do GALTIC V2 (`simu_trf.py` → `digit_trf.py`)

> **Escopo restante:** Itens **#9 a #16** do fluxo `CaloHitBuilder` / `CaloHitTools` → `digit_trf.py` → `CaloCellBuilder` / `CaloCellTools` → `RootStreamBuilder` e padronização transversal remanescente.  
> **Concluídos:** Os itens **#1 a #8** foram implementados e movidos para [FIXED.md](./FIXED.md).
>
> **Diretrizes de Interface (obrigatórias nos itens restantes):**
> 1. Todas as classes e funções configuradoras (`*Cfg`) devem utilizar **CamelCase (`PascalCase`)** para argumentos de entrada (`Flags`, `FreeRunningFlags`, `Detector`, `Name`, etc.), passando argumentos explícitos diretamente no construtor (sem `**kwargs` nem dicionários intermediários como `props = dict(...)`).
> 2. Manter `DetectorType` (`GeoKernel.DetectorType`) e `Version: int` (`1` ou `2`) em toda a API Python.

---

## 1. Visão Geral dos Pontos Pendentes (#9 a #16)

```mermaid
flowchart TD
    subgraph Done ["Concluído (ver FIXED.md)"]
        D1["#1-#8: gaugi_download() + lorenzetti-files + GeoKernel.Layer + GalticCfg_v2 + DetectorType + Version=1|2"]
    end

    subgraph SimuChain ["Simulação (Geant4 + Hits)"]
        CHB["CaloHitBuilder + CaloHitMakerCfg<br/>(#9 readouts/passFilter/get_ui_commands/nomes únicos, #16 Flags/FreeRunningFlags)"]
    end

    subgraph DigitChain ["Digitalização (Células)"]
        CCB["CaloCellBuilder + CaloCellMakerCfg<br/>(#10 AttributeError OFWeights, #12 AttributeError EtaBins/sv.pv.Z,<br/>#14 CrossTalkFlags, #15 SamplingnoiseStd/save-all-cells/summary/nov, #16 CamelCase)"]
        CCT["PulseGeneratorTool + OptimalFilterTool<br/>(#11 validação OF weights, #13 guarda de vetor vazio em PulseGeneratorTool.cxx)"]
    end

    D1 --> CHB
    D1 --> CCB --> CCT
```

---

## 2. Tabela Resumo dos Itens Pendentes (#9 a #16)

| ID | Severidade | Etapa | Arquivos Principais | Sintoma / Falha |
| :---: | :---: | :--- | :--- | :--- |
| **#9** | **Médio** | `simu_trf` | `CaloHitBuilder.py`, `CaloHitMaker.py`, `GALTIC/DetectorConstruction.py` | `readout_segments` não expandidos; `RMin/RMax/ZMin/ZMax` não passados ao `CaloHitMaker` (`passFilter` inativo); falta `get_ui_commands()`; nome `"CaloHitMaker"` duplicado. |
| **#10** | **CRÍTICO (`AttributeError`)** | `digit_trf` | `CaloCellBuilder.py` | Garantir consistência `OFWeightsEnergy` / `OFWeightsTime` em `CaloCellBuilder` (já expostos em `GeoKernel.Layer`, falta revisar consumidores/ATLAS v2). |
| **#11** | **CRÍTICO (`FAILURE` C++)** | `digit_trf` | `OptimalFilterTool.cxx`, `ATLAS/v2/Layer.py` | Validar guardas de `of_weights_energy` / `of_weights_time` no C++ e alinhamento com o `CaloCellBuilder`. *(Pesos canônicos LAr/Tile e 7 amostras de Tile já aplicados no GALTIC nos itens #4–#7.)* |
| **#12** | **CRÍTICO (`AttributeError` / Segfault)** | `digit_trf` | `CaloCellMaker.py`, `CaloCellMaker.cxx` | `CaloCellMakerCfg` acessa `sampling.sv.pv.Z` (inexistente) e monta `props = dict(...)`; passar argumentos explícitos direto no construtor; C++ indexa `m_etaBins[1]` sem checar tamanho. |
| **#13** | **CRÍTICO (`MSG_FATAL` + UB)** | `digit_trf` | `PulseGeneratorTool.cxx` | `ShaperFile` inválido dispara `MSG_FATAL` e acessa `m_timeSeries[0]` em vetor vazio. *(Paths absolutos `/home/joao.pinto/...` já eliminados no item #8.)* |
| **#14** | **CRÍTICO (`AttributeError`)** | `digit_trf` | `CaloCellBuilder.py` | Quando `CaloFlags.DoCrossTalk=True`, lê `CaloFlags.AmpCapacitive/Inductive/Resistive` em vez de `CrossTalkFlags.*`. |
| **#15** | **Baixo / Médio** | `simu_trf` / `digit_trf` | `digit_trf.py`, `CaloCellBuilder.py`, `GALTIC/DetectorConstruction.py` | `--save-all-cells` sem efeito; `CaloFlags.SamplingnoiseStd` ignorado; `det.summary()` quebra em `s.Detector.name`; `number_of_events` vs `nov` no `--job-file`. |
| **#16** | **Padrão de API (Transversal)** | Restante do fluxo | `G4Kernel`, `ATLAS/v2`, `CaloHitBuilder`, `AtlasCaloHitTools`, `CaloCellBuilder` | Padronizar argumentos `snake_case` remanescentes (`flags`, `fr_flags`, `name`, `detector`, etc.) para `CamelCase` nos pacotes ainda não migrados. |

---

## 3. Análise Detalhada dos Itens Pendentes (#9 a #16)

---

### Item #9 — Expansão de `readout_segments`, `passFilter()` inativo em `CaloHitMaker`, nomes duplicados e `get_ui_commands()`

#### Onde ocorre
- `reconstruction/calorimeter/CaloHitBuilder/python/CaloHitBuilder.py` (linhas 103–124)
- `reconstruction/calorimeter/CaloHitBuilder/python/CaloHitMaker.py` (linhas 54–66)
- `geometry/GALTIC/python/DetectorConstruction.py` (falta `get_ui_commands()`)

#### Como está hoje

```python
# reconstruction/calorimeter/CaloHitBuilder/python/CaloHitBuilder.py (linhas 103-123)
        for samp in detector_construction.samplings:
            histogramPath: str = f"{self.HistogramPath}/{samp.name()}"
            alg: Configurable = CaloHitMaker(
                "CaloHitMaker",                         # <-- mesmo nome para todas as 27 instâncias!
                samp,                                   # <-- não expande samp.readout_segments!
                flags=self.flags,                       # <-- snake_case!
                fr_flags=self.fr_flags,                 # <-- snake_case!
                OutputCollectionKey=samp.CollectionKey,
                ...
            )
```

```python
# reconstruction/calorimeter/CaloHitBuilder/python/CaloHitMaker.py (linhas 54-63)
    maker = Configurable(
        ROOT.CaloHitMaker,
        name,
        OutputCollectionKey=OutputCollectionKey,
        HistogramPath=HistogramPath,
        OutputLevel=OutputLevel,
        DetailedHistograms=DetailedHistograms,
        SamplingNoiseStd=SamplingNoiseStd,
        ActiveEnergyOnly=bool(flags.ActiveEnergyOnly),
        # <-- RMin, RMax, ZMin, ZMax omitidos! passFilter() fica desativado
    )
```

#### Como deve ficar

1. **Método `expand_segments()` em `CaloSamplingLayer`** (usando argumentos CamelCase):
```python
    def expand_segments(self) -> List["CaloSamplingLayer"]:
        """Returns one sampling view per ReadoutSegment for multi-segment layers (e.g. EMEC/HEC v1)."""
        if len(self.segments) <= 1:
            return [self]
        expanded: List[CaloSamplingLayer] = []
        for seg in self.segments:
            expanded.append(
                CaloSamplingLayer(
                    Name=f"{self.Name}_seg{seg.Segment}",
                    CollectionKey=seg.CollectionKey,
                    Sampling=self.Sampling,
                    Detector=self.Detector,
                    RMin=self.RMin,
                    RMax=self.RMax,
                    ZSize=self.ZSize,
                    NofLayers=self.NofLayers,
                    AbsorberThickness=self.AbsorberThickness,
                    GapThickness=self.GapThickness,
                    AbsorberMaterial=self.AbsorberMaterial,
                    GapMaterial=self.GapMaterial,
                    Plates=self.Plates,
                    Center=(self.X, self.Y, self.Z),
                    DeltaEta=seg.DeltaEta,
                    DeltaPhi=seg.DeltaPhi,
                    PhiShift=seg.PhiShift,
                    Segment=seg.Segment,
                    Noise=seg.Noise,
                    ShaperFile=seg.PulseFile,
                    NSamples=self.NSamples,
                    BunchIdStart=self.BunchIdStart,
                    BunchIdEnd=self.BunchIdEnd,
                    StartSamplingBC=self.StartSamplingBc,
                    OFWeightsEnergy=list(self.OFWeightsEnergy),
                    OFWeightsTime=list(self.OFWeightsTime),
                    Segments=[seg],
                )
            )
        return expanded
```

2. **Em `CaloHitBuilder.py` e `CaloCellBuilder.py`**, expandir segmentos e dar nomes únicos:
```python
        all_samplings: List[Any] = []
        for s in detector_construction.samplings:
            all_samplings.extend(s.expand_segments() if hasattr(s, "expand_segments") else [s])

        for samp in all_samplings:
            histogramPath: str = f"{self.HistogramPath}/{samp.name()}"
            alg: Configurable = CaloHitMaker(
                f"CaloHitMaker_{samp.CollectionKey}",
                Sampling=samp,
                Flags=self.Flags,
                FreeRunningFlags=self.FreeRunningFlags,
                OutputCollectionKey=samp.CollectionKey,
                SamplingNoiseStd=samp.Noise,
                HistogramPath=histogramPath,
                OutputLevel=self.OutputLevel,
                DetailedHistograms=False,
            )
```

3. **Em `CaloHitMaker.py`**, repassar `RMin`, `RMax`, `ZMin`, `ZMax` ao `ROOT.CaloHitMaker` para ativar o `passFilter()`:
```python
    sensitive = Sampling.sensitive() if hasattr(Sampling, "sensitive") else None
    volume = Sampling.volume() if hasattr(Sampling, "volume") else None
    r_min = float(getattr(volume, "RMin", 0.0)) if volume else 0.0
    r_max = float(getattr(volume, "RMax", 0.0)) if volume else 0.0
    z_min = float(getattr(volume, "ZMin", 0.0)) if volume else 0.0
    z_max = float(getattr(volume, "ZMax", 0.0)) if volume else 0.0

    maker = Configurable(
        ROOT.CaloHitMaker,
        name,
        OutputCollectionKey=OutputCollectionKey,
        HistogramPath=HistogramPath,
        OutputLevel=OutputLevel,
        DetailedHistograms=DetailedHistograms,
        SamplingNoiseStd=SamplingNoiseStd,
        ActiveEnergyOnly=bool(Flags.ActiveEnergyOnly),
        RMin=r_min,
        RMax=r_max,
        ZMin=z_min,
        ZMax=z_max,
    )
```

4. **Em `GalticDetectorConstruction`**, implementar `get_ui_commands()`:
```python
    def get_ui_commands(self) -> List[str]:
        """Returns Geant4 visualization UI commands for interactive GUI mode."""
        return [
            "/vis/geometry/set/visibility World 0 false",
            "/vis/viewer/set/style surface",
        ]
```

---

### Item #10 — [CRÍTICO] `AttributeError`: `OFWeightsEnergy` / `OFWeightsTime` vs `OfWeightsEnergy` / `OfWeightsTime`

#### Onde ocorre
- `reconstruction/calorimeter/CaloCellBuilder/python/CaloCellBuilder.py` (linhas 132–137)
- `geometry/GALTIC/python/Layer.py` (linhas 205–206)
- `kernel/GeoKernel/python/Layer.py` (linhas 202–203)

#### Como está hoje

```python
# reconstruction/calorimeter/CaloCellBuilder/python/CaloCellBuilder.py (linhas 132-137)
                of = OptimalFilterToolCfg(
                    "OptimalFilterTool",
                    WeightsEnergy=samp.OFWeightsEnergy,   # <-- AttributeError!
                    WeightsTime=samp.OFWeightsTime,       # <-- AttributeError!
                    OutputLevel=self.OutputLevel,
                )
```

```python
# geometry/GALTIC/python/Layer.py (linhas 205-206)
        self.OfWeightsEnergy = of_weights_energy or []
        self.OfWeightsTime = of_weights_time or []
```

#### Como deve ficar

Usar `OFWeightsEnergy` e `OFWeightsTime` como nomes canônicos em `CaloSamplingLayer` (mantendo alias de leitura se necessário):

```python
# kernel/GeoKernel/python/Layer.py (e reexportado em geometry/GALTIC/python/Layer.py)
        self.OFWeightsEnergy: List[float] = list(OFWeightsEnergy) if OFWeightsEnergy is not None else []
        self.OFWeightsTime: List[float] = list(OFWeightsTime) if OFWeightsTime is not None else []

    @property
    def OfWeightsEnergy(self) -> List[float]:
        return self.OFWeightsEnergy

    @property
    def OfWeightsTime(self) -> List[float]:
        return self.OFWeightsTime
```

---

### Item #11 — [CRÍTICO] Pesos de Optimal Filter vazios (`[]`) e `NSamples` / janela de BC errados para TileCal

#### Onde ocorre
- `geometry/GALTIC/python/Layer.py` (linhas 173–178, 534–555, 603–624, 695–719, 790–814)
- `geometry/GALTIC/data/galtic_geometry.json`
- `tools/calorimeter/CaloCellTools/src/OptimalFilterTool.cxx` (linhas 37–53)

#### Como está hoje

```python
# geometry/GALTIC/python/Layer.py (linhas 173-178)
        n_samples: int = 5,
        bunch_id_start: int = -21,
        bunch_id_end: int = 3,
        start_sampling_bc: int = -2,
        of_weights_energy: Optional[List[float]] = None,   # -> [] !
        of_weights_time: Optional[List[float]] = None,     # -> [] !
```

Em `OptimalFilterTool.cxx` (linhas 37–47):
```cpp
  if( m_ofweightsEnergy.size() != pulse.size() ){
    MSG_ERROR( "The ofweightsEnergy size its different than the pulse size." );
    return StatusCode::FAILURE;
  }
```
Como `m_ofweightsEnergy.size() == 0` e `pulse.size() == 5`, o `digit_trf.py` **aborta no primeiro hit com `StatusCode::FAILURE`**. Além disso, `TileCalBuilder` herda `n_samples=5, bunch_id_start=-21, bunch_id_end=3, start_sampling_bc=-2` (parâmetros de LAr) em vez de 7 amostras de Tile.

#### Como deve ficar

Definir os pesos canônicos de LAr (5 amostras) e Tile (7 amostras) nos builders de `geometry/GALTIC/python/Layer.py`:

```python
# geometry/GALTIC/python/Layer.py
LAR_OF_WEIGHTS_ENERGY: List[float] = [-0.0000853580, 0.265132, 0.594162, 0.389505, 0.124353]
LAR_OF_WEIGHTS_TIME: List[float]   = [-0.0000853580, -12.870312690734863, -27.39136505126953, 8.075883865356445, 13.768877029418945]

TILE_OF_WEIGHTS_ENERGY: List[float] = [-0.3781, -0.3572, 0.1808, 0.8125, 0.2767, -0.2056, -0.3292]
TILE_OF_WEIGHTS_TIME: List[float]   = [0.197277, -2.336666, -18.474749, -0.247639, 14.832119, 4.627806, 1.401852]
```

- Em `LArBarrelBuilder.build()`, `LArEMECBuilder.build()` e `HECBuilder.build()` (LAr: 5 amostras, BC `-21..3`, início `-2`):
```python
            NSamples=5,
            BunchIdStart=-21,
            BunchIdEnd=3,
            StartSamplingBC=-2,
            OFWeightsEnergy=self._of_weights_energy or list(LAR_OF_WEIGHTS_ENERGY),
            OFWeightsTime=self._of_weights_time or list(LAR_OF_WEIGHTS_TIME),
```

- Em `TileCalBuilder.build()` (Tile: 7 amostras, BC `-6..4`, início `-3`):
```python
            NSamples=7,
            BunchIdStart=-6,
            BunchIdEnd=4,
            StartSamplingBC=-3,
            OFWeightsEnergy=self._of_weights_energy or list(TILE_OF_WEIGHTS_ENERGY),
            OFWeightsTime=self._of_weights_time or list(TILE_OF_WEIGHTS_TIME),
```

---

### Item #12 — [CRÍTICO] `CaloCellMakerCfg` exige atributos legados (`EtaBins`, `PhiBins`, `ZMin`, `ZMax`, `sv.pv.Z`) + risco de segfault no C++

#### Onde ocorre
- `reconstruction/calorimeter/CaloCellBuilder/python/CaloCellMaker.py` (linhas 15–58)
- `reconstruction/calorimeter/CaloCellBuilder/src/CaloCellMaker.cxx` (linhas 168–170)

#### Como está hoje

```python
# reconstruction/calorimeter/CaloCellBuilder/python/CaloCellMaker.py (linhas 15-58)
def CaloCellMakerCfg(
    name: str,
    sampling: Any,
    ...
) -> Configurable:
    props = dict(
        InputHitsKey=InputHitsKey,
        OutputCollectionKey=OutputCollectionKey,
        OutputLevel=OutputLevel,
        DetailedHistograms=DetailedHistograms,
        HistogramPath=HistogramPath,
        EtaBins=sampling.sensitive().EtaBins,   # <-- AttributeError!
        PhiBins=sampling.sensitive().PhiBins,   # <-- AttributeError!
        ZMin=sampling.volume().ZMin,            # <-- AttributeError!
        ZMax=sampling.volume().ZMax,            # <-- AttributeError!
        Z=sampling.sv.pv.Z,                     # <-- AttributeError! CaloSamplingLayer não tem .sv.pv
        Sampling=sampling.Sampling,
        Segment=sampling.sensitive().Segment,
        Detector=sampling.Detector,
        BunchIdStart=sampling.BunchIdStart,
        BunchIdEnd=sampling.BunchIdEnd,
        BunchDuration=25,
    )
```

```cpp
// reconstruction/calorimeter/CaloCellBuilder/src/CaloCellMaker.cxx (linhas 168-169)
  float deltaEta = std::abs(m_etaBins[1] - m_etaBins[0]);   // <-- SEGFAULT se m_etaBins.size() < 2!
  float deltaPhi = std::abs(m_phiBins[1] - m_phiBins[0]);   // <-- SEGFAULT se m_phiBins.size() < 2!
```

#### Como deve ficar

1. **Em `CaloCellMaker.py`**: eliminar `props = dict(...)` e `**extra_kwargs`, passando todos os argumentos diretamente no construtor de `Configurable(ROOT.CaloCellMaker, ...)` (com `Sampling` em CamelCase e `volume.Z` compatível com `PhysicalVolume` legado e `CaloSamplingLayer`), atribuindo `CellEta`/`CellBin` diretamente em `maker` apenas quando presentes:

```python
# reconstruction/calorimeter/CaloCellBuilder/python/CaloCellMaker.py
def CaloCellMakerCfg(
    Name: str,
    Sampling: Any,
    InputHitsKey: str = "Hits",
    OutputCollectionKey: str = "Collection",
    OutputLevel: int = LoggingLevel.toC("INFO"),
    DetailedHistograms: bool = False,
    HistogramPath: str = "/Hists/Cells",
) -> Configurable:
    sensitive = Sampling.sensitive()
    volume = Sampling.volume()
    eta_bins = sensitive.EtaBins
    phi_bins = sensitive.PhiBins
    z_center = float(getattr(volume, "Z", 0.0))

    if len(eta_bins) < 2 or len(phi_bins) < 2:
        raise ValueError(
            f"CaloCellMakerCfg('{Name}'): invalid binning for sampling '{Sampling.name()}' "
            f"(len(EtaBins)={len(eta_bins)}, len(PhiBins)={len(phi_bins)})."
        )

    maker = Configurable(
        ROOT.CaloCellMaker,
        Name,
        InputHitsKey=InputHitsKey,
        OutputCollectionKey=OutputCollectionKey,
        OutputLevel=OutputLevel,
        DetailedHistograms=DetailedHistograms,
        HistogramPath=HistogramPath,
        EtaBins=eta_bins,
        PhiBins=phi_bins,
        ZMin=float(volume.ZMin),
        ZMax=float(volume.ZMax),
        Z=z_center,
        Sampling=int(Sampling.Sampling),
        Segment=int(sensitive.Segment),
        Detector=int(Sampling.Detector),
        BunchIdStart=int(Sampling.BunchIdStart),
        BunchIdEnd=int(Sampling.BunchIdEnd),
        BunchDuration=25,
    )

    cells = getattr(sensitive, "Cells", None)
    if cells:
        maker.CellEta = [float(x) for x in cells["Eta"]]
        maker.CellDeltaEta = [float(x) for x in cells["DeltaEta"]]

    tiles = getattr(Sampling, "Tiles", None)
    if tiles:
        maker.CellBin = [int(x) for x in tiles["Bin"]]
        maker.CellEta = [float(x) for x in tiles["Eta"]]
        maker.CellPhi = [float(x) for x in tiles["Phi"]]
        maker.CellDeltaEta = [float(x) for x in tiles["DeltaEta"]]
        maker.CellDeltaPhi = [float(x) for x in tiles["DeltaPhi"]]

    return maker
```

2. **Em `CaloCellMaker.cxx` (linhas 168–170)**: adicionar guarda contra vetores vazios antes de indexar `[0]`/`[1]`:

```cpp
  if (m_cellBin.empty() && m_cellEta.empty() && (m_etaBins.size() < 2 || m_phiBins.size() < 2)) {
    MSG_FATAL("EtaBins (size=" << m_etaBins.size() << ") and PhiBins (size=" << m_phiBins.size()
              << ") must each have at least 2 entries.");
    return StatusCode::FAILURE;
  }
  float deltaEta = (m_etaBins.size() >= 2) ? std::abs(m_etaBins[1] - m_etaBins[0]) : 0.0f;
  float deltaPhi = (m_phiBins.size() >= 2) ? std::abs(m_phiBins[1] - m_phiBins[0]) : 0.0f;
```

---

### Item #13 — [CRÍTICO] `PulseGeneratorTool` dispara `MSG_FATAL` e sofre UB ao falhar na abertura de `ShaperFile`

#### Onde ocorre
- `tools/calorimeter/CaloCellTools/src/PulseGeneratorTool.cxx` (linhas 30–64)
- `geometry/GALTIC/python/Layer.py` (property `Shaper`)

#### Como está hoje

```cpp
// tools/calorimeter/CaloCellTools/src/PulseGeneratorTool.cxx (linhas 30-64)
StatusCode PulseGeneratorTool::initialize()
{
  setMsgLevel( (MSG::Level)m_outputLevel );
  MSG_DEBUG( "Reading shaper values from: " << m_shaperFile << " and " << m_nsamples << " samples.");
  ReadShaper( m_shaperFile );
  return StatusCode::SUCCESS;  // <-- Retorna SUCCESS mesmo quando o arquivo não abriu!
}

void PulseGeneratorTool::ReadShaper( std::string filepath )
{
  ...
  if (file) {
     ...
  } else {
    MSG_FATAL( "Invalid shaper path: " << filepath );
  }
  file.close();
  // <-- UB / SEGFAULT: se o arquivo não abriu, m_timeSeries está vazio e acessa m_timeSeries[0]!
  m_shaperResolution = m_shaper.size() > 2 ? m_timeSeries[1] - m_timeSeries[0] : m_timeSeries[0];
}
```

#### Como deve ficar

1. **Em `CaloSamplingLayer.Shaper` (Python)**: usar `get_data_file(Package="GALTIC", Filename=self.PulseFile)` (Item #8), resolvendo para `build/data/GALTIC/pulseLar.dat` ou `pulseTile.dat`.
2. **Em `PulseGeneratorTool.{h,cxx}` (C++)**: propagar falha corretamente e evitar acesso em vetor vazio:

```cpp
// tools/calorimeter/CaloCellTools/src/PulseGeneratorTool.cxx
StatusCode PulseGeneratorTool::initialize()
{
  setMsgLevel( (MSG::Level)m_outputLevel );
  MSG_DEBUG( "Reading shaper values from: " << m_shaperFile << " and " << m_nsamples << " samples.");
  if ( !ReadShaper( m_shaperFile ) ) {
    return StatusCode::FAILURE;
  }
  return StatusCode::SUCCESS;
}

bool PulseGeneratorTool::ReadShaper( std::string filepath )
{
  std::ifstream file(filepath);
  m_timeSeries.clear();
  m_shaper.clear();
  if (!file.is_open()) {
    MSG_FATAL( "Invalid shaper path: " << filepath );
    return false;
  }
  int i = 0;
  float a, b;
  while (file >> a >> b) {
    m_timeSeries.push_back(a);
    m_shaper.push_back(b);
    if (a == 0.0f) m_shaperZeroIndex = i;
    i++;
  }
  file.close();
  if (m_timeSeries.size() < 2) {
    MSG_FATAL( "Shaper file has fewer than 2 samples: " << filepath );
    return false;
  }
  m_shaperResolution = m_timeSeries[1] - m_timeSeries[0];
  return true;
}
```

---

### Item #14 — [CRÍTICO] `AttributeError` quando `CaloFlags.DoCrossTalk = True` em `CaloCellBuilder.py`

#### Onde ocorre
- `reconstruction/calorimeter/CaloCellBuilder/python/CaloCellBuilder.py` (linhas 166–180)
- `reconstruction/calorimeter/CaloCellBuilder/python/CaloFlags.py` (linhas 38–54)

#### Como está hoje

```python
# reconstruction/calorimeter/CaloCellBuilder/python/CaloCellBuilder.py (linhas 166-180)
            if do_crosstalk:
                cross_talk_cls = getattr(ROOT, "CaloCellCrossTalk", getattr(ROOT, "CrossTalkMaker", None))
                cx: Configurable = Configurable(
                    cross_talk_cls,
                    f"CaloCellCrossTalk_{samp.CollectionKey}",
                    InputCollectionKey=f"{samp.CollectionKey}_Aux",
                    OutputCollectionKey=samp.CollectionKey,
                    MinEnergy=CrossTalkFlags.MinEnergy,
                    AmpCapacitive=CaloFlags.AmpCapacitive,   # <-- AttributeError!
                    AmpInductive=CaloFlags.AmpInductive,     # <-- AttributeError!
                    AmpResistive=CaloFlags.AmpResistive,     # <-- AttributeError!
                    HistogramPath=f"{self.HistogramPath}/CrossTalk",
                    OutputLevel=self.OutputLevel,
                )
```

#### Como deve ficar

```python
# reconstruction/calorimeter/CaloCellBuilder/python/CaloCellBuilder.py
            if do_crosstalk:
                cross_talk_cls = getattr(ROOT, "CaloCellCrossTalk", getattr(ROOT, "CrossTalkMaker", None))
                cx: Configurable = Configurable(
                    cross_talk_cls,
                    f"CaloCellCrossTalk_{samp.CollectionKey}",
                    InputCollectionKey=f"{samp.CollectionKey}_Aux",
                    OutputCollectionKey=samp.CollectionKey,
                    MinEnergy=CrossTalkFlags.MinEnergy,
                    AmpCapacitive=CrossTalkFlags.AmpCapacitive,
                    AmpInductive=CrossTalkFlags.AmpInductive,
                    AmpResistive=CrossTalkFlags.AmpResistive,
                    HistogramPath=f"{self.HistogramPath}/CrossTalk",
                    OutputLevel=self.OutputLevel,
                )
```

---

### Item #15 — Flags sem efeito, `det.summary()` quebrado e divergência `--nov` em `--job-file`

#### 15.1. `det.summary()` falha sempre com `AttributeError: 'int' object has no attribute 'name'`

**Onde ocorre:** `geometry/GALTIC/python/DetectorConstruction.py` (linha 178)

**Como está hoje:**
```python
        for s in self.samplings:
            table.add_row([
                s.Name,
                s.Detector.name,   # <-- Detector herda de EnumStringification (valores são int!)
```

**Como deve ficar:**
```python
from CaloCell.CaloDefs import Detector
...
        for s in self.samplings:
            det_str = Detector.tostring(s.Detector) or str(s.Detector)
            table.add_row([
                s.Name,
                det_str,
                f"{s.RMin:.1f}",
                f"{s.RMax:.1f}",
                f"{s.ZSize:.1f}",
                f"{s.DeltaEta:.4f} x {s.DeltaPhi:.4f}",
                f"{s.Noise:.1f}",
            ])
```

#### 15.2. `CaloFlags.SamplingnoiseStd` ignorado em `CaloCellBuilder.py`

**Onde ocorre:** `reconstruction/calorimeter/CaloCellBuilder/python/CaloCellBuilder.py` (linha 106)

**Como está hoje:**
```python
noise_std = getattr(samp, "DigitNoise", samp.Noise)
```

**Como deve ficar:**
```python
noise_std = (
    CaloFlags.SamplingnoiseStd
    if CaloFlags.SamplingnoiseStd > 0.0
    else getattr(samp, "DigitNoise", samp.Noise)
)
```

#### 15.3. `--save-all-cells` em `digit_trf.py` não tem efeito

**Onde ocorre:** `reconstruction/reco/scripts/digit_trf.py` (linhas 36, 47–49)

**Como está hoje:**
```python
    if save_all_cells:
        RootStreamESDFlags.SaveAllCells = True
        RootStreamESDFlags.OnlyRoI = False
    # RootStreamESDFlags nunca é consultado em CaloCellBuilder nem em RootStreamESDMaker!
```

**Como deve ficar:**
```python
    if save_all_cells:
        CaloFlags.FilterBySigma = False
```

#### 15.4. Inconsistência de nome do parâmetro `--nov` entre `simu_trf.py` e `digit_trf.py`

**Onde ocorre:**
- `reconstruction/reco/scripts/simu_trf.py` (linha 29): `number_of_events: Annotated[int, typer.Option("--nov", "--number-of-events", ...)] = -1`
- `reconstruction/reco/scripts/digit_trf.py` (linha 33): `nov: Annotated[int, typer.Option("--nov", "--number-of-events", ...)] = -1`

**Como deve ficar:** padronizar como `number_of_events` em **todos** os `*_trf.py` para que `--job-file` aceite a mesma chave JSON em toda a cadeia.

---

### Item #16 — [Padronização Transversal] Argumentos `snake_case` em Classes e `*Cfg` (Migração Completa para `CamelCase`)

Uma varredura AST completa nos módulos do pipeline identificou **todos** os construtores de classes e funções `*Cfg` que hoje misturam ou utilizam `snake_case` em vez de `CamelCase` (`PascalCase`).

#### Inventário Completo de Ocorrências Encontradas

| Arquivo | Classe / Função | Argumentos em `snake_case` (como está) | Argumentos em `CamelCase` (como deve ficar) |
| :--- | :--- | :--- | :--- |
| `kernel/GeoKernel/python/DetectorConstructionCfg.py:42` | `DetectorConstructionCfg` | `name`, `version`, `detector`, `atlas_version`, `geometry_file`, `check_overlaps` (e kwargs internos `use_magnetic_field`, `use_solenoid_field`, `cut_on_phi`) | `Name`, `Detector` (`DetectorType` enum), `Version` (`int`: `1` ou `2`), `UseMagneticField`, `UseSolenoidField`, `CutOnPhi`, `GeometryFile`, `CheckOverlaps` |
| `geometry/GALTIC/python/DetectorConstruction.py:34` | `GalticDetectorConstruction.__init__` | `name`, `geometry_file` (duplicado com `GeometryFile`) | `Name`, `Version` (`int`: `1` ou `2`), `UseMagneticField`, `CutOnPhi`, `GeometryFile`, `CheckOverlaps` |
| `geometry/ATLAS/python/v2/DetectorConstruction.py:34` | `AtlasDetectorConstruction.__init__` | `name`, `geometry_file` (duplicado com `GeometryFile`) | `Name`, `UseMagneticField`, `UseSolenoidField`, `CutOnPhi`, `GeometryFile` |
| `kernel/GeoKernel/python/Layer.py:147` e `geometry/GALTIC/python/Layer.py:150` e `geometry/ATLAS/python/v2/Layer.py:151` | `CaloSamplingLayer.__init__` | `name`, `collection_key`, `sampling`, `detector`, `rmin`, `rmax`, `z_size`, `nof_layers`, `absorber_thickness`, `gap_thickness`, `absorber_material`, `gap_material`, `plates`, `center`, `color`, `delta_eta`, `delta_phi`, `phi_shift`, `segment`, `noise_sigma`, `shaper_file`, `n_samples`, `bunch_id_start`, `bunch_id_end`, `start_sampling_bc`, `of_weights_energy`, `of_weights_time`, `electron_cut`, `positron_cut`, `gamma_cut`, `proton_cut`, `segments` | `Name`, `CollectionKey`, `Sampling`, `Detector`, `RMin`, `RMax`, `ZSize`, `NofLayers`, `AbsorberThickness`, `GapThickness`, `AbsorberMaterial`, `GapMaterial`, `Plates`, `Center`, `Color`, `DeltaEta`, `DeltaPhi`, `PhiShift`, `Segment`, `Noise`, `ShaperFile`, `NSamples`, `BunchIdStart`, `BunchIdEnd`, `StartSamplingBC`, `OFWeightsEnergy`, `OFWeightsTime`, `ElectronCut`, `PositronCut`, `GammaCut`, `ProtonCut`, `Segments` |
| `kernel/GeoKernel/python/Layer.py:61` e `geometry/GALTIC/python/Layer.py:55` e `geometry/ATLAS/python/v2/Layer.py:56` | `ReadoutSegment.__init__` | `segment`, `collection_key`, `delta_eta`, `delta_phi`, `eta_min`, `eta_max`, `noise_sigma`, `shaper_file`, `phi_shift` | `Segment`, `CollectionKey`, `DeltaEta`, `DeltaPhi`, `EtaMin`, `EtaMax`, `Noise`, `ShaperFile`, `PhiShift` |
| `kernel/GeoKernel/python/Layer.py:393` e `geometry/GALTIC/python/Layer.py:395` e `geometry/ATLAS/python/v2/Layer.py:413` | `DeadMaterialVolume.__init__` | `name`, `plates`, `nof_layers`, `absorber_thickness`, `gap_thickness`, `rmin`, `rmax`, `z_size`, `center`, `absorber_material`, `gap_material`, `material`, `color`, `in_solenoid_field`, `polycone_planes`, `electron_cut`, `positron_cut`, `gamma_cut`, `proton_cut` | `Name`, `Plates`, `NofLayers`, `AbsorberThickness`, `GapThickness`, `RMin`, `RMax`, `ZSize`, `Center`, `AbsorberMaterial`, `GapMaterial`, `Color`, `InSolenoidField`, `PolyconePlanes`, `ElectronCut`, `PositronCut`, `GammaCut`, `ProtonCut` |
| `geometry/GALTIC/python/Layer.py:500-854` | `LArBarrelBuilder`, `TileCalBuilder`, `LArEMECBuilder`, `HECBuilder`, `DeadMaterialBuilder` | `name`, `sampling`, `side_a`, `rmin`, `rmax`, `z_size`, `z_center`, `nof_layers`, `absorber_th`, `gap_th`, `absorber`, `gap`, `plates`, `delta_eta`, `delta_phi`, `phi_shift`, `noise_mev`, `pulse_file`, `segment`, `eta_min`, `eta_max` | `Name`, `Sampling`, `SideA`, `RMin`, `RMax`, `ZSize`, `ZCenter`, `NofLayers`, `AbsorberThickness`, `GapThickness`, `Absorber`, `Gap`, `Plates`, `DeltaEta`, `DeltaPhi`, `PhiShift`, `Noise`, `ShaperFile`, `Segment`, `EtaMin`, `EtaMax` |
| `geometry/GALTIC/python/GalticCfg_v1.py` e `GalticCfg_v2.py` | `getGalticTileExtendedCfg`, `getGalticLArEMECCfg`, `getGalticHECCfg` | `side_a` | `SideA` |
| `kernel/G4Kernel/python/ComponentAccumulator.py:88` | `ComponentAccumulator.__init__` | `name`, `detector_construction`, `generator` | `Name`, `DetectorConstruction`, `Generator` |
| `kernel/GeoKernel/python/visualizer/CadReader.py:12` | `CadReader.__init__` | `cad_or_gdml_path` | `CadOrGdmlPath` |
| `kernel/GeoKernel/python/visualizer/VectorPdfExporter.py:41` | `VectorPdfExporter.__init__` | `geometry_data_or_file` | `GeometryDataOrFile` |
| `reconstruction/calorimeter/CaloHitBuilder/python/CaloHitBuilder.py:30` | `CaloHitBuilder.__init__` | `name`, `flags`, `fr_flags` | `Name`, `Flags`, `FreeRunningFlags` |
| `reconstruction/calorimeter/CaloHitBuilder/python/CaloHitMaker.py:36,113` | `CaloHitMakerCfg`, `AtlasCaloHitMakerCfg` | `name`, `sampling`, `flags`, `fr_flags` | `Name`, `Sampling`, `Flags`, `FreeRunningFlags` |
| `tools/calorimeter/AtlasCaloHitTools/python/AtlasCaloHitTools.py:145-607` | `TileBoxCellToolCfg`, `TileDualReadoutSplitToolCfg`, `LArAccordionToolCfg`, `LArEmecCompartmentToolCfg`, `LArHecModuleToolCfg`, `LArFCalElectrodeToolCfg`, `LArEmecChargeCollectionToolCfg`, `CaloFreeRunningHitRecorderToolCfg` | `name`, `flags`, `fr_flags` | `Name`, `Flags`, `FreeRunningFlags` |
| `reconstruction/calorimeter/CaloCellBuilder/python/CaloCellBuilder.py:40` | `CaloCellBuilder.__init__` | `name`, `detector` | `Name`, `Detector` |
| `reconstruction/calorimeter/CaloCellBuilder/python/CaloCellMaker.py:15` | `CaloCellMakerCfg` | `name`, `sampling` | `Name`, `Sampling` |

*(Observação adicional encontrada na varredura: em `ProductionCuts` o 4º corte se chama `PhotonCut`, enquanto em `CaloSamplingLayer.__init__` e no JSON ele se chama `proton_cut` / `"proton"` — padronizar para `ProtonCut` em `ProductionCuts` e `CaloSamplingLayer` para coincidir com `cuts->SetProductionCut(..., "proton")` no C++ `DetectorConstruction_v1.cxx:213`!)*

#### Exemplos de Refatoração (Como Está vs Como Deve Ficar)

##### A. `CaloSamplingLayer`, `ReadoutSegment`, `DeadMaterialVolume` (`GeoKernel/python/Layer.py` e `GALTIC/python/Layer.py`)

**Como está hoje:**
```python
# geometry/GALTIC/python/Layer.py (linhas 55-66, 150-184)
class ReadoutSegment:
    def __init__(
        self,
        segment: int,
        collection_key: str,
        delta_eta: float,
        delta_phi: float,
        eta_min: Optional[float] = None,
        eta_max: Optional[float] = None,
        noise_sigma: float = 0.0,
        shaper_file: str = "",
        phi_shift: float = 0.0,
    ) -> None: ...

class CaloSamplingLayer(Logger):
    def __init__(
        self,
        name: str,
        collection_key: str,
        sampling: CaloSampling,
        detector: Detector,
        rmin: float,
        rmax: float,
        z_size: float,
        nof_layers: int,
        absorber_thickness: float,
        gap_thickness: float,
        absorber_material: str = "G4_Pb",
        gap_material: str = "liquidArgon",
        plates: Plates = Plates.Horizontal,
        center: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        color: str = "cyan",
        delta_eta: float = 0.025,
        delta_phi: float = np.pi / 32.0,
        phi_shift: float = 0.0,
        segment: int = 0,
        noise_sigma: float = 0.0,
        shaper_file: str = "",
        n_samples: int = 5,
        bunch_id_start: int = -21,
        bunch_id_end: int = 3,
        start_sampling_bc: int = -2,
        of_weights_energy: Optional[List[float]] = None,
        of_weights_time: Optional[List[float]] = None,
        electron_cut: float = 1.0,
        positron_cut: float = 1.0,
        gamma_cut: float = 1.0,
        proton_cut: float = 1.0,
        segments: Optional[List[ReadoutSegment]] = None,
    ) -> None: ...
```

**Como deve ficar:**
```python
class ProductionCuts:
    def __init__(
        self,
        ElectronCut: float = 1.0,
        PositronCut: float = 1.0,
        GammaCut: float = 1.0,
        ProtonCut: float = 1.0,
    ) -> None:
        self.ElectronCut = float(ElectronCut)
        self.PositronCut = float(PositronCut)
        self.GammaCut = float(GammaCut)
        self.ProtonCut = float(ProtonCut)


class ReadoutSegment:
    def __init__(
        self,
        Segment: int,
        CollectionKey: str,
        DeltaEta: float,
        DeltaPhi: float,
        EtaMin: Optional[float] = None,
        EtaMax: Optional[float] = None,
        Noise: float = 0.0,
        ShaperFile: str = "",
        PhiShift: float = 0.0,
    ) -> None:
        self.Segment = int(Segment)
        self.CollectionKey = str(CollectionKey)
        self.DeltaEta = float(DeltaEta)
        self.DeltaPhi = float(DeltaPhi)
        self.EtaMin = float(EtaMin) if EtaMin is not None else None
        self.EtaMax = float(EtaMax) if EtaMax is not None else None
        self.Noise = float(Noise)
        self.PulseFile = str(ShaperFile)
        self.PhiShift = float(PhiShift)


class CaloSamplingLayer(Logger):
    def __init__(
        self,
        Name: str,
        CollectionKey: str,
        Sampling: CaloSampling,
        Detector: Detector,
        RMin: float,
        RMax: float,
        ZSize: float,
        NofLayers: int,
        AbsorberThickness: float,
        GapThickness: float,
        AbsorberMaterial: str = "G4_Pb",
        GapMaterial: str = "liquidArgon",
        Plates: Plates = Plates.Horizontal,
        Center: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        Color: str = "cyan",
        DeltaEta: float = 0.025,
        DeltaPhi: float = np.pi / 32.0,
        PhiShift: float = 0.0,
        Segment: int = 0,
        Noise: float = 0.0,
        ShaperFile: str = "",
        NSamples: int = 5,
        BunchIdStart: int = -21,
        BunchIdEnd: int = 3,
        StartSamplingBC: int = -2,
        OFWeightsEnergy: Optional[List[float]] = None,
        OFWeightsTime: Optional[List[float]] = None,
        ElectronCut: float = 1.0,
        PositronCut: float = 1.0,
        GammaCut: float = 1.0,
        ProtonCut: float = 1.0,
        Segments: Optional[List[ReadoutSegment]] = None,
    ) -> None: ...
```

##### B. `CaloHitBuilder` e chamada em `simu_trf.py`

**Como está hoje:**
```python
# reconstruction/calorimeter/CaloHitBuilder/python/CaloHitBuilder.py (linhas 30-47)
    def __init__(
        self,
        name: str,
        OutputHitsKey: str = "Hits",
        ...
        flags: Optional[CaloHitFlags] = None,
        fr_flags: Optional[FreeRunningFlags] = None,
        FreeRunningNtupleName: str = "CollectionTree",
        InputEventKey: str = "Events",
    ) -> None:
```
```python
# reconstruction/reco/scripts/simu_trf.py (linhas 92-102)
    calorimeter = CaloHitBuilder(
        "CaloHitBuilder",
        HistogramPath="Expert/Hits",
        OutputLevel=outputLevel,
        OutputHitsKey=recordable("Hits"),
        OnlyRoI=not CaloHitFlags.SaveAllHits,
        flags=CaloHitFlags,
        fr_flags=FreeRunningFlags,
        FreeRunningNtupleName=("FreeRunningTree" if FreeRunningFlags.KeepHits else "CollectionTree"),
        InputEventKey=recordable("Events"),
    )
```

**Como deve ficar:**
```python
# reconstruction/calorimeter/CaloHitBuilder/python/CaloHitBuilder.py
    def __init__(
        self,
        Name: str,
        OutputHitsKey: str = "Hits",
        OnlyRoI: bool = False,
        EtaWindow: float = 0.4,
        PhiWindow: float = 0.4,
        TruthKey: str = "Particles",
        CellHashes: Optional[List[int]] = None,
        FilterEmptyHits: bool = False,
        MinEnergy: float = 0.0,
        HistogramPath: str = "Expert",
        OutputLevel: int = LoggingLevel.toC("INFO"),
        Flags: Optional[CaloHitFlags] = None,
        FreeRunningFlags: Optional[FreeRunningFlags] = None,
        FreeRunningNtupleName: str = "CollectionTree",
        InputEventKey: str = "Events",
    ) -> None:
```
```python
# reconstruction/reco/scripts/simu_trf.py
    calorimeter = CaloHitBuilder(
        "CaloHitBuilder",
        HistogramPath="Expert/Hits",
        OutputLevel=outputLevel,
        OutputHitsKey=recordable("Hits"),
        OnlyRoI=not CaloHitFlags.SaveAllHits,
        Flags=CaloHitFlags,
        FreeRunningFlags=FreeRunningFlags,
        FreeRunningNtupleName=("FreeRunningTree" if FreeRunningFlags.KeepHits else "CollectionTree"),
        InputEventKey=recordable("Events"),
    )
```

##### C. `CaloCellBuilder` e chamada em `digit_trf.py`

**Como está hoje:**
```python
# reconstruction/calorimeter/CaloCellBuilder/python/CaloCellBuilder.py (linhas 40-53)
    def __init__(
        self,
        name: str,
        detector: Any,
        HistogramPath: str = "Expert",
        ...
    ) -> None:
```

**Como deve ficar:**
```python
# reconstruction/calorimeter/CaloCellBuilder/python/CaloCellBuilder.py
    def __init__(
        self,
        Name: str,
        Detector: Any,
        HistogramPath: str = "Expert",
        InputHitsKey: str = "Hits",
        OutputCellsKey: str = "Cells",
        OutputTruthCellsKey: str = "TruthCells",
        OutputDescriptorsKey: str = "CaloDetDescriptors",
        InputEventKey: str = "Events",
        FilterBySigma: Optional[bool] = None,
        SigmaThreshold: Optional[float] = None,
        OutputLevel: int = LoggingLevel.toC("INFO"),
    ) -> None:
```

##### D. Scripts auxiliares e testes que chamam `geometry_file=` ou `detector=` / `version=`

Atualizar todas as chamadas internas:
- `geometry/GALTIC/scripts/generate_galtic_geometry.py:28`: `GalticDetectorConstruction("GALTIC", GeometryFile="")`
- `geometry/GALTIC/tests/test_galtic_json.py:93`: `GalticDetectorConstruction("LoadedGaltic", GeometryFile=tmp_path)`
- `kernel/GeoKernel/tests/test_geo_kernel.py:152-182`: `DetectorConstructionCfg("TestGaltic", Detector=DetectorType.GALTIC, Version=1)`, `DetectorConstructionCfg("TestGaltic2", Detector=DetectorType.GALTIC, Version=2)`, `DetectorConstructionCfg("TestAtlas2", Detector=DetectorType.ATLAS, Version=2)`
- `reconstruction/calorimeter/CaloHitBuilder/tests/test_calohitmaker_cfg.py:90-119`: `Flags=flags`, `FreeRunningFlags=fr_flags`

---

## 4. Ordem Recomendada de Aplicação & Checklist de Validação

### Ordem de correção (dependências de baixo para cima)
1. **Infraestrutura de Dados (`lorenzetti-files` + `gaugi_download()` + `DataPath.py`):**
   - Implementar `gaugi_download()` em `kernel/GaugiKernel/cmake/InstallGaugiFunctions.cmake`, exportar `LORENZETTI_DATA_DIR=$PWD/data` em `lzt_setup.sh` e criar `kernel/GaugiKernel/python/DataPath.py` (Item **#8**).
   - Atualizar os `CMakeLists.txt` de `GALTIC`, `ATLAS`, `GeoKernel` e `GenKernel` para declarar seus ativos via `gaugi_download(...)` → `build/data/<pacote>/<arquivo>`.
2. **Camada de Dados & Primitivas (`GeoKernel` + `GALTIC`):**
   - Itens **#4, #5, #6, #10, #11, #15.1, #16** em `kernel/GeoKernel/python/Layer.py` e `geometry/GALTIC/python/Layer.py` (unificação do schema JSON, `EtaBins`/`PhiBins`/`ZMin`/`ZMax`, `OFWeightsEnergy`/`OFWeightsTime` + pesos canônicos, `TileCalBuilder` 7 amostras + `Collection_TileCalExt*`, `HECBuilder` `Detector.TTHEC`, todos os argumentos em `CamelCase`).
   - Item **#7** em `geometry/GALTIC/python/GalticCfg_v2.py`; gerar `galtic_v1_geometry.json` (`Version=1`) e `galtic_v2_geometry.json` (`Version=2`) limpos (com nomes relativos de `shaper` e pesos OF preenchidos) e publicar todos os arquivos de configuração no repositório `../lorenzetti-files` (`lorenzetti-ufrj-br/lorenzetti-files`).
3. **Factory e Construção (`GeoKernel` + `GALTIC` + `ATLAS`):**
   - Itens **#1, #2, #3, #9 (`get_ui_commands`), #16** em `geometry/GALTIC/python/DetectorConstruction.py`, `geometry/ATLAS/python/v2/DetectorConstruction.py` e `kernel/GeoKernel/python/DetectorConstructionCfg.py`.
4. **Simulação (`G4Kernel` + `CaloHitBuilder` + `AtlasCaloHitTools` + `simu_trf.py`):**
   - Itens **#1, #3, #9, #16** em `ComponentAccumulator.py`, `CaloHitBuilder.py`, `CaloHitMaker.py`, `AtlasCaloHitTools.py` e `simu_trf.py`.
5. **Digitalização (`CaloCellBuilder` + `CaloCellTools` + `digit_trf.py`):**
   - Itens **#12, #13, #14, #15.2–15.4, #16** em `CaloCellBuilder.py`, `CaloCellMaker.py`, `CaloCellMaker.cxx`, `PulseGeneratorTool.{h,cxx}` e `digit_trf.py`.
6. **Recompilação & Testes End-to-End (dentro do container):**
   ```bash
   # Build padrão (baixa automaticamente de lorenzetti-files para build/data/<pacote>/)
   # Ou, durante desenvolvimento local antes do push, use:
   #   export LORENZETTI_FILES_DIR=$PWD/../lorenzetti-files
   make && source build/lzt_setup.sh

   # 1. Conferir ativos baixados em build/data/ e rodar testes unitários
   ls -la build/data/GALTIC build/data/ATLAS build/data/GeoKernel build/data/GenKernel
   python3 -m unittest discover -s geometry/GALTIC/tests -p "test_*.py" -v
   python3 -m unittest discover -s kernel/GeoKernel/tests -p "test_*.py" -v
   python3 -m unittest discover -s reconstruction/calorimeter/CaloHitBuilder/tests -p "test_*.py" -v

   # 2. Validar cadeia completa com GALTIC versão 2 (deve gerar Hits > 0 e Cells > 0 sem overlaps)
   gen_zee.py --nov 5 -o /tmp/test_galtic_v2.EVT.root
   simu_trf.py -i /tmp/test_galtic_v2.EVT.root -o /tmp/test_galtic_v2.HIT.root --detector GALTIC --version 2 -nt 2
   digit_trf.py -i /tmp/test_galtic_v2.HIT.root -o /tmp/test_galtic_v2.ESD.root --detector GALTIC --version 2
   reco_trf.py -i /tmp/test_galtic_v2.ESD.root -o /tmp/test_galtic_v2.AOD.root
   ```
   - Verificar nos logs do `cmake`: todos os arquivos baixados (ou copiados do clone local) sem erro para `build/data/<pacote>/<arquivo>`.
   - Verificar nos logs do `simu_trf.py`: **zero** avisos de `GeomVol1002` (volume overlap) e `CaloHitContainer_Hits` com `size > 0` e energia total > 0 MeV.
   - Verificar nos logs do `digit_trf.py`: **zero** erros de `OptimalFilterTool` / `PulseGeneratorTool` e **zero** avisos de `"hits with energy ... have no cell in the digitization"` no `CaloCellMerge`.
