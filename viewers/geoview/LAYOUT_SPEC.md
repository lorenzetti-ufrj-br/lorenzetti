# Lorenzetti GeoView — UI & Layout Specification (`LAYOUT_SPEC.md`)

> **Documento de referência normativa:** toda evolução, nova tela ou componente do `visualizer/` deve seguir estritamente esta especificação para preservar o padrão **Viewport-First (CERN Phoenix)** combinado com a identidade visual do **`moda-hub`**.

---

## 1. Princípios Invioláveis de Layout

1. **Viewport-First (~94% da tela):** o canvas 3D (Three.js WebGL) ou 2D (SVG) é sempre o elemento dominante ocupando `100%` da área útil (`gv-stage`), sem margens externas, sem scroll de página (`overflow: hidden`) e **sem KPI cards acima do viewport**.
2. **Controles não espremem o viewport:** qualquer painel de configuração (`Controles`, `Cores`, `Eventos`, `Exportar`) abre como **Drawer retrátil em overlay translúcido** sobre o canto direito do canvas — fechado por padrão ao abrir a aplicação.
3. **Zero cores hex hardcoded em JS/HTML:** toda estilização de superfície, texto e borda usa **CSS custom properties** com suporte obrigatório a **Light Mode** e **Dark Mode** (`[data-bs-theme="light" | "dark"]`).
4. **Processo único:** o backend FastAPI serve tanto `/api/*` quanto a SPA em `/` na mesma porta (`8050`), sem dependência de Node.js/npm.

---

## 2. Anatomia Geométrica da Tela (Dimensões & Z-Index)

```text
┌────┬───────────────────────────────────────────────────────────────────────────────────┐
│    │ GEOVIEW  [3D] [2D R-Z] [2D X-Y]       [GALTIC v1 · 34 vols] [Evt] [☾]             │ ← Topbar (48px, z:1040)
│ ▣  ├───────────────────────────────────────────────────────────────────────────────────┤
│ ↔  │                                                                                   │
│ ◎  │                                                                 ┌───────────────┐ │
│ ── │                        gv-stage (Full-Bleed)                    │  gv-drawer    │ │
│ ⚙  │                    top: 48px | bottom: 28px                     │  (310px, z:40)│ │
│ ◈  │                    left: 56px | right: 0                        │  fechado por  │ │
│ ∿  │                                                                 │  padrão       │ │
│ ⎙  │                                                                 └───────────────┘ │
│    │                  ┌──────────────────────────────────────────┐                     │
│    │                  │ [⇄ Alinhar][↺ Reset][✂ Axial][# Grade][⚙][⬇ PDF] │ ← Dock (z:30)
│    │                  └──────────────────────────────────────────┘                     │
├────┴───────────────────────────────────────────────────────────────────────────────────┤
│ GALTIC v1 · 34 vols · Wedge 270° · Opacidade 70%      │ Three.js WebGL · Mouse / Setas │ ← Statusbar (28px, z:1040)
└────────────────────────────────────────────────────────────────────────────────────────┘
  ▲
  Rail (56px, z:1050)
```

| Zona | Classe CSS | Dimensão Fixa | Posicionamento | `z-index` |
|---|---|---|---|---|
| **Icon Rail** | `.gv-rail` | `width: 56px`, `height: 100vh` | `fixed`, `inset: 0 auto 0 0` | `1050` |
| **Topbar** | `.gv-topbar` | `height: 48px` | `fixed`, `top: 0; left: 56px; right: 0` | `1040` |
| **Status Bar** | `.gv-statusbar` | `height: 28px` | `fixed`, `bottom: 0; left: 56px; right: 0` | `1040` |
| **Viewport Stage** | `.gv-stage` | `calc(100vw - 56px)` × `calc(100vh - 76px)` | `fixed`, `top: 48px; bottom: 28px; left: 56px; right: 0` | `1` |
| **Hover Tooltip** | `.hover-tooltip` | Auto | `absolute` dentro de `#stage-3d` | `25` |
| **Floating Dock** | `.gv-dock` | `bottom: 14px`, centralizado | `absolute`, `left: 50%; transform: translateX(-50%)` | `30` |
| **Overlay Drawer** | `.gv-drawer` | `width: 310px`, `top/right/bottom: 12px` | `absolute` dentro de `.gv-stage` | `40` |

---

## 3. Design System & Tokens de Cor (Alinhado ao `moda-hub`)

