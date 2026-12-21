# Proposta de Arquitetura de Testes & CI/CD — Lorenzetti (`TESTS.md`)

> **Princípio central (*Single Source of Truth*):** toda a lógica da cadeia de reconstrução fica centralizada em **`tests/reco_tests.py`**, que pode ser executado **completo** (`--stage all`, via `make test`) ou **estágio por estágio** (`--stage <nome>`), sendo chamado diretamente por cada nó do grafo DAG em `.github/workflows/reco_sequence.yml`.

---

## 1. Estrutura de Arquivos Proposta

### Por que manter um `tests/CMakeLists.txt` minimalista e modularizar em `python/` + `scripts/`?
Em vez de concentrar todos os 20+ estágios e validadores EDM em um único arquivo monolítico, adotamos o **mesmo padrão modular dos demais pacotes do Lorenzetti** (`python/` + `scripts/` + `CMakeLists.txt` de 3 linhas):

```cmake
# Lorenzetti Tests package & CLI commands
gaugi_install_python_modules(${CMAKE_CURRENT_SOURCE_DIR}/python lzt_tests)
gaugi_install_scripts_modules(${CMAKE_CURRENT_SOURCE_DIR}/scripts tests)
```

Removemos todo o legado (`ci_tests/`, `tests/test_reco/`, `tests/test_units/`), mantendo `add_subdirectory( tests )` no `CMakeLists.txt` raiz:

```text
lorenzetti/
├── Makefile                              # Alvo único: `make test`
├── CMakeLists.txt                        # Mantém `add_subdirectory( tests )`
├── tests/
│   ├── CMakeLists.txt                    # Instala módulo `lzt_tests` e CLIs `reco_tests.py` / `unit_tests.py`
│   ├── README.md                         # Documentação completa em inglês
│   ├── python/                           # Biblioteca modular (~40–70 linhas por arquivo)
│   │   ├── __init__.py
│   │   ├── registry.py                   # RunContext, StageSpec, STAGES, @stage, run_cmd
│   │   ├── validators/                   # Validadores EDM & física reutilizáveis
│   │   │   ├── __init__.py
│   │   │   ├── metadata.py               # verify_metadata_unique (ciclo ;1 único, Detector, Flags)
│   │   │   ├── evt.py                    # verify_evt (cinemática + regras por processo)
│   │   │   ├── hit.py                    # verify_hit_file, verify_merge_energy
│   │   │   ├── esd.py                    # verify_esd_links (CaloCell <-> CaloDetDescriptor)
│   │   │   ├── aod.py                    # verify_aod_links_and_physics (Egamma/Cluster/Rings/shower shapes)
│   │   │   └── persistence.py            # verify_ntuple_parquet (ROOT NTUPLE + Parquet Arrow metadata)
│   │   └── stages/                       # Estágios agrupados por etapa (auto-registrados via @stage)
│   │       ├── __init__.py               # Importa todos os módulos para popular STAGES
│   │       ├── generators.py             # generation, gen_minbias, gen_jets, gen_single, gen_overlapped_zee + verify_evt_*
│   │       ├── simulation.py             # simulation, verify_hit, merge, verify_merge
│   │       ├── digitization.py           # digitization, verify_esd
│   │       ├── reconstruction.py         # reconstruction, verify_aod
│   │       └── persistence.py            # ntuple, parquet, verify_ntuple_parquet
│   └── scripts/
│       ├── unit_tests.py                 # Comando padrão: descobre e roda todos os 32 test_*.py
│       └── reco_tests.py                 # Comando padrão (~50 linhas): CLI Typer + tabela Rich
└── .github/workflows/
    ├── ci.yml                            # Build + `make test`
    └── reco_sequence.yml                 # Grafo DAG segmentado chamando `reco_tests.py --stage <X>`
```

---

## 2. Entrada Única no `Makefile`

Um único alvo **`make test`** executa a suíte unitária seguida da sequência completa de reconstrução (padrão **`GALTIC v2`**):

