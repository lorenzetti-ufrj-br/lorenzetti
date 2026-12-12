# Proposta de Arquitetura e Interface — Lorenzetti GeoView (`visualizer/`)

> **Referência arquitetural:** esta proposta adota integralmente o padrão Clean Architecture + Multipage Dash de [`moda-hub`](file:///home/joao.pinto/git_repos/moda-hub/src/moda_hub) (`domain/` → `application/` → `interfaces/api/` + `interfaces/dashboard/`), substituindo todo o frontend JavaScript manual por **100% Python (Dash 3 + `dash-bootstrap-components` + Plotly + FastAPI + Pydantic + Typer + Rich)**.

---

## 1. Stack Tecnológica (Alinhada ao `moda-hub`)

| Camada | Tecnologia | Papel |
|---|---|---|
| **HTTP API** | **FastAPI** + **Uvicorn** | Endpoints REST `/api/*` para geometria, eventos `HIT`/`ESD`, layouts e exportação PDF vetorial |
| **Validação & Config** | **Pydantic v2** + **pydantic-settings** | Contratos tipados (`DrawingConfig`, `ColorTheme`, `LabelItem`, `DimensionItem`, `Camera3DConfig`) e `DashboardSettings` |
| **Dashboard UI (100% Python)** | **Dash >= 3.0** + **`dash-bootstrap-components`** + **Plotly** | App multipage (`dash.register_page`), shell com sidebar/topbar, gráficos 3D/2D interativos com annotations editáveis/arrastáveis e `dcc.Download` |
| **Cliente Dashboard → API** | **httpx** | `GeoViewApi` (espelhando `HubApi` do `moda-hub`), mantendo o dashboard desacoplado de ROOT/filesystem |
| **Servidor WSGI do Dashboard** | **Waitress** (ou dev server do Dash) | Mesmo padrão de produção do `moda-hub` |
| **CLI & Terminal** | **Typer** + **Rich** | `geoview.py -i <geo.json> [-e <HIT|ESD.root>] [--export-pdf ...]` |
| **Impressão 100% Vetorial** | **Matplotlib (`Agg`)** | Exportação PDF/SVG/PNG 600 DPI 1:1 para `R-Z`, `X-Y` e `3D` |

---

## 2. Estrutura de Diretórios (`visualizer/` na Raiz, 100% `snake_case`)

Espelhando diretamente `moda-hub/src/moda_hub/`:

```text
visualizer/
├── CMakeLists.txt                              # Instala módulo 'visualizer' e CLI 'geoview.py'
├── README.md
├── scripts/
│   └── geoview.py                              # CLI Typer + Rich (sobe API + Dashboard ou exporta PDF)
├── python/
│   ├── __init__.py                             # API pública: launch_visualizer, export_vector_pdf
│   ├── domain/                                 # [Camada 1] Modelos puros e contratos Pydantic (zero I/O)
│   │   ├── __init__.py
│   │   ├── geometry.py                         # VolumeBounds, SubsystemGroup, classify_volume_group
│   │   ├── drawing.py                          # DrawingConfig, ColorTheme, LabelItem, DimensionItem, Camera3DConfig
│   │   ├── event.py                            # EventCell, EventSeed, EventPayload
│   │   └── palettes.py                         # COLOR_PRESETS (atlas_classic, paper_clean, grayscale, dark)
│   ├── application/                            # [Camada 2] Casos de uso e serviços
│   │   ├── __init__.py
│   │   ├── geometry_service.py                 # Carrega JSON de geometria + agrupa subsistemas
│   │   ├── event_service.py                    # Lê HIT/ESD ROOT (CollectionTree via liblorenzetti)
│   │   ├── drawing_service.py                  # Auto-layout inicial de labels e cotas R-Z / X-Y
│   │   └── export_service.py                   # Motor PDF/SVG/PNG 100% vetorial (R-Z, X-Y, 3D + LaTeX)
│   └── interfaces/                             # [Camada 3] Adaptadores de entrada (API + Dashboard Dash)
│       ├── __init__.py
│       ├── api/                                # FastAPI (igual a moda_hub/interfaces/api/)
│       │   ├── __init__.py
│       │   ├── app.py                          # create_api_app()
│       │   ├── schemas.py                      # Schemas de request/response
│       │   └── routers/
│       │       ├── __init__.py
│       │       ├── geometry.py                 # GET /api/geometry, GET /api/scene/2d
│       │       ├── events.py                   # GET /api/events/info, GET /api/events/{idx}
│       │       ├── export.py                   # POST /api/export (retorna PDF/SVG/PNG)
│       │       └── layouts.py                  # POST /api/layouts/save, GET /api/layouts/load
│       └── dashboard/                          # Dash Multipage (igual a moda_hub/interfaces/dashboard/)
│           ├── __init__.py
│           ├── app.py                          # create_dash_app(): shell com _sidebar(), _topbar(), page_container
│           ├── settings.py                     # DashboardSettings(BaseSettings, env_prefix="GEOVIEW_")
│           ├── api_client.py                   # GeoViewApi (httpx -> FastAPI)
│           ├── components.py                   # Componentes dbc reutilizáveis (color_card, export_modal, event_bar)
│           ├── figures_3d.py                   # go.Figure 3D (Mesh3d + grade eta/phi + células 3D + câmera)
│           ├── figures_2d.py                   # go.Figure 2D R-Z e X-Y (polígonos + setores + grade + colorbar + labels editáveis)
│           ├── assets/
│           │   └── geoview.css                 # Tema visual (espelhando moda.css)
│           └── pages/                          # Páginas registradas com dash.register_page(...)
│               ├── __init__.py
│               ├── view_3d.py                  # path="/",       order=0, icon="box"
│               ├── view_rz.py                  # path="/rz",     order=1, icon="arrows-expand"
│               ├── view_xy.py                  # path="/xy",     order=2, icon="bullseye"
│               ├── colors.py                   # path="/colors", order=3, icon="palette"
│               └── events.py                   # path="/events", order=4, icon="activity"
└── tests/
    ├── test_domain_and_services.py
    ├── test_api_routers.py
    └── test_dashboard_figures.py
```

---

## 3. Organização das Janelas e Páginas (Padrão `moda-hub`)

O shell em `interfaces/dashboard/app.py` segue exatamente o padrão `moda-shell` do `moda-hub`:
- **Sidebar fixa à esquerda (`geoview-sidebar`):** gerada dinamicamente a partir de `dash.page_registry.values()` ordenado por `order`, com ícones Bootstrap (`bi-*`).
- **Topbar (`geoview-topbar`):** título da página ativa, badge do detector/arquivo carregado, seletor rápido de evento (quando `-e` foi passado) e botão global **`Exportar PDF`**.
- **Estado compartilhado (`dcc.Store` no shell):**
  - `store-theme` (`ColorTheme` — cores por grupo/módulo e volumes ocultos, compartilhado entre todas as páginas).
  - `store-event` (`event_idx`, `min_energy_mev`, `energy_scale`).
  - `store-layout-rz` / `store-layout-xy` / `store-camera-3d` (posições de labels/cotas e câmera 3D capturadas via `relayoutData`).

```text
┌──────────────────────────────────────────────────────────────────────────────────────────┐
│ LORENZETTI   │  View 2D Longitudinal (R-Z)   │ GALTIC v1 │ [◀ Evt 0/4 ▶] │ [Export PDF]  │ ← Topbar
├──────────────┼───────────────────────────────────────────────────────────────────────────┤
│ ▣ 3D View    │  [Simetria: Metade Sup v] [x Grade η×φ] [x Raios η] [+ Texto] [Reset]     │
│ ↔ 2D R-Z   ◄ │ ┌───────────────────────────────────────────────────────────┬───────────┐ │
│ ◎ 2D X-Y     │ │                                                           │ Energy    │ │
│ ◈ Cores      │ │             dcc.Graph (Plotly Interativo)                 │ █ 37 GeV  │ │
│ ∿ Eventos    │ │                                                           │ █ 1.4 GeV │ │
│              │ │  • Arrastar qualquer texto/cota diretamente com o mouse   │ █ 50 MeV  │ │
│              │ │    (config={"editable": True, "edits": ...})              │           │ │
│              │ │  • Clique no texto para editar inline                     │           │ │
│              │ │  • Zoom / Pan nativo + botão Download PDF 1:1             │           │ │
│              │ └───────────────────────────────────────────────────────────┴───────────┘ │
└──────────────┴───────────────────────────────────────────────────────────────────────────┘
```

### Detalhamento das 5 Páginas (`pages/`)

1. **`pages/view_3d.py` (`path="/"`, `icon="box"`):**
   - `dcc.Graph` com `go.Mesh3d` (cilindros e `G4Polycone`), transparência configurável (`opacity` slider `5%–100%`), corte `Wedge` (`15°–360°`), corte axial (`Z > 0`), grade $(\eta, \phi)$ via `go.Scatter3d`, células de evento `HIT`/`ESD` pintadas em 3D com colorbar, botão **`Alinhar Horizontal`** e captura de `relayoutData["scene.camera"]` para exportação PDF vetorial 3D.
2. **`pages/view_rz.py` (`path="/rz"`, `icon="arrows-expand"`):**
   - Corte longitudinal $R\text{-}Z$ com simetria (`Quadrante` / `Metade Superior` / `Completo`), grade de células (barril + forward sem excesso de granularidade), pintura de células com clip estrito aos limites da geometria + colorbar, raios de $\eta$, destaque do `DM::Solenoid`, e **annotations editáveis/arrastáveis nativamente pelo mouse** (`editable: True`).
3. **`pages/view_xy.py` (`path="/xy"`, `icon="bullseye"`):**
   - Corte transversal $X\text{-}Y$ com slider de fatia $Z$ (`Barril 0`, `EMEC 3900`, `HEC 4500`, `FCAL 4900`), setores anulares exatos das células energizadas + colorbar e annotations arrastáveis.
4. **`pages/colors.py` (`path="/colors"`, `icon="palette"`):**
   - Seletor de preset (`atlas_classic`, `paper_clean`, `grayscale`, `dark`), `dbc.Card` por grupo (`EMB`, `EMEC`, `TILE`, `HEC`, `FCAL`, `Solenoid`, `Cryostat`, `Cracks`) com color picker do grupo, toggle de visibilidade e color picker individual por volume — atualizando `store-theme` instantaneamente.
5. **`pages/events.py` (`path="/events"`, `icon="activity"`):**
   - Seletor de evento (`◀`/`▶`), limiar `E > MeV`, escala (`Log`/`Linear`), tabela resumo das células mais energéticas e `Seeds` do evento.

---

## 4. Exemplo de Código (Padrão `moda-hub`)

### `interfaces/dashboard/app.py`
```python
import dash
import dash_bootstrap_components as dbc
from dash import Dash, dcc, html

def create_dash_app(api_url: str) -> Dash:
    app = Dash(
        __name__,
        use_pages=True,
        pages_folder="pages",
        external_stylesheets=[dbc.themes.DARKLY, dbc.icons.BOOTSTRAP],
        suppress_callback_exceptions=True,
    )
    app.layout = html.Div(
        [
            dcc.Location(id="url"),
            dcc.Store(id="store-api-url", data=api_url),
            dcc.Store(id="store-theme", storage_type="session"),
            dcc.Store(id="store-event", storage_type="session", data={"idx": 0, "min_e": 50.0}),
            dcc.Download(id="download-pdf"),
            _sidebar(),
            html.Div([_topbar(), html.Main(dash.page_container, className="geoview-main")], className="geoview-content"),
        ],
        className="geoview-shell",
    )
    return app
```

### `interfaces/dashboard/pages/view_rz.py` (Annotations Arrastáveis Nativas)
```python
dash.register_page(__name__, path="/rz", name="2D Longitudinal (R-Z)", order=1, icon="arrows-expand")

def layout(**_: object) -> html.Div:
    return html.Div([
        dcc.Graph(
            id="graph-rz",
            config={
                "editable": True,
                "edits": {"annotationPosition": True, "annotationText": True, "annotationTail": True},
                "displaylogo": False,
            },
            style={"height": "calc(100vh - 120px)"},
        )
    ])
```

---

## 5. Plano de Migração

| Fase | Escopo |
|---|---|
| **Fase 1** | Reorganizar `visualizer/python/` em `domain/`, `application/`, `interfaces/api/` e `interfaces/dashboard/` (reaproveitando 100% da lógica já validada de `geometry_loader`, `event_loader` e `pdf_exporter`). |
| **Fase 2** | Implementar `interfaces/dashboard/` (`app.py`, `api_client.py`, `figures_3d.py`, `figures_2d.py` e as 5 páginas `pages/*.py`) + `geoview.py` subindo API + Dashboard. |
| **Fase 3** | Remover a antiga pasta `visualizer/web/` (JS manual) e validar todos os testes (`test_domain_and_services.py`, `test_api_routers.py`, `test_dashboard_figures.py`). |
