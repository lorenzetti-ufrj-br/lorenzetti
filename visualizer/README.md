# Lorenzetti GeoView (`visualizer/`)

Visualizador interativo 3D/2D de geometrias de detectores, **Event Display (`HIT`/`ESD`)** e exportador vetorial **PDF/SVG/PNG** (com cotas em LaTeX) do framework Lorenzetti.

Construído em **100% Python** com **Clean Architecture** (`domain/` → `application/` → `interfaces/api/` + `interfaces/dashboard/`), utilizando **Dash 3**, **`dash-bootstrap-components`**, **Plotly**, **FastAPI**, **Pydantic v2**, **Typer**, **Rich** e **Matplotlib**.

---

## Arquitetura do Pacote

```text
visualizer/
├── CMakeLists.txt
├── README.md
├── requirements.txt
├── scripts/
│   └── geoview.py                        # CLI Typer + Rich (Dashboard ou exportação headless)
├── python/
│   ├── __init__.py                       # API pública: launch_visualizer, export_vector_pdf
│   ├── domain/                           # Modelos Pydantic puros e paletas (zero I/O)
│   │   ├── geometry.py                   # VolumeBounds, SubsystemGroup, classify_volume_group
│   │   ├── drawing.py                    # ColorTheme, LabelItem, DimensionItem, DrawingConfig, ExportRequest
│   │   ├── event.py                      # EventCell, EventSeed, EventPayload
│   │   └── palettes.py                   # COLOR_PRESETS (atlas_classic, paper_clean, grayscale, dark)
│   ├── application/                      # Serviços de negócio
│   │   ├── geometry_service.py           # Carrega JSON de geometria e agrupa subsistemas
│   │   ├── event_loader.py               # Leitor ROOT (CollectionTree HIT/ESD)
│   │   ├── event_service.py              # Serviço tipado de eventos HIT/ESD
│   │   ├── drawing_service.py            # Auto-layout de labels/cotas e persistência JSON
│   │   └── export_service.py             # Motor vetorial Matplotlib Agg (PDF/SVG/PNG + LaTeX)
│   └── interfaces/
│       ├── launcher.py                   # Inicializador FastAPI + Dash 3 e exportação headless
│       ├── api/                          # Backend REST FastAPI (/api/geometry, /events, /export, /layouts)
│       └── dashboard/                    # Frontend Dash 3 Multipage (Light/Dark Mode + Bootstrap Icons)
│           ├── app.py                    # Shell global (sidebar, topbar, theme toggle, stores)
│           ├── api_client.py             # Cliente httpx -> FastAPI
│           ├── components.py             # kpi_card, status_badge, alert, empty_state
│           ├── figures_3d.py             # Construtor Plotly 3D (Mesh3d + grade + evento)
│           ├── figures_2d.py             # Construtores Plotly 2D R-Z e X-Y
│           ├── assets/geoview.css        # Design System com tokens Light & Dark
│           └── pages/                    # 6 páginas registradas (view_3d, view_rz, view_xy, colors, events, export)
└── tests/
    └── test_clean_architecture.py        # Testes unitários das camadas domain, application e exportação
```

---

## Telas Disponíveis

| Rota | Tela | Recursos Principais |
|---|---|---|
| `/` | **3D View** | `Mesh3d` interativo, abertura `Wedge` (`15°–360°`), corte axial ($Z \ge 0$), opacidade, alinhamento horizontal, grade $(\eta,\phi)$ e evento 3D |
| `/rz` | **2D R-Z** | Corte longitudinal com simetria (`Quadrante`, `Metade Superior`, `Completo`), raios $\eta$, solenoide e **anotações arrastáveis/editáveis pelo mouse** |
| `/xy` | **2D X-Y** | Corte transversal com slider contínuo de fatia $Z$ + atalhos (`Barril`, `EMEC`, `HEC`, `FCAL`) e grade azimutal $\phi$ |
| `/colors` | **Cores & Módulos** | Presets de paleta, color picker por subsistema e controle de visibilidade sincronizado em todas as vistas |
| `/events` | **Eventos HIT/ESD** | Carregamento de `.root` (`HIT`/`ESD`), KPIs do evento e tabela das células mais energéticas |
| `/export` | **Exportar PDF** | Exportação vetorial 1:1 em **PDF (LaTeX)**, **SVG** ou **PNG (600 DPI)**, vista única ou relatório completo de 3 páginas |

---

## Como Executar

### 1. Instalar Dependências (caso fora da imagem Docker/Singularity atualizada)

```bash
pip install -r visualizer/requirements.txt
```

### 2. Modo Interativo (Dashboard Dash 3 + FastAPI)

```bash
PYTHONPATH=visualizer/python python3 visualizer/scripts/geoview.py \
  -i galtic_v1_geometry.json
```

Com arquivo de eventos `HIT` ou `ESD`:

```bash
PYTHONPATH=visualizer/python python3 visualizer/scripts/geoview.py \
  -i galtic_v1_geometry.json \
  -e DATA/ESD/Zee.ESD.root \
  --port 8050 --api-port 8051
```

- **Dashboard:** `http://127.0.0.1:8050`
- **API Swagger:** `http://127.0.0.1:8051/docs`

### 3. Exportação Vetorial Headless (sem servidor web)

```bash
PYTHONPATH=visualizer/python python3 visualizer/scripts/geoview.py \
  -i galtic_v1_geometry.json \
  --export-pdf detector_rz.pdf \
  --view rz
```

Valores aceitos em `--view`: `rz`, `xy`, `3d` ou `report` (PDF multipágina).

---

## Testes Unitários

```bash
python3 visualizer/tests/test_clean_architecture.py -v
```