```makefile
DETECTOR ?= GALTIC
VERSION ?= 2
NOV ?= 5
TEST_OUT_DIR ?= build/reco_tests_out

test:
	source build/lzt_setup.sh && unit_tests.py && reco_tests.py \
		--stage all \
		--detector $(DETECTOR) \
		--version $(VERSION) \
		--nov $(NOV) \
		--output-dir $(TEST_OUT_DIR)
```

---

## 3. Arquitetura Modular do `reco_tests.py`

### 3.1 Interface CLI (Comando Padrão — Typer + Rich)

```bash
# Run the full pipeline (equivalent to `make test`)
reco_tests.py --stage all --detector GALTIC --version 2 --nov 5

# List all registered stages and dependencies
reco_tests.py --list-stages

# Run a single stage (used by each node in reco_sequence.yml or local debugging)
reco_tests.py --stage generation   --output-dir build/reco_tests_out
reco_tests.py --stage verify_evt_zee --output-dir build/reco_tests_out
reco_tests.py --stage simulation   --output-dir build/reco_tests_out --threads 5
reco_tests.py --stage verify_hit   --output-dir build/reco_tests_out

# Run multiple stages in sequence
reco_tests.py -s digitization -s verify_esd -s reconstruction -s verify_aod
```

### 3.2 Exemplo de Implementação do Motor (`tests/scripts/reco_tests.py`)

```python
#!/usr/bin/env python3
"""Modular end-to-end reconstruction & EDM validation runner for Lorenzetti."""

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Tuple
import subprocess, time
import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(add_completion=False, help="Lorenzetti modular reconstruction test suite.")
console = Console()

@dataclass(frozen=True)
class RunContext:
    detector: str
    version: int
    nov: int
    threads: int
    out_dir: Path

    def path(self, name: str) -> Path:
        return self.out_dir / name

@dataclass(frozen=True)
class StageSpec:
    name: str
    fn: Callable[[RunContext], None]
    deps: Tuple[str, ...] = ()
    in_all: bool = True

STAGES: Dict[str, StageSpec] = {}

def stage(name: str, *, deps: Tuple[str, ...] = (), in_all: bool = True):
    """Decorator registering a test stage into STAGES."""
    def _wrap(fn: Callable[[RunContext], None]):
        STAGES[name] = StageSpec(name=name, fn=fn, deps=deps, in_all=in_all)
        return fn
    return _wrap

def run_cmd(cmd: List[str], ctx: RunContext, stage_name: str) -> None:
    """Execute a Lorenzetti CLI command and persist stdout/stderr to logs/<stage>.log."""
    log_dir = ctx.out_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"{stage_name}.log"
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    log_file.write_text(proc.stdout, encoding="utf-8")
    if proc.returncode != 0:
        tail = "\n".join(proc.stdout.splitlines()[-30:])
        raise RuntimeError(f"Stage '{stage_name}' failed (rc={proc.returncode}). Log tail:\n{tail}")
```

**Parâmetros CLI:**
| Flag | Default | Descrição |
|---|---|---|
| `--stage` (`-s`) | `["all"]` | Um ou mais estágios a executar (ou `all` para a cadeia principal completa) |
| `--detector` (`-d`) | `GALTIC` | Detector passado ao `simu_trf.py` |
| `--version` (`-v`) | `2` | Versão da geometria |
| `--nov` (`-n`) | `5` | Número de eventos de sinal |
| `--threads` (`-nt`) | `2` | Número de threads para simulação Geant4 |
| `--output-dir` (`-o`) | `build/reco_tests_out` | Diretório compartilhado de artefatos e logs |

### 3.2 Design Pythônico do Catálogo de Estágios (`RunContext` + `@stage`)

Em vez de um dicionário rígido ou cadeia de `if/elif`, `tests/reco_tests.py` usa um **registro declarativo via decorator `@stage`** combinado com um **`RunContext` imutável**:

