# Lorenzetti SLURM Production System (`PRODUCTION.md`)

Especificação arquitetural e guia de uso do sistema de produção em larga escala do framework **Lorenzetti** sobre **SLURM** + **Singularity/Apptainer**, baseado em **SLURM Job Arrays** com execução da stack completa por task, **validação e skip automático por stage**, **logs granulares** e **telemetria/diagnóstico completo**.

---

## 1. Visão Geral da Arquitetura

O sistema é composto por dois executáveis instalados no `$PATH` (`reconstruction/reco/scripts/`):

- **`prod_manager.py`** *(executado no host)*: gerencia o ciclo de vida da campanha (`init`, `submit`, `status`, `diagnose`, `resubmit`).
- **`prod_worker.py`** *(executado dentro do Singularity por cada task do Job Array)*: executa os stages habilitados para um `task_id`, valida cada saída antes e depois da execução, faz `[SKIP]` automático de stages já válidos, grava logs dedicados por stage e atualiza a telemetria atômica em JSON.

```mermaid
flowchart TD
    subgraph Host ["Host (prod_manager.py)"]
        YAML["campaign.yaml"] --> Sub["prod_manager.py submit"]
        Sub --> Manifest["Congela manifest.json<br/>(se input.mode = directory)"]
        Sub --> Sbatch["Gera run_array.sbatch<br/>(--array=0..N-1%M)"]
        Sbatch --> Slurm["SLURM Scheduler (sbatch)"]
        Stat["prod_manager.py status / diagnose / resubmit"] --> Squeue["squeue (SLURM ao vivo)"]
        Stat --> StatusJSON["status/task_XXXX.json"]
    end

    subgraph Node ["Compute Node (SLURM Task k / Singularity)"]
        Slurm --> Worker["prod_worker.py --config campaign.yaml --task-id k"]
        Worker --> Check{"Saída do stage<br/>existe e é válida?"}
        Check -- Sim --> Skip["[SKIP] stage"]
        Check -- Não --> Run["Executa transform CLI<br/>(+ pre_init / extra_args)"]
        Run --> Val{"Valida saída<br/>(ROOT / Parquet)"}
        Val -- OK --> Next["Próximo stage habilitado"]
        Val -- Falha --> Fail["Grava FAILED + error_tail<br/>em status/task_XXXX.json"]
    end
```

---

## 2. Modos de Entrada (Produção Completa ou Parcial)

O pipeline suporta iniciar de **qualquer tier** (`gen`, `evt`, `hit`, `esd`, `aod`) através da seção `input:` do `campaign.yaml`:

| Modo (`input.mode`) | Tier Inicial | Como `n_jobs` é determinado | Exemplo de Pipeline |
| :--- | :--- | :--- | :--- |
| **`generate`** | `gen` | `ceil(nov_total / events_per_job)` | `gen → simu → [merge] → digit → reco → ntuple + parquet` |
| **`directory`** (`tier: evt`) | `simu` | 1 task por arquivo `*.EVT.*.root` | `EVT → HIT` (ou `EVT → HIT → ESD → AOD → ...`) |
| **`directory`** (`tier: hit`) | `merge` ou `digit` | 1 task por arquivo `*.HIT.*.root` | `HIT → HIT_Merged → ESD → AOD → NTUPLE + PARQUET` |
| **`directory`** (`tier: esd`) | `reco` | 1 task por arquivo `*.ESD.*.root` | `ESD → AOD → NTUPLE + PARQUET` |
| **`directory`** (`tier: aod`) | `ntuple` / `parquet` / `monitoring` | 1 task por arquivo `*.AOD.*.root` | `AOD → NTUPLE + PARQUET + MONITORING` |

> **Manifesto congelado (`manifest.json`):** No modo `directory`, o `prod_manager.py submit` lista os arquivos ordenados (`sorted(glob(pattern))`) e grava `manifest.json` no diretório da campanha. Assim, o índice `task_id = k` sempre mapeia para exatamente o mesmo arquivo de entrada, garantindo determinismo em `status`, `diagnose` e `resubmit`.

---

## 3. Estrutura do Diretório de Produção

Toda campanha é autocontida em `<output_dir>` (escrita direta, sem `/tmp`):