Definidos em [geoview.css](file:///home/joao.pinto/git_repos/lorenzetti/visualizer/python/interfaces/web/css/geoview.css):

| Token | Light Mode (`light`) | Dark Mode (`dark`) | Uso |
|---|---|---|---|
| `--bg-main` | `#F7FAFC` | `#001C33` | Fundo do stage 3D/2D |
| `--bg-card` | `#FFFFFF` | `#0E2942` | Topbar e Status bar |
| `--bg-glass` | `rgba(255, 255, 255, .92)` | `rgba(14, 41, 66, .92)` | Dock flutuante e Drawer (`backdrop-filter: blur(10–12px)`) |
| `--border-light` | `#DEE2E6` | `#223548` | Bordas sutis de 1px |
| `--text-main` | `#212529` | `#EAF0F6` | Texto principal |
| `--text-muted` | `#495057` | `#93A2B2` | Status bar e textos auxiliares |
| Rail Gradient | `#0E2942 → #001C33` | `#0E2942 → #001C33` | Fundo fixo do Icon Rail |
| Active Pill | `#1677ff → #0d6efd` | `#1677ff → #0d6efd` | Botão ativo no Rail |
| `--color-success` | `#1FA971` | `#1FA971` | Badge do detector carregado |
| `--color-secondary` | `#00A3E0` | `#00A3E0` | Badge de evento e hover do dock |

---

## 4. Contrato de Cada Zona

### 4.1 Topbar (`.gv-topbar`)
- **Esquerda:** marca `GEOVIEW` + grupo de abas de vista (`3D`, `2D R-Z`, `2D X-Y`).
- **Direita:** badge do detector (`<detector> v<ver> · <N> vols`), badge de evento (`HIT`/`ESD`, visível apenas quando carregado) e botão alternador Light/Dark (`bi-moon` / `bi-sun`).

### 4.2 Icon Rail (`.gv-rail`)
Dividido em dois blocos separados por `<hr class="rail-sep">`:
1. **Seletores de Vista (`data-view`):** `bi-box` (`3D`), `bi-arrows-expand` (`2D R-Z`), `bi-bullseye` (`2D X-Y`).
2. **Gavetas Retráteis (`data-drawer`):** `bi-activity` (`HIT / ESD Events`, abre no drawer esquerdo) e `bi-file-earmark-arrow-down` (`Export`, abre no drawer direito). O drawer de `Controls & Appearance` abre na direita pelo botão `Controls` do Floating Bottom Dock, permitindo manter **Events (esquerda)** e **Controls (direita)** abertos simultaneamente.

### 4.3 Floating Bottom Dock (`.gv-dock`)
Pílula translúcida (`border-radius: 999px`) centralizada na base do viewport com ações de 1 clique:
- `Alinhar` (`bi-distribute-horizontal`) — alinha o detector no eixo horizontal.
- `Reset` (`bi-arrow-counterclockwise`) — restaura a câmera padrão.
- `Axial` (`bi-scissors`) — alterna corte $Z \ge 0$.
- `Grade` (`bi-grid-3x3`) — alterna grade $(\eta, \phi)$.
- `Controles` (`bi-sliders`) — abre/fecha o drawer unificado de controles e aparência.
- `PNG` / `PDF` (`bi-download`, destaque primário) — baixa **PNG em alta resolução (DPI configurável)** na vista 3D ou **PDF vetorial** nas vistas 2D (`R-Z` / `X-Y`).

### 4.4 Overlay Drawer (`.gv-drawer`)
- **Estado inicial:** oculto (`d-none`) para maximizar o 3D.
- **Fechamento:** botão `×`, clique repetido no ícone do rail, ou tecla **`Esc`**.
- **Painéis internos:**
  - `panel-controls`: drawer unificado com os controles da vista ativa (`ctrl-3d`, `ctrl-rz` ou `ctrl-xy`), **opacidade global**, presets de cor (`ATLAS Official`, `Classic Blue`, `Paper`, `P&B`) e lista expansível de subsistemas/módulos com color picker, hachura/degradê, **opacidade por grupo/módulo** e checkbox de visibilidade.
  - `panel-events`: campo para carregar `.root` (`HIT`/`ESD`) + energia total e top 10 células.
  - `panel-export`: suporta **PDF Vetorial (LaTeX)**, **SVG** e **PNG com controle de DPI (`150`–`2000` DPI)** em todas as vistas (**3D**, **2D R-Z** e **2D X-Y**), com padrão **PNG** no 3D e **PDF** no 2D, além de página, título, fundo transparente e legenda.

### 4.5 Status Bar (`.gv-statusbar`)
- **Esquerda (`#status-left`):** resumo dinâmico da vista ativa (ex.: `GALTIC v1 · 34 vols · Wedge 270° · Opacidade 70%`).
- **Direita (`#status-right`):** dica fixa de navegação (`Three.js WebGL · Mouse: orbitar/zoom · Setas: mover`).

---

## 5. Regras de Interação Obrigatórias

- **3D (`view_3d.js`):** mouse orbita/zoom (`OrbitControls` com damping), setas do teclado deslocam a câmera, hover exibe tooltip com nome/grupo/$R$/$Z$ do volume via raycasting.
- **2D R-Z (`view_2d.js`):** arrastar qualquer label diretamente com o mouse; clique duplo edita o texto inline.
- **2D X-Y (`view_2d.js`):** proporção isotrópica `1:1` rigorosa com slider contínuo de fatia $Z$ e atalhos (`Barril`, `EMEC`, `HEC`, `FCAL`).