```python
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, Tuple

@dataclass(frozen=True)
class RunContext:
    detector: str
    version: int
    nov: int
    threads: int
    out_dir: Path

    def path(self, name: str) -> Path:
        return self.out_dir / name

@dataclass(frozen=True)
class StageSpec:
    name: str
    fn: Callable[[RunContext], None]
    deps: Tuple[str, ...] = ()
    in_all: bool = True

STAGES: Dict[str, StageSpec] = {}

def stage(name: str, *, deps: Tuple[str, ...] = (), in_all: bool = True):
    """Registers a runnable stage into the global STAGES catalog."""
    def _wrap(fn: Callable[[RunContext], None]):
        STAGES[name] = StageSpec(name=name, fn=fn, deps=deps, in_all=in_all)
        return fn
    return _wrap

# Example of clean, typed stage definitions:
@stage("generation")
def stage_generation(ctx: RunContext) -> None:
    """Generate Zee EVT signal events."""
    run_cmd(["gen_zee.py", "--nov", str(ctx.nov), "-o", str(ctx.path("Zee.EVT.root"))], ctx, "generation")

@stage("verify_evt_zee", deps=("generation",))
def stage_verify_evt_zee(ctx: RunContext) -> None:
    """Verify Zee EVT kinematics and electron presence."""
    verify_evt(ctx.path("Zee.EVT.root"), expected_nov=ctx.nov, process="zee")
```

**Vantagens:**
- **Auto-registrável:** adicionar um novo teste/estágio é apenas escrever uma função decorada com `@stage(...)`.
- **`--list-stages` automático:** imprime todos os estágios disponíveis e suas dependências diretamente de `STAGES`.
- **Mesmo código para CLI (`--stage all`) e CI (`--stage <nome>`).**

### 3.3 Catálogo Completo de Estágios Registrados

| Estágio (`--stage`) | Ação / Comando | Entrada | Saída |
|---|---|---|---|
| `generation` | `gen_zee.py --nov <NOV> -o Zee.EVT.root` | — | `Zee.EVT.root` |
| `verify_evt_zee` | Valida `Zee.EVT.root` (`n_entries == NOV`, elétrons `\|pdg\| == 11`, cinemática finita) | `Zee.EVT.root` | `PASS/FAIL` |
| `gen_minbias` | `gen_minbias.py --nov 2 --pileup-per-bunch-crossing 1 --bc-id-start 0 --bc-id-end 0 --eta-max 2.5 -o mb.EVT.root` | — | `mb.EVT.root` |
| `verify_evt_minbias` | Valida `mb.EVT.root` (`n_entries == 2`, cinemática finita) | `mb.EVT.root` | `PASS/FAIL` |
| `simulation` | `simu_trf.py -i Zee.EVT.root -o Zee.HIT.root --detector <DET> --version <VER> -nt <T> --merge` | `Zee.EVT.root` | `Zee.HIT.root` |
| `verify_hit` | Valida `Zee.HIT.root`: `Metadata/` `;1` único, `n_entries == NOV`, `CaloHit` sem `NaN`/`Inf` | `Zee.HIT.root` | `PASS/FAIL` |
| `merge` | `simu_trf.py` (MinBias) + `merge_trf.py --pileup-files mb.HIT.root --pileup-avg 2 -o Zee.merged.HIT.root` | `Zee.HIT.root`, `mb.EVT.root` | `Zee.merged.HIT.root` |
| `verify_merge` | Valida `Zee.merged.HIT.root`: `Metadata/` `;1` único + energia total com pileup $\ge$ sinal | `Zee.merged.HIT.root` | `PASS/FAIL` |
| `digitization` | `digit_trf.py -i Zee.HIT.root -o Zee.ESD.root` *(autodetecção via `Metadata/`)* | `Zee.HIT.root` | `Zee.ESD.root` |
| `verify_esd` | Valida `Zee.ESD.root`: `Metadata/` `;1` único + links **`CaloCell` ↔ `CaloDetDescriptor`** | `Zee.ESD.root` | `PASS/FAIL` |
| `reconstruction` | `reco_trf.py -i Zee.ESD.root -o Zee.AOD.root` | `Zee.ESD.root` | `Zee.AOD.root` |
| `verify_aod` | Valida `Zee.AOD.root`: `Metadata/` + links **`Egamma` → `CaloCluster` → `CaloCell`** e **`CaloRings` → `CaloCluster`** + shower shapes | `Zee.AOD.root` | `PASS/FAIL` |
| `ntuple` | `ntuple_trf.py -i Zee.AOD.root -o Zee.NTUPLE.root` | `Zee.AOD.root` | `Zee.NTUPLE.root` |
| `parquet` | `parquet_trf.py -i Zee.AOD.root -o Zee.parquet` | `Zee.AOD.root` | `Zee.parquet` |
| `verify_ntuple_parquet` | Valida `Zee.NTUPLE.root` e `Zee.parquet` (incluindo `lorenzetti_metadata` no Arrow schema) | `NTUPLE`, `Parquet` | `PASS/FAIL` |
| `gen_jets` / `verify_evt_jets` | `gen_jets.py --nov 2 -o JF17.EVT.root` + validação `EVT` | — | `JF17.EVT.root` |
| `gen_single` / `verify_evt_single` | `gen_single.py -p Electron --eta-min 0 --eta-max 1.8 --nov 10 -o Electron.EVT.root` + validação `EVT` | — | `Electron.EVT.root` |
| `gen_overlapped_zee` / `verify_evt_overlapped_zee` | `gen_overlapped_zee.py --nov 5 -o OverlappedZee.EVT.root` + validação `EVT` | — | `OverlappedZee.EVT.root` |