```text
<output_dir>/
├── campaign.yaml                   # Configuração congelada da campanha
├── manifest.json                   # Lista ordenada de arquivos de entrada (modo directory)
├── run_array.sbatch                # Script SLURM gerado automaticamente
├── data/                           # Saídas organizadas por tier
│   ├── evt/                        # <Sample>.EVT.0000.root ...
│   ├── hit/                        # <Sample>.HIT.0000.root ...
│   ├── hit_merged/                 # <Sample>.HIT_Merged.0000.root ...
│   ├── esd/                        # <Sample>.ESD.0000.root ...
│   ├── aod/                        # <Sample>.AOD.0000.root ...
│   ├── ntuple/                     # <Sample>.NTUPLE.0000.root ...
│   ├── parquet/                    # <Sample>.0000.parquet ...
│   └── monitoring/                 # <Sample>.MON.0000.root ...
├── logs/
│   ├── slurm/                      # Logs brutos do SLURM
│   │   ├── slurm_<jobid>_0000.out
│   │   └── slurm_<jobid>_0000.err
│   └── tasks/                      # Logs individuais por task e por stage
│       └── task_0042/
│           ├── gen.log
│           ├── simu.log
│           ├── merge.log
│           ├── digit.log
│           ├── reco.log
│           ├── ntuple.log
│           ├── parquet.log
│           └── monitoring.log
└── status/                         # Telemetria JSON atômica por task
    ├── task_0000.json
    └── ...
```

---

## 4. Validação Automática e Skip por Stage

Antes e depois de cada stage, o `prod_worker.py` valida a saída da task `k`:

| Stage | Tipo | Regra de Validação |
| :--- | :--- | :--- |
| `gen` | ROOT | `size > 0`, `not IsZombie()`, `not kRecovered`, `TTree("particles").GetEntries() >= expected_events` |
| `simu` | ROOT | `size > 0`, `not IsZombie()`, `not kRecovered`, `TTree("CollectionTree").GetEntries() >= expected_events` |
| `merge` | ROOT | `size > 0`, `not IsZombie()`, `not kRecovered`, `TTree("CollectionTree").GetEntries() >= expected_events` |
| `digit` | ROOT | `size > 0`, `not IsZombie()`, `not kRecovered`, `TTree("CollectionTree").GetEntries() >= expected_events` |
| `reco` | ROOT | `size > 0`, `not IsZombie()`, `not kRecovered`, `TTree("CollectionTree").GetEntries() >= 1` |
| `ntuple` | ROOT | `size > 0`, `not IsZombie()`, `not kRecovered`, `TTree("physics").GetEntries() >= 1` |
| `parquet` | Parquet | `size > 0`, `pyarrow.parquet.ParquetFile(path).metadata.num_rows >= 1` |
| `monitoring` | ROOT | `size > 0`, `not IsZombie()`, `not kRecovered`, `TDirectory("EgammaMonitoring")` presente |

**Comportamento:**
- **Se válido antes da execução:** imprime `[SKIP] <stage>` e avança para o próximo stage (permite retomar campanhas ou reprocessar apenas stages finais após apagar suas pastas).
- **Se ausente ou inválido (corrompido/truncado):** remove o arquivo parcial e executa o stage.
- **Se falhar na execução ou na validação pós-execução:** grava `state: "FAILED"`, `exit_code`, `reason`, caminho do log e `error_tail` (últimas 20 linhas) em `status/task_XXXX.json` e encerra a task com código de erro não-zero.

---

## 5. Referência da CLI (`prod_manager.py`)

### 5.1. `prod_manager.py init`
Gera um arquivo `campaign.yaml` pronto para edição a partir de um preset.

```bash
prod_manager.py init campaign.yaml [--preset full|pileup|evt2hit|aod2flat]
```

| Opção | Default | Descrição |
| :--- | :--- | :--- |
| `--preset` | `full` | Template inicial: `full` (EVT→Parquet), `pileup` (HIT→Merged→Parquet), `evt2hit` (EVT→HIT), `aod2flat` (AOD→Ntuple+Parquet). |

---

### 5.2. `prod_manager.py submit`
Valida o `campaign.yaml`, cria diretórios, congela `manifest.json` (se `mode: directory`), gera `run_array.sbatch` e submete ao SLURM. Inclui flags inspiradas no **CERN PanDA (`prun` / `pathena`)**:

```bash
# Modo Scout manual (estilo PanDA): dispara apenas os 5 primeiros jobs piloto (0..4)
prod_manager.py submit campaign.yaml --scout

# Modo Auto-Scout (Gatekeeper SLURM): roda 5 scout jobs; se >= 80% (4/5) passarem,
# o próprio SLURM dispara automaticamente os jobs restantes (5..999) sem intervenção manual!
prod_manager.py submit campaign.yaml --auto-scout --scout-jobs 5 --min-pass-rate 0.8

# Ou especificando faixa explícita / campanha completa:
prod_manager.py submit campaign.yaml --jobs "0-4"
prod_manager.py submit campaign.yaml [--dry-run] [--queue xyz] [--max-concurrent 100]
```

