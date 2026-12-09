# Proposta de Arquitetura e Engenharia: Visualizador Interativo e Técnico de Calorímetros (Lorenzetti)

**Autor:** Equipe Lorenzetti / Antigravity  
**Data:** 27 de Novembro de 2026  
**Status:** Proposta de Refatoração Arquitetural e Especificação Técnica  
**Inspiração Estrutural:** Padrões de Design e Engenharia do Projeto `moda-hub` (LPS-COPPE / UFRJ - Petrobras)  
**Stack Tecnológica:** `Dash Python`, `FastAPI`, `Typer`, `Matplotlib`, `Plotly WebGL`, `ROOT / PyROOT / Uproot`, `Typing` / `Pydantic`

---

## 1. Visão Geral e Motivação

O projeto **Lorenzetti** evoluiu significativamente com a modernização do **GALTIC** e do **ATLAS v2**, consolidando uma modelagem paramétrica orientada a dados com segmentação fina em $\eta \times \phi$ e suporte a geometrias canônicas em JSON. Paralelamente, o framework de simulação e reconstrução gera arquivos ROOT de alta fidelidade contendo coleções de **`HIT`** (`CaloHitContainer`) e de **`ESD`** (`CaloCellContainer`).

Para viabilizar tanto a **validação técnica rigorosa da geometria** quanto a **inspeção física detalhada de chuveiros eletromagnéticos e hadrônicos (event display)**, propõe-se uma refatoração completa do visualizador baseada em **4 pilares fundamentais**:

1. **Pilar 1 — Visualização Técnica 2D em Matplotlib (Cortes $R-Z$ e $R-\phi$):**
   - Manutenção e refinamento do motor vetorial `VectorPdfExporter`.
   - Corte longitudinal ($R-Z$) e corte transversal ($R-\phi$) com fatiamento parametrizável em $Z$.
   - Delimitação visual opcional das células de readout (raios em $\eta$ e setores em $\phi$).
   - Cotas numéricas compactas nos vértices dos volumes (`[R, Z]` em mm/m) para detecção visual de gaps, desalinhamentos e overlaps.
   - Geração de figuras em **PDF 100% vetorial** (backend Matplotlib Agg), com tipografia de padrão de publicação científica e capacidade de zoom infinito.
   - **Sobreposição de Eventos:** Quando um evento estiver carregado, colorir os polígonos das células no corte 2D com base na energia depositada ($E_{\text{cell}}$), com colormap configurável e barra de cores calibrada em MeV/GeV.

2. **Pilar 2 — Visualização 3D Interativa do Detector (WebGL / Plotly):**
   - Renderização 3D volumétrica de todas as camadas de amostragem dos calorímetros (LAr EMB, EMEC, TileBar, TileExt, HEC, FCAL, Criostatos e Materiais Mortos).
   - Fatiamento espacial e angular dinâmico contínuo via controles deslizantes (*Slice Bars*):
     - Fatiamento em $Z$ ($Z_{min} \dots Z_{max}$)
     - Fatiamento em $R$ ($R_{min} \dots R_{max}$)
     - Fatiamento em $\phi$ ($\phi_{min} \dots \phi_{max}$, permitindo cunhas de $90^\circ$, semi-detector de $180^\circ$, etc.)
     - Fatiamento em $\eta$ ($\eta_{min} \dots \eta_{max}$)
   - Eixos tridimensionais e réguas graduadas com coordenadas dimensionais expressas em $R$ e $Z$.
   - **Display de Chuveiro 3D:** Renderização das células ativas como voxels/prismas volumétricos em 3D com intensidade de cor proporcional à energia depositada.

3. **Pilar 3 — Integração com Arquivos ROOT (HIT e ESD Event Display):**
   - Suporte unificado para abertura e leitura de arquivos `.HIT.root` (`xAOD::CaloHitContainer`, `CaloHit`) e `.ESD.root` (`xAOD::CaloCellContainer`, `CaloCell`).
   - Barra de navegação e controle de eventos no topo da aplicação:
     - Navegação: `⏮ Primeiro`, `◀ Anterior`, `[ Evento N / Total ]`, `Próximo ▶`, `Último ⏭`, salto direto por índice numérico.
     - Painel de métricas do evento: Run Number, Event Number, Energia Total Depositada ($\sum E$), Contagem de Células Ativas.
   - Motor de colorização e escala de energia:
     - Escala linear ($E_{min} \to E_{max}$) ou escala logarítmica ($\log_{10}(E/\text{MeV})$).
     - Paletas de cores científicas: `viridis`, `plasma`, `inferno`, `hot`, `coolwarm`, `cividis`.
     - Limiar de ruído configurável (*Threshold* $E_{\text{cut}}$) para filtrar flutuações e destacar o core do chuveiro.