- **`--stage all`** executa a cadeia principal em ordem com validação imediata após cada arquivo:
  `generation` → `verify_evt` → `gen_minbias` → `simulation` → `verify_hit` → `merge` → `verify_merge` → `digitization` → `verify_esd` → `reconstruction` → `verify_aod` → `ntuple` → `parquet` → `verify_ntuple_parquet`.
- Cada estágio grava seu log em `<output-dir>/logs/<stage>.log`, valida as saídas esperadas e exibe uma **tabela Rich** final com `Stage | Status | Time (s) | Artifact Size`.

---

## 3.3 Detalhamento das Validações Físicas, Cinemáticas e de Links EDM (Código)

### A. `verify_evt` — Validação de Arquivos `EVT` (`Zee`, `MinBias`, `JF17`, `Electron`, `OverlappedZee`)
Valida o `TTree` gerado pelo Pythia8/ParticleGun logo após a etapa de geração:
- Número de entradas igual a `NOV`.
- Cinemática física sem `NaN`/`Inf`: $E \ge |\vec{p}|$, $p_T > 0$, $|\phi| \le \pi$.
- Regras por processo:
  - `Zee.EVT.root`: pelo menos um elétron (`|pdg_id| == 11`) por evento.
  - `Electron.EVT.root`: exatamente 1 partícula por evento com `|pdg_id| == 11`.
  - `mb.EVT.root`: `bc_id` dentro do intervalo configurado.

```python
def verify_evt(filepath: str, expected_nov: int, process: str = "zee") -> None:
    """Validate EVT file entry count, finite kinematics, and process-specific particles."""
    import math, ROOT
    f = ROOT.TFile.Open(filepath, "READ")
    assert f and not f.IsZombie(), f"Invalid EVT file: {filepath}"
    tree = f.Get("particles") or f.Get("CollectionTree")
    assert tree and tree.GetEntries() == expected_nov, (
        f"Expected {expected_nov} events in {filepath}, got {tree.GetEntries() if tree else 0}"
    )
    for evt_idx in range(tree.GetEntries()):
        tree.GetEntry(evt_idx)
        n_elec = 0
        for p in getattr(tree, "p_pdg_id", []):
            if abs(int(p)) == 11:
                n_elec += 1
        for pt, eta, phi in zip(
            getattr(tree, "p_et", []), getattr(tree, "p_eta", []), getattr(tree, "p_phi", [])
        ):
            assert all(math.isfinite(x) for x in (pt, eta, phi)), f"NaN/Inf in event {evt_idx}"
            assert pt >= 0.0 and abs(phi) <= math.pi + 1e-3
        if process == "zee":
            assert n_elec >= 1, f"Event {evt_idx} has no electrons in {filepath}"
    f.Close()
```

