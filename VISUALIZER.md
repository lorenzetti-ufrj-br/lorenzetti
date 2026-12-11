# Proposta de Arquitetura e Interface — Lorenzetti Visualizer (`visualizer/`)

## 1. Análise do Estado Atual

O visualizador atual reside em `kernel/GeoKernel/` (`python/visualizer/`, `web/`, `scripts/visualizer_trf.py`, `tests/test_visualizer*.py`), com uma cópia duplicada em `reconstruction/reco/scripts/visualizer_trf.py`.

### Pontos fortes já existentes
- **Visualização 3D WebGL (Three.js):** renderiza cilindros e `G4Polycone`, com corte em $\phi$ (*wedge*), corte axial $Z$, opacidade, árvore de visibilidade e inspeção de células por clique.
- **Exportação PDF Vetorial:** gera cortes 2D ($R\text{-}Z$ e $R\text{-}\phi$) via Matplotlib `Agg`.
- **Servidor leve:** suporte a FastAPI/Uvicorn com fallback automático.

### Limitações a resolver
1. **Acoplamento ao `GeoKernel` e nomenclatura mista:** mistura lógica web/PDF no kernel de geometria e arquivos fora do padrão `snake_case` (`Server.py`, `VectorPdfExporter.py`, `gridInspector.js`).
2. **Falta de separação por responsabilidade:** leitura de geometria, servidor, UI e exportação PDF estão misturados no mesmo nível.
3. **Cores fixas (hardcoded):** sem controle de cor por grupo (`TILE`, `EMB`, `EMEC`, `HEC`, `FCAL`, `DM::*`) nem por módulo individual.
4. **PDF técnico não interativo:** impossível adicionar/remover nomes ou cotas, nem ajustar posições de textos com o mouse antes de imprimir em PDF.
5. **CLI duplicada e desatualizada:** `visualizer_trf.py` duplicado e apontando para caminhos antigos.

---

## 2. Stack Tecnológica Obrigatória

| Camada | Tecnologia | Papel |
|---|---|---|
| **Backend & REST API** | **FastAPI** + Uvicorn | Endpoints `/api/*`, serving do app Dash e assets estáticos `web/` |
| **Contratos & Validação** | **Pydantic v2** | Schemas tipados (`DrawingConfig`, `ColorTheme`, `LabelItem`, `DimensionItem`, `ExportRequest`) |
| **Interface Interativa** | **Dash** | Painéis de controle, gerenciamento de cores, anotações, abas 3D/2D e callbacks |
| **CLI** | **Typer** | Comando `geoview.py` tipado (alinhado com `simu_trf.py`, `digit_trf.py`) |
| **Terminal UI** | **Rich** | Tabelas de resumo de geometria, status do servidor e progresso de exportação |
| **Impressão Vetorial** | **Matplotlib (`Agg`)** | Geração 100% vetorial (PDF / SVG / PNG 600 DPI) fiel ao layout da tela |

---

## 3. Arquitetura Modular (`visualizer/` na Raiz, 100% `snake_case`)

Separamos o pacote em **4 submódulos coesos** (domínio/modelos, visualização, impressão/exportação e servidor/UI), registrado no `CMakeLists.txt` raiz via `add_subdirectory( visualizer )`:

```text
visualizer/
├── CMakeLists.txt                       # Instala módulo 'visualizer' e CLI 'geoview.py'
├── README.md
├── python/
│   ├── __init__.py                      # API pública: launch_visualizer, export_pdf, load_geometry
│   ├── core/                            # [Módulo 1] Domínio, carregamento JSON e schemas Pydantic
│   │   ├── __init__.py
│   │   ├── models.py                    # DrawingConfig, ColorTheme, LabelItem, DimensionItem, SliceConfig
│   │   ├── geometry_loader.py           # Carrega JSON, agrupa subsistemas (EMB, TILE, EMEC, HEC, FCAL, DM)
│   │   └── color_palettes.py            # Presets (atlas_classic, paper_clean, grayscale, dark)
│   ├── viewer/                          # [Módulo 2] Preparação de dados para vistas 3D e 2D
│   │   ├── __init__.py
│   │   ├── scene_3d.py                  # Prepara malhas/metadados para Three.js (incluindo Polycone e Solenoid)
│   │   └── scene_2d.py                  # Calcula projeções R-Z e X-Y, âncoras e auto-layout de labels/cotas
│   ├── exporter/                        # [Módulo 3] Impressão vetorial (PDF / SVG / PNG) e CAD
│   │   ├── __init__.py
│   │   ├── pdf_exporter.py              # Renderização 100% vetorial 1:1 a partir de DrawingConfig
│   │   └── cad_reader.py                # Leitura CAD/ROOT opcional
│   └── web_app/                         # [Módulo 4] FastAPI + Dash + Uvicorn
│       ├── __init__.py
│       ├── api.py                       # Rotas REST FastAPI (/api/geometry, /api/export_pdf, /api/layout)
│       ├── dash_app.py                  # Interface Dash (abas, painéis de cor/anotações, callbacks)
│       └── server.py                    # launch_visualizer() montando FastAPI + Dash + static web/
├── web/                                 # Assets frontend (Three.js + Editor SVG 2D)
│   ├── index.html
│   ├── css/
│   │   └── visualizer.css
│   └── js/
│       ├── visualizer_3d.js             # Engine WebGL Three.js
│       ├── drawing_2d.js                # Editor SVG 2D (R-Z / X-Y) com drag-and-drop de textos e cotas
│       ├── color_manager.js             # Sincronização de cores por grupo e individual
│       ├── grid_inspector.js            # Inspeção de células no 3D
│       └── controls.js                  # Ponte UI <-> FastAPI
├── scripts/
│   └── geoview.py                       # [Módulo 5] CLI Typer + Rich (instalada em build/scripts/geoview.py)
└── tests/
    ├── test_models_and_loader.py
    ├── test_pdf_exporter.py
    └── test_api_and_server.py
```

---

## 4. Contratos de Código: Entradas e Saídas por Módulo

### 4.1. `core/models.py` (Pydantic — Contrato Único entre UI, API e PDF)

```python
from typing import Dict, List, Literal, Optional, Tuple
from pydantic import BaseModel, Field

class ColorTheme(BaseModel):
    preset: str = "atlas_classic"
    groups: Dict[str, str] = Field(default_factory=dict)    # ex.: {"TILE": "#D95F02", "EMB": "#1B9E77"}
    volumes: Dict[str, str] = Field(default_factory=dict)   # ex.: {"DM::Solenoid": "#E6AB02"}
    opacities: Dict[str, float] = Field(default_factory=dict)

class LabelItem(BaseModel):
    id: str
    text: str
    volume_name: Optional[str] = None
    anchor_x: float                 # Posição no detector (mm) para a ponta da leader line
    anchor_y: float
    x: float                        # Posição (mm) ajustada pelo usuário com o mouse
    y: float
    fontsize: float = 10.0
    color: str = "#111111"
    bold: bool = False
    rotation: float = 0.0
    show_leader: bool = True
    visible: bool = True

class DimensionItem(BaseModel):
    id: str
    kind: Literal["radial", "longitudinal", "free"]
    x1: float
    y1: float
    x2: float
    y2: float
    text: str                       # ex.: "R = 1500–1980 mm" ou "Z = 6800 mm"
    text_x: float                   # Posição do texto da cota (arrastável com o mouse)
    text_y: float
    fontsize: float = 9.0
    visible: bool = True

class Camera3DConfig(BaseModel):
    position: Tuple[float, float, float] = (8000.0, 5000.0, 9000.0)
    target: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    up: Tuple[float, float, float] = (0.0, 1.0, 0.0)
    fov: float = 45.0
    wedge_angle: float = 270.0      # Corte em phi (graus)
    axial_cut: bool = False         # Corte axial Z > 0
    global_opacity: float = 0.85

class DrawingConfig(BaseModel):
    view: Literal["3d", "rz", "xy"] = "rz"
    symmetry: Literal["quadrant", "upper_half", "full"] = "upper_half"
    z_slice_mm: float = 0.0         # Usado na vista transversal X-Y (ex.: 0 = barril, 4000 = endcap)
    camera_3d: Optional[Camera3DConfig] = None  # Posição/direção exata da câmera na View 3D
    figsize: Tuple[float, float] = (14.0, 8.0)
    show_eta_rays: bool = True
    eta_values: List[float] = Field(default_factory=lambda: [0.0, 0.8, 1.4, 2.5, 3.2, 4.9])
    show_cells: bool = False
    show_legend: bool = True
    show_magfield: bool = True
    colors: ColorTheme = Field(default_factory=ColorTheme)
    hidden_volumes: List[str] = Field(default_factory=list)
    labels: List[LabelItem] = Field(default_factory=list)
    dimensions: List[DimensionItem] = Field(default_factory=list)
    output_format: Literal["pdf", "svg", "png"] = "pdf"
```