4. **Pilar 4 — Arquitetura de Software Modular Inspirada no `moda-hub`:**
   - Adoção das melhores práticas de arquitetura de software estabelecidas pelo laboratório **LPS-COPPE / UFRJ** e **Petrobras** no ecossistema `moda-hub`:
     - Separação estrita de camadas em pacotes modulares: `core/`, `models/`, `api/`, `components/`, `callbacks/`, `cli.py` e `app.py`.
     - Desacoplamento completo entre a computação/física (`core/`) e a camada de renderização/web (`components/`, `callbacks/`).
     - Contratos de dados fortemente tipados com **Pydantic** e **Typing** (`typing.Annotated`, `typing.Literal`), com **eliminação total de `**kwargs` ambíguos**.
     - Testabilidade unitária isolada de cada módulo via `pytest`.

---

## 2. Diagrama de Arquitetura de Alto Nível

```mermaid
flowchart TD
    subgraph CLI ["Interface CLI (Typer) - cli.py"]
        CLI_Serve["visualizer_trf.py serve<br/>(--detector, --port, --event-file)"]
        CLI_Export["visualizer_trf.py export-pdf<br/>(--detector, --event-file, --event-idx, --view)"]
        CLI_Inspect["visualizer_trf.py inspect-event<br/>(--event-file, --event-idx)"]
    end

    subgraph CoreEngine ["Camada de Serviços do Núcleo (core/)"]
        GeoService["GeometryService<br/>- Cache de Geometria JSON<br/>- Hierarquia de Volumes"]
        EventService["EventDataService<br/>- ROOT HIT/ESD Reader<br/>- Event Indexer<br/>- Cell Energy Aggregator"]
        MeshService["MeshService<br/>- Malhas 3D Cilíndricas<br/>- Fatiamento Z/R/phi/eta<br/>- Voxels Energizados 3D"]
        VectorExporter["VectorExporter (Matplotlib)<br/>- Cortes Técnicos 2D (R-Z, R-phi)<br/>- Grade de Células & Cotas<br/>- Colormap de Energia<br/>- Stream PDF 100% Vetorial"]
    end

    subgraph DataModels ["Modelos e Contratos de Dados (models/)"]
        ModelGeo["models/geometry.py<br/>(VolumeInfo, ReadoutSegment)"]
        ModelEvent["models/event.py<br/>(EventSummary, CellEnergyMap)"]
        ModelCut["models/cut.py<br/>(TechnicalCutConfig, SliceConfig)"]
    end

    subgraph RestAPI ["Backend Assíncrono REST (api/) - FastAPI"]
        RouteGeo["routes_geometry.py<br/>/api/geometry/tree<br/>/api/geometry/volumes"]
        RouteEvent["routes_event.py<br/>/api/event/load<br/>/api/event/{idx}<br/>/api/event/cells"]
        RouteCut["routes_cut.py<br/>/api/cut/preview<br/>/api/cut/export-pdf"]
    end

    subgraph UIReactive ["Interface Web Reativa (Dash Python)"]
        CompNav["components/navbar.py<br/>- Seletor Detector / JSON<br/>- Seletor Arquivo ROOT<br/>- Botões de Exportação"]
        CompEventBar["components/event_navigator.py<br/>- Navegação Prev/Next<br/>- Threshold & Colormap"]
        CompSidebar["components/sidebar.py<br/>- Árvore de Volumes<br/>- Accordion de Slice Bars"]
        CompView2D["components/view_2d.py<br/>- Canvas Matplotlib Interativo<br/>- Cotas e Barras de Cores"]
        CompView3D["components/view_3d.py<br/>- Canvas 3D WebGL (Plotly)<br/>- Réguas Graduadas R-Z"]
    end

    subgraph Callbacks ["Camada de Reatividade (callbacks/)"]
        CB_Geo["geometry_callbacks.py"]
        CB_Slice["slice_callbacks.py"]
        CB_Event["event_callbacks.py"]
        CB_Export["export_callbacks.py"]
    end

    CLI_Serve --> CoreEngine
    CLI_Export --> VectorExporter
    CLI_Inspect --> EventService

    RestAPI --> CoreEngine
    RestAPI <--> DataModels
    CoreEngine <--> DataModels

    UIReactive <--> Callbacks
    Callbacks --> CoreEngine
```