### B. `verify_hit` / `verify_merge` — Validação de `HIT` e `HIT_Merged`
- `Metadata/` presente com **ciclo `;1` único** (zero duplicatas de `hadd`), `Detector == <DET>` e `Flags` preenchidos.
- `CollectionTree` com `n_entries == NOV`, `CaloHit` sem `NaN`/`Inf` e `hash > 0`.
- Em `verify_merge`: verifica que a soma de energia total em `Zee.merged.HIT.root` é $\ge$ `Zee.HIT.root` (confirmando sobreposição real do pileup).

```python
def verify_metadata_unique(filepath: str, expected_detector: str) -> dict:
    """Ensure Metadata/ exists with unique cycle ;1, expected detector, and populated Flags."""
    import ROOT
    from GaugiKernel.Metadata import read_root_metadata
    f = ROOT.TFile.Open(filepath, "READ")
    mdir = f.GetDirectory("Metadata")
    assert mdir, f"Missing Metadata/ directory in {filepath}"
    keys = [(k.GetName(), k.GetCycle()) for k in mdir.GetListOfKeys()]
    f.Close()
    assert all(cycle == 1 for _, cycle in keys), f"Duplicate ROOT cycles in {filepath}: {keys}"
    meta = read_root_metadata(filepath)
    assert meta.get("Detector", "").upper() == expected_detector.upper()
    assert "Flags" in meta and len(meta["Flags"]) > 0
    return meta
```

### C. `verify_esd` — Integridade `CaloCell` ↔ `CaloDetDescriptor`
- Valida `Metadata/` (`;1` único) e `n_entries == NOV`.
- Para cada evento:
  - `len(cells) == len(descriptors)` (correspondência 1-para-1).
  - Todo `cell.descriptor_link` está dentro dos limites `0 <= link < len(descriptors)`.
  - Sem energias `NaN`/`Inf`, $|\eta| \le 5.0$, $|\phi| \le \pi$, $\Delta\eta > 0$, $\Delta\phi > 0$.

```python
def verify_esd_links(filepath: str, expected_nov: int) -> None:
    import math, ROOT
    f = ROOT.TFile.Open(filepath, "READ")
    tree = f.Get("CollectionTree")
    assert tree and tree.GetEntries() == expected_nov
    for i in range(tree.GetEntries()):
        tree.GetEntry(i)
        cells = list(tree.CaloCellContainer_Cells)
        descs = list(tree.CaloDetDescriptorContainer_Cells)
        assert len(cells) == len(descs), f"Evt {i}: {len(cells)} cells != {len(descs)} descriptors"
        for c in cells:
            assert math.isfinite(c.e) and math.isfinite(c.et)
            assert 0 <= c.descriptor_link < len(descs), f"Broken descriptor_link: {c.descriptor_link}"
    f.Close()
```

### D. `verify_aod` — Links Completos + Validação Física de `CaloCluster`, `CaloRings` e `Egamma`
Além da integridade referencial de todos os links EDM, valida as propriedades físicas produzidas pelos algoritmos de reconstrução:
1. **Links EDM:**
   - `CaloCluster.cell_links` → todos índices válidos em `CaloCellContainer`.
   - `CaloRings` → `len(rings) == len(clusters)` e `0 <= r.cluster_link < len(clusters)`.
   - `Electron` (`Egamma`) → `len(electrons) == len(clusters)` e `0 <= el.cluster_link < len(clusters)`.
2. **Física de `CaloCluster` (Shower Shapes & Conservação):**
   - $E_T > 0$, sem `NaN`/`Inf`.
   - $R_\eta \in [0, 1.05]$, $R_\phi \in [0, 1.05]$, $E_{\text{ratio}} \in [0, 1.05]$, $w_{\eta 2} \ge 0$.
   - Frações de energia por camada: $0 \le f_0, f_1, f_2, f_3 \le 1.05$ e $\sum f_i \le 1.05$.
