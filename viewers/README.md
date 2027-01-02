# Lorenzetti Web Viewers (`viewers/`)

Aplicações web interativas do framework Lorenzetti (FastAPI + SPA leve, sem Node.js), compartilhando o mesmo design system, suporte a Light/Dark Mode e **Theme Studio** (`--dev-theme` / `--theme`).

## Aplicações

| Viewer | CLI | Descrição |
| :--- | :--- | :--- |
| **[GeoView](geoview/README.md)** | `geoview.py` | Visualizador 3D WebGL (Three.js) e 2D Vetorial (SVG `R-Z` / `X-Y`) de geometrias de detectores, Event Display (`HIT`/`ESD`), navegador de JSON de geometria e exportação vetorial PDF/SVG/PNG. |
| **[ProdView](prodview/README.md)** | `prodview.py` ou `prod_manager.py monitor` | Monitor web estilo BigPanDA-lite para campanhas SLURM do `prod_manager`, com tabela colorida de progresso, Auto-Scout, navegador de diretórios do host, Job Inspector e ações de retry/cancel. |

## Execução Rápida

```bash
# GeoView (geometria opcional — pode escolher o JSON direto na interface)
geoview.py --port 8050

# ProdView (diretório opcional — pode apontar a pasta de campanhas na interface)
prodview.py --port 8060
```