---

## 3. Design e Layout da Interface (UI/UX)

A interface gráfica é organizada em um layout fluido de alto contraste, otimizado para operações analíticas e depuração:

```
┌────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ [Lorenzetti Visualizer]  Detector: [GALTIC ▼]  Geom JSON: [ Carregar... ]   ROOT File: [ Zee.HIT.root  ▼ ]  [PDF Vetorial ▼]│
├────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ EVENT DISPLAY: [⏮] [◀] Evento [ 42 ] / 1000 [▶] [⏭] | Run: 001 | Total E: 87.4 GeV | Cells: 342 | Escala: [Log ▼] | Limiar: [ 50 MeV ]│
├──────────────────────────┬─────────────────────────────────────────────────────────────────────────────────────────────┤
│ ▼ ÁRVORE DE VOLUMES      │  [ Vista 3D Interativa (WebGL) ]   [ Corte Técnico 2D (Matplotlib Vetorial) ]               │
│ ┌──────────────────────┐ │─────────────────────────────────────────────────────────────────────────────────────────────│
│ │ ☑ Calorímetro LAr    │ │                                                                                             │
│ │   ☑ EMB1 [Cor] [α=0.8│ │                                                                                             │
│ │   ☑ EMB2 [Cor] [α=0.8│ │                                                                                             │
│ │   ☑ EMB3 [Cor] [α=0.8│ │                                ÁREA CENTRAL DE VISUALIZAÇÃO                                 │
│ │   ☑ EMEC1 [Cor]      │ │                                                                                             │
│ │   ☑ EMEC2 [Cor]      │ │          [Aba 1: Renderização 3D com Malhas, Réguas R-Z e Células Coloridas]                │
│ │ ☑ Calorímetro Tile   │ │                                      -- OU --                                               │
│ │   ☑ TileBar0 [Cor]   │ │          [Aba 2: Corte 2D Paramétrico com Cotas nos Vértices e Colormap de Energia]        │
│ │   ☑ TileBar1 [Cor]   │ │                                                                                             │
│ │   ☑ TileExt1 [Cor]   │ │                                                                                             │
│ │ ☑ Materiais Mortos   │ │                                                                                             │
│ │   ☐ Solenoide        │ │                                                                                             │
│ │   ☐ Criostatos       │ │                                                                                             │
│ └──────────────────────┘ │                                                                                             │
├──────────────────────────┤                                                                                             │
│ ▼ CORTES ESPACIAIS       │                                                                                             │
│  Z Cut:   [──●──────●──] │                                                                                             │
│           -6.5 m    +6.5 │                                                                                             │
│  R Cut:   [●────────●──] │                                                                                             │
│           0.0 m    4.5 m │                                                                                             │
│  Phi Cut: [──●──────●──] │                                                                                             │
│           0°        270° │                                                                                             │
│  Eta Cut: [──●──────●──] │                                                                                             │
│           -3.2      +3.2 │                                                                                             │
│  [ 90° | 180° | 360° ]   │                                                                                             │
└──────────────────────────┴─────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Detalhamento dos 4 Pilares da Refatoração

### 4.1. Pilar 1: Visualização Técnica 2D em Matplotlib (Cortes R-Z e R-Phi)

O modo 2D preserva a precisão milimétrica necessária para a engenharia do detector:

1. **Corte Longitudinal $R-Z$:**
   - Renderização dos polígonos das camadas do calorímetro nos planos superior ($+R$) e inferior ($-R$, corte simétrico).
   - Traçado vetorial dos limites das células de leitura através de raios de pseudo-rapidez ($\eta$ constante) projetados a partir da origem do feixe $(0,0,0)$.
   - Anotações numéricas compactas nos vértices dos volumes (`[R, Z]` em mm ou m) com algoritmo inteligente anti-colisão de rótulos.
2. **Corte Transversal $R-\phi$:**
   - Seção transversal do detector em um plano $Z = Z_0$ escolhido interativamente pelo usuário.
   - Traçado dos anéis radiais e setores angulares em $\phi$ ($\Delta\phi = 0.0245, 0.098$, etc.).
3. **Pintura de Energia do Evento no Corte 2D:**
   - Para cada célula presente no plano de corte $(R-Z$ ou $R-\phi)$ que possua energia $E > E_{\text{cut}}$, seu polígono correspondente é preenchido com a cor mapeada da escala de energia.
   - Adição de barra de cores lateral (`matplotlib.colorbar.Colorbar`) indicando os níveis de energia em MeV ou GeV, com suporte a escala linear e logarítmica.
4. **Exportação Vetorial para PDF:**
   - Geração direta em memória (`io.BytesIO`) através do backend `Agg` do Matplotlib.
   - Totalmente vetorial (linhas em caminhos Bézier/poligonais, texto tipográfico com fontes escaláveis, zero pixels rasterizados).

---

### 4.2. Pilar 2: Visualização 3D Interativa do Detector (WebGL)

O modo 3D oferece compreensão espacial completa da topologia dos detectores e do formato tridimensional dos chuveiros de partículas:

1. **Geração Paramétrica de Malhas 3D (`MeshService`):**
   - Cada volume do calorímetro é modelado como um policone/cilindro oco parametrizado por $[R_{min}, R_{max}, Z_{min}, Z_{max}]$.
   - Construção dos vértices e faces triangulares com suporte a corte angular ($\phi_{min} \to \phi_{max}$) e espacial ($Z_{min} \to Z_{max}, R_{min} \to R_{max}$).
2. **Eixos Tridimensionais e Réguas Graduadas:**
   - Exibição de marcadores cilíndricos graduados para a linha de feixe (eixo $Z$, em mm/m) e eixos radiais ortogonais (eixos $X, Y, R$, em mm/m).
3. **Renderização de Chuveiro 3D com Cores de Energia:**
   - Células que registraram energia acima do corte são renderizadas no espaço 3D como sólidos discretos delimitados por $[R_1, R_2] \times [\phi_1, \phi_2] \times [Z_1, Z_2]$ calculados a partir de $[\eta, \phi, \text{sampling}]$.
   - A cor do sólido reflete a intensidade da energia depositada, permitindo girar, aproximar e inspecionar a penetração longitudinal e a dispersão transversal do chuveiro através das camadas de amostragem (ex.: Presampler $\to$ Strips EMB1 $\to$ Middle EMB2 $\to$ Back EMB3 $\to$ TileCal).

---

### 4.3. Pilar 3: Integração com Arquivos ROOT (HIT e ESD Event Display)

O motor de eventos lê diretamente os formatos nativos gerados pelo Lorenzetti e Athena:

1. **Suporte a Arquivos `.HIT.root`:**
   - Contém a árvore de eventos `CollectionTree` com o contêiner `CaloHitContainer` (chave padrão `Hits`).
   - Cada objeto `CaloHit` possui:
     - `sampling()`: Identificador da camada de amostragem (`PreSamplerB`, `EMB1`, `EMB2`, `EMB3`, `EMEC1`, `TileBar0`, `HEC0`, etc.).
     - `detector()`: Identificador do subdetector (`TTEM`, `TTHEC`, `FCAL`, `TILE`).
     - `eta()`, `phi()`, `deltaEta()`, `deltaPhi()`, `hash()`.
     - `edep(bc_id=0)`: Energia depositada na colisão principal em MeV.
   - O `EventDataService` agrega todos os hits associados à mesma célula geométrica $(sampling, \eta, \phi)$, somando $\sum E_{\text{hit}}$.
2. **Suporte a Arquivos `.ESD.root`:**
   - Contém o contêiner `CaloCellContainer` (chave padrão `Cells`).
   - Cada objeto `CaloCell` possui:
     - `e()`: Energia calibrada da célula em MeV.
     - `eta()`, `phi()`, `deltaEta()`, `deltaPhi()`.
     - `descriptor()`: Informações de geometria e amostragem associadas.
3. **Controle e Navegação de Eventos:**
   - Permite percorrer os eventos sequencialmente ou saltar diretamente para qualquer índice.
   - Fornece resumo estatístico instantâneo do evento (energia total, energia por camada de amostragem, número de células ativas).
4. **Filtragem por Limiar e Escala de Cores:**
   - Sliders de corte de ruído (Threshold): `E_min` configurável (ex.: $10$ MeV, $50$ MeV, $100$ MeV).
   - Modos de escala: Linear e Logarítmica ($\log_{10}(E / 1\text{ MeV})$).

---

### 4.4. Pilar 4: Arquitetura Modular e Padrões de Projeto Inspirados no `moda-hub`

Inspirado na arquitetura limpa do repositório `moda-hub` (desenvolvido no LPS-COPPE / UFRJ com a Petrobras), o projeto adota uma segregação estrita de responsabilidades:

```
kernel/GeoKernel/python/visualizer/
├── __init__.py                     # Ponto de exportação do pacote
├── cli.py                          # Ponto de entrada Typer CLI (subcomandos)
├── app.py                          # Factory da aplicação Dash + FastAPI ASGI server
├── config.py                       # Configurações globais tipadas (VisualizerSettings)
│
├── core/                           # SERVIÇOS DE NÚCLEO (Domain & Processing Services)
│   ├── __init__.py
│   ├── geometry_service.py         # Carga de JSON, árvore hierárquica, parsing de volumes
│   ├── event_service.py            # Leitura de ROOT (HIT/ESD), indexação, agregação de energia
│   ├── mesh_service.py             # Criação de malhas 3D cilíndricas, fatiamento e voxels
│   └── vector_exporter.py          # Renderizador Matplotlib 2D e exportação para PDF vetorial
│
├── models/                         # MODELOS DE DOMÍNIO E TIPAGEM (Pydantic / Dataclasses)
│   ├── __init__.py
│   ├── geometry_models.py          # VolumeInfo, ReadoutSegment, GeometryData
│   ├── event_models.py             # CaloHitData, CaloCellData, EventSummary, CellEnergyMap
│   └── cut_models.py               # TechnicalCutConfig, SliceConfig, ColorScaleConfig
│
├── api/                            # ROTAS DA API REST (FastAPI APIRouter)
│   ├── __init__.py
│   ├── routes_geometry.py          # GET /api/geometry/tree, /api/geometry/volumes
│   ├── routes_event.py             # POST /api/event/load, GET /api/event/{idx}/cells
│   └── routes_cut.py               # POST /api/cut/preview, POST /api/cut/export-pdf
│
├── components/                     # COMPONENTES VISUAIS REUTILIZÁVEIS (Dash Layouts)
│   ├── __init__.py
│   ├── navbar.py                   # Barra superior com seletores e botões de ação
│   ├── sidebar.py                  # Árvore de volumes e painel retrátil de cortes
│   ├── event_navigator.py          # Controles de navegação de eventos e limiares de energia
│   ├── view_2d.py                  # Aba do Corte Técnico 2D Matplotlib
│   └── view_3d.py                  # Aba da Visualização Interativa 3D WebGL
│
└── callbacks/                      # REATIVIDADE E CALLBACKS DESACOPLADOS (Dash Callbacks)
    ├── __init__.py
    ├── geometry_callbacks.py       # Reatividade da árvore de volumes (cores, visibilidade)
    ├── slice_callbacks.py          # Reatividade das slice bars (Z, R, phi, eta)
    ├── event_callbacks.py          # Reatividade de navegação de evento, colormaps e thresholds
    └── export_callbacks.py         # Reatividade do download de PDF vetorial