3. **Física de `CaloRings`:**
   - Vetor de anéis não vazio (`len(r.rings) == 100`), todos finitos e com soma positiva para clusters energéticos.

```python
def verify_aod_physics_and_links(filepath: str, expected_nov: int) -> None:
    import math, ROOT
    f = ROOT.TFile.Open(filepath, "READ")
    tree = f.Get("CollectionTree")
    assert tree and tree.GetEntries() == expected_nov
    for i in range(tree.GetEntries()):
        tree.GetEntry(i)
        cells = list(tree.CaloCellContainer_Cells)
        clusters = list(tree.CaloClusterContainer_Clusters)
        rings = list(tree.CaloRingsContainer_Rings)
        electrons = list(tree.ElectronContainer_Electrons)

        assert len(rings) == len(clusters), f"Evt {i}: {len(rings)} rings != {len(clusters)} clusters"
        assert len(electrons) == len(clusters), f"Evt {i}: {len(electrons)} electrons != {len(clusters)} clusters"

        for cl in clusters:
            assert math.isfinite(cl.e) and math.isfinite(cl.et) and cl.et >= 0.0
            assert 0.0 <= cl.reta <= 1.05 and 0.0 <= cl.rphi <= 1.05
            assert 0.0 <= cl.eratio <= 1.05 and cl.weta2 >= 0.0
            for idx in cl.cell_links:
                assert 0 <= idx < len(cells), f"Invalid cluster cell_link: {idx}"
        for r in rings:
            assert 0 <= r.cluster_link < len(clusters)
            assert len(r.rings) > 0 and all(math.isfinite(v) for v in r.rings)
        for el in electrons:
            assert 0 <= el.cluster_link < len(clusters)
    f.Close()
```

### E. `verify_ntuple_parquet` — Validação Final de `NTUPLE` e `Parquet`
- `Zee.NTUPLE.root`: `TTree` legível com entradas `> 0`.
- `Zee.parquet`: legível com `pyarrow.parquet`, `num_rows > 0` e chave `b"lorenzetti_metadata"` presente no `schema.metadata`.

---

## 4. Grafo DAG em `.github/workflows/reco_sequence.yml`

O workflow volta a ser um **grafo segmentado**, onde **cada nó chama exatamente um `--stage` de `tests/reco_tests.py`** (zero duplicação de comandos!), com nós dedicados de validação EDM logo após `simulation`, `merge`, `digitalization` e `reconstruction`:

```text
build ──► generation ──► verify_evt_zee ──► simulation ──┬──► verify_hit
  │                                             │        ├──► digitalization ──┬──► verify_esd
  │                                             │        │                     └──► reconstruction ──┬──► verify_aod
  │                                             │        │                                           ├──► ntuple ──┐
  │                                             │        │                                           └──► parquet ─┴─► verify_ntuple_parquet
  ├──► gen_minbias ──► verify_evt_minbias ──────┴──► merge ──► verify_merge
  ├──► gen_jets ──► verify_evt_jets
  ├──► gen_single_particle ──► verify_evt_single
  └──► gen_overlapped_zee ──► verify_evt_overlapped_zee
```

Exemplo de como cada job fica limpo e consistente no `reco_sequence.yml`:

```yaml
  simulation:
    runs-on: self-hosted
    needs: generation
    container:
      image: docker://lorenzetti/lorenzetti:latest
    steps:
      - name: Event Simulation
        shell: bash
        run: |
          cd lorenzetti && source build/lzt_setup.sh
          python3 tests/reco_tests.py --stage simulation --detector GALTIC --version 2 --threads 5

  merge:
    runs-on: self-hosted
    needs: [simulation, gen_minbias]
    container:
      image: docker://lorenzetti/lorenzetti:latest
    steps:
      - name: Merge Events
        shell: bash
        run: |
          cd lorenzetti && source build/lzt_setup.sh
          python3 tests/reco_tests.py --stage merge --detector GALTIC --version 2
```