### 4.2. `web_app/api.py` (FastAPI — Endpoints, Entradas e Saídas)

| Endpoint | Entrada | Saída | Descrição |
|---|---|---|---|
| `GET /api/geometry` | — | JSON (`metadata`, `volumes`, `groups`, `default_colors`) | Geometria carregada com volumes agrupados por subsistema |
| `GET /api/scene/2d?view=rz` | `view` (`rz` \| `xy`), `z_slice_mm` | `DrawingConfig` JSON | Projeção 2D inicial com labels e cotas posicionados automaticamente |
| `POST /api/export_pdf` | `DrawingConfig` (JSON no body) | `application/pdf` (ou `image/svg+xml` / `image/png`) | Renderiza 1:1 via `pdf_exporter.py` e faz download imediato |
| `POST /api/layout/save` | `DrawingConfig` + `filepath` | `{"status": "ok", "path": "..."}` | Salva cores + posições de textos/cotas em JSON reutilizável |
| `GET /api/layout/load?path=...` | `path` | `DrawingConfig` JSON | Carrega layout salvo anteriormente |

### 4.3. `exporter/pdf_exporter.py` (Módulo de Impressão Vetorial)

- **Entrada:** `geometry: Dict[str, Any]` + `config: DrawingConfig` + `output_path: str`.
- **Saída:** Arquivo PDF/SVG 100% vetorial (ou PNG 600 DPI) com:
  - Polígonos exatos de tubos e `G4Polycone` com as cores de `config.colors` (resolução: `volumes[name]` > `groups[group]` > preset).
  - Volumes em `config.hidden_volumes` omitidos.
  - Cada `LabelItem` visível desenhado exatamente em `(label.x, label.y)`, com *leader line* (`annotate` com `arrowprops`) apontando para `(label.anchor_x, label.anchor_y)` quando `show_leader=True`.
  - Cada `DimensionItem` visível desenhado como seta dupla `↔` entre `(x1, y1)` e `(x2, y2)` com texto em `(text_x, text_y)`.
  - Raios de $\eta$ tracejados, eixo do feixe, legenda opcional e destaque opcional do `DM::Solenoid` (`2.0 T`).
  - **Projeção 3D Vetorial (`view="3d"`):** recebe `config.camera_3d` (`position`, `target`, `up`, `fov`, `wedge_angle`, `axial_cut`) capturado diretamente da câmera ativa do Three.js e projeta os polígonos 3D dos volumes (com ordenação de profundidade / *painter's algorithm* e `PolyCollection` no Matplotlib `Agg`) em **PDF/SVG 100% vetorial** na direção e posição exatas escolhidas pelo usuário.

### 4.4. `scripts/geoview.py` (CLI com Typer + Rich)

```python
@app.command()
def main(
    input_file: Annotated[Path, typer.Option("-i", "--input", help="Geometry JSON file")],
    port: Annotated[int, typer.Option("-p", "--port", help="Server port")] = 8080,
    no_browser: Annotated[bool, typer.Option("--no-browser", help="Do not open browser")] = False,
    export_pdf: Annotated[Optional[Path], typer.Option("--export-pdf", help="Export vector PDF and exit")] = None,
    view: Annotated[str, typer.Option("--view", help="2D view: 'rz' or 'xy'")] = "rz",
    layout: Annotated[Optional[Path], typer.Option("--layout", help="Optional DrawingConfig JSON")] = None,
) -> None: ...
```
- **Saída no terminal (Rich):** imprime tabela compacta do detector carregado (nome, nº de samplings, nº de dead materials, solenoide) e URL `http://127.0.0.1:<port>` (ou caminho do PDF gerado).
- **Integração nos `*Cfg.py`:** `GalticCfg_v1.py`, `GalticCfg_v2.py` e `AtlasCfg.py` recebem `--view` e `--port 8080` no `__main__`, chamando `launch_visualizer(args.output, port=args.port)` após gerar o JSON.

---

## 5. Organização da Interface Gráfica e Janelas (Views)

### 5.1. Estrutura Visual da Janela Principal

A interface ocupa `100vw × 100vh` (sem scroll na página inteira), dividida em **4 regiões fixas** + **2 overlays contextuais** (Inspector Card e Modal de Exportação):

```mermaid
flowchart TD
    Win["Janela Principal (100vw x 100vh)"]
    Win --> Top["1. Barra Superior Global (48px)"]
    Win --> Body["2. Área de Trabalho (Flex Row)"]
    Win --> Status["3. Barra de Status Inferior (28px)"]
    Win --> Modals["4. Overlays / Modais"]

    Top --> Tabs["Abas: 3D WebGL | 2D R-Z | 2D X-Y"]
    Top --> Actions["Ações: Salvar Layout | Carregar | Exportar PDF"]

    Body --> Sidebar["Painel Lateral Esquerdo (320px, recolhível)"]
    Body --> Viewport["Viewport Central (Flex 1)"]

    Sidebar --> TabColors["Aba: Módulos & Cores"]
    Sidebar --> TabAnnot["Aba: Anotações & Cotas"]
    Sidebar --> TabView["Aba: Câmera & Cortes"]

    Viewport --> ViewBar["Toolbar Contextual da View (36px)"]
    Viewport --> Canvas["Canvas Interativo (Three.js ou SVG 2D)"]
    Viewport --> Inspector["Card Flutuante: Inspector de Volume/Célula"]

    Modals --> ExportModal["Modal de Exportação (PDF / SVG / PNG)"]
    Modals --> LabelPopover["Popover Inline de Edição de Texto (Duplo-Clique)"]
```

```text
┌──────────────────────────────────────────────────────────────────────────────────────────┐
│ [☰] LORENZETTI GEOVIEW │ [3D WebGL] [2D R-Z] [2D X-Y] │ [Salvar] [Carregar] [Export PDF] │ ← Barra Superior (48px)
├────────────────────────┬─────────────────────────────────────────────────────────────────┤
│ [Módulos] [Anot.] [Câm]│ Toolbar da View: [Wedge 270°] [Axial] [Reset] [Fatia Z=0mm]     │ ← Toolbar Contextual (36px)
├────────────────────────┼─────────────────────────────────────────────────────────────────┤
│ Paleta: [ATLAS     v]  │                                                                 │
│                        │                                            ┌──────────────────┐ │
│ ▼ [x][■] EMB           │                                            │ Inspector Card   │ │
│    [x][■] LAr::PSB     │                                            │ LAr::EMB2        │ │
│    [x][■] LAr::EMB1    │           CANVAS PRINCIPAL                 │ R: 1596–1926 mm  │ │
│    [x][■] LAr::EMB2    │        (Three.js 3D ou SVG 2D)             │ Z: ±3165 mm      │ │
│ ▼ [x][■] TILE          │                                            │ G4_Pb / LAr      │ │
│    [x][■] Tile::Bar0   │   (Duplo-clique em label abre Popover:     └──────────────────┘ │
│ ▼ [x][■] EMEC          │    [Texto] [10pt] [B] [Cor] [Leader ✓] [×])                     │
│ ▼ [x][■] HEC           │                                                                 │
│ ▼ [x][■] FCAL          │                                                                 │
│ ▼ [x][■] Dead Mat.     │                                                                 │
│    [x][■] DM::Solenoid │                                                                 │
├────────────────────────┴─────────────────────────────────────────────────────────────────┤
│ Arquivo: galtic_v1_geometry.json │ 27 samplings, 8 DM │ Cursor: R=1720mm Z=450mm η=0.26  │ ← Barra de Status (28px)
└──────────────────────────────────────────────────────────────────────────────────────────┘
```

- **Painel Lateral Recolhível (`[☰]`):** pode ser recolhido com um clique para expandir o canvas em tela cheia durante ajustes finos de enquadramento 3D ou posicionamento de textos no 2D.
- **Barra de Status Inferior:** exibe em tempo real o arquivo carregado, contagem de volumes, coordenadas do cursor `(R, Z, η)` na View 2D ou posição da câmera `(X, Y, Z)` na View 3D, e dica rápida de atalhos (`Setas: Pan | Shift+Setas: Orbitar | Del: Remover`).
- **Modal de Exportação (`[Exportar PDF]`):** janela flutuante com preview dos parâmetros antes do download:
  - **Fonte:** View ativa (`3D atual`, `2D R-Z` ou `2D X-Y`)
  - **Formato:** `PDF (Vetorial)` | `SVG (Editável)` | `PNG (600 DPI)`
  - **Tamanho da folha:** `14×8 in (Widescreen)` | `A4 Landscape` | `Coluna de Artigo (8.5×5 in)` | `Personalizado`
  - **Fundo:** `Branco (Artigo)` | `Transparente` | `Escuro`
  - Botão **`Gerar e Baixar`** (chama `POST /api/export_pdf`).

### 5.2. Barra Superior Global (sempre visível)
- **Seletor de View (Abas):** `[ 3D WebGL ]` | `[ 2D Longitudinal (R-Z) ]` | `[ 2D Transversal (X-Y) ]`
- **Ações de Projeto:** `[ Salvar Layout JSON ]` | `[ Carregar Layout JSON ]` | `[ Exportar PDF / SVG ]`

### Painel Lateral Esquerdo (Compartilhado entre as 3 Views)
1. **Aba `Módulos & Cores`:**
   - Seletor de **Preset de Cores** (*ATLAS Classic*, *Paper Clean*, *Grayscale*, *Dark*).
   - Árvore hierárquica por grupo (`EMB`, `EMEC`, `TILE`, `HEC`, `FCAL`, `Solenoid`, `Cryostat`, `Cracks`):
     - Checkbox de visibilidade do grupo + **Color Picker do grupo** (altera todos os módulos do grupo instantaneamente).
     - Ao expandir o grupo: checkbox + **Color Picker individual** + slider de opacidade por volume.
2. **Aba `Anotações & Cotas` (ativa nas Views 2D):**
   - Toggles globais: `Nomes`, `Cotas R`, `Cotas Z`, `Raios η`, `Grade de células`, `Legenda`, `Campo Solenoid`.
   - Botões: **`+ Texto Livre`**, **`+ Cota R/Z`**, **`Resetar Posições`**.
   - Lista de anotações ativas com botões rápidos `[👁 Mostrar/Ocultar]`, `[✎ Editar]` e `[🗑 Remover]`.

### View 1 — `3D WebGL` (Three.js)
- **Controles:** slider de corte em $\phi$ (*Wedge* `0°–360°`), toggle de corte axial ($Z > 0$), opacidade global, câmeras rápidas (`Perspectiva`, `Frontal X-Y`, `Lateral R-Z`, `Topo`), grade e eixos.
- **Interação (Mouse + Teclado):**
  - Mouse: rotação, zoom (scroll), pan (botão direito) + clique em qualquer volume exibe card flutuante com `Rmin/Rmax`, `Z`, `Material`, `Δη × Δφ`, `Noise` e `MagneticField`.
  - **Teclado (Setas `↑` `↓` `←` `→`):** deslocamento lateral (esquerda/direita) e vertical (cima/baixo) da câmera (`pan`); `Shift + setas` para orbitar; `+`/`-` para zoom; `R` para resetar a câmera.
- **Exportação PDF Vetorial da View 3D:** o botão `Exportar PDF` captura automaticamente `(position, target, up, fov, wedge_angle, axial_cut)` da câmera atual e envia em `DrawingConfig(view="3d", camera_3d=...)` para `POST /api/export_pdf`, gerando o PDF vetorial exatamente no ângulo e enquadramento visíveis na tela.

### View 2 — `2D Longitudinal (R-Z)` (Editor SVG Interativo)
- **Controles da barra da view:** simetria (`Quadrante` / `Metade Superior` / `Completo`), lista de raios $\eta$, tamanho da página (`14×8 in`, `A4 Landscape`, `Coluna de Artigo`).
- **Interação com o mouse e teclado no canvas:**
  - **Arrastar (`mousedown` + `mousemove`):** move livremente qualquer nome de módulo, cota dimensional ou legenda; a *leader line* acompanha automaticamente até a âncora no volume.
  - **Setas do teclado (`↑` `↓` `←` `→`):** faz *pan* lateral/vertical no desenho (ou, quando um texto/cota está selecionado, ajusta sua posição em passo fino para alinhamento preciso).
  - **Duplo-clique no texto:** abre popover inline para editar texto, fonte (`pt`), negrito, cor, rotação (`0°`/`90°`) e toggle de *leader line*.
  - **Tecla `Delete` ou ícone `×`:** remove o texto/cota selecionado.
  - **Scroll / Arraste no fundo:** zoom e pan do desenho técnico.

### View 3 — `2D Transversal / Lateral (X-Y / R-φ)` (Editor SVG Interativo)
- **Controles da barra da view:** **slider de fatia $Z$** (`-6500 mm` a `+6500 mm`, com atalhos `Barril Z=0`, `Crack Z=3400`, `EMEC Z=3900`, `HEC Z=4500`, `FCAL Z=4900`) — exibe automaticamente apenas os volumes que intersectam o plano $Z$ escolhido!
- **Interação:** mesma engine de drag-and-drop de labels, cotas radiais ($R_{\min}, R_{\max}$) e exportação 1:1 para PDF/SVG.

---

## 6. Melhorias Adicionais Propostas

1. **Multi-formato na Impressão (`PDF`, `SVG`, `PNG 600 DPI`):** além do PDF vetorial para LaTeX/artigos, exportar SVG editável (Inkscape/Illustrator) e PNG em alta resolução para slides.
2. **Auto-layout anti-sobreposição na inicialização:** ao abrir a View 2D pela primeira vez (ou clicar em `Resetar Posições`), distribuir automaticamente os labels em colunas externas ordenadas por $R$ e $Z$ com *leader lines* limpas, servindo como ponto de partida já legível antes do ajuste fino com o mouse.
3. **Destaque físico do Solenoide (`DM::Solenoid`):** exibir opcionalmente o contorno da zona de campo magnético (`FieldRMax`, `FieldZMax`, $B_z = 2.0\text{ T}$) na vista $R\text{-}Z$.
4. **Modo Comparação (*Diff* de Geometrias, futuro):** carregar dois JSONs lado a lado (ex.: `galtic_v1` vs `galtic_v2` ou `GALTIC` vs `ATLAS`) para inspeção visual de envelopes e overlaps.

---

## 7. Plano de Implementação em Fases

| Fase | Escopo | Validação |
|---|---|---|
| **Fase 1** | Criar pacote `visualizer/` modular na raiz (`snake_case`), desacoplar `GeoKernel`, criar CLI `geoview.py` (Typer + Rich) e `--view` nos `*Cfg.py` | `cmake .. && make`, testes unitários, `geoview.py -i ... --export-pdf` |
| **Fase 2** | Implementar `color_palettes.py` + `color_manager.js` + painel Dash/Web de cores por grupo e por módulo sincronizado 3D/2D/PDF | Testes de tema + verificação visual |
| **Fase 3** | Implementar `scene_2d.py` + `drawing_2d.js` (Vistas $R\text{-}Z$ e $X\text{-}Y$ com drag-and-drop, add/remove/edit de labels e cotas) + `POST /api/export_pdf` 1:1 + salvar/carregar layout JSON | Testes de API/PDF + verificação E2E do PDF gerado |