| Opção | Alias PanDA / SLURM | Default | Descrição |
| :--- | :--- | :--- | :--- |
| `--scout` | *(PanDA Scout Jobs)* | `False` | Submete apenas os primeiros `--scout-jobs` (default `5`: `0-4`) e para para inspeção manual. |
| `--auto-scout` | | `False` | Submete os scout jobs + um **Gatekeeper SLURM** (`--dependency=afterany`) que promove automaticamente para a campanha inteira se `pass_rate >= min_pass_rate`. |
| `--scout-jobs` | `--n-scout` | `5` | Número de scout jobs quando `--scout` ou `--auto-scout` está ativo. |
| `--min-pass-rate` | | `0.8` | Fração mínima de scout jobs `DONE` (ex: `0.8` = 4/5) para o Gatekeeper liberar os jobs restantes. |
| `--jobs` | `--tasks` | *(todos)* | Subconjunto explícito de índices para submeter (ex: `"0-4"` ou `"10,25,42"`). |
| `--queue` | `--partition` | *(do YAML)* | Fila/partição SLURM (ex: `xyz`). |
| `--max-concurrent` | | *(do YAML)* | Sobrescreve o limite `%M` do `--array=0..N-1%M`. |
| `--dry-run` | | `False` | Gera `run_array.sbatch` (e `scout_gatekeeper.sbatch`) e imprime o plano sem chamar `sbatch`. |

#### Como funciona o Auto-Scout sem daemon no login node (100% SLURM)
```mermaid
flowchart LR
    Sub["prod_manager.py submit --auto-scout"] --> J1["sbatch --array=0-4<br/>run_array.sbatch (SCOUT_ID)"]
    J1 -->|"--dependency=afterany:SCOUT_ID"| Gate["scout_gatekeeper.sbatch<br/>(1 CPU, 512M, ~5s)"]
    Gate --> Check{"pass_rate >= 0.80?<br/>(ex: 4/5 DONE)"}
    Check -- "Sim (APPROVED)" --> J2["sbatch --array=5-999%100<br/>run_array.sbatch"]
    Check -- "Não (ABORTED)" --> Stop["Aborta promoção e grava<br/>diagnóstico em campaign_state.json"]
```
- Usa **`afterany`** (não `afterok`) para que o gatekeeper rode mesmo se 1 dos 5 scout jobs falhar, avaliando exatamente o limiar `min_pass_rate`.
- Zero processo em background no nó de login: toda a decisão acontece dentro do próprio agendador SLURM.
- No Monitor Web, a campanha exibe o badge **`SCOUTING` → `AUTO-PROMOTED`** ou **`SCOUT ABORTED`**.

---

### 5.3. `prod_manager.py status`
Exibe o progresso global, quantas jobs faltam para completar, estado ao vivo no SLURM (`squeue`) e estatísticas por stage.

```bash
prod_manager.py status <output_dir> [--deep-validate]
```

| Opção | Default | Descrição |
| :--- | :--- | :--- |
| `--deep-validate` | `False` | Re-valida fisicamente os arquivos ROOT/Parquet em disco (além dos JSONs em `status/`). |

**Exemplo de saída:**
```text
Campaign: mc26_zee_100k_galtic_v2 (100,000 events | 1,000 jobs)
Progress: [████████████████░░░░] 820 / 1000 DONE (82.0%) | 180 REMAINING

Summary:
  DONE:        820  (82.0%)
  RUNNING:      95  (SLURM squeue)
  PENDING:      73  (SLURM squeue)
  FAILED:       12  (1.2%)
  NOT_STARTED:   0

Stage Completion:
┌─────────┬──────┬─────────┬────────┬───────────┬────────────┐
│ Stage   │ Done │ Running │ Failed │ Remaining │ Avg Time   │
├─────────┼──────┼─────────┼────────┼───────────┼────────────┤
│ gen     │  927 │       0 │      0 │        73 │    4.2 s   │
│ simu    │  890 │      37 │      8 │       110 │  142.5 s   │
│ digit   │  865 │      25 │      2 │       135 │   18.1 s   │
│ reco    │  840 │      25 │      2 │       160 │   11.4 s   │
│ ntuple  │  828 │       8 │      0 │       172 │    3.8 s   │
│ parquet │  820 │       0 │      0 │       180 │    2.9 s   │
└─────────┴──────┴─────────┴────────┴───────────┴────────────┘
```

---

### 5.4. `prod_manager.py diagnose`
Gera um relatório detalhado de todas as falhas agrupadas por `(stage, reason)`, com lista de `task_id`, `hostname`, caminho do log e trecho final do erro (`error_tail`).

```bash
prod_manager.py diagnose <output_dir> [--stage simu] [--show-logs 5]
```

| Opção | Default | Descrição |
| :--- | :--- | :--- |
| `--stage` | *(todos)* | Filtra falhas apenas de um stage específico. |
| `--show-logs` | `3` | Quantos exemplos de `error_tail` exibir por grupo de erro. |

---

### 5.5. `prod_manager.py retry` / `cancel` / `hold` / `release` / `clean`
Ações operacionais sobre a campanha (também disponíveis como botões no Monitor Web, desativáveis via `--read-only`):

