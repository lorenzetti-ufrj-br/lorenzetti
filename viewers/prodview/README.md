# Lorenzetti ProdView (`viewers/prodview/`)

Monitor web **BigPanDA-lite** (FastAPI + SPA, sem Node.js) para campanhas de produção SLURM gerenciadas pelo `prod_manager.py`.

## Funcionalidades

- **Visão multi-campanha:** aponte uma pasta raiz contendo várias campanhas ou navegue manualmente pelo **Directory Browser** na interface (sem obrigatoriedade de passar o path via CLI).
- **Tabela estilo BigPanDA:** colunas `Remaining`, `Scout`, `Running`, `Failed`, `Done` com destaque colorido e porcentagens por estágio.
- **Job Inspector:** visualização do pipeline de estágios, detalhes de execução e download do log completo por job.
- **Controle operacional:** botões de *Retry*, *Cancel* e inspeção de configuração da campanha.
- **Theme Studio:** tema padrão **ProdView Emerald**, suporte a Dark Mode, presets adicionais com opção de degradê e modo editor (`--dev-theme` / `--theme`).

---

## Como Executar

No host (com `source build/lzt_prod_setup.sh` após `make prod_env`) ou dentro do container (`source build/lzt_setup.sh`):

```bash
# Launcher standalone (diretório opcional)
prodview.py --port 8060

# Apontando diretamente para uma pasta de campanhas
prodview.py /mnt/shared/productions --port 8060

# Via prod_manager.py (equivalente)
prod_manager.py monitor /mnt/shared/productions --port 8060

# Com Theme Studio habilitado
prodview.py --port 8060 --dev-theme
```

- **ProdView UI:** `http://127.0.0.1:8060`
- **API Swagger:** `http://127.0.0.1:8060/docs`