---

## 5. `tests/unit_tests.py` — Inventário Completo dos Testes Unitários (32 arquivos)

O runner `tests/unit_tests.py` descobre e executa automaticamente todos os `test_*.py` distribuídos nos 7 domínios do repositório, exibindo resumo Rich (`Passed / Failed / Elapsed`) e retornando código `!= 0` em caso de falha.

### 5.1 Eventos (`events/`) — 8 testes
| Arquivo | Funcionalidade e Objetivo |
|---|---|
| `events/CaloCell/tests/test_calocell.py` | Valida o EDM `CaloCell` (energia, $E_T$, $\eta$, $\phi$, $\Delta\eta$, $\Delta\phi$, pulso digitalizado e serialização ROOT). |
| `events/CaloCluster/tests/test_calocluster.py` | Valida o EDM `CaloCluster` (cálculo de variáveis de chuveiro como $R_\eta$, $R_\phi$, $w_{\eta 2}$, $f_1$, $f_3$, $E_{\text{ratio}}$ e associação de células). |
| `events/CaloHit/tests/test_calohit.py` | Valida o EDM `CaloHit` (depósitos de energia por bunch crossing, posição, hash de célula e leitura/escrita ROOT). |
| `events/CaloRings/tests/test_calorings.py` | Valida o EDM `CaloRings` (armazenamento e acesso aos anéis concêntricos de calorimetria por camada). |
| `events/Egamma/tests/test_electron.py` | Valida o EDM `Electron` (associação cluster/truth, cinemática e variáveis de identificação eletromagnética). |
| `events/EventInfo/tests/test_eventinfo.py` | Valida o EDM `EventInfo` (run number, event number, $\langle\mu\rangle$ de pileup e metadados por evento). |
| `events/SpacePoint/tests/test_spacepoint.py` | Valida o EDM `SpacePoint` (coordenadas 3D $(x, y, z)$ e associação a hits do tracker). |
| `events/TruthParticle/tests/test_truthparticle.py` | Valida o EDM `TruthParticle` (PDG ID, quadrimomento, vértice e partículas-mãe/filhas). |

### 5.2 Geometria (`geometry/`) — 2 testes
| Arquivo | Funcionalidade e Objetivo |
|---|---|
| `geometry/ATLAS/tests/test_atlas_json.py` | Valida a construção declarativa da geometria ATLAS, serialização `atlas_geometry.json`, consistência de camadas e construção C++. |
| `geometry/GALTIC/tests/test_galtic_json.py` | Valida a geometria file-driven do GALTIC (v1/v2), validação estrita de eletrônica/pesos OF e integridade dos JSONs gerados. |

### 5.3 Kernel (`kernel/`) — 8 testes
| Arquivo | Funcionalidade e Objetivo |
|---|---|
| `kernel/GaugiKernel/tests/test_component_accumulator.py` | Valida o `ComponentAccumulator` (registro de algoritmos/serviços, execução de loop de eventos e autodetecção de detector). |
| `kernel/GaugiKernel/tests/test_configurable.py` | Valida o sistema `Configurable` (propriedades tipadas, binding Python→C++ e serialização de configuração). |
| `kernel/GaugiKernel/tests/test_job_flags.py` | Valida `JobFlags`, registro global `ConfigFlags` (identidade, sincronização bidirecional, `default_factory`, `to_dict`/`from_dict`/`reset_all`) e flags de domínio (`G4Flags`, `DetectorFlags`, `MagFieldFlags`, `CaloFlags`, `RootStream*Flags`). |
| `kernel/GaugiKernel/tests/test_logger.py` | Valida níveis de log (`LoggingLevel`) e formatação de mensagens do framework. |
| `kernel/GaugiKernel/tests/test_metadata.py` | Valida `GaugiKernel.Metadata` (escrita genérica de chaves escalares, deduplicação de ciclos `;1` pós-`hadd`, propagação com `ConfigFlags` e persistência). |
| `kernel/GaugiKernel/tests/test_parallel.py` | Valida `ParallelJob` e `FileParallelJob` (chunking de eventos, execução paralela e merge). |
| `kernel/GeoKernel/tests/test_geo_kernel.py` | Valida primitivas geométricas (`Layer`, `DeadMaterial`, `Solenoid`), factory `DetectorConstructionCfg` e contratos do `GeoKernel`. |
| `kernel/GeoKernel/tests/test_readout.py` | Valida dataclasses de `GeoKernel.Readout` (segmentação $\Delta\eta \times \Delta\phi$, shaper, pesos OF e contratos de camada). |