```bash
# Re-submete automaticamente tasks FAILED ou faltantes (alias: resubmit):
prod_manager.py retry <output_dir> [--jobs "14,103"] [--mem 16G] [--time 04:00:00] [--queue xyz] [--dry-run]

# Cancela jobs SLURM ativos da campanha (todos ou índices específicos):
prod_manager.py cancel <output_dir> [--jobs "14,103"]

# Pausa / retoma jobs PENDING na fila SLURM:
prod_manager.py hold <output_dir>
prod_manager.py release <output_dir>

# Limpa saídas de um stage (e dependentes) para forçar reprocessamento no próximo retry:
prod_manager.py clean <output_dir> --stage reco [--jobs "14"]
```

### 5.6. `prod_manager.py monitor` — Tela Web Multi-Campanha (estilo CERN BigPanDA)
Sobe uma interface web leve (**processo único FastAPI + SPA sem Node.js**, seguindo o mesmo padrão visual do **GeoView / `moda-hub`** já usado em `visualizer/`), lendo diretamente `campaign.yaml`, `status/task_XXXX.json`, `logs/tasks/` e `squeue` — sem banco de dados externo.

Suporta **dois modos automáticos** dependendo do diretório passado:
1. **Modo Multi-Campanha (pasta raiz com N produções):** aponta para uma pasta contendo várias subpastas com `campaign.yaml` (ex: `/mnt/shared/productions/`). O monitor descobre automaticamente todas as N campanhas (inclusive novas campanhas criadas depois) e abre na visão geral estilo **BigPanDA Tasks**.
2. **Modo Campanha Única:** aponta diretamente para uma pasta de campanha contendo `campaign.yaml` e abre direto no **Campaign Detail**.

```bash
# Monitorar N campanhas centralizadas em uma pasta raiz:
prod_manager.py monitor /mnt/shared/productions --port 8060

# Ou monitorar uma campanha específica:
prod_manager.py monitor /mnt/shared/productions/mc26_zee_100k_galtic_v2 --port 8060
# Acesse: http://127.0.0.1:8060 (ou via SSH tunnel: ssh -L 8060:localhost:8060 user@cluster)
```

**Telas e recursos (inspirados no BigPanDA Monitoring):**
1. **Campaigns / Tasks Overview (Multi-Campanha):**
   - Cards globais somando todas as N campanhas (`Active Campaigns`, `Total Jobs`, `Finished`, `Running`, `Pending`, `Failed`).
   - Tabela com todas as campanhas descobertas na pasta, filtro por status/fila/sample, barra de progresso empilhada por campanha e clique para abrir o detalhe.
2. **Campaign Detail (KPIs + Botões de Ação + Stage Completion + Config):**
   - **Barra de Ações da Campanha** *(desabilitada automaticamente se iniciado com `--read-only`)*:
     - **`Retry Failed`** — re-submete todas as tasks `FAILED` ou faltantes (com modal opcional para ajustar `mem`, `time` e `queue`).
     - **`Hold` / `Release`** — pausa ou retoma jobs `PENDING` na fila SLURM (`scontrol`).
     - **`Cancel`** — cancela jobs ativos da campanha (`scancel`, com modal de confirmação).
   - **Abas da Campanha:** `Overview` | `Jobs` | `Errors` | `Config`.
   - **Aba `Config` (Configurações da Campanha):** ao clicar em uma campanha, exibe de forma estruturada (com botão para alternar para YAML bruto e copiar) todas as configurações congeladas em `campaign.yaml`: modo de entrada (`generate`/`directory`), `nov_total`, `events_per_job`, `base_seed`, `slurm` (`partition`, `cpus_per_task`, `mem`, `time`, `max_concurrent`), `container` (`image`, `build_dir`, `binds`), e a tabela de cada stage (`enabled`, `detector`, `version`, `pre_init`, `pre_exec`, `post_exec`, `job_file`, `extra_args`).
   - Cards com `Total Jobs`, `Finished` (verde), `Running` (azul), `Pending` (amarelo), `Failed` (vermelho), `Remaining`, `ETA` e badge de `Auto-Scout` (`SCOUTING` / `AUTO-PROMOTED` / `SCOUT ABORTED`).
   - Tabela de conclusão e tempo médio por stage (`gen → simu → merge → digit → reco → ntuple → parquet`).
3. **Jobs Table & Job Inspector:**
   - Tabela filtrável por estado (`finished`, `running`, `pending`, `failed`), stage atual, `hostname` e busca por `task_id`.
   - Clicar em um job abre o **Job Inspector** com timeline de duração por stage, **visualizador de logs em abas** (`gen.log`, `simu.log`, `digit.log`, `reco.log`, `slurm.err`) e botões por job: **`Retry Job`**, **`Clean & Retry Stage`** e **`Cancel Job`**.
