# Proposta de Refatoração (`REFAC_HITMAKER.md`): Contrato Fixo de `Readout` (`GeoKernel`) + Reutilização de `ICaloCellIdentifierTool` no `CaloHitMaker` e `CaloCellMaker`

> **Status:** Proposta Técnica Consolidada  
> **Escopo:** `kernel/GeoKernel`, `geometry/GALTIC`, `geometry/ATLAS`, `tools/calorimeter/CaloHitTools`, `tools/calorimeter/AtlasCaloHitTools`, `reconstruction/calorimeter/CaloHitBuilder` e `reconstruction/calorimeter/CaloCellBuilder`  
> **Diretrizes:**
> 1. **Zero `getattr`/`hasattr` defensivos** sobre atributos que pertencem ao contrato fixo de `sampling`, `volume` e `sensitive`.
> 2. **Zero *duck typing* em chaves de dicionários (`Cells: dict`)** ou atributos soltos (`Module`, `Tiles`).
> 3. **Estruturas fixas, tipadas (`@dataclass`) e compartilháveis** em `GeoKernel` entre `GALTIC`, `ATLAS` (v1/v2) e futuros detectores.
> 4. **Reutilização direta das `ICaloCellIdentifierTool` no `CaloCellMaker`**: uma única fonte C++ de enumeração de células e `hash(bin)` para simulação (`simu_trf.py`) e digitalização (`digit_trf.py`).
> 5. **Argumentos em `CamelCase` (`PascalCase`)**, sem `**kwargs` e sem dicionários intermediários.

---

## 1. Diagnóstico do Estado Atual

Atualmente, [CaloHitMaker.py](reconstruction/calorimeter/CaloHitBuilder/python/CaloHitMaker.py) e [CaloCellMaker.{h,cxx,py}](reconstruction/calorimeter/CaloCellBuilder/src/CaloCellMaker.cxx) acumulam três problemas estruturais:

### 1.1. `getattr`/`hasattr` desnecessários no contrato base (`sampling`, `volume`, `sensitive`)
As 4 representações de camada do repositório (`GeoKernel.Layer.CaloSamplingLayer`, `ATLAS.v2.Layer.CaloSamplingLayer`, `ATLAS.v1.legacy.Calorimeter`/`SensitiveDetector`/`PhysicalVolume`, e `AtlasFcalModule`) já compartilham a mesma estrutura fixa. Os `getattr(..., 0.0)` / `if sensitive else []` só adicionam ruído e **mascaram bugs silenciosos** (ex.: retornar `EtaBins=[]` e gerar 0 hits sem erro).

### 1.2. Dicionário ad-hoc `Cells` e atributo solto `Module` em `AtlasCaloHitMakerCfg`
`AtlasCaloHitMakerCfg` adivinha o subdetector por chaves de dicionário (`"BoxRMin" in cells and "RadiusModules" not in cells`, `"EmbSampling" in cells`, `"EmecCompartment" in cells`, `getattr(sampling, "Module", None)`), misturando **geometria física de célula** (compartilhável por qualquer detector) com **IDs de hardware exclusivos do ATLAS** (`AtlasBarrelEc`, `AtlasSection`, `AtlasEtaIndex`).

