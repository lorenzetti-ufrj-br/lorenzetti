# SLURM Production Examples (`examples/productions/`)

Exemplos prontos de campanhas SLURM para o `prod_manager.py` / `prod_worker.py`.

## Campanhas incluídas

| Arquivo | Descrição | Jobs | Pipeline |
| :--- | :--- | :---: | :--- |
| [`zee_100ev_10jobs.yaml`](zee_100ev_10jobs.yaml) | $Z \to e^+e^-$ (100 eventos, 10 eventos/job) | 10 | `EVT → HIT → ESD → AOD → NTUPLE + PARQUET` |
| [`minbias_1000ev_evt2hit.yaml`](minbias_1000ev_evt2hit.yaml) | Biblioteca MinBias (1.000 eventos, `--save-all-hits`) | 10 | `EVT → HIT` |
| [`zee_minbias_pileup.yaml`](zee_minbias_pileup.yaml) | Empilhamento ($\langle\mu\rangle=60$) usando os `HIT`s de `Zee` + `MinBias` | 10 | `HIT → HIT_Merged → ESD → AOD → NTUPLE + PARQUET` |
| [`jf17_100ev_10jobs.yaml`](jf17_100ev_10jobs.yaml) | Jatos QCD `JF17` (100 eventos, 10 eventos/job) | 10 | `EVT → HIT → ESD → AOD → NTUPLE + PARQUET` |

> **Antes de disparar:** ajuste `output_dir`, `slurm.partition`, `container.image` e `container.build_dir` nos arquivos `.yaml` para o seu ambiente.

---

## Como disparar

Com o ambiente configurado (`source build/lzt_setup.sh`):

```bash
# 1. Dry-run (gera o run_array.sbatch e mostra o comando sbatch sem submeter):
prod_manager.py submit examples/productions/zee_100ev_10jobs.yaml --dry-run

# 2. Submeter com Auto-Scout (roda 2 jobs piloto; se >= 80% passarem, dispara os outros 8 automaticamente):
prod_manager.py submit examples/productions/zee_100ev_10jobs.yaml --auto-scout --scout-jobs 2 --min-pass-rate 0.8

# 3. Ou submeter diretamente todos os jobs:
prod_manager.py submit examples/productions/minbias_1000ev_evt2hit.yaml
prod_manager.py submit examples/productions/jf17_100ev_10jobs.yaml

# 4. Depois que Zee e MinBias terminarem, disparar a campanha com empilhamento:
prod_manager.py submit examples/productions/zee_minbias_pileup.yaml
```

---

## Como monitorar, diagnosticar e recuperar falhas

### Via Terminal (CLI)
```bash
# Ver progresso, quantos jobs faltam e status no squeue:
prod_manager.py status /mnt/shared/productions/zee_100ev_10jobs

# Diagnosticar falhas agrupadas por stage/erro e ver logs:
prod_manager.py diagnose /mnt/shared/productions/zee_100ev_10jobs

# Re-submeter apenas os jobs que falharam ou faltam (stages já válidos fazem [SKIP]):
prod_manager.py retry /mnt/shared/productions/zee_100ev_10jobs --mem 12G

# Pausar, retomar ou cancelar:
prod_manager.py hold    /mnt/shared/productions/zee_100ev_10jobs
prod_manager.py release /mnt/shared/productions/zee_100ev_10jobs
prod_manager.py cancel  /mnt/shared/productions/zee_100ev_10jobs
```

### Via Tela Web (BigPanDA-lite)
Aponte para a pasta raiz contendo todas as campanhas para monitorar todas juntas em uma única tela:

```bash
prod_manager.py monitor /mnt/shared/productions --port 8060
```

Acesse `http://127.0.0.1:8060` (ou via túnel SSH: `ssh -L 8060:localhost:8060 usuario@cluster`). Para abrir em modo somente leitura (desabilitando botões de `Retry`/`Cancel`/`Hold`), passe `--read-only`.
