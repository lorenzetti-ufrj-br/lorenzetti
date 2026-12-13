# Proposta de Arquitetura, Estilo Visual e Telas — Lorenzetti GeoView (`visualizer/`)

> **Referência arquitetural e visual:** esta proposta adota integralmente o padrão **Clean Architecture + Multipage Dash 3** e o **Design System** de [`moda-hub`](file:///home/joao.pinto/git_repos/moda-hub/src/moda_hub) (`domain/` → `application/` → `interfaces/api/` + `interfaces/dashboard/`), substituindo o frontend JavaScript manual por **100% Python (Dash 3 + `dash-bootstrap-components` + Plotly + FastAPI + Pydantic + Typer + Rich)**.

---

## 1. Identidade Visual & Design System (Fiel ao `moda-hub`)

Todos os componentes utilizam **exclusivamente CSS tokens** (zero cores hex hardcoded em Python), suportando **Light Mode** e **Dark Mode** com alternância instantânea na topbar (`[data-bs-theme="light" | "dark"]`), exatamente como em [`moda.css`](file:///home/joao.pinto/git_repos/moda-hub/src/moda_hub/interfaces/dashboard/assets/moda.css).

### 1.1 Paleta de Cores (Tokens CSS)

| Token | Light Mode (`data-bs-theme="light"`) | Dark Mode (`data-bs-theme="dark"`) | Uso |
|---|---|---|---|
| `--color-primary` | `#0E2942` (Azul Marinho) | `#001C33` (Azul Profundo) | Cor institucional, cabeçalhos, botões primários |
| `--color-secondary` | `#00A3E0` (Ciano) | `#13B6F0` (Ciano Claro) | Destaques interativos, links, foco |
| `--bg-main` | `#F7FAFC` | `#001C33` | Fundo principal da área de conteúdo |
| `--bg-card` | `#FFFFFF` | `#0E2942` | Fundo de cards, painéis de controle e gráficos |
| `--border-light` | `#DEE2E6` | `#223548` | Bordas sutis de cards e tabelas |
| `--text-main` | `#212529` | `#EAF0F6` | Texto principal |
| `--text-muted` | `#495057` | `#93A2B2` | Subtítulos, labels secundários, unidades |
| `--sidebar-grad-start/end` | `#0E2942` → `#001C33` | `#0E2942` → `#001C33` | Gradiente vertical da sidebar fixa |
| `--nav-active-start/end` | `#1677ff` → `#0d6efd` | `#1677ff` → `#0d6efd` | Item ativo na sidebar com sombra suave |
| `--color-success` | `#1FA971` (`-soft`: 15% alpha) | `#1FA971` (`-soft`: 15% alpha) | Detector carregado, exportação concluída, `HIT`/`ESD` ativo |
| `--color-warning` | `#F4B740` (`-soft`: 15% alpha) | `#F4B740` (`-soft`: 15% alpha) | Aviso (ex.: nenhum evento carregado, corte ativo) |
| `--color-danger` | `#D64545` (`-soft`: 15% alpha) | `#D64545` (`-soft`: 15% alpha) | Erro de leitura/exportação |
| `--radius-card` | `12px` | `12px` | Bordas arredondadas de cards e containers |

### 1.2 Ícones & Componentes Reutilizáveis (`dbc.icons.BOOTSTRAP`)

Carregados via `external_stylesheets=[dbc.themes.BOOTSTRAP, dbc.icons.BOOTSTRAP]`:
- **`kpi_card(title, value, subtitle, color, icon)`**: cards de resumo no topo das telas (mesmo estilo `metric-title` / `metric-value` do `moda-hub`).
- **`status_badge((modifier, label))`**: pílulas de status `.sensor-badge-{healthy|warning|critical|neutral}` (ex.: `GALTIC v1`, `HIT Loaded`, `Solenoid ON`).
- **`alert(kind, children, title=...)`**: alertas inline `.moda-alert-{success|warning|danger}`.
- **`empty_state(icon, title, subtitle)`**: tela vazia limpa quando um recurso opcional (ex.: arquivo `HIT`/`ESD`) não foi carregado.

---

## 2. Shell Global da Aplicação (`geoview-shell`)

Segue exatamente a geometria do `moda-shell`:
- **Sidebar fixa à esquerda (`200px`):**
  - Topo: logo **`GEOVIEW`** (`font-size: 1.8rem`, `font-weight: 800`, centralizado) + subtítulo `LORENZETTI`.
  - Menu vertical (`dbc.Nav`) gerado automaticamente de `dash.page_registry` ordenado por `order`:
    1. `bi-box` — **3D View** (`/`)
    2. `bi-arrows-expand` — **2D R-Z** (`/rz`)
    3. `bi-bullseye` — **2D X-Y** (`/xy`)
    4. `bi-palette` — **Cores & Módulos** (`/colors`)
    5. `bi-activity` — **Eventos HIT/ESD** (`/events`)
    6. `bi-file-earmark-pdf` — **Exportar PDF** (`/export`)
  - Rodapé fixo (`margin-top: auto`): botão rápido **`Exportar PDF`** (`bi-download`) que dispara o download da vista atual em 1 clique.
- **Topbar fixa (`80px`):**
  - Esquerda: título dinâmico da página ativa (`#topbar-title`).
  - Direita (`geoview-topbar-actions`):
    - Badge do detector carregado (ex.: `GALTIC v1` ou `ATLAS v1`, verde `healthy`).
    - Badge/seletor rápido de evento (`◀ Evt 0 / 5 ▶`) quando `-e <file.root>` está ativo.
    - Versão (`v1.0`).
    - Botão **Light / Dark Mode** (`bi-moon` / `bi-sun`, `.bt-theme-mode`).

```text
┌──────────────┬─────────────────────────────────────────────────────────────────────────────┐
│   GEOVIEW    │  View 2D Longitudinal (R-Z)     [GALTIC v1] [◀ Evt 0/5 ▶]  v1.0   [☾]      │ ← Topbar (80px)
├──────────────┼─────────────────────────────────────────────────────────────────────────────┤
│ ▣ 3D View    │ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐         │
│ ↔ 2D R-Z   ◄ │ │ Volumes: 42  │ │ R_max: 4.25m │ │ L_Z: 12.2 m  │ │ Células: 148 │         │ ← KPI Cards
│ ◎ 2D X-Y     │ └──────────────┘ └──────────────┘ └──────────────┘ └──────────────┘         │
│ ◈ Cores      │ ┌────────────────────────────────────────────────────┬────────────────────┐ │
│ ∿ Eventos    │ │                                                    │  Opções da Vista   │ │
│ ⎙ Exportar   │ │           dcc.Graph (Plotly Interativo)            │  ────────────────  │ │
│              │ │   • Zoom / Pan / Reset nativos                     │  Simetria:         │ │
│              │ │   • Labels e cotas arrastáveis com o mouse         │  [Metade Sup   ▾]  │ │
│              │ │   • Clique duplo para editar texto inline          │  [✓] Grade η×φ     │ │
│              │ │   • Células pintadas com clip estrito + Colorbar   │  [✓] Raios η       │ │
│              │ │                                                    │  [✓] Solenoide     │ │
│              │ │                                                    │  [+ Novo Texto]    │ │
│              │ │                                                    │  [+ Nova Cota]     │ │
│ ──────────── │ │                                                    │  [↺ Reset Layout]  │ │
│ [⬇ PDF Ráp.] │ └────────────────────────────────────────────────────┴────────────────────┘ │
└──────────────┴─────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Detalhamento Completo de Cada Tela e suas Opções

### Tela 1 — `3D View` (`pages/view_3d.py`, `path="/"`, `icon="box"`)
Visualização interativa tridimensional do detector (WebGL via `go.Mesh3d` + `go.Scatter3d`).

- **KPI Cards (topo):** Total de Volumes Visíveis, Subsistemas Ativos, Modo de Corte (`Wedge` / `Full`), Energia Total do Evento (se `HIT`/`ESD` carregado).
- **Área Principal (9 colunas):** `dcc.Graph` 3D com suporte a rotação, zoom, pan e **setas do teclado** (via `clientside_callback` leve ou botões de navegação lateral/vertical no painel).
- **Painel Lateral de Opções (3 colunas, `dbc.Card`):**
  - **Câmera & Alinhamento:**
    - Botão **`Alinhar Horizontal`** (`bi-distribute-horizontal`) — coloca o eixo $Z$ perfeitamente horizontal.
    - Presets rápidos: `Isométrica`, `Lateral (R-Z)`, `Frontal (X-Y)`, `Reset`.
  - **Cortes & Transparência:**
    - Slider **Abertura Wedge ($\Delta\phi$):** `15°` a `360°` (padrão `270°` para revelar o interior).
    - Switch **Corte Axial ($Z \ge 0$)** (`bi-scissors`).
    - Slider **Transparência (Opacidade):** `5%` a `100%` (padrão `55%` quando evento está ativo).
  - **Overlays Científicos:**
    - Switch **Grade $(\eta, \phi)$ 3D** (linhas de segmentação no barril e forward).
    - Switch **Mostrar Células de Evento (`HIT`/`ESD`)** + legenda colorbar de energia.
    - Switch **Destacar `DM::Solenoid`** (campo magnético).
  - **Exportação:**
    - Botão **`Exportar PDF 3D (Posição Atual)`** — captura `relayoutData["scene.camera"]` e gera PDF vetorial exatamente do ângulo escolhido pelo usuário.

---

### Tela 2 — `2D R-Z` (`pages/view_rz.py`, `path="/rz"`, `icon="arrows-expand"`)
Corte longitudinal $R \times Z$ com edição interativa de anotações e cotas técnicas para artigos/teses.

- **KPI Cards (topo):** $R_{\max}$ (mm), $L_Z$ (mm), Subsistemas no Corte, Células Ativas no Evento.
- **Área Principal (9 colunas):** `dcc.Graph` 2D com `config={"editable": True, "edits": {"annotationPosition": True, "annotationText": True, "annotationTail": True}}` — o usuário **arrasta qualquer texto ou seta de cota diretamente com o mouse** e edita textos com clique simples.
- **Painel Lateral de Opções (3 colunas, `dbc.Card`):**
  - **Geometria & Simetria:**
    - Radio/Select **Simetria:** `Quadrante (+R, +Z)`, `Metade Superior (+R, ±Z)`, `Completo (±R, ±Z)`.
    - Switch **Grade de Células** (barril + forward com granularidade controlada).
    - Switch **Raios de $\eta$** (`0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.2, 4.9`).
    - Switch **Destaque `DM::Solenoid`**.
  - **Evento (`HIT`/`ESD`):**
    - Switch **Pintar Células** (com clip estrito aos limites geométricos — zero vazamento).
    - Select **Escala da Colorbar:** `Logarítmica` / `Linear`.
  - **Anotações & Cotas (Editor):**
    - Botão **`+ Adicionar Texto`** (`bi-type`) — insere nova annotation editável/arrastável.
    - Botão **`+ Adicionar Cota`** (`bi-rulers`) — insere cota dimensional ($R_{\max}$, $L_Z$, raio interno/externo em LaTeX).
    - Switch **Mostrar Cotas Automáticas** ($R_{\max}$, $L_Z$).
    - Botões **`Salvar Layout`** (`bi-save`) e **`Resetar Layout`** (`bi-arrow-counterclockwise`).

---

### Tela 3 — `2D X-Y` (`pages/view_xy.py`, `path="/xy"`, `icon="bullseye"`)
Corte transversal $X \times Y$ em qualquer fatia longitudinal $Z$.

- **KPI Cards (topo):** Posição $Z$ Atual (mm), Camadas Interceptadas, Raio Externo da Fatia, Células na Fatia.
- **Área Principal (9 colunas):** `dcc.Graph` 2D com `scaleanchor="x"` (proporção 1:1 rigorosa), células pintadas como **setores anulares exatos** (nunca bolinhas), colorbar lateral e annotations arrastáveis.
- **Painel Lateral de Opções (3 colunas, `dbc.Card`):**
  - **Seleção da Fatia $Z$:**
    - Slider contínuo $Z$ (`-6500 mm` a `+6500 mm`).
    - Botões de atalho: `Barril (Z=0)`, `EMEC (3900)`, `HEC (4500)`, `FCAL (4900)`.
  - **Overlays:**
    - Switch **Grade $\phi$** (divisões azimutais).
    - Switch **Pintar Células (Setores Anulares)** + **Escala (`Log` / `Linear`)**.
    - Switch **Cotas Radiais ($R_{\text{in}}$, $R_{\text{out}}$)**.
  - **Anotações:** `+ Adicionar Texto`, `Salvar Layout`, `Resetar Layout`.

---

### Tela 4 — `Cores & Módulos` (`pages/colors.py`, `path="/colors"`, `icon="palette"`)
Gerenciamento centralizado de paletas, cores por grupo, cores individuais e visibilidade (sincronizado globalmente via `store-theme`).

- **Barra Superior de Presets (`dbc.Card`):**
  - Botões com preview de paleta: `ATLAS Classic`, `Paper Clean (Artigo)`, `Grayscale (P&B)`, `High Contrast Dark`.
  - Botões: **`Resetar Cores`** e **`Exportar/Importar Tema JSON`**.
- **Grade de Cards por Subsistema (`dbc.Row` com 2 colunas):**
  - Um `dbc.Card` para cada grupo detectado (`EMB`, `EMEC`, `TILE`, `HEC`, `FCAL`, `Solenoid`, `Cryostat`, `Cracks`, `Tracker`):
    - **Cabeçalho do Card:** Badge do grupo + **Color Picker do Grupo** (altera todos os volumes do grupo de uma vez) + **Switch Visível/Oculto** (`bi-eye` / `bi-eye-slash`).
    - **Corpo Expansível (`dbc.Accordion` / lista):** lista de volumes individuais (ex.: `EMB_PS`, `EMB_1`, `EMB_2`, `EMB_3`), cada um com:
      - Color Picker individual (override do grupo).
      - Switch de visibilidade individual.
      - Resumo rápido de dimensões ($R_{\min}$–$R_{\max}$, $|Z|$).

---

### Tela 5 — `Eventos HIT/ESD` (`pages/events.py`, `path="/events"`, `icon="activity"`)
Inspeção e controle dos arquivos `HIT.root` ou `ESD.root` injetados na sessão.

- **Quando nenhum arquivo ROOT foi passado:** exibe `empty_state("activity", "Nenhum arquivo HIT/ESD carregado", "Inicie com: geoview.py -i geo.json -e Zee.ESD.root")` + campo para carregar um caminho `.root` em tempo real.
- **Quando carregado:**
  - **KPI Cards (topo):** Evento Atual (`idx / total`), Tipo (`HIT` / `ESD`), Células Acima do Corte, Energia Total ($E_{\text{tot}}$ em GeV).
  - **Painel de Controles (`dbc.Card`):**
    - Navegação: `⏮ Primeiro`, `◀ Anterior`, input numérico do evento, `▶ Próximo`, `⏭ Último`.
    - Slider/Input **Limiar Mínimo de Energia ($E > \text{MeV}$)** (padrão `50 MeV`).
    - Select **Escala de Cor:** `Logarítmica` / `Linear` + Select **Colormap:** `Inferno`, `Viridis`, `Plasma`, `Hot`.
    - Filtro de **Subsistema** (ex.: mostrar apenas `EMB`, apenas `TILE`, ou `Todos`).
  - **Tabelas de Inspeção (2 cards lado a lado):**
    - **Top Células Energéticas:** tabela ordenada por energia (`Layer`, `η`, `φ`, `E [MeV]`, `E_T [MeV]`).
    - **Seeds / Truth Particles:** lista de seeds do evento (`id`, `η`, `φ`, `E_T [GeV]`).

---

### Tela 6 — `Exportar PDF` (`pages/export.py`, `path="/export"`, `icon="file-earmark-pdf"`)
Central dedicada de impressão vetorial para artigos, apresentações e documentação técnica.

- **Layout em 2 Colunas:**
  - **Esquerda — Configurações de Exportação (`dbc.Card`):**
    - **Vista:** `2D Longitudinal (R-Z)`, `2D Transversal (X-Y)`, `3D (Câmera Atual)` ou `Relatório Completo (3 páginas: R-Z + X-Y + 3D)`.
    - **Formato:** `PDF Vetorial (LaTeX)`, `SVG Vetorial`, `PNG (600 DPI)`.
    - **Tamanho da Página:** `A4 Paisagem`, `A4 Retrato`, `Slide 16:9`, `Compacto (Coluna de Artigo)`.
    - **Opções de Acabamento:**
      - Switch **Fundo Transparente** (ideal para slides).
      - Switch **Incluir Legenda de Subsistemas**.
      - Switch **Incluir Cotas em LaTeX** ($R_{\max}$, $L_Z$).
      - Switch **Incluir Evento Atual + Colorbar**.
      - Input **Título Customizado da Figura**.
    - Botão primário **`Gerar e Baixar Arquivo`** (`bi-download`) + `dcc.Download`.
  - **Direita — Preview & Resumo (`dbc.Card`):**
    - Resumo do estado atual que será exportado (detector, paleta ativa, quantidade de labels/cotas customizadas, câmera 3D capturada, evento ativo) + alerta de status após o download.

---

## 4. Arquitetura de Pastas (`visualizer/`, 100% `snake_case`)

```text
visualizer/
├── CMakeLists.txt
├── scripts/
│   └── geoview.py                        # CLI Typer + Rich (API + Dashboard ou --export-pdf)
├── python/
│   ├── __init__.py                       # launch_visualizer, export_vector_pdf
│   ├── domain/                           # Modelos Pydantic puros (zero I/O)
│   │   ├── geometry.py                   # VolumeBounds, SubsystemGroup, classify_volume_group
│   │   ├── drawing.py                    # DrawingConfig, ColorTheme, LabelItem, DimensionItem, Camera3DConfig
│   │   ├── event.py                      # EventCell, EventSeed, EventPayload
│   │   └── palettes.py                   # COLOR_PRESETS
│   ├── application/                      # Serviços de negócio
│   │   ├── geometry_service.py           # Carrega JSON + agrupa subsistemas
│   │   ├── event_service.py              # Lê HIT/ESD ROOT (CollectionTree)
│   │   ├── drawing_service.py            # Auto-layout de labels e cotas
│   │   └── export_service.py             # Motor Matplotlib Agg 100% vetorial (PDF/SVG/PNG + LaTeX)
│   └── interfaces/
│       ├── api/                          # FastAPI (espelhando moda_hub/interfaces/api/)
│       │   ├── app.py
│       │   ├── schemas.py
│       │   └── routers/                  # geometry.py, events.py, export.py, layouts.py
│       └── dashboard/                    # Dash 3 Multipage (espelhando moda_hub/interfaces/dashboard/)
│           ├── app.py                    # Shell (sidebar + topbar + theme toggle + stores)
│           ├── settings.py               # DashboardSettings (env_prefix="GEOVIEW_")
│           ├── api_client.py             # GeoViewApi (httpx -> FastAPI)
│           ├── components.py             # kpi_card, status_badge, alert, empty_state, theme_card
│           ├── figures_3d.py             # go.Figure 3D
│           ├── figures_2d.py             # go.Figure 2D R-Z e X-Y
│           ├── assets/
│           │   └── geoview.css           # Tokens CSS fiéis ao moda.css (Light + Dark)
│           └── pages/
│               ├── view_3d.py
│               ├── view_rz.py
│               ├── view_xy.py
│               ├── colors.py
│               ├── events.py
│               └── export.py
└── tests/
    ├── test_domain_and_services.py
    ├── test_api_routers.py
    └── test_dashboard_figures.py
```

---

## 5. Plano de Implementação Incremental

1. **Fase 1 (Base & API):** criar `domain/`, `application/` (reaproveitando o motor vetorial e o leitor `HIT`/`ESD` já validados) e `interfaces/api/` (FastAPI).
2. **Fase 2 (Design System & Shell):** criar `interfaces/dashboard/assets/geoview.css` (tokens exatos do `moda.css`), `components.py` (`kpi_card`, `status_badge`, `alert`, `empty_state`) e `app.py` (shell com sidebar, topbar, light/dark toggle e `dcc.Store`s).
3. **Fase 3 (Páginas & Gráficos):** implementar `figures_3d.py`, `figures_2d.py` e as 6 páginas (`view_3d`, `view_rz`, `view_xy`, `colors`, `events`, `export`).
4. **Fase 4 (CLI & Testes):** conectar `geoview.py` para subir API + Dashboard e validar com testes unitários.