```

#### Diretrizes de Engenharia de Software Adotadas:
1. **Zero `**kwargs` em assinaturas de métodos públicos:** Toda função aceita argumentos explícitos ou objetos de configuração Pydantic tipados.
2. **Desacoplamento do Core:** As classes em `core/` não importam componentes do Dash nem dependem de contexto HTTP. Elas podem ser instanciadas e testadas puramente em scripts CLI ou baterias de testes unitários.
3. **Callbacks Isolados da Apresentação:** A pasta `components/` define estritamente a hierarquia visual (HTML, Dash Bootstrap Components), enquanto a pasta `callbacks/` registra as interações reativas, garantindo facilidade de manutenção e modularidade.

---

## 5. Especificação dos Modelos de Dados (`models/`)

### 5.1. Modelos Geométricos (`models/geometry_models.py`)

```python
from typing import List, Optional, Tuple
from pydantic import BaseModel, Field

class ReadoutSegment(BaseModel):
    eta_min: float
    eta_max: float
    delta_eta: float
    delta_phi: float
    r_center: float
    z_center: float

class VolumeGeometry(BaseModel):
    type: str = "Polycone"
    rmin: float = Field(..., ge=0.0, description="Raio interno em mm")
    rmax: float = Field(..., gt=0.0, description="Raio externo em mm")
    z_size: float = Field(..., gt=0.0, description="Comprimento longitudinal em mm")
    center: Tuple[float, float, float] = (0.0, 0.0, 0.0)

