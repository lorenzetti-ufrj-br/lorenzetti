# Lorenzetti GeoView (`visualizer/`)

Visualizador interativo **3D WebGL (Three.js)** e **2D Vetorial (SVG)** de geometrias de detectores, **Event Display (`HIT`/`ESD`)** e exportador vetorial **PDF/SVG/PNG** (com cotas em LaTeX) do framework Lorenzetti.

Construído com **Clean Architecture** (`domain/` → `application/` → `interfaces/api/` + `interfaces/web/`) e **Design System alinhado ao `moda-hub`** (Light/Dark Mode, sidebar `#0E2942 → #001C33`, Bootstrap Icons), servido em **processo único FastAPI** sem necessidade de Node.js/npm.

---

## Arquitetura do Pacote

```text
visualizer/
├── CMakeLists.txt
├── README.md
├── requirements.txt                      # fastapi, uvicorn, pydantic, typer, rich, matplotlib
├── scripts/
│   └── geoview.py                        # CLI Typer + Rich (Web UI ou --export-pdf headless)
├── python/
│   ├── __init__.py                       # launch_visualizer, export_vector_pdf
│   ├── domain/                           # Modelos Pydantic puros e paletas (zero I/O)
│   ├── application/                      # GeometryService, EventService, DrawingService, ExportService
│   └── interfaces/
│       ├── launcher.py                   # Servidor único FastAPI + exportação headless
│       ├── api/                          # REST /api/geometry, /api/events/*, /api/export, /api/layouts/*
│       └── web/                          # SPA leve (Zero Node.js) servida pelo FastAPI
│           ├── index.html                # Shell moda-hub (sidebar, topbar, 6 telas)
│           ├── css/geoview.css           # Tokens Light & Dark do moda-hub
│           └── js/
│               ├── app.js                # Roteamento SPA, KPIs, Cores, Eventos e Export
│               ├── view_3d.js            # Motor 3D WebGL (Three.js + OrbitControls + Raycaster)
│               └── view_2d.js            # Motor 2D SVG (R-Z com drag-and-drop + X-Y por fatia Z)
└── tests/
    └── test_clean_architecture.py
```

---

## Como Executar

### 1. Modo Interativo (FastAPI + Three.js WebGL — Porta Única)

```bash
geoview.py -i build/data/GALTIC/galtic_v1_geometry.json --port 8050
```

Com arquivo de eventos (`HIT` ou `ESD`):
```bash
geoview.py -i build/data/GALTIC/galtic_v1_geometry.json -e DATA/ESD/Zee.ESD.root --port 8050
```

- **GeoView UI:** `http://127.0.0.1:8050`
- **API Swagger:** `http://127.0.0.1:8050/docs`

### 2. Exportação Vetorial Headless (PDF / SVG / PNG)

```bash
geoview.py -i build/data/GALTIC/galtic_v1_geometry.json --export-pdf detector_rz.pdf --view rz
```

---

## Testes Unitários

```bash
python3 visualizer/tests/test_clean_architecture.py -v
```