4. **Error Summary (igual ao BigPanDA):**
   - Agrupa todas as falhas por `(stage, exit_code, reason)`, lista os `task_id` e nós afetados, exibe o `error_tail` e fornece o comando exato de `prod_manager.py resubmit`.
5. **Arquitetura do Monitor (Clean Architecture inspirada em `visualizer/`):**
   Organizado exatamente no mesmo padrão em camadas do **GeoView (`visualizer/`)** — `domain/` → `application/` → `interfaces/api/` + `interfaces/web/`, com **Design System `moda-hub`** (Light/Dark mode, sidebar `#0E2942 → #001C33`, Bootstrap Icons) servido em processo único FastAPI sem Node.js:

   ```text
   reconstruction/reco/python/production/monitor/
   ├── __init__.py                         # launch_monitor(root_dir, host, port)
   ├── domain/                             # Modelos Pydantic puros (zero I/O)
   │   ├── campaign.py                     # CampaignSummary, StageStats, GlobalKPIs
   │   ├── job.py                          # JobInfo, StageExecution, ErrorGroup
   │   └── status.py                       # JobState enum & paletas de cores (finished/running/pending/failed)
   ├── application/                        # Casos de uso e serviços (I/O isolado)
   │   ├── campaign_service.py             # Auto-descoberta de N campanhas (campaign.yaml) e agregação
   │   ├── job_service.py                  # Leitura de status/task_XXXX.json, filtragem, paginação e logs
   │   ├── slurm_service.py                # Consulta ao vivo via squeue (com cache curto TTL)
   │   └── error_service.py                # Agrupamento de falhas por (stage, exit_code, reason)
   └── interfaces/
       ├── launcher.py                     # Servidor único FastAPI/Uvicorn
       ├── api/                            # Routers REST FastAPI
       │   ├── app.py                      # App factory + montagem estática da SPA
       │   └── routers/
       │       ├── campaigns.py            # GET /api/campaigns, GET /api/campaigns/{name}/summary
       │       ├── jobs.py                 # GET /api/campaigns/{name}/jobs, /jobs/{id}, /logs/{stage}
       │       └── errors.py               # GET /api/campaigns/{name}/errors
       └── web/                            # SPA leve (Zero Node.js) servida pelo FastAPI
           ├── index.html                  # Shell moda-hub (sidebar N campanhas, topbar, auto-refresh)
           ├── css/monitor.css             # Tokens Light & Dark do moda-hub
           └── js/
               ├── app.js                  # Roteamento SPA, estado global e polling
               ├── campaigns_view.js       # Tela Multi-Campanha (KPIs + tabela BigPanDA)
               ├── campaign_detail.js      # Tela de Detalhe (Stage Completion + Jobs Table)
               └── job_inspector.js        # Drawer/Modal de timeline + visualizador de logs em abas
   ```

6. **Endpoints REST (`/api/*`):**
   - `GET  /api/campaigns` — descobre e sumariza todas as N campanhas na pasta raiz.
   - `GET  /api/campaigns/{name}/summary` — KPIs, contagem por estado, `squeue` ao vivo, status `Auto-Scout` e métricas por stage.
   - `GET  /api/campaigns/{name}/config` — retorna a configuração congelada (`campaign.yaml` estruturado + YAML bruto).
   - `GET  /api/campaigns/{name}/jobs?state=failed&stage=simu` — lista filtrada de jobs.
   - `GET  /api/campaigns/{name}/jobs/{task_id}` — telemetria completa de uma task.
   - `GET  /api/campaigns/{name}/jobs/{task_id}/logs/{stage}` — conteúdo do log daquele stage.
   - `GET  /api/campaigns/{name}/errors` — falhas agrupadas por causa raiz.
   - `POST /api/campaigns/{name}/retry` — re-submete falhas/faltantes (aceita `jobs`, `mem`, `time`, `queue`).
   - `POST /api/campaigns/{name}/cancel` — cancela jobs ativos da campanha (ou lista `jobs`).
   - `POST /api/campaigns/{name}/hold` / `/release` — pausa ou retoma jobs `PENDING` no SLURM.
   - `POST /api/campaigns/{name}/clean` — limpa saídas de um stage (e dependentes) para reprocessamento.

#### Exemplo Visual da Tela (Multi-Campanha → Detalhe, Botões & Config)