### 1.3. Duplicação de geometria e de `hash(bin)` entre `CaloHitMaker` e `CaloCellMaker`
- No `CaloHitMaker`, a enumeração de células e o cálculo de `hash(bin)` vivem nas 6 tools `ICaloCellIdentifierTool` (`CaloGridCellTool`, `TileBoxCellTool`, `LArAccordionTool`, `LArEmecCompartmentTool`, `LArHecModuleTool`, `LArFCalElectrodeTool`).
- No `CaloCellMaker`, os mesmos 3 modos geométricos (grade `EtaBins × PhiBins`, tabela `CellEta × PhiBins` e lista explícita `CellBin/Eta/Phi`) e a fórmula de `hash(bin)` são **reimplementados manualmente** em [CaloCellMaker.cxx](reconstruction/calorimeter/CaloCellBuilder/src/CaloCellMaker.cxx#L162-L230) e [CaloCellMaker.py](reconstruction/calorimeter/CaloCellBuilder/python/CaloCellMaker.py#L40-L73).
- Qualquer divergência (ex.: células substituídas de 0 PMT no `TileBoxCellTool`, ou o bug `sampling.sv.pv.Z` / `m_etaBins[1]` do Item #12 do `FIX.md`) causa descarte silencioso de hits na digitalização ou crash.

---

## 2. Arquitetura Proposta (Unificada)

```mermaid
flowchart TD
    subgraph GeoKernel ["1. kernel/GeoKernel (Contrato Fixo e Compartilhável)"]
        Layer["Sampling / Volume / Sensitive<br/>volume(): RMin, RMax, ZMin, ZMax, Z<br/>sampling: Sampling, Detector, CollectionKey, BunchId*, Noise<br/>sensitive(): Segment, BirksLArK, Readout"]
        Readout["CellReadout (base @dataclass)<br/>Type: ReadoutType<br/>EtaBins, PhiBins, PhiShift, Segment<br/>AtlasId: Optional[AtlasReadoutId]"]
        R1["GridReadout"]
        R2["BoxRZReadout"]
        R3["AccordionReadout"]
        R4["WheelCompartmentReadout"]
        R5["WedgeModuleReadout"]
        R6["TubeElectrodeReadout"]
        Layer --> Readout
        Readout --> R1 & R2 & R3 & R4 & R5 & R6
    end

    subgraph CellTools ["2. Fábrica Única em tools/CaloHitTools (sem acoplamento HitBuilder <-> CellBuilder)"]
        Factory["CaloHitTools.build_cell_identifier_tool(Name, Sampling, OutputLevel)<br/>dispatch por readout.Type"]
        Tool["ICaloCellIdentifierTool (Base C++)<br/>forEachCell(fn) -> implementação única por tool<br/>allocate(ctx, CaloHitCollection*) -> na base<br/>allocate(ctx, CaloDetDescriptorCollection*) -> na base<br/>identify(G4Step*) -> só no Geant4"]
        Factory --> Tool
    end

    subgraph Consumers ["3. Orquestradores Puros (Zero Lógica Geométrica)"]
        HitMaker["CaloHitMaker (simu_trf.py)<br/>CellIdentifier + EnergyModifiers + TimeCorrection + HitRecorders"]
        CellMaker["CaloCellMaker (digit_trf.py)<br/>CellIdentifier + PulseGenerator + Tools (OF / COF / Perturber)"]
    end

    Readout --> Factory
    Tool -->|"allocate(ctx, CaloHitCollection*) + identify()"| HitMaker
    Tool -->|"allocate(ctx, CaloDetDescriptorCollection*)"| CellMaker
```

**Por que reutilizar `ICaloCellIdentifierTool` no `CaloCellMaker` funciona sem problemas:**
1. Nenhuma das 6 `ICaloCellIdentifierTool` usa runtime do Geant4 em `initialize()` ou na enumeração de células — `G4Step*` só aparece dentro de `identify(const G4Step*)`, que o `CaloCellMaker` nunca invoca.
2. `ICaloCellIdentifierTool.h` faz apenas *forward declaration* (`class G4Step;`), e todo o framework já linka na mesma `liblorenzetti.so` (com `CaloCellBuilder` já incluindo `G4Kernel` e `CaloHit`).
3. Não cria nenhuma classe C++ extra de tool — reaproveita 100% das 6 tools já existentes e garante **identidade matemática de `hash(bin)` e coordenadas $(\eta, \phi, \Delta\eta, \Delta\phi)$** entre `simu_trf.py` e `digit_trf.py`.

---

## 3. Camada 1 — `kernel/GeoKernel/python/Readout.py`

Todos os modelos de segmentação de células viram `@dataclass` fixos, tipados e compartilháveis em `GeoKernel`. Os metadados exclusivos de identificação de hardware do ATLAS ficam isolados em `AtlasReadoutId`.

```python
"""
Readout.py - Fixed, typed, shareable calorimeter cell readout definitions for GeoKernel.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional

__all__ = [
    "ReadoutType",
    "AtlasReadoutId",
    "CellReadout",
    "GridReadout",
    "BoxRZReadout",
    "AccordionReadout",
    "WheelCompartmentReadout",
    "WedgeModuleReadout",
    "TubeElectrodeReadout",
]


class ReadoutType(str, Enum):
    """Supported calorimeter cell readout geometries."""

    GRID = "GRID"
    BOX_RZ = "BOX_RZ"
    WEDGE_MODULE = "WEDGE_MODULE"
    ACCORDION = "ACCORDION"
    WHEEL_COMPARTMENT = "WHEEL_COMPARTMENT"
    TUBE_ELECTRODE = "TUBE_ELECTRODE"


@dataclass
class AtlasReadoutId:
    """Optional ATLAS hardware identifier metadata (used only for ATLAS free-running HITS)."""

    # LAr identifiers (EMB / EMEC / HEC)
    BarrelEc: int = 0
    LArSampling: int = 0
    LArRegion: int = 0
    LArPart: int = 1
    EtaIndex: List[int] = field(default_factory=list)

    # Tile identifiers
    Section: List[int] = field(default_factory=list)
    Tower: List[int] = field(default_factory=list)
    TileSampling: List[int] = field(default_factory=list)


@dataclass
class CellReadout:
    """Base contract shared by every calorimeter sampling layer."""

    Type: ReadoutType
    EtaBins: List[float] = field(default_factory=list)
    PhiBins: List[float] = field(default_factory=list)
    PhiShift: float = 0.0
    Segment: int = 0
    AtlasId: Optional[AtlasReadoutId] = None


@dataclass
class GridReadout(CellReadout):
    """Regular (eta, phi) bin grid (GALTIC default and universal fallback)."""

    Type: ReadoutType = field(default=ReadoutType.GRID, init=False)


@dataclass
class BoxRZReadout(CellReadout):
    """Cells defined by (r, z) boxes per phi slice (e.g. TileCal)."""

    Type: ReadoutType = field(default=ReadoutType.BOX_RZ, init=False)
    CellEta: List[float] = field(default_factory=list)
    CellDeltaEta: List[float] = field(default_factory=list)
    BoxRMin: List[float] = field(default_factory=list)
    BoxRMax: List[float] = field(default_factory=list)
    BoxZMin: List[float] = field(default_factory=list)
    BoxZMax: List[float] = field(default_factory=list)
    BoxCell: List[int] = field(default_factory=list)
    RCentre: List[float] = field(default_factory=list)
    ZCentre: List[float] = field(default_factory=list)
    NPmt: List[int] = field(default_factory=list)
    SpecialModule: List[int] = field(default_factory=list)
    SpecialNPmt: List[int] = field(default_factory=list)
    UShapePart: int = 0
    UShapeLayer: int = 0
    ReplaceSection: int = 0
    ReplaceTower: int = 0
    ReplaceSampling: int = 0
    ReplaceRCentre: float = 0.0
    ReplaceZCentre: float = 0.0
    ReplaceCollectionKey: str = ""
    ReplaceHashBase: int = 0


@dataclass
class AccordionReadout(CellReadout):
    """Barrel accordion cells (e.g. ATLAS EMB)."""

    Type: ReadoutType = field(default=ReadoutType.ACCORDION, init=False)
    CellEta: List[float] = field(default_factory=list)
    CellDeltaEta: List[float] = field(default_factory=list)
    EmbMode: int = 0
    EmbSampling: int = 0
    EmbRegion: int = 0
    EmbZShift: float = 0.0
    PsbR0: float = 0.0
    EmbSampSeg: bool = False


@dataclass
class WheelCompartmentReadout(CellReadout):
    """Endcap wheel compartments with z-separators (e.g. ATLAS EMEC)."""

    Type: ReadoutType = field(default=ReadoutType.WHEEL_COMPARTMENT, init=False)
    CellEta: List[float] = field(default_factory=list)
    CellDeltaEta: List[float] = field(default_factory=list)
    EmecCompartment: int = 0
    EmecEtaScale: float = 0.0
    EmecEtaOffset: float = 0.0
    EmecMaxEta: int = 0
    EmecFocalShift: float = 0.0
    EmecZSep12: List[int] = field(default_factory=list)
    EmecZSep23: List[int] = field(default_factory=list)
    EmecZInner: List[int] = field(default_factory=list)
    EmecWheelRMin: List[float] = field(default_factory=list)
    EmecWheelRMax: List[float] = field(default_factory=list)
    EmecWheelZMin: List[float] = field(default_factory=list)
    EmecWheelZMax: List[float] = field(default_factory=list)


@dataclass
class WedgeModuleReadout(CellReadout):
    """Endcap wedge modules in phi with (r, z) boxes (e.g. ATLAS HEC)."""

    Type: ReadoutType = field(default=ReadoutType.WEDGE_MODULE, init=False)
    CellEta: List[float] = field(default_factory=list)
    CellDeltaEta: List[float] = field(default_factory=list)
    BoxRMin: List[float] = field(default_factory=list)
    BoxRMax: List[float] = field(default_factory=list)
    BoxZMin: List[float] = field(default_factory=list)
    BoxZMax: List[float] = field(default_factory=list)
    BoxCell: List[int] = field(default_factory=list)
    RadiusModules: int = 32


@dataclass
class TubeElectrodeReadout(CellReadout):
    """Tubular electrode array grouped into tiles (e.g. ATLAS FCal)."""

    Type: ReadoutType = field(default=ReadoutType.TUBE_ELECTRODE, init=False)
    Module: int = 0
    Side: int = 1
    GapVolume: str = ""
    CopyEtaIndex: List[int] = field(default_factory=list)
    CopyPhiIndex: List[int] = field(default_factory=list)
    CopyEta: List[float] = field(default_factory=list)
    CopyPhi: List[float] = field(default_factory=list)
    CopyDeltaEta: List[float] = field(default_factory=list)
    CopyDeltaPhi: List[float] = field(default_factory=list)
    CopyI: List[int] = field(default_factory=list)
    CopyJ: List[int] = field(default_factory=list)
    X: List[float] = field(default_factory=list)
    Y: List[float] = field(default_factory=list)
```

*(Note que `TileBin`/`TileEta`/`TilePhi`/`TileDeltaEta`/`TileDeltaPhi` deixam até de ser necessários em `TubeElectrodeReadout` — porque o próprio `LArFCalElectrodeTool` já constrói `m_fcalTileCentre` e `m_fcalTileWidth` em C++ e agora também cria os `CaloDetDescriptor` via `forEachCell()`!)*

---

## 4. Camada 2 — Contrato Fixo nos Produtores de Geometria

| Componente | Atributos fixos garantidos (sem `getattr`) |
| :--- | :--- |
| **`Sampling`** | `Name`, `CollectionKey`, `Sampling`, `Detector`, `BunchIdStart`, `BunchIdEnd`, `Noise`, `name()`, `volume()`, `sensitive()` |
| **`Volume` (`Sampling.volume()`)** | `RMin`, `RMax`, `ZMin`, `ZMax`, `Z` |
| **`Sensitive` (`Sampling.sensitive()`)** | `Segment`, `BirksLArK`, `EtaBins`, `PhiBins`, `PhiShift`, **`Readout: CellReadout`** |

### 4.1. GALTIC (`kernel/GeoKernel/python/Layer.py`)
```python
class CaloSamplingLayer(Logger):
    def __init__(self, ..., Readout: Optional[CellReadout] = None) -> None:
        ...
        self._readout: Optional[CellReadout] = Readout

    @property
    def Readout(self) -> CellReadout:
        if self._readout is not None:
            return self._readout
        return GridReadout(
            EtaBins=self.EtaBins,
            PhiBins=self.PhiBins,
            PhiShift=self.PhiShift,
            Segment=self.Segment,
        )
```

### 4.2. ATLAS v1 (`SensitiveDetector`, `TILE.py`, `ECAL.py`, `EMEC.py`, `HEC.py`, `FCAL.py`)
- **`SensitiveDetector.__init__`**: inicializa `self.PhiShift = 0.0`, `self.BirksLArK = 0.05832` e `self.Readout = GridReadout(EtaBins=self.EtaBins, PhiBins=self.PhiBins, Segment=self.Segment)`. `atlasLArPhiShift(sv, shift)` sincroniza `sv.Readout.PhiShift` e `sv.Readout.PhiBins`.
- **`TILE.py`**: atribui `sv.Readout = BoxRZReadout(...)` em vez de `sv.Cells = {...}`.
- **`ECAL.py`**: atribui `sv.Readout = AccordionReadout(...)` em vez de `sv.Cells = {...}`.
- **`EMEC.py`**: atribui `sv.Readout = WheelCompartmentReadout(...)` em vez de `sv.Cells = {...}`.
- **`HEC.py`**: atribui `sv.Readout = WedgeModuleReadout(...)` em vez de `sv.Cells = {...}`.
- **`FCAL.py` (`AtlasFcalModule`)**: expõe `@property def Readout(self) -> TubeElectrodeReadout` (e deixa de ser caso especial `Module`/`Tiles`).

---

## 5. Camada 3 — `ICaloCellIdentifierTool` Unificada (C++)

### 5.1. Interface Base (`ICaloCellIdentifierTool.h`)

A base concentra **tudo o que é comum às 6 tools** (`Sampling`, `Segment`, `Detector`, `ZMin`, `ZMax`, `Z`, `RMin`, `RMax`, `ActiveEnergyOnly`, `BcDuration`, `BcidStart`, `BcidEnd`, `EtaBins`, `PhiBins`, `m_nEtaBins`, `m_nPhiBins`, `initialize()`, `hash(bin)`, `find()`, `findPhi()` e os getters de binning/BC).

Além disso, recebe a struct leve `CellSpec` e o método virtual puro `forEachCell(...)`. **Ambas as sobrecargas de `allocate(...)` — para `xAOD::CaloHitCollection*` e `xAOD::CaloDetDescriptorCollection*` — ficam na base com o mesmo nome**, e o compilador C++ escolhe automaticamente a versão certa pelo tipo da coleção passada:

```cpp
// reconstruction/calorimeter/CaloHitBuilder/CaloHitBuilder/ICaloCellIdentifierTool.h
#ifndef ICaloCellIdentifierTool_h
#define ICaloCellIdentifierTool_h

#include "GaugiKernel/Tool.h"
#include "CaloHitBuilder/CaloHitTypes.h"
#include "CaloHit/CaloHit.h"
#include "CaloHit/CaloHitCollection.h"
#include "CaloCell/CaloDetDescriptor.h"
#include "CaloCell/CaloDetDescriptorCollection.h"
#include <algorithm>
#include <cmath>
#include <functional>
#include <vector>

class G4Step;

struct CellSpec {
  float eta = 0.0f;
  float phi = 0.0f;
  float deta = 0.0f;
  float dphi = 0.0f;
  float z = 0.0f;
  unsigned long int hash = 0;
  CaloSampling sampling = CaloSampling::PSB;
  Detector detector = Detector::TTEM;
  float bcDuration = 25.0f;
  int bcidStart = -7;
  int bcidEnd = 7;
  bool dualReadout = false;
};

class ICaloCellIdentifierTool : public Gaugi::Tool {
public:
  ICaloCellIdentifierTool(std::string name = "ICaloCellIdentifierTool")
      : IMsgService(name), Tool() {
    declareProperty("Sampling",         m_sampling         = 0);
    declareProperty("Segment",          m_segment          = 0);
    declareProperty("Detector",         m_detector         = 0);
    declareProperty("ZMin",             m_zMin             = 0.0f);
    declareProperty("ZMax",             m_zMax             = 0.0f);
    declareProperty("Z",                m_z                = 0.0f);
    declareProperty("RMin",             m_rMin             = 0.0f);
    declareProperty("RMax",             m_rMax             = 0.0f);
    declareProperty("ActiveEnergyOnly", m_activeEnergyOnly = false);
    declareProperty("BcDuration",       m_bc_duration      = 25.0f);
    declareProperty("BcidStart",        m_bcid_start       = -7);
    declareProperty("BcidEnd",          m_bcid_end         = 7);
    declareProperty("EtaBins",          m_etaBins);
    declareProperty("PhiBins",          m_phiBins);
  }
  virtual ~ICaloCellIdentifierTool() = default;

  virtual StatusCode initialize() override {
    m_nEtaBins = m_etaBins.size() > 1 ? m_etaBins.size() - 1 : 0;
    m_nPhiBins = m_phiBins.size() > 1 ? m_phiBins.size() - 1 : 0;
    return StatusCode::SUCCESS;
  }
  virtual StatusCode finalize() override { return StatusCode::SUCCESS; }
  virtual StatusCode execute(SG::EventContext &, Gaugi::EDM *) const override {
    return StatusCode::SUCCESS;
  }

  /// Enumera todas as células da camada em ordem determinística.
  /// Fonte única da verdade para CaloHitMaker (simu) e CaloCellMaker (digit).
  virtual bool forEachCell(const std::function<bool(const CellSpec &)> &fn) const = 0;

  /// Usado pelo CaloHitMaker (simu_trf.py): pré-aloca xAOD::CaloHit para cada célula.
  virtual StatusCode allocate(SG::EventContext &, xAOD::CaloHitCollection *collection) const {
    if (!collection) return StatusCode::FAILURE;
    bool ok = forEachCell([&](const CellSpec &c) {
      auto *hit = new xAOD::CaloHit(
          c.eta, c.phi, c.deta, c.dphi, c.hash,
          c.sampling, c.detector, c.bcDuration, c.bcidStart, c.bcidEnd);
      if (c.dualReadout) hit->setDualReadout(true);
      if (!collection->insert(hit->hash(), hit)) {
        MSG_FATAL("Duplicate hit hash (" << hit->hash() << ") in collection.");
        delete hit;
        return false;
      }
      return true;
    });
    return ok ? StatusCode::SUCCESS : StatusCode::FAILURE;
  }

  /// Usado pelo CaloCellMaker (digit_trf.py): pré-aloca xAOD::CaloDetDescriptor para cada célula.
  /// Sobrecarga com o mesmo nome `allocate`, resolvida em tempo de compilação pelo tipo do ponteiro.
  virtual StatusCode allocate(
      SG::EventContext &,
      xAOD::CaloDetDescriptorCollection *collection) const {
    if (!collection) return StatusCode::FAILURE;
    bool ok = forEachCell([&](const CellSpec &c) {
      auto *desc = new xAOD::CaloDetDescriptor(
          c.eta, c.phi, c.deta, c.dphi, c.hash, c.z,
          c.sampling, c.detector, c.bcDuration, c.bcidStart, c.bcidEnd, false);
      if (!collection->insert(desc->hash(), desc)) {
        MSG_FATAL("Duplicate descriptor hash (" << desc->hash() << ") in collection.");
        delete desc;
        return false;
      }
      return true;
    });
    return ok ? StatusCode::SUCCESS : StatusCode::FAILURE;
  }

  /// Usado somente pelo CaloHitMaker durante o transporte Geant4.
  virtual CellIdentification identify(const G4Step *step) const = 0;

  /// Fórmula única de hash(bin) compartilhada por todo o framework.
  unsigned long int hash(unsigned bin) const {
    if (m_zMin > 0) {
      return ((m_sampling + 1 * 17) * 1e7 + m_segment * 1e6 + bin);
    } else if (m_zMax < 0) {
      return ((m_sampling + 2 * 17) * 1e7 + m_segment * 1e6 + bin);
    } else {
      return ((m_sampling + 0 * 17) * 1e7 + m_segment * 1e6 + bin);
    }
  }

  /// Getters comuns para booking de histogramas no CaloCellMaker.
  const std::vector<float> &etaBins() const { return m_etaBins; }
  const std::vector<float> &phiBins() const { return m_phiBins; }
  int bcidStart() const { return m_bcid_start; }
  int bcidEnd() const { return m_bcid_end; }
  float bcDuration() const { return m_bc_duration; }

protected:
  int find(const std::vector<float> &vec, float value) const {
    auto it = std::adjacent_find(vec.begin(), vec.end(), [=](float left, float right) {
      return left < value && value <= right;
    });
    return (it == vec.end()) ? -1 : static_cast<int>(it - vec.begin());
  }

  int findPhi(float phi) const {
    int bin = find(m_phiBins, phi);
    if (bin < 0) bin = find(m_phiBins, phi + 2.0f * static_cast<float>(M_PI));
    if (bin < 0) bin = find(m_phiBins, phi - 2.0f * static_cast<float>(M_PI));
    return bin;
  }

  std::vector<float> m_etaBins;
  std::vector<float> m_phiBins;
  unsigned int m_nEtaBins = 0;
  unsigned int m_nPhiBins = 0;
  int   m_sampling         = 0;
  int   m_segment          = 0;
  int   m_detector         = 0;
  float m_zMin             = 0.0f;
  float m_zMax             = 0.0f;
  float m_z                = 0.0f;
  float m_rMin             = 0.0f;
  float m_rMax             = 0.0f;
  bool  m_activeEnergyOnly = false;
  float m_bc_duration      = 25.0f;
  int   m_bcid_start       = -7;
  int   m_bcid_end         = 7;
};

#endif
```

---

### 5.2. Como Ficam as Tools Concretas (Exemplos)

Como todas as propriedades comuns, `initialize()`, `hash()`, `find()`, `findPhi()` e os getters vivem na base `ICaloCellIdentifierTool`, cada uma das 6 subclasses (`CaloGridCellTool`, `TileBoxCellTool`, `LArAccordionTool`, `LArEmecCompartmentTool`, `LArHecModuleTool`, `LArFCalElectrodeTool`) elimina ~40–50 linhas de boilerplate e declara **apenas** suas propriedades específicas + `forEachCell(...)` + `identify(...)`:

#### Exemplo A — `CaloGridCellTool` (`tools/calorimeter/CaloHitTools/src/CaloGridCellTool.{h,cxx}`)
```cpp
// CaloGridCellTool.h (~15 linhas, zero atributos privados próprios)
class CaloGridCellTool : public ICaloCellIdentifierTool {
public:
  CaloGridCellTool(std::string name = "CaloGridCellTool")
      : IMsgService(name), ICaloCellIdentifierTool(name) {}
  virtual ~CaloGridCellTool() = default;

  virtual bool forEachCell(const std::function<bool(const CellSpec &)> &fn) const override;
  virtual CellIdentification identify(const G4Step *step) const override;
};
```
```cpp
bool CaloGridCellTool::forEachCell(const std::function<bool(const CellSpec &)> &fn) const {
  if (m_etaBins.size() < 2 || m_phiBins.size() < 2) return true;

  const float deltaEta = std::abs(m_etaBins[1] - m_etaBins[0]);
  const float deltaPhi = std::abs(m_phiBins[1] - m_phiBins[0]);

  for (unsigned etaBin = 0; etaBin < m_nEtaBins; ++etaBin) {
    for (unsigned phiBin = 0; phiBin < m_nPhiBins; ++phiBin) {
      const unsigned bin = m_nPhiBins * etaBin + phiBin;
      CellSpec spec{
          m_etaBins[etaBin] + deltaEta / 2.0f,
          m_phiBins[phiBin] + deltaPhi / 2.0f,
          deltaEta,
          deltaPhi,
          m_z,
          hash(bin),
          (CaloSampling)m_sampling,
          (Detector)m_detector,
          m_bc_duration,
          m_bcid_start,
          m_bcid_end,
          false,
      };
      if (!fn(spec)) return false;
    }
  }
  return true;
}
```

#### Exemplo B — `TileBoxCellTool` (`tools/calorimeter/AtlasCaloHitTools/src/TileBoxCellTool.cxx`)
Note o ganho extra: até o filtro `tileNPmt(cell, phiBin) == 0` (células substituídas D4→D5 / módulos especiais) passa a ser respeitado automaticamente também no `CaloCellMaker`!
```cpp
bool TileBoxCellTool::forEachCell(const std::function<bool(const CellSpec &)> &fn) const {
  if (m_phiBins.size() < 2 || m_cellEta.empty()) return true;

  const float deltaPhi = std::abs(m_phiBins[1] - m_phiBins[0]);

  for (unsigned cell = 0; cell < m_cellEta.size(); ++cell) {
    for (unsigned phiBin = 0; phiBin < m_nPhiBins; ++phiBin) {
      if (!m_replaceCollectionKey.empty() && tileNPmt(cell, phiBin) == 0) continue;
      const unsigned bin = m_nPhiBins * cell + phiBin;
      CellSpec spec{
          m_cellEta[cell],
          m_phiBins[phiBin] + deltaPhi / 2.0f,
          m_cellDeltaEta[cell],
          deltaPhi,
          m_z,
          hash(bin),
          (CaloSampling)m_sampling,
          (Detector)m_detector,
          m_bc_duration,
          m_bcid_start,
          m_bcid_end,
          m_tileDualReadout > 0,
      };
      if (!fn(spec)) return false;
    }
  }
  return true;
}
```

#### Exemplo C — `LArFCalElectrodeTool` (`tools/calorimeter/AtlasCaloHitTools/src/LArFCalElectrodeTool.cxx`)
```cpp
bool LArFCalElectrodeTool::forEachCell(const std::function<bool(const CellSpec &)> &fn) const {
  for (const auto &c : m_fcalTileCentre) {
    auto itW = m_fcalTileWidth.find(c.first);
    if (itW == m_fcalTileWidth.end()) continue;
    const auto &w = itW->second;
    const unsigned bin = 16 * c.first.first + c.first.second;
    CellSpec spec{
        c.second.first,
        c.second.second,
        w.first,
        w.second,
        m_z,
        hash(bin),
        (CaloSampling)m_sampling,
        (Detector)m_detector,
        m_bc_duration,
        m_bcid_start,
        m_bcid_end,
        false,
    };
    if (!fn(spec)) return false;
  }
  return true;
}
```
*(Em `LArAccordionTool`, `LArEmecCompartmentTool` e `LArHecModuleTool`, o padrão é idêntico ao de `TileBoxCellTool`, sem o `tileNPmt`/`dualReadout`.)*

---

## 6. Camada 4 — `CaloCellMaker` como Orquestrador Puro (C++)

### 6.1. `CaloCellMaker.h` (Antes vs Depois)

**Removidos do `CaloCellMaker.h`:**
- `m_sampling`, `m_segment`, `m_detector`, `m_bcid_start`, `m_bcid_end`, `m_bc_nsamples`, `m_bc_duration`
- `m_etaBins`, `m_phiBins`, `m_zMin`, `m_zMax`, `m_z`, `m_nEtaBins`, `m_nPhiBins`
- `m_cellEta`, `m_cellDeltaEta`, `m_cellBin`, `m_cellPhi`, `m_cellDeltaPhi`
- `find(...)` e `hash(...)`

**Como fica o `CaloCellMaker.h`:**
```cpp
#include "GaugiKernel/Tool.h"
#include "GaugiKernel/Algorithm.h"
#include "GaugiKernel/DataHandle.h"
#include "CaloHitBuilder/ICaloCellIdentifierTool.h"

class CaloCellMaker : public Gaugi::Algorithm {
public:
  CaloCellMaker(std::string name);
  virtual ~CaloCellMaker() = default;

  virtual StatusCode initialize() override;
  virtual StatusCode bookHistograms(SG::EventContext &ctx) const override;
  virtual StatusCode execute(SG::EventContext &ctx, const G4Step *step) const override;
  virtual StatusCode execute(SG::EventContext &ctx, int evt) const override;
  virtual StatusCode pre_execute(SG::EventContext &ctx) const override;
  virtual StatusCode post_execute(SG::EventContext &ctx) const override;
  virtual StatusCode fillHistograms(SG::EventContext &ctx) const override;
  virtual StatusCode finalize() override;

  void addTool(Gaugi::Tool *tool) { m_toolHandles.push_back(tool); }
  void push_back(Gaugi::Tool *tool) { m_toolHandles.push_back(tool); }
  void setPulseGenerator(Gaugi::Tool *tool) { m_pulseGenerator = tool; }

private:
  std::string m_collectionKey;
  std::string m_hitsKey;
  std::string m_histPath;
  bool m_detailedHistograms;

  ICaloCellIdentifierTool *m_cellIdentifier;
  Gaugi::Tool *m_pulseGenerator;
  std::vector<Gaugi::Tool *> m_toolHandles;
};
```

### 6.2. `CaloCellMaker.cxx` (`constructor`, `initialize`, `bookHistograms`, `pre_execute`, `finalize`)

```cpp
CaloCellMaker::CaloCellMaker(std::string name)
    : IMsgService(name),
      Algorithm(),
      m_collectionKey("Cells"),
      m_hitsKey("Hits"),
      m_histPath("/CaloCellMaker"),
      m_detailedHistograms(false),
      m_cellIdentifier(nullptr),
      m_pulseGenerator(nullptr) {
  declareProperty("InputHitsKey",        m_hitsKey            = "Hits");
  declareProperty("OutputCollectionKey", m_collectionKey      = "Cells");
  declareProperty("OutputLevel",         m_outputLevel        = 1);
  declareProperty("DetailedHistograms",  m_detailedHistograms = false);
  declareProperty("HistogramPath",       m_histPath           = "/CaloCellMaker");
  declareProperty("CellIdentifier",      m_cellIdentifier     = nullptr);
  declareProperty("PulseGenerator",      m_pulseGenerator     = nullptr);
  declareProperty("Tools",               m_toolHandles);
}

StatusCode CaloCellMaker::initialize() {
  CHECK_INIT();
  setMsgLevel((MSG::Level)m_outputLevel);

  if (!m_cellIdentifier) {
    MSG_FATAL("CellIdentifier tool must be configured on CaloCellMaker.");
    return StatusCode::FAILURE;
  }
  if (m_cellIdentifier->initialize().isFailure()) {
    MSG_FATAL("Failed to initialize CellIdentifier tool: " << m_cellIdentifier->name());
    return StatusCode::FAILURE;
  }
  if (m_pulseGenerator && m_pulseGenerator->initialize().isFailure()) {
    MSG_FATAL("Failed to initialize PulseGenerator tool.");
    return StatusCode::FAILURE;
  }
  for (auto *tool : m_toolHandles) {
    if (tool && tool->initialize().isFailure()) {
      MSG_FATAL("Failed to initialize tool: " << tool->name());
      return StatusCode::FAILURE;
    }
  }
  return StatusCode::SUCCESS;
}

StatusCode CaloCellMaker::bookHistograms(SG::EventContext &ctx) const {
  auto store = ctx.getStoreGateSvc();
  store->mkdir(m_histPath);

  const auto &etaBins = m_cellIdentifier->etaBins();
  const auto &phiBins = m_cellIdentifier->phiBins();
  const unsigned int nEta = etaBins.size() > 1 ? etaBins.size() - 1 : 0;
  const unsigned int nPhi = phiBins.size() > 1 ? phiBins.size() - 1 : 0;

  if (nEta > 0 && nPhi > 0) {
    store->add(new TH2F("cells_e", "Estimated Cells Energy; #eta; #phi; Energy [MeV]",
                        nEta, etaBins.data(), nPhi, phiBins.data()));
    store->add(new TH2F("cells_edep", "Truth Cells Energy; #eta; #phi; Energy [MeV]",
                        nEta, etaBins.data(), nPhi, phiBins.data()));
  }
  store->add(new TH1F("res_cells", "(E_{estimated}-E_{dep}); res_{E} [MeV]; Count",
                      100, -2 * GeV, 2 * GeV));

  if (m_detailedHistograms) {
    const int bcStart = m_cellIdentifier->bcidStart();
    const int bcEnd = m_cellIdentifier->bcidEnd();
    const float bcDur = m_cellIdentifier->bcDuration();
    const int nbunchs = bcEnd - bcStart + 1;
    store->add(new TH1F("timesteps", "Step time per bunch; time[ns]; Count",
                        nbunchs * 50, (bcStart - 0.5f) * bcDur, (bcEnd + 0.5f) * bcDur));
    store->add(new TH1F("main_event_timesteps", "Step time main event; time[ns]; Count",
                        50, -0.5f * bcDur, 0.5f * bcDur));
    store->add(new TH2F("timesteps_per_energy", "Step time per bunch; time [ns]; Energy [MeV];",
                        nbunchs, (bcStart - 0.5f) * bcDur, (bcEnd + 0.5f) * bcDur, 100, 0, 30));
  }
  return StatusCode::SUCCESS;
}

StatusCode CaloCellMaker::pre_execute(EventContext &ctx) const {
  SG::WriteHandle<xAOD::CaloDetDescriptorCollection> collection(m_collectionKey, ctx);
  collection.record(std::make_unique<xAOD::CaloDetDescriptorCollection>());
  return m_cellIdentifier->allocate(ctx, collection.ptr());
}
```

### 6.3. Build (`reconstruction/calorimeter/CaloCellBuilder/CMakeLists.txt`)
Apenas 1 linha nova de include (sem dependência circular, pois `CaloHitBuilder` não depende de `CaloCellBuilder`):
```cmake
include_directories(${CMAKE_SOURCE_DIR}/reconstruction/calorimeter/CaloHitBuilder)
```

---

## 7. Camada 5 — Fábrica Única em Python (`CaloHitTools` + `CaloHitMaker.py` + `CaloCellMaker.py`)

### 7.1. Fábrica Compartilhada de `CellIdentifier` em `tools/calorimeter/CaloHitTools/python/CaloCellIdentifierCfg.py`

Para evitar qualquer acoplamento horizontal entre `CaloCellBuilder` e `CaloHitBuilder` em Python, a fábrica única `build_cell_identifier_tool()` fica na camada `tools/` (`tools/calorimeter/CaloHitTools/python/CaloCellIdentifierCfg.py`, reexportada em `CaloHitTools/__init__.py`), que já fica abaixo de ambos os builders:

```python
# tools/calorimeter/CaloHitTools/python/CaloCellIdentifierCfg.py
def build_cell_identifier_tool(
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
    readout = Sampling.sensitive().Readout

    builders = {
        ReadoutType.GRID:              _make_grid_cell_tool,
        ReadoutType.BOX_RZ:            _make_tile_box_tool,
        ReadoutType.ACCORDION:         _make_accordion_tool,
        ReadoutType.WHEEL_COMPARTMENT: _make_emec_compartment_tool,
        ReadoutType.WEDGE_MODULE:      _make_hec_module_tool,
        ReadoutType.TUBE_ELECTRODE:    _make_fcal_electrode_tool,
    }
    return builders[readout.Type](Name, Sampling, volume, readout, OutputLevel)
```

Exemplo de dois builders internos (100% tipados, zero `getattr`, zero `dict.get`):

```python
def _make_grid_cell_tool(
    Name: str,
    Sampling: Any,
    volume: Any,
    readout: GridReadout,
    OutputLevel: int,
) -> Configurable:
    return CaloGridCellToolCfg(
        f"{Name}_GridCellTool",
        EtaBins=readout.EtaBins,
        PhiBins=readout.PhiBins,
        Sampling=int(Sampling.Sampling),
        Segment=int(readout.Segment),
        Detector=int(Sampling.Detector),
        ZMin=float(volume.ZMin),
        ZMax=float(volume.ZMax),
        Z=float(volume.Z),
        RMin=float(volume.RMin),
        RMax=float(volume.RMax),
        ActiveEnergyOnly=bool(CaloHitFlags.ActiveEnergyOnly),
        BcDuration=25.0,
        BcidStart=int(Sampling.BunchIdStart),
        BcidEnd=int(Sampling.BunchIdEnd),
        OutputLevel=OutputLevel,
    )


def _make_tile_box_tool(
    Name: str,
    Sampling: Any,
    volume: Any,
    readout: BoxRZReadout,
    OutputLevel: int,
) -> Configurable:
    atlas_id = readout.AtlasId or AtlasReadoutId()
    return TileBoxCellToolCfg(
        f"{Name}_TileBoxCellTool",
        Sampling=int(Sampling.Sampling),
        Segment=int(readout.Segment),
        Detector=int(Sampling.Detector),
        ZMin=float(volume.ZMin),
        ZMax=float(volume.ZMax),
        Z=float(volume.Z),
        RMin=float(volume.RMin),
        RMax=float(volume.RMax),
        BcDuration=25.0,
        BcidStart=int(Sampling.BunchIdStart),
        BcidEnd=int(Sampling.BunchIdEnd),
        EtaBins=readout.EtaBins,
        PhiBins=readout.PhiBins,
        CellEta=readout.CellEta,
        CellDeltaEta=readout.CellDeltaEta,
        CellBoxRMin=readout.BoxRMin,
        CellBoxRMax=readout.BoxRMax,
        CellBoxZMin=readout.BoxZMin,
        CellBoxZMax=readout.BoxZMax,
        CellBoxIndex=readout.BoxCell,
        CellNPmt=readout.NPmt,
        SpecialModule=readout.SpecialModule,
        SpecialNPmt=readout.SpecialNPmt,
        ReplaceSection=readout.ReplaceSection,
        ReplaceTower=readout.ReplaceTower,
        ReplaceSampling=readout.ReplaceSampling,
        ReplaceRCentre=readout.ReplaceRCentre,
        ReplaceZCentre=readout.ReplaceZCentre,
        ReplaceCollectionKey=readout.ReplaceCollectionKey,
        ReplaceHashBase=readout.ReplaceHashBase,
        CellAtlasSection=atlas_id.Section,
        CellAtlasTower=atlas_id.Tower,
        CellAtlasSampling=atlas_id.TileSampling,
        CellRCentre=readout.RCentre,
        CellZCentre=readout.ZCentre,
        OutputLevel=OutputLevel,
    )
```

### 7.2. `CaloHitMaker.py` (`CaloHitMakerCfg` e `AtlasCaloHitMakerCfg`)

```python
def CaloHitMakerCfg(
    Name: str,
    Sampling: Any,
    OutputCollectionKey: str = "Hits",
    HistogramPath: str = "Expert",
    OutputLevel: int = LoggingLevel.toC("INFO"),
    DetailedHistograms: bool = False,
    SamplingNoiseStd: float = 0.0,
) -> Configurable:
    volume = Sampling.volume()
    sensitive = Sampling.sensitive()

    maker = Configurable(
        ROOT.CaloHitMaker,
        Name,
        OutputCollectionKey=OutputCollectionKey,
        HistogramPath=HistogramPath,
        OutputLevel=OutputLevel,
        DetailedHistograms=DetailedHistograms,
        SamplingNoiseStd=SamplingNoiseStd,
        ActiveEnergyOnly=bool(CaloHitFlags.ActiveEnergyOnly),
        RMin=float(volume.RMin),
        RMax=float(volume.RMax),
        ZMin=float(volume.ZMin),
        ZMax=float(volume.ZMax),
    )

    maker.CellIdentifier = build_cell_identifier_tool(Name, Sampling, OutputLevel)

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
    validate_atlas_hit_flags()

    volume = Sampling.volume()
    sensitive = Sampling.sensitive()
    readout = sensitive.Readout

    maker = Configurable(
        ROOT.CaloHitMaker,
        Name,
        OutputCollectionKey=OutputCollectionKey,
        HistogramPath=HistogramPath,
        OutputLevel=OutputLevel,
        DetailedHistograms=DetailedHistograms,
        SamplingNoiseStd=SamplingNoiseStd,
        ActiveEnergyOnly=bool(CaloHitFlags.ActiveEnergyOnly),
        RMin=float(volume.RMin),
        RMax=float(volume.RMax),
        ZMin=float(volume.ZMin),
        ZMax=float(volume.ZMax),
    )

    # 1. CellIdentifier (mesma fábrica usada pelo CaloCellMaker!)
    maker.CellIdentifier = build_cell_identifier_tool(Name, Sampling, OutputLevel)

    # 2. Birks' Law (uniforme)
    if CaloHitFlags.DoBirksLaw:
        maker.EnergyModifiers += CaloBirksLawToolCfg(
            f"{Name}_BirksLawTool",
            BirksLArK=float(sensitive.BirksLArK),
            OutputLevel=OutputLevel,
        )

    # 3. Tools de resposta física específicas por ReadoutType (Tile dual readout/PMT, EMEC charge)
    if isinstance(readout, BoxRZReadout):
        if CaloHitFlags.DoTileDualReadout:
            maker.EnergyModifiers += TileDualReadoutSplitToolCfg(
                f"{Name}_TileDualReadoutSplitTool",
                Sampling=int(Sampling.Sampling),
                PhiBins=readout.PhiBins,
                UShapePart=readout.UShapePart,
                UShapeLayer=readout.UShapeLayer,
                OutputLevel=OutputLevel,
            )
        maker.TimeCorrection = TilePmtPropagationTimeToolCfg(
            f"{Name}_TilePmtPropagationTimeTool",
            PhiBins=readout.PhiBins,
            CellRCentre=readout.RCentre,
            CellZCentre=readout.ZCentre,
            ReplaceRCentre=readout.ReplaceRCentre,
            ReplaceZCentre=readout.ReplaceZCentre,
            OutputLevel=OutputLevel,
        )
    elif isinstance(readout, WheelCompartmentReadout) and FreeRunningFlags.DoEmecChargeCollection:
        maker.EnergyModifiers += LArEmecChargeCollectionToolCfg(
            f"{Name}_LArEmecChargeCollectionTool",
            EmecCompartment=readout.EmecCompartment,
            EmecFocalShift=readout.EmecFocalShift,
            ZMin=float(volume.ZMin),
            ZMax=float(volume.ZMax),
            OutputLevel=OutputLevel,
        )

    # 4. TOF comum (exceto Tile/BOX_RZ que usa propagação nos PMTs)
    if CaloHitFlags.DoTofCorrection and readout.Type != ReadoutType.BOX_RZ:
        maker.TimeCorrection = CaloTofCorrectionToolCfg(
            f"{Name}_TofCorrectionTool",
            ApplyTof=True,
            OutputLevel=OutputLevel,
        )

    # 5. Recorders
    maker.HitRecorders += CaloStandardHitRecorderToolCfg(
        f"{Name}_StandardHitRecorderTool",
        OutputCollectionKey=OutputCollectionKey,
        NoiseStd=SamplingNoiseStd,
        OutputLevel=OutputLevel,
    )

    if FreeRunningFlags.Enable:
        _attach_free_running_recorder(maker, Name, readout, FreeRunningListKey, OutputLevel)

    return maker
```

### 7.3. `CaloCellMaker.py` — 20 linhas, 100% uniforme!

```python
from typing import Any
import ROOT

from GaugiKernel import Configurable, LoggingLevel
from CaloHitTools import build_cell_identifier_tool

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
    """Configures a CaloCellMaker reusing the exact same ICaloCellIdentifierTool as CaloHitMaker."""
    maker = Configurable(
        ROOT.CaloCellMaker,
        Name,
        InputHitsKey=InputHitsKey,
        OutputCollectionKey=OutputCollectionKey,
        OutputLevel=OutputLevel,
        DetailedHistograms=DetailedHistograms,
        HistogramPath=HistogramPath,
    )
    maker.CellIdentifier = build_cell_identifier_tool(Name, Sampling, OutputLevel)
    return maker


CaloCellMaker = CaloCellMakerCfg
```

---

## 8. Plano de Implementação & Checklist de Validação

### Pré-requisito — Alinhar Import do `GALTIC.DetectorConstruction`
- Corrigir o descasamento deixado na renomeação da classe Python de `GalticDetectorConstruction` → `DetectorConstruction` em `geometry/GALTIC/python/DetectorConstruction.py`, atualizando:
  - `geometry/GALTIC/python/__init__.py`
  - `kernel/GeoKernel/python/DetectorConstructionCfg.py`
  - `geometry/GALTIC/scripts/generate_galtic_geometry.py`
  - `geometry/GALTIC/tests/test_galtic_json.py`
  - `kernel/GeoKernel/tests/test_geo_kernel.py`

### Etapa 1 — `GeoKernel/Readout.py` e Produtores de Geometria
1. Criar `kernel/GeoKernel/python/Readout.py` e exportar os símbolos em `kernel/GeoKernel/python/__init__.py`.
2. Expor `.Readout` e contrato fixo em:
   - `kernel/GeoKernel/python/Layer.py` (`CaloSamplingLayer`, preservando `Readout` em `expand_segments()`)
   - `geometry/ATLAS/python/v2/Layer.py` (`CaloSamplingLayer`)
   - `geometry/ATLAS/python/v1/legacy/SensitiveDetector.py` (`SensitiveDetector` + `atlasLArPhiShift`)
   - `geometry/ATLAS/python/v1/detectors/{TILE,ECAL,EMEC,HEC,FCAL}.py`

### Etapa 2 — C++ `ICaloCellIdentifierTool` + 6 Tools + `CaloCellMaker`
1. Atualizar `reconstruction/calorimeter/CaloHitBuilder/CaloHitBuilder/ICaloCellIdentifierTool.h` centralizando as 14 propriedades comuns (`Sampling`, `Segment`, `Detector`, `ZMin`, `ZMax`, `Z`, `RMin`, `RMax`, `ActiveEnergyOnly`, `BcDuration`, `BcidStart`, `BcidEnd`, `EtaBins`, `PhiBins`), `initialize()`, `hash(bin)`, `find()`, `findPhi()`, os getters de binning/BC, `CellSpec`, `forEachCell()` e as duas sobrecargas de `allocate(...)` (`CaloHitCollection*` e `CaloDetDescriptorCollection*`).
2. Migrar as 6 tools (`CaloGridCellTool`, `TileBoxCellTool`, `LArAccordionTool`, `LArEmecCompartmentTool`, `LArHecModuleTool`, `LArFCalElectrodeTool`) removendo as propriedades/métodos duplicados e trocando `preExecute(...)` por `forEachCell(...)` (e chamar `ICaloCellIdentifierTool::initialize()` em `LArFCalElectrodeTool::initialize()`). Atualizar `CaloHitMaker.cxx` para chamar `m_cellIdentifier->allocate(ctx, collection.ptr())`.
3. Simplificar `reconstruction/calorimeter/CaloCellBuilder/src/CaloCellMaker.{h,cxx}` para delegar `pre_execute()` (via `m_cellIdentifier->allocate(...)`) e eixos de histogramas à `m_cellIdentifier`, e adicionar `include_directories(${CMAKE_SOURCE_DIR}/reconstruction/calorimeter/CaloHitBuilder)` no `CMakeLists.txt` de `CaloCellBuilder`.

### Etapa 3 — Python `CaloCellIdentifierCfg.py` + `CaloHitMaker.py` + `CaloCellMaker.py` + Testes
1. Criar `tools/calorimeter/CaloHitTools/python/CaloCellIdentifierCfg.py` com `build_cell_identifier_tool()` (reexportado em `CaloHitTools/__init__.py`) e atualizar `CaloGridCellToolCfg` e os `*ToolCfg` em `AtlasCaloHitTools.py` para aceitar `Z` (e `EtaBins`).
2. Refatorar `CaloHitMakerCfg` e `AtlasCaloHitMakerCfg` em `reconstruction/calorimeter/CaloHitBuilder/python/CaloHitMaker.py` para usar `from CaloHitTools import build_cell_identifier_tool`.
3. Simplificar `reconstruction/calorimeter/CaloCellBuilder/python/CaloCellMaker.py` para usar `from CaloHitTools import build_cell_identifier_tool` (zero dependência de `CaloHitBuilder` e resolvendo definitivamente o **Item #12** do `FIX.md`).
4. Atualizar `test_calohitmaker_cfg.py`, `test_universal_tools.py`, `test_atlas_flags_validation.py` e adicionar testes para `GeoKernel.Readout` e `CaloCellMakerCfg` (validando que `allocate(ctx, hitCollection)` e `allocate(ctx, descriptorCollection)` produzem exatamente o mesmo conjunto de hashes!).

### Validação no Container Singularity
```bash
# 1. Recompilar C++ e dicionários ROOT
singularity exec ../lorenzetti_latest.sif bash -c "cd build && cmake .. && make -j\$(nproc)"

# 2. Rodar testes unitários
singularity exec ../lorenzetti_latest.sif bash -c "
  source build/lzt_setup.sh
  python3 -m unittest -v \
    kernel/GeoKernel/tests/test_readout.py \
    kernel/GeoKernel/tests/test_geo_kernel.py \
    reconstruction/calorimeter/CaloHitBuilder/tests/test_calohitmaker_cfg.py \
    tools/calorimeter/CaloHitTools/tests/test_universal_tools.py \
    tools/calorimeter/AtlasCaloHitTools/tests/test_atlas_flags_validation.py
"

# 3. Cadeia end-to-end GALTIC v2 (verificar hits > 0, cells > 0 e zero warnings de hash ausente)
singularity exec ../lorenzetti_latest.sif bash -c "
  source build/lzt_setup.sh
  gen_zee.py --nov 5 -o /tmp/test_galtic_v2.EVT.root
  simu_trf.py -i /tmp/test_galtic_v2.EVT.root -o /tmp/test_galtic_v2.HIT.root --detector GALTIC --version 2 -nt 2
  digit_trf.py -i /tmp/test_galtic_v2.HIT.root -o /tmp/test_galtic_v2.ESD.root --detector GALTIC --version 2
"
```
