# Lorenzetti GeoView (`viewers/geoview/`)

Visualizador interativo **3D WebGL (Three.js)** e **2D Vetorial (SVG)** de geometrias de detectores, **Event Display (`HIT`/`ESD`)**, navegador de arquivos JSON de geometria e exportador vetorial **PDF/SVG/PNG** (com cotas em LaTeX) do framework Lorenzetti.

Servido em **processo único FastAPI** sem necessidade de Node.js/npm, com suporte a Light/Dark Mode e **Theme Studio** (`--dev-theme` / `--theme`).

---

## Como Executar

### 1. Modo Interativo (FastAPI + Three.js WebGL)

A passagem do JSON de geometria (`-i`) é opcional — você pode abrir o GeoView direto e navegar até o arquivo de geometria pelo botão de diretório na interface:

```bash
geoview.py --port 8050
```

Ou carregando geometria e eventos (`HIT` ou `ESD`) diretamente pela CLI:

```bash
geoview.py -i build/data/GALTIC/galtic_v3_geometry.json -e DATA/ESD/Zee.ESD.root --port 8050
```

Com o **Theme Studio** habilitado para customizar cores e exportar tema JSON:

```bash
geoview.py --port 8050 --dev-theme
```

- **GeoView UI:** `http://127.0.0.1:8050`
- **API Swagger:** `http://127.0.0.1:8050/docs`

### 2. Exportação Vetorial Headless (PDF / SVG / PNG)

```bash
geoview.py -i build/data/GALTIC/galtic_v3_geometry.json --export-pdf detector_rz.pdf --view rz
```

---

## Testes Unitários

```bash
python3 viewers/geoview/tests/test_clean_architecture.py -v
```