class VolumeInfo(BaseModel):
    name: str
    category: str  # "LAr", "Tile", "DeadMaterial", etc.
    geometry: VolumeGeometry
    readout_segments: Optional[List[ReadoutSegment]] = None
    default_color: str = "#6495ED"
    default_alpha: float = 0.7
```

### 5.2. Modelos de Eventos (`models/event_models.py`)

```python
from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field

class CellEnergyRecord(BaseModel):
    sampling: str
    eta: float
    phi: float
    delta_eta: float
    delta_phi: float
    energy: float = Field(..., description="Energia depositada em MeV")
    r_center: Optional[float] = None
    z_center: Optional[float] = None

class EventSummary(BaseModel):
    run_number: int
    event_number: int
    total_energy_gev: float
    num_active_cells: int
    file_type: Literal["HIT", "ESD"]
    file_path: str

class CellEnergyMap(BaseModel):
    event_idx: int
    summary: EventSummary
    cells: List[CellEnergyRecord]
```

### 5.3. Modelos de Corte e Visualização (`models/cut_models.py`)

```python
from typing import List, Literal, Optional, Tuple
from pydantic import BaseModel, Field

class TechnicalCutConfig(BaseModel):
    view: Literal["rz", "rphi"] = "rz"
    show_cells: bool = True
    show_dimension_labels: bool = True
    dimension_unit: Literal["mm", "m"] = "m"
    symmetric_r: bool = True
    z_slice_plane: float = 0.0  # Usado para corte R-Phi
    selected_layers: Optional[List[str]] = None
    figsize: Tuple[float, float] = (14.0, 8.0)
    dpi: int = 150
    # Configurações de Sobreposição de Evento
    overlay_event: bool = False
    energy_threshold_mev: float = 20.0
    color_scale: Literal["linear", "log"] = "log"
    colormap: str = "plasma"