### 5.4 Campo Magnético (`magfield/`) — 1 teste
| Arquivo | Funcionalidade e Objetivo |
|---|---|
| `magfield/MagField/tests/test_finite_solenoid_field.py` | Valida o modelo analítico de campo magnético de solenoide finito (perfil $B_z(r, z)$, bordas e consistência física). |

### 5.5 Reconstrução (`reconstruction/`) — 4 testes
| Arquivo | Funcionalidade e Objetivo |
|---|---|
| `reconstruction/calorimeter/CaloHitBuilder/tests/test_calohitmaker_cfg.py` | Valida a configuração do `CaloHitMaker` (materiais pulados `SkipMaterials`, `ActiveEnergyOnly`, `DoBirksLaw`, `DoTofCorrection`). |
| `reconstruction/calorimeter/CaloHitBuilder/tests/test_calohitpileupmerge.py` | Valida a sobreposição de hits de sinal + MinBias no `CaloHitPileupMerge` (soma por célula e bunch crossing). |
| `reconstruction/calorimeter/CaloRingsBuilder/tests/test_rings_builder.py` | Valida a construção de anéis de calorimetria (`CaloRingsBuilder`) ao redor de clusters/seeds. |
| `reconstruction/monitoring/tests/test_monitoring.py` | Valida os algoritmos de monitoramento de qualidade de dados e geração de histogramas/relatórios. |

### 5.6 Ferramentas de Calorimetria (`tools/`) — 8 testes
| Arquivo | Funcionalidade e Objetivo |
|---|---|
| `tools/calorimeter/AtlasCaloHitTools/tests/test_atlas_flags_validation.py` | Valida consistência das flags e tabelas de calibração específicas do ATLAS. |
| `tools/calorimeter/AtlasCaloHitTools/tests/test_fcal_freerunning_tools.py` | Valida resposta e calibração do calorímetro Forward (FCal) em modo free-running. |
| `tools/calorimeter/AtlasCaloHitTools/tests/test_lar_tools.py` | Valida ferramentas de resposta LAr (EMB/EMEC/HEC: birks, tempo de deriva, amostragem). |
| `tools/calorimeter/AtlasCaloHitTools/tests/test_tile_tools.py` | Valida ferramentas de resposta TileCal (dual readout, cintilador e calibração). |
| `tools/calorimeter/CaloCellTools/tests/test_cell_tools.py` | Valida ferramentas de digitalização de células (convolução de pulso, ruído eletrônico, Optimal Filtering e crosstalk). |
| `tools/calorimeter/CaloClusterTools/tests/test_cluster_tools.py` | Valida algoritmos de clusterização e cálculo de shower shapes em calorimetria. |
| `tools/calorimeter/CaloHitTools/tests/test_universal_tools.py` | Valida ferramentas universais de hits de calorímetro (independentes do detector). |
| `tools/calorimeter/CaloRingsTools/tests/test_rings_tools.py` | Valida cálculo de anéis padrão, corner, asym, strips, cross e custom rings. |

### 5.7 Visualizador (`visualizer/`) — 1 teste
| Arquivo | Funcionalidade e Objetivo |
|---|---|
| `visualizer/tests/test_clean_architecture.py` | Valida a Clean Architecture do GeoView (`domain/`, `GeometryService`, `DrawingService` e exportação vetorial `ExportService` em PDF/SVG/relatório 3 páginas). |