```text
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│ [LZT] Lorenzetti Production Monitor (BigPanDA-lite)    Root: /mnt/shared/productions  [↻ 10s] ☾ │
├──────────────────┬──────────────────────────────────────────────────────────────────────────────┤
│ NAVIGATION       │  mc26_zee_100k_galtic_v2  [AUTO-PROMOTED 5/5]                                │
│                  │  Tabs: [Overview] [Jobs] [Errors (12)] [*Config*]                            │
│   All Campaigns  │  Actions: [↻ Retry Failed]  [⏸ Hold]  [▶ Release]  [✕ Cancel Campaign]       │
│ ▸ mc26_zee_100k  │                                                                              │
│   mc26_zee_mu60  │  ┌───────────┐ ┌───────────┐ ┌───────────┐ ┌───────────┐ ┌───────────┐       │
│   mc26_jf17_100k │  │ FINISHED  │ │  RUNNING  │ │  PENDING  │ │  FAILED   │ │ REMAINING │       │
│   mc26_mb_hits   │  │    820    │ │    95     │ │    73     │ │    12     │ │    180    │       │
│                  │  │   82.0%   │ │  (squeue) │ │  (squeue) │ │   1.2%    │ │   18.0%   │       │
│ ──────────────── │  └───────────┘ └───────────┘ └───────────┘ └───────────┘ └───────────┘       │
│ FILTERS          │                                                                              │
│ [x] Running      │  CAMPAIGN CONFIGURATION (campaign.yaml)                         [Raw YAML]   │
│ [x] Failed       │  Input: generate | 100,000 events (100/job → 1,000 jobs) | seed: 512         │
│ [x] Done         │  SLURM: queue=xyz | 4 CPUs | 8G | 02:00:00 | max_concurrent=100              │
│                  │  Image: /mnt/shared/images/lorenzetti_latest.sif                             │
│                  │  Stages: gen(gen_zee.py --eta-max 2.5) → simu(GALTIC v2) → digit →           │
│                  │          reco(--filter-by-sigma --sigma-threshold 2.0) → ntuple → parquet    │
│                  │                                                                              │
│                  │  ── Job Inspector: #0014 [FAILED @ simu | node-07 | rc=137] ───────────────  │
│                  │  Stages: [gen ✓ 4.1s] → [simu ✗ 138s] → [digit ·] → [reco ·] → [ntuple ·]    │
│                  │  Job Actions: [↻ Retry Job]  [🧹 Clean & Retry Stage]  [✕ Cancel Job]        │
│                  │  Logs:  [gen.log]  [*simu.log*]  [slurm_12345_0014.err]                      │
│                  │  ┌────────────────────────────────────────────────────────────────────────┐  │
│                  │  │ ... Geant4 event 84/100 ...                                            │  │
│                  │  │ slurmstepd: error: Detected 1 oom_kill event in StepId=12345_14.batch  │  │
│                  │  └────────────────────────────────────────────────────────────────────────┘  │
└──────────────────┴──────────────────────────────────────────────────────────────────────────────┘
```

---

## 6. Casos de Uso Completos

### Caso de Uso 1: Produção Completa do Zero (100k eventos, 100/job na fila `xyz`)
Pipeline: `gen → simu → digit → reco → ntuple + parquet`.

```yaml
name: mc26_zee_100k_galtic_v2
output_dir: /mnt/shared/productions/mc26_zee_100k_galtic_v2
sample: Zee
base_seed: 512
run_number: 20261229

input:
  mode: generate
  nov_total: 100000
  events_per_job: 100          # 1.000 tasks (--array=0-999)

slurm:
  partition: xyz
  cpus_per_task: 4
  mem: 8G
  time: "02:00:00"
  max_concurrent: 100

container:
  image: /mnt/shared/images/lorenzetti_latest.sif
  build_dir: /home/joao.pinto/git_repos/LORENZETTI/lorenzetti/build
  binds: ["/mnt/shared:/mnt/shared"]

stages:
  gen:        { enabled: true,  script: gen_zee.py, extra_args: "--eta-max 2.5" }
  simu:       { enabled: true,  detector: GALTIC, version: 2, extra_args: "--enable-magnetic-field" }
  merge:      { enabled: false }
  digit:      { enabled: true }
  reco:       { enabled: true,  extra_args: "--filter-by-sigma --sigma-threshold 2.0" }
  ntuple:     { enabled: true }
  parquet:    { enabled: true }
  monitoring: { enabled: false }
```

```bash
# 1. Rodar Scout Jobs (estilo PanDA: 5 jobs piloto 0..4):
prod_manager.py submit campaign_zee_100k.yaml --scout
# 2. Submeter a campanha inteira (scout jobs já válidos fazem [SKIP] automático):
prod_manager.py submit campaign_zee_100k.yaml
# 3. Acompanhar via terminal ou tela web (estilo BigPanDA):
prod_manager.py status /mnt/shared/productions/mc26_zee_100k_galtic_v2
prod_manager.py monitor /mnt/shared/productions/mc26_zee_100k_galtic_v2 --port 8060
prod_manager.py diagnose /mnt/shared/productions/mc26_zee_100k_galtic_v2
prod_manager.py resubmit /mnt/shared/productions/mc26_zee_100k_galtic_v2 --mem 12G
```

---