class SliceConfig(BaseModel):
    z_min: float = -6500.0
    z_max: float = 6500.0
    r_min: float = 0.0
    r_max: float = 4500.0
    phi_min_deg: float = 0.0
    phi_max_deg: float = 360.0
    eta_min: float = -3.2
    eta_max: float = 3.2
```

---

## 6. Especificação dos Serviços de Núcleo (`core/`)

### 6.1. `EventDataService` (`core/event_service.py`)
- **Responsabilidade:** Conectar-se a arquivos ROOT (`HIT` e `ESD`) via PyROOT / Uproot.
- **Métodos Principais:**
  - `open_file(path: str) -> EventSummary`: Abre e indexa o arquivo ROOT, determinando se contém `CaloHitContainer` ou `CaloCellContainer`.
  - `get_event_count() -> int`: Retorna o número total de eventos disponíveis.
  - `read_event(event_idx: int, threshold_mev: float = 0.0) -> CellEnergyMap`: Extrai as células energizadas do evento especificado.

### 6.2. `VectorExporter` (`core/vector_exporter.py`)
- **Responsabilidade:** Renderizar figuras 2D Matplotlib de cortes técnicos e exportar PDFs vetoriais sem rasterização.
- **Métodos Principais:**
  - `render_rz_figure(cut_cfg: TechnicalCutConfig, event_data: Optional[CellEnergyMap] = None) -> plt.Figure`
  - `render_rphi_figure(cut_cfg: TechnicalCutConfig, event_data: Optional[CellEnergyMap] = None) -> plt.Figure`
  - `export_pdf_stream(cut_cfg: TechnicalCutConfig, event_data: Optional[CellEnergyMap] = None) -> io.BytesIO`

### 6.3. `MeshService` (`core/mesh_service.py`)
- **Responsabilidade:** Criar as representações geométricas tridimensionais (vértices e faces) para os calorímetros e voxels energizados de acordo com os filtros de fatiamento.
- **Métodos Principais:**
  - `generate_detector_meshes(slice_cfg: SliceConfig, visible_layers: List[str]) -> List[go.Mesh3d]`
  - `generate_energy_voxels(event_data: CellEnergyMap, slice_cfg: SliceConfig, colormap: str) -> go.Mesh3d`

---

## 7. Interface de Linha de Comando (CLI)

O arquivo `kernel/GeoKernel/python/visualizer/cli.py` (exposto pelo script executável `visualizer_trf.py`) implementa comandos completos utilizando Typer:

```bash
# 1. Iniciar servidor interativo Dash + FastAPI
visualizer_trf.py serve --detector GALTIC --port 8050 --event-file Zee.HIT.root