### Caso de Uso 2: Empilhamento com `HIT`s de `Zee` + diretório de `HIT`s de `MinBias` (`HIT → NTUPLE`)
Cenário em que você já possui um diretório com os `HIT`s do sinal (`Zee`) e outro diretório com os `HIT`s de `MinBias`, e quer executar `HIT → HIT_Merged → ESD → AOD → NTUPLE` (com `parquet` e `monitoring` desativados):

```yaml
name: mc26_zee_mu60_hit_to_ntuple
output_dir: /mnt/shared/productions/mc26_zee_mu60_hit_to_ntuple
sample: Zee
base_seed: 1024

input:
  mode: directory
  tier: hit
  dir: /mnt/shared/productions/mc26_zee_100k/data/hit
  pattern: "*.HIT.*.root"

slurm:
  partition: xyz
  cpus_per_task: 2
  mem: 8G
  time: "01:30:00"
  max_concurrent: 100

container:
  image: /mnt/shared/images/lorenzetti_latest.sif
  build_dir: /home/joao.pinto/git_repos/LORENZETTI/lorenzetti/build
  binds: ["/mnt/shared:/mnt/shared"]

stages:
  gen:        { enabled: false }
  simu:       { enabled: false }
  merge:
    enabled: true
    pileup_dir: /mnt/shared/productions/mc26_minbias_hits/data/hit
    pileup_pattern: "*.HIT.*.root"
    pileup_avg: 60.0
    extra_args: "--pileup-sigma 0.0"
  digit:
    enabled: true
    pre_init: "from CaloCellBuilder import CaloFlags; CaloFlags.DoCrossTalk = False"
  reco:
    enabled: true
    extra_args: "--filter-by-sigma --sigma-threshold 2.0"
  ntuple:     { enabled: true }
  parquet:    { enabled: false }
  monitoring: { enabled: false }
```

**Comandos CLI:**
```bash
# 1. Conferir o plano (quantos arquivos HIT de Zee foram encontrados e o sbatch gerado):
prod_manager.py submit campaign_zee_mu60.yaml --dry-run

# 2. Rodar Scout Jobs com 5 arquivos HIT (tasks 0..4):
prod_manager.py submit campaign_zee_mu60.yaml --scout

# 3. Submeter todos os HITs restantes (tasks 0..4 já válidas fazem [SKIP]):
prod_manager.py submit campaign_zee_mu60.yaml

# 4. Acompanhar quantas jobs faltam e diagnosticar eventuais falhas:
prod_manager.py status /mnt/shared/productions/mc26_zee_mu60_hit_to_ntuple
prod_manager.py diagnose /mnt/shared/productions/mc26_zee_mu60_hit_to_ntuple
```

---

### Caso de Uso 3: Conversão/Reprocessamento a partir de um diretório `AOD` (`AOD → NTUPLE + PARQUET`)
Ideal para gerar novos Parquets/Ntuples com schema customizado a partir de AODs já produzidos.

```yaml
name: mc26_zee_100k_aod_export
output_dir: /mnt/shared/productions/mc26_zee_100k_aod_export
sample: Zee

input:
  mode: directory
  tier: aod
  dir: /mnt/shared/productions/mc26_zee_100k_galtic_v2/data/aod
  pattern: "*.AOD.*.root"

slurm:
  partition: xyz
  cpus_per_task: 1
  mem: 4G
  time: "00:30:00"
  max_concurrent: 200

container:
  image: /mnt/shared/images/lorenzetti_latest.sif
  build_dir: /home/joao.pinto/git_repos/LORENZETTI/lorenzetti/build
  binds: ["/mnt/shared:/mnt/shared"]

stages:
  gen:        { enabled: false }
  simu:       { enabled: false }
  merge:      { enabled: false }
  digit:      { enabled: false }
  reco:       { enabled: false }
  ntuple:     { enabled: true, extra_args: "" }
  parquet:    { enabled: true, extra_args: "" }
  monitoring: { enabled: true }
```

---

### Caso de Uso 4: Simulação Parcial a partir de um diretório `EVT` (`EVT → HIT`)
Ideal para gerar uma biblioteca de `HIT`s de MinBias ou testar uma nova versão de geometria/campo magnético reutilizando os mesmos `EVT`s.

```yaml
name: mc26_minbias_hits_galtic_v2
output_dir: /mnt/shared/productions/mc26_minbias_hits_galtic_v2
sample: MinBias

input:
  mode: directory
  tier: evt
  dir: /mnt/shared/productions/mc26_minbias_evt/data/evt
  pattern: "*.EVT.*.root"

slurm:
  partition: xyz
  cpus_per_task: 8
  mem: 8G
  time: "02:00:00"
  max_concurrent: 50

container:
  image: /mnt/shared/images/lorenzetti_latest.sif
  build_dir: /home/joao.pinto/git_repos/LORENZETTI/lorenzetti/build
  binds: ["/mnt/shared:/mnt/shared"]

stages:
  gen:        { enabled: false }
  simu:
    enabled: true
    detector: GALTIC
    version: 2
    pre_init: "my_simu_flags.py"
    extra_args: "--save-all-hits"
  merge:      { enabled: false }
  digit:      { enabled: false }
  reco:       { enabled: false }
  ntuple:     { enabled: false }
  parquet:    { enabled: false }
  monitoring: { enabled: false }
```

---

### Caso de Uso 5: Geração de Biblioteca de `MinBias` do Zero (`EVT → HIT` com `--save-all-hits`)
Ideal para produzir do zero a biblioteca unificada de eventos Minimum Bias (1 colisão em `BCID=0` por evento, salvando todos os hits do calorímetro com `--save-all-hits`), pronta para ser usada como `pileup_dir` no **Caso de Uso 2**:

```yaml
name: mc26_minbias_10k_galtic_v2
output_dir: /mnt/shared/productions/mc26_minbias_10k_galtic_v2
sample: MinBias
base_seed: 2048
run_number: 20261229

input:
  mode: generate
  nov_total: 10000
  events_per_job: 50           # 200 tasks (--array=0-199)

slurm:
  partition: xyz
  cpus_per_task: 8
  mem: 8G
  time: "02:00:00"
  max_concurrent: 50

container:
  image: /mnt/shared/images/lorenzetti_latest.sif
  build_dir: /home/joao.pinto/git_repos/LORENZETTI/lorenzetti/build
  binds: ["/mnt/shared:/mnt/shared"]

stages:
  gen:
    enabled: true
    script: gen_minbias.py
    extra_args: "--pileup-per-bunch-crossing 1.0 --bc-id-start 0 --bc-id-end 0"
  simu:
    enabled: true
    detector: GALTIC
    version: 2
    extra_args: "--save-all-hits --enable-magnetic-field"
  merge:      { enabled: false }
  digit:      { enabled: false }
  reco:       { enabled: false }
  ntuple:     { enabled: false }
  parquet:    { enabled: false }
  monitoring: { enabled: false }
```

**Comando CLI (com Auto-Scout):**
```bash
prod_manager.py submit campaign_minbias_10k.yaml --auto-scout --scout-jobs 5 --min-pass-rate 0.8
```

---

## 7. Customização Avançada por Stage

Todos os stages aceitam os mesmos ganchos nativos do Lorenzetti:

- **`pre_init`**: código Python inline ou caminho `.py` executado antes da inicialização do `ComponentAccumulator` (para alterar `CaloFlags`, `CaloHitFlags`, `MagFieldFlags`, `CaloClusterFlags`, etc.).
- **`pre_exec` / `post_exec`**: ganchos antes/depois do `acc.run()`.
- **`job_file`**: arquivo JSON com overrides de `JobFlags`.
- **`extra_args`**: quaisquer flags adicionais aceitas pelo `*_trf.py` ou `gen_*.py` correspondente.
- **`threads`**: sobrescreve `slurm.cpus_per_task` para aquele stage específico.

---

## 8. Plano de Arquivos & Atualização do `reconstruction/reco/README.md`

### Arquivos a criar/atualizar na implementação
- `reconstruction/reco/python/production/` (`__init__.py`, `config.py`, `validators.py`, `stages.py`, `slurm.py`, e subpacote Clean Architecture `monitor/{domain,application,interfaces}/`)
- `reconstruction/reco/tests/test_production_architecture.py` (testes unitários de `config`, `validators`, `stages`, `monitor/domain` e `monitor/application`, no padrão de `visualizer/tests/test_clean_architecture.py`)
- `reconstruction/reco/scripts/prod_manager.py` e `reconstruction/reco/scripts/prod_worker.py` (instalados no `$PATH` via `reconstruction/reco/CMakeLists.txt`)
- `examples/productions/campaign_template.yaml` (template pronto)
- **`reconstruction/reco/README.md`**: adicionar a nova seção **"SLURM Production Mode (`prod_manager.py` / `prod_worker.py`)"** contendo:
  - Resumo da arquitetura (Job Array + skip automático por stage + logs individuais + telemetria JSON).
  - Exemplos práticos de uso da CLI:
    1. Produção completa do zero (`EVT → NTUPLE + PARQUET`, 100k eventos / 100 por job na fila `xyz`).
    2. Empilhamento com diretório `HIT` de `Zee` + diretório `HIT` de `MinBias` (`HIT → HIT_Merged → ESD → AOD → NTUPLE`).
    3. Reprocessamento a partir de `AOD` (`AOD → NTUPLE + PARQUET`) e simulação parcial (`EVT → HIT`).
    4. Monitoramento e recuperação (`prod_manager.py status`, `diagnose`, `resubmit`).
  - Link direto para a especificação completa em `docs/PRODUCTION.md`.
- **`docs/source/pipeline/`**: incluir `PRODUCTION.md` no `toctree` do Sphinx para publicação automática no GitHub Pages.