# 2. Exportar corte R-Z técnico direto para PDF vetorial com cotas
visualizer_trf.py export-pdf --detector ATLAS_V2 --view rz --output atlas_rz_technical.pdf

# 3. Exportar corte com sobreposição do Evento 42 de um arquivo ROOT
visualizer_trf.py export-pdf --detector GALTIC --event-file Zee.ESD.root --event-idx 42 --output event42_rz.pdf

# 4. Inspecionar conteúdo de eventos de um arquivo ROOT no terminal
visualizer_trf.py inspect-event --event-file Zee.HIT.root --event-idx 0
```

---

## 8. Plano de Implementação e Fases de Refatoração

| Fase | Escopo e Entregáveis | Módulos Afetados | Critério de Aceite |
| :---: | :--- | :--- | :--- |
| **Fase 1** | **Reestruturação de Pacotes (`moda-hub` layout)** | Criação de `core/`, `models/`, `api/`, `components/`, `callbacks/`, `cli.py` | Estrutura limpa, imports relativos funcionando, zero dependências circulares. |
| **Fase 2** | **Serviço de Eventos ROOT (`HIT` / `ESD`)** | `core/event_service.py`, `models/event_models.py` | Leitura de `CaloHitContainer` e `CaloCellContainer`, teste unitário com arquivo ROOT de teste. |
| **Fase 3** | **Corte Técnico 2D Matplotlib com Energia** | `core/vector_exporter.py`, `models/cut_models.py` | Células ativas coloridas no corte $R-Z$ e $R-\phi$, barra de cores, exportação PDF vetorial validada. |
| **Fase 4** | **Visualização 3D e Fatiamento Dinâmico** | `core/mesh_service.py`, `components/view_3d.py` | Renderização 3D WebGL dos calorímetros com réguas $R-Z$, sliders de corte $Z, R, \phi, \eta$ e voxels de energia. |
| **Fase 5** | **Componentes Dash e Reatividade dos Callbacks** | `components/*`, `callbacks/*`, `app.py` | UI completa com Navbar, Sidebar retrátil, painel de eventos com navegação e abas 2D/3D funcionais. |
| **Fase 6** | **CLI Typer e Suíte de Testes Automatizados** | `cli.py`, `visualizer_trf.py`, `tests/` | Subcomandos `serve`, `export-pdf`, `inspect-event` testados; 100% dos testes unitários passando. |

---

## 9. Conclusão

Esta proposta unifica os requisitos de **desenho técnico vetorial com cotas em Matplotlib**, **inspeção volumétrica 3D interativa**, e **event display de alta fidelidade para arquivos ROOT (`HIT`/`ESD`)**, tudo estruturado segundo os sólidos padrões de arquitetura de software do **`moda-hub`**.
